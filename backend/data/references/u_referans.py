# u_referans.py
# -*- coding: utf-8 -*-
"""
Harezmi MEK HVAC - Referans Veri Kütüphanesi (TS 825:2024 Uyumlu)
- Tüm malzeme verileri Ek-E'den alınmıştır (λ, μ, c).
- Yüzey dirençleri Çizelge 2'ye göre düzenlenmiştir.
- 6 iklim bölgesi ve güncel limitler.
"""

# ----------------------------------------------------------------------
# 1. BİLEŞEN TİPLERİ (Yüzey Dirençleri) - TS 825:2024 Çizelge 2
# ----------------------------------------------------------------------
BILESEN_TIPLERI = {
    "1- Dış Duvar (Rsi: 0.13, Rse: 0.04)": (0.13, 0.04, "DIŞ DUVAR"),
    "2- Arkadan Havalandırmalı Dış Duvar (Rsi: 0.13, Rse: 0.08)": (0.13, 0.08, "ARKADAN HAVALANDIRMALI DIŞ DUVAR"),
    "3- Isıtılmayan Hacme Komşu Duvar (Rsi: 0.13, Rse: 0.13)": (0.13, 0.13, "ISITILMAYAN HACME KOMŞU DUVAR"),
    "4- Toprak Temaslı Dış Duvar (Rsi: 0.13, Rse: 0.00)": (0.13, 0.00, "TOPRAK TEMASLI DIŞ DUVAR"),
    "5- Dış Hava ile Temas Eden Çatı/Tavan (Rsi: 0.13, Rse: 0.04)": (0.13, 0.04, "ÇATI / TAVAN (HAVALANDIRILMAYAN)"),
    "6- Havalandırılan Çatı Altı Tavan (Rsi: 0.13, Rse: 0.08)": (0.13, 0.08, "HAVALANDIRILAN ÇATI ALTINDAKİ TAVAN"),
    "7.1- Daireler Arası Tavan (Aşağıdan Yukarı Isı Akışı) (Rsi: 0.10, Rse: 0.10)": (0.10, 0.10, "DAİRELER ARASI TAVAN (AŞAĞIDAN YUKARI)"),
    "7.2- Daireler Arası Döşeme (Yukarıdan Aşağı Isı Akışı) (Rsi: 0.17, Rse: 0.17)": (0.17, 0.17, "DAİRELER ARASI DÖŞEME (YUKARIDAN AŞAĞI)"),
    "8- Isıtılmayan Hacim Üstü Döşeme (Bodrum Tavanı) (Rsi: 0.17, Rse: 0.17)": (0.17, 0.17, "ISITILMAYAN HACİM ÜSTÜ DÖŞEME"),
    "9- Açık Geçit Üzeri Döşeme/Konsol (Rsi: 0.17, Rse: 0.04)": (0.17, 0.04, "AÇIK GEÇİT ÜZERİ DÖŞEME"),
    "10- Toprağa Oturan Taban/Döşeme (Rsi: 0.17, Rse: 0.00)": (0.17, 0.00, "TOPRAĞA OTURAN TABAN/DÖŞEME"),
}

