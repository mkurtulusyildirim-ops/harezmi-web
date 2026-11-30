# core/engines/sihhi_motoru.py
"""
Sıhhi tesisat sistemleri hesap motoru.

9 modül için saf hesap metotları:
  1) temiz_su_boru_capi_hesapla       ✅
  2) sicak_su_sirkulasyon_hesapla     ✅
  3) bahce_sulama_hesapla             ✅
  4) gri_su_hesapla                   ✅
  5) yagmur_inis_hesapla              ✅
  6) yagmur_hasadi_hesapla            ✅
  7) hidrofor_hesapla                 ✅
  8) pis_su_hesapla                   ✅
  9) su_deposu_hesapla                ✅

Bu motor UI'yi BİLMEZ. Sadece model alır, sonuç döner.

Standartlar:
  * TS EN 806 / DIN 1988 (temiz su)
  * DIN 1988-300 / DVGW W 551 (sıcak su sirkülasyon)
  * TS ISO 1252 / ASAE (bahçe sulama)
  * EN 16941-2 / ISO 20760 (gri su)
  * TS 2327 / TS EN 12056-3 (yağmur iniş)
  * DIN 1986-100 (yağmur hasadı)
  * TS 1252 / DIN 1988-5 (hidrofor)
  * TS EN 12056-2 (pis su)
  * Serbest boyutlandırma (su deposu)

Düzenleme notu (27.09.2026):
  * Metot sırası düzeltildi (her hesapla + _rapor yan yana)
  * Modül kısayolları PEP 8 uyumlu (2 boş satır)
  * armatür_detay -> armatur_detay (PisSu — ASCII uyumu)
  * Docstring güncellendi ("sonra" -> ✅)
  * Import sırası model sırasına uyduruldu
"""

from __future__ import annotations
import math
import logging
from typing import List

from core.models.sihhi import (
    TemizSuBoruGirdi, TemizSuBoruSonucu,
    SicakSuSirkulasyonGirdi, SicakSuSirkulasyonSonucu,
    BahceSulamaGirdi, BahceSulamaSonucu,
    GriSuGirdi, GriSuSonucu,
    YagmurInisGirdi, YagmurInisSonucu,
    YagmurHasatGirdi, YagmurHasatSonucu,
    HidroforGirdi, HidroforSonucu,
    PisSuGirdi, PisSuSonucu,
    SuDeposuGirdi, SuDeposuSonucu,
)
from data.references import sihhi_katalog as kat

logger = logging.getLogger(__name__)


