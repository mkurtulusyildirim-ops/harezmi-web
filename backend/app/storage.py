"""SQLite üzerinde atomik proje ve hesap kaydı."""
from pathlib import Path
import sqlite3,json,uuid,datetime,os,hashlib,shutil,re,tempfile
from contextlib import contextmanager
from fastapi import HTTPException
from . import commercial as C
from . import backup_crypto
ROOT=Path(__file__).resolve().parents[2]
DB=ROOT/'data'/'web_projects.sqlite3'

def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()

@contextmanager
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(DB,timeout=15)
    conn.row_factory=sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def init():
    with connect() as c:
        c.execute('CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,name TEXT NOT NULL,data TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 1,updated TEXT NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS results(id TEXT PRIMARY KEY,project_id TEXT NOT NULL REFERENCES projects(id),module TEXT NOT NULL,label TEXT NOT NULL,input TEXT NOT NULL,result TEXT NOT NULL,created TEXT NOT NULL)')
        c.execute('CREATE INDEX IF NOT EXISTS result_project ON results(project_id,created)')
        c.execute('CREATE TABLE IF NOT EXISTS project_revisions(id INTEGER PRIMARY KEY AUTOINCREMENT,project_id TEXT NOT NULL,revision INTEGER NOT NULL,name TEXT NOT NULL,data TEXT NOT NULL,created TEXT NOT NULL)')
        c.execute('CREATE INDEX IF NOT EXISTS revision_project ON project_revisions(project_id,revision)')
        if not c.execute('SELECT id FROM projects LIMIT 1').fetchone():
            c.execute('INSERT INTO projects VALUES(?,?,?,?,?)',('default','Yeni Proje','{}',1,now()))
        C.init(c)
        from . import admin
        admin.init(c)
        from . import quota
        quota.init(c)
        from . import bim
        bim.create_schema(c)
    # Backup must use a fresh connection after the initialization transaction commits.
    with connect() as source:
        _daily_backup(source)

def list_projects():
    with connect() as c:return [dict(r) for r in c.execute('SELECT p.id,p.name,p.revision,p.updated FROM projects p JOIN project_owners o ON o.project_id=p.id WHERE o.user_id=? ORDER BY p.updated DESC',(C.USER.get(),))]

def get_project(pid):
    with connect() as c:
        C.owns(c,pid)
        r=c.execute('SELECT * FROM projects WHERE id=?',(pid,)).fetchone()
    if not r:raise HTTPException(404,'Proje bulunamadı.')
    return dict(id=r['id'],name=r['name'],data=json.loads(r['data']),revision=r['revision'],updated=r['updated'])

def create_project(name,data=None):
    if not name.strip():raise HTTPException(422,'Proje adı boş olamaz.')
    pid=uuid.uuid4().hex
    with connect() as c:
        c.execute('INSERT INTO projects VALUES(?,?,?,?,?)',(pid,name.strip(),json.dumps(data or {},ensure_ascii=False),1,now()))
        c.execute('INSERT INTO project_owners VALUES(?,?)',(pid,C.USER.get()))
    return get_project(pid)

def update_project(pid,name,data,revision):
    with connect() as c:
        C.owns(c,pid)
        cursor=c.execute('UPDATE projects SET name=?,data=?,revision=revision+1,updated=? WHERE id=? AND revision=?',(name,json.dumps(data,ensure_ascii=False,allow_nan=False),now(),pid,revision))
        if not cursor.rowcount:raise HTTPException(409,'Proje başka bir pencerede değişti. Yenileyip tekrar deneyin.')
        # Son 100 sürümü geri alma için sakla; eski kayıtları temizle.
        c.execute('INSERT INTO project_revisions(project_id,revision,name,data,created) VALUES(?,?,?,?,?)',(pid,revision+1,name,json.dumps(data,ensure_ascii=False,allow_nan=False),now()))
        c.execute('DELETE FROM project_revisions WHERE project_id=? AND id NOT IN (SELECT id FROM project_revisions WHERE project_id=? ORDER BY revision DESC LIMIT 100)',(pid,pid))
    return get_project(pid)


