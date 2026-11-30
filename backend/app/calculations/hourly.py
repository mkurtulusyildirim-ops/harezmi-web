"""8760 saatlik enerji profili (hafif mühendislik yaklaşımı).

Tam bina simülasyonu (EnergyPlus/TRNSYS) yerine; yıllık ortalama dış sıcaklık,
yaz/kış tasarım sıcaklıkları, günlük/mevsimsel salınım, doluluk ve güneş
kazancı programından saatlik ısıtma/soğutma yükü üretir. Amaç, yıllık enerji
hesabındaki aylık dağılımı saatlik bir profile genişletmek ve pik saatleri
görünür kılmaktır; sonuçlar dinamik bina modeli değildir.
"""
from __future__ import annotations

import calendar
import math
from typing import Any

HOURS = 8760


def _occupancy(day: int, hour: int) -> float:
    weekday = day % 7  # 0 Pazartesi
    if weekday < 5:
        if 8 <= hour < 19:
            return 1.0
        if 7 <= hour < 21:
            return 0.45
        return 0.15
    if 10 <= hour < 16:
        return 0.55
    return 0.15


def _solar(day: int, hour: int) -> float:
    if hour < 6 or hour > 18:
        return 0.0
    seasonal = max(0.0, math.cos(2 * math.pi * (day - 197) / 365))
    daily = max(0.0, math.sin(math.pi * (hour - 6) / 12))
    return daily * (0.45 + 0.55 * seasonal)


def _round_list(values: list[float], digits: int = 3) -> list[float]:
    return [round(value, digits) for value in values]


