# data/references/isitma_katalog.py
"""
Isitma tesisati katalogu - DN bazli zeta, cihaz basinc kayiplari,
boru ic caplari ve hiz limitleri.

Kaynaklar:
    - TS 1252 (Isitma tesisati projelendirme kurallari)
    - EN 12828 (Sulu isitma sistemleri tasarimi)
    - DIN 2440 / TS EN 10255 (Celik boru olculeri)
    - ASHRAE Handbook (HVAC Systems and Equipment)
    - Saha uygulamasi (Excel tablolari)

Mimari:
    Bu dosya SADECE VERI icerir. Hesap yapmaz. UI import etmez.

Kullanim:
    from data.references.isitma_katalog import (
        BORU_IC_CAPLARI, ZETA_DN_TABLOSU, CIHAZ_BASINC_DEFAULT,
        HIZ_LIMITLERI, AKISKAN_OZELLIKLERI, RApor_BASLIK
    )
"""

from __future__ import annotations

from typing import Dict, List, Optional


# =====================================================================
#  RAPOR BASLIGI
# =====================================================================
RAPOR_BASLIK: str = "ISITMA TESİSATI BORU HESAP RAPORU"
RAPOR_ALTBASLIK: str = "TS 1252 / EN 12828 / ASHRAE Handbook"


# =====================================================================
#  DN LISTESI VE BORU IC CAPLARI (mm)
# =====================================================================
# Kaynak: DIN 2440 / TS EN 10255 - Celik boru (sicak su/istma)
# Not: Ic cap nominal degil, gercek ici captir.
#      Farkli malzemeler icin de deger verilir (PEX, PP-R, Bakir).
# =====================================================================
BORU_IC_CAPLARI: Dict[str, Dict[int, float]] = {
    # DN : ic_cap_mm
    "Çelik (S235)": {
        15:  16.0,
        20:  21.0,
        25:  27.0,
        32:  35.0,
        40:  41.0,
        50:  53.0,
        65:  68.0,
        80:  80.5,
        100: 105.5,
        125: 130.0,
        150: 155.5,
        200: 206.0,
        250: 258.0,
        300: 310.0,
    },
    "Bakır": {
        15:  13.0,
        20:  16.0,
        25:  20.0,
        32:  26.0,
        40:  32.0,
        50:  40.0,
        65:  51.0,
        80:  63.0,
        100: 79.0,
        125: 98.0,
        150: 118.0,
    },
    "PEX": {
        15:  12.0,
        20:  16.0,
        25:  20.0,
        32:  26.0,
        40:  32.0,
        50:  40.0,
        65:  50.0,
        80:  63.0,
    },
    "PP-R": {
        15:  13.2,
        20:  16.6,
        25:  21.2,
        32:  26.2,
        40:  32.6,
        50:  40.9,
        65:  51.4,
        80:  63.3,
    },
}

# DN standard listesi
DN_LISTESI: List[int] = [
    15, 20, 25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300
]


def boru_ic_cap(dn: int, malzeme: str = "Çelik (S235)") -> Optional[float]:
    """DN + malzemeye gore ic cap (mm)."""
    tablo = BORU_IC_CAPLARI.get(malzeme)
    if not tablo:
        tablo = BORU_IC_CAPLARI["Çelik (S235)"]
    return tablo.get(dn)


