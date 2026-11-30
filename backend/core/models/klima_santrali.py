# core/models/klima_santrali.py
"""
Klima Santrali (AHU — Air Handling Unit) modelleri.

v1:
  * Hücre tabanlı yapı (Filtre, Ön Isıtıcı, Soğutucu, Nemlendirici, Son Isıtıcı, Fan, ...)
  * 9 hazır çevrim tipi + serbest hücre dizisi (kullanıcı ekleyip çıkarabilir)
  * 3 opsiyonlu termal yük kaynağı: mahal / toplam / manuel
  * Hücre sıralaması (`sira`) ve hesap sonucu (`hesap_sonucu`)
  * `to_dict` / `from_dict` round-trip desteği

v2:
  * Hijyen modu alanları (uygulama alanı, iç yüzey malzemesi, filtre kademesi, UV, antibakteriyel)
  * Hijyen için ek ESP ve ek güç alanları
  * Hijyen BOM satırları için hazırlık

Kapsam:
  * Hucre           — Tek bir klima santrali bileşeni
  * KlimaSantrali   — Tüm sistem (hücreler + parametreler + yükler + hijyen)
  * KlimaSantraliSonuc — Motor çıktısı (psikrometrik + kapasiteler + formül metni)

Katalog: data/references/klima_santrali_katalog.py
Hijyen:  data/references/ahu_hijyen_katalogu.py
Motor:   core/engines/klima_santrali_motoru.py
"""

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


# =====================================================================
#  ENUM'LAR
# =====================================================================
class HucreTipi(str, Enum):
    """Klima santrali hücre tipleri."""
    FILTRE = "filtre"
    ON_ISITICI = "on_isitici"
    ISITICI = "isitici"                # genel ısıtıcı (ön/son ayrımı yoksa)
    SOGUTUCU = "sogutucu"
    NEMLENDIRICI = "nemlendirici"
    SON_ISITICI = "son_isitici"
    FAN = "fan"
    ISI_GERI_KAZANIM = "isi_geri_kazanim"
    SUSTURUCU = "susturucu"
    KARISIM_KUTUSU = "karisim_kutusu"
    DREN_TEPESI = "dren_tepesi"
    ISI_POMPASI = "isi_pompasi"
    ELEKTRIKLI_ISITICI = "elektrikli_isitici"
    ULTRAVIOLET = "ultraviolet"
    DIGER = "diger"


class YukKaynagi(str, Enum):
    """Termal yükün nereden alındığı."""
    MAHAL = "mahal"       # Isı kaybı/kazancı sekmesinden SEÇİLİ mahal
    TOPLAM = "toplam"     # Tüm mahallerin toplamı (bina toplamı)
    MANUEL = "manuel"     # Kullanıcı elle girer


class CevrimTipi(str, Enum):
    """9 hazır klima santrali çevrim senaryosu."""
    TAZE_ISITMA_SULU = "100_taze_isitma_sulu_nem"
    TAZE_ISITMA = "100_taze_isitma"
    TAZE_ISITMA_BUHARLI = "100_taze_isitma_buharli_nem"
    KARISIM_ISITMA = "karisim_isitma"
    KARISIM_ISITMA_SULU = "karisim_isitma_sulu_nem"
    KARISIM_ISITMA_BUHARLI = "karisim_isitma_buharli_nem"
    TAZE_SOGUTMA = "100_taze_sogutma"
    KARISIM_SOGUTMA = "karisim_sogutma"
    PRIMER_SOGUTMA = "primer_sogutma"

    @property
    def etiket(self) -> str:
        """İnsan-okur etiket (UI'da gösterilir)."""
        return _CEVRIM_ETIKETLERI.get(self.value, self.value)

    @classmethod
    def etiketten_bul(cls, etiket: str) -> "CevrimTipi":
        """UI'daki metinden enum değerine dönüşüm."""
        for k, v in _CEVRIM_ETIKETLERI.items():
            if v == etiket:
                return cls(k)
        return cls.KARISIM_ISITMA_SULU


