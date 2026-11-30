# core/models/buhar.py
"""
Buhar sistemleri veri modelleri.

5 alt-modül için GİRDİ ve SONUÇ dataclass'ları:
  1) Buhar kazanı
  2) Buhar hattı boru çapı
  3) Buhar boru yalıtımı
  4) Buhar kullanım ekipmanı
  5) Kondens tankı ve pompa

Kurallar:
  * Her dataclass saf veri taşıyıcı
  * Hesap YOK (hesap core/engines/buhar_motoru.py'de)
  * to_dict / from_dict destekli
"""

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


# =====================================================================
#  1) BUHAR KAZANI — GİRDİ
# =====================================================================
@dataclass
class BuharKazanGirdi:
    """Buhar kazanı hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Buhar Kazanı Seçimi"

    # Tasarım
    kazan_tipi: str = "Duman Borulu (Fire-tube)"
    yakit_tipi: str = "Doğalgaz"
    buhar_debisi_kg_h: float = 1000.0
    buhar_basinc_bar: float = 10.0
    buhar_sicaklik_c: float = 184.0
    besleme_su_sicaklik_c: float = 85.0
    verim_yuzde: float = 85.0
    blof_yuzde: float = 5.0
    emniyet_yuzde: float = 10.0
    calisma_saati: float = 24.0
    calisma_gunu: float = 300.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "kazan_tipi": self.kazan_tipi, "yakit_tipi": self.yakit_tipi,
            "buhar_debisi_kg_h": self.buhar_debisi_kg_h,
            "buhar_basinc_bar": self.buhar_basinc_bar,
            "buhar_sicaklik_c": self.buhar_sicaklik_c,
            "besleme_su_sicaklik_c": self.besleme_su_sicaklik_c,
            "verim_yuzde": self.verim_yuzde,
            "blof_yuzde": self.blof_yuzde,
            "emniyet_yuzde": self.emniyet_yuzde,
            "calisma_saati": self.calisma_saati,
            "calisma_gunu": self.calisma_gunu,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharKazanGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Buhar Kazanı Seçimi"),
            kazan_tipi=d.get("kazan_tipi", "Duman Borulu (Fire-tube)"),
            yakit_tipi=d.get("yakit_tipi", "Doğalgaz"),
            buhar_debisi_kg_h=float(d.get("buhar_debisi_kg_h", 1000)),
            buhar_basinc_bar=float(d.get("buhar_basinc_bar", 10)),
            buhar_sicaklik_c=float(d.get("buhar_sicaklik_c", 184)),
            besleme_su_sicaklik_c=float(d.get("besleme_su_sicaklik_c", 85)),
            verim_yuzde=float(d.get("verim_yuzde", 85)),
            blof_yuzde=float(d.get("blof_yuzde", 5)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10)),
            calisma_saati=float(d.get("calisma_saati", 24)),
            calisma_gunu=float(d.get("calisma_gunu", 300)),
        )


# =====================================================================
#  1) BUHAR KAZANI — SONUÇ
# =====================================================================
@dataclass
class BuharKazanSonucu:
    """Buhar kazanı hesap sonuçları."""
    # Isıl
    buhar_entalpi_kj_kg: float = 0.0
    besleme_entalpi_kj_kg: float = 0.0
    doyma_sicaklik_c: float = 0.0
    faydali_guc_kw: float = 0.0
    brulor_girdi_kw: float = 0.0
    blof_kaybi_kw: float = 0.0

    # Yakıt
    yakit_debisi: float = 0.0
    yakit_birimi: str = ""
    yakit_alt_isil: float = 0.0

    # Yüzey
    yuzey_alani_m2: float = 0.0
    yuzey_yuku_kw_m2: float = 0.0

    # Kayıp ve emisyon
    baca_kaybi_kw: float = 0.0
    co2_kg_h: float = 0.0

    # Yıllık
    yillik_calisma_saat: float = 0.0
    yillik_yakit: float = 0.0
    yillik_maliyet_tl: float = 0.0

    # Emniyetli
    emniyetli_guc_kw: float = 0.0
    emniyetli_buhar_kg_h: float = 0.0

    # Değerlendirme
    verim_yuzde: float = 0.0
    verim_uygun: bool = False
    yuzey_yuku_uygun: bool = False
    uyarilar: List[str] = field(default_factory=list)

    # Rapor (motor üretir)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "buhar_entalpi_kj_kg": self.buhar_entalpi_kj_kg,
            "besleme_entalpi_kj_kg": self.besleme_entalpi_kj_kg,
            "doyma_sicaklik_c": self.doyma_sicaklik_c,
            "faydali_guc_kw": self.faydali_guc_kw,
            "brulor_girdi_kw": self.brulor_girdi_kw,
            "blof_kaybi_kw": self.blof_kaybi_kw,
            "yakit_debisi": self.yakit_debisi,
            "yakit_birimi": self.yakit_birimi,
            "yakit_alt_isil": self.yakit_alt_isil,
            "yuzey_alani_m2": self.yuzey_alani_m2,
            "yuzey_yuku_kw_m2": self.yuzey_yuku_kw_m2,
            "baca_kaybi_kw": self.baca_kaybi_kw,
            "co2_kg_h": self.co2_kg_h,
            "yillik_calisma_saat": self.yillik_calisma_saat,
            "yillik_yakit": self.yillik_yakit,
            "yillik_maliyet_tl": self.yillik_maliyet_tl,
            "emniyetli_guc_kw": self.emniyetli_guc_kw,
            "emniyetli_buhar_kg_h": self.emniyetli_buhar_kg_h,
            "verim_yuzde": self.verim_yuzde,
            "verim_uygun": self.verim_uygun,
            "yuzey_yuku_uygun": self.yuzey_yuku_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharKazanSonucu":
        return cls(
            buhar_entalpi_kj_kg=float(d.get("buhar_entalpi_kj_kg", 0)),
            besleme_entalpi_kj_kg=float(d.get("besleme_entalpi_kj_kg", 0)),
            doyma_sicaklik_c=float(d.get("doyma_sicaklik_c", 0)),
            faydali_guc_kw=float(d.get("faydali_guc_kw", 0)),
            brulor_girdi_kw=float(d.get("brulor_girdi_kw", 0)),
            blof_kaybi_kw=float(d.get("blof_kaybi_kw", 0)),
            yakit_debisi=float(d.get("yakit_debisi", 0)),
            yakit_birimi=d.get("yakit_birimi", ""),
            yakit_alt_isil=float(d.get("yakit_alt_isil", 0)),
            yuzey_alani_m2=float(d.get("yuzey_alani_m2", 0)),
            yuzey_yuku_kw_m2=float(d.get("yuzey_yuku_kw_m2", 0)),
            baca_kaybi_kw=float(d.get("baca_kaybi_kw", 0)),
            co2_kg_h=float(d.get("co2_kg_h", 0)),
            yillik_calisma_saat=float(d.get("yillik_calisma_saat", 0)),
            yillik_yakit=float(d.get("yillik_yakit", 0)),
            yillik_maliyet_tl=float(d.get("yillik_maliyet_tl", 0)),
            emniyetli_guc_kw=float(d.get("emniyetli_guc_kw", 0)),
            emniyetli_buhar_kg_h=float(d.get("emniyetli_buhar_kg_h", 0)),
            verim_yuzde=float(d.get("verim_yuzde", 0)),
            verim_uygun=bool(d.get("verim_uygun", False)),
            yuzey_yuku_uygun=bool(d.get("yuzey_yuku_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  2) BORU ÇAPI — GİRDİ
# =====================================================================
@dataclass
class BuharBoruGirdi:
    """Buhar hattı boru çapı girdileri."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Buhar Hattı"
    buhar_turu: str = "Doymuş"           # "Doymuş" | "Kızgın"
    buhar_basinc_bar: float = 10.0
    buhar_sicaklik_c: float = 184.0
    buhar_debisi_kg_h: float = 1000.0
    boru_malzemesi: str = "Çelik (S235)"
    boru_uzunlugu_m: float = 50.0
    max_akis_hizi_ms: float = 25.0
    emniyet_yuzde: float = 15.0

    # Fittings listesi: [{"tip": "Dirsek 90° (R=1D)", "adet": 2, "dn": "DN50"}, ...]
    fittings: List[Dict[str, Any]] = field(default_factory=list)

    # Ekipman seçimleri
    kondenstop_tipi: str = "Mekanik (Float & Thermostatic)"
    separator_gerekli: bool = True
    filtre_gerekli: bool = True
    emniyet_ventili_gerekli: bool = True

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "buhar_turu": self.buhar_turu,
            "buhar_basinc_bar": self.buhar_basinc_bar,
            "buhar_sicaklik_c": self.buhar_sicaklik_c,
            "buhar_debisi_kg_h": self.buhar_debisi_kg_h,
            "boru_malzemesi": self.boru_malzemesi,
            "boru_uzunlugu_m": self.boru_uzunlugu_m,
            "max_akis_hizi_ms": self.max_akis_hizi_ms,
            "emniyet_yuzde": self.emniyet_yuzde,
            "fittings": [dict(f) for f in self.fittings],
            "kondenstop_tipi": self.kondenstop_tipi,
            "separator_gerekli": self.separator_gerekli,
            "filtre_gerekli": self.filtre_gerekli,
            "emniyet_ventili_gerekli": self.emniyet_ventili_gerekli,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharBoruGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Buhar Hattı"),
            buhar_turu=d.get("buhar_turu", "Doymuş"),
            buhar_basinc_bar=float(d.get("buhar_basinc_bar", 10)),
            buhar_sicaklik_c=float(d.get("buhar_sicaklik_c", 184)),
            buhar_debisi_kg_h=float(d.get("buhar_debisi_kg_h", 1000)),
            boru_malzemesi=d.get("boru_malzemesi", "Çelik (S235)"),
            boru_uzunlugu_m=float(d.get("boru_uzunlugu_m", 50)),
            max_akis_hizi_ms=float(d.get("max_akis_hizi_ms", 25)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 15)),
            fittings=list(d.get("fittings", [])),
            kondenstop_tipi=d.get("kondenstop_tipi", "Mekanik (Float & Thermostatic)"),
            separator_gerekli=bool(d.get("separator_gerekli", True)),
            filtre_gerekli=bool(d.get("filtre_gerekli", True)),
            emniyet_ventili_gerekli=bool(d.get("emniyet_ventili_gerekli", True)),
        )


