# core/models/yangin.py
"""
Yangın tesisatı sistemleri veri modelleri.

10 alt-modül için GİRDİ ve SONUÇ dataclass'ları:
  1) Hidrant seçimi (NFPA 24 / TS 9812)
  2) Sprinkler tipi ve yerleşimi (NFPA 13 / TS 9812)
  3) Yangın algılama ve ihbar (NFPA 72 / EN 54)
  4) Yangın boru çapı / hidrolik (NFPA 13)
  5) Yangın damperi (NFPA 80 / EN 1366-2)
  6) Yangın dolabı seçimi (NFPA 14 / TS 9812)
  7) Hidrolik entegre (NFPA 13/14/20)
  8) Yangın pompası (NFPA 20)
  9) Gazlı söndürme (NFPA 2001 / ISO 14520)
  10) Yangın su deposu (NFPA 22 / TS EN 12845)

Kural: Sadece VERİ taşır. Hesap YOK.
Hesap: core/engines/yangin_motoru.py
Referans: data/references/yangin_katalog.py

Düzenleme notu (01.10.2026):
  * İlk sürüm — damıtma sonrası temiz yapı
  * 8 UI'nin veri yapıları tek modelde birleştirildi
  * Her modül için Girdi + Sonuç ikilisi
  * YanginProjesi sınıfı dosyanın EN SONUNDA (ileri referans sorunu)
  * ASCII uyumu (Türkçe karakter yok değişken adlarında)
  * standart_referansi her sonuca eklendi (Havuz kalıbı)
"""

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


# =====================================================================
#  1) HİDRANT SEÇİMİ — GİRDİ
# =====================================================================
@dataclass
class HidrantGirdi:
    """Hidrant seçimi ve dış hat hesap girdileri (NFPA 24 / TS 9812)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Hidrant Sistemi"

    # Hidrant seçimi
    hidrant_tipi: str = "Standart Hidrant (DN80)"
    hidrant_sayisi: int = 3
    eszaman: float = 0.6

    # Hidrolik
    debi_hidrant_ls: float = 5.0
    basinc_hidrant_bar: float = 3.0

    # Boru hattı
    boru_malzemesi: str = "Çelik (Siyah)"
    statik_m: float = 10.0
    ana_boru_uzunlugu_m: float = 40.0
    bransman_uzunlugu_m: float = 15.0

    # Fittings
    dirsek_adet: int = 4
    tbag_adet: int = 3
    hidrant_baglanti_adet: int = 3

    # Emniyet
    emniyet_yuzde: float = 10.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "hidrant_tipi": self.hidrant_tipi,
            "hidrant_sayisi": self.hidrant_sayisi,
            "eszaman": self.eszaman,
            "debi_hidrant_ls": self.debi_hidrant_ls,
            "basinc_hidrant_bar": self.basinc_hidrant_bar,
            "boru_malzemesi": self.boru_malzemesi,
            "statik_m": self.statik_m,
            "ana_boru_uzunlugu_m": self.ana_boru_uzunlugu_m,
            "bransman_uzunlugu_m": self.bransman_uzunlugu_m,
            "dirsek_adet": self.dirsek_adet,
            "tbag_adet": self.tbag_adet,
            "hidrant_baglanti_adet": self.hidrant_baglanti_adet,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HidrantGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Hidrant Sistemi"),
            hidrant_tipi=d.get("hidrant_tipi", "Standart Hidrant (DN80)"),
            hidrant_sayisi=int(d.get("hidrant_sayisi", 3)),
            eszaman=float(d.get("eszaman", 0.6)),
            debi_hidrant_ls=float(d.get("debi_hidrant_ls", 5.0)),
            basinc_hidrant_bar=float(d.get("basinc_hidrant_bar", 3.0)),
            boru_malzemesi=d.get("boru_malzemesi", "Çelik (Siyah)"),
            statik_m=float(d.get("statik_m", 10.0)),
            ana_boru_uzunlugu_m=float(d.get("ana_boru_uzunlugu_m", 40.0)),
            bransman_uzunlugu_m=float(d.get("bransman_uzunlugu_m", 15.0)),
            dirsek_adet=int(d.get("dirsek_adet", 4)),
            tbag_adet=int(d.get("tbag_adet", 3)),
            hidrant_baglanti_adet=int(d.get("hidrant_baglanti_adet", 3)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10.0)),
        )


# =====================================================================
#  1) HİDRANT SEÇİMİ — SONUÇ
# =====================================================================
@dataclass
class HidrantSonucu:
    """Hidrant seçimi ve dış hat hesap sonuçları."""
    # Debi
    toplam_debi_ls: float = 0.0
    toplam_debi_m3h: float = 0.0

    # Boru
    hesaplanan_cap_mm: float = 0.0
    secilen_dn: str = ""
    secilen_ic_cap_mm: float = 0.0
    gercek_hiz_ms: float = 0.0
    hiz_limiti_ms: float = 6.0

    # Fittings
    fittings_esdeger_m: float = 0.0
    toplam_esdeger_m: float = 0.0

    # Kayıplar (bar)
    deltaP_ana_bar: float = 0.0
    deltaP_fitting_bar: float = 0.0
    deltaP_bransman_bar: float = 0.0
    deltaP_toplam_bar: float = 0.0
    deltaP_emniyetli_bar: float = 0.0

    # Basınç
    statik_bar: float = 0.0
    hidrant_cikis_bar: float = 3.0
    pompa_gerekli_bar: float = 0.0

    # Değerlendirme
    hiz_uygun: bool = False

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "NFPA 24 / TS 9812"

    def to_dict(self) -> dict:
        return {
            "toplam_debi_ls": self.toplam_debi_ls,
            "toplam_debi_m3h": self.toplam_debi_m3h,
            "hesaplanan_cap_mm": self.hesaplanan_cap_mm,
            "secilen_dn": self.secilen_dn,
            "secilen_ic_cap_mm": self.secilen_ic_cap_mm,
            "gercek_hiz_ms": self.gercek_hiz_ms,
            "hiz_limiti_ms": self.hiz_limiti_ms,
            "fittings_esdeger_m": self.fittings_esdeger_m,
            "toplam_esdeger_m": self.toplam_esdeger_m,
            "deltaP_ana_bar": self.deltaP_ana_bar,
            "deltaP_fitting_bar": self.deltaP_fitting_bar,
            "deltaP_bransman_bar": self.deltaP_bransman_bar,
            "deltaP_toplam_bar": self.deltaP_toplam_bar,
            "deltaP_emniyetli_bar": self.deltaP_emniyetli_bar,
            "statik_bar": self.statik_bar,
            "hidrant_cikis_bar": self.hidrant_cikis_bar,
            "pompa_gerekli_bar": self.pompa_gerekli_bar,
            "hiz_uygun": self.hiz_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HidrantSonucu":
        return cls(
            toplam_debi_ls=float(d.get("toplam_debi_ls", 0.0)),
            toplam_debi_m3h=float(d.get("toplam_debi_m3h", 0.0)),
            hesaplanan_cap_mm=float(d.get("hesaplanan_cap_mm", 0.0)),
            secilen_dn=d.get("secilen_dn", ""),
            secilen_ic_cap_mm=float(d.get("secilen_ic_cap_mm", 0.0)),
            gercek_hiz_ms=float(d.get("gercek_hiz_ms", 0.0)),
            hiz_limiti_ms=float(d.get("hiz_limiti_ms", 6.0)),
            fittings_esdeger_m=float(d.get("fittings_esdeger_m", 0.0)),
            toplam_esdeger_m=float(d.get("toplam_esdeger_m", 0.0)),
            deltaP_ana_bar=float(d.get("deltaP_ana_bar", 0.0)),
            deltaP_fitting_bar=float(d.get("deltaP_fitting_bar", 0.0)),
            deltaP_bransman_bar=float(d.get("deltaP_bransman_bar", 0.0)),
            deltaP_toplam_bar=float(d.get("deltaP_toplam_bar", 0.0)),
            deltaP_emniyetli_bar=float(d.get("deltaP_emniyetli_bar", 0.0)),
            statik_bar=float(d.get("statik_bar", 0.0)),
            hidrant_cikis_bar=float(d.get("hidrant_cikis_bar", 3.0)),
            pompa_gerekli_bar=float(d.get("pompa_gerekli_bar", 0.0)),
            hiz_uygun=bool(d.get("hiz_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "NFPA 24 / TS 9812"),
        )


# =====================================================================
#  2) SPRINKLER TİPİ VE YERLEŞİMİ — GİRDİ
# =====================================================================
@dataclass
class SprinklerGirdi:
    """Sprinkler tipi ve yerleşim hesap girdileri (NFPA 13 / TS 9812)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Sprinkler Sistemi"

    # Tehlike sınıfı
    tehlike_sinifi: str = "Orta Tehlike - Grup 1 (Ordinary 1)"

    # Sprinkler seçimi
    sprinkler_tipi: str = "Standart (Sıcaklık 68°C)"
    k_faktoru: str = "K-80"

    # Koruma alanı
    koruma_alani_m2: float = 150.0
    tavan_yuksekligi_m: float = 4.0
    bina_genisligi_m: float = 15.0
    bina_uzunlugu_m: float = 10.0

    # Emniyet
    emniyet_yuzde: float = 10.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "tehlike_sinifi": self.tehlike_sinifi,
            "sprinkler_tipi": self.sprinkler_tipi,
            "k_faktoru": self.k_faktoru,
            "koruma_alani_m2": self.koruma_alani_m2,
            "tavan_yuksekligi_m": self.tavan_yuksekligi_m,
            "bina_genisligi_m": self.bina_genisligi_m,
            "bina_uzunlugu_m": self.bina_uzunlugu_m,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "SprinklerGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Sprinkler Sistemi"),
            tehlike_sinifi=d.get("tehlike_sinifi", "Orta Tehlike - Grup 1 (Ordinary 1)"),
            sprinkler_tipi=d.get("sprinkler_tipi", "Standart (Sıcaklık 68°C)"),
            k_faktoru=d.get("k_faktoru", "K-80"),
            koruma_alani_m2=float(d.get("koruma_alani_m2", 150.0)),
            tavan_yuksekligi_m=float(d.get("tavan_yuksekligi_m", 4.0)),
            bina_genisligi_m=float(d.get("bina_genisligi_m", 15.0)),
            bina_uzunlugu_m=float(d.get("bina_uzunlugu_m", 10.0)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10.0)),
        )