# Çevrim tipi ↔ UI etiketi eşleşmesi (katalogda da kullanılabilir)
_CEVRIM_ETIKETLERI: Dict[str, str] = {
    "100_taze_isitma_sulu_nem":     "% 100 Taze Havalı Isıtma - Sulu Nemlendirme",
    "100_taze_isitma":              "% 100 Taze Havalı Isıtma",
    "100_taze_isitma_buharli_nem":  "% 100 Taze Havalı Isıtma - Buharlı Nemlendirme",
    "karisim_isitma":               "Karışım Havalı Isıtma",
    "karisim_isitma_sulu_nem":      "Karışım Havalı Isıtma - Sulu Nemlendirme",
    "karisim_isitma_buharli_nem":   "Karışım Havalı Isıtma - Buharlı Nemlendirme",
    "100_taze_sogutma":             "% 100 Taze Havalı Soğutma",
    "karisim_sogutma":              "Karışım Havalı Soğutma",
    "primer_sogutma":               "Primer Havalı Soğutma",
}


# =====================================================================
#  HİJYEN ENUM'LARI (v2)
# =====================================================================
class HijyenModu(str, Enum):
    """Hijyen modu seviyesi."""
    STANDART = "standart"       # Konfor (ofis, AVM, otel)
    HIJYENIK = "hijyenik"       # Hassas (hastane genel, gıda, laboratuvar)
    HASTANE = "hastane"         # Kritik (ameliyathane, ilaç üretim, temiz oda)


class IcYuzeyMalzeme(str, Enum):
    """İç yüzey malzemesi."""
    GALVANIZ = "galvaniz"           # Standart
    PASLANMAZ_304 = "paslanmaz_304" # Hijyenik
    PASLANMAZ_316 = "paslanmaz_316" # Kritik (kimyasal direnç)


# =====================================================================
#  HÜCRE
# =====================================================================
@dataclass
class Hucre:
    """
    Klima santrali içindeki tek bir bileşen (filtre, batarya, fan, ...).

    `ozellikler` sözlüğü serbest — katalogdan yüklenir, kullanıcı düzenleyebilir.
    `hesap_sonucu` motor tarafından doldurulur (kapasite, basınç kaybı, ...).
    """
    tip: HucreTipi
    sira: int = 0
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

    # Kullanıcı tarafından girilebilen / katalogdan gelen parametreler
    # Örn: {"filtre_sinifi": "F7", "basinc_kaybi_pa": 120}
    ozellikler: Dict[str, Any] = field(default_factory=dict)

    # Motor tarafından doldurulur
    # Örn: {"kapasite_kw": 12.5, "basinc_kaybi_pa": 95, "guc_kw": 3.2}
    hesap_sonucu: Optional[Dict[str, Any]] = None

    # UI'da gösterilecek etiket (kullanıcı düzenleyebilir)
    etiket: str = ""

    # -----------------------------------------------------------------
    @property
    def gorunen_ad(self) -> str:
        """UI'da gösterilecek ad: etiket varsa onu, yoksa tip.value."""
        return self.etiket or self.tip.value.replace("_", " ").title()

    def ozellik(self, anahtar: str, varsayilan: Any = 0.0) -> Any:
        """Özellik okuma kısayolu."""
        return self.ozellikler.get(anahtar, varsayilan)

    # -----------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "tip": self.tip.value,
            "sira": self.sira,
            "id": self.id,
            "ozellikler": dict(self.ozellikler),
            "hesap_sonucu": dict(self.hesap_sonucu) if self.hesap_sonucu else None,
            "etiket": self.etiket,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Hucre":
        return cls(
            tip=HucreTipi(d.get("tip", "diger")),
            sira=int(d.get("sira", 0)),
            id=d.get("id", uuid.uuid4().hex[:8]),
            ozellikler=dict(d.get("ozellikler", {})),
            hesap_sonucu=dict(d["hesap_sonucu"]) if d.get("hesap_sonucu") else None,
            etiket=d.get("etiket", ""),
        )


