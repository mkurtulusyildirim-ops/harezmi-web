# core/engines/yardimci_hesap_motoru.py
"""Masaüstünde yardımcı sınıf olarak duran hesapların web motoru.

Kapsam
------
- Fan akustik / NC değeri
- Kanal sürtünme kaybı (Darcy-Weisbach + malzeme pürüzlülüğü)
- Su borusu basınç kaybı (Hazen-Williams / Darcy-Weisbach)
- NFPA 13 uzak alan sprinkler hidroliği (basitleştirilmiş)
- ASHRAE 62.1 Rp/Ra taze hava debisi

Tüm yöntemler UI'dan bağımsızdır; registry üzerinden HTTP'ye açılır.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List

from core.services.acoustic_calculator import AcousticCalculator
from core.services.duct_friction_calculator import DuctFrictionCalculator
from core.services.fire_hydraulic_calculator import FireHydraulicCalculator
from core.services.water_pipe_calculator import WaterPipeCalculator


CFM_TO_M3H = 1.69901082
FT2_TO_M2 = 0.09290304


class YardimciHesapMotoru:
    """Bağımsız yardımcı hesap modülleri."""

    def __init__(self) -> None:
        self.acoustic = AcousticCalculator()
        self.duct = DuctFrictionCalculator()
        self.water = WaterPipeCalculator()
        self.fire = FireHydraulicCalculator()

    def fan_akustik_hesapla(
        self,
        fan_gucu_kw: float = 1.5,
        basinc_pa: float = 500.0,
        debi_m3h: float = 5000.0,
        fan_tipi: str = "Radyal",
        hedef_dba: float = 45.0,
        susturucu_kaybi_db_m: float = 1.5,
    ) -> Dict[str, Any]:
        """Fan gürültü gücü seviyesi, NC değeri ve susturucu ihtiyacı."""
        if debi_m3h <= 0 or basinc_pa <= 0:
            raise ValueError("Fan debisi ve basıncı pozitif olmalıdır.")
        if fan_gucu_kw <= 0:
            raise ValueError("Fan gücü pozitif olmalıdır.")
        if susturucu_kaybi_db_m <= 0:
            raise ValueError("Susturucu kaybı pozitif olmalıdır.")

        lw_dba = self.acoustic.fan_gurultu_seviyesi(
            fan_gucu_kw=fan_gucu_kw, basinc_pa=basinc_pa,
            debi_m3h=debi_m3h, tip=fan_tipi,
        )
        nc = self.acoustic.nc_degeri(lw_dba)
        fark = max(0.0, lw_dba - hedef_dba)
        susturucu_m = fark / susturucu_kaybi_db_m if fark > 0 else 0.0
        oneri = self.acoustic.kanal_susturucu_ihtiyaci(lw_dba, hedef_dba)

        uyarilar: List[str] = []
        if fark > 10.0:
            uyarilar.append("10 dB'den fazla düşüş gerekli; yüksek kayıplı susturucu veya fan değişimi değerlendirilmeli.")
        if nc > 40.0:
            uyarilar.append(f"NC {nc:.1f} > 40; mahal tipine göre akustik tasarım gerekir.")

        return {
            "fan_tipi": fan_tipi,
            "fan_gucu_kw": round(fan_gucu_kw, 4),
            "basinc_pa": round(basinc_pa, 2),
            "debi_m3h": round(debi_m3h, 2),
            "lw_dba": round(lw_dba, 2),
            "nc": round(nc, 2),
            "hedef_dba": round(hedef_dba, 2),
            "gerekli_dusum_db": round(fark, 2),
            "susturucu_kaybi_db_m": round(susturucu_kaybi_db_m, 2),
            "gerekli_susturucu_m": round(susturucu_m, 2),
            "oneri": oneri,
            "uygun": lw_dba <= hedef_dba,
            "uyarilar": uyarilar,
            "standart": "ASHRAE Handbook HVAC Systems and Equipment Ch.48 (yaklaşım)",
        }

    def kanal_surtunme_hesapla(
        self,
        debi_m3h: float = 2000.0,
        cap_mm: float = 400.0,
        uzunluk_m: float = 30.0,
        malzeme: str = "galvaniz",
        epsilon_m: float = 0.0,
        hedef_hiz_ms: float = 6.0,
    ) -> Dict[str, Any]:
        """Tek kanal segmenti için Darcy-Weisbach basınç kaybı."""
        if debi_m3h <= 0 or uzunluk_m <= 0:
            raise ValueError("Debi ve uzunluk pozitif olmalıdır.")
        if hedef_hiz_ms <= 0:
            raise ValueError("Hedef hız pozitif olmalıdır.")

        cap_otomatik = cap_mm <= 0
        if cap_otomatik:
            alan = (debi_m3h / 3600.0) / hedef_hiz_ms
            cap_mm = math.sqrt(4.0 * alan / math.pi) * 1000.0

        cap_m = cap_mm / 1000.0
        alan_m2 = math.pi * cap_m ** 2 / 4.0
        hiz_ms = (debi_m3h / 3600.0) / alan_m2 if alan_m2 > 0 else 0.0
        eps = epsilon_m if epsilon_m > 0 else self.duct.malzeme_epsilon(malzeme)
        sonuc = self.duct.darcy_weisbach(hiz_ms, cap_m, uzunluk_m, epsilon_m=eps)

        uyarilar: List[str] = []
        if hiz_ms > 8.0:
            uyarilar.append(f"Hız {hiz_ms:.2f} m/s > 8 m/s; ses ve aşınma riski.")
        if sonuc["birim_kayip_pa_m"] > 1.5:
            uyarilar.append("Birim kayıp 1.5 Pa/m üzerinde; kanal kesiti büyütülmeli.")

        return {
            "debi_m3h": round(debi_m3h, 2),
            "cap_mm": round(cap_mm, 1),
            "cap_otomatik": cap_otomatik,
            "uzunluk_m": round(uzunluk_m, 2),
            "malzeme": malzeme,
            "epsilon_m": round(eps, 8),
            "alan_m2": round(alan_m2, 6),
            "hiz_ms": round(hiz_ms, 3),
            "reynolds": round(sonuc["reynolds"], 1),
            "surtunme_katsayisi": round(sonuc["surtunme_katsayisi"], 6),
            "basinc_kaybi_pa": round(sonuc["basinc_kaybi_pa"], 2),
            "basinc_kaybi_mmss": round(sonuc["basinc_kaybi_pa"] / 9.80665, 2),
            "birim_kayip_pa_m": round(sonuc["birim_kayip_pa_m"], 4),
            "uyarilar": uyarilar,
            "standart": "ASHRAE Fundamentals Ch.21 / Darcy-Weisbach",
        }


    def su_boru_kaybi_hesapla(
        self,
        debi_lpm: float = 100.0,
        cap_mm: float = 50.0,
        uzunluk_m: float = 30.0,
        malzeme: str = "Yeni Çelik",
        c_katsayisi: float = 0.0,
        yontem: str = "hazen_williams",
        hedef_hiz_ms: float = 1.5,
    ) -> Dict[str, Any]:
        """Su borusu basınç kaybı; Hazen-Williams veya Darcy-Weisbach."""
        if debi_lpm <= 0 or cap_mm <= 0 or uzunluk_m <= 0:
            raise ValueError("Debi, çap ve uzunluk pozitif olmalıdır.")
        if hedef_hiz_ms <= 0:
            raise ValueError("Hedef hız pozitif olmalıdır.")

        c = c_katsayisi if c_katsayisi > 0 else self.water.c_values.get(malzeme, 130.0)
        if yontem == "darcy_weisbach":
            kayip_bar = self.water.darcy_weisbach_water(debi_lpm, cap_mm, uzunluk_m)
        else:
            kayip_bar = self.water.hazen_williams(debi_lpm, cap_mm, uzunluk_m, c=c)

        cap_m = cap_mm / 1000.0
        alan_m2 = math.pi * cap_m ** 2 / 4.0
        hiz_ms = (debi_lpm / 60000.0) / alan_m2 if alan_m2 > 0 else 0.0
        cap_onerisi_mm = self.water.cap_sec(debi_lpm, hiz_hedef=hedef_hiz_ms)

        uyarilar: List[str] = []
        if hiz_ms > 2.0:
            uyarilar.append(f"Su hızı {hiz_ms:.2f} m/s > 2 m/s; ses/erozyon riski.")
        if cap_onerisi_mm > cap_mm * 1.05:
            uyarilar.append(f"Önerilen çap {cap_onerisi_mm:.1f} mm, mevcut çaptan büyük.")

        return {
            "debi_lpm": round(debi_lpm, 2),
            "debi_m3h": round(debi_lpm * 0.06, 2),
            "cap_mm": round(cap_mm, 2),
            "uzunluk_m": round(uzunluk_m, 2),
            "malzeme": malzeme,
            "yontem": yontem,
            "c_katsayisi": round(c, 1),
            "hiz_ms": round(hiz_ms, 3),
            "basinc_kaybi_bar": round(kayip_bar, 5),
            "basinc_kaybi_kpa": round(kayip_bar * 100.0, 3),
            "basinc_kaybi_mss": round(kayip_bar * 10.2, 3),
            "onerilen_cap_mm": round(cap_onerisi_mm, 1),
            "uyarilar": uyarilar,
            "standart": "Hazen-Williams / Darcy-Weisbach",
        }


    def sprinkler_uzak_alan_hesapla(
        self,
        sprinkler_adet: int = 6,
        k_faktoru: float = 80.0,
        basinc_bar: float = 0.5,
        boru_cap_mm: float = 50.0,
        boru_uzunluk_m: float = 30.0,
        c_katsayisi: float = 120.0,
        minimum_basinc_bar: float = 0.5,
    ) -> Dict[str, Any]:
        """NFPA 13 uzak alan için basitleştirilmiş debi ve sürtünme hesabı."""
        if sprinkler_adet <= 0 or k_faktoru <= 0 or basinc_bar <= 0:
            raise ValueError("Sprinkler adedi, K faktörü ve basınç pozitif olmalıdır.")
        if boru_cap_mm <= 0 or boru_uzunluk_m <= 0:
            raise ValueError("Boru çapı ve uzunluğu pozitif olmalıdır.")

        sprinkler_debi_lpm = k_faktoru * math.sqrt(basinc_bar)
        toplam_debi_lpm = sprinkler_debi_lpm * sprinkler_adet
        basinc_kaybi_bar = self.fire.pipe_headloss_remote(
            toplam_debi_lpm, boru_cap_mm, boru_uzunluk_m, c=c_katsayisi
        )
        toplam_ihtiyac_bar = max(basinc_bar, minimum_basinc_bar) + basinc_kaybi_bar

        cap_m = boru_cap_mm / 1000.0
        alan_m2 = math.pi * cap_m ** 2 / 4.0
        hiz_ms = (toplam_debi_lpm / 60000.0) / alan_m2 if alan_m2 > 0 else 0.0

        uyarilar: List[str] = []
        if hiz_ms > 6.0:
            uyarilar.append(f"Boru hızı {hiz_ms:.2f} m/s > 6 m/s; çap büyütülmeli.")
        uyarilar.append("Basitleştirilmiş uzak alan hesabıdır; dengelenmiş ağ analizi yerine geçmez.")

        return {
            "sprinkler_adet": int(sprinkler_adet),
            "k_faktoru": round(k_faktoru, 2),
            "sprinkler_basinc_bar": round(basinc_bar, 3),
            "sprinkler_debi_lpm": round(sprinkler_debi_lpm, 2),
            "toplam_debi_lpm": round(toplam_debi_lpm, 2),
            "toplam_debi_m3h": round(toplam_debi_lpm * 0.06, 2),
            "boru_cap_mm": round(boru_cap_mm, 2),
            "boru_uzunluk_m": round(boru_uzunluk_m, 2),
            "c_katsayisi": round(c_katsayisi, 1),
            "boru_hizi_ms": round(hiz_ms, 3),
            "basinc_kaybi_bar": round(basinc_kaybi_bar, 5),
            "minimum_basinc_bar": round(minimum_basinc_bar, 3),
            "toplam_ihtiyac_bar": round(toplam_ihtiyac_bar, 5),
            "uyarilar": uyarilar,
            "standart": "NFPA 13 (basitleştirilmiş uzak alan)",
        }


    def ashrae_62_1_taze_hava(
        self,
        mahal_tipi: str = "Ofis (Genel Açık Ofis)",
        kisi_sayisi: int = 20,
        alan_m2: float = 200.0,
        Rp_cfm: float = 0.0,
        Ra_cfm_ft2: float = 0.0,
    ) -> Dict[str, Any]:
        """ASHRAE 62.1-2019 Tablo 6-1 Rp/Ra ile taze hava debisi."""
        if kisi_sayisi < 0 or alan_m2 < 0:
            raise ValueError("Kişi sayısı ve alan negatif olamaz.")

        from data.references.ashrae_veritabani import ASHRAE_62_1

        tablo = ASHRAE_62_1.get(mahal_tipi)
        manuel = Rp_cfm > 0 or Ra_cfm_ft2 > 0
        if manuel:
            rp = Rp_cfm if Rp_cfm > 0 else 0.0
            ra = Ra_cfm_ft2 if Ra_cfm_ft2 > 0 else 0.0
        elif tablo:
            rp = float(tablo["Rp_cfm"])
            ra = float(tablo["Ra_cfm_ft2"])
        else:
            raise ValueError(f"ASHRAE 62.1 tablosunda mahal türü bulunamadı: {mahal_tipi}")

        alan_ft2 = alan_m2 / FT2_TO_M2
        debi_cfm = rp * kisi_sayisi + ra * alan_ft2
        debi_m3h = debi_cfm * CFM_TO_M3H
        debi_ls = debi_m3h / 3.6

        return {
            "mahal_tipi": mahal_tipi,
            "kisi_sayisi": int(kisi_sayisi),
            "alan_m2": round(alan_m2, 2),
            "Rp_cfm_kisi": round(rp, 3),
            "Ra_cfm_ft2": round(ra, 3),
            "manuel_katsayi": manuel,
            "debi_kisi_cfm": round(rp * kisi_sayisi, 2),
            "debi_alan_cfm": round(ra * alan_ft2, 2),
            "debi_cfm": round(debi_cfm, 2),
            "debi_m3h": round(debi_m3h, 2),
            "debi_ls": round(debi_ls, 2),
            "standart": "ASHRAE 62.1-2019 Tablo 6-1",
        }