# =====================================================================
#  ZETA TABLOSU (DN BAZLI)
# =====================================================================
# Kaynak: Saha uygulamasi (kullanicinin Excel tablosu) +
#         ASHRAE Handbook + TS 1252
# Not: Degerler DN'e gore DEGISIR. Sabit zeta kullanilmaz.
#
# Terimler:
#   - Deve Boyu    : Deve boyu / dilatasyon dirsek
#   - Dirsek       : 90 derece standart dirsek
#   - Şiber Vana   : Sürgülü vana (gate valve)
#   - Kosva Vana   : Egik oturmali vana (angle valve) - "Kolon V.Eğ"
#   - Kolon V.Düz  : Duz gecis vanasi (duz kuresel/kelebek) - "Kolon V.Düz"
#   - Rady. V.Düz  : Radyator vanasi duz
#   - Rady. V.Eğ   : Radyator vanasi egik
#   - Çek Valf     : Cek valf
#   - Küresel Vana : Ball valve
# =====================================================================
ZETA_DN_TABLOSU: Dict[str, Dict[int, float]] = {
    "Deve Boyu": {
        15: 1.5, 20: 1.1, 25: 0.9, 32: 0.5, 40: 0.4, 50: 0.5,
        65: 0.5, 80: 0.5, 100: 0.5, 125: 0.5, 150: 0.5,
    },
    "Dirsek": {
        15: 2.0, 20: 1.7, 25: 1.3, 32: 1.1, 40: 1.0, 50: 0.6,
        65: 0.6, 80: 0.6, 100: 0.6, 125: 0.6, 150: 0.6,
    },
    "Şiber Vana": {
        15: 1.1, 20: 0.6, 25: 0.5, 32: 0.4, 40: 0.3, 50: 0.3,
        65: 0.3, 80: 0.3, 100: 0.3, 125: 0.3, 150: 0.3,
    },
    "Kosva Vana": {  # "Kolon V.Eğ"
        15: 3.0, 20: 3.0, 25: 3.0, 32: 2.5, 40: 2.5, 50: 2.0,
        65: 2.0, 80: 2.0, 100: 2.0, 125: 2.0, 150: 2.0,
    },
    "Kolon V.Düz": {  # Duz gecis vanasi
        15: 17.0, 20: 13.0, 25: 12.0, 32: 10.0, 40: 8.0, 50: 7.0,
        65: 6.0, 80: 5.0, 100: 4.5, 125: 4.0, 150: 3.5,
    },
    "Rady. V.Düz": {
        15: 8.5, 20: 6.0, 25: 6.0, 32: 5.0, 40: 4.0, 50: 3.0,
        65: 3.0, 80: 3.0, 100: 2.5, 125: 2.5, 150: 2.5,
    },
    "Rady. V.Eğ": {
        15: 5.0, 20: 3.0, 25: 2.0, 32: 2.0, 40: 2.0, 50: 2.0,
        65: 2.0, 80: 2.0, 100: 2.0, 125: 2.0, 150: 2.0,
    },
    "Çek Valf": {
        15: 7.7, 20: 7.7, 25: 4.3, 32: 4.3, 40: 4.3, 50: 3.8,
        65: 3.8, 80: 3.8, 100: 3.5, 125: 3.5, 150: 3.5,
    },
    "Küresel Vana": {  # Ball valve
        15: 1.1, 20: 0.5, 25: 0.5, 32: 0.4, 40: 0.3, 50: 0.3,
        65: 0.3, 80: 0.3, 100: 0.3, 125: 0.3, 150: 0.3,
    },
    "Kelebek Vana": {
        50: 0.6, 65: 0.5, 80: 0.4, 100: 0.3, 125: 0.3, 150: 0.3,
        200: 0.3, 250: 0.3, 300: 0.3,
    },
    "Pislik Tutucu": {
        15: 2.5, 20: 2.5, 25: 2.5, 32: 2.5, 40: 2.5, 50: 2.5,
        65: 2.5, 80: 2.5, 100: 2.5, 125: 2.5, 150: 2.5,
    },
    "Balans Vanası": {
        15: 6.0, 20: 6.0, 25: 6.0, 32: 5.0, 40: 5.0, 50: 4.5,
        65: 4.5, 80: 4.0, 100: 4.0, 125: 4.0, 150: 4.0,
    },
    "Termostatik Vana": {
        15: 2.5, 20: 2.5, 25: 2.5, 32: 2.5, 40: 2.5, 50: 2.5,
    },
    "Radyatör Giriş-Çıkış": {
        15: 1.5, 20: 1.5, 25: 1.5, 32: 1.5, 40: 1.5, 50: 1.5,
    },
    # Kisayol kodlari (dialog ile uyumlu)
    "D": "Dirsek",       # 90 derece dirsek
    "D45": "Dirsek",     # 45 derece (yakin)
    "T": "Kolon V.Düz",  # Te (yandan sapa)
    "TD": "Deve Boyu",   # Te duz gecis
    "V": "Küresel Vana",
    "K": "Kelebek Vana",
    "B": "Balans Vanası",
    "P": "Pislik Tutucu",
    "C": "Çek Valf",
    "TV": "Termostatik Vana",
    "R": "Radyatör Giriş-Çıkış",
    "KO": "Kosva Vana",  # Kolon Egik (Kosva)
    "KD": "Kolon V.Düz", # Kolon Duz
}