def enerji_saatlik(sehir: str = "İSTANBUL", isitma_yuku_kw: float = 25,
                   sogutma_yuku_kw: float = 15, bina_alani_m2: float = 1000,
                   yaz_kt: float | None = None, kis_td: float | None = None,
                   ic_sicaklik_c: float = 21, gunes_kazanc_kw: float = 2,
                   ic_kazanc_kw: float = 1, havalandirma_kw: float = 0,
                   gece_setback_k: float = 1.5, cop: float = 3.5, eer: float = 3,
                   kazan_verim: float = 0.9, isitma_kaynagi: str = "gaz",
                   elektrik_tl_kwh: float = 4, gaz_tl_kwh: float = 1.5,
                   elektrik_emisyon_kg_kwh: float = 0.44,
                   gaz_emisyon_kg_kwh: float = 0.20,
                   birincil_enerji_elektrik: float = 2.5,
                   birincil_enerji_gaz: float = 1.1) -> dict[str, Any]:
    if min(isitma_yuku_kw, sogutma_yuku_kw, bina_alani_m2, gunes_kazanc_kw,
           ic_kazanc_kw, havalandirma_kw, gece_setback_k) < 0:
        raise ValueError("Yükler, alan ve kazanç değerleri negatif olamaz.")
    if min(cop, eer, kazan_verim) <= 0:
        raise ValueError("COP, EER ve kazan verimi sıfırdan büyük olmalıdır.")
    if not -30 <= ic_sicaklik_c <= 35:
        raise ValueError("İç sıcaklık -30…35 °C aralığında olmalıdır.")
    if yaz_kt is None or kis_td is None:
        try:
            from backend.app import project_tools as PT

            info = PT.city_info(sehir)
            yaz_kt = float(yaz_kt if yaz_kt is not None else info["yaz_kt"])
            kis_td = float(kis_td if kis_td is not None else info["dis_sicaklik_td"])
        except Exception:
            yaz_kt = float(33 if yaz_kt is None else yaz_kt)
            kis_td = float(-3 if kis_td is None else kis_td)
    yaz_kt, kis_td = float(yaz_kt), float(kis_td)
    if yaz_kt <= ic_sicaklik_c - 1:
        raise ValueError("Yaz tasarım sıcaklığı iç sıcaklıktan en az 1 K yüksek olmalıdır.")
    if kis_td >= ic_sicaklik_c + 1:
        raise ValueError("Kış tasarım sıcaklığı iç sıcaklıktan en az 1 K düşük olmalıdır.")
    isitma_modu = str(isitma_kaynagi or "gaz").strip().casefold()
    if isitma_modu not in ("gaz", "isi pompasi", "ısı pompası", "elektrik"):
        isitma_modu = "gaz"

    mean_temp = (yaz_kt + kis_td) / 2
    amplitude = (yaz_kt - kis_td) / 2
    heating: list[float] = []
    cooling: list[float] = []
    outdoor: list[float] = []
    electric: list[float] = []
    gas: list[float] = []
    month_heat = [0.0] * 12
    month_cool = [0.0] * 12
    month_electric = [0.0] * 12
    month_gas = [0.0] * 12
    day_cursor = 0
    for month in range(1, 13):
        days = calendar.monthrange(2025, month)[1]
        for _ in range(days):
            for hour in range(24):
                season = math.cos(2 * math.pi * (day_cursor - 197) / 365)
                diurnal = 4.5 * math.cos(2 * math.pi * (hour - 15) / 24)
                t_out = mean_temp + amplitude * season + diurnal
                occ = _occupancy(day_cursor, hour)
                solar = _solar(day_cursor, hour) * gunes_kazanc_kw
                internal = ic_kazanc_kw * occ
                t_heat_set = ic_sicaklik_c - gece_setback_k * (1 - occ)
                t_cool_set = ic_sicaklik_c + gece_setback_k * (1 - occ)
                heat_ratio = max(0.0, (t_heat_set - t_out) / (t_heat_set - kis_td))
                cool_ratio = max(0.0, (t_out - t_cool_set) / (yaz_kt - t_cool_set))
                heat = isitma_yuku_kw * heat_ratio + havalandirma_kw * max(0.0, (t_heat_set - t_out) / max(1.0, t_heat_set - kis_td))
                heat = max(0.0, heat - 0.25 * solar)
                cool = sogutma_yuku_kw * cool_ratio + solar + internal + havalandirma_kw * occ
                cool = max(0.0, cool)
                if isitma_modu == "gaz":
                    electric_kwh = cool / eer
                    gas_kwh = heat / kazan_verim
                elif isitma_modu == "elektrik":
                    electric_kwh = cool / eer + heat
                    gas_kwh = 0.0
                else:
                    electric_kwh = cool / eer + heat / cop
                    gas_kwh = 0.0
                heating.append(heat)
                cooling.append(cool)
                outdoor.append(t_out)
                electric.append(electric_kwh)
                gas.append(gas_kwh)
                month_heat[month - 1] += heat
                month_cool[month - 1] += cool
                month_electric[month - 1] += electric_kwh
                month_gas[month - 1] += gas_kwh
            day_cursor += 1
    total_heat = sum(heating)
    total_cool = sum(cooling)
    total_electric = sum(electric)
    total_gas = sum(gas)
    total_cost = total_electric * elektrik_tl_kwh + total_gas * gaz_tl_kwh
    co2 = total_electric * elektrik_emisyon_kg_kwh + total_gas * gaz_emisyon_kg_kwh
    primary = total_electric * birincil_enerji_elektrik + total_gas * birincil_enerji_gaz
    annual_electric_by_hour = [0.0] * 24
    annual_heat_by_hour = [0.0] * 24
    annual_cool_by_hour = [0.0] * 24
    annual_temp_by_hour = [0.0] * 24
    for index in range(HOURS):
        hour = index % 24
        annual_electric_by_hour[hour] += electric[index]
        annual_heat_by_hour[hour] += heating[index]
        annual_cool_by_hour[hour] += cooling[index]
        annual_temp_by_hour[hour] += outdoor[index]
    for hour in range(24):
        annual_electric_by_hour[hour] = round(annual_electric_by_hour[hour] / 365, 3)
        annual_heat_by_hour[hour] = round(annual_heat_by_hour[hour] / 365, 3)
        annual_cool_by_hour[hour] = round(annual_cool_by_hour[hour] / 365, 3)
        annual_temp_by_hour[hour] = round(annual_temp_by_hour[hour] / 365, 2)
    peak_heat_hour = max(range(HOURS), key=lambda index: heating[index])
    peak_cool_hour = max(range(HOURS), key=lambda index: cooling[index])
    return {
        "sehir": sehir,
        "yaz_kt": round(yaz_kt, 2), "kis_td": round(kis_td, 2),
        "ic_sicaklik_c": ic_sicaklik_c,
        "saat_sayisi": HOURS,
        "yillik_isitma_kwh": round(total_heat, 2),
        "yillik_sogutma_kwh": round(total_cool, 2),
        "yillik_elektrik_kwh": round(total_electric, 2),
        "yillik_dogalgaz_kwh": round(total_gas, 2),
        "yillik_dogalgaz_m3": round(total_gas / 9.6, 2),
        "yillik_maliyet_tl": round(total_cost, 2),
        "co2_kg": round(co2, 2),
        "birincil_enerji_kwh": round(primary, 2),
        "ozgul_isitma_kwh_m2": round(total_heat / bina_alani_m2, 2) if bina_alani_m2 > 0 else None,
        "ozgul_sogutma_kwh_m2": round(total_cool / bina_alani_m2, 2) if bina_alani_m2 > 0 else None,
        "pik_isitma_kw": round(heating[peak_heat_hour], 3),
        "pik_isitma_saat": peak_heat_hour,
        "pik_sogutma_kw": round(cooling[peak_cool_hour], 3),
        "pik_sogutma_saat": peak_cool_hour,
        "aylik_isitma_kwh": [round(value, 2) for value in month_heat],
        "aylik_sogutma_kwh": [round(value, 2) for value in month_cool],
        "aylik_elektrik_kwh": [round(value, 2) for value in month_electric],
        "aylik_dogalgaz_kwh": [round(value, 2) for value in month_gas],
        "tipik_gun_isitma_kw": annual_heat_by_hour,
        "tipik_gun_sogutma_kw": annual_cool_by_hour,
        "tipik_gun_elektrik_kwh": annual_electric_by_hour,
        "tipik_gun_dis_sicaklik_c": annual_temp_by_hour,
        "saatlik_isitma_kw": _round_list(heating),
        "saatlik_sogutma_kw": _round_list(cooling),
        "saatlik_elektrik_kwh": _round_list(electric),
        "saatlik_dogalgaz_kwh": _round_list(gas),
        "saatlik_dis_sicaklik_c": _round_list(outdoor),
        "isitma_kaynagi": isitma_modu,
        "yontem": "Sinusoidal dış sıcaklık + doluluk/güneş programı + tasarım yükü oranı ile 8760 saatlik yaklaşık profil; EnergyPlus/TRNSYS dinamik simülasyonu değildir.",
        "uyarilar": [
            "Saatlik profil, aylık enerji hesabındaki toplamları korumaz; tasarım yükü ve iklim varsayımlarına göre ölçeklenir.",
            "Güneş ve iç kazanç parametreleri tasarım yüküne ekleniyorsa çift sayımdan kaçınmak için sıfır bırakılabilir.",
            "Pik saatler, gerçek HVAC kontrolü ve part-load eğrileri yerine yaklaşık eğri kullanır.",
        ],
    }

