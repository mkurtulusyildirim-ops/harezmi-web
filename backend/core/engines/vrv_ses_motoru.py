# core/engines/vrv_ses_motoru.py
"""
VRV/VRF ses tahmini.

İç ünite NR (katalog) + dış ünite dB (katalog, mesafeye bağlı).
Toplam ses basıncı oda içinde.

Kaynak: Üretici katalogları (ses gücü + mesafe eğrileri).
"""

from __future__ import annotations
import math
import logging
from dataclasses import dataclass, field
from typing import List, Dict

from core.models.vrv import VrvSistemi
from core.models.ses import NR_LIMITLERI

logger = logging.getLogger(__name__)


@dataclass
class SesDetay:
    zona_adi: str
    ic_unite: str
    nr_db: float
    limit_db: int
    durum: str  # "uygun" / "sınırda" / "yüksek"


@dataclass
class SesSonucu:
    mahal_tipi: str = "ofis"
    ic_unite_ses_db: float = 0.0            # en gürültülü iç ünite
    dis_unite_ses_db: float = 0.0           # mesafeye göre azaltılmış
    toplam_oda_db: float = 0.0              # enerji toplamı
    nr_limit_db: int = 40
    durum: str = "uygun"
    detaylar: List[SesDetay] = field(default_factory=list)
    uyarilar: List[str] = field(default_factory=list)


class VrvSesMotoru:
    """VRV ses tahmin motoru."""

    def hesapla(self, sistem: VrvSistemi,
                 mahal_tipi: str = "ofis",
                 dis_unite_mesafe_m: float = 5.0) -> SesSonucu:
        """
        Parametreler
        ------------
        mahal_tipi         : NR limitleri için
        dis_unite_mesafe_m : dış ünite ile en yakın oda arası mesafe
        """
        sonuc = SesSonucu(mahal_tipi=mahal_tipi)
        sonuc.nr_limit_db = NR_LIMITLERI.get(mahal_tipi.lower(), 40)

        # --- İç üniteler ---
        ic_nr_listesi = []
        for z in sistem.zonalar:
            if not z.secili_ic_unite:
                continue
            nr = z.secili_ic_unite.ses_nr_db or 30.0
            ic_nr_listesi.append(nr)

            # Zona bazlı durum
            if nr <= sonuc.nr_limit_db - 3:
                durum = "uygun"
            elif nr <= sonuc.nr_limit_db:
                durum = "sınırda"
            else:
                durum = "yüksek"

            sonuc.detaylar.append(SesDetay(
                zona_adi=z.ad,
                ic_unite=z.secili_ic_unite.model,
                nr_db=nr,
                limit_db=sonuc.nr_limit_db,
                durum=durum,
            ))

        # En yüksek iç ünite NR (enerji toplamı daha doğru ama max kullanıcıya net)
        sonuc.ic_unite_ses_db = max(ic_nr_listesi) if ic_nr_listesi else 0.0

        # --- Dış ünite (mesafeye göre azaltma) ---
        if sistem.secili_dis_unite:
            dis_db_kaynak = sistem.secili_dis_unite.ses_db or 60.0
            # Mesafe azaltma: her 2× mesafede 6 dB
            # Referans: 1 m
            mesafe = max(dis_unite_mesafe_m, 1.0)
            azaltma_db = 20 * math.log10(mesafe)
            sonuc.dis_unite_ses_db = max(dis_db_kaynak - azaltma_db, 0)

        # --- Toplam oda sesi (enerji toplamı) ---
        # İç ünite tüm zonada + dış ünite cephe yakınında
        # Basitleştirme: en yüksek iç ünite + dış ünite cephe katkısı
        toplam = self._enerji_toplami([sonuc.ic_unite_ses_db,
                                         sonuc.dis_unite_ses_db * 0.3])
        sonuc.toplam_oda_db = toplam

        # --- Genel durum ---
        if sonuc.toplam_oda_db <= sonuc.nr_limit_db - 3:
            sonuc.durum = "uygun"
        elif sonuc.toplam_oda_db <= sonuc.nr_limit_db:
            sonuc.durum = "sınırda"
        else:
            sonuc.durum = "yüksek"
            sonuc.uyarilar.append(
                f"⚠️ Oda sesi {sonuc.toplam_oda_db:.0f} dB > "
                f"NR limit {sonuc.nr_limit_db} dB ({mahal_tipi})"
            )
            sonuc.uyarilar.append(
                "• Daha sessiz iç ünite modeli seçin "
                "(katalog NR değeri düşük olan)"
            )
            sonuc.uyarilar.append(
                "• Dış ünite için ses bariyeri veya uzak konum"
            )

        return sonuc

    # =================================================================
    @staticmethod
    def _enerji_toplami(db_listesi: List[float]) -> float:
        """Birden fazla ses kaynağının enerji toplamı (dB)."""
        toplam = sum(10 ** (db / 10) for db in db_listesi if db > 0)
        if toplam <= 0:
            return 0.0
        return 10 * math.log10(toplam)


# =====================================================================
#  KISAYOL
# =====================================================================
def hesapla(sistem: VrvSistemi, **kwargs) -> SesSonucu:
    return VrvSesMotoru().hesapla(sistem, **kwargs)