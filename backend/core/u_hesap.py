# core/u_hesap.py
# -*- coding: utf-8 -*-
"""
Harezmi Jarvis - TS 825 & TS EN ISO 6946 & TS EN ISO 13789
Isıl Geçirgenlik (U) Hesaplama Motoru

Desteklenen standartlar:
    - TS 825:2024 (Binalarda Isı Yalıtım Kuralları)
    - TS EN ISO 6946 (Yapı bileşenleri ısıl direnç ve geçirgenlik)
    - TS EN ISO 13789 (Isı köprüsü katsayıları ψ ve χ)

Geriye dönük uyumluluk:
    - Eski `TS825UCalculator(malzeme_kutuphanesi)` API'si korunmuştur.
    - Eski testler (test_sekme1_u_hesabi.py) AYNEN geçer.
    - Yeni API: set_thermal_bridges(), hafif_harç, kuvars_kumu
"""

import logging
from typing import Dict, List, Tuple, Any, Optional

logger = logging.getLogger(__name__)


class TS825UCalculator:
    """
    TS 825 ve ISO 6946/13789 standartlarına uygun, katman bazlı ısıl
    direnç (R) ve geçirgenlik (U) hesaplamalarını yapan motor.

    Temel kullanım (eski API):
        calc = TS825UCalculator({"TUGLA_19": {"lambda": 0.45}})
        R = calc.katman_direnci("TUGLA_19", 19.0)         # 0.4222
        sonuc = calc.u_degeri_hesapla([("TUGLA_19", 19.0)])

    TS 825:2024 ek özellikleri:
        - Isı köprüsü: ψ (doğrusal) ve χ (noktasal) katsayıları
        - Hafif harç (λ - 0.06) ve kuvars kumu (λ × 1.20) düzeltmeleri
    """

    def __init__(self, malzeme_kutuphanesi: Dict[str, Dict[str, Any]]):
        if not isinstance(malzeme_kutuphanesi, dict):
            raise TypeError("Malzeme kütüphanesi sözlük (dict) formatında olmalıdır.")
        self.malzemeler = malzeme_kutuphanesi

        # Isı köprüsü parametreleri (TS EN ISO 13789)
        self.psi = 0.0
        self.chi = 0.0
        self.bridge_length = 0.0
        self.bridge_count = 0

    # ------------------------------------------------------------------
    # Isı köprüsü ayarları
    # ------------------------------------------------------------------
    def set_thermal_bridges(self, psi: float = 0.0, chi: float = 0.0,
                            length: float = 0.0, count: int = 0):
        """
        ψ/χ katsayılarını ve köprü uzunluk/adetlerini ayarlar.

        Örnek:
            calc.set_thermal_bridges(psi=0.5, chi=0.1, length=4.0, count=2)
            # U_bridge = 0.5*4 + 0.1*2 = 2.2 W/m²K
        """
        self.psi = psi
        self.chi = chi
        self.bridge_length = length
        self.bridge_count = count

    # ------------------------------------------------------------------
    # Temel hesaplamalar
    # ------------------------------------------------------------------
    def katman_direnci(self, malzeme_no: str, kalinlik_cm: float,
                       hafif_harç: bool = False,
                       kuvars_kumu: bool = False) -> float:
        """
        Verilen malzemenin kalınlığına ve ısı iletkenlik hesap katsayısına
        (λ) göre ısıl direncini (R) hesaplar.

        Parametreler
        ------------
        malzeme_no : str
            Malzeme kütüphanesindeki anahtar (örn: "TUGLA_19")
        kalinlik_cm : float
            Katman kalınlığı [cm]
        hafif_harç : bool
            TS 825:2024 dipnot 5 → λ_eff = max(0.001, λ - 0.06)
        kuvars_kumu : bool
            TS 825:2024 dipnot 6 → λ_eff = λ × 1.20

        Dönüş
        -----
        float : Isıl direnç [m²K/W]

        Hatalar
        ------
        ValueError : kalınlık negatifse veya malzeme bulunamazsa
        """
        if kalinlik_cm < 0:
            raise ValueError(f"Kalınlık negatif olamaz: {kalinlik_cm} cm")

        malzeme = self.malzemeler.get(malzeme_no)
        if not malzeme:
            logger.error(f"Malzeme kütüphanesinde bulunamadı: {malzeme_no}")
            raise ValueError(f"Malzeme bulunamadı: {malzeme_no}")

        lambda_degeri = malzeme.get('lambda', 0.0)
        if lambda_degeri is None or lambda_degeri <= 0:
            raise ValueError(
                f"Geçersiz ısı iletkenlik katsayısı (λ): {lambda_degeri} for {malzeme_no}"
            )

        # TS 825:2024 düzeltmeleri
        if hafif_harç:
            lambda_degeri = max(0.001, lambda_degeri - 0.06)
        if kuvars_kumu:
            lambda_degeri *= 1.20

        # R = d / λ (kalınlık metre cinsine çevrilir)
        kalinlik_m = kalinlik_cm / 100.0
        return kalinlik_m / lambda_degeri

    def toplam_direnc(self, katmanlar: List[Tuple[str, float]],
                      rsi: float = 0.13, rse: float = 0.04) -> float:
        """
        İç ve dış yüzey ısı transfer dirençleri (Rsi, Rse) dahil olmak üzere
        toplam ısıl direnci (R_toplam) hesaplar.

        katmanlar: [(malzeme_no, kalinlik_cm), ...]
        """
        if rsi < 0 or rse < 0:
            raise ValueError("Yüzey dirençleri (Rsi, Rse) negatif olamaz.")

        R = rsi + rse
        for item in katmanlar:
            if not isinstance(item, (list, tuple)) or len(item) != 2:
                raise ValueError(
                    "Katmanlar listesi (malzeme_no, kalinlik_cm) ikililerinden oluşmalıdır."
                )
            malzeme_no, kalinlik_cm = item
            R += self.katman_direnci(str(malzeme_no), float(kalinlik_cm))

        return R

    def u_degeri_hesapla(self, katmanlar: List[Tuple[str, float]],
                         rsi: float = 0.13,
                         rse: float = 0.04) -> Dict[str, Any]:
        """
        Toplam direnç üzerinden ısıl geçirgenlik katsayısını (U W/m²K)
        hesaplar ve detaylı sonuç sözlüğü döndürür.

        Isı köprüsü etkisi (set_thermal_bridges ile ayarlanmışsa) U'ya eklenir.

        Dönüş anahtarları
        -----------------
        - 'U'              : Toplam U [W/m²K]
        - 'U_base'         : Isı köprüsü olmadan U [W/m²K]
        - 'U_bridge'       : Isı köprüsü katkısı [W/m²K]
        - 'R'              : Toplam ısıl direnç [m²K/W]
        - 'rsi', 'rse'     : Yüzey dirençleri
        - 'katman_sayisi'  : Katman sayısı
        - 'katmanlar'      : Girdi katmanları (orijinal)
        - 'durum'          : 'BAŞARILI'
        """
        try:
            R_toplam = self.toplam_direnc(katmanlar, rsi, rse)
            if R_toplam <= 0:
                raise ValueError("Toplam ısıl direnç sıfır veya negatif olamaz.")

            U_base = 1.0 / R_toplam

            # Isı köprüsü katkısı (TS EN ISO 13789): A = 1 m² varsayımı
            U_bridge = (self.psi * self.bridge_length) + (self.chi * self.bridge_count)
            U_toplam = U_base + U_bridge

            return {
                'U': round(U_toplam, 4),
                'U_base': round(U_base, 4),
                'U_bridge': round(U_bridge, 4),
                'R': round(R_toplam, 4),
                'rsi': rsi,
                'rse': rse,
                'katman_sayisi': len(katmanlar),
                'katmanlar': katmanlar,
                'durum': 'BAŞARILI',
            }

        except Exception as e:
            logger.error(f"U değeri hesaplanırken hata oluştu: {e}", exc_info=True)
            raise


# ----------------------------------------------------------------------
# Geriye dönük uyumluluk takma adı
# ----------------------------------------------------------------------
UValueCalculator = TS825UCalculator

__all__ = ["TS825UCalculator", "UValueCalculator"]