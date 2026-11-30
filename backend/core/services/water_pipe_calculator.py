# services/water_pipe_calculator.py
import math

class WaterPipeCalculator:
    def __init__(self):
        # Hazen-Williams C katsayıları (yaygın)
        self.c_values = {
            "Yeni Çelik": 130,
            "Eski Çelik": 100,
            "Galvanizli": 120,
            "PEX": 150,
            "PVC": 140,
            "Bakır": 140
        }

    def hazen_williams(self, debi_lpm, cap_mm, uzunluk_m, c=130):
        """
        Hazen-Williams formülü ile basınç kaybı hesaplar (bar).
        Debiler: L/dk, Çap: mm, Uzunluk: m
        """
        # Debi (L/dk) -> m³/s
        Q = debi_lpm / 60000.0
        D = cap_mm / 1000.0  # m
        
        # Hazen-Williams (metrik birimlerle)
        # h_f = 10.67 * Q^1.852 / (C^1.852 * D^4.87) * L (metre su sütunu)
        h_f = 10.67 * (Q ** 1.852) / ((c ** 1.852) * (D ** 4.87)) * uzunluk_m
        
        # mSS -> bar (1 bar ≈ 10.2 mSS)
        delta_p_bar = h_f / 10.2
        return delta_p_bar

    def darcy_weisbach_water(self, debi_lpm, cap_mm, uzunluk_m, puruzluluk_m=0.00015, kinematik_viskozite=1e-6):
        """Darcy-Weisbach ile su boruları için sürtünme kaybı (bar)."""
        Q = debi_lpm / 60000.0  # m³/s
        D = cap_mm / 1000.0     # m
        A = math.pi * (D/2)**2
        v = Q / A if A > 0 else 0
        
        Re = (v * D) / kinematik_viskozite
        # Colebrook (iteratif)
        f = 0.02
        for _ in range(10):
            try:
                f = (-2 * math.log10((puruzluluk_m / D / 3.7) + (2.51 / (Re * math.sqrt(f))))) ** -2
            except:
                pass
        
        # DeltaP (Pa)
        rho = 1000
        deltaP_pa = f * (uzunluk_m / D) * (rho * v**2 / 2)
        return deltaP_pa / 100000.0  # bar

    def cap_sec(self, debi_lpm, hiz_hedef=1.5):
        """Hedef hıza göre yaklaşık iç çap seçimi (mm)."""
        Q = debi_lpm / 60000.0
        A = Q / hiz_hedef
        D = math.sqrt(4 * A / math.pi) * 1000  # mm
        return round(D, 1)