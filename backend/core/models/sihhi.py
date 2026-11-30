# core/models/sihhi.py
"""
Sıhhi tesisat sistemleri veri modelleri.

9 modül için GİRDİ ve SONUÇ dataclass'ları:
  1) Temiz su boru çapı
  2) Sıcak su sirkülasyon
  3) Bahçe sulama hidroforu
  4) Gri su geri kazanım
  5) Yağmur iniş boruları
  6) Yağmur suyu hasadı
  7) Hidrofor (kullanma suyu)
  8) Pis su tesisatı
  9) Su deposu

Kural: Sadece VERİ taşır. Hesap YOK.

Düzenleme notu (27.09.2026):
  * SihhiProjesi sınıfı dosyanın EN SONUNA taşındı (önceki sürümde
    ileri referans vardı, mypy/pylance uyarı veriyordu)
  * armatür_detay -> armatur_detay (ASCII uyumu — PisSuSonucu)
  * Modül docstring'i güncellendi
"""

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


# =====================================================================
#  1) TEMİZ SU BORU ÇAPI — GİRDİ
# =====================================================================
@dataclass
class TemizSuBoruGirdi:
    """Temiz su boru çapı hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Temiz Su Boru Çapı"

    # Yapı
    yapi_tipi: str = "Konut"
    boru_malzemesi: str = "PEX"

    # Armatür listesi
    armaturler: List[Dict[str, Any]] = field(default_factory=list)

    # Eş zaman ve debi
    eszaman: float = 0.5

    # Boru hattı
    boru_uzunlugu_m: float = 30.0
    fittings_katsayisi: float = 1.3

    # Fittings adetleri
    dirsek_adet: int = 4
    tbag_adet: int = 2
    vana_adet: int = 3
    red_adet: int = 1

    # Emniyet
    emniyet_yuzde: float = 10.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "yapi_tipi": self.yapi_tipi, "boru_malzemesi": self.boru_malzemesi,
            "armaturler": [dict(a) for a in self.armaturler],
            "eszaman": self.eszaman,
            "boru_uzunlugu_m": self.boru_uzunlugu_m,
            "fittings_katsayisi": self.fittings_katsayisi,
            "dirsek_adet": self.dirsek_adet,
            "tbag_adet": self.tbag_adet,
            "vana_adet": self.vana_adet,
            "red_adet": self.red_adet,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "TemizSuBoruGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Temiz Su Boru Çapı"),
            yapi_tipi=d.get("yapi_tipi", "Konut"),
            boru_malzemesi=d.get("boru_malzemesi", "PEX"),
            armaturler=list(d.get("armaturler", [])),
            eszaman=float(d.get("eszaman", 0.5)),
            boru_uzunlugu_m=float(d.get("boru_uzunlugu_m", 30)),
            fittings_katsayisi=float(d.get("fittings_katsayisi", 1.3)),
            dirsek_adet=int(d.get("dirsek_adet", 4)),
            tbag_adet=int(d.get("tbag_adet", 2)),
            vana_adet=int(d.get("vana_adet", 3)),
            red_adet=int(d.get("red_adet", 1)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10)),
        )


# =====================================================================
#  1) TEMİZ SU BORU ÇAPI — SONUÇ
# =====================================================================
@dataclass
class TemizSuBoruSonucu:
    """Temiz su boru çapı hesap sonuçları."""
    toplam_armatur_debisi_ls: float = 0.0
    eszamanli_debi_ls: float = 0.0
    eszamanli_debi_m3h: float = 0.0
    hesaplanan_cap_mm: float = 0.0
    secilen_dn: str = ""
    secilen_ic_cap_mm: float = 0.0
    gercek_hiz_ms: float = 0.0
    hiz_limiti_ms: float = 0.0
    reynolds: float = 0.0
    surtunme_faktoru: float = 0.0
    boru_uzunlugu_m: float = 0.0
    fittings_esdeger_m: float = 0.0
    toplam_esdeger_m: float = 0.0
    surtunme_kaybi_mss: float = 0.0
    toplam_kayip_mss: float = 0.0
    toplam_kayip_bar: float = 0.0
    statik_basinc_mss: float = 0.0
    lans_basinc_mss: float = 5.0
    toplam_basinc_mss: float = 0.0
    hiz_uygun: bool = False
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    armatur_detay: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "toplam_armatur_debisi_ls": self.toplam_armatur_debisi_ls,
            "eszamanli_debi_ls": self.eszamanli_debi_ls,
            "eszamanli_debi_m3h": self.eszamanli_debi_m3h,
            "hesaplanan_cap_mm": self.hesaplanan_cap_mm,
            "secilen_dn": self.secilen_dn,
            "secilen_ic_cap_mm": self.secilen_ic_cap_mm,
            "gercek_hiz_ms": self.gercek_hiz_ms,
            "hiz_limiti_ms": self.hiz_limiti_ms,
            "reynolds": self.reynolds,
            "surtunme_faktoru": self.surtunme_faktoru,
            "boru_uzunlugu_m": self.boru_uzunlugu_m,
            "fittings_esdeger_m": self.fittings_esdeger_m,
            "toplam_esdeger_m": self.toplam_esdeger_m,
            "surtunme_kaybi_mss": self.surtunme_kaybi_mss,
            "toplam_kayip_mss": self.toplam_kayip_mss,
            "toplam_kayip_bar": self.toplam_kayip_bar,
            "statik_basinc_mss": self.statik_basinc_mss,
            "lans_basinc_mss": self.lans_basinc_mss,
            "toplam_basinc_mss": self.toplam_basinc_mss,
            "hiz_uygun": self.hiz_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "armatur_detay": [dict(a) for a in self.armatur_detay],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "TemizSuBoruSonucu":
        return cls(
            toplam_armatur_debisi_ls=float(d.get("toplam_armatur_debisi_ls", 0)),
            eszamanli_debi_ls=float(d.get("eszamanli_debi_ls", 0)),
            eszamanli_debi_m3h=float(d.get("eszamanli_debi_m3h", 0)),
            hesaplanan_cap_mm=float(d.get("hesaplanan_cap_mm", 0)),
            secilen_dn=d.get("secilen_dn", ""),
            secilen_ic_cap_mm=float(d.get("secilen_ic_cap_mm", 0)),
            gercek_hiz_ms=float(d.get("gercek_hiz_ms", 0)),
            hiz_limiti_ms=float(d.get("hiz_limiti_ms", 0)),
            reynolds=float(d.get("reynolds", 0)),
            surtunme_faktoru=float(d.get("surtunme_faktoru", 0)),
            boru_uzunlugu_m=float(d.get("boru_uzunlugu_m", 0)),
            fittings_esdeger_m=float(d.get("fittings_esdeger_m", 0)),
            toplam_esdeger_m=float(d.get("toplam_esdeger_m", 0)),
            surtunme_kaybi_mss=float(d.get("surtunme_kaybi_mss", 0)),
            toplam_kayip_mss=float(d.get("toplam_kayip_mss", 0)),
            toplam_kayip_bar=float(d.get("toplam_kayip_bar", 0)),
            statik_basinc_mss=float(d.get("statik_basinc_mss", 0)),
            lans_basinc_mss=float(d.get("lans_basinc_mss", 5.0)),
            toplam_basinc_mss=float(d.get("toplam_basinc_mss", 0)),
            hiz_uygun=bool(d.get("hiz_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            armatur_detay=list(d.get("armatur_detay", [])),
        )


# =====================================================================
#  2) SICAK SU SİRKÜLASYON — GİRDİ
# =====================================================================
@dataclass
class SicakSuSirkulasyonGirdi:
    """Sıcak su sirkülasyon hesap girdileri (DIN 1988-300)."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Sıcak Su Sirkülasyon"
    sicak_su_sicaklik_c: float = 60.0
    ortam_sicaklik_c: float = 20.0
    hat_uzunlugu_m: float = 50.0
    boru_malzemesi: str = "Bakır"
    boru_dn: str = "DN25"
    yalitim_malzemesi: str = "Cam Yünü"
    yalitim_kalinlik_mm: float = 20.0
    emniyet_yuzde: float = 10.0
    mtcv_direnc_mss: float = 1.2

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "sicak_su_sicaklik_c": self.sicak_su_sicaklik_c,
            "ortam_sicaklik_c": self.ortam_sicaklik_c,
            "hat_uzunlugu_m": self.hat_uzunlugu_m,
            "boru_malzemesi": self.boru_malzemesi,
            "boru_dn": self.boru_dn,
            "yalitim_malzemesi": self.yalitim_malzemesi,
            "yalitim_kalinlik_mm": self.yalitim_kalinlik_mm,
            "emniyet_yuzde": self.emniyet_yuzde,
            "mtcv_direnc_mss": self.mtcv_direnc_mss,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "SicakSuSirkulasyonGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Sıcak Su Sirkülasyon"),
            sicak_su_sicaklik_c=float(d.get("sicak_su_sicaklik_c", 60)),
            ortam_sicaklik_c=float(d.get("ortam_sicaklik_c", 20)),
            hat_uzunlugu_m=float(d.get("hat_uzunlugu_m", 50)),
            boru_malzemesi=d.get("boru_malzemesi", "Bakır"),
            boru_dn=d.get("boru_dn", "DN25"),
            yalitim_malzemesi=d.get("yalitim_malzemesi", "Cam Yünü"),
            yalitim_kalinlik_mm=float(d.get("yalitim_kalinlik_mm", 20)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10)),
            mtcv_direnc_mss=float(d.get("mtcv_direnc_mss", 1.2)),
        )


