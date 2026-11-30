# core/engines/havalandirma_motoru.py
"""
Havalandırma kanal sistemi hesap motoru.

Girdi : KanalSistemi (core.models.havalandirma)
Çıktı : HesapSonucu  (core.models.havalandirma)

Hesap adımları
--------------
1. Her segment için:
   - Hız (debi / kesit alanı)
   - Eşdeğer çap (De)
   - Sürtünme kaybı (Darcy-Weisbach — DuctFrictionCalculator varsa onunla,
     yoksa fallback formülle)
   - Fitting kayıpları (ζ × ρv²/2, aspect ratio düzeltmeli)
   - Menfez kaybı (varsa)
   - Fleks bağlantı kaybı (varsa)
2. Global cihazların toplamı
3. Emniyet faktörü uygula
4. Fan debisi + gücü
5. Hız uyarıları topla

Bu modül UI'dan ve Qt'den bağımsızdır — CLI'da, testte, sunucuda çalışır.
"""

from __future__ import annotations

import logging
import math
from typing import Optional, Dict, List, Any

from core.models.havalandirma import (
    KanalSistemi,
    KanalSegmenti,
    KesitTipi,
    HesapSonucu,
    Fitting,
)

logger = logging.getLogger(__name__)

# =====================================================================
#  KANAL HESABI SABITLERI (UI'dan tasindi)
# =====================================================================
FITTINGS_KAYIP: Dict[str, Dict[str, float]] = {
    "Dirsek 90° (R/D=1)":   {"Yuvarlak": 0.30, "Dikdörtgen": 0.45, "Oval": 0.35},
    "Dirsek 90° (R/D=1.5)": {"Yuvarlak": 0.20, "Dikdörtgen": 0.30, "Oval": 0.25},
    "Dirsek 90° (R/D=0.5)": {"Yuvarlak": 0.60, "Dikdörtgen": 0.80, "Oval": 0.70},
    "Dirsek 45° (R/D=1)":   {"Yuvarlak": 0.15, "Dikdörtgen": 0.20, "Oval": 0.18},
    "T-Bağlantı (geçiş)":   {"Yuvarlak": 0.30, "Dikdörtgen": 0.40, "Oval": 0.35},
    "T-Bağlantı (dal)":     {"Yuvarlak": 0.80, "Dikdörtgen": 1.00, "Oval": 0.90},
    "Redüksiyon (D1/D2=2)": {"Yuvarlak": 0.20, "Dikdörtgen": 0.25, "Oval": 0.22},
    "Difüzör (genişleme)":  {"Yuvarlak": 0.40, "Dikdörtgen": 0.50, "Oval": 0.45},
    "Damper (açık)":        {"Yuvarlak": 0.20, "Dikdörtgen": 0.25, "Oval": 0.22},
    "Yangın Damperi":       {"Yuvarlak": 0.25, "Dikdörtgen": 0.30, "Oval": 0.28},
    "Susturucu":            {"Yuvarlak": 0.50, "Dikdörtgen": 0.60, "Oval": 0.55},
    "Dönüş (U-dönüş)":      {"Yuvarlak": 0.70, "Dikdörtgen": 0.90, "Oval": 0.80}
}

ASPECT_RATIO_CORRECTION = [
    (1.0, 1.5, 1.0), (1.5, 2.5, 1.15),
    (2.5, 4.0, 1.35), (4.0, float('inf'), 1.5)
]

# Masaüstü sığınak modülleriyle aynı filtre basınç kaybı referansları.
FILTRE_KAYIP: Dict[str, float] = {
    "G4 (Kaba)": 30.0,
    "F7 (Orta)": 80.0,
    "F9 (İnce)": 180.0,
    "Aktif Karbon": 120.0,
    "HEPA H13": 350.0,
    "HEPA H14": 450.0,
}




# =====================================================================
#  SÜRTÜNME HESABI (DuctFrictionCalculator opsiyonel)
# =====================================================================
try:
    from core.services.duct_friction_calculator import DuctFrictionCalculator
    _DUCT_CALC_AVAILABLE = True
except ImportError:
    DuctFrictionCalculator = None
    _DUCT_CALC_AVAILABLE = False


