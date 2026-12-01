"""Üretim erişim tatbikatı (fail-closed doğrulaması).

Yayına almadan önce uygulamayı ``HAREZMI_MODE=production`` ile gerçek bir HTTP
sunucusu olarak çalıştırır ve kimlik kapısının beklendiği gibi *kapalı*
davrandığını doğrular:

- gateway başlığı yoksa veya sır eşleşmiyorsa 401,
- oturum (``X-Harezmi-User``) başlığı yoksa 401,
- onaylanmamış kullanıcı 403 ``pilot_access_required``,
- yönetici olmayan kullanıcı yönetici ucunda 403; yönetici 200,
- statik dosyalar da kimlik kapısının arkasında (401),
- imzasız/sahte imzalı ödeme webhook'u 401, geçerli imza 422 (hak vermez),
- güvenlik başlıkları ve hız sınırı sayaçları yanıtta.

    python -m backend.app.drill
    python -m backend.app.drill --json
    python -m backend.app.drill --base-url https://harezmi.com.tr

Kendi sunucusunu başlatırken uygulamanın kendi veritabanını kullanır (üretimde
volume): kalıcı kullanıcı verisi yazmaz, yalnızca şema hazırlığı yapılır ve
günlük yedek kopyası geçici bir dizine alınır. Çalışan bir kurulumu denetlemek
için ``--base-url`` verin; bu modda hiçbir şey yazılmaz.

Çıkış kodu: 0 başarılı, 1 hata.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import importlib.util
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STRANGER = 'drill-stranger'
DEFAULT_TIMEOUT = 90.0
SECURITY_HEADERS = (
    ('x-content-type-options', 'nosniff'),
    ('x-frame-options', 'DENY'),
    ('referrer-policy', None),
)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def _request(base_url, path, headers=None, method='GET', body=None, timeout=15.0):
    """İsteği gönderir; 4xx/5xx yanıtlarını da sonuç olarak döndürür."""
    request = urllib.request.Request(base_url.rstrip('/') + path, data=body, method=method,
                                     headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, {k.lower(): v for k, v in response.headers.items()}, \
                response.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as exc:
        try:
            payload = exc.read().decode('utf-8', 'replace')
            headers = {k.lower(): v for k, v in exc.headers.items()}
            return exc.code, headers, payload
        finally:
            exc.close()
    except (urllib.error.URLError, OSError) as exc:
        reason = getattr(exc, 'reason', exc)
        return 0, {}, f'bağlantı hatası: {reason}'


def _detail(body) -> str:
    try:
        parsed = json.loads(body)
    except (ValueError, TypeError):
        return ''
    if isinstance(parsed, dict):
        detail = parsed.get('detail')
        if isinstance(detail, dict):
            return str(detail.get('code') or detail.get('message') or '')
        return str(detail or '')
    return ''


def _check(results, ident, ok, message, hint='', warning=False):
    status = 'ok' if ok else ('warning' if warning else 'error')
    results.append({'id': ident, 'status': status, 'message': message, 'hint': hint})


def _gateway(gateway, user=None):
    headers = {'X-Harezmi-Gateway': gateway}
    if user:
        headers['X-Harezmi-User'] = user
    return headers


def _check_liveness(results, base_url):
    status, _, _ = _request(base_url, '/healthz')
    _check(results, 'liveness', status == 200, f'/healthz -> {status} (beklenen 200)',
           'Konteyner ayakta değilse önce uygulama günlüğüne bakın.')


def _check_readiness(results, base_url):
    status, _, body = _request(base_url, '/readyz')
    payload = {}
    try:
        payload = json.loads(body) if body else {}
    except ValueError:
        payload = {}
    healthy = status == 200 and payload.get('database') == 'ok'
    _check(results, 'readiness', healthy, f'/readyz -> {status}, veritabanı={payload.get("database")!r}',
           'Veritabanı erişilemiyorsa yedekten geri yükleme tatbikatını uygulayın.')
    backups = payload.get('backups') or {}
    if healthy and backups.get('status') != 'ok':
        _check(results, 'backup_health', False,
               f'Yedek sağlığı: {backups.get("status") or "bilinmiyor"}',
               'Ayrıntı için --json çıktısındaki /readyz yanıtına ve HAREZMI_BACKUP_* değişkenlerine bakın.',
               warning=True)
    if healthy:
        _check_backup_encryption(results, backups.get('encryption') or {})


def _check_backup_encryption(results, state):
    """Yedek şifreleme politikasını tatbikatta görünür kılar."""
    if not state:
        return
    if state.get('policy') == 'required' and not state.get('active'):
        _check(results, 'backup_encryption', False,
               f"Şifreleme zorunlu ama hazır değil: {state.get('reason') or 'bilinmiyor'}",
               'cryptography kurun ve HAREZMI_BACKUP_PASSPHRASE (en az 16 karakter) tanımlayın.')
    elif state.get('policy') == 'off':
        _check(results, 'backup_encryption', True,
               'Yedek şifreleme politikası: off (yedekler düz metin).',
               'Offsite hedef bağlanmadan önce HAREZMI_BACKUP_ENCRYPTION=required yapın; '
               'katı preflight kapısı bu durumu uyarı olarak işaretler.')
    else:
        _check(results, 'backup_encryption', True,
               f"Yedek şifreleme etkin (politika={state.get('policy')}, AES-256-GCM).")


def _check_gateway(results, base_url, gateway, stranger):
    status, _, body = _request(base_url, '/api/web/catalog')
    _check(results, 'gateway_required', status == 401,
           f'gateway başlığı yok -> {status} (beklenen 401)',
           'HAREZMI_MODE=production değilse kimlik kapısı hiç uygulanmaz.')
    status, _, _ = _request(base_url, '/api/web/catalog', _gateway('x' * 40))
    _check(results, 'gateway_wrong_secret', status == 401,
           f'yanlış gateway sırrı -> {status} (beklenen 401)',
           'Site katmanı ile HAREZMI_GATEWAY_SECRET aynı değeri paylaşmalı.')
    status, _, body = _request(base_url, '/api/web/catalog', _gateway(gateway))
    _check(results, 'session_required', status == 401,
           f'gateway var, oturum yok -> {status} (beklenen 401)',
           'X-Harezmi-User başlığı olmadan istek kimliksiz sayılmalı.')
    status, _, body = _request(base_url, '/static/js/workspace.js')
    _check(results, 'static_fail_closed', status == 401,
           f'statik dosya, başlıksız -> {status} (beklenen 401)',
           'Ters proxy statik isteklere de gateway başlıklarını eklemeli.')
    status, _, body = _request(base_url, '/api/web/plans', _gateway(gateway, stranger))
    mode = ''
    if status == 200:
        try:
            mode = str(json.loads(body).get('access_mode') or '')
        except (ValueError, AttributeError):
            mode = ''
    _check(results, 'plans_public_read', status == 200,
           f'tanıtım ucu onaysız okunabilir -> {status} (beklenen 200)')
    status, _, body = _request(base_url, '/api/web/catalog', _gateway(gateway, stranger))
    if mode == 'open':
        # Açık erişim modunda onaysız kullanıcı ücretsiz planla girebilir; bu bilinçli bir ürün kararıdır.
        _check(results, 'open_mode_read', status == 200,
               f'açık erişim modu: onaysız kullanıcı -> {status} (beklenen 200)',
               'Açık mod istenmiyorsa panelden "pilot" moda dönün.', warning=True)
    else:
        _check(results, 'pilot_blocked', status == 403 and _detail(body) == 'pilot_access_required',
               f'onaysız kullanıcı -> {status} ({_detail(body) or "ayrıntı yok"})',
               'Beklenen: 403 pilot_access_required. Açık erişim modu kapatılmış olmalı.')


def _check_identity(results, base_url, gateway, admin, pilot):
    status, headers, _ = _request(base_url, '/api/web/catalog', _gateway(gateway, pilot))
    _check(results, 'pilot_allowed', status == 200,
           f'onaylı pilot kullanıcı -> {status} (beklenen 200)',
           'MEK_PILOT_USERS listesini ve panelden onayları denetleyin.')
    status, _, body = _request(base_url, '/api/web/admin/overview', _gateway(gateway, pilot))
    _check(results, 'admin_blocked', status == 403,
           f'pilot kullanıcı yönetici ucunda -> {status} (beklenen 403)',
           'Yönetici kimliği MEK_ADMIN_USERS ile ayrılmalı.')
    admin_status, admin_headers, _ = _request(base_url, '/api/web/admin/overview',
                                              _gateway(gateway, admin))
    _check(results, 'admin_allowed', admin_status == 200,
           f'yönetici -> {admin_status} (beklenen 200)',
           'MEK_ADMIN_USERS değeri site katmanının gönderdiği kimlikle birebir eşleşmeli.')
    missing = [name for name, expected in SECURITY_HEADERS
               if expected and headers.get(name) != expected]
    _check(results, 'security_headers', not missing,
           'güvenlik başlıkları: ' + (', '.join(missing) + ' eksik' if missing else 'tamam'),
           'security.headers ara katmanı 401/500 yanıtlarını da kapsamalı.')
    _check(results, 'admin_headers_no_store',
           admin_headers.get('cache-control') == 'no-store',
           f'yönetici yanıtı Cache-Control: {admin_headers.get("cache-control")!r}',
           'Yönetici yanıtları önbelleğe alınmamalı.')
    _check(results, 'rate_limit_headers', bool(headers.get('x-ratelimit-limit')),
           f'hız sınırı başlığı: {headers.get("x-ratelimit-limit") or "yok"}',
           'Üretimde HAREZMI_RATE_LIMIT açık olmalı.', warning=True)


def _check_payments(results, base_url, payment, pilot):
    unsigned_status, _, unsigned_body = _request(base_url, '/api/web/payments/webhook',
                                                 method='POST', body=b'{}')
    unsigned = _detail(unsigned_body)
    _check(results, 'webhook_unsigned',
           unsigned_status == 401 and 'Yetkili site' not in unsigned,
           f'imzasız webhook -> {unsigned_status} ({unsigned or "ayrıntı yok"})',
           'Webhook gateway başlığından muaf olmalı ama imzasız olayı reddetmeli.')
    timestamp = str(int(time.time()))
    forged = {'Content-Type': 'application/json',
              'X-Harezmi-Payment-Timestamp': timestamp,
              'X-Harezmi-Payment-Signature': 'sha256=' + '0' * 64}
    forged_status, _, forged_body = _request(base_url, '/api/web/payments/webhook',
                                             forged, method='POST', body=b'{}')
    _check(results, 'webhook_bad_signature',
           forged_status == 401 and _detail(forged_body) not in ('', unsigned),
           f'sahte imza -> {forged_status} ({_detail(forged_body) or "ayrıntı yok"})',
           'İmza HMAC-SHA256(zaman damgası + "." + gövde) olmalı.')
    payload = json.dumps({
        'event_id': 'drill-' + secrets.token_hex(8),
        'event_type': 'subscription.paid',
        'user_id': pilot,
        'plan': 'drill-bilinmeyen-plan',
        'expires': (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
        'amount_kurus': 100,
        'currency': 'TRY',
        'provider': 'drill',
    }, ensure_ascii=False).encode('utf-8')
    signed = {'Content-Type': 'application/json',
              'X-Harezmi-Payment-Timestamp': timestamp,
              'X-Harezmi-Payment-Signature': 'sha256=' + hmac.new(
                  payment.encode('utf-8'), timestamp.encode('ascii') + b'.' + payload,
                  hashlib.sha256).hexdigest()}
    signed_status, _, signed_body = _request(base_url, '/api/web/payments/webhook',
                                            signed, method='POST', body=payload)
    _check(results, 'webhook_signature_verified',
           signed_status == 422 and 'plan' in _detail(signed_body).lower(),
           f'geçerli imza + bilinmeyen plan -> {signed_status} ({_detail(signed_body) or "ayrıntı yok"})',
           'Beklenen: 422. Geçerli imza katalog doğrulamasına kadar ilerlemeli ama hak vermemeli.')


def _settings(overrides=None):
    """Tatbikat kimliklerini ve sırlarını hazırlar (dış modda ortamdan okur)."""
    values = dict(overrides or {})
    values.setdefault('gateway', (os.getenv('HAREZMI_GATEWAY_SECRET') or '').strip())
    values.setdefault('payment', (os.getenv('HAREZMI_PAYMENT_SECRET') or '').strip())
    values.setdefault('admin', _first_user('MEK_ADMIN_USERS', 'drill-admin'))
    values.setdefault('pilot', _first_user('MEK_PILOT_USERS', 'drill-pilot'))
    values.setdefault('stranger', STRANGER)
    return values


def _first_user(variable, fallback):
    for part in (os.getenv(variable) or '').split(','):
        if part.strip():
            return part.strip()
    return fallback


def _spawn_env(settings, backup_dir):
    """Üretim ayarlarını açıkça verir; üst süreçteki HAREZMI_*/MEK_* kirlenmesini atar."""
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('HAREZMI_', 'MEK_'))}
    env.update({
        'HAREZMI_MODE': 'production',
        'HAREZMI_ACCESS_MODE': 'pilot',
        'HAREZMI_GATEWAY_SECRET': settings['gateway'],
        'HAREZMI_PAYMENT_SECRET': settings['payment'],
        'MEK_ADMIN_USERS': settings['admin'],
        'MEK_PILOT_USERS': settings['pilot'],
        'HAREZMI_BACKUP_DIR': str(backup_dir),
        'HAREZMI_RATE_LIMIT': '1',
        'HAREZMI_LOG_LEVEL': 'WARNING',
        'PYTHONUNBUFFERED': '1',
        'PYTHONUTF8': '1',
    })
    return env


def _start(settings, startup_timeout):
    if importlib.util.find_spec('uvicorn') is None:
        raise RuntimeError('uvicorn kurulu değil; requirements-web.txt ile kurun.')
    workdir = Path(tempfile.mkdtemp(prefix='mek-drill-'))
    backup_dir = workdir / 'backups'
    backup_dir.mkdir()
    log_path = workdir / 'server.log'
    port = _free_port()
    base_url = f'http://127.0.0.1:{port}'
    handle = open(log_path, 'w', encoding='utf-8')
    process = subprocess.Popen(
        [sys.executable, '-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1',
         '--port', str(port), '--log-level', 'warning'],
        cwd=str(ROOT), env=_spawn_env(settings, backup_dir), stdin=subprocess.DEVNULL,
        stdout=handle, stderr=subprocess.STDOUT,
    )
    server = {'process': process, 'handle': handle, 'log': log_path, 'base_url': base_url}
    deadline = time.monotonic() + startup_timeout
    try:
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f'Sunucu başlamadan kapandı (kod {process.returncode}).\n{_tail(log_path)}')
            status, _, _ = _request(base_url, '/healthz', timeout=3.0)
            if status == 200:
                return server
            time.sleep(0.25)
        raise RuntimeError(f'Sunucu {startup_timeout:.0f} saniyede hazır olmadı.\n{_tail(log_path)}')
    except BaseException:
        _stop(server)
        raise


def _tail(path, size=2000):
    try:
        return Path(path).read_text(encoding='utf-8', errors='replace')[-size:]
    except OSError:
        return ''


def _stop(server):
    process = server['process']
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
    server['handle'].close()


def run(base_url=None, settings=None, startup_timeout=DEFAULT_TIMEOUT):
    """Tatbikatı çalıştırır ve özet sözlük döndürür; başlattığı sunucuyu kapatır."""
    values = _settings(settings)
    spawned = not base_url
    if spawned:
        # Kendi sunucumuzu başlatırken sırlar üretilir; dış süreç ayarları kullanılmaz.
        values['gateway'] = secrets.token_hex(32)
        values['payment'] = secrets.token_hex(32)
    started = time.monotonic()
    results = []
    server = None
    failure = ''
    if not spawned and len(values['gateway']) < 32:
        failure = ('Dış modda HAREZMI_GATEWAY_SECRET gerekli (en az 32 karakter); '
                   'çalışan kurulumun sırrını ortamdan verin.')
    try:
        if not failure:
            if spawned:
                server = _start(values, startup_timeout)
                base_url = server['base_url']
            else:
                status, _, _ = _request(base_url, '/healthz', timeout=10.0)
                if status != 200:
                    failure = f'{base_url} adresinde çalışan uygulama yanıt vermiyor (healthz={status}).'
            if not failure:
                _check_liveness(results, base_url)
                _check_readiness(results, base_url)
                _check_gateway(results, base_url, values['gateway'], values['stranger'])
                _check_identity(results, base_url, values['gateway'], values['admin'], values['pilot'])
                _check_payments(results, base_url, values['payment'], values['pilot'])
    except (RuntimeError, OSError) as exc:
        failure = str(exc)
    finally:
        if server:
            _stop(server)
    if failure:
        results.append({'id': 'server', 'status': 'error', 'message': failure,
                        'hint': 'Sunucu günlüğünü ve HAREZMI_*/MEK_* değişkenlerini denetleyin.'})
    counts = {status: sum(1 for row in results if row['status'] == status)
              for status in ('ok', 'warning', 'error')}
    status = 'error' if counts['error'] else ('warning' if counts['warning'] else 'ok')
    report = {'status': status, 'counts': counts, 'checks': results,
              'base_url': base_url or '', 'mode': 'spawned' if spawned else 'external',
              'duration_s': round(time.monotonic() - started, 1)}
    if server:
        report['log'] = str(server['log'])
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description='Harezmi MEK üretim erişim tatbikatı (fail-closed).')
    parser.add_argument('--base-url', help='Çalışan kurulumun adresi; verilmezse kendi sunucusunu başlatır')
    parser.add_argument('--json', action='store_true', help='JSON çıktı ver')
    parser.add_argument('--timeout', type=float, default=DEFAULT_TIMEOUT,
                        help='Sunucunun hazır olması için beklenecek saniye')
    args = parser.parse_args(argv)
    report = run(base_url=args.base_url, startup_timeout=args.timeout)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        labels = {'ok': 'TAMAM', 'warning': 'UYARI', 'error': 'HATA'}
        for row in report['checks']:
            print(f"[{labels[row['status']]}] {row['id']}: {row['message']}")
            if row['hint'] and row['status'] != 'ok':
                print(f"        -> {row['hint']}")
        counts = report['counts']
        print(f"\n{len(report['checks'])} kontrol: {counts['ok']} tamam, "
              f"{counts['warning']} uyarı, {counts['error']} hata · durum: {report['status']} "
              f"({report['mode']}, {report['base_url']}, {report['duration_s']} sn)")
    return 1 if report['counts']['error'] else 0


if __name__ == '__main__':  # pragma: no cover - CLI
    raise SystemExit(main())
