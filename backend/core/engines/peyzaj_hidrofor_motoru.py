# core/engines/peyzaj_hidrofor_motoru.py
"""
Peyzaj Hidroforu Hesap Motoru
UI'dan bagimsiz. Sadece dict/dataclass alir, HesapSonucu dondurur.

Standartlar:
- TS EN 12484-1/2/3
- ASABE/ICC 802-2014
- ICC GG127-14
- DIN 1988
- FAO-56
"""

import math
import logging
from typing import Dict, List, Optional

from data.references.peyzaj_katalog import (
    BITKI_KATSAYILARI, ET0_TURKIYE, SPRINKLER_KATALOGU,
    YERLESIM_DUZENLERI, TOPRAK_INFILTRASYON, LIMITLER,
    BORU_PURUZLULUK_MM, BORU_IC_CAPLARI_PEYZAJ, FITTING_ZETA,
    STANDARTLAR, RAPOR_BASLIK, RAPOR_ALTBASLIK, PIK_AY_INDEKS,
    sprinkler_debisi, et0_degeri, kc_degeri, yogunluk_katsayisi,
    toprak_infiltrasyon, boru_ic_cap, fitting_zeta,
)
from core.models.peyzaj_hidrofor import (
    BitkiAlani, SprinklerSecimi, ZonBilgisi, HidroforGirdi, HesapSonucu,
)

logger = logging.getLogger(__name__)

G = 9.81
RHO_SU = 1000.0     # kg/m3
NU_SU = 1.0e-6      # kinematik viskozite m2/s (20 C)