# ----------------------------------------------------------------------
# 2. MALZEME VERİTABANI (TS 825:2024 Ek-E) - (ad, λ, μ, c)
# ----------------------------------------------------------------------
_MALZEME_VERITABANI = {
    # ===== 1. DOĞAL TAŞLAR =====
    "1.1.1": ("Kristal yapılı püskürük ve metamorfik taşlar (mozaik vb.)", 3.5, 10000, 1000),
    "1.1.2": ("Kristal yapılı püskürük ve metamorfik taşlar (mozaik vb.)", 2.3, 225, 1000),
    "1.2": ("Tortul, sedimante taşlar (kum taşı, traverten, konglomeralar vb.)", 2.3, 225, 1000),
    "1.3": ("Gözenekli püskürük taşlar", 0.55, 17.5, 1000),
    "1.4": ("Granit", 2.8, 10000, 1000),
    "1.5": ("Bazalt", 3.5, 10000, 1000),
    "1.6": ("Mermer", 3.5, 10000, 1000),
    "1.7": ("Alçı taşı", 2.3, 225, 1000),
    "1.8": ("Yapay taşlar", 1.3, 45, 1000),
    "1.9": ("Arduvaz", 2.2, 900, 1000),

    # ===== 2. DOĞAL ZEMİNLER =====
    "2.1": ("Kum, kum-çakıl", 2.0, 50, 1040),
    "2.2": ("Kil, alüvyon", 1.5, 50, 2500),

    # ===== 3. DÖKME MALZEMELER =====
    "3.1": ("Kum, çakıl, kırma taş (mıcır)", 0.70, 3, 1000),
    "3.2": ("Bims çakılı (TS 3234)", 0.19, 3, 1000),
    "3.3": ("Yüksek fırın cürufu", 0.13, 3, 1000),
    "3.4": ("Kömür cürufu", 0.23, 3, 1000),
    "3.5.1": ("Gözenekli doğal taş mıcırları", 0.22, 3, 1500),
    "3.5.2": ("Gözenekli doğal taş mıcırları", 0.27, 3, 1500),
    "3.6.1": ("Genleştirilmiş perlit agregası (TS EN 14316-1)", 0.06, 3, 1000),
    "3.6.2": ("Genleştirilmiş perlit agregası (TS EN 14316-1)", 0.16, 3, 1000),
    "3.7": ("Genleştirilmiş mantar parçacıkları", 0.055, 3, 1500),
    "3.8": ("Polistiren, sert köpük parçacıkları", 0.05, 3, 1000),
    "3.9": ("Testere ve planya talaşı", 0.07, 2, 1000),
    "3.10": ("Saman", 0.058, 3, 1000),

    # ===== 4. SIVALAR, ŞAPLAR VE DİĞER HARÇ TABAKALARI =====
    "4.1": ("Kireç harcı, kireç-çimento harcı", 1.0, 25, 1000),
    "4.2": ("Çimento harcı", 1.6, 25, 1000),
    "4.3": ("Alçı harcı, kireçli alçı harcı", 0.7, 10, 1000),
    "4.4": ("Sadece alçı kullanarak (agregasız) yapılmış sıva", 0.51, 10, 1000),
    "4.5": ("Alçı harçlı şap", 1.2, 25, 1000),
    "4.6": ("Çimento harçlı şap", 1.4, 25, 1000),
    "4.7": ("Dökme asfalt kaplama", 0.7, 50000, 1000),
    "4.8.1": ("Anorganik esaslı hafif agregalardan yapılmış sıva harçları", 0.30, 1000, 1000),
    "4.8.2": ("Anorganik esaslı hafif agregalardan yapılmış sıva harçları", 0.35, 1000, 1000),
    "4.8.3": ("Anorganik esaslı hafif agregalardan yapılmış sıva harçları", 0.38, 1000, 1000),
    "4.9.1": ("Genleştirilmiş perlit agregasıyla yapılan sıvalar ve harç tabakaları", 0.14, 1000, 1000),
    "4.9.2": ("Genleştirilmiş perlit agregasıyla yapılan sıvalar ve harç tabakaları", 0.16, 1000, 1000),
    "4.9.3": ("Genleştirilmiş perlit agregasıyla yapılan sıvalar ve harç tabakaları", 0.20, 1000, 1000),
    "4.9.4": ("Genleştirilmiş perlit agregasıyla yapılan sıvalar ve harç tabakaları", 0.24, 1000, 1000),
    "4.9.5": ("Genleştirilmiş perlit agregasıyla yapılan sıvalar ve harç tabakaları", 0.29, 1000, 1000),
    "4.10.1": ("Isıl iletkenlik grubu 070 olan sıvalar", 0.07, 125, 1000),
    "4.10.2": ("Isıl iletkenlik grubu 080 olan sıvalar", 0.08, 125, 1000),
    "4.10.3": ("Isıl iletkenlik grubu 090 olan sıvalar", 0.09, 125, 1000),
    "4.10.4": ("Isıl iletkenlik grubu 100 olan sıvalar", 0.10, 125, 1000),
    "4.11": ("Reçine ile uygulanan sıva", 0.70, 125, 1000),

    # ===== 5. BETON YAPI ELEMANLARI =====
    "5.1.1": ("Normal beton - Donatılı (TS 500)", 2.50, 105, 2000),
    "5.1.2": ("Normal beton - Donatısız", 1.65, 95, 1000),
    "5.2.1.1": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 0.39, 110, 1000),
    "5.2.1.2": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 0.44, 110, 1000),
    "5.2.1.3": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 0.49, 110, 1000),
    "5.2.1.4": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 0.55, 110, 1000),
    "5.2.1.5": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 0.62, 110, 1000),
    "5.2.1.6": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 0.70, 110, 1000),
    "5.2.1.7": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 0.79, 110, 1000),
    "5.2.1.8": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 0.89, 110, 1000),
    "5.2.1.9": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 1.00, 110, 1000),
    "5.2.1.10": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 1.30, 110, 1000),
    "5.2.1.11": ("Gözenekli hafif agregalı beton (kuvars kumu yok)", 1.60, 110, 1000),
    "5.2.2.1": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.10, 110, 1000),
    "5.2.2.2": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.13, 110, 1000),
    "5.2.2.3": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.15, 110, 1000),
    "5.2.2.4": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.19, 110, 1000),
    "5.2.2.5": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.21, 110, 1000),
    "5.2.2.6": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.24, 110, 1000),
    "5.2.2.7": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.27, 110, 1000),
    "5.2.2.8": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.30, 110, 1000),
    "5.2.2.9": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.35, 110, 1000),
    "5.2.2.10": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.42, 110, 1000),
    "5.2.2.11": ("Genleştirilmiş perlit betonu (kuvars kumu yok)", 0.49, 110, 1000),
    "5.3.1.1": ("Gözeneksiz agregalı beton (agregalar arası boşluklu)", 0.81, 6.5, 1000),
    "5.3.1.2": ("Gözeneksiz agregalı beton (agregalar arası boşluklu)", 1.10, 6.5, 1000),
    "5.3.1.3": ("Gözeneksiz agregalı beton (agregalar arası boşluklu)", 1.40, 6.5, 1000),
    "5.3.2.1": ("Gözenekli hafif agregalı beton (kuvars kumu yok, boşluklu)", 0.22, 10, 1000),
    "5.3.2.2": ("Gözenekli hafif agregalı beton (kuvars kumu yok, boşluklu)", 0.26, 10, 1000),
    "5.3.2.3": ("Gözenekli hafif agregalı beton (kuvars kumu yok, boşluklu)", 0.28, 10, 1000),
    "5.3.2.4": ("Gözenekli hafif agregalı beton (kuvars kumu yok, boşluklu)", 0.36, 10, 1000),
    "5.3.2.5": ("Gözenekli hafif agregalı beton (kuvars kumu yok, boşluklu)", 0.46, 10, 1000),
    "5.3.2.6": ("Gözenekli hafif agregalı beton (kuvars kumu yok, boşluklu)", 0.57, 10, 1000),
    "5.3.2.7": ("Gözenekli hafif agregalı beton (kuvars kumu yok, boşluklu)", 0.75, 10, 1000),
    "5.3.2.8": ("Gözenekli hafif agregalı beton (kuvars kumu yok, boşluklu)", 0.92, 10, 1000),
    "5.3.2.9": ("Gözenekli hafif agregalı beton (kuvars kumu yok, boşluklu)", 1.20, 10, 1000),
    "5.3.3.1": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.12, 10, 1000),
    "5.3.3.2": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.13, 10, 1000),
    "5.3.3.3": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.15, 10, 1000),
    "5.3.3.4": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.16, 10, 1000),
    "5.3.3.5": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.18, 10, 1000),
    "5.3.3.6": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.19, 10, 1000),
    "5.3.3.7": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.20, 10, 1000),
    "5.3.3.8": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.22, 10, 1000),
    "5.3.3.9": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.24, 10, 1000),
    "5.3.3.10": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.27, 10, 1000),
    "5.3.3.11": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.32, 10, 1000),
    "5.3.3.12": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.37, 10, 1000),
    "5.3.3.13": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.41, 10, 1000),
    "5.3.3.14": ("Doğal bims betonu (kuvars kumu yok, boşluklu)", 0.47, 10, 1000),
    "5.4.1.1": ("Ahşap testere/planya talaşı betonu", 0.14, 10, 1000),
    "5.4.1.2": ("Ahşap testere/planya talaşı betonu", 0.19, 10, 1000),
    "5.4.1.3": ("Ahşap testere/planya talaşı betonu", 0.25, 10, 1000),
    "5.4.1.4": ("Ahşap testere/planya talaşı betonu", 0.35, 10, 1000),
    "5.4.1.5": ("Ahşap testere/planya talaşı betonu", 0.44, 10, 1000),
    "5.4.2.1": ("Çeltik kapçığı betonu", 0.14, 10, 1000),
    "5.4.2.2": ("Çeltik kapçığı betonu", 0.17, 10, 1000),
    "5.5.1": ("Gazbeton (önyapımlı donatılı) - 300 kg/m³", 0.11, 7.5, 1000),
    "5.5.2": ("Gazbeton (önyapımlı donatılı) - 400 kg/m³", 0.13, 7.5, 1000),
    "5.5.3": ("Gazbeton (önyapımlı donatılı) - 500 kg/m³", 0.15, 7.5, 1000),
    "5.5.4": ("Gazbeton (önyapımlı donatılı) - 600 kg/m³", 0.18, 7.5, 1000),
    "5.5.5": ("Gazbeton (önyapımlı donatılı) - 700 kg/m³", 0.19, 7.5, 1000),
    "5.5.6": ("Gazbeton (önyapımlı donatılı) - 800 kg/m³", 0.21, 7.5, 1000),
    "5.5.7": ("Gazbeton (önyapımlı donatılı) - 900 kg/m³", 0.22, 7.5, 1000),
    "5.5.8": ("Gazbeton (önyapımlı donatılı) - 1000 kg/m³", 0.24, 7.5, 1000),
    "5.5.9": ("Gazbeton (önyapımlı donatılı) - 1100 kg/m³", 0.25, 7.5, 1000),
    "5.5.10": ("Gazbeton (önyapımlı donatılı) - 1200 kg/m³", 0.29, 7.5, 1000),
    "5.5.11": ("Gazbeton (önyapımlı donatılı) - 1300 kg/m³", 0.31, 7.5, 1000),

    # ===== 6. YAPI PLAKALARI VE LEVHALAR (TS 825:2024 Ek-E) =====
    "6.1-800": ("Hafif betondan duvar plakası (800 kg/m³)", 0.29, 7.5, 1000),
    "6.1-900": ("Hafif betondan duvar plakası (900 kg/m³)", 0.32, 7.5, 1000),
    "6.1-1000": ("Hafif betondan duvar plakası (1000 kg/m³)", 0.37, 7.5, 1000),
    "6.1-1200": ("Hafif betondan duvar plakası (1200 kg/m³)", 0.47, 7.5, 1000),
    "6.1-1400": ("Hafif betondan duvar plakası (1400 kg/m³)", 0.58, 7.5, 1000),

    "6.2-750": ("Alçı levha/blok (750 kg/m³)", 0.35, 7.5, 1000),
    "6.2-900": ("Alçı levha/blok (900 kg/m³)", 0.41, 7.5, 1000),
    "6.2-1000": ("Alçı levha/blok (1000 kg/m³)", 0.47, 7.5, 1000),
    "6.2-1200": ("Alçı levha/blok (1200 kg/m³)", 0.58, 7.5, 1000),

    "6.3-600": ("Perlit katkılı alçı levha (600 kg/m³)", 0.29, 7.5, 1000),
    "6.3-750": ("Perlit katkılı alçı levha (750 kg/m³)", 0.35, 7.5, 1000),
    "6.3-900": ("Perlit katkılı alçı levha (900 kg/m³)", 0.41, 7.5, 1000),

    "6.4": ("Alçı karton plaka (TS EN 520)", 0.25, 16.5, 1000),  # μ=8-25 ort.

    # ===== 7. KÂĞİR DUVARLAR =====
    "7.1.1-1800": ("Klinker tuğla duvar (1800 kg/m³)", 0.81, 7.5, 1000),
    "7.1.1-2000": ("Klinker tuğla duvar (2000 kg/m³)", 0.96, 7.5, 1000),
    "7.1.1-2200": ("Klinker tuğla duvar (2200 kg/m³)", 1.20, 7.5, 1000),
    "7.1.1-2400": ("Klinker tuğla duvar (2400 kg/m³)", 1.40, 7.5, 1000),

    "7.1.2-1200": ("Dolu/düşey delikli tuğla duvar (1200 kg/m³)", 0.50, 7.5, 1000),
    "7.1.2-1400": ("Dolu/düşey delikli tuğla duvar (1400 kg/m³)", 0.58, 7.5, 1000),
    "7.1.2-1600": ("Dolu/düşey delikli tuğla duvar (1600 kg/m³)", 0.68, 7.5, 1000),
    "7.1.2-1800": ("Dolu/düşey delikli tuğla duvar (1800 kg/m³)", 0.81, 7.5, 1000),
    "7.1.2-2000": ("Dolu/düşey delikli tuğla duvar (2000 kg/m³)", 0.96, 7.5, 1000),
    "7.1.2-2200": ("Dolu/düşey delikli tuğla duvar (2200 kg/m³)", 1.20, 7.5, 1000),
    "7.1.2-2400": ("Dolu/düşey delikli tuğla duvar (2400 kg/m³)", 1.40, 7.5, 1000),

    "7.1.3.1-550": ("Düşey delikli hafif tuğla - normal harç (550 kg/m³)", 0.22, 7.5, 1000),
    "7.1.3.1-600": ("Düşey delikli hafif tuğla - normal harç (600 kg/m³)", 0.23, 7.5, 1000),
    "7.1.3.1-650": ("Düşey delikli hafif tuğla - normal harç (650 kg/m³)", 0.23, 7.5, 1000),
    "7.1.3.1-700": ("Düşey delikli hafif tuğla - normal harç (700 kg/m³)", 0.24, 7.5, 1000),
    "7.1.3.1-750": ("Düşey delikli hafif tuğla - normal harç (750 kg/m³)", 0.25, 7.5, 1000),
    "7.1.3.1-800": ("Düşey delikli hafif tuğla - normal harç (800 kg/m³)", 0.26, 7.5, 1000),
    "7.1.3.1-850": ("Düşey delikli hafif tuğla - normal harç (850 kg/m³)", 0.26, 7.5, 1000),
    "7.1.3.1-900": ("Düşey delikli hafif tuğla - normal harç (900 kg/m³)", 0.27, 7.5, 1000),
    "7.1.3.1-950": ("Düşey delikli hafif tuğla - normal harç (950 kg/m³)", 0.28, 7.5, 1000),
    "7.1.3.1-1000": ("Düşey delikli hafif tuğla - normal harç (1000 kg/m³)", 0.29, 7.5, 1000),

    "7.1.3.2-550": ("Düşey delikli hafif tuğla - hafif harç (550 kg/m³)", 0.19, 7.5, 1000),
    "7.1.3.2-600": ("Düşey delikli hafif tuğla - hafif harç (600 kg/m³)", 0.20, 7.5, 1000),
    "7.1.3.2-650": ("Düşey delikli hafif tuğla - hafif harç (650 kg/m³)", 0.20, 7.5, 1000),
    "7.1.3.2-700": ("Düşey delikli hafif tuğla - hafif harç (700 kg/m³)", 0.21, 7.5, 1000),
    "7.1.3.2-750": ("Düşey delikli hafif tuğla - hafif harç (750 kg/m³)", 0.22, 7.5, 1000),
    "7.1.3.2-800": ("Düşey delikli hafif tuğla - hafif harç (800 kg/m³)", 0.23, 7.5, 1000),
    "7.1.3.2-850": ("Düşey delikli hafif tuğla - hafif harç (850 kg/m³)", 0.23, 7.5, 1000),
    "7.1.3.2-900": ("Düşey delikli hafif tuğla - hafif harç (900 kg/m³)", 0.24, 7.5, 1000),
    "7.1.3.2-950": ("Düşey delikli hafif tuğla - hafif harç (950 kg/m³)", 0.25, 7.5, 1000),
    "7.1.3.2-1000": ("Düşey delikli hafif tuğla - hafif harç (1000 kg/m³)", 0.26, 7.5, 1000),

    "7.1.4-600": ("Yatay delikli tuğla duvar (600 kg/m³)", 0.33, 7.5, 950),
    "7.1.4-700": ("Yatay delikli tuğla duvar (700 kg/m³)", 0.36, 7.5, 1000),
    "7.1.4-800": ("Yatay delikli tuğla duvar (800 kg/m³)", 0.39, 7.5, 1000),
    "7.1.4-900": ("Yatay delikli tuğla duvar (900 kg/m³)", 0.42, 7.5, 1000),
    "7.1.4-1000": ("Yatay delikli tuğla duvar (1000 kg/m³)", 0.45, 7.5, 1000),

    "7.2-700": ("Kireç kum taşı duvar (700 kg/m³)", 0.35, 7.5, 1000),
    "7.2-800": ("Kireç kum taşı duvar (800 kg/m³)", 0.40, 7.5, 1000),
    "7.2-900": ("Kireç kum taşı duvar (900 kg/m³)", 0.44, 7.5, 1000),
    "7.2-1000": ("Kireç kum taşı duvar (1000 kg/m³)", 0.50, 7.5, 1000),
    "7.2-1200": ("Kireç kum taşı duvar (1200 kg/m³)", 0.56, 7.5, 1000),
    "7.2-1400": ("Kireç kum taşı duvar (1400 kg/m³)", 0.70, 7.5, 1000),
    "7.2-1600": ("Kireç kum taşı duvar (1600 kg/m³)", 0.79, 20, 1000),
    "7.2-1800": ("Kireç kum taşı duvar (1800 kg/m³)", 0.99, 20, 1000),
    "7.2-2000": ("Kireç kum taşı duvar (2000 kg/m³)", 1.10, 20, 1000),
    "7.2-2200": ("Kireç kum taşı duvar (2200 kg/m³)", 1.30, 20, 1000),

    "7.3.1-350": ("Gazbeton blok - hafif harç (350 kg/m³)", 0.11, 7.5, 1000),
    "7.3.1-400": ("Gazbeton blok - hafif harç (400 kg/m³)", 0.13, 7.5, 1000),
    "7.3.1-450": ("Gazbeton blok - hafif harç (450 kg/m³)", 0.15, 7.5, 1000),
    "7.3.1-500": ("Gazbeton blok - hafif harç (500 kg/m³)", 0.16, 7.5, 1000),
    "7.3.1-550": ("Gazbeton blok - hafif harç (550 kg/m³)", 0.18, 7.5, 1000),
    "7.3.1-600": ("Gazbeton blok - hafif harç (600 kg/m³)", 0.19, 7.5, 1000),
    "7.3.1-650": ("Gazbeton blok - hafif harç (650 kg/m³)", 0.21, 7.5, 1000),
    "7.3.1-700": ("Gazbeton blok - hafif harç (700 kg/m³)", 0.22, 7.5, 1000),
    "7.3.1-750": ("Gazbeton blok - hafif harç (750 kg/m³)", 0.24, 7.5, 1000),
    "7.3.1-800": ("Gazbeton blok - hafif harç (800 kg/m³)", 0.25, 7.5, 1000),

    "7.3.2-400": ("Gazbeton blok - normal harç (400 kg/m³)", 0.20, 7.5, 1000),
    "7.3.2-450": ("Gazbeton blok - normal harç (450 kg/m³)", 0.21, 7.5, 1000),
    "7.3.2-500": ("Gazbeton blok - normal harç (500 kg/m³)", 0.22, 7.5, 1000),
    "7.3.2-550": ("Gazbeton blok - normal harç (550 kg/m³)", 0.23, 7.5, 1000),
    "7.3.2-600": ("Gazbeton blok - normal harç (600 kg/m³)", 0.24, 7.5, 1000),
    "7.3.2-650": ("Gazbeton blok - normal harç (650 kg/m³)", 0.25, 7.5, 1000),
    "7.3.2-700": ("Gazbeton blok - normal harç (700 kg/m³)", 0.27, 7.5, 1000),
    "7.3.2-800": ("Gazbeton blok - normal harç (800 kg/m³)", 0.29, 7.5, 1000),

    "7.4.1-450": ("Hafif beton dolu briket/blok (450 kg/m³)", 0.31, 7.5, 1000),
    "7.4.1-500": ("Hafif beton dolu briket/blok (500 kg/m³)", 0.32, 7.5, 1000),
    "7.4.1-550": ("Hafif beton dolu briket/blok (550 kg/m³)", 0.33, 7.5, 1000),
    "7.4.1-600": ("Hafif beton dolu briket/blok (600 kg/m³)", 0.34, 7.5, 1000),
    "7.4.1-650": ("Hafif beton dolu briket/blok (650 kg/m³)", 0.35, 7.5, 1000),
    "7.4.1-700": ("Hafif beton dolu briket/blok (700 kg/m³)", 0.37, 7.5, 1000),
    "7.4.1-800": ("Hafif beton dolu briket/blok (800 kg/m³)", 0.40, 7.5, 1000),
    "7.4.1-900": ("Hafif beton dolu briket/blok (900 kg/m³)", 0.43, 7.5, 1000),
    "7.4.1-1000": ("Hafif beton dolu briket/blok (1000 kg/m³)", 0.46, 7.5, 1000),
    "7.4.1-1200": ("Hafif beton dolu briket/blok (1200 kg/m³)", 0.54, 7.5, 1000),
    "7.4.1-1400": ("Hafif beton dolu briket/blok (1400 kg/m³)", 0.63, 7.5, 1000),
    "7.4.1-1600": ("Hafif beton dolu briket/blok (1600 kg/m³)", 0.74, 12.5, 1000),
    "7.4.1-1800": ("Hafif beton dolu briket/blok (1800 kg/m³)", 0.87, 12.5, 1000),
    "7.4.1-2000": ("Hafif beton dolu briket/blok (2000 kg/m³)", 0.99, 12.5, 1000),

    "7.4.2-450": ("Doğal bims blok (DDB) - dolu (450 kg/m³)", 0.28, 7.5, 1000),
    "7.4.2-500": ("Doğal bims blok (DDB) - dolu (500 kg/m³)", 0.29, 7.5, 1000),
    "7.4.2-550": ("Doğal bims blok (DDB) - dolu (550 kg/m³)", 0.30, 7.5, 1000),
    "7.4.2-600": ("Doğal bims blok (DDB) - dolu (600 kg/m³)", 0.31, 7.5, 1000),
    "7.4.2-650": ("Doğal bims blok (DDB) - dolu (650 kg/m³)", 0.32, 7.5, 1000),
    "7.4.2-700": ("Doğal bims blok (DDB) - dolu (700 kg/m³)", 0.33, 7.5, 1000),
    "7.4.2-800": ("Doğal bims blok (DDB) - dolu (800 kg/m³)", 0.36, 7.5, 1000),
    "7.4.2-900": ("Doğal bims blok (DDB) - dolu (900 kg/m³)", 0.39, 7.5, 1000),
    "7.4.2-1000": ("Doğal bims blok (DDB) - dolu (1000 kg/m³)", 0.42, 7.5, 1000),
    "7.4.2-1200": ("Doğal bims blok (DDB) - dolu (1200 kg/m³)", 0.49, 7.5, 1000),
    "7.4.2-1400": ("Doğal bims blok (DDB) - dolu (1400 kg/m³)", 0.57, 7.5, 1000),
    "7.4.2-1600": ("Doğal bims blok (DDB) - dolu (1600 kg/m³)", 0.62, 12.5, 1000),
    "7.4.2-1800": ("Doğal bims blok (DDB) - dolu (1800 kg/m³)", 0.68, 12.5, 1000),
    "7.4.2-2000": ("Doğal bims blok (DDB) - dolu (2000 kg/m³)", 0.74, 12.5, 1000),

    "7.4.3-450": ("Doğal bims blok - hafif harç (450 kg/m³)", 0.23, 7.5, 1000),
    "7.4.3-500": ("Doğal bims blok - hafif harç (500 kg/m³)", 0.24, 7.5, 1000),
    "7.4.3-550": ("Doğal bims blok - hafif harç (550 kg/m³)", 0.25, 7.5, 1000),
    "7.4.3-600": ("Doğal bims blok - hafif harç (600 kg/m³)", 0.26, 7.5, 1000),
    "7.4.3-650": ("Doğal bims blok - hafif harç (650 kg/m³)", 0.27, 7.5, 1000),
    "7.4.3-700": ("Doğal bims blok - hafif harç (700 kg/m³)", 0.28, 7.5, 1000),
    "7.4.3-800": ("Doğal bims blok - hafif harç (800 kg/m³)", 0.30, 7.5, 1000),
    "7.4.3-900": ("Doğal bims blok - hafif harç (900 kg/m³)", 0.32, 7.5, 1000),
    "7.4.3-1000": ("Doğal bims blok - hafif harç (1000 kg/m³)", 0.35, 7.5, 1000),

    "7.4.4-450": ("Özel yarıklı bims blok (SW) - 450 kg/m³", 0.18, 7.5, 1000),
    "7.4.4-500": ("Özel yarıklı bims blok (SW) - 500 kg/m³", 0.20, 7.5, 1000),
    "7.4.4-550": ("Özel yarıklı bims blok (SW) - 550 kg/m³", 0.21, 7.5, 1000),
    "7.4.4-600": ("Özel yarıklı bims blok (SW) - 600 kg/m³", 0.22, 7.5, 1000),
    "7.4.4-650": ("Özel yarıklı bims blok (SW) - 650 kg/m³", 0.23, 7.5, 1000),
    "7.4.4-700": ("Özel yarıklı bims blok (SW) - 700 kg/m³", 0.25, 7.5, 1000),
    "7.4.4-800": ("Özel yarıklı bims blok (SW) - 800 kg/m³", 0.27, 7.5, 1000),
    "7.4.4-900": ("Özel yarıklı bims blok (SW) - 900 kg/m³", 0.30, 7.5, 1000),
    "7.4.4-1000": ("Özel yarıklı bims blok (SW) - 1000 kg/m³", 0.32, 7.5, 1000),

    "7.4.5-450": ("Özel yarıklı bims blok - hafif harç (450 kg/m³)", 0.16, 7.5, 1000),
    "7.4.5-500": ("Özel yarıklı bims blok - hafif harç (500 kg/m³)", 0.17, 7.5, 1000),
    "7.4.5-550": ("Özel yarıklı bims blok - hafif harç (550 kg/m³)", 0.18, 7.5, 1000),
    "7.4.5-600": ("Özel yarıklı bims blok - hafif harç (600 kg/m³)", 0.19, 7.5, 1000),
    "7.4.5-650": ("Özel yarıklı bims blok - hafif harç (650 kg/m³)", 0.20, 7.5, 1000),
    "7.4.5-700": ("Özel yarıklı bims blok - hafif harç (700 kg/m³)", 0.21, 7.5, 1000),
    "7.4.5-800": ("Özel yarıklı bims blok - hafif harç (800 kg/m³)", 0.23, 7.5, 1000),
    "7.4.5-900": ("Özel yarıklı bims blok - hafif harç (900 kg/m³)", 0.26, 7.5, 1000),
    "7.4.5-1000": ("Özel yarıklı bims blok - hafif harç (1000 kg/m³)", 0.29, 7.5, 1000),

    "7.4.6-450": ("Perlit beton blok - dolu (450 kg/m³)", 0.16, 7.5, 1000),
    "7.4.6-500": ("Perlit beton blok - dolu (500 kg/m³)", 0.17, 7.5, 1000),
    "7.4.6-550": ("Perlit beton blok - dolu (550 kg/m³)", 0.18, 7.5, 1000),
    "7.4.6-600": ("Perlit beton blok - dolu (600 kg/m³)", 0.19, 7.5, 1000),
    "7.4.6-650": ("Perlit beton blok - dolu (650 kg/m³)", 0.20, 7.5, 1000),
    "7.4.6-700": ("Perlit beton blok - dolu (700 kg/m³)", 0.21, 7.5, 1000),
    "7.4.6-800": ("Perlit beton blok - dolu (800 kg/m³)", 0.23, 7.5, 1000),
    "7.4.6-900": ("Perlit beton blok - dolu (900 kg/m³)", 0.26, 7.5, 1000),
    "7.4.6-1000": ("Perlit beton blok - dolu (1000 kg/m³)", 0.29, 7.5, 1000),

    # 7.5 Boşluklu bloklar
    "7.5.1.1-450": ("Hafif beton boşluklu blok (BDB) - 450 kg/m³", 0.28, 7.5, 1000),
    "7.5.1.1-500": ("Hafif beton boşluklu blok (BDB) - 500 kg/m³", 0.29, 7.5, 1000),
    "7.5.1.1-550": ("Hafif beton boşluklu blok (BDB) - 550 kg/m³", 0.31, 7.5, 1000),
    "7.5.1.1-650": ("Hafif beton boşluklu blok (BDB) - 650 kg/m³", 0.34, 7.5, 1000),
    "7.5.1.1-700": ("Hafif beton boşluklu blok (BDB) - 700 kg/m³", 0.36, 7.5, 1000),
    "7.5.1.1-800": ("Hafif beton boşluklu blok (BDB) - 800 kg/m³", 0.41, 7.5, 1000),
    "7.5.1.1-900": ("Hafif beton boşluklu blok (BDB) - 900 kg/m³", 0.46, 7.5, 1000),
    "7.5.1.1-1000": ("Hafif beton boşluklu blok (BDB) - 1000 kg/m³", 0.52, 7.5, 1000),
    "7.5.1.1-1400": ("Hafif beton boşluklu blok (BDB) - 1400 kg/m³", 0.60, 7.5, 1000),
    "7.5.1.1-1600": ("Hafif beton boşluklu blok (BDB) - 1600 kg/m³", 0.72, 7.5, 1000),

    "7.5.1.2-450": ("Hafif beton boşluklu blok - hafif harç (450 kg/m³)", 0.23, 7.5, 1000),
    "7.5.1.2-500": ("Hafif beton boşluklu blok - hafif harç (500 kg/m³)", 0.25, 7.5, 1000),
    "7.5.1.2-550": ("Hafif beton boşluklu blok - hafif harç (550 kg/m³)", 0.27, 7.5, 1000),
    "7.5.1.2-600": ("Hafif beton boşluklu blok - hafif harç (600 kg/m³)", 0.28, 7.5, 1000),
    "7.5.1.2-650": ("Hafif beton boşluklu blok - hafif harç (650 kg/m³)", 0.30, 7.5, 1000),
    "7.5.1.2-700": ("Hafif beton boşluklu blok - hafif harç (700 kg/m³)", 0.32, 7.5, 1000),
    "7.5.1.2-800": ("Hafif beton boşluklu blok - hafif harç (800 kg/m³)", 0.36, 7.5, 1000),
    "7.5.1.2-900": ("Hafif beton boşluklu blok - hafif harç (900 kg/m³)", 0.40, 7.5, 1000),
    "7.5.1.2-1000": ("Hafif beton boşluklu blok - hafif harç (1000 kg/m³)", 0.52, 7.5, 1000),
    "7.5.1.2-1200": ("Hafif beton boşluklu blok - hafif harç (1200 kg/m³)", 0.60, 7.5, 1000),
    "7.5.1.2-1400": ("Hafif beton boşluklu blok - hafif harç (1400 kg/m³)", 0.72, 7.5, 1000),
    "7.5.1.2-1600": ("Hafif beton boşluklu blok - hafif harç (1600 kg/m³)", 0.75, 7.5, 1000),

    "7.5.2.1": ("Normal beton boşluklu blok (2-4 sıra, <1800 kg/m³)", 0.92, 25, 1000),
    "7.5.2.2": ("Normal beton boşluklu blok (2-3 sıra, =300/365mm, <1800 kg/m³)", 1.30, 25, 1000),

    "7.6.1": ("Doğal taş duvar (ρ<1600 kg/m³)", 0.81, 15, 1000),
    "7.6.2": ("Doğal taş duvar (1600<ρ<2000 kg/m³)", 1.16, 15, 1000),
    "7.6.3": ("Doğal taş duvar (2000<ρ<2600 kg/m³)", 1.74, 15, 1000),
    "7.6.4": ("Doğal taş duvar (ρ>2600 kg/m³)", 2.56, 15, 1000),

    # ===== 8. AHŞAP VE AHŞAP MAMULLERİ =====
    "8.1.1": ("İğne yapraklı ağaç", 0.13, 40, 1700),
    "8.1.2": ("Kayın, meşe, dişbudak", 0.20, 40, 1255),
    "8.2.1": ("Kontrplâk / kontrtabla", 0.13, 225, 1500),    # 50-400 ort.
    "8.2.2.1": ("Yatık yongalı levha", 0.13, 75, 1500),
    "8.2.2.2": ("Dik yongalı levha", 0.17, 75, 1500),
    "8.2.3.1-600": ("Sert/orta sert odun lifi levha (600 kg/m³)", 0.13, 70, 1700),
    "8.2.3.1-800": ("Sert/orta sert odun lifi levha (800 kg/m³)", 0.15, 70, 1700),
    "8.2.3.1-1000": ("Sert/orta sert odun lifi levha (1000 kg/m³)", 0.17, 70, 1700),
    "8.2.3.2-200": ("Hafif odun lifi levha (<200 kg/m³)", 0.046, 5, 1600),
    "8.2.3.2-300": ("Hafif odun lifi levha (<300 kg/m³)", 0.058, 5, 1600),

    # ===== 9. KAPLAMALAR =====
    "9.1.1": ("Linolyum", 0.17, 900, 1400),
    "9.1.2": ("Mantarlı linolyum", 0.08, 10000, 1500),
    "9.1.3": ("Sentetik kaplama (PVC)", 0.23, 10000, 1400),
    "9.1.4": ("Halı vb. kaplama", 0.06, 1000, 1000),   # μ tahmini
    "9.2.1": ("Mastik asfalt kaplama >7mm", 0.70, 50000, 1000),
    "9.2.2.1.1": ("Bitümlü karton", 0.19, 2000, 1000),
    "9.2.2.1.2": ("Cam tülü armatürlü bitümlü pestil", 0.19, 14000, 1000),
    "9.2.2.1.3": ("0,01 mm Alüminyum folyolu bitümlü pestil", 0.19, 100000, 1000),
    "9.2.2.1.4": ("Cam tülü armatürlü polimer bitümlü membran", 0.19, 14000, 1000),
    "9.2.2.1.5": ("Polimer bitümlü su yalıtım örtüsü", 0.19, 20000, 1000),
    "9.2.3.1": ("Polietilen folyo", 0.19, 80000, 1000),
    "9.2.3.2": ("PVC örtü", 0.19, 42000, 900),
    "9.2.3.3": ("PIB polyisobütilen örtü", 0.26, 300000, 1100),
    "9.2.3.4": ("ECB etilen kopolimer örtü", 0.19, 80000, 1000),
    "9.2.3.5": ("EPDM etilen propilen kauçuk örtü", 0.30, 100000, 1000),

    # ===== 10. ISI YALITIM MALZEMELERİ =====
    # 10.1 Mineral yün (cam yünü, taş yünü) - TS EN 13162
    "10.1-035": ("Mineral yün - gr.035", 0.035, 1, 1030),
    "10.1-040": ("Mineral yün - gr.040", 0.040, 1, 1030),
    "10.1-045": ("Mineral yün - gr.045", 0.045, 1, 1030),
    "10.1-050": ("Mineral yün - gr.050", 0.050, 1, 1030),
    "10.1-055": ("Mineral yün - gr.055", 0.055, 1, 1030),

    # 10.2 EPS - TS EN 13163
    "10.2-035": ("EPS - gr.035", 0.035, 60, 1450),
    "10.2-040": ("EPS - gr.040", 0.040, 60, 1450),
    "10.2-045": ("EPS - gr.045", 0.045, 60, 1450),
    "10.2-050": ("EPS - gr.050", 0.050, 60, 1450),

    # 10.3 XPS - TS EN 13164
    "10.3.1-030": ("XPS - gr.030 (standart)", 0.030, 150, 1450),
    "10.3.1-035": ("XPS - gr.035 (standart)", 0.035, 150, 1450),
    "10.3.1-040": ("XPS - gr.040 (standart)", 0.040, 150, 1450),
    "10.3.1-045": ("XPS - gr.045 (standart)", 0.045, 150, 1450),
    "10.3.2-030": ("XPS - gr.030 (su yalıtım dışı)", 0.030, 150, 1450),
    "10.3.2-035": ("XPS - gr.035 (su yalıtım dışı)", 0.035, 150, 1450),
    "10.3.2-040": ("XPS - gr.040 (su yalıtım dışı)", 0.040, 150, 1450),
    "10.3.2-045": ("XPS - gr.045 (su yalıtım dışı)", 0.045, 150, 1450),

    # 10.4 PUR - TS EN 13165
    "10.4-025": ("Poliüretan sert köpük - gr.025", 0.025, 60, 1400),
    "10.4-030": ("Poliüretan sert köpük - gr.030", 0.030, 60, 1400),
    "10.4-035": ("Poliüretan sert köpük - gr.035", 0.035, 60, 1400),
    "10.4-040": ("Poliüretan sert köpük - gr.040", 0.040, 60, 1400),

    # 10.5 PF - TS EN 13166
    "10.5-030": ("Fenolik sert köpük - gr.030", 0.030, 50, 1400),
    "10.5-035": ("Fenolik sert köpük - gr.035", 0.035, 50, 1400),
    "10.5-040": ("Fenolik sert köpük - gr.040", 0.040, 50, 1400),
    "10.5-045": ("Fenolik sert köpük - gr.045", 0.045, 50, 1400),
    "10.5-050": ("Fenolik sert köpük - gr.050", 0.050, 50, 1400),
    "10.5-055": ("Fenolik sert köpük - gr.055", 0.055, 50, 1400),

    # 10.6 Cam köpüğü - TS EN 13167
    "10.6.1-045": ("Cam köpüğü - gr.045", 0.045, 1500, 1000),
    "10.6.1-050": ("Cam köpüğü - gr.050", 0.050, 1500, 1000),
    "10.6.1-055": ("Cam köpüğü - gr.055", 0.055, 1500, 1000),
    "10.6.2-045": ("Cam köpüğü (su yalıtım dışı) - gr.045", 0.045, 1500, 1000),
    "10.6.2-050": ("Cam köpüğü (su yalıtım dışı) - gr.050", 0.050, 1500, 1000),
    "10.6.2-055": ("Cam köpüğü (su yalıtım dışı) - gr.055", 0.055, 1500, 1000),

    # 10.7 Ahşap yünü - TS EN 13168
    "10.7-060": ("Ahşap yünü levha - gr.060", 0.060, 5, 1000),
    "10.7-065": ("Ahşap yünü levha - gr.065", 0.065, 5, 1000),
    "10.7-070": ("Ahşap yünü levha - gr.070", 0.070, 5, 1000),
    "10.7-080": ("Ahşap yünü levha - gr.080", 0.080, 5, 1000),
    "10.7-090": ("Ahşap yünü levha - gr.090", 0.090, 5, 1000),
    "10.7-100": ("Ahşap yünü levha - gr.100", 0.100, 5, 1000),

    # 10.8 Perlit levha - TS EN 13169
    "10.8-045": ("Perlit levha - gr.045", 0.045, 5, 900),
    "10.8-050": ("Perlit levha - gr.050", 0.050, 5, 900),
    "10.8-055": ("Perlit levha - gr.055", 0.055, 5, 900),
    "10.8-060": ("Perlit levha - gr.060", 0.060, 5, 900),
    "10.8-065": ("Perlit levha - gr.065", 0.065, 5, 900),
    "10.8-070": ("Perlit levha - gr.070", 0.070, 5, 900),

    # 10.9 Mantar - TS EN 13170
    "10.9-045": ("Genleştirilmiş mantar - gr.045", 0.045, 7.5, 1560),
    "10.9-050": ("Genleştirilmiş mantar - gr.050", 0.050, 7.5, 1560),
    "10.9-055": ("Genleştirilmiş mantar - gr.055", 0.055, 7.5, 1560),

    # 10.10 Ahşap lif - TS EN 13171
    "10.10-035": ("Ahşap lifli levha - gr.035", 0.035, 4, 2000),
    "10.10-040": ("Ahşap lifli levha - gr.040", 0.040, 4, 2000),
    "10.10-045": ("Ahşap lifli levha - gr.045", 0.045, 4, 2000),
    "10.10-050": ("Ahşap lifli levha - gr.050", 0.050, 4, 2000),
    "10.10-055": ("Ahşap lifli levha - gr.055", 0.055, 4, 2000),
    "10.10-060": ("Ahşap lifli levha - gr.060", 0.060, 4, 2000),

    # 10.11 Polietilen köpük - TS EN 16069
    "10.11-045": ("Polietilen köpük - gr.045", 0.045, 100, 2300),
    "10.11-050": ("Polietilen köpük - gr.050", 0.050, 100, 2300),
    "10.11-055": ("Polietilen köpük - gr.055", 0.055, 100, 2300),
    "10.11-060": ("Polietilen köpük - gr.060", 0.060, 100, 2300),
    "10.11-065": ("Polietilen köpük - gr.065", 0.065, 100, 2300),
    "10.11-070": ("Polietilen köpük - gr.070", 0.070, 100, 2300),

    # 10.12 Yerinde imal edilmiş köpükler
    "10.12.1-025": ("Püskürtme PUR/PIR - gr.025", 0.025, 60, 1400),
    "10.12.1-030": ("Püskürtme PUR/PIR - gr.030", 0.030, 60, 1400),
    "10.12.1-035": ("Püskürtme PUR/PIR - gr.035", 0.035, 60, 1400),
    "10.12.1-040": ("Püskürtme PUR/PIR - gr.040", 0.040, 60, 1400),
    "10.12.1-045": ("Püskürtme PUR/PIR - gr.045", 0.045, 60, 1400),

    "10.12.2-045": ("Dökme perlit - gr.045", 0.045, 2, 900),
    "10.12.2-050": ("Dökme perlit - gr.050", 0.050, 2, 900),
    "10.12.2-055": ("Dökme perlit - gr.055", 0.055, 2, 900),
    "10.12.2-060": ("Dökme perlit - gr.060", 0.060, 2, 900),
    "10.12.2-065": ("Dökme perlit - gr.065", 0.065, 2, 900),

    "10.12.3-065": ("Dökme vermikülit - gr.065", 0.065, 5, 900),
    "10.12.3-070": ("Dökme vermikülit - gr.070", 0.070, 5, 900),
    "10.12.3-075": ("Dökme vermikülit - gr.075", 0.075, 5, 900),
    "10.12.3-080": ("Dökme vermikülit - gr.080", 0.080, 5, 900),
    "10.12.3-085": ("Dökme vermikülit - gr.085", 0.085, 5, 900),
    "10.12.3-090": ("Dökme vermikülit - gr.090", 0.090, 5, 900),
    "10.12.3-095": ("Dökme vermikülit - gr.095", 0.095, 5, 900),
    "10.12.3-100": ("Dökme vermikülit - gr.100", 0.100, 5, 900),

    "10.12.4-095": ("Dökme genleştirilmiş kil - gr.095", 0.095, 5, 1000),
    "10.12.4-100": ("Dökme genleştirilmiş kil - gr.100", 0.100, 5, 1000),
    "10.12.4-120": ("Dökme genleştirilmiş kil - gr.120", 0.120, 5, 1000),
    "10.12.4-140": ("Dökme genleştirilmiş kil - gr.140", 0.140, 5, 1000),

    "10.12.5-035": ("Gevşek dolgulu mineral yün - gr.035", 0.035, 1, 1030),
    "10.12.5-040": ("Gevşek dolgulu mineral yün - gr.040", 0.040, 1, 1030),
    "10.12.5-045": ("Gevşek dolgulu mineral yün - gr.045", 0.045, 1, 1030),
    "10.12.5-050": ("Gevşek dolgulu mineral yün - gr.050", 0.050, 1, 1030),
    "10.12.5-055": ("Gevşek dolgulu mineral yün - gr.055", 0.055, 1, 1030),

    # 10.13 Isı yalıtım sıvaları
    "10.13-060": ("Isı yalıtım sıvası - gr.060", 0.060, 12.5, 1000),
    "10.13-070": ("Isı yalıtım sıvası - gr.070", 0.070, 12.5, 1000),
    "10.13-080": ("Isı yalıtım sıvası - gr.080", 0.080, 12.5, 1000),
    "10.13-090": ("Isı yalıtım sıvası - gr.090", 0.090, 12.5, 1000),
    "10.13-100": ("Isı yalıtım sıvası - gr.100", 0.100, 12.5, 1000),
}

