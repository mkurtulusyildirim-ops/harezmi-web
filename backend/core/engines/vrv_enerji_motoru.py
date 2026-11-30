# core/engines/vrv_enerji_motoru.py
"""
VRV/VRF yıllık enerji tüketimi ve maliyet simülasyonu.

Yaklaşım:
  1. Yıllık çalışma saatleri (mahal tipine göre)
  2. Kısmi yük faktörü (COP değişimi)
  3. Soğutma + ısıtma ayrı
  4. Toplam kWh + TL maliyet

Basitleştirilmiş ama gerçekçi.
"""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import List, Optional, Dict

from core.models.vrv import VrvSistemi
from data.references.vrv_limitleri import (
    YILLIK_CALISMA_SAATI, KISMI_YUK_FAKTORU,
    ELEKTRIK_BIRIM_FIYAT_TL_KWH,
)

logger = logging.getLogger(__name__)


@dataclass
class EnerjiSonucu:
    mahal_tipi: str = "ofis"
    yillik_saat_sog: float = 0.0
    yillik_saat_isit: float = 0.0

    # Enerji tüketimi (kWh/yıl)
    sog_tuketim_kwh: float = 0.0
    isit_tuketim_kwh: float = 0.0
    toplam_tuketim_kwh: float = 0.0

    # Maliyet (TL/yıl)
    birim_fiyat_tl_kwh: float = 0.0
    sog_maliyet_tl: float = 0.0
    isit_maliyet_tl: float = 0.0
    toplam_maliyet_tl: float = 0.0

    # Verimlilik
    ortalama_cop: float = 0.0
    ortalama_eer: float = 0.0

    # CO₂
    karbon_kg: float = 0.0

    uyarilar: List[str] = field(default_factory=list)


class VrvEnerjiMotoru:
    """Yıllık enerji simülasyon motoru."""

    # Türkiye elektrik şebekesi karbon yoğunluğu (kg CO₂/kWh)
    KARBON_KATSAYISI = 0.44

    def hesapla(self, sistem: VrvSistemi,
                 mahal_tipi: Optional[str] = None,
                 kismi_yuk_faktoru: Optional[float] = None,
                 birim_fiyat_tl_kwh: Optional[float] = None) -> EnerjiSonucu:
        sonuc = EnerjiSonucu()

        # Mahal tipi
        mahal = mahal_tipi or getattr(sistem, "mahal_tipi", "ofis") or "ofis"
        sonuc.mahal_tipi = mahal

        # Çalışma saatleri
        saat_yillik = YILLIK_CALISMA_SAATI.get(mahal, 2600)
        # Yaz/kış dağılımı: %55 soğutma, %45 ısıtma (tipik)
        sonuc.yillik_saat_sog = saat_yillik * 0.55
        sonuc.yillik_saat_isit = saat_yillik * 0.45

        # Kısmi yük faktörü (COP artışı)
        kismi = kismi_yuk_faktoru or KISMI_YUK_FAKTORU.get(mahal, 0.55)

        # Elektrik fiyatı
        fiyat = birim_fiyat_tl_kwh or ELEKTRIK_BIRIM_FIYAT_TL_KWH
        sonuc.birim_fiyat_tl_kwh = fiyat

        # Dış ünite verimliliği (COP/EER)
        if sistem.secili_dis_unite:
            eer = sistem.secili_dis_unite.eer or 3.2
            cop = sistem.secili_dis_unite.cop or 3.5
        else:
            eer, cop = 3.2, 3.5

        # Kısmi yükte verim artar (tipik %15-25)
        eer_efektif = eer * (1 + (1 - kismi) * 0.20)
        cop_efektif = cop * (1 + (1 - kismi) * 0.20)
        sonuc.ortalama_eer = eer_efektif
        sonuc.ortalama_cop = cop_efektif

        # Isı yükleri
        toplam_sog_kw = sistem.toplam_sog_yuk_kw()
        toplam_isit_kw = sistem.toplam_isit_yuk_kw()

        # Enerji tüketimi = yük × saat × kısmi / verim
        # (kWh = kW × h × faktör)
        sonuc.sog_tuketim_kwh = (toplam_sog_kw * sonuc.yillik_saat_sog
                                  * kismi / eer_efektif)
        sonuc.isit_tuketim_kwh = (toplam_isit_kw * sonuc.yillik_saat_isit
                                   * kismi / cop_efektif)
        sonuc.toplam_tuketim_kwh = sonuc.sog_tuketim_kwh + sonuc.isit_tuketim_kwh

        # Maliyet
        sonuc.sog_maliyet_tl = sonuc.sog_tuketim_kwh * fiyat
        sonuc.isit_maliyet_tl = sonuc.isit_tuketim_kwh * fiyat
        sonuc.toplam_maliyet_tl = sonuc.toplam_tuketim_kwh * fiyat

        # CO₂
        sonuc.karbon_kg = sonuc.toplam_tuketim_kwh * self.KARBON_KATSAYISI

        # Sistem nesnesine yaz
        sistem.toplam_elektrik_kwh_yil = sonuc.toplam_tuketim_kwh

        # Uyarılar
        if sonuc.toplam_tuketim_kwh > 100_000:
            sonuc.uyarilar.append(
                f"⚠️ Yıllık tüketim çok yüksek ({sonuc.toplam_tuketim_kwh:,.0f} kWh). "
                f"Sistem verimliliği (COP/EER) kontrol edin."
            )

        if sonuc.ortalama_cop < 3.0:
            sonuc.uyarilar.append(
                f"⚠️ Ortalama COP düşük ({sonuc.ortalama_cop:.2f}). "
                f"Yüksek verimli dış ünite düşünün."
            )

        return sonuc

    # =================================================================
    def karsilastir(self, sistem: VrvSistemi,
                     alternatif_birim_fiyat: float = 5.5) -> Dict:
        """
        Farklı elektrik fiyatı senaryosu.
        Kullanıcı "elektrik %20 artarsa" gibi senaryo test edebilir.
        """
        mevcut = self.hesapla(sistem)
        yeni = self.hesapla(sistem, birim_fiyat_tl_kwh=alternatif_birim_fiyat)
        return {
            "mevcut_maliyet_tl": mevcut.toplam_maliyet_tl,
            "yeni_maliyet_tl": yeni.toplam_maliyet_tl,
            "fark_tl": yeni.toplam_maliyet_tl - mevcut.toplam_maliyet_tl,
            "artis_yuzde": ((yeni.toplam_maliyet_tl / mevcut.toplam_maliyet_tl - 1) * 100
                            if mevcut.toplam_maliyet_tl > 0 else 0),
        }


# =====================================================================
#  KISAYOL
# =====================================================================
def hesapla(sistem: VrvSistemi, **kwargs) -> EnerjiSonucu:
    return VrvEnerjiMotoru().hesapla(sistem, **kwargs)