# =====================================================================
#  2) SICAK SU SİRKÜLASYON — SONUÇ
# =====================================================================
@dataclass
class SicakSuSirkulasyonSonucu:
    """Sıcak su sirkülasyon hesap sonuçları."""
    boru_ic_cap_mm: float = 0.0
    boru_dis_cap_mm: float = 0.0
    yalitim_dis_cap_mm: float = 0.0
    h_dis_w_m2k: float = 0.0
    yuzey_sicaklik_c: float = 0.0
    birim_isi_kaybi_w_m: float = 0.0
    toplam_isi_kaybi_w: float = 0.0
    toplam_isi_kaybi_kw: float = 0.0
    delta_t_k: float = 5.0
    sirkulasyon_debisi_kg_s: float = 0.0
    sirkulasyon_debisi_ls: float = 0.0
    sirkulasyon_debisi_m3h: float = 0.0
    emniyetli_debisi_m3h: float = 0.0
    boru_surtunme_mss: float = 0.0
    mtcv_direnc_mss: float = 0.0
    toplam_basinc_mss: float = 0.0
    toplam_basinc_bar: float = 0.0
    dvwg_uygun: bool = False
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "boru_ic_cap_mm": self.boru_ic_cap_mm,
            "boru_dis_cap_mm": self.boru_dis_cap_mm,
            "yalitim_dis_cap_mm": self.yalitim_dis_cap_mm,
            "h_dis_w_m2k": self.h_dis_w_m2k,
            "yuzey_sicaklik_c": self.yuzey_sicaklik_c,
            "birim_isi_kaybi_w_m": self.birim_isi_kaybi_w_m,
            "toplam_isi_kaybi_w": self.toplam_isi_kaybi_w,
            "toplam_isi_kaybi_kw": self.toplam_isi_kaybi_kw,
            "delta_t_k": self.delta_t_k,
            "sirkulasyon_debisi_kg_s": self.sirkulasyon_debisi_kg_s,
            "sirkulasyon_debisi_ls": self.sirkulasyon_debisi_ls,
            "sirkulasyon_debisi_m3h": self.sirkulasyon_debisi_m3h,
            "emniyetli_debisi_m3h": self.emniyetli_debisi_m3h,
            "boru_surtunme_mss": self.boru_surtunme_mss,
            "mtcv_direnc_mss": self.mtcv_direnc_mss,
            "toplam_basinc_mss": self.toplam_basinc_mss,
            "toplam_basinc_bar": self.toplam_basinc_bar,
            "dvwg_uygun": self.dvwg_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "SicakSuSirkulasyonSonucu":
        return cls(
            boru_ic_cap_mm=float(d.get("boru_ic_cap_mm", 0)),
            boru_dis_cap_mm=float(d.get("boru_dis_cap_mm", 0)),
            yalitim_dis_cap_mm=float(d.get("yalitim_dis_cap_mm", 0)),
            h_dis_w_m2k=float(d.get("h_dis_w_m2k", 0)),
            yuzey_sicaklik_c=float(d.get("yuzey_sicaklik_c", 0)),
            birim_isi_kaybi_w_m=float(d.get("birim_isi_kaybi_w_m", 0)),
            toplam_isi_kaybi_w=float(d.get("toplam_isi_kaybi_w", 0)),
            toplam_isi_kaybi_kw=float(d.get("toplam_isi_kaybi_kw", 0)),
            delta_t_k=float(d.get("delta_t_k", 5.0)),
            sirkulasyon_debisi_kg_s=float(d.get("sirkulasyon_debisi_kg_s", 0)),
            sirkulasyon_debisi_ls=float(d.get("sirkulasyon_debisi_ls", 0)),
            sirkulasyon_debisi_m3h=float(d.get("sirkulasyon_debisi_m3h", 0)),
            emniyetli_debisi_m3h=float(d.get("emniyetli_debisi_m3h", 0)),
            boru_surtunme_mss=float(d.get("boru_surtunme_mss", 0)),
            mtcv_direnc_mss=float(d.get("mtcv_direnc_mss", 0)),
            toplam_basinc_mss=float(d.get("toplam_basinc_mss", 0)),
            toplam_basinc_bar=float(d.get("toplam_basinc_bar", 0)),
            dvwg_uygun=bool(d.get("dvwg_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  3) BAHÇE SULAMA HİDROFORU — GİRDİ
# =====================================================================
@dataclass
class BahceSulamaGirdi:
    """Bahçe sulama hidroforu hesap girdileri (TS ISO 1252)."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Bahçe Sulama"
    sulama_alani_m2: float = 500.0
    bitki_tipi: str = "Çim (Soğuk İklim)"
    sulama_yontemi: str = "Yağmurlama (Sprinkler)"
    gunluk_sulama_suresi_saat: float = 1.0
    ekipman_tipi: str = "Sprinkler"
    sprinkler_tipi: str = "Hunter PGP (Büyük)"
    sprinkler_adet: int = 10
    damlatici_tipi: str = "4 l/h Damlatıcı"
    damlatici_adet: int = 200
    boru_malzemesi: str = "PE"
    boru_dn: str = "DN32"
    boru_uzunlugu_m: float = 40.0
    dirsek_adet: int = 4
    vana_adet: int = 2
    kritik_nozul_kot_farki_m: float = 2.0
    emniyet_yuzde: float = 10.0
    pompa_verim_yuzde: float = 60.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "sulama_alani_m2": self.sulama_alani_m2,
            "bitki_tipi": self.bitki_tipi,
            "sulama_yontemi": self.sulama_yontemi,
            "gunluk_sulama_suresi_saat": self.gunluk_sulama_suresi_saat,
            "ekipman_tipi": self.ekipman_tipi,
            "sprinkler_tipi": self.sprinkler_tipi,
            "sprinkler_adet": self.sprinkler_adet,
            "damlatici_tipi": self.damlatici_tipi,
            "damlatici_adet": self.damlatici_adet,
            "boru_malzemesi": self.boru_malzemesi,
            "boru_dn": self.boru_dn,
            "boru_uzunlugu_m": self.boru_uzunlugu_m,
            "dirsek_adet": self.dirsek_adet,
            "vana_adet": self.vana_adet,
            "kritik_nozul_kot_farki_m": self.kritik_nozul_kot_farki_m,
            "emniyet_yuzde": self.emniyet_yuzde,
            "pompa_verim_yuzde": self.pompa_verim_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BahceSulamaGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Bahçe Sulama"),
            sulama_alani_m2=float(d.get("sulama_alani_m2", 500)),
            bitki_tipi=d.get("bitki_tipi", "Çim (Soğuk İklim)"),
            sulama_yontemi=d.get("sulama_yontemi", "Yağmurlama (Sprinkler)"),
            gunluk_sulama_suresi_saat=float(d.get("gunluk_sulama_suresi_saat", 1.0)),
            ekipman_tipi=d.get("ekipman_tipi", "Sprinkler"),
            sprinkler_tipi=d.get("sprinkler_tipi", "Hunter PGP (Büyük)"),
            sprinkler_adet=int(d.get("sprinkler_adet", 10)),
            damlatici_tipi=d.get("damlatici_tipi", "4 l/h Damlatıcı"),
            damlatici_adet=int(d.get("damlatici_adet", 200)),
            boru_malzemesi=d.get("boru_malzemesi", "PE"),
            boru_dn=d.get("boru_dn", "DN32"),
            boru_uzunlugu_m=float(d.get("boru_uzunlugu_m", 40)),
            dirsek_adet=int(d.get("dirsek_adet", 4)),
            vana_adet=int(d.get("vana_adet", 2)),
            kritik_nozul_kot_farki_m=float(d.get("kritik_nozul_kot_farki_m", 2.0)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10)),
            pompa_verim_yuzde=float(d.get("pompa_verim_yuzde", 60)),
        )


# =====================================================================
#  3) BAHÇE SULAMA HİDROFORU — SONUÇ
# =====================================================================
@dataclass
class BahceSulamaSonucu:
    """Bahçe sulama hidroforu hesap sonuçları."""
    bitki_su_ihtiyaci_mm_gun: float = 0.0
    verim_faktoru: float = 0.0
    gunluk_brut_m3: float = 0.0
    gunluk_net_m3: float = 0.0
    sistem_tasarim_debisi_m3h: float = 0.0
    ekipman_debisi_m3h: float = 0.0
    ekipman_es_zamanli_m3h: float = 0.0
    ekipman_basinc_bar: float = 0.0
    dizayn_debisi_m3h: float = 0.0
    boru_ic_cap_mm: float = 0.0
    akis_hizi_ms: float = 0.0
    reynolds: float = 0.0
    surtunme_faktoru: float = 0.0
    surtunme_kaybi_mss: float = 0.0
    yerel_kayip_mss: float = 0.0
    toplam_kayip_mss: float = 0.0
    toplam_kayip_emniyetli_mss: float = 0.0
    ekipman_basinc_mss: float = 0.0
    kot_farki_mss: float = 0.0
    gerekli_basinc_mss: float = 0.0
    gerekli_basinc_bar: float = 0.0
    hidrolik_guc_kw: float = 0.0
    elektrik_guc_kw: float = 0.0
    pompa_tipi: str = ""
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "bitki_su_ihtiyaci_mm_gun": self.bitki_su_ihtiyaci_mm_gun,
            "verim_faktoru": self.verim_faktoru,
            "gunluk_brut_m3": self.gunluk_brut_m3,
            "gunluk_net_m3": self.gunluk_net_m3,
            "sistem_tasarim_debisi_m3h": self.sistem_tasarim_debisi_m3h,
            "ekipman_debisi_m3h": self.ekipman_debisi_m3h,
            "ekipman_es_zamanli_m3h": self.ekipman_es_zamanli_m3h,
            "ekipman_basinc_bar": self.ekipman_basinc_bar,
            "dizayn_debisi_m3h": self.dizayn_debisi_m3h,
            "boru_ic_cap_mm": self.boru_ic_cap_mm,
            "akis_hizi_ms": self.akis_hizi_ms,
            "reynolds": self.reynolds,
            "surtunme_faktoru": self.surtunme_faktoru,
            "surtunme_kaybi_mss": self.surtunme_kaybi_mss,
            "yerel_kayip_mss": self.yerel_kayip_mss,
            "toplam_kayip_mss": self.toplam_kayip_mss,
            "toplam_kayip_emniyetli_mss": self.toplam_kayip_emniyetli_mss,
            "ekipman_basinc_mss": self.ekipman_basinc_mss,
            "kot_farki_mss": self.kot_farki_mss,
            "gerekli_basinc_mss": self.gerekli_basinc_mss,
            "gerekli_basinc_bar": self.gerekli_basinc_bar,
            "hidrolik_guc_kw": self.hidrolik_guc_kw,
            "elektrik_guc_kw": self.elektrik_guc_kw,
            "pompa_tipi": self.pompa_tipi,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BahceSulamaSonucu":
        return cls(
            bitki_su_ihtiyaci_mm_gun=float(d.get("bitki_su_ihtiyaci_mm_gun", 0)),
            verim_faktoru=float(d.get("verim_faktoru", 0)),
            gunluk_brut_m3=float(d.get("gunluk_brut_m3", 0)),
            gunluk_net_m3=float(d.get("gunluk_net_m3", 0)),
            sistem_tasarim_debisi_m3h=float(d.get("sistem_tasarim_debisi_m3h", 0)),
            ekipman_debisi_m3h=float(d.get("ekipman_debisi_m3h", 0)),
            ekipman_es_zamanli_m3h=float(d.get("ekipman_es_zamanli_m3h", 0)),
            ekipman_basinc_bar=float(d.get("ekipman_basinc_bar", 0)),
            dizayn_debisi_m3h=float(d.get("dizayn_debisi_m3h", 0)),
            boru_ic_cap_mm=float(d.get("boru_ic_cap_mm", 0)),
            akis_hizi_ms=float(d.get("akis_hizi_ms", 0)),
            reynolds=float(d.get("reynolds", 0)),
            surtunme_faktoru=float(d.get("surtunme_faktoru", 0)),
            surtunme_kaybi_mss=float(d.get("surtunme_kaybi_mss", 0)),
            yerel_kayip_mss=float(d.get("yerel_kayip_mss", 0)),
            toplam_kayip_mss=float(d.get("toplam_kayip_mss", 0)),
            toplam_kayip_emniyetli_mss=float(d.get("toplam_kayip_emniyetli_mss", 0)),
            ekipman_basinc_mss=float(d.get("ekipman_basinc_mss", 0)),
            kot_farki_mss=float(d.get("kot_farki_mss", 0)),
            gerekli_basinc_mss=float(d.get("gerekli_basinc_mss", 0)),
            gerekli_basinc_bar=float(d.get("gerekli_basinc_bar", 0)),
            hidrolik_guc_kw=float(d.get("hidrolik_guc_kw", 0)),
            elektrik_guc_kw=float(d.get("elektrik_guc_kw", 0)),
            pompa_tipi=d.get("pompa_tipi", ""),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  4) GRİ SU GERİ KAZANIM — GİRDİ
# =====================================================================
@dataclass
class GriSuGirdi:
    """Gri su geri kazanım sistemi girdileri (EN 16941-2)."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Gri Su Sistemi"
    yapi_tipi: str = "Konut (standart)"
    kullanim_amaci: str = "Sulama"
    kisi_sayisi: int = 50
    daire_sayisi: int = 10
    armaturler: Dict[str, int] = field(default_factory=dict)
    gunluk_talep_litre: float = 3000.0
    depolama_suresi_gun: float = 1.0
    emniyet_yuzde: float = 20.0
    toplama_verim_yuzde: float = 85.0
    filtre_yuzey_yuku_mh: float = 7.0
    pompa_verim_yuzde: float = 60.0
    membran_basinc_mss: float = 20.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "yapi_tipi": self.yapi_tipi,
            "kullanim_amaci": self.kullanim_amaci,
            "kisi_sayisi": self.kisi_sayisi,
            "daire_sayisi": self.daire_sayisi,
            "armaturler": dict(self.armaturler),
            "gunluk_talep_litre": self.gunluk_talep_litre,
            "depolama_suresi_gun": self.depolama_suresi_gun,
            "emniyet_yuzde": self.emniyet_yuzde,
            "toplama_verim_yuzde": self.toplama_verim_yuzde,
            "filtre_yuzey_yuku_mh": self.filtre_yuzey_yuku_mh,
            "pompa_verim_yuzde": self.pompa_verim_yuzde,
            "membran_basinc_mss": self.membran_basinc_mss,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "GriSuGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Gri Su Sistemi"),
            yapi_tipi=d.get("yapi_tipi", "Konut (standart)"),
            kullanim_amaci=d.get("kullanim_amaci", "Sulama"),
            kisi_sayisi=int(d.get("kisi_sayisi", 50)),
            daire_sayisi=int(d.get("daire_sayisi", 10)),
            armaturler=dict(d.get("armaturler", {})),
            gunluk_talep_litre=float(d.get("gunluk_talep_litre", 3000)),
            depolama_suresi_gun=float(d.get("depolama_suresi_gun", 1)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 20)),
            toplama_verim_yuzde=float(d.get("toplama_verim_yuzde", 85)),
            filtre_yuzey_yuku_mh=float(d.get("filtre_yuzey_yuku_mh", 7)),
            pompa_verim_yuzde=float(d.get("pompa_verim_yuzde", 60)),
            membran_basinc_mss=float(d.get("membran_basinc_mss", 20)),
        )


