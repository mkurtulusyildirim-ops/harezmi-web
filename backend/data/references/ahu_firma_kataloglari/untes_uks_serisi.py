# data/references/ahu_firma_kataloglari/untes_uks_serisi.py
"""
Üntes Klima Santrali — UKS Serisi (basitleştirilmiş).

Katalog: Üntes Klima Santalleri PDF.

114 farklı kesit var. Burada ana kesitler basitleştirilmiştir.
"""

from typing import Dict, Any, List


UNTES_UKS_SERISI: Dict[str, Dict[str, Any]] = {
    "UKS-10":  {"H": 500,  "B": 500,  "L": 500,  "max_debi_m3h": 1000},
    "UKS-15":  {"H": 600,  "B": 600,  "L": 500,  "max_debi_m3h": 1500},
    "UKS-20":  {"H": 700,  "B": 700,  "L": 700,  "max_debi_m3h": 2500},
    "UKS-30":  {"H": 800,  "B": 800,  "L": 700,  "max_debi_m3h": 3500},
    "UKS-50":  {"H": 900,  "B": 900,  "L": 700,  "max_debi_m3h": 5000},
    "UKS-75":  {"H": 1000, "B": 1000, "L": 700,  "max_debi_m3h": 7500},
    "UKS-100": {"H": 1200, "B": 1000, "L": 700,  "max_debi_m3h": 10000},
    "UKS-150": {"H": 1400, "B": 1200, "L": 700,  "max_debi_m3h": 15000},
    "UKS-200": {"H": 1600, "B": 1400, "L": 700,  "max_debi_m3h": 20000},
    "UKS-300": {"H": 1800, "B": 1600, "L": 700,  "max_debi_m3h": 30000},
}


def modeller() -> List[str]:
    return list(UNTES_UKS_SERISI.keys())


def model_bilgisi(model: str) -> Dict[str, Any]:
    return dict(UNTES_UKS_SERISI.get(model, {}))


def en_uygun_model(debi_m3h: float) -> Dict[str, Any]:
    """Debiye göre en küçük uygun modeli bulur."""
    uygunlar = [
        (m, b) for m, b in UNTES_UKS_SERISI.items()
        if b["max_debi_m3h"] >= debi_m3h
    ]
    if not uygunlar:
        return None
    model, bilgi = min(uygunlar, key=lambda x: x[1]["max_debi_m3h"])
    return {
        "model": model,
        "H": bilgi["H"], "B": bilgi["B"], "L": bilgi["L"],
        "debi_gercek": debi_m3h,
        "max_debi": bilgi["max_debi_m3h"],
    }