# =====================================================================
#  2) SPRINKLER TİPİ VE YERLEŞİMİ — SONUÇ
# =====================================================================
@dataclass
class SprinklerSonucu:
    """Sprinkler tipi ve yerleşim hesap sonuçları."""
    # Yerleşim
    satir_sayisi: int = 0
    sutun_sayisi: int = 0
    sprinkler_sayisi: int = 0
    sprinkler_sayisi_emniyetli: int = 0
    aralik_x_m: float = 0.0
    aralik_y_m: float = 0.0
    gercek_alan_m2: float = 0.0

    # Debi ve basınç
    sprinkler_debi_ldk: float = 0.0
    sprinkler_debi_ls: float = 0.0
    toplam_debi_ls: float = 0.0
    toplam_debi_ldk: float = 0.0
    toplam_debi_emniyetli_ls: float = 0.0
    statik_basinc_bar: float = 0.0
    pompa_basinc_bar: float = 0.0
    pompa_basinc_emniyetli_bar: float = 0.0

    # Limit değerler (katalogdan)
    max_alan_m2: float = 18.6
    max_aralik_m: float = 4.6
    min_basinc_bar: float = 0.7

    # Değerlendirme
    alan_uygun: bool = False
    aralik_uygun: bool = False
    yukseklik_uygun: bool = False
    max_yukseklik_m: float = 8.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "NFPA 13 / TS 9812"

    def to_dict(self) -> dict:
        return {
            "satir_sayisi": self.satir_sayisi,
            "sutun_sayisi": self.sutun_sayisi,
            "sprinkler_sayisi": self.sprinkler_sayisi,
            "sprinkler_sayisi_emniyetli": self.sprinkler_sayisi_emniyetli,
            "aralik_x_m": self.aralik_x_m,
            "aralik_y_m": self.aralik_y_m,
            "gercek_alan_m2": self.gercek_alan_m2,
            "sprinkler_debi_ldk": self.sprinkler_debi_ldk,
            "sprinkler_debi_ls": self.sprinkler_debi_ls,
            "toplam_debi_ls": self.toplam_debi_ls,
            "toplam_debi_ldk": self.toplam_debi_ldk,
            "toplam_debi_emniyetli_ls": self.toplam_debi_emniyetli_ls,
            "statik_basinc_bar": self.statik_basinc_bar,
            "pompa_basinc_bar": self.pompa_basinc_bar,
            "pompa_basinc_emniyetli_bar": self.pompa_basinc_emniyetli_bar,
            "max_alan_m2": self.max_alan_m2,
            "max_aralik_m": self.max_aralik_m,
            "min_basinc_bar": self.min_basinc_bar,
            "alan_uygun": self.alan_uygun,
            "aralik_uygun": self.aralik_uygun,
            "yukseklik_uygun": self.yukseklik_uygun,
            "max_yukseklik_m": self.max_yukseklik_m,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "SprinklerSonucu":
        return cls(
            satir_sayisi=int(d.get("satir_sayisi", 0)),
            sutun_sayisi=int(d.get("sutun_sayisi", 0)),
            sprinkler_sayisi=int(d.get("sprinkler_sayisi", 0)),
            sprinkler_sayisi_emniyetli=int(d.get("sprinkler_sayisi_emniyetli", 0)),
            aralik_x_m=float(d.get("aralik_x_m", 0.0)),
            aralik_y_m=float(d.get("aralik_y_m", 0.0)),
            gercek_alan_m2=float(d.get("gercek_alan_m2", 0.0)),
            sprinkler_debi_ldk=float(d.get("sprinkler_debi_ldk", 0.0)),
            sprinkler_debi_ls=float(d.get("sprinkler_debi_ls", 0.0)),
            toplam_debi_ls=float(d.get("toplam_debi_ls", 0.0)),
            toplam_debi_ldk=float(d.get("toplam_debi_ldk", 0.0)),
            toplam_debi_emniyetli_ls=float(d.get("toplam_debi_emniyetli_ls", 0.0)),
            statik_basinc_bar=float(d.get("statik_basinc_bar", 0.0)),
            pompa_basinc_bar=float(d.get("pompa_basinc_bar", 0.0)),
            pompa_basinc_emniyetli_bar=float(d.get("pompa_basinc_emniyetli_bar", 0.0)),
            max_alan_m2=float(d.get("max_alan_m2", 18.6)),
            max_aralik_m=float(d.get("max_aralik_m", 4.6)),
            min_basinc_bar=float(d.get("min_basinc_bar", 0.7)),
            alan_uygun=bool(d.get("alan_uygun", False)),
            aralik_uygun=bool(d.get("aralik_uygun", False)),
            yukseklik_uygun=bool(d.get("yukseklik_uygun", False)),
            max_yukseklik_m=float(d.get("max_yukseklik_m", 8.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "NFPA 13 / TS 9812"),
        )


# =====================================================================
#  3) YANGIN ALGILAMA VE İHBAR — GİRDİ
# =====================================================================
@dataclass
class AlgilamaGirdi:
    """Yangın algılama ve ihbar sistemi hesap girdileri (NFPA 72 / EN 54)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Yangın Algılama ve İhbar"

    # Bina
    koruma_alani_m2: float = 500.0
    kat_sayisi: int = 5
    zon_per_kat: int = 2

    # Dedektör
    dedektor_tipi: str = "Nokta Tip Duman Dedektörü (Optik)"

    # Buton ve siren
    buton_tipi: str = "Cam Kırma"
    siren_tipi: str = "Kombine (Işıklı+Sesli)"

    # Panel
    panel_tipi: str = "Adreslenebilir (Loop)"
    loop_sayisi: int = 2
    batarya_suresi_saat: float = 24.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "koruma_alani_m2": self.koruma_alani_m2,
            "kat_sayisi": self.kat_sayisi,
            "zon_per_kat": self.zon_per_kat,
            "dedektor_tipi": self.dedektor_tipi,
            "buton_tipi": self.buton_tipi,
            "siren_tipi": self.siren_tipi,
            "panel_tipi": self.panel_tipi,
            "loop_sayisi": self.loop_sayisi,
            "batarya_suresi_saat": self.batarya_suresi_saat,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "AlgilamaGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Yangın Algılama ve İhbar"),
            koruma_alani_m2=float(d.get("koruma_alani_m2", 500.0)),
            kat_sayisi=int(d.get("kat_sayisi", 5)),
            zon_per_kat=int(d.get("zon_per_kat", 2)),
            dedektor_tipi=d.get("dedektor_tipi", "Nokta Tip Duman Dedektörü (Optik)"),
            buton_tipi=d.get("buton_tipi", "Cam Kırma"),
            siren_tipi=d.get("siren_tipi", "Kombine (Işıklı+Sesli)"),
            panel_tipi=d.get("panel_tipi", "Adreslenebilir (Loop)"),
            loop_sayisi=int(d.get("loop_sayisi", 2)),
            batarya_suresi_saat=float(d.get("batarya_suresi_saat", 24.0)),
        )


# =====================================================================
#  3) YANGIN ALGILAMA VE İHBAR — SONUÇ
# =====================================================================
@dataclass
class AlgilamaSonucu:
    """Yangın algılama ve ihbar sistemi hesap sonuçları."""
    # Dedektör
    alan_per_dedektor_m2: float = 60.0
    dedektor_sayisi: int = 0

    # Bölge
    toplam_zon: int = 0

    # Buton ve siren
    buton_sayisi: int = 0
    siren_sayisi: int = 0

    # Loop
    toplam_cihaz: int = 0
    max_cihaz_per_loop: int = 100
    gerekli_loop: int = 0

    # Akü
    aku_suresi_saat: float = 24.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "NFPA 72 / EN 54"

    def to_dict(self) -> dict:
        return {
            "alan_per_dedektor_m2": self.alan_per_dedektor_m2,
            "dedektor_sayisi": self.dedektor_sayisi,
            "toplam_zon": self.toplam_zon,
            "buton_sayisi": self.buton_sayisi,
            "siren_sayisi": self.siren_sayisi,
            "toplam_cihaz": self.toplam_cihaz,
            "max_cihaz_per_loop": self.max_cihaz_per_loop,
            "gerekli_loop": self.gerekli_loop,
            "aku_suresi_saat": self.aku_suresi_saat,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "AlgilamaSonucu":
        return cls(
            alan_per_dedektor_m2=float(d.get("alan_per_dedektor_m2", 60.0)),
            dedektor_sayisi=int(d.get("dedektor_sayisi", 0)),
            toplam_zon=int(d.get("toplam_zon", 0)),
            buton_sayisi=int(d.get("buton_sayisi", 0)),
            siren_sayisi=int(d.get("siren_sayisi", 0)),
            toplam_cihaz=int(d.get("toplam_cihaz", 0)),
            max_cihaz_per_loop=int(d.get("max_cihaz_per_loop", 100)),
            gerekli_loop=int(d.get("gerekli_loop", 0)),
            aku_suresi_saat=float(d.get("aku_suresi_saat", 24.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "NFPA 72 / EN 54"),
        )


# =====================================================================
#  4) YANGIN BORU ÇAPI — GİRDİ
# =====================================================================
@dataclass
class BoruBolumu:
    """Tek bir boru bölümü (kademeli hidrolik hesap için)."""
    aciklama: str = ""
    uzunluk_m: float = 5.0
    dn: str = "DN32"
    debi_ls: float = 2.0
    fitting: str = "-"
    fitting_adet: int = 1

    def to_dict(self) -> dict:
        return {
            "aciklama": self.aciklama,
            "uzunluk_m": self.uzunluk_m,
            "dn": self.dn,
            "debi_ls": self.debi_ls,
            "fitting": self.fitting,
            "fitting_adet": self.fitting_adet,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BoruBolumu":
        return cls(
            aciklama=d.get("aciklama", ""),
            uzunluk_m=float(d.get("uzunluk_m", 5.0)),
            dn=d.get("dn", "DN32"),
            debi_ls=float(d.get("debi_ls", 2.0)),
            fitting=d.get("fitting", "-"),
            fitting_adet=int(d.get("fitting_adet", 1)),
        )


@dataclass
class BoruCapiGirdi:
    """Yangın boru çapı / hidrolik hesap girdileri (NFPA 13)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Yangın Tesisatı"

    # Sistem
    sistem_tipi: str = "Islak Borulu Sprinkler Sistemi"
    boru_malzemesi: str = "Çelik (Siyah)"

    # Sprinkler
    k_faktoru: float = 80.0
    koruma_alani_m2: float = 150.0

    # Statik
    statik_m: float = 20.0

    # Bölümler
    bolumler: List[dict] = field(default_factory=list)

    # Emniyet
    emniyet_yuzde: float = 10.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "sistem_tipi": self.sistem_tipi,
            "boru_malzemesi": self.boru_malzemesi,
            "k_faktoru": self.k_faktoru,
            "koruma_alani_m2": self.koruma_alani_m2,
            "statik_m": self.statik_m,
            "bolumler": [dict(b) for b in self.bolumler],
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BoruCapiGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Yangın Tesisatı"),
            sistem_tipi=d.get("sistem_tipi", "Islak Borulu Sprinkler Sistemi"),
            boru_malzemesi=d.get("boru_malzemesi", "Çelik (Siyah)"),
            k_faktoru=float(d.get("k_faktoru", 80.0)),
            koruma_alani_m2=float(d.get("koruma_alani_m2", 150.0)),
            statik_m=float(d.get("statik_m", 20.0)),
            bolumler=list(d.get("bolumler", [])),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10.0)),
        )


