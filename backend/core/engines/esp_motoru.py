# core/engines/esp_motoru.py
"""
ESP (External Static Pressure) — Kritik hat algoritması.

Konsept
-------
Kritik hat = kökten (fan çıkışı) her menfeze giden yollar arasında
en yüksek toplam basınç kaybına sahip olan yol.

ESP = kritik hat segment kayıpları + kritik hat üzerindeki ekipmanlar
      + ORTAK ekipmanlar (filtre, serpantin — her yolu besler)

İki mod
-------
1. Lineer zincir (varsayılan): Segmentlerin `baslangic_dugumu` /
   `bitis_dugumu` boşsa → sıralı tek hat kabul edilir.
   Kritik hat = tüm segmentler.

2. Grafik modu: Her segmentte düğüm id'leri varsa → gerçek ağaç
   kurulur, DFS ile en uzun yol bulunur.

Kullanım
--------
>>> from core.engines.esp_motoru import ESPMotoru
>>> esp = ESPMotoru().hesapla(sistem, hesap_sonucu)
>>> esp.esp_pa
215.4
>>> esp.kritik_hat_segmentler
[0, 1, 3]   # segment index'leri (0-based)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional, Set

from core.models.havalandirma import (
    KanalSistemi,
    KanalSegmenti,
    HesapSonucu,
)

logger = logging.getLogger(__name__)


# =====================================================================
#  SEGMENT KAYIP YARDIMCISI
# =====================================================================
def _segment_toplam_kayip(seg: KanalSegmenti) -> float:
    """Segment toplam kaybı = sürtünme + fitting + menfez + fleks."""
    dp = seg.deltaP_surt + seg.deltaP_fit
    if seg.menfez:
        dp += seg.menfez.deltaP_menfez + seg.menfez.deltaP_fleks
    return dp


# =====================================================================
#  SONUÇ
# =====================================================================
@dataclass
class ESPDetay:
    """ESP hesap detayı (raporlama için)."""
    esp_pa: float = 0.0
    kritik_hat_segmentler: List[int] = None      # 0-based index'ler
    kritik_hat_uzunluk_m: float = 0.0
    kritik_hat_kayip_pa: float = 0.0
    ortak_ekipman_kayip_pa: float = 0.0
    yol_sayisi: int = 0
    yol_kayiplari: List[Tuple[List[int], float]] = None   # [(yol, kayip), ...]

    def __post_init__(self):
        if self.kritik_hat_segmentler is None:
            self.kritik_hat_segmentler = []
        if self.yol_kayiplari is None:
            self.yol_kayiplari = []


# =====================================================================
#  MOTOR
# =====================================================================
class ESPMotoru:
    """Kritik hat + ESP hesaplayıcı."""

    def hesapla(self, sistem: KanalSistemi,
                hesap_sonucu: Optional[HesapSonucu] = None) -> ESPDetay:
        """
        Parametreler
        ------------
        sistem       : KanalSistemi
        hesap_sonucu : Önceden hesaplanmış kayıplar (None ise motoru çağırır)

        Dönüş
        -----
        ESPDetay
        """
        # Kayıplar yoksa motoru çalıştır
        if hesap_sonucu is None:
            from core.engines.havalandirma_motoru import HavalandirmaMotoru
            hesap_sonucu = HavalandirmaMotoru().hesapla(sistem)

        # Segment index'leri → kayıp
        seg_kayiplar = [_segment_toplam_kayip(s) for s in sistem.segmentler]

        # Mod seçimi
        if self._grafik_modu_uygun(sistem):
            return self._grafik_hesapla(sistem, seg_kayiplar)
        else:
            return self._lineer_hesapla(sistem, seg_kayiplar)

    # =================================================================
    #  MOD TESPİTİ
    # =================================================================
    @staticmethod
    def _grafik_modu_uygun(sistem: KanalSistemi) -> bool:
        """Düğüm bilgileri eksiksiz mi? (en az 1 segment düğümlüyse grafik)"""
        for seg in sistem.segmentler:
            if seg.baslangic_dugumu and seg.bitis_dugumu:
                return True
        return False

    # =================================================================
    #  LİNEER MOD
    # =================================================================
    def _lineer_hesapla(self, sistem: KanalSistemi,
                         seg_kayiplar: List[float]) -> ESPDetay:
        """Basit zincir varsayımı: tüm segmentler tek hat."""
        kritik_segmentler = list(range(len(sistem.segmentler)))
        hat_kayip = sum(seg_kayiplar)
        hat_uzunluk = sum(s.uzunluk_m for s in sistem.segmentler)

        ortak_cihaz = sum(c.toplam_kayip_pa for c in sistem.cihazlar)

        detay = ESPDetay(
            esp_pa=hat_kayip + ortak_cihaz,
            kritik_hat_segmentler=kritik_segmentler,
            kritik_hat_uzunluk_m=hat_uzunluk,
            kritik_hat_kayip_pa=hat_kayip,
            ortak_ekipman_kayip_pa=ortak_cihaz,
            yol_sayisi=1,
            yol_kayiplari=[(kritik_segmentler, hat_kayip)],
        )
        return detay

    # =================================================================
    #  GRAFİK MODU
    # =================================================================
    def _grafik_hesapla(self, sistem: KanalSistemi,
                         seg_kayiplar: List[float]) -> ESPDetay:
        """Düğüm grafiğinden kritik hattı bul (DFS)."""
        # 1) Adjacency kur
        adj: Dict[str, List[Tuple[str, int]]] = {}    # from → [(to, seg_idx), ...]
        in_degree: Dict[str, int] = {}
        out_degree: Dict[str, int] = {}
        all_nodes: Set[str] = set()

        for idx, seg in enumerate(sistem.segmentler):
            b = seg.baslangic_dugumu
            e = seg.bitis_dugumu
            if not b or not e:
                logger.warning(f"Segment {seg.no}: düğüm bilgisi eksik, grafik modu iptal")
                return self._lineer_hesapla(sistem, seg_kayiplar)

            adj.setdefault(b, []).append((e, idx))
            in_degree[e] = in_degree.get(e, 0) + 1
            out_degree[b] = out_degree.get(b, 0) + 1
            all_nodes.add(b)
            all_nodes.add(e)

        # 2) Kök düğümler (gelen=0)
        kokler = [n for n in all_nodes if in_degree.get(n, 0) == 0]
        if not kokler:
            logger.warning("Grafikte kök düğüm bulunamadı, lineer moda düşülüyor")
            return self._lineer_hesapla(sistem, seg_kayiplar)

        # 3) Her kökten DFS ile tüm yollar
        tum_yollar: List[Tuple[List[int], float]] = []

        def dfs_ile_yol_bul(node: str, path: List[int], toplam: float,
                              ziyaret: Set[str]):
            """DFS — döngüden korunmak için ziyaret seti."""
            gidenler = adj.get(node, [])
            if not gidenler:
                # Yaprak → tamamlandı
                tum_yollar.append((list(path), toplam))
                return
            for (nxt, seg_idx) in gidenler:
                if nxt in ziyaret:
                    logger.warning(f"Döngü tespit: {node} → {nxt}, atlanıyor")
                    continue
                ziyaret.add(nxt)
                path.append(seg_idx)
                dfs_ile_yol_bul(nxt, path, toplam + seg_kayiplar[seg_idx], ziyaret)
                path.pop()
                ziyaret.discard(nxt)

        for kok in kokler:
            dfs_ile_yol_bul(kok, [], 0.0, {kok})

        if not tum_yollar:
            logger.warning("Hiç yol bulunamadı, lineer moda düşülüyor")
            return self._lineer_hesapla(sistem, seg_kayiplar)

        # 4) En yüksek kayıplı yolu seç = kritik hat
        kritik_yol, kritik_kayip = max(tum_yollar, key=lambda x: x[1])

        # 5) Uzunluk
        hat_uzunluk = sum(sistem.segmentler[i].uzunluk_m for i in kritik_yol)

        # 6) Ortak ekipman
        ortak_cihaz = sum(c.toplam_kayip_pa for c in sistem.cihazlar)

        # NOT: Eğer cihazlar belirli segmentlere bağlıysa (gelecekte)
        # buraya filtreleme eklenebilir. Şimdilik hepsi ortak varsayılıyor.

        return ESPDetay(
            esp_pa=kritik_kayip + ortak_cihaz,
            kritik_hat_segmentler=kritik_yol,
            kritik_hat_uzunluk_m=hat_uzunluk,
            kritik_hat_kayip_pa=kritik_kayip,
            ortak_ekipman_kayip_pa=ortak_cihaz,
            yol_sayisi=len(tum_yollar),
            yol_kayiplari=tum_yollar,
        )


# =====================================================================
#  MODÜL SEVİYESİ KISAYOL
# =====================================================================
def hesapla_esp(sistem: KanalSistemi,
                hesap_sonucu: Optional[HesapSonucu] = None) -> ESPDetay:
    """Tek satır ESP hesabı."""
    return ESPMotoru().hesapla(sistem, hesap_sonucu)