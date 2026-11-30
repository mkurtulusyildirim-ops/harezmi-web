# core/engines/ses_motoru.py
"""
Ses (akustik) hesap motoru — kanal + fitting + menfez → NR tahmini.

Basitleştirilmiş ASHRAE Ch.48 yaklaşımı:
  Lw_segment = Kanal_Katsayısı × L_m     (dB)
  Lw_fitting = ζ bazlı ampirik            (dB)
  Lw_menfez  = katalog NR + 10*log10(Q)   (dB)
  Lw_toplam  = 10*log10(Σ 10^(Lw_i/10))   (enerji toplamı)
  NR_oda     = Lw_toplam - oda_zayıflama  (dB)
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import List, Optional

from core.models.havalandirma import KanalSistemi, KesitTipi
from core.models.ses import (
    NR_LIMITLERI, KANAL_SES_KATSAYILARI, FITTING_SES,
)


@dataclass
class SesDetay:
    seg_no: int
    kaynak: str                    # "Kanal" | "Fitting" | "Menfez"
    aciklama: str
    lw_db: float


@dataclass
class SesSonucu:
    lw_toplam_db: float = 0.0
    lw_kanal_db: float = 0.0
    lw_fitting_db: float = 0.0
    lw_menfez_db: float = 0.0
    oda_zayıflama_db: float = 10.0       # varsayılan: 10 dB
    nr_tahmin_db: float = 0.0
    mahal_tipi: str = "ofis"
    nr_limit_db: int = 40
    durum: str = ""                      # "uygun" / "sınırda" / "yüksek"
    detaylar: List[SesDetay] = field(default_factory=list)


class SesMotoru:
    """Kanal sistemi ses basıncı tahmini."""

    def hesapla(self, sistem: KanalSistemi,
                 oda_zayıflama_db: float = 10.0) -> SesSonucu:
        sonuc = SesSonucu()
        sonuc.mahal_tipi = (sistem.mahal_tipi or "ofis").lower()
        sonuc.nr_limit_db = NR_LIMITLERI.get(sonuc.mahal_tipi, 40)
        sonuc.oda_zayıflama_db = oda_zayıflama_db

        lw_kanal_listesi = []
        lw_fitting_listesi = []
        lw_menfez_listesi = []

        # 1) Kanal ses gücü — hıza ve yüzey alanına bağlı
        for seg in sistem.segmentler:
            v = seg.hesap_hiz or 0
            if v <= 0:
                continue

            sekil = "Yuvarlak" if seg.kesit_tipi == KesitTipi.YUVARLAK else "Dikdörtgen"
            katsayilar = KANAL_SES_KATSAYILARI.get(sekil, KANAL_SES_KATSAYILARI["Dikdörtgen"])

            if v < 3:
                katsayi = katsayilar["v_1_3"]
            elif v < 5:
                katsayi = katsayilar["v_3_5"]
            elif v < 8:
                katsayi = katsayilar["v_5_8"]
            else:
                katsayi = katsayilar["v_8_plus"]

            lw_seg = katsayi * math.sqrt(max(seg.uzunluk_m, 0.1))
            lw_kanal_listesi.append(lw_seg)
            sonuc.detaylar.append(SesDetay(
                seg_no=seg.no, kaynak="Kanal",
                aciklama=f"{sekil} L={seg.uzunluk_m:.1f}m v={v:.1f}m/s",
                lw_db=lw_seg,
            ))

            # 2) Fitting ses gücü
            for fit in seg.fittings:
                lw_f = FITTING_SES.get(fit.tip, 15.0) + 10 * math.log10(max(fit.adet, 1))
                lw_fitting_listesi.append(lw_f)
                sonuc.detaylar.append(SesDetay(
                    seg_no=seg.no, kaynak="Fitting",
                    aciklama=f"{fit.tip} ×{fit.adet}",
                    lw_db=lw_f,
                ))

            # 3) Menfez ses gücü — katalog NR varsa onu kullan
            m = seg.menfez
            if m:
                if m.katalog_nr:
                    # katalog NR, referans debide. Ölçekleme: +10*log10(Q/Q_ref)
                    Q_ref = (m.debi_m3h or seg.debi_m3h or 500) / 1000.0
                    lw_m = float(m.katalog_nr) + 10 * math.log10(max(Q_ref, 0.1)) + 20
                else:
                    # Katalog yok: menfez hızı bazlı tahmin
                    v_m = m.hiz_brut or 0
                    lw_m = 25 + 20 * math.log10(max(v_m, 0.1))
                lw_menfez_listesi.append(lw_m)
                sonuc.detaylar.append(SesDetay(
                    seg_no=seg.no, kaynak="Menfez",
                    aciklama=f"{m.tip[:20]} v={m.hiz_brut or 0:.1f}m/s",
                    lw_db=lw_m,
                ))

        # Enerji toplamı
        def _topla(liste):
            if not liste:
                return 0.0
            return 10 * math.log10(sum(10 ** (x / 10) for x in liste))

        sonuc.lw_kanal_db = _topla(lw_kanal_listesi)
        sonuc.lw_fitting_db = _topla(lw_fitting_listesi)
        sonuc.lw_menfez_db = _topla(lw_menfez_listesi)
        sonuc.lw_toplam_db = _topla([sonuc.lw_kanal_db, sonuc.lw_fitting_db, sonuc.lw_menfez_db])

        # Oda NR tahmini
        sonuc.nr_tahmin_db = max(sonuc.lw_toplam_db - oda_zayıflama_db, 0)

        # Durum
        if sonuc.nr_tahmin_db <= sonuc.nr_limit_db - 3:
            sonuc.durum = "uygun"
        elif sonuc.nr_tahmin_db <= sonuc.nr_limit_db:
            sonuc.durum = "sınırda"
        else:
            sonuc.durum = "yüksek"

        return sonuc


def hesapla(sistem: KanalSistemi, oda_zayıflama_db: float = 10.0) -> SesSonucu:
    return SesMotoru().hesapla(sistem, oda_zayıflama_db)