# =====================================================================
#  4) YANGIN BORU ÇAPI — SONUÇ
# =====================================================================
@dataclass
class BoruCapiSonucu:
    """Yangın boru çapı / hidrolik hesap sonuçları."""
    # Sprinkler
    sprinkler_adet: int = 0
    sprinkler_debi_ls: float = 0.0
    toplam_debi_ls: float = 0.0
    toplam_debi_m3h: float = 0.0

    # Bölüm detayları (her biri için hız, kayıp)
    bolum_detaylari: List[Dict[str, Any]] = field(default_factory=list)

    # Sistem ceza faktörü
    sistem_ceza_faktoru: float = 1.0

    # Kayıplar
    toplam_kayip_bar: float = 0.0
    toplam_kayip_emniyetli_bar: float = 0.0

    # Basınç
    statik_bar: float = 0.0
    pompa_gerekli_bar: float = 0.0

    # Değerlendirme
    hiz_kontrol_uygun: bool = True

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "NFPA 13 / TS 9812"

    def to_dict(self) -> dict:
        return {
            "sprinkler_adet": self.sprinkler_adet,
            "sprinkler_debi_ls": self.sprinkler_debi_ls,
            "toplam_debi_ls": self.toplam_debi_ls,
            "toplam_debi_m3h": self.toplam_debi_m3h,
            "bolum_detaylari": [dict(b) for b in self.bolum_detaylari],
            "sistem_ceza_faktoru": self.sistem_ceza_faktoru,
            "toplam_kayip_bar": self.toplam_kayip_bar,
            "toplam_kayip_emniyetli_bar": self.toplam_kayip_emniyetli_bar,
            "statik_bar": self.statik_bar,
            "pompa_gerekli_bar": self.pompa_gerekli_bar,
            "hiz_kontrol_uygun": self.hiz_kontrol_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BoruCapiSonucu":
        return cls(
            sprinkler_adet=int(d.get("sprinkler_adet", 0)),
            sprinkler_debi_ls=float(d.get("sprinkler_debi_ls", 0.0)),
            toplam_debi_ls=float(d.get("toplam_debi_ls", 0.0)),
            toplam_debi_m3h=float(d.get("toplam_debi_m3h", 0.0)),
            bolum_detaylari=list(d.get("bolum_detaylari", [])),
            sistem_ceza_faktoru=float(d.get("sistem_ceza_faktoru", 1.0)),
            toplam_kayip_bar=float(d.get("toplam_kayip_bar", 0.0)),
            toplam_kayip_emniyetli_bar=float(d.get("toplam_kayip_emniyetli_bar", 0.0)),
            statik_bar=float(d.get("statik_bar", 0.0)),
            pompa_gerekli_bar=float(d.get("pompa_gerekli_bar", 0.0)),
            hiz_kontrol_uygun=bool(d.get("hiz_kontrol_uygun", True)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "NFPA 13 / TS 9812"),
        )


# =====================================================================
#  5) YANGIN DAMPERİ — GİRDİ
# =====================================================================
@dataclass
class DamperGirdi:
    """Yangın damperi seçim girdileri (NFPA 80 / EN 1366-2)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Yangın Damperi Seçimi"

    # Kanal
    kanal_genislik_mm: float = 400.0
    kanal_yukseklik_mm: float = 300.0
    kanal_malzemesi: str = "Galvanizli Çelik"

    # Damper
    damper_tipi: str = "Mekanik Kapanan (Termal)"
    dayanim_sinifi: str = "EI 120"
    sicaklik_sinifi: str = "70°C"
    montaj_lokasyonu: str = "Duvardan Geçiş"

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "kanal_genislik_mm": self.kanal_genislik_mm,
            "kanal_yukseklik_mm": self.kanal_yukseklik_mm,
            "kanal_malzemesi": self.kanal_malzemesi,
            "damper_tipi": self.damper_tipi,
            "dayanim_sinifi": self.dayanim_sinifi,
            "sicaklik_sinifi": self.sicaklik_sinifi,
            "montaj_lokasyonu": self.montaj_lokasyonu,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "DamperGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Yangın Damperi Seçimi"),
            kanal_genislik_mm=float(d.get("kanal_genislik_mm", 400.0)),
            kanal_yukseklik_mm=float(d.get("kanal_yukseklik_mm", 300.0)),
            kanal_malzemesi=d.get("kanal_malzemesi", "Galvanizli Çelik"),
            damper_tipi=d.get("damper_tipi", "Mekanik Kapanan (Termal)"),
            dayanim_sinifi=d.get("dayanim_sinifi", "EI 120"),
            sicaklik_sinifi=d.get("sicaklik_sinifi", "70°C"),
            montaj_lokasyonu=d.get("montaj_lokasyonu", "Duvardan Geçiş"),
        )


# =====================================================================
#  5) YANGIN DAMPERİ — SONUÇ
# =====================================================================
@dataclass
class DamperSonucu:
    """Yangın damperi seçim sonuçları."""
    # Ölçü
    damper_alani_m2: float = 0.0
    secilen_genislik_mm: int = 0
    secilen_yukseklik_mm: int = 0
    boyut_uygun: bool = False

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "NFPA 80 / EN 1366-2"

    def to_dict(self) -> dict:
        return {
            "damper_alani_m2": self.damper_alani_m2,
            "secilen_genislik_mm": self.secilen_genislik_mm,
            "secilen_yukseklik_mm": self.secilen_yukseklik_mm,
            "boyut_uygun": self.boyut_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "DamperSonucu":
        return cls(
            damper_alani_m2=float(d.get("damper_alani_m2", 0.0)),
            secilen_genislik_mm=int(d.get("secilen_genislik_mm", 0)),
            secilen_yukseklik_mm=int(d.get("secilen_yukseklik_mm", 0)),
            boyut_uygun=bool(d.get("boyut_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "NFPA 80 / EN 1366-2"),
        )


# =====================================================================
#  6) YANGIN DOLABI — GİRDİ
# =====================================================================
@dataclass
class DolapGirdi:
    """Yangın dolabı seçim girdileri (NFPA 14 / TS 9812)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Yangın Dolabı Sistemi"

    # Dolap
    dolap_tipi: str = "Standart Yangın Dolabı (Camlı)"
    dolap_sayisi: int = 5
    eszaman: float = 0.5

    # Hidrolik
    debi_dolap_ls: float = 1.0
    basinc_dolap_bar: float = 4.0

    # Boru hattı
    boru_malzemesi: str = "Çelik (Siyah)"
    statik_m: float = 15.0
    ana_boru_uzunlugu_m: float = 30.0
    bransman_uzunlugu_m: float = 10.0

    # Fittings
    dirsek_adet: int = 3
    tbag_adet: int = 2
    dolap_baglanti_adet: int = 5

    # Emniyet
    emniyet_yuzde: float = 10.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "dolap_tipi": self.dolap_tipi,
            "dolap_sayisi": self.dolap_sayisi,
            "eszaman": self.eszaman,
            "debi_dolap_ls": self.debi_dolap_ls,
            "basinc_dolap_bar": self.basinc_dolap_bar,
            "boru_malzemesi": self.boru_malzemesi,
            "statik_m": self.statik_m,
            "ana_boru_uzunlugu_m": self.ana_boru_uzunlugu_m,
            "bransman_uzunlugu_m": self.bransman_uzunlugu_m,
            "dirsek_adet": self.dirsek_adet,
            "tbag_adet": self.tbag_adet,
            "dolap_baglanti_adet": self.dolap_baglanti_adet,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "DolapGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Yangın Dolabı Sistemi"),
            dolap_tipi=d.get("dolap_tipi", "Standart Yangın Dolabı (Camlı)"),
            dolap_sayisi=int(d.get("dolap_sayisi", 5)),
            eszaman=float(d.get("eszaman", 0.5)),
            debi_dolap_ls=float(d.get("debi_dolap_ls", 1.0)),
            basinc_dolap_bar=float(d.get("basinc_dolap_bar", 4.0)),
            boru_malzemesi=d.get("boru_malzemesi", "Çelik (Siyah)"),
            statik_m=float(d.get("statik_m", 15.0)),
            ana_boru_uzunlugu_m=float(d.get("ana_boru_uzunlugu_m", 30.0)),
            bransman_uzunlugu_m=float(d.get("bransman_uzunlugu_m", 10.0)),
            dirsek_adet=int(d.get("dirsek_adet", 3)),
            tbag_adet=int(d.get("tbag_adet", 2)),
            dolap_baglanti_adet=int(d.get("dolap_baglanti_adet", 5)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10.0)),
        )


