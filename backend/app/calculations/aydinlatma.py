"""TS EN 12464-1 aydınlatma hesabı: lümen yöntemi (oda endeksi + bakım faktörü).

Web ve masaüstü aynı hesabı kullanır. Hesap, EN 12464-1'in öngördüğü
"korunmuş aydınlık düzeyi (Ēm)" ve "oda endeksi" yaklaşımına dayanır:

* k   = (L · W) / (h_m · (L + W))            (oda endeksi)
* N   = (E_hedef · A) / (Φ · UF(k, ρ) · MF)  (armatür adedi, yukarı yuvarlanır)
* E_s = (N · Φ · UF · MF) / A                (sağlanan aydınlık düzeyi)

UF (kullanma faktörü) tablosu tipik prizmatik armatür verisidir; gerçek
projede üretici fotometrik dosyasıyla (IES/LDT) değiştirilmelidir. UGR hesabı
bu modülde yapılmaz, hedef değer olarak raporlanır.
"""
from __future__ import annotations

import math

#: EN 12464-1 hedef değerleri: (korunmuş aydınlık düzeyi lx, UGR sınırı, Ra min.)
MAHAL_TIPLERI = {
    "Ofis - genel (yazı okuma)": (500, 19, 80),
    "Ofis - CAD / teknik çizim": (500, 19, 80),
    "Toplantı odası": (500, 19, 80),
    "Derslik / sınıf": (300, 19, 80),
    "Kütüphane - okuma salonu": (500, 19, 80),
    "Koridor / dolaşım alanı": (100, 25, 40),
    "Merdiven": (100, 25, 40),
    "Hastane - hasta odası": (100, 22, 80),
    "Hastane - poliklinik": (500, 19, 80),
    "Ameliyathane": (1000, 19, 90),
    "Restoran / kafe": (200, 22, 80),
    "Mutfak": (500, 22, 80),
    "Market / perakende satış": (300, 22, 80),
    "Endüstri - kaba iş": (200, 25, 80),
    "Endüstri - ince iş": (500, 22, 80),
    "Spor salonu": (300, 22, 80),
    "Kapalı otopark": (75, 25, 40),
    "Depo / arşiv": (100, 25, 60),
}

#: Tipik prizmatik armatür kullanma faktörü tablosu (ρc 0.70 / ρw 0.50 / ρf 0.20).
_K_UF = [(0.6, 0.32), (0.8, 0.39), (1.0, 0.45), (1.25, 0.51), (1.5, 0.55),
         (2.0, 0.61), (2.5, 0.65), (3.0, 0.68), (4.0, 0.72), (5.0, 0.75)]

BAKIM_FAKTORLERI = {
    "Temiz ofis (MF 0.80)": 0.80,
    "Normal ortam (MF 0.70)": 0.70,
    "Kirli / endüstriyel (MF 0.60)": 0.60,
}


def _kullanma_faktoru(oda_endeksi: float, tavan_yansima: float,
                      duvar_yansima: float) -> float:
    """Tipik UF tablosunda oda endeksine göre doğrusal interpolasyon."""
    k = max(_K_UF[0][0], min(_K_UF[-1][0], float(oda_endeksi)))
    if k <= _K_UF[0][0]:
        uf = _K_UF[0][1]
    else:
        uf = _K_UF[-1][1]
        for (k1, u1), (k2, u2) in zip(_K_UF, _K_UF[1:]):
            if k1 <= k <= k2:
                uf = u1 + (u2 - u1) * (k - k1) / (k2 - k1)
                break
    # Yansıma düzeltmesi: tablo 0.70/0.50 kabulüne göre doğrusal sapma.
    duzeltme = 1.0 + 0.45 * (float(tavan_yansima) - 0.70) + 0.25 * (float(duvar_yansima) - 0.50)
    return max(0.25, min(1.20, uf * duzeltme))


