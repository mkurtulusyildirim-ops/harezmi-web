"""Uzak (offsite) yedek senkronizasyonu — rclone köprüsü.

``HAREZMI_BACKUP_OFFSITE_DIR`` takılı bir disk/NAS'ı gösterir; aynı binadan
çıkan bir kopya için yedekleri **başka bir konuma** taşımak gerekir. Bu modül
rclone üzerinden uzak depoya (S3/B2/WebDAV/SFTP ...) kopyalar ve geri okur::

    python -m backend.app.backup --sync-offsite

Ortam değişkenleri
------------------
``HAREZMI_BACKUP_RCLONE_REMOTE``  ``uzak:yol`` (ör. ``b2:harezmi-yedek``).
``HAREZMI_BACKUP_RCLONE_BIN``     rclone çalıştırılabilir dosyası (varsayılan ``rclone``).
``HAREZMI_BACKUP_DIR``            yerel yedek dizini (varsayılan ``data/backups``).

Davranış
--------
1. ``rclone copy <yerel> <uzak> --include "web_projects-*" --checksum --immutable``
   ile yalnızca yedek dosyaları (sidecar ``.sha256`` dâhil) kopyalanır; var olan
   hedef dosya ezilmez.
2. ``rclone check <yerel> <uzak> --include "web_projects-*" --one-way`` ile
   kopyanın bütünlüğü doğrulanır. Doğrulama geçmezse çıkış kodu ``1`` olur;
   cron bu kodu alarm saymalıdır.

Komutlar ``subprocess`` ile çalıştırılır; testler ``runner`` parametresiyle
sahte bir çalıştırıcı vererek gerçek rclone kurulumu gerektirmez.
"""
from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]*:[^\s]+$")
DESEN_HATA = ('HAREZMI_BACKUP_RCLONE_REMOTE "uzak:yol" biçiminde olmalı '
              '(ör. b2:harezmi-yedek veya s3:mez-hesap/harezmi).')
YEDEK_DESENI = "web_projects-*"
CIKTI_SINIRI = 400

Runner = Callable[[list[str]], "tuple[int, str]"]


class OffsiteHatasi(RuntimeError):
    """Offsite yapılandırması eksik veya senkronizasyon başarısız."""


def ayarlar(env: Mapping[str, str] | None = None) -> dict:
    """Ortamdan offsite ayarlarını okur (kalıcı yan etki yok)."""
    kaynak = os.environ if env is None else env
    yerel = str(kaynak.get("HAREZMI_BACKUP_DIR") or (ROOT / "data" / "backups"))
    return {
        "local": Path(yerel),
        "remote": (kaynak.get("HAREZMI_BACKUP_RCLONE_REMOTE") or "").strip(),
        "binary": (kaynak.get("HAREZMI_BACKUP_RCLONE_BIN") or "rclone").strip() or "rclone",
    }


def dogrula(a: Mapping) -> list[str]:
    """Ayarların sorunlarını döndürür; boş liste her şeyin yolunda olduğunu gösterir."""
    sorunlar: list[str] = []
    if not a.get("remote"):
        sorunlar.append("HAREZMI_BACKUP_RCLONE_REMOTE tanımlı değil; uzak kopya alınamaz.")
    elif not DESEN.match(str(a["remote"])):
        sorunlar.append(DESEN_HATA)
    if not str(a.get("binary") or "").strip():
        sorunlar.append("HAREZMI_BACKUP_RCLONE_BIN boş.")
    return sorunlar


def komutlar(a: Mapping) -> list[list[str]]:
    """Kopyalama ve doğrulama komutlarını (sırayla) üretir."""
    yerel = str(a["local"])
    uzak = str(a["remote"])
    ikili = str(a["binary"])
    return [
        [ikili, "copy", yerel, uzak, "--include", YEDEK_DESENI, "--checksum",
         "--immutable", "--stats-one-line", "--log-level", "ERROR"],
        [ikili, "check", yerel, uzak, "--include", YEDEK_DESENI, "--one-way",
         "--log-level", "ERROR"],
    ]


def _calistir(komut: list[str]) -> tuple[int, str]:
    """Varsayılan çalıştırıcı: rclone'u ayrı süreçte çalıştırır."""
    try:
        sonuc = subprocess.run(komut, capture_output=True, text=True, timeout=1800)
    except FileNotFoundError as exc:
        raise OffsiteHatasi(
            f"rclone bulunamadı ({komut[0]}). HAREZMI_BACKUP_RCLONE_BIN ile tam yolu verin "
            "veya rclone'u kurun.") from exc
    except subprocess.TimeoutExpired as exc:
        raise OffsiteHatasi("rclone 30 dakika içinde bitmedi; ağ bağlantısını denetleyin.") from exc
    cikti = ((sonuc.stdout or "") + (sonuc.stderr or "")).strip()
    return sonuc.returncode, cikti


def senkron(runner: Runner | None = None, env: Mapping[str, str] | None = None,
            dry_run: bool = False) -> dict:
    """Yedekleri uzak depoya kopyalar ve bütünlüğünü doğrular.

    ``dry_run`` yalnızca çalıştırılacak komutları döndürür (üretim öncesi
    kontrol için); ``runner`` verilmezse rclone çağrılır.
    """
    a = ayarlar(env)
    sorunlar = dogrula(a)
    if sorunlar:
        raise OffsiteHatasi("; ".join(sorunlar))
    if not a["local"].is_dir():
        raise OffsiteHatasi(f"Yerel yedek dizini yok: {a['local']}")
    komut_listesi = komutlar(a)
    temel = {"remote": a["remote"], "local": str(a["local"]), "binary": a["binary"]}
    if dry_run:
        return {"status": "ok", "dry_run": True, **temel, "commands": komut_listesi}
    calistir = runner or _calistir
    izler = []
    for komut in komut_listesi:
        kod, cikti = calistir(komut)
        izler.append({"islem": komut[1], "code": kod, "output": cikti[-CIKTI_SINIRI:]})
        if kod != 0:
            return {"status": "error", **temel, "steps": izler,
                    "error": f"rclone {komut[1]} başarısız (çıkış kodu {kod})."}
    return {"status": "ok", **temel, "steps": izler, "verified": True}