def zeta_degeri(kod: str, dn: int) -> float:
    """
    Kod + DN icin zeta degeri.
    
    kod : 'D', 'V', 'K', ... (kisa kod)
    dn  : nominal cap (mm)
    """
    # Once kisa koddan uzun isme
    uzun_isim = ZETA_DN_TABLOSU.get(kod, kod)
    if not isinstance(uzun_isim, str):
        return 0.0
    # Uzun isimden DN tablosuna
    tablo = ZETA_DN_TABLOSU.get(uzun_isim)
    if not isinstance(tablo, dict):
        return 0.0
    # En yakin DN'yi bul
    if dn in tablo:
        return float(tablo[dn])
    mevcut_dn = sorted(tablo.keys())
    if not mevcut_dn:
        return 0.0
    en_yakin = min(mevcut_dn, key=lambda x: abs(x - dn))
    return float(tablo[en_yakin])


# =====================================================================
#  CIHAZ BASINC KAYIPLARI (kPa) - DEFAULT
# =====================================================================
# Kaynak: Uretici kataloglari + TS 1252 + saha degerleri
# Not: Kullanici override edebilir. Default deger sadece baslangictir.
# =====================================================================
CIHAZ_BASINC_DEFAULT: Dict[str, float] = {
    "Kazan":               30.0,
    "AHU Serpantin":       30.0,
    "FCU Serpantin":       20.0,
    "Boyler":              20.0,
    "Kontrol Vanası":      10.0,
    "Balans Vanası":       10.0,
    "Pislik Tutucu":       10.0,
    "Kalorimetre":         10.0,
    "Kollektör":            5.0,
    "Isı Değiştirici":     25.0,
    "Radyatör":             2.0,
    "Fan-Coil":            15.0,
    "Klima Santrali":      30.0,
    "Vrv İç Ünite":         5.0,
    "Vrv Dış Ünite":       10.0,
}


def cihaz_basinc_oner(cihaz_adi: str) -> float:
    """Cihaz adina gore default basinc kaybi (kPa)."""
    for anahtar, deger in CIHAZ_BASINC_DEFAULT.items():
        if anahtar.lower() in cihaz_adi.lower():
            return deger
    return 10.0  # varsayilan


# =====================================================================
#  HIZ LIMITLERI (m/s)
# =====================================================================
# Kaynak: TS 1252 / EN 12828 / ASHRAE
# Not: Kullanicinin Excel'inde de benzer degerler var.
# =====================================================================
HIZ_LIMITLERI: Dict[str, Dict[str, float]] = {
    "isitma": {
        "bransman_min":  0.2,
        "bransman_max":  0.3,
        "kucuk_hat_max": 1.0,   # 2" capa kadar
        "buyuk_hat_max": 1.6,   # 2" capa kadar buyuk
        "genel_max":     1.6,
        "tavsiye":       1.5,
    },
    "sogutma": {
        "bransman_min":  0.2,
        "bransman_max":  0.3,
        "kucuk_hat_max": 1.2,
        "buyuk_hat_max": 2.5,
        "genel_max":     2.5,
        "tavsiye":       1.8,
    },
    "sicak_su": {
        "bransman_min":  0.5,
        "bransman_max":  0.8,
        "genel_max":     1.5,
        "tavsiye":       1.2,
    },
    "yagmurlama": {
        "genel_max":     5.0,
        "tavsiye":       4.0,
    },
}


# =====================================================================
#  BIRIM DONUSUMLERI (Yuk birimi)
# =====================================================================
# Kullanicinin girdigi birimleri kW'a cevirmek icin.
# =====================================================================
BIRIM_DONUSUM_KW: Dict[str, float] = {
    "kW":      1.0,
    "W":       0.001,
    "kcal/h":  0.001163,  # 1 kcal/h = 0.001163 kW
    "BTU/h":   0.000293,  # 1 BTU/h = 0.000293 kW
}


def birim_kw_cevir(deger: float, birim: str) -> float:
    """Verilen birimi kW'a cevir."""
    return deger * BIRIM_DONUSUM_KW.get(birim, 1.0)


# =====================================================================
#  BORU MALZEMESI - PURUZLULUK (mm)
# =====================================================================
# Ic puruzluluk degerleri (mm) - Darcy-Weisbach icin.
# =====================================================================
PURUZLULUK_MM: Dict[str, float] = {
    "Çelik (S235)":       0.045,
    "Paslanmaz Çelik":    0.015,
    "Bakır":              0.0015,
    "PEX":                0.007,
    "PP-R":               0.007,
    "PVC":                0.005,
    "Döküm":              0.26,
}


