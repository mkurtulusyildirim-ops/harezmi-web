# core/models/vrv.py
"""
VRV/VRF (Variable Refrigerant Volume/Flow) sistem modelleri.

v3:
  * Hiyerarşi desteği: ZonGrubu (ağaç yapı, sınırsız derinlik)
  * Aynı zonada birden fazla iç ünite: Zona.ic_uniteler (List)
  * Geriye uyumlu: eski `secili_ic_unite` property olarak kalır

v2: VrvSistemi'ne mahal_tipi alanı eklendi (enerji simülasyonu için).

Kapsam:
  * İç ünite (kaset, duvar, gizli tavan, konsol, kanal)
  * Dış ünite (modüler, kompakt, yüksek verim)
  * Boru hattı (sıvı + gaz, eşdeğer uzunluk)
  * Refnet (Y-joint, header)
  * Zona (mahal + ısı yükü + seçili iç ünite(ler))
  * ZonGrubu (ağaç düğümü — bina/kat/blok/oda grupları)
  * Sistem (tüm bileşenler + hesaplar)

3 firma desteklenir: Daikin / Mitsubishi / Toshiba
Katalog: data/references/vrv_katalog.py
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Iterator


# =====================================================================
#  ENUM'LAR
# =====================================================================
class IcUniteTipi(str, Enum):
    KASET_4YON = "kaset_4yon"
    KASET_2YON = "kaset_2yon"
    DUVAR = "duvar"
    GIZLI_TAVAN_DUSUK = "gizli_tavan_dusuk"
    GIZLI_TAVAN_ORTA = "gizli_tavan_orta"
    GIZLI_TAVAN_YUKSEK = "gizli_tavan_yuksek"
    KONSOL = "konsol"
    TAVAN_SERBEST = "tavan_serbest"
    KANAL = "kanal"


class DisUniteTipi(str, Enum):
    MODULER = "moduler"
    KOMPAKT = "kompakt"
    YUKSEK_VERIM = "yuksek_verim"
    ISI_GERI_KAZANIM = "isi_geri_kazanim"


class Refrigerant(str, Enum):
    R410A = "R410A"
    R32 = "R32"
    R454B = "R454B"


class Sezon(str, Enum):
    YAZ = "yaz"
    KIS = "kis"


class DugumTipi(str, Enum):
    """Hiyerarşi düğüm tipi."""
    BINA = "bina"
    KAT = "kat"
    BLOK = "blok"
    GRUP = "grup"
    OZEL = "ozel"       # kullanıcı tanımlı


# =====================================================================
#  İÇ ÜNİTE
# =====================================================================
@dataclass
class IcUnite:
    """İç ünite (evaporatör)."""
    firma: str
    model: str
    tip: IcUniteTipi
    kapasite_sog_kw: float
    kapasite_isit_kw: float
    debi_m3h: float = 0.0
    ses_nr_db: float = 0.0
    guc_w: float = 0.0
    agirlik_kg: float = 0.0
    max_boru_m: float = 0.0

    # Bağlantı ölçüleri (mm)
    sivi_cap_mm: float = 0.0
    gaz_cap_mm: float = 0.0
    dren_cap_mm: float = 25.0

    # Seçim için
    min_kapasite_kw: float = field(default=0.0, init=False)

    def __post_init__(self):
        self.min_kapasite_kw = min(self.kapasite_sog_kw, self.kapasite_isit_kw)

    @property
    def kapasite_max(self) -> float:
        return max(self.kapasite_sog_kw, self.kapasite_isit_kw)

    def uygun_mu(self, gerekli_kw: float, tolerans: float = 1.10) -> bool:
        return (self.kapasite_max >= gerekli_kw * 0.85 and
                self.kapasite_max <= gerekli_kw * tolerans)

    def to_dict(self) -> dict:
        return {
            "firma": self.firma, "model": self.model, "tip": self.tip.value,
            "kapasite_sog_kw": self.kapasite_sog_kw,
            "kapasite_isit_kw": self.kapasite_isit_kw,
            "sivi_cap_mm": self.sivi_cap_mm, "gaz_cap_mm": self.gaz_cap_mm,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "IcUnite":
        return cls(
            firma=d.get("firma", ""),
            model=d.get("model", ""),
            tip=IcUniteTipi(d.get("tip", "kaset_4yon")),
            kapasite_sog_kw=float(d.get("kapasite_sog_kw", 0)),
            kapasite_isit_kw=float(d.get("kapasite_isit_kw", 0)),
            debi_m3h=float(d.get("debi_m3h", 0)),
            ses_nr_db=float(d.get("ses_nr_db", 0)),
            guc_w=float(d.get("guc_w", 0)),
            agirlik_kg=float(d.get("agirlik_kg", 0)),
            max_boru_m=float(d.get("max_boru_m", 0)),
            sivi_cap_mm=float(d.get("sivi_cap_mm", 0)),
            gaz_cap_mm=float(d.get("gaz_cap_mm", 0)),
        )


# =====================================================================
#  DIŞ ÜNİTE
# =====================================================================
@dataclass
class DisUnite:
    """Dış ünite (kompresör grubu)."""
    firma: str
    model: str
    tip: DisUniteTipi
    refrigerant: Refrigerant
    kapasite_sog_kw: float
    kapasite_isit_kw: float
    guc_sog_kw: float = 0.0
    guc_isit_kw: float = 0.0
    cop: float = 3.5
    eer: float = 3.2
    max_ic_unite: int = 16
    min_kombinasyon_orani: float = 0.50
    max_kombinasyon_orani: float = 1.30
    agirlik_kg: float = 0.0
    ses_db: float = 0.0
    besleme_faz: int = 3

    @property
    def kapasite_max(self) -> float:
        return max(self.kapasite_sog_kw, self.kapasite_isit_kw)

    def kombinasyon_orani_kontrol(self, toplam_ic_kw: float) -> dict:
        cr = toplam_ic_kw / self.kapasite_max if self.kapasite_max > 0 else 0
        uygun = self.min_kombinasyon_orani <= cr <= self.max_kombinasyon_orani
        return {
            "oran": cr,
            "uygun": uygun,
            "mesaj": (
                f"CR = %{cr*100:.1f}  "
                f"(limit %{self.min_kombinasyon_orani*100:.0f}-"
                f"%{self.max_kombinasyon_orani*100:.0f})"
            ),
        }

    def to_dict(self) -> dict:
        return {
            "firma": self.firma, "model": self.model, "tip": self.tip.value,
            "refrigerant": self.refrigerant.value,
            "kapasite_sog_kw": self.kapasite_sog_kw,
            "kapasite_isit_kw": self.kapasite_isit_kw,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "DisUnite":
        return cls(
            firma=d.get("firma", ""),
            model=d.get("model", ""),
            tip=DisUniteTipi(d.get("tip", "moduler")),
            refrigerant=Refrigerant(d.get("refrigerant", "R410A")),
            kapasite_sog_kw=float(d.get("kapasite_sog_kw", 0)),
            kapasite_isit_kw=float(d.get("kapasite_isit_kw", 0)),
            max_ic_unite=int(d.get("max_ic_unite", 16)),
        )


# =====================================================================
#  BORU HATTI
# =====================================================================
@dataclass
class BoruHatti:
    """Boru hattı (sıvı veya gaz)."""
    cap_mm: float
    uzunluk_m: float
    tip: str = "sivi"
    etiket: str = ""

    # Eşdeğer uzunluk hesapları için
    dirsek_90_sayisi: int = 0
    dirsek_45_sayisi: int = 0
    trap_sayisi: int = 0

    # [v3] Hiyerarşi seviyesi (ağaç derinliği)
    seviye: int = 0

    # [v3] Hangi grup düğümüne ait (ZonGrubu.id)
    grup_id: str = ""

    @property
    def esdeger_uzunluk_m(self) -> float:
        return (self.uzunluk_m
                + self.dirsek_90_sayisi * 0.5
                + self.dirsek_45_sayisi * 0.3
                + self.trap_sayisi * 2.5)

    def sivi_sarj_kg(self, faktorler: Dict[float, float]) -> float:
        if self.tip != "sivi":
            return 0.0
        faktor = faktorler.get(self.cap_mm, 0.0)
        return self.uzunluk_m * faktor

    def to_dict(self) -> dict:
        return {
            "cap_mm": self.cap_mm, "uzunluk_m": self.uzunluk_m,
            "tip": self.tip, "etiket": self.etiket,
            "dirsek_90_sayisi": self.dirsek_90_sayisi,
            "dirsek_45_sayisi": self.dirsek_45_sayisi,
            "trap_sayisi": self.trap_sayisi,
            "seviye": self.seviye, "grup_id": self.grup_id,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BoruHatti":
        return cls(
            cap_mm=float(d.get("cap_mm", 0)),
            uzunluk_m=float(d.get("uzunluk_m", 0)),
            tip=d.get("tip", "sivi"),
            etiket=d.get("etiket", ""),
            dirsek_90_sayisi=int(d.get("dirsek_90_sayisi", 0)),
            dirsek_45_sayisi=int(d.get("dirsek_45_sayisi", 0)),
            trap_sayisi=int(d.get("trap_sayisi", 0)),
            seviye=int(d.get("seviye", 0)),
            grup_id=d.get("grup_id", ""),
        )


# =====================================================================
#  REFNET
# =====================================================================
@dataclass
class Refnet:
    """Daikin Refnet joint veya header."""
    firma: str
    model: str
    tip: str                    # "joint" / "header"
    baglanti_sayisi: int
    max_toplam_kapasite_kw: float
    esdeger_uzunluk_m: float = 0.5

    # [v3] Hiyerarşi seviyesi
    seviye: int = 0

    # [v3] Hangi grup düğümüne ait
    grup_id: str = ""

    # [v3] Altındaki toplam kapasite (motor doldurur)
    alt_toplam_kapasite_kw: float = 0.0

    def uygun_mu(self, sistem_kapasite_kw: float) -> bool:
        return sistem_kapasite_kw <= self.max_toplam_kapasite_kw

    def to_dict(self) -> dict:
        return {
            "firma": self.firma, "model": self.model, "tip": self.tip,
            "baglanti_sayisi": self.baglanti_sayisi,
            "max_toplam_kapasite_kw": self.max_toplam_kapasite_kw,
            "esdeger_uzunluk_m": self.esdeger_uzunluk_m,
            "seviye": self.seviye, "grup_id": self.grup_id,
            "alt_toplam_kapasite_kw": self.alt_toplam_kapasite_kw,
        }


# =====================================================================
#  ZON GRUBU (Hiyerarşi Düğümü) — YENİ v3
# =====================================================================
@dataclass
class ZonGrubu:
    """
    Hiyerarşi düğümü — bina/kat/blok/grup.

    Ağaç yapısı:
        Bina
        ├── Kat 1
        │   ├── Ofis Bloğu
        │   │   └── (zonalar: Ofis-1, Ofis-2)
        │   └── (zonalar: Toplantı)
        └── Kat 2
            └── ...

    Aynı düğümde hem alt_gruplar hem zonalar olabilir.
    """
    ad: str
    tip: DugumTipi = DugumTipi.GRUP
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

    # Ağaç ilişkileri
    parent_id: Optional[str] = None
    alt_gruplar: List["ZonGrubu"] = field(default_factory=list)

    # Bu gruba doğrudan bağlı zonalar
    zonalar: List["Zona"] = field(default_factory=list)

    # Hiyerarşi seviyesi (kök=0)
    seviye: int = 0

    # Not
    aciklama: str = ""

    # -----------------------------------------------------------------
    #  AĞAÇ İŞLEMLERİ
    # -----------------------------------------------------------------
    def grup_ekle(self, ad: str, tip: DugumTipi = DugumTipi.GRUP) -> "ZonGrubu":
        """Bu grubun altına yeni bir grup ekler."""
        yeni = ZonGrubu(
            ad=ad, tip=tip,
            parent_id=self.id,
            seviye=self.seviye + 1,
        )
        self.alt_gruplar.append(yeni)
        return yeni

    def zona_ekle(self, z: "Zona") -> None:
        """Bu gruba bir zona ekler."""
        self.zonalar.append(z)

    def tum_zonalar(self) -> Iterator["Zona"]:
        """Bu grup ve tüm alt gruplardaki zonaları dolaşır (DFS)."""
        for z in self.zonalar:
            yield z
        for alt in self.alt_gruplar:
            yield from alt.tum_zonalar()

    def tum_gruplar(self) -> Iterator["ZonGrubu"]:
        """Bu grup ve tüm alt gruplar (DFS)."""
        yield self
        for alt in self.alt_gruplar:
            yield from alt.tum_gruplar()

    def toplam_zona_sayisi(self) -> int:
        return sum(1 for _ in self.tum_zonalar())

    def toplam_sog_yuk_kw(self) -> float:
        return sum(z.sogutma_yuku_kw for z in self.tum_zonalar())

    def toplam_isit_yuk_kw(self) -> float:
        return sum(z.isitma_yuku_kw for z in self.tum_zonalar())

    def toplam_ic_kapasite_kw(self) -> float:
        """Bu grup ve altındaki tüm iç ünitelerin toplam kapasitesi."""
        return sum(
            u.kapasite_max
            for z in self.tum_zonalar()
            for u in z.ic_uniteler
        )

    def ic_unite_sayisi(self) -> int:
        """Bu grup ve altındaki toplam iç ünite adedi."""
        return sum(len(z.ic_uniteler) for z in self.tum_zonalar())

    # -----------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "ad": self.ad,
            "tip": self.tip.value,
            "id": self.id,
            "parent_id": self.parent_id,
            "seviye": self.seviye,
            "aciklama": self.aciklama,
            "alt_gruplar": [g.to_dict() for g in self.alt_gruplar],
            "zonalar": [z.to_dict() for z in self.zonalar],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ZonGrubu":
        g = cls(
            ad=d.get("ad", "Grup"),
            tip=DugumTipi(d.get("tip", "grup")),
            id=d.get("id", uuid.uuid4().hex[:8]),
            parent_id=d.get("parent_id"),
            seviye=int(d.get("seviye", 0)),
            aciklama=d.get("aciklama", ""),
        )
        for zd in d.get("zonalar", []):
            g.zonalar.append(Zona.from_dict(zd))
        for gd in d.get("alt_gruplar", []):
            g.alt_gruplar.append(ZonGrubu.from_dict(gd))
        return g


# =====================================================================
#  ZONA — v3 (çoklu iç ünite + hiyerarşi)
# =====================================================================
@dataclass
class Zona:
    """Mahal / oda."""
    ad: str
    alan_m2: float = 0.0
    hacim_m3: float = 0.0
    sogutma_yuku_kw: float = 0.0
    isitma_yuku_kw: float = 0.0
    ic_unite_tipi: IcUniteTipi = IcUniteTipi.KASET_4YON
    yuk_kaynagi: str = "manuel"

    # [v3] Hiyerarşi
    grup_id: str = ""                 # bağlı olduğu grup id
    kat: str = ""                     # "Kat 1" (kısayol)
    grup_adi: str = ""                # "Ofis Bloğu" (kısayol)

    # [v3] Çoklu iç ünite
    ic_unite_adet: int = 1            # kaç iç ünite olacak
    ic_uniteler: List[IcUnite] = field(default_factory=list)

    # Geriye uyumlu (tek iç ünite)
    secili_ic_unite: Optional[IcUnite] = None

    # Gerçek kapasiteler (motor doldurur)
    gercek_kapasite_sog_kw: float = 0.0
    gercek_kapasite_isit_kw: float = 0.0

    # -----------------------------------------------------------------
    @property
    def max_yuk_kw(self) -> float:
        return max(self.sogutma_yuku_kw, self.isitma_yuku_kw)

    @property
    def toplam_ic_kapasite_kw(self) -> float:
        """Bu zonadaki tüm iç ünitelerin toplam kapasitesi (max)."""
        if self.ic_uniteler:
            return sum(u.kapasite_max for u in self.ic_uniteler)
        if self.secili_ic_unite:
            return self.secili_ic_unite.kapasite_max * self.ic_unite_adet
        return 0.0

    @property
    def efektif_ic_unite(self) -> Optional[IcUnite]:
        """
        Geriye uyumluluk: tek iç ünite varsa onu, çokluysa ilkini döndürür.
        (Rapor/diyagram eski kodları için)
        """
        if self.ic_uniteler:
            return self.ic_uniteler[0]
        return self.secili_ic_unite

    def ic_ekle(self, u: IcUnite) -> None:
        """Zonaya bir iç ünite ekler."""
        self.ic_uniteler.append(u)
        # Geriye uyumluluk: ilk eklenen secili_ic_unite olur
        if self.secili_ic_unite is None:
            self.secili_ic_unite = u

    def ic_uniteleri_temizle(self) -> None:
        self.ic_uniteler.clear()
        self.secili_ic_unite = None

    # -----------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "ad": self.ad, "alan_m2": self.alan_m2, "hacim_m3": self.hacim_m3,
            "sogutma_yuku_kw": self.sogutma_yuku_kw,
            "isitma_yuku_kw": self.isitma_yuku_kw,
            "ic_unite_tipi": self.ic_unite_tipi.value,
            "yuk_kaynagi": self.yuk_kaynagi,
            "grup_id": self.grup_id,
            "kat": self.kat, "grup_adi": self.grup_adi,
            "ic_unite_adet": self.ic_unite_adet,
            "ic_uniteler": [u.to_dict() for u in self.ic_uniteler],
            "secili_ic_unite": (
                self.secili_ic_unite.to_dict() if self.secili_ic_unite else None
            ),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Zona":
        secili = d.get("secili_ic_unite")
        z = cls(
            ad=d.get("ad", "Oda"),
            alan_m2=float(d.get("alan_m2", 0)),
            hacim_m3=float(d.get("hacim_m3", 0)),
            sogutma_yuku_kw=float(d.get("sogutma_yuku_kw", 0)),
            isitma_yuku_kw=float(d.get("isitma_yuku_kw", 0)),
            ic_unite_tipi=IcUniteTipi(d.get("ic_unite_tipi", "kaset_4yon")),
            yuk_kaynagi=d.get("yuk_kaynagi", "manuel"),
            grup_id=d.get("grup_id", ""),
            kat=d.get("kat", ""),
            grup_adi=d.get("grup_adi", ""),
            ic_unite_adet=int(d.get("ic_unite_adet", 1)),
            secili_ic_unite=IcUnite.from_dict(secili) if secili else None,
        )
        for ud in d.get("ic_uniteler", []):
            z.ic_uniteler.append(IcUnite.from_dict(ud))
        return z


# =====================================================================
#  SİSTEM — v3 (hiyerarşi desteği ile)
# =====================================================================
@dataclass
class VrvSistemi:
    """Tüm VRV sistemi."""
    proje_adi: str = "VRV Sistemi"
    firma: str = "Daikin"
    refrigerant: Refrigerant = Refrigerant.R410A

    # Tasarım sıcaklıkları
    dis_tasarim_sicakligi_c: float = 35.0
    ic_tasarim_sicakligi_c: float = 26.0
    isitma_dis_sicaklik_c: float = -3.0
    isitma_ic_sicaklik_c: float = 20.0

    # Mahal tipi
    mahal_tipi: str = "ofis"

    # [v3] DÜZ LİSTE (geriye uyumlu — hiyerarşi kullanılmazsa)
    zonalar: List[Zona] = field(default_factory=list)

    # [v3] HİYERARŞİ (opsiyonel — None ise düz liste kullanılır)
    kok_grup: Optional[ZonGrubu] = None

    # Seçim
    secili_dis_unite: Optional[DisUnite] = None
    diversite_orani: float = 1.0
    kombinasyon_orani: float = 1.0

    # Boru hatları
    ana_sivi_boru: Optional[BoruHatti] = None
    ana_gaz_boru: Optional[BoruHatti] = None
    brans_borular: List[BoruHatti] = field(default_factory=list)

    # [v3] Hiyerarşik boru hatları (her seviye)
    seviye_borulari: List[BoruHatti] = field(default_factory=list)

    # Refnet'ler
    refnetler: List[Refnet] = field(default_factory=list)

    # Şarj
    ek_sarj_kg: float = 0.0
    fabrika_sarj_kg: float = 0.0
    toplam_sarj_kg: float = 0.0

    # Enerji
    toplam_elektrik_kwh_yil: float = 0.0

    # -----------------------------------------------------------------
    #  ZONA / GRUP EKLEME
    # -----------------------------------------------------------------
    def zona_ekle(self, z: Zona) -> None:
        """Düz listeye ekler (geriye uyumlu)."""
        self.zonalar.append(z)

    def kok_grup_olustur(self, ad: str = "Bina") -> ZonGrubu:
        """Hiyerarşinin kökünü oluşturur (yoksa)."""
        if self.kok_grup is None:
            self.kok_grup = ZonGrubu(ad=ad, tip=DugumTipi.BINA, seviye=0)
        return self.kok_grup

    # -----------------------------------------------------------------
    #  TÜM ZONALARA ERİŞİM (hiyerarşi varsa oradan)
    # -----------------------------------------------------------------
    def tum_zonalar(self) -> List[Zona]:
        """
        Hiyerarşi varsa oradan, yoksa düz listeden tüm zonaları döner.
        """
        if self.kok_grup is not None:
            return list(self.kok_grup.tum_zonalar())
        return list(self.zonalar)

    def tum_gruplar(self) -> List[ZonGrubu]:
        """Hiyerarşideki tüm gruplar (kök dahil)."""
        if self.kok_grup is not None:
            return list(self.kok_grup.tum_gruplar())
        return []

    def hiyerarsi_var_mi(self) -> bool:
        return self.kok_grup is not None

    # -----------------------------------------------------------------
    #  TOPLAMLAR (hiyerarşi uyumlu)
    # -----------------------------------------------------------------
    def toplam_sog_yuk_kw(self) -> float:
        return sum(z.sogutma_yuku_kw for z in self.tum_zonalar())

    def toplam_isit_yuk_kw(self) -> float:
        return sum(z.isitma_yuku_kw for z in self.tum_zonalar())

    def toplam_ic_kapasite_kw(self) -> float:
        """Tüm iç ünitelerin toplam kapasitesi (max)."""
        toplam = 0.0
        for z in self.tum_zonalar():
            if z.ic_uniteler:
                toplam += sum(u.kapasite_max for u in z.ic_uniteler)
            elif z.secili_ic_unite:
                toplam += z.secili_ic_unite.kapasite_max * z.ic_unite_adet
        return toplam

    def toplam_ic_unite_sayisi(self) -> int:
        """Sistemdeki toplam iç ünite adedi."""
        toplam = 0
        for z in self.tum_zonalar():
            if z.ic_uniteler:
                toplam += len(z.ic_uniteler)
            elif z.secili_ic_unite:
                toplam += z.ic_unite_adet
        return toplam

    def secili_zon_sayisi(self) -> int:
        """İç ünitesi olan zona sayısı."""
        return sum(1 for z in self.tum_zonalar() if z.ic_uniteler or z.secili_ic_unite)

    # -----------------------------------------------------------------
    #  SERİLEŞTİRME
    # -----------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "proje_adi": self.proje_adi,
            "firma": self.firma,
            "refrigerant": self.refrigerant.value,
            "dis_tasarim_sicakligi_c": self.dis_tasarim_sicakligi_c,
            "ic_tasarim_sicakligi_c": self.ic_tasarim_sicakligi_c,
            "isitma_dis_sicaklik_c": self.isitma_dis_sicaklik_c,
            "isitma_ic_sicaklik_c": self.isitma_ic_sicaklik_c,
            "mahal_tipi": self.mahal_tipi,
            "zonalar": [z.to_dict() for z in self.zonalar],
            "kok_grup": self.kok_grup.to_dict() if self.kok_grup else None,
            "secili_dis_unite": (
                self.secili_dis_unite.to_dict() if self.secili_dis_unite else None
            ),
            "diversite_orani": self.diversite_orani,
            "kombinasyon_orani": self.kombinasyon_orani,
            "ek_sarj_kg": self.ek_sarj_kg,
            "fabrika_sarj_kg": self.fabrika_sarj_kg,
            "toplam_sarj_kg": self.toplam_sarj_kg,
            "refnetler": [r.to_dict() for r in self.refnetler],
            "seviye_borulari": [b.to_dict() for b in self.seviye_borulari],
            "toplam_elektrik_kwh_yil": self.toplam_elektrik_kwh_yil,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "VrvSistemi":
        sistem = cls(
            proje_adi=d.get("proje_adi", "VRV Sistemi"),
            firma=d.get("firma", "Daikin"),
            refrigerant=Refrigerant(d.get("refrigerant", "R410A")),
            dis_tasarim_sicakligi_c=float(d.get("dis_tasarim_sicakligi_c", 35)),
            ic_tasarim_sicakligi_c=float(d.get("ic_tasarim_sicakligi_c", 26)),
            isitma_dis_sicaklik_c=float(d.get("isitma_dis_sicaklik_c", -3)),
            isitma_ic_sicaklik_c=float(d.get("isitma_ic_sicaklik_c", 20)),
            mahal_tipi=d.get("mahal_tipi", "ofis"),
            diversite_orani=float(d.get("diversite_orani", 1.0)),
            kombinasyon_orani=float(d.get("kombinasyon_orani", 1.0)),
            ek_sarj_kg=float(d.get("ek_sarj_kg", 0)),
            fabrika_sarj_kg=float(d.get("fabrika_sarj_kg", 0)),
            toplam_sarj_kg=float(d.get("toplam_sarj_kg", 0)),
            toplam_elektrik_kwh_yil=float(d.get("toplam_elektrik_kwh_yil", 0)),
        )

        # Düz zonalar
        for zd in d.get("zonalar", []):
            sistem.zonalar.append(Zona.from_dict(zd))

        # Hiyerarşi
        kg = d.get("kok_grup")
        if kg:
            sistem.kok_grup = ZonGrubu.from_dict(kg)

        # Dış ünite
        dd = d.get("secili_dis_unite")
        if dd:
            sistem.secili_dis_unite = DisUnite.from_dict(dd)

        # Refnetler
        for rd in d.get("refnetler", []):
            sistem.refnetler.append(Refnet(
                firma=rd.get("firma", sistem.firma),
                model=rd.get("model", ""),
                tip=rd.get("tip", "joint"),
                baglanti_sayisi=int(rd.get("baglanti_sayisi", 2)),
                max_toplam_kapasite_kw=float(rd.get("max_toplam_kapasite_kw", 0)),
                esdeger_uzunluk_m=float(rd.get("esdeger_uzunluk_m", 0.5)),
                seviye=int(rd.get("seviye", 0)),
                grup_id=rd.get("grup_id", ""),
                alt_toplam_kapasite_kw=float(rd.get("alt_toplam_kapasite_kw", 0)),
            ))

        # Seviye boruları
        for bd in d.get("seviye_borulari", []):
            sistem.seviye_borulari.append(BoruHatti.from_dict(bd))

        return sistem