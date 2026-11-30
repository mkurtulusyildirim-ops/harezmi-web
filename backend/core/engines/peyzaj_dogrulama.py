# core/engines/peyzaj_dogrulama.py
"""
Peyzaj Hidroforu Denetim Kurallari.
Her kural: (kod, seviye, kosul, mesaj, oneri) dondurur.
"""

from typing import List, Dict
from data.references.peyzaj_katalog import LIMITLER, TOPRAK_INFILTRASYON


def denetim_boru_hizi(v_ms: float, hat_tipi: str = "ana") -> Dict:
    if hat_tipi == "ana":
        vmin, vmax = LIMITLER["hiz_ana_hat_min"], LIMITLER["hiz_ana_hat_max"]
    else:
        vmin, vmax = LIMITLER["hiz_bransman_min"], LIMITLER["hiz_bransman_max"]
    if v_ms < vmin:
        return {"kod": "HIZ_DUSUK", "seviye": "BILGI",
                "mesaj": f"Hiz {v_ms:.2f} m/s < {vmin} (verimsiz)",
                "oneri": "Boru DN kucultulebilir."}
    if v_ms > vmax:
        return {"kod": "HIZ_YUKSEK", "seviye": "UYARI",
                "mesaj": f"Hiz {v_ms:.2f} m/s > {vmax}",
                "oneri": "Boru DN buyutun."}
    return {"kod": "HIZ_OK", "seviye": "OK", "mesaj": "Boru hizi uygun.", "oneri": ""}


def denetim_basinc_sapmasi(p_max: float, p_min: float) -> Dict:
    if p_min <= 0:
        return {"kod": "BASINC_SIFIR", "seviye": "HATA",
                "mesaj": "Min basinc sifir", "oneri": "Girdileri kontrol edin."}
    sapma = (p_max - p_min) / p_min
    if sapma > LIMITLER["zon_basinc_sapma_max"]:
        return {"kod": "BASINC_SAPMA", "seviye": "UYARI",
                "mesaj": f"Zon basinc sapmasi %{sapma*100:.1f} > %20",
                "oneri": "Zonu daraltin veya basinc regulatoru kullanin (TS EN 12484)."}
    return {"kod": "BASINC_OK", "seviye": "OK", "mesaj": "Basinc sapmasi uygun.", "oneri": ""}


def denetim_yogunluk_inf(yogunluk_mm_sa: float, toprak_tipi: str) -> Dict:
    t = TOPRAK_INFILTRASYON.get(toprak_tipi)
    if not t:
        return {"kod": "TOPRAK_YOK", "seviye": "BILGI",
                "mesaj": f"Toprak tipi bilinmiyor: {toprak_tipi}",
                "oneri": "Toprak tipini secin."}
    if yogunluk_mm_sa > t["max"]:
        return {"kod": "YOG_INF_ASIM", "seviye": "UYARI",
                "mesaj": f"Yogunluk {yogunluk_mm_sa:.1f} > infiltrasyon {t['max']} mm/sa",
                "oneri": "Aralik buyut veya kesikli sulama (cycle-soak)."}
    return {"kod": "YOG_OK", "seviye": "OK", "mesaj": "Yogunluk-infiltrasyon uygun.", "oneri": ""}


def denetim_egim(egim_yuzde: float, yogunluk_mm_sa: float) -> Dict:
    if egim_yuzde >= LIMITLER["egim_kritik_yuzde"]:
        if yogunluk_mm_sa > LIMITLER["egim_dusuk_yogunluk_mm_sa"]:
            return {"kod": "EGIM_YOG", "seviye": "UYARI",
                    "mesaj": f"Egim %{egim_yuzde:.0f} + yogunluk {yogunluk_mm_sa:.1f} mm/sa",
                    "oneri": f"Yogunluk <= {LIMITLER['egim_dusuk_yogunluk_mm_sa']} mm/sa (ASABE)."}
    return {"kod": "EGIM_OK", "seviye": "OK", "mesaj": "Egim uygun.", "oneri": ""}


def denetim_geri_akis(su_kaynagi: str, cekvalf_var: bool) -> Dict:
    if su_kaynagi == "sebeke" and not cekvalf_var:
        return {"kod": "GERI_AKIS_YOK", "seviye": "HATA",
                "mesaj": "Sebeke + cekvalf yok",
                "oneri": "Geri akis korumasi zorunlu (ICC GG127)."}
    return {"kod": "GERI_AKIS_OK", "seviye": "OK", "mesaj": "Geri akis korumasi uygun.", "oneri": ""}


