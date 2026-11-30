# core/hesap_motoru.py
# -*- coding: utf-8 -*-
"""
TS 825:2024 / TS EN ISO 13789 uyumlu ısıl hesaplama motoru.

Bu modül UI'dan BAĞIMSIZDIR:
    - PySide6 import ETMEZ
    - matplotlib import ETMEZ
    - reportlab import ETMEZ
    - data.references.u_referans import ETMEZ (u_ref modülü dışarıdan enjekte edilir)

UI katmanı (ui/sekme1_u_hesabi.py) bu sınıfları buradan import eder.
Test katmanı (tests/core/test_u_hesabi.py) da buradan import eder.

Kullanım:
    from core.hesap_motoru import UValueCalculator, CondensationAnalyzer

    calc = UValueCalculator(u_ref_module)
    calc.set_surface_resistances(ri=0.13, rd=0.04)
    u_val, R_top, katmanlar_guncel, u_bridge = calc.calculate_u([
        {"d_cm": 19.0, "lamda": 0.45, "kod": "TUGLA_19", "ad": "Tuğla"},
    ])
"""

import math
from typing import List, Dict, Tuple, Optional


# ----------------------------------------------------------------------
# U DEĞERİ HESAPLAYICI (TS 825:2024 + ISO 13789)
# ----------------------------------------------------------------------
class UValueCalculator:
    """
    U değeri hesaplayıcı.

    TS 825:2024 güncellemeleri:
        - Isı köprüsü: ψ (doğrusal) ve χ (noktasal) katsayıları
        - Hafif harç (λ - 0.06) ve kuvars kumu (λ × 1.20) düzeltmeleri
    """

    def __init__(self, u_ref_module=None):
        self.u_ref = u_ref_module
        self.ri = 0.130
        self.rd = 0.040
        # Isı köprüsü parametreleri (TS EN ISO 13789)
        self.psi = 0.0      # doğrusal ısı köprüsü katsayısı [W/mK]
        self.chi = 0.0      # noktasal ısı köprüsü katsayısı [W/K]
        self.bridge_length = 0.0   # toplam doğrusal köprü uzunluğu [m]
        self.bridge_count = 0      # noktasal köprü sayısı

    def set_surface_resistances(self, ri: float, rd: float):
        self.ri = ri
        self.rd = rd

    def set_thermal_bridges(self, psi: float, chi: float, length: float, count: int):
        self.psi = psi
        self.chi = chi
        self.bridge_length = length
        self.bridge_count = count

    def calculate_u(self, layers: List[Dict]) -> Tuple[float, float, List[Dict], float]:
        """
        TS 825:2024 ve TS EN ISO 13789 uyumlu U değeri hesaplar.

        Parametreler
        ------------
        layers : List[Dict]
            Her katman şu anahtarları içermelidir:
                - 'd_cm'         : kalınlık [cm]
                - 'lamda'        : ısı iletkenlik [W/mK]
                - 'kod'          : malzeme kodu (opsiyonel)
                - 'ad'           : malzeme adı (opsiyonel)
                - 'hafif_harç'   : bool, TS 825:2024 dipnot 5 (opsiyonel)
                - 'kuvars_kumu'  : bool, TS 825:2024 dipnot 6 (opsiyonel)

        Dönüş
        -----
        (U_total, R_top, updated_layers, U_bridge_katkisi)
            U_total         : Toplam U değeri [W/m²K]
            R_top           : Toplam ısıl direnç [m²K/W]
            updated_layers  : Katman kopyaları ('r_kat' anahtarı eklenir)
            U_bridge_katkisi: Isı köprüsü katkısı [W/m²K]

        Hatalar
        ------
        ValueError : R_top <= 0 ise
        """
        R_top = self.ri + self.rd
        updated_layers = []

        for layer in layers:
            d_cm = layer.get('d_cm', 0.0)
            lamda = layer.get('lamda', 0.0)

            # Düzeltme faktörleri (TS 825:2024 dipnot 5 ve 6)
            if layer.get('hafif_harç', False):
                lamda = max(0.001, lamda - 0.06)   # hafif harç ile λ azaltılır
            if layer.get('kuvars_kumu', False):
                lamda *= 1.20                     # kuvars kumu ile λ %20 artar

            r_kat = 0.0
            if lamda > 0 and d_cm > 0:
                r_kat = (d_cm / 100.0) / lamda
                R_top += r_kat

            layer_copy = layer.copy()
            layer_copy['r_kat'] = r_kat
            layer_copy.setdefault('sd_kat', 0.0)
            updated_layers.append(layer_copy)

        if R_top <= 0:
            raise ValueError("Toplam ısıl direnç sıfır veya negatif olamaz.")

        # Isı köprüsü etkisi (TS EN ISO 13789)
        # Toplam ısı köprüsü iletkenliği: U_bridge = (ψ*L + χ*N) / A (A=1 m² varsayımı)
        bridge_heat = (self.psi * self.bridge_length) + (self.chi * self.bridge_count)
        u_base = 1.0 / R_top
        u_bridge = bridge_heat   # A=1 m² kabul edildiğinde
        u_total = u_base + u_bridge

        return u_total, R_top, updated_layers, u_bridge