# ----------------------------------------------------------------------
# 3. ŞEHİR VERİTABANI (Aynen korundu)
# ----------------------------------------------------------------------
_SEHIR_VERITABANI = {
    "ADANA": {"td": 0.0, "ruzgar": "R", "bolge": "1", "yaz_kt": 38.0, "yaz_yt": 26.0},
    "ADIYAMAN": {"td": -9.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 38.0, "yaz_yt": 22.0},
    "AFYON": {"td": -12.0, "ruzgar": "R", "bolge": "", "yaz_kt": 34.0, "yaz_yt": 21.0},
    "AĞRI": {"td": -24.0, "ruzgar": "R", "bolge": "4", "yaz_kt": 34.0, "yaz_yt": 25.0},
    "AKSARAY": {"td": -15.0, "ruzgar": "N", "bolge": "3", "yaz_kt": 34.0, "yaz_yt": 20.0},
    "AMASYA": {"td": -12.0, "ruzgar": "N", "bolge": "3", "yaz_kt": 31.0, "yaz_yt": 21.0},
    "ANKARA": {"td": -12.0, "ruzgar": "N", "bolge": "3", "yaz_kt": 35.0, "yaz_yt": 21.0},
    "ANTALYA": {"td": 3.0, "ruzgar": "N", "bolge": "1", "yaz_kt": 39.0, "yaz_yt": 28.0},
    "ARDAHAN": {"td": -21.0, "ruzgar": "N", "bolge": "4", "yaz_kt": 27.0, "yaz_yt": 18.0},
    "ARTVİN": {"td": -9.0, "ruzgar": "N", "bolge": "3", "yaz_kt": 30.0, "yaz_yt": 26.0},
    "AYDIN": {"td": -3.0, "ruzgar": "N", "bolge": "1", "yaz_kt": 39.0, "yaz_yt": 26.0},
    "BALIKESİR": {"td": -3.0, "ruzgar": "N", "bolge": "2", "yaz_kt": 38.0, "yaz_yt": 27.0},
    "BANDIRMA": {"td": -6.0, "ruzgar": "N", "bolge": "", "yaz_kt": 34.0, "yaz_yt": 25.0},
    "BARTIN": {"td": -3.0, "ruzgar": "N", "bolge": "2", "yaz_kt": 31.0, "yaz_yt": 21.0},
    "BATMAN": {"td": -9.0, "ruzgar": "N", "bolge": "2", "yaz_kt": 40.0, "yaz_yt": 23.0},
    "BAYBURT": {"td": -15.0, "ruzgar": "N", "bolge": "4", "yaz_kt": 33.0, "yaz_yt": 23.0},
    "BİLECİK": {"td": -9.0, "ruzgar": "N", "bolge": "3", "yaz_kt": 34.0, "yaz_yt": 23.0},
    "BİNGÖL": {"td": -18.0, "ruzgar": "N", "bolge": "4", "yaz_kt": 33.0, "yaz_yt": 21.0},
    "BİTLİS": {"td": -15.0, "ruzgar": "N", "bolge": "4", "yaz_kt": 34.0, "yaz_yt": 22.0},
    "BOLU": {"td": -15.0, "ruzgar": "N", "bolge": "3", "yaz_kt": 34.0, "yaz_yt": 24.0},
    "BURDUR": {"td": -9.0, "ruzgar": "N", "bolge": "3", "yaz_kt": 36.0, "yaz_yt": 21.0},
    "BURSA": {"td": -6.0, "ruzgar": "N", "bolge": "2", "yaz_kt": 37.0, "yaz_yt": 25.0},
    "ÇANAKKALE": {"td": -3.0, "ruzgar": "N", "bolge": "2", "yaz_kt": 34.0, "yaz_yt": 25.0},
    "ÇANKIRI": {"td": -15.0, "ruzgar": "N", "bolge": "4", "yaz_kt": 34.0, "yaz_yt": 26.0},
    "ÇORUM": {"td": -15.0, "ruzgar": "N", "bolge": "3", "yaz_kt": 29.0, "yaz_yt": 19.0},
    "DENİZLİ": {"td": -6.0, "ruzgar": "N", "bolge": "2", "yaz_kt": 38.0, "yaz_yt": 24.0},
    "DİYARBAKIR": {"td": -9.0, "ruzgar": "N", "bolge": "2", "yaz_kt": 42.0, "yaz_yt": 23.0},
    "DÜZCE": {"td": -9.0, "ruzgar": "N", "bolge": "2", "yaz_kt": None, "yaz_yt": None},
    "EDİRNE": {"td": -9.0, "ruzgar": "N", "bolge": "2", "yaz_kt": 36.0, "yaz_yt": 25.0},
    "ELAZIĞ": {"td": -12.0, "ruzgar": "N", "bolge": "3", "yaz_kt": 38.0, "yaz_yt": 21.0},
    "ERZİNCAN": {"td": -18.0, "ruzgar": "N", "bolge": "4", "yaz_kt": 36.0, "yaz_yt": 22.0},
    "ERZURUM": {"td": -21.0, "ruzgar": "N", "bolge": "4", "yaz_kt": 31.0, "yaz_yt": 23.0},
    "ESKİŞEHİR": {"td": -12.0, "ruzgar": "N", "bolge": "3", "yaz_kt": 34.0, "yaz_yt": 24.0},
    "GAZİANTEP": {"td": -9.0, "ruzgar": "N", "bolge": "2", "yaz_kt": 39.0, "yaz_yt": 23.0},
    "GİRESUN": {"td": -3.0, "ruzgar": "N", "bolge": "2", "yaz_kt": 29.0, "yaz_yt": 25.0},
    "GÜMÜŞHANE": {"td": -12.0, "ruzgar": "N", "bolge": "4", "yaz_kt": 33.0, "yaz_yt": 23.0},
    "HAKKARİ": {"td": -24.0, "ruzgar": "R", "bolge": "4", "yaz_kt": 34.0, "yaz_yt": 20.0},
    "HATAY (ANTAKYA)": {"td": 0.0, "ruzgar": "R", "bolge": "", "yaz_kt": 37.0, "yaz_yt": 28.0},
    "HATAY(İSKENDERUN)": {"td": 3.0, "ruzgar": "R", "bolge": "", "yaz_kt": 37.0, "yaz_yt": 29.0},
    "IĞDIR": {"td": -18.0, "ruzgar": "R", "bolge": "4", "yaz_kt": 36.0, "yaz_yt": 25.0},
    "ISPARTA": {"td": -9.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 34.0, "yaz_yt": 21.0},
    "İÇEL(TARSUS)": {"td": 0.0, "ruzgar": "R", "bolge": "", "yaz_kt": 36.0, "yaz_yt": 28.0},
    "İSTANBUL": {"td": -3.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 33.0, "yaz_yt": 24.0},
    "İZMİR": {"td": 0.0, "ruzgar": "R", "bolge": "1", "yaz_kt": 37.0, "yaz_yt": 25.0},
    "KAHRAMANMARAŞ": {"td": -9.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 36.0, "yaz_yt": 22.0},
    "KARABÜK": {"td": -12.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 32.0, "yaz_yt": 25.0},
    "KARAMAN": {"td": -12.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 34.0, "yaz_yt": 21.0},
    "KARS": {"td": -27.0, "ruzgar": "R", "bolge": "4", "yaz_kt": 30.0, "yaz_yt": 20.0},
    "KASTAMONU": {"td": -12.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 34.0, "yaz_yt": 22.0},
    "KAYSERİ": {"td": -15.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 36.0, "yaz_yt": 23.0},
    "KIRIKKALE": {"td": -12.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 35.0, "yaz_yt": 21.0},
    "KIRKLARELİ": {"td": -9.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 35.0, "yaz_yt": 25.0},
    "KIRŞEHİR": {"td": -12.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 35.0, "yaz_yt": 21.0},
    "KİLİS": {"td": -6.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 39.0, "yaz_yt": 23.0},
    "KOCAELİ (İZMIT)": {"td": -3.0, "ruzgar": "R", "bolge": "", "yaz_kt": 36.0, "yaz_yt": 25.0},
    "KONYA": {"td": -12.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 34.0, "yaz_yt": 22.0},
    "KÜTAHYA": {"td": -12.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 33.0, "yaz_yt": 21.0},
    "MALATYA": {"td": -12.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 38.0, "yaz_yt": 21.0},
    "MANİSA": {"td": -3.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 40.0, "yaz_yt": 26.0},
    "MARDİN": {"td": -6.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 38.0, "yaz_yt": 23.0},
    "MERSİN": {"td": 3.0, "ruzgar": "R", "bolge": "1", "yaz_kt": 35.0, "yaz_yt": 29.0},
    "MUĞLA": {"td": -3.0, "ruzgar": "R", "bolge": "1", "yaz_kt": 37.0, "yaz_yt": 22.0},
    "MUŞ": {"td": -18.0, "ruzgar": "R", "bolge": "4", "yaz_kt": 32.0, "yaz_yt": 20.0},
    "NEVŞEHİR": {"td": -15.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 28.0, "yaz_yt": 17.0},
    "NİĞDE": {"td": -15.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 34.0, "yaz_yt": 20.0},
    "ORDU": {"td": -3.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 30.0, "yaz_yt": 22.0},
    "OSMANİYE": {"td": -3.0, "ruzgar": "R", "bolge": "1", "yaz_kt": 37.0, "yaz_yt": 26.0},
    "RİZE": {"td": -3.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 30.0, "yaz_yt": 26.0},
    "SAKARYA (ADAPAZARI)": {"td": -3.0, "ruzgar": "R", "bolge": "", "yaz_kt": 35.0, "yaz_yt": 25.0},
    "SAMSUN": {"td": -3.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 32.0, "yaz_yt": 25.0},
    "SİİRT": {"td": -9.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 40.0, "yaz_yt": 23.0},
    "SİNOP": {"td": -3.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 30.0, "yaz_yt": 25.0},
    "SİVAS": {"td": -18.0, "ruzgar": "R", "bolge": "4", "yaz_kt": 33.0, "yaz_yt": 20.0},
    "ŞANLIURFA": {"td": -6.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 43.0, "yaz_yt": 24.0},
    "ŞIRNAK": {"td": -6.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 34.0, "yaz_yt": 20.0},
    "TEKİRDAĞ": {"td": -6.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 33.0, "yaz_yt": 25.0},
    "TOKAT": {"td": -15.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 29.0, "yaz_yt": 20.0},
    "TRABZON": {"td": -3.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 31.0, "yaz_yt": 25.0},
    "TUNCELİ": {"td": -18.0, "ruzgar": "R", "bolge": "4", "yaz_kt": 37.0, "yaz_yt": 22.0},
    "UŞAK": {"td": -9.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 35.0, "yaz_yt": 22.0},
    "VAN": {"td": -15.0, "ruzgar": "R", "bolge": "4", "yaz_kt": 33.0, "yaz_yt": 21.0},
    "YALOVA": {"td": -3.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 33.0, "yaz_yt": 24.0},
    "YOZGAT": {"td": -15.0, "ruzgar": "R", "bolge": "3", "yaz_kt": 32.0, "yaz_yt": 20.0},
    "ZONGULDAK": {"td": -3.0, "ruzgar": "R", "bolge": "2", "yaz_kt": 32.0, "yaz_yt": 25.0},
}

