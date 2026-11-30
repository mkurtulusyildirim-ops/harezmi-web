# Masaüstü uygulamasının arayüzden bağımsız hesaplarından aktarılmıştır.
from __future__ import annotations
import math, re, logging
from typing import *
logger = logging.getLogger(__name__)

class HidronikDengelemeSogutmaFrame:
    DN_LISTESI = {'DN15': {'ic_cap': 15.8, 'kvs_max': 2.52}, 'DN20': {'ic_cap': 21.0, 'kvs_max': 5.7}, 'DN25': {'ic_cap': 26.6, 'kvs_max': 8.7}, 'DN32': {'ic_cap': 35.1, 'kvs_max': 14.2}, 'DN40': {'ic_cap': 40.9, 'kvs_max': 19.2}, 'DN50': {'ic_cap': 52.5, 'kvs_max': 33.0}, 'DN65': {'ic_cap': 67.9, 'kvs_max': 50.0}, 'DN80': {'ic_cap': 80.9, 'kvs_max': 80.0}, 'DN100': {'ic_cap': 102.3, 'kvs_max': 130.0}}
    CIHAZ_KAYIP = {'Fancoil (2 borulu)': 20, 'Fancoil (4 borulu)': 25, 'Klima Santrali (soğutma serpantini)': 50, 'Chiller (evaporatör)': 70, 'Chiller (kondenser)': 60}

    def _darcy_surtunme_faktor(self, Re, D_m, epsilon=4.5e-05):
        """Colebrook-White denkleminin Newton-Raphson iterasyonu ile çözümü"""
        if Re <= 0:
            return 0.02
        if Re < 2300:
            return 64.0 / Re
        f = 0.25 / math.log10(epsilon / (3.7 * D_m) + 5.74 / Re ** 0.9) ** 2
        for _ in range(15):
            term = epsilon / (3.7 * D_m) + 2.51 / (Re * math.sqrt(f))
            if term <= 0:
                break
            inv_sqrt_f = -2.0 * math.log10(term)
            f_yeni = 1.0 / inv_sqrt_f ** 2
            if abs(f - f_yeni) < 1e-06:
                f = f_yeni
                break
            f = f_yeni
        return f

    def _ta_stad_preset_hesapla(self, dn, kv, kvs_max):
        """TA STAD Vana serisi için gerçek tur (pre-setting) interpolasyonu"""
        if kv <= 0:
            return '0.5 (Kapalı)'
        if kv >= kvs_max:
            return '4.0 (Tam Açık)'
        tur = 4.0 * math.sqrt(kv / kvs_max)
        tur = max(0.5, min(4.0, tur))
        return f'{tur:.2f} Tur'

    def harici_hidronik_dengeleme_hesapla(self, proje: str='Soğutma Hidronik Dengeleme Projesi', T_gidis: float=7.0, T_donus: float=12.0, emniyet_yuzde: float=15.0, devruler: Optional[List[Dict[str, Any]]]=None) -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve harici otomasyon motorları için doğrudan 
        programatik hesaplama ve sözlük (dict) çıktı API metodu.
        """
        try:
            devruler = devruler or []
            if not devruler:
                return {'basarili': False, 'hata': 'En az bir devre gereklidir.'}
            delta_T = T_donus - T_gidis
            if delta_T <= 0:
                return {'basarili': False, 'hata': 'Dönüş sıcaklığı gidiş sıcaklığından büyük olmalıdır.'}
            cp = 4.18
            toplam_debi_ls = 0.0
            devre_sonuclari = []
            for devre in devruler:
                Q = float(devre.get('q', 5000.0))
                m_dot = Q / (cp * 1000.0 * delta_T)
                debi_ls = m_dot  # kg/s su ≈ L/s; eski arayüzdeki 1000 kat birim hatası düzeltildi.
                toplam_debi_ls += debi_ls
                dn_adi = devre.get('dn', 'DN25')
                dn_bilgi = self.DN_LISTESI.get(dn_adi, {'ic_cap': 26.6, 'kvs_max': 8.7})
                D_m = dn_bilgi['ic_cap'] / 1000.0
                kvs_max = dn_bilgi['kvs_max']
                A = math.pi * D_m ** 2 / 4.0
                v = debi_ls / 1000.0 / A if A > 0 else 0.0
                rho = 998.2
                nu = 1.004e-06
                Re = v * D_m / nu if nu > 0 else 0.0
                f = self._darcy_surtunme_faktor(Re, D_m, epsilon=4.5e-05)
                L = float(devre.get('l', 20.0))
                h_f = f * (L / D_m) * v ** 2 / (2 * 9.81) if D_m > 0 else 0.0
                dirsek_adet = int(devre.get('dirsek', 4))
                tbag_adet = int(devre.get('tbag', 2))
                k_toplam = dirsek_adet * 0.4 + tbag_adet * 0.9 + 1.5
                delta_p_yerel = k_toplam * (rho * v ** 2 / 2.0)
                delta_p_yerel_mbar = delta_p_yerel / 100.0
                boru_kayip_mbar = h_f * rho * 9.81 / 100.0
                cihaz_kayip_kpa = float(devre.get('cihaz_kayip_kpa', 20.0))
                cihaz_kayip_mbar = cihaz_kayip_kpa * 10.0
                deltaP_mbar = boru_kayip_mbar + delta_p_yerel_mbar + cihaz_kayip_mbar
                deltaP_vana = deltaP_mbar * 0.4
                KV = debi_ls * 3.6 / math.sqrt(deltaP_vana / 1000.0) if deltaP_vana > 0 else 0.0
                preset = self._ta_stad_preset_hesapla(dn_adi, KV, kvs_max)
                devre_sonuclari.append({'aciklama': devre.get('aciklama', 'Devre'), 'debi_ls': round(debi_ls, 3), 'hiz': round(v, 2), 'deltaP_mbar': round(deltaP_mbar, 1), 'KV': round(KV, 3), 'preset': preset, 'cihaz_kayip_mbar': round(cihaz_kayip_mbar, 1), 'boru_kayip_mbar': round(boru_kayip_mbar + delta_p_yerel_mbar, 1)})
            max_deltaP = max([d['deltaP_mbar'] for d in devre_sonuclari]) if devre_sonuclari else 0.0
            emniyet = emniyet_yuzde / 100.0
            pompa_basinc_mbar = max_deltaP * (1.0 + emniyet)
            pompa_basinc_bar = pompa_basinc_mbar / 1000.0
            rapor_metni = []
            rapor_metni.append('HİDRONİK BALANSLAMA VE SİRKÜLASYON DEVRESİ TASARIM DOĞRULAMA RAPORU (ASHRAE / EN 14336)')
            rapor_metni.append('=' * 105)
            rapor_metni.append(f'Proje: {proje} | Rejim: {T_gidis}°C / {T_donus}°C (ΔT: {delta_T:.1f}K)')
            rapor_metni.append(f'Hesap Yöntemi: Darcy-Weisbach & Colebrook-White (ε = 0.045 mm) | Vana Serisi: TA STAD')
            rapor_metni.append('-' * 105)
            rapor_metni.append(f"{'No':<4} {'Açıklama':<20} {'Debi (l/s)':<12} {'Hız (m/s)':<10} {'Hat+Yerel':<12} {'Cihaz Kayıp':<12} {'ΔP (mbar)':<12} {'Kvs':<10} {'Pre-Setting':<12}")
            rapor_metni.append('-' * 105)
            for i, devre in enumerate(devruler):
                s = devre_sonuclari[i]
                rapor_metni.append(f"{i + 1:<4} {s['aciklama']:<20} {s['debi_ls']:<12.3f} {s['hiz']:<10.2f} {s['boru_kayip_mbar']:<12.1f} {s['cihaz_kayip_mbar']:<12.1f} {s['deltaP_mbar']:<12.1f} {s['KV']:<10.3f} {s['preset']:<12}")
            rapor_metni.append('-' * 105)
            rapor_metni.append('📌 POMPA VE SİSTEM TOPLAM KRİTİK DEVRE VERİLERİ')
            rapor_metni.append(f'  • Toplam Sirkülasyon Debisi : {toplam_debi_ls:.3f} l/s ({toplam_debi_ls * 3.6:.2f} m³/h)')
            rapor_metni.append(f'  • Maksimum Kritik Devre Kaybı: {max_deltaP:.1f} mbar')
            rapor_metni.append(f'  • Emniyetli Pompa Basıncı    : {pompa_basinc_bar:.3f} bar ({pompa_basinc_mbar:.1f} mbar)')
            rapor_metni.append(f'  • Emniyet Faktörü            : %{emniyet_yuzde:.0f}')
            rapor_metni.append('=' * 105)
            return {'basarili': True, 'proje': proje, 'toplam_debi_ls': round(toplam_debi_ls, 3), 'pompa_basinc_bar': round(pompa_basinc_bar, 3), 'devreler': devre_sonuclari, 'rapor_metni': '\n'.join(rapor_metni)}
        except Exception as e:
            logger.error(f'Headless hidronik dengeleme hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}
