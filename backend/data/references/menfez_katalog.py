# data/references/menfez_katalog.py
"""
Menfez ürün kataloğu — firma bazlı.

Kaynaklar (yaklaşık değerler):
  * AFS (Air Flow Systems) — TR üretici kataloğu
  * Systemair — İsveç/Türkiye
  * Trox — Almanya
  * Lindab — İsveç

Değerler:
  * net_alan_m2 : efektif (serbest) geçiş alanı (brüt değil)
  * zeta        : basınç kayıp katsayısı (brüt hıza göre)
  * nr_db       : ses basıncı seviyesi (dB, NR) — referans debi/ses gücünde
  * q_min/q_max : önerilen debi aralığı (m³/h)

ÖNEMLİ: Bu değerler referans amaçlıdır. Kesin seçim için üretici kataloğu
        ve seçim yazılımı (AFS Select, Systemair CADvent, Trox EasyProd) kullanın.
        Kullanıcı bu dosyayı düzenleyerek kendi fiyat/ses verilerini girebilir.
"""

from typing import Dict, List, Optional


# =====================================================================
#  FİRMA BAZLI MENFEZ KATALOĞU
# =====================================================================
# Yapı: firma → tip_anahtar → ürün listesi
# tip_anahtar: UI'daki MENFEZ_TIPLERI ile eşleşir (kısaltılmış)
# =====================================================================

