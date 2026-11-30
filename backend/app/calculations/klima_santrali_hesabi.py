# Masaüstü uygulamasının arayüzden bağımsız hesaplarından aktarılmıştır.
from __future__ import annotations
import math, re, logging
from typing import *
logger = logging.getLogger(__name__)

class KlimaSantraliFrame:

    def harici_klima_santrali_hesapla(self, proje: str='Klima Santrali', sistem_tip: str='%100 Taze Hava', nem_tip: str='Yok', mahal_debi: float=5000.0, taze_oran: float=0.2, T_dis_yaz: float=35.0, RH_dis_yaz: float=60.0, T_dis_kis: float=-5.0, RH_dis_kis: float=80.0, T_ic: float=22.0, RH_ic: float=50.0, isitma_tip: str='Sulu (70/50°C)', sogutma_tip: str='Sulu (7/12°C)', sp_taze: float=600.0, sp_egzoz: float=400.0, fan_verim_yuzde: float=65.0, emniyet_yuzde: float=10.0, filtreler: Optional[List[Dict[str, Any]]]=None) -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve harici otomasyon motorları için doğrudan 
        programatik hesaplama ve sözlük (dict) çıktı API metodu.
        """
        try:
            filtreler = filtreler or []
            fan_verim = fan_verim_yuzde / 100.0
            emniyet = emniyet_yuzde / 100.0
            filtre_temiz_toplam = sum((f.get('basinc_pa', 0.0) for f in filtreler))
            filtre_detay = [f"{f.get('tip', 'Filtre')}: {f.get('basinc_pa', 0):.0f} Pa" for f in filtreler]
            filtre_kirli_toplam = filtre_temiz_toplam * 2.0
            filtre_ortalama_isletme_kaybi = (filtre_temiz_toplam + filtre_kirli_toplam) / 2.0
            Q_taze = mahal_debi * taze_oran
            Q_karisim = mahal_debi
            Q_egzoz = Q_taze
            Q_return = mahal_debi - Q_taze if 'Karışım' in sistem_tip else 0.0

            def ps_hyland_wexler(T_celsius):
                T_kelvin = T_celsius + 273.15
                if T_celsius >= 0:
                    c = [-5674.5359, 6.3929311, -0.009677843, 6.2215701e-07, 2.0747825e-09, -9.484024e-12, 4.1635019]
                    sum_val = sum((c[i] * (T_kelvin ** (i - 1) if i > 0 else 1) for i in range(6))) + c[6] * math.log(T_kelvin)
                    return math.exp(sum_val) / 1000.0
                else:
                    c_ice = [-5674.5359, 6.3929311, -0.009677843, 6.2215701e-07, 2.0747825e-09, -9.484024e-12, 4.1635019]
                    sum_val = sum((c_ice[i] * (T_kelvin ** (i - 1) if i > 0 else 1) for i in range(6))) + c_ice[6] * math.log(T_kelvin)
                    return math.exp(sum_val) / 1000.0

            def mutlak_nem(T, RH):
                ps = ps_hyland_wexler(T)
                p_atm = 101.325
                pw = RH / 100.0 * ps
                if p_atm - pw <= 0:
                    return 0.01
                return 0.622 * pw / (p_atm - pw)

            def entalpi(T, w):
                return 1.006 * T + w * (2501.0 + 1.86 * T)
            w_dis_yaz = mutlak_nem(T_dis_yaz, RH_dis_yaz)
            h_dis_yaz = entalpi(T_dis_yaz, w_dis_yaz)
            w_dis_kis = mutlak_nem(T_dis_kis, RH_dis_kis)
            h_dis_kis = entalpi(T_dis_kis, w_dis_kis)
            w_ic = mutlak_nem(T_ic, RH_ic)
            h_ic = entalpi(T_ic, w_ic)
            if 'Karışım' in sistem_tip:
                T_karisim_yaz = (Q_taze * T_dis_yaz + Q_return * T_ic) / mahal_debi if mahal_debi > 0 else T_dis_yaz
                w_karisim_yaz = (Q_taze * w_dis_yaz + Q_return * w_ic) / mahal_debi if mahal_debi > 0 else w_dis_yaz
                h_karisim_yaz = entalpi(T_karisim_yaz, w_karisim_yaz)
                T_karisim_kis = (Q_taze * T_dis_kis + Q_return * T_ic) / mahal_debi if mahal_debi > 0 else T_dis_kis
                w_karisim_kis = (Q_taze * w_dis_kis + Q_return * w_ic) / mahal_debi if mahal_debi > 0 else w_dis_kis
                h_karisim_kis = entalpi(T_karisim_kis, w_karisim_kis)
            else:
                T_karisim_yaz = T_dis_yaz
                w_karisim_yaz = w_dis_yaz
                h_karisim_yaz = h_dis_yaz
                T_karisim_kis = T_dis_kis
                w_karisim_kis = w_dis_kis
                h_karisim_kis = h_dis_kis
            P_atmosfer = 101325.0
            rho_karisim_yaz = P_atmosfer / (287.055 * (T_karisim_yaz + 273.15) * (1.0 + 1.6078 * w_karisim_yaz))
            rho_karisim_kis = P_atmosfer / (287.055 * (T_karisim_kis + 273.15) * (1.0 + 1.6078 * w_karisim_kis))
            rho_ortalama = (rho_karisim_yaz + rho_karisim_kis) / 2.0
            Q_isitma_sensible = mahal_debi / 3600.0 * rho_karisim_kis * 1.006 * (T_ic - T_karisim_kis)
            if nem_tip != 'Yok':
                delta_w = w_ic - w_karisim_kis
                Q_nem = mahal_debi / 3600.0 * rho_karisim_kis * max(0.0, delta_w) * 2501.0
            else:
                Q_nem = 0.0
            Q_isitma = Q_isitma_sensible + Q_nem
            delta_h_yaz = h_karisim_yaz - h_ic
            Q_sogutma = mahal_debi / 3600.0 * rho_karisim_yaz * delta_h_yaz
            if Q_sogutma < 0:
                Q_sogutma = 0.0
            if 'Sulu' in sogutma_tip:
                match = re.search('(\\d+)/(\\d+)', sogutma_tip)
                T_su_giris, T_su_cikis = (float(match.group(1)), float(match.group(2))) if match else (7.0, 12.0)
                delta_T_su = T_su_cikis - T_su_giris
                m_su_sogutma_m3h = Q_sogutma / (4.18 * delta_T_su) * 3.6 if delta_T_su > 0 else 0.0
            else:
                m_su_sogutma_m3h = 0.0
            if 'Sulu' in isitma_tip:
                match = re.search('(\\d+)/(\\d+)', isitma_tip)
                T_su_giris_isit, T_su_cikis_isit = (float(match.group(1)), float(match.group(2))) if match else (70.0, 50.0)
                delta_T_su_isit = T_su_giris_isit - T_su_cikis_isit
                m_su_isitma_m3h = Q_isitma / (4.18 * delta_T_su_isit) * 3.6 if delta_T_su_isit > 0 else 0.0
            else:
                m_su_isitma_m3h = 0.0
            sp_taze_toplam = sp_taze + filtre_ortalama_isletme_kaybi
            sp_egzoz_toplam = sp_egzoz + filtre_ortalama_isletme_kaybi * 0.3
            P_taze = Q_taze * sp_taze_toplam / (3600.0 * fan_verim * 1000.0) if fan_verim > 0 else 0.0
            P_egzoz = Q_egzoz * sp_egzoz_toplam / (3600.0 * fan_verim * 1000.0) if fan_verim > 0 else 0.0
            P_toplam_fan = P_taze + P_egzoz
            Q_isitma_em = Q_isitma * (1.0 + emniyet)
            Q_sogutma_em = Q_sogutma * (1.0 + emniyet)
            P_toplam_fan_em = P_toplam_fan * (1.0 + emniyet)
            sonuc_lines = []
            sonuc_lines.append('=' * 105)
            sonuc_lines.append(f"{'MERKEZİ HAVA ŞARTLANDIRMA SİSTEMİ KLİMA SANTRALİ (AHU) PERFORMANS DOĞRULAMA RAPORU':^105}")
            sonuc_lines.append(f"{'TS EN 13053 / ASHRAE STANDARTLARI UYUMLULUK HESABI':^105}")
            sonuc_lines.append('=' * 105)
            sonuc_lines.append(f'Proje: {proje}  |  Sistem: {sistem_tip}  |  Nemlendirici: {nem_tip}')
            if filtre_detay:
                sonuc_lines.append(f"Filtreler: {', '.join(filtre_detay)} (Ortalama İşletme Basınç Kaybı: {filtre_ortalama_isletme_kaybi:.0f} Pa)")
            sonuc_lines.append(f'Dinamik Hava Yoğunluğu (Ortalama): {rho_ortalama:.3f} kg/m³')
            sonuc_lines.append('-' * 105)
            sonuc_lines.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<35}")
            sonuc_lines.append('-' * 105)
            satirlar = [('Mahal Hava Debisi', f'{mahal_debi:.0f}', 'm³/h', ''), ('Taze Hava Debisi', f'{Q_taze:.0f}', 'm³/h', f'%{taze_oran * 100.0:.0f}'), ('Return Hava Debisi', f'{Q_return:.0f}', 'm³/h', ''), ('Egzoz Hava Debisi', f'{Q_egzoz:.0f}', 'm³/h', ''), ('', '', '', ''), ('YAZ SOĞUTMA', '', '', ''), ('Dış Hava Sıcaklığı', f'{T_dis_yaz:.1f}', '°C', f'RH: %{RH_dis_yaz:.0f}'), ('Karışım Sıcaklığı', f'{T_karisim_yaz:.1f}', '°C', f'Yoğunluk: {rho_karisim_yaz:.3f} kg/m³'), ('Karışım Entalpisi', f'{h_karisim_yaz:.1f}', 'kJ/kg', ''), ('Soğutma İhtiyacı', f'{Q_sogutma:.2f}', 'kW', f'Emniyetli: {Q_sogutma_em:.2f} kW'), ('Soğutma Suyu Debisi', f'{m_su_sogutma_m3h:.2f}', 'm³/h', ''), ('', '', '', ''), ('KIŞ ISITMA', '', '', ''), ('Dış Hava Sıcaklığı', f'{T_dis_kis:.1f}', '°C', f'RH: %{RH_dis_kis:.0f}'), ('Karışım Sıcaklığı', f'{T_karisim_kis:.1f}', '°C', f'Yoğunluk: {rho_karisim_kis:.3f} kg/m³'), ('Isıtma İhtiyacı', f'{Q_isitma:.2f}', 'kW', f'Emniyetli: {Q_isitma_em:.2f} kW'), ('Isıtma Suyu Debisi', f'{m_su_isitma_m3h:.2f}', 'm³/h', ''), ('', '', '', ''), ('FİLTRELER & AERODİNAMİK', '', '', ''), ('Ortalama İşletme Basınç Kaybı', f'{filtre_ortalama_isletme_kaybi:.0f}', 'Pa', 'EN 13053 Kriteri'), ('Taze Hava Fanı Gücü', f'{P_taze:.3f}', 'kW', f'SP: {sp_taze_toplam:.0f} Pa'), ('Egzoz Fanı Gücü', f'{P_egzoz:.3f}', 'kW', f'SP: {sp_egzoz_toplam:.0f} Pa'), ('Toplam Fan Motor Gücü', f'{P_toplam_fan:.3f}', 'kW', f'Emniyetli: {P_toplam_fan_em:.3f} kW')]
            for satir in satirlar:
                sonuc_lines.append(f'{satir[0]:<35} {satir[1]:<20} {satir[2]:<15} {satir[3]:<35}')
            sonuc_lines.append('-' * 105)
            sonuc_lines.append('📌 SEÇİM VE MONTAJ ÖNERİLERİ')
            sonuc_lines.append(f'  • Isıtma Serpantini: {Q_isitma_em:.2f} kW kapasiteli, {isitma_tip}')
            sonuc_lines.append(f'  • Soğutma Serpantini: {Q_sogutma_em:.2f} kW kapasiteli, {sogutma_tip}')
            sonuc_lines.append(f'  • Taze Hava Fanı: {Q_taze:.0f} m³/h, {sp_taze_toplam:.0f} Pa statik basınç')
            sonuc_lines.append(f'  • Egzoz Fanı: {Q_egzoz:.0f} m³/h, {sp_egzoz_toplam:.0f} Pa statik basınç')
            sonuc_lines.append(f'  • Toplam Fan Motor Gücü: ~{P_toplam_fan_em * 1.2:.2f} kW (emniyetli)')
            sonuc_lines.append('=' * 105)
            return {'basarili': True, 'proje_adi': proje, 'debi_mahal': mahal_debi, 'debi_taze': round(Q_taze, 1), 'debi_egzoz': round(Q_egzoz, 1), 'isitma_kw': round(Q_isitma_em, 2), 'sogutma_kw': round(Q_sogutma_em, 2), 'fan_gucu_kw': round(P_toplam_fan_em, 3), 'filtre_kayip_pa': round(filtre_ortalama_isletme_kaybi, 1), 'sistem_tip': sistem_tip, 'rapor_metni': '\n'.join(sonuc_lines)}
        except Exception as e:
            logger.error(f'Headless klima santrali hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}
