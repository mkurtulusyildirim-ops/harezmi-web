# data/references/ahu_firma_kataloglari/__init__.py
"""
AHU Firma Katalogları.

Her firma için ayrı bir modül:
  * fanmak_ks_serisi
  * ventas_ks_serisi
  * untes_uks_serisi
"""

from . import fanmak_ks_serisi
from . import ventas_ks_serisi
from . import untes_uks_serisi


FIRMALAR = {
    "Fanmak": {
        "modul": fanmak_ks_serisi,
        "etiket": "Fanmak KS Serisi",
    },
    "Ventas": {
        "modul": ventas_ks_serisi,
        "etiket": "Ventas KS Serisi",
    },
    "Üntes": {
        "modul": untes_uks_serisi,
        "etiket": "Üntes UKS Serisi",
    },
}


def firma_listesi():
    """Firma isimleri."""
    return list(FIRMALAR.keys())


def firma_modulu(firma: str):
    """Firma modülünü döner."""
    return FIRMALAR.get(firma, {}).get("modul")