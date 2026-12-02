"""Saatlik dinamik bina enerji modeli: ISO 52016-1 (5R1C) sadeleştirilmiş çekirdek.

ISO 13790 Ek C / ISO 52016-1 Ek B'deki üç düğümlü (hava–yüzey–kütle) direnç-
kapasite ağı saatlik olarak çözülür:

* Düğümler: iç hava (T_air), yüzey (T_s), termal kütle (T_m)
* Dirençler: H_tr_is, H_tr_ms, H_tr_w, H_tr_op/H_tr_em, H_ve
* Kapasite: C_m (J/K), kütle düğümünde

İklim ve güneş verisi yazılımın mevcut referanslarından alınır: kış/yaz tasarım
sıcaklıkları (``data.references.u_referans``) ve saatlik güneş ışınımı
(``data.references.ashrae_veritabani.SOLAR_DATA``). Günlük/mevsimsel sıcaklık
salınımı sinüzoidal kabul edilir; bu bir "tipik meteorolojik yıl" yaklaşımıdır,
gerçek TMY dosyası değildir.
"""
from __future__ import annotations

import math
from functools import lru_cache

H_IS = 3.45          # W/m²K  iç yüzey ısı taşınım katsayısı (ISO 13790)
H_MS = 9.1           # W/m²K  kütle–yüzey katsayısı (H_tr_ms = 9.1·A_m)
HAVA_ISINMA = 0.34   # Wh/m³K  hava ısı kapasitesi (ρ·c ≈ 1200 J/m³K)
_PROBE_W = 1000.0    # ideal yük duyarlılığı için öngörü yükü (W)

KULLANIM_PROFILLERI = ("Konut (Akşam Yoğun)", "Ofis (08-18)", "7/24 Kesintisiz",
                       "AVM (10-22)", "Okul (09-16)")
YON_SECENEKLERI = ("G", "GD", "D", "KD", "K", "KB", "B", "GB", "Yatay")


@lru_cache(maxsize=4)
def _modul(nesne: str):
    """``data.references`` modülünü farklı sys.path kurulumlarında bulur (cache'li)."""
    try:
        return __import__(nesne, fromlist=["*"])
    except ImportError:
        return __import__("backend.data.references." + nesne, fromlist=["*"])


def _iklim(sehir: str) -> dict:
    """Şehir için tasarım sıcaklıkları ve yıllık ortalama tahmini."""
    u = _modul("u_referans")
    veri = getattr(u, "_SEHIR_VERITABANI", {}).get(str(sehir).upper())
    if not veri:
        veri = {"td": -3.0, "yaz_kt": 33.0}
    td = float(veri.get("td", -3.0))
    yaz = float(veri.get("yaz_kt", 33.0))
    yillik_ort = (td + yaz) / 2.0
    return dict(kis_tasarim_c=td, yaz_tasarim_c=yaz, yillik_ortalama_c=round(yillik_ort, 1),
                mevsim_genlik_k=round(max(2.0, (yaz - td) / 2.0), 1))


def _gunes(yon: str, saat: int, gun: int) -> float:
    """Saatlik güneş ışınımı (W/m²) — mevsimsel ölçekli referans tablo."""
    ashrae = _modul("ashrae_veritabani")
    tablo = getattr(ashrae, "SOLAR_DATA", {})
    deger = float(tablo.get(yon, tablo.get("G", [0.0] * 24))[saat % 24])
    mevsim = 0.75 + 0.25 * math.cos(2.0 * math.pi * (gun - 172.0) / 365.0)
    return deger * mevsim


def _kullanim(profil: str) -> list:
    ashrae = _modul("ashrae_veritabani")
    tablo = getattr(ashrae, "KULLANIM_PROFILI", {})
    return tablo.get(profil, tablo.get("7/24 Kesintisiz", [1.0] * 24))