MENFEZ_KATALOG: Dict[str, Dict[str, List[Dict]]] = {

    # ================================================================
    #  AFS — Türkiye üreticisi, standart ürün gamı
    # ================================================================
    "AFS": {
        "Tek Sıra Kanatlı Menfez": [
            # kod, en_mm, boy_mm, net_alan_m2, zeta, nr_db, q_min, q_max
            {"kod": "MTS-100x100", "en": 100, "boy": 100, "net_alan": 0.0060, "zeta": 1.2, "nr": 20, "q_min": 30, "q_max": 90},
            {"kod": "MTS-150x100", "en": 150, "boy": 100, "net_alan": 0.0090, "zeta": 1.2, "nr": 21, "q_min": 45, "q_max": 130},
            {"kod": "MTS-150x150", "en": 150, "boy": 150, "net_alan": 0.0135, "zeta": 1.2, "nr": 22, "q_min": 60, "q_max": 180},
            {"kod": "MTS-200x100", "en": 200, "boy": 100, "net_alan": 0.0120, "zeta": 1.2, "nr": 22, "q_min": 60, "q_max": 180},
            {"kod": "MTS-200x150", "en": 200, "boy": 150, "net_alan": 0.0180, "zeta": 1.2, "nr": 23, "q_min": 90, "q_max": 250},
            {"kod": "MTS-200x200", "en": 200, "boy": 200, "net_alan": 0.0240, "zeta": 1.2, "nr": 24, "q_min": 120, "q_max": 340},
            {"kod": "MTS-250x150", "en": 250, "boy": 150, "net_alan": 0.0225, "zeta": 1.2, "nr": 24, "q_min": 110, "q_max": 320},
            {"kod": "MTS-250x200", "en": 250, "boy": 200, "net_alan": 0.0300, "zeta": 1.2, "nr": 25, "q_min": 150, "q_max": 420},
            {"kod": "MTS-250x250", "en": 250, "boy": 250, "net_alan": 0.0375, "zeta": 1.2, "nr": 26, "q_min": 190, "q_max": 530},
            {"kod": "MTS-300x150", "en": 300, "boy": 150, "net_alan": 0.0270, "zeta": 1.2, "nr": 25, "q_min": 135, "q_max": 380},
            {"kod": "MTS-300x200", "en": 300, "boy": 200, "net_alan": 0.0360, "zeta": 1.2, "nr": 26, "q_min": 180, "q_max": 500},
            {"kod": "MTS-300x250", "en": 300, "boy": 250, "net_alan": 0.0450, "zeta": 1.2, "nr": 27, "q_min": 225, "q_max": 630},
            {"kod": "MTS-300x300", "en": 300, "boy": 300, "net_alan": 0.0540, "zeta": 1.2, "nr": 28, "q_min": 270, "q_max": 760},
            {"kod": "MTS-400x200", "en": 400, "boy": 200, "net_alan": 0.0480, "zeta": 1.2, "nr": 27, "q_min": 240, "q_max": 670},
            {"kod": "MTS-400x300", "en": 400, "boy": 300, "net_alan": 0.0720, "zeta": 1.2, "nr": 29, "q_min": 360, "q_max": 1000},
            {"kod": "MTS-500x300", "en": 500, "boy": 300, "net_alan": 0.0900, "zeta": 1.2, "nr": 30, "q_min": 450, "q_max": 1260},
            {"kod": "MTS-600x300", "en": 600, "boy": 300, "net_alan": 0.1080, "zeta": 1.2, "nr": 31, "q_min": 540, "q_max": 1500},
            {"kod": "MTS-600x400", "en": 600, "boy": 400, "net_alan": 0.1440, "zeta": 1.2, "nr": 32, "q_min": 720, "q_max": 2000},
        ],
        "Çift Sıra Kanatlı Menfez": [
            {"kod": "MCS-200x150", "en": 200, "boy": 150, "net_alan": 0.0168, "zeta": 1.8, "nr": 25, "q_min": 90, "q_max": 250},
            {"kod": "MCS-250x200", "en": 250, "boy": 200, "net_alan": 0.0280, "zeta": 1.8, "nr": 26, "q_min": 150, "q_max": 420},
            {"kod": "MCS-300x200", "en": 300, "boy": 200, "net_alan": 0.0336, "zeta": 1.8, "nr": 27, "q_min": 180, "q_max": 500},
            {"kod": "MCS-300x300", "en": 300, "boy": 300, "net_alan": 0.0504, "zeta": 1.8, "nr": 29, "q_min": 270, "q_max": 760},
            {"kod": "MCS-400x300", "en": 400, "boy": 300, "net_alan": 0.0672, "zeta": 1.8, "nr": 30, "q_min": 360, "q_max": 1000},
            {"kod": "MCS-500x300", "en": 500, "boy": 300, "net_alan": 0.0840, "zeta": 1.8, "nr": 31, "q_min": 450, "q_max": 1260},
            {"kod": "MCS-600x400", "en": 600, "boy": 400, "net_alan": 0.1344, "zeta": 1.8, "nr": 33, "q_min": 720, "q_max": 2000},
        ],
        "Anemostat (Dairesel)": [
            {"kod": "AND-100", "cap": 100, "net_alan": 0.0043, "zeta": 0.8, "nr": 22, "q_min": 30, "q_max": 90},
            {"kod": "AND-150", "cap": 150, "net_alan": 0.0097, "zeta": 0.8, "nr": 23, "q_min": 70, "q_max": 200},
            {"kod": "AND-200", "cap": 200, "net_alan": 0.0173, "zeta": 0.8, "nr": 25, "q_min": 120, "q_max": 340},
            {"kod": "AND-250", "cap": 250, "net_alan": 0.0270, "zeta": 0.8, "nr": 27, "q_min": 190, "q_max": 530},
            {"kod": "AND-315", "cap": 315, "net_alan": 0.0429, "zeta": 0.8, "nr": 29, "q_min": 300, "q_max": 850},
            {"kod": "AND-400", "cap": 400, "net_alan": 0.0691, "zeta": 0.8, "nr": 32, "q_min": 480, "q_max": 1350},
        ],
    },

    # ================================================================
    #  SYSTEMAIR — İsveç/Türkiye
    # ================================================================
    "Systemair": {
        "Tek Sıra Kanatlı Menfez": [
            {"kod": "STD-200-100", "en": 200, "boy": 100, "net_alan": 0.0118, "zeta": 1.15, "nr": 21, "q_min": 55, "q_max": 175},
            {"kod": "STD-250-150", "en": 250, "boy": 150, "net_alan": 0.0221, "zeta": 1.15, "nr": 23, "q_min": 105, "q_max": 315},
            {"kod": "STD-300-200", "en": 300, "boy": 200, "net_alan": 0.0354, "zeta": 1.15, "nr": 25, "q_min": 175, "q_max": 490},
            {"kod": "STD-400-200", "en": 400, "boy": 200, "net_alan": 0.0472, "zeta": 1.15, "nr": 26, "q_min": 235, "q_max": 660},
            {"kod": "STD-500-300", "en": 500, "boy": 300, "net_alan": 0.0885, "zeta": 1.15, "nr": 29, "q_min": 440, "q_max": 1240},
            {"kod": "STD-600-300", "en": 600, "boy": 300, "net_alan": 0.1062, "zeta": 1.15, "nr": 30, "q_min": 530, "q_max": 1490},
        ],
        "Çift Sıra Kanatlı Menfez": [
            {"kod": "DDS-300-200", "en": 300, "boy": 200, "net_alan": 0.0330, "zeta": 1.75, "nr": 26, "q_min": 175, "q_max": 490},
            {"kod": "DDS-400-300", "en": 400, "boy": 300, "net_alan": 0.0660, "zeta": 1.75, "nr": 29, "q_min": 355, "q_max": 985},
            {"kod": "DDS-500-300", "en": 500, "boy": 300, "net_alan": 0.0825, "zeta": 1.75, "nr": 30, "q_min": 440, "q_max": 1240},
        ],
        "Lineer Menfez": [
            {"kod": "LIN-600-50", "en": 600, "boy": 50, "net_alan": 0.0240, "zeta": 1.5, "nr": 24, "q_min": 100, "q_max": 300},
            {"kod": "LIN-1000-50", "en": 1000, "boy": 50, "net_alan": 0.0400, "zeta": 1.5, "nr": 26, "q_min": 170, "q_max": 490},
            {"kod": "LIN-1000-100", "en": 1000, "boy": 100, "net_alan": 0.0800, "zeta": 1.5, "nr": 29, "q_min": 340, "q_max": 970},
            {"kod": "LIN-1500-100", "en": 1500, "boy": 100, "net_alan": 0.1200, "zeta": 1.5, "nr": 31, "q_min": 510, "q_max": 1480},
        ],
    },

    # ================================================================
    #  TROX — Almanya (yüksek kalite, sessiz)
    # ================================================================
    "Trox": {
        "Tek Sıra Kanatlı Menfez": [
            {"kod": "TROX-ALG-300-150", "en": 300, "boy": 150, "net_alan": 0.0288, "zeta": 1.10, "nr": 22, "q_min": 130, "q_max": 380},
            {"kod": "TROX-ALG-400-200", "en": 400, "boy": 200, "net_alan": 0.0512, "zeta": 1.10, "nr": 24, "q_min": 240, "q_max": 670},
            {"kod": "TROX-ALG-500-300", "en": 500, "boy": 300, "net_alan": 0.0960, "zeta": 1.10, "nr": 27, "q_min": 450, "q_max": 1270},
        ],
        "Anemostat (Dairesel)": [
            {"kod": "TROX-ADL-160", "cap": 160, "net_alan": 0.0110, "zeta": 0.75, "nr": 21, "q_min": 70, "q_max": 200},
            {"kod": "TROX-ADL-250", "cap": 250, "net_alan": 0.0270, "zeta": 0.75, "nr": 25, "q_min": 190, "q_max": 540},
            {"kod": "TROX-ADL-315", "cap": 315, "net_alan": 0.0428, "zeta": 0.75, "nr": 27, "q_min": 300, "q_max": 850},
            {"kod": "TROX-ADL-400", "cap": 400, "net_alan": 0.0691, "zeta": 0.75, "nr": 30, "q_min": 480, "q_max": 1360},
        ],
        "Döner Menfez (Swirl)": [
            {"kod": "TROX-RFD-200", "cap": 200, "net_alan": 0.0157, "zeta": 2.0, "nr": 24, "q_min": 110, "q_max": 320},
            {"kod": "TROX-RFD-315", "cap": 315, "net_alan": 0.0389, "zeta": 2.0, "nr": 28, "q_min": 270, "q_max": 780},
        ],
    },

    # ================================================================
    #  LINDAB — İsveç (uygun fiyat, standart gam)
    # ================================================================
    "Lindab": {
        "Tek Sıra Kanatlı Menfez": [
            {"kod": "LDB-Supply-200-100", "en": 200, "boy": 100, "net_alan": 0.0115, "zeta": 1.25, "nr": 22, "q_min": 55, "q_max": 170},
            {"kod": "LDB-Supply-300-200", "en": 300, "boy": 200, "net_alan": 0.0345, "zeta": 1.25, "nr": 26, "q_min": 170, "q_max": 480},
            {"kod": "LDB-Supply-400-300", "en": 400, "boy": 300, "net_alan": 0.0690, "zeta": 1.25, "nr": 29, "q_min": 345, "q_max": 970},
        ],
        "Anemostat (Dairesel)": [
            {"kod": "LDB-Circ-100", "cap": 100, "net_alan": 0.0041, "zeta": 0.85, "nr": 21, "q_min": 28, "q_max": 85},
            {"kod": "LDB-Circ-200", "cap": 200, "net_alan": 0.0166, "zeta": 0.85, "nr": 25, "q_min": 115, "q_max": 330},
            {"kod": "LDB-Circ-315", "cap": 315, "net_alan": 0.0413, "zeta": 0.85, "nr": 29, "q_min": 285, "q_max": 820},
        ],
    },
}


