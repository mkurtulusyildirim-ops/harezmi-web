# Masaüstü uygulamasının arayüzden bağımsız hesaplarından aktarılmıştır.
from __future__ import annotations
import math, re, logging
from typing import *
logger = logging.getLogger(__name__)
MODUL_BORU_METRAJI: Dict[int, float] = {50: 20.0, 100: 10.0, 150: 6.67, 200: 5.0, 250: 4.0, 300: 3.33}
BORU_SÜRTÜNME_KAYBI_PA: Dict[int, float] = {16: 120.0, 17: 95.0, 20: 55.0}
YAPI_MAHAL_STANDARTLARI = {'Konut: Oturma Odası / Salon (Maks 29°C)': {'t_s_max': 29.0, 'bilgi': 'Konut konfor bölgesi'}, 'Konut: Banyo / Islak Hacim (Maks 33°C)': {'t_s_max': 33.0, 'bilgi': 'Islak hacim yüksek sıcaklık izni'}, 'Konut: Koridor / Çevre Bölgesi (Maks 35°C)': {'t_s_max': 35.0, 'bilgi': 'Kısa süreli kalınan alanlar'}, 'Cami: Saf Alanı / İbadet Alanı (Maks 26°C)': {'t_s_max': 26.0, 'bilgi': 'Çıplak ayak hassas konfor sınırı'}, 'Cami: Giriş / Ayakkabılık (Maks 29°C)': {'t_s_max': 29.0, 'bilgi': 'Nem kurutma ve ısı perdesi'}, 'Okul: Derslik / Sınıf (Maks 27°C)': {'t_s_max': 27.0, 'bilgi': 'Öğrenci odaklanma ve konfor sınırı'}, 'Okul: Koridor ve Holler (Maks 29°C)': {'t_s_max': 29.0, 'bilgi': 'Yüksek sirkülasyon alanı'}, 'Hastane: Hasta Odası / Poliklinik (Maks 28°C)': {'t_s_max': 28.0, 'bilgi': 'Steril ve hassas sıcaklık dengesi'}, 'Hastane: Ameliyathane / Yoğun Bakım (Maks 27°C)': {'t_s_max': 27.0, 'bilgi': 'Medikal cihaz ve hijyen sınırı'}, 'Spor Salonu / Antrenman Sahası (Maks 25°C)': {'t_s_max': 25.0, 'bilgi': 'Yüksek metabolik aktivite sınırı'}, 'Endüstriyel Tesis / Depo / Atölye (Maks 32°C)': {'t_s_max': 32.0, 'bilgi': 'Yüksek tavan termal taban yükü'}}

class YerdenIsitmaHesabiFrame:

    def harici_yerden_isitma_hesapla(self, mahal_adi: str='Oturma Odası', Q_isi_kaybi: float=1500.0, mahal_alani: float=30.0, cevre_m: float=21.9, modul_mm: int=150, boru_capi: int=16, delta_t: float=10.0, besleme_boyu: float=5.0, max_boru_boyu: float=100.0, fonksiyon_metni: str='Konut: Oturma Odası / Salon (Maks 29°C)', zemin_turu: str='Mermer / Granit / Doğal Taş (Yüksek İletim)') -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve harici otomasyon motorları için programatik hesaplama ve dict çıktı API metodu.
        TS EN 1264 standardına uygun yerden ısıtma hidrolik ve yüzey sıcaklığı analizi.
        """
        try:
            if mahal_alani <= 0 or Q_isi_kaybi <= 0:
                return {'basarili': False, 'hata': 'Mahal alanı ve ısı kaybı sıfırdan büyük olmalıdır.'}
            q_akisi = Q_isi_kaybi / mahal_alani
            standart_data = YAPI_MAHAL_STANDARTLARI.get(fonksiyon_metni, {'t_s_max': 29.0})
            sinir_sicaklik = standart_data['t_s_max']
            ts_yuzey = 20.0 + math.pow(q_akisi / 8.92, 1 / 1.1)
            if ts_yuzey > sinir_sicaklik:
                return {'basarili': False, 'hata': f"TS EN 1264 Üst Sınır İhlali: Hesaplanan yüzey sıcaklığı ({ts_yuzey:.1f}°C) izin verilen maksimum sınır olan {sinir_sicaklik}°C'yi aşıyor."}
            boru_katsayisi = MODUL_BORU_METRAJI.get(modul_mm, 6.67)
            net_doseme_borusu = mahal_alani * boru_katsayisi
            kullanilabilir_max_boy = max_boru_boyu - besleme_boyu * 2
            zon_sayisi = math.ceil(net_doseme_borusu / kullanilabilir_max_boy)
            if zon_sayisi <= 0:
                zon_sayisi = 1
            toplam_proje_borusu = net_doseme_borusu + zon_sayisi * besleme_boyu * 2
            zon_basi_boru_boyu = toplam_proje_borusu / zon_sayisi
            total_kuttlesel_debi_kgh = Q_isi_kaybi / (1.163 * delta_t)
            zon_basi_debi_kgh = total_kuttlesel_debi_kgh / zon_sayisi
            zon_basi_debi_ldk = zon_basi_debi_kgh / 60.0
            surtunme_katsayisi_pa = BORU_SÜRTÜNME_KAYBI_PA.get(boru_capi, 120.0)
            kritik_basinc_pa = zon_basi_boru_boyu * surtunme_katsayisi_pa
            gerekli_strafor_adedi = math.ceil(mahal_alani / 0.72 * 1.05)
            duvar_kenar_bandi_m = cevre_m * 1.02
            zemin_kisa = zemin_turu.split('(')[0].strip()
            return {'basarili': True, 'mahal_adi': mahal_adi, 'zemin': zemin_kisa, 'alan': mahal_alani, 'modul': modul_mm, 'toplam_boru': round(toplam_proje_borusu, 1), 'zon_sayisi': zon_sayisi, 'zon_boru': round(zon_basi_boru_boyu, 1), 'zon_debi': round(zon_basi_debi_ldk, 2), 'basinc': round(kritik_basinc_pa, 1), 'basinc_pa': round(kritik_basinc_pa, 1), 'strafor': gerekli_strafor_adedi, 'duvar_bandi': round(duvar_kenar_bandi_m, 1), 'yuzey_sicakligi': round(ts_yuzey, 1), 'sinir_sicaklik': sinir_sicaklik, 'boru_katsayisi': boru_katsayisi, 'toplam_kuttlesel_debi': round(total_kuttlesel_debi_kgh, 2), 'zon_debi_kgh': round(zon_basi_debi_kgh, 2), 'surtunme_katsayisi_pa': surtunme_katsayisi_pa}
        except Exception as e:
            logger.error(f'Headless yerden ısıtma hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}