# =====================================================================
#  6) YANGIN DOLABI — SONUÇ
# =====================================================================
@dataclass
class DolapSonucu:
    """Yangın dolabı seçim sonuçları."""
    # Debi
    toplam_debi_ls: float = 0.0
    toplam_debi_m3h: float = 0.0

    # Boru
    hesaplanan_cap_mm: float = 0.0
    secilen_dn: str = ""
    secilen_ic_cap_mm: float = 0.0
    gercek_hiz_ms: float = 0.0
    hiz_limiti_ms: float = 6.0

    # Fittings
    fittings_esdeger_m: float = 0.0
    toplam_esdeger_m: float = 0.0

    # Kayıplar
    deltaP_ana_bar: float = 0.0
    deltaP_fitting_bar: float = 0.0
    deltaP_bransman_bar: float = 0.0
    deltaP_toplam_bar: float = 0.0
    deltaP_emniyetli_bar: float = 0.0

    # Basınç
    statik_bar: float = 0.0
    dolap_cikis_bar: float = 4.0
    pompa_gerekli_bar: float = 0.0

    # Değerlendirme
    hiz_uygun: bool = False

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "NFPA 14 / TS 9812"

    def to_dict(self) -> dict:
        return {
            "toplam_debi_ls": self.toplam_debi_ls,
            "toplam_debi_m3h": self.toplam_debi_m3h,
            "hesaplanan_cap_mm": self.hesaplanan_cap_mm,
            "secilen_dn": self.secilen_dn,
            "secilen_ic_cap_mm": self.secilen_ic_cap_mm,
            "gercek_hiz_ms": self.gercek_hiz_ms,
            "hiz_limiti_ms": self.hiz_limiti_ms,
            "fittings_esdeger_m": self.fittings_esdeger_m,
            "toplam_esdeger_m": self.toplam_esdeger_m,
            "deltaP_ana_bar": self.deltaP_ana_bar,
            "deltaP_fitting_bar": self.deltaP_fitting_bar,
            "deltaP_bransman_bar": self.deltaP_bransman_bar,
            "deltaP_toplam_bar": self.deltaP_toplam_bar,
            "deltaP_emniyetli_bar": self.deltaP_emniyetli_bar,
            "statik_bar": self.statik_bar,
            "dolap_cikis_bar": self.dolap_cikis_bar,
            "pompa_gerekli_bar": self.pompa_gerekli_bar,
            "hiz_uygun": self.hiz_uygun,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "DolapSonucu":
        return cls(
            toplam_debi_ls=float(d.get("toplam_debi_ls", 0.0)),
            toplam_debi_m3h=float(d.get("toplam_debi_m3h", 0.0)),
            hesaplanan_cap_mm=float(d.get("hesaplanan_cap_mm", 0.0)),
            secilen_dn=d.get("secilen_dn", ""),
            secilen_ic_cap_mm=float(d.get("secilen_ic_cap_mm", 0.0)),
            gercek_hiz_ms=float(d.get("gercek_hiz_ms", 0.0)),
            hiz_limiti_ms=float(d.get("hiz_limiti_ms", 6.0)),
            fittings_esdeger_m=float(d.get("fittings_esdeger_m", 0.0)),
            toplam_esdeger_m=float(d.get("toplam_esdeger_m", 0.0)),
            deltaP_ana_bar=float(d.get("deltaP_ana_bar", 0.0)),
            deltaP_fitting_bar=float(d.get("deltaP_fitting_bar", 0.0)),
            deltaP_bransman_bar=float(d.get("deltaP_bransman_bar", 0.0)),
            deltaP_toplam_bar=float(d.get("deltaP_toplam_bar", 0.0)),
            deltaP_emniyetli_bar=float(d.get("deltaP_emniyetli_bar", 0.0)),
            statik_bar=float(d.get("statik_bar", 0.0)),
            dolap_cikis_bar=float(d.get("dolap_cikis_bar", 4.0)),
            pompa_gerekli_bar=float(d.get("pompa_gerekli_bar", 0.0)),
            hiz_uygun=bool(d.get("hiz_uygun", False)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "NFPA 14 / TS 9812"),
        )


# =====================================================================
#  7) HİDROLİK ENTEGRE — GİRDİ
# =====================================================================
@dataclass
class HidrolikGirdi:
    """Yangın hidrolik entegre hesap girdileri (NFPA 13/14/20)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Yangın Hidrolik Hesap"

    # Sistem
    sistem_tipi: str = "Sprinkler"
    boru_malzemesi: str = "Çelik (Siyah)"
    statik_m: float = 20.0

    # Sprinkler bileşeni
    tehlike_sinifi: str = "Orta Tehlike Grup 1"
    k_faktoru: str = "K-80"
    koruma_alani_m2: float = 150.0

    # Dolap bileşeni
    dolap_sayisi: int = 2
    dolap_debi_ls: float = 1.0
    dolap_basinc_bar: float = 4.0

    # Hidrant bileşeni
    hidrant_sayisi: int = 1
    hidrant_debi_ls: float = 5.0
    hidrant_basinc_bar: float = 3.0

    # Boru hattı
    ana_boru_uzunlugu_m: float = 50.0
    bransman_uzunlugu_m: float = 15.0
    dirsek_adet: int = 4
    tbag_adet: int = 3
    baglanti_sayisi: int = 5

    # Emniyet
    emniyet_yuzde: float = 10.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "sistem_tipi": self.sistem_tipi,
            "boru_malzemesi": self.boru_malzemesi,
            "statik_m": self.statik_m,
            "tehlike_sinifi": self.tehlike_sinifi,
            "k_faktoru": self.k_faktoru,
            "koruma_alani_m2": self.koruma_alani_m2,
            "dolap_sayisi": self.dolap_sayisi,
            "dolap_debi_ls": self.dolap_debi_ls,
            "dolap_basinc_bar": self.dolap_basinc_bar,
            "hidrant_sayisi": self.hidrant_sayisi,
            "hidrant_debi_ls": self.hidrant_debi_ls,
            "hidrant_basinc_bar": self.hidrant_basinc_bar,
            "ana_boru_uzunlugu_m": self.ana_boru_uzunlugu_m,
            "bransman_uzunlugu_m": self.bransman_uzunlugu_m,
            "dirsek_adet": self.dirsek_adet,
            "tbag_adet": self.tbag_adet,
            "baglanti_sayisi": self.baglanti_sayisi,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HidrolikGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Yangın Hidrolik Hesap"),
            sistem_tipi=d.get("sistem_tipi", "Sprinkler"),
            boru_malzemesi=d.get("boru_malzemesi", "Çelik (Siyah)"),
            statik_m=float(d.get("statik_m", 20.0)),
            tehlike_sinifi=d.get("tehlike_sinifi", "Orta Tehlike Grup 1"),
            k_faktoru=d.get("k_faktoru", "K-80"),
            koruma_alani_m2=float(d.get("koruma_alani_m2", 150.0)),
            dolap_sayisi=int(d.get("dolap_sayisi", 2)),
            dolap_debi_ls=float(d.get("dolap_debi_ls", 1.0)),
            dolap_basinc_bar=float(d.get("dolap_basinc_bar", 4.0)),
            hidrant_sayisi=int(d.get("hidrant_sayisi", 1)),
            hidrant_debi_ls=float(d.get("hidrant_debi_ls", 5.0)),
            hidrant_basinc_bar=float(d.get("hidrant_basinc_bar", 3.0)),
            ana_boru_uzunlugu_m=float(d.get("ana_boru_uzunlugu_m", 50.0)),
            bransman_uzunlugu_m=float(d.get("bransman_uzunlugu_m", 15.0)),
            dirsek_adet=int(d.get("dirsek_adet", 4)),
            tbag_adet=int(d.get("tbag_adet", 3)),
            baglanti_sayisi=int(d.get("baglanti_sayisi", 5)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10.0)),
        )


# =====================================================================
#  7) HİDROLİK ENTEGRE — SONUÇ
# =====================================================================
@dataclass
class HidrolikSonucu:
    """Yangın hidrolik entegre hesap sonuçları."""
    # Sistem bileşenleri
    sistem_detaylari: List[str] = field(default_factory=list)
    toplam_debi_ls: float = 0.0
    toplam_debi_m3h: float = 0.0
    kritik_basinc_bar: float = 0.0

    # Boru
    secilen_dn: str = ""
    secilen_ic_cap_mm: float = 0.0
    gercek_hiz_ms: float = 0.0

    # Kayıplar (bar)
    deltaP_ana_bar: float = 0.0
    deltaP_bransman_bar: float = 0.0
    deltaP_kompensator_bar: float = 0.0
    toplam_kayip_bar: float = 0.0
    toplam_kayip_emniyetli_bar: float = 0.0

    # Basınç
    statik_bar: float = 0.0
    pompa_gerekli_bar: float = 0.0

    # Jokey pompa
    jokey_debi_m3h: float = 0.0
    jokey_basinc_bar: float = 0.0

    # Sismik
    sismik_yuk_kgf: float = 0.0

    # Depo
    depo_net_m3: float = 0.0
    depo_brut_m3: float = 0.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "NFPA 13/14/20 / TS 9812"

    def to_dict(self) -> dict:
        return {
            "sistem_detaylari": list(self.sistem_detaylari),
            "toplam_debi_ls": self.toplam_debi_ls,
            "toplam_debi_m3h": self.toplam_debi_m3h,
            "kritik_basinc_bar": self.kritik_basinc_bar,
            "secilen_dn": self.secilen_dn,
            "secilen_ic_cap_mm": self.secilen_ic_cap_mm,
            "gercek_hiz_ms": self.gercek_hiz_ms,
            "deltaP_ana_bar": self.deltaP_ana_bar,
            "deltaP_bransman_bar": self.deltaP_bransman_bar,
            "deltaP_kompensator_bar": self.deltaP_kompensator_bar,
            "toplam_kayip_bar": self.toplam_kayip_bar,
            "toplam_kayip_emniyetli_bar": self.toplam_kayip_emniyetli_bar,
            "statik_bar": self.statik_bar,
            "pompa_gerekli_bar": self.pompa_gerekli_bar,
            "jokey_debi_m3h": self.jokey_debi_m3h,
            "jokey_basinc_bar": self.jokey_basinc_bar,
            "sismik_yuk_kgf": self.sismik_yuk_kgf,
            "depo_net_m3": self.depo_net_m3,
            "depo_brut_m3": self.depo_brut_m3,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HidrolikSonucu":
        return cls(
            sistem_detaylari=list(d.get("sistem_detaylari", [])),
            toplam_debi_ls=float(d.get("toplam_debi_ls", 0.0)),
            toplam_debi_m3h=float(d.get("toplam_debi_m3h", 0.0)),
            kritik_basinc_bar=float(d.get("kritik_basinc_bar", 0.0)),
            secilen_dn=d.get("secilen_dn", ""),
            secilen_ic_cap_mm=float(d.get("secilen_ic_cap_mm", 0.0)),
            gercek_hiz_ms=float(d.get("gercek_hiz_ms", 0.0)),
            deltaP_ana_bar=float(d.get("deltaP_ana_bar", 0.0)),
            deltaP_bransman_bar=float(d.get("deltaP_bransman_bar", 0.0)),
            deltaP_kompensator_bar=float(d.get("deltaP_kompensator_bar", 0.0)),
            toplam_kayip_bar=float(d.get("toplam_kayip_bar", 0.0)),
            toplam_kayip_emniyetli_bar=float(d.get("toplam_kayip_emniyetli_bar", 0.0)),
            statik_bar=float(d.get("statik_bar", 0.0)),
            pompa_gerekli_bar=float(d.get("pompa_gerekli_bar", 0.0)),
            jokey_debi_m3h=float(d.get("jokey_debi_m3h", 0.0)),
            jokey_basinc_bar=float(d.get("jokey_basinc_bar", 0.0)),
            sismik_yuk_kgf=float(d.get("sismik_yuk_kgf", 0.0)),
            depo_net_m3=float(d.get("depo_net_m3", 0.0)),
            depo_brut_m3=float(d.get("depo_brut_m3", 0.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "NFPA 13/14/20 / TS 9812"),
        )


# =====================================================================
#  8) YANGIN POMPASI — GİRDİ
# =====================================================================
@dataclass
class PompaGirdi:
    """Yangın pompası seçim girdileri (NFPA 20)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Yangın Pompası Seçimi"

    # Sistem
    sistem_tipi: str = "Sprinkler + Hidrant"
    pompa_tipi: str = "Yatay Santrifüj (End-suction)"

    # Hidrolik
    debi_ls: float = 25.0
    basinc_bar: float = 8.0

    # Verim
    verim_yuzde: float = 75.0
    motor_verim_yuzde: float = 92.0
    emniyet_yuzde: float = 10.0

    # Yedek
    yedek_pompa: str = "Evet (1 Asıl + 1 Yedek)"

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "sistem_tipi": self.sistem_tipi,
            "pompa_tipi": self.pompa_tipi,
            "debi_ls": self.debi_ls,
            "basinc_bar": self.basinc_bar,
            "verim_yuzde": self.verim_yuzde,
            "motor_verim_yuzde": self.motor_verim_yuzde,
            "emniyet_yuzde": self.emniyet_yuzde,
            "yedek_pompa": self.yedek_pompa,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "PompaGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Yangın Pompası Seçimi"),
            sistem_tipi=d.get("sistem_tipi", "Sprinkler + Hidrant"),
            pompa_tipi=d.get("pompa_tipi", "Yatay Santrifüj (End-suction)"),
            debi_ls=float(d.get("debi_ls", 25.0)),
            basinc_bar=float(d.get("basinc_bar", 8.0)),
            verim_yuzde=float(d.get("verim_yuzde", 75.0)),
            motor_verim_yuzde=float(d.get("motor_verim_yuzde", 92.0)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10.0)),
            yedek_pompa=d.get("yedek_pompa", "Evet (1 Asıl + 1 Yedek)"),
        )


