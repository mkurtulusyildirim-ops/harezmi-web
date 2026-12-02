"""Üretim öncesi yapılandırma denetimi.

Yayına almadan önce ortam değişkenlerini, veritabanı bütünlüğünü ve yedek
dizinlerinin yazılabilirliğini denetler. Kalıcı veri yazmaz; yalnızca geçici
bir dosya oluşturup siler ve veritabanını salt-okunur açar.

    python -m backend.app.preflight
    python -m backend.app.preflight --strict --json

``--strict`` uyarıları da hata sayar (yayın kapısı). ``--json`` çıktıyı
makine tarafından okunur biçimde verir. Çıkış kodu: 0 başarılı, 1 hata.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import tempfile
from pathlib import Path

from . import backup_crypto

ROOT = Path(__file__).resolve().parents[2]
PLACEHOLDERS = ('REPLACE', 'CHANGE_ME', 'CHANGEME', 'TODO')
DEFAULT_PRIVACY_CONTACT = 'kvkk@harezmi.com.tr'
LOG_LEVELS = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}


def _secret(env, key):
    return (env.get(key) or '').strip()


def _placeholder(value):
    upper = value.upper()
    return any(marker in upper for marker in PLACEHOLDERS)


def _users(raw):
    return [part.strip() for part in (raw or '').split(',') if part.strip()]


def _check(results, ident, status, message, hint=''):
    results.append({'id': ident, 'status': status, 'message': message, 'hint': hint})


def _writable(directory, create=True):
    """Dizini (istenirse oluşturup) geçici bir dosya yazarak yazma iznini sınar."""
    directory = Path(directory)
    if create:
        directory.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=directory, prefix='.preflight-', delete=True) as handle:
        handle.write(b'ok')
        handle.flush()
    return directory


def _check_mode(results, env):
    mode = (env.get('HAREZMI_MODE') or 'local').strip().lower()
    if mode == 'production':
        _check(results, 'mode', 'ok', 'HAREZMI_MODE=production')
    else:
        _check(results, 'mode', 'warning', f'HAREZMI_MODE={mode!r}; üretimde "production" olmalı.',
               'HAREZMI_MODE=production ayarlayın; aksi halde gateway kimlik doğrulaması uygulanmaz.')


def _check_gateway(results, env):
    secret = _secret(env, 'HAREZMI_GATEWAY_SECRET')
    if not secret:
        _check(results, 'gateway_secret', 'error', 'HAREZMI_GATEWAY_SECRET boş.',
               'openssl rand -hex 32 ile üretin; site katmanıyla aynı değeri paylaşın.')
    elif _placeholder(secret):
        _check(results, 'gateway_secret', 'error', 'HAREZMI_GATEWAY_SECRET örnek değer içeriyor.',
               'Şablon değeri gerçek bir sırla değiştirin.')
    elif len(secret) < 32:
        _check(results, 'gateway_secret', 'error',
               f'HAREZMI_GATEWAY_SECRET çok kısa ({len(secret)} karakter).',
               'En az 32 karakter kullanın.')
    elif len(set(secret)) < 8:
        _check(results, 'gateway_secret', 'warning',
               'HAREZMI_GATEWAY_SECRET düşük çeşitlilikte (az sayıda farklı karakter).',
               'Rastgele bir sır üretin; elle yazılmış tekrarlı diziler tahmin edilebilir.')
    else:
        _check(results, 'gateway_secret', 'ok', f'HAREZMI_GATEWAY_SECRET tanımlı ({len(secret)} karakter).')


def _check_users(results, env):
    admins = _users(env.get('MEK_ADMIN_USERS'))
    if not admins:
        _check(results, 'admin_users', 'error', 'MEK_ADMIN_USERS boş; /admin paneline kimse giremez.',
               'Platform kullanıcı kimliğini virgülle ayrılmış olarak yazın.')
    elif any('@' in user for user in admins):
        _check(results, 'admin_users', 'warning',
               f'MEK_ADMIN_USERS içinde e-posta benzeri değer var ({len(admins)} kayıt).',
               'Site katmanının gönderdiği platform kullanıcı kimliklerini kullanın.')
    else:
        _check(results, 'admin_users', 'ok', f'MEK_ADMIN_USERS tanımlı ({len(admins)} yönetici).')
    pilots = _users(env.get('MEK_PILOT_USERS'))
    access_mode = (env.get('HAREZMI_ACCESS_MODE') or '').strip().lower()
    if pilots:
        _check(results, 'pilot_users', 'ok', f'MEK_PILOT_USERS tanımlı ({len(pilots)} kullanıcı).')
    elif access_mode == 'open':
        _check(results, 'pilot_users', 'ok', 'Pilot listesi boş; erişim modu "open".')
    else:
        _check(results, 'pilot_users', 'warning',
               'MEK_PILOT_USERS boş ve erişim modu "pilot" (varsayılan).',
               'Panelden "open" yapılmadıysa hiçbir kullanıcı giriş yapamaz.')


def _check_payment(results, env):
    secret = _secret(env, 'HAREZMI_PAYMENT_SECRET')
    if not secret:
        _check(results, 'payment_secret', 'warning',
               'HAREZMI_PAYMENT_SECRET boş; ödeme webhook\'u kapalı.',
               'Abonelik satacaksanız sağlayıcı sırrını tanımlayın; satmıyorsanız bu uyarı beklenen durumdur.')
    elif _placeholder(secret) or len(secret) < 32:
        _check(results, 'payment_secret', 'error',
               'HAREZMI_PAYMENT_SECRET örnek veya 32 karakterden kısa.',
               'Sağlayıcı adaptörüyle aynı rastgele sırrı kullanın.')
    else:
        _check(results, 'payment_secret', 'ok', 'HAREZMI_PAYMENT_SECRET tanımlı.')


def _check_privacy(results, env):
    contact = _secret(env, 'HAREZMI_PRIVACY_CONTACT')
    controller = _secret(env, 'HAREZMI_PRIVACY_CONTROLLER')
    if not contact:
        _check(results, 'privacy_contact', 'error', 'HAREZMI_PRIVACY_CONTACT boş.',
               '/privacy ve veri silme yanıtları iletişim adresi olmadan yayına çıkmamalı.')
    elif contact == DEFAULT_PRIVACY_CONTACT:
        _check(results, 'privacy_contact', 'warning',
               f'HAREZMI_PRIVACY_CONTACT varsayılan değerde ({contact}).',
               'Kutunun gerçekten izlendiğini doğrulayın veya değeri değiştirin.')
    else:
        _check(results, 'privacy_contact', 'ok', f'KVKK iletişim adresi: {contact}')
    if not controller:
        _check(results, 'privacy_controller', 'warning', 'HAREZMI_PRIVACY_CONTROLLER boş.',
               'Veri sorumlusu unvanını yazın.')
    if not _secret(env, 'HAREZMI_PRIVACY_VERSION'):
        _check(results, 'privacy_version', 'warning', 'HAREZMI_PRIVACY_VERSION boş.',
               'Politika metni değiştiğinde sürümü güncelleyin (örn. 2026-11-29).')


def _check_backup_encryption(results, env):
    """Yedek şifreleme politikasını denetler.

    ``required`` seçildiğinde parola/kütüphane eksikliği yayını durdurur;
    şifreleme kapalıyken offsite hedefi bağlanmadan önce uyarı verilir.
    """
    state = backup_crypto.status(env)
    if state['policy'] == 'invalid':
        _check(results, 'backup_encryption', 'error',
               f"HAREZMI_BACKUP_ENCRYPTION geçersiz: {env.get('HAREZMI_BACKUP_ENCRYPTION')!r}",
               'Yalnızca off, preferred veya required değerlerini kullanın.')
        return
    if state['policy'] == 'off':
        _check(results, 'backup_encryption', 'warning', 'Yedekler düz metin (şifreleme kapalı).',
               'Offsite disk/NAS bağlanmadan önce HAREZMI_BACKUP_ENCRYPTION=required yapın; '
               'yedekler müşteri IFC modelleri ve ses profilleri taşır.')
        return
    if not state['active']:
        _check(results, 'backup_encryption',
               'error' if state['policy'] == 'required' else 'warning',
               f"Yedek şifreleme hazır değil: {state['reason']}",
               'cryptography kütüphanesini kurun ve HAREZMI_BACKUP_PASSPHRASE (en az 16 karakter) tanımlayın.')
        return
    _check(results, 'backup_encryption', 'ok',
           f"Yedek şifreleme etkin (politika={state['policy']}, AES-256-GCM).",
           'Parolayı yedeklerden ayrı bir parola yöneticisinde saklayın; kaybı yedeklerin açılamaması demektir.')


def _check_backups(results, env):
    local = Path((env.get('HAREZMI_BACKUP_DIR') or '').strip() or str(ROOT / 'data' / 'backups'))
    try:
        _writable(local)
        _check(results, 'backup_dir', 'ok', f'Yerel yedek dizini yazılabilir: {local}')
    except OSError as exc:
        _check(results, 'backup_dir', 'error', f'Yerel yedek dizini yazılamıyor: {local} ({exc})',
               'Dizin izinlerini ve disk alanını denetleyin.')
    _check_backup_encryption(results, env)
    offsite_raw = (env.get('HAREZMI_BACKUP_OFFSITE_DIR') or '').strip()
    if not offsite_raw:
        _check(results, 'backup_offsite', 'warning', 'Offsite yedek dizini tanımlı değil.',
               'Ayrı disk/NAS/rclone hedefi verin; aynı diskteki kopya felaket senaryosunu karşılamaz.')
        return
    offsite = Path(offsite_raw)
    try:
        same = offsite.resolve() == local.resolve()
    except OSError:
        same = str(offsite) == str(local)
    if same:
        _check(results, 'backup_offsite', 'error', 'Offsite dizini yerel yedek diziniyle aynı.',
               'HAREZMI_BACKUP_OFFSITE_DIR ayrı bir disk veya ağ hedefi olmalı.')
        return
    if not offsite.is_dir():
        # Takılı olmayan diski sessizce yerel diske yazmak felaket senaryosunu bozar.
        _check(results, 'backup_offsite', 'error', f'Offsite dizini yok: {offsite}',
               'Bağlama noktasını (mount) hazırlayın; preflight dizini kendisi oluşturmaz.')
        return
    try:
        _writable(offsite, create=False)
        _check(results, 'backup_offsite', 'ok', f'Offsite yedek dizini yazılabilir: {offsite}')
    except OSError as exc:
        _check(results, 'backup_offsite', 'error', f'Offsite yedek dizini yazılamıyor: {offsite} ({exc})',
               'Bağlama noktasını (mount) ve izinleri denetleyin.')


def _check_backup_remote(results, env):
    """rclone uzak hedefi: tanımlıysa biçim ve çalıştırılabilir dosya denetlenir."""
    from . import backup_offsite
    ayar = backup_offsite.ayarlar(env)
    if not ayar['remote']:
        # Uzak hedef tanımlamamak tek başına yapılandırma hatası değildir: offsite
        # kopya bağlı disk/NAS üzerinden alınıyor olabilir. Kullanıcı rclone
        # hedefi tanımlarsa biçim ve ikili dosya denetlenir (aşağıda).
        _check(results, 'backup_remote', 'ok',
               'rclone uzak hedefi tanımlı değil; offsite kopya yerel/bağlı hedefe alınıyor.',
               'Farklı konumdaki bir depo için HAREZMI_BACKUP_RCLONE_REMOTE verin.')
        return
    sorunlar = [s for s in backup_offsite.dogrula(ayar) if 'RCLONE_REMOTE' in s or 'BIN' in s]
    if sorunlar:
        _check(results, 'backup_remote', 'error', f'rclone hedefi geçersiz: {sorunlar[0]}',
               'Biçim: "uzak:yol" (ör. b2:harezmi-yedek).')
        return
    binary = ayar['binary']
    yol = binary if Path(binary).is_file() else shutil.which(binary)
    if not yol:
        _check(results, 'backup_remote', 'error', f'rclone çalıştırılabilir dosyası yok: {binary}',
               'rclone kurun veya HAREZMI_BACKUP_RCLONE_BIN ile tam yolu verin.')
        return
    _check(results, 'backup_remote', 'ok', f'rclone uzak hedefi: {ayar["remote"]} ({yol})')


def _check_retention(results, env):
    raw = (env.get('HAREZMI_BACKUP_KEEP_DAYS') or '30').strip()
    try:
        days = int(raw)
    except ValueError:
        _check(results, 'backup_keep_days', 'warning', f'HAREZMI_BACKUP_KEEP_DAYS sayı değil ({raw!r}).',
               'Örneğin 30 yazın; geçersiz değer varsayılan 30 kabul edilir.')
        return
    if days < 7:
        _check(results, 'backup_keep_days', 'warning', f'Yedek tutma süresi kısa ({days} gün).',
               'Faturalama dönemi için en az 30 gün önerilir.')
    else:
        _check(results, 'backup_keep_days', 'ok', f'Yedek tutma süresi: {days} gün')


def _check_database(results, db_path):
    path = Path(db_path)
    if not path.is_file():
        _check(results, 'database', 'warning', f'Veritabanı henüz yok: {path}',
               'İlk açılışta oluşturulur; yayın öncesi bir kez başlatıp yeniden denetleyin.')
        return
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        try:
            integrity = conn.execute('PRAGMA integrity_check').fetchone()[0]
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            projects = conn.execute('SELECT count(*) FROM projects').fetchone()[0] if 'projects' in tables else None
        finally:
            conn.close()
    except sqlite3.Error as exc:
        _check(results, 'database', 'error', f'Veritabanı açılamadı: {exc}',
               'Yedekten geri yükleme tatbikatını uygulayın.')
        return
    if integrity != 'ok' or 'projects' not in tables:
        _check(results, 'database', 'error', f'Veritabanı bütünlüğü/şeması bozuk (integrity={integrity}).',
               'Uygulamayı durdurup doğrulanmış bir yedekten geri yükleyin.')
    else:
        _check(results, 'database', 'ok', f'Veritabanı sağlıklı: {path} ({projects} proje).')


def _check_runtime(results, env):
    level = (env.get('HAREZMI_LOG_LEVEL') or '').strip().upper()
    if level and level not in LOG_LEVELS:
        _check(results, 'log_level', 'warning', f'HAREZMI_LOG_LEVEL geçersiz ({level}).',
               f'Şunlardan biri olmalı: {", ".join(sorted(LOG_LEVELS))}.')
    rate = (env.get('HAREZMI_RATE_LIMIT') or '').strip().lower()
    if rate in {'false', '0', 'no'}:
        _check(results, 'rate_limit', 'warning', 'HAREZMI_RATE_LIMIT kapalı.',
               'Üretimde açık kalmalı; yalnızca acil daraltma için kapatın.')
    consent = (env.get('HAREZMI_VOICE_CONSENT_REQUIRED') or '').strip().lower()
    if consent in {'false', '0', 'no'}:
        _check(results, 'voice_consent', 'warning', 'Ses profili için açık rıza zorunluluğu kapalı.',
               'Biyometrik nitelikli veri; üretimde açık bırakın.')
    converter = _secret(env, 'HAREZMI_ODA_CONVERTER')
    if converter and not Path(converter).exists():
        _check(results, 'oda_converter', 'warning', f'HAREZMI_ODA_CONVERTER bulunamadı: {converter}',
               'DWG dönüşümü kullanılmayacaksa boş bırakın; aksi halde yolu düzeltin.')


def run(environ=None, db_path=None):
    """Denetimleri çalıştırır ve özet sözlük döndürür (kalıcı yan etki yok)."""
    env = dict(os.environ) if environ is None else dict(environ)
    results = []
    _check_mode(results, env)
    _check_gateway(results, env)
    _check_users(results, env)
    _check_payment(results, env)
    _check_privacy(results, env)
    _check_backups(results, env)
    _check_backup_remote(results, env)
    _check_retention(results, env)
    _check_database(results, db_path or (ROOT / 'data' / 'web_projects.sqlite3'))
    _check_runtime(results, env)
    counts = {status: sum(1 for row in results if row['status'] == status)
              for status in ('ok', 'warning', 'error')}
    status = 'error' if counts['error'] else ('warning' if counts['warning'] else 'ok')
    return {'status': status, 'counts': counts, 'checks': results}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Harezmi MEK üretim öncesi yapılandırma denetimi.')
    parser.add_argument('--strict', action='store_true', help='Uyarıları da hata say')
    parser.add_argument('--json', action='store_true', help='JSON çıktı ver')
    parser.add_argument('--database', help='Denetlenecek SQLite dosyası')
    args = parser.parse_args(argv)
    report = run(db_path=args.database)
    failed = bool(report['counts']['error']) or (args.strict and bool(report['counts']['warning']))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        labels = {'ok': 'TAMAM', 'warning': 'UYARI', 'error': 'HATA'}
        for row in report['checks']:
            print(f"[{labels[row['status']]}] {row['id']}: {row['message']}")
            if row['hint'] and row['status'] != 'ok':
                print(f"        -> {row['hint']}")
        counts = report['counts']
        print(f"\n{len(report['checks'])} denetim: {counts['ok']} tamam, "
              f"{counts['warning']} uyarı, {counts['error']} hata · durum: {report['status']}")
    return 1 if failed else 0


if __name__ == '__main__':  # pragma: no cover - CLI
    raise SystemExit(main())
