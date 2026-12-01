"""Yedekleme komut satırı.

Örnekler::

    python -m backend.app.backup --create
    python -m backend.app.backup --status
    python -m backend.app.backup --verify
    python -m backend.app.backup --verify data/backups/web_projects-....sqlite3
    python -m backend.app.backup --restore data/backups/web_projects-....sqlite3

Zamanlanmış görev/cron için ``--create`` kullanın. Offsite hedefi
``HAREZMI_BACKUP_OFFSITE_DIR`` ile verilir (takılı disk, NAS veya rclone
tarafından senkronize edilen bir dizin).

``--restore`` canlı veritabanını değiştirir: önce yedeğin checksum/bütünlüğünü
doğrular, mevcut veritabanını ``web_projects-pre-restore-*`` olarak yedekler ve
ancak ondan sonra atomik olarak değiştirir. Uygulama durdurulmuşken çalıştırın.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import storage


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MEK SQLite yedekleme aracı")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--create", action="store_true", help="Yeni yedek oluştur")
    group.add_argument("--status", action="store_true", help="Yedek durumunu göster")
    group.add_argument("--verify", nargs="?", const="", metavar="DOSYA", help="Yedek bütünlüğünü doğrula")
    group.add_argument("--restore", metavar="DOSYA", help="Doğrulanmış yedeği canlı veritabanına geri yükle")
    args = parser.parse_args(argv)
    storage.init()
    if args.create:
        result = storage.create_backup("scheduled")
    elif args.status:
        result = storage.backup_status()
    elif args.verify:
        result = storage.verify_backup(args.verify) if args.verify else storage.verify_backups()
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
