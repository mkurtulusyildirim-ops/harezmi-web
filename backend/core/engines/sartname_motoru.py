# core/engines/sartname_motoru.py
"""
Şartname / standart kontrol motoru.

Kontrol edilen standartlar:
  * TS 7363       — Havalandırma kanal hızları
  * ASHRAE 62.1   — Menfez hız limitleri
  * ASHRAE 170    — Hastane filtre sınıfları
  * SMACNA        — Kanal aspect ratio
  * Yangın Yön.   — Basınçlandırma kanal hızları
  * ASHRAE / ISO 1996 — Mahal tipi NR limitleri (menfez ses)

Her kural: (kod, seviye, mesaj, referans, detay)
  seviye: "HATA" | "UYARI" | "BILGI"
"""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import List, Optional

from core.models.havalandirma import KanalSistemi, HesapSonucu

logger = logging.getLogger(__name__)


# =====================================================================
#  SONUÇ MODELİ
# =====================================================================
@dataclass
class SartnameSonucu:
    kod: str
    seviye: str          # "HATA" | "UYARI" | "BILGI"
    baslik: str
    mesaj: str
    referans: str = ""
    detay: str = ""
    konum: str = ""


@dataclass
class SartnameRaporu:
    sonuclar: List[SartnameSonucu] = field(default_factory=list)

    @property
    def hata_sayisi(self) -> int:
        return sum(1 for s in self.sonuclar if s.seviye == "HATA")

    @property
    def uyari_sayisi(self) -> int:
        return sum(1 for s in self.sonuclar if s.seviye == "UYARI")

    @property
    def bilgi_sayisi(self) -> int:
        return sum(1 for s in self.sonuclar if s.seviye == "BILGI")

    def ekle(self, s: SartnameSonucu):
        self.sonuclar.append(s)

    def ozet(self) -> str:
        if not self.sonuclar:
            return "✅ Tüm kontroller temiz"
        return (f"{self.hata_sayisi} HATA, "
                f"{self.uyari_sayisi} UYARI, "
                f"{self.bilgi_sayisi} BİLGİ")


# =====================================================================
#  MAHAL TİPİ → NR LİMİTLERİ
# =====================================================================
NR_LIMIT = {
    "hastane":     35,
    "sinema":      35,
    "kütüphane":   35,
    "konut":       35,
    "ofis":        40,
    "okul":        40,
    "laboratuvar": 45,
    "restoran":    45,
    "avm":         45,
    "mağaza":      45,
}


# =====================================================================
#  KURALLAR
# =====================================================================
def _kontrol_kanal_hizi(sistem: KanalSistemi, rapor: SartnameRaporu):
    """TS 7363: Ana hat hızı ≤ 8 m/s, dal ≤ 6 m/s (konfor)."""
    for seg in sistem.segmentler:
        v = seg.hesap_hiz or 0
        if v <= 0:
            continue
        dal = seg.dal_kaynagi is not None
        limit = 6.0 if dal else 8.0
        if v > limit:
            rapor.ekle(SartnameSonucu(
                kod="TS7363-KANAL-HIZ",
                seviye="HATA",
                baslik="Kanal hızı sınırı aşıldı",
                mesaj=f"Segment {seg.no}: v = {v:.2f} m/s > {limit} m/s",
                referans="TS 7363 Madde 5.4",
                konum=f"Segment {seg.no}",
                detay="Yüksek hız → ses (NR) ve basınç kaybı problemi. "
                      "Kesiti büyütün veya debiyi düşürün.",
            ))
        elif v > limit * 0.85:
            rapor.ekle(SartnameSonucu(
                kod="TS7363-KANAL-HIZ-YAKIN",
                seviye="UYARI",
                baslik="Kanal hızı sınıra yakın",
                mesaj=f"Segment {seg.no}: v = {v:.2f} m/s (limit {limit} m/s)",
                referans="TS 7363 Madde 5.4",
                konum=f"Segment {seg.no}",
            ))