class SihhiMotoru:
    """
    Sıhhi tesisat hesap motoru.

    Kullanım:
        motor = SihhiMotoru()
        s1 = motor.temiz_su_boru_capi_hesapla(girdi)
        s2 = motor.sicak_su_sirkulasyon_hesapla(girdi)
        s3 = motor.bahce_sulama_hesapla(girdi)
        s4 = motor.gri_su_hesapla(girdi)
        s5 = motor.yagmur_inis_hesapla(girdi)
        s6 = motor.yagmur_hasadi_hesapla(girdi)
        s7 = motor.hidrofor_hesapla(girdi)
        s8 = motor.pis_su_hesapla(girdi)
        s9 = motor.su_deposu_hesapla(girdi)
    """

    # =================================================================
    #  1) TEMİZ SU BORU ÇAPI
    # =================================================================
    def temiz_su_boru_capi_hesapla(
        self, girdi: TemizSuBoruGirdi
    ) -> TemizSuBoruSonucu:
        """
        Temiz su boru çapı hesabı (TS EN 806 / DIN 1988).

        Adımlar:
          1) Armatür debilerini topla -> toplam debi (L/s)
          2) Eş zamanlı debi = toplam × eşzaman faktörü
          3) Hacimsel debi (m³/h)
          4) Süreklilik + hız limiti -> gerekli çap
          5) Uygun DN seç (iç çap >= gerekli)
          6) Gerçek hız, Reynolds, sürtünme faktörü (Colebrook)
          7) Fittings eşdeğer uzunluk, basınç kaybı (Darcy-Weisbach)
          8) Toplam basınç = statik + kayıp + lans
        """
        s = TemizSuBoruSonucu()

        # --- 1. Armatür debisi toplamı ---
        toplam_q_ls = 0.0
        armatur_detay: List[dict] = []
        for arm in girdi.armaturler:
            adi = arm.get("adi", "")
            adet = int(arm.get("adet", 0))
            if adet <= 0:
                continue
            birim = kat.ARMATUR_DEBI_TEMIZ.get(adi, 0.0)
            q_arm = birim * adet
            toplam_q_ls += q_arm
            armatur_detay.append({
                "adi": adi,
                "adet": adet,
                "birim_debi_ls": birim,
                "toplam_debi_ls": q_arm,
            })

        s.toplam_armatur_debisi_ls = toplam_q_ls
        s.armatur_detay = armatur_detay

        if toplam_q_ls <= 0:
            s.uyarilar.append(
                "Hiç armatür seçilmedi! En az bir armatür adedi girin."
            )
            s.rapor_metni = self._temiz_su_rapor(girdi, s)
            return s

        # --- 2. Eş zamanlı debi ---
        q_es_ls = toplam_q_ls * girdi.eszaman
        q_es_m3h = q_es_ls * 3.6
        s.eszamanli_debi_ls = q_es_ls
        s.eszamanli_debi_m3h = q_es_m3h

        # --- 3. Yapı tipine göre hız limiti ---
        v_max = kat.HIZ_LIMITLERI_TEMIZ.get(girdi.yapi_tipi, 1.5)
        s.hiz_limiti_ms = v_max

        # --- 4. Gerekli iç çap (süreklilik) ---
        if v_max <= 0:
            s.uyarilar.append("Hız limiti sıfır! Hesap yapılamadı.")
            s.rapor_metni = self._temiz_su_rapor(girdi, s)
            return s

        q_m3s = q_es_ls / 1000.0
        A_req = q_m3s / v_max
        D_hesap_m = math.sqrt(4.0 * A_req / math.pi)
        s.hesaplanan_cap_mm = D_hesap_m * 1000.0

        # --- 5. Uygun DN seç ---
        secilen_dn = "DN300"
        secilen_ic = kat.DN_LISTESI_SIHHI["DN300"]
        for dn, ic in kat.DN_LISTESI_SIHHI.items():
            if ic >= s.hesaplanan_cap_mm:
                secilen_dn = dn
                secilen_ic = ic
                break
        s.secilen_dn = secilen_dn
        s.secilen_ic_cap_mm = secilen_ic

        # --- 6. Gerçek hız + Reynolds + sürtünme ---
        D_m = secilen_ic / 1000.0
        A = math.pi * (D_m ** 2) / 4.0
        v_ger = q_m3s / A if A > 0 else 0.0
        s.gercek_hiz_ms = v_ger

        rho = 998.0
        mu = 1.002e-3
        Re = (rho * v_ger * D_m) / mu if (D_m > 0 and mu > 0) else 0.0
        s.reynolds = Re

        eps_mm = kat.PURUZLULUK_TEMIZ.get(girdi.boru_malzemesi, 0.007)
        eps = eps_mm / 1000.0

        if Re < 2300:
            f = 64.0 / Re if Re > 0 else 0.02
        else:
            try:
                f = 0.25 / (math.log10(
                    eps / (3.7 * D_m) + 5.74 / (Re ** 0.9)
                )) ** 2
            except (ValueError, ZeroDivisionError):
                f = 0.02
        s.surtunme_faktoru = f

        # --- 7. Fittings eşdeğer uzunluk + basınç kaybı ---
        L_ek = (
            girdi.dirsek_adet * kat.FITTINGS_K_TEMIZ["Dirsek 90°"] +
            girdi.tbag_adet * kat.FITTINGS_K_TEMIZ["T-Bağlantı"] +
            girdi.vana_adet * kat.FITTINGS_K_TEMIZ["Vana"] +
            girdi.red_adet * kat.FITTINGS_K_TEMIZ["Redüksiyon"]
        ) * girdi.fittings_katsayisi
        s.fittings_esdeger_m = L_ek
        s.boru_uzunlugu_m = girdi.boru_uzunlugu_m
        s.toplam_esdeger_m = girdi.boru_uzunlugu_m + L_ek

        if D_m > 0:
            h_f = (f * (s.toplam_esdeger_m / D_m)
                   * (v_ger ** 2) / (2 * 9.81))
        else:
            h_f = 0.0
        s.surtunme_kaybi_mss = h_f

        emniyet = girdi.emniyet_yuzde / 100.0
        h_toplam = h_f * (1.0 + emniyet)
        s.toplam_kayip_mss = h_toplam
        s.toplam_kayip_bar = h_toplam / 10.197

        # --- 8. Toplam basınç ihtiyacı ---
        s.statik_basinc_mss = 0.0
        s.lans_basinc_mss = 5.0
        s.toplam_basinc_mss = s.statik_basinc_mss + h_toplam + s.lans_basinc_mss

        # --- 9. Değerlendirme ---
        s.hiz_uygun = v_ger <= v_max

        if not s.hiz_uygun:
            s.uyarilar.append(
                f"Akış hızı {v_ger:.2f} m/s > {v_max:.1f} m/s "
                f"(TS EN 806). Daha büyük DN seçilmeli."
            )
        if Re > 0 and Re < 2300:
            s.uyarilar.append(
                f"Laminer akış (Re={Re:.0f}). Sıhhi tesisatta genelde "
                f"türbülans beklenir; debiyi kontrol edin."
            )

        # --- 10. Rapor ---
        s.rapor_metni = self._temiz_su_rapor(girdi, s)
        return s

    def _temiz_su_rapor(
        self, g: TemizSuBoruGirdi, s: TemizSuBoruSonucu
    ) -> str:
        """Temiz su boru çapı rapor metni."""
        L = []
        sep = "=" * 95
        L.append(sep)
        L.append(f"{'MERKEZİ TEMİZ SU BORU ÇAPI HESAP RAPORU (TS EN 806)':^95}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Yapı: {g.yapi_tipi}  |  Malzeme: {g.boru_malzemesi}")
        L.append("-" * 95)
        L.append(f"{'PARAMETRE':<30} {'DEĞER':<18} {'BİRİM':<12} {'AÇIKLAMA':<35}")
        L.append("-" * 95)

        satirlar = [
            ("Eşzaman Faktörü",          f"{g.eszaman:.2f}", "-", "TS EN 806 Tablo 1"),
            ("Toplam Armatür Debisi",    f"{s.toplam_armatur_debisi_ls:.2f}", "L/s", "Eş zamansız"),
            ("Eşzamanlı Debi",           f"{s.eszamanli_debi_ls:.2f}", "L/s",
             f"{s.eszamanli_debi_m3h:.2f} m³/h"),
            ("Yapı Tipi Hız Limiti",     f"{s.hiz_limiti_ms:.2f}", "m/s", f"{g.yapi_tipi}"),
            ("Hesaplanan Min. Çap",      f"{s.hesaplanan_cap_mm:.1f}", "mm", "Teorik"),
            ("Seçilen DN",               s.secilen_dn, "-",
             f"İç çap: {s.secilen_ic_cap_mm:.1f} mm"),
            ("Gerçek Akış Hızı",         f"{s.gercek_hiz_ms:.2f}", "m/s",
             "✅ UYGUN" if s.hiz_uygun else "❌ LİMİT AŞILDI"),
            ("Reynolds Sayısı",          f"{s.reynolds:.0f}", "-",
             "Türbülanslı" if s.reynolds >= 2300 else "Laminer"),
            ("Sürtünme Faktörü",         f"{s.surtunme_faktoru:.4f}", "-", "Colebrook"),
            ("Gerçek Boru Uzunluğu",     f"{s.boru_uzunlugu_m:.1f}", "m", "Metraj"),
            ("Fittings Eşdeğer",         f"{s.fittings_esdeger_m:.2f}", "m",
             f"K={g.fittings_katsayisi:.2f}"),
            ("Toplam Eşdeğer Uzunluk",   f"{s.toplam_esdeger_m:.2f}", "m", "L + L_eq"),
            ("Sürtünme Kaybı",           f"{s.surtunme_kaybi_mss:.3f}", "mSS", "Darcy-Weisbach"),
            ("Toplam Kayıp (Emniyetli)", f"{s.toplam_kayip_mss:.2f}", "mSS",
             f"≈ {s.toplam_kayip_bar:.3f} bar"),
            ("Kritik Kat Lans Basıncı",  f"{s.lans_basinc_mss:.1f}", "mSS", "Tipik minimum"),
            ("Toplam Basınç İhtiyacı",   f"{s.toplam_basinc_mss:.1f}", "mSS",
             f"≈ {s.toplam_basinc_mss * 0.0981:.2f} bar"),
        ]

        for row in satirlar:
            L.append(f"{row[0]:<30} {row[1]:<18} {row[2]:<12} {row[3]:<35}")

        if s.armatur_detay:
            L.append("-" * 95)
            L.append("ARMATÜR DÖKÜMÜ:")
            for a in s.armatur_detay:
                L.append(
                    f"  • {a['adi']:<28} {a['adet']:>3} adet × "
                    f"{a['birim_debi_ls']:.2f} = {a['toplam_debi_ls']:.2f} L/s"
                )

        if s.uyarilar:
            L.append("-" * 95)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  2) SICAK SU SİRKÜLASYON
    # =================================================================
    def sicak_su_sirkulasyon_hesapla(
        self, girdi: SicakSuSirkulasyonGirdi
    ) -> SicakSuSirkulasyonSonucu:
        """
        Sıcak su sirkülasyon hesabı (DIN 1988-300 / DVGW W 551).

        Adımlar:
          1) Boru iç/dış çap (DN listesi)
          2) Yalıtım dış çap (r1, r2)
          3) Yüzey sıcaklığı iterasyonu (konveksiyon + radyasyon)
          4) Isı kaybı (W/m) -> toplam (W)
          5) Sirkülasyon debisi (Q_toplam / (cp × ΔT))
          6) Basınç kaybı (boru + MTCV)
        """
        s = SicakSuSirkulasyonSonucu()

        # --- 1. Çaplar ---
        D_ic_mm = kat.DN_LISTESI_SICAK.get(girdi.boru_dn, 26.6)
        carpan = 1.10 if girdi.boru_malzemesi in ("PEX", "PP-R") else 1.15
        D_dis_mm = D_ic_mm * carpan
        s.boru_ic_cap_mm = D_ic_mm
        s.boru_dis_cap_mm = D_dis_mm

        # --- 2. Yarıçaplar (metre) ---
        r1 = (D_dis_mm / 2.0) / 1000.0
        yalitim_aktif = (girdi.yalitim_malzemesi != "Yok"
                         and girdi.yalitim_kalinlik_mm > 0)
        if yalitim_aktif:
            r2 = r1 + girdi.yalitim_kalinlik_mm / 1000.0
        else:
            r2 = r1
        s.yalitim_dis_cap_mm = r2 * 2 * 1000.0

        # --- 3. λ (yalıtım ısı iletkenliği) ---
        lambda_yalitim = (
            kat.YALITIM_MALZEMELERI_SICAK.get(girdi.yalitim_malzemesi, 0.040)
            if yalitim_aktif else 0.0
        )

        # --- 4. Yüzey sıcaklığı iterasyonu ---
        T_sicak = girdi.sicak_su_sicaklik_c
        T_ortam = girdi.ortam_sicaklik_c

        if T_sicak <= T_ortam:
            s.uyarilar.append(
                f"Sıcak su sıcaklığı ({T_sicak}°C) ortam sıcaklığından "
                f"({T_ortam}°C) düşük/eşit! Hesap yapılamadı."
            )
            s.rapor_metni = self._sicak_su_rapor(girdi, s)
            return s

        T_surfs = T_sicak - 5.0
        h_dis = 10.0
        Q_metre = 0.0

        for _ in range(30):
            dT_env = abs(T_surfs - T_ortam)
            if dT_env < 0.1:
                dT_env = 0.1

            h_c = 1.32 * (dT_env / (2.0 * r2)) ** 0.25 if r2 > 0 else 5.0

            sigma = 5.67e-8
            eps_r = 0.9
            if abs(T_surfs - T_ortam) > 0.01:
                h_r = (eps_r * sigma *
                       ((T_surfs + 273.15) ** 4 - (T_ortam + 273.15) ** 4) /
                       (T_surfs - T_ortam))
            else:
                h_r = 5.0
            h_dis = h_c + h_r

            if yalitim_aktif and lambda_yalitim > 0:
                R_yal = math.log(r2 / r1) / (2.0 * math.pi * lambda_yalitim)
                R_dis = 1.0 / (h_dis * 2.0 * math.pi * r2)
                R_toplam = R_yal + R_dis
                Q_metre = (T_sicak - T_ortam) / R_toplam
                T_surfs_yeni = T_ortam + Q_metre * R_dis
            else:
                R_dis = 1.0 / (h_dis * 2.0 * math.pi * r1)
                Q_metre = (T_sicak - T_ortam) / R_dis
                T_surfs_yeni = T_ortam + Q_metre * R_dis

            if abs(T_surfs_yeni - T_surfs) < 0.001:
                T_surfs = T_surfs_yeni
                break
            T_surfs = T_surfs_yeni

        s.h_dis_w_m2k = h_dis
        s.yuzey_sicaklik_c = T_surfs
        s.birim_isi_kaybi_w_m = Q_metre

        # --- 5. Toplam ısı kaybı ---
        Q_toplam = Q_metre * girdi.hat_uzunlugu_m
        s.toplam_isi_kaybi_w = Q_toplam
        s.toplam_isi_kaybi_kw = Q_toplam / 1000.0

        # --- 6. Sirkülasyon debisi ---
        delta_t = kat.SICAK_SU_DELTA_T
        cp_su = kat.SU_CP_SICAK * 1000.0
        if delta_t > 0 and cp_su > 0:
            m_dot = Q_toplam / (cp_su * delta_t)
        else:
            m_dot = 0.0
        s.delta_t_k = delta_t
        s.sirkulasyon_debisi_kg_s = m_dot

        debi_ls = m_dot
        debi_m3h = debi_ls * 3.6
        s.sirkulasyon_debisi_ls = debi_ls
        s.sirkulasyon_debisi_m3h = debi_m3h

        emniyet = girdi.emniyet_yuzde / 100.0
        s.emniyetli_debisi_m3h = debi_m3h * (1.0 + emniyet)

        # --- 7. Basınç kaybı ---
        boru_kayip = (girdi.hat_uzunlugu_m / 100.0) * 1.5
        s.boru_surtunme_mss = boru_kayip
        s.mtcv_direnc_mss = girdi.mtcv_direnc_mss
        s.toplam_basinc_mss = boru_kayip + girdi.mtcv_direnc_mss
        s.toplam_basinc_bar = s.toplam_basinc_mss / 10.197

        # --- 8. DVGW W 551 kontrolü ---
        s.dvwg_uygun = delta_t <= kat.DVGW_DELTA_T_LIMIT

        if not s.dvwg_uygun:
            s.uyarilar.append(
                f"ΔT = {delta_t} K > {kat.DVGW_DELTA_T_LIMIT} K "
                f"(DVGW W 551). Sıcaklık düşüşü sınırı aşıldı."
            )

        # --- 9. Rapor ---
        s.rapor_metni = self._sicak_su_rapor(girdi, s)
        return s

    def _sicak_su_rapor(
        self, g: SicakSuSirkulasyonGirdi, s: SicakSuSirkulasyonSonucu
    ) -> str:
        """Sıcak su sirkülasyon rapor metni."""
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'MERKEZİ SICAK KULLANMA SUYU SİRKÜLASYON RAPORU (DIN 1988-300 / DVGW W 551)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Boru: {g.boru_dn} ({g.boru_malzemesi})")

        if g.yalitim_malzemesi == "Yok":
            L.append("Yalıtım: YOK (kritik)")
        else:
            L.append(f"Yalıtım: {g.yalitim_malzemesi} ({g.yalitim_kalinlik_mm} mm)")

        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<18} {'BİRİM':<12} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Sıcak Su Sıcaklığı",        f"{g.sicak_su_sicaklik_c:.1f}", "°C", ""),
            ("Ortam Sıcaklığı",           f"{g.ortam_sicaklik_c:.1f}", "°C", ""),
            ("Boru İç Çapı",              f"{s.boru_ic_cap_mm:.1f}", "mm", g.boru_dn),
            ("Boru Dış Çapı",             f"{s.boru_dis_cap_mm:.1f}", "mm", ""),
            ("Yalıtım Dış Çapı",          f"{s.yalitim_dis_cap_mm:.1f}", "mm", ""),
            ("Dış Yüzey Taşınım (h_dis)", f"{s.h_dis_w_m2k:.2f}", "W/m²K", "VDI iteratif"),
            ("Yüzey Sıcaklığı",           f"{s.yuzey_sicaklik_c:.1f}", "°C", ""),
            ("Birim Metre Isı Kaybı",     f"{s.birim_isi_kaybi_w_m:.2f}", "W/m", ""),
            ("Toplam Isı Kaybı",          f"{s.toplam_isi_kaybi_w:.1f}", "W",
             f"{s.toplam_isi_kaybi_kw:.3f} kW"),
            ("ΔT (DVGW W 551)",           f"{s.delta_t_k:.1f}", "K",
             "✅ UYGUN" if s.dvwg_uygun else "❌ LİMİT AŞILDI"),
            ("Sirkülasyon Debisi",        f"{s.sirkulasyon_debisi_m3h:.3f}", "m³/h",
             f"{s.sirkulasyon_debisi_ls:.3f} L/s"),
            ("Emniyetli Debi",            f"{s.emniyetli_debisi_m3h:.3f}", "m³/h",
             f"%{g.emniyet_yuzde:.0f} emniyet"),
            ("Boru Sürtünme Kaybı",       f"{s.boru_surtunme_mss:.2f}", "mSS", "Ampirik"),
            ("MTCV Vana Direnci",         f"{s.mtcv_direnc_mss:.2f}", "mSS", ""),
            ("Toplam Basma Yüksekliği",   f"{s.toplam_basinc_mss:.2f}", "mSS",
             f"≈ {s.toplam_basinc_bar:.2f} bar"),
        ]

        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<18} {row[2]:<12} {row[3]:<30}")

        L.append("-" * 100)
        L.append("ÖNERİLER:")
        L.append(f"  • Sirkülasyon pompası: {s.emniyetli_debisi_m3h:.3f} m³/h "
                 f"@ {s.toplam_basinc_mss:.2f} mSS")
        L.append(f"  • DVGW W 551 lejyonella kontrolü: "
                 f"{'✅ SAĞLANDI' if s.dvwg_uygun else '❌ RİSKLİ'}")
        if g.yalitim_malzemesi == "Yok":
            L.append("  ⚠️  Yalıtımsız hat — enerji kaybı yüksek, yalıtım önerilir.")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  3) BAHÇE SULAMA HİDROFORU
    # =================================================================
    def bahce_sulama_hesapla(
        self, girdi: BahceSulamaGirdi
    ) -> BahceSulamaSonucu:
        """
        Bahçe sulama hidroforu hesabı (TS ISO 1252 / ASAE).

        Adımlar:
          1) Bitki su ihtiyacı -> günlük hacim
          2) Verim faktörü -> net hacim
          3) Sistem tasarım debisi (m³/h)
          4) Ekipman debisi (sprinkler/damlatıcı)
          5) Dizayn debisi = max(sistem, ekipman)
          6) Akış hızı + Reynolds + Colebrook
          7) Sürtünme + yerel kayıplar
          8) Toplam basma yüksekliği
          9) Hidrolik + elektrik güç
          10) Pompa tipi önerisi
        """
        s = BahceSulamaSonucu()

        # --- 1. Bitki su ihtiyacı ---
        bitki_ihtiyac = kat.BITKI_SU_IHTIYACI.get(girdi.bitki_tipi, 4.0)
        s.bitki_su_ihtiyaci_mm_gun = bitki_ihtiyac

        Q_gunluk_brut = (girdi.sulama_alani_m2 * bitki_ihtiyac) / 1000.0
        s.gunluk_brut_m3 = Q_gunluk_brut

        # --- 2. Verim faktörü ---
        verim_faktor = kat.SULAMA_VERIMLILIK.get(girdi.sulama_yontemi, 0.80)
        s.verim_faktoru = verim_faktor

        Q_gunluk_net = Q_gunluk_brut / verim_faktor if verim_faktor > 0 else 0.0
        s.gunluk_net_m3 = Q_gunluk_net

        # --- 3. Sistem tasarım debisi ---
        if girdi.gunluk_sulama_suresi_saat > 0:
            Q_m3h = Q_gunluk_net / girdi.gunluk_sulama_suresi_saat
        else:
            Q_m3h = 0.0
        s.sistem_tasarim_debisi_m3h = Q_m3h

        # --- 4. Ekipman debisi ---
        if girdi.ekipman_tipi == "Sprinkler":
            spr = kat.SPRINKLER_VERITABANI.get(girdi.sprinkler_tipi, {})
            debi_ekipman = spr.get("debi", 1.5)
            basinc_ekipman = spr.get("basinc", 2.5)
            Q_ekipman = debi_ekipman * girdi.sprinkler_adet
            eszaman = kat.BAHCE_ESZAMAN_SPRINKLER
        else:
            dam = kat.DAMLATICI_VERITABANI.get(girdi.damlatici_tipi, {})
            debi_lh = dam.get("debi_lh", 4.0)
            basinc_ekipman = dam.get("basinc", 1.0)
            Q_ekipman = (debi_lh * girdi.damlatici_adet) / 1000.0
            eszaman = kat.BAHCE_ESZAMAN_DAMLATICI

        Q_ekipman_esz = Q_ekipman * eszaman
        s.ekipman_debisi_m3h = Q_ekipman
        s.ekipman_es_zamanli_m3h = Q_ekipman_esz
        s.ekipman_basinc_bar = basinc_ekipman

        # --- 5. Dizayn debisi ---
        Q_dizayn = max(Q_m3h, Q_ekipman_esz)
        s.dizayn_debisi_m3h = Q_dizayn

        if Q_dizayn <= 0:
            s.uyarilar.append("Dizayn debisi sıfır! Parametreleri kontrol edin.")
            s.rapor_metni = self._bahce_sulama_rapor(girdi, s)
            return s

        # --- 6. Akış hızı + Reynolds + Colebrook ---
        D_ic_mm = kat.DN_LISTESI_BAHCE.get(girdi.boru_dn, 35.9)
        D_m = D_ic_mm / 1000.0
        s.boru_ic_cap_mm = D_ic_mm

        Q_m3s = Q_dizayn / 3600.0
        A = math.pi * (D_m ** 2) / 4.0
        v = Q_m3s / A if A > 0 else 0.0
        s.akis_hizi_ms = v

        rho = kat.BAHCE_SU_RHO
        nu = kat.BAHCE_SU_NU
        Re = (v * D_m) / nu if (D_m > 0 and nu > 0) else 0.0
        s.reynolds = Re

        eps_mm = kat.PURUZLULUK_BAHCE.get(girdi.boru_malzemesi, 0.007)
        eps = eps_mm / 1000.0

        if Re < 2300:
            f = 64.0 / Re if Re > 0 else 0.02
        else:
            try:
                f = 0.25 / (math.log10(
                    eps / (3.7 * D_m) + 5.74 / (Re ** 0.9)
                )) ** 2
            except (ValueError, ZeroDivisionError):
                f = 0.02
        s.surtunme_faktoru = f

        # --- 7. Sürtünme + yerel kayıplar ---
        if D_m > 0:
            h_f = f * (girdi.boru_uzunlugu_m / D_m) * (v ** 2) / (2 * 9.81)
        else:
            h_f = 0.0
        s.surtunme_kaybi_mss = h_f

        K_toplam = (girdi.dirsek_adet * kat.BAHCE_K_DIRSEK_90 +
                    girdi.vana_adet * kat.BAHCE_K_VANA)
        h_yerel = K_toplam * (v ** 2) / (2 * 9.81)
        s.yerel_kayip_mss = h_yerel

        h_toplam = h_f + h_yerel
        s.toplam_kayip_mss = h_toplam

        emniyet = girdi.emniyet_yuzde / 100.0
        h_toplam_em = h_toplam * (1.0 + emniyet)
        s.toplam_kayip_emniyetli_mss = h_toplam_em

        # --- 8. Toplam basma yüksekliği ---
        ekipman_basinc_mss = basinc_ekipman * 10.0
        s.ekipman_basinc_mss = ekipman_basinc_mss

        s.kot_farki_mss = girdi.kritik_nozul_kot_farki_m

        H_requ_mss = ekipman_basinc_mss + h_toplam_em + girdi.kritik_nozul_kot_farki_m
        s.gerekli_basinc_mss = H_requ_mss
        s.gerekli_basinc_bar = H_requ_mss / 10.0

        # --- 9. Güç hesabı ---
        pompa_verim = girdi.pompa_verim_yuzde / 100.0
        if pompa_verim <= 0:
            pompa_verim = 0.60

        P_hidrolik = (Q_dizayn * H_requ_mss) / (367.0 * pompa_verim)
        s.hidrolik_guc_kw = P_hidrolik
        s.elektrik_guc_kw = P_hidrolik * 1.1

        # --- 10. Pompa tipi ---
        if Q_dizayn < 2.0:
            s.pompa_tipi = kat.BAHCE_POMPA_ESIKLERI["kucuk"]["aciklama"]
        elif Q_dizayn < 5.0:
            s.pompa_tipi = kat.BAHCE_POMPA_ESIKLERI["orta"]["aciklama"]
        elif Q_dizayn < 10.0:
            s.pompa_tipi = kat.BAHCE_POMPA_ESIKLERI["buyuk"]["aciklama"]
        else:
            s.pompa_tipi = kat.BAHCE_POMPA_ESIKLERI["endustriyel"]["aciklama"]

        # --- Uyarılar ---
        if v > 3.0:
            s.uyarilar.append(
                f"Akış hızı {v:.2f} m/s çok yüksek (peyzaj için >3 m/s). "
                f"Daha büyük DN seçin."
            )
        if Q_dizayn < Q_m3h:
            s.uyarilar.append(
                "Ekipman debisi sistem debisinden düşük. Sulama süresi uzatılmalı."
            )

        # --- Rapor ---
        s.rapor_metni = self._bahce_sulama_rapor(girdi, s)
        return s

    def _bahce_sulama_rapor(
        self, g: BahceSulamaGirdi, s: BahceSulamaSonucu
    ) -> str:
        """Bahçe sulama rapor metni."""
        L = []
        sep = "=" * 105
        L.append(sep)
        L.append(f"{'PEYZAJ SULAMA SİSTEMİ HİDROFOR KAPASİTE VE BASINÇ RAPORU (TS ISO 1252 / ASAE)':^105}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Alan: {g.sulama_alani_m2:.0f} m²  |  Bitki: {g.bitki_tipi}")
        L.append(f"Sulama Yöntemi: {g.sulama_yontemi}  |  Ekipman: {g.ekipman_tipi}")
        L.append("-" * 105)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<35}")
        L.append("-" * 105)

        satirlar = [
            ("Bitki Su İhtiyacı",           f"{s.bitki_su_ihtiyaci_mm_gun:.1f}", "mm/gün",
             "Evapotranspirasyon"),
            ("Verim Faktörü",               f"{s.verim_faktoru:.2f}", "-",
             f"{g.sulama_yontemi}"),
            ("Günlük Brüt Su İhtiyacı",     f"{s.gunluk_brut_m3:.2f}", "m³/gün", ""),
            ("Günlük Net Su İhtiyacı",      f"{s.gunluk_net_m3:.2f}", "m³/gün",
             f"Verim kaybı dahil"),
            ("Günlük Sulama Süresi",        f"{g.gunluk_sulama_suresi_saat:.1f}", "saat", ""),
            ("Sistem Tasarım Debisi",       f"{s.sistem_tasarim_debisi_m3h:.2f}", "m³/h",
             "Net / süre"),
            ("", "", "", ""),
            ("EKİPMAN ANALİZİ", "", "", ""),
            ("Ekipman Debisi",              f"{s.ekipman_debisi_m3h:.2f}", "m³/h", ""),
            ("Eş Zamanlı Ekipman Debisi",   f"{s.ekipman_es_zamanli_m3h:.2f}", "m³/h", ""),
            ("Ekipman Çalışma Basıncı",     f"{s.ekipman_basinc_bar:.2f}", "bar", ""),
            ("DİZAYN DEBİSİ (Q)",           f"{s.dizayn_debisi_m3h:.2f}", "m³/h",
             "max(Sistem, Ekipman)"),
            ("", "", "", ""),
            ("HİDROLİK", "", "", ""),
            ("Boru İç Çapı",                f"{s.boru_ic_cap_mm:.1f}", "mm", g.boru_dn),
            ("Akış Hızı",                   f"{s.akis_hizi_ms:.2f}", "m/s",
             "✅ Uygun" if s.akis_hizi_ms < 3.0 else "⚠️ Yüksek"),
            ("Reynolds Sayısı",             f"{s.reynolds:.0f}", "-",
             "Türbülanslı" if s.reynolds >= 2300 else "Laminer"),
            ("Sürtünme Faktörü",            f"{s.surtunme_faktoru:.4f}", "-", "Colebrook"),
            ("Sürtünme Kaybı",              f"{s.surtunme_kaybi_mss:.2f}", "mSS", ""),
            ("Yerel Kayıplar",              f"{s.yerel_kayip_mss:.2f}", "mSS",
             f"{g.dirsek_adet} dirsek + {g.vana_adet} vana"),
            ("Toplam Kayıp (Emniyetli)",    f"{s.toplam_kayip_emniyetli_mss:.2f}", "mSS",
             f"%{g.emniyet_yuzde:.0f} emniyet"),
            ("", "", "", ""),
            ("BASMA YÜKSEKLİĞİ", "", "", ""),
            ("Ekipman Basıncı",             f"{s.ekipman_basinc_mss:.1f}", "mSS",
             f"{s.ekipman_basinc_bar:.1f} bar"),
            ("Kot Farkı",                   f"{s.kot_farki_mss:.1f}", "mSS",
             f"{g.kritik_nozul_kot_farki_m:.1f} m"),
            ("TOPLAM BASMA (H)",            f"{s.gerekli_basinc_mss:.1f}", "mSS",
             f"≈ {s.gerekli_basinc_bar:.2f} bar"),
            ("", "", "", ""),
            ("GÜÇ", "", "", ""),
            ("Hidrolik Güç",                f"{s.hidrolik_guc_kw:.3f}", "kW", ""),
            ("Elektrik Güç",                f"{s.elektrik_guc_kw:.3f}", "kW",
             f"Motor kaybı dahil"),
        ]

        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<20} {row[2]:<15} {row[3]:<35}")

        L.append("-" * 105)
        L.append("📌 HİDROFOR / POMPA SEÇİM ÖNERİSİ:")
        L.append(f"  • Tip: {s.pompa_tipi}")
        L.append(f"  • Çalışma Noktası: {s.dizayn_debisi_m3h:.2f} m³/h @ {s.gerekli_basinc_mss:.1f} mSS "
                 f"(≈ {s.gerekli_basinc_bar:.2f} bar)")
        L.append(f"  • Tavsiye Edilen: Grundfos, Wilo, DAB (Peyzaj hidrofor serisi)")

        if s.uyarilar:
            L.append("-" * 105)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  4) GRİ SU GERİ KAZANIM
    # =================================================================
    def gri_su_hesapla(self, girdi: GriSuGirdi) -> GriSuSonucu:
        """
        Gri su geri kazanım hesabı (EN 16941-2 / ISO 20760).

        Adımlar:
          1) Arz: kişi bazlı + armatür bazlı
          2) Toplama verimliliği uygula
          3) EN 16941-2 denge: tasarım = min(arz, talep)
          4) Eşzamanlı işletme debisi
          5) Filtre kesit alanı (v_yuk)
          6) Depo hacmi (depolama × emniyet)
          7) Pompa basma yüksekliği (statik + boru + TMP)
          8) Hidrolik + elektrik güç
          9) Kalite seviyesi (filtrasyon + dezenfeksiyon)
          10) Yıllık tasarruf
        """
        s = GriSuSonucu()

        # --- 1. Kişi bazlı arz ---
        kisi_uretim = kat.KISI_GRISU.get(girdi.yapi_tipi, 70.0)
        s.kisi_basi_uretim_l = kisi_uretim
        s.kisi_bazli_arz_l = girdi.kisi_sayisi * kisi_uretim

        # --- 2. Armatür bazlı arz ---
        armatur_arz = 0.0
        for adi, adet in girdi.armaturler.items():
            if adet <= 0:
                continue
            birim = kat.ARMATUR_GRISU.get(adi, 0.0)
            armatur_arz += birim * adet
        s.armatur_bazli_arz_l = armatur_arz

        # --- 3. Toplam arz (verim uygulanmış) ---
        verim = girdi.toplama_verim_yuzde / 100.0
        toplam_arz_ham = s.kisi_bazli_arz_l + s.armatur_bazli_arz_l
        s.toplam_arz_l = toplam_arz_ham * verim

        # --- 4. Talep ve tasarım kapasitesi ---
        s.gunluk_talep_l = girdi.gunluk_talep_litre

        tasarim = min(s.toplam_arz_l, s.gunluk_talep_l)
        s.tasarim_kapasitesi_l = tasarim

        if tasarim <= 0:
            s.uyarilar.append(
                "Tasarım kapasitesi sıfır! Arz veya talep değerlerini kontrol edin."
            )
            s.rapor_metni = self._gri_su_rapor(girdi, s)
            return s

        # --- 5. Eşzamanlı işletme debisi ---
        kullanim = girdi.kullanim_amaci
        eszaman = kat.GRISU_ESZAMAN_FAKTORLERI.get(kullanim, 0.40)

        Q_ls = (tasarim / 86400.0) * eszaman * 1.2
        Q_m3h = Q_ls * 3.6
        s.eszamanli_debi_ls = Q_ls
        s.eszamanli_debi_m3h = Q_m3h

        # --- 6. Filtre kesit alanı ---
        v_yuk = girdi.filtre_yuzey_yuku_mh
        if v_yuk > 0:
            A_filtre = Q_m3h / v_yuk
            D_filtre_mm = math.sqrt(4.0 * A_filtre / math.pi) * 1000.0
        else:
            A_filtre = 0.5
            D_filtre_mm = 800.0
            s.uyarilar.append("Filtre yüzey yükü sıfır! Varsayılan kullanıldı.")

        s.filtre_alan_m2 = A_filtre
        s.filtre_cap_mm = D_filtre_mm

        # --- 7. Depo hacmi ---
        emniyet = girdi.emniyet_yuzde / 100.0
        V_depo_l = tasarim * girdi.depolama_suresi_gun * (1.0 + emniyet)
        V_depo_m3 = V_depo_l / 1000.0
        s.depo_hacmi_l = V_depo_l
        s.depo_hacmi_m3 = V_depo_m3

        secilen_depo = kat.GRISU_DEPO_STANDART[-1]
        for d in kat.GRISU_DEPO_STANDART:
            if d >= V_depo_m3:
                secilen_depo = d
                break
        s.secilen_depo_m3 = secilen_depo

        # --- 8. Pompa basma yüksekliği ---
        s.pompa_statik_mss = kat.GRISU_STATIK_YUKSEKLIK_MSS
        s.pompa_boru_kayip_mss = kat.GRISU_BORU_KAYIP_MSS
        H_toplam = (s.pompa_statik_mss
                    + s.pompa_boru_kayip_mss
                    + girdi.membran_basinc_mss)
        s.pompa_toplam_mss = H_toplam

        pompa_verim = girdi.pompa_verim_yuzde / 100.0
        if pompa_verim <= 0:
            pompa_verim = 0.60

        P_hid = (Q_m3h * H_toplam) / (367.0 * pompa_verim)
        s.pompa_hidrolik_kw = P_hid
        s.pompa_elektrik_kw = P_hid * 1.15

        # --- 9. Kalite seviyesi ---
        kul_bilgi = kat.KULLANIM_ALANLARI_GRISU.get(kullanim, {})
        s.kalite_seviyesi = kul_bilgi.get("kalite", "Orta")
        s.filtrasyon_tipi = kul_bilgi.get("filtrasyon", "Kum filtre")
        s.dezenfeksiyon_tipi = kul_bilgi.get("dezenfeksiyon", "UV")

        # --- 10. Yıllık tasarruf ---
        s.yillik_tasarruf_m3 = tasarim * kat.YILLIK_GUN_SAYISI / 1000.0

        # --- Uyarılar ---
        if s.toplam_arz_l < s.gunluk_talep_l:
            s.uyarilar.append(
                f"Arz ({s.toplam_arz_l:.0f} L/gün) talepden "
                f"({s.gunluk_talep_l:.0f} L/gün) düşük. "
                f"Tasarım kapasitesi arz ile sınırlandı."
            )
        if V_depo_m3 > 50.0:
            s.uyarilar.append(
                f"Depo hacmi {V_depo_m3:.1f} m³ çok büyük. "
                f"Depolama süresi kısaltılabilir."
            )

        # --- Rapor ---
        s.rapor_metni = self._gri_su_rapor(girdi, s)
        return s

    def _gri_su_rapor(self, g: GriSuGirdi, s: GriSuSonucu) -> str:
        """Gri su rapor metni."""
        L = []
        sep = "=" * 95
        L.append(sep)
        L.append(f"{'GRİ SU GERİ KAZANIM VE ARITMA SİSTEMİ RAPORU (EN 16941-2 / ISO 20760)':^95}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Yapı: {g.yapi_tipi}  |  Kullanım: {g.kullanim_amaci}")
        L.append(f"Kişi: {g.kisi_sayisi}  |  Daire: {g.daire_sayisi}")
        L.append("-" * 95)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<18} {'BİRİM':<12} {'AÇIKLAMA':<30}")
        L.append("-" * 95)

        satirlar = [
            ("Kişi Başı Üretim",          f"{s.kisi_basi_uretim_l:.0f}", "L/kişi/gün", g.yapi_tipi),
            ("Kişi Bazlı Arz",            f"{s.kisi_bazli_arz_l:.0f}", "L/gün",
             f"{g.kisi_sayisi} kişi"),
            ("Armatür Bazlı Arz",         f"{s.armatur_bazli_arz_l:.0f}", "L/gün",
             f"{len(g.armaturler)} armatür"),
            ("Toplam Arz (Verimli)",      f"{s.toplam_arz_l:.0f}", "L/gün",
             f"%{g.toplama_verim_yuzde:.0f} verim"),
            ("Günlük Talep",              f"{s.gunluk_talep_l:.0f}", "L/gün", ""),
            ("", "", "", ""),
            ("EN 16941-2 DENGE", "", "", ""),
            ("Tasarım Kapasitesi",        f"{s.tasarim_kapasitesi_l:.0f}", "L/gün",
             "min(Arz, Talep)"),
            ("Eşzamanlı Debi",            f"{s.eszamanli_debi_ls:.2f}", "L/s",
             f"{s.eszamanli_debi_m3h:.2f} m³/h"),
            ("", "", "", ""),
            ("ARITMA VE DEPOLAMA", "", "", ""),
            ("Filtre Kesit Alanı",        f"{s.filtre_alan_m2:.3f}", "m²",
             f"v_yük: {g.filtre_yuzey_yuku_mh:.1f} m/h"),
            ("Filtre Çapı",               f"{s.filtre_cap_mm:.0f}", "mm", ""),
            ("Depo Hacmi",                f"{s.depo_hacmi_l:.0f}", "L",
             f"{s.depo_hacmi_m3:.2f} m³"),
            ("Seçilen Depo (Standart)",   f"{s.secilen_depo_m3:.1f}", "m³", ""),
            ("", "", "", ""),
            ("KALİTE", "", "", ""),
            ("Kalite Seviyesi",           s.kalite_seviyesi, "-", g.kullanim_amaci),
            ("Filtrasyon",                s.filtrasyon_tipi, "-", ""),
            ("Dezenfeksiyon",             s.dezenfeksiyon_tipi, "-", ""),
            ("", "", "", ""),
            ("POMPA", "", "", ""),
            ("Statik Yükseklik",          f"{s.pompa_statik_mss:.1f}", "mSS", ""),
            ("Boru Kaybı",                f"{s.pompa_boru_kayip_mss:.1f}", "mSS", ""),
            ("Membran (TMP)",             f"{g.membran_basinc_mss:.1f}", "mSS", ""),
            ("TOPLAM BASMA",              f"{s.pompa_toplam_mss:.1f}", "mSS",
             f"≈ {s.pompa_toplam_mss/10.197:.2f} bar"),
            ("Hidrolik Güç",              f"{s.pompa_hidrolik_kw:.3f}", "kW", ""),
            ("Elektrik Güç",              f"{s.pompa_elektrik_kw:.3f}", "kW", ""),
            ("", "", "", ""),
            ("YILLIK KAZANÇ", "", "", ""),
            ("Yıllık Su Tasarrufu",       f"{s.yillik_tasarruf_m3:.1f}", "m³/yıl",
             f"{kat.YILLIK_GUN_SAYISI} gün"),
        ]

        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<18} {row[2]:<12} {row[3]:<30}")

        if s.uyarilar:
            L.append("-" * 95)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  5) YAĞMUR İNİŞ BORULARI
    # =================================================================
    def yagmur_inis_hesapla(
        self, girdi: YagmurInisGirdi
    ) -> YagmurInisSonucu:
        """
        Yağmur iniş boruları hesabı (TS 2327 / TS EN 12056-3).

        Adımlar:
          1) Tasarım debisi: Q = C × i × A
          2) Sistem tipi hız limitleri
          3) Gerekli çap (süreklilik)
          4) Uygun DN seç
          5) Reynolds + sürtünme (Colebrook)
          6) Sürtünme kaybı (Darcy-Weisbach)
          7) İniş borusu sayısı (hat başına maks. alan)
          8) Oluk ebadı önerisi
          9) Hasat deposu (opsiyonel)
        """
        s = YagmurInisSonucu()

        # --- 1. Tasarım debisi ---
        Q_ls = girdi.akis_katsayisi_c * girdi.yagmur_siddeti_ls_m2 * girdi.cati_alani_m2
        s.tasarim_debisi_ls = Q_ls
        s.tasarim_debisi_m3h = Q_ls * 3.6

        if Q_ls <= 0:
            s.uyarilar.append("Tasarım debisi sıfır! Parametreleri kontrol edin.")
            s.rapor_metni = self._yagmur_inis_rapor(girdi, s)
            return s

        # --- 2. Sistem tipi hız limitleri ---
        sistem_veri = kat.SISTEM_TIPLERI_YAGMUR.get(
            girdi.sistem_tipi, {"tasarim_hiz": 1.2, "max_hiz": 1.5}
        )
        v_dizayn = sistem_veri["tasarim_hiz"]
        v_max = sistem_veri["max_hiz"]
        s.max_hiz_ms = v_max

        # --- 3. Gerekli çap ---
        Q_m3s = Q_ls / 1000.0
        A_req = Q_m3s / v_dizayn if v_dizayn > 0 else 0.0
        D_hesap_m = math.sqrt(4.0 * A_req / math.pi) if A_req > 0 else 0.0
        s.hesaplanan_cap_mm = D_hesap_m * 1000.0

        # --- 4. Uygun DN seç ---
        secilen_dn = "DN250"
        secilen_ic = kat.DN_LISTESI_YAGMUR["DN250"]
        for dn, ic in kat.DN_LISTESI_YAGMUR.items():
            if ic >= s.hesaplanan_cap_mm:
                secilen_dn = dn
                secilen_ic = ic
                break
        s.secilen_dn = secilen_dn
        s.secilen_ic_cap_mm = secilen_ic

        # --- 5. Gerçek hız + Reynolds + sürtünme ---
        D_m = secilen_ic / 1000.0
        A = math.pi * (D_m ** 2) / 4.0
        v_ger = Q_m3s / A if A > 0 else 0.0
        s.gercek_hiz_ms = v_ger

        rho = kat.YAGMUR_SU_RHO
        nu = kat.YAGMUR_SU_NU
        Re = (v_ger * D_m) / nu if (D_m > 0 and nu > 0) else 0.0
        s.reynolds = Re

        eps_mm = kat.PURUZLULUK_YAGMUR.get(girdi.boru_malzemesi, 0.0015)
        eps = eps_mm / 1000.0

        if Re < 2300:
            f = 64.0 / Re if Re > 0 else 0.02
        else:
            try:
                f = 0.25 / (math.log10(
                    eps / (3.7 * D_m) + 5.74 / (Re ** 0.9)
                )) ** 2
            except (ValueError, ZeroDivisionError):
                f = 0.02
        s.surtunme_faktoru = f

        # --- 6. Sürtünme kaybı ---
        if D_m > 0:
            h_f = f * (girdi.boru_uzunlugu_m / D_m) * (v_ger ** 2) / (2 * 9.81)
        else:
            h_f = 0.0
        s.surtunme_kaybi_mss = h_f

        emniyet = girdi.emniyet_yuzde / 100.0
        s.toplam_kayip_mss = h_f * (1.0 + emniyet)

        # --- 7. İniş borusu sayısı ---
        maks_alan = kat.HAT_BASI_MAKS_ALAN.get(girdi.sistem_tipi, 150.0)
        s.hat_basi_maks_alan_m2 = maks_alan
        if maks_alan > 0:
            s.inis_boru_sayisi = max(1, math.ceil(girdi.cati_alani_m2 / maks_alan))
        else:
            s.inis_boru_sayisi = 1

        # --- 8. Oluk ebadı önerisi ---
        boru_sayisi = s.inis_boru_sayisi
        s.oluk_genislik_mm = max(100, min(200, 120 + boru_sayisi * 5))
        s.oluk_yukseklik_mm = max(80, min(150, 90 + boru_sayisi * 3))

        # --- 9. Hasat deposu (opsiyonel) ---
        if girdi.hasat_deposu_aktif:
            yillik_pot = (girdi.cati_alani_m2 * girdi.akis_katsayisi_c
                          * (girdi.yillik_yagis_mm / 1000.0))
            s.hasat_yillik_potansiyel_m3 = yillik_pot

            gunluk_talep = girdi.sulama_alani_m2 * 0.003
            s.hasat_gunluk_talep_m3 = gunluk_talep

            depo_ihtiyac = gunluk_talep * girdi.depolama_suresi_gun
            min_depo = yillik_pot / 365.0 * 1.5
            depo_ideal = max(depo_ihtiyac, min_depo)
            s.hasat_depo_hacmi_m3 = depo_ideal

            secilen = kat.HASAT_DEPO_STANDART[-1]
            for d in kat.HASAT_DEPO_STANDART:
                if d >= depo_ideal:
                    secilen = d
                    break
            s.hasat_secilen_depo_m3 = secilen

        # --- Değerlendirme ---
        s.hiz_uygun = v_ger <= v_max

        if not s.hiz_uygun:
            s.uyarilar.append(
                f"Akış hızı {v_ger:.2f} m/s > {v_max:.1f} m/s "
                f"({girdi.sistem_tipi}). Daha büyük DN seçin."
            )
        if s.inis_boru_sayisi > 1:
            s.uyarilar.append(
                f"Çatı alanı {girdi.cati_alani_m2:.0f} m² > {maks_alan:.0f} m². "
                f"En az {s.inis_boru_sayisi} iniş borusu gerekli."
            )

        # --- Rapor ---
        s.rapor_metni = self._yagmur_inis_rapor(girdi, s)
        return s

    def _yagmur_inis_rapor(
        self, g: YagmurInisGirdi, s: YagmurInisSonucu
    ) -> str:
        """Yağmur iniş boruları rapor metni."""
        L = []
        sep = "=" * 90
        L.append(sep)
        L.append(f"{'TEKNİK YAĞMUR İNİŞ VE HASAT DEPOSU HESAP RAPORU':^90}")
        L.append(f"{'TS 2327 / TS EN 12056-3 Standart Doğrulaması':^90}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Çatı: {g.cati_alani_m2:.0f} m²  |  Tip: {g.cati_tipi}")
        L.append(f"Sistem: {g.sistem_tipi}  |  Malzeme: {g.boru_malzemesi}")
        L.append("-" * 90)
        L.append(f"{'PARAMETRE':<30} {'DEĞER':<18} {'BİRİM':<12} {'AÇIKLAMA':<28}")
        L.append("-" * 90)

        satirlar = [
            ("Çatı Akış Katsayısı (C)",   f"{g.akis_katsayisi_c:.2f}", "-", g.cati_tipi),
            ("Yağmur Şiddeti (i)",        f"{g.yagmur_siddeti_ls_m2:.3f}", "L/s·m²", g.yagmur_frekans),
            ("Tasarım Debisi (Q)",        f"{s.tasarim_debisi_ls:.2f}", "L/s",
             f"{s.tasarim_debisi_m3h:.2f} m³/h"),
            ("Sistem Tipi Hız Limiti",    f"{s.max_hiz_ms:.1f}", "m/s", g.sistem_tipi),
            ("Hesaplanan Min. Çap",       f"{s.hesaplanan_cap_mm:.1f}", "mm", "Teorik"),
            ("Seçilen DN",                s.secilen_dn, "-",
             f"İç çap: {s.secilen_ic_cap_mm:.1f} mm"),
            ("Gerçek Akış Hızı",          f"{s.gercek_hiz_ms:.2f}", "m/s",
             "✅ UYGUN" if s.hiz_uygun else "❌ LİMİT AŞILDI"),
            ("Reynolds Sayısı",           f"{s.reynolds:.0f}", "-",
             "Türbülanslı" if s.reynolds >= 2300 else "Laminer"),
            ("Sürtünme Faktörü",          f"{s.surtunme_faktoru:.4f}", "-", "Colebrook"),
            ("Boru Uzunluğu",             f"{g.boru_uzunlugu_m:.1f}", "m", ""),
            ("Sürtünme Kaybı",            f"{s.surtunme_kaybi_mss:.3f}", "mSS", ""),
            ("Toplam Kayıp (Emniyetli)",  f"{s.toplam_kayip_mss:.2f}", "mSS",
             f"%{g.emniyet_yuzde:.0f} emniyet"),
            ("İniş Borusu Sayısı",        f"{s.inis_boru_sayisi}", "adet",
             f"Hat başı maks. {s.hat_basi_maks_alan_m2:.0f} m²"),
            ("Önerilen Oluk Ebadı",       f"{s.oluk_genislik_mm}x{s.oluk_yukseklik_mm}", "mm",
             "G x Y"),
        ]

        for row in satirlar:
            L.append(f"{row[0]:<30} {row[1]:<18} {row[2]:<12} {row[3]:<28}")

        if g.hasat_deposu_aktif:
            L.append("-" * 90)
            L.append("YAĞMUR HASAT DEPOSU:")
            L.append(f"  • Yıllık potansiyel      : {s.hasat_yillik_potansiyel_m3:.1f} m³/yıl")
            L.append(f"  • Günlük sulama talebi   : {s.hasat_gunluk_talep_m3:.3f} m³/gün")
            L.append(f"  • Hesaplanan depo hacmi  : {s.hasat_depo_hacmi_m3:.1f} m³")
            L.append(f"  • Seçilen standart depo  : {s.hasat_secilen_depo_m3} m³")

        if s.uyarilar:
            L.append("-" * 90)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  6) YAĞMUR SUYU HASADI
    # =================================================================
    def yagmur_hasadi_hesapla(
        self, girdi: YagmurHasatGirdi
    ) -> YagmurHasatSonucu:
        """
        Yağmur suyu hasadı hesabı (DIN 1986-100 mass curve).

        Adımlar:
          1) Yıllık hasat potansiyeli
          2) 12 aylık arz-talep dengesi (kümülatif)
          3) Depo hacmi = |min kümülatif fark|
          4) Emniyet faktörü
          5) Standart depo seçimi
          6) Pik drenaj debisi
        """
        s = YagmurHasatSonucu()

        # --- 1. Yıllık potansiyel ---
        yillik_pot = (girdi.cati_alani_m2
                      * girdi.akis_katsayisi_c
                      * (girdi.yillik_yagis_mm / 1000.0))
        s.yillik_potansiyel_m3 = yillik_pot

        # --- 2. 12 aylık kümülatif denge ---
        aylar = list(kat.AYLIK_ORANLAR_HASAT.keys())
        oranlar = list(kat.AYLIK_ORANLAR_HASAT.values())
        gunler = kat.AY_GUN_SAYILARI

        aylik_arzlar = []
        aylik_talepler = []
        kumulatif = 0.0
        min_kumulatif = 0.0

        for i, _ay in enumerate(aylar):
            arz_ay = yillik_pot * oranlar[i]
            talep_ay = (girdi.sulama_alani_m2
                        * girdi.sulama_miktar_l_m2_gun
                        * gunler[i]) / 1000.0
            aylik_arzlar.append(arz_ay)
            aylik_talepler.append(talep_ay)

            fark = arz_ay - talep_ay
            kumulatif += fark
            if kumulatif < min_kumulatif:
                min_kumulatif = kumulatif

        s.aylik_arzlar_m3 = aylik_arzlar
        s.aylik_talepler_m3 = aylik_talepler
        s.min_kumulatif_fark_m3 = min_kumulatif

        # --- 3. Depo hacmi ---
        if min_kumulatif < 0:
            depo_ideal = abs(min_kumulatif)
        else:
            depo_ideal = yillik_pot * 0.05
        s.depo_hacmi_ideal_m3 = depo_ideal

        # --- 4. Emniyet faktörü ---
        emniyet = girdi.emniyet_yuzde / 100.0
        depo_emniyetli = depo_ideal * (1.0 + emniyet)
        s.depo_hacmi_emniyetli_m3 = depo_emniyetli

        # --- 5. Standart depo seçimi ---
        secilen = kat.HASAT_DEPO_STANDART[-1]
        for d in kat.HASAT_DEPO_STANDART:
            if d >= depo_emniyetli:
                secilen = d
                break
        s.secilen_depo_m3 = secilen

        # --- 6. Pik drenaj debisi ---
        s.pik_drenaj_debisi_ls = (girdi.cati_alani_m2
                                   * girdi.akis_katsayisi_c
                                   * girdi.pik_yagis_r55_ls_m2)

        # --- Değerlendirme ---
        if depo_emniyetli > 100.0:
            s.uyarilar.append(
                f"Depo hacmi {depo_emniyetli:.1f} m³ çok büyük. "
                f"Sulama alanı veya depolama süresi azaltılabilir."
            )
        if s.pik_drenaj_debisi_ls > 100.0:
            s.uyarilar.append(
                f"Pik drenaj debisi {s.pik_drenaj_debisi_ls:.1f} L/s yüksek. "
                f"Yağmur iniş sistemi kontrol edin."
            )

        # --- Rapor ---
        s.rapor_metni = self._yagmur_hasat_rapor(girdi, s)
        return s

    def _yagmur_hasat_rapor(
        self, g: YagmurHasatGirdi, s: YagmurHasatSonucu
    ) -> str:
        """Yağmur hasadı rapor metni."""
        L = []
        sep = "=" * 90
        L.append(sep)
        L.append(f"{'SÜRDÜRÜLEBİLİR YAĞMUR SUYU HASADI RAPORU (DIN 1986-100)':^90}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}")
        L.append(f"Çatı: {g.cati_alani_m2:.0f} m²  |  Tip: {g.cati_tipi}  |  C: {g.akis_katsayisi_c:.2f}")
        L.append("-" * 90)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<18} {'BİRİM':<12} {'AÇIKLAMA':<25}")
        L.append("-" * 90)

        satirlar = [
            ("Yıllık Toplam Yağış",      f"{g.yillik_yagis_mm:.0f}", "mm/yıl", "MGM"),
            ("Yıllık Hasat Potansiyeli", f"{s.yillik_potansiyel_m3:.1f}", "m³/yıl", ""),
            ("Günlük Sulama Talebi",     f"{s.sulama_gunluk_m3:.3f}", "m³/gün",
             f"{g.sulama_alani_m2:.0f} m² × {g.sulama_miktar_l_m2_gun:.1f} L/m²"),
            ("Pik Drenaj Debisi",        f"{s.pik_drenaj_debisi_ls:.2f}", "L/s",
             "r5,5 bazlı"),
            ("", "", "", ""),
            ("KÜMÜLATİF DENGE", "", "", ""),
            ("Min. Kümülatif Fark",      f"{s.min_kumulatif_fark_m3:.2f}", "m³",
             "Depo ihtiyacı"),
            ("Depo Hacmi (İdeal)",       f"{s.depo_hacmi_ideal_m3:.2f}", "m³", ""),
            ("Depo Hacmi (Emniyetli)",   f"{s.depo_hacmi_emniyetli_m3:.2f}", "m³",
             f"%{g.emniyet_yuzde:.0f} emniyet"),
            ("Seçilen Standart Depo",    f"{s.secilen_depo_m3:.1f}", "m³", ""),
        ]

        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<18} {row[2]:<12} {row[3]:<25}")

        # 12 aylık tablo
        L.append("-" * 90)
        L.append("12 AYLIK ARZ-TALEP DENGESİ:")
        L.append(f"  {'AY':<12} {'ARZ (m³)':<12} {'TALEP (m³)':<12} {'FARK (m³)':<12}")
        L.append("  " + "-" * 50)

        aylar = list(kat.AYLIK_ORANLAR_HASAT.keys())
        kumulatif = 0.0
        for i, ay in enumerate(aylar):
            arz = s.aylik_arzlar_m3[i] if i < len(s.aylik_arzlar_m3) else 0.0
            talep = s.aylik_talepler_m3[i] if i < len(s.aylik_talepler_m3) else 0.0
            fark = arz - talep
            kumulatif += fark
            L.append(f"  {ay:<12} {arz:>10.2f} {talep:>12.2f} {fark:>12.2f}")

        if s.uyarilar:
            L.append("-" * 90)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  7) HİDROFOR (MERKEZİ KULLANMA SUYU)
    # =================================================================
    def hidrofor_hesapla(self, girdi: HidroforGirdi) -> HidroforSonucu:
        """
        Hidrofor hesabı (TS 1252 / DIN 1988-5).

        Adımlar:
          1) Günlük ihtiyaç (kullanım tipine göre farklı formül)
          2) Eşzamanlı pik debi (L/s → m³/h)
          3) Sürtünme (Colebrook-White — Newton-Raphson)
          4) Boru + yerel kayıplar
          5) Toplam basınç: statik + kayıp + lans (15 mSS)
          6) Hidrolik + elektrik güç
          7) Membranlı tank (DIN 1988-5)
        """
        s = HidroforSonucu()

        # --- 1. Günlük ihtiyaç (tip bazlı) ---
        tip = girdi.kullanim_tipi
        Q_ls = 0.0
        eszaman = 0.5

        if "Konut" in tip:
            toplam_kisi = girdi.daire_sayisi * girdi.kisi_sayisi_daire
            Q_gunluk = toplam_kisi * kat.HIDROFOR_KISI_IHTIYACI["Konut"]
            eszaman = girdi.eszaman_konut
            Q_ls = (Q_gunluk / 86400.0) * eszaman * 1.5
            s.gunluk_ihtiyac_l = Q_gunluk

        elif "Ticari" in tip:
            toplam_kisi = girdi.calisan_sayisi_ticari + girdi.ziyaretci_sayisi
            Q_gunluk = toplam_kisi * kat.HIDROFOR_KISI_IHTIYACI["Ticari (Ofis)"]
            eszaman = girdi.eszaman_ticari
            Q_armatur = (girdi.wc_adet * kat.HIDROFOR_WC_DEBI_LS
                         + girdi.dus_adet * kat.HIDROFOR_DUS_DEBI_LS) * eszaman
            Q_ls = (Q_gunluk / 86400.0) * 1.2 + Q_armatur
            s.gunluk_ihtiyac_l = Q_gunluk

        else:  # Endüstriyel
            Q_gunluk = (girdi.calisan_sayisi_end * kat.HIDROFOR_KISI_IHTIYACI["Endüstriyel"]
                        + girdi.uretim_hatti * kat.HIDROFOR_HAT_EK_YUK_L)
            eszaman = girdi.eszaman_end
            Q_armatur = girdi.musluk_adet * kat.HIDROFOR_MUSLUK_DEBI_LS * eszaman
            Q_ls = (Q_gunluk / 86400.0) * 1.3 + Q_armatur
            s.gunluk_ihtiyac_l = Q_gunluk

        s.eszaman_faktoru = eszaman
        Q_m3h = Q_ls * 3.6
        s.eszamanli_debi_ls = Q_ls
        s.eszamanli_debi_m3h = Q_m3h

        if Q_m3h <= 0:
            s.uyarilar.append("Debi sıfır! Parametreleri kontrol edin.")
            s.rapor_metni = self._hidrofor_rapor(girdi, s)
            return s

        # --- 2. Boru iç çapı ve hız ---
        D_ic_mm = kat.DN_LISTESI_HIDROFOR.get(girdi.boru_dn, 52.5)
        D_m = D_ic_mm / 1000.0
        s.boru_ic_cap_mm = D_ic_mm

        Q_m3s = Q_m3h / 3600.0
        A = math.pi * (D_m ** 2) / 4.0
        v = Q_m3s / A if A > 0 else 0.0
        s.akis_hizi_ms = v

        # --- 3. Sürtünme (Colebrook-White) ---
        nu = kat.HIDROFOR_SU_NU
        Re = (v * D_m) / nu if (D_m > 0 and nu > 0) else 0.0
        s.reynolds = Re

        eps_mm = kat.HIDROFOR_BORU_PURUZLULUK.get(girdi.boru_malzemesi, 0.007)
        eps = eps_mm / 1000.0

        if Re <= 0:
            f = 0.02
        elif Re < 2300:
            f = 64.0 / Re
        else:
            term = (eps / (3.7 * D_m)) ** 1.11 + 6.9 / Re
            f_guess = (-1.8 * math.log10(term)) ** -2
            for _ in range(15):
                try:
                    inv_sqrt_f = 1.0 / math.sqrt(f_guess)
                    arg = eps / (3.7 * D_m) + 2.51 / (Re * math.sqrt(f_guess))
                    val = inv_sqrt_f + 2.0 * math.log10(arg)
                    deriv = (-0.5 * (f_guess ** -1.5)
                             * (1.0 + (2.0 / math.log(10)) * (1.0 / arg)
                                * (2.51 / Re) * 0.5))
                    if abs(deriv) < 1e-12:
                        break
                    f_next = f_guess - val / deriv
                    if f_next <= 0:
                        break
                    if abs(f_next - f_guess) < 1e-6:
                        f_guess = f_next
                        break
                    f_guess = f_next
                except (ValueError, ZeroDivisionError):
                    break
            f = f_guess
        s.surtunme_faktoru = f

        # --- 4. Sürtünme + yerel kayıplar ---
        if D_m > 0:
            h_f = f * (girdi.boru_uzunlugu_m / D_m) * (v ** 2) / (2 * 9.81)
        else:
            h_f = 0.0
        s.surtunme_kaybi_mss = h_f

        zeta_toplam = girdi.dirsek_adet * 0.5 + girdi.vana_adet * 0.3
        h_yerel = zeta_toplam * (v ** 2) / (2 * 9.81)
        s.yerel_kayip_mss = h_yerel

        emniyet = girdi.emniyet_yuzde / 100.0
        h_toplam = (h_f + h_yerel) * (1.0 + emniyet)
        s.toplam_kayip_mss = h_toplam

        # --- 5. Toplam basınç ---
        s.statik_basinc_mss = girdi.bina_yukseklik_m
        s.lans_basinc_mss = kat.HIDROFOR_LANS_BASINC_MSS
        H_requ = s.statik_basinc_mss + h_toplam + s.lans_basinc_mss
        s.gerekli_basinc_mss = H_requ
        s.gerekli_basinc_bar = H_requ * 0.0981

        # --- 6. Güç ---
        pompa_verim = girdi.pompa_verim_yuzde / 100.0
        if pompa_verim <= 0:
            pompa_verim = 0.60
        P_hid = (Q_m3h * H_requ) / (367.0 * pompa_verim)
        s.hidrolik_guc_kw = P_hid
        s.elektrik_guc_kw = P_hid * 1.1

        # --- 7. Membranlı tank (DIN 1988-5) ---
        P_alt = s.gerekli_basinc_bar - kat.HIDROFOR_BASINC_BANDI_BAR / 2.0
        if P_alt < 1.0:
            P_alt = 1.0
        P_ust = P_alt + kat.HIDROFOR_BASINC_BANDI_BAR
        s.tank_alt_basinc_bar = P_alt
        s.tank_ust_basinc_bar = P_ust

        if (P_ust - P_alt) > 0:
            V_tank_m3 = (0.33 * Q_m3h * (P_ust + 1.0)
                         / ((P_ust - P_alt) * kat.HIDROFOR_SALT_SAYISI))
        else:
            V_tank_m3 = Q_m3h * 0.15
        V_tank_l = V_tank_m3 * 1000.0
        s.tank_teorik_litre = V_tank_l

        secilen = kat.HIDROFOR_TANK_STANDART_L[-1]
        for t in kat.HIDROFOR_TANK_STANDART_L:
            if t >= V_tank_l:
                secilen = t
                break
        s.secilen_tank_litre = secilen

        # --- Uyarılar ---
        if v > 3.0:
            s.uyarilar.append(
                f"Akış hızı {v:.2f} m/s çok yüksek. Daha büyük DN seçin."
            )
        if H_requ > 100.0:
            s.uyarilar.append(
                f"Toplam basınç {H_requ:.1f} mSS çok yüksek. "
                f"Kademeli pompa sistemi düşünülebilir."
            )

        # --- Rapor ---
        s.rapor_metni = self._hidrofor_rapor(girdi, s)
        return s

    def _hidrofor_rapor(self, g: HidroforGirdi, s: HidroforSonucu) -> str:
        """Hidrofor rapor metni."""
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'MERKEZİ KULLANMA SUYU HİDROFOR SİSTEMİ RAPORU (TS 1252 / DIN 1988-5)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Kullanım: {g.kullanim_tipi}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<18} {'BİRİM':<12} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Kullanım Tipi",              g.kullanim_tipi, "-", ""),
            ("Bina Yüksekliği",            f"{g.bina_yukseklik_m:.1f}", "m", "Statik basınç"),
            ("Günlük Su İhtiyacı",         f"{s.gunluk_ihtiyac_l:.0f}", "L/gün", ""),
            ("Eşzaman Faktörü",            f"{s.eszaman_faktoru:.2f}", "-", ""),
            ("Eşzamanlı Pik Debi",         f"{s.eszamanli_debi_ls:.2f}", "L/s",
             f"{s.eszamanli_debi_m3h:.2f} m³/h"),
            ("", "", "", ""),
            ("HİDROLİK", "", "", ""),
            ("Boru İç Çapı",               f"{s.boru_ic_cap_mm:.1f}", "mm", g.boru_dn),
            ("Akış Hızı",                  f"{s.akis_hizi_ms:.2f}", "m/s",
             "✅ Uygun" if s.akis_hizi_ms < 3.0 else "⚠️ Yüksek"),
            ("Reynolds",                   f"{s.reynolds:.0f}", "-",
             "Türbülanslı" if s.reynolds >= 2300 else "Laminer"),
            ("Sürtünme Faktörü",           f"{s.surtunme_faktoru:.4f}", "-", "Colebrook-White"),
            ("Sürtünme Kaybı",             f"{s.surtunme_kaybi_mss:.2f}", "mSS", ""),
            ("Yerel Kayıplar",             f"{s.yerel_kayip_mss:.2f}", "mSS",
             f"{g.dirsek_adet} dirsek + {g.vana_adet} vana"),
            ("Toplam Kayıp (Emniyetli)",   f"{s.toplam_kayip_mss:.2f}", "mSS",
             f"%{g.emniyet_yuzde:.0f} emniyet"),
            ("", "", "", ""),
            ("BASINÇ", "", "", ""),
            ("Statik Basınç",              f"{s.statik_basinc_mss:.1f}", "mSS", ""),
            ("Kritik Kat Lans Basıncı",    f"{s.lans_basinc_mss:.1f}", "mSS", "TS EN 806"),
            ("TOPLAM BASMA (H)",           f"{s.gerekli_basinc_mss:.1f}", "mSS",
             f"≈ {s.gerekli_basinc_bar:.2f} bar"),
            ("", "", "", ""),
            ("GÜÇ", "", "", ""),
            ("Hidrolik Güç",               f"{s.hidrolik_guc_kw:.3f}", "kW", ""),
            ("Elektrik Güç",               f"{s.elektrik_guc_kw:.3f}", "kW",
             f"%{g.pompa_verim_yuzde:.0f} pompa verimi"),
            ("", "", "", ""),
            ("MEMBRANLI DENGE TANKI (DIN 1988-5)", "", "", ""),
            ("Alt Basınç (P_alt)",         f"{s.tank_alt_basinc_bar:.2f}", "bar", ""),
            ("Üst Basınç (P_üst)",         f"{s.tank_ust_basinc_bar:.2f}", "bar", ""),
            ("Teorik Tank Hacmi",          f"{s.tank_teorik_litre:.0f}", "L", ""),
            ("Seçilen Standart Tank",      f"{s.secilen_tank_litre}", "L", ""),
        ]

        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<18} {row[2]:<12} {row[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  8) PİS SU TESİSATI
    # =================================================================
    def pis_su_hesapla(self, girdi: PisSuGirdi) -> PisSuSonucu:
        """
        Pis su tesisatı hesabı (TS EN 12056-2).

        Adımlar:
          1) Armatür debileri topla (DU = L/s)
          2) Eş zamanlı debi
          3) Manning denklemi ile teorik çap
          4) Uygun DN seç (500-2500 mm)
          5) Tam dolu akış hidrolik değerler
          6) Kısmi doluluk oranı (Q/Q_tam)
          7) Theta açısı iterasyonu (Newton-Raphson, 50 iter)
          8) Kısmi doluluk geometrik entegrasyon
          9) Sürtünme + yerel kayıplar
          10) Vize: hız (0.5-3 m/s) + doluluk (h/d ≤ 0.5 veya 0.7)
        """
        s = PisSuSonucu()

        # --- 1. Armatür debisi ---
        toplam_du = 0.0
        armatur_detay = []
        for adi, adet in girdi.armaturler.items():
            if adet <= 0:
                continue
            birim = kat.ARMATUR_DEBI_PIS.get(adi, 0.0)
            q_arm = birim * adet
            toplam_du += q_arm
            armatur_detay.append({
                "adi": adi,
                "adet": adet,
                "birim_debi_ls": birim,
                "toplam_ls": q_arm,
            })
        s.toplam_du_ls = toplam_du
        s.armatur_detay = armatur_detay  # ASCII uyumu

        if toplam_du <= 0:
            s.uyarilar.append("Hiç armatür seçilmedi!")
            s.rapor_metni = self._pis_su_rapor(girdi, s)
            return s

        # --- 2. Eş zamanlı debi ---
        Q_ls = toplam_du * girdi.eszaman
        Q_m3h = Q_ls * 3.6
        Q_m3s = Q_ls / 1000.0
        s.eszamanli_debi_ls = Q_ls
        s.eszamanli_debi_m3h = Q_m3h

        # --- 3. Manning teorik çap ---
        egim = girdi.egim_yuzde / 100.0
        if egim <= 0:
            s.uyarilar.append("Eğim sıfır! Hesap yapılamadı.")
            s.rapor_metni = self._pis_su_rapor(girdi, s)
            return s

        n = kat.MANNING_N.get(girdi.boru_malzemesi, 0.009)
        D_hesap_m = (((Q_ls / 1000.0) * n * kat.MANNING_KATSAYI)
                     / math.sqrt(egim)) ** 0.375
        D_hesap_mm = D_hesap_m * 1000.0
        s.hesaplanan_cap_mm = D_hesap_mm

        # --- 4. Uygun DN seç ---
        dn_liste = sorted(kat.DN_LISTESI_PIS.keys())
        secilen_dn = dn_liste[-1]
        secilen_ic = kat.DN_LISTESI_PIS[secilen_dn]
        for dn in dn_liste:
            if kat.DN_LISTESI_PIS[dn] >= D_hesap_mm:
                secilen_dn = dn
                secilen_ic = kat.DN_LISTESI_PIS[dn]
                break
        s.secilen_dn = secilen_dn
        s.secilen_ic_cap_mm = secilen_ic

        D_m = secilen_ic / 1000.0

        # --- 5. Tam dolu akış ---
        A_tam = math.pi * (D_m ** 2) / 4.0
        R_tam = D_m / 4.0
        Q_tam_m3s = (1.0 / n) * A_tam * (R_tam ** (2.0/3.0)) * math.sqrt(egim)
        s.A_tam_m2 = A_tam
        s.R_tam_m = R_tam
        s.Q_tam_m3s = Q_tam_m3s

        if Q_tam_m3s <= 0:
            s.uyarilar.append("Tam dolu debi sıfır!")
            s.rapor_metni = self._pis_su_rapor(girdi, s)
            return s

        # --- 6. Kısmi doluluk oranı ---
        q_orani = min(Q_m3s / Q_tam_m3s, 1.0)
        s.q_orani = q_orani

        # --- 7. Theta açısı iterasyonu ---
        def q_theta(theta):
            if theta <= 0:
                return 0.0
            if theta >= 2 * math.pi:
                return 1.0
            A_oran = (theta - math.sin(theta)) / (2 * math.pi)
            R_oran = 1.0 - math.sin(theta) / theta
            return A_oran * (R_oran ** (2.0/3.0))

        theta_low = 0.0001
        theta_high = 2 * math.pi
        for _ in range(kat.PIS_THETA_MAX_ITER):
            theta_mid = (theta_low + theta_high) / 2.0
            val = q_theta(theta_mid)
            if val < q_orani:
                theta_low = theta_mid
            else:
                theta_high = theta_mid
            if (theta_high - theta_low) < kat.PIS_THETA_TOLERANS:
                break
        theta = (theta_low + theta_high) / 2.0
        s.theta_rad = theta

        # --- 8. Kısmi doluluk geometrik ---
        A_kismi = (D_m ** 2 / 8.0) * (theta - math.sin(theta))
        R_kismi = (D_m / 4.0) * (1.0 - math.sin(theta) / theta) if theta > 0 else 0.0
        h_val = (D_m / 2.0) * (1.0 - math.cos(theta / 2.0))
        d_orani = h_val / D_m
        v_kismi = Q_m3s / A_kismi if A_kismi > 0 else 0.0

        s.A_kismi_m2 = A_kismi
        s.R_kismi_m = R_kismi
        s.h_val_m = h_val
        s.d_orani = d_orani
        s.v_kismi_ms = v_kismi

        # --- 9. Kayıplar ---
        if R_kismi > 0:
            h_f = (n * v_kismi * girdi.boru_uzunlugu_m) / (R_kismi ** (2.0/3.0))
        else:
            h_f = 0.0
        s.surtunme_kaybi_mss = h_f

        L_eq_dirsek = 1.2 if secilen_dn >= 100 else 0.8
        L_eq_tbag = 1.5 if secilen_dn >= 100 else 1.0
        L_eq_red = 0.6 if secilen_dn >= 100 else 0.4

        L_ek = (girdi.dirsek_adet * L_eq_dirsek
                + girdi.tbag_adet * L_eq_tbag
                + girdi.reduksiyon_adet * L_eq_red)

        if R_kismi > 0:
            h_yerel = (n * v_kismi * L_ek) / (R_kismi ** (2.0/3.0))
        else:
            h_yerel = 0.0
        s.yerel_kayip_mss = h_yerel

        h_toplam = h_f + h_yerel
        s.toplam_kayip_mss = h_toplam

        emniyet = girdi.emniyet_yuzde / 100.0
        s.toplam_kayip_emniyetli_mss = h_toplam * (1.0 + emniyet)

        # --- 10. Vize ---
        if "Havalandırmasız" in girdi.havalandirma_tipi:
            max_hd = 0.50
        else:
            max_hd = 0.70
        s.max_hd_limiti = max_hd

        s.hiz_uygun = 0.50 <= v_kismi <= 3.0
        s.doluluk_uygun = d_orani <= max_hd

        if not s.hiz_uygun:
            s.uyarilar.append(
                f"Kısmi akış hızı {v_kismi:.2f} m/s "
                f"(0.50-3.0 m/s süpürme hızı dışında)."
            )
        if not s.doluluk_uygun:
            s.uyarilar.append(
                f"Doluluk oranı {d_orani:.2f} > {max_hd:.2f} (TS EN 12056-2)."
            )

        # --- Rapor ---
        s.rapor_metni = self._pis_su_rapor(girdi, s)
        return s

    def _pis_su_rapor(self, g: PisSuGirdi, s: PisSuSonucu) -> str:
        """Pis su rapor metni."""
        L = []
        sep = "=" * 95
        L.append(sep)
        L.append(f"{'BİNALARDA ATIK SU VE PİS SU DRENAJ SİSTEMİ RAPORU (TS EN 12056-2)':^95}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Yapı: {g.yapi_tipi}  |  Malzeme: {g.boru_malzemesi}")
        L.append(f"Eğim: %{g.egim_yuzde:.1f}  |  Havalandırma: {g.havalandirma_tipi}  |  Eş Zaman: {g.eszaman:.2f}")
        L.append("-" * 95)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<18} {'BİRİM':<12} {'AÇIKLAMA':<28}")
        L.append("-" * 95)

        satirlar = [
            ("Toplam Sistem Drenaj Yükü (∑DU)", f"{s.toplam_du_ls:.2f}", "L/s", ""),
            ("Eşzamanlı Tasarım Debisi (Q)", f"{s.eszamanli_debi_ls:.2f}", "L/s",
             f"{s.eszamanli_debi_m3h:.2f} m³/h"),
            ("", "", "", ""),
            ("ÇAP VE HİDROLİK", "", "", ""),
            ("Manning Teorik Çap", f"{s.hesaplanan_cap_mm:.1f}", "mm", ""),
            ("Seçilen DN", f"DN {s.secilen_dn}", "-",
             f"İç çap: {s.secilen_ic_cap_mm:.1f} mm"),
            ("Q/Q_tam Oranı", f"{s.q_orani:.4f}", "-", "Kısmi doluluk"),
            ("Theta Açısı (θ)", f"{s.theta_rad:.4f}", "rad", "Bisection iter"),
            ("Kısmi Akış Hızı", f"{s.v_kismi_ms:.2f}", "m/s",
             "✅ Uygun" if s.hiz_uygun else "❌ RED"),
            ("Hidrolik Doluluk (h/d)", f"{s.d_orani:.3f}", "-",
             f"✅ Uygun" if s.doluluk_uygun else "❌ RED"),
            ("Doluluk Limiti", f"{s.max_hd_limiti:.2f}", "-", g.havalandirma_tipi),
            ("", "", "", ""),
            ("KAYIPLAR", "", "", ""),
            ("Sürtünme Kaybı (h_f)", f"{s.surtunme_kaybi_mss:.3f}", "mSS", "Manning"),
            ("Yerel Kayıplar", f"{s.yerel_kayip_mss:.3f}", "mSS",
             f"{g.dirsek_adet}D + {g.tbag_adet}T + {g.reduksiyon_adet}R"),
            ("Toplam Kayıp", f"{s.toplam_kayip_mss:.3f}", "mSS", ""),
            ("Emniyetli Kayıp", f"{s.toplam_kayip_emniyetli_mss:.3f}", "mSS",
             f"%{g.emniyet_yuzde:.0f} emniyet"),
            ("", "", "", ""),
            ("VİZE", "", "", ""),
            ("Hız Uygun", "✅ ONAYLANDI" if s.hiz_uygun else "❌ RED",
             "-", "0.5-3.0 m/s aralığı"),
            ("Doluluk Uygun", "✅ ONAYLANDI" if s.doluluk_uygun else "❌ RED",
             "-", f"≤ {s.max_hd_limiti:.2f}"),
        ]

        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<18} {row[2]:<12} {row[3]:<28}")

        if s.armatur_detay:  # ASCII uyumu
            L.append("-" * 95)
            L.append("ARMATÜR DÖKÜMÜ:")
            for a in s.armatur_detay:
                L.append(
                    f"  • {a['adi']:<28} {a['adet']:>3} adet × "
                    f"{a['birim_debi_ls']:.2f} = {a['toplam_ls']:.2f} L/s"
                )

        if s.uyarilar:
            L.append("-" * 95)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  9) SU DEPOSU
    # =================================================================
    def su_deposu_hesapla(self, girdi: SuDeposuGirdi) -> SuDeposuSonucu:
        """
        Su deposu hacim ve boyutlandırma hesabı.

        Adımlar:
          1) Hedef hacim: günlük ihtiyaç × depolama günü
          2) Geometrik hacim: en × boy × yükseklik
          3) Fark hesabı (%)
          4) Oto boyutlandırma (L/W = 1.33 oranıyla)
          5) Su yüksekliği (taşma kotu)
          6) Uygunluk değerlendirmesi
        """
        s = SuDeposuSonucu()

        # --- 1. Hedef hacim ---
        hedef = girdi.gunluk_ihtiyac_m3 * girdi.depolama_gun
        s.hedef_hacim_m3 = hedef

        # --- 2. Geometrik hacim ---
        V_geom = girdi.uzunluk_m * girdi.genislik_m * girdi.yukseklik_m
        s.geometrik_hacim_m3 = V_geom

        # --- 3. Fark ---
        if hedef > 0:
            s.hacim_fark_yuzde = ((V_geom - hedef) / hedef) * 100.0
        else:
            s.hacim_fark_yuzde = 0.0

        # --- 4. Oto boyutlandırma ---
        if girdi.yukseklik_m > 0:
            alan = hedef / girdi.yukseklik_m
            genislik = math.sqrt(alan / kat.DEPO_LW_ORANI)
            uzunluk = alan / genislik if genislik > 0 else 0
            s.oto_uzunluk_m = uzunluk
            s.oto_genislik_m = genislik
            s.oto_yukseklik_m = girdi.yukseklik_m

        # --- 5. Su yüksekliği ---
        su_yuksekligi_cm = girdi.kot_tasma_cm - 5.0
        s.su_yuksekligi_cm = su_yuksekligi_cm

        if girdi.yukseklik_m > 0:
            dolu_oran = su_yuksekligi_cm / (girdi.yukseklik_m * 100.0)
            dolu_oran = min(max(dolu_oran, 0.0), 1.0)
            s.kullanilabilir_hacim_m3 = V_geom * dolu_oran

        # --- 6. Uygunluk ---
        s.hacim_uygun = V_geom >= hedef

        if not s.hacim_uygun:
            s.uyarilar.append(
                f"Geometrik hacim ({V_geom:.2f} m³) hedef hacimden "
                f"({hedef:.2f} m³) küçük. Boyutları büyütün."
            )
        if girdi.kot_tasma_cm >= girdi.yukseklik_m * 100:
            s.uyarilar.append(
                f"Taşma kotu ({girdi.kot_tasma_cm:.0f} cm) depo yüksekliğinden "
                f"({girdi.yukseklik_m*100:.0f} cm) yüksek/büyük!"
            )
        if girdi.kot_emis_cm <= girdi.kot_bosaltma_cm:
            s.uyarilar.append(
                f"Emiş kotu ({girdi.kot_emis_cm:.0f} cm) boşaltma kotundan "
                f"({girdi.kot_bosaltma_cm:.0f} cm) yüksek olmalı."
            )
        if girdi.kot_seviye_cm <= girdi.kot_emis_cm:
            s.uyarilar.append(
                f"Seviye göstergesi kotu ({girdi.kot_seviye_cm:.0f} cm) "
                f"emiş kotundan ({girdi.kot_emis_cm:.0f} cm) yüksek olmalı."
            )

        # --- Rapor ---
        s.rapor_metni = self._su_deposu_rapor(girdi, s)
        return s

    def _su_deposu_rapor(self, g: SuDeposuGirdi, s: SuDeposuSonucu) -> str:
        """Su deposu rapor metni."""
        L = []
        sep = "=" * 90
        L.append(sep)
        L.append(f"{'SU DEPOSU HACİM VE BOYUTLANDIRMA RAPORU':^90}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Tip: {g.depo_tipi}  |  Malzeme: {g.malzeme}")
        L.append("-" * 90)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<18} {'BİRİM':<12} {'AÇIKLAMA':<25}")
        L.append("-" * 90)

        satirlar = [
            ("Günlük Su İhtiyacı",        f"{g.gunluk_ihtiyac_m3:.2f}", "m³/gün", ""),
            ("Depolama Süresi",           f"{g.depolama_gun:.1f}", "gün", ""),
            ("Hedef Hacim",               f"{s.hedef_hacim_m3:.2f}", "m³",
             f"{s.hedef_hacim_m3*1000:.0f} L"),
            ("", "", "", ""),
            ("GEOMETRİK HACİM", "", "", ""),
            ("Uzunluk × Genişlik × Yükseklik",
             f"{g.uzunluk_m:.2f} × {g.genislik_m:.2f} × {g.yukseklik_m:.2f}", "m", ""),
            ("Geometrik Hacim",           f"{s.geometrik_hacim_m3:.2f}", "m³",
             f"{s.geometrik_hacim_m3*1000:.0f} L"),
            ("Hedef Farkı",               f"%{s.hacim_fark_yuzde:+.1f}", "%",
             "✅ Uygun" if s.hacim_uygun else "❌ Yetersiz"),
            ("", "", "", ""),
            ("OTO BOYUTLANDIRMA (L/W = 1.33)", "", "", ""),
            ("Önerilen Uzunluk",          f"{s.oto_uzunluk_m:.2f}", "m", ""),
            ("Önerilen Genişlik",         f"{s.oto_genislik_m:.2f}", "m", ""),
            ("Önerilen Yükseklik",        f"{s.oto_yukseklik_m:.2f}", "m", ""),
            ("", "", "", ""),
            ("SU SEVİYESİ", "", "", ""),
            ("Taşma Kotu",                f"{g.kot_tasma_cm:.0f}", "cm", ""),
            ("Su Yüksekliği",             f"{s.su_yuksekligi_cm:.0f}", "cm", ""),
            ("Kullanılabilir Hacim",      f"{s.kullanilabilir_hacim_m3:.2f}", "m³",
             f"{s.kullanilabilir_hacim_m3*1000:.0f} L"),
            ("", "", "", ""),
            ("AĞIZ KOTLARI (tabandan cm)", "", "", ""),
            ("Su Besleme",                f"{g.kot_besleme_cm:.0f}", "cm", ""),
            ("Boşaltma",                  f"{g.kot_bosaltma_cm:.0f}", "cm", ""),
            ("Taşma",                     f"{g.kot_tasma_cm:.0f}", "cm", ""),
            ("Hidrofor Emiş",             f"{g.kot_emis_cm:.0f}", "cm", ""),
            ("Seviye Göstergesi",         f"{g.kot_seviye_cm:.0f}", "cm", ""),
        ]

        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<18} {row[2]:<12} {row[3]:<25}")

        if s.uyarilar:
            L.append("-" * 90)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        return "\n".join(L)


