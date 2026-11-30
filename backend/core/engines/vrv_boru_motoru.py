# core/engines/vrv_boru_motoru.py
"""
VRV/VRF boru hattı hesabı.

v3 (Faz 2+):
    * Kol bazlı detay: her çocuk için ayrı boru kolu
    * Akıllı refnet ataması: sadece dallanma olan gruplara refnet
    * Seviye + kol detayları rapor/UI için
    * Geriye uyumluluk: hiyerarşi yoksa eski davranış

Kapsam:
    - Ana sıvı/gaz hattı çapı
    - Branş boruları
    - Eşdeğer uzunluk
    - Limit kontrolü
    - Oil trap önerisi
    - Hiyerarşik kol bazlı çaplar
"""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import List, Optional, Dict

from core.models.vrv import (
    VrvSistemi, BoruHatti, Refnet, Zona, ZonGrubu,
)
from data.references.vrv_limitleri import (
    BORU_LIMITLERI, OIL_TRAP_ARALIK_M,
    ANA_SIVI_CAP_DIS_KAPASITE, ANA_GAZ_CAP_DIS_KAPASITE,
    BRANS_SIVI_CAP_IC_KAPASITE, BRANS_GAZ_CAP_IC_KAPASITE,
)

logger = logging.getLogger(__name__)


SONRAKI_CAP = {
    6.35: 9.52, 9.52: 12.70, 12.70: 15.88,
    15.88: 19.05, 19.05: 22.20, 22.20: 25.40,
    25.40: 28.58, 28.58: 34.93, 34.93: 41.28,
}


@dataclass
class KolDetay:
    """Bir boru kolu (grup → çocuklar arası)."""
    grup_id: str
    grup_adi: str
    seviye: int
    tip: str                            # "ana" / "ara" / "brans"
    sivi_cap_mm: float
    gaz_cap_mm: float
    uzunluk_m: float
    alt_toplam_kapasite_kw: float
    cocuk_sayisi: int = 0
    refnet_model: str = ""
    refnet_baglanti_sayisi: int = 0


@dataclass
class BoruSonucu:
    ana_sivi_cap_mm: float = 0.0
    ana_gaz_cap_mm: float = 0.0
    toplam_esdeger_uzunluk_m: float = 0.0
    toplam_gercek_uzunluk_m: float = 0.0
    oil_trap_sayisi: int = 0
    limit_ihlalleri: List[str] = field(default_factory=list)
    cozum_onerileri: List[str] = field(default_factory=list)
    uyarilar: List[str] = field(default_factory=list)

    # v3 — kol bazlı
    kol_detaylari: List[KolDetay] = field(default_factory=list)
    hiyerarsi_kullanildi: bool = False