# =====================================================================
#  8) YANGIN POMPASI — SONUÇ
# =====================================================================
@dataclass
class PompaSonucu:
    """Yangın pompası seçim sonuçları."""
    # Nominal
    debi_m3h: float = 0.0
    basinc_bar: float = 0.0
    h_mss: float = 0.0

    # Performans
    churn_bar: float = 0.0
    performans_150_debi_m3h: float = 0.0

    # Test hattı
    test_hatti_cap: str = ""

    # Güç
    pompa_kw: float = 0.0

    # Jokey
    jokey_debi_m3h: float = 0.0
    jokey_basinc_bar: float = 0.0
    jokey_kw: float = 0.0

    # Yedek
    yedek_durum: str = ""

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "NFPA 20"

    def to_dict(self) -> dict:
        return {
            "debi_m3h": self.debi_m3h,
            "basinc_bar": self.basinc_bar,
            "h_mss": self.h_mss,
            "churn_bar": self.churn_bar,
            "performans_150_debi_m3h": self.performans_150_debi_m3h,
            "test_hatti_cap": self.test_hatti_cap,
            "pompa_kw": self.pompa_kw,
            "jokey_debi_m3h": self.jokey_debi_m3h,
            "jokey_basinc_bar": self.jokey_basinc_bar,
            "jokey_kw": self.jokey_kw,
            "yedek_durum": self.yedek_durum,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "PompaSonucu":
        return cls(
            debi_m3h=float(d.get("debi_m3h", 0.0)),
            basinc_bar=float(d.get("basinc_bar", 0.0)),
            h_mss=float(d.get("h_mss", 0.0)),
            churn_bar=float(d.get("churn_bar", 0.0)),
            performans_150_debi_m3h=float(d.get("performans_150_debi_m3h", 0.0)),
            test_hatti_cap=d.get("test_hatti_cap", ""),
            pompa_kw=float(d.get("pompa_kw", 0.0)),
            jokey_debi_m3h=float(d.get("jokey_debi_m3h", 0.0)),
            jokey_basinc_bar=float(d.get("jokey_basinc_bar", 0.0)),
            jokey_kw=float(d.get("jokey_kw", 0.0)),
            yedek_durum=d.get("yedek_durum", ""),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "NFPA 20"),
        )