# =====================================================================
#  4) GRİ SU GERİ KAZANIM — SONUÇ
# =====================================================================
@dataclass
class GriSuSonucu:
    """Gri su geri kazanım hesap sonuçları."""
    kisi_basi_uretim_l: float = 0.0
    kisi_bazli_arz_l: float = 0.0
    armatur_bazli_arz_l: float = 0.0
    toplam_arz_l: float = 0.0
    gunluk_talep_l: float = 0.0
    tasarim_kapasitesi_l: float = 0.0
    eszamanli_debi_ls: float = 0.0
    eszamanli_debi_m3h: float = 0.0
    filtre_alan_m2: float = 0.0
    filtre_cap_mm: float = 0.0
    depo_hacmi_l: float = 0.0
    depo_hacmi_m3: float = 0.0
    secilen_depo_m3: float = 0.0
    pompa_statik_mss: float = 0.0
    pompa_boru_kayip_mss: float = 0.0
    pompa_toplam_mss: float = 0.0
    pompa_hidrolik_kw: float = 0.0
    pompa_elektrik_kw: float = 0.0
    filtrasyon_tipi: str = ""
    dezenfeksiyon_tipi: str = ""
    kalite_seviyesi: str = ""
    yillik_tasarruf_m3: float = 0.0
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "kisi_basi_uretim_l": self.kisi_basi_uretim_l,
            "kisi_bazli_arz_l": self.kisi_bazli_arz_l,
            "armatur_bazli_arz_l": self.armatur_bazli_arz_l,
            "toplam_arz_l": self.toplam_arz_l,
            "gunluk_talep_l": self.gunluk_talep_l,
            "tasarim_kapasitesi_l": self.tasarim_kapasitesi_l,
            "eszamanli_debi_ls": self.eszamanli_debi_ls,
            "eszamanli_debi_m3h": self.eszamanli_debi_m3h,
            "filtre_alan_m2": self.filtre_alan_m2,
            "filtre_cap_mm": self.filtre_cap_mm,
            "depo_hacmi_l": self.depo_hacmi_l,
            "depo_hacmi_m3": self.depo_hacmi_m3,
            "secilen_depo_m3": self.secilen_depo_m3,
            "pompa_statik_mss": self.pompa_statik_mss,
            "pompa_boru_kayip_mss": self.pompa_boru_kayip_mss,
            "pompa_toplam_mss": self.pompa_toplam_mss,
            "pompa_hidrolik_kw": self.pompa_hidrolik_kw,
            "pompa_elektrik_kw": self.pompa_elektrik_kw,
            "filtrasyon_tipi": self.filtrasyon_tipi,
            "dezenfeksiyon_tipi": self.dezenfeksiyon_tipi,
            "kalite_seviyesi": self.kalite_seviyesi,
            "yillik_tasarruf_m3": self.yillik_tasarruf_m3,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "GriSuSonucu":
        return cls(
            kisi_basi_uretim_l=float(d.get("kisi_basi_uretim_l", 0)),
            kisi_bazli_arz_l=float(d.get("kisi_bazli_arz_l", 0)),
            armatur_bazli_arz_l=float(d.get("armatur_bazli_arz_l", 0)),
            toplam_arz_l=float(d.get("toplam_arz_l", 0)),
            gunluk_talep_l=float(d.get("gunluk_talep_l", 0)),
            tasarim_kapasitesi_l=float(d.get("tasarim_kapasitesi_l", 0)),
            eszamanli_debi_ls=float(d.get("eszamanli_debi_ls", 0)),
            eszamanli_debi_m3h=float(d.get("eszamanli_debi_m3h", 0)),
            filtre_alan_m2=float(d.get("filtre_alan_m2", 0)),
            filtre_cap_mm=float(d.get("filtre_cap_mm", 0)),
            depo_hacmi_l=float(d.get("depo_hacmi_l", 0)),
            depo_hacmi_m3=float(d.get("depo_hacmi_m3", 0)),
            secilen_depo_m3=float(d.get("secilen_depo_m3", 0)),
            pompa_statik_mss=float(d.get("pompa_statik_mss", 0)),
            pompa_boru_kayip_mss=float(d.get("pompa_boru_kayip_mss", 0)),
            pompa_toplam_mss=float(d.get("pompa_toplam_mss", 0)),
            pompa_hidrolik_kw=float(d.get("pompa_hidrolik_kw", 0)),
            pompa_elektrik_kw=float(d.get("pompa_elektrik_kw", 0)),
            filtrasyon_tipi=d.get("filtrasyon_tipi", ""),
            dezenfeksiyon_tipi=d.get("dezenfeksiyon_tipi", ""),
            kalite_seviyesi=d.get("kalite_seviyesi", ""),
            yillik_tasarruf_m3=float(d.get("yillik_tasarruf_m3", 0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  5) YAĞMUR İNİŞ BORULARI — GİRDİ
# =====================================================================
@dataclass
class YagmurInisGirdi:
    """Yağmur iniş boruları hesap girdileri (TS 2327 / TS EN 12056-3)."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Örnek Proje"
    cati_alani_m2: float = 500.0
    cati_tipi: str = "Eğimli Çatı (Kiremit)"
    akis_katsayisi_c: float = 0.95
    yagmur_frekans: str = "25 Yıllık (Tavsiye)"
    yagmur_siddeti_ls_m2: float = 0.050
    sistem_tipi: str = "Sifonsuz (Geleneksel)"
    bina_yukseklik_m: float = 15.0
    boru_uzunlugu_m: float = 20.0
    boru_malzemesi: str = "PVC (Plastik)"
    hasat_deposu_aktif: bool = False
    depolama_suresi_gun: float = 7.0
    sulama_alani_m2: float = 100.0
    yillik_yagis_mm: float = 800.0
    emniyet_yuzde: float = 15.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "cati_alani_m2": self.cati_alani_m2,
            "cati_tipi": self.cati_tipi,
            "akis_katsayisi_c": self.akis_katsayisi_c,
            "yagmur_frekans": self.yagmur_frekans,
            "yagmur_siddeti_ls_m2": self.yagmur_siddeti_ls_m2,
            "sistem_tipi": self.sistem_tipi,
            "bina_yukseklik_m": self.bina_yukseklik_m,
            "boru_uzunlugu_m": self.boru_uzunlugu_m,
            "boru_malzemesi": self.boru_malzemesi,
            "hasat_deposu_aktif": self.hasat_deposu_aktif,
            "depolama_suresi_gun": self.depolama_suresi_gun,
            "sulama_alani_m2": self.sulama_alani_m2,
            "yillik_yagis_mm": self.yillik_yagis_mm,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "YagmurInisGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Örnek Proje"),
            cati_alani_m2=float(d.get("cati_alani_m2", 500)),
            cati_tipi=d.get("cati_tipi", "Eğimli Çatı (Kiremit)"),
            akis_katsayisi_c=float(d.get("akis_katsayisi_c", 0.95)),
            yagmur_frekans=d.get("yagmur_frekans", "25 Yıllık (Tavsiye)"),
            yagmur_siddeti_ls_m2=float(d.get("yagmur_siddeti_ls_m2", 0.050)),
            sistem_tipi=d.get("sistem_tipi", "Sifonsuz (Geleneksel)"),
            bina_yukseklik_m=float(d.get("bina_yukseklik_m", 15)),
            boru_uzunlugu_m=float(d.get("boru_uzunlugu_m", 20)),
            boru_malzemesi=d.get("boru_malzemesi", "PVC (Plastik)"),
            hasat_deposu_aktif=bool(d.get("hasat_deposu_aktif", False)),
            depolama_suresi_gun=float(d.get("depolama_suresi_gun", 7)),
            sulama_alani_m2=float(d.get("sulama_alani_m2", 100)),
            yillik_yagis_mm=float(d.get("yillik_yagis_mm", 800)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 15)),
        )


# =====================================================================
#  5) YAĞMUR İNİŞ BORULARI — SONUÇ
# =====================================================================
@dataclass
class YagmurInisSonucu:
    """Yağmur iniş boruları hesap sonuçları."""
    tasarim_debisi_ls: float = 0.0
    tasarim_debisi_m3h: float = 0.0
    hesaplanan_cap_mm: float = 0.0
    secilen_dn: str = ""
    secilen_ic_cap_mm: float = 0.0
    gercek_hiz_ms: float = 0.0
    max_hiz_ms: float = 0.0
    reynolds: float = 0.0
    surtunme_faktoru: float = 0.0
    surtunme_kaybi_mss: float = 0.0
    toplam_kayip_mss: float = 0.0
    inis_boru_sayisi: int = 1
    hat_basi_maks_alan_m2: float = 150.0
    oluk_genislik_mm: int = 100
    oluk_yukseklik_mm: int = 80
    hasat_yillik_potansiyel_m3: float = 0.0
    hasat_gunluk_talep_m3: float = 0.0
    hasat_depo_hacmi_m3: float = 0.0
    hasat_secilen_depo_m3: int = 0
    hiz_uygun: bool = False
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "tasarim_debisi_ls": self.tasarim_debisi_ls,
            "tasarim_debisi_m3h": self.tasarim_debisi_m3h,
            "hesaplanan_cap_mm": self.hesaplanan_cap_mm,
            "secilen_dn": self.secilen_dn,
            "secilen_ic_cap_mm": self.secilen_ic_cap_mm,
            "gercek_hiz_ms": self.gercek_hiz_ms,
            "max_hiz_ms": self.max_hiz_ms,
            "reynolds": self.reynolds,
            "surtunme_faktoru": self.surtunme_faktoru,
            "surtunme_kaybi_mss": self.surtunme_kaybi_mss,
            "toplam_kayip_mss": self.toplam_kayip_mss,
            "inis_boru_sayisi": self.inis_boru_sayisi,
            "hat_basi_maks_alan_m2": self.hat_basi_maks_alan_m2,
            "oluk_genislik_mm": self.oluk_genislik_mm,
            "oluk_yukseklik_mm": self.oluk_yukseklik_mm,
            "hasat_yillik_potansiyel_m3": self.hasat_yillik_potansiyel_m3,
            "hasat_gunluk_talep_m3": self.hasat_gunluk_talep_m3,
            "hasat_depo_hacmi_m3": self.hasat_depo_hacmi_m3,
            "hasat_secilen_depo_m3": self.hasat_secilen_depo_m3,
            "hiz_uygun": self.hiz_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "YagmurInisSonucu":
        return cls(
            tasarim_debisi_ls=float(d.get("tasarim_debisi_ls", 0)),
            tasarim_debisi_m3h=float(d.get("tasarim_debisi_m3h", 0)),
            hesaplanan_cap_mm=float(d.get("hesaplanan_cap_mm", 0)),
            secilen_dn=d.get("secilen_dn", ""),
            secilen_ic_cap_mm=float(d.get("secilen_ic_cap_mm", 0)),
            gercek_hiz_ms=float(d.get("gercek_hiz_ms", 0)),
            max_hiz_ms=float(d.get("max_hiz_ms", 0)),
            reynolds=float(d.get("reynolds", 0)),
            surtunme_faktoru=float(d.get("surtunme_faktoru", 0)),
            surtunme_kaybi_mss=float(d.get("surtunme_kaybi_mss", 0)),
            toplam_kayip_mss=float(d.get("toplam_kayip_mss", 0)),
            inis_boru_sayisi=int(d.get("inis_boru_sayisi", 1)),
            hat_basi_maks_alan_m2=float(d.get("hat_basi_maks_alan_m2", 150)),
            oluk_genislik_mm=int(d.get("oluk_genislik_mm", 100)),
            oluk_yukseklik_mm=int(d.get("oluk_yukseklik_mm", 80)),
            hasat_yillik_potansiyel_m3=float(d.get("hasat_yillik_potansiyel_m3", 0)),
            hasat_gunluk_talep_m3=float(d.get("hasat_gunluk_talep_m3", 0)),
            hasat_depo_hacmi_m3=float(d.get("hasat_depo_hacmi_m3", 0)),
            hasat_secilen_depo_m3=int(d.get("hasat_secilen_depo_m3", 0)),
            hiz_uygun=bool(d.get("hiz_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  6) YAĞMUR SUYU HASADI — GİRDİ
# =====================================================================
@dataclass
class YagmurHasatGirdi:
    """Yağmur suyu hasadı hesap girdileri (DIN 1986-100)."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Sürdürülebilir Yağmur Hasadı Projesi"
    cati_alani_m2: float = 500.0
    cati_tipi: str = "Eğimli Çatı (Kiremit)"
    akis_katsayisi_c: float = 0.95
    yillik_yagis_mm: float = 800.0
    pik_yagis_r55_ls_m2: float = 0.030
    sulama_alani_m2: float = 100.0
    sulama_miktar_l_m2_gun: float = 3.0
    emniyet_yuzde: float = 15.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "cati_alani_m2": self.cati_alani_m2,
            "cati_tipi": self.cati_tipi,
            "akis_katsayisi_c": self.akis_katsayisi_c,
            "yillik_yagis_mm": self.yillik_yagis_mm,
            "pik_yagis_r55_ls_m2": self.pik_yagis_r55_ls_m2,
            "sulama_alani_m2": self.sulama_alani_m2,
            "sulama_miktar_l_m2_gun": self.sulama_miktar_l_m2_gun,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "YagmurHasatGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Sürdürülebilir Yağmur Hasadı Projesi"),
            cati_alani_m2=float(d.get("cati_alani_m2", 500)),
            cati_tipi=d.get("cati_tipi", "Eğimli Çatı (Kiremit)"),
            akis_katsayisi_c=float(d.get("akis_katsayisi_c", 0.95)),
            yillik_yagis_mm=float(d.get("yillik_yagis_mm", 800)),
            pik_yagis_r55_ls_m2=float(d.get("pik_yagis_r55_ls_m2", 0.030)),
            sulama_alani_m2=float(d.get("sulama_alani_m2", 100)),
            sulama_miktar_l_m2_gun=float(d.get("sulama_miktar_l_m2_gun", 3.0)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 15)),
        )


