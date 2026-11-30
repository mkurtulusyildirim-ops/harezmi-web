# core/engines/vrv_refnet_motoru.py
"""
VRV/VRF refnet (Y-joint / header) otomatik seçim.

Ağaç yapısı:
  Dış Ünite → Ana Refnet → (2-8) Alt Dal
           → Alt Refnet → İç Üniteler

Her refnet için uygun model seçilir:
  * Toplam kapasiteye göre (max_toplam_kapasite_kw)
  * Bağlantı sayısına göre (joint=2, header=4-8)

Kaynak: Daikin Refnet kataloğu, Mitsubishi CMY serisi.
"""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Optional

from core.models.vrv import VrvSistemi, Refnet, Zona
from data.references.vrv_katalog import refnetler

logger = logging.getLogger(__name__)


@dataclass
class RefnetAtama:
    """Bir refnet'in bağlı olduğu iç üniteler."""
    refnet: Refnet
    bagli_zonalar: List[str] = field(default_factory=list)
    toplam_kapasite_kw: float = 0.0
    pozisyon: str = ""  # "ana" / "alt-1" / "alt-2" ...


@dataclass
class RefnetSonucu:
    refnetler: List[RefnetAtama] = field(default_factory=list)
    toplam_refnet: int = 0
    joint_sayisi: int = 0
    header_sayisi: int = 0
    uyarilar: List[str] = field(default_factory=list)
    oneriler: List[str] = field(default_factory=list)


