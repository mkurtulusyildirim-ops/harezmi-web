"""Üçüncü taraf lisans envanteri ve uyum denetimi.

Depodaki ``LICENSE`` tescilli (Harezmi MEK) bir yazılım lisansıdır. Ancak
ürün, üçüncü taraf paketleri **dağıtılmış bir imaj** olarak taşır; bu yüzden
her bağımlılığın lisansı uyumluluk açısından kayda geçmelidir.

    python -m backend.app.lisanslar            # envanteri JSON olarak döker
    python -m backend.app.lisanslar --check    # uyumsuzlukta çıkış kodu 1

Denetim kuralları
-----------------
* ``requirements-web.txt`` içindeki her paket envanterde olmalı (eksik -> hata).
* Güçlü copyleft lisansları (AGPL/GPL/SSPL) yasaktır; kullanılacaksa
  ``KABUL_EDILEN_SAPMALAR`` içinde **gerekçesi ve kapatma planı** yazılı olmalı.
* Sapma kaydı, artık kullanılmayan bir paket için tutuluyorsa bu da hatadır
  (bayat kayıt).

Hukuki inceleme (avukat) bu envanteri girdi olarak kullanır; modül hukuki
görüş üretmez, yalnızca **hangi lisansın nerede kullanıldığını** kanıtlar.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GEREKSINIM_DOSYASI = ROOT / "requirements-web.txt"
YASAK_ISARETLER = ("AGPL", "GPL-2", "GPL-3", "SSPL", "BUSL", "CPAL")

# Doğrudan çalışma zamanı bağımlılıkları -> lisans (paket METADATA'sındaki
# ifadenin SPDX karşılığı). Transitif paketler kendi lisanslarını taşır; bu
# tablo doğrudan bağımlılıkları kapsar.
LISANSLAR: dict[str, str] = {
    "fastapi": "MIT",
    "uvicorn": "BSD-3-Clause",
    "jinja2": "BSD-3-Clause",
    "pydantic": "MIT",
    "python-multipart": "Apache-2.0",
    "numpy": "BSD-3-Clause",
    "matplotlib": "PSF-2.0 (matplotlib lisansı, BSD uyumlu)",
    "reportlab": "BSD-3-Clause",
    "pandas": "BSD-3-Clause",
    "openpyxl": "MIT",
    "sqlalchemy": "MIT",
    "ezdxf": "MIT",
    "pypdf": "BSD-3-Clause",
    "python-pptx": "MIT",
    "cryptography": "Apache-2.0 OR BSD-3-Clause",
    "ifcopenshell": "LGPL-3.0 (zayıf copyleft; kütüphane değiştirilmeden kullanılıyor)",
    "pymupdf": "AGPL-3.0 (Artifex çift lisans)",
    "rapidocr-onnxruntime": "Apache-2.0",
}

# Bilinçli kabul edilen sapmalar: paket -> gerekçe + kapatma planı.
# Buradaki bir kayıt, yasak lisans denetimini **gerekçeli** olarak geçirir.
KABUL_EDILEN_SAPMALAR: dict[str, dict[str, str]] = {
    "pymupdf": {
        "gerekce": ("OCR/görüntü dönüşümünde kullanılıyor. AGPL, ağ üzerinden hizmet "
                    "verilen yazılımlarda kaynak paylaşımı yükümlülüğü doğurur; tescilli "
                    "LICENSE ile çelişmemesi için ticari lisans gerekir."),
        "kapatma": ("Artifex ticari lisansı satın alınana kadar ürün **iç kullanım/pilot** "
                    "modunda kalır; alternatif (pdfium/Ghostscript) değerlendirmesi açık iştir."),
        "sorumlu": "Ürün sahibi + hukuk",
    },
    "ifcopenshell": {
        "gerekce": ("IFC okuma/yazma için LGPL-3.0. Kütüphane değiştirilmeden, ayrı süreçte "
                    "kullanıldığı için tescilli kodun lisansını bulaştırmaz."),
        "kapatma": ("Paket sürümü sabitlenir (requirements-web.txt) ve kaynak kodu "
                    "değiştirilmez; değişiklik gerekirse yama yayınlanır."),
        "sorumlu": "Teknik lider",
    },
}


def gereksinimler(yol: Path | None = None) -> list[dict[str, str]]:
    """``requirements-web.txt`` içindeki paketleri ad + sürüm olarak döker."""
    kaynak = Path(yol) if yol else GEREKSINIM_DOSYASI
    try:
        satirlar = kaynak.read_text(encoding="utf-8").splitlines()
    except OSError as exc:  # pragma: no cover - dosya depoda sabit
        raise RuntimeError(f"{kaynak} okunamadı: {exc}") from exc
    paketler = []
    for satir in satirlar:
        temiz = satir.split("#", 1)[0].strip()
        if not temiz or temiz.startswith("-"):
            continue
        ad, _, surum = temiz.partition("==")
        paketler.append({"paket": ad.strip().lower(), "surum": surum.strip() or "-"})
    return paketler


def yasak_mi(lisans: str) -> bool:
    """Lisans ifadesi güçlü copyleft (AGPL/GPL/SSPL/BUSL) içeriyor mu?"""
    buyuk = lisans.upper()
    return any(isaret in buyuk for isaret in YASAK_ISARETLER)


def envanter(yol: Path | None = None) -> dict:
    """Bağımlılık listesi + lisans eşlemesi + uyum sorunları."""
    paketler = gereksinimler(yol)
    adlar = {p["paket"] for p in paketler}
    kalemler = []
    for paket in paketler:
        lisans = LISANSLAR.get(paket["paket"])
        sapma = KABUL_EDILEN_SAPMALAR.get(paket["paket"])
        kalemler.append({
            "paket": paket["paket"],
            "surum": paket["surum"],
            "lisans": lisans or "BILINMIYOR",
            "yasak": bool(lisans and yasak_mi(lisans)),
            "sapma": sapma,
        })
    sorunlar = []
    for kalem in kalemler:
        if kalem["lisans"] == "BILINMIYOR":
            sorunlar.append(f"{kalem['paket']}: lisans envanterde yok (LISANSLAR).")
        elif kalem["yasak"] and not kalem["sapma"]:
            sorunlar.append(f"{kalem['paket']}: {kalem['lisans']} kabul edilen sapma kaydı yok.")
    for paket in KABUL_EDILEN_SAPMALAR:
        if paket not in adlar:
            sorunlar.append(f"{paket}: sapma kaydı var ama paket artık requirements-web.txt içinde değil.")
    return {
        "kaynak": str(GEREKSINIM_DOSYASI if yol is None else yol),
        "paket_sayisi": len(kalemler),
        "kalemler": kalemler,
        "sapmalar": KABUL_EDILEN_SAPMALAR,
        "sorunlar": sorunlar,
        "durum": "error" if sorunlar else "ok",
    }


def denetle(yol: Path | None = None) -> list[str]:
    """Yalnızca uyum sorunlarını döndürür (yayın kapısı için)."""
    return envanter(yol)["sorunlar"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Üçüncü taraf lisans envanteri")
    parser.add_argument("--check", action="store_true", help="Uyumsuzlukta çıkış kodu 1")
    parser.add_argument("--requirements", help="Alternatif requirements dosyası")
    args = parser.parse_args(argv)
    rapor = envanter(Path(args.requirements) if args.requirements else None)
    print(json.dumps(rapor, ensure_ascii=False, indent=2))
    if args.check and rapor["sorunlar"]:
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
