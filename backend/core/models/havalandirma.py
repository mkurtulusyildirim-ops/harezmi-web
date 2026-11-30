# core/models/havalandirma.py
"""
Havalandırma sisteminin kanonik veri modelleri.

v5: KanalSegmenti'ne yalıtım + Z ekseni + zon alanları eklendi.
    KanalSistemi'ne basinc_sinifi_pa + fanlar (çoklu fan) eklendi.
    Fan dataclass tanımlandı.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Dict, List, Optional, Any


# =====================================================================
#  ENUM'LAR
# =====================================================================
class KesitTipi(str, Enum):
    DIKDORTGEN = "dikdortgen"
    YUVARLAK   = "yuvarlak"
    OVAL       = "oval"


class HesapModu(str, Enum):
    HIZA_GORE   = "hiz"
    KESITE_GORE = "kesit"


class FittingKategori(str, Enum):
    TURN      = "turn"
    TEE       = "tee"
    REDUCTION = "reduction"
    DAMPER    = "damper"
    SILENCER  = "silencer"
    DIFFUSER  = "diffuser"
    GENERIC   = "generic"


# =====================================================================
#  YARDIMCILAR
# =====================================================================
def esdeger_cap_dikdortgen(en_m: float, boy_m: float) -> float:
    """ASHRAE: De = 1.30 × (a·b)^0.625 / (a+b)^0.25"""
    if en_m <= 0 or boy_m <= 0:
        return 0.0
    A = en_m * boy_m
    return 1.30 * (A ** 0.625) / ((en_m + boy_m) ** 0.25)


def _fit_default(line, default=0.0):
    if line is None:
        return default
    try:
        s = str(line).strip().replace(",", ".")
        return float(s) if s else default
    except (ValueError, TypeError):
        return default


# =====================================================================
#  FLEKS BAĞLANTI
# =====================================================================
@dataclass
class FleksBaglanti:
    cap_mm: float
    uzunluk_m: float
    tip: str = "Alüminyum Fleks"
    kivrim_sayisi: int = 0

    R_REF: Dict[str, float] = field(
        default_factory=lambda: {
            "Alüminyum Fleks": 2.5, "İzoleli Fleks": 2.0,
            "Yarı Sert Fleks": 1.5, "PVC Esnek": 1.2,
        },
        init=False, repr=False, compare=False,
    )
    ZETA_DIRSEK: float = field(default=0.9, init=False, repr=False, compare=False)

    @property
    def alan_m2(self) -> float:
        if self.cap_mm <= 0:
            return 0.0
        return math.pi * (self.cap_mm / 1000.0) ** 2 / 4.0

    def hiz_ms(self, debi_m3h: float) -> float:
        if self.alan_m2 <= 0:
            return 0.0
        return (debi_m3h / 3600.0) / self.alan_m2

    def basinc_kaybi_pa(self, debi_m3h: float, rho: float = 1.2) -> float:
        v = self.hiz_ms(debi_m3h)
        if v <= 0:
            return 0.0
        R_ref = self.R_REF.get(self.tip, 2.5)
        R = R_ref * (v / 5.0) ** 1.8
        dP_surt = R * self.uzunluk_m
        dP_yerel = max(0, int(self.kivrim_sayisi)) * self.ZETA_DIRSEK * (rho * v ** 2 / 2.0)
        return dP_surt + dP_yerel

    def rapor_satiri(self, debi_m3h: float) -> str:
        v = self.hiz_ms(debi_m3h)
        dp = self.basinc_kaybi_pa(debi_m3h)
        return (f"Ø{self.cap_mm:.0f} / {self.uzunluk_m:.1f} m / "
                f"{self.tip}  v={v:.2f} m/s  ΔP={dp:.1f} Pa")

    def to_dict(self) -> dict:
        return {
            "cap_mm": self.cap_mm, "uzunluk_m": self.uzunluk_m,
            "tip": self.tip, "kivrim_sayisi": self.kivrim_sayisi,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Optional["FleksBaglanti"]:
        if not d:
            return None
        return cls(
            cap_mm=_fit_default(d.get("cap_mm"), 200.0),
            uzunluk_m=_fit_default(d.get("uzunluk_m"), 1.5),
            tip=d.get("tip", "Alüminyum Fleks"),
            kivrim_sayisi=int(_fit_default(d.get("kivrim_sayisi"), 0)),
        )


# =====================================================================
#  MENFEZ
# =====================================================================
@dataclass
class Menfez:
    tip: str
    kesit_tipi: KesitTipi
    adet: int = 1
    debi_m3h: float = 0.0
    en_mm: Optional[float] = None
    boy_mm: Optional[float] = None
    cap_mm: Optional[float] = None
    fleks: Optional[FleksBaglanti] = None

    # Katalog bilgileri
    firma: Optional[str] = None
    katalog_kod: Optional[str] = None
    katalog_net_alan: Optional[float] = None
    katalog_zeta: Optional[float] = None
    katalog_nr: Optional[float] = None

    # Hesap çıktısı
    hiz_brut: float = field(default=0.0, init=False)
    hiz_net: float = field(default=0.0, init=False)
    deltaP_menfez: float = field(default=0.0, init=False)
    deltaP_fleks: float = field(default=0.0, init=False)

    ZETA: Dict[str, float] = field(default_factory=lambda: {
        "Tek Sıra Kanatlı Menfez": 1.2, "Çift Sıra Kanatlı Menfez": 1.8,
        "Anemostat (Dairesel)": 0.8, "Lineer Menfez": 1.5,
        "Döner Menfez (Swirl)": 2.0, "Dikdörtgen Menfez": 1.0,
        "Yarık Menfez (Slot)": 1.6,
    }, init=False, repr=False, compare=False)

    NET_ALAN_ORANI: Dict[str, float] = field(default_factory=lambda: {
        "Tek Sıra Kanatlı Menfez": 0.75, "Çift Sıra Kanatlı Menfez": 0.70,
        "Anemostat (Dairesel)": 0.55, "Lineer Menfez": 0.80,
        "Döner Menfez (Swirl)": 0.50, "Dikdörtgen Menfez": 0.75,
        "Yarık Menfez (Slot)": 0.85,
    }, init=False, repr=False, compare=False)

    V_MIN: Dict[str, float] = field(default_factory=lambda: {
        "Tek Sıra Kanatlı Menfez": 1.0, "Çift Sıra Kanatlı Menfez": 1.5,
        "Anemostat (Dairesel)": 2.0, "Lineer Menfez": 1.0,
        "Döner Menfez (Swirl)": 2.0, "Dikdörtgen Menfez": 1.0,
        "Yarık Menfez (Slot)": 0.8,
    }, init=False, repr=False, compare=False)

    V_MAX: Dict[str, float] = field(default_factory=lambda: {
        "Tek Sıra Kanatlı Menfez": 4.0, "Çift Sıra Kanatlı Menfez": 5.0,
        "Anemostat (Dairesel)": 6.0, "Lineer Menfez": 3.5,
        "Döner Menfez (Swirl)": 5.0, "Dikdörtgen Menfez": 4.0,
        "Yarık Menfez (Slot)": 3.0,
    }, init=False, repr=False, compare=False)

    @property
    def alan_brut_m2(self) -> float:
        if self.kesit_tipi == KesitTipi.YUVARLAK:
            if not self.cap_mm or self.cap_mm <= 0:
                return 0.0
            return math.pi * (self.cap_mm / 1000.0) ** 2 / 4.0
        if self.en_mm and self.boy_mm:
            return (self.en_mm / 1000.0) * (self.boy_mm / 1000.0)
        return 0.0

    @property
    def alan_net_m2(self) -> float:
        if self.katalog_net_alan and self.katalog_net_alan > 0:
            return self.katalog_net_alan
        return self.alan_brut_m2 * self.net_alan_orani

    @property
    def zeta(self) -> float:
        if self.katalog_zeta and self.katalog_zeta > 0:
            return self.katalog_zeta
        return self.ZETA.get(self.tip, 1.2)

    @property
    def net_alan_orani(self) -> float:
        return self.NET_ALAN_ORANI.get(self.tip, 1.0)

    @property
    def v_min(self) -> float:
        return self.V_MIN.get(self.tip, 1.0)

    @property
    def v_max(self) -> float:
        return self.V_MAX.get(self.tip, 4.0)

    @property
    def olcu_metni(self) -> str:
        if self.kesit_tipi == KesitTipi.YUVARLAK:
            return f"Ø{self.cap_mm or 0:.0f}"
        return f"{self.en_mm or 0:.0f}×{self.boy_mm or 0:.0f}"

    def hesapla(self, varsayilan_debi_m3h: float = 0.0, rho: float = 1.2) -> None:
        Q_toplam = self.debi_m3h if self.debi_m3h > 0 else varsayilan_debi_m3h
        adet = max(1, self.adet)
        Q_birim_m3s = (Q_toplam / 3600.0) / adet

        A_brut = self.alan_brut_m2
        A_net = self.alan_net_m2
        zeta = self.zeta

        self.hiz_brut = Q_birim_m3s / A_brut if A_brut > 0 else 0.0
        self.hiz_net = Q_birim_m3s / A_net if A_net > 0 else 0.0

        self.deltaP_menfez = zeta * (rho * self.hiz_brut ** 2 / 2.0) * adet

        self.deltaP_fleks = 0.0
        if self.fleks:
            self.deltaP_fleks = self.fleks.basinc_kaybi_pa(Q_toplam, rho)

    @property
    def deltaP_toplam(self) -> float:
        return self.deltaP_menfez + self.deltaP_fleks

    def hiz_uyarisi(self) -> Optional[str]:
        v = self.hiz_brut
        if v <= 0:
            return None
        if v < self.v_min:
            return f"Menfez hızı DÜŞÜK ({v:.2f} < {self.v_min} m/s) → ölü bölge riski"
        if v > self.v_max:
            return f"Menfez hızı YÜKSEK ({v:.2f} > {self.v_max} m/s) → ses (NR) riski"
        return None

    def to_dict(self) -> dict:
        return {
            "tip": self.tip, "kesit_tipi": self.kesit_tipi.value,
            "adet": self.adet, "debi_m3h": self.debi_m3h,
            "en_mm": self.en_mm, "boy_mm": self.boy_mm, "cap_mm": self.cap_mm,
            "fleks": self.fleks.to_dict() if self.fleks else None,
            "firma": self.firma,
            "katalog_kod": self.katalog_kod,
            "katalog_net_alan": self.katalog_net_alan,
            "katalog_zeta": self.katalog_zeta,
            "katalog_nr": self.katalog_nr,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Optional["Menfez"]:
        if not d:
            return None
        en = d.get("en_mm", d.get("genislik_mm"))
        boy = d.get("boy_mm", d.get("yukseklik_mm"))
        cap = d.get("cap_mm")
        kesit = KesitTipi.YUVARLAK if cap else KesitTipi.DIKDORTGEN
        fleks_raw = d.get("fleks")
        fleks = FleksBaglanti.from_dict(fleks_raw) if fleks_raw else None

        def _opt(key):
            v = d.get(key)
            return _fit_default(v, None) if v is not None else None

        return cls(
            tip=d.get("tip", "Tek Sıra Kanatlı Menfez"),
            kesit_tipi=kesit,
            adet=int(_fit_default(d.get("adet"), 1)),
            debi_m3h=_fit_default(d.get("debi_m3h"), 0.0),
            en_mm=_fit_default(en, None) if en is not None else None,
            boy_mm=_fit_default(boy, None) if boy is not None else None,
            cap_mm=_fit_default(cap, None) if cap is not None else None,
            fleks=fleks,
            firma=d.get("firma"),
            katalog_kod=d.get("katalog_kod"),
            katalog_net_alan=_opt("katalog_net_alan"),
            katalog_zeta=_opt("katalog_zeta"),
            katalog_nr=_opt("katalog_nr"),
        )


# =====================================================================
#  FITTING
# =====================================================================
@dataclass
class Fitting:
    tip: str
    adet: int = 1
    zeta: float = field(default=0.0, init=False)
    deltaP_pa: float = field(default=0.0, init=False)

    _KATEGORI: Dict[str, FittingKategori] = field(default_factory=lambda: {
        "Dirsek 90° (R/D=1)": FittingKategori.TURN,
        "Dirsek 90° (R/D=1.5)": FittingKategori.TURN,
        "Dirsek 90° (R/D=0.5)": FittingKategori.TURN,
        "Dirsek 45° (R/D=1)": FittingKategori.TURN,
        "Dönüş (U-dönüş)": FittingKategori.TURN,
        "T-Bağlantı (geçiş)": FittingKategori.TEE,
        "T-Bağlantı (dal)": FittingKategori.TEE,
        "Redüksiyon (D1/D2=2)": FittingKategori.REDUCTION,
        "Damper (açık)": FittingKategori.DAMPER,
        "Yangın Damperi": FittingKategori.DAMPER,
        "Susturucu": FittingKategori.SILENCER,
        "Difüzör (genişleme)": FittingKategori.DIFFUSER,
    }, init=False, repr=False, compare=False)

    _ZETA: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        "Dirsek 90° (R/D=1)":   {"Yuvarlak": 0.30, "Dikdörtgen": 0.45, "Oval": 0.35},
        "Dirsek 90° (R/D=1.5)": {"Yuvarlak": 0.20, "Dikdörtgen": 0.30, "Oval": 0.25},
        "Dirsek 90° (R/D=0.5)": {"Yuvarlak": 0.60, "Dikdörtgen": 0.80, "Oval": 0.70},
        "Dirsek 45° (R/D=1)":   {"Yuvarlak": 0.15, "Dikdörtgen": 0.20, "Oval": 0.18},
        "T-Bağlantı (geçiş)":   {"Yuvarlak": 0.30, "Dikdörtgen": 0.40, "Oval": 0.35},
        "T-Bağlantı (dal)":     {"Yuvarlak": 0.80, "Dikdörtgen": 1.00, "Oval": 0.90},
        "Redüksiyon (D1/D2=2)": {"Yuvarlak": 0.20, "Dikdörtgen": 0.25, "Oval": 0.22},
        "Difüzör (genişleme)":  {"Yuvarlak": 0.40, "Dikdörtgen": 0.50, "Oval": 0.45},
        "Damper (açık)":        {"Yuvarlak": 0.20, "Dikdörtgen": 0.25, "Oval": 0.22},
        "Yangın Damperi":       {"Yuvarlak": 0.25, "Dikdörtgen": 0.30, "Oval": 0.28},
        "Susturucu":            {"Yuvarlak": 0.50, "Dikdörtgen": 0.60, "Oval": 0.55},
        "Dönüş (U-dönüş)":      {"Yuvarlak": 0.70, "Dikdörtgen": 0.90, "Oval": 0.80},
    }, init=False, repr=False, compare=False)

    @property
    def kategori(self) -> FittingKategori:
        return self._KATEGORI.get(self.tip, FittingKategori.GENERIC)

    @property
    def turn_acisi(self) -> float:
        k = self.kategori
        if k == FittingKategori.TURN:
            t = self.tip.lower()
            if "u-dönüş" in t or "u donus" in t: return 180.0
            if "dirsek 90" in t: return 90.0
            if "dirsek 45" in t: return 45.0
        if k == FittingKategori.TEE:
            return 90.0
        return 0.0

    def zeta_hesapla(self, kanal_sekli: str, aspect_orani: float = 1.0) -> float:
        tablo = self._ZETA.get(self.tip, {"Yuvarlak": 0.30, "Dikdörtgen": 0.45, "Oval": 0.35})
        zeta_base = tablo.get(kanal_sekli, 0.30)
        if kanal_sekli == "Dikdörtgen" and aspect_orani > 1.0:
            if aspect_orani < 1.5:    corr = 1.00
            elif aspect_orani < 2.5:  corr = 1.15
            elif aspect_orani < 4.0:  corr = 1.35
            else:                     corr = 1.50
            zeta_base *= corr
        return zeta_base

    def basinc_kaybi_pa(self, hiz_ms: float, kanal_sekli: str,
                         aspect_orani: float = 1.0, rho: float = 1.2) -> float:
        if hiz_ms <= 0:
            self.zeta = 0.0
            self.deltaP_pa = 0.0
            return 0.0
        zeta = self.zeta_hesapla(kanal_sekli, aspect_orani)
        self.zeta = zeta * self.adet
        self.deltaP_pa = self.zeta * (rho * hiz_ms ** 2 / 2.0)
        return self.deltaP_pa

    def to_dict(self) -> dict:
        return {"tip": self.tip, "adet": self.adet}

    @classmethod
    def from_dict(cls, d: dict) -> "Fitting":
        return cls(tip=d.get("tip", ""), adet=int(_fit_default(d.get("adet"), 1)))


# =====================================================================
#  KANAL SEGMENTİ
# =====================================================================
@dataclass
class KanalSegmenti:
    no: int
    uzunluk_m: float
    debi_m3h: float
    kesit_tipi: KesitTipi

    en_mm: Optional[float] = None
    boy_mm: Optional[float] = None
    cap_mm: Optional[float] = None

    fittings: List[Fitting] = field(default_factory=list)
    menfez: Optional[Menfez] = None

    dal_kaynagi: Optional[int] = None

    baslangic_dugumu: Optional[str] = None
    bitis_dugumu: Optional[str] = None

    # Yalıtım
    yalitim_kalinlik_mm: float = 0.0
    yalitim_tipi: Optional[str] = None

    # 3D Z ekseni (m)
    z_baslangic_m: float = 0.0
    z_bitis_m: float = 0.0

    # Çoklu zon
    zon: Optional[str] = None

    hesap_hiz: float = field(default=0.0, init=False)
    deltaP_surt: float = field(default=0.0, init=False)
    deltaP_fit: float = field(default=0.0, init=False)
    # --- Genisletme v6 (SMACNA + ses) ---
    sac_kalinligi_mm: Optional[float] = None
    ses_seviyesi_db: Optional[float] = None
    malzeme_override: Optional[str] = None

    @property
    def alan_m2(self) -> float:
        if self.kesit_tipi == KesitTipi.YUVARLAK:
            if not self.cap_mm or self.cap_mm <= 0:
                return 0.0
            return math.pi * (self.cap_mm / 1000.0) ** 2 / 4.0
        if self.en_mm and self.boy_mm:
            return (self.en_mm / 1000.0) * (self.boy_mm / 1000.0)
        return 0.0

    @property
    def de_m(self) -> float:
        if self.kesit_tipi == KesitTipi.YUVARLAK:
            return (self.cap_mm or 0) / 1000.0
        en_m = (self.en_mm or 0) / 1000.0
        boy_m = (self.boy_mm or 0) / 1000.0
        return esdeger_cap_dikdortgen(en_m, boy_m)

    @property
    def aspect_orani(self) -> float:
        if not self.en_mm or not self.boy_mm:
            return 1.0
        a, b = max(self.en_mm, self.boy_mm), min(self.en_mm, self.boy_mm)
        return a / b if b > 0 else 1.0

    @property
    def kesit_metni(self) -> str:
        if self.kesit_tipi == KesitTipi.YUVARLAK:
            return f"Ø{self.cap_mm or 0:.0f} mm"
        return f"{self.en_mm or 0:.0f}x{self.boy_mm or 0:.0f} mm"

    def hiz_hesapla(self) -> float:
        if self.alan_m2 <= 0:
            self.hesap_hiz = 0.0
        else:
            self.hesap_hiz = (self.debi_m3h / 3600.0) / self.alan_m2
        return self.hesap_hiz

    def to_dict(self) -> dict:
        return {
            "no": self.no, "uzunluk_m": self.uzunluk_m, "debi_m3h": self.debi_m3h,
            "kesit_tipi": self.kesit_tipi.value,
            "en_mm": self.en_mm, "boy_mm": self.boy_mm, "cap_mm": self.cap_mm,
            "fittings": [f.to_dict() for f in self.fittings],
            "menfez": self.menfez.to_dict() if self.menfez else None,
            "dal_kaynagi": self.dal_kaynagi,
            "baslangic_dugumu": self.baslangic_dugumu,
            "bitis_dugumu": self.bitis_dugumu,
            "yalitim_kalinlik_mm": self.yalitim_kalinlik_mm,
            "yalitim_tipi": self.yalitim_tipi,
            "z_baslangic_m": self.z_baslangic_m,
            "z_bitis_m": self.z_bitis_m,
            "zon": self.zon,
            "sac_kalinligi_mm": self.sac_kalinligi_mm,
            "ses_seviyesi_db": self.ses_seviyesi_db,
            "malzeme_override": self.malzeme_override,
        }

    @classmethod
    def from_dict(cls, d: dict, no: int = 1) -> "KanalSegmenti":
        cap = d.get("cap_mm", d.get("cap"))
        en = d.get("en_mm", d.get("genislik"))
        boy = d.get("boy_mm", d.get("yukseklik"))
        kesit = KesitTipi.YUVARLAK if cap else KesitTipi.DIKDORTGEN
        fittings = [Fitting.from_dict(f) for f in d.get("fittings", []) or []]
        menfez = Menfez.from_dict(d.get("menfez")) if d.get("menfez") else None

        dal_raw = d.get("dal_kaynagi")
        if dal_raw in (None, "", 0, "0"):
            dal = None
        else:
            try:
                dal = int(dal_raw)
            except (ValueError, TypeError):
                dal = None

        return cls(
            no=d.get("no", no),
            uzunluk_m=_fit_default(d.get("uzunluk_m", d.get("uzunluk")), 0.0),
            debi_m3h=_fit_default(d.get("debi_m3h", d.get("debi")), 0.0),
            kesit_tipi=kesit,
            en_mm=_fit_default(en, None) if en is not None else None,
            boy_mm=_fit_default(boy, None) if boy is not None else None,
            cap_mm=_fit_default(cap, None) if cap is not None else None,
            fittings=fittings,
            menfez=menfez,
            dal_kaynagi=dal,
            baslangic_dugumu=d.get("baslangic_dugumu"),
            bitis_dugumu=d.get("bitis_dugumu"),
            yalitim_kalinlik_mm=_fit_default(d.get("yalitim_kalinlik_mm"), 0.0),
            yalitim_tipi=d.get("yalitim_tipi"),
            z_baslangic_m=_fit_default(d.get("z_baslangic_m"), 0.0),
            z_bitis_m=_fit_default(d.get("z_bitis_m"), 0.0),
            zon=d.get("zon"),
            sac_kalinligi_mm=_fit_default(d.get("sac_kalinligi_mm"), None),
            ses_seviyesi_db=_fit_default(d.get("ses_seviyesi_db"), None),
            malzeme_override=d.get("malzeme_override"),
        )


# =====================================================================
#  DÜĞÜM
# =====================================================================
@dataclass
class Dugum:
    id: str
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    gelen_segmentler: List[int] = field(default_factory=list)
    giden_segmentler: List[int] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id, "x": self.x, "y": self.y, "z": self.z,
            "gelen_segmentler": self.gelen_segmentler,
            "giden_segmentler": self.giden_segmentler,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Dugum":
        return cls(
            id=d["id"],
            x=float(d.get("x", 0.0)), y=float(d.get("y", 0.0)), z=float(d.get("z", 0.0)),
            gelen_segmentler=list(d.get("gelen_segmentler", [])),
            giden_segmentler=list(d.get("giden_segmentler", [])),
        )


# =====================================================================
#  CİHAZ
# =====================================================================
@dataclass
class Cihaz:
    tip: str
    adet: int = 1

    _KAYIP: Dict[str, float] = field(default_factory=lambda: {
        "Difüzör (menfez)": 15, "Izgara (menfez)": 10,
        "Filtre G4 (kaba)": 40, "Filtre F7 (orta)": 80, "Filtre F9 (ince)": 150,
        "Soğutma Serpantini": 50, "Isıtma Serpantini": 30,
        "Sessiz Vana": 20, "Ses Susturucu (1m)": 30, "Klima Santrali (iç)": 100,
    }, init=False, repr=False, compare=False)

    @property
    def birim_kayip_pa(self) -> float:
        return self._KAYIP.get(self.tip, 0.0)

    @property
    def toplam_kayip_pa(self) -> float:
        return self.birim_kayip_pa * max(1, self.adet)

    def to_dict(self) -> dict:
        return {"tip": self.tip, "adet": self.adet}

    @classmethod
    def from_dict(cls, d: dict) -> "Cihaz":
        return cls(tip=d.get("tip", ""), adet=int(_fit_default(d.get("adet"), 1)))


# =====================================================================
#  FAN / ZON
# =====================================================================
@dataclass
class Fan:
    no: int = 1
    tip: str = "Santrifüj"
    debi_m3h: float = 0.0
    basinc_pa: float = 0.0
    verim: float = 0.65
    motor_verim: float = 0.90
    zon: Optional[str] = None

    @property
    def mil_gucu_kw(self) -> float:
        if self.debi_m3h <= 0 or self.basinc_pa <= 0 or self.verim <= 0:
            return 0.0
        return (self.debi_m3h * self.basinc_pa) / (3600 * self.verim * 1000)

    @property
    def motor_gucu_kw(self) -> float:
        if self.motor_verim <= 0:
            return self.mil_gucu_kw
        return self.mil_gucu_kw / self.motor_verim

    def to_dict(self) -> dict:
        return {
            "no": self.no, "tip": self.tip,
            "debi_m3h": self.debi_m3h, "basinc_pa": self.basinc_pa,
            "verim": self.verim, "motor_verim": self.motor_verim,
            "zon": self.zon,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Fan":
        return cls(
            no=int(_fit_default(d.get("no"), 1)),
            tip=d.get("tip", "Santrifüj"),
            debi_m3h=_fit_default(d.get("debi_m3h"), 0.0),
            basinc_pa=_fit_default(d.get("basinc_pa"), 0.0),
            verim=_fit_default(d.get("verim"), 0.65),
            motor_verim=_fit_default(d.get("motor_verim"), 0.90),
            zon=d.get("zon"),
        )


# =====================================================================
#  HESAP SONUCU
# =====================================================================
@dataclass
class HesapSonucu:
    toplam_surtunme_pa: float = 0.0
    toplam_fitting_pa: float = 0.0
    toplam_cihaz_pa: float = 0.0
    toplam_menfez_pa: float = 0.0
    toplam_fleks_pa: float = 0.0

    toplam_ham_pa: float = 0.0
    toplam_emniyetli_pa: float = 0.0
    emniyet_yuzde: float = 10.0

    fan_debisi_m3h: float = 0.0
    fan_gucu_kw: float = 0.0
    fan_verim: float = 0.65

    uyarilar: List[str] = field(default_factory=list)

    kritik_hat_segmentler: List[int] = field(default_factory=list)
    esp_pa: float = 0.0
    # --- Genisletme v6 ---
    sac_kalinliklari: Dict[int, float] = field(default_factory=dict)
    toplam_sac_agirligi_kg: float = 0.0
    toplam_yalitim_m2: float = 0.0
    ses_seviyesi_db: Optional[float] = None
    nr_degerlendirme: str = ""
    fan_secimi: Optional["FanSecimi"] = None

    def to_dict(self) -> dict:
        return asdict(self)


# =====================================================================
#  KANAL SİSTEMİ
# =====================================================================
@dataclass
class KanalSistemi:
    proje_adi: str = "Havalandırma Kanalı"
    malzeme: str = "Çinko (Galvanizli)"
    puruzluluk_mm: float = 0.15
    kanal_sekli: str = "Yuvarlak"
    hesap_modu: HesapModu = HesapModu.HIZA_GORE
    tasarim_hizi_ms: float = 6.0
    en_boy_orani: str = "1:2"
    mahal_tipi: str = "ofis"
    emniyet_yuzde: float = 10.0
    basinc_sinifi_pa: int = 500

    segmentler: List[KanalSegmenti] = field(default_factory=list)
    dugumler: Dict[str, Dugum] = field(default_factory=dict)
    cihazlar: List[Cihaz] = field(default_factory=list)
    fanlar: List[Fan] = field(default_factory=list)
    yalitim_aktif: bool = False
    ses_hedef_nr: Optional[int] = None

    # -----------------------------------------------------------------
    def segment_ekle(self, seg: KanalSegmenti) -> None:
        seg.no = len(self.segmentler) + 1
        self.segmentler.append(seg)

    def toplam_uzunluk_m(self) -> float:
        return sum(s.uzunluk_m for s in self.segmentler)

    def max_debi_m3h(self) -> float:
        return max((s.debi_m3h for s in self.segmentler), default=0.0)

    # -----------------------------------------------------------------
    def dugum_grafigi_kur(self) -> None:
        self.dugumler.clear()
        if not self.segmentler:
            return

        bitis_map = {seg.no: f"D{seg.no}" for seg in self.segmentler}
        self.dugumler["R"] = Dugum(id="R")

        for i, seg in enumerate(self.segmentler):
            if seg.dal_kaynagi is not None and seg.dal_kaynagi in bitis_map:
                seg.baslangic_dugumu = bitis_map[seg.dal_kaynagi]
            elif i == 0:
                seg.baslangic_dugumu = "R"
            else:
                seg.baslangic_dugumu = self.segmentler[i - 1].bitis_dugumu

            seg.bitis_dugumu = bitis_map[seg.no]

            for d_id in (seg.baslangic_dugumu, seg.bitis_dugumu):
                if d_id not in self.dugumler:
                    self.dugumler[d_id] = Dugum(id=d_id)

            self.dugumler[seg.baslangic_dugumu].giden_segmentler.append(i)
            self.dugumler[seg.bitis_dugumu].gelen_segmentler.append(i)

    # -----------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "proje_adi": self.proje_adi,
            "malzeme": self.malzeme,
            "puruzluluk_mm": self.puruzluluk_mm,
            "kanal_sekli": self.kanal_sekli,
            "hesap_modu": self.hesap_modu.value,
            "tasarim_hizi_ms": self.tasarim_hizi_ms,
            "en_boy_orani": self.en_boy_orani,
            "mahal_tipi": self.mahal_tipi,
            "emniyet_yuzde": self.emniyet_yuzde,
            "basinc_sinifi_pa": self.basinc_sinifi_pa,
            "segmentler": [s.to_dict() for s in self.segmentler],
            "dugumler": {k: d.to_dict() for k, d in self.dugumler.items()},
            "cihazlar": [c.to_dict() for c in self.cihazlar],
            "fanlar": [f.to_dict() for f in self.fanlar],
            "yalitim_aktif": self.yalitim_aktif,
            "ses_hedef_nr": self.ses_hedef_nr,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "KanalSistemi":
        bolumler = d.get("segmentler", d.get("bolumler", []))
        segmentler = [KanalSegmenti.from_dict(b, no=i + 1)
                      for i, b in enumerate(bolumler)]

        sekil = d.get("kanal_sekli", d.get("sekil", "Yuvarlak"))
        mod_raw = d.get("hesap_modu", d.get("mod", "hiz"))
        if isinstance(mod_raw, str):
            mod = HesapModu.HIZA_GORE if mod_raw == "hiz" else HesapModu.KESITE_GORE
        else:
            mod = mod_raw if isinstance(mod_raw, HesapModu) else HesapModu.HIZA_GORE

        cihazlar = [Cihaz.from_dict(c) for c in d.get("cihazlar", [])]
        dugumler = {k: Dugum.from_dict(v)
                    for k, v in (d.get("dugumler", {}) or {}).items()}
        fanlar = [Fan.from_dict(f) for f in d.get("fanlar", [])]

        return cls(
            proje_adi=d.get("proje_adi", "Havalandırma Kanalı"),
            malzeme=d.get("malzeme", "Çinko (Galvanizli)"),
            puruzluluk_mm=_fit_default(d.get("puruzluluk", d.get("puruzluluk_mm")), 0.15),
            kanal_sekli=sekil,
            hesap_modu=mod,
            tasarim_hizi_ms=_fit_default(d.get("tasarim_hiz", d.get("tasarim_hizi_ms")), 6.0),
            en_boy_orani=d.get("en_boy_orani", d.get("ebat_orani", "1:2")),
            mahal_tipi=d.get("mahal_tipi", "ofis"),
            basinc_sinifi_pa=int(_fit_default(d.get("basinc_sinifi_pa"), 500)),
            emniyet_yuzde=_fit_default(d.get("emniyet", d.get("emniyet_yuzde")), 10.0),
            segmentler=segmentler,
            dugumler=dugumler,
            cihazlar=cihazlar,
            fanlar=fanlar,
            yalitim_aktif=bool(d.get("yalitim_aktif", False)),
            ses_hedef_nr=d.get("ses_hedef_nr"),
        )


# =====================================================================
#  FAN SECIMI (v6)
# =====================================================================
@dataclass
class FanSecimi:
    """Fan secim sonucu - motor onerisi, marka, model, ses."""
    tip: str = ""
    marka: str = ""
    model: str = ""
    debi_m3h: float = 0.0
    basinc_pa: float = 0.0
    verim: float = 0.65
    devir_dd: int = 0
    mil_gucu_kw: float = 0.0
    motor_gucu_kw: float = 0.0
    ses_db: float = 0.0
    gerilim: str = ""
    akim_a: float = 0.0
    aciklama: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "FanSecimi":
        if not d:
            return cls()
        return cls(
            tip=d.get("tip", ""),
            marka=d.get("marka", ""),
            model=d.get("model", ""),
            debi_m3h=_fit_default(d.get("debi_m3h"), 0.0),
            basinc_pa=_fit_default(d.get("basinc_pa"), 0.0),
            verim=_fit_default(d.get("verim"), 0.65),
            devir_dd=int(_fit_default(d.get("devir_dd"), 0)),
            mil_gucu_kw=_fit_default(d.get("mil_gucu_kw"), 0.0),
            motor_gucu_kw=_fit_default(d.get("motor_gucu_kw"), 0.0),
            ses_db=_fit_default(d.get("ses_db"), 0.0),
            gerilim=d.get("gerilim", ""),
            akim_a=_fit_default(d.get("akim_a"), 0.0),
            aciklama=d.get("aciklama", ""),
        )
