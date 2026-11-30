# core/engines/vrv_yag_motoru.py
"""
VRV/VRF yağ dönüşü (oil return) hesabı.

Dikey gaz hatlarında kompresör yağı yukarı taşınamaz → trap (kapan) gerekir.
Her ~10 m dikey yükselişte bir trap.

Ayrıca:
  * Yatay hatlarda akış yönüne ters %0.5 eğim
  * Branş hatlarında min gaz hızı kontrolü (5 m/s yağ taşıma)

Kaynak: Daikin VRV Kurulum Kılavuzu, ASHRAE Handbook Refrigeration.
"""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import List, Dict

from core.models.vrv import VrvSistemi, BoruHatti
from data.references.vrv_limitleri import OIL_TRAP_ARALIK_M

logger = logging.getLogger(__name__)


# Yağ taşıma için min gaz hızı (m/s)
MIN_GAZ_HIZ_MS = 5.0

# Yatay hat eğim oranı (%) — akışa ters
YATAY_EGIM_YUZDE = 0.5


@dataclass
class TrapNoktasi:
    """Bir oil trap noktası."""
    hat_adi: str
    mesafe_m: float          # dış üniteden başlayan mesafe
    yukseklik_m: float       # o noktadaki yükseklik
    tip: str = "U-trap"      # "U-trap" / "inverted-trap"


@dataclass
class YagSonucu:
    toplam_trap: int = 0
    dikey_hat_m: float = 0.0
    yatay_hat_m: float = 0.0
    trap_noktalari: List[TrapNoktasi] = field(default_factory=list)
    min_gaz_hizi_ok: bool = True
    gaz_hizi_ms: float = 0.0
    uyarilar: List[str] = field(default_factory=list)
    oneriler: List[str] = field(default_factory=list)


class VrvYagMotoru:
    """Yağ dönüşü hesap motoru."""

    def hesapla(self, sistem: VrvSistemi,
                 dikey_hat_m: float = 0.0,
                 yatay_hat_m: float = 30.0,
                 trap_arasi_override: float = None) -> YagSonucu:
        """
        Parametreler
        ------------
        dikey_hat_m : gaz hattı dikey yükseliş (m)
        yatay_hat_m : yatay hat uzunluğu (m)
        trap_arasi_override : varsayılan trap aralığını ez
        """
        sonuc = YagSonucu(
            dikey_hat_m=dikey_hat_m,
            yatay_hat_m=yatay_hat_m,
        )

        if dikey_hat_m <= 0:
            sonuc.uyarilar.append("ℹ️ Dikey hat yok — oil trap gerekmez")
            return sonuc

        firma = sistem.firma
        aralik = trap_arasi_override or OIL_TRAP_ARALIK_M.get(firma, 10.0)

        # --- Trap noktaları ---
        # İlk trap dış üniteden ~2 m sonra (dip trap)
        # Sonra her aralık kadar
        trap_mesafeleri = []
        dıs_hat = 2.0  # dip trap mesafesi
        if dikey_hat_m > dıs_hat:
            trap_mesafeleri.append(dıs_hat)

        mevcut_yukseklik = dıs_hat
        while mevcut_yukseklik + aralik < dikey_hat_m:
            mevcut_yukseklik += aralik
            trap_mesafeleri.append(mevcut_yukseklik)

        # Son trap (tepe trap) — inverted
        if dikey_hat_m > 0:
            trap_mesafeleri.append(dikey_hat_m)

        # --- Sonuç ---
        for i, yukseklik in enumerate(trap_mesafeleri):
            tip = "inverted-trap" if i == len(trap_mesafeleri) - 1 else "U-trap"
            sonuc.trap_noktalari.append(TrapNoktasi(
                hat_adi="Ana Gaz",
                mesafe_m=yukseklik,
                yukseklik_m=yukseklik,
                tip=tip,
            ))

        sonuc.toplam_trap = len(trap_mesafeleri)

        # --- Min gaz hızı kontrolü ---
        if sistem.secili_dis_unite and sistem.ana_gaz_boru:
            gaz_hizi = self._gaz_hizi_hesapla(
                sistem.secili_dis_unite.kapasite_sog_kw,
                sistem.ana_gaz_boru.cap_mm,
            )
            sonuc.gaz_hizi_ms = gaz_hizi
            sonuc.min_gaz_hizi_ok = gaz_hizi >= MIN_GAZ_HIZ_MS

            if not sonuc.min_gaz_hizi_ok:
                sonuc.uyarilar.append(
                    f"❌ Gaz hızı {gaz_hizi:.2f} m/s < min {MIN_GAZ_HIZ_MS} m/s — "
                    f"yağ kompresöre dönemez!"
                )
                sonuc.oneriler.append(
                    f"• Boru çapını KÜÇÜLTÜN (hızı artırmak için) "
                    f"veya debiyi artırın"
                )
                sonuc.oneriler.append(
                    "• Minimum yük altında çalışma için yağ geri dönüş "
                    "modu (oil recovery cycle) devreye alın"
                )
            else:
                sonuc.uyarilar.append(
                    f"✅ Gaz hızı {gaz_hizi:.2f} m/s ≥ {MIN_GAZ_HIZ_MS} m/s "
                    f"(yağ taşıma OK)"
                )

        # --- Yatay hat eğim önerisi ---
        if yatay_hat_m > 5:
            sonuc.oneriler.append(
                f"• Yatay hat: akışa ters %{YATAY_EGIM_YUZDE} eğim "
                f"(yağ birikmesini önler)"
            )

        # --- Dikey limit kontrolü ---
        if dikey_hat_m > 50:
            sonuc.uyarilar.append(
                f"⚠️ Dikey yükseklik {dikey_hat_m:.1f} m > 50 m — "
                f"üretici limitini kontrol edin"
            )
            sonuc.oneriler.append(
                "• Ara mekanik kat düşünün (sistemi 2 parçaya bölün)"
            )

        return sonuc

    # =================================================================
    @staticmethod
    def _gaz_hizi_hesapla(kapasite_kw: float, gaz_cap_mm: float) -> float:
        """
        Gaz hattı hızı (yaklaşık).
        Formül: v = m_dot / (ρ × A)
        R410A yoğunluğu: ~40 kg/m³ (emme hattı, 5°C)
        """
        if gaz_cap_mm <= 0 or kapasite_kw <= 0:
            return 0.0

        # Yaklaşık debi (kg/s)
        # Q [kW] / Δh [kJ/kg], R410A buharlaşma için Δh ≈ 170 kJ/kg
        # 31.5 kW → 0.185 kg/s
        m_dot = kapasite_kw / 170.0  # kg/s

        # Kesit alanı (m²)
        cap_m = gaz_cap_mm / 1000.0
        A = 3.14159 * cap_m ** 2 / 4

        # R410A emme hattı yoğunluğu ~40 kg/m³
        rho = 40.0

        v = m_dot / (rho * A) if A > 0 else 0.0
        return v


# =====================================================================
#  KISAYOL
# =====================================================================
def hesapla(sistem: VrvSistemi, **kwargs) -> YagSonucu:
    return VrvYagMotoru().hesapla(sistem, **kwargs)