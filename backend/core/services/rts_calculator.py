# services/rts_calculator.py
import math

class RTSCalculator:
    def __init__(self):
        # Basit RTS tabloları (örnek - gerçekte ASHRAE tabloları kullanılmalı)
        self.rts_factors = {
            "Pencereler": {"K": 0.6, "G": 0.7, "D": 0.8, "B": 0.9},
            "Duvarlar": {"K": 0.4, "G": 0.5, "D": 0.6, "B": 0.7}
        }

    def radyant_zamani_hesapla(self, yon, tip, alan, günes_isini, u_degeri=1.0):
        """RTS yöntemiyle basit bir pik soğutma yükü tahmini."""
        faktor = self.rts_factors.get(tip, {}).get(yon, 0.5)
        Q_rt = alan * u_degeri * günes_isini * faktor
        return Q_rt