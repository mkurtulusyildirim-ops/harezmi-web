import numpy as np
from .thermo import Psychro

class SupplyAirOptimizer:
    def __init__(self, q_sensible, q_latent, t_room, x_room, bpf=0.10, altitude=0.0):
        self.q_sensible = q_sensible
        self.q_latent = q_latent
        self.t_room = t_room
        self.x_room = x_room
        self.bpf = bpf
        self.rho = Psychro.air_density(altitude)
        self.shr_target = q_sensible / (q_sensible + q_latent) if (q_sensible + q_latent) > 0 else 1.0

    def optimize(self, fixed_flow=None):
        t_adp = float(self.t_room) - 1.0
        best_adp = t_adp
        min_error = float('inf')
        while t_adp > 0.0:
            x_adp = Psychro.humidity_ratio(t_adp, 100.0)
            h_room = Psychro.enthalpy(self.t_room, self.x_room)
            h_adp = Psychro.enthalpy(t_adp, x_adp)
            dh_sensible = 0.24 * (self.t_room - t_adp)
            dh_total = h_room - h_adp
            if dh_total > 0:
                shr_calc = dh_sensible / dh_total
                error = abs(shr_calc - self.shr_target)
                if error < min_error:
                    min_error = error
                    best_adp = t_adp
            t_adp -= 0.1
        t_adp = best_adp
        x_adp = Psychro.humidity_ratio(t_adp, 100.0)
        t_supply = t_adp + self.bpf * (self.t_room - t_adp)
        x_supply = x_adp + self.bpf * (self.x_room - x_adp)
        if fixed_flow and fixed_flow > 0:
            v_dot_m3_h = fixed_flow
            m_dot_kg_h = v_dot_m3_h * self.rho
        else:
            dt_sensible = max(0.1, self.t_room - t_supply)
            m_dot_kg_h = self.q_sensible / (0.24 * dt_sensible)
            v_dot_m3_h = m_dot_kg_h / self.rho
        return {"t_adp": t_adp, "x_adp": x_adp, "t_supply": t_supply, "x_supply": x_supply,
                "shr": self.shr_target, "m_dot_kg_h": m_dot_kg_h, "v_dot_m3_h": v_dot_m3_h, "hava_yogunlugu": self.rho}

class WinterHeatingCalculator:
    def __init__(self, scenario, system_type, t_outdoor, x_outdoor, t_room, x_room,
                 v_summer, q_heat, t_supply_target, fresh_air_ratio, rho):
        self.scenario = scenario; self.system_type = system_type
        self.t1 = t_outdoor; self.x1 = x_outdoor
        self.t4 = t_room; self.x4 = x_room
        self.v_summer = v_summer; self.q_heat = q_heat
        self.t_supply_target = t_supply_target
        self.fa_ratio = fresh_air_ratio; self.rho = rho; self.cp = 0.24

    def calculate(self, manual_winter_flow=None):
        t1, x1 = self.t1, self.x1
        t4, x4 = self.t4, self.x4
        sulu = "Sulu Nemlendirme" in self.scenario
        buhar = "Buharlı Nemlendirme" in self.scenario
        t_giris = self.fa_ratio * t1 + (1 - self.fa_ratio) * t4
        x_giris = self.fa_ratio * x1 + (1 - self.fa_ratio) * x4
        if manual_winter_flow and manual_winter_flow > 0:
            v_kis = manual_winter_flow
            DT_kis = self.q_heat / (v_kis * self.rho * self.cp)
            t5 = t4 + DT_kis
        else:
            if "CAV" in self.system_type:
                v_kis = self.v_summer if self.v_summer > 0 else (self.q_heat / (self.rho * self.cp * 12.0))
                DT_kis = self.q_heat / (v_kis * self.rho * self.cp)
                t5 = t4 + DT_kis
            else:
                t5 = self.t_supply_target
                DT_kis = t5 - t4
                v_kis = self.q_heat / (self.rho * self.cp * DT_kis)
        vant_debi = max(self.v_summer, v_kis) if not manual_winter_flow else v_kis
        m_dot = vant_debi * self.rho
        t2 = t3 = x2 = x3 = None; q_on = q_son = q_toplam = 0.0; nem_kap = 0.0
        if sulu:
            x5 = x4; t3 = None
            for t_ara in np.linspace(-10, t5 + 5, 2000):
                if abs(Psychro.humidity_ratio(t_ara, 90.0) - x5) < 0.02: t3 = t_ara; break
            if t3 is None:
                t3 = t4 - 8
                for _ in range(100):
                    if abs(Psychro.humidity_ratio(t3, 90.0) - x5) < 0.01: break
                    t3 += (x5 - Psychro.humidity_ratio(t3, 90.0)) * 0.5
            x3 = x5; h3 = Psychro.enthalpy(t3, x3)
            pay = h3 - (597.3 * x_giris / 1000.0); payda = 0.24 + (0.44 * x_giris / 1000.0)
            t2 = pay / payda
            if t2 <= t_giris: t2 = t_giris + 2.0
            x2 = x_giris
            q_on = m_dot * self.cp * (t2 - t_giris)
            nem_kap = m_dot * (x3 - x2) / 1000.0
            q_son = m_dot * self.cp * (t5 - t3)
            q_toplam = q_on + q_son
        elif buhar:
            t2, x2 = t_giris, x_giris
            t3, x3 = t5, x4
            q_toplam = m_dot * self.cp * (t5 - t_giris)
            nem_kap = m_dot * (x3 - x_giris) / 1000.0
            q_on = q_toplam; q_son = 0.0
        else:
            t2, x2 = t_giris, x_giris
            t3, x3 = t5, x_giris
            q_toplam = m_dot * self.cp * (t5 - t_giris)
        return {"t_giris": t_giris, "x_giris": x_giris, "t2": t2, "x2": x2,
                "t3": t3, "x3": x3, "t5": t5, "x5": x4, "vant_debi": vant_debi,
                "vant_debi_kis": v_kis, "DT_kis": DT_kis,
                "q_on": q_on, "q_son": q_son, "q_toplam": q_toplam, "nem_kap": nem_kap}