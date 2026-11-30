# core/engines/vrv_secim_motoru.py
"""
VRV/VRF iç ünite ve dış ünite seçim motoru.

v2 (Faz 2):
    * Çoklu iç ünite desteği: zona.ic_unite_adet kadar iç ünite seçilir
    * Hiyerarşi desteği: sistem.tum_zonalar() üzerinden dolaşır
    * Motor önerir, kullanıcı UI'da override edebilir (hibrit)
    * secili_ic_unite property olarak ilk iç üniteyi döner

İş akışı:
  1. Her zonanın ısı yüküne göre N adet iç ünite seç
  2. Toplam iç ünite kapasitesini hesapla
  3. Dış ünite kapasitesini ve kombinasyon oranını (CR) belirle
  4. Diversite uygula

CR (Connection Ratio) güvenlik payı:
  * Teorik: %50-130
  * Pratik: %50-128 (kompresör ömrü + yaz kapasitesi için)
"""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import List, Optional

from core.models.vrv import (
    VrvSistemi, Zona, IcUnite, DisUnite, IcUniteTipi, DisUniteTipi,
)
from data.references.vrv_katalog import (
    ic_uniteler, dis_uniteler,
)

logger = logging.getLogger(__name__)


# CR güvenlik limitleri
CR_MIN = 0.50
CR_MAX = 1.28
CR_UYARI_UST = 1.25


@dataclass
class SecimSonucu:
    secilen_ic_uniteler: List[IcUnite] = field(default_factory=list)
    secilen_dis_unite: Optional[DisUnite] = None
    toplam_ic_kapasite_kw: float = 0.0
    toplam_ic_unite_sayisi: int = 0
    dis_unite_kapasite_kw: float = 0.0
    kombinasyon_orani: float = 0.0
    diversite_orani: float = 1.0
    uyarilar: List[str] = field(default_factory=list)

    # Zona bazlı detay (rapor/UI için)
    zona_detaylari: List[dict] = field(default_factory=list)