# ----------------------------------------------------------------------
# 4. STANDART LİMİTLER (TS 825:2024 - 6 Bölge)
# ----------------------------------------------------------------------
TS825_LIMITLER = {
    1: {"duvar": 0.70, "cati": 0.45, "taban": 0.60},
    2: {"duvar": 0.60, "cati": 0.40, "taban": 0.50},
    3: {"duvar": 0.50, "cati": 0.35, "taban": 0.45},
    4: {"duvar": 0.45, "cati": 0.30, "taban": 0.40},
    5: {"duvar": 0.40, "cati": 0.28, "taban": 0.35},
    6: {"duvar": 0.35, "cati": 0.25, "taban": 0.30}
}

ASHRAE_90_1_LIMITS = {
    1: (0.70, 0.35, 2.80, 0.40),
    2: (0.60, 0.30, 2.60, 0.35),
    3: (0.50, 0.25, 2.40, 0.30),
    4: (0.45, 0.22, 2.20, 0.25),
    5: (0.40, 0.20, 2.00, 0.20),
    6: (0.35, 0.18, 1.80, 0.15)
}

# ----------------------------------------------------------------------
# 5. FONKSİYONLAR
# ----------------------------------------------------------------------
def malzeme_listesini_getir():
    """Mevcut tüm malzeme kodlarının listesini döndürür."""
    return list(_MALZEME_VERITABANI.keys())

