# core/engines/yangin_motoru.py
"""
Yangın tesisatı sistemleri hesap motoru.

10 alt-modül için saf hesap metotları:
  1) hidrant_hesapla          → debi, çap, hidrolik, pompa basıncı
  2) sprinkler_hesapla        → yerleşim, debi, basınç
  3) algilama_hesapla         → dedektör, buton, siren, loop
  4) boru_capi_hesapla        → kademeli Hazen-Williams
  5) damper_hesapla           → standart ölçü seçimi
  6) dolap_hesapla            → debi, çap, hidrolik
  7) hidrolik_hesapla         → sprinkler + dolap + hidrant entegre
  8) pompa_hesapla            → nominal, churn, jokey, test hattı
  9) gazli_hesapla            → gaz ağırlığı, tüp sayısı, nozul
  10) depo_hesapla            → net/brüt hacim, modüler boyut

Bu motor UI'yi BİLMEZ. Sadece model alır, sonuç döner.

Standartlar:
  * NFPA 13 (Sprinkler)
  * NFPA 14 (Yangın dolabı)
  * NFPA 20 (Yangın pompası)
  * NFPA 22 (Su deposu)
  * NFPA 24 (Hidrant)
  * NFPA 72 (Algılama)
  * NFPA 80 (Damper)
  * NFPA 2001 (Gazlı söndürme)
  * TS 9812 / TS EN 12845 / TS EN 671
  * EN 54 / EN 1366-2
  * ISO 14520

Düzenleme notu (01.10.2026):
  * İlk sürüm — damıtma sonrası temiz yapı
  * Hazen-Williams (NFPA standart, bar birim)
  * Havuz kalıbı orkestrasyon (varsayılan kontrolü)
  * Her hesap yanında kendi rapor metodu
"""

from __future__ import annotations
import math
import logging
from typing import List, Dict, Any, Tuple

from core.models.yangin import (
    # Modül 1: Hidrant
    HidrantGirdi, HidrantSonucu,
    # Modül 2: Sprinkler
    SprinklerGirdi, SprinklerSonucu,
    # Modül 3: Algılama
    AlgilamaGirdi, AlgilamaSonucu,
    # Modül 4: Boru Çapı
    BoruCapiGirdi, BoruCapiSonucu, BoruBolumu,
    # Modül 5: Damper
    DamperGirdi, DamperSonucu,
    # Modül 6: Dolap
    DolapGirdi, DolapSonucu,
    # Modül 7: Hidrolik
    HidrolikGirdi, HidrolikSonucu,
    # Modül 8: Pompa
    PompaGirdi, PompaSonucu,
    # Modül 9: Gazlı
    GazliGirdi, GazliSonucu,
    # Modül 10: Depo
    DepoGirdi, DepoSonucu,
    # Üst sınıf
    YanginProjesi,
)
from data.references import yangin_katalog as kat

logger = logging.getLogger(__name__)


# =====================================================================
#  YARDIMCI FONKSİYONLAR (modül seviyesi)
# =====================================================================
def _hazen_williams(Q_ls: float, L_m: float, C: float, D_mm: float) -> float:
    """Hazen-Williams basınç kaybı (bar).

    Formül (SI, Çengel):
        h_f (m) = 10.67 × L × Q^1.852 / (C^1.852 × D^4.87)

    Burada:
        Q: m³/s
        L: m
        D: m
        h_f: metre su sütunu (mSS)

    Dönüşüm: mSS → bar için × 0.0981

    Args:
        Q_ls: Debi (L/s)
        L_m: Boru uzunluğu (m)
        C: Hazen-Williams C katsayısı (boyutsuz)
        D_mm: Boru iç çapı (mm)

    Returns:
        Basınç kaybı (bar)
    """
    if Q_ls <= 0 or L_m <= 0 or D_mm <= 0 or C <= 0:
        return 0.0
    Q_m3s = Q_ls / 1000.0   # L/s → m³/s
    D_m = D_mm / 1000.0     # mm → m
    h_f_m = 10.67 * L_m * (Q_m3s ** 1.852) / ((C ** 1.852) * (D_m ** 4.87))
    return h_f_m * 0.0981   # mSS → bar

def _sec_dn(hedef_cap_mm: float) -> Tuple[str, float]:
    """Hedef çapa uyan en küçük DN'i seç.

    Returns:
        (dn_str, ic_cap_mm)
    """
    for dn, ic in kat.DN_LISTESI_YANGIN.items():
        if ic >= hedef_cap_mm:
            return dn, ic
    # Hiçbiri yetmezse en büyük DN
    son_dn = list(kat.DN_LISTESI_YANGIN.keys())[-1]
    return son_dn, kat.DN_LISTESI_YANGIN[son_dn]


def _varsayilan_mi(girdi: Any, alan_adi: str, varsayilan: float) -> bool:
    """Bir alanın varsayılan değerde olup olmadığını kontrol eder."""
    mevcut = getattr(girdi, alan_adi, None)
    if mevcut is None:
        return True
    if isinstance(mevcut, (int, float)):
        return abs(mevcut - varsayilan) < 1e-9
    return False


