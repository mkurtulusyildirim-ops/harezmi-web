# core/engines/klima_santrali_motoru.py
"""
Klima Santrali (AHU) hesap motoru.

Sorumluluklar:
  * Psikrometrik noktalar (Psychro ile)
  * Karışım havası (taze < 100%)
  * Yaz: SupplyAirOptimizer ile soğutma + debi + SHR + ADP
  * Kış: WinterHeatingCalculator ile ısıtma + nemlendirme
  * Hücre bazlı hesap (filtre BK, batarya, fan gücü, ...)
  * Toplam ESP
  * Formül metni
  * KlimaSantraliSonuc döner

Bu motor UI'yi BİLMEZ. Sadece KlimaSantrali alır, sonucu döner.
"""

from __future__ import annotations
import logging
from typing import Dict, Any, List

from core.thermo import Psychro
from core.sizing import SupplyAirOptimizer, WinterHeatingCalculator
from core.models.klima_santrali import (
    KlimaSantrali, KlimaSantraliSonuc, Hucre, HucreTipi,
    CevrimTipi, YukKaynagi,
)
from data.references import klima_santrali_katalog as kat

logger = logging.getLogger(__name__)

# kcal/h <-> W dönüşümü
KCALH_TO_W = 1.163


class KlimaSantraliMotoru:
    """Klima santrali hesap motoru."""

    def __init__(self):
        self._son_uyarilar: List[str] = []

    # =================================================================
    #  ANA HESAP
    # =================================================================
    def hesapla(self, ks: KlimaSantrali) -> KlimaSantraliSonuc:
        """Tam klima santrali hesabı."""
        self._son_uyarilar = []

        # 1. Validasyon
        if not ks.tam_mi():
            raise ValueError(
                f"Klima santrali hesaplama için uygun değil: {ks.ozet()}"
            )

        # 2. Psikrometrik giriş
        rho = Psychro.air_density(ks.rakim_m)
        x_m_yaz = Psychro.humidity_ratio(ks.mahal_yaz_kt, ks.mahal_yaz_rh)
        x_m_kis = Psychro.humidity_ratio(ks.mahal_kis_kt, ks.mahal_kis_rh)
        x_d_kis = Psychro.humidity_ratio(ks.dis_kis_kt, 80.0)
        x_d_yaz = Psychro.outdoor_humidity_ratio(ks.dis_yaz_kt, ks.dis_yaz_yt)

        # 3. Karışım
        (t_giris_yaz, x_giris_yaz,
         t_giris_kis, x_giris_kis,
         t_karisim_yaz, x_karisim_yaz) = self._karisim_hesapla(
            ks, x_m_yaz, x_m_kis, x_d_yaz, x_d_kis
        )
        h_giris_yaz = Psychro.enthalpy(t_giris_yaz, x_giris_yaz)

        # 4. Yaz
        yaz = self._yaz_hesabi(ks, rho, x_m_yaz, t_giris_yaz, x_giris_yaz, h_giris_yaz)

        # 5. Kış
        kis = self._kis_hesabi(ks, rho, x_m_kis, x_d_kis, yaz["v_debi_m3h"])

        # 6. Hücre bazlı hesap
        hucre_sonuclari, toplam_esp = self._hucre_hesabi(ks, rho, yaz, kis, h_giris_yaz)

        # 7. Formül metni
        formul_metni = self._formul_metni_olustur(
            ks, rho,
            x_m_yaz, x_m_kis, x_d_yaz, x_d_kis,
            t_giris_yaz, x_giris_yaz, h_giris_yaz,
            t_giris_kis, x_giris_kis,
            yaz, kis, hucre_sonuclari, toplam_esp,
        )

        # 8. Sonuç
        return KlimaSantraliSonuc(
            t_ufleme_yaz=yaz["t_ufleme"],
            x_ufleme_yaz=yaz["x_ufleme"],
            t_adp=yaz["t_adp"],
            x_adp=yaz["x_adp"],
            shr=yaz["shr"],
            v_debi_m3h=yaz["v_debi_m3h"],
            hava_yogunlugu=rho,
            q_sogutma_toplam_w=yaz["q_sogutma_w"],
            q_sogutma_duyulur_w=yaz["q_duyulur_w"],
            q_sogutma_gizli_w=yaz["q_gizli_w"],
            q_isitma_toplam_w=kis["q_toplam_w"],
            nemlendirici_kg_h=kis["nemlendirici_kg_h"],
            t_giris_kis=t_giris_kis,
            x_giris_kis=x_giris_kis,
            t_ufleme_kis=kis["t_ufleme"],
            x_ufleme_kis=kis["x_ufleme"],
            t2=kis.get("t2"), x2=kis.get("x2"),
            t3=kis.get("t3"), x3=kis.get("x3"),
            q_on_isitici_w=kis["q_on_w"],
            q_son_isitici_w=kis["q_son_w"],
            t_karisim_yaz=t_karisim_yaz,
            x_karisim_yaz=x_karisim_yaz,
            hucre_sonuclari=hucre_sonuclari,
            toplam_esp_pa=toplam_esp,
            formul_metni=formul_metni,
            uyarilar=list(self._son_uyarilar),
        )

    # =================================================================
    #  KARIŞIM
    # =================================================================
    def _karisim_hesapla(self, ks, x_m_yaz, x_m_kis, x_d_yaz, x_d_kis):
        r = ks.taze_hava_orani
        if r >= 1.0:
            return (ks.dis_yaz_kt, x_d_yaz,
                    ks.dis_kis_kt, x_d_kis,
                    None, None)

        t_karisim_yaz = r * ks.dis_yaz_kt + (1 - r) * ks.mahal_yaz_kt
        x_karisim_yaz = r * x_d_yaz + (1 - r) * x_m_yaz
        t_giris_kis = r * ks.dis_kis_kt + (1 - r) * ks.mahal_kis_kt
        x_giris_kis = r * x_d_kis + (1 - r) * x_m_kis
        return (t_karisim_yaz, x_karisim_yaz,
                t_giris_kis, x_giris_kis,
                t_karisim_yaz, x_karisim_yaz)

    # =================================================================
    #  YAZ
    # =================================================================
    def _yaz_hesabi(self, ks, rho, x_m_yaz, t_giris_yaz, x_giris_yaz, h_giris_yaz):
        q_duyulur_kcal = ks.q_duyulur_w / KCALH_TO_W
        q_gizli_kcal = ks.q_gizli_w / KCALH_TO_W

        optimizer = SupplyAirOptimizer(
            q_sensible=q_duyulur_kcal,
            q_latent=q_gizli_kcal,
            t_room=ks.mahal_yaz_kt,
            x_room=x_m_yaz,
            bpf=ks.bpf,
            altitude=ks.rakim_m,
        )
        opt = optimizer.optimize()

        t_ufleme = opt["t_supply"]
        x_ufleme = opt["x_supply"]
        v_debi = opt["v_dot_m3_h"]

        h_u_yaz = Psychro.enthalpy(t_ufleme, x_ufleme)
        q_sog_kcal = v_debi * rho * (h_giris_yaz - h_u_yaz)
        q_sog_w = q_sog_kcal * KCALH_TO_W

        return {
            "t_ufleme": t_ufleme,
            "x_ufleme": x_ufleme,
            "t_adp": opt["t_adp"],
            "x_adp": opt["x_adp"],
            "shr": opt["shr"],
            "v_debi_m3h": v_debi,
            "q_sogutma_w": q_sog_w,
            "q_duyulur_w": ks.q_duyulur_w,
            "q_gizli_w": max(0.0, q_sog_w - ks.q_duyulur_w),
            "h_giris": h_giris_yaz,
            "h_ufleme": h_u_yaz,
        }

    # =================================================================
    #  KIŞ
    # =================================================================
    def _kis_hesabi(self, ks, rho, x_m_kis, x_d_kis, v_yaz):
        hesaplayici = WinterHeatingCalculator(
            scenario=ks.cevrim_tipi.etiket,
            system_type=ks.fan_stratejisi,
            t_outdoor=ks.dis_kis_kt,
            x_outdoor=x_d_kis,
            t_room=ks.mahal_kis_kt,
            x_room=x_m_kis,
            v_summer=v_yaz,
            q_heat=ks.q_isitma_w / KCALH_TO_W,
            t_supply_target=ks.hedef_kis_ufleme_c,
            fresh_air_ratio=ks.taze_hava_orani,
            rho=rho,
        )
        k = hesaplayici.calculate()
        return {
            "t_ufleme": k["t5"],
            "x_ufleme": k["x5"],
            "t2": k.get("t2"), "x2": k.get("x2"),
            "t3": k.get("t3"), "x3": k.get("x3"),
            "vant_debi": k["vant_debi"],
            "q_toplam_w": k["q_toplam"] * KCALH_TO_W,
            "q_on_w": k["q_on"] * KCALH_TO_W,
            "q_son_w": k["q_son"] * KCALH_TO_W,
            "nemlendirici_kg_h": k["nem_kap"],
        }

    # =================================================================
    #  HÜCRE BAZLI
    # =================================================================
    def _hucre_hesabi(self, ks, rho, yaz, kis, h_giris_yaz):
        sonuclar: List[Dict[str, Any]] = []
        toplam_esp = 0.0

        for h in sorted(ks.hucreler, key=lambda x: x.sira):
            s = {"sira": h.sira, "tip": h.tip.value, "etiket": h.gorunen_ad}

            if h.tip == HucreTipi.FILTRE:
                sinif = h.ozellik("filtre_sinifi", "F7")
                bk = kat.filtre_basinc_kaybi(sinif)
                s["basinc_kaybi_pa"] = bk
                s["filtre_sinifi"] = sinif
                toplam_esp += bk

            elif h.tip == HucreTipi.ON_ISITICI:
                s["kapasite_w"] = kis["q_on_w"]
                s["basinc_kaybi_pa"] = h.ozellik("basinc_kaybi_pa", 40)
                toplam_esp += s["basinc_kaybi_pa"]

            elif h.tip == HucreTipi.ISITICI:
                s["kapasite_w"] = kis["q_toplam_w"]
                s["basinc_kaybi_pa"] = h.ozellik("basinc_kaybi_pa", 40)
                toplam_esp += s["basinc_kaybi_pa"]

            elif h.tip == HucreTipi.SOGUTUCU:
                s["kapasite_w"] = yaz["q_sogutma_w"]
                s["kapasite_duyulur_w"] = yaz["q_duyulur_w"]
                s["kapasite_gizli_w"] = yaz["q_gizli_w"]
                s["basinc_kaybi_pa"] = h.ozellik("basinc_kaybi_pa", 80)
                toplam_esp += s["basinc_kaybi_pa"]

            elif h.tip == HucreTipi.NEMLENDIRICI:
                s["kapasite_kg_h"] = kis["nemlendirici_kg_h"]
                s["basinc_kaybi_pa"] = h.ozellik("basinc_kaybi_pa", 80)
                toplam_esp += s["basinc_kaybi_pa"]

            elif h.tip == HucreTipi.SON_ISITICI:
                s["kapasite_w"] = kis["q_son_w"]
                s["basinc_kaybi_pa"] = h.ozellik("basinc_kaybi_pa", 40)
                toplam_esp += s["basinc_kaybi_pa"]

            elif h.tip == HucreTipi.FAN:
                fan_tipi = h.ozellik("tip", "Plug Fan")
                verim = kat.fan_verimi(fan_tipi)
                esp = h.ozellik("esp_pa", 400)
                v = yaz["v_debi_m3h"]
                guc_w = (v * esp) / (3600.0 * verim) if verim > 0 else 0
                s["guc_w"] = guc_w
                s["verim"] = verim
                s["esp_pa"] = esp
                s["tip_fan"] = fan_tipi
                s["basinc_kaybi_pa"] = 0

            elif h.tip == HucreTipi.ISI_GERI_KAZANIM:
                igk_tipi = h.ozellik("tip", "Plakalı (Cross Flow)")
                igk_data = kat.ISI_GERI_KAZANIM_TIPLERI.get(igk_tipi, {})
                verim = igk_data.get("verim_sensible", 0.60)
                m_kg_h = yaz["v_debi_m3h"] * rho
                dt = ks.mahal_kis_kt - ks.dis_kis_kt
                # kg/h × kcal/(kg K) × K gives kcal/h; KCALH_TO_W
                # already converts kcal/h to W. A second /3600 is wrong.
                q_geri_w = m_kg_h * 0.24 * verim * dt * KCALH_TO_W
                s["kapasite_w"] = q_geri_w
                s["verim"] = verim
                s["tip_igk"] = igk_tipi
                s["basinc_kaybi_pa"] = igk_data.get("basinc_kaybi_pa", 100)
                toplam_esp += s["basinc_kaybi_pa"]

            elif h.tip == HucreTipi.SUSTURUCU:
                uzunluk = h.ozellik("uzunluk", "1200 mm")
                sust_data = kat.SUSTURUCU_TIPLERI.get(uzunluk, {})
                s["basinc_kaybi_pa"] = sust_data.get("basinc_kaybi_pa", 40)
                s["azaltma_db"] = sust_data.get("azaltma_db", 20)
                toplam_esp += s["basinc_kaybi_pa"]

            elif h.tip == HucreTipi.KARISIM_KUTUSU:
                s["taze_orani"] = ks.taze_hava_orani
                s["basinc_kaybi_pa"] = h.ozellik("basinc_kaybi_pa", 20)
                toplam_esp += s["basinc_kaybi_pa"]

            elif h.tip == HucreTipi.ELEKTRIKLI_ISITICI:
                s["kapasite_w"] = kis["q_toplam_w"]
                s["basinc_kaybi_pa"] = h.ozellik("basinc_kaybi_pa", 15)
                toplam_esp += s["basinc_kaybi_pa"]

            else:
                bk = h.ozellik("basinc_kaybi_pa",
                               kat.BASINC_KAYBI_DEGERLERI.get(h.tip.value, 0))
                s["basinc_kaybi_pa"] = bk
                toplam_esp += bk

            h.hesap_sonucu = s
            sonuclar.append(s)

        return sonuclar, toplam_esp

    # =================================================================
    #  FORMÜL METNİ
    # =================================================================
    def _formul_metni_olustur(
        self, ks, rho,
        x_m_yaz, x_m_kis, x_d_yaz, x_d_kis,
        t_giris_yaz, x_giris_yaz, h_giris_yaz,
        t_giris_kis, x_giris_kis,
        yaz, kis, hucre_sonuclari, toplam_esp,
    ) -> str:
        s: List[str] = []

        def ekle(t: str = ""):
            s.append(t)

        ekle("=" * 73)
        ekle("              KLIMA SANTRALI DETAYLI MATEMATIKSEL ANALIZ RAPORU")
        ekle("=" * 73)
        ekle()
        ekle(f"Cihaz: {ks.tag or '(tagsiz)'} | Mahal: {ks.mahal or '-'}")
        ekle(f"Cevrim: {ks.cevrim_tipi.etiket}")
        ekle(f"Taze Hava: %{ks.taze_hava_orani*100:.0f} | Fan: {ks.fan_stratejisi}")
        ekle(f"Yuk Kaynagi: {ks.yuk_kaynagi.value}")
        ekle()

        ekle("1. YAZ SEZONU SOGUTMA VE DEBI HESABI:")
        ekle("-" * 73)
        ekle("Formul: Q_duyulur = V_debi * rho * cp * (T_mahal - T_ufleme)")
        ekle(f"Girdiler: Q_duyulur = {ks.q_duyulur_w:.1f} W")
        ekle(f"          rho = {rho:.3f} kg/m3")
        ekle(f"          cp = 0.24 kcal/kgC")
        ekle(f"          T_mahal = {ks.mahal_yaz_kt} C | T_ufleme = {yaz['t_ufleme']:.1f} C")
        ekle(f"Sonuc:   V_debi = {yaz['v_debi_m3h']:.0f} m3/h")
        ekle()
        ekle("Formul: Q_sogutma = V_debi * rho * (h_giris - h_ufleme)")
        ekle(f"Girdiler: h_giris = {h_giris_yaz:.2f} kcal/kg")
        ekle(f"          h_ufleme = {yaz['h_ufleme']:.2f} kcal/kg")
        ekle(f"Sonuc:   Q_sogutma = {yaz['q_sogutma_w']:.0f} W")
        ekle()

        if "Isitma" in ks.cevrim_tipi.etiket or "isitma" in ks.cevrim_tipi.value:
            ekle("2. KIS SEZONU ISITMA VE NEMLENDIRME HESABI:")
            ekle("-" * 73)
            ekle("Formul: Q_isitma = V_debi * rho * cp * (T_ufleme_kis - T_giris_kis)")
            ekle(f"Girdiler: T_ufleme_kis = {kis['t_ufleme']:.1f} C")
            ekle(f"          T_giris_kis = {t_giris_kis:.1f} C")
            ekle(f"Sonuc:   Q_isitma = {kis['q_toplam_w']:.0f} W")
            ekle()

            if "nem" in ks.cevrim_tipi.value:
                ekle("[Bilesen 1] ON ISITICI BATARYA:")
                ekle(f"Sonuc: Q_on = {kis['q_on_w']:.0f} W")
                ekle()
                ekle("[Bilesen 2] NEMLENDIRICI:")
                ekle(f"Formul: m_su = m_hava * (x_oda - x_dis)")
                ekle(f"Sonuc: {kis['nemlendirici_kg_h']:.1f} kg/h")
                ekle()
                ekle("[Bilesen 3] SON ISITICI BATARYA:")
                ekle(f"Sonuc: Q_son = {kis['q_son_w']:.0f} W")
                ekle()

        ekle("3. HUCRE BAZLI HESAPLAR:")
        ekle("-" * 73)
        for hs in hucre_sonuclari:
            satir = f"  [{hs['sira']}] {hs.get('etiket', hs['tip'])}"
            if "kapasite_w" in hs:
                satir += f"  ->  Q = {hs['kapasite_w']:.0f} W"
            if "kapasite_kg_h" in hs:
                satir += f"  ->  m = {hs['kapasite_kg_h']:.2f} kg/h"
            if "guc_w" in hs:
                satir += f"  ->  P = {hs['guc_w']:.0f} W (verim %{hs['verim']*100:.0f})"
            if "basinc_kaybi_pa" in hs and hs["basinc_kaybi_pa"] > 0:
                satir += f"  |  dP = {hs['basinc_kaybi_pa']:.0f} Pa"
            ekle(satir)
        ekle()
        ekle(f"TOPLAM ESP (harici statik basinc): {toplam_esp:.0f} Pa")
        ekle()

        if self._son_uyarilar:
            ekle("4. UYARILAR:")
            ekle("-" * 73)
            for u in self._son_uyarilar:
                ekle(f"  ! {u}")
            ekle()

        return "\n".join(s)


# =====================================================================
#  MODÜL SEVİYESİNDE KISAYOL
# =====================================================================
def hesapla(ks: KlimaSantrali) -> KlimaSantraliSonuc:
    """Kısayol: yeni motor oluştur, hesapla, sonucu döner."""
    return KlimaSantraliMotoru().hesapla(ks)