# =====================================================================
#  9) GAZLI SÖNDÜRME — GİRDİ
# =====================================================================
@dataclass
class GazliGirdi:
    """Gazlı yangın söndürme sistemi girdileri (NFPA 2001 / ISO 14520)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Gazlı Yangın Söndürme"

    # Gaz
    gaz_tipi: str = "FM200 (HFC-227ea)"

    # Koruma hacmi
    koruma_alani_m2: float = 100.0
    koruma_yukseklik_m: float = 3.5
    sizinti_faktoru: float = 0.1

    # Nozul
    nozul_tipi: str = "Dairesel"
    nozul_max_alan_m2: float = 20.0

    # Emniyet
    emniyet_yuzde: float = 10.0

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "gaz_tipi": self.gaz_tipi,
            "koruma_alani_m2": self.koruma_alani_m2,
            "koruma_yukseklik_m": self.koruma_yukseklik_m,
            "sizinti_faktoru": self.sizinti_faktoru,
            "nozul_tipi": self.nozul_tipi,
            "nozul_max_alan_m2": self.nozul_max_alan_m2,
            "emniyet_yuzde": self.emniyet_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "GazliGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Gazlı Yangın Söndürme"),
            gaz_tipi=d.get("gaz_tipi", "FM200 (HFC-227ea)"),
            koruma_alani_m2=float(d.get("koruma_alani_m2", 100.0)),
            koruma_yukseklik_m=float(d.get("koruma_yukseklik_m", 3.5)),
            sizinti_faktoru=float(d.get("sizinti_faktoru", 0.1)),
            nozul_tipi=d.get("nozul_tipi", "Dairesel"),
            nozul_max_alan_m2=float(d.get("nozul_max_alan_m2", 20.0)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10.0)),
        )


# =====================================================================
#  9) GAZLI SÖNDÜRME — SONUÇ
# =====================================================================
@dataclass
class GazliSonucu:
    """Gazlı yangın söndürme sistemi sonuçları."""
    # Hacim
    brut_hacim_m3: float = 0.0
    efektif_hacim_m3: float = 0.0

    # Yoğunluk
    tasarim_yogunluk_kg_m3: float = 0.35

    # Gaz
    net_gaz_kg: float = 0.0
    toplam_gaz_kg: float = 0.0

    # Tüp
    tup_kapasite_kg: float = 50.0
    tup_sayisi: int = 0
    tup_basinc_bar: float = 25.0

    # Nozul
    nozul_sayisi: int = 0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "NFPA 2001 / ISO 14520"

    def to_dict(self) -> dict:
        return {
            "brut_hacim_m3": self.brut_hacim_m3,
            "efektif_hacim_m3": self.efektif_hacim_m3,
            "tasarim_yogunluk_kg_m3": self.tasarim_yogunluk_kg_m3,
            "net_gaz_kg": self.net_gaz_kg,
            "toplam_gaz_kg": self.toplam_gaz_kg,
            "tup_kapasite_kg": self.tup_kapasite_kg,
            "tup_sayisi": self.tup_sayisi,
            "tup_basinc_bar": self.tup_basinc_bar,
            "nozul_sayisi": self.nozul_sayisi,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "GazliSonucu":
        return cls(
            brut_hacim_m3=float(d.get("brut_hacim_m3", 0.0)),
            efektif_hacim_m3=float(d.get("efektif_hacim_m3", 0.0)),
            tasarim_yogunluk_kg_m3=float(d.get("tasarim_yogunluk_kg_m3", 0.35)),
            net_gaz_kg=float(d.get("net_gaz_kg", 0.0)),
            toplam_gaz_kg=float(d.get("toplam_gaz_kg", 0.0)),
            tup_kapasite_kg=float(d.get("tup_kapasite_kg", 50.0)),
            tup_sayisi=int(d.get("tup_sayisi", 0)),
            tup_basinc_bar=float(d.get("tup_basinc_bar", 25.0)),
            nozul_sayisi=int(d.get("nozul_sayisi", 0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "NFPA 2001 / ISO 14520"),
        )


# =====================================================================
#  10) YANGIN SU DEPOSU — GİRDİ
# =====================================================================
@dataclass
class DepoGirdi:
    """Yangın su deposu hesap girdileri (NFPA 22 / TS EN 12845)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Yangın Su Deposu"

    # Tehlike
    tehlike_sinifi: str = "Orta Tehlike - Grup 1 (Ordinary 1)"

    # Debiler
    q_sprinkler_ls: float = 6.5
    q_dolap_ls: float = 1.0
    q_hidrant_ls: float = 5.0

    # Emniyet
    emniyet_yuzde: float = 10.0

    # Geometri
    depo_yukseklik_m: float = 2.5

    def to_dict(self) -> dict:
        return {
            "id": self.id, "tag": self.tag, "proje_adi": self.proje_adi,
            "tehlike_sinifi": self.tehlike_sinifi,
            "q_sprinkler_ls": self.q_sprinkler_ls,
            "q_dolap_ls": self.q_dolap_ls,
            "q_hidrant_ls": self.q_hidrant_ls,
            "emniyet_yuzde": self.emniyet_yuzde,
            "depo_yukseklik_m": self.depo_yukseklik_m,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "DepoGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Yangın Su Deposu"),
            tehlike_sinifi=d.get("tehlike_sinifi", "Orta Tehlike - Grup 1 (Ordinary 1)"),
            q_sprinkler_ls=float(d.get("q_sprinkler_ls", 6.5)),
            q_dolap_ls=float(d.get("q_dolap_ls", 1.0)),
            q_hidrant_ls=float(d.get("q_hidrant_ls", 5.0)),
            emniyet_yuzde=float(d.get("emniyet_yuzde", 10.0)),
            depo_yukseklik_m=float(d.get("depo_yukseklik_m", 2.5)),
        )