# ----------------------------------------------------------------------
# YOĞUŞMA ANALİZİ (Glaser)
# ----------------------------------------------------------------------
class CondensationAnalyzer:
    """Glaser metoduna göre yoğuşma riski analizi."""

    @staticmethod
    def calculate_sd(layers: List[Dict], u_ref_module,
                     is_interior: bool = True) -> List[Dict]:
        """
        Malzeme μ değerlerini kullanarak Sd hesaplar.

        is_interior: True ise iç yüzey (küçük μ), False ise dış yüzey (büyük μ)
        seçilir. TS 825:2024 dipnot 4'e göre: içte küçük μ, dışta büyük μ alınır.
        """
        for layer in layers:
            kod = layer.get('kod', '')
            d_cm = layer.get('d_cm', 0.0)
            malzeme = u_ref_module.malzeme_bilgisi_ara(kod) if u_ref_module else None
            mu = 15  # varsayılan

            if malzeme and len(malzeme) >= 3:
                mu_val = malzeme[2]  # μ değeri (int, float veya string aralık olabilir)
                if isinstance(mu_val, str) and '/' in mu_val:
                    # örn: "5 / 10"
                    parts = mu_val.split('/')
                    try:
                        mu_min = float(parts[0].strip())
                        mu_max = float(parts[1].strip())
                    except Exception:
                        mu_min = mu_max = 15
                elif isinstance(mu_val, (int, float)):
                    mu_min = mu_max = float(mu_val)
                else:
                    mu_min = mu_max = 15

                # Dipnot 4: iç yüzeyde küçük μ, dış yüzeyde büyük μ
                mu = mu_min if is_interior else mu_max

            sd = mu * (d_cm / 100.0)
            layer['sd_kat'] = sd

        return layers

    @staticmethod
    def analyze(layers: List[Dict], Ti: float, RHi: float, Te: float, RHe: float,
                ri: float, rd: float, u_ref_module) -> Tuple[bool, Dict]:
        """
        Yoğuşma riski analizi (Glaser metodu).

        Dönüş: (risk_var_mi, sonuc_dict)
            sonuc_dict boş olabilir (yetersiz veri durumunda).
        """
        if not layers:
            return False, {}

        def psat(T):
            return 610.78 * math.exp((T / (T + 238.3) * 17.2694))

        # İç yüzey için Sd hesapla (küçük μ)
        layers_in = CondensationAnalyzer.calculate_sd(
            layers, u_ref_module, is_interior=True
        )

        # Toplam R ve Sd hesapla
        R_top = ri + rd
        Sd_top = 0.0
        for layer in layers_in:
            R_top += layer.get('r_kat', 0.0)
            Sd_top += layer.get('sd_kat', 0.0)

        if R_top <= 0 or Sd_top <= 0:
            return False, {}

        Psat_Ti = psat(Ti)
        Psat_Te = psat(Te)
        Pi = Psat_Ti * RHi
        Pe = Psat_Te * RHe

        current_R = ri
        current_Sd = 0.0
        x_R = [0.0]
        y_T = [Ti]
        y_P = [Pi]
        y_Psat = [Psat_Ti]
        risk = False

        for layer in layers_in:
            current_R += layer.get('r_kat', 0.0)
            current_Sd += layer.get('sd_kat', 0.0)

            Tx = Ti - ((Ti - Te) * (current_R / R_top) if R_top > 0 else 0)
            Psat_Tx = psat(Tx)
            Px = Pi - ((Pi - Pe) * (current_Sd / Sd_top) if Sd_top > 0 else 0)

            x_R.append(current_R)
            y_T.append(Tx)
            y_P.append(Px)
            y_Psat.append(Psat_Tx)

            if Px > Psat_Tx:
                risk = True

        return risk, {
            'x_R': x_R,
            'y_T': y_T,
            'y_P': y_P,
            'y_Psat': y_Psat,
            'R_top': R_top,
            'Sd_top': Sd_top,
        }


# ----------------------------------------------------------------------
# GERİYE DÖNÜK UYUMLULUK: TS825UCalculator takma adı
# ----------------------------------------------------------------------
# Eski testler 'TS825UCalculator' adını arıyordu. Aynı sınıfa işaret eder.
TS825UCalculator = UValueCalculator


__all__ = [
    "UValueCalculator",
    "CondensationAnalyzer",
    "TS825UCalculator",
]