def revisions(pid):
    get_project(pid)
    with connect() as c:
        rows=c.execute('SELECT revision,name,created,length(data) AS boyut FROM project_revisions WHERE project_id=? ORDER BY revision DESC',(pid,)).fetchall()
    return [dict(r) for r in rows]


def restore_revision(pid,revision):
    """Belirtilen proje sürümünü yeni revizyon olarak geri yükler."""
    with connect() as c:
        C.owns(c,pid)
        row=c.execute('SELECT name,data FROM project_revisions WHERE project_id=? AND revision=?',(pid,revision)).fetchone()
        current=c.execute('SELECT name,revision FROM projects WHERE id=?',(pid,)).fetchone()
    if not row:raise HTTPException(404,'Proje sürümü bulunamadı.')
    if not current:raise HTTPException(404,'Proje bulunamadı.')
    return update_project(pid,row['name'],json.loads(row['data']),current['revision'])


def copy_project(pid,name=None):
    project=get_project(pid)
    copy_name=(name or (project['name']+' (kopya)')).strip()
    if not copy_name:raise HTTPException(422,'Kopya proje adı boş olamaz.')
    copied=create_project(copy_name,json.loads(json.dumps(project['data'],ensure_ascii=False)))
    # BIM modellerini ve hesap köken kayıtlarını da kopyala; aksi halde yeni
    # projede modeller görünmez ve BIM bağlantılı sonuçlar kaybolur.
    model_map:dict[str,str]={}
    with connect() as c:
        try:rows=c.execute('SELECT id,filename,digest,payload,original,created FROM bim_models WHERE project_id=? ORDER BY created,rowid',(pid,)).fetchall()
        except sqlite3.OperationalError:rows=[]
        for row in rows:
            new_id=uuid.uuid4().hex
            model_map[row['id']]=new_id
            c.execute('INSERT INTO bim_models VALUES(?,?,?,?,?,?,?)',
                      (new_id,copied['id'],row['filename'],row['digest'],row['payload'],row['original'],row['created']))
    contexts={}
    with connect() as c:
        try:
            for row in c.execute('SELECT x.result_id,x.data FROM result_context x JOIN results r ON r.id=x.result_id WHERE r.project_id=?',(pid,)).fetchall():
                contexts[row['result_id']]=json.loads(row['data'])
        except (sqlite3.OperationalError,json.JSONDecodeError):
            contexts={}
    for result in results(pid):
        new_rid=save_result(copied['id'],result['module'],result['label'],result['input'],result['result'],consume_quota=False)
        context=contexts.get(result['id'])
        if context:
            context=dict(context)
            if context.get('model_id') in model_map:
                context['model_id']=model_map[context['model_id']]
            with connect() as c:
                c.execute('INSERT OR REPLACE INTO result_context(result_id,data) VALUES(?,?)',
                          (new_rid,json.dumps(context,ensure_ascii=False,allow_nan=False)))
    return get_project(copied['id'])


def delete_project(pid):
    with connect() as c:
        C.owns(c,pid)
        count=c.execute('SELECT count(*) FROM projects').fetchone()[0]
        if count<=1:raise HTTPException(422,'Son proje silinemez. Önce yeni bir proje oluşturun.')
        try:c.execute('DELETE FROM result_context WHERE result_id IN (SELECT id FROM results WHERE project_id=?)',(pid,))
        except sqlite3.OperationalError:pass
        c.execute('DELETE FROM results WHERE project_id=?',(pid,))
        c.execute('DELETE FROM project_revisions WHERE project_id=?',(pid,))
        c.execute('DELETE FROM project_owners WHERE project_id=?',(pid,))
        for table in ('bim_models','bim_contexts','bim_links'):
            try:c.execute(f'DELETE FROM {table} WHERE project_id=?',(pid,))
            except sqlite3.Error:pass
        c.execute('DELETE FROM projects WHERE id=?',(pid,))
    return {'status':'ok','deleted':pid}


def backup_bytes():
    """Tutarlı SQLite yedeğini belleğe alır (WAL yazımları dahil)."""
    import tempfile,os
    handle=tempfile.NamedTemporaryFile(delete=False,suffix='.sqlite3')
    handle.close()
    try:
        target = sqlite3.connect(handle.name)
        try:
            with connect() as source:
                source.backup(target)
        finally:
            target.close()
        return Path(handle.name).read_bytes()
    finally:
        try:os.unlink(handle.name)
        except OSError:pass