# =====================================================================
#  10) YANGIN SU DEPOSU — SONUÇ
# =====================================================================
@dataclass
class DepoSonucu:
    """Yangın su deposu hesap sonuçları."""
    # Süre
    sure_dk: float = 60.0

    # Debi
    toplam_debi_ls: float = 0.0
    toplam_debi_m3h: float = 0.0

    # Hacim
    v_net_m3: float = 0.0
    v_brut_m3: float = 0.0

    # Boyut
    onerilen_genislik_m: float = 0.0
    onerilen_uzunluk_m: float = 0.0
    onerilen_yukseklik_m: float = 0.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "NFPA 22 / TS EN 12845 / Ek-8/A"

    def to_dict(self) -> dict:
        return {
            "sure_dk": self.sure_dk,
            "toplam_debi_ls": self.toplam_debi_ls,
            "toplam_debi_m3h": self.toplam_debi_m3h,
            "v_net_m3": self.v_net_m3,
            "v_brut_m3": self.v_brut_m3,
            "onerilen_genislik_m": self.onerilen_genislik_m,
            "onerilen_uzunluk_m": self.onerilen_uzunluk_m,
            "onerilen_yukseklik_m": self.onerilen_yukseklik_m,
            "uyarilar": list(self.uyarilar),
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "DepoSonucu":
        return cls(
            sure_dk=float(d.get("sure_dk", 60.0)),
            toplam_debi_ls=float(d.get("toplam_debi_ls", 0.0)),
            toplam_debi_m3h=float(d.get("toplam_debi_m3h", 0.0)),
            v_net_m3=float(d.get("v_net_m3", 0.0)),
            v_brut_m3=float(d.get("v_brut_m3", 0.0)),
            onerilen_genislik_m=float(d.get("onerilen_genislik_m", 0.0)),
            onerilen_uzunluk_m=float(d.get("onerilen_uzunluk_m", 0.0)),
            onerilen_yukseklik_m=float(d.get("onerilen_yukseklik_m", 0.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "NFPA 22 / TS EN 12845 / Ek-8/A"),
        )


# =====================================================================
#  YANGIN PROJESİ — ÜST SINIF (DOSYANIN EN SONUNDA)
# =====================================================================
@dataclass
class YanginProjesi:
    """Bir projeye ait tüm yangın sistemleri.

    Bu sınıf 10 modülün tüm girdi ve sonuçlarını bir arada tutar.
    Motor (core/engines/yangin_motoru.py) bu sınıfı alır, tüm modülleri
    sırayla hesaplar, sonuçları doldurur.
    """
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    proje_adi: str = "Yangın Projesi"
    proje_kodu: str = ""
    musteri: str = ""
    tarih: str = ""
    hazirlayan: str = ""

    # Modül 1: Hidrant
    hidrant: Optional[HidrantGirdi] = None
    hidrant_sonuc: Optional[HidrantSonucu] = None

    # Modül 2: Sprinkler
    sprinkler: Optional[SprinklerGirdi] = None
    sprinkler_sonuc: Optional[SprinklerSonucu] = None

    # Modül 3: Algılama
    algilama: Optional[AlgilamaGirdi] = None
    algilama_sonuc: Optional[AlgilamaSonucu] = None

    # Modül 4: Boru Çapı
    boru_capi: Optional[BoruCapiGirdi] = None
    boru_capi_sonuc: Optional[BoruCapiSonucu] = None

    # Modül 5: Damper
    damper: Optional[DamperGirdi] = None
    damper_sonuc: Optional[DamperSonucu] = None

    # Modül 6: Dolap
    dolap: Optional[DolapGirdi] = None
    dolap_sonuc: Optional[DolapSonucu] = None

    # Modül 7: Hidrolik Entegre
    hidrolik: Optional[HidrolikGirdi] = None
    hidrolik_sonuc: Optional[HidrolikSonucu] = None

    # Modül 8: Pompa
    pompa: Optional[PompaGirdi] = None
    pompa_sonuc: Optional[PompaSonucu] = None

    # Modül 9: Gazlı Söndürme
    gazli: Optional[GazliGirdi] = None
    gazli_sonuc: Optional[GazliSonucu] = None

    # Modül 10: Su Deposu
    depo: Optional[DepoGirdi] = None
    depo_sonuc: Optional[DepoSonucu] = None

    # Notlar
    notlar: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "proje_adi": self.proje_adi,
            "proje_kodu": self.proje_kodu,
            "musteri": self.musteri,
            "tarih": self.tarih,
            "hazirlayan": self.hazirlayan,
            "hidrant": self.hidrant.to_dict() if self.hidrant else None,
            "hidrant_sonuc": self.hidrant_sonuc.to_dict() if self.hidrant_sonuc else None,
            "sprinkler": self.sprinkler.to_dict() if self.sprinkler else None,
            "sprinkler_sonuc": self.sprinkler_sonuc.to_dict() if self.sprinkler_sonuc else None,
            "algilama": self.algilama.to_dict() if self.algilama else None,
            "algilama_sonuc": self.algilama_sonuc.to_dict() if self.algilama_sonuc else None,
            "boru_capi": self.boru_capi.to_dict() if self.boru_capi else None,
            "boru_capi_sonuc": self.boru_capi_sonuc.to_dict() if self.boru_capi_sonuc else None,
            "damper": self.damper.to_dict() if self.damper else None,
            "damper_sonuc": self.damper_sonuc.to_dict() if self.damper_sonuc else None,
            "dolap": self.dolap.to_dict() if self.dolap else None,
            "dolap_sonuc": self.dolap_sonuc.to_dict() if self.dolap_sonuc else None,
            "hidrolik": self.hidrolik.to_dict() if self.hidrolik else None,
            "hidrolik_sonuc": self.hidrolik_sonuc.to_dict() if self.hidrolik_sonuc else None,
            "pompa": self.pompa.to_dict() if self.pompa else None,
            "pompa_sonuc": self.pompa_sonuc.to_dict() if self.pompa_sonuc else None,
            "gazli": self.gazli.to_dict() if self.gazli else None,
            "gazli_sonuc": self.gazli_sonuc.to_dict() if self.gazli_sonuc else None,
            "depo": self.depo.to_dict() if self.depo else None,
            "depo_sonuc": self.depo_sonuc.to_dict() if self.depo_sonuc else None,
            "notlar": self.notlar,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "YanginProjesi":
        def _load(key_girdi: str, key_sonuc: str, cls_girdi, cls_sonuc):
            g = d.get(key_girdi)
            s = d.get(key_sonuc)
            return (
                cls_girdi.from_dict(g) if g else None,
                cls_sonuc.from_dict(s) if s else None,
            )

        hg, hs = _load("hidrant", "hidrant_sonuc", HidrantGirdi, HidrantSonucu)
        sg, ss = _load("sprinkler", "sprinkler_sonuc", SprinklerGirdi, SprinklerSonucu)
        ag, as_ = _load("algilama", "algilama_sonuc", AlgilamaGirdi, AlgilamaSonucu)
        bg, bs = _load("boru_capi", "boru_capi_sonuc", BoruCapiGirdi, BoruCapiSonucu)
        dg, ds = _load("damper", "damper_sonuc", DamperGirdi, DamperSonucu)
        dog, dos = _load("dolap", "dolap_sonuc", DolapGirdi, DolapSonucu)
        hdg, hds = _load("hidrolik", "hidrolik_sonuc", HidrolikGirdi, HidrolikSonucu)
        pg, ps = _load("pompa", "pompa_sonuc", PompaGirdi, PompaSonucu)
        gg, gs = _load("gazli", "gazli_sonuc", GazliGirdi, GazliSonucu)
        deg, des = _load("depo", "depo_sonuc", DepoGirdi, DepoSonucu)

        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            proje_adi=d.get("proje_adi", "Yangın Projesi"),
            proje_kodu=d.get("proje_kodu", ""),
            musteri=d.get("musteri", ""),
            tarih=d.get("tarih", ""),
            hazirlayan=d.get("hazirlayan", ""),
            hidrant=hg, hidrant_sonuc=hs,
            sprinkler=sg, sprinkler_sonuc=ss,
            algilama=ag, algilama_sonuc=as_,
            boru_capi=bg, boru_capi_sonuc=bs,
            damper=dg, damper_sonuc=ds,
            dolap=dog, dolap_sonuc=dos,
            hidrolik=hdg, hidrolik_sonuc=hds,
            pompa=pg, pompa_sonuc=ps,
            gazli=gg, gazli_sonuc=gs,
            depo=deg, depo_sonuc=des,
            notlar=d.get("notlar", ""),
        )