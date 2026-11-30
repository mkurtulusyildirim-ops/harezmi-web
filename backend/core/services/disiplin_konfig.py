# core/services/disiplin_konfig.py
"""
Her mekanik disiplin icin denetim konfigurasyonu.
capraz_dogrulama.py bu sozlukten okur.
"""

DISCIPLINE_KONFIG = {
    "havalandirma": {
        "ad": "Havalandirma",
        "sembol_katmanlari": ["MENFEZ", "FITTING"],
        "hat_katmani": "KANAL",
        "sembol_kelime": "menfez",
        "pdf_parser": "havalandirma_ozet_verisi",
        "pdf_sembol_anahtari": "menfez_sayisi",
        "aciklama": "Kanal hatlari + menfez/fitting sembolleri",
    },
    "isitma": {
        "ad": "Isitma",
        "sembol_katmanlari": ["RADYATOR", "RADYATÖR", "RADYATORLER"],
        "hat_katmani": "BORU",
        "sembol_kelime": "radyat",
        "pdf_parser": "isitma_ozet_verisi",
        "pdf_sembol_anahtari": "radyator_sayisi",
        "aciklama": "Boru hatlari + radyator sembolleri",
    },
    "sihhi": {
        "ad": "Sihhi Tesisat",
        "sembol_katmanlari": ["ARMATUR", "ARMATÜR", "SU_CIHAZI"],
        "hat_katmani": "BORU",
        "sembol_kelime": "armat",
        "pdf_parser": "sihhi_ozet_verisi",
        "pdf_sembol_anahtari": "armatur_sayisi",
        "aciklama": "Su/atik su boru hatlari + armatur sembolleri",
    },
    "yangin": {
        "ad": "Yangin",
        "sembol_katmanlari": ["SPRINKLER", "HIDRANT", "YANGIN_DOLABI"],
        "hat_katmani": "BORU",
        "sembol_kelime": "sprinkler",
        "pdf_parser": "yangin_ozet_verisi",
        "pdf_sembol_anahtari": "sprinkler_sayisi",
        "aciklama": "Yangin boru hatlari + sprinkler/hidrant sembolleri",
    },
}


def get_konfig(disiplin: str) -> dict:
    """Disiplin adina gore konfigurasyon dondurur. Yoksa havalandirma."""
    return DISCIPLINE_KONFIG.get(disiplin, DISCIPLINE_KONFIG["havalandirma"])


def disiplin_listesi() -> list:
    """UI'da ComboBox icin kullanilacak disiplin listesi."""
    return [(k, v["ad"]) for k, v in DISCIPLINE_KONFIG.items()]
