# core/models/havuz.py
"""
Havuz sistemleri veri modelleri.

12 modül için GİRDİ ve SONUÇ dataclass'ları:
  1) Havuz hacmi
  2) Havuz su dengesi (taşma, telafi)
  3) Havuz sirkülasyon (turnover)
  4) Havuz filtrasyon
  5) Havuz ısı kaybı (buharlaşma, iletim, konveksiyon, radyasyon)
  6) Havuz ısıtma yükü
  7) Havuz kimyasal dozaj (pH, klor)
  8) Havuz pompa seçimi
  9) Havuz borulama ve dengeleme
  10) Kapalı havuz nem alma
  11) Süs havuzu / fıskiye
  12) Buhar/kondens entegrasyonu

Kural: Sadece VERİ taşır. Hesap YOK.
Hesap: core/engines/havuz_motoru.py

Referans: data/references/havuz_katalog.py

Düzenleme notu (29.09.2026):
  * HavuzProjesi sınıfı dosyanın EN SONUNA (ileri referans sorunu)
  * ASCII uyumu (Türkçe karakter yok değişken adlarında)
  * to_dict / from_dict standart
"""

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


# =====================================================================
#  1) HAVUZ HACMİ — GİRDİ
# =====================================================================
@dataclass
class HavuzHacmiGirdi:
    """Havuz hacmi ve geometri hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Havuz Hacmi"

    # Havuz tipi ve şekil
    havuz_tipi: str = "yuzme_ozel"  # katalog: HAVUZ_TIPLERI
    sekil: str = "dikdortgen"  # katalog: HAVUZ_SEKILLERI

    # Geometri (dikdörtgen/kare/L için)
    uzunluk_m: float = 10.0
    genislik_m: float = 5.0
    derinlik_sig_m: float = 1.2
    derinlik_derin_m: float = 1.5

    # Oval/daire için (sekil != dikdortgen ise)
    cap_m: float = 0.0  # daire/oval çap
    buyuk_eksen_m: float = 0.0  # oval
    kucuk_eksen_m: float = 0.0  # oval

    # Serbest form için
    ozel_hacim_m3: float = 0.0  # kullanıcı tanımlı
    ozel_alan_m2: float = 0.0  # kullanıcı tanımlı

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "sekil": self.sekil,
            "uzunluk_m": self.uzunluk_m,
            "genislik_m": self.genislik_m,
            "derinlik_sig_m": self.derinlik_sig_m,
            "derinlik_derin_m": self.derinlik_derin_m,
            "cap_m": self.cap_m,
            "buyuk_eksen_m": self.buyuk_eksen_m,
            "kucuk_eksen_m": self.kucuk_eksen_m,
            "ozel_hacim_m3": self.ozel_hacim_m3,
            "ozel_alan_m2": self.ozel_alan_m2,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzHacmiGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Havuz Hacmi"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            sekil=d.get("sekil", "dikdortgen"),
            uzunluk_m=float(d.get("uzunluk_m", 10.0)),
            genislik_m=float(d.get("genislik_m", 5.0)),
            derinlik_sig_m=float(d.get("derinlik_sig_m", 1.2)),
            derinlik_derin_m=float(d.get("derinlik_derin_m", 1.5)),
            cap_m=float(d.get("cap_m", 0.0)),
            buyuk_eksen_m=float(d.get("buyuk_eksen_m", 0.0)),
            kucuk_eksen_m=float(d.get("kucuk_eksen_m", 0.0)),
            ozel_hacim_m3=float(d.get("ozel_hacim_m3", 0.0)),
            ozel_alan_m2=float(d.get("ozel_alan_m2", 0.0)),
        )


# =====================================================================
#  1) HAVUZ HACMİ — SONUÇ
# =====================================================================
@dataclass
class HavuzHacmiSonucu:
    """Havuz hacmi ve geometri hesap sonuçları."""
    # Hesaplanan değerler
    su_hacmi_m3: float = 0.0
    su_yuzey_alani_m2: float = 0.0
    ortalama_derinlik_m: float = 0.0
    cevre_m: float = 0.0  # taşma kanalı için

    # Isı kaybı için hazırlık
    toplam_ic_yuzey_m2: float = 0.0  # duvar + taban
    su_kutlesi_kg: float = 0.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "DIN 19643-1"

    def to_dict(self) -> dict:
        return {
            "su_hacmi_m3": self.su_hacmi_m3,
            "su_yuzey_alani_m2": self.su_yuzey_alani_m2,
            "ortalama_derinlik_m": self.ortalama_derinlik_m,
            "cevre_m": self.cevre_m,
            "toplam_ic_yuzey_m2": self.toplam_ic_yuzey_m2,
            "su_kutlesi_kg": self.su_kutlesi_kg,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzHacmiSonucu":
        return cls(
            su_hacmi_m3=float(d.get("su_hacmi_m3", 0.0)),
            su_yuzey_alani_m2=float(d.get("su_yuzey_alani_m2", 0.0)),
            ortalama_derinlik_m=float(d.get("ortalama_derinlik_m", 0.0)),
            cevre_m=float(d.get("cevre_m", 0.0)),
            toplam_ic_yuzey_m2=float(d.get("toplam_ic_yuzey_m2", 0.0)),
            su_kutlesi_kg=float(d.get("su_kutlesi_kg", 0.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "DIN 19643-1"),
        )


# =====================================================================
#  2) HAVUZ SU DENGESİ — GİRDİ
# =====================================================================
@dataclass
class HavuzSuDengesiGirdi:
    """Havuz su dengesi (taşma, telafi, taze su) hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Havuz Su Dengesi"

    # Bağlantı
    havuz_tipi: str = "yuzme_ozel"
    su_hacmi_m3: float = 67.5
    su_yuzey_alani_m2: float = 50.0

    # Kullanım
    kisi_sayisi: int = 10
    gunluk_kullanim_saati: float = 8.0

    # Taze su ihtiyacı
    taze_su_kisi_basi_l_saat: float = 30.0  # katalogdan
    gunluk_taze_su_yuzde: float = 5.0  # katalogdan

    # Taşma ve denge
    tasma_var: bool = True
    denge_tanki_var: bool = True
    tasma_yuksekligi_mm: float = 5.0

    # Telafi (buharlaşma)
    buharlasma_kayip_yuzde: float = 1.0  # günlük
    ruzgar_kayip_yuzde: float = 0.5

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "su_hacmi_m3": self.su_hacmi_m3,
            "su_yuzey_alani_m2": self.su_yuzey_alani_m2,
            "kisi_sayisi": self.kisi_sayisi,
            "gunluk_kullanim_saati": self.gunluk_kullanim_saati,
            "taze_su_kisi_basi_l_saat": self.taze_su_kisi_basi_l_saat,
            "gunluk_taze_su_yuzde": self.gunluk_taze_su_yuzde,
            "tasma_var": self.tasma_var,
            "denge_tanki_var": self.denge_tanki_var,
            "tasma_yuksekligi_mm": self.tasma_yuksekligi_mm,
            "buharlasma_kayip_yuzde": self.buharlasma_kayip_yuzde,
            "ruzgar_kayip_yuzde": self.ruzgar_kayip_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzSuDengesiGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Havuz Su Dengesi"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            su_hacmi_m3=float(d.get("su_hacmi_m3", 67.5)),
            su_yuzey_alani_m2=float(d.get("su_yuzey_alani_m2", 50.0)),
            kisi_sayisi=int(d.get("kisi_sayisi", 10)),
            gunluk_kullanim_saati=float(d.get("gunluk_kullanim_saati", 8.0)),
            taze_su_kisi_basi_l_saat=float(d.get("taze_su_kisi_basi_l_saat", 30.0)),
            gunluk_taze_su_yuzde=float(d.get("gunluk_taze_su_yuzde", 5.0)),
            tasma_var=bool(d.get("tasma_var", True)),
            denge_tanki_var=bool(d.get("denge_tanki_var", True)),
            tasma_yuksekligi_mm=float(d.get("tasma_yuksekligi_mm", 5.0)),
            buharlasma_kayip_yuzde=float(d.get("buharlasma_kayip_yuzde", 1.0)),
            ruzgar_kayip_yuzde=float(d.get("ruzgar_kayip_yuzde", 0.5)),
        )