# =====================================================================
#  FİRMA LİSTESİ
# =====================================================================
from contextvars import ContextVar
PROJE_KATALOGU=ContextVar('mek_project_grille_catalogue',default=None)
def aktif_katalog():
    value=PROJE_KATALOGU.get()
    return MENFEZ_KATALOG if value is None else value

def firmalar() -> List[str]:
    """Kataloğa sahip firma isimleri."""
    return list(aktif_katalog().keys())


# =====================================================================
#  TİP LİSTESİ (firma bazlı)
# =====================================================================
def firma_tipleri(firma: str) -> List[str]:
    """Belirli firmanın sunduğu menfez tipleri."""
    return list(aktif_katalog().get(firma, {}).keys())


# =====================================================================
#  ÜRÜN ARAMA
# =====================================================================
def urun_ara(firma: str, tip: str) -> List[Dict]:
    """Belirli firma + tip için ürün listesi."""
    return aktif_katalog().get(firma, {}).get(tip, [])


def urun_bul(firma: str, tip: str, kod: str) -> Optional[Dict]:
    """Ürün kodundan tam kayıt."""
    for u in urun_ara(firma, tip):
        if u["kod"] == kod:
            return u
    return None


def tum_urunler(firma: str) -> List[Dict]:
    """Firmanın tüm ürünleri (tip bilgisi eklenmiş)."""
    sonuc = []
    for tip, urunler in aktif_katalog().get(firma, {}).items():
        for u in urunler:
            kopya = dict(u)
            kopya["tip"] = tip
            kopya["firma"] = firma
            sonuc.append(kopya)
    return sonuc


