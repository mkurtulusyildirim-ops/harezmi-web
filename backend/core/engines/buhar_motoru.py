# core/engines/buhar_motoru.py
"""
Buhar sistemleri hesap motoru.

5 alt-modül için saf hesap metotları:
  1) kazan_hesapla    — kapasite, verim, blöf, emisyon, yıllık maliyet
  2) boru_capi_hesapla — Reynolds, sürtünme, fitting, kondenstop
  3) yalitim_hesapla  — iterasyonlu yalıtım kalınlığı (TS EN ISO 12241)
  4) ekipman_hesapla  — LMTD, TEMA kirlilik, yüzey alanı
  5) kondens_hesapla  — tank hacmi, flaş buhar, NPSH kavitasyon

Bu motor UI'yi BİLMEZ. Sadece model alır, sonuç döner.

Standartlar:
  * EN 12953 / TS 2026 (buhar kazanı)
  * ASME B31.1 (boru çapı)
  * TS EN ISO 12241 / TS 825 (yalıtım)
  * TEMA Standards (eşanjör)
  * IAPWS-IF97 benzeri doyma/yaklaşık formüller
"""

from __future__ import annotations
import math
import logging
from typing import List

from core.models.buhar import (
    BuharKazanGirdi, BuharKazanSonucu,
    BuharBoruGirdi, BuharBoruSonucu,
    BuharYalitimGirdi, BuharYalitimSonucu,
    BuharEkipmanGirdi, BuharEkipmanSonucu,
    BuharKondensGirdi, BuharKondensSonucu,
)
from data.references import buhar_katalog as kat

logger = logging.getLogger(__name__)