def _kontrol_menfez_hizi(sistem: KanalSistemi, rapor: SartnameRaporu):
    """ASHRAE 62.1 menfez hız limitleri + mahal tipine göre NR kontrolü."""
    # ---- Hız aralığı ----
    for seg in sistem.segmentler:
        m = seg.menfez
        if not m:
            continue
        v = m.hiz_brut or 0
        if v <= 0:
            continue
        if v < m.v_min:
            rapor.ekle(SartnameSonucu(
                kod="ASHRAE-MENFEZ-DUSUK",
                seviye="UYARI",
                baslik="Menfez hızı çok düşük",
                mesaj=f"Segment {seg.no}: {m.tip} v = {v:.2f} m/s < {m.v_min} m/s",
                referans="ASHRAE 62.1 / Üretici kataloğu",
                konum=f"Menfez (Segment {seg.no})",
                detay="Ölü bölge / düşük hava dağılımı riski. "
                      "Menfez ölçüsünü küçültün veya debiyi artırın.",
            ))
        elif v > m.v_max:
            rapor.ekle(SartnameSonucu(
                kod="ASHRAE-MENFEZ-YUKSEK",
                seviye="HATA",
                baslik="Menfez hızı çok yüksek",
                mesaj=f"Segment {seg.no}: {m.tip} v = {v:.2f} m/s > {m.v_max} m/s",
                referans="ASHRAE 62.1 / Üretici kataloğu",
                konum=f"Menfez (Segment {seg.no})",
                detay="Ses (NR) ve üfleme hissi problemi. "
                      "Daha büyük menfez veya ek menfez kullanın.",
            ))

    # ---- NR limiti (mahal tipine göre) ----
    mahal = (sistem.mahal_tipi or "ofis").lower()
    limit_nr = NR_LIMIT.get(mahal, 40)

    for seg in sistem.segmentler:
        m = seg.menfez
        if not m or not m.katalog_nr:
            continue
        nr = m.katalog_nr
        if nr > limit_nr:
            rapor.ekle(SartnameSonucu(
                kod="NR-ASIMI",
                seviye="UYARI",
                baslik="Menfez ses seviyesi (NR) yüksek",
                mesaj=f"Segment {seg.no}: {m.katalog_kod or m.tip} "
                      f"NR = {nr:.0f} dB > {limit_nr} dB ({mahal})",
                referans="ASHRAE / ISO 1996 — Mahal tipi NR limitleri",
                konum=f"Menfez (Segment {seg.no})",
                detay=f"Mahal tipi '{mahal}' için önerilen üst sınır {limit_nr} dB. "
                      "Daha büyük menfez veya daha düşük debi seçin.",
            ))


def _kontrol_aspect_ratio(sistem: KanalSistemi, rapor: SartnameRaporu):
    """SMACNA: Dikdörtgen kanal aspect ratio ≤ 4:1 (önerilen ≤ 2:1)."""
    for seg in sistem.segmentler:
        ar = seg.aspect_orani
        if ar <= 1:
            continue
        if ar > 4.0:
            rapor.ekle(SartnameSonucu(
                kod="SMACNA-AR-HATA",
                seviye="HATA",
                baslik="Kanal aspect ratio çok yüksek",
                mesaj=f"Segment {seg.no}: {seg.en_mm:.0f}×{seg.boy_mm:.0f} mm "
                      f"(AR = {ar:.1f}:1)",
                referans="SMACNA HVAC Duct Construction Standards",
                konum=f"Segment {seg.no}",
                detay="AR > 4:1 → fazla sac tüketimi + fitting kayıpları artar.",
            ))
        elif ar > 2.5:
            rapor.ekle(SartnameSonucu(
                kod="SMACNA-AR-UYARI",
                seviye="UYARI",
                baslik="Kanal aspect ratio yüksek",
                mesaj=f"Segment {seg.no}: AR = {ar:.1f}:1",
                referans="SMACNA HVAC Duct Construction Standards",
                konum=f"Segment {seg.no}",
                detay="Önerilen ≤ 2:1. Mümkünse kesiti kare'ye yaklaştırın.",
            ))


def _kontrol_esdeger_cap(sistem: KanalSistemi, rapor: SartnameRaporu):
    """De < 150 mm ise tıkanma riski uyarısı."""
    for seg in sistem.segmentler:
        de = seg.de_m
        if 0 < de < 0.15:
            rapor.ekle(SartnameSonucu(
                kod="KANAL-MIN-DE",
                seviye="UYARI",
                baslik="Kanal eşdeğer çapı çok küçük",
                mesaj=f"Segment {seg.no}: De = {de * 1000:.0f} mm",
                referans="İyi mühendislik pratiği",
                konum=f"Segment {seg.no}",
                detay="De < 150 mm → yüksek basınç kaybı, tıkanma riski. "
                      "Mümkünse kesiti büyütün.",
            ))