# =====================================================================
#  MOTOR
# =====================================================================
class HavalandirmaMotoru:
    """
    Havalandırma kanal sisteminin basınç kaybı hesabı.

    Kullanım
    --------
    >>> motor = HavalandirmaMotoru()
    >>> sonuc = motor.hesapla(sistem)
    >>> print(sonuc.toplam_emniyetli_pa)
    """


    # =====================================================================
    #  TEK BOLUM HESABI (UI'dan tasindi)
    # =====================================================================
    def tek_bolum_hesapla(
        self,
        bolum: dict,
        sekil: str,
        hedef_hiz: float,
        ebat_orani: str,
    ) -> dict:
        """
        Tek bir bolumu yeniden hesaplar (hiz, surtunme, fitting kaybi).
        
        UI'dan bagimsiz saf hesap. Girdiler:
          - bolum: dict (bolum['debi'], bolum['mod'], bolum['uzunluk'], ...)
          - sekil: "Yuvarlak" | "Dikdörtgen" | "Oval"
          - hedef_hiz: m/s (hiz modunda kullanilir)
          - ebat_orani: "1:1" | "1:2" | "1:3" | "1:4" gibi
        
        Donus: guncellenmis bolum dict'i (hesap_hiz, hesap_kesit, deltaP_surt,
               deltaP_fit alanlari doldurulmus)
        """
        try:
            Q_m3s = bolum['debi'] / 3600
            standart_ebatlar = [100, 150, 200, 250, 300, 350, 400, 450, 500, 600, 700, 800, 900, 1000]
            standart_caplar = [80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000]

            if bolum['mod'] == "hiz":
                v_tasarim = float(hedef_hiz if hedef_hiz else 6.0)
                A_req = Q_m3s / v_tasarim
                if sekil == "Dikdörtgen":
                    oran_carpan = 2.0
                    if "1:1" in ebat_orani:
                        oran_carpan = 1.0
                    elif "1:3" in ebat_orani:
                        oran_carpan = 3.0
                    elif "1:4" in ebat_orani:
                        oran_carpan = 4.0
                    h_req_m = math.sqrt(A_req / oran_carpan)
                    h_req_mm = h_req_m * 1000
                    h_sec_mm = min([e for e in standart_ebatlar if e >= h_req_mm], default=300)
                    w_sec_mm = h_sec_mm * oran_carpan
                    bolum['genislik'] = w_sec_mm
                    bolum['yukseklik'] = h_sec_mm
                    bolum['cap'] = None
                    A_gercek = (w_sec_mm / 1000) * (h_sec_mm / 1000)
                    bolum['hesap_hiz'] = Q_m3s / A_gercek
                    bolum['hesap_kesit'] = f"{w_sec_mm:.0f}x{h_sec_mm:.0f} mm"
                    De = 1.3 * (A_gercek ** 0.625) / (((w_sec_mm + h_sec_mm) / 1000) ** 0.25)
                else:
                    D = math.sqrt(4 * A_req / math.pi)
                    D_sec = min([c for c in standart_caplar if c >= D * 1000], default=315)
                    bolum['cap'] = D_sec
                    bolum['genislik'] = None
                    bolum['yukseklik'] = None
                    A_gercek = math.pi * ((D_sec / 1000) ** 2) / 4
                    bolum['hesap_hiz'] = Q_m3s / A_gercek
                    bolum['hesap_kesit'] = f"Ø{D_sec} mm"
                    De = D_sec / 1000
            else:
                if sekil == "Dikdörtgen":
                    w = bolum.get('genislik', 400) or 400
                    h = bolum.get('yukseklik', 300) or 300
                    A_gercek = (w / 1000) * (h / 1000)
                    De = 1.3 * (A_gercek ** 0.625) / (((w + h) / 1000) ** 0.25)
                else:
                    cap = bolum.get('cap', 315) or 315
                    A_gercek = math.pi * ((cap / 1000) ** 2) / 4
                    De = cap / 1000
                bolum['hesap_hiz'] = Q_m3s / A_gercek if A_gercek > 0 else 0

            bolum['deltaP_surt'] = 0.0
            if De > 0 and bolum['hesap_hiz'] > 0 and self.duct_calc:
                try:
                    s_sonuc = self.duct_calc.darcy_weisbach(bolum['hesap_hiz'], De, bolum['uzunluk'])
                    if s_sonuc and isinstance(s_sonuc, dict):
                        bolum['deltaP_surt'] = s_sonuc.get('basinc_kaybi_pa', 0.0)
                    else:
                        bolum['deltaP_surt'] = 0.15 * (bolum['hesap_hiz'] ** 2) * bolum['uzunluk'] / De
                except Exception:
                    bolum['deltaP_surt'] = 0.15 * (bolum['hesap_hiz'] ** 2) * bolum['uzunluk'] / De

            rho = 1.2
            zeta_toplam = 0
            if bolum.get('fittings'):
                for fit in bolum['fittings']:
                    tip = fit['tip']
                    adet = fit['adet']
                    if tip in self.FITTINGS_KAYIP:
                        zeta_base = self.FITTINGS_KAYIP[tip].get(sekil, 0.30)
                        if sekil == "Dikdörtgen":
                            g = bolum.get('genislik', 400) or 400
                            y = bolum.get('yukseklik', 300) or 300
                            if g > 0 and y > 0:
                                ratio = max(g, y) / min(g, y)
                                correction = 1.0
                                for r_min, r_max, corr in self.ASPECT_RATIO_CORRECTION:
                                    if r_min <= ratio < r_max:
                                        correction = corr
                                        break
                                zeta = zeta_base * correction
                            else:
                                zeta = zeta_base
                        else:
                            zeta = zeta_base
                        zeta_toplam += zeta * adet

            deltaP_fit = zeta_toplam * (rho * (bolum['hesap_hiz'] ** 2) / 2)
            bolum['deltaP_fit'] = deltaP_fit

        except Exception:
            pass
        
        return bolum

    def __init__(self, duct_calc: Optional[Any] = None, rho: float = 1.2):
        """
        Parametreler
        ------------
        duct_calc : DuctFrictionCalculator örneği (yoksa otomatik oluşturulur)
        rho       : Hava yoğunluğu (kg/m³, standart 1.2)
        """
        if duct_calc is not None:
            self.duct_calc = duct_calc
        elif _DUCT_CALC_AVAILABLE:
            self.duct_calc = DuctFrictionCalculator()
        else:
            self.duct_calc = None
        self.rho = rho

    # =================================================================
    #  ANA HESAP
    # =================================================================
    def hesapla(self, sistem: KanalSistemi,
                fan_verim: float = 0.65) -> HesapSonucu:
        """Sistemi baştan sona hesaplar."""
        sonuc = HesapSonucu()
        sonuc.emniyet_yuzde = float(sistem.emniyet_yuzde or 10.0)
        sonuc.fan_verim = float(fan_verim)

        toplam_surtunme = 0.0
        toplam_fitting = 0.0
        toplam_menfez = 0.0
        toplam_fleks = 0.0

        # --- 1) Her segmenti hesapla ---
        for seg in sistem.segmentler:
            # Hız
            seg.hiz_hesapla()

            # Sürtünme
            seg.deltaP_surt = self._surtunme_hesapla(seg)
            toplam_surtunme += seg.deltaP_surt

            # Fitting
            seg.deltaP_fit = self._fitting_toplam_hesapla(seg, sistem.kanal_sekli)
            toplam_fitting += seg.deltaP_fit

            # Menfez + fleks
            if seg.menfez:
                seg.menfez.hesapla(varsayilan_debi_m3h=seg.debi_m3h, rho=self.rho)
                toplam_menfez += seg.menfez.deltaP_menfez
                toplam_fleks += seg.menfez.deltaP_fleks

                # Hız uyarısı
                uyari = seg.menfez.hiz_uyarisi()
                if uyari:
                    sonuc.uyarilar.append(f"Segment {seg.no}: {uyari}")

        # --- 2) Global cihazlar ---
        toplam_cihaz = sum(c.toplam_kayip_pa for c in sistem.cihazlar)

        # --- 3) Toplamlar ---
        toplam_ham = (toplam_surtunme + toplam_fitting
                      + toplam_cihaz + toplam_menfez + toplam_fleks)

        emniyet_carpani = 1.0 + sonuc.emniyet_yuzde / 100.0
        toplam_emniyetli = toplam_ham * emniyet_carpani

        # --- 4) Fan debisi + gücü ---
        fan_debisi = sistem.max_debi_m3h()
        if fan_debisi > 0 and toplam_emniyetli > 0 and fan_verim > 0:
            P_fan_kw = (fan_debisi * toplam_emniyetli) / (3600.0 * fan_verim * 1000.0)
        else:
            P_fan_kw = 0.0

        # --- 5) Sonucu doldur ---
        sonuc.toplam_surtunme_pa = toplam_surtunme
        sonuc.toplam_fitting_pa = toplam_fitting
        sonuc.toplam_cihaz_pa = toplam_cihaz
        sonuc.toplam_menfez_pa = toplam_menfez
        sonuc.toplam_fleks_pa = toplam_fleks
        sonuc.toplam_ham_pa = toplam_ham
        sonuc.toplam_emniyetli_pa = toplam_emniyetli
        sonuc.fan_debisi_m3h = fan_debisi
        sonuc.fan_gucu_kw = P_fan_kw

        return sonuc

    # =================================================================
    #  SÜRTÜNME
    # =================================================================
    def _surtunme_hesapla(self, seg: KanalSegmenti) -> float:
        """
        Segment sürtünme kaybı (Pa).

        DuctFrictionCalculator varsa onu kullanır, yoksa fallback:
            ΔP = f × (L/De) × (ρ·v²/2),  f = 0.02
        """
        De = seg.de_m
        L = seg.uzunluk_m
        v = seg.hesap_hiz

        if De <= 0 or v <= 0 or L <= 0:
            return 0.0

        # DuctFrictionCalculator ile dene
        if self.duct_calc is not None:
            try:
                res = self.duct_calc.darcy_weisbach(v, De, L)
                if isinstance(res, dict):
                    dp = res.get("basinc_kaybi_pa", 0.0)
                    if dp > 0:
                        return float(dp)
                elif isinstance(res, (int, float)) and res > 0:
                    return float(res)
            except Exception as e:
                logger.debug(f"DuctFrictionCalculator hatası, fallback: {e}")

        # Fallback: basit Darcy
        f = 0.02
        return f * (L / De) * (self.rho * v ** 2 / 2.0)

    # =================================================================
    #  FITTING
    # =================================================================
    
    def _fitting_toplam_hesapla(self, seg: KanalSegmenti,
                                  kanal_sekli: str) -> float:
        if not seg.fittings:
            return 0.0

        v = seg.hesap_hiz
        if v <= 0:
            for f in seg.fittings:
                f.zeta = 0.0
                f.deltaP_pa = 0.0
            return 0.0

        # Segment kendi kesit tipini kullanır (mixed sistemlerde doğru davranış)
        seg_sekil = {
            KesitTipi.YUVARLAK:   "Yuvarlak",
            KesitTipi.DIKDORTGEN: "Dikdörtgen",
            KesitTipi.OVAL:       "Oval",
        }.get(seg.kesit_tipi, kanal_sekli)

        aspect = seg.aspect_orani
        toplam = 0.0
        for fit in seg.fittings:
            dp = fit.basinc_kaybi_pa(
                hiz_ms=v,
                kanal_sekli=seg_sekil,
                aspect_orani=aspect,
                rho=self.rho,
            )
            toplam += dp
        return toplam

    # =================================================================
    #  YARDIMCI: Segment hızı tek seferde
    # =================================================================
    @staticmethod
    def segment_hizi(seg: KanalSegmenti) -> float:
        """Segment hızını döner (hesaplar ama yazmaz)."""
        if seg.alan_m2 <= 0:
            return 0.0
        return (seg.debi_m3h / 3600.0) / seg.alan_m2

    # =================================================================
    #  YARDIMCI: Kanal hız uyarıları (TS 7363)
    # =================================================================
    def kanal_hiz_uyarilari(self, sistem: KanalSistemi,
                             v_max_ms: float = 8.0) -> List[str]:
        """Segment hızları TS 7363 sınırını aşıyorsa uyarı listesi döner."""
        uyarilar = []
        for seg in sistem.segmentler:
            v = seg.hesap_hiz or self.segment_hizi(seg)
            if v > v_max_ms:
                uyarilar.append(
                    f"Segment {seg.no}: Kanal hızı {v:.2f} m/s > {v_max_ms} m/s "
                    f"(TS 7363 ihlali)"
                )
        return uyarilar


    # =================================================================
    #  FAZ 1 - YARDIMCI FONKSIYONLAR
    # =================================================================

    def kanal_boyutlandir(self,
                          debi_m3h: float,
                          v_max_ms: float = 6.0,
                          kesit_tipi: str = "dikdortgen",
                          en_boy_orani: float = 2.0,
                          min_en_mm: float = 100.0,
                          adim_mm: float = 50.0) -> Dict[str, float]:
        """
        Debi + hiz limitine gore kanal kesiti onerir.

        Parametreler
        ------------
        debi_m3h    : Hava debisi (m3/h)
        v_max_ms    : Maksimum hiz (m/s)
        kesit_tipi  : 'yuvarlak' veya 'dikdortgen'
        en_boy_orani: Dikdortgen icin en/boy orani (varsayilan 2.0)
        min_en_mm   : Minimum kenar olcusu (mm)
        adim_mm     : Standart adim (mm, 50)

        Donus
        -----
        {
            "kesit_tipi": "dikdortgen" | "yuvarlak",
            "en_mm": float,      # dikdortgen icin
            "boy_mm": float,     # dikdortgen icin
            "cap_mm": float,     # yuvarlak icin
            "alan_m2": float,
            "hiz_ms": float,
            "esdeger_cap_m": float,
        }
        """
        if debi_m3h <= 0 or v_max_ms <= 0:
            return self._bos_kesit(kesit_tipi)

        Q_m3s = debi_m3h / 3600.0
        A_gerekli = Q_m3s / v_max_ms   # m2

        if kesit_tipi == "yuvarlak":
            cap_m = math.sqrt(4.0 * A_gerekli / math.pi)
            cap_mm = self._yuvar_standart(cap_m * 1000.0, adim=adim_mm, minimum=min_en_mm)
            cap_m = cap_mm / 1000.0
            A = math.pi * cap_m ** 2 / 4.0
            v = Q_m3s / A if A > 0 else 0.0
            return {
                "kesit_tipi": "yuvarlak",
                "en_mm": 0.0,
                "boy_mm": 0.0,
                "cap_mm": float(cap_mm),
                "alan_m2": A,
                "hiz_ms": v,
                "esdeger_cap_m": cap_m,
            }

        # Dikdortgen
        # a*b = A, a/b = oran  =>  a = sqrt(A*oran), b = sqrt(A/oran)
        oran = max(1.0, en_boy_orani)
        en_m = math.sqrt(A_gerekli * oran)
        boy_m = math.sqrt(A_gerekli / oran)

        # Minimum kenari uygula
        en_mm = self._yuvar_standart(en_m * 1000.0, adim=adim_mm, minimum=min_en_mm)
        boy_mm = self._yuvar_standart(boy_m * 1000.0, adim=adim_mm, minimum=min_en_mm)

        # Kucuk kenari en, buyuk kenari boy yap
        if en_mm > boy_mm:
            en_mm, boy_mm = boy_mm, en_mm

        en_m = en_mm / 1000.0
        boy_m = boy_mm / 1000.0
        A = en_m * boy_m
        v = Q_m3s / A if A > 0 else 0.0

        # Esdeger cap (ASHRAE): De = 1.30 * (a*b)^0.625 / (a+b)^0.25
        De = 1.30 * (A ** 0.625) / ((en_m + boy_m) ** 0.25) if (en_m + boy_m) > 0 else 0.0

        return {
            "kesit_tipi": "dikdortgen",
            "en_mm": float(en_mm),
            "boy_mm": float(boy_mm),
            "cap_mm": 0.0,
            "alan_m2": A,
            "hiz_ms": v,
            "esdeger_cap_m": De,
        }

    def sac_kalinligi_belirle(self,
                              basinc_pa: float,
                              kenar_mm: float) -> float:
        """
        SMACNA'ya gore sac kalinligi (mm).

        Once core.models.smacna.sac_kalinligi() dener, yoksa katalog
        fallback kullanir.
        """
        # SMACNA modulu
        try:
            from core.models.smacna import sac_kalinligi
            sonuc = sac_kalinligi(kenar_mm, int(basinc_pa))
            if sonuc:
                return float(sonuc)
        except Exception:
            pass

        # Katalog fallback
        try:
            from data.references.havalandirma_katalog import KANAL_HIZ_LIMITLERI
            # Basit esik tablo
            if kenar_mm <= 300:
                return 0.5 if basinc_pa <= 500 else 0.6
            if kenar_mm <= 750:
                return 0.6 if basinc_pa <= 500 else 0.8
            if kenar_mm <= 1500:
                return 0.8 if basinc_pa <= 500 else 1.0
            return 1.0 if basinc_pa <= 500 else 1.2
        except Exception:
            return 0.8

    def sac_agirligi_hesapla(self, segment) -> float:
        """
        Tek segment icin sac agirligi (kg).

        Agirlik = Cevre (m) * Uzunluk (m) * Sac_kalinlik (m) * Yogunluk (kg/m3)
        """
        if segment.uzunluk_m <= 0:
            return 0.0

        # Kesit cevresi (m)
        if getattr(segment, 'kesit_tipi', None) and segment.kesit_tipi.value == "yuvarlak":
            if not segment.cap_mm or segment.cap_mm <= 0:
                return 0.0
            cevre_m = math.pi * (segment.cap_mm / 1000.0)
        else:
            en_m = (segment.en_mm or 0) / 1000.0
            boy_m = (segment.boy_mm or 0) / 1000.0
            if en_m <= 0 or boy_m <= 0:
                return 0.0
            cevre_m = 2.0 * (en_m + boy_m)

        # Sac kalinligi (mm -> m)
        sac_mm = getattr(segment, 'sac_kalinligi_mm', None)
        if not sac_mm:
            basinc = 500.0   # varsayilan basinc sinifi
            kenar_mm = max(
                float(segment.en_mm or 0),
                float(segment.boy_mm or 0),
                float(segment.cap_mm or 0),
            )
            sac_mm = self.sac_kalinligi_belirle(basinc, kenar_mm)
        sac_m = sac_mm / 1000.0

        # Malzeme yogunlugu
        malzeme = getattr(segment, 'malzeme_override', None) or "galvaniz"
        yogunluk = self._malzeme_yogunluk(malzeme)

        return cevre_m * segment.uzunluk_m * sac_m * yogunluk

    def _malzeme_yogunluk(self, malzeme: str) -> float:
        """Malzeme yogunlugu (kg/m3)."""
        try:
            from data.references.havalandirma_katalog import SAC_MALZEME
        except Exception:
            return 7850.0

        ad = (malzeme or "").lower()
        for anahtar, veri in SAC_MALZEME.items():
            if anahtar in ad:
                return float(veri.get("yogunluk_kg_m3", 7850.0))
        return 7850.0   # varsayilan galvaniz

    @staticmethod
    def _yuvar_standart(deger: float, adim: float = 50.0,
                        minimum: float = 100.0) -> float:
        """Verilen adimda yukari yuvarlar, minimum uygular."""
        if deger <= 0:
            return minimum
        n = math.ceil(deger / adim)
        return max(minimum, n * adim)

    @staticmethod
    def _bos_kesit(kesit_tipi: str) -> Dict[str, float]:
        """Bos kesit sonucu."""
        return {
            "kesit_tipi": kesit_tipi,
            "en_mm": 0.0, "boy_mm": 0.0, "cap_mm": 0.0,
            "alan_m2": 0.0, "hiz_ms": 0.0, "esdeger_cap_m": 0.0,
        }

    def segment_sac_bilgisi_guncelle(self, sistem) -> float:
        """
        Tum segmentlerin sac kalinligini ve agirligini hesaplar.
        Toplam agirligi (kg) doner.
        """
        toplam = 0.0
        for seg in sistem.segmentler:
            kenar_mm = max(
                float(seg.en_mm or 0),
                float(seg.boy_mm or 0),
                float(seg.cap_mm or 0),
            )
            if kenar_mm <= 0:
                continue
            basinc = float(getattr(sistem, 'basinc_sinifi_pa', 500) or 500)
            seg.sac_kalinligi_mm = self.sac_kalinligi_belirle(basinc, kenar_mm)
            toplam += self.sac_agirligi_hesapla(seg)
        return toplam


    # =================================================================
    #  FAZ 2 - FAN + MENFEZ + SES
    # =================================================================

    def fan_sec(self,
                debi_m3h: float,
                basinc_pa: float,
                fan_tipi: str = "santrifuj_radyal",
                emniyet_debi: float = 1.10,
                emniyet_basinc: float = 1.15,
                motor_emniyet: float = 1.25) -> "FanSecimi":
        """
        Fan + motor secimi.

        Parametreler
        ------------
        debi_m3h       : Gerekli debi (m3/h)
        basinc_pa      : Gerekli toplam basinc (Pa)
        fan_tipi       : Katalog anahtari (FAN_VERIM_EGRISI)
        emniyet_debi   : Debi emniyet katsayisi (varsayilan 1.10)
        emniyet_basinc : Basinc emniyet katsayisi (1.15)
        motor_emniyet  : Motor guc emniyeti (1.25)

        Donus
        -----
        FanSecimi dataclass
        """
        from core.models.havalandirma import FanSecimi

        fs = FanSecimi()
        if debi_m3h <= 0 or basinc_pa <= 0:
            return fs

        # Katalogdan fan verisi cek
        try:
            from data.references.havalandirma_katalog import (
                FAN_VERIM_EGRISI, MOTOR_GUC_SERISI, FAN_SES_SEVIYELERI,
            )
        except Exception:
            # Katalog yoksa fallback
            fs.tip = fan_tipi
            fs.debi_m3h = debi_m3h * emniyet_debi
            fs.basinc_pa = basinc_pa * emniyet_basinc
            fs.verim = 0.65
            fs.mil_gucu_kw = (fs.debi_m3h * fs.basinc_pa) / (3600 * fs.verim * 1000)
            fs.motor_gucu_kw = fs.mil_gucu_kw * motor_emniyet
            return fs

        # Fan tipi verisi
        grup = FAN_VERIM_EGRISI.get(fan_tipi, {})
        verim = float(grup.get("verim_ort", 0.65))
        ses_tipik = float(grup.get("ses_seviyesi", 75.0))

        # Emniyetli degerler
        Q_emniyet = debi_m3h * emniyet_debi
        P_emniyet = basinc_pa * emniyet_basinc

        # Mil gucu (kW) = Q (m3/s) * P (Pa) / (1000 * verim)
        Q_m3s = Q_emniyet / 3600.0
        mil_kw = (Q_m3s * P_emniyet) / (verim * 1000.0) if verim > 0 else 0.0
        motor_kw_gerekli = mil_kw * motor_emniyet

        # Motor serisinden sec
        motor_sec = MOTOR_GUC_SERISI[-1] if MOTOR_GUC_SERISI else motor_kw_gerekli
        for g in MOTOR_GUC_SERISI:
            if g >= motor_kw_gerekli:
                motor_sec = g
                break

        # Ses seviyesi (kaba tahmin - debi araliklarina gore)
        ses_db = ses_tipik
        for anahtar, veri in FAN_SES_SEVIYELERI.items():
            if Q_emniyet <= veri.get("debi_max", 1e9):
                ses_db = float(veri.get("LwA", ses_tipik))
                break

        fs.tip = fan_tipi
        fs.marka = ""
        fs.model = ""
        fs.debi_m3h = Q_emniyet
        fs.basinc_pa = P_emniyet
        fs.verim = verim
        fs.mil_gucu_kw = mil_kw
        fs.motor_gucu_kw = motor_sec
        fs.ses_db = ses_db
        fs.aciklama = f"Emniyetli: Q={Q_emniyet:.0f} m3/h, P={P_emniyet:.0f} Pa"
        return fs

    def menfez_sec(self,
                   firma: str,
                   tip: str,
                   hedef_debi_m3h: float,
                   mahal_tipi: str = "ofis",
                   max_nr: float = 0.0) -> "Menfez":
        """
        Katalogdan menfez secer.

        Parametreler
        ------------
        firma          : 'AFS', 'Systemair', 'Trox', 'Lindab'
        tip            : menfez tipi (katalog anahtari)
        hedef_debi_m3h : toplam debi (m3/h)
        mahal_tipi     : NR limiti icin
        max_nr         : ust NR sinir (0 ise mahal_tipinden alinir)

        Donus
        -----
        Menfez nesnesi (katalog bilgileri set edilmis)
        """
        from core.models.havalandirma import Menfez, KesitTipi

        # NR limiti
        if max_nr <= 0:
            try:
                from data.references.havalandirma_katalog import nr_limiti
                lim = nr_limiti(mahal_tipi)
                max_nr = float(lim.get("kabul", 40))
            except Exception:
                max_nr = 40.0

        # Katalogdan urun cek
        try:
            from data.references.menfez_katalog import urun_ara
        except Exception:
            return Menfez(tip=tip, kesit_tipi=KesitTipi.DIKDORTGEN, debi_m3h=hedef_debi_m3h)

        urunler = urun_ara(firma, tip)
        if not urunler:
            return Menfez(tip=tip, kesit_tipi=KesitTipi.DIKDORTGEN, debi_m3h=hedef_debi_m3h)

        # Filtrele: debi araligi + NR
        uygun = []
        for u in urunler:
            q_min = u.get("q_min", 0)
            q_max = u.get("q_max", 1e9)
            nr = u.get("nr", 0)
            # Tek menfez icin debi - hedef_debi / adet. Once 1 adet varsayalim.
            if q_min <= hedef_debi_m3h <= q_max and nr <= max_nr:
                uygun.append(u)

        if not uygun:
            raise ValueError("Debi ve NR ses sinirini birlikte saglayan menfez bulunamadi; urun secilmedi.")

        sec = uygun[0]   # ilk uygun urun

        # Kesit tipi
        cap = sec.get("cap")
        if cap:
            kesit = KesitTipi.YUVARLAK
            cap_mm = float(cap)
            en_mm = None
            boy_mm = None
        else:
            kesit = KesitTipi.DIKDORTGEN
            cap_mm = None
            en_mm = float(sec.get("en", 0)) or None
            boy_mm = float(sec.get("boy", 0)) or None

        return Menfez(
            tip=tip,
            kesit_tipi=kesit,
            adet=1,
            debi_m3h=hedef_debi_m3h,
            en_mm=en_mm,
            boy_mm=boy_mm,
            cap_mm=cap_mm,
            firma=firma,
            katalog_kod=sec.get("kod"),
            katalog_net_alan=float(sec.get("net_alan", 0)) or None,
            katalog_zeta=float(sec.get("zeta", 0)) or None,
            katalog_nr=float(sec.get("nr", 0)) or None,
        )

    def ses_seviyesi(self,
                     sistem,
                     menfezler: Optional[List] = None) -> Dict[str, Any]:
        """
        Basit ses seviyesi tahmini.

        Parametreler
        ------------
        sistem    : KanalSistemi
        menfezler : Menfez listesi (opsiyonel)

        Donus
        -----
        {
            "toplam_db": float,
            "segment_max_db": float,
            "menfez_max_nr": float,
            "degerlendirme": str,
            "mahal_tipi": str,
            "nr_limit": dict,
        }
        """
        # Mahal tipi
        mahal = getattr(sistem, "mahal_tipi", "ofis")

        # Katalog limit
        try:
            from data.references.havalandirma_katalog import nr_limiti
            lim = nr_limiti(mahal)
        except Exception:
            lim = {"ideal": 35, "kabul": 40, "max": 45}

        # Segment ses (kaba: hizla dogru orantili)
        seg_max_db = 0.0
        for seg in sistem.segmentler:
            v = seg.hesap_hiz or 0.0
            if v <= 0:
                continue
            # Kaba ampirik: 5 m/s ~ 45 dB, 10 m/s ~ 60 dB
            # Lw = 20 * log10(v / 1) + 30
            if v > 0:
                db = 20.0 * math.log10(v) + 30.0
                seg_max_db = max(seg_max_db, db)

        # Menfez NR
        menfez_max = 0.0
        if menfezler:
            for m in menfezler:
                nr = getattr(m, "katalog_nr", None) or 0.0
                menfez_max = max(menfez_max, nr)
        else:
            for seg in sistem.segmentler:
                if seg.menfez and seg.menfez.katalog_nr:
                    menfez_max = max(menfez_max, seg.menfez.katalog_nr)

        # Toplam (basit: en buyuk + 3 dB menfez varsa)
        toplam = max(seg_max_db, menfez_max)
        if seg_max_db > 0 and menfez_max > 0:
            toplam = max(seg_max_db, menfez_max) + 3.0

        # Degerlendirme
        ideal = lim.get("ideal", 35)
        kabul = lim.get("kabul", 40)
        maks = lim.get("max", 45)

        if toplam <= ideal:
            deger = "Ideal"
        elif toplam <= kabul:
            deger = "Kabul edilebilir"
        elif toplam <= maks:
            deger = "Sinirda"
        else:
            deger = "Yuksek - ses problemi"

        return {
            "toplam_db": toplam,
            "segment_max_db": seg_max_db,
            "menfez_max_nr": menfez_max,
            "degerlendirme": deger,
            "mahal_tipi": mahal,
            "nr_limit": lim,
        }


    # =================================================================
    #  FAZ 3 - BASINCLANDIRMA
    # =================================================================

    def basinclandirma_merdiven(self,
                                 kat_sayisi: int = 10,
                                 kapi_sizinti_m2: float = 0.020,
                                 kapi_adedi: int = 1,
                                 basinc_hedef_pa: float = 50.0) -> Dict[str, Any]:
        """
        Merdiven kovasi basincLandirma hesabi (EN 12101-6).

        Parametreler
        ------------
        kat_sayisi      : Bina kat sayisi
        kapi_sizinti_m2 : Tek kapi sizinti alani (m2), varsayilan 0.020
        kapi_adedi      : Her katta kapi adedi
        basinc_hedef_pa : Hedef basinc (Pa), varsayilan 50

        Donus
        -----
        {
            "toplam_debi_m3h": float,
            "basinc_pa": float,
            "kapi_kuvvet_N": float,
            "fan_gucu_kw": float,
            "kapi_sizinti_toplam_m2": float,
            "uyarilar": list,
            "standart": "TS EN 12101-6",
        }
        """
        try:
            from data.references.havalandirma_katalog import MERDIVEN_BASINCLANDIRMA
        except Exception:
            MERDIVEN_BASINCLANDIRMA = {
                "sizinti_katsayisi": 0.83, "rho_hava": 1.204,
                "kapi_kuvvet_max": 110.0, "kat_basinc_artis": 2.0,
            }

        if kat_sayisi <= 0:
            kat_sayisi = 1

        # Toplam sizinti alani (acik kapi senaryosu)
        sizinti_toplam = kapi_sizinti_m2 * kapi_adedi * max(1, kat_sayisi - 1)
        # Not: en ust katta kapi kapali, alt katlarda kapi acik olabilir

        # Sizinti debisi (kapi acik) - Q = Cd * A * sqrt(2 * dP / rho)
        Cd = float(MERDIVEN_BASINCLANDIRMA.get("sizinti_katsayisi", 0.83))
        rho = float(MERDIVEN_BASINCLANDIRMA.get("rho_hava", 1.204))
        dP = float(basinc_hedef_pa)

        # Q (m3/s) = Cd * A * sqrt(2 * dP / rho)
        if sizinti_toplam > 0 and dP > 0:
            Q_m3s = Cd * sizinti_toplam * math.sqrt(2.0 * dP / rho)
        else:
            Q_m3s = 0.0
        Q_m3h = Q_m3s * 3600.0

        # Basinc (kat sayisina gore artis)
        kat_artis = float(MERDIVEN_BASINCLANDIRMA.get("kat_basinc_artis", 2.0))
        basinc = dP + kat_sayisi * kat_artis

        # Kapi kuvveti (basit formul)
        kapi_kuvvet_max = float(MERDIVEN_BASINCLANDIRMA.get("kapi_kuvvet_max", 110.0))
        # Kapi kuvveti = basinc * kapi_alani / 2 (yaklasik)
        kapi_alani_m2 = 2.0   # tipik tek kapi
        kapi_kuvvet = (basinc * kapi_alani_m2) / 2.0 if basinc > 0 else 0.0

        # Fan gucu (yaklasik)
        verim = 0.65
        fan_gucu = (Q_m3h * basinc) / (3600 * verim * 1000) if Q_m3h > 0 else 0.0

        # Uyarilar
        uyarilar = []
        if kapi_kuvvet > kapi_kuvvet_max:
            uyarilar.append(
                f"Kapi kuvveti {kapi_kuvvet:.1f} N > {kapi_kuvvet_max:.0f} N (EN 12101-6 ihlali)"
            )
        if basinc > 60.0:
            uyarilar.append(
                f"Basinc {basinc:.1f} Pa > 60 Pa (kapi acilmasi zorlasir)"
            )

        return {
            "toplam_debi_m3h": Q_m3h,
            "basinc_pa": basinc,
            "kapi_kuvvet_N": kapi_kuvvet,
            "kapi_sizinti_toplam_m2": sizinti_toplam,
            "fan_gucu_kw": fan_gucu,
            "uyarilar": uyarilar,
            "standart": "TS EN 12101-6",
            "kat_sayisi": kat_sayisi,
        }

    def basinclandirma_asansor(self,
                                kuyu_yuksekligi_m: float = 30.0,
                                kuyu_kesiti_m2: float = 4.0,
                                kapi_sizinti_m2: float = 0.030,
                                basinc_hedef_pa: float = 50.0) -> Dict[str, Any]:
        """
        Asansor kuyusu basincLandirma (EN 12101-6).
        """
        try:
            from data.references.havalandirma_katalog import ASANSOR_BASINCLANDIRMA
        except Exception:
            ASANSOR_BASINCLANDIRMA = {
                "hava_degisim_sayisi": 10.0, "basinc_hedef_pa": 50.0,
                "basinc_max_pa": 60.0,
            }

        if kuyu_yuksekligi_m <= 0 or kuyu_kesiti_m2 <= 0:
            return {"toplam_debi_m3h": 0.0, "basinc_pa": 0.0,
                    "fan_gucu_kw": 0.0, "uyarilar": ["Gecersiz kuyu olculeri."],
                    "standart": "TS EN 12101-6"}

        hacim = kuyu_yuksekligi_m * kuyu_kesiti_m2

        # Hava degisim sayisina gore minimum debi
        degisim = float(ASANSOR_BASINCLANDIRMA.get("hava_degisim_sayisi", 10.0))
        Q_degisim = hacim * degisim

        # Sizinti debisi
        Cd = 0.83
        rho = 1.204
        dP = float(basinc_hedef_pa)
        if kapi_sizinti_m2 > 0 and dP > 0:
            Q_sizinti = Cd * kapi_sizinti_m2 * math.sqrt(2.0 * dP / rho) * 3600.0
        else:
            Q_sizinti = 0.0

        Q_toplam = max(Q_degisim, Q_sizinti)

        # Fan gucu
        verim = 0.60
        fan_gucu = (Q_toplam * dP) / (3600 * verim * 1000) if Q_toplam > 0 else 0.0

        uyarilar = []
        max_basinc = float(ASANSOR_BASINCLANDIRMA.get("basinc_max_pa", 60.0))
        if dP > max_basinc:
            uyarilar.append(f"Basinc {dP:.0f} Pa > {max_basinc:.0f} Pa")

        return {
            "toplam_debi_m3h": Q_toplam,
            "debi_degisim_m3h": Q_degisim,
            "debi_sizinti_m3h": Q_sizinti,
            "basinc_pa": dP,
            "hacim_m3": hacim,
            "fan_gucu_kw": fan_gucu,
            "uyarilar": uyarilar,
            "standart": "TS EN 12101-6",
        }

    def siginak_havalandirma(self,
                              kisi_sayisi: int = 100,
                              hacim_m3: float = 500.0,
                              siginak_tipi: str = "tip_2") -> Dict[str, Any]:
        """
        Siginak havalandirma hesabi (TS EN 12101-6).

        Parametreler
        ------------
        kisi_sayisi  : Siginakta barinacak kisi sayisi
        hacim_m3     : Siginak hacmi (m3)
        siginak_tipi : 'tip_1'..'tip_4' (katalog anahtari)

        Donus
        -----
        dict - taze hava debisi, hava degisim, filtre onerisi
        """
        try:
            from data.references.havalandirma_katalog import SIGINAK_BASINCLANDIRMA
        except Exception:
            SIGINAK_BASINCLANDIRMA = {
                "taze_hava_min_kisi": 3.0, "hava_degisim_min": 6.0,
                "taze_hava_max_kisi": 5.0, "hava_degisim_max": 12.0,
                "filtre_sinifi": "F7", "basinc_hedef_pa": 30.0,
            }

        # Kisi basi taze hava
        q_kisi_min = float(SIGINAK_BASINCLANDIRMA.get("taze_hava_min_kisi", 3.0))
        q_kisi_max = float(SIGINAK_BASINCLANDIRMA.get("taze_hava_max_kisi", 5.0))

        Q_kisi_m3h = kisi_sayisi * q_kisi_min   # minimum

        # Hava degisim sayisina gore
        degisim_min = float(SIGINAK_BASINCLANDIRMA.get("hava_degisim_min", 6.0))
        degisim_max = float(SIGINAK_BASINCLANDIRMA.get("hava_degisim_max", 12.0))
        Q_degisim_m3h = hacim_m3 * degisim_min

        # Toplam (hangisi buyukse)
        Q_toplam = max(Q_kisi_m3h, Q_degisim_m3h)

        # Basinc
        dP = float(SIGINAK_BASINCLANDIRMA.get("basinc_hedef_pa", 30.0))
        verim = 0.60
        fan_gucu = (Q_toplam * dP) / (3600 * verim * 1000) if Q_toplam > 0 else 0.0

        # Filtre
        filtre = SIGINAK_BASINCLANDIRMA.get("filtre_sinifi", "F7")

        uyarilar = []
        if kisi_sayisi <= 0:
            uyarilar.append("Kisi sayisi 0 veya negatif.")

        return {
            "toplam_debi_m3h": Q_toplam,
            "debi_kisi_m3h": Q_kisi_m3h,
            "debi_degisim_m3h": Q_degisim_m3h,
            "basinc_pa": dP,
            "hava_degisim": degisim_min,
            "filtre_sinifi": filtre,
            "fan_gucu_kw": fan_gucu,
            "uyarilar": uyarilar,
            "standart": "TS EN 12101-6",
        }

    # =================================================================
    #  FAZ 3 - SIĞINAK TAZE HAVA (masaüstü paritesi)
    # =================================================================

    def siginak_taze_hava(
        self,
        proje: str = "Sığınak Taze Hava",
        alan_m2: float = 100.0,
        yukseklik_m: float = 3.5,
        kisi_sayisi: int = 50,
        taze_kisi_ls: float = 10.0,
        taze_alan_ls: float = 0.3,
        filtre: str = "F7 (Orta)",
        v_filtre: float = 1.5,
        v_kanal: float = 8.0,
        fan_verim_yuzde: float = 70.0,
        kanal_kayip_pa_m: float = 0.5,
        L_kanal: float = 20.0,
        emniyet_yuzde: float = 15.0,
        filtre_kayip_pa: float = 0.0,
    ) -> Dict[str, Any]:
        """TS 9812 / ASHRAE 62.1 sığınak taze hava hesabı."""
        try:
            if alan_m2 <= 0 or yukseklik_m <= 0 or kisi_sayisi <= 0:
                return {"basarili": False, "hata": "Alan, yükseklik ve kişi sayısı pozitif olmalıdır."}
            if fan_verim_yuzde <= 0 or v_filtre <= 0 or v_kanal <= 0:
                return {"basarili": False, "hata": "Fan verimi, filtre ve kanal hızı pozitif olmalıdır."}

            fan_verim = fan_verim_yuzde / 100.0
            emniyet = max(0.0, emniyet_yuzde) / 100.0
            hacim_m3 = alan_m2 * yukseklik_m
            debi_kisi_ls = kisi_sayisi * taze_kisi_ls
            debi_alan_ls = alan_m2 * taze_alan_ls
            debi_ls = debi_kisi_ls + debi_alan_ls
            debi_m3h = debi_ls * 3.6
            debi_m3s = debi_m3h / 3600.0

            filtre_ref = filtre_kayip_pa if filtre_kayip_pa > 0 else FILTRE_KAYIP.get(filtre, 80.0)
            delta_p_filtre = filtre_ref * ((v_filtre / 1.5) ** 1.5)
            filtre_alan_m2 = debi_m3s / v_filtre
            delta_p_kanal = kanal_kayip_pa_m * L_kanal * 1.3
            delta_p_toplam = delta_p_filtre + delta_p_kanal + 50.0
            fan_mil_kw = (debi_m3s * delta_p_toplam) / (fan_verim * 1000.0)
            fan_gucu_kw = fan_mil_kw * (1.0 + emniyet)
            kanal_kesit_m2 = debi_m3s / v_kanal
            kanal_cap_mm = math.sqrt(4.0 * kanal_kesit_m2 / math.pi) * 1000.0
            hava_degisim = debi_m3h / hacim_m3 if hacim_m3 > 0 else 0.0

            uyarilar: List[str] = []
            if filtre not in FILTRE_KAYIP and filtre_kayip_pa <= 0:
                uyarilar.append(f"Filtre tipi tanınmadı ({filtre}); F7 referansı kullanıldı.")
            if hava_degisim < 10.0:
                uyarilar.append(f"Hava değişimi {hava_degisim:.1f} defa/h < 10 defa/h (TS 9812 önerisi).")
            if v_kanal > 10.0:
                uyarilar.append(f"Kanal hızı {v_kanal:.1f} m/s > 10 m/s; ses ve basınç kaybı artar.")

            return {
                "basarili": True,
                "proje": proje,
                "alan_m2": round(alan_m2, 2),
                "yukseklik_m": round(yukseklik_m, 2),
                "hacim_m3": round(hacim_m3, 2),
                "kisi_sayisi": int(kisi_sayisi),
                "debi_kisi_ls": round(debi_kisi_ls, 2),
                "debi_alan_ls": round(debi_alan_ls, 2),
                "debi_ls": round(debi_ls, 2),
                "debi_m3s": round(debi_m3s, 4),
                "debi_m3h": round(debi_m3h, 2),
                "filtre": filtre,
                "filtre_tipi": filtre,
                "filtre_kayip_ref_pa": round(filtre_ref, 2),
                "filtre_hizi_ms": round(v_filtre, 2),
                "filtre_alan_m2": round(filtre_alan_m2, 3),
                "filtre_kayip_pa": round(delta_p_filtre, 2),
                "kanal_kayip_pa_m": round(kanal_kayip_pa_m, 3),
                "kanal_uzunluk_m": round(L_kanal, 2),
                "kanal_kayip_pa": round(delta_p_kanal, 2),
                "ilave_kayip_pa": 50.0,
                "toplam_basinc_pa": round(delta_p_toplam, 2),
                "basinc_pa": round(delta_p_toplam, 2),
                "fan_mil_gucu_kw": round(fan_mil_kw, 4),
                "fan_gucu_kw": round(fan_gucu_kw, 4),
                "motor_gucu_kw": int(math.ceil(fan_gucu_kw)) if fan_gucu_kw > 0 else 0,
                "kanal_hizi_ms": round(v_kanal, 2),
                "kanal_kesit_m2": round(kanal_kesit_m2, 4),
                "kanal_cap_mm": round(kanal_cap_mm, 1),
                "hava_degisim": round(hava_degisim, 2),
                "uyarilar": uyarilar,
                "standart": "TS 9812 / ASHRAE 62.1",
            }
        except Exception as exc:
            logger.error("Sığınak taze hava hesap hatası: %s", exc, exc_info=True)
            return {"basarili": False, "hata": str(exc)}

    def siginak_havalandirma_detayli(
        self,
        proje: str = "Sığınak Havalandırma",
        alan_m2: float = 100.0,
        yukseklik_m: float = 3.5,
        kisi_sayisi: int = 50,
        wc_sayisi: int = 2,
        taze_kisi_ls: float = 10.0,
        taze_alan_ls: float = 0.3,
        duman_degisim: float = 20.0,
        duman_hiz: float = 10.0,
        wc_debi_ls: float = 50.0,
        filtre: str = "F7 (Orta)",
        v_filtre: float = 1.5,
        v_kanal: float = 8.0,
        fan_verim_yuzde: float = 70.0,
        L_kanal: float = 20.0,
        emniyet_yuzde: float = 15.0,
        kanal_kayip_pa_m: float = 0.5,
        filtre_kayip_pa: float = 0.0,
    ) -> Dict[str, Any]:
        """Sığınak taze hava + duman + WC egzoz hesabı (masaüstü paritesi)."""
        try:
            if alan_m2 <= 0 or yukseklik_m <= 0 or kisi_sayisi <= 0:
                return {"basarili": False, "hata": "Alan, yükseklik ve kişi sayısı pozitif olmalıdır."}
            if fan_verim_yuzde <= 0 or v_filtre <= 0 or v_kanal <= 0:
                return {"basarili": False, "hata": "Fan verimi, filtre ve kanal hızı pozitif olmalıdır."}

            fan_verim = fan_verim_yuzde / 100.0
            emniyet = max(0.0, emniyet_yuzde) / 100.0
            hacim_m3 = alan_m2 * yukseklik_m
            debi_kisi_ls = kisi_sayisi * taze_kisi_ls
            debi_alan_ls = alan_m2 * taze_alan_ls
            taze_ls = debi_kisi_ls + debi_alan_ls
            taze_m3h = taze_ls * 3.6
            taze_m3s = taze_m3h / 3600.0
            duman_m3h = hacim_m3 * duman_degisim
            duman_m3s = duman_m3h / 3600.0
            wc_ls = wc_sayisi * wc_debi_ls
            wc_m3h = wc_ls * 3.6

            filtre_ref = filtre_kayip_pa if filtre_kayip_pa > 0 else FILTRE_KAYIP.get(filtre, 80.0)
            delta_p_filtre = filtre_ref * ((v_filtre / 1.5) ** 1.5)
            filtre_alan_m2 = taze_m3s / v_filtre
            delta_p_kanal = kanal_kayip_pa_m * L_kanal * 1.3
            delta_p_taze = delta_p_filtre + delta_p_kanal + 50.0
            fan_taze_mil_kw = (taze_m3s * delta_p_taze) / (fan_verim * 1000.0)
            fan_taze_kw = fan_taze_mil_kw * (1.0 + emniyet)

            egzoz_m3s = duman_m3s + (wc_ls / 1000.0)
            delta_p_egzoz = 500.0 + delta_p_kanal * 0.5
            fan_egzoz_mil_kw = (egzoz_m3s * delta_p_egzoz) / (fan_verim * 1000.0)
            fan_egzoz_kw = fan_egzoz_mil_kw * (1.0 + emniyet)

            kanal_taze_mm = math.sqrt(4.0 * (taze_m3s / v_kanal) / math.pi) * 1000.0
            kanal_egzoz_mm = math.sqrt(4.0 * (egzoz_m3s / v_kanal) / math.pi) * 1000.0
            duman_kanal_mm = (
                math.sqrt(4.0 * (duman_m3s / duman_hiz) / math.pi) * 1000.0
                if duman_hiz > 0 else 0.0
            )
            hava_degisim = taze_m3h / hacim_m3 if hacim_m3 > 0 else 0.0
            duman_hava_degisim = duman_m3h / hacim_m3 if hacim_m3 > 0 else 0.0
            wc_hava_degisim = wc_m3h / hacim_m3 if hacim_m3 > 0 else 0.0

            uyarilar: List[str] = []
            if filtre not in FILTRE_KAYIP and filtre_kayip_pa <= 0:
                uyarilar.append(f"Filtre tipi tanınmadı ({filtre}); F7 referansı kullanıldı.")
            if hava_degisim < 10.0:
                uyarilar.append(f"Taze hava değişimi {hava_degisim:.1f} defa/h < 10 defa/h (TS 9812 önerisi).")
            if wc_sayisi <= 0:
                uyarilar.append("WC sayısı sıfır; WC egzoz debisi hesaplanmadı.")
            if v_kanal > 10.0:
                uyarilar.append(f"Kanal hızı {v_kanal:.1f} m/s > 10 m/s; ses ve basınç kaybı artar.")

            return {
                "basarili": True,
                "proje": proje,
                "alan_m2": round(alan_m2, 2),
                "yukseklik_m": round(yukseklik_m, 2),
                "hacim_m3": round(hacim_m3, 2),
                "kisi_sayisi": int(kisi_sayisi),
                "wc_sayisi": int(wc_sayisi),
                "taze_hava_m3h": round(taze_m3h, 2),
                "taze_hava_ls": round(taze_ls, 2),
                "debi_kisi_m3h": round(debi_kisi_ls * 3.6, 2),
                "debi_alan_m3h": round(debi_alan_ls * 3.6, 2),
                "duman_m3h": round(duman_m3h, 2),
                "duman_hava_degisim": round(duman_hava_degisim, 2),
                "wc_m3h": round(wc_m3h, 2),
                "wc_hava_degisim": round(wc_hava_degisim, 2),
                "egzoz_m3h": round(egzoz_m3s * 3600.0, 2),
                "filtre": filtre,
                "filtre_tipi": filtre,
                "filtre_kayip_ref_pa": round(filtre_ref, 2),
                "filtre_hizi_ms": round(v_filtre, 2),
                "filtre_alan_m2": round(filtre_alan_m2, 3),
                "filtre_kayip_pa": round(delta_p_filtre, 2),
                "kanal_kayip_pa": round(delta_p_kanal, 2),
                "taze_basinc_pa": round(delta_p_taze, 2),
                "egzoz_basinc_pa": round(delta_p_egzoz, 2),
                "fan_taze_mil_gucu_kw": round(fan_taze_mil_kw, 4),
                "fan_taze_gucu_kw": round(fan_taze_kw, 4),
                "fan_egzoz_mil_gucu_kw": round(fan_egzoz_mil_kw, 4),
                "fan_egzoz_gucu_kw": round(fan_egzoz_kw, 4),
                "fan_gucu_kw": round(fan_taze_kw + fan_egzoz_kw, 4),
                "kanal_taze_mm": round(kanal_taze_mm, 1),
                "kanal_egzoz_mm": round(kanal_egzoz_mm, 1),
                "duman_kanal_mm": round(duman_kanal_mm, 1),
                "hava_degisim": round(hava_degisim, 2),
                "uyarilar": uyarilar,
                "standart": "TS 9812 / NFPA 92A / ASHRAE 62.1",
            }
        except Exception as exc:
            logger.error("Sığınak havalandırma hesap hatası: %s", exc, exc_info=True)
            return {"basarili": False, "hata": str(exc)}

    # =================================================================
    #  FAZ 3 - OTOPARK
    # =================================================================

    def otopark_havalandirma(self,
                              alan_m2: float = 1000.0,
                              kat_yuksekligi_m: float = 3.0,
                              arac_yogunlugu: str = "orta",
                              sistem_tipi: str = "kanal") -> Dict[str, Any]:
        """
        Otopark CO/NOx havalandirma hesabi (ASHRAE 62.1, NFPA 88A).

        Parametreler
        ------------
        alan_m2         : Otopark alani (m2)
        kat_yuksekligi_m: Kat yuksekligi (m)
        arac_yogunlugu  : 'dusuk', 'orta', 'yuksek', 'cok_yuksek'
        sistem_tipi     : 'kanal' veya 'jet_fan'

        Donus
        -----
        dict - debi, hava degisim, jet fan sayisi, uyarilar
        """
        try:
            from data.references.havalandirma_katalog import OTOPARK_CO_NOX
        except Exception:
            OTOPARK_CO_NOX = {
                "hava_degisim": {"kapali_otopark_min": 6.0, "jet_fanli_min": 4.0},
                "jet_fan": {"itki_min_N": 300.0, "yerlesim_aralik_m": 25.0},
                "co_sensor": {"set_point_ppm": 30.0, "alarm_ppm": 50.0},
            }

        if alan_m2 <= 0 or kat_yuksekligi_m <= 0:
            return {"toplam_debi_m3h": 0.0, "hava_degisim": 0.0,
                    "jet_fan_sayisi": 0, "uyarilar": ["Gecersiz alan/yukseklik."],
                    "standart": "ASHRAE 62.1 / NFPA 88A"}

        hacim = alan_m2 * kat_yuksekligi_m

        # Hava degisim sayisi (sistem tipine gore)
        if sistem_tipi == "jet_fan":
            degisim = float(OTOPARK_CO_NOX["hava_degisim"].get("jet_fanli_min", 4.0))
        else:
            degisim = float(OTOPARK_CO_NOX["hava_degisim"].get("kapali_otopark_min", 6.0))

        # Yogunluga gore artis
        yogunluk_map = {"dusuk": 1.0, "orta": 1.2, "yuksek": 1.5, "cok_yuksek": 1.8}
        carpan = yogunluk_map.get(arac_yogunlugu, 1.2)
        degisim_efektif = degisim * carpan

        Q_toplam_m3h = hacim * degisim_efektif

        # Jet fan sayisi
        jet_fan_sayisi = 0
        if sistem_tipi == "jet_fan":
            # Yerlesim araligi
            aralik = float(OTOPARK_CO_NOX["jet_fan"].get("yerlesim_aralik_m", 25.0))
            # Basit: alan / (aralik^2)
            jet_fan_sayisi = max(1, int(alan_m2 / (aralik * aralik)))

        # Fan gucu (yaklasik, kanal sistemi icin)
        dP = 400.0   # tipik otopark basinci
        verim = 0.60
        fan_gucu = (Q_toplam_m3h * dP) / (3600 * verim * 1000) if Q_toplam_m3h > 0 else 0.0

        # Uyarilar
        uyarilar = []
        if hacim <= 0:
            uyarilar.append("Hacim 0.")
        if arac_yogunlugu not in yogunluk_map:
            uyarilar.append(f"Bilinmeyen yogunluk: {arac_yogunlugu}")

        # Sensor set-point
        set_point = OTOPARK_CO_NOX.get("co_sensor", {}).get("set_point_ppm", 30.0)
        alarm = OTOPARK_CO_NOX.get("co_sensor", {}).get("alarm_ppm", 50.0)

        return {
            "toplam_debi_m3h": Q_toplam_m3h,
            "hacim_m3": hacim,
            "hava_degisim": degisim_efektif,
            "hava_degisim_baz": degisim,
            "carpan": carpan,
            "jet_fan_sayisi": jet_fan_sayisi,
            "fan_gucu_kw": fan_gucu,
            "co_set_point_ppm": set_point,
            "co_alarm_ppm": alarm,
            "sistem_tipi": sistem_tipi,
            "uyarilar": uyarilar,
            "standart": "ASHRAE 62.1 / NFPA 88A",
        }

    def otopark_havalandirma_detayli(
        self,
        proje: str = "Otopark Havalandırma",
        alan_m2: float = 500.0,
        yukseklik_m: float = 3.0,
        arac_sayisi: int = 50,
        co_emisyon: float = 0.8,
        mesafe: float = 2.0,
        hava_degisim: float = 6.0,
        co_hedef_ppm: float = 25.0,
        co_dis_ppm: float = 2.0,
        v_kanal: float = 10.0,
        fan_verim_yuzde: float = 70.0,
        fan_basinc_pa: float = 600.0,
        emniyet_yuzde: float = 15.0,
        sistem_tipi: str = "kanal",
        duman_degisim: float = 20.0,
        duman_fan_basinc_pa: float = 1000.0,
    ) -> Dict[str, Any]:
        """Otopark CO seyreltme, hava değişimi, duman ve fan hesabı.

        Masaüstü otopark modülündeki CO kütle dengesi ile TS EN 13779 /
        NFPA 88A hava değişimi kriterlerini birlikte uygular.
        """
        try:
            if alan_m2 <= 0 or yukseklik_m <= 0 or arac_sayisi <= 0:
                return {"basarili": False, "hata": "Alan, yükseklik ve araç sayısı pozitif olmalıdır."}
            if fan_verim_yuzde <= 0 or v_kanal <= 0:
                return {"basarili": False, "hata": "Fan verimi ve kanal hızı pozitif olmalıdır."}
            if co_hedef_ppm <= co_dis_ppm:
                return {"basarili": False, "hata": "CO hedef değeri dış hava CO değerinden büyük olmalıdır."}

            fan_verim = fan_verim_yuzde / 100.0
            emniyet = max(0.0, emniyet_yuzde) / 100.0
            hacim_m3 = alan_m2 * yukseklik_m

            co_toplam = arac_sayisi * co_emisyon * mesafe
            co_debi_m3h = (co_toplam * 1e6) / ((co_hedef_ppm - co_dis_ppm) * 1.2 * 1000.0)
            co_debi_m3h = max(co_debi_m3h, 0.0)
            hava_debi_m3h = hacim_m3 * hava_degisim
            dizayn_m3h = max(co_debi_m3h, hava_debi_m3h)
            dizayn_m3s = dizayn_m3h / 3600.0

            fan_mil_kw = (dizayn_m3s * fan_basinc_pa) / (fan_verim * 1000.0)
            fan_gucu_kw = fan_mil_kw * (1.0 + emniyet)
            kanal_kesit_m2 = dizayn_m3s / v_kanal
            kanal_cap_mm = math.sqrt(4.0 * kanal_kesit_m2 / math.pi) * 1000.0

            duman_m3h = hacim_m3 * duman_degisim
            duman_m3s = duman_m3h / 3600.0
            duman_fan_mil_kw = (duman_m3s * duman_fan_basinc_pa) / (fan_verim * 1000.0)
            duman_fan_kw = duman_fan_mil_kw * (1.0 + emniyet)
            duman_kanal_mm = math.sqrt(4.0 * (duman_m3s / v_kanal) / math.pi) * 1000.0

            jet_fan_sayisi = 0
            jet_fan_aralik_m = 25.0
            if sistem_tipi == "jet_fan":
                jet_fan_sayisi = max(1, int(alan_m2 / (jet_fan_aralik_m ** 2)))

            efektif_degisim = dizayn_m3h / hacim_m3 if hacim_m3 > 0 else 0.0
            co_konsantrasyon = (
                (co_toplam * 1e6) / (dizayn_m3h * 1.2 * 1000.0) + co_dis_ppm
                if dizayn_m3h > 0 else 0.0
            )

            uyarilar: List[str] = []
            if co_konsantrasyon > 50.0:
                uyarilar.append(f"CO konsantrasyonu {co_konsantrasyon:.1f} ppm > 50 ppm alarm sınırı.")
            if v_kanal > 10.0:
                uyarilar.append(f"Kanal hızı {v_kanal:.1f} m/s > 10 m/s; ses ve basınç kaybı artar.")
            if sistem_tipi not in ("kanal", "jet_fan"):
                uyarilar.append(f"Bilinmeyen sistem tipi ({sistem_tipi}); kanal sistemi kabul edildi.")

            return {
                "basarili": True,
                "proje": proje,
                "alan_m2": round(alan_m2, 2),
                "yukseklik_m": round(yukseklik_m, 2),
                "hacim_m3": round(hacim_m3, 2),
                "arac_sayisi": int(arac_sayisi),
                "co_emisyon": round(co_emisyon, 3),
                "mesafe_m": round(mesafe, 2),
                "co_toplam": round(co_toplam, 3),
                "debi_co_m3h": round(co_debi_m3h, 2),
                "debi_hava_degisim_m3h": round(hava_debi_m3h, 2),
                "debi_m3h": round(dizayn_m3h, 2),
                "toplam_debi_m3h": round(dizayn_m3h, 2),
                "debi_m3s": round(dizayn_m3s, 4),
                "hava_degisim": round(efektif_degisim, 2),
                "hava_degisim_baz": round(hava_degisim, 2),
                "co_hedef_ppm": round(co_hedef_ppm, 2),
                "co_dis_ppm": round(co_dis_ppm, 2),
                "co_konsantrasyon_ppm": round(co_konsantrasyon, 2),
                "fan_basinc_pa": round(fan_basinc_pa, 2),
                "fan_mil_gucu_kw": round(fan_mil_kw, 4),
                "fan_gucu_kw": round(fan_gucu_kw, 4),
                "kanal_hizi_ms": round(v_kanal, 2),
                "kanal_kesit_m2": round(kanal_kesit_m2, 4),
                "kanal_cap_mm": round(kanal_cap_mm, 1),
                "duman_m3h": round(duman_m3h, 2),
                "duman_fan_basinc_pa": round(duman_fan_basinc_pa, 2),
                "duman_fan_mil_gucu_kw": round(duman_fan_mil_kw, 4),
                "duman_fan_gucu_kw": round(duman_fan_kw, 4),
                "duman_kanal_mm": round(duman_kanal_mm, 1),
                "sistem_tipi": sistem_tipi,
                "jet_fan_sayisi": jet_fan_sayisi,
                "jet_fan_aralik_m": jet_fan_aralik_m if sistem_tipi == "jet_fan" else 0.0,
                "uyarilar": uyarilar,
                "standart": "TS EN 13779 / ASHRAE 62.1 / NFPA 88A",
            }
        except Exception as exc:
            logger.error("Otopark havalandırma hesap hatası: %s", exc, exc_info=True)
            return {"basarili": False, "hata": str(exc)}

    def basinclandirma_merdiven_detayli(
        self,
        proje: str = "Merdiven Basınçlandırma",
        bina_yuksekligi_m: float = 30.0,
        kat_sayisi: int = 10,
        hacim_m3: float = 150.0,
        kapi_adet_kat: int = 1,
        kapi_genislik_m: float = 1.0,
        kapi_yukseklik_m: float = 2.1,
        alt_bosluk_mm: float = 10.0,
        sizma_aralik_mm: float = 3.0,
        basinc_hedef_pa: float = 50.0,
        fan_verim_yuzde: float = 70.0,
        dis_sicaklik_c: float = 35.0,
        ruzgar_hizi_ms: float = 0.0,
        kanal_hizi_ms: float = 10.0,
        emniyet_yuzde: float = 15.0,
        kapi_sizinti_m2_override: float = 0.0,
    ) -> Dict[str, Any]:
        """Merdiven kovası basınçlandırma hesabı (EN 12101-6 / NFPA 92A)."""
        try:
            if kat_sayisi <= 0:
                return {"basarili": False, "hata": "Kat sayısı pozitif olmalıdır."}
            if fan_verim_yuzde <= 0 or kanal_hizi_ms <= 0:
                return {"basarili": False, "hata": "Fan verimi ve kanal hızı pozitif olmalıdır."}
            if dis_sicaklik_c <= -273.15:
                return {"basarili": False, "hata": "Dış sıcaklık mutlak sıfırdan büyük olmalıdır."}

            fan_verim = fan_verim_yuzde / 100.0
            emniyet = max(0.0, emniyet_yuzde) / 100.0
            kapi_cevresi_m = 2.0 * (kapi_genislik_m + kapi_yukseklik_m)
            sizinti_kenar_m2 = kapi_cevresi_m * (sizma_aralik_mm / 1000.0)
            sizinti_alt_m2 = kapi_genislik_m * (alt_bosluk_mm / 1000.0)
            kapi_sizinti_m2 = (
                kapi_sizinti_m2_override if kapi_sizinti_m2_override > 0
                else sizinti_kenar_m2 + sizinti_alt_m2
            )
            toplam_sizinti_m2 = kapi_sizinti_m2 * kat_sayisi * max(1, kapi_adet_kat)

            q_m3s = 0.827 * toplam_sizinti_m2 * math.sqrt(max(basinc_hedef_pa, 0.0))
            ruzgar_basinc_pa = 0.6 * ruzgar_hizi_ms ** 2 if ruzgar_hizi_ms > 0 else 0.0
            delta_p_efektif = basinc_hedef_pa + ruzgar_basinc_pa * 0.5
            rho = 1.293 * (273.15 / (dis_sicaklik_c + 273.15))
            delta_p_duzeltilmis = delta_p_efektif * (rho / 1.2)
            q_m3s = 0.827 * toplam_sizinti_m2 * math.sqrt(max(delta_p_duzeltilmis, 0.0))
            q_m3h = q_m3s * 3600.0

            fan_basinc_pa = delta_p_duzeltilmis + 100.0
            fan_mil_kw = (q_m3s * fan_basinc_pa) / (fan_verim * 1000.0)
            fan_gucu_kw = fan_mil_kw * (1.0 + emniyet)
            kanal_kesit_m2 = q_m3s / kanal_hizi_ms
            kanal_cap_mm = math.sqrt(4.0 * kanal_kesit_m2 / math.pi) * 1000.0
            kapi_alan_m2 = kapi_genislik_m * kapi_yukseklik_m
            kapi_acma_kuvveti_n = 0.02 * kapi_alan_m2 * basinc_hedef_pa + 50.0
            uygun = kapi_acma_kuvveti_n <= 133.0
            hava_degisim = q_m3h / hacim_m3 if hacim_m3 > 0 else 0.0

            uyarilar: List[str] = []
            if kapi_acma_kuvveti_n > 133.0:
                uyarilar.append(f"Kapı açma kuvveti {kapi_acma_kuvveti_n:.1f} N > 133 N (NFPA 92A).")
            if delta_p_duzeltilmis > 60.0:
                uyarilar.append(f"Basınç {delta_p_duzeltilmis:.1f} Pa > 60 Pa; kapı açılması zorlaşır.")
            if kanal_hizi_ms > 10.0:
                uyarilar.append(f"Kanal hızı {kanal_hizi_ms:.1f} m/s > 10 m/s.")

            return {
                "basarili": True,
                "proje": proje,
                "bina_yuksekligi_m": round(bina_yuksekligi_m, 2),
                "kat_sayisi": int(kat_sayisi),
                "hacim_m3": round(hacim_m3, 2),
                "kapi_adet_kat": int(kapi_adet_kat),
                "kapi_genislik_m": round(kapi_genislik_m, 2),
                "kapi_yukseklik_m": round(kapi_yukseklik_m, 2),
                "kapi_cevre_m": round(kapi_cevresi_m, 3),
                "kapi_sizinti_alan_m2": round(kapi_sizinti_m2, 4),
                "toplam_sizinti_alan_m2": round(toplam_sizinti_m2, 4),
                "kapi_sizinti_toplam_m2": round(toplam_sizinti_m2, 4),
                "debi_m3h": round(q_m3h, 2),
                "toplam_debi_m3h": round(q_m3h, 2),
                "basinc_hedef_pa": round(basinc_hedef_pa, 2),
                "ruzgar_basinc_pa": round(ruzgar_basinc_pa, 2),
                "delta_p_efektif_pa": round(delta_p_efektif, 2),
                "hava_yogunlugu_kg_m3": round(rho, 4),
                "basinc_pa": round(delta_p_duzeltilmis, 2),
                "fan_basinc_pa": round(fan_basinc_pa, 2),
                "fan_basinc_mbar": round(fan_basinc_pa / 100.0, 2),
                "fan_mil_gucu_kw": round(fan_mil_kw, 4),
                "fan_gucu_kw": round(fan_gucu_kw, 4),
                "kanal_hizi_ms": round(kanal_hizi_ms, 2),
                "kanal_kesit_m2": round(kanal_kesit_m2, 4),
                "kanal_cap_mm": round(kanal_cap_mm, 1),
                "kapi_alan_m2": round(kapi_alan_m2, 3),
                "kapi_acma_kuvveti_n": round(kapi_acma_kuvveti_n, 2),
                "kapi_kuvvet_N": round(kapi_acma_kuvveti_n, 2),
                "uygun": uygun,
                "uygunluk": "Uygun (NFPA 92A)" if uygun else "Uygun Değil (>133 N)",
                "hava_degisim": round(hava_degisim, 2),
                "uyarilar": uyarilar,
                "standart": "TS EN 12101-6 / NFPA 92A",
            }
        except Exception as exc:
            logger.error("Merdiven basınçlandırma hesap hatası: %s", exc, exc_info=True)
            return {"basarili": False, "hata": str(exc)}

    def basinclandirma_asansor_detayli(
        self,
        proje: str = "Asansör Basınçlandırma",
        bina_yuksekligi_m: float = 30.0,
        kat_sayisi: int = 10,
        hacim_m3: float = 120.0,
        kapi_adet_kat: int = 1,
        kapi_genislik_m: float = 1.2,
        kapi_yukseklik_m: float = 2.1,
        alt_bosluk_mm: float = 15.0,
        sizma_aralik_mm: float = 4.0,
        asansor_hizi_ms: float = 1.0,
        kabin_alani_m2: float = 2.5,
        basinc_hedef_pa: float = 50.0,
        fan_verim_yuzde: float = 70.0,
        dis_sicaklik_c: float = 35.0,
        ruzgar_hizi_ms: float = 0.0,
        kanal_hizi_ms: float = 10.0,
        emniyet_yuzde: float = 15.0,
        kapi_sizinti_m2_override: float = 0.0,
    ) -> Dict[str, Any]:
        """Asansör kuyusu basınçlandırma + piston etkisi (EN 12101-6)."""
        try:
            if kat_sayisi <= 0:
                return {"basarili": False, "hata": "Kat sayısı pozitif olmalıdır."}
            if fan_verim_yuzde <= 0 or kanal_hizi_ms <= 0:
                return {"basarili": False, "hata": "Fan verimi ve kanal hızı pozitif olmalıdır."}
            if dis_sicaklik_c <= -273.15:
                return {"basarili": False, "hata": "Dış sıcaklık mutlak sıfırdan büyük olmalıdır."}

            fan_verim = fan_verim_yuzde / 100.0
            emniyet = max(0.0, emniyet_yuzde) / 100.0
            kapi_cevresi_m = 2.0 * (kapi_genislik_m + kapi_yukseklik_m)
            sizinti_kenar_m2 = kapi_cevresi_m * (sizma_aralik_mm / 1000.0)
            sizinti_alt_m2 = kapi_genislik_m * (alt_bosluk_mm / 1000.0)
            kapi_sizinti_m2 = (
                kapi_sizinti_m2_override if kapi_sizinti_m2_override > 0
                else sizinti_kenar_m2 + sizinti_alt_m2
            )
            toplam_sizinti_m2 = kapi_sizinti_m2 * kat_sayisi * max(1, kapi_adet_kat)

            q_piston_m3s = kabin_alani_m2 * asansor_hizi_ms
            q_kacak_m3s = 0.827 * toplam_sizinti_m2 * math.sqrt(max(basinc_hedef_pa, 0.0))
            q_toplam_m3s = q_kacak_m3s + q_piston_m3s * 0.3
            q_m3h = q_toplam_m3s * 3600.0

            ruzgar_basinc_pa = 0.6 * ruzgar_hizi_ms ** 2 if ruzgar_hizi_ms > 0 else 0.0
            delta_p_efektif = basinc_hedef_pa + ruzgar_basinc_pa * 0.5
            rho = 1.293 * (273.15 / (dis_sicaklik_c + 273.15))
            delta_p_duzeltilmis = delta_p_efektif * (rho / 1.2)
            q_kacak_m3s = 0.827 * toplam_sizinti_m2 * math.sqrt(max(delta_p_duzeltilmis, 0.0))
            q_toplam_m3s = q_kacak_m3s + q_piston_m3s * 0.3
            q_m3h = q_toplam_m3s * 3600.0

            fan_basinc_pa = delta_p_duzeltilmis + 120.0
            fan_mil_kw = (q_toplam_m3s * fan_basinc_pa) / (fan_verim * 1000.0)
            fan_gucu_kw = fan_mil_kw * (1.0 + emniyet)
            kanal_kesit_m2 = q_toplam_m3s / kanal_hizi_ms
            kanal_cap_mm = math.sqrt(4.0 * kanal_kesit_m2 / math.pi) * 1000.0
            kapi_alan_m2 = kapi_genislik_m * kapi_yukseklik_m
            kapi_acma_kuvveti_n = 0.02 * kapi_alan_m2 * basinc_hedef_pa + 50.0
            uygun = kapi_acma_kuvveti_n <= 133.0
            hava_degisim = q_m3h / hacim_m3 if hacim_m3 > 0 else 0.0

            uyarilar: List[str] = []
            if kapi_acma_kuvveti_n > 133.0:
                uyarilar.append(f"Kapı açma kuvveti {kapi_acma_kuvveti_n:.1f} N > 133 N (NFPA 92A).")
            if delta_p_duzeltilmis > 60.0:
                uyarilar.append(f"Basınç {delta_p_duzeltilmis:.1f} Pa > 60 Pa; kapı açılması zorlaşır.")
            if kanal_hizi_ms > 10.0:
                uyarilar.append(f"Kanal hızı {kanal_hizi_ms:.1f} m/s > 10 m/s.")

            return {
                "basarili": True,
                "proje": proje,
                "bina_yuksekligi_m": round(bina_yuksekligi_m, 2),
                "kat_sayisi": int(kat_sayisi),
                "hacim_m3": round(hacim_m3, 2),
                "kapi_adet_kat": int(kapi_adet_kat),
                "kapi_genislik_m": round(kapi_genislik_m, 2),
                "kapi_yukseklik_m": round(kapi_yukseklik_m, 2),
                "kapi_cevre_m": round(kapi_cevresi_m, 3),
                "kapi_sizinti_alan_m2": round(kapi_sizinti_m2, 4),
                "toplam_sizinti_alan_m2": round(toplam_sizinti_m2, 4),
                "kapi_sizinti_toplam_m2": round(toplam_sizinti_m2, 4),
                "debi_kacak_m3h": round(q_kacak_m3s * 3600.0, 2),
                "debi_piston_m3h": round(q_piston_m3s * 3600.0, 2),
                "debi_m3h": round(q_m3h, 2),
                "toplam_debi_m3h": round(q_m3h, 2),
                "basinc_hedef_pa": round(basinc_hedef_pa, 2),
                "ruzgar_basinc_pa": round(ruzgar_basinc_pa, 2),
                "delta_p_efektif_pa": round(delta_p_efektif, 2),
                "hava_yogunlugu_kg_m3": round(rho, 4),
                "basinc_pa": round(delta_p_duzeltilmis, 2),
                "fan_basinc_pa": round(fan_basinc_pa, 2),
                "fan_basinc_mbar": round(fan_basinc_pa / 100.0, 2),
                "fan_mil_gucu_kw": round(fan_mil_kw, 4),
                "fan_gucu_kw": round(fan_gucu_kw, 4),
                "kanal_hizi_ms": round(kanal_hizi_ms, 2),
                "kanal_kesit_m2": round(kanal_kesit_m2, 4),
                "kanal_cap_mm": round(kanal_cap_mm, 1),
                "kapi_alan_m2": round(kapi_alan_m2, 3),
                "kapi_acma_kuvveti_n": round(kapi_acma_kuvveti_n, 2),
                "kapi_kuvvet_N": round(kapi_acma_kuvveti_n, 2),
                "uygun": uygun,
                "uygunluk": "Uygun (NFPA 92A)" if uygun else "Uygun Değil (>133 N)",
                "hava_degisim": round(hava_degisim, 2),
                "uyarilar": uyarilar,
                "standart": "TS EN 12101-6 / NFPA 92A",
            }
        except Exception as exc:
            logger.error("Asansör basınçlandırma hesap hatası: %s", exc, exc_info=True)
            return {"basarili": False, "hata": str(exc)}

    # =================================================================
    #  FAZ 3 - DUMAN KONTROL
    # =================================================================

    def duman_kontrolu(self,
                        mahal_tipi: str = "kat",
                        hacim_m3: float = 200.0,
                        kat_sayisi: int = 1) -> Dict[str, Any]:
        """
        Duman kontrol hesabi (TS EN 12101).

        Parametreler
        ------------
        mahal_tipi : 'kat', 'koridor', 'atriyum', 'merdiven', 'ozel'
        hacim_m3   : Mahal hacmi (m3)
        kat_sayisi : Kat sayisi (bazi mahaller icin)

        Donus
        -----
        dict - debi, hava degisim, uyarilar
        """
        try:
            from data.references.havalandirma_katalog import DUMAN_KONTROL
        except Exception:
            DUMAN_KONTROL = {}

        if hacim_m3 <= 0:
            return {"toplam_debi_m3h": 0.0, "uyarilar": ["Gecersiz hacim."],
                    "standart": "TS EN 12101"}

        Q_toplam = 0.0
        degisim = 0.0
        aciklama = ""

        if mahal_tipi == "kat":
            g = DUMAN_KONTROL.get("kat_duman_tahliye", {})
            degisim = float(g.get("hava_degisim_min", 10.0))
            Q_toplam = hacim_m3 * degisim
            aciklama = "Kat duman tahliye"

        elif mahal_tipi == "koridor":
            g = DUMAN_KONTROL.get("koridor_duman_tahliye", {})
            degisim = float(g.get("hava_degisim_min", 8.0))
            Q_min = float(g.get("debi_min_m3h", 3000.0))
            Q_toplam = max(hacim_m3 * degisim, Q_min)
            aciklama = "Koridor duman tahliye"

        elif mahal_tipi == "atriyum":
            g = DUMAN_KONTROL.get("atriyum", {})
            degisim = float(g.get("hava_degisim_min", 4.0))
            Q_min = float(g.get("tahliye_kapasitesi_m3h", 20000.0))
            Q_toplam = max(hacim_m3 * degisim, Q_min)
            aciklama = "Atriyum duman tahliye"

        elif mahal_tipi == "merdiven":
            g = DUMAN_KONTROL.get("merdiven_kovasi", {})
            degisim = float(g.get("hava_degisim_min", 6.0))
            Q_toplam = hacim_m3 * degisim
            aciklama = "Merdiven kovasi duman tahliye"

        elif mahal_tipi == "ozel":
            # Ozel mahal - yangin pompa dairesi gibi
            Q_toplam = hacim_m3 * 12.0
            degisim = 12.0
            aciklama = "Ozel mahal (yangin pompa vb.)"

        else:
            return {"toplam_debi_m3h": 0.0,
                    "uyarilar": [f"Bilinmeyen mahal tipi: {mahal_tipi}"],
                    "standart": "TS EN 12101"}

        # Fan gucu
        dP = 500.0
        verim = 0.58
        fan_gucu = (Q_toplam * dP) / (3600 * verim * 1000) if Q_toplam > 0 else 0.0

        uyarilar = []

        return {
            "toplam_debi_m3h": Q_toplam,
            "hava_degisim": degisim,
            "hacim_m3": hacim_m3,
            "fan_gucu_kw": fan_gucu,
            "mahal_tipi": mahal_tipi,
            "aciklama": aciklama,
            "uyarilar": uyarilar,
            "standart": "TS EN 12101",
        }
    # =================================================================
    #  FAZ 4 - HESAPLA V6 + PSIKROMETRI + BOM + RAPOR
    # =================================================================

    def hesapla_v6(self,
                   sistem: KanalSistemi,
                   fan_verim: float = 0.65,
                   fan_tipi: str = "santrifuj_radyal",
                   ses_hesapla: bool = True,
                   fan_sec_aktif: bool = True) -> HesapSonucu:
        """
        Genisletilmis hesap (v6) - eski hesapla() + sac + ses + fan.

        Parametreler
        ------------
        sistem         : KanalSistemi
        fan_verim      : Fan verimi (varsayilan 0.65)
        fan_tipi       : Fan tipi (katalog anahtari)
        ses_hesapla    : Ses seviyesi hesapla mi?
        fan_sec_aktif  : Fan secimi yap mi?

        Donus
        -----
        HesapSonucu - zenginlestirilmis (sac, ses, fan_secimi dolu)
        """
        # 1) Eski hesabi cagir
        sonuc = self.hesapla(sistem, fan_verim=fan_verim)

        # 2) Sac kalinligi + agirlik
        try:
            toplam_agirlik = self.segment_sac_bilgisi_guncelle(sistem)
            sonuc.toplam_sac_agirligi_kg = toplam_agirlik
            # Segment bazli sac kalinliklari
            for seg in sistem.segmentler:
                if seg.sac_kalinligi_mm is not None:
                    sonuc.sac_kalinliklari[seg.no] = seg.sac_kalinligi_mm
        except Exception as e:
            sonuc.uyarilar.append(f"Sac hesabi hatasi: {e}")

        # 3) Ses seviyesi
        if ses_hesapla:
            try:
                ses = self.ses_seviyesi(sistem)
                sonuc.ses_seviyesi_db = ses.get("toplam_db")
                sonuc.nr_degerlendirme = ses.get("degerlendirme", "")
                # Limit asimi uyarisi
                lim = ses.get("nr_limit", {})
                kabul = lim.get("kabul", 40)
                if sonuc.ses_seviyesi_db and sonuc.ses_seviyesi_db > kabul:
                    sonuc.uyarilar.append(
                        f"Ses: {sonuc.ses_seviyesi_db:.1f} dB > {kabul} dB "
                        f"(mahal: {ses.get('mahal_tipi', '?')})"
                    )
                # Segment bazli ses
                for seg in sistem.segmentler:
                    if seg.hesap_hiz and seg.hesap_hiz > 0:
                        db = 20.0 * math.log10(seg.hesap_hiz) + 30.0
                        seg.ses_seviyesi_db = db
            except Exception as e:
                sonuc.uyarilar.append(f"Ses hesabi hatasi: {e}")

        # 4) Fan secimi
        if fan_sec_aktif and sonuc.fan_debisi_m3h > 0 and sonuc.toplam_emniyetli_pa > 0:
            try:
                fs = self.fan_sec(
                    debi_m3h=sonuc.fan_debisi_m3h,
                    basinc_pa=sonuc.toplam_emniyetli_pa,
                    fan_tipi=fan_tipi,
                )
                sonuc.fan_secimi = fs
            except Exception as e:
                sonuc.uyarilar.append(f"Fan secim hatasi: {e}")

        # 5) Yalitim alani
        try:
            sonuc.toplam_yalitim_m2 = self._toplam_yalitim_m2(sistem)
        except Exception as e:
            sonuc.uyarilar.append(f"Yalitim hesabi hatasi: {e}")

        return sonuc

    def _toplam_yalitim_m2(self, sistem: KanalSistemi) -> float:
        """Tum segmentlerin yalitim alanini hesaplar (m2)."""
        toplam = 0.0
        for seg in sistem.segmentler:
            if not getattr(seg, 'yalitim_kalinlik_mm', 0) or seg.yalitim_kalinlik_mm <= 0:
                continue
            # Cevre (m)
            if seg.kesit_tipi.value == "yuvarlak":
                cap_m = (seg.cap_mm or 0) / 1000.0
                if cap_m <= 0:
                    continue
                cevre_m = math.pi * cap_m
            else:
                en_m = (seg.en_mm or 0) / 1000.0
                boy_m = (seg.boy_mm or 0) / 1000.0
                if en_m <= 0 or boy_m <= 0:
                    continue
                cevre_m = 2.0 * (en_m + boy_m)
            toplam += cevre_m * seg.uzunluk_m
        return toplam

    # =================================================================
    #  PSIKROMETRI
    # =================================================================

    def psikrometri(self,
                    T_kuru_C: float,
                    RH: float,
                    P_atm: float = 101325.0) -> Dict[str, Any]:
        """
        Nemli hava ozellikleri (ASHRAE Fundamentals Ch.1).

        Parametreler
        ------------
        T_kuru_C : Kuru termometre sicakligi (C)
        RH       : Bagil nem (%, 0-100)
        P_atm    : Atmosfer basinci (Pa)

        Donus
        -----
        {
            "T_kuru_C": ...,
            "T_yas_C": ...,
            "RH": ...,
            "ozgul_nem_kg_kg": ...,
            "entalpi_kj_kg": ...,
            "ciy_noktasi_C": ...,
            "yogusma_var": bool,
            "hata": str (varsa),
        }
        """
        # Dogrulama
        if not (-50.0 <= T_kuru_C <= 100.0):
            return {"hata": f"Gecersiz sicaklik: {T_kuru_C}"}
        if not (0.0 <= RH <= 100.0):
            return {"hata": f"Gecersiz RH: {RH}"}

        # Doyma basinci (Antoine yaklasimi, -20..100 C)
        def _P_doyma(Tc):
            # Buck denklemi
            return 611.21 * math.exp((18.678 - Tc / 234.5) * (Tc / (257.14 + Tc)))

        P_ws = _P_doyma(T_kuru_C)
        P_w = (RH / 100.0) * P_ws
        P_kuru = max(P_atm - P_w, 1.0)

        # Ozgul nem (kg su / kg kuru hava)
        w = 0.621945 * P_w / P_kuru

        # Entalpi (kJ/kg kuru hava)
        # h = 1.006 * T + w * (2501 + 1.86 * T)
        h = 1.006 * T_kuru_C + w * (2501.0 + 1.86 * T_kuru_C)

        # Ciy noktasi (Magnus yaklasimi)
        # T_dp = (b * alpha) / (a - alpha)
        # alpha = ln(RH/100) + a*T/(b+T)
        a, b = 17.27, 237.7
        alpha = math.log(RH / 100.0) + (a * T_kuru_C) / (b + T_kuru_C)
        T_dp = (b * alpha) / (a - alpha) if (a - alpha) != 0 else T_kuru_C

        # Yas termometre (iteratif, basit yaklasim)
        # T_yas ~ T_kuru - (T_kuru - T_dp) / 3 (kaba)
        T_yas = T_kuru_C - (T_kuru_C - T_dp) / 3.0

        # Yogusma
        yogusma = RH >= 100.0 or T_kuru_C <= T_dp

        return {
            "T_kuru_C": float(T_kuru_C),
            "T_yas_C": float(T_yas),
            "RH": float(RH),
            "ozgul_nem_kg_kg": float(w),
            "entalpi_kj_kg": float(h),
            "ciy_noktasi_C": float(T_dp),
            "P_doyma_Pa": float(P_ws),
            "P_su_Pa": float(P_w),
            "yogusma_var": bool(yogusma),
            "P_atm_Pa": float(P_atm),
        }

    # =================================================================
    #  BOM (MALZEME / KESIF)
    # =================================================================

    def bom_havalandirma(self, sistem: KanalSistemi,
                          sonuc: Optional[HesapSonucu] = None) -> List[Dict[str, Any]]:
        """
        Havalandirma sisteminin malzeme listesi (BOM).

        Parametreler
        ------------
        sistem : KanalSistemi
        sonuc  : HesapSonucu (opsiyonel - sac kalinligi icin)

        Donus
        -----
        [
            {"kalem": "Kanal (galvaniz)", "miktar": 45.3, "birim": "kg", ...},
            ...
        ]
        """
        kalemler = []

        # 1) Kanal saci (segment bazli)
        toplam_sac_kg = 0.0
        for seg in sistem.segmentler:
            # Sac kalinligi yoksa hesapla
            sac_mm = getattr(seg, 'sac_kalinligi_mm', None)
            if sac_mm is None:
                kenar_mm = max(
                    float(seg.en_mm or 0),
                    float(seg.boy_mm or 0),
                    float(seg.cap_mm or 0),
                )
                basinc = float(getattr(sistem, 'basinc_sinifi_pa', 500) or 500)
                sac_mm = self.sac_kalinligi_belirle(basinc, kenar_mm)
                seg.sac_kalinligi_mm = sac_mm

            agirlik = self.sac_agirligi_hesapla(seg)
            toplam_sac_kg += agirlik

        if toplam_sac_kg > 0:
            kalemler.append({
                "kalem": "Kanal (galvaniz sac)",
                "miktar": round(toplam_sac_kg, 2),
                "birim": "kg",
                "aciklama": f"{len(sistem.segmentler)} segment",
            })

        # 2) Fittings
        fitting_sayilari = {}
        for seg in sistem.segmentler:
            for f in seg.fittings:
                tip = getattr(f, 'tip', None) or getattr(f, 'kategori', 'fitting')
                fitting_sayilari[tip] = fitting_sayilari.get(tip, 0) + 1

        for tip, adet in fitting_sayilari.items():
            kalemler.append({
                "kalem": f"Fitting - {tip}",
                "miktar": adet,
                "birim": "adet",
            })

        # 3) Menfezler
        menfez_sayilari = {}
        for seg in sistem.segmentler:
            if not seg.menfez:
                continue
            m = seg.menfez
            anahtar = f"{m.firma or 'Genel'} - {m.katalog_kod or m.tip}"
            if anahtar not in menfez_sayilari:
                menfez_sayilari[anahtar] = {
                    "adet": 0,
                    "tip": m.tip,
                    "olcu": m.olcu_metni,
                }
            menfez_sayilari[anahtar]["adet"] += m.adet

        for anahtar, veri in menfez_sayilari.items():
            kalemler.append({
                "kalem": f"Menfez - {anahtar}",
                "miktar": veri["adet"],
                "birim": "adet",
                "olcu": veri["olcu"],
                "tip": veri["tip"],
            })

        # 4) Yalitim
        yalitim_m2 = self._toplam_yalitim_m2(sistem)
        if yalitim_m2 > 0:
            kalemler.append({
                "kalem": "Kanal yalitimi",
                "miktar": round(yalitim_m2, 2),
                "birim": "m2",
                "aciklama": "Isi/ses yalitimi",
            })

        # 5) Fan (secim varsa)
        if sonuc and sonuc.fan_secimi:
            fs = sonuc.fan_secimi
            kalemler.append({
                "kalem": f"Fan - {fs.tip or 'Santrifuj'}",
                "miktar": 1,
                "birim": "adet",
                "debi_m3h": round(fs.debi_m3h, 1),
                "basinc_pa": round(fs.basinc_pa, 1),
                "motor_gucu_kw": round(fs.motor_gucu_kw, 2),
            })

        # 6) Damper / susturucu
        damper_sayisi = 0
        for seg in sistem.segmentler:
            for f in seg.fittings:
                if "damper" in str(getattr(f, 'tip', '')).lower():
                    damper_sayisi += 1
        if damper_sayisi > 0:
            kalemler.append({
                "kalem": "Damper",
                "miktar": damper_sayisi,
                "birim": "adet",
            })

        return kalemler

    # =================================================================
    #  RAPOR
    # =================================================================

    def rapor_dict(self, sistem: KanalSistemi,
                    sonuc: Optional[HesapSonucu] = None) -> Dict[str, Any]:
        """
        PDF/HTML rapor icin hazir dict.

        Parametreler
        ------------
        sistem : KanalSistemi
        sonuc  : HesapSonucu (yoksa hesapla_v6 ile uretilir)

        Donus
        -----
        {
            "proje": {...},
            "ozet": {...},
            "segmentler": [...],
            "menfezler": [...],
            "bom": [...],
            "uyarilar": [...],
            "tarih": ...,
        }
        """
        from datetime import datetime

        # Sonuc yoksa hesapla
        if sonuc is None:
            sonuc = self.hesapla_v6(sistem)

        # 1) Proje bilgileri
        proje = {
            "proje_adi": sistem.proje_adi,
            "malzeme": sistem.malzeme,
            "kanal_sekli": sistem.kanal_sekli,
            "mahal_tipi": sistem.mahal_tipi,
            "segment_sayisi": len(sistem.segmentler),
            "toplam_uzunluk_m": sistem.toplam_uzunluk_m(),
            "tarih": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }

        # 2) Ozet
        ozet = {
            "toplam_surtunme_pa": round(sonuc.toplam_surtunme_pa, 2),
            "toplam_fitting_pa": round(sonuc.toplam_fitting_pa, 2),
            "toplam_menfez_pa": round(sonuc.toplam_menfez_pa, 2),
            "toplam_cihaz_pa": round(sonuc.toplam_cihaz_pa, 2),
            "toplam_ham_pa": round(sonuc.toplam_ham_pa, 2),
            "toplam_emniyetli_pa": round(sonuc.toplam_emniyetli_pa, 2),
            "emniyet_yuzde": sonuc.emniyet_yuzde,
            "fan_debisi_m3h": round(sonuc.fan_debisi_m3h, 1),
            "fan_gucu_kw": round(sonuc.fan_gucu_kw, 2),
            "toplam_sac_agirligi_kg": round(sonuc.toplam_sac_agirligi_kg, 2),
            "toplam_yalitim_m2": round(sonuc.toplam_yalitim_m2, 2),
            "ses_seviyesi_db": sonuc.ses_seviyesi_db,
            "nr_degerlendirme": sonuc.nr_degerlendirme,
        }

        # 3) Segmentler
        segmentler = []
        for seg in sistem.segmentler:
            segmentler.append({
                "no": seg.no,
                "uzunluk_m": seg.uzunluk_m,
                "debi_m3h": seg.debi_m3h,
                "kesit": seg.kesit_metni,
                "hiz_ms": round(seg.hesap_hiz, 2) if seg.hesap_hiz else 0.0,
                "sac_kalinligi_mm": getattr(seg, 'sac_kalinligi_mm', None),
                "deltaP_surt_pa": round(seg.deltaP_surt, 2),
                "deltaP_fit_pa": round(seg.deltaP_fit, 2),
                "fittings_sayisi": len(seg.fittings),
                "menfez": seg.menfez.olcu_metni if seg.menfez else None,
            })

        # 4) Menfezler (ozet)
        menfezler = []
        for seg in sistem.segmentler:
            if seg.menfez:
                m = seg.menfez
                menfezler.append({
                    "segment": seg.no,
                    "firma": m.firma,
                    "kod": m.katalog_kod,
                    "tip": m.tip,
                    "olcu": m.olcu_metni,
                    "adet": m.adet,
                    "debi_m3h": m.debi_m3h,
                    "deltaP_pa": round(m.deltaP_toplam, 2),
                    "nr_db": m.katalog_nr,
                })

        # 5) BOM
        bom = self.bom_havalandirma(sistem, sonuc)

        # 6) Fan secimi
        fan_sec = None
        if sonuc.fan_secimi:
            fs = sonuc.fan_secimi
            fan_sec = {
                "tip": fs.tip,
                "marka": fs.marka,
                "model": fs.model,
                "debi_m3h": round(fs.debi_m3h, 1),
                "basinc_pa": round(fs.basinc_pa, 1),
                "verim": fs.verim,
                "mil_gucu_kw": round(fs.mil_gucu_kw, 3),
                "motor_gucu_kw": round(fs.motor_gucu_kw, 2),
                "ses_db": fs.ses_db,
            }

        return {
            "proje": proje,
            "ozet": ozet,
            "segmentler": segmentler,
            "menfezler": menfezler,
            "fan_secimi": fan_sec,
            "bom": bom,
            "uyarilar": list(sonuc.uyarilar),
        }


        Q_toplam = 0.0
        degisim = 0.0
        aciklama = ""

        if mahal_tipi == "kat":
            g = DUMAN_KONTROL.get("kat_duman_tahliye", {})
            degisim = float(g.get("hava_degisim_min", 10.0))
            Q_toplam = hacim_m3 * degisim
            aciklama = "Kat duman tahliye"

        elif mahal_tipi == "koridor":
            g = DUMAN_KONTROL.get("koridor_duman_tahliye", {})
            degisim = float(g.get("hava_degisim_min", 8.0))
            Q_min = float(g.get("debi_min_m3h", 3000.0))
            Q_toplam = max(hacim_m3 * degisim, Q_min)
            aciklama = "Koridor duman tahliye"

        elif mahal_tipi == "atriyum":
            g = DUMAN_KONTROL.get("atriyum", {})
            degisim = float(g.get("hava_degisim_min", 4.0))
            Q_min = float(g.get("tahliye_kapasitesi_m3h", 20000.0))
            Q_toplam = max(hacim_m3 * degisim, Q_min)
            aciklama = "Atriyum duman tahliye"

        elif mahal_tipi == "merdiven":
            g = DUMAN_KONTROL.get("merdiven_kovasi", {})
            degisim = float(g.get("hava_degisim_min", 6.0))
            Q_toplam = hacim_m3 * degisim
            aciklama = "Merdiven kovasi duman tahliye"

        elif mahal_tipi == "ozel":
            # Ozel mahal - yangin pompa dairesi gibi
            Q_toplam = hacim_m3 * 12.0
            degisim = 12.0
            aciklama = "Ozel mahal (yangin pompa vb.)"

        else:
            return {"toplam_debi_m3h": 0.0,
                    "uyarilar": [f"Bilinmeyen mahal tipi: {mahal_tipi}"],
                    "standart": "TS EN 12101"}

        # Fan gucu
        dP = 500.0
        verim = 0.58
        fan_gucu = (Q_toplam * dP) / (3600 * verim * 1000) if Q_toplam > 0 else 0.0

        uyarilar = []

        return {
            "toplam_debi_m3h": Q_toplam,
            "hava_degisim": degisim,
            "hacim_m3": hacim_m3,
            "fan_gucu_kw": fan_gucu,
            "mahal_tipi": mahal_tipi,
            "aciklama": aciklama,
            "uyarilar": uyarilar,
            "standart": "TS EN 12101",
        }





# =====================================================================
#  MODÜL SEVİYESİ KISAYOL
# =====================================================================
def hesapla(sistem: KanalSistemi, fan_verim: float = 0.65) -> HesapSonucu:
    """Tek satırda hesap — motor örneği oluşturmaya gerek yok."""
    return HavalandirmaMotoru().hesapla(sistem, fan_verim=fan_verim)





# =====================================================================
#  MODÜL SEVİYESİ KISAYOL
# =====================================================================
def hesapla(sistem: KanalSistemi, fan_verim: float = 0.65) -> HesapSonucu:
    """Tek satırda hesap — motor örneği oluşturmaya gerek yok."""
    return HavalandirmaMotoru().hesapla(sistem, fan_verim=fan_verim)