class BuharMotoru:
    """
    Buhar sistemleri hesap motoru.

    Kullanım:
        motor = BuharMotoru()
        sonuc = motor.kazan_hesapla(girdi)
    """

    # =================================================================
    #  1) BUHAR KAZANI
    # =================================================================
    def kazan_hesapla(self, girdi: BuharKazanGirdi) -> BuharKazanSonucu:
        """Buhar kazanı kapasite, verim, emisyon hesabı (EN 12953)."""
        s = BuharKazanSonucu()

        # --- 1. Buhar entalpisi (yaklaşık IAPWS) ---
        T_buhar = girdi.buhar_sicaklik_c
        P_buhar = girdi.buhar_basinc_bar
        h_buhar = 2501.0 + 1.84 * T_buhar + 0.002 * (T_buhar ** 1.8)
        if P_buhar > 1.0:
            h_buhar += 12.0 * math.log(P_buhar)
        s.buhar_entalpi_kj_kg = h_buhar

        # --- 2. Besleme suyu entalpisi ---
        h_su = kat.SU_CP * girdi.besleme_su_sicaklik_c
        s.besleme_entalpi_kj_kg = h_su

        # --- 3. Doyma sıcaklığı (yaklaşık) ---
        if P_buhar > 1.0:
            f = kat.DOYMA_SICAKLIK_FORMUL
            T_doyma = (f["sabit"]
                       + f["katsayi_1"] * P_buhar
                       + f["katsayi_2"] * (P_buhar ** 2)
                       + f["katsayi_3"] * (P_buhar ** 3))
        else:
            T_doyma = 100.0 + 10.0 * math.sqrt(max(0.1, P_buhar))
        s.doyma_sicaklik_c = T_doyma

        # --- 4. Faydalı ısı gücü (kW) ---
        m_buhar_kg_s = girdi.buhar_debisi_kg_h / 3600.0
        Q_faydali = m_buhar_kg_s * (h_buhar - h_su)
        s.faydali_guc_kw = Q_faydali

        # --- 5. Blöf kaybı ---
        h_blof_su = kat.SU_CP * T_doyma
        m_blof_kg_s = (girdi.buhar_debisi_kg_h * girdi.blof_yuzde / 100.0) / 3600.0
        Q_blof = m_blof_kg_s * (h_blof_su - h_su)
        s.blof_kaybi_kw = Q_blof

        # --- 6. Brülör girdi gücü ---
        verim = girdi.verim_yuzde / 100.0
        if verim <= 0:
            s.uyarilar.append("Verim sıfır veya negatif! Hesap yapılamadı.")
            return s
        Q_girdi = (Q_faydali + Q_blof) / verim
        s.brulor_girdi_kw = Q_girdi

        # --- 7. Yakıt debisi ---
        yakit_veri = kat.YAKITLAR.get(girdi.yakit_tipi, {})
        Hu = yakit_veri.get("alt_isil", 34500)
        m_yakit = (Q_girdi * 3600.0) / Hu if Hu > 0 else 0.0
        s.yakit_debisi = m_yakit
        s.yakit_birimi = yakit_veri.get("birim", "")
        s.yakit_alt_isil = Hu

        # --- 8. Isı transfer yüzey alanı ---
        A_yuzey = Q_faydali / kat.KAZAN_REFERANS_YUZEY_YUKU if Q_faydali > 0 else 0.0
        s.yuzey_alani_m2 = A_yuzey
        s.yuzey_yuku_kw_m2 = Q_faydali / A_yuzey if A_yuzey > 0 else 0.0

        # --- 9. Baca kaybı ---
        s.baca_kaybi_kw = Q_girdi * (1.0 - verim)

        # --- 10. CO2 emisyonu ---
        co2_katsayi = yakit_veri.get("emisyon_co2", 2.0)
        s.co2_kg_h = m_yakit * co2_katsayi

        # --- 11. Yıllık çalışma ---
        yillik_saat = girdi.calisma_saati * girdi.calisma_gunu
        s.yillik_calisma_saat = yillik_saat
        s.yillik_yakit = m_yakit * yillik_saat
        fiyat = kat.YAKIT_FIYAT_TAHMINI.get(girdi.yakit_tipi, 1.0)
        s.yillik_maliyet_tl = s.yillik_yakit * fiyat

        # --- 12. Emniyetli kapasite ---
        emniyet = girdi.emniyet_yuzde / 100.0
        s.emniyetli_guc_kw = Q_faydali * (1.0 + emniyet)
        s.emniyetli_buhar_kg_h = girdi.buhar_debisi_kg_h * (1.0 + emniyet)

        # --- 13. Değerlendirme ---
        s.verim_yuzde = girdi.verim_yuzde
        s.verim_uygun = girdi.verim_yuzde >= kat.KAZAN_VERIM_LIMIT_YUZDE
        s.yuzey_yuku_uygun = s.yuzey_yuku_kw_m2 <= kat.KAZAN_YUZEY_YUKU_LIMIT

        if not s.verim_uygun:
            s.uyarilar.append(
                f"Verim %{girdi.verim_yuzde:.1f} < %{kat.KAZAN_VERIM_LIMIT_YUZDE:.1f} "
                f"(EN 12953). Verim iyileştirilmeli."
            )
        if not s.yuzey_yuku_uygun:
            s.uyarilar.append(
                f"Isıl yüzey yükü {s.yuzey_yuku_kw_m2:.1f} kW/m² > "
                f"{kat.KAZAN_YUZEY_YUKU_LIMIT:.0f} kW/m². Yüzey alanı artırılmalı."
            )
        if s.baca_kaybi_kw > 50.0:
            s.uyarilar.append(
                f"Baca kaybı {s.baca_kaybi_kw:.1f} kW yüksek. "
                f"Ekonomizer entegrasyonu önerilir (EN 12953)."
            )
        if not (kat.BLOF_ORAN_MIN_YUZDE <= girdi.blof_yuzde <= kat.BLOF_ORAN_MAX_YUZDE):
            s.uyarilar.append(
                f"Blöf oranı %{girdi.blof_yuzde:.1f} EN 12953 aralığı dışında "
                f"(%{kat.BLOF_ORAN_MIN_YUZDE:.0f}-%{kat.BLOF_ORAN_MAX_YUZDE:.0f})."
            )

        # --- 14. Rapor metni ---
        s.rapor_metni = self._kazan_rapor(girdi, s)
        return s

    # =================================================================
    #  2) BORU ÇAPI
    # =================================================================
    def boru_capi_hesapla(self, girdi: BuharBoruGirdi) -> BuharBoruSonucu:
        """Buhar hattı boru çapı, sürtünme, fitting, kondenstop hesabı (ASME B31.1)."""
        s = BuharBoruSonucu()

        # --- 1. Özgül hacim ---
        v_buhar = self._ozgul_hacim(girdi.buhar_turu, girdi.buhar_basinc_bar)
        s.ozgul_hacim_m3_kg = v_buhar

        # --- 2. Hacimsel debi ---
        Q_m3_h = girdi.buhar_debisi_kg_h * v_buhar
        Q_m3_s = Q_m3_h / 3600.0
        s.hacimsel_debi_m3_h = Q_m3_h

        # --- 3. Gerekli çap (süreklilik) ---
        if girdi.max_akis_hizi_ms <= 0:
            s.uyarilar.append("Maksimum akış hızı sıfır! Hesap yapılamadı.")
            return s
        A_req = Q_m3_s / girdi.max_akis_hizi_ms
        D_hesap_m = math.sqrt(4.0 * A_req / math.pi)
        D_hesap_mm = D_hesap_m * 1000.0
        s.hesaplanan_cap_mm = D_hesap_mm

        # --- 4. Uygun DN seç ---
        secilen_dn = "DN300"
        secilen_ic = kat.DN_LISTESI["DN300"]
        for dn, ic in kat.DN_LISTESI.items():
            if ic >= D_hesap_mm:
                secilen_dn = dn
                secilen_ic = ic
                break
        s.secilen_dn = secilen_dn
        s.secilen_ic_cap_mm = secilen_ic

        # --- 5. Gerçek hız ---
        D_m = secilen_ic / 1000.0
        A_gercek = math.pi * (D_m ** 2) / 4.0
        v_gercek = Q_m3_s / A_gercek if A_gercek > 0 else 0.0
        s.gercek_hiz_ms = v_gercek

        # --- 6. Reynolds ---
        rho = 1.0 / v_buhar if v_buhar > 0 else 0.0
        mu = 1.5e-5   # yaklaşık buhar viskozitesi (Pa.s)
        Re = (rho * v_gercek * D_m) / mu if (D_m > 0 and mu > 0) else 0.0
        s.reynolds = Re

        # --- 7. Sürtünme faktörü (Colebrook yaklaşımı) ---
        eps_mm = kat.BORU_MALZEMELERI.get(girdi.boru_malzemesi, 0.045)
        eps = eps_mm / 1000.0
        if Re < 2300:
            f = 64.0 / Re if Re > 0 else 0.0
        else:
            try:
                f = (-1.8 * math.log10(
                    ((eps / D_m) / 3.7) ** 1.11 + 6.9 / Re
                )) ** -2 if D_m > 0 else 0.0
            except (ValueError, ZeroDivisionError):
                f = 0.02
        s.surtunme_faktoru = f

        # --- 8. Fittings eşdeğer uzunluk ---
        L_ek = 0.0
        for f_item in girdi.fittings:
            tip = f_item.get("tip", "")
            adet = int(f_item.get("adet", 1))
            dn_item = f_item.get("dn", girdi.boru_malzemesi)
            esdeger = kat.FITTINGS_ESDEGER.get(tip, 0.5)
            ic_item = kat.DN_LISTESI.get(dn_item, secilen_ic)
            L_ek += esdeger * (ic_item / 1000.0) * adet
        s.fittings_esdeger_m = L_ek
        s.toplam_esdeger_m = girdi.boru_uzunlugu_m + L_ek
        s.boru_uzunlugu_m = girdi.boru_uzunlugu_m

        # --- 9. Sürtünme kaybı (Darcy-Weisbach) ---
        if D_m > 0:
            dP_surtunme = f * (s.toplam_esdeger_m / D_m) * (rho * v_gercek ** 2 / 2.0)
        else:
            dP_surtunme = 0.0
        s.surtunme_kaybi_pa = dP_surtunme
        s.basinc_kaybi_bar = dP_surtunme / 100000.0
        emniyet = girdi.emniyet_yuzde / 100.0
        s.emniyetli_kayip_bar = s.basinc_kaybi_bar * (1.0 + emniyet)

        # --- 10. Yoğuşma ve kondenstop ---
        q_kayip_W_m = 30.0
        Q_kayip_W = q_kayip_W_m * girdi.boru_uzunlugu_m
        h_fg = kat.BUHAR_GIZLI_ISI_VARSAYILAN
        s.yogusma_kg_h = (Q_kayip_W / 1000.0) / h_fg * 3600.0

        ks_veri = kat.KONDENSTOP_TIPLERI.get(girdi.kondenstop_tipi, {})
        ks_min = ks_veri.get("min", 0)
        ks_max = ks_veri.get("max", 10000)
        s.kondenstop_uygun = ks_min <= s.yogusma_kg_h <= ks_max

        # --- 11. Hız kontrolü ---
        s.hiz_uygun = v_gercek <= girdi.max_akis_hizi_ms

        # --- 12. Aday DN tablosu (karşılaştırma) ---
        dn_keys = list(kat.DN_LISTESI.keys())
        sec_idx = dn_keys.index(secilen_dn) if secilen_dn in dn_keys else 2
        start_idx = max(0, sec_idx - 1)
        end_idx = min(len(dn_keys) - 1, sec_idx + 2)
        aday_dns = dn_keys[start_idx:end_idx + 1]

        s.aday_dn_tablosu = []
        for dn_adi in aday_dns:
            ic_item = kat.DN_LISTESI[dn_adi]
            d_item = ic_item / 1000.0
            a_item = math.pi * (d_item ** 2) / 4.0
            v_item = Q_m3_s / a_item if a_item > 0 else 0.0
            re_item = (rho * v_item * d_item) / mu if (d_item > 0 and mu > 0) else 0.0
            if re_item > 2300 and d_item > 0:
                try:
                    f_item = (-1.8 * math.log10(
                        ((eps / d_item) / 3.7) ** 1.11 + 6.9 / re_item
                    )) ** -2
                except (ValueError, ZeroDivisionError):
                    f_item = 0.02
            elif re_item > 0:
                f_item = 64.0 / re_item
            else:
                f_item = 0.02
            dp_item = (f_item * (s.toplam_esdeger_m / d_item) *
                       (rho * v_item ** 2 / 2.0)) if d_item > 0 else 0.0
            dp_item_bar = (dp_item / 100000.0) * (1.0 + emniyet)

            s.aday_dn_tablosu.append({
                "dn": dn_adi,
                "ic_cap_mm": ic_item,
                "hiz_ms": v_item,
                "basinc_kaybi_bar": dp_item_bar,
                "uygun": v_item <= girdi.max_akis_hizi_ms,
                "secilen": dn_adi == secilen_dn,
            })

        # --- 13. Uyarılar ---
        if not s.hiz_uygun:
            s.uyarilar.append(
                f"Akış hızı {v_gercek:.2f} m/s > {girdi.max_akis_hizi_ms:.1f} m/s "
                f"(ASME B31.1). Daha büyük DN seçilmeli."
            )
        if not s.kondenstop_uygun:
            s.uyarilar.append(
                f"Kondenstop '{girdi.kondenstop_tipi}' yoğuşma {s.yogusma_kg_h:.1f} kg/h "
                f"için uygun aralıkta değil ({ks_min}-{ks_max} kg/h)."
            )

        # --- 14. Rapor ---
        s.rapor_metni = self._boru_rapor(girdi, s)
        return s

    # =================================================================
    #  3) YALITIM
    # =================================================================
    def yalitim_hesapla(self, girdi: BuharYalitimGirdi) -> BuharYalitimSonucu:
        """Yalıtım kalınlığı iterasyonu (TS EN ISO 12241)."""
        s = BuharYalitimSonucu()

        D_dis_mm = kat.DN_DIS_CAP.get(girdi.boru_dn, 60.3)
        D_dis = D_dis_mm / 1000.0
        r_dis = D_dis / 2.0
        s.boru_dis_cap_mm = D_dis_mm

        T_buhar = girdi.buhar_sicaklik_c
        T_ortam = girdi.ortam_sicaklik_c

        if T_buhar <= T_ortam:
            s.uyarilar.append(
                f"Buhar sıcaklığı ({T_buhar}°C) ortam sıcaklığından ({T_ortam}°C) "
                f"düşük/eşit! Hesap yapılamadı."
            )
            return s

        lamda_giris = girdi.lambda_w_mk
        eps = kat.YALITIM_YAYMA_KATSAYISI
        sigma = kat.STEFAN_BOLTZMANN

        # --- İterasyon: gerekli kalınlık ---
        t_mm = 10.0
        t_step = 2.0
        max_iter = 500
        iter_cnt = 0
        t_son = 200.0

        if girdi.hedef_tipi == "Yüzey Sıcaklığı":
            T_hedef = girdi.hedef_deger
            while iter_cnt < max_iter:
                r_yal = r_dis + t_mm / 1000.0
                T_ort_yal = (T_buhar + T_hedef) / 2.0
                lamda = lamda_giris * (1.0 + 0.0002 * (T_ort_yal - 100.0))
                if lamda < 0.001:
                    lamda = lamda_giris

                h_c = (1.32 * ((abs(T_hedef - T_ortam) / (2 * r_yal)) ** 0.25)
                       if abs(T_hedef - T_ortam) > 0 else 1.0)
                h_r = (eps * sigma *
                       (((T_hedef + 273.15) ** 4 - (T_ortam + 273.15) ** 4) /
                        (T_hedef - T_ortam))
                       if abs(T_hedef - T_ortam) > 0 else 4.0)
                h_dis = h_c + h_r

                R_yal = math.log(r_yal / r_dis) / (2 * math.pi * lamda)
                R_dis = 1.0 / (h_dis * 2 * math.pi * r_yal)
                Q_m = (T_buhar - T_ortam) / (R_yal + R_dis)
                T_dis_hesap = T_ortam + Q_m / (h_dis * 2 * math.pi * r_yal)

                if T_dis_hesap <= T_hedef:
                    t_son = t_mm
                    break
                t_mm += t_step
                iter_cnt += 1
            else:
                t_son = t_mm
        else:
            Q_hedef = girdi.hedef_deger
            while iter_cnt < max_iter:
                r_yal = r_dis + t_mm / 1000.0
                T_ort_yal = T_buhar - 20.0
                lamda = lamda_giris * (1.0 + 0.0002 * (T_ort_yal - 100.0))
                T_dis_tah = T_ortam + 20.0
                h_c = (1.32 * ((abs(T_dis_tah - T_ortam) / (2 * r_yal)) ** 0.25)
                       if abs(T_dis_tah - T_ortam) > 0 else 1.0)
                h_r = (eps * sigma *
                       (((T_dis_tah + 273.15) ** 4 - (T_ortam + 273.15) ** 4) /
                        (T_dis_tah - T_ortam))
                       if abs(T_dis_tah - T_ortam) > 0 else 4.0)
                h_dis = h_c + h_r
                R_yal = math.log(r_yal / r_dis) / (2 * math.pi * lamda)
                R_dis = 1.0 / (h_dis * 2 * math.pi * r_yal)
                Q_m = (T_buhar - T_ortam) / (R_yal + R_dis)
                if Q_m <= Q_hedef:
                    t_son = t_mm
                    break
                t_mm += t_step
                iter_cnt += 1
            else:
                t_son = t_mm

        s.hesaplanan_kalinlik_mm = t_son

        # --- Emniyet faktörü ---
        emniyet = girdi.emniyet_yuzde / 100.0
        t_em = t_son * (1.0 + emniyet)
        s.emniyetli_kalinlik_mm = t_em

        # --- Standart kalınlık seç ---
        secilen = kat.STANDART_KALINLIKLAR[-1]
        for k in kat.STANDART_KALINLIKLAR:
            if k >= t_em:
                secilen = k
                break
        s.secilen_kalinlik_mm = secilen

        # --- Seçilen kalınlıkla son durum ---
        r_yal_sec = r_dis + secilen / 1000.0
        T_ort_sec = (T_buhar + T_ortam) / 2.0
        lamda_sec = lamda_giris * (1.0 + 0.0002 * (T_ort_sec - 100.0))
        s.lambda_ortalama = lamda_sec

        # T_dis iterasyonu (doğal taşınım + radyasyon dengesi)
        T_dis_sec = T_ortam + 25.0
        Q_sec = 0.0
        h_dis_sec = 10.0
        for _ in range(50):
            h_c = (1.32 * ((abs(T_dis_sec - T_ortam) / (2 * r_yal_sec)) ** 0.25)
                   if abs(T_dis_sec - T_ortam) > 0 else 1.0)
            h_r = (eps * sigma *
                   (((T_dis_sec + 273.15) ** 4 - (T_ortam + 273.15) ** 4) /
                    (T_dis_sec - T_ortam))
                   if abs(T_dis_sec - T_ortam) > 0 else 4.0)
            h_dis_sec = h_c + h_r
            R_yal_sec = math.log(r_yal_sec / r_dis) / (2 * math.pi * lamda_sec)
            R_dis_sec = 1.0 / (h_dis_sec * 2 * math.pi * r_yal_sec)
            Q_sec = (T_buhar - T_ortam) / (R_yal_sec + R_dis_sec)
            T_dis_yeni = T_ortam + Q_sec / (h_dis_sec * 2 * math.pi * r_yal_sec)
            if abs(T_dis_yeni - T_dis_sec) < 0.001:
                T_dis_sec = T_dis_yeni
                break
            T_dis_sec = T_dis_yeni

        s.isi_kaybi_w_m = Q_sec
        s.yuzey_sicaklik_c = T_dis_sec
        s.h_dis_w_m2k = h_dis_sec
        s.yalitim_dis_cap_mm = 2.0 * r_yal_sec * 1000.0

        # --- Değerlendirme ---
        s.yuzey_sicaklik_uygun = T_dis_sec <= kat.YALITIM_YUZEY_SICAKLIK_LIMIT
        if not s.yuzey_sicaklik_uygun:
            s.uyarilar.append(
                f"Yüzey sıcaklığı {T_dis_sec:.1f}°C > "
                f"{kat.YALITIM_YUZEY_SICAKLIK_LIMIT:.0f}°C (iş güvenliği)."
            )
        if secilen == kat.STANDART_KALINLIKLAR[-1] and t_em > kat.STANDART_KALINLIKLAR[-1]:
            s.uyarilar.append(
                f"Gerekli kalınlık {t_em:.0f}mm standart üstü. "
                f"Özel çözüm gerekli."
            )

        s.rapor_metni = self._yalitim_rapor(girdi, s)
        return s

    # =================================================================
    #  4) EKİPMAN
    # =================================================================
    def ekipman_hesapla(self, girdi: BuharEkipmanGirdi) -> BuharEkipmanSonucu:
        """Buhar kullanım ekipmanı hesabı (TEMA)."""
        s = BuharEkipmanSonucu()

        if girdi.isi_yuku_kw <= 0:
            s.uyarilar.append("Isı yükü sıfır veya negatif! Hesap yapılamadı.")
            return s

        # --- 1. Buhar doyma sıcaklığı ---
        P_buhar = girdi.buhar_basinc_bar
        if P_buhar > 1.0:
            f = kat.DOYMA_SICAKLIK_FORMUL
            T_buhar = (f["sabit"]
                       + f["katsayi_1"] * P_buhar
                       + f["katsayi_2"] * (P_buhar ** 2)
                       + f["katsayi_3"] * (P_buhar ** 3))
        else:
            T_buhar = 100.0 + 10.0 * math.sqrt(max(0.1, P_buhar))
        s.buhar_doyma_sicaklik_c = T_buhar

        # --- 2. Buhar entalpisi ve gizli ısı ---
        h_g = 2501.0 + 1.84 * T_buhar + 0.002 * (T_buhar ** 1.8)
        if P_buhar > 1.0:
            h_g += 10.0 * math.log(P_buhar)
        h_f = kat.SU_CP * T_buhar * 0.95
        h_fg = max(100.0, h_g - h_f)
        s.buhar_entalpi_kj_kg = h_g
        s.buharlasma_gizli_isi_kj_kg = h_fg

        # --- 3. Buhar debisi ---
        m_dot_buhar_kg_s = girdi.isi_yuku_kw / h_fg
        s.buhar_debisi_kg_h = m_dot_buhar_kg_s * 3600.0
        s.kondens_debisi_kg_h = s.buhar_debisi_kg_h

        # --- 4. Akışkan ısı yükü ---
        akiskan = girdi.akiskan_tipi
        if akiskan == "Su":
            cp = kat.SU_CP
            rho_ak = 1000.0
            m_dot_ak = girdi.akiskan_debi * rho_ak / 3600.0
        elif akiskan == "Hava":
            cp = 1.006
            m_dot_ak = girdi.akiskan_debi
        elif akiskan == "Yağ":
            cp = 2.0
            rho_ak = 900.0
            m_dot_ak = girdi.akiskan_debi * rho_ak / 3600.0
        else:
            cp = 2.5
            m_dot_ak = girdi.akiskan_debi

        Q_akiskan = m_dot_ak * cp * (girdi.akiskan_cikis_c - girdi.akiskan_giris_c)
        s.akiskan_isi_yuku_kw = Q_akiskan
        s.isil_denge_fark_yuzde = ((Q_akiskan - girdi.isi_yuku_kw) /
                                    girdi.isi_yuku_kw * 100.0)

        # --- 5. LMTD ---
        dT1 = T_buhar - girdi.akiskan_giris_c
        dT2 = T_buhar - girdi.akiskan_cikis_c
        if dT1 <= 0 or dT2 <= 0:
            s.uyarilar.append(
                "Buhar sıcaklığı akışkan sıcaklıklarından yüksek olmalı!"
            )
            s.lmtd_uygun = False
            return s

        if abs(dT1 - dT2) < 1e-3:
            LMTD = dT1
        else:
            LMTD = (dT1 - dT2) / math.log(dT1 / dT2)
        s.lmtd_c = LMTD
        s.lmtd_uygun = LMTD > 0

        # --- 6. U işletme (kirlilik dahil) ---
        U_temiz = max(1.0, girdi.u_temiz_w_m2k)
        U_isletme = 1.0 / ((1.0 / U_temiz) + girdi.tema_kirlilik_direnci)
        s.u_isletme_w_m2k = U_isletme

        # --- 7. Etkin sıcaklık farkı ---
        F_t = max(0.5, girdi.lmtd_duzeltme_ft)
        effective_dT = LMTD * F_t

        # --- 8. Yüzey alanı ---
        if U_isletme > 0 and effective_dT > 0:
            A = (girdi.isi_yuku_kw * 1000.0) / (U_isletme * effective_dT)
        else:
            A = 0.0
        s.gerekli_yuzey_m2 = A
        s.emniyetli_yuzey_m2 = A * (1.0 + girdi.emniyet_yuzde / 100.0)

        # --- 9. Değerlendirme ---
        s.guc_denge_uygun = abs(s.isil_denge_fark_yuzde) <= kat.EKIPMAN_ISIL_DENGE_TOLERANS_YUZDE
        if not s.guc_denge_uygun:
            s.uyarilar.append(
                f"Akışkan ısıl dengesi %{s.isil_denge_fark_yuzde:+.1f} sapma. "
                f"Debi veya sıcaklık değerleri kontrol edilmeli."
            )

        s.rapor_metni = self._ekipman_rapor(girdi, s)
        return s

    # =================================================================
    #  5) KONDENS
    # =================================================================
    def kondens_hesapla(self, girdi: BuharKondensGirdi) -> BuharKondensSonucu:
        """Kondens tankı hacmi + pompa NPSH kavitasyon analizi."""
        s = BuharKondensSonucu()

        # --- 1. Kondens yoğunluğu (sıcaklığa göre) ---
        if girdi.kondens_sicaklik_c >= 90:
            rho = kat.KONDENS_YOGUNLUK["sicak_90"]
        elif girdi.kondens_sicaklik_c >= 80:
            rho = kat.KONDENS_YOGUNLUK["sicak_80"]
        else:
            rho = kat.KONDENS_YOGUNLUK["soguk"]
        s.kondens_yogunluk_kg_m3 = rho

        # --- 2. Kondens hacimsel debisi ---
        V_m3_h = girdi.kondens_debisi_kg_h / rho if rho > 0 else 0.0
        s.kondens_hacim_m3_h = V_m3_h

        # --- 3. Teorik tank hacmi (depolama + emniyet) ---
        V_depolama = (V_m3_h / 60.0) * girdi.depolama_dakika
        emniyet_h = girdi.emniyet_hacim_yuzde / 100.0
        V_tank_teorik = V_depolama * (1.0 + emniyet_h)

        # --- 4. Flaş buhar ---
        if girdi.flash_hesapla:
            h_f1 = kat.SU_CP * girdi.kondens_sicaklik_c + 10.0 * max(0.0, girdi.sistem_basinc_bar - 1.0)
            h_f2 = kat.BESLEME_SUYU_REF_ENTALPI
            h_fg2 = kat.FLAS_BUHA_GIZLI_ISI
            flash_oran = max(0.0, (h_f1 - h_f2) / h_fg2)
            s.flash_oran_yuzde = flash_oran * 100.0
            s.flash_miktar_kg_h = girdi.kondens_debisi_kg_h * flash_oran
            s.flash_hacim_m3_h = s.flash_miktar_kg_h * 1.67  # buhar özgül hacmi ~1.67 m³/kg
            V_tank_teorik += (s.flash_hacim_m3_h / 60.0) * girdi.depolama_dakika

        s.tank_teorik_hacim_m3 = V_tank_teorik
        tank_litre = V_tank_teorik * 1000.0
        s.tank_litre = tank_litre

        # --- 5. Standart tank seç ---
        secilen_tank = kat.TANK_STANDART_LITRE[-1]
        for t in kat.TANK_STANDART_LITRE:
            if t >= tank_litre:
                secilen_tank = t
                break
        s.secilen_tank_litre = secilen_tank

        # --- 6. NPSH analizi ---
        P_atm_mss = kat.ATMOSFER_BASINC_MSS
        s.p_atmosfer_mss = P_atm_mss

        if girdi.kondens_sicaklik_c > 50:
            try:
                P_v_bar = 0.01 * math.exp(20.38 - 5132.0 / (girdi.kondens_sicaklik_c + 273.15))
            except (ValueError, OverflowError):
                P_v_bar = 0.2
        else:
            P_v_bar = 0.2
        P_v_mss = P_v_bar * 10.2
        s.p_buharlasma_mss = P_v_mss

        NPSH_av = (P_atm_mss
                   + girdi.statik_kot_m
                   - P_v_mss
                   - girdi.emis_surtunme_mss)
        s.npsh_av_mss = NPSH_av
        s.npsh_req_mss = girdi.npsh_req_mss
        s.npsh_uygun = NPSH_av >= girdi.npsh_req_mss

        # --- 7. Pompa debisi ve gücü ---
        Q_pompa_m3_h = V_m3_h + (s.flash_hacim_m3_h if girdi.flash_hesapla else 0.0)
        emniyet_p = girdi.emniyet_yuzde / 100.0
        Q_pompa_em = Q_pompa_m3_h * (1.0 + emniyet_p)
        s.pompa_debi_m3_h = Q_pompa_m3_h
        s.pompa_debi_emniyetli_m3_h = Q_pompa_em

        H_m = girdi.pompa_basinc_bar * 10.2
        s.pompa_basinc_bar = girdi.pompa_basinc_bar
        pompa_verim = max(0.1, girdi.pompa_verim_yuzde / 100.0)
        P_kw = (Q_pompa_em * H_m * rho * 9.81) / (3600.0 * 1000.0 * pompa_verim)
        s.pompa_guc_kw = P_kw

        # --- 8. Pompa basınç uygunluğu ---
        pompa_veri = kat.POMPA_TIPLERI.get(girdi.pompa_tipi, {})
        p_aralik = pompa_veri.get("basinc_aralik", (2, 8))
        s.pompa_basinc_uygun = p_aralik[0] <= girdi.pompa_basinc_bar <= p_aralik[1]

        # --- 9. Değerlendirme ---
        s.tank_uygun = secilen_tank >= tank_litre

        if not s.npsh_uygun:
            s.uyarilar.append(
                f"NPSH_av ({NPSH_av:.2f} mSS) < NPSH_req ({girdi.npsh_req_mss:.2f} mSS). "
                f"Kavitasyon riski! Statik kot veya emiş hattı iyileştirilmeli."
            )
        if s.flash_oran_yuzde > 5.0:
            s.uyarilar.append(
                f"Flaş buhar oranı %{s.flash_oran_yuzde:.2f} yüksek. "
                f"Atmosferik tank blöf/separatör hattı incelenmeli."
            )
        if not s.pompa_basinc_uygun:
            s.uyarilar.append(
                f"Pompa tipi '{girdi.pompa_tipi}' için {girdi.pompa_basinc_bar:.1f} bar "
                f"aralık dışında ({p_aralik[0]}-{p_aralik[1]} bar)."
            )

        s.rapor_metni = self._kondens_rapor(girdi, s)
        return s

    # =================================================================
    #  YARDIMCI FONKSİYONLAR
    # =================================================================
    def _ozgul_hacim(self, buhar_turu: str, basinc_bar: float) -> float:
        """Buhar özgül hacmi (m³/kg) — yaklaşık tablo."""
        if buhar_turu == "Doymuş":
            for p, v in sorted(kat.BUHAR_OZGUL_HACIM_DOYMUS.items()):
                if basinc_bar <= p:
                    return v
            return list(kat.BUHAR_OZGUL_HACIM_DOYMUS.values())[-1]
        else:  # Kızgın
            for p, v in sorted(kat.BUHAR_OZGUL_HACIM_KIZGIN.items()):
                if basinc_bar <= p:
                    return v
            return list(kat.BUHAR_OZGUL_HACIM_KIZGIN.values())[-1]

    # =================================================================
    #  RAPOR ÜRETİCİLERİ
    # =================================================================
    def _kazan_rapor(self, g: BuharKazanGirdi, s: BuharKazanSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'BUHAR KAZANI KAPASİTE VE EMİSYON DOĞRULAMA RAPORU (EN 12953)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Kazan: {g.kazan_tipi}  |  Yakıt: {g.yakit_tipi}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Buhar Debisi",              f"{g.buhar_debisi_kg_h:.0f}", "kg/h", f"Emniyetli: {s.emniyetli_buhar_kg_h:.0f}"),
            ("Buhar Basıncı",             f"{g.buhar_basinc_bar:.1f}", "bar", ""),
            ("Buhar Sıcaklığı",           f"{g.buhar_sicaklik_c:.1f}", "°C", ""),
            ("Doyma Sıcaklığı",           f"{s.doyma_sicaklik_c:.1f}", "°C", "IAPWS yaklaşık"),
            ("Besleme Suyu Sıcaklığı",    f"{g.besleme_su_sicaklik_c:.1f}", "°C", ""),
            ("Buhar Entalpisi",           f"{s.buhar_entalpi_kj_kg:.1f}", "kJ/kg", ""),
            ("Besleme Entalpisi",         f"{s.besleme_entalpi_kj_kg:.1f}", "kJ/kg", ""),
            ("Faydalı Isı Gücü",          f"{s.faydali_guc_kw:.2f}", "kW", ""),
            ("Blöf Oranı",                f"%{g.blof_yuzde:.1f}", "%", f"Kayıp: {s.blof_kaybi_kw:.2f} kW"),
            ("Kazan Verimi",              f"%{s.verim_yuzde:.1f}", "%", f"Limit ≥ %{kat.KAZAN_VERIM_LIMIT_YUZDE:.0f}"),
            ("Brülör Girdi Gücü",         f"{s.brulor_girdi_kw:.2f}", "kW", ""),
            ("Yakıt Alt Isıl Değeri",     f"{s.yakit_alt_isil:.0f}", "kJ/birim", ""),
            ("Yakıt Debisi",              f"{s.yakit_debisi:.2f}", f"{s.yakit_birimi}/h", ""),
            ("Isı Transfer Yüzeyi",       f"{s.yuzey_alani_m2:.2f}", "m²", f"Yük: {s.yuzey_yuku_kw_m2:.1f} kW/m²"),
            ("Baca Isı Kaybı",            f"{s.baca_kaybi_kw:.2f}", "kW", f"%{(1-s.verim_yuzde/100)*100:.1f}"),
            ("CO2 Emisyonu",              f"{s.co2_kg_h:.1f}", "kg CO2/h", ""),
            ("", "", "", ""),
            ("YILLIK", "", "", ""),
            ("Yıllık Çalışma",            f"{s.yillik_calisma_saat:.0f}", "saat/yıl", ""),
            ("Yıllık Yakıt Tüketimi",     f"{s.yillik_yakit:.0f}", f"{s.yakit_birimi}/yıl", ""),
            ("Yıllık Yakıt Maliyeti",     f"{s.yillik_maliyet_tl:,.0f}", "TL", ""),
            ("", "", "", ""),
            ("EMNİYETLİ KAPASİTE", "", "", ""),
            ("Emniyetli Kazan Gücü",      f"{s.emniyetli_guc_kw:.2f}", "kW", f"%{g.emniyet_yuzde:.0f} emniyet"),
            ("Emniyetli Buhar Debisi",    f"{s.emniyetli_buhar_kg_h:.0f}", "kg/h", ""),
        ]
        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<20} {row[2]:<15} {row[3]:<30}")

        L.append("-" * 100)
        L.append("DEĞERLENDİRME")
        L.append(f"  • Verim: {'✅ UYGUN' if s.verim_uygun else '❌ UYGUN DEĞİL'}")
        L.append(f"  • Yüzey Yükü: {'✅ UYGUN' if s.yuzey_yuku_uygun else '❌ UYGUN DEĞİL'}")
        if s.uyarilar:
            L.append("  • Uyarılar:")
            for u in s.uyarilar:
                L.append(f"      ⚠️  {u}")
        L.append(sep)
        return "\n".join(L)

    def _boru_rapor(self, g: BuharBoruGirdi, s: BuharBoruSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'BUHAR HATTI BORU ÇAPI RAPORU (ASME B31.1)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Tür: {g.buhar_turu}  |  Malzeme: {g.boru_malzemesi}")
        L.append(f"Basınç: {g.buhar_basinc_bar:.1f} bar  |  Debi: {g.buhar_debisi_kg_h:.0f} kg/h")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Özgül Hacim",             f"{s.ozgul_hacim_m3_kg:.3f}", "m³/kg", ""),
            ("Hacimsel Debi",           f"{s.hacimsel_debi_m3_h:.2f}", "m³/h", ""),
            ("Hesaplanan Çap",          f"{s.hesaplanan_cap_mm:.1f}", "mm", ""),
            ("Seçilen DN",              s.secilen_dn, "-", f"İç çap: {s.secilen_ic_cap_mm:.1f} mm"),
            ("Gerçek Hız",              f"{s.gercek_hiz_ms:.2f}", "m/s", f"Limit: {g.max_akis_hizi_ms:.1f}"),
            ("Reynolds",                f"{s.reynolds:.0f}", "-", "Laminer" if s.reynolds < 2300 else "Türbülanslı"),
            ("Sürtünme Faktörü",        f"{s.surtunme_faktoru:.4f}", "-", ""),
            ("Boru Uzunluğu",           f"{s.boru_uzunlugu_m:.1f}", "m", ""),
            ("Fittings Eşd. Uzunluk",   f"{s.fittings_esdeger_m:.2f}", "m", f"{len(g.fittings)} fittings"),
            ("Toplam Eşd. Uzunluk",     f"{s.toplam_esdeger_m:.2f}", "m", ""),
            ("Sürtünme Kaybı",          f"{s.surtunme_kaybi_pa:.0f}", "Pa", ""),
            ("Basınç Kaybı",            f"{s.basinc_kaybi_bar:.4f}", "bar", ""),
            ("Emniyetli Kayıp",         f"{s.emniyetli_kayip_bar:.4f}", "bar", ""),
            ("", "", "", ""),
            ("YOĞUŞMA VE KONDENSTOP", "", "", ""),
            ("Yoğuşma Miktarı",         f"{s.yogusma_kg_h:.2f}", "kg/h", ""),
            ("Kondenstop Tipi",         g.kondenstop_tipi, "-", "✅ Uygun" if s.kondenstop_uygun else "❌ Uygun değil"),
        ]
        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<20} {row[2]:<15} {row[3]:<30}")

        L.append("-" * 100)
        L.append("ADAY DN KARŞILAŞTIRMASI")
        L.append(f"{'DN':<8} {'İç Çap(mm)':<12} {'Hız(m/s)':<12} {'dP(bar)':<12} {'Durum':<15}")
        for aday in s.aday_dn_tablosu:
            durum = "✅ Uygun" if aday["uygun"] else "❌ Hız Aşıldı"
            if aday.get("secilen"):
                durum += " ← SEÇİLEN"
            L.append(f"{aday['dn']:<8} {aday['ic_cap_mm']:<12.1f} {aday['hiz_ms']:<12.2f} "
                     f"{aday['basinc_kaybi_bar']:<12.4f} {durum:<15}")

        L.append("-" * 100)
        if s.uyarilar:
            L.append("UYARILAR")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")
        L.append(sep)
        return "\n".join(L)

    def _yalitim_rapor(self, g: BuharYalitimGirdi, s: BuharYalitimSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'BUHAR BORU YALITIM RAPORU (TS EN ISO 12241)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  DN: {g.boru_dn}  |  Malzeme: {g.yalitim_malzemesi}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Buhar Sıcaklığı",          f"{g.buhar_sicaklik_c:.1f}", "°C", ""),
            ("Ortam Sıcaklığı",          f"{g.ortam_sicaklik_c:.1f}", "°C", ""),
            ("Boru Dış Çapı",            f"{s.boru_dis_cap_mm:.1f}", "mm", ""),
            ("λ (ortalama)",             f"{s.lambda_ortalama:.3f}", "W/mK", ""),
            ("Hesaplanan Kalınlık",      f"{s.hesaplanan_kalinlik_mm:.0f}", "mm", ""),
            ("Emniyetli Kalınlık",       f"{s.emniyetli_kalinlik_mm:.0f}", "mm", ""),
            ("Seçilen Kalınlık",         f"{s.secilen_kalinlik_mm}", "mm", "Standart"),
            ("Yalıtım Dış Çapı",         f"{s.yalitim_dis_cap_mm:.1f}", "mm", ""),
            ("", "", "", ""),
            ("ISI KAYBI", "", "", ""),
            ("Isı Kaybı (Q)",            f"{s.isi_kaybi_w_m:.1f}", "W/m", f"{s.isi_kaybi_w_m*100:.0f} W/100m"),
            ("Yüzey Sıcaklığı",          f"{s.yuzey_sicaklik_c:.1f}", "°C", f"h_dis = {s.h_dis_w_m2k:.2f} W/m²K"),
            ("", "", "", ""),
            ("DEĞERLENDİRME", "", "", ""),
            ("Yüzey Sıcaklığı Uygun",    "✅ EVET" if s.yuzey_sicaklik_uygun else "❌ HAYIR", "-",
             f"Limit ≤ {kat.YALITIM_YUZEY_SICAKLIK_LIMIT:.0f}°C"),
        ]
        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<20} {row[2]:<15} {row[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append("-" * 100)
        L.append("ÖNERİLER")
        L.append(f"  • Dış kaplama: Alüminyum levha (0.5-0.8 mm)")
        L.append(f"  • Buhar bariyeri: Yalıtım dış yüzeyinde buhar kesici tabaka")
        L.append(sep)
        return "\n".join(L)

    def _ekipman_rapor(self, g: BuharEkipmanGirdi, s: BuharEkipmanSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'BUHAR KULLANIM EKİPMANI RAPORU (TEMA)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Tip: {g.ekipman_tipi}  |  Akışkan: {g.akiskan_tipi}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Isı Yükü",                f"{g.isi_yuku_kw:.2f}", "kW", ""),
            ("Buhar Basıncı",           f"{g.buhar_basinc_bar:.1f}", "bar", ""),
            ("Doyma Sıcaklığı",         f"{s.buhar_doyma_sicaklik_c:.1f}", "°C", ""),
            ("Buhar Entalpisi",         f"{s.buhar_entalpi_kj_kg:.1f}", "kJ/kg", ""),
            ("Buharlaşma Gizli Isısı",  f"{s.buharlasma_gizli_isi_kj_kg:.1f}", "kJ/kg", ""),
            ("Buhar Debisi",            f"{s.buhar_debisi_kg_h:.1f}", "kg/h", ""),
            ("Kondens Debisi",          f"{s.kondens_debisi_kg_h:.1f}", "kg/h", ""),
            ("", "", "", ""),
            ("ISI TRANSFERİ", "", "", ""),
            ("Akışkan Giriş",           f"{g.akiskan_giris_c:.1f}", "°C", ""),
            ("Akışkan Çıkış",           f"{g.akiskan_cikis_c:.1f}", "°C", f"ΔT: {g.akiskan_cikis_c-g.akiskan_giris_c:.1f} K"),
            ("LMTD",                    f"{s.lmtd_c:.2f}", "°C", f"Ft: {g.lmtd_duzeltme_ft:.2f}"),
            ("U (temiz)",               f"{g.u_temiz_w_m2k:.0f}", "W/m²K", ""),
            ("U (işletme)",             f"{s.u_isletme_w_m2k:.1f}", "W/m²K", "TEMA kirlilik dahil"),
            ("Gerekli Yüzey",           f"{s.gerekli_yuzey_m2:.3f}", "m²", f"Emniyetli: {s.emniyetli_yuzey_m2:.3f} m²"),
            ("", "", "", ""),
            ("DEĞERLENDİRME", "", "", ""),
            ("Isıl Denge Sapması",      f"%{s.isil_denge_fark_yuzde:+.1f}", "%",
             "✅ Uygun" if s.guc_denge_uygun else "❌ Sapma > %10"),
            ("LMTD Uygun",              "✅ EVET" if s.lmtd_uygun else "❌ HAYIR", "-", ""),
        ]
        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<20} {row[2]:<15} {row[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")
        L.append(sep)
        return "\n".join(L)

    def _kondens_rapor(self, g: BuharKondensGirdi, s: BuharKondensSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'KONDENS TANKI VE POMPA RAPORU (TS EN 12953)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Kondens: {g.kondens_debisi_kg_h:.0f} kg/h  |  Basınç: {g.sistem_basinc_bar:.1f} bar")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Kondens Debisi",          f"{g.kondens_debisi_kg_h:.0f}", "kg/h", ""),
            ("Kondens Sıcaklığı",       f"{g.kondens_sicaklik_c:.1f}", "°C", ""),
            ("Yoğunluk",                f"{s.kondens_yogunluk_kg_m3:.1f}", "kg/m³", ""),
            ("Hacimsel Debi",           f"{s.kondens_hacim_m3_h:.2f}", "m³/h", ""),
            ("Depolama Süresi",         f"{g.depolama_dakika:.1f}", "dakika", ""),
            ("Teorik Hacim",            f"{s.tank_teorik_hacim_m3:.3f}", "m³", f"{s.tank_litre:.0f} L"),
            ("Seçilen Tank",            f"{s.secilen_tank_litre}", "litre", "Standart"),
            ("", "", "", ""),
            ("FLAŞ BUHAR", "", "", ""),
            ("Flaş Oranı",              f"%{s.flash_oran_yuzde:.2f}" if g.flash_hesapla else "-", "%", ""),
            ("Flaş Miktarı",            f"{s.flash_miktar_kg_h:.1f}" if g.flash_hesapla else "-", "kg/h", ""),
            ("", "", "", ""),
            ("NPSH KAVİTASYON", "", "", ""),
            ("Atmosfer Basıncı",        f"{s.p_atmosfer_mss:.2f}", "mSS", ""),
            ("Buharlaşma Basıncı",      f"{s.p_buharlasma_mss:.2f}", "mSS", ""),
            ("Statik Kot",              f"{g.statik_kot_m:.2f}", "m", ""),
            ("Emiş Sürtünme",           f"{g.emis_surtunme_mss:.2f}", "mSS", ""),
            ("NPSH_av",                 f"{s.npsh_av_mss:.2f}", "mSS", f"NPSH_req: {s.npsh_req_mss:.2f}"),
            ("Kavitasyon Durumu",       "✅ GÜVENLİ" if s.npsh_uygun else "❌ RİSKLİ", "-", ""),
            ("", "", "", ""),
            ("POMPA", "", "", ""),
            ("Pompa Tipi",              g.pompa_tipi, "-", "✅ Uygun" if s.pompa_basinc_uygun else "❌ Basınç Aralığı Dışı"),
            ("Pompa Debisi",            f"{s.pompa_debi_m3_h:.2f}", "m³/h", f"Emniyetli: {s.pompa_debi_emniyetli_m3_h:.2f}"),
            ("Pompa Basıncı",           f"{s.pompa_basinc_bar:.1f}", "bar", f"{g.pompa_basinc_bar*10.2:.1f} mSS"),
            ("Pompa Gücü",              f"{s.pompa_guc_kw:.3f}", "kW", ""),
        ]
        for row in satirlar:
            L.append(f"{row[0]:<35} {row[1]:<20} {row[2]:<15} {row[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")
        L.append(sep)
        return "\n".join(L)


# =====================================================================
#  MODÜL SEVİYESİNDE KISAYOL
# =====================================================================
def kazan_hesapla(girdi: BuharKazanGirdi) -> BuharKazanSonucu:
    return BuharMotoru().kazan_hesapla(girdi)


def boru_capi_hesapla(girdi: BuharBoruGirdi) -> BuharBoruSonucu:
    return BuharMotoru().boru_capi_hesapla(girdi)


def yalitim_hesapla(girdi: BuharYalitimGirdi) -> BuharYalitimSonucu:
    return BuharMotoru().yalitim_hesapla(girdi)


def ekipman_hesapla(girdi: BuharEkipmanGirdi) -> BuharEkipmanSonucu:
    return BuharMotoru().ekipman_hesapla(girdi)


def kondens_hesapla(girdi: BuharKondensGirdi) -> BuharKondensSonucu:
    return BuharMotoru().kondens_hesapla(girdi)