# =====================================================================
#  MOTOR ÇIKTISI (SONUÇ)
# =====================================================================
@dataclass
class KlimaSantraliSonuc:
    """
    Klima santrali hesap motorunun çıktısı.

    Psikrometrik noktalar + kapasiteler + debi + formül metni + hücre bazlı sonuçlar.
    """
    # Psikrometrik noktalar (yaz sezonu)
    t_ufleme_yaz: float = 0.0
    x_ufleme_yaz: float = 0.0
    t_adp: float = 0.0
    x_adp: float = 0.0
    shr: float = 0.0

    # Debi
    v_debi_m3h: float = 0.0
    hava_yogunlugu: float = 1.2

    # Kapasiteler (W)
    q_sogutma_toplam_w: float = 0.0
    q_sogutma_duyulur_w: float = 0.0
    q_sogutma_gizli_w: float = 0.0
    q_isitma_toplam_w: float = 0.0

    # Nemlendirici
    nemlendirici_kg_h: float = 0.0

    # Kış sezonu noktaları
    t_giris_kis: float = 0.0
    x_giris_kis: float = 0.0
    t_ufleme_kis: float = 0.0
    x_ufleme_kis: float = 0.0
    t2: Optional[float] = None    # ön ısıtıcı çıkışı
    x2: Optional[float] = None
    t3: Optional[float] = None    # nemlendirici çıkışı
    x3: Optional[float] = None
    q_on_isitici_w: float = 0.0
    q_son_isitici_w: float = 0.0

    # Karışım (taze hava < 100% ise)
    t_karisim_yaz: Optional[float] = None
    x_karisim_yaz: Optional[float] = None

    # Hücre bazlı sonuçlar (motor doldurur)
    # Örn: [{"sira": 0, "tip": "filtre", "basinc_kaybi_pa": 120}, ...]
    hucre_sonuclari: List[Dict[str, Any]] = field(default_factory=list)

    # Toplam ESP (harici statik basınç)
    toplam_esp_pa: float = 0.0

    # Hesap detayları (mevcut formul_metni)
    formul_metni: str = ""

    # Uyarılar / notlar
    uyarilar: List[str] = field(default_factory=list)

    # --- v2: Hijyen katkıları ---
    hijyen_ek_esp_pa: float = 0.0
    hijyen_ek_guc_w: float = 0.0

    # -----------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "t_ufleme_yaz": self.t_ufleme_yaz,
            "x_ufleme_yaz": self.x_ufleme_yaz,
            "t_adp": self.t_adp,
            "x_adp": self.x_adp,
            "shr": self.shr,
            "v_debi_m3h": self.v_debi_m3h,
            "hava_yogunlugu": self.hava_yogunlugu,
            "q_sogutma_toplam_w": self.q_sogutma_toplam_w,
            "q_sogutma_duyulur_w": self.q_sogutma_duyulur_w,
            "q_sogutma_gizli_w": self.q_sogutma_gizli_w,
            "q_isitma_toplam_w": self.q_isitma_toplam_w,
            "nemlendirici_kg_h": self.nemlendirici_kg_h,
            "t_giris_kis": self.t_giris_kis,
            "x_giris_kis": self.x_giris_kis,
            "t_ufleme_kis": self.t_ufleme_kis,
            "x_ufleme_kis": self.x_ufleme_kis,
            "t2": self.t2, "x2": self.x2,
            "t3": self.t3, "x3": self.x3,
            "q_on_isitici_w": self.q_on_isitici_w,
            "q_son_isitici_w": self.q_son_isitici_w,
            "t_karisim_yaz": self.t_karisim_yaz,
            "x_karisim_yaz": self.x_karisim_yaz,
            "hucre_sonuclari": list(self.hucre_sonuclari),
            "toplam_esp_pa": self.toplam_esp_pa,
            "formul_metni": self.formul_metni,
            "uyarilar": list(self.uyarilar),
            "hijyen_ek_esp_pa": self.hijyen_ek_esp_pa,
            "hijyen_ek_guc_w": self.hijyen_ek_guc_w,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "KlimaSantraliSonuc":
        return cls(
            t_ufleme_yaz=float(d.get("t_ufleme_yaz", 0)),
            x_ufleme_yaz=float(d.get("x_ufleme_yaz", 0)),
            t_adp=float(d.get("t_adp", 0)),
            x_adp=float(d.get("x_adp", 0)),
            shr=float(d.get("shr", 0)),
            v_debi_m3h=float(d.get("v_debi_m3h", 0)),
            hava_yogunlugu=float(d.get("hava_yogunlugu", 1.2)),
            q_sogutma_toplam_w=float(d.get("q_sogutma_toplam_w", 0)),
            q_sogutma_duyulur_w=float(d.get("q_sogutma_duyulur_w", 0)),
            q_sogutma_gizli_w=float(d.get("q_sogutma_gizli_w", 0)),
            q_isitma_toplam_w=float(d.get("q_isitma_toplam_w", 0)),
            nemlendirici_kg_h=float(d.get("nemlendirici_kg_h", 0)),
            t_giris_kis=float(d.get("t_giris_kis", 0)),
            x_giris_kis=float(d.get("x_giris_kis", 0)),
            t_ufleme_kis=float(d.get("t_ufleme_kis", 0)),
            x_ufleme_kis=float(d.get("x_ufleme_kis", 0)),
            t2=d.get("t2"), x2=d.get("x2"),
            t3=d.get("t3"), x3=d.get("x3"),
            q_on_isitici_w=float(d.get("q_on_isitici_w", 0)),
            q_son_isitici_w=float(d.get("q_son_isitici_w", 0)),
            t_karisim_yaz=d.get("t_karisim_yaz"),
            x_karisim_yaz=d.get("x_karisim_yaz"),
            hucre_sonuclari=list(d.get("hucre_sonuclari", [])),
            toplam_esp_pa=float(d.get("toplam_esp_pa", 0)),
            formul_metni=d.get("formul_metni", ""),
            uyarilar=list(d.get("uyarilar", [])),
            hijyen_ek_esp_pa=float(d.get("hijyen_ek_esp_pa", 0)),
            hijyen_ek_guc_w=float(d.get("hijyen_ek_guc_w", 0)),
        )