def saatlik_enerji(sehir: str = "İSTANBUL", alan_m2: float = 100.0, hacim_m3: float = 260.0,
                   opak_alan_m2: float = 120.0, opak_u_w_m2k: float = 0.45,
                   pencere_alan_m2: float = 25.0, pencere_u_w_m2k: float = 1.6,
                   pencere_g_degeri: float = 0.55, golge_faktoru: float = 0.75,
                   hava_degisim_1h: float = 0.6, ic_kazanc_w_m2: float = 6.0,
                   isitma_set_c: float = 21.0, sogutma_set_c: float = 26.0,
                   kullanim_profili: str = "Konut (Akşam Yoğun)", yon: str = "G",
                   gunes_faktoru: float = 0.8, isinma_kapasitesi_kj_m2k: float = 165.0,
                   kutle_alan_orani: float = 2.5) -> dict:
    """Saatlik 5R1C modeliyle yıllık ısıtma/soğutma enerjisi ve tepe yükler."""
    if alan_m2 <= 0 or hacim_m3 <= 0:
        raise ValueError("Alan ve hacim sıfırdan büyük olmalıdır.")
    if hava_degisim_1h < 0:
        raise ValueError("Hava değişim sayısı negatif olamaz.")

    iklim = _iklim(sehir)
    a_tot = max(1.0, float(opak_alan_m2) + float(pencere_alan_m2))
    a_m = max(1.0, float(kutle_alan_orani) * float(alan_m2))
    c_m = float(isinma_kapasitesi_kj_m2k) * 1000.0 * a_m   # J/K

    h_tr_w = float(pencere_u_w_m2k) * float(pencere_alan_m2)
    h_tr_op = float(opak_u_w_m2k) * float(opak_alan_m2)
    h_tr_ms = H_MS * a_m
    if h_tr_ms <= h_tr_op * 1.001:
        raise ValueError("Opak kabuk iletkenliği kütle düğümü kapasitesini aşıyor; "
                         "alan/U değerlerini kontrol edin (H_tr_op < 9.1·A_m olmalı).")
    h_tr_em = 1.0 / (1.0 / h_tr_op - 1.0 / h_tr_ms)
    h_tr_is = H_IS * a_tot
    h_ve = HAVA_ISINMA * float(hava_degisim_1h) * float(hacim_m3)
    h_tr_1 = 1.0 / (1.0 / h_ve + 1.0 / h_tr_is) if h_ve > 0 else 0.0
    h_tr_2 = h_tr_1 + h_tr_w
    h_tr_3 = 1.0 / (1.0 / h_tr_2 + 1.0 / h_tr_ms) if h_tr_2 > 0 else 0.0

    profil = _kullanim(kullanim_profili)
    gunes_penceresi = float(pencere_alan_m2) * float(pencere_g_degeri) * float(golge_faktoru)
    t_m = iklim["yillik_ortalama_c"]
    aylik = {ay: dict(isitma_kwh=0.0, sogutma_kwh=0.0, dis_ort=0.0, saat=0) for ay in range(1, 13)}
    isitma_kwh = sogutma_kwh = 0.0
    tepe_isitma_w = tepe_sogutma_w = 0.0
    serbest_min, serbest_max = 99.0, -99.0
    ornek_gun = []

    def _coz(t_m_onceki, t_dis, t_sup, phi_ia, phi_st, phi_m, phi_ek=0.0):
        """Bir saatlik 5R1C çözümü: (T_m, T_s, T_air)."""
        pay = phi_ia + phi_ek
        if h_ve > 0:
            phi_mtot = (phi_m + h_tr_em * t_dis + h_tr_3 * (
                phi_st + h_tr_w * t_dis + h_tr_1 * (t_sup + pay / h_ve)) / h_tr_2)
        else:
            phi_mtot = phi_m + h_tr_em * t_dis + h_tr_3 * (phi_st + h_tr_w * t_dis) / h_tr_2
        # ISO 13790 Ek C.4: önce kütle düğümü, sonra yüzey ve hava düğümü.
        t_m = ((t_m_onceki * (c_m / 3600.0 - 0.5 * (h_tr_3 + h_tr_em)) + phi_mtot)
               / (c_m / 3600.0 + 0.5 * (h_tr_3 + h_tr_em)))
        if h_ve > 0:
            t_s = (h_tr_ms * t_m + phi_st + h_tr_w * t_dis
                   + h_tr_1 * (t_sup + pay / h_ve)) / (h_tr_ms + h_tr_w + h_tr_1)
        else:
            t_s = (h_tr_ms * t_m + phi_st + h_tr_w * t_dis) / (h_tr_ms + h_tr_w)
        t_air = ((h_tr_is * t_s + h_ve * t_sup + pay) / (h_tr_is + h_ve)) if (h_tr_is + h_ve) > 0 else t_s
        return t_m, t_s, t_air


    # 20 günlük ısınma (spin-up) turu: geçen yılın son günleri önce çözülür ki
    # yıl başında kütle düğümü kararlı olsun; bu saatler hesaba katılmaz.
    gunler = [(gun, False) for gun in range(345, 366)] + [(gun, True) for gun in range(1, 366)]
    for gun, say in gunler:
        ay = (min(12, int((gun - 1) / 30.44) + 1) if say else 12)
        # Mevsimsel salınım: 15 Ocak en soğuk, 17 Temmuz en sıcak.
        t_dis_ort = iklim["yillik_ortalama_c"] - iklim["mevsim_genlik_k"] * math.cos(
            2.0 * math.pi * (gun - 15.0) / 365.0)
        if say:
            aylik[ay]["dis_ort"] += t_dis_ort / 30.44
        for saat in range(24):
            t_dis = t_dis_ort - 3.0 * math.cos(2.0 * math.pi * (saat - 15.0) / 24.0)
            phi_int = float(ic_kazanc_w_m2) * float(alan_m2) * float(profil[saat])
            phi_sol = gunes_penceresi * _gunes(yon, saat, gun) * float(gunes_faktoru)
            phi_ia = 0.5 * phi_int
            dagilim = 0.5 * phi_int + phi_sol
            phi_m = (a_m / a_tot) * dagilim
            phi_st = (1.0 - a_m / a_tot - h_tr_w / (H_MS * a_tot)) * dagilim

            # Öngörü 1: serbest salınım (yük yok) ve öngörü 2: birim yük duyarlılığı.
            # 5R1C çözümü Φ_ek'te doğrusaldır; bu yüzden set noktasını tutturan ideal
            # yükü iki öngörüden kesin olarak çözebiliriz (aşma/kontrol hatası olmaz).
            _, _, t_air_serbest = _coz(t_m, t_dis, t_dis, phi_ia, phi_st, phi_m)
            _, _, t_air_probe = _coz(t_m, t_dis, t_dis, phi_ia, phi_st, phi_m, _PROBE_W)
            duyarlilik = (t_air_probe - t_air_serbest) / _PROBE_W      # K/W
            isitma_w = sogutma_w = 0.0
            if duyarlilik > 1e-12:
                if t_air_serbest < float(isitma_set_c):
                    isitma_w = (float(isitma_set_c) - t_air_serbest) / duyarlilik
                elif t_air_serbest > float(sogutma_set_c):
                    sogutma_w = (t_air_serbest - float(sogutma_set_c)) / duyarlilik
            t_m, t_s, t_air = _coz(t_m, t_dis, t_dis, phi_ia, phi_st, phi_m,
                                   isitma_w - sogutma_w)
            if not say:
                continue
            # Serbest salınım göstergeleri (ısıtma/soğutma yokmuş gibi) ve örnek gün kaydı.
            serbest_min = min(serbest_min, t_air_serbest)
            serbest_max = max(serbest_max, t_air_serbest)
            if gun in (15, 196) and len(ornek_gun) < 48:
                ornek_gun.append(round(t_air_serbest, 2))

            tepe_isitma_w = max(tepe_isitma_w, isitma_w)
            tepe_sogutma_w = max(tepe_sogutma_w, sogutma_w)
            isitma_kwh += isitma_w / 1000.0
            sogutma_kwh += sogutma_w / 1000.0
            aylik[ay]["isitma_kwh"] += isitma_w / 1000.0
            aylik[ay]["sogutma_kwh"] += sogutma_w / 1000.0
            aylik[ay]["saat"] += 1

    tablo = [dict(ay=ay, dis_ort_c=round(v["dis_ort"], 1),
                  isitma_kwh=round(v["isitma_kwh"], 0), sogutma_kwh=round(v["sogutma_kwh"], 0))
             for ay, v in sorted(aylik.items())]

    return dict(sehir=sehir, iklim=iklim,
                isitma_kwh=round(isitma_kwh, 0), sogutma_kwh=round(sogutma_kwh, 0),
                isitma_kwh_m2=round(isitma_kwh / float(alan_m2), 1),
                sogutma_kwh_m2=round(sogutma_kwh / float(alan_m2), 1),
                tepe_isitma_w=round(tepe_isitma_w, 0), tepe_sogutma_w=round(tepe_sogutma_w, 0),
                tepe_isitma_w_m2=round(tepe_isitma_w / float(alan_m2), 1),
                serbest_seri_min_c=round(serbest_min, 1), serbest_seri_max_c=round(serbest_max, 1),
                h_tr_is=round(h_tr_is, 1), h_tr_ms=round(h_tr_ms, 1), h_tr_w=round(h_tr_w, 1),
                h_tr_em=round(h_tr_em, 1), h_ve=round(h_ve, 1), c_m_mj_k=round(c_m / 1e6, 2),
                aylik=tablo, ornek_gun_sicaklik=ornek_gun,
                model="ISO 52016-1 sadeleştirilmiş 5R1C (saatlik)",
                notlar=[
                    "İklim: tasarım sıcaklıklarından türetilmiş tipik yıl; gerçek TMY verisi değildir.",
                    "Güneş kazancı saatlik referans tablodan mevsimsel ölçekle alınır.",
                    "Isıtma/soğutma ideal (sınırsız kapasiteli) sistem kabulüyle hesaplanır.",
                    "Hava değişim sayısı infiltrasyon + mekanik havalandırmayı birlikte temsil eder.",
                ])