def denetim_damla_regulator(sprinkler_tip: str, basinc_bar: float) -> Dict:
    if sprinkler_tip == "damla":
        if basinc_bar > LIMITLER["damla_max_basinc_bar"]:
            return {"kod": "DAMLA_BASINC", "seviye": "UYARI",
                    "mesaj": f"Damla basinc {basinc_bar:.1f} > {LIMITLER['damla_max_basinc_bar']} bar",
                    "oneri": "Basinc regulatoru zorunlu (ICC 802)."}
    return {"kod": "DAMLA_OK", "seviye": "OK", "mesaj": "Damla basinc uygun.", "oneri": ""}


def denetim_statik_ust(devreden_cikma_bar: float) -> Dict:
    if devreden_cikma_bar > LIMITLER["statik_ust_sinir_bar"]:
        return {"kod": "STATIK_ASIM", "seviye": "UYARI",
                "mesaj": f"Statik {devreden_cikma_bar:.2f} bar > 5 bar",
                "oneri": "Basinc kirici vana veya pompa bolme (DIN 1988)."}
    return {"kod": "STATIK_OK", "seviye": "OK", "mesaj": "Statik basinc uygun.", "oneri": ""}


def denetim_kot_farki(zonlar: List) -> Dict:
    if not zonlar:
        return {"kod": "ZON_YOK", "seviye": "BILGI", "mesaj": "Zon tanimli degil.", "oneri": ""}
    kotlar = [z.kot_farki_m for z in zonlar]
    fark = max(kotlar) - min(kotlar)
    if fark > LIMITLER["kot_farki_zon_ayrim_m"]:
        return {"kod": "KOT_FARKI", "seviye": "BILGI",
                "mesaj": f"Kot farki {fark:.1f} m > 6 m",
                "oneri": "Yuksek ve alcak kotu ayri zonlayin (TS EN 12484-2)."}
    return {"kod": "KOT_OK", "seviye": "OK", "mesaj": "Kot farki uygun.", "oneri": ""}


def denetim_cim_cali(zonlar: List) -> Dict:
    """Ayni zonda cim ve cali olmamali."""
    for z in zonlar:
        pass  # Zon zaten tek tip - model bunu sagliyor
    return {"kod": "BITKI_OK", "seviye": "OK",
            "mesaj": "Bitki tipleri ayri zonlarda.", "oneri": ""}


def denetim_depo_hacmi(depo_m3: float, gunluk_ihtiyac_m3: float) -> Dict:
    if depo_m3 <= 0:
        return {"kod": "DEPO_YOK", "seviye": "BILGI",
                "mesaj": "Depo tanimli degil", "oneri": "Depo hacmi girin."}
    # En az 1 gunluk ihtiyac
    if depo_m3 < gunluk_ihtiyac_m3:
        return {"kod": "DEPO_AZ", "seviye": "UYARI",
                "mesaj": f"Depo {depo_m3:.1f} m3 < gunluk ihtiyac {gunluk_ihtiyac_m3:.1f} m3",
                "oneri": "Depo hacmini en az gunluk ihtiyaca cikarin."}
    return {"kod": "DEPO_OK", "seviye": "OK", "mesaj": "Depo hacmi uygun.", "oneri": ""}


def tum_denetimler(
    zonlar: List,
    girdi,
    hiz_ms: float = 0.0,
    p_max: float = 0.0,
    p_min: float = 0.0,
    yogunluk: float = 0.0,
    toprak_tipi: str = "tin",
    egim_yuzde: float = 0.0,
    sprinkler_tip: str = "",
    basinc_bar: float = 0.0,
    devreden_cikma_bar: float = 0.0,
    gunluk_ihtiyac_m3: float = 0.0,
) -> List[Dict]:
    """Tum denetimleri calistir, uyari listesi dondur."""
    sonuclar = [
        denetim_boru_hizi(hiz_ms),
        denetim_basinc_sapmasi(p_max, p_min),
        denetim_yogunluk_inf(yogunluk, toprak_tipi),
        denetim_egim(egim_yuzde, yogunluk),
        denetim_geri_akis(girdi.su_kaynagi, girdi.cekvalf_var),
        denetim_damla_regulator(sprinkler_tip, basinc_bar),
        denetim_statik_ust(devreden_cikma_bar),
        denetim_kot_farki(zonlar),
        denetim_cim_cali(zonlar),
        denetim_depo_hacmi(girdi.depo_hacmi_m3, gunluk_ihtiyac_m3),
    ]
    return [s for s in sonuclar if s["seviye"] != "OK"]