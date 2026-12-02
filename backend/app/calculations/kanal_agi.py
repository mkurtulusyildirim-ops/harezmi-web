"""Kanal ağı hidroliği: Darcy-Weisbach + Hardy-Cross paralel dal dengelemesi.

Klasik Hardy-Cross yöntemi kapalı çevrim düzeltmeleriyle çalışır. Bu modülde
fan çıkışından ayrılıp aynı toplama noktasında birleşen paralel dallar için
aynı denklem takımı (ΣQ = Q_toplam, tüm dallarda Δp eşit) Newton-Raphson ile
çözülür; ardından tasarım debilerini tutturmak için gereken damper (ζ) ve
ayar kaybı hesaplanır.

Kayıp modeli: Δp = (λ·L/D + Σζ) · ρ·v²/2, λ için Haaland bağıntısı kullanılır.
"""
from __future__ import annotations

import math

from pydantic import BaseModel, Field

HAVA_YOGUNLUGU = 1.2                # kg/m³ (20 °C, deniz seviyesi)
HAVA_KINEMATIK_VISKOZITE = 1.5e-5   # m²/s


class KanalDali(BaseModel):
    """Paralel kanal dalı: tasarım debisi, çapı ve yerel kayıp toplamı."""

    ad: str = "Dal 1"
    debi_m3h: float = Field(default=1000.0, gt=0)
    cap_mm: float = Field(default=315.0, gt=0)
    uzunluk_m: float = Field(default=20.0, ge=0)
    dirsek_adet: int = Field(default=2, ge=0)
    zeta: float = Field(default=0.0, ge=0,
                        description="Menfez/ayar kanadı hariç ek yerel kayıp katsayısı")


def surtunme_katsayisi(reynolds: float, cap_mm: float, puruzluluk_mm: float = 0.15) -> float:
    """Haaland bağıntısı ile Darcy sürtünme katsayısı (Colebrook yaklaşımı)."""
    if reynolds <= 0:
        raise ValueError("Reynolds sayısı pozitif olmalıdır.")
    if reynolds < 2300:
        return 64.0 / reynolds
    bagil = max(1e-8, (puruzluluk_mm / 1000.0) / (cap_mm / 1000.0))
    return (-1.8 * math.log10((bagil / 3.7) ** 1.11 + 6.9 / reynolds)) ** -2


def _direnc_katsayisi(cap_mm: float, uzunluk_m: float, zeta: float,
                      debi_m3s: float) -> tuple[float, float, float]:
    """Dal için K (Pa/(m³/s)²), hız (m/s) ve λ döndürür."""
    cap_m = max(1e-4, cap_mm / 1000.0)
    alan = math.pi * cap_m ** 2 / 4.0
    hiz = debi_m3s / alan
    reynolds = max(1.0, hiz * cap_m / HAVA_KINEMATIK_VISKOZITE)
    lam = surtunme_katsayisi(reynolds, cap_mm)
    k = (lam * uzunluk_m / cap_m + zeta) * HAVA_YOGUNLUGU / (2.0 * alan ** 2)
    return k, hiz, lam