# =====================================================================
#  MODÜL SEVİYESİNDE KISAYOLLAR (PEP 8 uyumlu)
# =====================================================================

def temiz_su_boru_capi_hesapla(
    girdi: TemizSuBoruGirdi
) -> TemizSuBoruSonucu:
    """Temiz su boru çapı hesabı kısayolu."""
    return SihhiMotoru().temiz_su_boru_capi_hesapla(girdi)


def sicak_su_sirkulasyon_hesapla(
    girdi: SicakSuSirkulasyonGirdi
) -> SicakSuSirkulasyonSonucu:
    """Sıcak su sirkülasyon hesabı kısayolu."""
    return SihhiMotoru().sicak_su_sirkulasyon_hesapla(girdi)


def bahce_sulama_hesapla(
    girdi: BahceSulamaGirdi
) -> BahceSulamaSonucu:
    """Bahçe sulama hidroforu hesabı kısayolu."""
    return SihhiMotoru().bahce_sulama_hesapla(girdi)


def gri_su_hesapla(girdi: GriSuGirdi) -> GriSuSonucu:
    """Gri su geri kazanım hesabı kısayolu."""
    return SihhiMotoru().gri_su_hesapla(girdi)


def yagmur_inis_hesapla(
    girdi: YagmurInisGirdi
) -> YagmurInisSonucu:
    """Yağmur iniş boruları hesabı kısayolu."""
    return SihhiMotoru().yagmur_inis_hesapla(girdi)


def yagmur_hasadi_hesapla(girdi: YagmurHasatGirdi) -> YagmurHasatSonucu:
    """Yağmur suyu hasadı hesabı kısayolu."""
    return SihhiMotoru().yagmur_hasadi_hesapla(girdi)


def hidrofor_hesapla(girdi: HidroforGirdi) -> HidroforSonucu:
    """Hidrofor (kullanma suyu) hesabı kısayolu."""
    return SihhiMotoru().hidrofor_hesapla(girdi)


def pis_su_hesapla(girdi: PisSuGirdi) -> PisSuSonucu:
    """Pis su tesisatı hesabı kısayolu."""
    return SihhiMotoru().pis_su_hesapla(girdi)


def su_deposu_hesapla(girdi: SuDeposuGirdi) -> SuDeposuSonucu:
    """Su deposu hacim ve boyutlandırma hesabı kısayolu."""
    return SihhiMotoru().su_deposu_hesapla(girdi)