class VrvRefnetMotoru:
    """Refnet ağaç yapısı + model seçim motoru."""

    def hesapla(self, sistem: VrvSistemi,
                 max_joint_dal: int = 2,
                 header_tercih: bool = True) -> RefnetSonucu:
        """
        Parametreler
        ------------
        max_joint_dal   : bir Y-joint'in bağlayabileceği maksimum alt dal
        header_tercih   : 4+ dal varsa header öncelikli
        """
        sonuc = RefnetSonucu()
        firma = sistem.firma

        # Bağlanacak zonalar (iç ünitesi seçilmiş)
        aktif_zonalar = [z for z in sistem.zonalar if z.secili_ic_unite]
        if not aktif_zonalar:
            sonuc.uyarilar.append("❌ Seçili iç ünite yok — refnet hesaplanamaz")
            return sonuc

        # --- Strateji ---
        # 2 zona    → 1 joint (veya 2. zona direkt)
        # 3-4 zona  → 1 header (4 çıkışlı) veya 2 joint
        # 5-8 zona  → 1 header (8 çıkışlı)
        # 9+ zona   → Ana refnet + alt refnetler (ağaç)

        n = len(aktif_zonalar)
        toplam_kap = sum(z.secili_ic_unite.kapasite_max for z in aktif_zonalar)

        # Joint ve header modelleri
        joint_listesi = refnetler(firma, "joint")
        header_listesi = refnetler(firma, "header")

        if not joint_listesi and not header_listesi:
            sonuc.uyarilar.append(f"❌ {firma} için refnet kataloğu yok")
            return sonuc

        # --- Basit senaryo: tek refnet yeterli ---
        if n <= 2:
            ref = self._en_uygun_joint(joint_listesi, toplam_kap, n)
            if ref:
                sonuc.refnetler.append(RefnetAtama(
                    refnet=ref,
                    bagli_zonalar=[z.ad for z in aktif_zonalar],
                    toplam_kapasite_kw=toplam_kap,
                    pozisyon="ana",
                ))
                sonuc.toplam_refnet = 1
                sonuc.joint_sayisi = 1
            else:
                sonuc.uyarilar.append(f"❌ Uygun joint bulunamadı ({toplam_kap:.1f} kW)")

        elif n <= 8 and header_tercih:
            # Tek header ile çöz
            ref = self._en_uygun_header(header_listesi, toplam_kap, n)
            if ref:
                sonuc.refnetler.append(RefnetAtama(
                    refnet=ref,
                    bagli_zonalar=[z.ad for z in aktif_zonalar],
                    toplam_kapasite_kw=toplam_kap,
                    pozisyon="ana",
                ))
                sonuc.toplam_refnet = 1
                sonuc.header_sayisi = 1
                sonuc.oneriler.append(
                    f"• Tek header ({ref.model}) ile {n} zona bağlanabilir"
                )
            else:
                # Header yetmez → joint'lere böl
                self._joint_agac_olustur(aktif_zonalar, joint_listesi, sonuc)

        else:
            # 9+ zona → ağaç yapı (ana header + alt joint)
            self._agac_yapisi(aktif_zonalar, joint_listesi, header_listesi, sonuc)

        # --- Öneriler ---
        if sonuc.toplam_refnet > 0:
            sonuc.oneriler.append(
                f"• Toplam {sonuc.toplam_refnet} refnet "
                f"({sonuc.joint_sayisi} joint + {sonuc.header_sayisi} header)"
            )
            toplam_esdeger = sum(
                r.refnet.esdeger_uzunluk_m for r in sonuc.refnetler
            )
            sonuc.oneriler.append(
                f"• Refnet eşdeğer uzunluk katkısı: {toplam_esdeger:.2f} m"
            )

        return sonuc

    # =================================================================
    def _en_uygun_joint(self, joint_listesi: List[dict],
                          kapasite_kw: float,
                          dal_sayisi: int) -> Optional[Refnet]:
        """Kapasiteye uyan en küçük joint."""
        uygun = [j for j in joint_listesi
                 if j["max_toplam_kapasite_kw"] >= kapasite_kw
                 and j["baglanti_sayisi"] >= dal_sayisi]
        if not uygun:
            uygun = [j for j in joint_listesi
                     if j["max_toplam_kapasite_kw"] >= kapasite_kw]
        if not uygun:
            return None

        secili = min(uygun, key=lambda j: j["max_toplam_kapasite_kw"])
        return Refnet(
            firma="",  # caller doldurur
            model=secili["model"],
            tip="joint",
            baglanti_sayisi=secili["baglanti_sayisi"],
            max_toplam_kapasite_kw=secili["max_toplam_kapasite_kw"],
            esdeger_uzunluk_m=secili["esdeger_uzunluk_m"],
        )

    def _en_uygun_header(self, header_listesi: List[dict],
                           kapasite_kw: float,
                           dal_sayisi: int) -> Optional[Refnet]:
        """Kapasite + bağlantı sayısına uyan en küçük header."""
        uygun = [h for h in header_listesi
                 if h["max_toplam_kapasite_kw"] >= kapasite_kw
                 and h["baglanti_sayisi"] >= dal_sayisi]
        if not uygun:
            uygun = [h for h in header_listesi
                     if h["max_toplam_kapasite_kw"] >= kapasite_kw]
        if not uygun:
            return None

        secili = min(uygun, key=lambda h: h["max_toplam_kapasite_kw"])
        return Refnet(
            firma="",
            model=secili["model"],
            tip="header",
            baglanti_sayisi=secili["baglanti_sayisi"],
            max_toplam_kapasite_kw=secili["max_toplam_kapasite_kw"],
            esdeger_uzunluk_m=secili["esdeger_uzunluk_m"],
        )

    def _joint_agac_olustur(self, zonalar: List[Zona],
                              joint_listesi: List[dict],
                              sonuc: RefnetSonucu):
        """Her 2 zona için bir joint."""
        i = 0
        while i < len(zonalar):
            grup = zonalar[i:i + 2]
            kap = sum(z.secili_ic_unite.kapasite_max for z in grup)
            ref = self._en_uygun_joint(joint_listesi, kap, len(grup))
            if ref:
                sonuc.refnetler.append(RefnetAtama(
                    refnet=ref,
                    bagli_zonalar=[z.ad for z in grup],
                    toplam_kapasite_kw=kap,
                    pozisyon=f"alt-{len(sonuc.refnetler) + 1}",
                ))
                sonuc.joint_sayisi += 1
            i += 2

        sonuc.toplam_refnet = len(sonuc.refnetler)

    def _agac_yapisi(self, zonalar: List[Zona],
                       joint_listesi: List[dict],
                       header_listesi: List[dict],
                       sonuc: RefnetSonucu):
        """Ana header + alt joint'ler (9+ zona için)."""
        # Ana header (8 çıkışlı)
        kap_toplam = sum(z.secili_ic_unite.kapasite_max for z in zonalar)
        ana = self._en_uygun_header(header_listesi, kap_toplam, 8)

        if ana:
            sonuc.refnetler.append(RefnetAtama(
                refnet=ana,
                bagli_zonalar=["(8 alt dal)"],
                toplam_kapasite_kw=kap_toplam,
                pozisyon="ana",
            ))
            sonuc.header_sayisi += 1

        # Kalanları 2'li gruplara böl
        self._joint_agac_olustur(zonalar, joint_listesi, sonuc)


# =====================================================================
#  KISAYOL
# =====================================================================
def hesapla(sistem: VrvSistemi, **kwargs) -> RefnetSonucu:
    return VrvRefnetMotoru().hesapla(sistem, **kwargs)