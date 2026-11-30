"""Peyzaj hidroforu hesabına denetim kurallarını bağlar.

Masaüstü ``core.engines.peyzaj_dogrulama`` modülü web'e kopyalanmıştı
ancak hiçbir hesap yolundan çağrılmıyordu. Bu sarmalayıcı motorun kendi
uyarılarına standart/limit denetimlerini ekler.
"""
from __future__ import annotations

from typing import Any, List

from core.models.peyzaj_hidrofor import BitkiAlani, HidroforGirdi, ZonBilgisi


def _denetimler(sonuc: dict, zonlar: list, girdi: Any, sprinkler_p_bar: float) -> list[dict]:
    from core.engines.peyzaj_dogrulama import tum_denetimler
    from core.engines.peyzaj_hidrofor_motoru import PeyzajHidroforMotoru
    from data.references.peyzaj_katalog import SPRINKLER_KATALOGU

    if not zonlar:
        return []
    motor = PeyzajHidroforMotoru()
    kritik = max(zonlar, key=lambda z: z.kritik_hat_uzunluk_m + z.kot_farki_m * 3)
    hidrolik = motor.hidrolik_hesap(kritik, float(sonuc.get("toplam_debi_m3_saat") or 0))
    zon_detayi = next((z for z in sonuc.get("zonlar", []) if z.get("zon_no") == kritik.zon_no), {})
    # Zonlar arasındaki gerekli basınç farkı (kot + sprinkler işletme basıncı).
    gerekli_basinc = [sprinkler_p_bar + z.kot_farki_m * 0.0980665 for z in zonlar]
    return tum_denetimler(
        zonlar=zonlar,
        girdi=girdi,
        hiz_ms=float(hidrolik.get("v_ms") or 0),
        p_max=max(gerekli_basinc) if gerekli_basinc else 0.0,
        p_min=min(gerekli_basinc) if gerekli_basinc else 0.0,
        yogunluk=float(zon_detayi.get("yogunluk_mm_saat") or 0),
        toprak_tipi=kritik.toprak_tipi,
        egim_yuzde=kritik.egim_yuzde,
        sprinkler_tip=str(SPRINKLER_KATALOGU.get(kritik.sprinkler_kod, {}).get("tip", "")),
        basinc_bar=sprinkler_p_bar,
        devreden_cikma_bar=float(sonuc.get("devreden_cikma_bar") or 0),
        gunluk_ihtiyac_m3=float(sonuc.get("toplam_su_ihtiyaci_m3_gun") or 0),
    )


def hesapla_denetimli(bitkiler: List[BitkiAlani], zonlar: List[ZonBilgisi],
                      girdi: HidroforGirdi, sprinkler_p_bar: float = 3.0):
    """Motor sonucunu döndürür ve denetim bulgularını sonuca ekler."""
    from core.engines.peyzaj_hidrofor_motoru import PeyzajHidroforMotoru
    from backend.app.registry import clean

    sonuc = PeyzajHidroforMotoru().hesapla(bitkiler, zonlar, girdi, sprinkler_p_bar)
    veri = clean(sonuc)
    bulgular = _denetimler(veri, zonlar, girdi, sprinkler_p_bar)
    mevcut = {(u.get("kod"), u.get("mesaj")) for u in veri.get("uyarilar", []) if isinstance(u, dict)}
    for bulgu in bulgular:
        anahtar = (bulgu.get("kod"), bulgu.get("mesaj"))
        if anahtar not in mevcut:
            veri.setdefault("uyarilar", []).append(bulgu)
            mevcut.add(anahtar)
    if any(b.get("seviye") == "HATA" for b in bulgular):
        veri["hata_var"] = True
        veri["basarili"] = False
    veri["dogrulama"] = bulgular
    veri["dogrulama_ozeti"] = {
        "toplam": len(bulgular),
        "hata": sum(1 for b in bulgular if b.get("seviye") == "HATA"),
        "uyari": sum(1 for b in bulgular if b.get("seviye") == "UYARI"),
        "bilgi": sum(1 for b in bulgular if b.get("seviye") == "BILGI"),
    }
    return veri
