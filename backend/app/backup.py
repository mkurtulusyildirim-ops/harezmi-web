"""Yedekleme komut satırı.

Örnekler::

    python -m backend.app.backup --create
    python -m backend.app.backup --status
    python -m backend.app.backup --verify
    python -m backend.app.backup --verify data/backups/web_projects-....sqlite3
    python -m backend.app.backup --restore data/backups/web_projects-....sqlite3
    python -m backend.app.backup --decrypt data/backups/web_projects-....sqlite3.enc --out /tmp/yedek.sqlite3
    python -m backend.app.backup --sync-offsite

Zamanlanmış görev/cron için ``--create`` kullanın. Offsite hedefi
``HAREZMI_BACKUP_OFFSITE_DIR`` ile verilir (takılı disk, NAS veya rclone
tarafından senkronize edilen bir dizin). Yedekleri **başka bir konuma** çıkarmak
için ``--sync-offsite`` rclone ile uzak depoya kopyalar ve ``rclone check`` ile
doğrular (``HAREZMI_BACKUP_RCLONE_REMOTE``; bkz. ``backup_offsite``).

``HAREZMI_BACKUP_ENCRYPTION=required`` iken yedekler AES-256-GCM ile şifrelenir
(``.sqlite3.enc``) ve parola ``HAREZMI_BACKUP_PASSPHRASE`` ile verilir.
``--restore`` şifreli yedeği kendisi çözer; ``--decrypt`` yalnızca inceleme/
kurtarma için düz metin kopya üretir, bu kopyayı iş bitince silin.

``--restore`` canlı veritabanını değiştirir: önce yedeğin checksum/bütünlüğünü
doğrular, mevcut veritabanını ``web_projects-pre-restore-*`` olarak yedekler ve
ancak ondan sonra atomik olarak değiştirir. Uygulama durdurulmuşken çalıştırın.

``--verify`` (argümansız) son yedekleri topluca denetler; herhangi bir yedek
bozuk/açılamazsa çıktı ``status=error`` ve çıkış kodu ``1`` olur. Haftalık cron
bu çıkış kodunu izlemeli, ``0`` dışındaki değeri alarm saymalıdır.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import storage


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MEK SQLite yedekleme aracı")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--create", action="store_true", help="Yeni yedek oluştur")
    group.add_argument("--status", action="store_true", help="Yedek durumunu göster")
    group.add_argument("--verify", nargs="?", const="", metavar="DOSYA", help="Yedek bütünlüğünü doğrula")
    group.add_argument("--restore", metavar="DOSYA", help="Doğrulanmış yedeği canlı veritabanına geri yükle")
    group.add_argument("--decrypt", metavar="DOSYA", help="Şifreli yedeği düz metne çöz (--out ile)")
    group.add_argument("--sync-offsite", action="store_true",
                       help="Yedekleri rclone ile uzak depoya kopyala ve doğrula")
    parser.add_argument("--out", metavar="DOSYA", help="--decrypt için hedef dosya")
    args = parser.parse_args(argv)
    storage.init()
    if args.create:
        try:
            result = storage.create_backup("scheduled")
        except RuntimeError as exc:
            print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2))
            return 1
    elif args.status:
        result = storage.backup_status()
    elif args.verify is not None:
        # ``nargs='?'`` yüzünden argümansız kullanımda değer '' olur; ``elif
        # args.verify`` bunu yanlışlıkla "işlem seçilmedi" sayıyordu.
        result = storage.verify_backup(args.verify) if args.verify else storage.verify_backups()
    elif args.sync_offsite:
        from . import backup_offsite
        try:
            result = backup_offsite.senkron()
        except backup_offsite.OffsiteHatasi as exc:
            print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2))
            return 1
    elif args.decrypt:
        from . import backup_crypto
        source = Path(args.decrypt)
        target = Path(args.out) if args.out else Path(str(source)[:-4] if str(source).endswith(".enc")
                                                       else str(source) + ".decrypted.sqlite3")
        try:
            result = backup_crypto.decrypt_file(source, target, backup_crypto.passphrase())
        except (ValueError, OSError) as exc:
            print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2))
            return 1
        result["status"] = "ok"
    elif args.restore:
        try:
            result = storage.restore_backup(args.restore)
        except (ValueError, RuntimeError) as exc:
            print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2))
            return 1
    else:  # pragma: no cover - argparse required=True bunu engeller
        parser.error("Bir işlem seçin.")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("status", "ok") in {"ok", "warning"} else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
