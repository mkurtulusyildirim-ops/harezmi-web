# core/services/enerji_simulasyonu_engine.py
# -*- coding: utf-8 -*-
"""
Harezmi Jarvis - Yıllık Enerji İhtiyacı ve EKB Hesaplama Motoru (TS 825 Uyumlu)
"""

from typing import Dict, Any

class EnerjiSimulasyonuEngine:
    """Binanın yıllık ısıtma enerji ihtiyacını ve EKB sınıfını hesaplar."""

    # Şehirlere göre Isıtma Derece-Gün (HDD) yaklaşık referans tablosu
    SEHIR_HDD = {
        "ADANA": 1100, "ANKARA": 2600, "ANTALYA": 980, "BURSA": 1850,
        "ERZURUM": 4200, "İSTANBUL": 1650, "İZMİR": 1250, "KONYA": 2900, "TRABZON": 1750
    }

    @classmethod
    def hesapla_ekb_ve_enerji(cls, proje_veri: Dict[str, Any], bilesen_u_map: Dict[str, float]) -> Dict[str, Any]:
        """
        proje_veri: sekme0'dan gelen proje tanımı (genişlik, yükseklik, şehir, bina tipi vb.)
        bilesen_u_map: sekme1'den gelen 'DD1': 0.35, 'CP1': 1.8 vb. U değerleri
        """
        # 1. Geometri ve Boyutlar
        try:
            genislik = float(proje_veri.get("genislik", 20.0) or 20.0)
            yukseklik = float(proje_veri.get("yukseklik", 12.0) or 12.0)
        except (ValueError, TypeError):
            genislik, yukseklik = 20.0, 12.0

        derinlik = genislik * 0.8  # Tipik dikdörtgen taban oranı
        taban_alani = genislik * derinlik
        kat_sayisi = max(1, int(yukseklik / 3.0))
        brut_alan = taban_alani * kat_sayisi
        bina_hacmi = taban_alani * yukseklik

        # Kabuk alanları (Dış Duvar, Çatı, Taban)
        dis_duvar_alani = 2 * (genislik + derinlik) * yukseklik
        pencere_alani = dis_duvar_alani * 0.18  # %18 ortalama camlaşma
        net_duvar_alani = dis_duvar_alani - pencere_alani
        cati_alani = taban_alani
        taban_kabuk_alani = taban_alani

        # 2. Ortalama U Değerleri (Sekme 1'den veya varsayılan standartlardan)
        u_duvar = bilesen_u_map.get("DD1", bilesen_u_map.get("DUVAR", 0.45))
        u_pencere = bilesen_u_map.get("CP1", bilesen_u_map.get("PENCERE", 1.80))
        u_cati = bilesen_u_map.get("CT1", bilesen_u_map.get("CATI", 0.25))
        u_taban = bilesen_u_map.get("TB1", bilesen_u_map.get("TABAN", 0.40))

        # 3. İletim Kaybı Katsayısı (H_trans) [W/K]
        h_trans = (net_duvar_alani * u_duvar +
                   pencere_alani * u_pencere +
                   cati_alani * u_cati +
                   taban_kabuk_alani * u_taban * 0.5)  # Taban zemin düzeltmesi

        # 4. Havalandırma Kaybı Katsayısı (H_vent) [W/K]
        hava_degisim_orani = 0.5  # n50 ortalama
        h_vent = 0.33 * hava_degisim_orani * bina_hacmi

        toplam_h = h_trans + h_vent

        # 5. İklim (HDD) ve Yıllık Tüketim Hesabı (kWh/m².yıl)
        sehir = proje_veri.get("sehir", "İSTANBUL").upper()
        hdd = cls.SEHIR_HDD.get(sehir, 1800)

        # Yıllık ısı ihtiyacı Q (kWh) = (H_total * 24 * HDD) / 1000 * Kazanç_Faktörü
        kazanc_duzeltme_faktoru = 0.75  # İç kazançlar ve güneş kazancı düşümü
        yillik_isi_kwh = (toplam_h * 24 * hdd / 1000.0) * kazanc_duzeltme_faktoru
        ozgul_tuketim = yillik_isi_kwh / max(1.0, brut_alan)  # kWh/m².yıl

        # 6. EKB Sınıfı Belirleme (C Binalar için Referans Sınırıdır)
        # TS 825 iklim bölgelerine göre referans değer
        ref_kwh = 60.0 if hdd < 1500 else (80.0 if hdd < 2500 else 110.0)

        oransal = ozgul_tuketim / ref_kwh

        if oransal <= 0.40:
            hesaplanan_sinif = "A"
        elif oransal <= 0.75:
            hesaplanan_sinif = "B"
        elif oransal <= 1.00:
            hesaplanan_sinif = "C"
        elif oransal <= 1.25:
            hesaplanan_sinif = "D"
        elif oransal <= 1.50:
            hesaplanan_sinif = "E"
        else:
            hesaplanan_sinif = "F"

        return {
            "brut_alan": round(brut_alan, 1),
            "bina_hacmi": round(bina_hacmi, 1),
            "h_trans": round(h_trans, 2),
            "h_vent": round(h_vent, 2),
            "yillik_tuketim_kwh": round(yillik_isi_kwh, 0),
            "ozgul_tuketim": round(ozgul_tuketim, 1),
            "ekb_sinifi": hesaplanan_sinif,
            "referans_limit": ref_kwh
        }