def _kontrol_filtre_hastane(sistem: KanalSistemi, rapor: SartnameRaporu):
    """ASHRAE 170: Hastane için minimum F7 filtre."""
    mahal = (sistem.mahal_tipi or "").lower()
    proje = (sistem.proje_adi or "").lower()
    hastane = mahal == "hastane" or any(
        k in proje for k in ("hastane", "hospital", "klinik", "sağlık")
    )
    if not hastane:
        return
    cihaz_tipleri = [c.tip for c in sistem.cihazlar]
    has_f7 = any("F7" in t or "F9" in t for t in cihaz_tipleri)
    has_only_g4 = any("G4" in t for t in cihaz_tipleri) and not has_f7
    if has_only_g4:
        rapor.ekle(SartnameSonucu(
            kod="ASHRAE170-FILTRE",
            seviye="HATA",
            baslik="Hastane projesi için filtre sınıfı yetersiz",
            mesaj="Yalnızca G4 (kaba) filtre var, F7 veya F9 gerekli",
            referans="ASHRAE 170 / Sağlık Bakanlığı Enfeksiyon Kılavuzu",
            konum="Global cihazlar",
            detay="Hastane ortamlarında kaba filtre tek başına yetersizdir. "
                  "En az F7 (orta) filtre ekleyin.",
        ))


def _kontrol_damper_filtre_sirasi(sistem: KanalSistemi, rapor: SartnameRaporu):
    """Bilgi: Damper + filtre + serpantin varsa damper önerisi."""
    tip_listesi = [c.tip.lower() for c in sistem.cihazlar]
    has_damper = any("damper" in t for t in tip_listesi)
    has_filter = any("filtre" in t for t in tip_listesi)
    has_coil = any("serpantin" in t for t in tip_listesi)
    if has_filter and has_coil and not has_damper:
        rapor.ekle(SartnameSonucu(
            kod="GENEL-DAMPER",
            seviye="BILGI",
            baslik="Damper önerilir",
            mesaj="Filtre + serpantin var ama damper yok",
            referans="İyi mühendislik pratiği",
            konum="Global",
            detay="Bakım sırasında hava akışını kesmek için damper eklemeniz önerilir.",
        ))


# =====================================================================
#  MOTOR
# =====================================================================
class SartnameMotoru:
    """Kural tabanlı şartname kontrolü."""

    def kontrol(self, sistem: KanalSistemi,
                hesap_sonucu: Optional[HesapSonucu] = None) -> SartnameRaporu:
        rapor = SartnameRaporu()

        _kontrol_kanal_hizi(sistem, rapor)
        _kontrol_menfez_hizi(sistem, rapor)
        _kontrol_aspect_ratio(sistem, rapor)
        _kontrol_esdeger_cap(sistem, rapor)
        _kontrol_filtre_hastane(sistem, rapor)
        _kontrol_damper_filtre_sirasi(sistem, rapor)

        # Hesap motorundan gelen ek uyarılar
        if hesap_sonucu and hesap_sonucu.uyarilar:
            for u in hesap_sonucu.uyarilar:
                rapor.ekle(SartnameSonucu(
                    kod="HESAP-UYARI",
                    seviye="UYARI",
                    baslik="Hesap motoru uyarısı",
                    mesaj=u,
                ))

        return rapor


# =====================================================================
#  RAG ZENGİNLEŞTİRME (opsiyonel)
# =====================================================================
def rag_zenginlestir(rapor: SartnameRaporu,
                      rag_motoru=None) -> SartnameRaporu:
    """Sonuçlara RAG motorundan ilgili standart maddelerini iliştirir."""
    if rag_motoru is None:
        return rapor

    for sonuc in rapor.sonuclar:
        try:
            sorgu = f"{sonuc.baslik}: {sonuc.mesaj}"
            cevap = None
            for method_name in ("sorgu_et", "sorgula", "query",
                                 "ara", "cevapla", "ask"):
                if hasattr(rag_motoru, method_name):
                    cevap = getattr(rag_motoru, method_name)(sorgu)
                    break

            if cevap and isinstance(cevap, str):
                sonuc.detay += f"\n\n📚 İlgili standart metni:\n{cevap[:500]}"
        except Exception as e:
            logger.debug(f"RAG zenginleştirme hatası: {e}")

    return rapor


# =====================================================================
#  KISAYOL
# =====================================================================
def kontrol(sistem: KanalSistemi,
            hesap_sonucu: Optional[HesapSonucu] = None,
            rag_motoru=None) -> SartnameRaporu:
    rapor = SartnameMotoru().kontrol(sistem, hesap_sonucu)
    if rag_motoru:
        rag_zenginlestir(rapor, rag_motoru)
    return rapor