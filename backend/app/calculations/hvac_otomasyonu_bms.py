# Masaüstü uygulamasının arayüzden bağımsız hesaplarından aktarılmıştır.
from __future__ import annotations
import math, re, logging
from typing import *
logger = logging.getLogger(__name__)

class HvacOtomasyonuFrame:
    SENSOR_TIPLERI = ['Oda Sıcaklık Sensörü', 'Kanal Sıcaklık Sensörü', 'Bağıl Nem Sensörü', 'Basınç Sensörü (0-10 bar)', 'CO2 Sensörü', 'Kombine (Sıcaklık+Nem)']
    VANA_TIPLERI = ['2 Yollu Motorlu Vana', '3 Yollu Motorlu Vana', 'Oransal Vana', 'On-Off Vana']
    AKTUATOR_TIPLERI = ['Lineer Aktüatör (0-10 V)', 'Döner Aktüatör (0-10 V)', 'Pnomatik Aktüatör']

    def harici_hvac_otomasyon_hesapla(self, proje: str='HVAC Otomasyonu', A: float=1000.0, kat: int=5, sensor_adet: int=10, vana_adet: int=5, aktuator_adet: int=5, ham_io: int=50, sensor_tipi: str='Oda Sıcaklık Sensörü', vana_tipi: str='2 Yollu Motorlu Vana', aktuator_tipi: str='Lineer Aktüatör (0-10 V)', kontrol_tipi: str='DDC (Doğrudan Dijital)', protokol: str='BACnet') -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve harici otomasyon motorları için doğrudan 
        programatik hesaplama ve sözlük (dict) çıktı API metodu.
        """
        try:
            yedekli_io_nokta = math.ceil(ham_io * 1.1)
            panel_sayisi = max(1, math.ceil(yedekli_io_nokta / 120.0), math.ceil(A / 1000.0))
            sonuc_lines = []
            sonuc_lines.append('HİDRONİK VE HVAC OTOMASYON SİSTEMİ TASARIM DOĞRULAMA RAPORU (ASHRAE / ISO 16484)')
            sonuc_lines.append('=' * 105)
            sonuc_lines.append(f'Proje: {proje} | Alan: {A:.1f} m² | Kat: {kat} | Protokol: {protokol}')
            sonuc_lines.append('-' * 105)
            sonuc_lines.append(f"{'PARAMETRE':<35} {'TASARIM DEĞERİ':<20} {'BİRİM':<15} {'MÜHENDİSLİK AÇIKLAMASI':<35}")
            sonuc_lines.append('-' * 105)
            satirlar = [('Sensör Tipi / Sınıfı', sensor_tipi, '-', 'Endüstriyel Tip Hassas Ölçüm'), ('Saha Sensör Adedi', f'{sensor_adet}', 'adet', 'Mahal bazlı nominal dağılım'), ('Kontrol Vana Tipi', vana_tipi, '-', 'Oransal Karakteristik'), ('Kontrol Vana Adedi', f'{vana_adet}', 'adet', 'Saha hat vanaları'), ('Aktüatör Tipi', aktuator_tipi, '-', 'Modülasyonlu Sürücü'), ('Aktüatör Adedi', f'{aktuator_adet}', 'adet', 'Vana/Damper sürücü adedi'), ('DDC Kontrol Sistemi', kontrol_tipi, '-', 'Merkezi / Dağıtık Mimari'), ('Bina Otomasyon Protokolü', protokol, '-', 'Açık Protokol Entegrasyonu'), ('Net / Tasarım IO Noktası', f'{ham_io} / {yedekli_io_nokta}', 'adet', '%10 Yedekli (Spare) Margin Dahil'), ('Ana DDC Kontrol Panosu', f'{panel_sayisi}', 'adet', 'Yönetici Panel Kapasite Kriteri')]
            for satir in satirlar:
                sonuc_lines.append(f'{satir[0]:<35} {satir[1]:<20} {satir[2]:<15} {satir[3]:<35}')
            sonuc_lines.append('-' * 105)
            sonuc_lines.append('📌 KESİN MÜHENDİSLİK VE DONANIM ÖNERİLERİ')
            sonuc_lines.append(f'  • Saha Sensörleri : {sensor_adet} adet {sensor_tipi}')
            sonuc_lines.append(f'  • Kontrol Vanaları: {vana_adet} adet {vana_tipi}')
            sonuc_lines.append(f'  • Aktüatörler     : {aktuator_adet} adet {aktuator_tipi}')
            sonuc_lines.append(f'  • DDC Panelleri   : {panel_sayisi} adet {kontrol_tipi} mimarisi')
            sonuc_lines.append(f'  • Haberleşme Ağı  : {protokol} tabanlı kesintisiz otomasyon omurgası')
            sonuc_lines.append(f'  • IO Kapasitesi   : {yedekli_io_nokta} nokta (genişletilebilir %10 yedekli yapı)')
            sonuc_lines.append('=' * 105)
            return {'basarili': True, 'proje': proje, 'sensor_sayisi': sensor_adet, 'vana_sayisi': vana_adet, 'aktuator_sayisi': aktuator_adet, 'panel_sayisi': panel_sayisi, 'protokol': protokol, 'yedekli_io': yedekli_io_nokta, 'rapor_metni': '\n'.join(sonuc_lines)}
        except Exception as e:
            logger.error(f'Headless HVAC otomasyonu hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}