def _backup_dir():
    return Path(os.getenv('HAREZMI_BACKUP_DIR',str(ROOT/'data'/'backups')))


def _offsite_dir():
    raw=(os.getenv('HAREZMI_BACKUP_OFFSITE_DIR') or '').strip()
    return Path(raw) if raw else None


def _keep_days():
    try:return max(1,int(os.getenv('HAREZMI_BACKUP_KEEP_DAYS','30')))
    except (TypeError,ValueError):return 30


def _checksum_path(target):
    return target.with_suffix(target.suffix+'.sha256')


def _backup_files(directory):
    """Yedek dizinindeki düz metin ve şifreli yedekleri (sidecar'lar hariç) döndürür."""
    try:candidates=list(directory.glob('web_projects-*'))
    except OSError:return []
    files=[path for path in candidates if path.is_file() and
           (path.name.endswith('.sqlite3') or path.name.endswith('.sqlite3.enc'))]
    return sorted(files,key=lambda path:path.stat().st_mtime,reverse=True)


def _stored_backup(target):
    """Şifreleme uygulandıysa diskte kalan ``.enc`` dosyasını verir."""
    sealed=target.with_suffix(target.suffix+'.enc')
    return sealed if sealed.is_file() else target


def _seal_backup(target):
    """Politika gerektiriyorsa yedeği yerinde şifreler ve düz metni siler.

    ``required`` politikasında şifreleme yapılamıyorsa düz metin yedek bırakmak
    yerine yedek tamamen kaldırılır ve hata yükseltilir (fail-closed).
    """
    state=backup_crypto.status()
    if not state['active']:
        if state['policy'] in ('preferred','required','invalid'):
            reason=state['reason'] or 'şifreleme hazır değil'
            if state['policy']!='preferred':
                for path in (target,_checksum_path(target)):
                    try:path.unlink()
                    except OSError:pass
                raise RuntimeError(f'Yedek şifreleme zorunlu ancak hazır değil: {reason}')
            return {'status':'skipped','policy':state['policy'],'reason':reason}
        return {'status':'off','policy':state['policy'],'reason':None}
    sealed=target.with_suffix(target.suffix+'.enc')
    result=backup_crypto.encrypt_file(target,sealed,backup_crypto.passphrase())
    result['sha256']=_write_checksum(sealed)
    result['status']='encrypted'
    result['policy']=state['policy']
    for path in (target,_checksum_path(target)):
        try:path.unlink()
        except OSError:pass
    return result


