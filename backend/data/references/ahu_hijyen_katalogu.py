# data/references/ahu_hijyen_katalogu.py
"""
Klima Santrali hijyen kataloğu.

Ne yapar:
  * Uygulama alanına göre otomatik hijyen parametreleri sağlar
  * Hastane/ilaç/gıda/laboratuvar gibi alanları destekler
  * EN 1886 / DIN 1946 / VDI 6022 / EN 13053 standartlarını referans alır

Kullanım:
    from data.references.ahu_hijyen_katalogu import hijyen_preset
    p = hijyen_preset("Hastane Ameliyathane")
    # p = {"ic_yuzey": "paslanmaz_316", "filtre_kademesi": 3, ...}
"""

from typing import Dict, Any, List


# =====================================================================
#  UYGULAMA ALANLARI
# =====================================================================
# Her alan için otomatik hijyen preset'i.
HIJYEN_UYGULAMA_ALANLARI: Dict[str, Dict[str, Any]] = {

    # --- HASTANE ---
    "Hastane Ameliyathane": {
        "mod": "hastane",
        "ic_yuzey": "paslanmaz_316",
        "filtre_kademesi": 3,
        "filtre_siniflari": ["G4", "F7", "H14"],
        "uv_lamba": True,
        "antibakteriyel": True,
        "ek_esp_pa": 400,
        "ek_guc_w": 150,
        "standartlar": ["DIN 1946-4", "VDI 6022", "EN 13053"],
        "aciklama": "Kalp/damar ameliyathaneleri, organ nakli",
    },
    "Hastane Yoğun Bakım": {
        "mod": "hastane",
        "ic_yuzey": "paslanmaz_316",
        "filtre_kademesi": 3,
        "filtre_siniflari": ["G4", "F8", "H13"],
        "uv_lamba": True,
        "antibakteriyel": True,
        "ek_esp_pa": 350,
        "ek_guc_w": 120,
        "standartlar": ["DIN 1946-4", "VDI 6022"],
        "aciklama": "Yoğun bakım, izolasyon odaları",
    },
    "Hastane Genel": {
        "mod": "hijyenik",
        "ic_yuzey": "paslanmaz_304",
        "filtre_kademesi": 2,
        "filtre_siniflari": ["G4", "F8"],
        "uv_lamba": True,
        "antibakteriyel": True,
        "ek_esp_pa": 250,
        "ek_guc_w": 100,
        "standartlar": ["DIN 1946", "VDI 6022"],
        "aciklama": "Hasta odaları, poliklinik, koridor",
    },

    # --- İLAÇ & TEMİZ ODA ---
    "İlaç Üretim": {
        "mod": "hastane",
        "ic_yuzey": "paslanmaz_316",
        "filtre_kademesi": 3,
        "filtre_siniflari": ["G4", "F8", "H14"],
        "uv_lamba": True,
        "antibakteriyel": True,
        "ek_esp_pa": 400,
        "ek_guc_w": 150,
        "standartlar": ["DIN 1946-4", "VDI 6022", "GMP"],
        "aciklama": "Steril üretim alanları, ilaç dolum",
    },
    "Temiz Oda": {
        "mod": "hastane",
        "ic_yuzey": "paslanmaz_316",
        "filtre_kademesi": 3,
        "filtre_siniflari": ["G4", "F9", "H14"],
        "uv_lamba": False,
        "antibakteriyel": True,
        "ek_esp_pa": 450,
        "ek_guc_w": 80,
        "standartlar": ["ISO 14644", "VDI 6022"],
        "aciklama": "ISO Class 5-8 temiz odalar",
    },
    "Laboratuvar": {
        "mod": "hijyenik",
        "ic_yuzey": "paslanmaz_304",
        "filtre_kademesi": 3,
        "filtre_siniflari": ["G4", "F8", "H13"],
        "uv_lamba": True,
        "antibakteriyel": True,
        "ek_esp_pa": 350,
        "ek_guc_w": 120,
        "standartlar": ["VDI 6022", "EN 13053"],
        "aciklama": "Mikrobiyoloji, kimya, genetik laboratuvarı",
    },

    # --- GIDA ---
    "Gıda Üretim": {
        "mod": "hijyenik",
        "ic_yuzey": "paslanmaz_304",
        "filtre_kademesi": 2,
        "filtre_siniflari": ["G4", "F8"],
        "uv_lamba": True,
        "antibakteriyel": True,
        "ek_esp_pa": 250,
        "ek_guc_w": 100,
        "standartlar": ["HACCP", "EN 13053"],
        "aciklama": "Gıda işleme, paketleme, depolama",
    },
    "Et & Süt Ürünleri": {
        "mod": "hijyenik",
        "ic_yuzey": "paslanmaz_304",
        "filtre_kademesi": 2,
        "filtre_siniflari": ["G4", "F8"],
        "uv_lamba": True,
        "antibakteriyel": True,
        "ek_esp_pa": 250,
        "ek_guc_w": 100,
        "standartlar": ["HACCP"],
        "aciklama": "Kırmızı et, beyaz et, süt işleme",
    },

    # --- KONFOR (Standart) ---
    "Ofis & Ticari": {
        "mod": "standart",
        "ic_yuzey": "galvaniz",
        "filtre_kademesi": 1,
        "filtre_siniflari": ["F7"],
        "uv_lamba": False,
        "antibakteriyel": False,
        "ek_esp_pa": 0,
        "ek_guc_w": 0,
        "standartlar": ["EN 1886"],
        "aciklama": "Ofis, AVM, otel, konut",
    },
    "AVM & Perakende": {
        "mod": "standart",
        "ic_yuzey": "galvaniz",
        "filtre_kademesi": 2,
        "filtre_siniflari": ["G4", "F7"],
        "uv_lamba": False,
        "antibakteriyel": False,
        "ek_esp_pa": 60,
        "ek_guc_w": 0,
        "standartlar": ["EN 1886"],
        "aciklama": "AVM, süpermarket, mağaza",
    },
    "Otel & Konaklama": {
        "mod": "standart",
        "ic_yuzey": "galvaniz",
        "filtre_kademesi": 2,
        "filtre_siniflari": ["G4", "F7"],
        "uv_lamba": False,
        "antibakteriyel": False,
        "ek_esp_pa": 60,
        "ek_guc_w": 0,
        "standartlar": ["EN 1886"],
        "aciklama": "Otel odaları, restoran, lobi",
    },
    "Okul & Eğitim": {
        "mod": "standart",
        "ic_yuzey": "galvaniz",
        "filtre_kademesi": 2,
        "filtre_siniflari": ["G4", "F7"],
        "uv_lamba": False,
        "antibakteriyel": False,
        "ek_esp_pa": 60,
        "ek_guc_w": 0,
        "standartlar": ["EN 1886"],
        "aciklama": "Okul, üniversite, derslik",
    },
}


