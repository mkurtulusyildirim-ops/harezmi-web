# core/services/duct_friction_calculator.py
"""
Kanal sürtünme kaybı hesabı — tam Darcy-Weisbach + Swamee-Jain.

Formüller:
  Re  = v·D/ν
  f   = 64/Re                                       (laminer, Re < 2300)
  f   = lineer interpolasyon                        (geçiş, 2300 ≤ Re < 4000)
  f   = 0.25 / [log10(ε/(3.7·D) + 5.74/Re^0.9)]²    (türbülans, Re ≥ 4000)
  ΔP  = f · (L/D) · (ρ·v²/2)                        (Pa)

Referans:
  - ASHRAE Handbook Fundamentals (2017) — Ch.21 Duct Design
  - Swamee & Jain (1976) — explicit turbulent friction factor
  - Idelchik — malzeme pürüzlülük tablosu

Pürüzlülük değerleri (m):
  Galvaniz sac    : 0.00009  (ASHRAE)
  Alüminyum       : 0.000045
  Paslanmaz çelik : 0.000045
  PVC / plastik   : 0.000010
  Esnek (fleks)   : 0.0015
"""

from __future__ import annotations
import math
from typing import Dict, Optional


class DuctFrictionCalculator:
    """Darcy-Weisbach tabanlı kanal sürtünme kaybı."""

    # Standart hava özellikleri (20°C, 1 atm)
    RHO = 1.2          # kg/m³
    NU = 1.5e-5        # m²/s (kinematik viskozite)

    # Malzeme pürüzlülüğü (m) — ASHRAE Fundamentals Ch.21
    PURUZLULUK = {
        "galvaniz":   0.00009,   # çinko kaplı çelik
        "aluminyum":  0.000045,
        "paslanmaz":  0.000045,
        "plastik":    0.000010,
        "fleks":      0.0015,    # esnek kanal
    }

    def __init__(self,
                 epsilon_m: float = 0.00009,
                 rho: float = 1.2,
                 nu: float = 1.5e-5):
        self.epsilon = epsilon_m
        self.rho = rho
        self.nu = nu

    # ----------------------------------------------------------------
    def reynolds(self, v: float, D: float) -> float:
        """Reynolds sayısı (boyutsuz)."""
        if D <= 0 or self.nu <= 0:
            return 0.0
        return v * D / self.nu

    # ----------------------------------------------------------------
    def surtunme_katsayisi(self, v: float, D: float) -> float:
        """Darcy sürtünme katsayısı f (boyutsuz)."""
        if v <= 0 or D <= 0:
            return 0.0

        Re = self.reynolds(v, D)

        # --- Laminer ---
        if Re < 2300:
            return 64.0 / Re if Re > 0 else 0.0

        # --- Geçiş (2300–4000) — lineer interpolasyon ---
        if Re < 4000:
            f_lam = 64.0 / 2300
            arg = self.epsilon / (3.7 * D) + 5.74 / (4000 ** 0.9)
            f_tur = 0.25 / (math.log10(arg)) ** 2 if arg > 0 else 0.02
            t = (Re - 2300) / (4000 - 2300)
            return f_lam + t * (f_tur - f_lam)

        # --- Türbülanslı akış (Swamee-Jain) ---
        arg = self.epsilon / (3.7 * D) + 5.74 / (Re ** 0.9)
        if arg <= 0:
            return 0.02
        return 0.25 / (math.log10(arg)) ** 2

    # ----------------------------------------------------------------
    def darcy_weisbach(self, v: float, D: float, L: float,
                        epsilon_m: Optional[float] = None) -> Dict:
        """
        Tek segment sürtünme kaybı.

        Parametreler
        ------------
        v : hava hızı (m/s)
        D : eşdeğer çap (m)
        L : uzunluk (m)
        epsilon_m : pürüzlülük override (m) — opsiyonel

        Dönüş
        -----
        {
            "basinc_kaybi_pa"    : ΔP (Pa),
            "surtunme_katsayisi" : f (boyutsuz),
            "reynolds"           : Re (boyutsuz),
            "hiz"                : v (m/s),
            "cap"                : D (m),
            "uzunluk"            : L (m),
            "birim_kayip_pa_m"   : ΔP/L (Pa/m),
        }
        """
        eps = epsilon_m if epsilon_m is not None else self.epsilon

        if v <= 0 or D <= 0 or L <= 0:
            return {
                "basinc_kaybi_pa": 0.0,
                "surtunme_katsayisi": 0.0,
                "reynolds": 0.0,
                "hiz": v, "cap": D, "uzunluk": L,
                "birim_kayip_pa_m": 0.0,
            }

        # Geçici epsilon override
        saved = self.epsilon
        self.epsilon = eps
        try:
            f = self.surtunme_katsayisi(v, D)
            Re = self.reynolds(v, D)
        finally:
            self.epsilon = saved

        # Darcy-Weisbach: ΔP = f·(L/D)·(ρv²/2)
        dp = f * (L / D) * (self.rho * v ** 2 / 2.0)

        return {
            "basinc_kaybi_pa": dp,
            "surtunme_katsayisi": f,
            "reynolds": Re,
            "hiz": v,
            "cap": D,
            "uzunluk": L,
            "birim_kayip_pa_m": dp / L if L > 0 else 0.0,
        }

    # ----------------------------------------------------------------
    def malzeme_epsilon(self, malzeme_adi: str) -> float:
        """
        Malzeme adından pürüzlülük (m).

        Eşleşme: anahtar kelime içerme ("Çinko (Galvanizli)" → "galvaniz")
        """
        ad = (malzeme_adi or "").lower()
        # Türkçe → ASCII normalizasyonu (ı/İ/ş/ç → i/i/s/c)
        cevrim = str.maketrans("ıİşŞçÇğĞüÜöÖ", "iissccgguuoo")
        ad = ad.translate(cevrim)

        for anahtar, val in self.PURUZLULUK.items():
            if anahtar in ad:
                return val
        return 0.00009   # varsayılan galvaniz


# =====================================================================
#  KISAYOL
# =====================================================================
def surtunme_hesapla(v: float, D: float, L: float,
                      epsilon_m: float = 0.00009) -> Dict:
    """Tek satır sürtünme kaybı hesabı."""
    calc = DuctFrictionCalculator(epsilon_m=epsilon_m)
    return calc.darcy_weisbach(v, D, L)