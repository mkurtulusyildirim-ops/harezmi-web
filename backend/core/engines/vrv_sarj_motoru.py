# core/engines/vrv_sarj_motoru.py
"""
VRV/VRF soğutucu akışkan ek şarj hesabı.

v3 (Faz 2+):
    * Kol bazlı şarj: her boru kolu ayrı hesaplanır
    * EN 378 güvenlik kontrolü: max izin verilen şarj
    * Kaçak senaryosu: en küçük mahal hacmi × LFL
    * Refrigerant sınıfı (A1/A2L)
    * Geriye uyumluluk: hiyerarşi yoksa eski davranış

R410A / R32 için sıvı hat uzunluğu × çap faktörü.

Kaynak:
    - Daikin VRV IV Kurulum Kılavuzu
    - EN 378-1:2016 (Soğutma sistemleri ve ısı pompaları — Güvenlik)
    - ASHRAE 15 (Safety Standard for Refrigeration Systems)
"""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import List, Dict

from core.models.vrv import VrvSistemi, BoruHatti, Refrigerant
from data.references.vrv_katalog import sarj_faktorleri

logger = logging.getLogger(__name__)


# =====================================================================
#  EN 378 — REFRIGERANT GÜVENLİK VERİLERİ
# =====================================================================
# LFL = Lower Flammability Limit (kg/m³)
# Sınıf:
#   A1   = düşük toksisite, yanıcı değil
#   A2L  = düşük toksisite, hafif yanıcı
#   B1   = yüksek toksisite, yanıcı değil
REFRIGERANT_GUVENLIK: Dict[str, dict] = {
    "R410A": {"sinif": "A1",  "lfl_kg_m3": 0.44, "max_fabrika_kg": 11.80},
    "R32":   {"sinif": "A2L", "lfl_kg_m3": 0.307, "max_fabrika_kg": 7.50},
    "R454B": {"sinif": "A2L", "lfl_kg_m3": 0.294, "max_fabrika_kg": 7.50},
    "R22":   {"sinif": "A1",  "lfl_kg_m3": None, "max_fabrika_kg": 0.0},  # yanıcı değil
}


@dataclass
class SarjDetay:
    hat: str
    cap_mm: float
    uzunluk_m: float
    faktor_kg_m: float
    katki_kg: float
    seviye: int = 0
    grup_id: str = ""
    kol_tipi: str = ""     # "ana" / "ara" / "brans"


@dataclass
class SarjSonucu:
    fabrika_sarj_kg: float = 0.0
    ek_sarj_kg: float = 0.0
    toplam_sarj_kg: float = 0.0
    sivi_hat_toplam_m: float = 0.0
    detaylar: List[SarjDetay] = field(default_factory=list)
    uyarilar: List[str] = field(default_factory=list)
    hiyerarsi_kullanildi: bool = False

    # EN 378 güvenlik
    refrigerant_sinifi: str = "A1"
    lfl_kg_m3: float = 0.44
    en378_max_izin_kg: float = 0.0
    en378_durum: str = "ok"            # "ok" / "uyari" / "kritik"
    en378_mesaji: str = ""
    en_kucuk_mahal_adi: str = ""
    en_kucuk_mahal_m3: float = 0.0