def malzeme_bilgisi_ara(kod):
    """
    Malzeme bilgisini (ad, λ, μ, c) döndürür.
    μ = su buharı difüzyon direnç faktörü
    c = özgül ısı (J/kgK)
    """
    veri = _MALZEME_VERITABANI.get(kod)
    if not veri:
        return None
    return veri

def sehirleri_getir():
    return list(_SEHIR_VERITABANI.keys())

def bolge_getir(sehir):
    """TS 825:2024 uyumlu bölge numarası (1-6) döndürür."""
    sehir_ust = sehir.strip().upper()
    veri = _SEHIR_VERITABANI.get(sehir_ust, {})
    bolge = veri.get("bolge", "2")
    if bolge == "":
        td = veri.get("td", -3)
        if td <= -20:
            return 6
        elif td <= -15:
            return 5
        else:
            return 2
    try:
        return int(bolge)
    except:
        return 2

def td_getir(sehir):
    sehir_ust = sehir.strip().upper()
    return _SEHIR_VERITABANI.get(sehir_ust, {}).get("td", -3.0)

def ts825_limit_getir(bolge, tip="duvar"):
    return TS825_LIMITLER.get(bolge, {}).get(tip, 0.70)

def ruzgar_getir(sehir):
    sehir_ust = sehir.strip().upper()
    return _SEHIR_VERITABANI.get(sehir_ust, {}).get("ruzgar", "")