# =====================================================================
#  YANGIN MOTORU
# =====================================================================
class YanginMotoru:
    """
    Yangın tesisatı hesap motoru.

    Kullanım:
        motor = YanginMotoru()
        sonuc = motor.hidrant_hesapla(girdi)
        sonuc = motor.sprinkler_hesapla(girdi)
        ...
    """

    # =================================================================
    #  1) HİDRANT SEÇİMİ
    # =================================================================
    def hidrant_hesapla(self, girdi: HidrantGirdi) -> HidrantSonucu:
        """Hidrant seçimi ve dış hat hidrolik hesabı (NFPA 24 / TS 9812)."""
        s = HidrantSonucu()

        # --- 1. Toplam debi ---
        Q_ls = girdi.debi_hidrant_ls * girdi.hidrant_sayisi * girdi.eszaman
        s.toplam_debi_ls = Q_ls
        s.toplam_debi_m3h = Q_ls * 3.6

        if Q_ls <= 0:
            s.uyarilar.append("Toplam debi sıfır! Hidrant sayısı veya debi kontrol edin.")
            s.rapor_metni = self._hidrant_rapor(girdi, s)
            return s

        # --- 2. Boru çapı (maks 6 m/s hız) ---
        v_max = kat.HIZ_LIMITLERI_YANGIN["Sprinkler Hattı"]
        s.hiz_limiti_ms = v_max

        Q_m3s = Q_ls / 1000.0
        A_req = Q_m3s / v_max
        D_hesap = math.sqrt(4.0 * A_req / math.pi) * 1000.0
        s.hesaplanan_cap_mm = D_hesap

        secilen_dn, secilen_ic = _sec_dn(D_hesap)
        s.secilen_dn = secilen_dn
        s.secilen_ic_cap_mm = secilen_ic

        # --- 3. Gerçek hız ---
        D_m = secilen_ic / 1000.0
        A = math.pi * (D_m ** 2) / 4.0
        v_gercek = Q_m3s / A if A > 0 else 0.0
        s.gercek_hiz_ms = v_gercek
        s.hiz_uygun = v_gercek <= v_max

        # --- 4. Fittings eşdeğer uzunluk ---
        L_ek = (
            girdi.dirsek_adet * kat.FITTINGS_ESDEGER_YANGIN["Dirsek 90° (Standart)"] +
            girdi.tbag_adet * kat.FITTINGS_ESDEGER_YANGIN["T-Bağlantı (Dal)"] +
            girdi.hidrant_baglanti_adet * kat.FITTINGS_ESDEGER_YANGIN["T-Bağlantı (Geçiş)"]
        )
        s.fittings_esdeger_m = L_ek
        s.toplam_esdeger_m = girdi.ana_boru_uzunlugu_m + L_ek

        # --- 5. Kayıplar (Hazen-Williams) ---
        C = kat.hazen_c(girdi.boru_malzemesi)

        s.deltaP_ana_bar = _hazen_williams(Q_ls, girdi.ana_boru_uzunlugu_m, C, secilen_ic)
        s.deltaP_fitting_bar = _hazen_williams(Q_ls, L_ek, C, secilen_ic)
        s.deltaP_bransman_bar = _hazen_williams(
            girdi.debi_hidrant_ls, girdi.bransman_uzunlugu_m, C, secilen_ic
        )

        s.deltaP_toplam_bar = s.deltaP_ana_bar + s.deltaP_fitting_bar + s.deltaP_bransman_bar
        emniyet = girdi.emniyet_yuzde / 100.0
        s.deltaP_emniyetli_bar = s.deltaP_toplam_bar * (1.0 + emniyet)

        # --- 6. Basınç ---
        s.statik_bar = girdi.statik_m * kat.MSS_TO_BAR
        s.hidrant_cikis_bar = girdi.basinc_hidrant_bar
        s.pompa_gerekli_bar = s.statik_bar + s.deltaP_emniyetli_bar + s.hidrant_cikis_bar

        # --- 7. Uyarılar ---
        if not s.hiz_uygun:
            s.uyarilar.append(
                f"Akış hızı {v_gercek:.2f} m/s > {v_max:.1f} m/s. "
                f"Daha büyük DN seçin."
            )
        if girdi.eszaman < kat.HIDRANT_ESZAMAN_MIN or girdi.eszaman > kat.HIDRANT_ESZAMAN_MAX:
            s.uyarilar.append(
                f"Eş zaman faktörü {girdi.eszaman:.2f} sınır dışı "
                f"({kat.HIDRANT_ESZAMAN_MIN}-{kat.HIDRANT_ESZAMAN_MAX})."
            )

        s.rapor_metni = self._hidrant_rapor(girdi, s)
        return s

    def _hidrant_rapor(self, g: HidrantGirdi, s: HidrantSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HİDRANT SEÇİM VE BORU HESAP RAPORU (NFPA 24 / TS 9812)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Tip: {g.hidrant_tipi}  |  Malzeme: {g.boru_malzemesi}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Hidrant Sayısı", f"{g.hidrant_sayisi}", "adet", ""),
            ("Eş Zaman Faktörü", f"{g.eszaman:.2f}", "-", "NFPA 24"),
            ("Hidrant Başına Debi", f"{g.debi_hidrant_ls:.2f}", "L/s", ""),
            ("Toplam Debi", f"{s.toplam_debi_ls:.2f}", "L/s", f"{s.toplam_debi_m3h:.2f} m³/h"),
            ("Hesaplanan Çap", f"{s.hesaplanan_cap_mm:.1f}", "mm", "Min"),
            ("Seçilen DN", s.secilen_dn, "-", f"İç: {s.secilen_ic_cap_mm:.1f} mm"),
            ("Gerçek Hız", f"{s.gercek_hiz_ms:.2f}", "m/s",
             "✅ UYGUN" if s.hiz_uygun else "❌ LİMİT AŞILDI"),
            ("Fittings Eşdeğer", f"{s.fittings_esdeger_m:.2f}", "m", ""),
            ("Toplam Eşdeğer Uzunluk", f"{s.toplam_esdeger_m:.2f}", "m", ""),
            ("Ana Hat Kaybı", f"{s.deltaP_ana_bar:.3f}", "bar", "Hazen-Williams"),
            ("Fittings Kaybı", f"{s.deltaP_fitting_bar:.3f}", "bar", ""),
            ("Branşman Kaybı", f"{s.deltaP_bransman_bar:.3f}", "bar", ""),
            ("Toplam Kayıp", f"{s.deltaP_toplam_bar:.3f}", "bar", ""),
            ("Emniyetli Kayıp", f"{s.deltaP_emniyetli_bar:.3f}", "bar",
             f"%{g.emniyet_yuzde:.0f} emniyet"),
            ("Statik Basınç", f"{s.statik_bar:.2f}", "bar", f"{g.statik_m:.1f} m"),
            ("Hidrant Çıkış", f"{s.hidrant_cikis_bar:.2f}", "bar", "Kritik nokta"),
            ("Gerekli Pompa Basıncı", f"{s.pompa_gerekli_bar:.2f}", "bar", "Toplam"),
        ]
        for r in satirlar:
            L.append(f"{r[0]:<35} {r[1]:<20} {r[2]:<15} {r[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  2) SPRINKLER TİPİ VE YERLEŞİMİ
    # =================================================================
    def sprinkler_hesapla(self, girdi: SprinklerGirdi) -> SprinklerSonucu:
        """Sprinkler tipi ve yerleşim hesabı (NFPA 13 / TS 9812)."""
        s = SprinklerSonucu()

        # --- 1. Tehlike sınıfı bilgisi ---
        tehlike = kat.tehlike_bilgi(girdi.tehlike_sinifi)
        max_alan = tehlike["max_alan_m2"]
        max_aralik = tehlike["max_aralik_m"]
        min_basinc = tehlike["min_basinc_bar"]

        s.max_alan_m2 = max_alan
        s.max_aralik_m = max_aralik
        s.min_basinc_bar = min_basinc

        # --- 2. Yükseklik kontrolü ---
        max_yuk = kat.YUKSEKLIK_LIMITLERI.get(girdi.sprinkler_tipi, 8.0)
        s.max_yukseklik_m = max_yuk
        s.yukseklik_uygun = girdi.tavan_yuksekligi_m <= max_yuk

        # --- 3. Yerleşim (satır × sütun) ---
        satir = math.ceil(girdi.bina_genisligi_m / max_aralik)
        sutun = math.ceil(girdi.bina_uzunlugu_m / max_aralik)
        sprinkler_adet = max(1, satir * sutun)

        s.satir_sayisi = satir
        s.sutun_sayisi = sutun
        s.sprinkler_sayisi = sprinkler_adet

        emniyet = girdi.emniyet_yuzde / 100.0
        s.sprinkler_sayisi_emniyetli = math.ceil(sprinkler_adet * (1.0 + emniyet / 2.0))

        s.aralik_x_m = girdi.bina_genisligi_m / satir if satir > 0 else 0.0
        s.aralik_y_m = girdi.bina_uzunlugu_m / sutun if sutun > 0 else 0.0
        s.gercek_alan_m2 = s.aralik_x_m * s.aralik_y_m

        s.alan_uygun = s.gercek_alan_m2 <= max_alan
        s.aralik_uygun = (s.aralik_x_m <= max_aralik and s.aralik_y_m <= max_aralik)

        # --- 4. Debi (Q = K √P) ---
        K = kat.k_faktoru(girdi.k_faktoru)
        Q_ldk = K * math.sqrt(min_basinc)
        Q_ls = Q_ldk / 60.0

        s.sprinkler_debi_ldk = Q_ldk
        s.sprinkler_debi_ls = Q_ls
        s.toplam_debi_ls = Q_ls * sprinkler_adet
        s.toplam_debi_ldk = Q_ldk * sprinkler_adet
        s.toplam_debi_emniyetli_ls = s.toplam_debi_ls * (1.0 + emniyet)

        # --- 5. Basınç ---
        s.statik_basinc_bar = girdi.tavan_yuksekligi_m * kat.MSS_TO_BAR
        s.pompa_basinc_bar = min_basinc + s.statik_basinc_bar * 0.5
        s.pompa_basinc_emniyetli_bar = s.pompa_basinc_bar * (1.0 + emniyet)

        # --- 6. Uyarılar ---
        if not s.yukseklik_uygun:
            s.uyarilar.append(
                f"Tavan yüksekliği {girdi.tavan_yuksekligi_m:.1f} m > "
                f"{max_yuk:.1f} m ({girdi.sprinkler_tipi})."
            )
        if not s.alan_uygun:
            s.uyarilar.append(
                f"Sprinkler başına alan {s.gercek_alan_m2:.2f} m² > "
                f"{max_alan:.1f} m²."
            )
        if not s.aralik_uygun:
            s.uyarilar.append(
                f"Aralık ({s.aralik_x_m:.2f}, {s.aralik_y_m:.2f}) m > "
                f"{max_aralik:.1f} m."
            )

        s.rapor_metni = self._sprinkler_rapor(girdi, s)
        return s

    def _sprinkler_rapor(self, g: SprinklerGirdi, s: SprinklerSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'SPRINKLER TİPİ VE YERLEŞİM HESAP RAPORU (NFPA 13)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Tehlike: {g.tehlike_sinifi}")
        L.append(f"Sprinkler: {g.sprinkler_tipi}  |  K-Faktörü: {g.k_faktoru}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Koruma Alanı", f"{g.koruma_alani_m2:.1f}", "m²", ""),
            ("Tavan Yüksekliği", f"{g.tavan_yuksekligi_m:.1f}", "m",
             "✅ UYGUN" if s.yukseklik_uygun else "❌ LİMİT AŞILDI"),
            ("Max Yükseklik", f"{s.max_yukseklik_m:.1f}", "m", "Bu tip için"),
            ("Satır Sayısı", f"{s.satir_sayisi}", "adet", ""),
            ("Sütun Sayısı", f"{s.sutun_sayisi}", "adet", ""),
            ("Toplam Sprinkler", f"{s.sprinkler_sayisi}", "adet",
             f"Emniyetli: {s.sprinkler_sayisi_emniyetli}"),
            ("Gerçek Aralık X", f"{s.aralik_x_m:.2f}", "m", ""),
            ("Gerçek Aralık Y", f"{s.aralik_y_m:.2f}", "m", ""),
            ("Sprinkler Başına Alan", f"{s.gercek_alan_m2:.2f}", "m²",
             "✅ UYGUN" if s.alan_uygun else "❌ LİMİT AŞILDI"),
            ("Sprinkler Debisi", f"{s.sprinkler_debi_ldk:.1f}", "L/dk",
             f"{s.sprinkler_debi_ls:.3f} L/s"),
            ("Toplam Debi", f"{s.toplam_debi_ls:.2f}", "L/s",
             f"{s.toplam_debi_ldk:.0f} L/dk"),
            ("Emniyetli Debi", f"{s.toplam_debi_emniyetli_ls:.2f}", "L/s", ""),
            ("Statik Basınç", f"{s.statik_basinc_bar:.2f}", "bar", ""),
            ("Gerekli Pompa Basıncı", f"{s.pompa_basinc_bar:.2f}", "bar",
             f"Emniyetli: {s.pompa_basinc_emniyetli_bar:.2f}"),
        ]
        for r in satirlar:
            L.append(f"{r[0]:<35} {r[1]:<20} {r[2]:<15} {r[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  3) YANGIN ALGILAMA VE İHBAR
    # =================================================================
    def algilama_hesapla(self, girdi: AlgilamaGirdi) -> AlgilamaSonucu:
        """Yangın algılama ve ihbar hesabı (NFPA 72 / EN 54)."""
        s = AlgilamaSonucu()

        # --- 1. Dedektör sayısı ---
        dedektor_bilgi = kat.DEDEKTOR_TIPLERI.get(girdi.dedektor_tipi, {})
        alan_per_dedektor = dedektor_bilgi.get("max_alan", 60.0)
        s.alan_per_dedektor_m2 = alan_per_dedektor

        s.dedektor_sayisi = math.ceil(girdi.koruma_alani_m2 / alan_per_dedektor)

        # --- 2. Bölge ---
        s.toplam_zon = girdi.kat_sayisi * girdi.zon_per_kat

        # --- 3. Buton ve siren ---
        s.buton_sayisi = girdi.kat_sayisi * kat.BUTON_MIN_PER_KAT
        s.siren_sayisi = girdi.kat_sayisi * kat.SIREN_MIN_PER_KAT

        # --- 4. Loop hesabı ---
        toplam_cihaz = s.dedektor_sayisi + s.buton_sayisi + s.siren_sayisi
        s.toplam_cihaz = toplam_cihaz
        s.max_cihaz_per_loop = kat.LOOP_MAX_CIHAZ
        s.gerekli_loop = math.ceil(toplam_cihaz / kat.LOOP_MAX_CIHAZ)

        # --- 5. Akü ---
        s.aku_suresi_saat = girdi.batarya_suresi_saat

        # --- 6. Uyarılar ---
        if girdi.batarya_suresi_saat < kat.AKU_STANDBY_MIN_SAAT:
            s.uyarilar.append(
                f"Akü süresi {girdi.batarya_suresi_saat:.1f} saat < "
                f"{kat.AKU_STANDBY_MIN_SAAT:.1f} saat (EN 54)."
            )
        if s.gerekli_loop > girdi.loop_sayisi:
            s.uyarilar.append(
                f"Gerekli loop {s.gerekli_loop} > mevcut {girdi.loop_sayisi}. "
                f"Panel kapasitesi artırılmalı."
            )

        s.rapor_metni = self._algilama_rapor(girdi, s)
        return s

    def _algilama_rapor(self, g: AlgilamaGirdi, s: AlgilamaSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'YANGIN ALGILAMA VE İHBAR SİSTEMİ RAPORU (NFPA 72 / EN 54)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Panel: {g.panel_tipi}")
        L.append(f"Dedektör: {g.dedektor_tipi}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Koruma Alanı", f"{g.koruma_alani_m2:.1f}", "m²", ""),
            ("Kat Sayısı", f"{g.kat_sayisi}", "adet", ""),
            ("Zon/Kat", f"{g.zon_per_kat}", "adet", ""),
            ("Toplam Zon", f"{s.toplam_zon}", "adet", ""),
            ("Dedektör Başına Alan", f"{s.alan_per_dedektor_m2:.1f}", "m²", ""),
            ("Toplam Dedektör", f"{s.dedektor_sayisi}", "adet", ""),
            ("İhbar Butonu", f"{s.buton_sayisi}", "adet", "min 2/kat"),
            ("Siren", f"{s.siren_sayisi}", "adet", "min 1/kat"),
            ("Toplam Cihaz", f"{s.toplam_cihaz}", "adet", ""),
            ("Max Cihaz/Loop", f"{s.max_cihaz_per_loop}", "adet", "EN 54"),
            ("Gerekli Loop", f"{s.gerekli_loop}", "adet", f"Mevcut: {g.loop_sayisi}"),
            ("Akü Süresi", f"{s.aku_suresi_saat:.1f}", "saat", "Standby"),
        ]
        for r in satirlar:
            L.append(f"{r[0]:<35} {r[1]:<20} {r[2]:<15} {r[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  4) YANGIN BORU ÇAPI / HİDROLİK
    # =================================================================
    def boru_capi_hesapla(self, girdi: BoruCapiGirdi) -> BoruCapiSonucu:
        """Yangın boru çapı hesabı (NFPA 13 / kademeli Hazen-Williams)."""
        s = BoruCapiSonucu()

        # --- 1. Sprinkler debi tahmini ---
        sprinkler_adet = max(1, math.ceil(girdi.koruma_alani_m2 / kat.SPRINKLER_ORTALAMA_ALAN_M2))
        Q_ldk = girdi.k_faktoru * math.sqrt(kat.SPRINKLER_VARSAYILAN_BASINC_BAR)
        Q_ls_sprinkler = (Q_ldk / 60.0) * sprinkler_adet

        s.sprinkler_adet = sprinkler_adet
        s.sprinkler_debi_ls = Q_ls_sprinkler
        s.toplam_debi_ls = Q_ls_sprinkler
        s.toplam_debi_m3h = Q_ls_sprinkler * 3.6

        # --- 2. Sistem ceza faktörü ---
        ceza = kat.SISTEM_CEZA_FAKTORU.get(girdi.sistem_tipi, 1.0)
        s.sistem_ceza_faktoru = ceza

        # --- 3. Her bölüm için Hazen-Williams ---
        C = kat.hazen_c(girdi.boru_malzemesi)
        toplam_kayip = 0.0
        hiz_kontrol = True
        detaylar = []

        for i, bolum_dict in enumerate(girdi.bolumler, 1):
            bolum = BoruBolumu.from_dict(bolum_dict) if isinstance(bolum_dict, dict) else bolum_dict
            dn = bolum.dn
            D_mm = kat.DN_LISTESI_YANGIN.get(dn, 50.0)
            L_m = bolum.uzunluk_m
            Q_ls = bolum.debi_ls
            fitting = bolum.fitting
            fitting_adet = bolum.fitting_adet

            # Hız
            D_m = D_mm / 1000.0
            A = math.pi * (D_m ** 2) / 4.0
            v = (Q_ls / 1000.0) / A if A > 0 else 0.0

            # Boru kaybı
            dP_boru = _hazen_williams(Q_ls, L_m, C, D_mm)

            # Fitting kaybı
            L_ek = 0.0
            if fitting != "-" and fitting in kat.FITTINGS_ESDEGER_YANGIN:
                L_ek = kat.FITTINGS_ESDEGER_YANGIN[fitting] * fitting_adet
            dP_fitting = _hazen_williams(Q_ls, L_ek, C, D_mm)

            dP_bolum = (dP_boru + dP_fitting) * ceza
            toplam_kayip += dP_bolum

            # Hız limiti (bölüm sırasına göre)
            if i == 1:
                hiz_limit = kat.HIZ_LIMITLERI_YANGIN["Sprinkler Hattı"]
            elif i < len(girdi.bolumler):
                hiz_limit = kat.HIZ_LIMITLERI_YANGIN["Kolektör Hattı"]
            else:
                hiz_limit = kat.HIZ_LIMITLERI_YANGIN["Ana Kollektör"]

            if v > hiz_limit:
                hiz_kontrol = False

            detaylar.append({
                "no": i,
                "aciklama": bolum.aciklama,
                "uzunluk_m": L_m,
                "dn": dn,
                "debi_ls": Q_ls,
                "fitting": fitting,
                "fitting_adet": fitting_adet,
                "hiz_ms": round(v, 2),
                "hiz_limit_ms": hiz_limit,
                "hiz_uygun": v <= hiz_limit,
                "kayip_bar": round(dP_bolum, 3),
            })

        s.bolum_detaylari = detaylar
        s.toplam_kayip_bar = toplam_kayip

        emniyet = girdi.emniyet_yuzde / 100.0
        s.toplam_kayip_emniyetli_bar = toplam_kayip * (1.0 + emniyet)

        # --- 4. Basınç ---
        s.statik_bar = girdi.statik_m * kat.MSS_TO_BAR
        s.pompa_gerekli_bar = s.statik_bar + s.toplam_kayip_emniyetli_bar + 1.5

        s.hiz_kontrol_uygun = hiz_kontrol

        # --- 5. Uyarılar ---
        if not hiz_kontrol:
            s.uyarilar.append("Bazı bölümlerde hız limiti aşıldı! Boru çapını büyütün.")
        if not girdi.bolumler:
            s.uyarilar.append("Hiç boru bölümü girilmedi! Varsayılan debi kullanıldı.")

        s.rapor_metni = self._boru_capi_rapor(girdi, s)
        return s

    def _boru_capi_rapor(self, g: BoruCapiGirdi, s: BoruCapiSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'YANGIN TESİSATI HİDROLİK HESAP RAPORU (NFPA 13)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Sistem: {g.sistem_tipi}  |  Malzeme: {g.boru_malzemesi}")
        L.append(f"K-Faktörü: {g.k_faktoru:.1f}  |  Emniyet: %{g.emniyet_yuzde:.0f}")
        L.append("-" * 100)

        # Bölüm tablosu
        L.append(f"{'No':<4} {'Açıklama':<20} {'L(m)':<7} {'DN':<7} {'Q(L/s)':<9} {'Hız(m/s)':<10} {'Kayıp(bar)':<12}")
        L.append("-" * 100)
        for d in s.bolum_detaylari:
            L.append(
                f"{d['no']:<4} {d['aciklama']:<20} {d['uzunluk_m']:<7.1f} "
                f"{d['dn']:<7} {d['debi_ls']:<9.2f} {d['hiz_ms']:<10.2f} {d['kayip_bar']:<12.3f}"
            )
        L.append("-" * 100)

        satirlar = [
            ("Sistem Ceza Faktörü", f"{s.sistem_ceza_faktoru:.2f}", "-", g.sistem_tipi),
            ("Sprinkler Adedi", f"{s.sprinkler_adet}", "adet", ""),
            ("Tahmini Debi", f"{s.toplam_debi_ls:.2f}", "L/s", f"{s.toplam_debi_m3h:.2f} m³/h"),
            ("Toplam Kayıp", f"{s.toplam_kayip_bar:.3f}", "bar", ""),
            ("Emniyetli Kayıp", f"{s.toplam_kayip_emniyetli_bar:.3f}", "bar", ""),
            ("Statik Basınç", f"{s.statik_bar:.2f}", "bar", f"{g.statik_m:.1f} m"),
            ("Gerekli Pompa Basıncı", f"{s.pompa_gerekli_bar:.2f}", "bar", ""),
        ]
        for r in satirlar:
            L.append(f"{r[0]:<35} {r[1]:<20} {r[2]:<15} {r[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  5) YANGIN DAMPERİ
    # =================================================================
    def damper_hesapla(self, girdi: DamperGirdi) -> DamperSonucu:
        """Yangın damperi seçimi (NFPA 80 / EN 1366-2)."""
        s = DamperSonucu()

        # --- 1. Damper alanı ---
        W_m = girdi.kanal_genislik_mm / 1000.0
        H_m = girdi.kanal_yukseklik_mm / 1000.0
        s.damper_alani_m2 = W_m * H_m

        # --- 2. Standart ölçü ---
        W_sec, H_sec = kat.damper_standart_olcu(
            girdi.kanal_genislik_mm, girdi.kanal_yukseklik_mm
        )
        s.secilen_genislik_mm = W_sec
        s.secilen_yukseklik_mm = H_sec
        s.boyut_uygun = (W_sec >= girdi.kanal_genislik_mm and H_sec >= girdi.kanal_yukseklik_mm)

        # --- 3. Uyarılar ---
        if not s.boyut_uygun:
            s.uyarilar.append("Standart ölçü bulunamadı, en büyük seçildi. Özel imalat gerekli.")

        s.rapor_metni = self._damper_rapor(girdi, s)
        return s

    def _damper_rapor(self, g: DamperGirdi, s: DamperSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'YANGIN DAMPERİ SEÇİM RAPORU (NFPA 80 / EN 1366-2)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Kanal: {g.kanal_malzemesi}  |  Montaj: {g.montaj_lokasyonu}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Mevcut Kanal", f"{g.kanal_genislik_mm:.0f}x{g.kanal_yukseklik_mm:.0f}", "mm", ""),
            ("Damper Tipi", g.damper_tipi, "-", ""),
            ("Yangın Dayanımı", g.dayanim_sinifi, "-", ""),
            ("Sıcaklık Sınıfı", g.sicaklik_sinifi, "-", ""),
            ("Seçilen Ölçü", f"{s.secilen_genislik_mm}x{s.secilen_yukseklik_mm}", "mm",
             "✅ UYGUN" if s.boyut_uygun else "⚠️ Özel"),
            ("Damper Alanı", f"{s.damper_alani_m2:.3f}", "m²", ""),
        ]
        for r in satirlar:
            L.append(f"{r[0]:<35} {r[1]:<20} {r[2]:<15} {r[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  6) YANGIN DOLABI
    # =================================================================
    def dolap_hesapla(self, girdi: DolapGirdi) -> DolapSonucu:
        """Yangın dolabı seçimi (NFPA 14 / TS 9812)."""
        s = DolapSonucu()

        # --- 1. Toplam debi ---
        Q_ls = girdi.debi_dolap_ls * girdi.dolap_sayisi * girdi.eszaman
        s.toplam_debi_ls = Q_ls
        s.toplam_debi_m3h = Q_ls * 3.6

        if Q_ls <= 0:
            s.uyarilar.append("Toplam debi sıfır!")
            s.rapor_metni = self._dolap_rapor(girdi, s)
            return s

        # --- 2. Boru çapı ---
        v_max = kat.HIZ_LIMITLERI_YANGIN["Sprinkler Hattı"]
        s.hiz_limiti_ms = v_max

        Q_m3s = Q_ls / 1000.0
        A_req = Q_m3s / v_max
        D_hesap = math.sqrt(4.0 * A_req / math.pi) * 1000.0
        s.hesaplanan_cap_mm = D_hesap

        secilen_dn, secilen_ic = _sec_dn(D_hesap)
        s.secilen_dn = secilen_dn
        s.secilen_ic_cap_mm = secilen_ic

        # --- 3. Gerçek hız ---
        D_m = secilen_ic / 1000.0
        A = math.pi * (D_m ** 2) / 4.0
        v_gercek = Q_m3s / A if A > 0 else 0.0
        s.gercek_hiz_ms = v_gercek
        s.hiz_uygun = v_gercek <= v_max

        # --- 4. Fittings ---
        L_ek = (
            girdi.dirsek_adet * kat.FITTINGS_ESDEGER_YANGIN["Dirsek 90° (Standart)"] +
            girdi.tbag_adet * kat.FITTINGS_ESDEGER_YANGIN["T-Bağlantı (Dal)"] +
            girdi.dolap_baglanti_adet * kat.FITTINGS_ESDEGER_YANGIN["T-Bağlantı (Geçiş)"]
        )
        s.fittings_esdeger_m = L_ek
        s.toplam_esdeger_m = girdi.ana_boru_uzunlugu_m + L_ek

        # --- 5. Kayıplar ---
        C = kat.hazen_c(girdi.boru_malzemesi)
        s.deltaP_ana_bar = _hazen_williams(Q_ls, girdi.ana_boru_uzunlugu_m, C, secilen_ic)
        s.deltaP_fitting_bar = _hazen_williams(Q_ls, L_ek, C, secilen_ic)
        s.deltaP_bransman_bar = _hazen_williams(
            girdi.debi_dolap_ls, girdi.bransman_uzunlugu_m, C, secilen_ic
        )
        s.deltaP_toplam_bar = s.deltaP_ana_bar + s.deltaP_fitting_bar + s.deltaP_bransman_bar
        emniyet = girdi.emniyet_yuzde / 100.0
        s.deltaP_emniyetli_bar = s.deltaP_toplam_bar * (1.0 + emniyet)

        # --- 6. Basınç ---
        s.statik_bar = girdi.statik_m * kat.MSS_TO_BAR
        s.dolap_cikis_bar = girdi.basinc_dolap_bar
        s.pompa_gerekli_bar = s.statik_bar + s.deltaP_emniyetli_bar + s.dolap_cikis_bar

        # --- 7. Uyarılar ---
        if not s.hiz_uygun:
            s.uyarilar.append(f"Akış hızı {v_gercek:.2f} m/s > {v_max:.1f} m/s.")

        s.rapor_metni = self._dolap_rapor(girdi, s)
        return s

    def _dolap_rapor(self, g: DolapGirdi, s: DolapSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'YANGIN DOLABI SEÇİM VE BORU HESAP RAPORU (NFPA 14 / TS 9812)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Tip: {g.dolap_tipi}  |  Malzeme: {g.boru_malzemesi}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Dolap Sayısı", f"{g.dolap_sayisi}", "adet", ""),
            ("Eş Zaman", f"{g.eszaman:.2f}", "-", ""),
            ("Toplam Debi", f"{s.toplam_debi_ls:.2f}", "L/s", f"{s.toplam_debi_m3h:.2f} m³/h"),
            ("Seçilen DN", s.secilen_dn, "-", f"İç: {s.secilen_ic_cap_mm:.1f} mm"),
            ("Gerçek Hız", f"{s.gercek_hiz_ms:.2f}", "m/s",
             "✅ UYGUN" if s.hiz_uygun else "❌ LİMİT AŞILDI"),
            ("Toplam Kayıp", f"{s.deltaP_toplam_bar:.3f}", "bar", ""),
            ("Emniyetli Kayıp", f"{s.deltaP_emniyetli_bar:.3f}", "bar", ""),
            ("Statik", f"{s.statik_bar:.2f}", "bar", ""),
            ("Pompa Basıncı", f"{s.pompa_gerekli_bar:.2f}", "bar", ""),
        ]
        for r in satirlar:
            L.append(f"{r[0]:<35} {r[1]:<20} {r[2]:<15} {r[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  7) HİDROLİK ENTEGRE (Sprinkler + Dolap + Hidrant)
    # =================================================================
    def hidrolik_hesapla(self, girdi: HidrolikGirdi) -> HidrolikSonucu:
        """Yangın hidrolik entegre hesabı (NFPA 13/14/20)."""
        s = HidrolikSonucu()

        Q_toplam_ls = 0.0
        P_kritik = 0.0
        detaylar = []

        # --- 1. Sprinkler bileşeni ---
        if "Sprinkler" in girdi.sistem_tipi or "Kombine" in girdi.sistem_tipi:
            sprinkler_adet = max(1, math.ceil(girdi.koruma_alani_m2 / kat.SPRINKLER_ORTALAMA_ALAN_M2))
            K = kat.k_faktoru(girdi.k_faktoru)
            min_p = kat.TEHLIKE_SINIFLARI_HIDROLIK.get(
                girdi.tehlike_sinifi, {"min_basinc_bar": 0.7}
            ).get("min_basinc_bar", 0.7)

            Q_ldk = K * math.sqrt(min_p)
            Q_ls = (Q_ldk / 60.0) * sprinkler_adet
            Q_toplam_ls += Q_ls
            P_kritik = max(P_kritik, min_p)
            detaylar.append(f"Sprinkler: {sprinkler_adet} adet ({Q_ls:.2f} L/s)")

        # --- 2. Dolap bileşeni ---
        if "Dolap" in girdi.sistem_tipi or "Kombine" in girdi.sistem_tipi:
            dolap_sayi = girdi.dolap_sayisi if "Dolap" in girdi.sistem_tipi else 2
            debi = girdi.dolap_debi_ls if "Dolap" in girdi.sistem_tipi else 1.0
            p = girdi.dolap_basinc_bar if "Dolap" in girdi.sistem_tipi else 4.0

            Q_ls = debi * dolap_sayi
            Q_toplam_ls += Q_ls
            P_kritik = max(P_kritik, p)
            detaylar.append(f"Dolap: {dolap_sayi} adet ({Q_ls:.2f} L/s)")

        # --- 3. Hidrant bileşeni ---
        if "Hidrant" in girdi.sistem_tipi or "Kombine" in girdi.sistem_tipi:
            hidrant_sayi = girdi.hidrant_sayisi if "Hidrant" in girdi.sistem_tipi else 1
            debi = girdi.hidrant_debi_ls if "Hidrant" in girdi.sistem_tipi else 5.0
            p = girdi.hidrant_basinc_bar if "Hidrant" in girdi.sistem_tipi else 3.0

            Q_ls = debi * hidrant_sayi
            Q_toplam_ls += Q_ls
            P_kritik = max(P_kritik, p)
            detaylar.append(f"Hidrant: {hidrant_sayi} adet ({Q_ls:.2f} L/s)")

        if Q_toplam_ls <= 0:
            Q_toplam_ls = 0.001

        s.sistem_detaylari = detaylar
        s.toplam_debi_ls = Q_toplam_ls
        s.toplam_debi_m3h = Q_toplam_ls * 3.6
        s.kritik_basinc_bar = P_kritik

        # --- 4. Boru çapı (maks 5 m/s) ---
        v_max = 5.0
        Q_m3s = Q_toplam_ls / 1000.0
        A_req = Q_m3s / v_max
        D_hesap = math.sqrt(4.0 * A_req / math.pi) * 1000.0

        secilen_dn, secilen_ic = _sec_dn(D_hesap)
        s.secilen_dn = secilen_dn
        s.secilen_ic_cap_mm = secilen_ic

        D_m = secilen_ic / 1000.0
        A = math.pi * (D_m ** 2) / 4.0
        s.gercek_hiz_ms = Q_m3s / A if A > 0 else 0.0

        # --- 5. Kayıplar ---
        C = kat.hazen_c(girdi.boru_malzemesi)

        L_ek = (
            girdi.dirsek_adet * kat.FITTINGS_ESDEGER_YANGIN["Dirsek 90° (Standart)"] +
            girdi.tbag_adet * kat.FITTINGS_ESDEGER_YANGIN["T-Bağlantı (Dal)"] +
            girdi.baglanti_sayisi * kat.FITTINGS_ESDEGER_YANGIN["T-Bağlantı (Geçiş)"]
        )
        L_toplam = girdi.ana_boru_uzunlugu_m + L_ek
        L_bransman = girdi.bransman_uzunlugu_m + 4.5  # emniyet

        s.deltaP_ana_bar = _hazen_williams(Q_toplam_ls, L_toplam, C, secilen_ic)
        s.deltaP_bransman_bar = _hazen_williams(Q_toplam_ls, L_bransman, C, secilen_ic)

        # Sismik kompansatör eşdeğer uzunluğu
        L_komp = kat.KOMPENSATOR_ESDEGER_DN.get(secilen_dn, 8.5)
        s.deltaP_kompensator_bar = _hazen_williams(Q_toplam_ls, L_komp, C, secilen_ic)

        s.toplam_kayip_bar = (
            s.deltaP_ana_bar + s.deltaP_bransman_bar + s.deltaP_kompensator_bar
        )
        emniyet = girdi.emniyet_yuzde / 100.0
        s.toplam_kayip_emniyetli_bar = s.toplam_kayip_bar * (1.0 + emniyet)

        # --- 6. Basınç ---
        s.statik_bar = girdi.statik_m * kat.MSS_TO_BAR
        s.pompa_gerekli_bar = P_kritik + s.toplam_kayip_emniyetli_bar + s.statik_bar

        # --- 7. Jokey pompa (NFPA 20) ---
        Q_jokey = max(0.063, Q_toplam_ls * 0.01) * 3.6
        Q_jokey = min(Q_jokey, kat.JOKEY_DEBI_MAX_M3H)
        s.jokey_debi_m3h = Q_jokey
        s.jokey_basinc_bar = s.pompa_gerekli_bar + kat.JOKEY_BASINC_ILAVE_BAR

        # --- 8. Sismik yük ---
        birim_agirlik = kat.BORU_BIRIM_AGIRLIK_DN.get(secilen_dn, 20.1)
        W_toplam = L_toplam * birim_agirlik
        s.sismik_yuk_kgf = W_toplam * kat.SISMIK_CP

        # --- 9. Depo (60 dakika) ---
        s.depo_net_m3 = (Q_toplam_ls * 60.0 * 60.0) / 1000.0
        s.depo_brut_m3 = s.depo_net_m3 * 1.10

        # --- 10. Uyarılar ---
        if s.gercek_hiz_ms > v_max:
            s.uyarilar.append(f"Akış hızı {s.gercek_hiz_ms:.2f} m/s > {v_max:.1f} m/s.")

        s.rapor_metni = self._hidrolik_rapor(girdi, s)
        return s

    def _hidrolik_rapor(self, g: HidrolikGirdi, s: HidrolikSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'NFPA UYUMLU YANGIN HİDROLİK VE SİSMİK HESAP RAPORU':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Sistem: {g.sistem_tipi}  |  Malzeme: {g.boru_malzemesi}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Sistem Bileşenleri", ", ".join(s.sistem_detaylari), "-", ""),
            ("Toplam Debi", f"{s.toplam_debi_ls:.2f}", "L/s", f"{s.toplam_debi_m3h:.2f} m³/h"),
            ("Kritik Basınç", f"{s.kritik_basinc_bar:.2f}", "bar", ""),
            ("Seçilen DN", s.secilen_dn, "-", f"İç: {s.secilen_ic_cap_mm:.1f} mm"),
            ("Gerçek Hız", f"{s.gercek_hiz_ms:.2f}", "m/s", ""),
            ("Ana Hat Kaybı", f"{s.deltaP_ana_bar:.3f}", "bar", ""),
            ("Branşman Kaybı", f"{s.deltaP_bransman_bar:.3f}", "bar", ""),
            ("Kompansatör Kaybı", f"{s.deltaP_kompensator_bar:.3f}", "bar", ""),
            ("Emniyetli Toplam Kayıp", f"{s.toplam_kayip_emniyetli_bar:.3f}", "bar", ""),
            ("Statik", f"{s.statik_bar:.2f}", "bar", ""),
            ("Pompa Basıncı", f"{s.pompa_gerekli_bar:.2f}", "bar", "Gerekli"),
            ("Jokey Pompa Debisi", f"{s.jokey_debi_m3h:.2f}", "m³/h", "NFPA 20"),
            ("Jokey Pompa Basıncı", f"{s.jokey_basinc_bar:.2f}", "bar", "P + 0.7"),
            ("Sismik Yük", f"{s.sismik_yuk_kgf:.1f}", "kgf", "Cp=0.5"),
            ("Depo Net Hacim", f"{s.depo_net_m3:.2f}", "m³", "60 dk"),
            ("Depo Brüt Hacim", f"{s.depo_brut_m3:.2f}", "m³", "+%10 emniyet"),
        ]
        for r in satirlar:
            L.append(f"{r[0]:<35} {r[1]:<20} {r[2]:<15} {r[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  8) YANGIN POMPASI
    # =================================================================
    def pompa_hesapla(self, girdi: PompaGirdi) -> PompaSonucu:
        """Yangın pompası seçimi (NFPA 20)."""
        s = PompaSonucu()

        Q_ls = girdi.debi_ls
        P_bar = girdi.basinc_bar

        s.debi_m3h = Q_ls * 3.6
        s.basinc_bar = P_bar
        s.h_mss = P_bar * kat.BAR_TO_MSS

        # --- 1. Pompa gücü ---
        Q_m3s = Q_ls / 1000.0
        rho = kat.SU_RHO_YANGIN
        g = kat.G
        verim = girdi.verim_yuzde / 100.0
        motor_verim = girdi.motor_verim_yuzde / 100.0
        emniyet = girdi.emniyet_yuzde / 100.0

        if verim > 0 and motor_verim > 0:
            P_hid = (Q_m3s * s.h_mss * rho * g) / (verim * 1000.0)
            P_motor = P_hid / motor_verim
            s.pompa_kw = P_motor * (1.0 + emniyet)

        # --- 2. Churn (%120) ---
        s.churn_bar = P_bar * kat.CHURN_FAKTOR

        # --- 3. %150 performans debisi ---
        s.performans_150_debi_m3h = s.debi_m3h * 1.5

        # --- 4. Test hattı çapı ---
        for esik_str, cap in kat.TEST_HATTI_CAP_ESIK.items():
            if s.debi_m3h <= float(esik_str):
                s.test_hatti_cap = cap
                break

        # --- 5. Jokey pompa ---
        Q_jokey = max(0.5, Q_ls * 0.01) * 3.6
        s.jokey_debi_m3h = min(Q_jokey, kat.JOKEY_DEBI_MAX_M3H)
        s.jokey_basinc_bar = P_bar + kat.JOKEY_BASINC_ILAVE_BAR

        # Jokey pompa gücü
        Q_jokey_m3s = s.jokey_debi_m3h / 3.6 / 1000.0
        H_jokey = s.jokey_basinc_bar * kat.BAR_TO_MSS
        if verim > 0 and motor_verim > 0:
            P_jokey_hid = (Q_jokey_m3s * H_jokey * rho * g) / (verim * 1000.0)
            P_jokey_motor = P_jokey_hid / motor_verim
            s.jokey_kw = P_jokey_motor * (1.0 + emniyet)

        # --- 6. Yedek ---
        if "Evet" in girdi.yedek_pompa:
            s.yedek_durum = "1 Asıl + 1 Yedek"
        else:
            s.yedek_durum = "Yedek yok"

        # --- 7. Uyarılar ---
        if s.pompa_kw > 500:
            s.uyarilar.append(f"Pompa gücü {s.pompa_kw:.1f} kW > 500 kW. Çok büyük.")
        if s.debi_m3h <= 0 or P_bar <= 0:
            s.uyarilar.append("Debi veya basınç sıfır!")

        s.rapor_metni = self._pompa_rapor(girdi, s)
        return s

    def _pompa_rapor(self, g: PompaGirdi, s: PompaSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'YANGIN POMPASI SEÇİM RAPORU (NFPA 20)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Sistem: {g.sistem_tipi}  |  Pompa: {g.pompa_tipi}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Nominal Debi", f"{s.debi_m3h:.2f}", "m³/h", ""),
            ("Nominal Basınç", f"{s.basinc_bar:.2f}", "bar", f"{s.h_mss:.1f} mSS"),
            ("Churn Tepe Basıncı", f"{s.churn_bar:.2f}", "bar", "%120"),
            ("%150 Performans", f"{s.performans_150_debi_m3h:.2f}", "m³/h", ""),
            ("Test Hattı Çapı", s.test_hatti_cap, "-", "NFPA 20"),
            ("Motor Gücü", f"{s.pompa_kw:.2f}", "kW", "Emniyetli"),
            ("Jokey Debi", f"{s.jokey_debi_m3h:.2f}", "m³/h", ""),
            ("Jokey Basınç", f"{s.jokey_basinc_bar:.2f}", "bar", "P + 0.7"),
            ("Jokey Güç", f"{s.jokey_kw:.2f}", "kW", ""),
            ("Yedek Konfig", s.yedek_durum, "-", ""),
        ]
        for r in satirlar:
            L.append(f"{r[0]:<35} {r[1]:<20} {r[2]:<15} {r[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  9) GAZLI SÖNDÜRME
    # =================================================================
    def gazli_hesapla(self, girdi: GazliGirdi) -> GazliSonucu:
        """Gazlı yangın söndürme hesabı (NFPA 2001 / ISO 14520)."""
        s = GazliSonucu()

        # --- 1. Gaz bilgisi ---
        gaz_bilgi = kat.GAZ_TIPLERI.get(girdi.gaz_tipi, {})
        rho_tasarim = gaz_bilgi.get("tasarim_yogunluk", 0.35)
        tup_basinc = gaz_bilgi.get("tup_basinci", 25)

        s.tasarim_yogunluk_kg_m3 = rho_tasarim
        s.tup_basinc_bar = tup_basinc
        s.tup_kapasite_kg = kat.TUP_STANDART_KAPASITE_KG

        # --- 2. Hacim ---
        V_brut = girdi.koruma_alani_m2 * girdi.koruma_yukseklik_m
        V_efektif = V_brut * (1.0 + girdi.sizinti_faktoru)

        s.brut_hacim_m3 = V_brut
        s.efektif_hacim_m3 = V_efektif

        # --- 3. Gaz ağırlığı ---
        m_gaz = rho_tasarim * V_efektif
        emniyet = girdi.emniyet_yuzde / 100.0
        m_gaz_em = m_gaz * (1.0 + emniyet)

        s.net_gaz_kg = m_gaz
        s.toplam_gaz_kg = m_gaz_em

        # --- 4. Tüp sayısı ---
        s.tup_sayisi = max(1, math.ceil(m_gaz_em / kat.TUP_STANDART_KAPASITE_KG))

        # --- 5. Nozul ---
        s.nozul_sayisi = max(1, math.ceil(girdi.koruma_alani_m2 / girdi.nozul_max_alan_m2))

        # --- 6. Uyarılar ---
        if girdi.sizinti_faktoru < 0.05 or girdi.sizinti_faktoru > 0.20:
            s.uyarilar.append(
                f"Sızıntı faktörü {girdi.sizinti_faktoru:.2f} normal aralık dışı (0.05-0.20)."
            )
        if V_brut <= 0:
            s.uyarilar.append("Koruma hacmi sıfır!")

        s.rapor_metni = self._gazli_rapor(girdi, s)
        return s

    def _gazli_rapor(self, g: GazliGirdi, s: GazliSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'GAZLI YANGIN SÖNDÜRME SİSTEMİ RAPORU (NFPA 2001)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Gaz: {g.gaz_tipi}  |  Alan: {g.koruma_alani_m2:.1f} m²")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Brüt Hacim", f"{s.brut_hacim_m3:.1f}", "m³", ""),
            ("Efektif Hacim", f"{s.efektif_hacim_m3:.1f}", "m³", "Sızıntı dahil"),
            ("Tasarım Yoğunluğu", f"{s.tasarim_yogunluk_kg_m3:.2f}", "kg/m³", ""),
            ("Net Gaz Ağırlığı", f"{s.net_gaz_kg:.2f}", "kg", ""),
            ("Emniyetli Toplam", f"{s.toplam_gaz_kg:.2f}", "kg", ""),
            ("Tüp Kapasitesi", f"{s.tup_kapasite_kg:.0f}", "kg", ""),
            ("Tüp Sayısı", f"{s.tup_sayisi}", "adet", ""),
            ("Tüp Basıncı", f"{s.tup_basinc_bar:.0f}", "bar", ""),
            ("Nozul Sayısı", f"{s.nozul_sayisi}", "adet", g.nozul_tipi),
        ]
        for r in satirlar:
            L.append(f"{r[0]:<35} {r[1]:<20} {r[2]:<15} {r[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  10) YANGIN SU DEPOSU
    # =================================================================
    def depo_hesapla(self, girdi: DepoGirdi) -> DepoSonucu:
        """Yangın su deposu hesabı (NFPA 22 / TS EN 12845 / Ek-8/A)."""
        s = DepoSonucu()

        # --- 1. Tehlike sınıfı → süre ---
        tehlike = kat.depo_tehlike_bilgi(girdi.tehlike_sinifi)
        sure_dk = tehlike.get("sure_dk", 60.0)
        s.sure_dk = sure_dk

        # --- 2. Toplam debi ---
        Q_ls = girdi.q_sprinkler_ls + girdi.q_dolap_ls + girdi.q_hidrant_ls
        s.toplam_debi_ls = Q_ls
        s.toplam_debi_m3h = Q_ls * 3.6

        # Sıfır debi kontrolü (bölme hatasını önle)
        if Q_ls <= 0:
            s.uyarilar.append("Toplam debi sıfır! En az bir sistem debisi girin.")
            s.rapor_metni = self._depo_rapor(girdi, s)
            return s

        # --- 3. Net hacim ---
        v_net = Q_ls * 60.0 * sure_dk / 1000.0
        s.v_net_m3 = v_net

        # --- 4. Brüt hacim ---
        emniyet = girdi.emniyet_yuzde / 100.0
        v_brut = v_net * (1.0 + emniyet)
        s.v_brut_m3 = v_brut

        # --- 5. Modüler boyut ---
        h = girdi.depo_yukseklik_m
        if h > 0:
            taban_alani = v_brut / h
            genislik = math.ceil(math.sqrt(taban_alani))
            uzunluk = math.ceil(taban_alani / genislik)
            s.onerilen_genislik_m = float(genislik)
            s.onerilen_uzunluk_m = float(uzunluk)
            s.onerilen_yukseklik_m = h

        # --- 6. Uyarılar ---
        if Q_ls <= 0:
            s.uyarilar.append("Toplam debi sıfır!")
        if v_net > 500:
            s.uyarilar.append(f"Depo hacmi {v_net:.1f} m³ çok büyük. Kademeli düşünün.")

        s.rapor_metni = self._depo_rapor(girdi, s)
        return s

    def _depo_rapor(self, g: DepoGirdi, s: DepoSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'YANGIN SU DEPOSU HACİM HESAP RAPORU (NFPA 22 / TS EN 12845)':^100}")
        L.append(sep)
        L.append(f"Proje: {g.proje_adi}  |  Tehlike: {g.tehlike_sinifi}")
        L.append("-" * 100)
        L.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        L.append("-" * 100)

        satirlar = [
            ("Tehlike Sınıfı", g.tehlike_sinifi, "-", ""),
            ("Asgari Süre", f"{s.sure_dk:.0f}", "dk", "Yönetmelik"),
            ("Sprinkler Debisi", f"{g.q_sprinkler_ls:.2f}", "L/s", ""),
            ("Dolap Debisi", f"{g.q_dolap_ls:.2f}", "L/s", ""),
            ("Hidrant Debisi", f"{g.q_hidrant_ls:.2f}", "L/s", ""),
            ("Toplam Debi", f"{s.toplam_debi_ls:.2f}", "L/s", f"{s.toplam_debi_m3h:.2f} m³/h"),
            ("Net Hacim", f"{s.v_net_m3:.2f}", "m³", ""),
            ("Brüt Hacim", f"{s.v_brut_m3:.2f}", "m³", f"%{g.emniyet_yuzde:.0f} emniyet"),
            ("Önerilen Boyut", f"{s.onerilen_genislik_m:.0f}x{s.onerilen_uzunluk_m:.0f}x{s.onerilen_yukseklik_m:.1f}", "m", ""),
        ]
        for r in satirlar:
            L.append(f"{r[0]:<35} {r[1]:<20} {r[2]:<15} {r[3]:<30}")

        if s.uyarilar:
            L.append("-" * 100)
            L.append("UYARILAR:")
            for u in s.uyarilar:
                L.append(f"  ⚠️  {u}")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  YANGIN PROJESİ — ORKESTRASYON
    # =================================================================
    def yangin_projesi_hesapla(self, proje: YanginProjesi) -> YanginProjesi:
        """Tüm yangın modüllerini sırayla hesaplar, veri akışını yönetir.

        Akış:
            Bağımsız modüller (paralel hesaplanabilir):
                hidrant, sprinkler, algilama, damper, dolap, gazli
            Zincir (bağımlılık):
                depo → hidrolik → pompa → boru_capi

        Veri akışı politikası:
            * Kullanıcı bir alanı DEĞİŞTİRMEDİYSE (varsayılan), otomatik doldurulur
            * Kullanıcı DEĞİŞTİRDİYSE, korunur (manuel override)
        """
        logger.info(f"Yangın projesi hesaplanıyor: {proje.proje_adi}")

        # --- 1. Bağımsız modüller ---
        if proje.hidrant:
            proje.hidrant_sonuc = self.hidrant_hesapla(proje.hidrant)

        if proje.sprinkler:
            proje.sprinkler_sonuc = self.sprinkler_hesapla(proje.sprinkler)

        if proje.algilama:
            proje.algilama_sonuc = self.algilama_hesapla(proje.algilama)

        if proje.damper:
            proje.damper_sonuc = self.damper_hesapla(proje.damper)

        if proje.dolap:
            proje.dolap_sonuc = self.dolap_hesapla(proje.dolap)

        if proje.gazli:
            proje.gazli_sonuc = self.gazli_hesapla(proje.gazli)

        # --- 2. Zincir: Depo (hidrolik debilerden beslenebilir) ---
        if proje.depo:
            # Sprinkler debisi varsa otomatik doldur
            if proje.sprinkler_sonuc and _varsayilan_mi(proje.depo, "q_sprinkler_ls", 6.5):
                proje.depo.q_sprinkler_ls = proje.sprinkler_sonuc.toplam_debi_ls

            # Dolap debisi
            if proje.dolap_sonuc and _varsayilan_mi(proje.depo, "q_dolap_ls", 1.0):
                proje.depo.q_dolap_ls = proje.dolap_sonuc.toplam_debi_ls

            # Hidrant debisi
            if proje.hidrant_sonuc and _varsayilan_mi(proje.depo, "q_hidrant_ls", 5.0):
                proje.depo.q_hidrant_ls = proje.hidrant_sonuc.toplam_debi_ls

            proje.depo_sonuc = self.depo_hesapla(proje.depo)

        # --- 3. Hidrolik (depodan gelen debiler) ---
        if proje.hidrolik:
            # Sprinkler alanı
            if proje.sprinkler and _varsayilan_mi(proje.hidrolik, "koruma_alani_m2", 150.0):
                proje.hidrolik.koruma_alani_m2 = proje.sprinkler.koruma_alani_m2

            proje.hidrolik_sonuc = self.hidrolik_hesapla(proje.hidrolik)

        # --- 4. Pompa (hidrolikten beslenir) ---
        if proje.pompa:
            if proje.hidrolik_sonuc:
                if _varsayilan_mi(proje.pompa, "debi_ls", 25.0):
                    proje.pompa.debi_ls = proje.hidrolik_sonuc.toplam_debi_ls
                if _varsayilan_mi(proje.pompa, "basinc_bar", 8.0):
                    proje.pompa.basinc_bar = proje.hidrolik_sonuc.pompa_gerekli_bar

            proje.pompa_sonuc = self.pompa_hesapla(proje.pompa)

        # --- 5. Boru Çapı (hidrolikten) ---
        if proje.boru_capi:
            if proje.hidrolik_sonuc:
                if _varsayilan_mi(proje.boru_capi, "statik_m", 20.0):
                    proje.boru_capi.statik_m = proje.hidrolik.statik_m

            proje.boru_capi_sonuc = self.boru_capi_hesapla(proje.boru_capi)

        # --- Log özeti ---
        logger.info(
            f"Yangın projesi tamamlandı: {proje.proje_adi} "
            f"(debi={proje.hidrolik_sonuc.toplam_debi_ls if proje.hidrolik_sonuc else 0:.1f} L/s, "
            f"pompa={proje.pompa_sonuc.basinc_bar if proje.pompa_sonuc else 0:.1f} bar)"
        )

        return proje


# =====================================================================
#  MODÜL SEVİYESİ KISAYOLLAR (PEP 8)
# =====================================================================
def hidrant_hesapla(girdi: HidrantGirdi) -> HidrantSonucu:
    """Hidrant hesabı kısayolu."""
    return YanginMotoru().hidrant_hesapla(girdi)


def sprinkler_hesapla(girdi: SprinklerGirdi) -> SprinklerSonucu:
    """Sprinkler hesabı kısayolu."""
    return YanginMotoru().sprinkler_hesapla(girdi)


def algilama_hesapla(girdi: AlgilamaGirdi) -> AlgilamaSonucu:
    """Algılama hesabı kısayolu."""
    return YanginMotoru().algilama_hesapla(girdi)


def boru_capi_hesapla(girdi: BoruCapiGirdi) -> BoruCapiSonucu:
    """Boru çapı hesabı kısayolu."""
    return YanginMotoru().boru_capi_hesapla(girdi)


def damper_hesapla(girdi: DamperGirdi) -> DamperSonucu:
    """Damper hesabı kısayolu."""
    return YanginMotoru().damper_hesapla(girdi)


def dolap_hesapla(girdi: DolapGirdi) -> DolapSonucu:
    """Dolap hesabı kısayolu."""
    return YanginMotoru().dolap_hesapla(girdi)


def hidrolik_hesapla(girdi: HidrolikGirdi) -> HidrolikSonucu:
    """Hidrolik entegre hesap kısayolu."""
    return YanginMotoru().hidrolik_hesapla(girdi)


def pompa_hesapla(girdi: PompaGirdi) -> PompaSonucu:
    """Pompa hesabı kısayolu."""
    return YanginMotoru().pompa_hesapla(girdi)


def gazli_hesapla(girdi: GazliGirdi) -> GazliSonucu:
    """Gazlı söndürme hesabı kısayolu."""
    return YanginMotoru().gazli_hesapla(girdi)


def depo_hesapla(girdi: DepoGirdi) -> DepoSonucu:
    """Depo hesabı kısayolu."""
    return YanginMotoru().depo_hesapla(girdi)


def yangin_projesi_hesapla(proje: YanginProjesi) -> YanginProjesi:
    """Yangın projesi orkestrasyon kısayolu."""
    return YanginMotoru().yangin_projesi_hesapla(proje)