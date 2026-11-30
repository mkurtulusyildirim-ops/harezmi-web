# services/acoustic_calculator.py
import math

class AcousticCalculator:
    def __init__(self):
        self.standart_kanal_susturucu_kaybi = 1.5  # dB/m

    def fan_gurultu_seviyesi(self, fan_gucu_kw, basinc_pa, debi_m3h, tip="Radyal"):
        """Fan gürültü seviyesi (dBA) yaklaşık hesabı."""
        # Basit ampirik formül (genel)
        guc_dB = 10 * math.log10(fan_gucu_kw * 1000)  # Watt'a çevir
        # Fan tipine göre düzeltme
        if tip == "Radyal":
            offset = 85
        elif tip == "Aksiyel":
            offset = 80
        else:
            offset = 90
        Lw = offset + 10 * math.log10(debi_m3h / 1000) + 10 * math.log10(basinc_pa / 100)
        return round(Lw, 1)

    def nc_degeri(self, gurultu_seviyesi_dba):
        """dBA -> NC yaklaşımı (genel kabul)"""
        return round(gurultu_seviyesi_dba - 5, 1)

    def kanal_susturucu_ihtiyaci(self, mevcut_gurultu, hedef_gurultu, susturucu_tipi="Genel"):
        """Gerekli susturucu uzunluğu veya tipi önerisi."""
        fark = mevcut_gurultu - hedef_gurultu
        if fark <= 0:
            return "Susturucu gerekmiyor."
        elif fark <= 10:
            return f"L = {fark / self.standart_kanal_susturucu_kaybi:.1f} m standart susturucu."
        else:
            return f"Yüksek kayıplı susturucu veya {fark / self.standart_kanal_susturucu_kaybi:.1f} m standart susturucu."