def yaz_kt_getir(sehir):
    sehir_ust = sehir.strip().upper()
    val = _SEHIR_VERITABANI.get(sehir_ust, {}).get("yaz_kt")
    return val if val is not None else 35.0

def yaz_yt_getir(sehir):
    sehir_ust = sehir.strip().upper()
    val = _SEHIR_VERITABANI.get(sehir_ust, {}).get("yaz_yt")
    return val if val is not None else 24.0

# ----------------------------------------------------------------------
# 6. EK VERİ GRUPLARI (Korundu)
# ----------------------------------------------------------------------
SIZDIRGANLIK_DEGERLERI = {
    "●Pencere veya Kapı Sızdırganlık Değerini Seçiniz…": 0.0,
    "●Ağaç ve Plastik Tek Pencere": 3.0,
    "●Ağaç ve Plastik Muntabık Pencere": 2.5,
    "●Ağaç ve Plastik Sızdırmaz Tek ve Çift Camlı Pencere": 2.0,
    "●Metal Tek Pencere": 1.5,
    "●Metal Muntabık Pencere": 1.5,
    "●Metal Sızdırmaz Tek ve Çift Camlı Pencere": 1.2,
    "●İç Kapı (Sızdırmazlığı Olmayan Eşiksiz)": 40,
    "●İç Kapı (Sızdırmaz Eşikli)": 15,
    "●Dış Kapılar, Pencere Gibi Hesaplanır": 0.0,
}

