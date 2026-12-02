"""ISO 7730 / ASHRAE 55 konfor motoru: PMV, PPD ve hava akımı rahatsızlığı (DR).

Masaüstü ve web aynı bağıntıları kullanır; fonksiyon saf hesaptır (G/Ç yok).
Formüller ISO 7730:2005 Ek A-D ve ASHRAE 55-2020 Ek B ile aynıdır:

* PPD = 100 - 95 · exp(-(0.03353·PMV^4 + 0.2179·PMV^2))
* DR  = (34 - t_a)·(v - 0.05)^0.62 · (0.37·v·Tu + 3.14)

Kategori değerlendirmesi ISO 7730 Tablo A.1 (A/B/C) eşikleriyle yapılır.
"""
from __future__ import annotations

import math

# ISO 7730 Tablo A.1: kategori başına PMV, PPD ve DR sınırları ( DR yaz için ).
KATEGORILER = {
    "A": {"pmv": 0.20, "ppd": 6.0, "dr": 10.0},
    "B": {"pmv": 0.50, "ppd": 10.0, "dr": 20.0},
    "C": {"pmv": 0.70, "ppd": 15.0, "dr": 30.0},
}

# Giysi yalıtımı (clo) ve metabolizma (met) için tipik seçenekler.
GIYSI_SECENEKLERI = {
    "Yazlık (şort, tişört)": 0.36,
    "Hafif yazlık (ince pantolon, gömlek)": 0.50,
    "Ofis (takım elbise)": 0.61,
    "Kışlık (kazak, kalın pantolon)": 0.90,
}
AKTIVITE_SECENEKLERI = {
    "Oturarak dinlenme": 1.0,
    "Ofis / masa başı": 1.2,
    "Ayakta hafif iş": 1.6,
    "Yürüyerek çalışma": 2.0,
}


def _doygun_buhar_basinci(t_a: float) -> float:
    """Doygun buhar basıncı (Pa) — ISO 7730 Ek A bağıntısı."""
    return 10.0 * math.exp(16.6536 - 4030.183 / (t_a + 235.0))