# =====================================================================
#  2) BORU ÇAPI — SONUÇ
# =====================================================================
@dataclass
class BuharBoruSonucu:
    """Buhar hattı boru çapı sonuçları."""
    ozgul_hacim_m3_kg: float = 0.0
    hacimsel_debi_m3_h: float = 0.0
    hesaplanan_cap_mm: float = 0.0
    secilen_dn: str = ""
    secilen_ic_cap_mm: float = 0.0
    gercek_hiz_ms: float = 0.0
    reynolds: float = 0.0
    surtunme_faktoru: float = 0.0
    boru_uzunlugu_m: float = 0.0
    fittings_esdeger_m: float = 0.0
    toplam_esdeger_m: float = 0.0
    surtunme_kaybi_pa: float = 0.0
    basinc_kaybi_bar: float = 0.0
    emniyetli_kayip_bar: float = 0.0
    yogusma_kg_h: float = 0.0
    kondenstop_uygun: bool = False
    hiz_uygun: bool = False
    aday_dn_tablosu: List[Dict[str, Any]] = field(default_factory=list)
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "ozgul_hacim_m3_kg": self.ozgul_hacim_m3_kg,
            "hacimsel_debi_m3_h": self.hacimsel_debi_m3_h,
            "hesaplanan_cap_mm": self.hesaplanan_cap_mm,
            "secilen_dn": self.secilen_dn,
            "secilen_ic_cap_mm": self.secilen_ic_cap_mm,
            "gercek_hiz_ms": self.gercek_hiz_ms,
            "reynolds": self.reynolds,
            "surtunme_faktoru": self.surtunme_faktoru,
            "boru_uzunlugu_m": self.boru_uzunlugu_m,
            "fittings_esdeger_m": self.fittings_esdeger_m,
            "toplam_esdeger_m": self.toplam_esdeger_m,
            "surtunme_kaybi_pa": self.surtunme_kaybi_pa,
            "basinc_kaybi_bar": self.basinc_kaybi_bar,
            "emniyetli_kayip_bar": self.emniyetli_kayip_bar,
            "yogusma_kg_h": self.yogusma_kg_h,
            "kondenstop_uygun": self.kondenstop_uygun,
            "hiz_uygun": self.hiz_uygun,
            "aday_dn_tablosu": [dict(a) for a in self.aday_dn_tablosu],
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharBoruSonucu":
        return cls(
            ozgul_hacim_m3_kg=float(d.get("ozgul_hacim_m3_kg", 0)),
            hacimsel_debi_m3_h=float(d.get("hacimsel_debi_m3_h", 0)),
            hesaplanan_cap_mm=float(d.get("hesaplanan_cap_mm", 0)),
            secilen_dn=d.get("secilen_dn", ""),
            secilen_ic_cap_mm=float(d.get("secilen_ic_cap_mm", 0)),
            gercek_hiz_ms=float(d.get("gercek_hiz_ms", 0)),
            reynolds=float(d.get("reynolds", 0)),
            surtunme_faktoru=float(d.get("surtunme_faktoru", 0)),
            boru_uzunlugu_m=float(d.get("boru_uzunlugu_m", 0)),
            fittings_esdeger_m=float(d.get("fittings_esdeger_m", 0)),
            toplam_esdeger_m=float(d.get("toplam_esdeger_m", 0)),
            surtunme_kaybi_pa=float(d.get("surtunme_kaybi_pa", 0)),
            basinc_kaybi_bar=float(d.get("basinc_kaybi_bar", 0)),
            emniyetli_kayip_bar=float(d.get("emniyetli_kayip_bar", 0)),
            yogusma_kg_h=float(d.get("yogusma_kg_h", 0)),
            kondenstop_uygun=bool(d.get("kondenstop_uygun", False)),
            hiz_uygun=bool(d.get("hiz_uygun", False)),
            aday_dn_tablosu=list(d.get("aday_dn_tablosu", [])),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  3) YALITIM — GİRDİ
