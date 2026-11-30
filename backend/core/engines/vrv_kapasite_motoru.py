# core/engines/vrv_kapasite_motoru.py
"""
VRV/VRF kapasite düzeltmesi.

Nominal kapasite (katalog) belirli koşullar için verilir:
  * Soğutma: iç 27°C / dış 35°C
  * Isıtma: iç 20°C / dış 7°C

Gerçek sistemde bunlar değişir. Bu motor 4 düzeltme uygular:
  1. Sıcaklık düzeltmesi (dış hava)
  2. Boru uzunluğu düzeltmesi (eşdeğer uzunluk)
  3. Kot farkı düzeltmesi (yükseklik)
  4. Defrost düzeltmesi (kış, %5-10 kayıp)

Sonuç: gerçek kapasite < nominal kapasite
"""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import List, Optional, Dict

from core.models.vrv import VrvSistemi
from data.references.vrv_limitleri import (
    kapasite_duzeltme_sicaklik,
    kapasite_duzeltme_boru,
    kapasite_duzeltme_kot_farki,
)

logger = logging.getLogger(__name__)


@dataclass
class KapasiteDetay:
    zona_adi: str
    ic_unite_model: str
    nominal_kw: float
    duzeltilmis_kw: float
    faktorler: Dict[str, float] = field(default_factory=dict)
    uygun: bool = True
    uyari: str = ""


@dataclass
class KapasiteSonucu:
    sezon: str = "yaz"                        # "yaz" / "kis"
    toplam_nominal_kw: float = 0.0
    toplam_duzeltilmis_kw: float = 0.0
    toplam_gercek_gerekli_kw: float = 0.0
    yeterli: bool = True
    detaylar: List[KapasiteDetay] = field(default_factory=list)
    uyarilar: List[str] = field(default_factory=list)


class VrvKapasiteMotoru:
    """Kapasite düzeltmesi motoru."""

    # Defrost kaybı (kış sezonu, R410A)
    DEFROST_KAYBI = 0.07   # %7

    def hesapla(self, sistem: VrvSistemi,
                 sezon: str = "yaz",
                 esdeger_uzunluk_m: float = 50.0,
                 kot_farki_m: float = 10.0) -> KapasiteSonucu:
        """
        Parametreler
        ------------
        sezon             : "yaz" (soğutma) / "kis" (ısıtma)
        esdeger_uzunluk_m : ana hat eşdeğer uzunluğu
        kot_farki_m       : dış ↔ iç ünite yükseklik farkı (m, +iç yukarıda)
        """
        sonuc = KapasiteSonucu(sezon=sezon)

        dis_sicaklik = (sistem.dis_tasarim_sicakligi_c
                        if sezon == "yaz"
                        else sistem.isitma_dis_sicaklik_c)

        # --- Düzeltme faktörleri ---
        f_sicaklik = kapasite_duzeltme_sicaklik(dis_sicaklik, sezon)
        f_boru = kapasite_duzeltme_boru(esdeger_uzunluk_m)
        f_kot = kapasite_duzeltme_kot_farki(kot_farki_m, sezon)
        f_defrost = 1.0 - self.DEFROST_KAYBI if sezon == "kis" else 1.0

        f_toplam = f_sicaklik * f_boru * f_kot * f_defrost

        # --- Her zona için düzeltme ---
        for zona in sistem.zonalar:
            if not zona.secili_ic_unite:
                continue
            u = zona.secili_ic_unite

            # Nominal kapasite (sezona göre)
            nominal = u.kapasite_sog_kw if sezon == "yaz" else u.kapasite_isit_kw
            # Tolerans: %5 (iç ünite kapasitesi yüke çok yakın olabilir)
            gerekli = (zona.sogutma_yuku_kw if sezon == "yaz"
                       else zona.isitma_yuku_kw) * 0.95

            duzeltilmis = nominal * f_toplam

            uygun = duzeltilmis >= gerekli
            uyari = ""
            if not uygun:
                eksik = gerekli - duzeltilmis
                uyari = (f"⚠️ {eksik:.2f} kW eksik — "
                         f"daha büyük iç ünite gerekli")
                sonuc.yeterli = False

            sonuc.detaylar.append(KapasiteDetay(
                zona_adi=zona.ad,
                ic_unite_model=u.model,
                nominal_kw=nominal,
                duzeltilmis_kw=duzeltilmis,
                faktorler={
                    "sicaklik": f_sicaklik,
                    "boru": f_boru,
                    "kot": f_kot,
                    "defrost": f_defrost,
                    "toplam": f_toplam,
                },
                uygun=uygun,
                uyari=uyari,
            ))

            sonuc.toplam_nominal_kw += nominal
            sonuc.toplam_duzeltilmis_kw += duzeltilmis
            sonuc.toplam_gercek_gerekli_kw += gerekli

        # Toplam uyarı
        if not sonuc.yeterli:
            sonuc.uyarilar.append(
                f"❌ Toplam düzeltilmiş kapasite ({sonuc.toplam_duzeltilmis_kw:.1f} kW) "
                f"toplam talebi ({sonuc.toplam_gercek_gerekli_kw:.1f} kW) karşılamıyor!"
            )
        else:
            fazla = sonuc.toplam_duzeltilmis_kw - sonuc.toplam_gercek_gerekli_kw
            
            sonuc.uyarilar.append(
                f"✅ Toplam yeterli — fazla kapasite: {fazla:.1f} kW "
                f"(toplam faktör: %{f_toplam*100:.1f})"
            )

        return sonuc

    # =================================================================
    def dis_unite_dogrula(self, sistem: VrvSistemi,
                            sezon: str = "yaz",
                            f_toplam: float = 1.0) -> Dict:
        """Dış ünite kapasitesinin düzeltilmiş toplama yetip yetmediğini kontrol eder."""
        if not sistem.secili_dis_unite:
            return {"yeterli": False, "mesaj": "Dış ünite seçilmemiş"}

        dis_nominal = (sistem.secili_dis_unite.kapasite_sog_kw
                       if sezon == "yaz"
                       else sistem.secili_dis_unite.kapasite_isit_kw)
        dis_duzeltilmis = dis_nominal * f_toplam

        toplam_gerekli = sum(
            (z.sogutma_yuku_kw if sezon == "yaz" else z.isitma_yuku_kw)
            for z in sistem.zonalar
        )

        yeterli = dis_duzeltilmis >= toplam_gerekli
        return {
            "yeterli": yeterli,
            "dis_nominal_kw": dis_nominal,
            "dis_duzeltilmis_kw": dis_duzeltilmis,
            "toplam_gerekli_kw": toplam_gerekli,
            "mesaj": (
                f"{'✅' if yeterli else '❌'} "
                f"Dış ünite: {dis_duzeltilmis:.1f} kW "
                f"{'≥' if yeterli else '<'} "
                f"gerekli {toplam_gerekli:.1f} kW"
            ),
        }


# =====================================================================
#  KISAYOL
# =====================================================================
def hesapla(sistem: VrvSistemi, **kwargs) -> KapasiteSonucu:
    return VrvKapasiteMotoru().hesapla(sistem, **kwargs)