# =====================================================================
#  6) YAĞMUR SUYU HASADI — SONUÇ
# =====================================================================
@dataclass
class YagmurHasatSonucu:
    """Yağmur suyu hasadı hesap sonuçları."""
    yillik_potansiyel_m3: float = 0.0
    sulama_gunluk_m3: float = 0.0
    min_kumulatif_fark_m3: float = 0.0
    aylik_arzlar_m3: List[float] = field(default_factory=list)
    aylik_talepler_m3: List[float] = field(default_factory=list)
    depo_hacmi_ideal_m3: float = 0.0
    depo_hacmi_emniyetli_m3: float = 0.0
    secilen_depo_m3: float = 0.0
    pik_drenaj_debisi_ls: float = 0.0
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "yillik_potansiyel_m3": self.yillik_potansiyel_m3,
            "sulama_gunluk_m3": self.sulama_gunluk_m3,
            "min_kumulatif_fark_m3": self.min_kumulatif_fark_m3,
            "aylik_arzlar_m3": list(self.aylik_arzlar_m3),
            "aylik_talepler_m3": list(self.aylik_talepler_m3),
            "depo_hacmi_ideal_m3": self.depo_hacmi_ideal_m3,
            "depo_hacmi_emniyetli_m3": self.depo_hacmi_emniyetli_m3,
            "secilen_depo_m3": self.secilen_depo_m3,
            "pik_drenaj_debisi_ls": self.pik_drenaj_debisi_ls,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "YagmurHasatSonucu":
        return cls(
            yillik_potansiyel_m3=float(d.get("yillik_potansiyel_m3", 0)),
            sulama_gunluk_m3=float(d.get("sulama_gunluk_m3", 0)),
            min_kumulatif_fark_m3=float(d.get("min_kumulatif_fark_m3", 0)),
            aylik_arzlar_m3=list(d.get("aylik_arzlar_m3", [])),
            aylik_talepler_m3=list(d.get("aylik_talepler_m3", [])),
            depo_hacmi_ideal_m3=float(d.get("depo_hacmi_ideal_m3", 0)),
            depo_hacmi_emniyetli_m3=float(d.get("depo_hacmi_emniyetli_m3", 0)),
            secilen_depo_m3=float(d.get("secilen_depo_m3", 0)),
            pik_drenaj_debisi_ls=float(d.get("pik_drenaj_debisi_ls", 0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  7) HİDROFOR (MERKEZİ KULLANMA SUYU) — GİRDİ
# =====================================================================
@dataclass
class HidroforGirdi:
    """Hidrofor hesap girdileri (TS 1252 / DIN 1988-5)."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Hidrofor Sistemi"
    kullanim_tipi: str = "Konut"
    bina_yukseklik_m: float = 20.0
    daire_sayisi: int = 10
    kat_sayisi: int = 5
    kisi_sayisi_daire: int = 4
    eszaman_konut: float = 0.5
    calisan_sayisi_ticari: int = 20
    ziyaretci_sayisi: int = 50
    wc_adet: int = 10
    dus_adet: int = 5
    eszaman_ticari: float = 0.4
    calisan_sayisi_end: int = 30
    uretim_hatti: int = 4
    musluk_adet: int = 15
    eszaman_end: float = 0.6
    boru_dn: str = "DN50"
    boru_malzemesi: str = "PPRC / Plastik (ε = 0.007 mm)"
    boru_uzunlugu_m: float = 50.0
    dirsek_adet: int = 5
    vana_adet: int = 3
    emniyet_yuzde: float = 10.0
    pompa_verim_yuzde: float = 60.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "kullanim_tipi": self.kullanim_tipi,
            "bina_yukseklik_m": self.bina_yukseklik_m,
            "daire_sayisi": self.daire_sayisi,
            "kat_sayisi": self.kat_sayisi,
            "kisi_sayisi_daire": self.kisi_sayisi_daire,
            "eszaman_konut": self.eszaman_konut,
            "calisan_sayisi_ticari": self.calisan_sayisi_ticari,
            "ziyaretci_sayisi": self.ziyaretci_sayisi,
            "wc_adet": self.wc_adet,
            "dus_adet": self.dus_adet,
            "eszaman_ticari": self.eszaman_ticari,
            "calisan_sayisi_end": self.calisan_sayisi_end,
            "uretim_hatti": self.uretim_hatti,
            "musluk_adet": self.musluk_adet,
            "eszaman_end": self.eszaman_end,
            "boru_dn": self.boru_dn,
            "boru_malzemesi": self.boru_malzemesi,
            "boru_uzunlugu_m": self.boru_uzunlugu_m,
            "dirsek_adet": self.dirsek_adet,
            "vana_adet": self.vana_adet,
            "emniyet_yuzde": self.emniyet_yuzde,
            "pompa_verim_yuzde": self.pompa_verim_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HidroforGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Hidrofor Sistemi"),
            kullanim_tipi=d.get("kullanim_tipi", "Konut"),
            bina_yukseklik_m=float(d.get("bina_yukseklik_m", 20)),
            daire_sayisi=int(d.get("daire_sayisi", 10)),
            kat_sayisi=int(d.get("kat_sayisi", 5)),
            kisi_sayisi_daire=int(d.get("kisi_sayisi_daire", 4)),
            eszaman_konut=float(d.get("eszaman_konut", 0.5)),
            calisan_sayisi_ticari=int(d.get("calisan_sayisi_ticari", 20)),
            ziyaretci_sayisi=int(d.get("ziyaretci_sayisi", 50)),
            wc_adet=int(d.get("wc_adet", 10)),
            dus_adet=int(d.get("dus_adet", 5)),
            eszaman_ticari=float(d.get("eszaman_ticari", 0.4)),
            calisan_sayisi_end=int(d.get("calisan_sayisi_end", 30)),
            uretim_hatti=int(d.get("uretim_hatti", 4)),
            musluk_adet=int(d.get("musluk_adet", 15)),
            eszaman_end=float(d.get("eszaman_end", 0.6)),
            boru_dn=d.get("boru_dn", "DN50"),
            boru_malzemesi=d.get("boru_malzemesi", "PPRC / Plastik (ε = 0.007 mm)"),
            boru_uzunlugu_m=float(d.get("boru_uzunlugu_m", 50)),
            dirsek_adet=int(d.get("dirsek_adet", 5)),
            vana_adet=int(d.get("vana_adet", 3)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10)),
            pompa_verim_yuzde=float(d.get("pompa_verim_yuzde", 60)),
        )


# =====================================================================
#  7) HİDROFOR (MERKEZİ KULLANMA SUYU) — SONUÇ
# =====================================================================
@dataclass
class HidroforSonucu:
    """Hidrofor hesap sonuçları."""
    gunluk_ihtiyac_l: float = 0.0
    eszaman_faktoru: float = 0.0
    eszamanli_debi_ls: float = 0.0
    eszamanli_debi_m3h: float = 0.0
    boru_ic_cap_mm: float = 0.0
    akis_hizi_ms: float = 0.0
    reynolds: float = 0.0
    surtunme_faktoru: float = 0.0
    surtunme_kaybi_mss: float = 0.0
    yerel_kayip_mss: float = 0.0
    toplam_kayip_mss: float = 0.0
    statik_basinc_mss: float = 0.0
    lans_basinc_mss: float = 15.0
    gerekli_basinc_mss: float = 0.0
    gerekli_basinc_bar: float = 0.0
    hidrolik_guc_kw: float = 0.0
    elektrik_guc_kw: float = 0.0
    tank_alt_basinc_bar: float = 0.0
    tank_ust_basinc_bar: float = 0.0
    tank_teorik_litre: float = 0.0
    secilen_tank_litre: int = 0
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "gunluk_ihtiyac_l": self.gunluk_ihtiyac_l,
            "eszaman_faktoru": self.eszaman_faktoru,
            "eszamanli_debi_ls": self.eszamanli_debi_ls,
            "eszamanli_debi_m3h": self.eszamanli_debi_m3h,
            "boru_ic_cap_mm": self.boru_ic_cap_mm,
            "akis_hizi_ms": self.akis_hizi_ms,
            "reynolds": self.reynolds,
            "surtunme_faktoru": self.surtunme_faktoru,
            "surtunme_kaybi_mss": self.surtunme_kaybi_mss,
            "yerel_kayip_mss": self.yerel_kayip_mss,
            "toplam_kayip_mss": self.toplam_kayip_mss,
            "statik_basinc_mss": self.statik_basinc_mss,
            "lans_basinc_mss": self.lans_basinc_mss,
            "gerekli_basinc_mss": self.gerekli_basinc_mss,
            "gerekli_basinc_bar": self.gerekli_basinc_bar,
            "hidrolik_guc_kw": self.hidrolik_guc_kw,
            "elektrik_guc_kw": self.elektrik_guc_kw,
            "tank_alt_basinc_bar": self.tank_alt_basinc_bar,
            "tank_ust_basinc_bar": self.tank_ust_basinc_bar,
            "tank_teorik_litre": self.tank_teorik_litre,
            "secilen_tank_litre": self.secilen_tank_litre,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HidroforSonucu":
        return cls(
            gunluk_ihtiyac_l=float(d.get("gunluk_ihtiyac_l", 0)),
            eszaman_faktoru=float(d.get("eszaman_faktoru", 0)),
            eszamanli_debi_ls=float(d.get("eszamanli_debi_ls", 0)),
            eszamanli_debi_m3h=float(d.get("eszamanli_debi_m3h", 0)),
            boru_ic_cap_mm=float(d.get("boru_ic_cap_mm", 0)),
            akis_hizi_ms=float(d.get("akis_hizi_ms", 0)),
            reynolds=float(d.get("reynolds", 0)),
            surtunme_faktoru=float(d.get("surtunme_faktoru", 0)),
            surtunme_kaybi_mss=float(d.get("surtunme_kaybi_mss", 0)),
            yerel_kayip_mss=float(d.get("yerel_kayip_mss", 0)),
            toplam_kayip_mss=float(d.get("toplam_kayip_mss", 0)),
            statik_basinc_mss=float(d.get("statik_basinc_mss", 0)),
            lans_basinc_mss=float(d.get("lans_basinc_mss", 15)),
            gerekli_basinc_mss=float(d.get("gerekli_basinc_mss", 0)),
            gerekli_basinc_bar=float(d.get("gerekli_basinc_bar", 0)),
            hidrolik_guc_kw=float(d.get("hidrolik_guc_kw", 0)),
            elektrik_guc_kw=float(d.get("elektrik_guc_kw", 0)),
            tank_alt_basinc_bar=float(d.get("tank_alt_basinc_bar", 0)),
            tank_ust_basinc_bar=float(d.get("tank_ust_basinc_bar", 0)),
            tank_teorik_litre=float(d.get("tank_teorik_litre", 0)),
            secilen_tank_litre=int(d.get("secilen_tank_litre", 0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  8) PİS SU TESİSATI — GİRDİ
# =====================================================================
@dataclass
class PisSuGirdi:
    """Pis su tesisatı hesap girdileri (TS EN 12056-2)."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Pis Su Tesisatı Projesi"
    yapi_tipi: str = "Konut"
    boru_malzemesi: str = "PVC"
    havalandirma_tipi: str = "Havalandırmasız"
    armaturler: Dict[str, int] = field(default_factory=dict)
    eszaman: float = 0.5
    boru_uzunlugu_m: float = 15.0
    egim_yuzde: float = 2.0
    dirsek_adet: int = 3
    tbag_adet: int = 2
    reduksiyon_adet: int = 1
    emniyet_yuzde: float = 10.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "yapi_tipi": self.yapi_tipi,
            "boru_malzemesi": self.boru_malzemesi,
            "havalandirma_tipi": self.havalandirma_tipi,
            "armaturler": dict(self.armaturler),
            "eszaman": self.eszaman,
            "boru_uzunlugu_m": self.boru_uzunlugu_m,
            "egim_yuzde": self.egim_yuzde,
            "dirsek_adet": self.dirsek_adet,
            "tbag_adet": self.tbag_adet,
            "reduksiyon_adet": self.reduksiyon_adet,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "PisSuGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Pis Su Tesisatı Projesi"),
            yapi_tipi=d.get("yapi_tipi", "Konut"),
            boru_malzemesi=d.get("boru_malzemesi", "PVC"),
            havalandirma_tipi=d.get("havalandirma_tipi", "Havalandırmasız"),
            armaturler=dict(d.get("armaturler", {})),
            eszaman=float(d.get("eszaman", 0.5)),
            boru_uzunlugu_m=float(d.get("boru_uzunlugu_m", 15)),
            egim_yuzde=float(d.get("egim_yuzde", 2.0)),
            dirsek_adet=int(d.get("dirsek_adet", 3)),
            tbag_adet=int(d.get("tbag_adet", 2)),
            reduksiyon_adet=int(d.get("reduksiyon_adet", 1)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10)),
        )


