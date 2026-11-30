# services/fire_hydraulic_calculator.py
import math

class FireHydraulicCalculator:
    def __init__(self):
        # Standart sprinkler K faktörü (metrik: 80)
        self.sprinkler_k_faktoru = 80 
        self.min_sprinkler_basinci = 0.5 # bar

    def akis_debisi_hesapla(self, basinc_bar):
        """Q = K * sqrt(P) formülü ile sprinkler debisini hesaplar. (L/dk)"""
        return self.sprinkler_k_faktoru * math.sqrt(basinc_bar)

    def boru_ic_capi(self, anma_capi_inch):
        """Anma çapına (inç) göre yaklaşık iç çapı (metre) döndürür."""
        cap_map = {
            0.5: 0.015, 0.75: 0.021, 1.0: 0.026, 1.25: 0.035, 
            1.5: 0.041, 2.0: 0.052, 2.5: 0.068, 3.0: 0.078, 4.0: 0.102
        }
        return cap_map.get(anma_capi_inch, 0.04)

    def basinc_kaybi(self, debi_lpm, cap_mm, uzunluk_m, f=0.02):
        """Darcy-Weisbach ile basit boru kaybı hesabı (bar cinsinden)."""
        # L/dk -> m³/s dönüşümü
        debi_m3s = debi_lpm / 60000.0
        # mm -> m dönüşümü
        cap_m = cap_mm / 1000.0
        
        # Akış hızı (m/s)
        kesit_alani = math.pi * (cap_m / 2)**2
        hiz = debi_m3s / kesit_alani if kesit_alani > 0 else 0
        
        # Basınç kaybı (Pa)
        rho = 1000 # Su yoğunluğu kg/m³
        delta_p_pa = f * (uzunluk_m / cap_m) * (rho * hiz**2 / 2)
        
        # Pa -> bar
        return delta_p_pa / 100000.0

    def hidrolik_hesap(self, basinc_bar, boru_capi_inch, boru_uzunlugu_m):
        """
        En basit hidrolik hesap: Sprinkler debisi + Boru sürtünme kaybı.
        Not: Gerçek NFPA 13 "En Elverişsiz Alan" hesaplaması, birden fazla sprinklerin olduğu
        karmaşık bir ağ analizi gerektirir. Bu, temel motorumuzdur.
        """
        # 1. Sprinkler debisini hesapla
        debi_lpm = self.akis_debisi_hesapla(basinc_bar)
        
        # 2. Boru iç çapını hesapla (metre cinsinden)
        boru_ic_cap_m = self.boru_ic_capi(boru_capi_inch)
        boru_cap_mm = boru_ic_cap_m * 1000.0

        # 3. Su hızını hesapla (m/s)
        debi_m3s = debi_lpm / 60000.0
        kesit_alani = math.pi * (boru_ic_cap_m / 2)**2
        hiz = debi_m3s / kesit_alani if kesit_alani > 0 else 0
        
        # 4. Toplam basınç kaybını hesapla (bar)
        delta_p_bar = self.basinc_kaybi(debi_lpm, boru_cap_mm, boru_uzunlugu_m)
        
        return {
            "sprinkler_debisi_lpm": round(debi_lpm, 2),
            "su_hizi_m_s": round(hiz, 2),
            "basinc_kaybi_bar": round(delta_p_bar, 4),
            "toplam_ihtiyac_basinc_bar": round(basinc_bar + delta_p_bar, 4)
        }

    # --- YENİ: NFPA 13 Uzak Alan (Remote Area) Gerçekçi Hesap Ön Çalışması ---
    def pipe_headloss_remote(self, flow_lpm, diameter_mm, length_m, c=120):
        """Hazen-Williams ile yangın boru kaybı (bar) - Uzak alan için."""
        Q = flow_lpm / 60000.0
        D = diameter_mm / 1000.0
        h_f = 10.67 * (Q ** 1.852) / ((c ** 1.852) * (D ** 4.87)) * length_m
        return h_f / 10.2

    def remote_area_calc(self, sprinklers, pipe_segments):
        """
        Basitleştirilmiş uzak alan analizi.
        sprinklers: [{flow_lpm, pressure_bar}]
        pipe_segments: [{length_m, diameter_mm, start_node, end_node}]
        """
        total_flow = sum([s['flow_lpm'] for s in sprinklers])
        total_loss = 0
        for seg in pipe_segments:
            loss = self.pipe_headloss_remote(total_flow, seg['diameter_mm'], seg['length_m'])
            total_loss += loss
        return {
            "toplam_debi_lpm": total_flow,
            "toplam_basinc_kaybi_bar": total_loss,
            "toplam_ihtiyac_bar": total_loss + self.min_sprinkler_basinci
        }