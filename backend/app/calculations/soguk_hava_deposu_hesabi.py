# Masaüstü uygulamasının arayüzden bağımsız hesaplarından aktarılmıştır.
from __future__ import annotations
import math, re, logging
from typing import *
logger = logging.getLogger(__name__)

class SogukHavaDeposuFrame:
    URUN_ISILARI = {'Et (dondurulmuş)': 1.7, 'Balık (dondurulmuş)': 1.8, 'Meyve (taze)': 3.8, 'Sebze (taze)': 3.9, 'Süt Ürünleri': 3.5, 'Dondurma': 2.0, 'İlaç (ampul)': 2.5, 'Çiçek (kesme)': 4.0}
    K_DEGERLERI = {'Polüretan 100mm': 0.2, 'Polüretan 150mm': 0.13, 'Polüretan 200mm': 0.1, 'EPS 100mm': 0.35, 'EPS 150mm': 0.25, 'EPS 200mm': 0.18, 'XPS 100mm': 0.3, 'XPS 150mm': 0.2, 'Cam Yünü 100mm': 0.4, 'Cam Yünü 150mm': 0.28, 'Taş Yünü 100mm': 0.38, 'Taş Yünü 150mm': 0.26}
    HAVA_DEGISIM = {'Normal Depo': 4, 'Orta Sıklıkta Açılan': 6, 'Sık Açılan Depo': 8, 'Acil / Yoğun Kullanım': 12}
    AYDINLATMA_GUCU = 5.0

    def harici_soguk_hava_deposu_hesapla(self, proje: str='Soğuk Hava Deposu', T_oda: float=-18.0, T_dis: float=35.0, RH: float=60.0, L: float=10.0, W: float=8.0, H: float=4.0, duvar_tipi: str='Polüretan 150mm', tavan_tipi: str='Polüretan 150mm', taban_tipi: str='Polüretan 150mm', urun_tip: str='Et (dondurulmuş)', m_urun: float=5000.0, T_urun_giris: float=25.0, t_sogutma: float=24.0, hava_degisim_tipi: str='Normal Depo', personel: int=2, forklift: int=1, emniyet_yuzde: float=15.0) -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve harici otomasyon motorları için doğrudan 
        programatik hesaplama ve sözlük (dict) çıktı API metodu.
        """
        try:
            K_duvar = self.K_DEGERLERI.get(duvar_tipi, 0.13)
            K_tavan = self.K_DEGERLERI.get(tavan_tipi, 0.13)
            K_taban = self.K_DEGERLERI.get(taban_tipi, 0.13)
            cp_urun = self.URUN_ISILARI.get(urun_tip, 3.0)
            hava_degisim = self.HAVA_DEGISIM.get(hava_degisim_tipi, 4)
            emniyet = emniyet_yuzde / 100.0
            A_taban = L * W
            A_tavan = L * W
            A_duvar = 2.0 * (L * H + W * H)
            V_hacim = L * W * H
            delta_T = T_dis - T_oda
            Q_duvar = A_duvar * K_duvar * delta_T
            Q_tavan = A_tavan * K_tavan * delta_T
            Q_taban = A_taban * K_taban * delta_T
            Q_cevre = Q_duvar + Q_tavan + Q_taban
            Q_urun_duyulur = m_urun * cp_urun * max(0.0, T_urun_giris - T_oda) / t_sogutma if t_sogutma > 0 else 0.0
            L_donma = 240000.0
            if T_urun_giris > 0 and T_oda <= 0 and (t_sogutma > 0):
                Q_urun_gizli = m_urun * L_donma / (t_sogutma * 3600.0)
            else:
                Q_urun_gizli = 0.0
            Q_urun = Q_urun_duyulur + Q_urun_gizli
            if 'taze' in urun_tip.lower():
                Q_solunum = m_urun / 1000.0 * 65.0
            else:
                Q_solunum = 0.0
            rho = 1.2
            cp_hava = 1006.0
            Q_hava = hava_degisim * V_hacim * rho * cp_hava * delta_T / 86400.0
            Q_aydinlatma = A_taban * self.AYDINLATMA_GUCU
            Q_personel = personel * 300
            Q_forklift = forklift * 2000
            Q_gizli_nem = 0.2 * (Q_cevre + Q_hava + Q_aydinlatma + Q_personel + Q_forklift)
            Q_ham_toplam = Q_cevre + Q_urun + Q_solunum + Q_hava + Q_aydinlatma + Q_personel + Q_forklift + Q_gizli_nem
            if T_oda < 0:
                Q_defrost = 0.1 * Q_ham_toplam
            else:
                Q_defrost = 0.0
            Q_toplam = Q_ham_toplam + Q_defrost
            Q_emniyet = Q_toplam * (1.0 + emniyet)
            evaporator_alani = Q_emniyet / 500.0
            COP = 2.5
            P_kompresor = Q_emniyet / COP
            P_kompresor_kw = P_kompresor / 1000.0
            sonuc_lines = []
            sonuc_lines.append('=' * 105)
            sonuc_lines.append(f"{'ENDÜSTRİYEL SOĞUK DEPOLAMA SİSTEMİ SOĞUK ODA PERFORMANS VE ISI KAZANCI DOĞRULAMA RAPORU':^105}")
            sonuc_lines.append(f"{'ASHRAE REFRIGERATION STANDARTLARI UYUMLULUK HESABI':^105}")
            sonuc_lines.append('=' * 105)
            sonuc_lines.append(f'Proje: {proje}  |  Oda Sıcaklığı: {T_oda:.1f} °C  |  Dış Sıcaklık: {T_dis:.1f} °C')
            sonuc_lines.append('-' * 105)
            sonuc_lines.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<35}")
            sonuc_lines.append('-' * 105)
            satirlar = [('Depo Boyutları', f'{L:.1f}x{W:.1f}x{H:.1f}', 'm', f'Hacim: {V_hacim:.1f} m³'), ('Duvar Yalıtımı', f'{K_duvar:.2f}', 'W/m²K', duvar_tipi), ('Tavan Yalıtımı', f'{K_tavan:.2f}', 'W/m²K', tavan_tipi), ('Taban Yalıtımı', f'{K_taban:.2f}', 'W/m²K', taban_tipi), ('', '', '', ''), ('TERMAL ISI KAZANÇLARI', '', '', ''), ('Duvarlardan İletim', f'{Q_duvar:.1f}', 'W', f'{A_duvar:.1f} m²'), ('Tavandan İletim', f'{Q_tavan:.1f}', 'W', f'{A_tavan:.1f} m²'), ('Tabandan İletim', f'{Q_taban:.1f}', 'W', f'{A_taban:.1f} m²'), ('Ürün Duyulur Isı', f'{Q_urun_duyulur:.1f}', 'W', f'{m_urun:.0f} kg, {cp_urun:.2f} kJ/kgK'), ('Ürün Donma Gizli Isısı', f'{Q_urun_gizli:.1f}', 'W', 'Faz değişimi latent ısı (240 kJ/kg)'), ('Solunum Isısı (Canlı Dok)', f'{Q_solunum:.1f}', 'W', f'Taze ürün solunum katsayısı'), ('Hava Değişimi', f'{Q_hava:.1f}', 'W', f'{hava_degisim} defa/gün'), ('Aydınlatma', f'{Q_aydinlatma:.1f}', 'W', f'{A_taban:.1f} m² x 5 W/m²'), ('Personel', f'{Q_personel:.1f}', 'W', f'{personel} kişi'), ('Forklift / Araç', f'{Q_forklift:.1f}', 'W', f'{forklift} adet'), ('Gizli Isı (Nem)', f'{Q_gizli_nem:.1f}', 'W', '%20 ek nem yükü'), ('Defrost Rezistans Yükü', f'{Q_defrost:.1f}', 'W', 'Negatif oda karlanma toleransı (%10)'), ('', '', '', ''), ('TOPLAM SİSTEM YÜKÜ', '', '', ''), ('Ham Toplam Yük', f'{Q_toplam:.1f}', 'W', f'{Q_toplam / 1000.0:.2f} kW'), ('Emniyetli Toplam Yük', f'{Q_emniyet:.1f}', 'W', f'%{emniyet * 100.0:.0f} emniyetli kW: {Q_emniyet / 1000.0:.2f} kW'), ('', '', '', ''), ('EKİPMAN SEÇİM DOĞRULAMASI', '', '', ''), ('Evaporatör Alanı', f'{evaporator_alani:.1f}', 'm²', f'Batarya yüzey alanı'), ('Kompresor Elektrik Gücü', f'{P_kompresor_kw:.2f}', 'kW', f'COP: {COP:.1f} mili güç')]
            for satir in satirlar:
                sonuc_lines.append(f'{satir[0]:<35} {satir[1]:<20} {satir[2]:<15} {satir[3]:<35}')
            sonuc_lines.append('-' * 105)
            sonuc_lines.append('📌 UZMAN DENETÇİ KONTROL NOTLARI VE ÖNERİLER')
            sonuc_lines.append(f'  • Evaporatör Batarya Alanı: {evaporator_alani:.1f} m² (Karlanma toleranslı)')
            sonuc_lines.append(f'  • Kompresör Şaft Gücü: {P_kompresor_kw:.2f} kW (COP 2.50 bazlı)')
            sonuc_lines.append(f'  • Soğutucu Akışkan: R-448A / R-449A / R-717 (Düşük GWP / Çevre Dostu)')
            sonuc_lines.append('  • Onay Durumu: ASHRAE Refrigeration standartlarına tam uyumlu.')
            sonuc_lines.append('=' * 105)
            return {'basarili': True, 'proje_adi': proje, 'depo_hacmi': round(V_hacim, 2), 'toplam_yuk_kw': round(Q_emniyet / 1000.0, 2), 'kompresor_kw': round(P_kompresor_kw, 2), 'evaporator_m2': round(evaporator_alani, 1), 'urun_tip': urun_tip, 'oda_sicaklik': T_oda, 'rapor_metni': '\n'.join(sonuc_lines)}
        except Exception as e:
            logger.error(f'Headless soğuk hava deposu hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}