def _inspect_sqlite(path):
    """Salt okunur bağlantıyla bütünlük, tablo kümesi ve proje sayısını okur."""
    conn=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
    try:
        integrity=conn.execute('PRAGMA integrity_check').fetchone()[0]
        tables={row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        projects=conn.execute('SELECT count(*) FROM projects').fetchone()[0] if 'projects' in tables else None
    finally:conn.close()
    return integrity,tables,projects


def _plaintext_copy(file):
    """Şifreli yedeği geçici düz metne çözer; düz metin yedekteyse aynı yolu verir.

    Dönen ikinci değer, çağıranın silmesi gereken geçici dosyadır (yoksa ``None``).
    """
    if not backup_crypto.is_encrypted(file):return Path(file),None
    secret=backup_crypto.passphrase()
    if not backup_crypto.available() or len(secret)<backup_crypto.MIN_PASSPHRASE:
        raise backup_crypto.BackupCryptoError(
            'Şifreli yedek açılamadı: HAREZMI_BACKUP_PASSPHRASE tanımlı değil veya cryptography kurulu değil.')
    handle=tempfile.NamedTemporaryFile(delete=False,suffix='.sqlite3')
    handle.close()
    temporary=Path(handle.name)
    try:backup_crypto.decrypt_file(file,temporary,secret)
    except Exception:
        try:temporary.unlink()
        except OSError:pass
        raise
    return temporary,temporary


def _write_checksum(target):
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    _checksum_path(target).write_text(f'{digest}  {target.name}\n',encoding='utf-8')
    return digest


def _write_backup(conn,target):
    """Geçici dosyaya yazıp atomik olarak taşır ve SHA-256 yan dosyasını üretir."""
    # Eşzamanlı başlangıçlarda iki süreç aynı geçici dosyayı ezmesin.
    temporary=target.with_suffix(target.suffix+f'.{uuid.uuid4().hex[:8]}.tmp')
    try:
        destination=sqlite3.connect(temporary)
        try:conn.backup(destination)
        finally:destination.close()
        os.replace(temporary,target)
    except Exception:
        try:temporary.unlink()
        except OSError:pass
        raise
    return _write_checksum(target)


def _copy_offsite(target):
    offsite=_offsite_dir()
    if not offsite:return {'configured':False,'ok':False}
    temporary=None
    try:
        try:expected=_checksum_path(target).read_text(encoding='utf-8').split()[0]
        except (OSError,IndexError,UnicodeError):
            return {'configured':True,'ok':False,
                    'error':'Yerel yedek checksum dosyası okunamadı; offsite kopya doğrulanamaz.'}
        offsite.mkdir(parents=True,exist_ok=True)
        destination=offsite/target.name
        if destination.resolve()==target.resolve():
            return {'configured':True,'ok':False,
                    'error':'Offsite dizini yerel yedek diziniyle aynı olamaz.'}
        # Önce geçici dosyaya kopyala ve doğrula; bozuk yerel yedek, hedefteki
        # önceki sağlam kopyayı ezmemeli.
        temporary=destination.with_suffix(destination.suffix+f'.{uuid.uuid4().hex[:8]}.tmp')
        shutil.copy2(target,temporary)
        actual=hashlib.sha256(temporary.read_bytes()).hexdigest()
        if actual!=expected:
            return {'configured':True,'ok':False,'path':str(destination),
                    'error':'Offsite kopya checksum doğrulaması başarısız.'}
        os.replace(temporary,destination)
        temporary=None
        shutil.copy2(_checksum_path(target),_checksum_path(destination))
        return {'configured':True,'ok':True,'path':str(destination)}
    except OSError as exc:
        return {'configured':True,'ok':False,'error':str(exc)[:300]}
    finally:
        if temporary is not None:
            try:temporary.unlink()
            except OSError:pass
def _prune_backups(directory=None):
    directory=directory or _backup_dir()
    cutoff=datetime.date.today()-datetime.timedelta(days=_keep_days())
    removed=[]
    for file in _backup_files(directory):
        match=re.search(r'(\d{4}-\d{2}-\d{2})',file.name)
        if not match:continue
        try:stamp=datetime.date.fromisoformat(match.group(1))
        except ValueError:continue
        if stamp>=cutoff:continue
        for path in (file,_checksum_path(file)):
            try:path.unlink();removed.append(path.name)
            except OSError:pass
    return removed


def _daily_backup(conn):
    """Varsayılan veritabanında günde en fazla bir otomatik yedek oluşturur."""
    default_db=(ROOT/'data'/'web_projects.sqlite3').resolve()
    try:
        if DB.resolve()!=default_db:return
        backup_dir=_backup_dir();backup_dir.mkdir(parents=True,exist_ok=True)
        target=backup_dir/f'web_projects-{datetime.date.today().isoformat()}.sqlite3'
        sealed=target.with_suffix(target.suffix+'.enc')
        if not target.exists() and not sealed.exists():_write_backup(conn,target)
        # Politika açıldığında gün içinde kalan düz metin yedek de şifrelenir.
        if target.exists() and not sealed.exists():_seal_backup(target)
        offsite=_copy_offsite(_stored_backup(target))
        _prune_backups(backup_dir)
        if offsite.get('ok'):_prune_backups(_offsite_dir())
    except (OSError,sqlite3.Error,RuntimeError):
        pass


def create_backup(prefix='manual'):
    """Tutarlı bir SQLite yedeği oluşturur, şifreler, checksum yazar ve offsite kopyalar."""
    safe=re.sub(r'[^a-zA-Z0-9_-]+','-',(prefix or 'manual'))[:40] or 'manual'
    directory=_backup_dir();directory.mkdir(parents=True,exist_ok=True)
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H%M%S')
    target=directory/f'web_projects-{safe}-{stamp}.sqlite3'
    if target.exists() or target.with_suffix(target.suffix+'.enc').exists():
        target=directory/f'web_projects-{safe}-{stamp}-{uuid.uuid4().hex[:6]}.sqlite3'
    with connect() as source:
        _write_backup(source,target)
    sealed=_seal_backup(target)
    stored=_stored_backup(target)
    digest=sealed.get('sha256')
    if not digest:
        try:digest=_checksum_path(stored).read_text(encoding='utf-8').split()[0]
        except (OSError,IndexError,UnicodeError):digest=None
    offsite=_copy_offsite(stored)
    removed=_prune_backups(directory)
    removed_offsite=_prune_backups(_offsite_dir()) if offsite.get('ok') else []
    return {'status':'ok','file':stored.name,'path':str(stored),'bytes':stored.stat().st_size,
            'sha256':digest,'encryption':sealed,'offsite':offsite,'removed_old':removed,
            'removed_old_offsite':removed_offsite,'keep_days':_keep_days()}

def verify_backup(path):
    """Yedekte checksum, (gerekiyorsa) çözme ve SQLite bütünlük doğrulaması yapar."""
    file=Path(path)
    if not file.is_file():return {'status':'error','file':str(file),'error':'Yedek dosyası bulunamadı.'}
    encrypted=backup_crypto.is_encrypted(file)
    expected=None
    sidecar=_checksum_path(file)
    if sidecar.is_file():
        try:expected=sidecar.read_text(encoding='utf-8').split()[0]
        except (OSError,IndexError,UnicodeError):expected=None
    actual=hashlib.sha256(file.read_bytes()).hexdigest()
    checksum_match=(expected==actual) if expected else None
    plaintext=None
    try:
        source,plaintext=_plaintext_copy(file)
        integrity,tables,projects=_inspect_sqlite(source)
    except (sqlite3.Error,backup_crypto.BackupCryptoError) as exc:
        return {'status':'error','file':str(file),'encrypted':encrypted,
                'checksum_match':checksum_match,'error':str(exc)[:300]}
    finally:
        if plaintext is not None:
            try:plaintext.unlink()
            except OSError:pass
    ok=integrity=='ok' and 'projects' in tables and checksum_match in (None,True)
    return {'status':'ok' if ok else 'error','file':str(file),'bytes':file.stat().st_size,
            'encrypted':encrypted,'sha256':actual,'checksum_match':checksum_match,
            'integrity':integrity,'projects':projects,'tables':len(tables)}


def verify_backups(limit=10):
    """Son yedekleri topluca doğrular; herhangi biri bozuksa ``error`` döner.

    Yedek yoksa ``warning`` (henüz üretilmemiş), hepsi sağlamsa ``ok``. Tek bir
    yedeğin bile açılamaması/checksum uyuşmaması ``error`` sayılır; böylece
    ``--verify`` çıkış kodu 1 olur ve haftalık cron sessizce yeşil kalmaz.
    """
    files=_backup_files(_backup_dir())[:max(1,limit)]
    rows=[verify_backup(file) for file in files]
    if not rows:status='warning'
    elif all(row['status']=='ok' for row in rows):status='ok'
    else:status='error'
    return {'status':status,'count':len(rows),'backups':rows}


def restore_backup(path):
    """Doğrulanmış yedeği canlı veritabanına atomik olarak geri yükler.

    Uygulama durdurulmuşken çalıştırılmalıdır. Yine de mevcut veritabanı önce
    ``web_projects-pre-restore-*`` adıyla yedeklenir; böylece yanlış yedek
    seçilirse geri dönüş vardır. Checksum/bütünlük doğrulamasını geçemeyen
    dosya canlı veriye dokunmadan reddedilir. Şifreli yedek önce geçici bir
    dosyaya çözülür ve iş bitince silinir.
    """
    report=verify_backup(path)
    if report.get('status')!='ok':
        raise ValueError(f"Yedek doğrulanamadı: {report.get('error') or report.get('integrity') or 'checksum uyuşmuyor'}")
    source=Path(path);target=Path(DB)
    try:plaintext,cleanup=_plaintext_copy(source)
    except backup_crypto.BackupCryptoError as exc:
        raise ValueError(str(exc)) from exc
    target.parent.mkdir(parents=True,exist_ok=True)
    safety=None
    try:
        if target.exists():
            directory=_backup_dir();directory.mkdir(parents=True,exist_ok=True)
            stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H%M%S')
            safety=directory/f'web_projects-pre-restore-{stamp}.sqlite3'
            if safety.exists() or safety.with_suffix(safety.suffix+'.enc').exists():
                safety=directory/f'web_projects-pre-restore-{stamp}-{uuid.uuid4().hex[:6]}.sqlite3'
            with connect() as conn:
                # WAL'daki işlenmiş yazımlar güvenlik kopyasına dahil olsun.
                try:conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')
                except sqlite3.Error:pass
                _write_backup(conn,safety)
            _seal_backup(safety)
            safety=_stored_backup(safety)
        temporary=target.with_suffix(target.suffix+f'.{uuid.uuid4().hex[:8]}.restore.tmp')
        try:
            try:shutil.copy2(plaintext,temporary)
            except OSError as exc:
                raise RuntimeError(f'Yedek kopyalanamadı: {exc}') from exc
            copied=sqlite3.connect(temporary.resolve().as_uri()+'?mode=ro',uri=True)
            try:
                if copied.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                    raise ValueError('Geri yükleme kopyası bütünlük kontrolünü geçemedi.')
            finally:copied.close()
            try:os.replace(temporary,target)
            except OSError as exc:
                raise RuntimeError('Veritabanı dosyası kilitli; uygulamayı durdurup tekrar deneyin.') from exc
        finally:
            try:temporary.unlink()
            except OSError:pass
        # Eski dosyaya ait WAL/SHM artıkları yeni veritabanına uygulanmamalı.
        for suffix in ('-wal','-shm'):
            try:Path(str(target)+suffix).unlink()
            except OSError:pass
        with connect() as conn:
            integrity=conn.execute('PRAGMA integrity_check').fetchone()[0]
            projects=conn.execute('SELECT count(*) FROM projects').fetchone()[0]
    finally:
        # Çözülen geçici düz metin, başarı ya da hata fark etmeksizin silinir.
        if cleanup is not None:
            try:cleanup.unlink()
            except OSError:pass
    return {'status':'ok' if integrity=='ok' else 'error','restored':str(target),
            'source':str(source),'bytes':target.stat().st_size,'projects':projects,
            'integrity':integrity,'safety_backup':str(safety) if safety else None}



def backup_status(limit=20):
    directory=_backup_dir();offsite=_offsite_dir()
    same_dir=bool(offsite and offsite.resolve()==directory.resolve())
    files=_backup_files(directory)
    rows=[]
    for file in files[:max(1,limit)]:
        sidecar=_checksum_path(file)
        recorded=None
        try:recorded=sidecar.read_text(encoding='utf-8').split()[0]
        except (OSError,IndexError,UnicodeError):pass
        try:size=file.stat().st_size
        except OSError:size=0
        offsite_file=offsite/file.name if offsite else None
        # Offsite kopya ancak veri dosyası ve checksum sidecar'ı birlikte varsa
        # doğrulanabilir; yarım kopya sağlıklı sayılmaz. Sidecar özeti yerel
        # özetle eşleşmezse (yarıda kalan güncelleme) kopya bayat sayılır.
        offsite_digest=None
        offsite_size=0
        if offsite_file and offsite_file.is_file():
            try:offsite_size=offsite_file.stat().st_size
            except OSError:pass
            try:offsite_digest=_checksum_path(offsite_file).read_text(encoding='utf-8').split()[0]
            except (OSError,IndexError,UnicodeError):pass
        offsite_ready=bool(not same_dir and recorded and offsite_digest==recorded and offsite_size>0)
        rows.append({'file':file.name,'bytes':size,'valid':bool(recorded and size>0),
                     'encrypted':backup_crypto.is_encrypted(file),
                     'created':datetime.datetime.fromtimestamp(file.stat().st_mtime,datetime.timezone.utc).isoformat(),
                     'sha256':recorded,'offsite':offsite_ready})
    return {'status':'ok' if rows else 'warning','dir':str(directory),
            'offsite_dir':str(offsite) if offsite else None,
            'offsite_error':('Offsite dizini yerel yedek diziniyle aynı olamaz.' if same_dir else None),
            'keep_days':_keep_days(),'encryption':backup_crypto.status(),
            'count':len(files),'latest':rows[0] if rows else None,'backups':rows,
            'message':None if rows else 'Henüz yedek dosyası yok.'}





def save_result(pid,module,label,inputs,result,context=None,consume_quota=True):
    get_project(pid)
    rid=uuid.uuid4().hex
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        C.owns(c,pid)
        if context:
            current=c.execute('SELECT id FROM bim_models WHERE project_id=? ORDER BY created DESC,rowid DESC LIMIT 1',(pid,)).fetchone()
            if not current or current['id']!=context['model_id']:raise HTTPException(409,'Model değişti; güncel modelle yeniden hesaplayın.')
        identity={'project':pid,'inputs':inputs}
        if context:identity['bim']=context
        previous=C.reserve(c,module,identity,rid) if consume_quota else None
        if previous:return previous
        c.execute('INSERT INTO results VALUES(?,?,?,?,?,?,?)',(rid,pid,module,label,json.dumps(inputs,ensure_ascii=False,allow_nan=False),json.dumps(result,ensure_ascii=False,allow_nan=False),now()))
        if context:c.execute('INSERT INTO result_context VALUES(?,?)',(rid,json.dumps(context,ensure_ascii=False,allow_nan=False)))
    return rid

def results(pid):
    get_project(pid)
    with connect() as c:rows=c.execute('SELECT * FROM results WHERE project_id=? ORDER BY created DESC',(pid,)).fetchall()
    return [dict(id=r['id'],module=r['module'],label=r['label'],input=json.loads(r['input']),result=json.loads(r['result']),created=r['created']) for r in rows]

def get_result(pid,rid):
    get_project(pid)
    with connect() as c:
        r=c.execute('SELECT * FROM results WHERE project_id=? AND id=?',(pid,rid)).fetchone()
    if not r:return None
    return dict(id=r['id'],module=r['module'],label=r['label'],input=json.loads(r['input']),result=json.loads(r['result']),created=r['created'])

def delete_result(pid,rid):
    """Kayıtlı bir hesap sonucunu siler (yanlış/geri alınacak kayıtlar için)."""
    get_project(pid)
    with connect() as c:
        C.owns(c,pid)
        row=c.execute('SELECT id FROM results WHERE project_id=? AND id=?',(pid,rid)).fetchone()
        if not row:raise HTTPException(404,'Hesap kaydı bulunamadı.')
        try:c.execute('DELETE FROM result_context WHERE result_id=?',(rid,))
        except sqlite3.OperationalError:pass
        c.execute('DELETE FROM results WHERE id=?',(rid,))
    return {'status':'ok','deleted':rid}


def library(pid):return get_project(pid)['data'].get('u_kutuphane',{'bilesenler':{},'saydamlar':{}})

def save_library(pid,lib):
    p=get_project(pid);p['data']['u_kutuphane']=lib
    update_project(pid,p['name'],p['data'],p['revision'])


def issue_reports(pid, result_ids):
    """Reserve successful report issuance atomically; draft calculation is free."""
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        C.owns(c,pid)
        for rid in dict.fromkeys(result_ids):
            row=c.execute('SELECT * FROM results WHERE project_id=? AND id=?',(pid,rid)).fetchone()
            if row is None:raise HTTPException(404,'Rapor kaydı bulunamadı.')
            # Already issued archives remain free to download across month changes.
            if c.execute('SELECT 1 FROM report_usage WHERE user_id=? AND result_id=?',(C.USER.get(),rid)).fetchone():continue
            identity={'project':pid,'inputs':json.loads(row['input'])}
            context=c.execute('SELECT data FROM result_context WHERE result_id=?',(rid,)).fetchone()
            if context:identity['bim']=json.loads(context['data'])
            C.reserve(c,row['module'],identity,rid)


def purge_user_data(user_id):
    """Kullanıcının projelerini ve kişisel kullanım kayıtlarını siler.

    Yasal muhasebe kaydı olarak yalnızca ``payment_events`` (olay kimliği ve
    kullanıcı kimliği) tutulur; proje içerikleri, ses profilleri (proje
    JSON'u içinde), kullanım/yetki kayıtları geri alınamaz biçimde silinir.
    """
    user=(user_id or '').strip()
    if not user:raise HTTPException(422,'Kullanıcı kimliği zorunludur.')
    deleted_projects=0
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        project_ids=[row[0] for row in c.execute('SELECT project_id FROM project_owners WHERE user_id=?',(user,))]
        for pid in project_ids:
            c.execute('DELETE FROM result_context WHERE result_id IN (SELECT id FROM results WHERE project_id=?)',(pid,))
            c.execute('DELETE FROM bim_models WHERE project_id=?',(pid,))
            c.execute('DELETE FROM results WHERE project_id=?',(pid,))
            c.execute('DELETE FROM project_revisions WHERE project_id=?',(pid,))
            c.execute('DELETE FROM project_owners WHERE project_id=?',(pid,))
            c.execute('DELETE FROM projects WHERE id=?',(pid,))
            deleted_projects+=1
        c.execute('DELETE FROM project_owners WHERE user_id=?',(user,))
        # Eski kurulumlarda bazı tablolar henüz oluşmamış olabilir; silme işlemi
        # bu yüzden yarıda kalmamalı.
        for table in ('report_usage','report_bonus_spend','ai_usage','subscriptions',
                      'paid_members','pilot_users','user_permissions','user_roles','user_restrictions'):
            try:c.execute(f'DELETE FROM {table} WHERE user_id=?',(user,))
            except sqlite3.OperationalError:pass
        # Silme sonrası çalışma alanını boş bırakmamak için temiz bir proje aç.
        pid=uuid.uuid4().hex
        c.execute('INSERT INTO projects VALUES(?,?,?,?,?)',(pid,'Yeni Proje','{}',1,now()))
        c.execute('INSERT INTO project_owners VALUES(?,?)',(pid,user))
    return {'status':'ok','user_id':user,'deleted_projects':deleted_projects,
            'new_project':pid,'retained':['payment_events'],
            'message':'Proje ve kişisel kullanım kayıtları silindi; muhasebe olay kimliği saklandı.'}


def stats():
    """Yönetici paneli için veritabanı boyutu ve kayıt sayıları."""
    with connect() as c:
        counts={}
        for table in ('projects','results','project_revisions','bim_models','payment_events'):
            try:counts[table]=c.execute(f'SELECT count(*) FROM {table}').fetchone()[0]
            except sqlite3.OperationalError:counts[table]=None
    size=DB.stat().st_size if DB.exists() else 0
    return {'database':str(DB),'bytes':size,'counts':counts}


def backup_health():
    """Hazırlık (readiness) için son yedeğin yaşını, offsite ve şifreleme durumunu özetler."""
    info=backup_status(limit=1)
    encryption=info.get('encryption') or backup_crypto.status()
    latest=info.get('latest')
    age_hours=None
    if latest:
        try:
            created=datetime.datetime.fromisoformat(latest['created'])
            age_hours=round((datetime.datetime.now(datetime.timezone.utc)-created).total_seconds()/3600,1)
        except (TypeError,ValueError):pass
    stale=age_hours is not None and age_hours>48
    valid=bool(latest and latest.get('valid'))
    offsite_configured=bool(_offsite_dir())
    # Offsite hedefi tanımlıysa son yedeğin orada da bulunması zorunludur.
    # Aksi halde takılı olmayan disk sessizce "sağlıklı" görünür.
    offsite_ok=(not offsite_configured) or bool(latest and latest['offsite'])
    # Zorunlu şifreleme yapılandırılamamışsa bu bir hatadır: düz metin yedek
    # üretilmediği için "son yedek yok" durumu da kaçınılmazdır.
    misconfigured=encryption.get('policy') in ('required','invalid') and not encryption.get('active')
    if misconfigured:status='error'
    elif info['status']!='ok' or stale or not valid or not offsite_ok:status='warning'
    else:status='ok'
    return {'status':status,'encryption':encryption,'latest':latest,'age_hours':age_hours,
            'stale':stale,'valid':valid,'offsite_configured':offsite_configured,'offsite_ok':offsite_ok}

