# Masaüstü uygulamasının arayüzden bağımsız hesaplarından aktarılmıştır.
from __future__ import annotations
import math, re, logging
from typing import *
logger = logging.getLogger(__name__)
BORU_MALZEMELERI = {'Siyah Çelik Boru (Dikişli/Dikişsiz)': {'epsilon': 0.15}, 'Bakır Boru (Pürüzsüz/Hassas)': {'epsilon': 0.0015}, 'PEX-B / PEX-A (Oksijen Bariyerli)': {'epsilon': 0.007}, 'PP-R / PP-RCT (Fiber Takviyeli)': {'epsilon': 0.007}}

class SirkulasyonPompasiFrame:
    DN_IC_CAP: Dict[str, float] = {'DN15 (1/2")': 13.6, 'DN20 (3/4")': 21.7, 'DN25 (1")': 27.2, 'DN32 (1 1/4")': 35.9, 'DN40 (1 1/2")': 41.8, 'DN50 (2")': 53.0, 'DN65 (2 1/2")': 68.9, 'DN80 (3")': 80.9, 'DN100 (4")': 102.5}

    def harici_sirkulasyon_pompasi_hesapla(self, etiket: str='A Blok Radyatör Isıtma Pompası', tip: str='Radyatör Isıtma Devresi', Q_kw: float=25.0, dt: float=20.0, harici_basinc_kullan: bool=False, dis_basinc_mss: float=0.0, dn_secilen: str='DN25 (1")', malzeme: str='Siyah Çelik Boru (Dikişli/Dikişsiz)', les_m: float=60.0, verim_yuzde: float=65.0, emniyet_yuzde: float=15.0, kontrol_vana_payi: float=3.0) -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve harici otomasyon motorları için doğrudan 
        programatik hesaplama ve sözlük (dict) çıktı API metodu.
        """
        try:
            if dt <= 0 or verim_yuzde <= 0:
                raise ValueError('Sıcaklık farkı (ΔT) ve verim sıfırdan büyük olmalıdır.')
            verim_oran = verim_yuzde / 100.0
            emniyet_marj = emniyet_yuzde / 100.0
            debi_m3h = Q_kw / (1.163 * dt)
            if harici_basinc_kullan:
                net_basinc_mss = dis_basinc_mss + kontrol_vana_payi
            else:
                ic_cap_mm = self.DN_IC_CAP.get(dn_secilen, 27.2)
                ic_cap_m = ic_cap_mm / 1000.0
                kesit_alan = math.pi * ic_cap_m ** 2 / 4.0
                hiz_ms = debi_m3h / (3600.0 * kesit_alan)
                nu = 3.6e-07 if 'Isıtma' in tip or 'Boyler' in tip else 1e-06
                reynolds = hiz_ms * ic_cap_m / nu if nu > 0 else 0
                epsilon_m = BORU_MALZEMELERI.get(malzeme, {'epsilon': 0.15})['epsilon'] / 1000.0
                if reynolds < 2300:
                    lambda_f = 64.0 / reynolds if reynolds > 0 else 0
                else:
                    try:
                        terim = (epsilon_m / (3.7 * ic_cap_m)) ** 1.11 + 6.9 / reynolds
                        lambda_f = 1.0 / (-1.8 * math.log10(terim)) ** 2
                    except Exception:
                        lambda_f = 0.02
                g = 9.81
                boru_surtunme_kaybi_m = lambda_f * (les_m / ic_cap_m) * (hiz_ms ** 2 / (2 * g))
                zeta_toplam = 8.5
                yerel_kayip_m = zeta_toplam * (hiz_ms ** 2 / (2 * g))
                net_basinc_mss = boru_surtunme_kaybi_m + yerel_kayip_m + kontrol_vana_payi
            emniyetli_basinc_mss = net_basinc_mss * (1 + emniyet_marj)
            p_mil_kw = debi_m3h * emniyetli_basinc_mss / (367.0 * verim_oran)
            p_motor_kw = p_mil_kw * 1.15
            sonuc = {'basarili': True, 'etiket': etiket, 'tip': tip, 'q_kw': Q_kw, 'dt': dt, 'debi_m3h': round(debi_m3h, 3), 'basinc_mss': round(emniyetli_basinc_mss, 2), 'motor_gucu_kw': round(p_motor_kw, 3)}
            return sonuc
        except Exception as e:
            logger.error(f'Headless sirkülasyon pompası hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}