def paralel_dal_dengeleme(toplam_debi_m3h: float = 3000.0,
                          dallar: list[KanalDali] | None = None,
                          fan_debi_m3h: float = 3000.0, fan_basinc_pa: float = 60.0,
                          fan_kapali_basinc_pa: float = 90.0) -> dict:
    """Paralel dallarda akış dağılımını ve dengeleme damperlerini çözer.

    ``dallar`` verilmezse iki örnek dal kullanılır. Fan eğrisi iki noktadan
    (kapalı basınç, anma noktası) doğrusal kabul edilir; sistem eğrisi
    dengelenmiş ağın K·Q² eğrisidir.
    """
    if toplam_debi_m3h <= 0:
        raise ValueError("Toplam debi sıfırdan büyük olmalıdır.")
    if not dallar:
        dallar = [KanalDali(ad="Dal 1", debi_m3h=1500, cap_mm=315, uzunluk_m=20, dirsek_adet=2),
                  KanalDali(ad="Dal 2", debi_m3h=1500, cap_mm=250, uzunluk_m=30, dirsek_adet=4)]

    # Direnç katsayıları anma debisindeki Reynolds sayısıyla hesaplanır.
    kayitlar = []
    for dal in dallar:
        k, hiz, lam = _direnc_katsayisi(dal.cap_mm, dal.uzunluk_m,
                                        dal.zeta + 0.25 * dal.dirsek_adet, dal.debi_m3h / 3600.0)
        kayitlar.append(dict(dal=dal, k=max(k, 1e-6), hiz_anma=hiz, lambda_=lam))

    # Newton-Raphson: ortak basınç düşümü δp için Σ sqrt(δp/K_i) = Q_toplam.
    q_toplam = toplam_debi_m3h / 3600.0
    k_eff = 1.0 / sum(1.0 / math.sqrt(k["k"]) for k in kayitlar) ** 2
    delta_p = k_eff * q_toplam ** 2
    for _ in range(60):
        debiler = [math.sqrt(max(delta_p, 1e-9) / k["k"]) for k in kayitlar]
        hata = sum(debiler) - q_toplam
        if abs(hata) < 1e-10:
            break
        turev = sum(1.0 / (2.0 * math.sqrt(max(delta_p, 1e-9) * k["k"])) for k in kayitlar)
        delta_p = max(1e-6, delta_p - hata / max(turev, 1e-12))

    debiler = [math.sqrt(max(delta_p, 1e-9) / k["k"]) for k in kayitlar]
    tasarim_toplam = sum(d["dal"].debi_m3h for d in kayitlar) or toplam_debi_m3h
    olcek = toplam_debi_m3h / tasarim_toplam

    satirlar, en_buyuk_damper = [], 0.0
    for k, q in zip(kayitlar, debiler):
        dal = k["dal"]
        alan = math.pi * (dal.cap_mm / 1000.0) ** 2 / 4.0
        hiz = q / alan
        tasarim_q = dal.debi_m3h / 3600.0 * olcek
        ek_dp = max(0.0, delta_p - k["k"] * tasarim_q ** 2)
        zeta_ek = ek_dp / (0.5 * HAVA_YOGUNLUGU * hiz ** 2) if hiz > 0 else 0.0
        en_buyuk_damper = max(en_buyuk_damper, ek_dp)
        satirlar.append(dict(ad=dal.ad, cap_mm=round(dal.cap_mm, 0),
                             tasarim_debi_m3h=round(dal.debi_m3h * olcek, 0),
                             hesaplanan_debi_m3h=round(q * 3600.0, 0),
                             sapma_yuzde=round((q / tasarim_q - 1.0) * 100.0, 1) if tasarim_q else 0.0,
                             hiz_ms=round(hiz, 2), lambda_=round(k["lambda_"], 4),
                             basinc_kaybi_pa=round(delta_p, 1),
                             gerekli_damper_pa=round(ek_dp, 1),
                             gerekli_zeta=round(zeta_ek, 2)))

    # Fan çalışma noktası: p = a - b·Q  ile  p = K·Q²  kesişimi.
    a = float(fan_kapali_basinc_pa)
    b = (a - float(fan_basinc_pa)) / (fan_debi_m3h / 3600.0) if fan_debi_m3h > 0 else 0.0
    b = max(0.0, b)
    disk = b * b + 4.0 * k_eff * a
    fan_debi = (-b + math.sqrt(max(disk, 0.0))) / (2.0 * k_eff) if k_eff > 0 else 0.0
    calisma_yuzde = (fan_debi / q_toplam * 100.0) if q_toplam else 0.0

    return dict(toplam_debi_m3h=round(toplam_debi_m3h, 0),
                ortak_basinc_kaybi_pa=round(delta_p, 1),
                sistem_katsayisi=round(k_eff, 4), dallar=satirlar,
                fan_calisma_debi_m3h=round(fan_debi * 3600.0, 0),
                fan_calisma_basinc_pa=round(k_eff * fan_debi ** 2, 1),
                fan_tasarim_debi_orani_yuzde=round(calisma_yuzde, 1),
                dengeleme_gerekli=bool(en_buyuk_damper > 5.0),
                en_buyuk_damper_pa=round(en_buyuk_damper, 1),
                uygun=bool(abs(calisma_yuzde - 100.0) <= 10.0),
                notlar=[
                    "Direnç katsayıları anma debisindeki Reynolds sayısıyla hesaplanır.",
                    "Damper kaybı, tasarım debisinde ortak basınç düşümüne eşitleyen ek kayıptır.",
                    "Fan eğrisi iki noktadan doğrusal kabul edilir; üretici eğrisiyle değiştirilmelidir.",
                ])
