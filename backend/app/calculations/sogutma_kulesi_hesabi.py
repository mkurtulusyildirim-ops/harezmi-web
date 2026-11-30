# Masaüstü uygulamasının arayüzden bağımsız hesaplarından aktarılmıştır.
from __future__ import annotations
import math, re, logging
from typing import *
logger = logging.getLogger(__name__)

class SogutmaKulesiFrame:
    KULE_TIPLERI = {'Mekanik Çekişli (Rüzgar)': {'verim_min': 70, 'verim_max': 85, 'fan_gucu_katsayisi': 0.15}, 'Mekanik Çekişli (Karşı Akış)': {'verim_min': 75, 'verim_max': 90, 'fan_gucu_katsayisi': 0.18}, 'Doğal Çekişli (Havuz)': {'verim_min': 60, 'verim_max': 75, 'fan_gucu_katsayisi': 0.0}, 'Kapalı Devre (Hibrit)': {'verim_min': 80, 'verim_max': 95, 'fan_gucu_katsayisi': 0.2}}
    YAKLASMA_ONERI = {'Mekanik Çekişli (Rüzgar)': 4.0, 'Mekanik Çekişli (Karşı Akış)': 3.0, 'Doğal Çekişli (Havuz)': 6.0, 'Kapalı Devre (Hibrit)': 2.8}

    def harici_sogutma_kulesi_hesapla(self, proje: str='Soğutma Kulesi', tip: str='Mekanik Çekişli (Karşı Akış)', Q_kW: float=1000.0, T_giris: float=35.0, T_cikis: float=30.0, approach: float=3.0, T_wb: float=25.0, su_debi: float=200.0, hava_debi: float=120000.0, kule_verim: float=0.8, fan_verim: float=0.7, fan_basinc: float=600.0, emniyet_yuzde: float=10.0) -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve harici otomasyon motorları için doğrudan 
        programatik hesaplama ve sözlük (dict) çıktı API metodu.
        """
        try:
            if approach < 2.8:
                approach = 2.8
            cp_su = 4.18
            delta_T = T_giris - T_cikis
            if delta_T <= 0:
                return {'basarili': False, 'hata': 'Giriş sıcaklığı çıkıştan büyük olmalıdır.'}
            Q_su = su_debi * 1000.0 / 3600.0 * cp_su * delta_T
            if Q_su < Q_kW:
                return {'basarili': False, 'hata': f'Su debisi yetersiz! Gerekli: {Q_kW / Q_su * su_debi:.2f} m³/h'}
            rho_hava = 1.2
            cp_hava = 1.006
            T_hava_cikis = T_giris + (T_giris - T_cikis) * 0.7
            T_hava_giris = T_wb
            Q_hava_term = hava_debi / 3600.0 * rho_hava * cp_hava * (T_hava_cikis - T_hava_giris)
            if Q_hava_term < Q_kW:
                return {'basarili': False, 'hata': f'Hava debisi yetersiz! Gerekli: {Q_kW / Q_hava_term * hava_debi:.0f} m³/h'}
            if T_cikis < T_wb + approach:
                return {'basarili': False, 'hata': f'Çıkış suyu sıcaklığı çok düşük! Minimum CTI sınırı: {T_wb + approach:.1f} °C'}
            kule_verim_hesap = (T_giris - T_cikis) / (T_giris - T_wb) if T_giris > T_wb else 0.0
            emniyet = emniyet_yuzde / 100.0
            P_fan_kW = hava_debi / 3600.0 * fan_basinc / (fan_verim * 1000.0) if fan_verim > 0 else 0.0
            P_fan_em = P_fan_kW * (1.0 + emniyet)
            if 'Doğal' in tip:
                drift_orani = 0.008
            elif 'Kapalı' in tip:
                drift_orani = 0.002
            else:
                drift_orani = 0.003
            su_kaybi_drift = su_debi * drift_orani
            h_fg = 2415.0
            m_buhar_kgs = Q_kW / h_fg if h_fg > 0 else 0.0
            m_buhar_m3h = m_buhar_kgs * 3.6
            BTL = 3.0
            m_blof_m3h = m_buhar_m3h / (BTL - 1.0) if BTL > 1.0 else 0.0
            m_makeup = su_kaybi_drift + m_blof_m3h + m_buhar_m3h
            kule_hacmi = Q_kW * 0.12
            kule_yukseklik = 4.5
            kule_alan = kule_hacmi / kule_yukseklik if kule_yukseklik > 0 else 1.0
            kule_cap = math.sqrt(4.0 * kule_alan / math.pi) if kule_alan > 0 else 1.0
            sonuc_lines = []
            sonuc_lines.append('=' * 110)
            sonuc_lines.append(f"{'EVAPORATİF SOĞUTMA SİSTEMİ SOĞUTMA KULESİ PERFORMANS VE SU DENGESİ DOĞRULAMA RAPORU (ASHRAE / CTI ATC-105)':^110}")
            sonuc_lines.append('=' * 110)
            sonuc_lines.append(f'Proje: {proje}  |  Kule Tipi: {tip}')
            sonuc_lines.append('-' * 110)
            sonuc_lines.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<40}")
            sonuc_lines.append('-' * 110)
            satirlar = [('Soğutma Yükü', f'{Q_kW:.1f}', 'kW', ''), ('Kondenser Giriş Sıcaklığı', f'{T_giris:.1f}', '°C', ''), ('Kondenser Çıkış Sıcaklığı', f'{T_cikis:.1f}', '°C', f'ΔT: {delta_T:.1f} K'), ('Yaş Termometre Sıcaklığı', f'{T_wb:.1f}', '°C', ''), ('Yaklaşma Sıcaklığı (Approach)', f'{approach:.1f}', '°C', 'CTI Min: 2.8°C sınırı uygulandı'), ('Su Debisi', f'{su_debi:.1f}', 'm³/h', ''), ('Hava Debisi', f'{hava_debi:.0f}', 'm³/h', f'{hava_debi / 3600.0:.1f} m³/s'), ('', '', '', ''), ('VERİM VE PERFORMANS', '', '', ''), ('Kule Verimi (girilen)', f'{kule_verim * 100.0:.1f}', '%', ''), ('Kule Verimi (hesap)', f'{kule_verim_hesap * 100.0:.1f}', '%', ''), ('Fan Basıncı', f'{fan_basinc:.0f}', 'Pa', ''), ('Fan Verimi', f'{fan_verim * 100.0:.1f}', '%', ''), ('Fan Gücü (ham)', f'{P_fan_kW:.3f}', 'kW', ''), ('Emniyetli Fan Gücü', f'{P_fan_em:.3f}', 'kW', f'%{emniyet * 100.0:.0f} emniyet'), ('', '', '', ''), ('KÜTLESEL SU KAYIPLARI VE SU DENGESİ', '', '', ''), ('Buharlaşma Kaybı', f'{m_buhar_m3h:.3f}', 'm³/h', f'h_fg: 2415 kJ/kg bazlı latent kayıp'), ('Sürüklenme Kaybı (Drift)', f'{su_kaybi_drift:.3f}', 'm³/h', f'Oran: %{drift_orani * 100.0:.2f}'), ('Blöf Kaybı (Blow-down)', f'{m_blof_m3h:.3f}', 'm³/h', f'BTL: {BTL:.0f} Çevrim standardı'), ('Toplam Besleme Suyu (Make-up)', f'{m_makeup:.3f}', 'm³/h', 'Buharlaşma + Drift + Blöf'), ('', '', '', ''), ('YAKLAŞIK BOYUTLAR', '', '', ''), ('Kule Hacmi', f'{kule_hacmi:.1f}', 'm³', f'1 kW ≈ 0.12 m³'), ('Kule Yüksekliği', f'{kule_yukseklik:.1f}', 'm', 'Tahmini'), ('Kule Çapı', f'{kule_cap:.1f}', 'm', 'Dairesel kule için')]
            for satir in satirlar:
                sonuc_lines.append(f'{satir[0]:<35} {satir[1]:<20} {satir[2]:<15} {satir[3]:<40}')
            sonuc_lines.append('-' * 110)
            sonuc_lines.append('📌 UZMAN DENETÇİ KONTROL NOTLARI VE ÖNERİLER')
            sonuc_lines.append(f'  • Kule Tipi: {tip}')
            sonuc_lines.append(f'  • Fan Motor Gücü: {math.ceil(P_fan_em):.0f} kW')
            sonuc_lines.append(f'  • Su debisi: {su_debi:.1f} m³/h (Gerçek ΔT: {Q_kW / (su_debi * 1000.0 / 3600.0 * cp_su):.1f} K)')
            sonuc_lines.append(f'  • Hava debisi: {hava_debi:.0f} m³/h')
            sonuc_lines.append(f'  • CTI Standart Uyumu: Approach {approach:.1f}°C (≥ 2.8°C kuralı sağlanmıştır)')
            sonuc_lines.append(f'  • TDS Mineral Denge Blöf Debisi: {m_blof_m3h:.3f} m³/h aktif edilmiştir.')
            sonuc_lines.append('=' * 110)
            return {'basarili': True, 'proje': proje, 'tip': tip, 'Q_kW': round(Q_kW, 2), 'su_debi_m3h': round(su_debi, 2), 'hava_debi_m3h': round(hava_debi, 2), 'fan_gucu_kw': round(P_fan_em, 3), 'kule_cap_m': round(kule_cap, 2), 'kule_yukseklik_m': round(kule_yukseklik, 2), 'drift_m3h': round(su_kaybi_drift, 3), 'buharlasmasi_m3h': round(m_buhar_m3h, 3), 'blof_m3h': round(m_blof_m3h, 3), 'makeup_m3h': round(m_makeup, 3), 'rapor_metni': '\n'.join(sonuc_lines)}
        except Exception as e:
            logger.error(f'Headless soğutma kulesi hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}