# =====================================================================
#  YAKIN ÜRÜN ÖNERİSİ (ölçüye göre)
# =====================================================================
def yakin_urun_oner(firma: str, tip: str,
                     hedef_en: float, hedef_boy: float) -> Optional[Dict]:
    """
    Verilen ölçüye en yakın ürünü döner (dikdörtgen için).
    Manhattan mesafesi kullanılır.
    """
    urunler = urun_ara(firma, tip)
    if not urunler:
        return None

    en_yakin = None
    en_mesafe = float('inf')
    for u in urunler:
        if "en" not in u or "boy" not in u:
            continue
        d = abs(u["en"] - hedef_en) + abs(u["boy"] - hedef_boy)
        if d < en_mesafe:
            en_mesafe = d
            en_yakin = u
    return en_yakin


def yakin_urun_oner_yuvarlak(firma: str, tip: str,
                              hedef_cap: float) -> Optional[Dict]:
    """Yuvarlak için en yakın çap."""
    urunler = urun_ara(firma, tip)
    yuvarlaklar = [u for u in urunler if "cap" in u]
    if not yuvarlaklar:
        return None
    return min(yuvarlaklar, key=lambda u: abs(u["cap"] - hedef_cap))


# =====================================================================
#  SES SEVİYESİ DEĞERLENDİRME
# =====================================================================
def nr_degerlendir(nr_db: float, mahal_tipi: str = "ofis") -> str:
    """
    NR değerini mahal tipine göre değerlendirir.
    ASHRAE / ISO 1996 referanslarına dayalı basit sınıflandırma.
    """
    limitler = {
        "hastane":      {"ideal": 30, "kabul": 35},
        "ofis":         {"ideal": 35, "kabul": 40},
        "konut":        {"ideal": 30, "kabul": 35},
        "okul":         {"ideal": 35, "kabul": 40},
        "restoran":     {"ideal": 45, "kabul": 50},
        "avm":          {"ideal": 40, "kabul": 45},
        "sinema":       {"ideal": 30, "kabul": 35},
        "laboratuvar":  {"ideal": 40, "kabul": 45},
    }
    lim = limitler.get(mahal_tipi.lower(), {"ideal": 40, "kabul": 45})

    if nr_db <= lim["ideal"]:
        return "🟢 İdeal"
    if nr_db <= lim["kabul"]:
        return "🟡 Kabul edilebilir"
    return "🔴 Yüksek (ses problemi)"


# =====================================================================
#  ÖZET
# =====================================================================
def ozet() -> str:
    satirlar = ["Menfez Kataloğu 2.0:"]
    for firma, tipler in aktif_katalog().items():
        n = sum(len(u) for u in tipler.values())
        satirlar.append(f"  • {firma:<12}: {n} ürün ({len(tipler)} tip)")
    return "\n".join(satirlar)


# =====================================================================
#  TEST
# =====================================================================
if __name__ == "__main__":
    print(ozet())
    print()
    print("AFS Tek Sıra ürün sayısı:",
          len(urun_ara("AFS", "Tek Sıra Kanatlı Menfez")))
    print("300×200 için yakın ürün:",
          yakin_urun_oner("AFS", "Tek Sıra Kanatlı Menfez", 300, 200))
    print("NR=32 değerlendirme (ofis):",
          nr_degerlendir(32, "ofis"))