# =====================================================================
#  FİLTRE KADEMESİ → FİLTRE SINIFI HARİTASI
# =====================================================================
FILTRE_KADEMESI_HARITASI: Dict[int, List[str]] = {
    1: ["F7"],                    # Tek kademe (ince filtre)
    2: ["G4", "F7"],              # Ön filtre + ince filtre
    3: ["G4", "F7", "H14"],       # + HEPA (hastane/ilaç)
}


# =====================================================================
#  İÇ YÜZEY MALZEME AÇIKLAMALARI
# =====================================================================
IC_YUZEY_ACIKLAMA: Dict[str, str] = {
    "galvaniz": "Galvanizli sac (standart konfor)",
    "paslanmaz_304": "Paslanmaz çelik 304 (hijyenik)",
    "paslanmaz_316": "Paslanmaz çelik 316 (kimyasal direnç)",
}


# =====================================================================
#  HİJYEN MODU AÇIKLAMALARI
# =====================================================================
HIJYEN_MODU_ACIKLAMA: Dict[str, str] = {
    "standart": "Standart konfor uygulaması",
    "hijyenik": "Hijyenik uygulama (hastane genel, gıda)",
    "hastane": "Kritik hijyen (ameliyathane, ilaç, temiz oda)",
}


# =====================================================================
#  YARDIMCI FONKSİYONLAR
# =====================================================================
def hijyen_preset(uygulama_alani: str) -> Dict[str, Any]:
    """
    Uygulama alanına göre otomatik hijyen preset'i döner.
    Bulunamazsa standart preset döner.
    """
    return dict(HIJYEN_UYGULAMA_ALANLARI.get(
        uygulama_alani,
        HIJYEN_UYGULAMA_ALANLARI["Ofis & Ticari"]
    ))