def pmv_ppd_hesapla(hava_sicakligi_c: float = 22.0, ortalama_isinim_sicakligi_c: float | None = None,
                    hava_hizi_ms: float = 0.10, bagil_nem_yuzde: float = 50.0,
                    metabolizma_met: float = 1.2, giysi_clo: float = 0.61,
                    dis_isi_uretim_w_m2: float = 0.0, turbulans_yogunlugu_yuzde: float = 40.0,
                    kategori: str = "B") -> dict:
    """ISO 7730'a göre PMV, PPD, DR ve kategori uygunluğunu hesaplar.

    ``ortalama_isinim_sicakligi_c`` verilmezse hava sıcaklığına eşit alınır
    (üniform ortam kabulü). ``dis_isi_uretim_w_m2`` kullanıcı tarafından yapılan
    dış işi (W/m²) temsil eder; ofis işleri için 0 alınır.
    """
    if not 0.0 <= giysi_clo <= 2.0:
        raise ValueError("Giysi yalıtımı 0-2 clo aralığında olmalıdır.")
    if not 0.8 <= metabolizma_met <= 4.0:
        raise ValueError("Metabolizma hızı 0.8-4.0 met aralığında olmalıdır.")
    if not 0.0 <= hava_hizi_ms <= 1.0:
        raise ValueError("Hava hızı 0-1 m/s aralığında olmalıdır.")
    if not 1.0 <= bagil_nem_yuzde <= 99.0:
        raise ValueError("Bağıl nem %1-99 aralığında olmalıdır.")

    t_a = float(hava_sicakligi_c)
    t_r = float(ortalama_isinim_sicakligi_c if ortalama_isinim_sicakligi_c is not None else t_a)
    v = float(hava_hizi_ms)
    met = float(metabolizma_met)
    clo = float(giysi_clo)

    m = met * 58.15                      # W/m²
    w = float(dis_isi_uretim_w_m2)       # W/m²
    i_cl = 0.155 * clo                   # m²K/W
    f_cl = 1.0 + 1.29 * i_cl if i_cl < 0.078 else 1.05 + 0.645 * i_cl
    pa = float(bagil_nem_yuzde) * _doygun_buhar_basinci(t_a)

    def _giysi_dengesi(t_cl: float) -> float:
        """Giysi yüzey sıcaklığı için ısı dengesi artığı (0 olmalı)."""
        h_c = max(2.38 * abs(t_cl - t_a) ** 0.25, 12.1 * math.sqrt(v))
        return (35.7 - 0.028 * (m - w) - i_cl * (
            3.96e-8 * f_cl * ((t_cl + 273.0) ** 4 - (t_r + 273.0) ** 4)
            + f_cl * h_c * (t_cl - t_a))) - t_cl

    # İkiye bölme: sabit nokta yinelemesi yüksek hava hızlarında ıraksıyor.
    alt, ust = -60.0, 80.0
    if _giysi_dengesi(alt) * _giysi_dengesi(ust) > 0:
        t_cl = t_a
    else:
        for _ in range(120):
            orta = 0.5 * (alt + ust)
            if _giysi_dengesi(alt) * _giysi_dengesi(orta) <= 0:
                ust = orta
            else:
                alt = orta
        t_cl = 0.5 * (alt + ust)
    h_c = max(2.38 * abs(t_cl - t_a) ** 0.25, 12.1 * math.sqrt(v))

    pmv = (0.303 * math.exp(-0.036 * m) + 0.028) * (
        (m - w)
        - 3.05e-3 * (5733.0 - 6.99 * (m - w) - pa)
        - 0.42 * ((m - w) - 58.15)
        - 1.7e-5 * m * (5867.0 - pa)
        - 0.0014 * m * (34.0 - t_a)
        - 3.96e-8 * f_cl * ((t_cl + 273.0) ** 4 - (t_r + 273.0) ** 4)
        - f_cl * h_c * (t_cl - t_a))
    ppd = 100.0 - 95.0 * math.exp(-(0.03353 * pmv ** 4 + 0.2179 * pmv ** 2))

    # Hava akımı rahatsızlığı (DR): ISO 7730 Ek B, 20-26 °C aralığında geçerli.
    dr = 0.0
    if v >= 0.05 and t_a >= 20.0:
        tu = float(turbulans_yogunlugu_yuzde) / 100.0
        dr = (34.0 - t_a) * (v - 0.05) ** 0.62 * (0.37 * v * tu + 3.14)
        dr = max(0.0, min(100.0, dr))

    sinir = KATEGORILER.get(str(kategori).upper())
    uygun = bool(sinir and abs(pmv) <= sinir["pmv"] and ppd <= sinir["ppd"] and dr <= sinir["dr"])
    if abs(pmv) <= 0.20 and ppd <= 6.0 and dr <= 10.0:
        saglanan = "A"
    elif abs(pmv) <= 0.50 and ppd <= 10.0 and dr <= 20.0:
        saglanan = "B"
    elif abs(pmv) <= 0.70 and ppd <= 15.0 and dr <= 30.0:
        saglanan = "C"
    else:
        saglanan = "D"

    if pmv <= -0.5:
        yorum = "Ortam serin/soğuk; ısıtma veya giysi artırılmalı."
    elif pmv >= 0.5:
        yorum = "Ortam sıcak; soğutma, hava hızı veya giysi azaltılmalı."
    else:
        yorum = "Konfor bandı içinde."

    return dict(pmv=round(pmv, 2), ppd=round(ppd, 1), dr=round(dr, 1),
                cl_giysi_yuzey_sicakligi_c=round(t_cl, 2),
                kategori_hedef=(str(kategori).upper() or "B"), kategori_saglanan=saglanan,
                uygun=uygun, yorum=yorum,
                sinirlar=dict(sinir or KATEGORILER["B"]),
                notlar=[
                    "PMV/PPD ISO 7730:2005 Ek A bağıntılarıyla hesaplanır.",
                    "DR yalnızca 20-26 °C aralığında anlamlıdır; dışında 0 raporlanır.",
                    "Hava hızı 0.05 m/s altında hava akımı rahatsızlığı yok kabul edilir.",
                ])