class VrvSecimMotoru:
    """İç/dış ünite seçim motoru."""

    def hesapla(self, sistem: VrvSistemi,
                 diversite_orani: float = 1.0) -> SecimSonucu:
        sonuc = SecimSonucu(diversite_orani=diversite_orani)

        # Hiyerarşi varsa ağaçtan, yoksa düz listeden
        tum_zonalar = sistem.tum_zonalar()
        logger.info(f"Seçim motoru: {len(tum_zonalar)} zona işlenecek "
                    f"(hiyerarşi: {'var' if sistem.hiyerarsi_var_mi() else 'yok'})")

        # --- 1) Her zona için iç ünite(ler) seç ---
        for zona in tum_zonalar:
            gerekli_kw = zona.max_yuk_kw * diversite_orani
            adet = max(1, int(zona.ic_unite_adet))

            # Zonadaki iç üniteleri temizle (yeniden seçim)
            zona.ic_uniteleri_temizle()

            # Her bir iç ünite için hedef kapasite = toplam / adet
            hedef_kw = gerekli_kw / adet

            secilenler = []
            for i in range(adet):
                u = self._ic_unite_sec(sistem.firma, zona.ic_unite_tipi, hedef_kw)
                if u:
                    zona.ic_ekle(u)
                    secilenler.append(u)
                    sonuc.secilen_ic_uniteler.append(u)
                else:
                    sonuc.uyarilar.append(
                        f"❌ Zona '{zona.ad}': {zona.ic_unite_tipi.value} tipi için "
                        f"uygun iç ünite bulunamadı ({hedef_kw:.1f} kW / adet)"
                    )

            # Zona detayı
            toplam_zona_kap = sum(u.kapasite_max for u in secilenler)
            sonuc.zona_detaylari.append({
                "zona": zona.ad,
                "grup_id": zona.grup_id,
                "kat": zona.kat,
                "grup_adi": zona.grup_adi,
                "gerekli_kw": gerekli_kw,
                "adet": adet,
                "secilen_modeller": [u.model for u in secilenler],
                "toplam_kapasite_kw": toplam_zona_kap,
                "yeterli": toplam_zona_kap >= gerekli_kw * 0.85,
            })

        # --- 2) Toplam iç kapasite ---
        toplam_ic_kw = sum(u.kapasite_max for u in sonuc.secilen_ic_uniteler)
        sonuc.toplam_ic_kapasite_kw = toplam_ic_kw
        sonuc.toplam_ic_unite_sayisi = len(sonuc.secilen_ic_uniteler)

        # --- 3) Dış ünite seç ---
        hedef_dis_kw = toplam_ic_kw  # CR %100 hedefi
        secilen_dis = self._dis_unite_sec(sistem.firma, hedef_dis_kw)

        if secilen_dis:
            sonuc.secilen_dis_unite = secilen_dis
            sonuc.dis_unite_kapasite_kw = secilen_dis.kapasite_max
            sistem.secili_dis_unite = secilen_dis

            cr_kontrol = secilen_dis.kombinasyon_orani_kontrol(toplam_ic_kw)
            sonuc.kombinasyon_orani = cr_kontrol["oran"]
            sistem.kombinasyon_orani = cr_kontrol["oran"]

            if not cr_kontrol["uygun"]:
                sonuc.uyarilar.append(f"⚠️ {cr_kontrol['mesaj']}")
                alternatif = self._alternatif_dis_unite(sistem.firma, toplam_ic_kw)
                if alternatif and alternatif.model != secilen_dis.model:
                    cr_alt = toplam_ic_kw / alternatif.kapasite_max * 100
                    sonuc.uyarilar.append(
                        f"   💡 Öneri: {alternatif.model} "
                        f"({alternatif.kapasite_max:.1f} kW) → CR %{cr_alt:.1f}"
                    )
                else:
                    sonuc.uyarilar.append(
                        "   💡 Öneri: İç ünite sayısını/kapasitesini azaltın "
                        "veya bir üst dış ünite serisi seçin."
                    )
            elif sonuc.kombinasyon_orani > CR_UYARI_UST:
                sonuc.uyarilar.append(
                    f"⚠️ CR %{sonuc.kombinasyon_orani*100:.1f} yüksek "
                    f"(güvenli üst: %{CR_UYARI_UST*100:.0f}). "
                    f"Kompresör sürekli yükte çalışacak."
                )
                alternatif = self._alternatif_dis_unite(
                    sistem.firma, toplam_ic_kw, sadece_ust=True
                )
                if alternatif and alternatif.model != secilen_dis.model:
                    cr_alt = toplam_ic_kw / alternatif.kapasite_max * 100
                    sonuc.uyarilar.append(
                        f"   💡 Daha konforlu: {alternatif.model} "
                        f"({alternatif.kapasite_max:.1f} kW) → CR %{cr_alt:.1f}"
                    )
        else:
            sonuc.uyarilar.append(
                f"❌ Uygun dış ünite bulunamadı (toplam iç: {toplam_ic_kw:.1f} kW)"
            )

        # --- 4) İç ünite sayısı kontrolü ---
        if secilen_dis and sonuc.toplam_ic_unite_sayisi > secilen_dis.max_ic_unite:
            sonuc.uyarilar.append(
                f"❌ İç ünite sayısı ({sonuc.toplam_ic_unite_sayisi}) "
                f"dış ünite limitini ({secilen_dis.max_ic_unite}) aşıyor!"
            )

        return sonuc

    # =================================================================
    #  İÇ ÜNİTE SEÇİMİ
    # =================================================================
    def _ic_unite_sec(self, firma: str, tip: IcUniteTipi,
                       gerekli_kw: float) -> Optional[IcUnite]:
        """
        Isı yüküne göre en uygun iç ünite.

        Kural:
          - Kapasite ≥ gerekli_kw (min %85 tolerans)
          - En küçük uygun kapasiteyi seç (gereksiz büyütme yok)
        """
        aday = ic_uniteler(firma, tip.value)
        if not aday:
            aday = ic_uniteler(firma)

        if not aday:
            return None

        uygun = [u for u in aday
                 if u["kapasite_sog_kw"] >= gerekli_kw * 0.85
                 and u["kapasite_isit_kw"] >= gerekli_kw * 0.85]

        if not uygun:
            secili = max(aday, key=lambda u: max(u["kapasite_sog_kw"],
                                                   u["kapasite_isit_kw"]))
        else:
            secili = min(uygun, key=lambda u: max(u["kapasite_sog_kw"],
                                                    u["kapasite_isit_kw"]))

        return IcUnite(
            firma=firma,
            model=secili["model"],
            tip=IcUniteTipi(secili["tip"]),
            kapasite_sog_kw=secili["kapasite_sog_kw"],
            kapasite_isit_kw=secili["kapasite_isit_kw"],
            debi_m3h=secili.get("debi_m3h", 0),
            ses_nr_db=secili.get("ses_nr_db", 0),
            guc_w=secili.get("guc_w", 0),
            agirlik_kg=secili.get("agirlik_kg", 0),
            max_boru_m=secili.get("max_boru_m", 0),
            sivi_cap_mm=secili.get("sivi_cap_mm", 0),
            gaz_cap_mm=secili.get("gaz_cap_mm", 0),
        )

    # =================================================================
    #  DIŞ ÜNİTE SEÇİMİ
    # =================================================================
    def _dis_unite_sec(self, firma: str,
                        toplam_ic_kw: float) -> Optional[DisUnite]:
        aday = dis_uniteler(firma)
        if not aday:
            return None

        aday_sirali = sorted(aday, key=lambda u: max(u["kapasite_sog_kw"],
                                                       u["kapasite_isit_kw"]))

        for u in aday_sirali:
            kap = max(u["kapasite_sog_kw"], u["kapasite_isit_kw"])
            cr = toplam_ic_kw / kap if kap > 0 else 0
            if CR_MIN <= cr <= CR_MAX:
                return self._dis_unite_dict_to_obj(firma, u)

        logger.warning(f"CR aralığında dış ünite yok — en büyük seçildi "
                       f"(toplam iç: {toplam_ic_kw:.1f} kW)")
        return self._dis_unite_dict_to_obj(firma, aday_sirali[-1])

    def _alternatif_dis_unite(self, firma: str,
                                toplam_ic_kw: float,
                                sadece_ust: bool = False) -> Optional[DisUnite]:
        aday = dis_uniteler(firma)
        aday_sirali = sorted(aday, key=lambda u: max(u["kapasite_sog_kw"],
                                                       u["kapasite_isit_kw"]))

        for u in aday_sirali:
            kap = max(u["kapasite_sog_kw"], u["kapasite_isit_kw"])
            cr = toplam_ic_kw / kap if kap > 0 else 0
            if CR_MIN <= cr <= CR_UYARI_UST:
                if sadece_ust:
                    if cr < 1.0:
                        return self._dis_unite_dict_to_obj(firma, u)
                else:
                    return self._dis_unite_dict_to_obj(firma, u)
        return None

    @staticmethod
    def _dis_unite_dict_to_obj(firma: str, u: dict) -> DisUnite:
        from core.models.vrv import Refrigerant
        return DisUnite(
            firma=firma,
            model=u["model"],
            tip=DisUniteTipi(u["tip"]),
            refrigerant=Refrigerant(u.get("refrigerant", "R410A")),
            kapasite_sog_kw=u["kapasite_sog_kw"],
            kapasite_isit_kw=u["kapasite_isit_kw"],
            guc_sog_kw=u.get("guc_sog_kw", 0),
            guc_isit_kw=u.get("guc_isit_kw", 0),
            cop=u.get("cop", 3.5),
            eer=u.get("eer", 3.2),
            max_ic_unite=u.get("max_ic_unite", 16),
            agirlik_kg=u.get("agirlik_kg", 0),
            ses_db=u.get("ses_db", 0),
            besleme_faz=u.get("besleme_faz", 3),
        )


# =====================================================================
#  KISAYOL
# =====================================================================
def hesapla(sistem: VrvSistemi, diversite_orani: float = 1.0) -> SecimSonucu:
    return VrvSecimMotoru().hesapla(sistem, diversite_orani)