class VrvSarjMotoru:
    """Soğutucu akışkan ek şarj motoru."""

    def hesapla(self, sistem: VrvSistemi,
                 ilave_ic_unite_kg: float = 0.0) -> SarjSonucu:
        sonuc = SarjSonucu()

        if not sistem.secili_dis_unite:
            sonuc.uyarilar.append("Dış ünite seçilmemiş — şarj hesaplanamaz")
            return sonuc

        # Fabrika şarjı
        sonuc.fabrika_sarj_kg = self._fabrika_sarj_tahmini(
            sistem.secili_dis_unite.kapasite_max
        )

        # Refrigerant katsayıları
        faktorler = sarj_faktorleri(sistem.refrigerant.value)

        # Güvenlik verisi
        ref_value = sistem.refrigerant.value
        guvenlik = REFRIGERANT_GUVENLIK.get(
            ref_value, REFRIGERANT_GUVENLIK["R410A"])
        sonuc.refrigerant_sinifi = guvenlik["sinif"]
        sonuc.lfl_kg_m3 = guvenlik["lfl_kg_m3"] or 0.0

        ek_sarj = 0.0
        toplam_sivi_m = 0.0

        # --- 1) Ana sıvı hattı ---
        if sistem.ana_sivi_boru:
            bh = sistem.ana_sivi_boru
            faktor = faktorler.get(bh.cap_mm, 0.054)
            katki = bh.uzunluk_m * faktor
            ek_sarj += katki
            toplam_sivi_m += bh.uzunluk_m
            sonuc.detaylar.append(SarjDetay(
                hat=bh.etiket or "Ana Sıvı",
                cap_mm=bh.cap_mm,
                uzunluk_m=bh.uzunluk_m,
                faktor_kg_m=faktor,
                katki_kg=katki,
                seviye=0,
                grup_id="",
                kol_tipi="ana",
            ))

        # --- 2) Hiyerarşi — kol bazlı ---
        if sistem.hiyerarsi_var_mi() and sistem.seviye_borulari:
            sonuc.hiyerarsi_kullanildi = True
            for bh in sistem.seviye_borulari:
                if bh.tip != "sivi":
                    continue
                faktor = faktorler.get(bh.cap_mm, 0.054)
                katki = bh.uzunluk_m * faktor
                ek_sarj += katki
                toplam_sivi_m += bh.uzunluk_m
                sonuc.detaylar.append(SarjDetay(
                    hat=bh.etiket or "Seviye Sıvı",
                    cap_mm=bh.cap_mm,
                    uzunluk_m=bh.uzunluk_m,
                    faktor_kg_m=faktor,
                    katki_kg=katki,
                    seviye=bh.seviye,
                    grup_id=bh.grup_id,
                    kol_tipi="ara",
                ))

        # --- 3) Düz liste — branş boruları ---
        else:
            for bh in sistem.brans_borular:
                if bh.tip != "sivi":
                    continue
                faktor = faktorler.get(bh.cap_mm, 0.054)
                katki = bh.uzunluk_m * faktor
                ek_sarj += katki
                toplam_sivi_m += bh.uzunluk_m
                sonuc.detaylar.append(SarjDetay(
                    hat=bh.etiket or "Branş",
                    cap_mm=bh.cap_mm,
                    uzunluk_m=bh.uzunluk_m,
                    faktor_kg_m=faktor,
                    katki_kg=katki,
                    kol_tipi="brans",
                ))

        # --- 4) Toplam ---
        sonuc.ek_sarj_kg = ek_sarj + ilave_ic_unite_kg
        sonuc.toplam_sarj_kg = sonuc.fabrika_sarj_kg + sonuc.ek_sarj_kg
        sonuc.sivi_hat_toplam_m = toplam_sivi_m

        sistem.ek_sarj_kg = sonuc.ek_sarj_kg
        sistem.fabrika_sarj_kg = sonuc.fabrika_sarj_kg
        sistem.toplam_sarj_kg = sonuc.toplam_sarj_kg

        # --- 5) EN 378 güvenlik kontrolü ---
        self._en378_kontrol(sistem, sonuc, guvenlik)

        if sonuc.ek_sarj_kg > 100:
            sonuc.uyarilar.append(
                f"⚠️ Ek şarj çok yüksek ({sonuc.ek_sarj_kg:.1f} kg) — "
                f"boru uzunluğu/çaplarını kontrol edin"
            )

        return sonuc

    # =================================================================
    #  EN 378 GÜVENLİK
    # =================================================================
    def _en378_kontrol(self, sistem: VrvSistemi, sonuc: SarjSonucu,
                        guvenlik: dict) -> None:
        """
        EN 378-1:2016 — Soğutma sistemleri ve ısı pompaları güvenlik.
        Maximum izin verilen şarj = en küçük mahal hacmi × LFL.
        """
        # En küçük mahal bul
        en_kucuk_m3 = float("inf")
        en_kucuk_ad = ""
        for z in sistem.tum_zonalar():
            hacim = z.hacim_m3
            if hacim <= 0 and z.alan_m2 > 0:
                hacim = z.alan_m2 * 2.7  # tavan 2.7 m varsayımı
            if 0 < hacim < en_kucuk_m3:
                en_kucuk_m3 = hacim
                en_kucuk_ad = z.ad

        sonuc.en_kucuk_mahal_adi = en_kucuk_ad
        sonuc.en_kucuk_mahal_m3 = en_kucuk_m3 if en_kucuk_m3 != float("inf") else 0.0

        # Max izin (EN 378)
        lfl = guvenlik.get("lfl_kg_m3")
        if lfl is None:
            # Yanıcı değil (R22 vb.) — sınırsız (teorik)
            sonuc.en378_max_izin_kg = float("inf")
            sonuc.en378_durum = "ok"
            sonuc.en378_mesaji = (
                f"{sonuc.refrigerant_sinifi} sınıfı — yanıcı değil, "
                f"EN 378 LFL limiti yok."
            )
            return

        if sonuc.en_kucuk_mahal_m3 > 0:
            # EN 378: izin verilen max şarj = V × LFL (bazı standartlar 0.5 emniyet faktörü uygular)
            # Basit yaklaşım: max = V × LFL
            max_izin = sonuc.en_kucuk_mahal_m3 * lfl
            sonuc.en378_max_izin_kg = max_izin

            if sonuc.toplam_sarj_kg > max_izin:
                asim = sonuc.toplam_sarj_kg - max_izin
                sonuc.en378_durum = "kritik"
                sonuc.en378_mesaji = (
                    f"❌ KRİTİK: Toplam şarj {sonuc.toplam_sarj_kg:.2f} kg, "
                    f"EN 378 limiti {max_izin:.2f} kg'ı AŞIYOR "
                    f"(aşım: {asim:.2f} kg).\n"
                    f"   En küçük mahal: {sonuc.en_kucuk_mahal_adi} "
                    f"({sonuc.en_kucuk_mahal_m3:.1f} m³, LFL={lfl} kg/m³)\n"
                    f"   ÖNLEMLER: kaçak dedektörü, havalandırma artırma, "
                    f"veya sistem bölme (birden fazla dış ünite)"
                )
                sonuc.uyarilar.append(sonuc.en378_mesaji)
            elif sonuc.toplam_sarj_kg > max_izin * 0.75:
                sonuc.en378_durum = "uyari"
                sonuc.en378_mesaji = (
                    f"⚠️ Toplam şarj {sonuc.toplam_sarj_kg:.2f} kg, "
                    f"EN 378 limitinin %75'ini geçti "
                    f"({max_izin:.2f} kg).\n"
                    f"   Kaçak dedektörü önerilir."
                )
                sonuc.uyarilar.append(sonuc.en378_mesaji)
            else:
                sonuc.en378_durum = "ok"
                sonuc.en378_mesaji = (
                    f"✅ Toplam şarj {sonuc.toplam_sarj_kg:.2f} kg / "
                    f"EN 378 limiti {max_izin:.2f} kg — güvenli."
                )
        else:
            sonuc.en378_durum = "uyari"
            sonuc.en378_mesaji = (
                "⚠️ Mahal hacimleri tanımlı değil — EN 378 kontrolü yapılamadı."
            )

        # Fabrika şarjı ayrı kontrol
        max_fab = guvenlik.get("max_fabrika_kg", 11.80)
        if sonuc.fabrika_sarj_kg > max_fab:
            sonuc.uyarilar.append(
                f"❌ Fabrika şarjı {sonuc.fabrika_sarj_kg:.2f} kg > "
                f"izin verilen {max_fab:.2f} kg ({sonuc.refrigerant_sinifi})"
            )

    # =================================================================
    @staticmethod
    def _fabrika_sarj_tahmini(dis_kapasite_kw: float) -> float:
        if dis_kapasite_kw <= 15:
            return 4.5
        if dis_kapasite_kw <= 30:
            return 7.5
        if dis_kapasite_kw <= 60:
            return 12.0
        return 16.0


# =====================================================================
def hesapla(sistem: VrvSistemi, ilave_ic_unite_kg: float = 0.0) -> SarjSonucu:
    return VrvSarjMotoru().hesapla(sistem, ilave_ic_unite_kg)