# =====================================================================
#  AKISKAN OZELLIKLERI
# =====================================================================
# Su icin sicakliga gore yogunluk, ozgul isi, kinematik viskozite.
# =====================================================================
AKISKAN_OZELLIKLERI: Dict[str, Dict[str, float]] = {
    "Su (80°C)": {"rho": 971.8, "cp": 4197.0, "nu": 0.365e-6},
    "Su (70°C)": {"rho": 977.8, "cp": 4187.0, "nu": 0.413e-6},
    "Su (60°C)": {"rho": 983.2, "cp": 4185.0, "nu": 0.475e-6},
    "Su (50°C)": {"rho": 988.1, "cp": 4181.0, "nu": 0.556e-6},
    "Su (40°C)": {"rho": 992.2, "cp": 4179.0, "nu": 0.658e-6},
    "Su (30°C)": {"rho": 995.7, "cp": 4178.0, "nu": 0.801e-6},
    "Su (20°C)": {"rho": 998.2, "cp": 4182.0, "nu": 1.004e-6},
    "Su (10°C)": {"rho": 999.7, "cp": 4192.0, "nu": 1.306e-6},
}


# =====================================================================
#  ARMUTUR KODLARI - DIALOG ICIN
# =====================================================================
# Dialog'da gosterilecek armatür/fitting listesi.
# =====================================================================
ARMATUR_KODLARI: Dict[str, str] = {
    "90° Dirsek (D)":                     "D",
    "45° Dirsek (D45)":                   "D45",
    "Te - Yandan Sapa (T)":               "T",
    "Te - Düz Geçiş (TD)":                "TD",
    "Küre Vana (V)":                      "V",
    "Kelebek Vana (K)":                   "K",
    "Kosva Vana - Kolon Eğik (KO)":       "KO",
    "Kolon Düz Vana (KD)":                "KD",
    "Balans Valfi (B)":                   "B",
    "Pislik Tutucu / Filtre (P)":         "P",
    "Çekvalf (C)":                        "C",
    "Termostatik Vana (TV)":              "TV",
    "Cihaz / Substation Giriş-Çıkış (R)": "R",
}


# =====================================================================
#  YARDIMCI FONKSIYONLAR
# =====================================================================
def ozet() -> str:
    """Katalog ozeti."""
    satirlar = [
        "=" * 60,
        "ISITMA KATALOGU - OZET",
        "=" * 60,
        f"Boru malzeme sayisi     : {len(BORU_IC_CAPLARI)}",
        f"DN sayisi (celik)       : {len(BORU_IC_CAPLARI['Çelik (S235)'])}",
        f"Zeta tablosu grup       : {len(ZETA_DN_TABLOSU)}",
        f"Cihaz default sayisi    : {len(CIHAZ_BASINC_DEFAULT)}",
        f"Hiz limit grubu         : {len(HIZ_LIMITLERI)}",
        f"Akiskan ozelligi        : {len(AKISKAN_OZELLIKLERI)}",
        f"Armatur kodu            : {len(ARMATUR_KODLARI)}",
        f"Rapor baslik            : {RAPOR_BASLIK}",
        "=" * 60,
    ]
    return "\n".join(satirlar)


# =====================================================================
#  TEST
# =====================================================================
if __name__ == "__main__":
    print(ozet())
    print()
    print("Ornek sorgular:")
    print(f"  DN 25 celik ic cap        : {boru_ic_cap(25, 'Çelik (S235)')} mm")
    print(f"  DN 25 PEX ic cap          : {boru_ic_cap(25, 'PEX')} mm")
    print(f"  Zeta - Dirsek DN 25       : {zeta_degeri('D', 25)}")
    print(f"  Zeta - Küresel DN 25      : {zeta_degeri('V', 25)}")
    print(f"  Zeta - Kosva DN 32        : {zeta_degeri('KO', 32)}")
    print(f"  Cihaz - Kazan default     : {cihaz_basinc_oner('Kazan')} kPa")
    print(f"  Cihaz - Fan-Coil default  : {cihaz_basinc_oner('Fan-Coil')} kPa")
    print(f"  86000 kcal/h -> kW        : {birim_kw_cevir(86000, 'kcal/h'):.2f} kW")