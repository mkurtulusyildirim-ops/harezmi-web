import numpy as np

class Psychro:
    @staticmethod
    def saturation_pressure(t):
        return 0.61078 * np.exp((17.27 * t) / (t + 237.3))

    @staticmethod
    def humidity_ratio(t, rh, p=101.325):
        psat = Psychro.saturation_pressure(t)
        pv = (rh / 100.0) * psat
        return 622 * pv / (p - pv)

    @staticmethod
    def enthalpy(t, x):
        return 0.24 * t + (597.3 * x / 1000.0) + (0.44 * t * x / 1000.0)

    @staticmethod
    def air_density(altitude=0.0):
        return 1.225 * ((1 - 2.25577e-5 * altitude) ** 4.25588)

    @staticmethod
    def wet_bulb(t_db, x, p=101.325):
        tw = t_db
        for _ in range(50):
            p_sat_tw = Psychro.saturation_pressure(tw)
            x_sat_tw = 622 * p_sat_tw / (p - p_sat_tw)
            h_tw = Psychro.enthalpy(tw, x_sat_tw)
            h = Psychro.enthalpy(t_db, x)
            tw_new = tw - (h - h_tw) / (0.24 + 0.44 * x_sat_tw / 1000)
            if abs(tw_new - tw) < 0.001:
                return tw_new
            tw = tw_new
        return tw

    @staticmethod
    def outdoor_humidity_ratio(t_kt, t_yt, p=101.325):
        p_sat_yt = Psychro.saturation_pressure(t_yt)
        p_v = p_sat_yt - 0.00066 * (t_kt - t_yt) * p
        return 622 * p_v / (p - p_v)