# =====================================================================
#  8) PİS SU TESİSATI — SONUÇ
# =====================================================================
@dataclass
class PisSuSonucu:
    """Pis su tesisatı hesap sonuçları."""
    armatur_detay: List[Dict[str, Any]] = field(default_factory=list)
    toplam_du_ls: float = 0.0
    eszamanli_debi_ls: float = 0.0
    eszamanli_debi_m3h: float = 0.0
    hesaplanan_cap_mm: float = 0.0
    secilen_dn: int = 0
    secilen_ic_cap_mm: float = 0.0
    A_tam_m2: float = 0.0
    R_tam_m: float = 0.0
    Q_tam_m3s: float = 0.0
    q_orani: float = 0.0
    theta_rad: float = 0.0
    A_kismi_m2: float = 0.0
    R_kismi_m: float = 0.0
    h_val_m: float = 0.0
    d_orani: float = 0.0
    v_kismi_ms: float = 0.0
    surtunme_kaybi_mss: float = 0.0
    yerel_kayip_mss: float = 0.0
    toplam_kayip_mss: float = 0.0
    toplam_kayip_emniyetli_mss: float = 0.0
    max_hd_limiti: float = 0.5
    hiz_uygun: bool = False
    doluluk_uygun: bool = False
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "armatur_detay": [dict(a) for a in self.armatur_detay],
            "toplam_du_ls": self.toplam_du_ls,
            "eszamanli_debi_ls": self.eszamanli_debi_ls,
            "eszamanli_debi_m3h": self.eszamanli_debi_m3h,
            "hesaplanan_cap_mm": self.hesaplanan_cap_mm,
            "secilen_dn": self.secilen_dn,
            "secilen_ic_cap_mm": self.secilen_ic_cap_mm,
            "A_tam_m2": self.A_tam_m2,
            "R_tam_m": self.R_tam_m,
            "Q_tam_m3s": self.Q_tam_m3s,
            "q_orani": self.q_orani,
            "theta_rad": self.theta_rad,
            "A_kismi_m2": self.A_kismi_m2,
            "R_kismi_m": self.R_kismi_m,
            "h_val_m": self.h_val_m,
            "d_orani": self.d_orani,
            "v_kismi_ms": self.v_kismi_ms,
            "surtunme_kaybi_mss": self.surtunme_kaybi_mss,
            "yerel_kayip_mss": self.yerel_kayip_mss,
            "toplam_kayip_mss": self.toplam_kayip_mss,
            "toplam_kayip_emniyetli_mss": self.toplam_kayip_emniyetli_mss,
            "max_hd_limiti": self.max_hd_limiti,
            "hiz_uygun": self.hiz_uygun,
            "doluluk_uygun": self.doluluk_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "PisSuSonucu":
        return cls(
            armatur_detay=list(d.get("armatur_detay", [])),
            toplam_du_ls=float(d.get("toplam_du_ls", 0)),
            eszamanli_debi_ls=float(d.get("eszamanli_debi_ls", 0)),
            eszamanli_debi_m3h=float(d.get("eszamanli_debi_m3h", 0)),
            hesaplanan_cap_mm=float(d.get("hesaplanan_cap_mm", 0)),
            secilen_dn=int(d.get("secilen_dn", 0)),
            secilen_ic_cap_mm=float(d.get("secilen_ic_cap_mm", 0)),
            A_tam_m2=float(d.get("A_tam_m2", 0)),
            R_tam_m=float(d.get("R_tam_m", 0)),
            Q_tam_m3s=float(d.get("Q_tam_m3s", 0)),
            q_orani=float(d.get("q_orani", 0)),
            theta_rad=float(d.get("theta_rad", 0)),
            A_kismi_m2=float(d.get("A_kismi_m2", 0)),
            R_kismi_m=float(d.get("R_kismi_m", 0)),
            h_val_m=float(d.get("h_val_m", 0)),
            d_orani=float(d.get("d_orani", 0)),
            v_kismi_ms=float(d.get("v_kismi_ms", 0)),
            surtunme_kaybi_mss=float(d.get("surtunme_kaybi_mss", 0)),
            yerel_kayip_mss=float(d.get("yerel_kayip_mss", 0)),
            toplam_kayip_mss=float(d.get("toplam_kayip_mss", 0)),
            toplam_kayip_emniyetli_mss=float(d.get("toplam_kayip_emniyetli_mss", 0)),
            max_hd_limiti=float(d.get("max_hd_limiti", 0.5)),
            hiz_uygun=bool(d.get("hiz_uygun", False)),
            doluluk_uygun=bool(d.get("doluluk_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  9) SU DEPOSU — GİRDİ
# =====================================================================
@dataclass
class SuDeposuGirdi:
    """Su deposu hesap girdileri."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Su Deposu"
    depo_tipi: str = "Kullanım Suyu Deposu"
    malzeme: str = "Modüler (Panel)"
    gunluk_ihtiyac_m3: float = 10.0
    depolama_gun: float = 2.0
    uzunluk_m: float = 4.0
    genislik_m: float = 3.0
    yukseklik_m: float = 2.5
    kot_besleme_cm: float = 30.0
    kot_bosaltma_cm: float = 10.0
    kot_tasma_cm: float = 235.0
    kot_emis_cm: float = 50.0
    kot_seviye_cm: float = 220.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "depo_tipi": self.depo_tipi,
            "malzeme": self.malzeme,
            "gunluk_ihtiyac_m3": self.gunluk_ihtiyac_m3,
            "depolama_gun": self.depolama_gun,
            "uzunluk_m": self.uzunluk_m,
            "genislik_m": self.genislik_m,
            "yukseklik_m": self.yukseklik_m,
            "kot_besleme_cm": self.kot_besleme_cm,
            "kot_bosaltma_cm": self.kot_bosaltma_cm,
            "kot_tasma_cm": self.kot_tasma_cm,
            "kot_emis_cm": self.kot_emis_cm,
            "kot_seviye_cm": self.kot_seviye_cm,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "SuDeposuGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Su Deposu"),
            depo_tipi=d.get("depo_tipi", "Kullanım Suyu Deposu"),
            malzeme=d.get("malzeme", "Modüler (Panel)"),
            gunluk_ihtiyac_m3=float(d.get("gunluk_ihtiyac_m3", 10)),
            depolama_gun=float(d.get("depolama_gun", 2)),
            uzunluk_m=float(d.get("uzunluk_m", 4)),
            genislik_m=float(d.get("genislik_m", 3)),
            yukseklik_m=float(d.get("yukseklik_m", 2.5)),
            kot_besleme_cm=float(d.get("kot_besleme_cm", 30)),
            kot_bosaltma_cm=float(d.get("kot_bosaltma_cm", 10)),
            kot_tasma_cm=float(d.get("kot_tasma_cm", 235)),
            kot_emis_cm=float(d.get("kot_emis_cm", 50)),
            kot_seviye_cm=float(d.get("kot_seviye_cm", 220)),
        )


# =====================================================================
#  9) SU DEPOSU — SONUÇ
# =====================================================================
@dataclass
class SuDeposuSonucu:
    """Su deposu hesap sonuçları."""
    hedef_hacim_m3: float = 0.0
    geometrik_hacim_m3: float = 0.0
    hacim_fark_yuzde: float = 0.0
    oto_uzunluk_m: float = 0.0
    oto_genislik_m: float = 0.0
    oto_yukseklik_m: float = 0.0
    su_yuksekligi_cm: float = 0.0
    kullanilabilir_hacim_m3: float = 0.0
    hacim_uygun: bool = False
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "hedef_hacim_m3": self.hedef_hacim_m3,
            "geometrik_hacim_m3": self.geometrik_hacim_m3,
            "hacim_fark_yuzde": self.hacim_fark_yuzde,
            "oto_uzunluk_m": self.oto_uzunluk_m,
            "oto_genislik_m": self.oto_genislik_m,
            "oto_yukseklik_m": self.oto_yukseklik_m,
            "su_yuksekligi_cm": self.su_yuksekligi_cm,
            "kullanilabilir_hacim_m3": self.kullanilabilir_hacim_m3,
            "hacim_uygun": self.hacim_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "SuDeposuSonucu":
        return cls(
            hedef_hacim_m3=float(d.get("hedef_hacim_m3", 0)),
            geometrik_hacim_m3=float(d.get("geometrik_hacim_m3", 0)),
            hacim_fark_yuzde=float(d.get("hacim_fark_yuzde", 0)),
            oto_uzunluk_m=float(d.get("oto_uzunluk_m", 0)),
            oto_genislik_m=float(d.get("oto_genislik_m", 0)),
            oto_yukseklik_m=float(d.get("oto_yukseklik_m", 0)),
            su_yuksekligi_cm=float(d.get("su_yuksekligi_cm", 0)),
            kullanilabilir_hacim_m3=float(d.get("kullanilabilir_hacim_m3", 0)),
            hacim_uygun=bool(d.get("hacim_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  PROJE — TÜM MODÜLLERİ BİR ARADA (EN SONDA)
# =====================================================================
@dataclass
class SihhiProjesi:
    """Bir projeye ait tüm sıhhi tesisat sistemleri."""
    proje_adi: str = "Sıhhi Tesisat Projesi"

    # 1) Temiz su boru çapı
    temiz_su: Optional[TemizSuBoruGirdi] = None
    temiz_su_sonuc: Optional[TemizSuBoruSonucu] = None

    # 2) Sıcak su sirkülasyon
    sicak_su: Optional[SicakSuSirkulasyonGirdi] = None
    sicak_su_sonuc: Optional[SicakSuSirkulasyonSonucu] = None

    # 3) Bahçe sulama
    bahce_sulama: Optional[BahceSulamaGirdi] = None
    bahce_sulama_sonuc: Optional[BahceSulamaSonucu] = None

    # 4) Gri su
    gri_su: Optional[GriSuGirdi] = None
    gri_su_sonuc: Optional[GriSuSonucu] = None

    # 5) Yağmur iniş
    yagmur_inis: Optional[YagmurInisGirdi] = None
    yagmur_inis_sonuc: Optional[YagmurInisSonucu] = None

    # 6) Yağmur hasadı
    yagmur_hasat: Optional[YagmurHasatGirdi] = None
    yagmur_hasat_sonuc: Optional[YagmurHasatSonucu] = None

    # 7) Hidrofor
    hidrofor: Optional[HidroforGirdi] = None
    hidrofor_sonuc: Optional[HidroforSonucu] = None

    # 8) Pis su
    pis_su: Optional[PisSuGirdi] = None
    pis_su_sonuc: Optional[PisSuSonucu] = None

    # 9) Su deposu
    su_deposu: Optional[SuDeposuGirdi] = None
    su_deposu_sonuc: Optional[SuDeposuSonucu] = None

    def to_dict(self) -> dict:
        return {
            "proje_adi": self.proje_adi,
            "temiz_su": self.temiz_su.to_dict() if self.temiz_su else None,
            "temiz_su_sonuc": self.temiz_su_sonuc.to_dict() if self.temiz_su_sonuc else None,
            "sicak_su": self.sicak_su.to_dict() if self.sicak_su else None,
            "sicak_su_sonuc": self.sicak_su_sonuc.to_dict() if self.sicak_su_sonuc else None,
            "bahce_sulama": self.bahce_sulama.to_dict() if self.bahce_sulama else None,
            "bahce_sulama_sonuc": self.bahce_sulama_sonuc.to_dict() if self.bahce_sulama_sonuc else None,
            "gri_su": self.gri_su.to_dict() if self.gri_su else None,
            "gri_su_sonuc": self.gri_su_sonuc.to_dict() if self.gri_su_sonuc else None,
            "yagmur_inis": self.yagmur_inis.to_dict() if self.yagmur_inis else None,
            "yagmur_inis_sonuc": self.yagmur_inis_sonuc.to_dict() if self.yagmur_inis_sonuc else None,
            "yagmur_hasat": self.yagmur_hasat.to_dict() if self.yagmur_hasat else None,
            "yagmur_hasat_sonuc": self.yagmur_hasat_sonuc.to_dict() if self.yagmur_hasat_sonuc else None,
            "hidrofor": self.hidrofor.to_dict() if self.hidrofor else None,
            "hidrofor_sonuc": self.hidrofor_sonuc.to_dict() if self.hidrofor_sonuc else None,
            "pis_su": self.pis_su.to_dict() if self.pis_su else None,
            "pis_su_sonuc": self.pis_su_sonuc.to_dict() if self.pis_su_sonuc else None,
            "su_deposu": self.su_deposu.to_dict() if self.su_deposu else None,
            "su_deposu_sonuc": self.su_deposu_sonuc.to_dict() if self.su_deposu_sonuc else None,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "SihhiProjesi":
        p = cls(proje_adi=d.get("proje_adi", "Sıhhi Tesisat Projesi"))
        if d.get("temiz_su"): p.temiz_su = TemizSuBoruGirdi.from_dict(d["temiz_su"])
        if d.get("temiz_su_sonuc"): p.temiz_su_sonuc = TemizSuBoruSonucu.from_dict(d["temiz_su_sonuc"])
        if d.get("sicak_su"): p.sicak_su = SicakSuSirkulasyonGirdi.from_dict(d["sicak_su"])
        if d.get("sicak_su_sonuc"): p.sicak_su_sonuc = SicakSuSirkulasyonSonucu.from_dict(d["sicak_su_sonuc"])
        if d.get("bahce_sulama"): p.bahce_sulama = BahceSulamaGirdi.from_dict(d["bahce_sulama"])
        if d.get("bahce_sulama_sonuc"): p.bahce_sulama_sonuc = BahceSulamaSonucu.from_dict(d["bahce_sulama_sonuc"])
        if d.get("gri_su"): p.gri_su = GriSuGirdi.from_dict(d["gri_su"])
        if d.get("gri_su_sonuc"): p.gri_su_sonuc = GriSuSonucu.from_dict(d["gri_su_sonuc"])
        if d.get("yagmur_inis"): p.yagmur_inis = YagmurInisGirdi.from_dict(d["yagmur_inis"])
        if d.get("yagmur_inis_sonuc"): p.yagmur_inis_sonuc = YagmurInisSonucu.from_dict(d["yagmur_inis_sonuc"])
        if d.get("yagmur_hasat"): p.yagmur_hasat = YagmurHasatGirdi.from_dict(d["yagmur_hasat"])
        if d.get("yagmur_hasat_sonuc"): p.yagmur_hasat_sonuc = YagmurHasatSonucu.from_dict(d["yagmur_hasat_sonuc"])
        if d.get("hidrofor"): p.hidrofor = HidroforGirdi.from_dict(d["hidrofor"])
        if d.get("hidrofor_sonuc"): p.hidrofor_sonuc = HidroforSonucu.from_dict(d["hidrofor_sonuc"])
        if d.get("pis_su"): p.pis_su = PisSuGirdi.from_dict(d["pis_su"])
        if d.get("pis_su_sonuc"): p.pis_su_sonuc = PisSuSonucu.from_dict(d["pis_su_sonuc"])
        if d.get("su_deposu"): p.su_deposu = SuDeposuGirdi.from_dict(d["su_deposu"])
        if d.get("su_deposu_sonuc"): p.su_deposu_sonuc = SuDeposuSonucu.from_dict(d["su_deposu_sonuc"])
        return p