# =====================================================================
#  ANA MODEL
# =====================================================================
@dataclass
class KlimaSantrali:
    """
    Tek bir klima santrali (AHU).

    Hücreler sıralı bir liste (`sira` ile). Her hücre kendi özelliklerini taşır.
    Termal yükler 3 opsiyonlu kaynaktan doldurulur.
    Hijyen modu opsiyoneldir (v2).
    """
    # --- Kimlik ---
    tag: str = ""                              # Cihaz kodu (AHU-01)
    mahal: str = ""                            # Hizmet verdiği mahal
    proje_adi: str = "Klima Santrali"
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

    # --- Çevrim ---
    cevrim_tipi: CevrimTipi = CevrimTipi.KARISIM_ISITMA_SULU
    taze_hava_orani: float = 0.5               # 0.0 - 1.0
    fan_stratejisi: str = "CAV"                # "CAV" / "VAV"
    hedef_kis_ufleme_c: float = 35.0

    # --- Hücreler ---
    hucreler: List[Hucre] = field(default_factory=list)

    # --- Dizayn parametreleri ---
    rakim_m: float = 0.0
    dis_kis_kt: float = 0.0                    # Kış dış kuru termometre
    dis_yaz_kt: float = 33.0                   # Yaz dış kuru termometre
    dis_yaz_yt: float = 24.0                   # Yaz dış yaş termometre
    mahal_yaz_kt: float = 26.0
    mahal_kis_kt: float = 22.0
    mahal_yaz_rh: float = 50.0
    mahal_kis_rh: float = 50.0
    bpf: float = 0.10                          # Bypass faktörü

    # --- Termal yükler ---
    yuk_kaynagi: YukKaynagi = YukKaynagi.MANUEL
    yuk_kaynagi_mahal: str = ""                # MAHAL seçildiyse hangi mahal
    q_isitma_w: float = 25000.0                # Kış ısı kaybı
    q_duyulur_w: float = 30000.0               # Yaz duyulur ısı kazancı
    q_gizli_w: float = 5000.0                  # Yaz gizli ısı kazancı

    # --- Hijyen modu (v2) ---
    hijyen_modu: HijyenModu = HijyenModu.STANDART
    hijyen_uygulama: str = ""                  # "Hastane Ameliyathane" vs.
    ic_yuzey_malzeme: IcYuzeyMalzeme = IcYuzeyMalzeme.GALVANIZ
    filtre_kademesi: int = 1                   # 1 | 2 | 3
    filtre_siniflari: List[str] = field(default_factory=lambda: ["F7"])
    uv_lamba: bool = False
    antibakteriyel: bool = False
    ek_esp_pa: float = 0.0                     # Hijyen ek ESP
    ek_guc_w: float = 0.0                      # Hijyen ek güç (UV vs.)
    hijyen_standartlar: List[str] = field(default_factory=list)

    # --- Sonuç (motor doldurur) ---
    sonuc: Optional[KlimaSantraliSonuc] = None

    # =================================================================
    #  HÜCRE İŞLEMLERİ
    # =================================================================
    def hucre_ekle(self, tip: HucreTipi, ozellikler: Optional[Dict[str, Any]] = None,
                   sira: Optional[int] = None, etiket: str = "") -> Hucre:
        """
        Yeni bir hücre ekler. Sıra verilmezse en sona eklenir.
        Verilirse o sıraya yerleştirilir ve diğerleri kaydırılır.
        """
        yeni = Hucre(
            tip=tip,
            ozellikler=dict(ozellikler) if ozellikler else {},
            etiket=etiket,
        )
        if sira is None:
            yeni.sira = len(self.hucreler)
            self.hucreler.append(yeni)
        else:
            yeni.sira = sira
            self.hucreler.insert(sira, yeni)
            self._siralari_guncelle()
        return yeni

    def hucre_sil(self, hucre_id: str) -> bool:
        """ID'ye göre hücre siler. Başarılıysa True döner."""
        for i, h in enumerate(self.hucreler):
            if h.id == hucre_id:
                del self.hucreler[i]
                self._siralari_guncelle()
                return True
        return False

    def hucre_tasi(self, hucre_id: str, yeni_sira: int) -> bool:
        """Bir hücreyi başka bir sıraya taşır."""
        for i, h in enumerate(self.hucreler):
            if h.id == hucre_id:
                hc = self.hucreler.pop(i)
                yeni_sira = max(0, min(yeni_sira, len(self.hucreler)))
                self.hucreler.insert(yeni_sira, hc)
                self._siralari_guncelle()
                return True
        return False

    def hucre_bul(self, hucre_id: str) -> Optional[Hucre]:
        """ID'ye göre hücre bulur."""
        for h in self.hucreler:
            if h.id == hucre_id:
                return h
        return None

    def hucre_tipleri(self) -> List[HucreTipi]:
        """Hücrelerin tip listesi (sıralı)."""
        return [h.tip for h in sorted(self.hucreler, key=lambda x: x.sira)]

    def _siralari_guncelle(self) -> None:
        """Tüm hücrelerin `sira` alanını 0..N-1 olarak yeniden atar."""
        for i, h in enumerate(self.hucreler):
            h.sira = i

    # =================================================================
    #  YÜK KAYNAĞI
    # =================================================================
    def yuk_ozeti(self) -> Dict[str, Any]:
        """
        Mevcut yük kaynağına göre özet döner.
        (UI bilgilendirme / motor girişi için)
        """
        return {
            "kaynak": self.yuk_kaynagi.value,
            "mahal": self.yuk_kaynagi_mahal if self.yuk_kaynagi == YukKaynagi.MAHAL else "",
            "q_isitma_w": self.q_isitma_w,
            "q_duyulur_w": self.q_duyulur_w,
            "q_gizli_w": self.q_gizli_w,
            "toplam_yaz_w": self.q_duyulur_w + self.q_gizli_w,
        }

    # =================================================================
    #  HİJYEN (v2)
    # =================================================================
    def hijyen_aktif_mi(self) -> bool:
        """Hijyen modu aktif mi?"""
        return self.hijyen_modu != HijyenModu.STANDART

    def hijyen_ozeti(self) -> Dict[str, Any]:
        """Hijyen modu bilgisi (UI/rapor için)."""
        return {
            "mod": self.hijyen_modu.value,
            "uygulama": self.hijyen_uygulama,
            "ic_yuzey": self.ic_yuzey_malzeme.value,
            "filtre_kademesi": self.filtre_kademesi,
            "filtre_siniflari": list(self.filtre_siniflari),
            "uv_lamba": self.uv_lamba,
            "antibakteriyel": self.antibakteriyel,
            "ek_esp_pa": self.ek_esp_pa,
            "ek_guc_w": self.ek_guc_w,
            "standartlar": list(self.hijyen_standartlar),
        }

    # =================================================================
    #  YARDIMCI
    # =================================================================
    def tam_mi(self) -> bool:
        """Hesaplama için minimum gereksinimleri kontrol eder."""
        if self.taze_hava_orani < 0 or self.taze_hava_orani > 1:
            return False
        if self.q_duyulur_w < 0 or self.q_gizli_w < 0 or self.q_isitma_w < 0:
            return False
        if not self.hucreler:
            return False
        return True

    def ozet(self) -> str:
        """Tek satır özet (UI başlığı / log)."""
        hijyen_str = ""
        if self.hijyen_aktif_mi():
            hijyen_str = f" | {self.hijyen_modu.value.upper()}"
        return (
            f"{self.tag or '(tagsız)'} | {self.cevrim_tipi.etiket} | "
            f"Taze: {self.taze_hava_orani*100:.0f}% | "
            f"{len(self.hucreler)} hücre | "
            f"Kaynak: {self.yuk_kaynagi.value}{hijyen_str}"
        )

    # =================================================================
    #  SERİLEŞTİRME
    # =================================================================
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tag": self.tag,
            "mahal": self.mahal,
            "proje_adi": self.proje_adi,
            "cevrim_tipi": self.cevrim_tipi.value,
            "taze_hava_orani": self.taze_hava_orani,
            "fan_stratejisi": self.fan_stratejisi,
            "hedef_kis_ufleme_c": self.hedef_kis_ufleme_c,
            "hucreler": [h.to_dict() for h in self.hucreler],
            "rakim_m": self.rakim_m,
            "dis_kis_kt": self.dis_kis_kt,
            "dis_yaz_kt": self.dis_yaz_kt,
            "dis_yaz_yt": self.dis_yaz_yt,
            "mahal_yaz_kt": self.mahal_yaz_kt,
            "mahal_kis_kt": self.mahal_kis_kt,
            "mahal_yaz_rh": self.mahal_yaz_rh,
            "mahal_kis_rh": self.mahal_kis_rh,
            "bpf": self.bpf,
            "yuk_kaynagi": self.yuk_kaynagi.value,
            "yuk_kaynagi_mahal": self.yuk_kaynagi_mahal,
            "q_isitma_w": self.q_isitma_w,
            "q_duyulur_w": self.q_duyulur_w,
            "q_gizli_w": self.q_gizli_w,
            # Hijyen (v2)
            "hijyen_modu": self.hijyen_modu.value,
            "hijyen_uygulama": self.hijyen_uygulama,
            "ic_yuzey_malzeme": self.ic_yuzey_malzeme.value,
            "filtre_kademesi": self.filtre_kademesi,
            "filtre_siniflari": list(self.filtre_siniflari),
            "uv_lamba": self.uv_lamba,
            "antibakteriyel": self.antibakteriyel,
            "ek_esp_pa": self.ek_esp_pa,
            "ek_guc_w": self.ek_guc_w,
            "hijyen_standartlar": list(self.hijyen_standartlar),
            "sonuc": self.sonuc.to_dict() if self.sonuc else None,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "KlimaSantrali":
        ks = cls(
            id=d.get("id", uuid.uuid4().hex[:8]),
            tag=d.get("tag", ""),
            mahal=d.get("mahal", ""),
            proje_adi=d.get("proje_adi", "Klima Santrali"),
            cevrim_tipi=CevrimTipi(d.get("cevrim_tipi", "karisim_isitma_sulu_nem")),
            taze_hava_orani=float(d.get("taze_hava_orani", 0.5)),
            fan_stratejisi=d.get("fan_stratejisi", "CAV"),
            hedef_kis_ufleme_c=float(d.get("hedef_kis_ufleme_c", 35.0)),
            rakim_m=float(d.get("rakim_m", 0)),
            dis_kis_kt=float(d.get("dis_kis_kt", 0)),
            dis_yaz_kt=float(d.get("dis_yaz_kt", 33)),
            dis_yaz_yt=float(d.get("dis_yaz_yt", 24)),
            mahal_yaz_kt=float(d.get("mahal_yaz_kt", 26)),
            mahal_kis_kt=float(d.get("mahal_kis_kt", 22)),
            mahal_yaz_rh=float(d.get("mahal_yaz_rh", 50)),
            mahal_kis_rh=float(d.get("mahal_kis_rh", 50)),
            bpf=float(d.get("bpf", 0.10)),
            yuk_kaynagi=YukKaynagi(d.get("yuk_kaynagi", "manuel")),
            yuk_kaynagi_mahal=d.get("yuk_kaynagi_mahal", ""),
            q_isitma_w=float(d.get("q_isitma_w", 25000)),
            q_duyulur_w=float(d.get("q_duyulur_w", 30000)),
            q_gizli_w=float(d.get("q_gizli_w", 5000)),
            # Hijyen (v2)
            hijyen_modu=HijyenModu(d.get("hijyen_modu", "standart")),
            hijyen_uygulama=d.get("hijyen_uygulama", ""),
            ic_yuzey_malzeme=IcYuzeyMalzeme(d.get("ic_yuzey_malzeme", "galvaniz")),
            filtre_kademesi=int(d.get("filtre_kademesi", 1)),
            filtre_siniflari=list(d.get("filtre_siniflari", ["F7"])),
            uv_lamba=bool(d.get("uv_lamba", False)),
            antibakteriyel=bool(d.get("antibakteriyel", False)),
            ek_esp_pa=float(d.get("ek_esp_pa", 0)),
            ek_guc_w=float(d.get("ek_guc_w", 0)),
            hijyen_standartlar=list(d.get("hijyen_standartlar", [])),
        )
        for hd in d.get("hucreler", []):
            ks.hucreler.append(Hucre.from_dict(hd))
        if d.get("sonuc"):
            ks.sonuc = KlimaSantraliSonuc.from_dict(d["sonuc"])
        ks._siralari_guncelle()
        return ks