BINA_DURUM_DEGERLERI = {
    "●Yapı Durumunu Seçiniz…": {"N": 0.0, "R": 0.0, "ruzgar_hizi": "0"},
    "●Korunmuş Durum (Sıra Ev)": {"N": 0.28, "R": 0.48, "ruzgar_hizi": "4/6"},
    "●Serbest Durum (Sıra Ev)": {"N": 0.48, "R": 0.7, "ruzgar_hizi": "6/8"},
    "●Olağanüstü Serbest Durum (Sıra Ev)": {"N": 0.7, "R": 0.95, "ruzgar_hizi": "8/10"},
    "●Korunmuş Durum (Tek Ev)": {"N": 0.39, "R": 0.67, "ruzgar_hizi": "4/6"},
    "●Serbest Durum (Tek Ev)": {"N": 0.67, "R": 0.97, "ruzgar_hizi": "6/8"},
    "●Olağanüstü Serbest Durum (Tek Ev)": {"N": 0.97, "R": 1.31, "ruzgar_hizi": "8/10"},
}

HAVA_DEGISIM_DEGERLERI = {
    "●Hacimdeki Kapı ve Pencere Durumunu Seçiniz…": 0.0,
    "●Dışarıya Açılan Pencere ve Dışkapı Yok": 0.75,
    "●Pencere ve Kapılar Bir Duvarda": 1.0,
    "●Pencere ve Kapılar İki Duvarda": 1.5,
    "●Pencere ve Kapılar 3 veya 4 Duvarda": 2.0,
    "●Mağazalar": 2.0,
}