# =====================================================================
#  2) HAVUZ SU DENGESİ — SONUÇ
# =====================================================================
@dataclass
class HavuzSuDengesiSonucu:
    """Havuz su dengesi hesap sonuçları."""
    # Taze su ihtiyacı
    gunluk_taze_su_m3: float = 0.0
    saatlik_taze_su_m3: float = 0.0
    yillik_taze_su_m3: float = 0.0

    # Buharlaşma
    gunluk_buharlasma_m3: float = 0.0
    gunluk_buharlasma_kg: float = 0.0

    # Taşma
    tasma_debisi_m3_h: float = 0.0

    # Denge tankı
    denge_tanki_hacmi_m3: float = 0.0
    onerilen_denge_tanki_m3: float = 0.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "DIN 19643-1"

    def to_dict(self) -> dict:
        return {
            "gunluk_taze_su_m3": self.gunluk_taze_su_m3,
            "saatlik_taze_su_m3": self.saatlik_taze_su_m3,
            "yillik_taze_su_m3": self.yillik_taze_su_m3,
            "gunluk_buharlasma_m3": self.gunluk_buharlasma_m3,
            "gunluk_buharlasma_kg": self.gunluk_buharlasma_kg,
            "tasma_debisi_m3_h": self.tasma_debisi_m3_h,
            "denge_tanki_hacmi_m3": self.denge_tanki_hacmi_m3,
            "onerilen_denge_tanki_m3": self.onerilen_denge_tanki_m3,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzSuDengesiSonucu":
        return cls(
            gunluk_taze_su_m3=float(d.get("gunluk_taze_su_m3", 0.0)),
            saatlik_taze_su_m3=float(d.get("saatlik_taze_su_m3", 0.0)),
            yillik_taze_su_m3=float(d.get("yillik_taze_su_m3", 0.0)),
            gunluk_buharlasma_m3=float(d.get("gunluk_buharlasma_m3", 0.0)),
            gunluk_buharlasma_kg=float(d.get("gunluk_buharlasma_kg", 0.0)),
            tasma_debisi_m3_h=float(d.get("tasma_debisi_m3_h", 0.0)),
            denge_tanki_hacmi_m3=float(d.get("denge_tanki_hacmi_m3", 0.0)),
            onerilen_denge_tanki_m3=float(d.get("onerilen_denge_tanki_m3", 0.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "DIN 19643-1"),
        )


# =====================================================================
#  3) HAVUZ SİRKÜLASYON — GİRDİ
# =====================================================================
@dataclass
class HavuzSirkulasyonGirdi:
    """Havuz sirkülasyon (turnover) hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Havuz Sirkülasyon"

    # Bağlantı
    havuz_tipi: str = "yuzme_ozel"
    su_hacmi_m3: float = 67.5
    su_yuzey_alani_m2: float = 50.0

    # Sirkülasyon
    turnover_saati: float = 6.0  # katalogdan
    tasarim_faktoru: float = 1.2  # emniyet katsayısı

    # Kullanım yükü
    kisi_sayisi: int = 10
    kisi_basi_debi_m3_h: float = 0.0  # 0 ise turnover kullan

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "su_hacmi_m3": self.su_hacmi_m3,
            "su_yuzey_alani_m2": self.su_yuzey_alani_m2,
            "turnover_saati": self.turnover_saati,
            "tasarim_faktoru": self.tasarim_faktoru,
            "kisi_sayisi": self.kisi_sayisi,
            "kisi_basi_debi_m3_h": self.kisi_basi_debi_m3_h,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzSirkulasyonGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Havuz Sirkülasyon"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            su_hacmi_m3=float(d.get("su_hacmi_m3", 67.5)),
            su_yuzey_alani_m2=float(d.get("su_yuzey_alani_m2", 50.0)),
            turnover_saati=float(d.get("turnover_saati", 6.0)),
            tasarim_faktoru=float(d.get("tasarim_faktoru", 1.2)),
            kisi_sayisi=int(d.get("kisi_sayisi", 10)),
            kisi_basi_debi_m3_h=float(d.get("kisi_basi_debi_m3_h", 0.0)),
        )


# =====================================================================
#  3) HAVUZ SİRKÜLASYON — SONUÇ
# =====================================================================
@dataclass
class HavuzSirkulasyonSonucu:
    """Havuz sirkülasyon hesap sonuçları."""
    # Ana debi
    sirkulasyon_debisi_m3_h: float = 0.0
    tasarim_debisi_m3_h: float = 0.0  # tasarım faktörü ile

    # Ek yükler
    kisi_yuku_m3_h: float = 0.0
    toplam_debi_m3_h: float = 0.0

    # Turnover
    gercek_turnover_saati: float = 0.0
    onerilen_turnover_saati: float = 0.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "DIN 19643-1"

    def to_dict(self) -> dict:
        return {
            "sirkulasyon_debisi_m3_h": self.sirkulasyon_debisi_m3_h,
            "tasarim_debisi_m3_h": self.tasarim_debisi_m3_h,
            "kisi_yuku_m3_h": self.kisi_yuku_m3_h,
            "toplam_debi_m3_h": self.toplam_debi_m3_h,
            "gercek_turnover_saati": self.gercek_turnover_saati,
            "onerilen_turnover_saati": self.onerilen_turnover_saati,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzSirkulasyonSonucu":
        return cls(
            sirkulasyon_debisi_m3_h=float(d.get("sirkulasyon_debisi_m3_h", 0.0)),
            tasarim_debisi_m3_h=float(d.get("tasarim_debisi_m3_h", 0.0)),
            kisi_yuku_m3_h=float(d.get("kisi_yuku_m3_h", 0.0)),
            toplam_debi_m3_h=float(d.get("toplam_debi_m3_h", 0.0)),
            gercek_turnover_saati=float(d.get("gercek_turnover_saati", 0.0)),
            onerilen_turnover_saati=float(d.get("onerilen_turnover_saati", 0.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "DIN 19643-1"),
        )


# =====================================================================
#  4) HAVUZ FİLTRASYON — GİRDİ
# =====================================================================
@dataclass
class HavuzFiltrasyonGirdi:
    """Havuz filtrasyon sistemi hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Havuz Filtrasyon"

    # Bağlantı
    havuz_tipi: str = "yuzme_ozel"
    sirkulasyon_debisi_m3_h: float = 11.25

    # Filtre seçimi
    filtre_tipi: str = "kum_filtresi"  # katalog: FILTRASYON_HIZLARI
    filtre_hizi_m_h: float = 25.0

    # Ters yıkama
    ters_yikama_hizi_m_h: float = 40.0
    ters_yikama_suresi_dk: float = 5.0
    ters_yikama_sikligi_gun: float = 3.0

    # Filtre malzemesi
    filtre_yatak_yuksekligi_m: float = 1.0
    filtre_tanecik_mm: float = 0.7

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "sirkulasyon_debisi_m3_h": self.sirkulasyon_debisi_m3_h,
            "filtre_tipi": self.filtre_tipi,
            "filtre_hizi_m_h": self.filtre_hizi_m_h,
            "ters_yikama_hizi_m_h": self.ters_yikama_hizi_m_h,
            "ters_yikama_suresi_dk": self.ters_yikama_suresi_dk,
            "ters_yikama_sikligi_gun": self.ters_yikama_sikligi_gun,
            "filtre_yatak_yuksekligi_m": self.filtre_yatak_yuksekligi_m,
            "filtre_tanecik_mm": self.filtre_tanecik_mm,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzFiltrasyonGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Havuz Filtrasyon"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            sirkulasyon_debisi_m3_h=float(d.get("sirkulasyon_debisi_m3_h", 11.25)),
            filtre_tipi=d.get("filtre_tipi", "kum_filtresi"),
            filtre_hizi_m_h=float(d.get("filtre_hizi_m_h", 25.0)),
            ters_yikama_hizi_m_h=float(d.get("ters_yikama_hizi_m_h", 40.0)),
            ters_yikama_suresi_dk=float(d.get("ters_yikama_suresi_dk", 5.0)),
            ters_yikama_sikligi_gun=float(d.get("ters_yikama_sikligi_gun", 3.0)),
            filtre_yatak_yuksekligi_m=float(d.get("filtre_yatak_yuksekligi_m", 1.0)),
            filtre_tanecik_mm=float(d.get("filtre_tanecik_mm", 0.7)),
        )


# =====================================================================
#  4) HAVUZ FİLTRASYON — SONUÇ
# =====================================================================
@dataclass
class HavuzFiltrasyonSonucu:
    """Havuz filtrasyon hesap sonuçları."""
    # Filtre boyutu
    filtre_alani_m2: float = 0.0
    filtre_capi_mm: int = 0
    filtre_capi_m: float = 0.0

    # Ters yıkama
    ters_yikama_debisi_m3_h: float = 0.0
    ters_yikama_su_hacmi_m3: float = 0.0
    gunluk_ters_yikama_su_m3: float = 0.0

    # Filtre sayısı
    filtre_sayisi: int = 1
    onerilen_filtre_sayisi: int = 1

    # Filtre hızı kontrolü
    gercek_filtre_hizi_m_h: float = 0.0
    hiz_uygun: bool = True

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "DIN 19643-2"

    def to_dict(self) -> dict:
        return {
            "filtre_alani_m2": self.filtre_alani_m2,
            "filtre_capi_mm": self.filtre_capi_mm,
            "filtre_capi_m": self.filtre_capi_m,
            "ters_yikama_debisi_m3_h": self.ters_yikama_debisi_m3_h,
            "ters_yikama_su_hacmi_m3": self.ters_yikama_su_hacmi_m3,
            "gunluk_ters_yikama_su_m3": self.gunluk_ters_yikama_su_m3,
            "filtre_sayisi": self.filtre_sayisi,
            "onerilen_filtre_sayisi": self.onerilen_filtre_sayisi,
            "gercek_filtre_hizi_m_h": self.gercek_filtre_hizi_m_h,
            "hiz_uygun": self.hiz_uygun,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzFiltrasyonSonucu":
        return cls(
            filtre_alani_m2=float(d.get("filtre_alani_m2", 0.0)),
            filtre_capi_mm=int(d.get("filtre_capi_mm", 0)),
            filtre_capi_m=float(d.get("filtre_capi_m", 0.0)),
            ters_yikama_debisi_m3_h=float(d.get("ters_yikama_debisi_m3_h", 0.0)),
            ters_yikama_su_hacmi_m3=float(d.get("ters_yikama_su_hacmi_m3", 0.0)),
            gunluk_ters_yikama_su_m3=float(d.get("gunluk_ters_yikama_su_m3", 0.0)),
            filtre_sayisi=int(d.get("filtre_sayisi", 1)),
            onerilen_filtre_sayisi=int(d.get("onerilen_filtre_sayisi", 1)),
            gercek_filtre_hizi_m_h=float(d.get("gercek_filtre_hizi_m_h", 0.0)),
            hiz_uygun=bool(d.get("hiz_uygun", True)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "DIN 19643-2"),
        )


# =====================================================================
#  5) HAVUZ ISI KAYBI — GİRDİ
# =====================================================================
@dataclass
class HavuzIsiKaybiGirdi:
    """Havuz ısı kaybı hesap girdileri (buharlaşma + iletim + konveksiyon + radyasyon)."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Havuz Isı Kaybı"

    # Bağlantı
    havuz_tipi: str = "yuzme_ozel"
    su_hacmi_m3: float = 67.5
    su_yuzey_alani_m2: float = 50.0
    toplam_ic_yuzey_m2: float = 180.0  # duvar + taban

    # Sıcaklıklar
    su_sicakligi_c: float = 28.0
    hava_sicakligi_c: float = 26.0
    hava_bagil_nem_yuzde: float = 55.0
    toprak_sicakligi_c: float = 15.0

    # Ortam
    kapali_havuz: bool = True  # iç mekan mı?
    ortu_var: bool = False
    ruzgar_hizi_ms: float = 0.0

    # Katsayılar (katalog: ISI_KAYIP_KATSAYILARI)
    buharlasma_katsayi_w_m2k: float = 15.0
    iletim_duvar_u: float = 0.5
    iletim_taban_u: float = 0.3
    konveksiyon_h_w_m2k: float = 3.0

    # Güneş & rüzgar (katalog: RUZGAR_GUNES_ETKISI)
    gunes_kazanc_w_m2: float = 0.0  # güney cephe için
    ruzgar_kayip_katsayisi: float = 1.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "su_hacmi_m3": self.su_hacmi_m3,
            "su_yuzey_alani_m2": self.su_yuzey_alani_m2,
            "toplam_ic_yuzey_m2": self.toplam_ic_yuzey_m2,
            "su_sicakligi_c": self.su_sicakligi_c,
            "hava_sicakligi_c": self.hava_sicakligi_c,
            "hava_bagil_nem_yuzde": self.hava_bagil_nem_yuzde,
            "toprak_sicakligi_c": self.toprak_sicakligi_c,
            "kapali_havuz": self.kapali_havuz,
            "ortu_var": self.ortu_var,
            "ruzgar_hizi_ms": self.ruzgar_hizi_ms,
            "buharlasma_katsayi_w_m2k": self.buharlasma_katsayi_w_m2k,
            "iletim_duvar_u": self.iletim_duvar_u,
            "iletim_taban_u": self.iletim_taban_u,
            "konveksiyon_h_w_m2k": self.konveksiyon_h_w_m2k,
            "gunes_kazanc_w_m2": self.gunes_kazanc_w_m2,
            "ruzgar_kayip_katsayisi": self.ruzgar_kayip_katsayisi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzIsiKaybiGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Havuz Isı Kaybı"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            su_hacmi_m3=float(d.get("su_hacmi_m3", 67.5)),
            su_yuzey_alani_m2=float(d.get("su_yuzey_alani_m2", 50.0)),
            toplam_ic_yuzey_m2=float(d.get("toplam_ic_yuzey_m2", 180.0)),
            su_sicakligi_c=float(d.get("su_sicakligi_c", 28.0)),
            hava_sicakligi_c=float(d.get("hava_sicakligi_c", 26.0)),
            hava_bagil_nem_yuzde=float(d.get("hava_bagil_nem_yuzde", 55.0)),
            toprak_sicakligi_c=float(d.get("toprak_sicakligi_c", 15.0)),
            kapali_havuz=bool(d.get("kapali_havuz", True)),
            ortu_var=bool(d.get("ortu_var", False)),
            ruzgar_hizi_ms=float(d.get("ruzgar_hizi_ms", 0.0)),
            buharlasma_katsayi_w_m2k=float(d.get("buharlasma_katsayi_w_m2k", 15.0)),
            iletim_duvar_u=float(d.get("iletim_duvar_u", 0.5)),
            iletim_taban_u=float(d.get("iletim_taban_u", 0.3)),
            konveksiyon_h_w_m2k=float(d.get("konveksiyon_h_w_m2k", 3.0)),
            gunes_kazanc_w_m2=float(d.get("gunes_kazanc_w_m2", 0.0)),
            ruzgar_kayip_katsayisi=float(d.get("ruzgar_kayip_katsayisi", 1.0)),
        )


# =====================================================================
#  5) HAVUZ ISI KAYBI — SONUÇ
# =====================================================================
@dataclass
class HavuzIsiKaybiSonucu:
    """Havuz ısı kaybı hesap sonuçları (W ve kW)."""
    # Bileşenler
    buharlasma_kaybi_w: float = 0.0
    iletim_duvar_w: float = 0.0
    iletim_taban_w: float = 0.0
    konveksiyon_kaybi_w: float = 0.0
    radyasyon_kaybi_w: float = 0.0

    # Toplamlar
    toplam_kayip_w: float = 0.0
    toplam_kayip_kw: float = 0.0

    # Düzeltmeler
    ruzgar_duzeltme_w: float = 0.0
    gunes_kazanc_w: float = 0.0
    net_kayip_w: float = 0.0
    net_kayip_kw: float = 0.0

    # Yüzde dağılım
    buharlasma_yuzde: float = 0.0
    iletim_yuzde: float = 0.0
    konveksiyon_yuzde: float = 0.0
    radyasyon_yuzde: float = 0.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "VDI 2089"

    def to_dict(self) -> dict:
        return {
            "buharlasma_kaybi_w": self.buharlasma_kaybi_w,
            "iletim_duvar_w": self.iletim_duvar_w,
            "iletim_taban_w": self.iletim_taban_w,
            "konveksiyon_kaybi_w": self.konveksiyon_kaybi_w,
            "radyasyon_kaybi_w": self.radyasyon_kaybi_w,
            "toplam_kayip_w": self.toplam_kayip_w,
            "toplam_kayip_kw": self.toplam_kayip_kw,
            "ruzgar_duzeltme_w": self.ruzgar_duzeltme_w,
            "gunes_kazanc_w": self.gunes_kazanc_w,
            "net_kayip_w": self.net_kayip_w,
            "net_kayip_kw": self.net_kayip_kw,
            "buharlasma_yuzde": self.buharlasma_yuzde,
            "iletim_yuzde": self.iletim_yuzde,
            "konveksiyon_yuzde": self.konveksiyon_yuzde,
            "radyasyon_yuzde": self.radyasyon_yuzde,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzIsiKaybiSonucu":
        return cls(
            buharlasma_kaybi_w=float(d.get("buharlasma_kaybi_w", 0.0)),
            iletim_duvar_w=float(d.get("iletim_duvar_w", 0.0)),
            iletim_taban_w=float(d.get("iletim_taban_w", 0.0)),
            konveksiyon_kaybi_w=float(d.get("konveksiyon_kaybi_w", 0.0)),
            radyasyon_kaybi_w=float(d.get("radyasyon_kaybi_w", 0.0)),
            toplam_kayip_w=float(d.get("toplam_kayip_w", 0.0)),
            toplam_kayip_kw=float(d.get("toplam_kayip_kw", 0.0)),
            ruzgar_duzeltme_w=float(d.get("ruzgar_duzeltme_w", 0.0)),
            gunes_kazanc_w=float(d.get("gunes_kazanc_w", 0.0)),
            net_kayip_w=float(d.get("net_kayip_w", 0.0)),
            net_kayip_kw=float(d.get("net_kayip_kw", 0.0)),
            buharlasma_yuzde=float(d.get("buharlasma_yuzde", 0.0)),
            iletim_yuzde=float(d.get("iletim_yuzde", 0.0)),
            konveksiyon_yuzde=float(d.get("konveksiyon_yuzde", 0.0)),
            radyasyon_yuzde=float(d.get("radyasyon_yuzde", 0.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "VDI 2089"),
        )


# =====================================================================
#  6) HAVUZ ISITMA — GİRDİ
# =====================================================================
@dataclass
class HavuzIsitmaGirdi:
    """Havuz ısıtma yükü ve ısıtıcı kapasitesi hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Havuz Isıtma"

    # Bağlantı
    havuz_tipi: str = "yuzme_ozel"
    su_hacmi_m3: float = 67.5
    net_isi_kaybi_kw: float = 15.0  # Modül 5'ten

    # Isıtma
    isitma_suresi_saat: float = 24.0  # ilk ısıtma
    isitma_yontemi: str = "Isı Pompası"  # katalog: BUHAR_KONDENS_ENTEGRASYONU
    isitici_verim_yuzde: float = 95.0

    # Sıcaklık
    ilk_sicaklik_c: float = 15.0  # şebeke suyu
    hedef_sicaklik_c: float = 28.0

    # Buhar eşanjörü (varsa)
    buhar_basinc_bar: float = 3.0
    buhar_sicaklik_c: float = 133.5

    # Güneş enerjisi (varsa)
    gunes_kolektor_alani_m2: float = 0.0
    gunes_verim_yuzde: float = 70.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "su_hacmi_m3": self.su_hacmi_m3,
            "net_isi_kaybi_kw": self.net_isi_kaybi_kw,
            "isitma_suresi_saat": self.isitma_suresi_saat,
            "isitma_yontemi": self.isitma_yontemi,
            "isitici_verim_yuzde": self.isitici_verim_yuzde,
            "ilk_sicaklik_c": self.ilk_sicaklik_c,
            "hedef_sicaklik_c": self.hedef_sicaklik_c,
            "buhar_basinc_bar": self.buhar_basinc_bar,
            "buhar_sicaklik_c": self.buhar_sicaklik_c,
            "gunes_kolektor_alani_m2": self.gunes_kolektor_alani_m2,
            "gunes_verim_yuzde": self.gunes_verim_yuzde,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzIsitmaGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Havuz Isıtma"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            su_hacmi_m3=float(d.get("su_hacmi_m3", 67.5)),
            net_isi_kaybi_kw=float(d.get("net_isi_kaybi_kw", 15.0)),
            isitma_suresi_saat=float(d.get("isitma_suresi_saat", 24.0)),
            isitma_yontemi=d.get("isitma_yontemi", "Isı Pompası"),
            isitici_verim_yuzde=float(d.get("isitici_verim_yuzde", 95.0)),
            ilk_sicaklik_c=float(d.get("ilk_sicaklik_c", 15.0)),
            hedef_sicaklik_c=float(d.get("hedef_sicaklik_c", 28.0)),
            buhar_basinc_bar=float(d.get("buhar_basinc_bar", 3.0)),
            buhar_sicaklik_c=float(d.get("buhar_sicaklik_c", 133.5)),
            gunes_kolektor_alani_m2=float(d.get("gunes_kolektor_alani_m2", 0.0)),
            gunes_verim_yuzde=float(d.get("gunes_verim_yuzde", 70.0)),
        )


# =====================================================================
#  6) HAVUZ ISITMA — SONUÇ
# =====================================================================
@dataclass
class HavuzIsitmaSonucu:
    """Havuz ısıtma yükü ve ısıtıcı kapasitesi sonuçları."""
    # Isıtma yükü
    ilk_isitma_yuku_kw: float = 0.0
    surekli_isitma_yuku_kw: float = 0.0
    toplam_isitma_yuku_kw: float = 0.0

    # Enerji
    ilk_isitma_enerjisi_kwh: float = 0.0
    gunluk_enerji_kwh: float = 0.0
    yillik_enerji_kwh: float = 0.0

    # Isıtıcı seçimi
    onerilen_isitici_kw: float = 0.0
    isitici_sayisi: int = 1

    # Buhar eşanjörü (varsa)
    buhar_debisi_kg_h: float = 0.0
    esanjor_alani_m2: float = 0.0
    lmtd_c: float = 0.0

    # Güneş katkısı
    gunes_katki_kw: float = 0.0
    gunes_katki_yuzde: float = 0.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "VDI 2089 / TEMA"

    def to_dict(self) -> dict:
        return {
            "ilk_isitma_yuku_kw": self.ilk_isitma_yuku_kw,
            "surekli_isitma_yuku_kw": self.surekli_isitma_yuku_kw,
            "toplam_isitma_yuku_kw": self.toplam_isitma_yuku_kw,
            "ilk_isitma_enerjisi_kwh": self.ilk_isitma_enerjisi_kwh,
            "gunluk_enerji_kwh": self.gunluk_enerji_kwh,
            "yillik_enerji_kwh": self.yillik_enerji_kwh,
            "onerilen_isitici_kw": self.onerilen_isitici_kw,
            "isitici_sayisi": self.isitici_sayisi,
            "buhar_debisi_kg_h": self.buhar_debisi_kg_h,
            "esanjor_alani_m2": self.esanjor_alani_m2,
            "lmtd_c": self.lmtd_c,
            "gunes_katki_kw": self.gunes_katki_kw,
            "gunes_katki_yuzde": self.gunes_katki_yuzde,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzIsitmaSonucu":
        return cls(
            ilk_isitma_yuku_kw=float(d.get("ilk_isitma_yuku_kw", 0.0)),
            surekli_isitma_yuku_kw=float(d.get("surekli_isitma_yuku_kw", 0.0)),
            toplam_isitma_yuku_kw=float(d.get("toplam_isitma_yuku_kw", 0.0)),
            ilk_isitma_enerjisi_kwh=float(d.get("ilk_isitma_enerjisi_kwh", 0.0)),
            gunluk_enerji_kwh=float(d.get("gunluk_enerji_kwh", 0.0)),
            yillik_enerji_kwh=float(d.get("yillik_enerji_kwh", 0.0)),
            onerilen_isitici_kw=float(d.get("onerilen_isitici_kw", 0.0)),
            isitici_sayisi=int(d.get("isitici_sayisi", 1)),
            buhar_debisi_kg_h=float(d.get("buhar_debisi_kg_h", 0.0)),
            esanjor_alani_m2=float(d.get("esanjor_alani_m2", 0.0)),
            lmtd_c=float(d.get("lmtd_c", 0.0)),
            gunes_katki_kw=float(d.get("gunes_katki_kw", 0.0)),
            gunes_katki_yuzde=float(d.get("gunes_katki_yuzde", 0.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "VDI 2089 / TEMA"),
        )


# =====================================================================
#  7) HAVUZ KİMYASAL DOZAJ — GİRDİ
# =====================================================================
@dataclass
class HavuzKimyasalGirdi:
    """Havuz kimyasal dozaj (pH, klor) hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Havuz Kimyasal Dozaj"

    # Bağlantı
    havuz_tipi: str = "yuzme_ozel"
    su_hacmi_m3: float = 67.5
    sirkulasyon_debisi_m3_h: float = 11.25
    gunluk_taze_su_m3: float = 5.0

    # Su kalitesi hedefleri (katalog: SU_KALITE_LIMITLERI)
    hedef_ph: float = 7.2
    hedef_serbest_klor_mg_l: float = 0.7
    mevcut_ph: float = 7.8
    mevcut_serbest_klor_mg_l: float = 0.2

    # Kimyasal tipleri
    klor_tipi: str = "klor_sivi"  # katalog: KIMYASAL_DOZAJ_ORANLARI
    ph_duzeltici_tipi: str = "ph_dusurucu"

    # Dozaj
    klor_doz_mg_l: float = 1.0
    ph_doz_mg_l: float = 0.5

    # Yosun ve flokülant
    algen_kullan: bool = True
    flokulant_kullan: bool = True
    uv_kullan: bool = False
    ozon_kullan: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "su_hacmi_m3": self.su_hacmi_m3,
            "sirkulasyon_debisi_m3_h": self.sirkulasyon_debisi_m3_h,
            "gunluk_taze_su_m3": self.gunluk_taze_su_m3,
            "hedef_ph": self.hedef_ph,
            "hedef_serbest_klor_mg_l": self.hedef_serbest_klor_mg_l,
            "mevcut_ph": self.mevcut_ph,
            "mevcut_serbest_klor_mg_l": self.mevcut_serbest_klor_mg_l,
            "klor_tipi": self.klor_tipi,
            "ph_duzeltici_tipi": self.ph_duzeltici_tipi,
            "klor_doz_mg_l": self.klor_doz_mg_l,
            "ph_doz_mg_l": self.ph_doz_mg_l,
            "algen_kullan": self.algen_kullan,
            "flokulant_kullan": self.flokulant_kullan,
            "uv_kullan": self.uv_kullan,
            "ozon_kullan": self.ozon_kullan,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzKimyasalGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Havuz Kimyasal Dozaj"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            su_hacmi_m3=float(d.get("su_hacmi_m3", 67.5)),
            sirkulasyon_debisi_m3_h=float(d.get("sirkulasyon_debisi_m3_h", 11.25)),
            gunluk_taze_su_m3=float(d.get("gunluk_taze_su_m3", 5.0)),
            hedef_ph=float(d.get("hedef_ph", 7.2)),
            hedef_serbest_klor_mg_l=float(d.get("hedef_serbest_klor_mg_l", 0.7)),
            mevcut_ph=float(d.get("mevcut_ph", 7.8)),
            mevcut_serbest_klor_mg_l=float(d.get("mevcut_serbest_klor_mg_l", 0.2)),
            klor_tipi=d.get("klor_tipi", "klor_sivi"),
            ph_duzeltici_tipi=d.get("ph_duzeltici_tipi", "ph_dusurucu"),
            klor_doz_mg_l=float(d.get("klor_doz_mg_l", 1.0)),
            ph_doz_mg_l=float(d.get("ph_doz_mg_l", 0.5)),
            algen_kullan=bool(d.get("algen_kullan", True)),
            flokulant_kullan=bool(d.get("flokulant_kullan", True)),
            uv_kullan=bool(d.get("uv_kullan", False)),
            ozon_kullan=bool(d.get("ozon_kullan", False)),
        )


# =====================================================================
#  7) HAVUZ KİMYASAL DOZAJ — SONUÇ
# =====================================================================
@dataclass
class HavuzKimyasalSonucu:
    """Havuz kimyasal dozaj hesap sonuçları."""
    # Klor
    gunluk_klor_kg: float = 0.0
    saatlik_klor_kg: float = 0.0
    yillik_klor_kg: float = 0.0
    klor_cozelti_l_gun: float = 0.0

    # pH
    gunluk_ph_duzeltici_kg: float = 0.0
    ph_duzeltme_yonu: str = "dusurucu"  # "dusurucu" veya "yukseltici"

    # Diğer kimyasallar
    gunluk_algen_kg: float = 0.0
    gunluk_flokulant_kg: float = 0.0

    # UV/Ozon
    uv_guc_w: float = 0.0
    ozon_uretim_g_h: float = 0.0

    # Standart kontrolü
    ph_uygun: bool = True
    klor_uygun: bool = True

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "DIN 19643-3"

    def to_dict(self) -> dict:
        return {
            "gunluk_klor_kg": self.gunluk_klor_kg,
            "saatlik_klor_kg": self.saatlik_klor_kg,
            "yillik_klor_kg": self.yillik_klor_kg,
            "klor_cozelti_l_gun": self.klor_cozelti_l_gun,
            "gunluk_ph_duzeltici_kg": self.gunluk_ph_duzeltici_kg,
            "ph_duzeltme_yonu": self.ph_duzeltme_yonu,
            "gunluk_algen_kg": self.gunluk_algen_kg,
            "gunluk_flokulant_kg": self.gunluk_flokulant_kg,
            "uv_guc_w": self.uv_guc_w,
            "ozon_uretim_g_h": self.ozon_uretim_g_h,
            "ph_uygun": self.ph_uygun,
            "klor_uygun": self.klor_uygun,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzKimyasalSonucu":
        return cls(
            gunluk_klor_kg=float(d.get("gunluk_klor_kg", 0.0)),
            saatlik_klor_kg=float(d.get("saatlik_klor_kg", 0.0)),
            yillik_klor_kg=float(d.get("yillik_klor_kg", 0.0)),
            klor_cozelti_l_gun=float(d.get("klor_cozelti_l_gun", 0.0)),
            gunluk_ph_duzeltici_kg=float(d.get("gunluk_ph_duzeltici_kg", 0.0)),
            ph_duzeltme_yonu=d.get("ph_duzeltme_yonu", "dusurucu"),
            gunluk_algen_kg=float(d.get("gunluk_algen_kg", 0.0)),
            gunluk_flokulant_kg=float(d.get("gunluk_flokulant_kg", 0.0)),
            uv_guc_w=float(d.get("uv_guc_w", 0.0)),
            ozon_uretim_g_h=float(d.get("ozon_uretim_g_h", 0.0)),
            ph_uygun=bool(d.get("ph_uygun", True)),
            klor_uygun=bool(d.get("klor_uygun", True)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "DIN 19643-3"),
        )


# =====================================================================
#  8) HAVUZ POMPA — GİRDİ
# =====================================================================
@dataclass
class HavuzPompaGirdi:
    """Havuz sirkülasyon pompası seçimi hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Havuz Pompa Seçimi"

    # Bağlantı
    havuz_tipi: str = "yuzme_ozel"
    sirkulasyon_debisi_m3_h: float = 11.25
    tasarim_debisi_m3_h: float = 13.5  # emniyetli

    # Hidrolik
    emme_hatti_uzunlugu_m: float = 15.0
    basma_hatti_uzunlugu_m: float = 25.0
    statik_yukseklik_m: float = 2.0

    # Fittings
    emme_fittings: Dict[str, int] = field(default_factory=dict)
    basma_fittings: Dict[str, int] = field(default_factory=dict)

    # Boru çapları
    emme_dn_mm: int = 90
    basma_dn_mm: int = 75

    # Ekipman kayıpları
    filtre_kayip_bar: float = 0.3
    isitici_kayip_bar: float = 0.2
    kimyasal_kayip_bar: float = 0.1
    diger_kayip_bar: float = 0.1

    # Emniyet
    emniyet_faktoru: float = 1.15

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "sirkulasyon_debisi_m3_h": self.sirkulasyon_debisi_m3_h,
            "tasarim_debisi_m3_h": self.tasarim_debisi_m3_h,
            "emme_hatti_uzunlugu_m": self.emme_hatti_uzunlugu_m,
            "basma_hatti_uzunlugu_m": self.basma_hatti_uzunlugu_m,
            "statik_yukseklik_m": self.statik_yukseklik_m,
            "emme_fittings": dict(self.emme_fittings),
            "basma_fittings": dict(self.basma_fittings),
            "emme_dn_mm": self.emme_dn_mm,
            "basma_dn_mm": self.basma_dn_mm,
            "filtre_kayip_bar": self.filtre_kayip_bar,
            "isitici_kayip_bar": self.isitici_kayip_bar,
            "kimyasal_kayip_bar": self.kimyasal_kayip_bar,
            "diger_kayip_bar": self.diger_kayip_bar,
            "emniyet_faktoru": self.emniyet_faktoru,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzPompaGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Havuz Pompa Seçimi"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            sirkulasyon_debisi_m3_h=float(d.get("sirkulasyon_debisi_m3_h", 11.25)),
            tasarim_debisi_m3_h=float(d.get("tasarim_debisi_m3_h", 13.5)),
            emme_hatti_uzunlugu_m=float(d.get("emme_hatti_uzunlugu_m", 15.0)),
            basma_hatti_uzunlugu_m=float(d.get("basma_hatti_uzunlugu_m", 25.0)),
            statik_yukseklik_m=float(d.get("statik_yukseklik_m", 2.0)),
            emme_fittings=dict(d.get("emme_fittings", {})),
            basma_fittings=dict(d.get("basma_fittings", {})),
            emme_dn_mm=int(d.get("emme_dn_mm", 90)),
            basma_dn_mm=int(d.get("basma_dn_mm", 75)),
            filtre_kayip_bar=float(d.get("filtre_kayip_bar", 0.3)),
            isitici_kayip_bar=float(d.get("isitici_kayip_bar", 0.2)),
            kimyasal_kayip_bar=float(d.get("kimyasal_kayip_bar", 0.1)),
            diger_kayip_bar=float(d.get("diger_kayip_bar", 0.1)),
            emniyet_faktoru=float(d.get("emniyet_faktoru", 1.15)),
        )


# =====================================================================
#  8) HAVUZ POMPA — SONUÇ
# =====================================================================
@dataclass
class HavuzPompaSonucu:
    """Havuz sirkülasyon pompası hesap sonuçları."""
    # Debi
    tasarim_debisi_m3_h: float = 0.0
    tasarim_debisi_l_s: float = 0.0

    # Hızlar
    emme_hiz_ms: float = 0.0
    basma_hiz_ms: float = 0.0

    # Reynolds
    reynolds_emme: float = 0.0
    reynolds_basma: float = 0.0

    # Kayıplar (bar)
    emme_surtunme_bar: float = 0.0
    emme_yerel_bar: float = 0.0
    basma_surtunme_bar: float = 0.0
    basma_yerel_bar: float = 0.0
    ekipman_kayip_bar: float = 0.0
    toplam_kayip_bar: float = 0.0

    # Pompa
    toplam_basinc_bar: float = 0.0
    toplam_basinc_mss: float = 0.0
    onerilen_pompa_kw: float = 0.0
    pompa_verim_yuzde: float = 0.0
    npsh_gerekli_m: float = 0.0
    npsh_mevcut_m: float = 0.0

    # Kontroller
    emme_hiz_uygun: bool = True
    basma_hiz_uygun: bool = True
    npsh_uygun: bool = True

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "TS EN 13451-3 / HI 9.6.1"

    def to_dict(self) -> dict:
        return {
            "tasarim_debisi_m3_h": self.tasarim_debisi_m3_h,
            "tasarim_debisi_l_s": self.tasarim_debisi_l_s,
            "emme_hiz_ms": self.emme_hiz_ms,
            "basma_hiz_ms": self.basma_hiz_ms,
            "reynolds_emme": self.reynolds_emme,
            "reynolds_basma": self.reynolds_basma,
            "emme_surtunme_bar": self.emme_surtunme_bar,
            "emme_yerel_bar": self.emme_yerel_bar,
            "basma_surtunme_bar": self.basma_surtunme_bar,
            "basma_yerel_bar": self.basma_yerel_bar,
            "ekipman_kayip_bar": self.ekipman_kayip_bar,
            "toplam_kayip_bar": self.toplam_kayip_bar,
            "toplam_basinc_bar": self.toplam_basinc_bar,
            "toplam_basinc_mss": self.toplam_basinc_mss,
            "onerilen_pompa_kw": self.onerilen_pompa_kw,
            "pompa_verim_yuzde": self.pompa_verim_yuzde,
            "npsh_gerekli_m": self.npsh_gerekli_m,
            "npsh_mevcut_m": self.npsh_mevcut_m,
            "emme_hiz_uygun": self.emme_hiz_uygun,
            "basma_hiz_uygun": self.basma_hiz_uygun,
            "npsh_uygun": self.npsh_uygun,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzPompaSonucu":
        return cls(
            tasarim_debisi_m3_h=float(d.get("tasarim_debisi_m3_h", 0.0)),
            tasarim_debisi_l_s=float(d.get("tasarim_debisi_l_s", 0.0)),
            emme_hiz_ms=float(d.get("emme_hiz_ms", 0.0)),
            basma_hiz_ms=float(d.get("basma_hiz_ms", 0.0)),
            reynolds_emme=float(d.get("reynolds_emme", 0.0)),
            reynolds_basma=float(d.get("reynolds_basma", 0.0)),
            emme_surtunme_bar=float(d.get("emme_surtunme_bar", 0.0)),
            emme_yerel_bar=float(d.get("emme_yerel_bar", 0.0)),
            basma_surtunme_bar=float(d.get("basma_surtunme_bar", 0.0)),
            basma_yerel_bar=float(d.get("basma_yerel_bar", 0.0)),
            ekipman_kayip_bar=float(d.get("ekipman_kayip_bar", 0.0)),
            toplam_kayip_bar=float(d.get("toplam_kayip_bar", 0.0)),
            toplam_basinc_bar=float(d.get("toplam_basinc_bar", 0.0)),
            toplam_basinc_mss=float(d.get("toplam_basinc_mss", 0.0)),
            onerilen_pompa_kw=float(d.get("onerilen_pompa_kw", 0.0)),
            pompa_verim_yuzde=float(d.get("pompa_verim_yuzde", 0.0)),
            npsh_gerekli_m=float(d.get("npsh_gerekli_m", 0.0)),
            npsh_mevcut_m=float(d.get("npsh_mevcut_m", 0.0)),
            emme_hiz_uygun=bool(d.get("emme_hiz_uygun", True)),
            basma_hiz_uygun=bool(d.get("basma_hiz_uygun", True)),
            npsh_uygun=bool(d.get("npsh_uygun", True)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "TS EN 13451-3 / HI 9.6.1"),
        )


# =====================================================================
#  9) HAVUZ BORULAMA — GİRDİ
# =====================================================================
@dataclass
class HavuzBoruGirdi:
    """Havuz borulama ve dengeleme hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Havuz Borulama"

    # Bağlantı
    havuz_tipi: str = "yuzme_ozel"
    tasarim_debisi_m3_h: float = 13.5

    # Emme hattı
    emme_hatti_uzunlugu_m: float = 15.0
    emme_hatti_dn_mm: int = 90
    emme_hatti_fittings: Dict[str, int] = field(default_factory=lambda: {
        "90_dirsek": 4, "45_dirsek": 0, "tee_akis_ayni_yon": 0,
        "tee_akis_zit_yon": 1, "vana_kure": 2, "vana_geri": 1,
    })

    # Basma hattı
    basma_hatti_uzunlugu_m: float = 25.0
    basma_hatti_dn_mm: int = 75
    basma_hatti_fittings: Dict[str, int] = field(default_factory=lambda: {
        "90_dirsek": 6, "45_dirsek": 2, "tee_akis_ayni_yon": 1,
        "tee_akis_zit_yon": 0, "vana_kure": 3, "vana_kelebek": 1,
    })

    # Dönüş hattı (havuza)
    donus_hatti_uzunlugu_m: float = 20.0
    donus_hatti_dn_mm: int = 63
    donus_nokta_sayisi: int = 6  # havuza giriş sayısı

    # Taşma kanalı
    tasma_var: bool = True
    tasma_kanali_dn_mm: int = 160
    tasma_kanali_uzunlugu_m: float = 60.0

    # Malzeme
    boru_malzemesi: str = "PVC-U"
    boru_puruzluluk_mm: float = 0.007

    # Su özellikleri
    su_sicakligi_c: float = 28.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "tasarim_debisi_m3_h": self.tasarim_debisi_m3_h,
            "emme_hatti_uzunlugu_m": self.emme_hatti_uzunlugu_m,
            "emme_hatti_dn_mm": self.emme_hatti_dn_mm,
            "emme_hatti_fittings": dict(self.emme_hatti_fittings),
            "basma_hatti_uzunlugu_m": self.basma_hatti_uzunlugu_m,
            "basma_hatti_dn_mm": self.basma_hatti_dn_mm,
            "basma_hatti_fittings": dict(self.basma_hatti_fittings),
            "donus_hatti_uzunlugu_m": self.donus_hatti_uzunlugu_m,
            "donus_hatti_dn_mm": self.donus_hatti_dn_mm,
            "donus_nokta_sayisi": self.donus_nokta_sayisi,
            "tasma_var": self.tasma_var,
            "tasma_kanali_dn_mm": self.tasma_kanali_dn_mm,
            "tasma_kanali_uzunlugu_m": self.tasma_kanali_uzunlugu_m,
            "boru_malzemesi": self.boru_malzemesi,
            "boru_puruzluluk_mm": self.boru_puruzluluk_mm,
            "su_sicakligi_c": self.su_sicakligi_c,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzBoruGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Havuz Borulama"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            tasarim_debisi_m3_h=float(d.get("tasarim_debisi_m3_h", 13.5)),
            emme_hatti_uzunlugu_m=float(d.get("emme_hatti_uzunlugu_m", 15.0)),
            emme_hatti_dn_mm=int(d.get("emme_hatti_dn_mm", 90)),
            emme_hatti_fittings=dict(d.get("emme_hatti_fittings", {})),
            basma_hatti_uzunlugu_m=float(d.get("basma_hatti_uzunlugu_m", 25.0)),
            basma_hatti_dn_mm=int(d.get("basma_hatti_dn_mm", 75)),
            basma_hatti_fittings=dict(d.get("basma_hatti_fittings", {})),
            donus_hatti_uzunlugu_m=float(d.get("donus_hatti_uzunlugu_m", 20.0)),
            donus_hatti_dn_mm=int(d.get("donus_hatti_dn_mm", 63)),
            donus_nokta_sayisi=int(d.get("donus_nokta_sayisi", 6)),
            tasma_var=bool(d.get("tasma_var", True)),
            tasma_kanali_dn_mm=int(d.get("tasma_kanali_dn_mm", 160)),
            tasma_kanali_uzunlugu_m=float(d.get("tasma_kanali_uzunlugu_m", 60.0)),
            boru_malzemesi=d.get("boru_malzemesi", "PVC-U"),
            boru_puruzluluk_mm=float(d.get("boru_puruzluluk_mm", 0.007)),
            su_sicakligi_c=float(d.get("su_sicakligi_c", 28.0)),
        )


# =====================================================================
#  9) HAVUZ BORULAMA — SONUÇ
# =====================================================================
@dataclass
class HavuzBoruSonucu:
    """Havuz borulama hesap sonuçları."""
    # Emme hattı
    emme_hiz_ms: float = 0.0
    emme_surtunme_bar: float = 0.0
    emme_yerel_bar: float = 0.0
    emme_toplam_bar: float = 0.0
    emme_reynolds: float = 0.0
    emme_hiz_uygun: bool = True

    # Basma hattı
    basma_hiz_ms: float = 0.0
    basma_surtunme_bar: float = 0.0
    basma_yerel_bar: float = 0.0
    basma_toplam_bar: float = 0.0
    basma_reynolds: float = 0.0
    basma_hiz_uygun: bool = True

    # Dönüş hattı
    donus_hiz_ms: float = 0.0
    donus_toplam_bar: float = 0.0
    donus_hiz_uygun: bool = True
    donus_nokta_debi_m3_h: float = 0.0

    # Taşma kanalı
    tasma_hiz_ms: float = 0.0
    tasma_debisi_m3_h: float = 0.0
    tasma_hiz_uygun: bool = True

    # Toplam
    toplam_boru_kaybi_bar: float = 0.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "TS EN 13451-3"

    def to_dict(self) -> dict:
        return {
            "emme_hiz_ms": self.emme_hiz_ms,
            "emme_surtunme_bar": self.emme_surtunme_bar,
            "emme_yerel_bar": self.emme_yerel_bar,
            "emme_toplam_bar": self.emme_toplam_bar,
            "emme_reynolds": self.emme_reynolds,
            "emme_hiz_uygun": self.emme_hiz_uygun,
            "basma_hiz_ms": self.basma_hiz_ms,
            "basma_surtunme_bar": self.basma_surtunme_bar,
            "basma_yerel_bar": self.basma_yerel_bar,
            "basma_toplam_bar": self.basma_toplam_bar,
            "basma_reynolds": self.basma_reynolds,
            "basma_hiz_uygun": self.basma_hiz_uygun,
            "donus_hiz_ms": self.donus_hiz_ms,
            "donus_toplam_bar": self.donus_toplam_bar,
            "donus_hiz_uygun": self.donus_hiz_uygun,
            "donus_nokta_debi_m3_h": self.donus_nokta_debi_m3_h,
            "tasma_hiz_ms": self.tasma_hiz_ms,
            "tasma_debisi_m3_h": self.tasma_debisi_m3_h,
            "tasma_hiz_uygun": self.tasma_hiz_uygun,
            "toplam_boru_kaybi_bar": self.toplam_boru_kaybi_bar,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzBoruSonucu":
        return cls(
            emme_hiz_ms=float(d.get("emme_hiz_ms", 0.0)),
            emme_surtunme_bar=float(d.get("emme_surtunme_bar", 0.0)),
            emme_yerel_bar=float(d.get("emme_yerel_bar", 0.0)),
            emme_toplam_bar=float(d.get("emme_toplam_bar", 0.0)),
            emme_reynolds=float(d.get("emme_reynolds", 0.0)),
            emme_hiz_uygun=bool(d.get("emme_hiz_uygun", True)),
            basma_hiz_ms=float(d.get("basma_hiz_ms", 0.0)),
            basma_surtunme_bar=float(d.get("basma_surtunme_bar", 0.0)),
            basma_yerel_bar=float(d.get("basma_yerel_bar", 0.0)),
            basma_toplam_bar=float(d.get("basma_toplam_bar", 0.0)),
            basma_reynolds=float(d.get("basma_reynolds", 0.0)),
            basma_hiz_uygun=bool(d.get("basma_hiz_uygun", True)),
            donus_hiz_ms=float(d.get("donus_hiz_ms", 0.0)),
            donus_toplam_bar=float(d.get("donus_toplam_bar", 0.0)),
            donus_hiz_uygun=bool(d.get("donus_hiz_uygun", True)),
            donus_nokta_debi_m3_h=float(d.get("donus_nokta_debi_m3_h", 0.0)),
            tasma_hiz_ms=float(d.get("tasma_hiz_ms", 0.0)),
            tasma_debisi_m3_h=float(d.get("tasma_debisi_m3_h", 0.0)),
            tasma_hiz_uygun=bool(d.get("tasma_hiz_uygun", True)),
            toplam_boru_kaybi_bar=float(d.get("toplam_boru_kaybi_bar", 0.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "TS EN 13451-3"),
        )


# =====================================================================
#  10) HAVUZ NEM ALMA — GİRDİ
# =====================================================================
@dataclass
class HavuzNemAlmaGirdi:
    """Kapalı havuz nem alma hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Havuz Nem Alma"

    # Bağlantı
    havuz_tipi: str = "yuzme_ozel"
    su_yuzey_alani_m2: float = 50.0
    su_sicakligi_c: float = 28.0
    salon_hacmi_m3: float = 500.0
    salon_yuzey_alani_m2: float = 150.0

    # Ortam
    ic_hava_sicakligi_c: float = 30.0
    ic_bagil_nem_yuzde: float = 60.0
    dis_hava_sicakligi_c: float = 35.0
    dis_bagil_nem_yuzde: float = 60.0

    # Havuz aktivitesi
    aktivite_faktoru: float = 1.0  # 0.5 (sakin) - 2.0 (aktif)
    kisi_sayisi: int = 10

    # Havalandırma
    havalandirma_debisi_m3_h: float = 3000.0
    taze_hava_orani_yuzde: float = 30.0

    # Basınç
    salon_basinc_pa: float = 5.0  # hafif pozitif

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "su_yuzey_alani_m2": self.su_yuzey_alani_m2,
            "su_sicakligi_c": self.su_sicakligi_c,
            "salon_hacmi_m3": self.salon_hacmi_m3,
            "salon_yuzey_alani_m2": self.salon_yuzey_alani_m2,
            "ic_hava_sicakligi_c": self.ic_hava_sicakligi_c,
            "ic_bagil_nem_yuzde": self.ic_bagil_nem_yuzde,
            "dis_hava_sicakligi_c": self.dis_hava_sicakligi_c,
            "dis_bagil_nem_yuzde": self.dis_bagil_nem_yuzde,
            "aktivite_faktoru": self.aktivite_faktoru,
            "kisi_sayisi": self.kisi_sayisi,
            "havalandirma_debisi_m3_h": self.havalandirma_debisi_m3_h,
            "taze_hava_orani_yuzde": self.taze_hava_orani_yuzde,
            "salon_basinc_pa": self.salon_basinc_pa,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzNemAlmaGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Havuz Nem Alma"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            su_yuzey_alani_m2=float(d.get("su_yuzey_alani_m2", 50.0)),
            su_sicakligi_c=float(d.get("su_sicakligi_c", 28.0)),
            salon_hacmi_m3=float(d.get("salon_hacmi_m3", 500.0)),
            salon_yuzey_alani_m2=float(d.get("salon_yuzey_alani_m2", 150.0)),
            ic_hava_sicakligi_c=float(d.get("ic_hava_sicakligi_c", 30.0)),
            ic_bagil_nem_yuzde=float(d.get("ic_bagil_nem_yuzde", 60.0)),
            dis_hava_sicakligi_c=float(d.get("dis_hava_sicakligi_c", 35.0)),
            dis_bagil_nem_yuzde=float(d.get("dis_bagil_nem_yuzde", 60.0)),
            aktivite_faktoru=float(d.get("aktivite_faktoru", 1.0)),
            kisi_sayisi=int(d.get("kisi_sayisi", 10)),
            havalandirma_debisi_m3_h=float(d.get("havalandirma_debisi_m3_h", 3000.0)),
            taze_hava_orani_yuzde=float(d.get("taze_hava_orani_yuzde", 30.0)),
            salon_basinc_pa=float(d.get("salon_basinc_pa", 5.0)),
        )


# =====================================================================
#  10) HAVUZ NEM ALMA — SONUÇ
# =====================================================================
@dataclass
class HavuzNemAlmaSonucu:
    """Kapalı havuz nem alma hesap sonuçları."""
    # Buharlaşma
    buharlasma_kg_h: float = 0.0
    buharlasma_l_s: float = 0.0

    # Nem yükü
    gizli_isi_kw: float = 0.0
    toplam_nem_yuku_kg_h: float = 0.0

    # Nem alma kapasitesi
    gerekli_nem_alma_kg_h: float = 0.0
    onerilen_nem_alma_kg_h: float = 0.0
    nem_alma_kapasitesi_kw: float = 0.0

    # Havalandırma
    gerekli_havalandirma_m3_h: float = 0.0
    onerilen_havalandirma_m3_h: float = 0.0
    taze_hava_m3_h: float = 0.0

    # Psikrometrik
    ic_ozgul_nem_g_kg: float = 0.0
    dis_ozgul_nem_g_kg: float = 0.0
    nem_farki_g_kg: float = 0.0

    # Kontroller
    nem_uygun: bool = True
    havalandirma_uygun: bool = True

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "VDI 2089"

    def to_dict(self) -> dict:
        return {
            "buharlasma_kg_h": self.buharlasma_kg_h,
            "buharlasma_l_s": self.buharlasma_l_s,
            "gizli_isi_kw": self.gizli_isi_kw,
            "toplam_nem_yuku_kg_h": self.toplam_nem_yuku_kg_h,
            "gerekli_nem_alma_kg_h": self.gerekli_nem_alma_kg_h,
            "onerilen_nem_alma_kg_h": self.onerilen_nem_alma_kg_h,
            "nem_alma_kapasitesi_kw": self.nem_alma_kapasitesi_kw,
            "gerekli_havalandirma_m3_h": self.gerekli_havalandirma_m3_h,
            "onerilen_havalandirma_m3_h": self.onerilen_havalandirma_m3_h,
            "taze_hava_m3_h": self.taze_hava_m3_h,
            "ic_ozgul_nem_g_kg": self.ic_ozgul_nem_g_kg,
            "dis_ozgul_nem_g_kg": self.dis_ozgul_nem_g_kg,
            "nem_farki_g_kg": self.nem_farki_g_kg,
            "nem_uygun": self.nem_uygun,
            "havalandirma_uygun": self.havalandirma_uygun,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzNemAlmaSonucu":
        return cls(
            buharlasma_kg_h=float(d.get("buharlasma_kg_h", 0.0)),
            buharlasma_l_s=float(d.get("buharlasma_l_s", 0.0)),
            gizli_isi_kw=float(d.get("gizli_isi_kw", 0.0)),
            toplam_nem_yuku_kg_h=float(d.get("toplam_nem_yuku_kg_h", 0.0)),
            gerekli_nem_alma_kg_h=float(d.get("gerekli_nem_alma_kg_h", 0.0)),
            onerilen_nem_alma_kg_h=float(d.get("onerilen_nem_alma_kg_h", 0.0)),
            nem_alma_kapasitesi_kw=float(d.get("nem_alma_kapasitesi_kw", 0.0)),
            gerekli_havalandirma_m3_h=float(d.get("gerekli_havalandirma_m3_h", 0.0)),
            onerilen_havalandirma_m3_h=float(d.get("onerilen_havalandirma_m3_h", 0.0)),
            taze_hava_m3_h=float(d.get("taze_hava_m3_h", 0.0)),
            ic_ozgul_nem_g_kg=float(d.get("ic_ozgul_nem_g_kg", 0.0)),
            dis_ozgul_nem_g_kg=float(d.get("dis_ozgul_nem_g_kg", 0.0)),
            nem_farki_g_kg=float(d.get("nem_farki_g_kg", 0.0)),
            nem_uygun=bool(d.get("nem_uygun", True)),
            havalandirma_uygun=bool(d.get("havalandirma_uygun", True)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "VDI 2089"),
        )


# =====================================================================
#  11) SÜS HAVUZU / FISKIYE — GİRDİ
# =====================================================================
@dataclass
class HavuzSusFiskiyeGirdi:
    """Süs havuzu ve fıskiye hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Süs Havuzu / Fıskiye"

    # Süs havuzu
    havuz_tipi: str = "sus_dekoratif"
    su_hacmi_m3: float = 6.0
    su_yuzey_alani_m2: float = 15.0
    su_derinligi_m: float = 0.4
    cevre_uzunlugu_m: float = 20.0

    # Fıskiye
    fiskiye_var: bool = True
    fiskiye_sayisi: int = 3
    fiskiye_yuksekligi_m: float = 1.5
    fiskiye_nozul_dn_mm: int = 25

    # Aydınlatma
    aydinlatma_var: bool = True
    aydinlatma_lux: float = 200.0
    aydinlatma_sayisi: int = 6

    # Sirkülasyon
    sirkulasyon_saati: float = 12.0
    pompa_basinc_bar: float = 1.0

    # Su kaynağı
    dolum_suyu_kaynak: str = "Şebeke"
    su_kaybi_yuzde_gun: float = 2.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "su_hacmi_m3": self.su_hacmi_m3,
            "su_yuzey_alani_m2": self.su_yuzey_alani_m2,
            "su_derinligi_m": self.su_derinligi_m,
            "cevre_uzunlugu_m": self.cevre_uzunlugu_m,
            "fiskiye_var": self.fiskiye_var,
            "fiskiye_sayisi": self.fiskiye_sayisi,
            "fiskiye_yuksekligi_m": self.fiskiye_yuksekligi_m,
            "fiskiye_nozul_dn_mm": self.fiskiye_nozul_dn_mm,
            "aydinlatma_var": self.aydinlatma_var,
            "aydinlatma_lux": self.aydinlatma_lux,
            "aydinlatma_sayisi": self.aydinlatma_sayisi,
            "sirkulasyon_saati": self.sirkulasyon_saati,
            "pompa_basinc_bar": self.pompa_basinc_bar,
            "dolum_suyu_kaynak": self.dolum_suyu_kaynak,
            "su_kaybi_yuzde_gun": self.su_kaybi_yuzde_gun,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzSusFiskiyeGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Süs Havuzu / Fıskiye"),
            havuz_tipi=d.get("havuz_tipi", "sus_dekoratif"),
            su_hacmi_m3=float(d.get("su_hacmi_m3", 6.0)),
            su_yuzey_alani_m2=float(d.get("su_yuzey_alani_m2", 15.0)),
            su_derinligi_m=float(d.get("su_derinligi_m", 0.4)),
            cevre_uzunlugu_m=float(d.get("cevre_uzunlugu_m", 20.0)),
            fiskiye_var=bool(d.get("fiskiye_var", True)),
            fiskiye_sayisi=int(d.get("fiskiye_sayisi", 3)),
            fiskiye_yuksekligi_m=float(d.get("fiskiye_yuksekligi_m", 1.5)),
            fiskiye_nozul_dn_mm=int(d.get("fiskiye_nozul_dn_mm", 25)),
            aydinlatma_var=bool(d.get("aydinlatma_var", True)),
            aydinlatma_lux=float(d.get("aydinlatma_lux", 200.0)),
            aydinlatma_sayisi=int(d.get("aydinlatma_sayisi", 6)),
            sirkulasyon_saati=float(d.get("sirkulasyon_saati", 12.0)),
            pompa_basinc_bar=float(d.get("pompa_basinc_bar", 1.0)),
            dolum_suyu_kaynak=d.get("dolum_suyu_kaynak", "Şebeke"),
            su_kaybi_yuzde_gun=float(d.get("su_kaybi_yuzde_gun", 2.0)),
        )


# =====================================================================
#  11) SÜS HAVUZU / FISKIYE — SONUÇ
# =====================================================================
@dataclass
class HavuzSusFiskiyeSonucu:
    """Süs havuzu ve fıskiye hesap sonuçları."""
    # Sirkülasyon
    sirkulasyon_debisi_m3_h: float = 0.0
    pompa_guc_kw: float = 0.0

    # Fıskiye
    fiskiye_debisi_m3_h: float = 0.0
    fiskiye_nozul_basinc_bar: float = 0.0
    fiskiye_toplam_debi_m3_h: float = 0.0
    fiskiye_pompa_guc_kw: float = 0.0

    # Su kaybı
    gunluk_buharlasma_m3: float = 0.0
    gunluk_su_ihtiyaci_m3: float = 0.0

    # Aydınlatma
    toplam_isik_akisi_lm: float = 0.0
    toplam_guc_w: float = 0.0

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "TS EN 13451-1"

    def to_dict(self) -> dict:
        return {
            "sirkulasyon_debisi_m3_h": self.sirkulasyon_debisi_m3_h,
            "pompa_guc_kw": self.pompa_guc_kw,
            "fiskiye_debisi_m3_h": self.fiskiye_debisi_m3_h,
            "fiskiye_nozul_basinc_bar": self.fiskiye_nozul_basinc_bar,
            "fiskiye_toplam_debi_m3_h": self.fiskiye_toplam_debi_m3_h,
            "fiskiye_pompa_guc_kw": self.fiskiye_pompa_guc_kw,
            "gunluk_buharlasma_m3": self.gunluk_buharlasma_m3,
            "gunluk_su_ihtiyaci_m3": self.gunluk_su_ihtiyaci_m3,
            "toplam_isik_akisi_lm": self.toplam_isik_akisi_lm,
            "toplam_guc_w": self.toplam_guc_w,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzSusFiskiyeSonucu":
        return cls(
            sirkulasyon_debisi_m3_h=float(d.get("sirkulasyon_debisi_m3_h", 0.0)),
            pompa_guc_kw=float(d.get("pompa_guc_kw", 0.0)),
            fiskiye_debisi_m3_h=float(d.get("fiskiye_debisi_m3_h", 0.0)),
            fiskiye_nozul_basinc_bar=float(d.get("fiskiye_nozul_basinc_bar", 0.0)),
            fiskiye_toplam_debi_m3_h=float(d.get("fiskiye_toplam_debi_m3_h", 0.0)),
            fiskiye_pompa_guc_kw=float(d.get("fiskiye_pompa_guc_kw", 0.0)),
            gunluk_buharlasma_m3=float(d.get("gunluk_buharlasma_m3", 0.0)),
            gunluk_su_ihtiyaci_m3=float(d.get("gunluk_su_ihtiyaci_m3", 0.0)),
            toplam_isik_akisi_lm=float(d.get("toplam_isik_akisi_lm", 0.0)),
            toplam_guc_w=float(d.get("toplam_guc_w", 0.0)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "TS EN 13451-1"),
        )


# =====================================================================
#  12) BUHAR/KONDENS ENTEGRASYONU — GİRDİ
# =====================================================================
@dataclass
class HavuzBuharEntegrasyonGirdi:
    """Havuz ısıtması için buhar/kondens entegrasyonu hesap girdileri."""
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    tag: str = ""
    proje_adi: str = "Buhar/Kondens Entegrasyonu"

    # Bağlantı
    havuz_tipi: str = "yuzme_ozel"
    isitma_yuku_kw: float = 20.0  # Modül 6'dan

    # Buhar parametreleri
    buhar_basinc_bar: float = 3.0
    buhar_sicaklik_c: float = 133.5
    buhar_kuru_kalite: float = 0.98

    # Kondens
    kondens_sicaklik_c: float = 90.0
    kondens_geri_donus_yuzde: float = 80.0

    # Eşanjör
    esanjor_tipi: str = "Plakalı"  # "Plakalı" veya "Borulu"
    esanjor_u_w_m2k: float = 4000.0
    su_giris_sicakligi_c: float = 25.0
    su_cikis_sicakligi_c: float = 30.0

    # Emniyet
    emniyet_faktoru: float = 1.15
    kirlilik_faktoru: float = 0.85

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "proje_adi": self.proje_adi,
            "havuz_tipi": self.havuz_tipi,
            "isitma_yuku_kw": self.isitma_yuku_kw,
            "buhar_basinc_bar": self.buhar_basinc_bar,
            "buhar_sicaklik_c": self.buhar_sicaklik_c,
            "buhar_kuru_kalite": self.buhar_kuru_kalite,
            "kondens_sicaklik_c": self.kondens_sicaklik_c,
            "kondens_geri_donus_yuzde": self.kondens_geri_donus_yuzde,
            "esanjor_tipi": self.esanjor_tipi,
            "esanjor_u_w_m2k": self.esanjor_u_w_m2k,
            "su_giris_sicakligi_c": self.su_giris_sicakligi_c,
            "su_cikis_sicakligi_c": self.su_cikis_sicakligi_c,
            "emniyet_faktoru": self.emniyet_faktoru,
            "kirlilik_faktoru": self.kirlilik_faktoru,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzBuharEntegrasyonGirdi":
        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            proje_adi=d.get("proje_adi", "Buhar/Kondens Entegrasyonu"),
            havuz_tipi=d.get("havuz_tipi", "yuzme_ozel"),
            isitma_yuku_kw=float(d.get("isitma_yuku_kw", 20.0)),
            buhar_basinc_bar=float(d.get("buhar_basinc_bar", 3.0)),
            buhar_sicaklik_c=float(d.get("buhar_sicaklik_c", 133.5)),
            buhar_kuru_kalite=float(d.get("buhar_kuru_kalite", 0.98)),
            kondens_sicaklik_c=float(d.get("kondens_sicaklik_c", 90.0)),
            kondens_geri_donus_yuzde=float(d.get("kondens_geri_donus_yuzde", 80.0)),
            esanjor_tipi=d.get("esanjor_tipi", "Plakalı"),
            esanjor_u_w_m2k=float(d.get("esanjor_u_w_m2k", 4000.0)),
            su_giris_sicakligi_c=float(d.get("su_giris_sicakligi_c", 25.0)),
            su_cikis_sicakligi_c=float(d.get("su_cikis_sicakligi_c", 30.0)),
            emniyet_faktoru=float(d.get("emniyet_faktoru", 1.15)),
            kirlilik_faktoru=float(d.get("kirlilik_faktoru", 0.85)),
        )


# =====================================================================
#  12) BUHAR/KONDENS ENTEGRASYONU — SONUÇ
# =====================================================================
@dataclass
class HavuzBuharEntegrasyonSonucu:
    """Buhar/kondens entegrasyonu hesap sonuçları."""
    # Eşanjör
    esanjor_alani_m2: float = 0.0
    lmtd_c: float = 0.0
    gerekli_isitma_kw: float = 0.0

    # Buhar
    buhar_debisi_kg_h: float = 0.0
    buhar_isi_kw: float = 0.0
    entalpi_buhar_kj_kg: float = 0.0
    entalpi_kondens_kj_kg: float = 0.0

    # Kondens
    kondens_debisi_kg_h: float = 0.0
    geri_donen_kondens_kg_h: float = 0.0
    kondens_isi_geri_kazanim_kw: float = 0.0

    # Kontroller
    lmtd_uygun: bool = True
    esanjor_uygun: bool = True

    # Rapor ve uyarı
    uyarilar: List[str] = field(default_factory=list)
    rapor_metni: str = ""
    standart_referansi: str = "TEMA / ASME B31.1"

    def to_dict(self) -> dict:
        return {
            "esanjor_alani_m2": self.esanjor_alani_m2,
            "lmtd_c": self.lmtd_c,
            "gerekli_isitma_kw": self.gerekli_isitma_kw,
            "buhar_debisi_kg_h": self.buhar_debisi_kg_h,
            "buhar_isi_kw": self.buhar_isi_kw,
            "entalpi_buhar_kj_kg": self.entalpi_buhar_kj_kg,
            "entalpi_kondens_kj_kg": self.entalpi_kondens_kj_kg,
            "kondens_debisi_kg_h": self.kondens_debisi_kg_h,
            "geri_donen_kondens_kg_h": self.geri_donen_kondens_kg_h,
            "kondens_isi_geri_kazanim_kw": self.kondens_isi_geri_kazanim_kw,
            "lmtd_uygun": self.lmtd_uygun,
            "esanjor_uygun": self.esanjor_uygun,
            "uyarilar": self.uyarilar,
            "rapor_metni": self.rapor_metni,
            "standart_referansi": self.standart_referansi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzBuharEntegrasyonSonucu":
        return cls(
            esanjor_alani_m2=float(d.get("esanjor_alani_m2", 0.0)),
            lmtd_c=float(d.get("lmtd_c", 0.0)),
            gerekli_isitma_kw=float(d.get("gerekli_isitma_kw", 0.0)),
            buhar_debisi_kg_h=float(d.get("buhar_debisi_kg_h", 0.0)),
            buhar_isi_kw=float(d.get("buhar_isi_kw", 0.0)),
            entalpi_buhar_kj_kg=float(d.get("entalpi_buhar_kj_kg", 0.0)),
            entalpi_kondens_kj_kg=float(d.get("entalpi_kondens_kj_kg", 0.0)),
            kondens_debisi_kg_h=float(d.get("kondens_debisi_kg_h", 0.0)),
            geri_donen_kondens_kg_h=float(d.get("geri_donen_kondens_kg_h", 0.0)),
            kondens_isi_geri_kazanim_kw=float(d.get("kondens_isi_geri_kazanim_kw", 0.0)),
            lmtd_uygun=bool(d.get("lmtd_uygun", True)),
            esanjor_uygun=bool(d.get("esanjor_uygun", True)),
            uyarilar=list(d.get("uyarilar", [])),
            rapor_metni=d.get("rapor_metni", ""),
            standart_referansi=d.get("standart_referansi", "TEMA / ASME B31.1"),
        )


# =====================================================================
#  HAVUZ PROJESİ — ÜST SINIF (DOSYANIN EN SONUNDA)
# =====================================================================
@dataclass
class HavuzProjesi:
    """Bir projeye ait tüm havuz sistemleri.

    Bu sınıf 12 modülün tüm girdi ve sonuçlarını bir arada tutar.
    Motor (core/engines/havuz_motoru.py) bu sınıfı alır, tüm modülleri
    sırayla hesaplar, sonuçları doldurur.
    """
    # Kimlik
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    proje_adi: str = "Havuz Projesi"
    proje_kodu: str = ""
    musteri: str = ""
    tarih: str = ""
    hazirlayan: str = ""

    # Modül 1: Havuz Hacmi
    havuz_hacmi: Optional[HavuzHacmiGirdi] = None
    havuz_hacmi_sonuc: Optional[HavuzHacmiSonucu] = None

    # Modül 2: Su Dengesi
    su_dengesi: Optional[HavuzSuDengesiGirdi] = None
    su_dengesi_sonuc: Optional[HavuzSuDengesiSonucu] = None

    # Modül 3: Sirkülasyon
    sirkulasyon: Optional[HavuzSirkulasyonGirdi] = None
    sirkulasyon_sonuc: Optional[HavuzSirkulasyonSonucu] = None

    # Modül 4: Filtrasyon
    filtrasyon: Optional[HavuzFiltrasyonGirdi] = None
    filtrasyon_sonuc: Optional[HavuzFiltrasyonSonucu] = None

    # Modül 5: Isı Kaybı
    isi_kaybi: Optional[HavuzIsiKaybiGirdi] = None
    isi_kaybi_sonuc: Optional[HavuzIsiKaybiSonucu] = None

    # Modül 6: Isıtma
    isitma: Optional[HavuzIsitmaGirdi] = None
    isitma_sonuc: Optional[HavuzIsitmaSonucu] = None

    # Modül 7: Kimyasal Dozaj
    kimyasal: Optional[HavuzKimyasalGirdi] = None
    kimyasal_sonuc: Optional[HavuzKimyasalSonucu] = None

    # Modül 8: Pompa
    pompa: Optional[HavuzPompaGirdi] = None
    pompa_sonuc: Optional[HavuzPompaSonucu] = None

    # Modül 9: Borulama
    boru: Optional[HavuzBoruGirdi] = None
    boru_sonuc: Optional[HavuzBoruSonucu] = None

    # Modül 10: Nem Alma
    nem_alma: Optional[HavuzNemAlmaGirdi] = None
    nem_alma_sonuc: Optional[HavuzNemAlmaSonucu] = None

    # Modül 11: Süs Havuzu / Fıskiye
    sus_fiskiye: Optional[HavuzSusFiskiyeGirdi] = None
    sus_fiskiye_sonuc: Optional[HavuzSusFiskiyeSonucu] = None

    # Modül 12: Buhar/Kondens Entegrasyonu
    buhar_entegrasyon: Optional[HavuzBuharEntegrasyonGirdi] = None
    buhar_entegrasyon_sonuc: Optional[HavuzBuharEntegrasyonSonucu] = None

    # Ek bilgiler
    notlar: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "proje_adi": self.proje_adi,
            "proje_kodu": self.proje_kodu,
            "musteri": self.musteri,
            "tarih": self.tarih,
            "hazirlayan": self.hazirlayan,
            "havuz_hacmi": self.havuz_hacmi.to_dict() if self.havuz_hacmi else None,
            "havuz_hacmi_sonuc": self.havuz_hacmi_sonuc.to_dict() if self.havuz_hacmi_sonuc else None,
            "su_dengesi": self.su_dengesi.to_dict() if self.su_dengesi else None,
            "su_dengesi_sonuc": self.su_dengesi_sonuc.to_dict() if self.su_dengesi_sonuc else None,
            "sirkulasyon": self.sirkulasyon.to_dict() if self.sirkulasyon else None,
            "sirkulasyon_sonuc": self.sirkulasyon_sonuc.to_dict() if self.sirkulasyon_sonuc else None,
            "filtrasyon": self.filtrasyon.to_dict() if self.filtrasyon else None,
            "filtrasyon_sonuc": self.filtrasyon_sonuc.to_dict() if self.filtrasyon_sonuc else None,
            "isi_kaybi": self.isi_kaybi.to_dict() if self.isi_kaybi else None,
            "isi_kaybi_sonuc": self.isi_kaybi_sonuc.to_dict() if self.isi_kaybi_sonuc else None,
            "isitma": self.isitma.to_dict() if self.isitma else None,
            "isitma_sonuc": self.isitma_sonuc.to_dict() if self.isitma_sonuc else None,
            "kimyasal": self.kimyasal.to_dict() if self.kimyasal else None,
            "kimyasal_sonuc": self.kimyasal_sonuc.to_dict() if self.kimyasal_sonuc else None,
            "pompa": self.pompa.to_dict() if self.pompa else None,
            "pompa_sonuc": self.pompa_sonuc.to_dict() if self.pompa_sonuc else None,
            "boru": self.boru.to_dict() if self.boru else None,
            "boru_sonuc": self.boru_sonuc.to_dict() if self.boru_sonuc else None,
            "nem_alma": self.nem_alma.to_dict() if self.nem_alma else None,
            "nem_alma_sonuc": self.nem_alma_sonuc.to_dict() if self.nem_alma_sonuc else None,
            "sus_fiskiye": self.sus_fiskiye.to_dict() if self.sus_fiskiye else None,
            "sus_fiskiye_sonuc": self.sus_fiskiye_sonuc.to_dict() if self.sus_fiskiye_sonuc else None,
            "buhar_entegrasyon": self.buhar_entegrasyon.to_dict() if self.buhar_entegrasyon else None,
            "buhar_entegrasyon_sonuc": self.buhar_entegrasyon_sonuc.to_dict() if self.buhar_entegrasyon_sonuc else None,
            "notlar": self.notlar,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "HavuzProjesi":
        def _load(key_girdi: str, key_sonuc: str, cls_girdi, cls_sonuc):
            g = d.get(key_girdi)
            s = d.get(key_sonuc)
            return (
                cls_girdi.from_dict(g) if g else None,
                cls_sonuc.from_dict(s) if s else None,
            )

        hg, hs = _load("havuz_hacmi", "havuz_hacmi_sonuc", HavuzHacmiGirdi, HavuzHacmiSonucu)
        sdg, sds = _load("su_dengesi", "su_dengesi_sonuc", HavuzSuDengesiGirdi, HavuzSuDengesiSonucu)
        sg, ss = _load("sirkulasyon", "sirkulasyon_sonuc", HavuzSirkulasyonGirdi, HavuzSirkulasyonSonucu)
        fg, fs = _load("filtrasyon", "filtrasyon_sonuc", HavuzFiltrasyonGirdi, HavuzFiltrasyonSonucu)
        ikg, iks = _load("isi_kaybi", "isi_kaybi_sonuc", HavuzIsiKaybiGirdi, HavuzIsiKaybiSonucu)
        ig, is_ = _load("isitma", "isitma_sonuc", HavuzIsitmaGirdi, HavuzIsitmaSonucu)
        kg, ks = _load("kimyasal", "kimyasal_sonuc", HavuzKimyasalGirdi, HavuzKimyasalSonucu)
        pg, ps = _load("pompa", "pompa_sonuc", HavuzPompaGirdi, HavuzPompaSonucu)
        bg, bs = _load("boru", "boru_sonuc", HavuzBoruGirdi, HavuzBoruSonucu)
        ng, ns = _load("nem_alma", "nem_alma_sonuc", HavuzNemAlmaGirdi, HavuzNemAlmaSonucu)
        sfg, sfs = _load("sus_fiskiye", "sus_fiskiye_sonuc", HavuzSusFiskiyeGirdi, HavuzSusFiskiyeSonucu)
        beg, bes = _load("buhar_entegrasyon", "buhar_entegrasyon_sonuc", HavuzBuharEntegrasyonGirdi, HavuzBuharEntegrasyonSonucu)

        return cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            proje_adi=d.get("proje_adi", "Havuz Projesi"),
            proje_kodu=d.get("proje_kodu", ""),
            musteri=d.get("musteri", ""),
            tarih=d.get("tarih", ""),
            hazirlayan=d.get("hazirlayan", ""),
            havuz_hacmi=hg, havuz_hacmi_sonuc=hs,
            su_dengesi=sdg, su_dengesi_sonuc=sds,
            sirkulasyon=sg, sirkulasyon_sonuc=ss,
            filtrasyon=fg, filtrasyon_sonuc=fs,
            isi_kaybi=ikg, isi_kaybi_sonuc=iks,
            isitma=ig, isitma_sonuc=is_,
            kimyasal=kg, kimyasal_sonuc=ks,
            pompa=pg, pompa_sonuc=ps,
            boru=bg, boru_sonuc=bs,
            nem_alma=ng, nem_alma_sonuc=ns,
            sus_fiskiye=sfg, sus_fiskiye_sonuc=sfs,
            buhar_entegrasyon=beg, buhar_entegrasyon_sonuc=bes,
            notlar=d.get("notlar", ""),
        )