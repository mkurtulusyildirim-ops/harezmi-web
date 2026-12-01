"""Yedek dosyalarının AES-256-GCM ile şifrelenmesi.

Müşteri IFC modelleri, ses profilleri ve proje içerikleri offsite diske
kopyalanırken düz metin kalmasın diye yedekler tek dosyalık bir zarf içinde
şifrelenebilir::

    HZBAK1\\x00 | 4 bayt başlık uzunluğu (big-endian) | başlık (JSON) | şifreli metin

Başlık anahtar türetme parametrelerini (scrypt) ve nonce'u taşır; başlığın
tamamı AEAD'nin ek kimlik doğrulama verisidir (AAD). Başlık veya şifreli metin
değiştirilirse çözme :class:`BackupCryptoError` ile durur; yani bozulmuş yedek
sessizce geri yüklenmez.

Politika ``HAREZMI_BACKUP_ENCRYPTION`` ile verilir:

* ``off`` (varsayılan) : şifreleme yok.
* ``preferred``        : parola ve kütüphane varsa şifrele, yoksa düz metin + uyarı.
* ``required``         : şifreleme mümkün değilse yedek **oluşturulmaz** (fail-closed).

Parola ``HAREZMI_BACKUP_PASSPHRASE`` ile verilir (en az 16 karakter) ve hiçbir
zaman yedeğin yanına yazılmaz. Kaybı, yedeklerin açılamaması demektir: parolayı
yedeklerden ayrı bir parola yöneticisinde saklayın.
"""
from __future__ import annotations

import base64
import json
import os
import struct
import uuid
from pathlib import Path

MAGIC = b'HZBAK1\x00'
POLICIES = ('off', 'preferred', 'required')
MIN_PASSPHRASE = 16
POLICY_ENV = 'HAREZMI_BACKUP_ENCRYPTION'
PASSPHRASE_ENV = 'HAREZMI_BACKUP_PASSPHRASE'
KDF_N, KDF_R, KDF_P = 2 ** 15, 8, 1
_MAX_HEADER = 4096
PLACEHOLDER_MARKERS = ('REPLACE', 'CHANGE_ME', 'CHANGEME', 'TODO')


class BackupCryptoError(ValueError):
    """Şifreleme/çözme hatası: yanlış parola, eksik kütüphane veya bozuk dosya."""


def _crypto():
    try:
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    except ImportError:  # pragma: no cover - kütüphane kurulu değil
        return None
    return AESGCM, Scrypt, InvalidTag


def available() -> bool:
    """``cryptography`` kütüphanesi kullanılabilir mi?"""
    return _crypto() is not None


def _require_crypto():
    modules = _crypto()
    if modules is None:
        raise BackupCryptoError('cryptography kütüphanesi kurulu değil.')
    return modules


def policy(env=None) -> str:
    """Etkin şifreleme politikası; bilinmeyen değer ``invalid`` döner."""
    raw = ((env if env is not None else os.environ).get(POLICY_ENV) or 'off').strip().lower()
    return raw if raw in POLICIES else 'invalid'


def passphrase(env=None) -> str:
    return ((env if env is not None else os.environ).get(PASSPHRASE_ENV) or '')


def status(env=None) -> dict:
    """Şifreleme hazırlığını raporlar (preflight, /readyz ve tatbikat kullanır)."""
    env = os.environ if env is None else env
    chosen = policy(env)
    secret = passphrase(env)
    problems: list[str] = []
    if chosen == 'invalid':
        problems.append(f'{POLICY_ENV} yalnızca off, preferred veya required olabilir.')
    elif chosen != 'off':
        if not available():
            problems.append('cryptography kütüphanesi kurulu değil.')
        if len(secret) < MIN_PASSPHRASE:
            problems.append(f'{PASSPHRASE_ENV} en az {MIN_PASSPHRASE} karakter olmalı.')
        elif any(marker in secret.upper() for marker in PLACEHOLDER_MARKERS):
            problems.append(f'{PASSPHRASE_ENV} örnek (placeholder) değer taşıyor.')
    ready = not problems
    return {'policy': chosen, 'available': available(),
            'passphrase_set': len(secret) >= MIN_PASSPHRASE, 'ready': ready,
            'active': chosen in ('preferred', 'required') and ready,
            'reason': ' '.join(problems) or None}


def is_encrypted(path) -> bool:
    """Dosya bu modülün zarfıyla mı başlıyor?"""
    try:
        with open(path, 'rb') as handle:
            return handle.read(len(MAGIC)) == MAGIC
    except OSError:
        return False


