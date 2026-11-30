# data/references/ahu_firma_kataloglari/fanmak_ks_serisi.py
"""
Fanmak Klima Santrali — KS Serisi (KS1-KS10).

Katalog: Fanmak Klima Santrali broşürü (PDF)

Her model için:
  * aciklama       — İnsan-okur açıklama
  * hucre_dizisi   — Hücre tipleri sırası (akış yönü)
  * min_debi_m3h   — Minimum hava debisi
  * max_debi_m3h   — Maksimum hava debisi
  * not            — Ek bilgi
"""

from typing import Dict, Any, List


FANMAK_KS_SERISI: Dict[str, Dict[str, Any]] = {
    "KS1": {
        "aciklama": "Fan Hücresi (Aspiratör / Vantilatör)",
        "hucre_dizisi": ["fan", "filtre"],
        "min_debi_m3h": 500,
        "max_debi_m3h": 4000,
        "not": "Sadece fan içeren temel hücre.",
    },
    "KS2": {
        "aciklama": "Fan Hücresi + Filtre Hücresi",
        "hucre_dizisi": ["fan", "filtre", "filtre"],
        "min_debi_m3h": 500,
        "max_debi_m3h": 5000,
        "not": "Taze hava santrali — 2 kademe filtrasyon.",
    },
    "KS3": {
        "aciklama": "Fan Hücresi + Isıtma Hücresi",
        "hucre_dizisi": ["filtre", "isitici", "fan"],
        "min_debi_m3h": 800,
        "max_debi_m3h": 6000,
        "not": "Taze hava + ısıtma (kış için).",
    },
    "KS4": {
        "aciklama": "Fan Hücresi + Isıtma Hücresi + Soğutma Hücresi",
        "hucre_dizisi": ["filtre", "isitici", "sogutucu", "fan"],
        "min_debi_m3h": 1000,
        "max_debi_m3h": 8000,
        "not": "Taze hava + ısıtma + soğutma (4 mevsim).",
    },
    "KS5": {
        "aciklama": "Aspiratör + Vantilatör + Isıtma + Karışım Hücresi",
        "hucre_dizisi": [
            "karisim_kutusu", "filtre", "isitici", "fan", "fan"
        ],
        "min_debi_m3h": 1500,
        "max_debi_m3h": 12000,
        "not": "Karışım havalı klima santrali.",
    },
    "KS6": {
        "aciklama": "Aspiratör + Vantilatör + Isıtma + Soğutma + Karışım",
        "hucre_dizisi": [
            "karisim_kutusu", "filtre", "isitici", "sogutucu", "fan", "fan"
        ],
        "min_debi_m3h": 2000,
        "max_debi_m3h": 15000,
        "not": "Karışım havalı 4 mevsim klima santrali.",
    },
    "KS7": {
        "aciklama": "Aspiratör + Vantilatör + Isıtma + Soğutma + Torba Filtre + Karışım",
        "hucre_dizisi": [
            "karisim_kutusu", "filtre", "filtre", "isitici",
            "sogutucu", "fan", "fan"
        ],
        "min_debi_m3h": 3000,
        "max_debi_m3h": 20000,
        "not": "İki kademe filtrasyonlu karışım havalı santral.",
    },
    "KS8": {
        "aciklama": "Aspiratör + Vantilatör + Isı Geri Kazanım",
        "hucre_dizisi": [
            "filtre", "isi_geri_kazanim", "filtre", "fan", "fan"
        ],
        "min_debi_m3h": 2000,
        "max_debi_m3h": 18000,
        "not": "Isı geri kazanımlı (plakalı veya tamburlu).",
    },
    "KS9": {
        "aciklama": "Aspiratör + Vantilatör + Isıtma + Isı Geri Kazanım",
        "hucre_dizisi": [
            "filtre", "isi_geri_kazanim", "filtre", "isitici", "fan", "fan"
        ],
        "min_debi_m3h": 2500,
        "max_debi_m3h": 20000,
        "not": "Isı geri kazanımlı + ısıtıcı.",
    },
    "KS10": {
        "aciklama": "Aspiratör + Vantilatör + Isıtma + Soğutma + Isı Geri Kazanım",
        "hucre_dizisi": [
            "filtre", "isi_geri_kazanim", "filtre", "isitici",
            "sogutucu", "fan", "fan"
        ],
        "min_debi_m3h": 3000,
        "max_debi_m3h": 25000,
        "not": "Tam donanımlı ısı geri kazanımlı santral.",
    },
}


def modeller() -> List[str]:
    """Tüm model isimleri (UI combobox için)."""
    return list(FANMAK_KS_SERISI.keys())


def model_bilgisi(model: str) -> Dict[str, Any]:
    """Model bilgisini döner (yoksa boş dict)."""
    return dict(FANMAK_KS_SERISI.get(model, {}))


def debi_uygun(model: str, debi_m3h: float) -> bool:
    """Debi bu modele uygun mu?"""
    m = FANMAK_KS_SERISI.get(model)
    if not m:
        return False
    return m["min_debi_m3h"] <= debi_m3h <= m["max_debi_m3h"]


def debi_araligi(model: str):
    """(min, max) debi aralığı."""
    m = FANMAK_KS_SERISI.get(model, {})
    return (m.get("min_debi_m3h", 0), m.get("max_debi_m3h", 0))