def uygulama_alanlari_listesi() -> List[str]:
    """Tüm uygulama alanlarının isim listesi (UI combobox için)."""
    return list(HIJYEN_UYGULAMA_ALANLARI.keys())


def uygulama_alanlari_gruplu() -> Dict[str, List[str]]:
    """
    UI combobox için gruplu liste.
    Örnek: {"HASTANE": ["Hastane Ameliyathane", ...], "GIDA": [...]}
    """
    gruplar = {
        "HASTANE": [],
        "İLAÇ & TEMİZ ODA": [],
        "GIDA": [],
        "KONFOR": [],
    }
    for alan in HIJYEN_UYGULAMA_ALANLARI.keys():
        if alan.startswith("Hastane"):
            gruplar["HASTANE"].append(alan)
        elif "İlaç" in alan or "Temiz Oda" in alan or "Laboratuvar" in alan:
            gruplar["İLAÇ & TEMİZ ODA"].append(alan)
        elif "Gıda" in alan or "Et" in alan:
            gruplar["GIDA"].append(alan)
        else:
            gruplar["KONFOR"].append(alan)
    return gruplar


def filtre_siniflari(kademe: int) -> List[str]:
    """Filtre kademesine göre filtre sınıfları."""
    return list(FILTRE_KADEMESI_HARITASI.get(kademe, ["F7"]))


def filtre_basinc_kaybi_toplam(kademe: int,
                                katalog: Dict[str, Any]) -> float:
    """
    Filtre kademesine göre toplam başlangıç basınç kaybı (Pa).
    Katalog: klima_santrali_katalog.FILTRE_SINIFLARI
    """
    toplam = 0.0
    for sinif in filtre_siniflari(kademe):
        d = katalog.get(sinif, {})
        toplam += d.get("basinc_kaybi_pa", 100)
    return toplam


# =====================================================================
#  DOĞRULAMA (geliştirici için)
# =====================================================================
def _katalog_dogrula() -> None:
    """Katalog tutarlılık kontrolü."""
    gecerli_modlar = {"standart", "hijyenik", "hastane"}
    gecerli_yuzeyler = {"galvaniz", "paslanmaz_304", "paslanmaz_316"}

    for alan, p in HIJYEN_UYGULAMA_ALANLARI.items():
        assert "mod" in p, f"Mod eksik: {alan}"
        assert p["mod"] in gecerli_modlar, f"Geçersiz mod: {alan} = {p['mod']}"
        assert "ic_yuzey" in p, f"İç yüzey eksik: {alan}"
        assert p["ic_yuzey"] in gecerli_yuzeyler, f"Geçersiz yüzey: {alan}"
        assert "filtre_kademesi" in p, f"Filtre kademesi eksik: {alan}"
        assert p["filtre_kademesi"] in (1, 2, 3), f"Geçersiz kademe: {alan}"
        assert "ek_esp_pa" in p, f"Ek ESP eksik: {alan}"
        assert "ek_guc_w" in p, f"Ek güç eksik: {alan}"


# Geliştirme sırasında kontrol
# _katalog_dogrula()