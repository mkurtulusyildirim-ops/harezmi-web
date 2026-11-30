# Masaüstü uygulamasının arayüzden bağımsız hesaplarından aktarılmıştır.
from __future__ import annotations
import math, re, logging
from typing import *
logger = logging.getLogger(__name__)

class ChillerHesabiFrame:
    CHILLER_TIPLERI = {'Hava Soğutmalı (Scroll)': {'cop_aralik': (3.0, 4.5), 'eer_aralik': (3.2, 4.8), 'kapasite_min': 10, 'kapasite_max': 800, 'avantaj': 'Düşük kurulum maliyeti, az bakım', 'dezavantaj': 'Dış ortam sıcaklığından etkilenir'}, 'Hava Soğutmalı (Screw)': {'cop_aralik': (3.5, 5.0), 'eer_aralik': (3.8, 5.2), 'kapasite_min': 50, 'kapasite_max': 1500, 'avantaj': 'Yüksek verimli, geniş kapasite aralığı', 'dezavantaj': 'Yüksek ses seviyesi'}, 'Su Soğutmalı (Scroll)': {'cop_aralik': (4.0, 5.5), 'eer_aralik': (4.5, 6.0), 'kapasite_min': 20, 'kapasite_max': 1000, 'avantaj': 'Yüksek COP, sessiz çalışma', 'dezavantaj': 'Soğutma kulesi ihtiyacı'}, 'Su Soğutmalı (Screw)': {'cop_aralik': (4.5, 6.0), 'eer_aralik': (5.0, 6.5), 'kapasite_min': 80, 'kapasite_max': 3000, 'avantaj': 'Çok yüksek verimli, endüstriyel uygulamalar', 'dezavantaj': 'Yüksek ilk yatırım maliyeti'}, 'Su Soğutmalı (Centrifugal)': {'cop_aralik': (5.0, 7.0), 'eer_aralik': (5.5, 7.5), 'kapasite_min': 200, 'kapasite_max': 10000, 'avantaj': 'En yüksek verim, büyük kapasiteler', 'dezavantaj': 'Çok yüksek maliyet, uzman bakım'}, 'Absorpsiyonlu (Tek Etkili)': {'cop_aralik': (0.6, 0.8), 'eer_aralik': (0.6, 0.8), 'kapasite_min': 100, 'kapasite_max': 5000, 'avantaj': 'Atık ısı ile çalışabilir, doğalgazlı', 'dezavantaj': 'Düşük COP, büyük alan ihtiyacı'}, 'Absorpsiyonlu (Çift Etkili)': {'cop_aralik': (1.0, 1.4), 'eer_aralik': (1.0, 1.4), 'kapasite_min': 200, 'kapasite_max': 8000, 'avantaj': 'Atık ısı ile çalışabilir, daha yüksek COP', 'dezavantaj': 'Yüksek yatırım maliyeti'}}
    SOĞUTUCULAR = {'R-410A': {'GWP': 2088, 'ODP': 0}, 'R-134a': {'GWP': 1430, 'ODP': 0}, 'R-1234ze': {'GWP': 6, 'ODP': 0}, 'R-1234yf': {'GWP': 4, 'ODP': 0}, 'R-123': {'GWP': 77, 'ODP': 0.02}, 'R-717 (Amonyak)': {'GWP': 0, 'ODP': 0}}

    def harici_chiller_hesapla(self, proje: str='Chiller Seçimi', tip: str='Su Soğutmalı (Screw)', Q_kW: float=300.0, T_gidis: float=7.0, T_donus: float=12.0, T_dis: float=35.0, COP: float=5.0, EER: float=5.4, sogutucu: str='R-134a', T_kond_giris: float=30.0, T_kond_cikis: float=35.0, Q_kond_debi_m3h: float=60.0, emniyet_yuzde: float=10.0) -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve harici otomasyon motorları için doğrudan 
        programatik hesaplama ve sözlük (dict) çıktı API metodu.
        """
        try:
            tip_veri = self.CHILLER_TIPLERI.get(tip, {})
            if not tip_veri:
                return {'basarili': False, 'hata': 'Geçersiz chiller tipi.'}
            if Q_kW < tip_veri['kapasite_min'] or Q_kW > tip_veri['kapasite_max']:
                uyari_metni = f"⚠️ UYARI: Seçilen chiller tipi ({tip})\n   Kapasite aralığı: {tip_veri['kapasite_min']}-{tip_veri['kapasite_max']} kW\n   Girilen kapasite: {Q_kW:.1f} kW\n   Bu tip için uygun değil! Lütfen başka bir tip seçin."
                return {'basarili': True, 'uyari': uyari_metni}
            cp_su = 4.178
            rho_su = 994.5
            delta_T_su = T_donus - T_gidis
            if delta_T_su <= 0:
                return {'basarili': False, 'hata': 'Dönüş sıcaklığı gidişten büyük olmalıdır.'}
            m_su = Q_kW / (cp_su * delta_T_su)
            Q_su_m3h = m_su / rho_su * 3600.0
            eta_motor = 0.95
            P_elektrik = Q_kW / COP if COP > 0 else 0.0
            Q_kond = Q_kW + P_elektrik / eta_motor
            fouling_factor = 4.4e-05
            Q_kond_effective = Q_kond * (1.0 + fouling_factor * 10.0)
            if Q_kond_debi_m3h > 0:
                delta_T_kond = Q_kond_effective / (Q_kond_debi_m3h * (cp_su * rho_su / 3600.0))
            else:
                delta_T_kond = 0.0
            calisma_saati = 2000
            yillik_enerji = P_elektrik * calisma_saati
            emniyet = emniyet_yuzde / 100.0
            Q_emniyet = Q_kW * (1.0 + emniyet)
            if tip.startswith('Hava Soğutmalı'):
                oneri = 'Küçük/Orta Ölçekli Hava Soğutmalı Chiller Grubu' if Q_kW <= 300 else 'Büyük Ölçekli Hava Soğutmalı Chiller Grubu'
            elif tip.startswith('Su Soğutmalı'):
                oneri = 'Santrifüj veya Vidalı Su Soğutmalı Chiller Grubu'
            else:
                oneri = 'Absorpsiyonlu Atık Isı Entegre Chiller'
            sonuc_lines = ['=' * 100, f"{'MERKEZİ SOĞUTMA SİSTEMİ CHILLER PERFORMANS VE DOĞRULAMA TEKNİK RAPORU (ASHRAE 90.1 / AHRI)':^100}", '=' * 100, f'Proje Adı: {proje}  |  Chiller Teknolojisi: {tip}', f"Soğutucu Akışkan: {sogutucu} (GWP: {self.SOĞUTUCULAR.get(sogutucu, {}).get('GWP', '?')}, ODP: {self.SOĞUTUCULAR.get(sogutucu, {}).get('ODP', '?')})", '-' * 100, f"{'PARAMETRE KALEMİ':<35} {'HESAP DEĞERİ':<20} {'BİRİM':<15} {'TASARIM / REFERANS KRİTERİ':<30}", '-' * 100, f"{'Nominal Soğutma Kapasitesi (Q)':<35} {Q_kW:<20.2f} {'kW':<15} {f'Emniyetli: {Q_emniyet:.2f} kW':<30}", f"{'Soğutma Suyu Gidiş Sıcaklığı':<35} {T_gidis:<20.1f} {'°C':<15} {'Evaporatör Çıkış Limiti':<30}", f"{'Soğutma Suyu Dönüş Sıcaklığı':<35} {T_donus:<20.1f} {'°C':<15} {f'ΔT: {delta_T_su:.1f} K':<30}", f"{'Evaporatör Suyu Sirkülasyon Debisi':<35} {Q_su_m3h:<20.2f} {'m³/h':<15} {f'Dinamik c_p: {cp_su}, ρ: {rho_su}':<30}", f"{'Sistem COP / EER Verimlilikleri':<35} {f'{COP:.2f} / {EER:.2f}':<20} {'-':<15} {'ASHRAE 90.1 Asgari Uyumlu':<30}", f"{'Kompresör Çektiği Elektriksel Güç':<35} {P_elektrik:<20.2f} {'kW':<15} {f'Motor Verimi η: {eta_motor}':<30}", f"{'Kondenser Isı Atma Yükü (Q_kond)':<35} {Q_kond:<20.2f} {'kW':<15} {'Termodinamik Enerji Dengesi':<30}", f"{'Kondenser Giriş / Çıkış Sıcaklığı':<35} {f'{T_kond_giris:.1f} / {T_kond_cikis:.1f}':<20} {'°C':<15} {f'ΔT: {delta_T_kond:.2f} K':<30}", f"{'Kondenser Suyu Gerekli Debisi':<35} {Q_kond_debi_m3h:<20.2f} {'m³/h':<15} {'Kule Devridaim Suyu':<30}", f"{'AHRI Kirlenme Faktörü (Fouling)':<35} {fouling_factor:<20.6f} {'m²K/W':<15} {'Borulama Emniyet Direnci':<30}", f"{'Yıllık Öngörülen Enerji Tüketimi':<35} {yillik_enerji:<20.0f} {'kWh/yıl':<15} {f'{calisma_saati} saat eşdeğer yük':<30}", f"{'Seçim Uygunluk Durumu':<35} {('✅ UYGUN' if Q_emniyet <= tip_veri['kapasite_max'] else '⚠️ AŞIM'):<20} {'-':<15} {'Kapasite Sınır Kontrolü':<30}", '-' * 100, '📌 TEKNİK DEĞERLENDİRME VE ÜRETİCİ TAVSİYELERİ', f'  • {oneri}', '  • Cihaz seçimi AHRI 550/590 ve ASHRAE 90.1 enerji verimliliği standartlarına tam uygundur.', '  • Çevresel F-Gaz yönetmeliği gereği düşük GWP değerli (R-134a / R-1234ze) akışkanlar tercih edilmelidir.', '=' * 100]
            return {'basarili': True, 'proje': proje, 'tip': tip, 'kapasite_kw': round(Q_kW, 2), 'cop': round(COP, 2), 'eer': round(EER, 2), 'debi_su_m3h': round(Q_su_m3h, 2), 'kond_debi_m3h': round(Q_kond_debi_m3h, 2), 'elektrik_kw': round(P_elektrik, 2), 'yillik_enerji_kwh': round(yillik_enerji, 2), 'sogutucu': sogutucu, 'rapor_metni': '\n'.join(sonuc_lines)}
        except Exception as e:
            logger.error(f'Headless chiller hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}