class VrvBoruMotoru:
    """Boru çapı + limit kontrol motoru."""

    def hesapla(self, sistem: VrvSistemi,
                 dis_unite_ic_mesafe_m: float = 30.0,
                 ana_hat_uzunluk_m: float = 40.0,
                 kot_farki_dis_ic_m: float = 10.0,
                 ic_unite_ic_mesafe_m: float = 3.0,
                 dikey_hat_m: float = 0.0) -> BoruSonucu:
        sonuc = BoruSonucu()
        firma = sistem.firma
        limitler = BORU_LIMITLERI.get(firma, BORU_LIMITLERI["Daikin"])

        if not sistem.secili_dis_unite:
            sonuc.uyarilar.append("❌ Dış ünite seçilmemiş — boru çapı hesaplanamaz")
            return sonuc

        # Ana hat çapları
        dis_kap = sistem.secili_dis_unite.kapasite_max
        sonuc.ana_sivi_cap_mm = self._cap_bul(dis_kap, ANA_SIVI_CAP_DIS_KAPASITE)
        sonuc.ana_gaz_cap_mm = self._cap_bul(dis_kap, ANA_GAZ_CAP_DIS_KAPASITE)

        # Hiyerarşi varsa kol bazlı hesap
        if sistem.hiyerarsi_var_mi() and sistem.kok_grup is not None:
            sonuc.hiyerarsi_kullanildi = True
            self._hiyerarsi_kol_hesapla(
                sistem, sonuc, firma,
                ana_hat_uzunluk_m, ic_unite_ic_mesafe_m,
            )
        else:
            # Düz liste — eski davranış
            self._duz_liste_hesapla(
                sistem, sonuc, firma,
                ana_hat_uzunluk_m, ic_unite_ic_mesafe_m,
            )

        # Oil trap
        if dikey_hat_m > 0:
            aralik = OIL_TRAP_ARALIK_M.get(firma, 10.0)
            sonuc.oil_trap_sayisi = max(1, int(dikey_hat_m // aralik))

        # Limit kontrolleri
        self._limit_kontrol(sistem, sonuc, limitler,
                             dis_unite_ic_mesafe_m, ana_hat_uzunluk_m,
                             kot_farki_dis_ic_m, ic_unite_ic_mesafe_m,
                             dikey_hat_m)

        # Sistem nesnesine yaz (ana hatlar)
        sistem.ana_sivi_boru = BoruHatti(
            cap_mm=sonuc.ana_sivi_cap_mm,
            uzunluk_m=ana_hat_uzunluk_m,
            tip="sivi",
            etiket="Ana Sıvı Hattı",
        )
        sistem.ana_gaz_boru = BoruHatti(
            cap_mm=sonuc.ana_gaz_cap_mm,
            uzunluk_m=ana_hat_uzunluk_m,
            tip="gaz",
            etiket="Ana Gaz Hattı",
        )

        # Kol detaylarından seviye_borulari üret (rapor için)
        sistem.seviye_borulari = [
            BoruHatti(
                cap_mm=k.sivi_cap_mm,
                uzunluk_m=k.uzunluk_m,
                tip="sivi",
                etiket=f"{k.grup_adi} / {k.tip}",
                seviye=k.seviye,
                grup_id=k.grup_id,
            )
            for k in sonuc.kol_detaylari
            if k.tip != "ana"  # ana hattı ayrıca ekledik
        ]

        return sonuc

    # =================================================================
    #  HİYERARŞİ — KOL BAZLI HESAP (v3)
    # =================================================================
    def _hiyerarsi_kol_hesapla(self, sistem: VrvSistemi, sonuc: BoruSonucu,
                                firma: str, ana_uzunluk: float,
                                ic_ic_mesafe: float) -> None:
        """
        Her grup için:
          * Parent'tan gelen "kendi kolu" — SADECE BİR KEZ
          * Parent rolünde çocuklarına giden kollar
          * Kendi zonalarına giden branş kolları

        Kural: Bir kol, kaynağı olan grupta yazılır.
        - Ana hat (dış ünite → kök): kök grubun yürüyüşünde
        - Ara kol (parent → child): parent'ın child döngüsünde
        - Branş kol (grup → iç ünite): grubun zona döngüsünde
        """
        sistem.refnetler.clear()

        # KÖK grubu işlerken "ana hat" için özel durum
        def _yuru(grup: ZonGrubu, parent_kapasitesi: float = 0.0) -> None:
            alt_kap = grup.toplam_ic_kapasite_kw()
            if alt_kap <= 0:
                # Çocukları dolaş
                for alt in grup.alt_gruplar:
                    _yuru(alt, alt_kap)
                return

            cocuk_sayisi = len(grup.alt_gruplar) + len(grup.zonalar)

            # === ANA HAT — sadece kök için (dış üniteden gelir) ===
            if grup.seviye == 0:
                sivi_cap = self._cap_bul(alt_kap, ANA_SIVI_CAP_DIS_KAPASITE)
                gaz_cap = self._cap_bul(alt_kap, ANA_GAZ_CAP_DIS_KAPASITE)

                # Refnet gerekli mi? (kök 2+ çocuk)
                refnet_model = ""
                refnet_baglanti = 0
                if cocuk_sayisi >= 2:
                    refnet_obj = self._refnet_sec(firma, alt_kap, cocuk_sayisi)
                    if refnet_obj:
                        refnet_obj.seviye = grup.seviye
                        refnet_obj.grup_id = grup.id
                        refnet_obj.alt_toplam_kapasite_kw = alt_kap
                        sistem.refnetler.append(refnet_obj)
                        refnet_model = refnet_obj.model
                        refnet_baglanti = refnet_obj.baglanti_sayisi

                sonuc.kol_detaylari.append(KolDetay(
                    grup_id=grup.id,
                    grup_adi=grup.ad,
                    seviye=0,
                    tip="ana",
                    sivi_cap_mm=sivi_cap,
                    gaz_cap_mm=gaz_cap,
                    uzunluk_m=ana_uzunluk,
                    alt_toplam_kapasite_kw=alt_kap,
                    cocuk_sayisi=cocuk_sayisi,
                    refnet_model=refnet_model,
                    refnet_baglanti_sayisi=refnet_baglanti,
                ))

            # === ÇOCUK KOLLARI — parent rolünde ===
            # Her alt gruba giden ayrı kol (ara)
            for alt in grup.alt_gruplar:
                cocuk_kap = alt.toplam_ic_kapasite_kw()
                if cocuk_kap <= 0:
                    continue

                cocuk_sivi = self._cap_bul(cocuk_kap, BRANS_SIVI_CAP_IC_KAPASITE)
                cocuk_gaz = self._cap_bul(cocuk_kap, BRANS_GAZ_CAP_IC_KAPASITE)

                # Alt grubun çocuk sayısı (refnet için)
                alt_cocuk_sayisi = len(alt.alt_gruplar) + len(alt.zonalar)

                # Bu alt gruba refnet gerekli mi?
                refnet_model = ""
                refnet_baglanti = 0
                if alt_cocuk_sayisi >= 2:
                    refnet_obj = self._refnet_sec(firma, cocuk_kap, alt_cocuk_sayisi)
                    if refnet_obj:
                        refnet_obj.seviye = alt.seviye
                        refnet_obj.grup_id = alt.id
                        refnet_obj.alt_toplam_kapasite_kw = cocuk_kap
                        sistem.refnetler.append(refnet_obj)
                        refnet_model = refnet_obj.model
                        refnet_baglanti = refnet_obj.baglanti_sayisi

                sonuc.kol_detaylari.append(KolDetay(
                    grup_id=alt.id,                    # kolun hedefi (alt grup)
                    grup_adi=f"{grup.ad} → {alt.ad}",
                    seviye=alt.seviye,
                    tip="ara",
                    sivi_cap_mm=cocuk_sivi,
                    gaz_cap_mm=cocuk_gaz,
                    uzunluk_m=ic_ic_mesafe,
                    alt_toplam_kapasite_kw=cocuk_kap,
                    cocuk_sayisi=alt_cocuk_sayisi,
                    refnet_model=refnet_model,
                    refnet_baglanti_sayisi=refnet_baglanti,
                ))

            # Her zonaya giden branş kolu
            for z in grup.zonalar:
                z_kap = z.toplam_ic_kapasite_kw
                if z_kap <= 0:
                    continue
                uniteler = z.ic_uniteler or (
                    [z.secili_ic_unite] if z.secili_ic_unite else [])
                for i, u in enumerate(uniteler):
                    u_kap = u.kapasite_max
                    u_sivi = self._cap_bul(u_kap, BRANS_SIVI_CAP_IC_KAPASITE)
                    u_gaz = self._cap_bul(u_kap, BRANS_GAZ_CAP_IC_KAPASITE)
                    ad = f"{grup.ad} → {z.ad}"
                    if len(uniteler) > 1:
                        ad += f" (İÜ-{i+1})"
                    sonuc.kol_detaylari.append(KolDetay(
                        grup_id=grup.id,
                        grup_adi=ad,
                        seviye=grup.seviye + 1,
                        tip="brans",
                        sivi_cap_mm=u_sivi,
                        gaz_cap_mm=u_gaz,
                        uzunluk_m=ic_ic_mesafe * 0.6,   # branş kısa
                        alt_toplam_kapasite_kw=u_kap,
                        cocuk_sayisi=0,
                    ))

            # Alt gruplara in (recursive)
            for alt in grup.alt_gruplar:
                _yuru(alt, alt_kap)

        _yuru(sistem.kok_grup, 0.0)
    # =================================================================
    #  DÜZ LİSTE HESABI (geriye uyumlu)
    # =================================================================
    def _duz_liste_hesapla(self, sistem: VrvSistemi, sonuc: BoruSonucu,
                            firma: str, ana_uzunluk: float,
                            ic_ic_mesafe: float) -> None:
        toplam_ic = sistem.toplam_ic_kapasite_kw()
        cocuk_sayisi = len(sistem.zonalar)

        sivi_cap = self._cap_bul(toplam_ic, ANA_SIVI_CAP_DIS_KAPASITE)
        gaz_cap = self._cap_bul(toplam_ic, ANA_GAZ_CAP_DIS_KAPASITE)

        sonuc.kol_detaylari.append(KolDetay(
            grup_id="",
            grup_adi="Sistem (düz liste)",
            seviye=0,
            tip="ana",
            sivi_cap_mm=sivi_cap,
            gaz_cap_mm=gaz_cap,
            uzunluk_m=ana_uzunluk,
            alt_toplam_kapasite_kw=toplam_ic,
            cocuk_sayisi=cocuk_sayisi,
        ))

    # =================================================================
    #  REFNET SEÇİMİ
    # =================================================================
    def _refnet_sec(self, firma: str, kapasite_kw: float,
                     cocuk_sayisi: int) -> Optional[Refnet]:
        try:
            from data.references.vrv_katalog import refnetler
        except ImportError:
            logger.warning("refnetler kataloğu bulunamadı")
            return None

        aday = refnetler(firma)
        if not aday:
            return None

        uygun = [
            r for r in aday
            if r.get("baglanti_sayisi", 0) >= cocuk_sayisi
            and r.get("max_toplam_kapasite_kw", 0) >= kapasite_kw
        ]

        if not uygun:
            uygun = sorted(aday, key=lambda r: r.get("max_toplam_kapasite_kw", 0),
                            reverse=True)[:1]

        if not uygun:
            return None

        secili = min(uygun, key=lambda r: r.get("max_toplam_kapasite_kw", 0))

        return Refnet(
            firma=firma,
            model=secili["model"],
            tip=secili.get("tip", "joint"),
            baglanti_sayisi=secili.get("baglanti_sayisi", 2),
            max_toplam_kapasite_kw=secili.get("max_toplam_kapasite_kw", 0),
            esdeger_uzunluk_m=secili.get("esdeger_uzunluk_m", 0.5),
        )

    # =================================================================
    #  LİMİT KONTROLÜ
    # =================================================================
    def _limit_kontrol(self, sistem, sonuc, limitler,
                        dis_ic_mesafe, ana_uzunluk, kot_farki,
                        ic_ic_mesafe, dikey_hat) -> None:
        if sonuc.hiyerarsi_kullanildi and sonuc.kol_detaylari:
            toplam_gercek = sum(k.uzunluk_m for k in sonuc.kol_detaylari)
            toplam_esdeger = toplam_gercek * 1.15
        else:
            ana_esdeger = ana_uzunluk * 1.15
            refnet_esdeger = sum(r.esdeger_uzunluk_m for r in sistem.refnetler)
            brans_sayisi = max(len(sistem.tum_zonalar()) - 1, 0)
            toplam_esdeger = ana_esdeger + refnet_esdeger + brans_sayisi * ic_ic_mesafe
            toplam_gercek = ana_uzunluk + brans_sayisi * ic_ic_mesafe

        sonuc.toplam_esdeger_uzunluk_m = toplam_esdeger
        sonuc.toplam_gercek_uzunluk_m = toplam_gercek

        if toplam_esdeger > limitler["max_esdeger_uzunluk_m"]:
            asim = toplam_esdeger - limitler["max_esdeger_uzunluk_m"]
            sonuc.limit_ihlalleri.append(
                f"❌ Eşdeğer uzunluk {toplam_esdeger:.1f} m > "
                f"limit {limitler['max_esdeger_uzunluk_m']} m (aşım: {asim:.1f} m)"
            )
            sonuc.cozum_onerileri.extend(self._uzunluk_cozumleri(
                asim, sonuc.ana_sivi_cap_mm, sonuc.ana_gaz_cap_mm))

        if toplam_gercek > limitler["max_gercek_uzunluk_m"]:
            asim = toplam_gercek - limitler["max_gercek_uzunluk_m"]
            sonuc.limit_ihlalleri.append(
                f"❌ Gerçek uzunluk {toplam_gercek:.1f} m > "
                f"limit {limitler['max_gercek_uzunluk_m']} m (aşım: {asim:.1f} m)"
            )

        if dis_ic_mesafe > limitler["max_ic_uzaklik_m"]:
            asim = dis_ic_mesafe - limitler["max_ic_uzaklik_m"]
            sonuc.limit_ihlalleri.append(
                f"❌ En uzak iç ünite {dis_ic_mesafe:.1f} m > "
                f"limit {limitler['max_ic_uzaklik_m']} m (aşım: {asim:.1f} m)"
            )
            sonuc.cozum_onerileri.extend(
                self._ic_uzaklik_cozumleri(asim, len(sistem.refnetler)))

        if abs(kot_farki) > limitler["max_kot_farki_dis_ic_m"]:
            asim = abs(kot_farki) - limitler["max_kot_farki_dis_ic_m"]
            yon = "üstünde" if kot_farki > 0 else "altında"
            sonuc.limit_ihlalleri.append(
                f"❌ Kot farkı {abs(kot_farki):.1f} m > "
                f"limit {limitler['max_kot_farki_dis_ic_m']} m "
                f"(aşım: {asim:.1f} m, iç üniteler dış ünitenin {yon})"
            )

        if toplam_gercek < limitler["min_boru_uzunluk_m"]:
            sonuc.uyarilar.append(
                f"⚠️ Toplam hat çok kısa ({toplam_gercek:.1f} m < "
                f"{limitler['min_boru_uzunluk_m']} m) — titreşim/ses riski"
            )

    def _uzunluk_cozumleri(self, asim_m, sivi_cap, gaz_cap) -> List[str]:
        sivi_ust = SONRAKI_CAP.get(sivi_cap, sivi_cap * 1.2)
        gaz_ust = SONRAKI_CAP.get(gaz_cap, gaz_cap * 1.2)
        return [
            f"• Boru çaplarını büyütün: sıvı Ø{sivi_cap:.2f}→Ø{sivi_ust:.2f}, "
            f"gaz Ø{gaz_cap:.2f}→Ø{gaz_ust:.2f}",
            "• Ara refnet (Y-joint) ekleyin",
            f"• Dış üniteyi yaklaştırın (~{asim_m:.0f} m azaltın)",
        ]

    def _ic_uzaklik_cozumleri(self, asim_m, mevcut_refnet) -> List[str]:
        return [
            f"• Ara refnet ekleyin (mevcut: {mevcut_refnet})",
            "• En uzak zonayı 2 küçük iç üniteye bölün",
            f"• Dış üniteyi {asim_m:.0f} m en uzak zoneye yaklaştırın",
        ]

    def _kot_farki_cozumleri(self, kot_farki, asim_m) -> List[str]:
        coz = []
        if kot_farki > 0:
            coz.append("• Dış üniteyi üst kata taşıyın")
        else:
            coz.append("• Dış üniteyi alt kata taşıyın")
        coz.append(f"• Dikey hattı {asim_m:.0f} m azaltın")
        return coz

    # =================================================================
    def brans_borulari(self, sistem: VrvSistemi) -> Dict[str, Dict]:
        sonuc = {}
        for zona in sistem.tum_zonalar():
            uniteler = zona.ic_uniteler or (
                [zona.secili_ic_unite] if zona.secili_ic_unite else [])
            if not uniteler:
                continue
            detaylar = []
            for u in uniteler:
                kap = u.kapasite_max
                detaylar.append({
                    "model": u.model,
                    "kapasite_kw": kap,
                    "sivi_cap_mm": self._cap_bul(kap, BRANS_SIVI_CAP_IC_KAPASITE),
                    "gaz_cap_mm": self._cap_bul(kap, BRANS_GAZ_CAP_IC_KAPASITE),
                })
            sonuc[zona.ad] = {
                "uniteler": detaylar,
                "toplam_kapasite_kw": zona.toplam_ic_kapasite_kw,
            }
        return sonuc

    @staticmethod
    def _cap_bul(kapasite_kw: float, tablo: Dict[float, float]) -> float:
        for ust_sinir in sorted(tablo.keys()):
            if kapasite_kw <= ust_sinir:
                return tablo[ust_sinir]
        return list(tablo.values())[-1]


# =====================================================================
def hesapla(sistem: VrvSistemi, **kwargs) -> BoruSonucu:
    return VrvBoruMotoru().hesapla(sistem, **kwargs)