# =====================================================================
#  PROJE (ÇOKLU SANTRAL — hiyerarşi yerine düz sözlük)
# =====================================================================
@dataclass
class KlimaSantraliProjesi:
    """
    Birden çok klima santralini barındıran proje.

    VRV'deki `VrvSistemi` gibi tek bir sistem değil — burada N tane
    bağımsız AHU olabilir (AHU-01, AHU-02, ...).
    """
    proje_adi: str = "Klima Santrali Projesi"
    sehir: str = ""
    santraller: Dict[str, KlimaSantrali] = field(default_factory=dict)
    # {tag: KlimaSantrali}

    def ekle(self, ks: KlimaSantrali) -> str:
        """Santral ekler. Tag boşsa otomatik atanır."""
        if not ks.tag:
            ks.tag = self._sonraki_tag()
        self.santraller[ks.tag] = ks
        return ks.tag

    def sil(self, tag: str) -> bool:
        if tag in self.santraller:
            del self.santraller[tag]
            return True
        return False

    def get(self, tag: str) -> Optional[KlimaSantrali]:
        return self.santraller.get(tag)

    def tum_santraller(self) -> List[KlimaSantrali]:
        return list(self.santraller.values())

    def _sonraki_tag(self) -> str:
        n = 1
        while f"AHU-{n:02d}" in self.santraller:
            n += 1
        return f"AHU-{n:02d}"

    def to_dict(self) -> dict:
        return {
            "proje_adi": self.proje_adi,
            "sehir": self.sehir,
            "santraller": {k: v.to_dict() for k, v in self.santraller.items()},
        }

    @classmethod
    def from_dict(cls, d: dict) -> "KlimaSantraliProjesi":
        p = cls(
            proje_adi=d.get("proje_adi", "Klima Santrali Projesi"),
            sehir=d.get("sehir", ""),
        )
        for tag, sd in d.get("santraller", {}).items():
            ks = KlimaSantrali.from_dict(sd)
            if not ks.tag:
                ks.tag = tag
            p.santraller[ks.tag] = ks
        return p