# =====================================================================
@dataclass
class BuharYalitimGirdi:
    """Buhar boru yalıtım girdileri."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Buhar Hattı Yalıtımı"
    boru_dn: str = "DN50"
    buhar_sicaklik_c: float = 184.0
    ortam_sicaklik_c: float = 25.0
    yalitim_malzemesi: str = "Taş Yünü (Stonewool)"
    lambda_w_mk: float = 0.042
    hedef_tipi: str = "Yüzey Sıcaklığı"   # "Yüzey Sıcaklığı" | "Isı Kaybı Limiti"
    hedef_deger: float = 50.0
    emniyet_yuzde: float = 10.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "boru_dn": self.boru_dn,
            "buhar_sicaklik_c": self.buhar_sicaklik_c,
            "ortam_sicaklik_c": self.ortam_sicaklik_c,
            "yalitim_malzemesi": self.yalitim_malzemesi,
            "lambda_w_mk": self.lambda_w_mk,
            "hedef_tipi": self.hedef_tipi,
            "hedef_deger": self.hedef_deger,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharYalitimGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Buhar Hattı Yalıtımı"),
            boru_dn=d.get("boru_dn", "DN50"),
            buhar_sicaklik_c=float(d.get("buhar_sicaklik_c", 184)),
            ortam_sicaklik_c=float(d.get("ortam_sicaklik_c", 25)),
            yalitim_malzemesi=d.get("yalitim_malzemesi", "Taş Yünü (Stonewool)"),
            lambda_w_mk=float(d.get("lambda_w_mk", 0.042)),
            hedef_tipi=d.get("hedef_tipi", "Yüzey Sıcaklığı"),
            hedef_deger=float(d.get("hedef_deger", 50)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10)),
        )


# =====================================================================
#  3) YALITIM — SONUÇ
# =====================================================================
@dataclass
class BuharYalitimSonucu:
    """Buhar boru yalıtım sonuçları."""
    boru_dis_cap_mm: float = 0.0
    hesaplanan_kalinlik_mm: float = 0.0
    emniyetli_kalinlik_mm: float = 0.0
    secilen_kalinlik_mm: int = 0
    yalitim_dis_cap_mm: float = 0.0
    lambda_ortalama: float = 0.0
    isi_kaybi_w_m: float = 0.0
    yuzey_sicaklik_c: float = 0.0
    h_dis_w_m2k: float = 0.0
    yuzey_sicaklik_uygun: bool = False
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "boru_dis_cap_mm": self.boru_dis_cap_mm,
            "hesaplanan_kalinlik_mm": self.hesaplanan_kalinlik_mm,
            "emniyetli_kalinlik_mm": self.emniyetli_kalinlik_mm,
            "secilen_kalinlik_mm": self.secilen_kalinlik_mm,
            "yalitim_dis_cap_mm": self.yalitim_dis_cap_mm,
            "lambda_ortalama": self.lambda_ortalama,
            "isi_kaybi_w_m": self.isi_kaybi_w_m,
            "yuzey_sicaklik_c": self.yuzey_sicaklik_c,
            "h_dis_w_m2k": self.h_dis_w_m2k,
            "yuzey_sicaklik_uygun": self.yuzey_sicaklik_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharYalitimSonucu":
        return cls(
            boru_dis_cap_mm=float(d.get("boru_dis_cap_mm", 0)),
            hesaplanan_kalinlik_mm=float(d.get("hesaplanan_kalinlik_mm", 0)),
            emniyetli_kalinlik_mm=float(d.get("emniyetli_kalinlik_mm", 0)),
            secilen_kalinlik_mm=int(d.get("secilen_kalinlik_mm", 0)),
            yalitim_dis_cap_mm=float(d.get("yalitim_dis_cap_mm", 0)),
            lambda_ortalama=float(d.get("lambda_ortalama", 0)),
            isi_kaybi_w_m=float(d.get("isi_kaybi_w_m", 0)),
            yuzey_sicaklik_c=float(d.get("yuzey_sicaklik_c", 0)),
            h_dis_w_m2k=float(d.get("h_dis_w_m2k", 0)),
            yuzey_sicaklik_uygun=bool(d.get("yuzey_sicaklik_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  4) EKİPMAN — GİRDİ
# =====================================================================
@dataclass
class BuharEkipmanGirdi:
    """Buhar kullanım ekipmanı girdileri."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Buhar Kullanım Ekipmanı"
    ekipman_tipi: str = "Plakalı Eşanjör (Buhar-Su)"
    buhar_basinc_bar: float = 10.0
    isi_yuku_kw: float = 500.0
    akiskan_tipi: str = "Su"              # "Su" | "Hava" | "Yağ" | "Proses Akışkan"
    akiskan_giris_c: float = 20.0
    akiskan_cikis_c: float = 80.0
    akiskan_debi: float = 10.0
    u_temiz_w_m2k: float = 3000.0
    tema_kirlilik_direnci: float = 0.00017
    lmtd_duzeltme_ft: float = 0.90
    emniyet_yuzde: float = 10.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "ekipman_tipi": self.ekipman_tipi,
            "buhar_basinc_bar": self.buhar_basinc_bar,
            "isi_yuku_kw": self.isi_yuku_kw,
            "akiskan_tipi": self.akiskan_tipi,
            "akiskan_giris_c": self.akiskan_giris_c,
            "akiskan_cikis_c": self.akiskan_cikis_c,
            "akiskan_debi": self.akiskan_debi,
            "u_temiz_w_m2k": self.u_temiz_w_m2k,
            "tema_kirlilik_direnci": self.tema_kirlilik_direnci,
            "lmtd_duzeltme_ft": self.lmtd_duzeltme_ft,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharEkipmanGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Buhar Kullanım Ekipmanı"),
            ekipman_tipi=d.get("ekipman_tipi", "Plakalı Eşanjör (Buhar-Su)"),
            buhar_basinc_bar=float(d.get("buhar_basinc_bar", 10)),
            isi_yuku_kw=float(d.get("isi_yuku_kw", 500)),
            akiskan_tipi=d.get("akiskan_tipi", "Su"),
            akiskan_giris_c=float(d.get("akiskan_giris_c", 20)),
            akiskan_cikis_c=float(d.get("akiskan_cikis_c", 80)),
            akiskan_debi=float(d.get("akiskan_debi", 10)),
            u_temiz_w_m2k=float(d.get("u_temiz_w_m2k", 3000)),
            tema_kirlilik_direnci=float(d.get("tema_kirlilik_direnci", 0.00017)),
            lmtd_duzeltme_ft=float(d.get("lmtd_duzeltme_ft", 0.90)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10)),
        )