class PeyzajHidroforMotoru:
    """Peyzaj sulama hidrofor hesap motoru."""

    # =========================================================
    # 1. BITKI SU IHTIYACI
    # =========================================================

    def bitki_su_ihtiyaci(
        self,
        bitkiler: List[BitkiAlani],
        bolge: str,
        ay: int = PIK_AY_INDEKS,
        yagis_katki_yuzde: float = 0.0,
        sulama_verimi_yuzde: float = 80.0,
    ) -> Dict:
        """
        FAO-56 bazli bitki su ihtiyaci (katalog ET0 kullanir).
        Ea: damla %90, sprinkler %75-85, ortalama %80.
        """
        et0 = et0_degeri(bolge, ay)
        return self._bitki_su_ihtiyaci_et0(
            bitkiler, et0,
            sulama_verimi_yuzde=sulama_verimi_yuzde,
            yagis_katki_yuzde=yagis_katki_yuzde,
        )

    def _bitki_su_ihtiyaci_et0(
        self,
        bitkiler: List[BitkiAlani],
        et0: float,
        sulama_verimi_yuzde: float = 80.0,
        yagis_katki_yuzde: float = 0.0,
    ) -> Dict:
        """Kullanici tarafindan girilen ET0 ile su ihtiyaci.
        bitki_su_ihtiyaci ile ayni mantik, sadece et0 disaridan.
        """
        toplam_alan = 0.0
        toplam_etc_alan = 0.0
        detay = []

        for b in bitkiler:
            if b.alan_m2 <= 0:
                continue
            kc = kc_degeri(b.bitki_tipi, b.donem)
            etc = et0 * kc
            net = etc * (1 - yagis_katki_yuzde / 100.0)
            brut = net / (sulama_verimi_yuzde / 100.0)
            detay.append({
                "bitki": b.bitki_tipi,
                "alan_m2": b.alan_m2,
                "kc": kc,
                "etc_mm_gun": etc,
                "net_mm_gun": net,
                "brut_mm_gun": brut,
            })
            toplam_alan += b.alan_m2
            toplam_etc_alan += etc * b.alan_m2

        if toplam_alan <= 0:
            return {"hata": "Toplam alan sifir."}

        etc_ort = toplam_etc_alan / toplam_alan
        net_ort = etc_ort * (1 - yagis_katki_yuzde / 100.0)
        brut_ort = net_ort / (sulama_verimi_yuzde / 100.0)
        litre = brut_ort * toplam_alan
        m3_gun = litre / 1000.0

        return {
            "et0_mm_gun": et0,
            "etc_ortalama_mm_gun": etc_ort,
            "net_mm_gun": net_ort,
            "brut_mm_gun": brut_ort,
            "toplam_alan_m2": toplam_alan,
            "toplam_su_m3_gun": m3_gun,
            "detay": detay,
        }

    # =========================================================
    # 2. SPRINKLER YOGUNLUGU VE YERLESIM
    # =========================================================
    def sprinkler_yogunluk(
        self,
        sprinkler_kod: str,
        sprinkler_arasi_m: float,
        sira_arasi_m: float,
        basinc_bar: float,
        yerlesim: str = "kare",
    ) -> Dict:
        """
        Yagis yogunlugu (mm/saat).
        Yogunluk = q * katsayi / (S1 * S2)
        """
        if sprinkler_arasi_m <= 0 or sira_arasi_m <= 0:
            return {"hata": "Aralik sifir olamaz."}

        q_l_saat = sprinkler_debisi(sprinkler_kod, basinc_bar)
        alan_kafa = sprinkler_arasi_m * sira_arasi_m
        katsayi = yogunluk_katsayisi(yerlesim)

        # mm/saat = (l/saat) / m2  -> litre/m2 = mm
        yogunluk = (q_l_saat * katsayi) / alan_kafa

        sp = SPRINKLER_KATALOGU.get(sprinkler_kod, {})
        return {
            "sprinkler_kod": sprinkler_kod,
            "q_l_saat": q_l_saat,
            "alan_kafa_m2": alan_kafa,
            "yogunluk_mm_saat": yogunluk,
            "p_min_bar": sp.get("p_min_bar", 0),
            "p_max_bar": sp.get("p_max_bar", 0),
            "atis_yaricap_m": sp.get("atis_yaricap_m", 0),
            "tip": sp.get("tip", ""),
        }

    # =========================================================
    # 3. ZON HESABI
    # =========================================================
    def zon_hesabi(
        self,
        zon: ZonBilgisi,
        basinc_bar: float,
        toprak_tipi: str,
    ) -> Dict:
        """Bir zonun debisi, yogunlugu ve denetimi."""
        sp = SPRINKLER_KATALOGU.get(zon.sprinkler_kod, {})
        if not sp:
            return {"hata": f"Sprinkler bulunamadi: {zon.sprinkler_kod}"}

        # Zon debisi
        q_kafa = sprinkler_debisi(zon.sprinkler_kod, basinc_bar)
        q_zon_l_saat = q_kafa * zon.sprinkler_adet
        q_zon_m3_saat = q_zon_l_saat / 1000.0

        # Yogunluk
        yog = self.sprinkler_yogunluk(
            zon.sprinkler_kod,
            zon.sprinkler_arasi_m,
            zon.sira_arasi_m,
            basinc_bar,
            zon.yerlesim,
        )

        # Infiltrasyon
        inf_min, inf_max = toprak_infiltrasyon(toprak_tipi)

        # Eğim kritik mi?
        egim_kritik = zon.egim_yuzde >= LIMITLER["egim_kritik_yuzde"]
        if egim_kritik and sp["tip"] in ("rotor", "sprey"):
            yog_max = LIMITLER["egim_dusuk_yogunluk_mm_sa"]
        else:
            yog_max = inf_max

        return {
            "zon_no": zon.zon_no,
            "bitki": zon.bitki_tipi,
            "alan_m2": zon.alan_m2,
            "q_kafa_l_saat": q_kafa,
            "q_zon_m3_saat": q_zon_m3_saat,
            "yogunluk_mm_saat": yog.get("yogunluk_mm_saat", 0),
            "inf_min_mm_saat": inf_min,
            "inf_max_mm_saat": inf_max,
            "egim_kritik": egim_kritik,
            "yog_max_mm_saat": yog_max,
        }

    # =========================================================
    # 4. HIDROLIK HESAP (Darcy-Weisbach)
    # =========================================================
    def hidrolik_hesap(
        self,
        zon: ZonBilgisi,
        q_zon_m3_saat: float,
    ) -> Dict:
        """
        Kritik hat hidrolik kaybi.
        Surtunme (Darcy-Weisbach) + yerel (zeta).
        """
        Q = q_zon_m3_saat / 3600.0                  # m3/s
        d_ic_mm = boru_ic_cap(zon.boru_malzeme, zon.boru_dn)
        d = d_ic_mm / 1000.0                        # m
        A = math.pi * d ** 2 / 4.0
        v = Q / A if A > 0 else 0

        # Reynolds
        Re = v * d / NU_SU if v > 0 else 0

        # Puruzluluk
        eps_mm = BORU_PURUZLULUK_MM.get(zon.boru_malzeme, 0.007)
        eps = eps_mm / 1000.0

        # Surtunme katsayisi (Colebrook-White yaklasik - Swamee-Jain)
        if Re < 2300:
            f = 64 / Re if Re > 0 else 0
        else:
            f = 0.25 / (math.log10(eps / (3.7 * d) + 5.74 / Re ** 0.9)) ** 2

        # Surtunme kaybi (mSS)
        if d > 0 and zon.kritik_hat_uzunluk_m > 0:
            h_f = f * (zon.kritik_hat_uzunluk_m / d) * (v ** 2) / (2 * G)
        else:
            h_f = 0

        # Yerel kayiplar (fittings)
        zeta_toplam = 0.0
        for kod, adet in zon.fitting_listesi.items():
            zeta_toplam += fitting_zeta(kod) * adet

        # Filtre kaybi (bar -> mSS)
        filtre_kayip_m = LIMITLER["filtre_kayip_bar"] * 10.197

        h_yerel = zeta_toplam * (v ** 2) / (2 * G)

        return {
            "Q_m3_s": Q,
            "d_ic_mm": d_ic_mm,
            "v_ms": v,
            "Re": Re,
            "f": f,
            "h_surtunme_m": h_f,
            "zeta_toplam": zeta_toplam,
            "h_yerel_m": h_yerel,
            "filtre_kayip_m": filtre_kayip_m,
            "toplam_kayip_m": h_f + h_yerel + filtre_kayip_m,
        }

    # =========================================================
    # 5. ANA HESAP
    # =========================================================
    def hesapla(
        self,
        bitkiler: List[BitkiAlani],
        zonlar: List[ZonBilgisi],
        girdi: HidroforGirdi,
        sprinkler_p_bar: float = 3.0,
    ) -> HesapSonucu:
        """
        Ana hesap akisi:
        1) Bitki su ihtiyaci
        2) Zon debisi/yogunluk
        3) Kritik hat hidrolik
        4) HMT
        5) Pompa secimi
        6) Denetim
        """
        sonuc = HesapSonucu()
        uyarilar: List[Dict] = []

        # --- 1. Su ihtiyaci (ET0 override kontrolu)
        et0_override = getattr(girdi, 'et0_override_mm_gun', None)

        if et0_override is not None and et0_override > 0:
            # Kullanici ET0'i manuel girdi - katalog yerine bunu kullan
            su = self._bitki_su_ihtiyaci_et0(
                bitkiler, et0_override,
                sulama_verimi_yuzde=80.0,
            )
        else:
            # Katalog degerini kullan
            su = self.bitki_su_ihtiyaci(
                bitkiler, girdi.bolge, girdi.ay,
                sulama_verimi_yuzde=80.0,
            )
        if "hata" in su:
            sonuc.hata_var = True
            sonuc.uyarilar.append({"seviye": "HATA", "mesaj": su["hata"], "oneri": ""})
            return sonuc

        sonuc.toplam_et0_mm_gun = su["et0_mm_gun"]
        sonuc.toplam_etc_mm_gun = su["etc_ortalama_mm_gun"]
        sonuc.toplam_net_ihtiyac_mm_gun = su["net_mm_gun"]
        sonuc.toplam_brut_ihtiyac_mm_gun = su["brut_mm_gun"]
        sonuc.toplam_su_ihtiyaci_m3_gun = su["toplam_su_m3_gun"]

        # --- 2. Zonlar
        zon_detaylari = []
        toplam_debi = 0.0
        toplam_spr = 0

        for z in zonlar:
            zh = self.zon_hesabi(z, sprinkler_p_bar, z.toprak_tipi)
            if "hata" in zh:
                uyarilar.append({"seviye": "HATA", "mesaj": zh["hata"],
                                 "oneri": f"Zon {z.zon_no} sprinkler kodunu kontrol edin."})
                continue
            zon_detaylari.append(zh)
            toplam_debi += zh["q_zon_m3_saat"]
            toplam_spr += z.sprinkler_adet

            # Yogunluk denetimi
            if zh["yogunluk_mm_saat"] > zh["yog_max_mm_saat"]:
                uyarilar.append({
                    "seviye": "UYARI",
                    "mesaj": f"Zon {z.zon_no}: Yogunluk {zh['yogunluk_mm_saat']:.1f} > limit {zh['yog_max_mm_saat']:.1f} mm/sa",
                    "oneri": "Araliklari buyutun veya kucuk nozzle secin.",
                })

        sonuc.zonlar = zon_detaylari
        sonuc.toplam_zon_sayisi = len(zonlar)
        sonuc.toplam_sprinkler = toplam_spr

        # Es zamanli zon debisi
        N_es = max(1, girdi.es_zamanli_zon)
        q_es_zamanli = toplam_debi / max(1, len(zonlar)) * N_es if zonlar else 0.0
        q_sistem = q_es_zamanli * (1 + girdi.emniyet_debi_yuzde / 100.0)
        sonuc.toplam_debi_m3_saat = q_sistem

        # --- 3. Kritik zon secimi (en uzun + en yuksek)
        if zonlar:
            kritik = max(zonlar, key=lambda z: z.kritik_hat_uzunluk_m + z.kot_farki_m * 3)
            sonuc.kritik_zon_no = kritik.zon_no
            hh = self.hidrolik_hesap(kritik, q_sistem)
            sonuc.hgeo_m = kritik.kot_farki_m
            sonuc.surtunme_kaybi_m = hh["h_surtunme_m"]
            sonuc.yerel_kayip_m = hh["h_yerel_m"] + hh["filtre_kayip_m"]
            sonuc.kalan_basinc_m = sprinkler_p_bar * 10.197

            # HMT = Hgeo + J + Pr + 5
            cekvalf_pay = 5.0 if girdi.cekvalf_var else 0.0
            hmt = (sonuc.hgeo_m + sonuc.surtunme_kaybi_m + sonuc.yerel_kayip_m
                   + sonuc.kalan_basinc_m + cekvalf_pay)
            sonuc.hmt_m = hmt * (1 + girdi.emniyet_basinc_yuzde / 100.0)

            # Pompa
            sonuc.pompa_debi_m3_saat = q_sistem
            sonuc.pompa_basinc_m = sonuc.hmt_m
            sonuc.pompa_basinc_bar = sonuc.hmt_m * 0.0980665
            sonuc.devreye_girme_bar = sonuc.pompa_basinc_bar
            sonuc.devreden_cikma_bar = (sonuc.pompa_basinc_bar
                                        + LIMITLER["hidrofor_on_off_fark_bar"])

            # Hidrolik hiz denetimi
            if hh["v_ms"] > LIMITLER["hiz_ana_hat_max"]:
                uyarilar.append({
                    "seviye": "UYARI",
                    "mesaj": f"Kritik zon boru hizi {hh['v_ms']:.2f} m/s > {LIMITLER['hiz_ana_hat_max']} m/s",
                    "oneri": "Boru DN buyutun.",
                })

            # Statik basinc denetimi
            if sonuc.devreden_cikma_bar > LIMITLER["statik_ust_sinir_bar"]:
                uyarilar.append({
                    "seviye": "UYARI",
                    "mesaj": f"Devreden cikma {sonuc.devreden_cikma_bar:.2f} bar > 5 bar",
                    "oneri": "Basinc kirici vana kullanin veya pompayi bolun.",
                })

        # --- 4. Kot farki zon ayrimi
        if zonlar:
            kotlar = [z.kot_farki_m for z in zonlar]
            if max(kotlar) - min(kotlar) > LIMITLER["kot_farki_zon_ayrim_m"]:
                uyarilar.append({
                    "seviye": "BILGI",
                    "mesaj": f"Kot farki {max(kotlar)-min(kotlar):.1f} m > 6 m",
                    "oneri": "Yuksek ve alcak kotlar ayri zonlanmali (TS EN 12484-2).",
                })

        # --- 5. Geri akis korumasi
        if girdi.su_kaynagi == "sebeke" and not girdi.cekvalf_var:
            uyarilar.append({
                "seviye": "HATA",
                "mesaj": "Sebeke baglantisi + cekvalf yok",
                "oneri": "Geri akis korumasi zorunlu (ICC GG127-14).",
            })
            sonuc.hata_var = True

        sonuc.uyarilar = uyarilar
        sonuc.basarili = not sonuc.hata_var
        sonuc.rapor_metni = self._rapor_olustur(sonuc, bitkiler, zonlar, girdi)
        return sonuc

    # =========================================================
    # 6. RAPOR
    # =========================================================
    def _rapor_olustur(
        self,
        s: HesapSonucu,
        bitkiler: List[BitkiAlani],
        zonlar: List[ZonBilgisi],
        girdi: HidroforGirdi,
    ) -> str:
        L = []
        L.append("=" * 70)
        L.append(RAPOR_BASLIK)
        L.append(RAPOR_ALTBASLIK)
        L.append("=" * 70)
        L.append("")

        # 1. Proje
        L.append("1. PROJE BILGILERI")
        L.append("-" * 70)
        L.append(f"  Bolge           : {girdi.bolge}")
        L.append(f"  Tasarim Ayi     : {girdi.ay}")
        L.append(f"  Su Kaynagi      : {girdi.su_kaynagi}")
        L.append(f"  Cekvalf         : {'VAR' if girdi.cekvalf_var else 'YOK'}")
        L.append(f"  Es Zamanli Zon  : {girdi.es_zamanli_zon}")
        L.append("")

        # 2. Standartlar
        L.append("2. TASARIM STANDARTLARI")
        L.append("-" * 70)
        for k, v in STANDARTLAR.items():
            L.append(f"  - {v}")
        L.append("")

        # 3. Su ihtiyaci
        L.append("3. BITKI SU IHTIYACI (FAO-56)")
        L.append("-" * 70)
        L.append(f"  ET0 (bolge/ay)          : {s.toplam_et0_mm_gun:.2f} mm/gun")
        L.append(f"  Agirlikli ETc           : {s.toplam_etc_mm_gun:.2f} mm/gun")
        L.append(f"  Net ihtiyac             : {s.toplam_net_ihtiyac_mm_gun:.2f} mm/gun")
        L.append(f"  Brut ihtiyac (Ea=80%)   : {s.toplam_brut_ihtiyac_mm_gun:.2f} mm/gun")
        L.append(f"  Toplam su ihtiyaci      : {s.toplam_su_ihtiyaci_m3_gun:.2f} m3/gun")
        L.append("")

        # 4. Zonlar
        L.append("4. ZON DETAYLARI")
        L.append("-" * 70)
        for z in s.zonlar:
            L.append(f"  Zon {z['zon_no']:>2} | {z['bitki']:<10} | "
                     f"Alan={z['alan_m2']:>7.1f} m2 | "
                     f"Q={z['q_zon_m3_saat']:.2f} m3/sa | "
                     f"Yogunluk={z['yogunluk_mm_saat']:.1f} mm/sa")
        L.append("")

        # 5. Hidrolik
        L.append("5. HIDROLIK HESAP (Kritik Zon)")
        L.append("-" * 70)
        L.append(f"  Kritik Zon No        : {s.kritik_zon_no}")
        L.append(f"  Hgeo (kot farki)     : {s.hgeo_m:.2f} m")
        L.append(f"  Surtunme kaybi       : {s.surtunme_kaybi_m:.3f} m")
        L.append(f"  Yerel + filtre       : {s.yerel_kayip_m:.3f} m")
        L.append(f"  Kalan basinc (Pr)    : {s.kalan_basinc_m:.2f} m")
        L.append(f"  HMT (toplam)         : {s.hmt_m:.2f} mSS")
        L.append("")

        # 6. Pompa
        L.append("6. HIDROFOR SECIMI")
        L.append("-" * 70)
        L.append(f"  Pompa Debisi         : {s.pompa_debi_m3_saat:.2f} m3/saat")
        L.append(f"  Pompa Basinci        : {s.pompa_basinc_m:.2f} mSS = {s.pompa_basinc_bar:.2f} bar")
        L.append(f"  Devreye Girme        : {s.devreye_girme_bar:.2f} bar")
        L.append(f"  Devreden Cikma       : {s.devreden_cikma_bar:.2f} bar")
        L.append("")

        # 7. Denetim
        L.append("7. DENETIMLER")
        L.append("-" * 70)
        if not s.uyarilar:
            L.append("  [OK] Tum denetimler basarili.")
        else:
            for u in s.uyarilar:
                L.append(f"  [{u['seviye']}] {u['mesaj']}")
                if u.get("oneri"):
                    L.append(f"         -> {u['oneri']}")
        L.append("")
        L.append("=" * 70)
        L.append("Rapor sonu.")
        return "\n".join(L)