def lumen_yontemi(mahal_tipi: str = "Ofis - genel (yazı okuma)", uzunluk_m: float = 6.0,
                  genislik_m: float = 4.0, tavan_yuksekligi_m: float = 3.0,
                  calisma_duzlemi_m: float = 0.8, armatura_isik_akisi_lm: float = 3600.0,
                  armatura_gucu_w: float = 36.0, bakim_faktoru: float = 0.80,
                  tavan_yansima: float = 0.70, duvar_yansima: float = 0.50,
                  zemin_yansima: float = 0.20, armatura_sayisi: int = 0) -> dict:
    """EN 12464-1 lümen yöntemiyle armatür adedi ve sağlanan aydınlık düzeyi."""
    if uzunluk_m <= 0 or genislik_m <= 0:
        raise ValueError("Mahal ölçüleri sıfırdan büyük olmalıdır.")
    if not 0.05 <= bakim_faktoru <= 1.0:
        raise ValueError("Bakım faktörü 0.05-1.00 aralığında olmalıdır.")
    if armatura_isik_akisi_lm <= 0 or armatura_gucu_w <= 0:
        raise ValueError("Armatür ışık akısı ve gücü sıfırdan büyük olmalıdır.")

    hedef, ugr, ra = MAHAL_TIPLERI.get(mahal_tipi, MAHAL_TIPLERI["Ofis - genel (yazı okuma)"])
    alan = float(uzunluk_m) * float(genislik_m)
    h_m = max(0.3, float(tavan_yuksekligi_m) - float(calisma_duzlemi_m))
    oda_endeksi = alan / (h_m * (float(uzunluk_m) + float(genislik_m)))
    uf = _kullanma_faktoru(oda_endeksi, tavan_yansima, duvar_yansima)

    gerekli = hedef * alan / (float(armatura_isik_akisi_lm) * uf * float(bakim_faktoru))
    adet = int(armatura_sayisi) if int(armatura_sayisi) > 0 else max(1, math.ceil(gerekli))
    saglanan = adet * float(armatura_isik_akisi_lm) * uf * float(bakim_faktoru) / alan

    # Yerleşim: armatür eksenleri arası uzaklık ≤ 1.5·h_m olacak şekilde ızgara.
    max_aralik = 1.5 * h_m
    kolon = max(1, math.ceil(float(uzunluk_m) / max_aralik))
    satir = max(1, math.ceil(float(genislik_m) / max_aralik))
    while kolon * satir < adet:
        if float(uzunluk_m) / kolon >= float(genislik_m) / satir:
            kolon += 1
        else:
            satir += 1
    guc_yogunlugu = adet * float(armatura_gucu_w) / alan
    sapma = (saglanan - hedef) / hedef * 100.0

    return dict(mahal_tipi=mahal_tipi, alan_m2=round(alan, 2),
                hedef_aydinlik_lx=hedef, saglanan_aydinlik_lx=round(saglanan, 0),
                hedef_ugr=ugr, hedef_ra=ra, oda_endeksi=round(oda_endeksi, 3),
                kullanma_faktoru=round(uf, 3), bakim_faktoru=float(bakim_faktoru),
                armatura_adet=adet, armatura_isik_akisi_lm=float(armatura_isik_akisi_lm),
                armatura_gucu_w=float(armatura_gucu_w),
                kurulu_guc_w=round(adet * float(armatura_gucu_w), 1),
                guc_yogunlugu_w_m2=round(guc_yogunlugu, 2),
                yerlesim_satir=satir, yerlesim_kolon=kolon,
                aralik_uzunluk_m=round(float(uzunluk_m) / kolon, 2),
                aralik_genislik_m=round(float(genislik_m) / satir, 2),
                sapma_yuzde=round(sapma, 1),
                uygun=bool(saglanan >= hedef),
                ugr_hesaplanmadi=True,
                notlar=[
                    "Aydınlık düzeyi EN 12464-1 korunmuş değer (Ēm) hedefiyle karşılaştırılır.",
                    "UF tipik prizmatik armatür tablosundan alınır; üretici IES/LDT verisiyle doğrulanmalıdır.",
                    "UGR ve duvar aydınlık düzeyleri bu hesapta çözülmez, hedef olarak raporlanır.",
                ])