def _header_bytes(salt: bytes, nonce: bytes) -> bytes:
    header = {'v': 1, 'cipher': 'AES-256-GCM', 'kdf': 'scrypt',
              'n': KDF_N, 'r': KDF_R, 'p': KDF_P,
              'salt': base64.b64encode(salt).decode('ascii'),
              'nonce': base64.b64encode(nonce).decode('ascii')}
    return json.dumps(header, sort_keys=True, separators=(',', ':')).encode('utf-8')


def _atomic_write(target: Path, payload: bytes) -> None:
    temporary = target.with_suffix(target.suffix + f'.{uuid.uuid4().hex[:8]}.tmp')
    try:
        temporary.write_bytes(payload)
        os.replace(temporary, target)
    except OSError:
        try:
            temporary.unlink()
        except OSError:
            pass
        raise


def encrypt_file(src, dst, secret) -> dict:
    """``src`` dosyasını ``dst`` yoluna şifreler; düz metin dosyaya yazılmaz."""
    AESGCM, Scrypt, _ = _require_crypto()
    if len(secret or '') < MIN_PASSPHRASE:
        raise BackupCryptoError(f'Parola en az {MIN_PASSPHRASE} karakter olmalı.')
    src, dst = Path(src), Path(dst)
    salt, nonce = os.urandom(16), os.urandom(12)
    header = _header_bytes(salt, nonce)
    prefix = MAGIC + struct.pack('>I', len(header)) + header
    key = Scrypt(salt=salt, length=32, n=KDF_N, r=KDF_R, p=KDF_P).derive(secret.encode('utf-8'))
    ciphertext = AESGCM(key).encrypt(nonce, src.read_bytes(), prefix)
    _atomic_write(dst, prefix + ciphertext)
    return {'file': dst.name, 'bytes': dst.stat().st_size, 'cipher': 'AES-256-GCM', 'kdf': 'scrypt'}


def _parse_header(blob: bytes):
    if not blob.startswith(MAGIC):
        raise BackupCryptoError('Dosya şifreli yedek biçiminde değil.')
    offset = len(MAGIC)
    if len(blob) < offset + 4:
        raise BackupCryptoError('Yedek başlığı eksik.')
    length = struct.unpack('>I', blob[offset:offset + 4])[0]
    if not 0 < length <= _MAX_HEADER:
        raise BackupCryptoError('Yedek başlığı geçersiz.')
    header = blob[offset + 4:offset + 4 + length]
    if len(header) != length:
        raise BackupCryptoError('Yedek başlığı kesik.')
    try:
        parsed = json.loads(header.decode('utf-8'))
    except (UnicodeDecodeError, ValueError) as exc:
        raise BackupCryptoError('Yedek başlığı okunamadı.') from exc
    return header, parsed, offset + 4 + length


def decrypt_file(src, dst, secret) -> dict:
    """``src`` şifreli yedeğini ``dst`` yoluna çözer; bozuk dosya sessizce geçmez."""
    AESGCM, Scrypt, InvalidTag = _require_crypto()
    src, dst = Path(src), Path(dst)
    blob = src.read_bytes()
    header, parsed, body = _parse_header(blob)
    if parsed.get('v') != 1 or parsed.get('cipher') != 'AES-256-GCM':
        raise BackupCryptoError('Desteklenmeyen yedek sürümü.')
    # KDF parametreleri dosyadan okunur ama sabitlerle eşleşmek zorundadır:
    # saldırganın belirlediği pahalı parametrelerle kaynak tüketmesi engellenir.
    if (parsed.get('n'), parsed.get('r'), parsed.get('p')) != (KDF_N, KDF_R, KDF_P):
        raise BackupCryptoError('Desteklenmeyen anahtar türetme parametreleri.')
    try:
        salt = base64.b64decode(parsed['salt'], validate=True)
        nonce = base64.b64decode(parsed['nonce'], validate=True)
    except (KeyError, ValueError) as exc:
        raise BackupCryptoError('Yedek başlığı eksik.') from exc
    key = Scrypt(salt=salt, length=32, n=KDF_N, r=KDF_R, p=KDF_P).derive(secret.encode('utf-8'))
    aad = MAGIC + struct.pack('>I', len(header)) + header
    try:
        plaintext = AESGCM(key).decrypt(nonce, blob[body:], aad)
    except InvalidTag as exc:
        raise BackupCryptoError('Parola yanlış veya yedek bozulmuş.') from exc
    _atomic_write(dst, plaintext)
    return {'file': dst.name, 'bytes': dst.stat().st_size}