# =====================================================================
#  4) EKİPMAN — SONUÇ
# =====================================================================
@dataclass
class BuharEkipmanSonucu:
    """Buhar kullanım ekipmanı sonuçları."""
    buhar_doyma_sicaklik_c: float = 0.0
    buhar_entalpi_kj_kg: float = 0.0
    buharlasma_gizli_isi_kj_kg: float = 0.0
    buhar_debisi_kg_h: float = 0.0
    kondens_debisi_kg_h: float = 0.0
    akiskan_isi_yuku_kw: float = 0.0
    isil_denge_fark_yuzde: float = 0.0
    lmtd_c: float = 0.0
    u_isletme_w_m2k: float = 0.0
    gerekli_yuzey_m2: float = 0.0
    emniyetli_yuzey_m2: float = 0.0
    guc_denge_uygun: bool = False
    lmtd_uygun: bool = False
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "buhar_doyma_sicaklik_c": self.buhar_doyma_sicaklik_c,
            "buhar_entalpi_kj_kg": self.buhar_entalpi_kj_kg,
            "buharlasma_gizli_isi_kj_kg": self.buharlasma_gizli_isi_kj_kg,
            "buhar_debisi_kg_h": self.buhar_debisi_kg_h,
            "kondens_debisi_kg_h": self.kondens_debisi_kg_h,
            "akiskan_isi_yuku_kw": self.akiskan_isi_yuku_kw,
            "isil_denge_fark_yuzde": self.isil_denge_fark_yuzde,
            "lmtd_c": self.lmtd_c,
            "u_isletme_w_m2k": self.u_isletme_w_m2k,
            "gerekli_yuzey_m2": self.gerekli_yuzey_m2,
            "emniyetli_yuzey_m2": self.emniyetli_yuzey_m2,
            "guc_denge_uygun": self.guc_denge_uygun,
            "lmtd_uygun": self.lmtd_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharEkipmanSonucu":
        return cls(
            buhar_doyma_sicaklik_c=float(d.get("buhar_doyma_sicaklik_c", 0)),
            buhar_entalpi_kj_kg=float(d.get("buhar_entalpi_kj_kg", 0)),
            buharlasma_gizli_isi_kj_kg=float(d.get("buharlasma_gizli_isi_kj_kg", 0)),
            buhar_debisi_kg_h=float(d.get("buhar_debisi_kg_h", 0)),
            kondens_debisi_kg_h=float(d.get("kondens_debisi_kg_h", 0)),
            akiskan_isi_yuku_kw=float(d.get("akiskan_isi_yuku_kw", 0)),
            isil_denge_fark_yuzde=float(d.get("isil_denge_fark_yuzde", 0)),
            lmtd_c=float(d.get("lmtd_c", 0)),
            u_isletme_w_m2k=float(d.get("u_isletme_w_m2k", 0)),
            gerekli_yuzey_m2=float(d.get("gerekli_yuzey_m2", 0)),
            emniyetli_yuzey_m2=float(d.get("emniyetli_yuzey_m2", 0)),
            guc_denge_uygun=bool(d.get("guc_denge_uygun", False)),
            lmtd_uygun=bool(d.get("lmtd_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  5) KONDENS — GİRDİ
# =====================================================================
@dataclass
class BuharKondensGirdi:
    """Kondens tankı ve pompa girdileri."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Kondens Tankı Sistemi"
    kondens_debisi_kg_h: float = 500.0
    kondens_sicaklik_c: float = 90.0
    sistem_basinc_bar: float = 5.0
    depolama_dakika: float = 10.0
    emniyet_hacim_yuzde: float = 20.0
    flash_hesapla: bool = True
    pompa_tipi: str = "Santrifüj (Yüksek Debili)"
    pompa_basinc_bar: float = 3.0
    pompa_verim_yuzde: float = 65.0
    statik_kot_m: float = 1.5
    emis_surtunme_mss: float = 1.0
    npsh_req_mss: float = 2.5
    seviye_kontrol_tipi: str = "Elektrot (Kademeli)"
    otomatik_valf: bool = True
    emniyet_yuzde: float = 15.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "kondens_debisi_kg_h": self.kondens_debisi_kg_h,
            "kondens_sicaklik_c": self.kondens_sicaklik_c,
            "sistem_basinc_bar": self.sistem_basinc_bar,
            "depolama_dakika": self.depolama_dakika,
            "emniyet_hacim_yuzde": self.emniyet_hacim_yuzde,
            "flash_hesapla": self.flash_hesapla,
            "pompa_tipi": self.pompa_tipi,
            "pompa_basinc_bar": self.pompa_basinc_bar,
            "pompa_verim_yuzde": self.pompa_verim_yuzde,
            "statik_kot_m": self.statik_kot_m,
            "emis_surtunme_mss": self.emis_surtunme_mss,
            "npsh_req_mss": self.npsh_req_mss,
            "seviye_kontrol_tipi": self.seviye_kontrol_tipi,
            "otomatik_valf": self.otomatik_valf,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharKondensGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Kondens Tankı Sistemi"),
            kondens_debisi_kg_h=float(d.get("kondens_debisi_kg_h", 500)),
            kondens_sicaklik_c=float(d.get("kondens_sicaklik_c", 90)),
            sistem_basinc_bar=float(d.get("sistem_basinc_bar", 5)),
            depolama_dakika=float(d.get("depolama_dakika", 10)),
            emniyet_hacim_yuzde=float(d.get("emniyet_hacim_yuzde", 20)),
            flash_hesapla=bool(d.get("flash_hesapla", True)),
            pompa_tipi=d.get("pompa_tipi", "Santrifüj (Yüksek Debili)"),
            pompa_basinc_bar=float(d.get("pompa_basinc_bar", 3)),
            pompa_verim_yuzde=float(d.get("pompa_verim_yuzde", 65)),
            statik_kot_m=float(d.get("statik_kot_m", 1.5)),
            emis_surtunme_mss=float(d.get("emis_surtunme_mss", 1.0)),
            npsh_req_mss=float(d.get("npsh_req_mss", 2.5)),
            seviye_kontrol_tipi=d.get("seviye_kontrol_tipi", "Elektrot (Kademeli)"),
            otomatik_valf=bool(d.get("otomatik_valf", True)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 15)),
        )


# =====================================================================
#  5) KONDENS — SONUÇ
# =====================================================================
@dataclass
class BuharKondensSonucu:
    """Kondens tankı ve pompa sonuçları."""
    kondens_yogunluk_kg_m3: float = 0.0
    kondens_hacim_m3_h: float = 0.0
    tank_teorik_hacim_m3: float = 0.0
    tank_litre: float = 0.0
    secilen_tank_litre: int = 0
    flash_oran_yuzde: float = 0.0
    flash_miktar_kg_h: float = 0.0
    flash_hacim_m3_h: float = 0.0
    p_atmosfer_mss: float = 0.0
    p_buharlasma_mss: float = 0.0
    npsh_av_mss: float = 0.0
    npsh_req_mss: float = 0.0
    npsh_uygun: bool = False
    tank_uygun: bool = False
    pompa_debi_m3_h: float = 0.0
    pompa_debi_emniyetli_m3_h: float = 0.0
    pompa_basinc_bar: float = 0.0
    pompa_guc_kw: float = 0.0
    pompa_basinc_uygun: bool = False
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""

    def to_dict(self) -> dict:
        return {
            "kondens_yogunluk_kg_m3": self.kondens_yogunluk_kg_m3,
            "kondens_hacim_m3_h": self.kondens_hacim_m3_h,
            "tank_teorik_hacim_m3": self.tank_teorik_hacim_m3,
            "tank_litre": self.tank_litre,
            "secilen_tank_litre": self.secilen_tank_litre,
            "flash_oran_yuzde": self.flash_oran_yuzde,
            "flash_miktar_kg_h": self.flash_miktar_kg_h,
            "flash_hacim_m3_h": self.flash_hacim_m3_h,
            "p_atmosfer_mss": self.p_atmosfer_mss,
            "p_buharlasma_mss": self.p_buharlasma_mss,
            "npsh_av_mss": self.npsh_av_mss,
            "npsh_req_mss": self.npsh_req_mss,
            "npsh_uygun": self.npsh_uygun,
            "tank_uygun": self.tank_uygun,
            "pompa_debi_m3_h": self.pompa_debi_m3_h,
            "pompa_debi_emniyetli_m3_h": self.pompa_debi_emniyetli_m3_h,
            "pompa_basinc_bar": self.pompa_basinc_bar,
            "pompa_guc_kw": self.pompa_guc_kw,
            "pompa_basinc_uygun": self.pompa_basinc_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharKondensSonucu":
        return cls(
            kondens_yogunluk_kg_m3=float(d.get("kondens_yogunluk_kg_m3", 0)),
            kondens_hacim_m3_h=float(d.get("kondens_hacim_m3_h", 0)),
            tank_teorik_hacim_m3=float(d.get("tank_teorik_hacim_m3", 0)),
            tank_litre=float(d.get("tank_litre", 0)),
            secilen_tank_litre=int(d.get("secilen_tank_litre", 0)),
            flash_oran_yuzde=float(d.get("flash_oran_yuzde", 0)),
            flash_miktar_kg_h=float(d.get("flash_miktar_kg_h", 0)),
            flash_hacim_m3_h=float(d.get("flash_hacim_m3_h", 0)),
            p_atmosfer_mss=float(d.get("p_atmosfer_mss", 0)),
            p_buharlasma_mss=float(d.get("p_buharlasma_mss", 0)),
            npsh_av_mss=float(d.get("npsh_av_mss", 0)),
            npsh_req_mss=float(d.get("npsh_req_mss", 0)),
            npsh_uygun=bool(d.get("npsh_uygun", False)),
            tank_uygun=bool(d.get("tank_uygun", False)),
            pompa_debi_m3_h=float(d.get("pompa_debi_m3_h", 0)),
            pompa_debi_emniyetli_m3_h=float(d.get("pompa_debi_emniyetli_m3_h", 0)),
            pompa_basinc_bar=float(d.get("pompa_basinc_bar", 0)),
            pompa_guc_kw=float(d.get("pompa_guc_kw", 0)),
            pompa_basinc_uygun=bool(d.get("pompa_basinc_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
        )


# =====================================================================
#  PROJE (5 MODÜLÜ BİR ARADA)
# =====================================================================
@dataclass
class BuharProjesi:
    """Bir projeye ait tüm buhar sistemleri."""
    proje_adi: str = "Buhar Sistemleri Projesi"
    kazani: Optional[BuharKazanGirdi] = None
    kazani_sonuc: Optional[BuharKazanSonucu] = None
    boru: Optional[BuharBoruGirdi] = None
    boru_sonuc: Optional[BuharBoruSonucu] = None
    yalitim: Optional[BuharYalitimGirdi] = None
    yalitim_sonuc: Optional[BuharYalitimSonucu] = None
    ekipman: Optional[BuharEkipmanGirdi] = None
    ekipman_sonuc: Optional[BuharEkipmanSonucu] = None
    kondens: Optional[BuharKondensGirdi] = None
    kondens_sonuc: Optional[BuharKondensSonucu] = None

    def to_dict(self) -> dict:
        return {
            "proje_adi": self.proje_adi,
            "kazani": self.kazani.to_dict() if self.kazani else None,
            "kazani_sonuc": self.kazani_sonuc.to_dict() if self.kazani_sonuc else None,
            "boru": self.boru.to_dict() if self.boru else None,
            "boru_sonuc": self.boru_sonuc.to_dict() if self.boru_sonuc else None,
            "yalitim": self.yalitim.to_dict() if self.yalitim else None,
            "yalitim_sonuc": self.yalitim_sonuc.to_dict() if self.yalitim_sonuc else None,
            "ekipman": self.ekipman.to_dict() if self.ekipman else None,
            "ekipman_sonuc": self.ekipman_sonuc.to_dict() if self.ekipman_sonuc else None,
            "kondens": self.kondens.to_dict() if self.kondens else None,
            "kondens_sonuc": self.kondens_sonuc.to_dict() if self.kondens_sonuc else None,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BuharProjesi":
        p = cls(proje_adi=d.get("proje_adi", "Buhar Sistemleri Projesi"))
        if d.get("kazani"):
            p.kazani = BuharKazanGirdi.from_dict(d["kazani"])
        if d.get("kazani_sonuc"):
            p.kazani_sonuc = BuharKazanSonucu.from_dict(d["kazani_sonuc"])
        if d.get("boru"):
            p.boru = BuharBoruGirdi.from_dict(d["boru"])
        if d.get("boru_sonuc"):
            p.boru_sonuc = BuharBoruSonucu.from_dict(d["boru_sonuc"])
        if d.get("yalitim"):
            p.yalitim = BuharYalitimGirdi.from_dict(d["yalitim"])
        if d.get("yalitim_sonuc"):
            p.yalitim_sonuc = BuharYalitimSonucu.from_dict(d["yalitim_sonuc"])
        if d.get("ekipman"):
            p.ekipman = BuharEkipmanGirdi.from_dict(d["ekipman"])
        if d.get("ekipman_sonuc"):
            p.ekipman_sonuc = BuharEkipmanSonucu.from_dict(d["ekipman_sonuc"])
        if d.get("kondens"):
            p.kondens = BuharKondensGirdi.from_dict(d["kondens"])
        if d.get("kondens_sonuc"):
            p.kondens_sonuc = BuharKondensSonucu.from_dict(d["kondens_sonuc"])
        return p