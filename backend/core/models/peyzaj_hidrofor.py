# core/models/peyzaj_hidrofor.py
"""
Peyzaj Hidroforu - Veri Modelleri (dataclass).
UI'dan bagimsiz, sadece veri tasir.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class BitkiAlani:
    """Tek bir bitki tipinin kapladigi alan."""
    bitki_tipi: str                 # "cim", "cali", ...
    alan_m2: float = 0.0
    donem: str = "mid"              # min / mid / max (Kc secimi)
    sira_no: int = 0                # UI sirasi


@dataclass
class SprinklerSecimi:
    """Sprinkler katalog secimi veya manuel giris."""
    kod: str = ""                   # "Rotor-RB5004"
    manuel_ad: str = ""             # Kullanicinin actigi isim
    q_l_saat: float = 0.0
    p_bar: float = 0.0
    atis_m: float = 0.0
    adet_zon: int = 0               # Bu tipin bir zondaki adedi


@dataclass
class ZonBilgisi:
    """Bir sulama zonu."""
    zon_no: int = 0
    bitki_tipi: str = ""
    alan_m2: float = 0.0
    sprinkler_kod: str = ""
    sprinkler_adet: int = 0
    sprinkler_arasi_m: float = 0.0
    sira_arasi_m: float = 0.0
    yerlesim: str = "kare"
    egim_yuzde: float = 0.0
    kritik_hat_uzunluk_m: float = 0.0
    kot_farki_m: float = 0.0
    toprak_tipi: str = "tin"
    boru_malzeme: str = "PE100"
    boru_dn: int = 32
    fitting_listesi: Dict[str, int] = field(default_factory=dict)


@dataclass
class HidroforGirdi:
    """Hidrofor hesabi icin tum girdiler."""
    bolge: str = "Marmara"          # ET0 icin
    ay: int = 7                     # Pik ay
    emniyet_debi_yuzde: float = 10.0
    emniyet_basinc_yuzde: float = 15.0
    cekvalf_var: bool = True
    filtre_tipi: str = "filtre_disk"
    su_kaynagi: str = "sebeke"      # sebeke / depo / kuyu / yagmur
    depo_hacmi_m3: float = 0.0
    es_zamanli_zon: int = 1
    # YENI: Kullanici ET0 override (None = katalog kullan)
    et0_override_mm_gun: Optional[float] = None


@dataclass
class HesapSonucu:
    """Motor cikisi - rapor ve UI icin."""
    # Bitki su ihtiyaci
    toplam_et0_mm_gun: float = 0.0
    toplam_etc_mm_gun: float = 0.0
    toplam_net_ihtiyac_mm_gun: float = 0.0
    toplam_brut_ihtiyac_mm_gun: float = 0.0
    toplam_su_ihtiyaci_m3_gun: float = 0.0

    # Sprinkler ve zon
    zonlar: List[Dict] = field(default_factory=list)
    toplam_zon_sayisi: int = 0
    toplam_sprinkler: int = 0
    toplam_debi_m3_saat: float = 0.0

    # Hidrolik
    kritik_zon_no: int = 0
    hgeo_m: float = 0.0
    surtunme_kaybi_m: float = 0.0
    yerel_kayip_m: float = 0.0
    kalan_basinc_m: float = 0.0
    hmt_m: float = 0.0

    # Hidrofor
    pompa_debi_m3_saat: float = 0.0
    pompa_basinc_m: float = 0.0
    pompa_basinc_bar: float = 0.0
    devreye_girme_bar: float = 0.0
    devreden_cikma_bar: float = 0.0

    # Denetim
    uyarilar: List[Dict] = field(default_factory=list)   # {seviye, mesaj, oneri}
    hata_var: bool = False
    basarili: bool = False

    # Rapor
    rapor_metni: str = ""