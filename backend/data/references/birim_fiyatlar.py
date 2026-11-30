# data/references/birim_fiyatlar.py
"""
Birim fiyat kataloğu (2025 referans — TL).

Kullanıcı bu dosyayı düzenleyerek kendi fiyatlarını girebilir.
Anahtar eşleştirmesi "contains" mantığıyla yapılır (kısmi eşleşme).
"""

# Kanal — m² başına (sac kalınlığına göre)
KANAL_FIYAT_M2 = {
    "0.5": 480.0,
    "0.6": 560.0,
    "0.8": 720.0,
    "1.0": 950.0,
    "1.2": 1200.0,
}

# Fitting — adet başına
FITTING_FIYAT = {
    "Dirsek 90° (R/D=1)":    850.0,
    "Dirsek 90° (R/D=1.5)":  950.0,
    "Dirsek 90° (R/D=0.5)":  780.0,
    "Dirsek 45° (R/D=1)":    620.0,
    "T-Bağlantı (geçiş)":   1100.0,
    "T-Bağlantı (dal)":     1300.0,
    "Redüksiyon (D1/D2=2)":  750.0,
    "Difüzör (genişleme)":   900.0,
    "Damper (açık)":        1400.0,
    "Susturucu":            2400.0,
    "Dönüş (U-dönüş)":      1800.0,
}

# Menfez — adet başına (tip bazlı başlangıç)
MENFEZ_FIYAT = {
    "Tek Sıra Kanatlı Menfez":  650.0,
    "Çift Sıra Kanatlı Menfez": 950.0,
    "Anemostat (Dairesel)":    1200.0,
    "Lineer Menfez":            850.0,
    "Döner Menfez (Swirl)":    1100.0,
    "Dikdörtgen Menfez":        550.0,
    "Yarık Menfez (Slot)":      720.0,
}

# Fleks kanal — metre başına (çapa göre)
FLEKS_FIYAT_M = {
    "Alüminyum Fleks": 120.0,
    "İzoleli Fleks":   180.0,
    "Yarı Sert Fleks": 150.0,
    "PVC Esnek":        95.0,
}

# Cihaz — adet başına
CIHAZ_FIYAT = {
    "Difüzör (menfez)":    1500.0,
    "Izgara (menfez)":     1100.0,
    "Filtre G4 (kaba)":    2400.0,
    "Filtre F7 (orta)":    4200.0,
    "Filtre F9 (ince)":    6800.0,
    "Soğutma Serpantini": 25000.0,
    "Isıtma Serpantini":  18000.0,
    "Sessiz Vana":         1800.0,
    "Ses Susturucu (1m)":  2400.0,
    "Klima Santrali (iç)": 45000.0,
}