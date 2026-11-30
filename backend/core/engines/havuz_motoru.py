# core/engines/havuz_motoru.py
"""
Havuz sistemleri hesap motoru.

12 alt-modül için saf hesap metotları:
  1) havuz_hacmi_hesapla          → hacim, alan, çevre, iç yüzey, su kütlesi
  2) havuz_su_dengesi_hesapla     → taze su, buharlaşma, taşma, denge tankı
  3) havuz_sirkulasyon_hesapla    → turnover, tasarım debisi, kişi yükü
  4) havuz_filtrasyon_hesapla     → filtre alanı, çap, ters yıkama
  5) havuz_isi_kaybi_hesapla      → buharlaşma, iletim, konveksiyon, radyasyon
  6) havuz_isitma_hesapla         → ilk ısıtma, sürekli, enerji, eşanjör
  7) havuz_kimyasal_hesapla       → klor, pH, algen, flokülant, UV, ozon
  8) havuz_pompa_hesapla          → debi, basınç, NPSH, pompa gücü
  9) havuz_boru_hesapla           → emme/basma/dönüş, taşma kanalı
  10) havuz_nem_alma_hesapla      → buharlaşma, nem yükü, havalandırma
  11) havuz_sus_fiskiye_hesapla   → sirkülasyon, fıskiye, aydınlatma
  12) havuz_buhar_entegrasyon_hesapla → eşanjör, buhar, kondens

Bu motor UI'yi BİLMEZ. Sadece model alır, sonuç döner.

Standartlar:
  * DIN 19643-1/2/3 (havuz suyu)
  * TS EN 13451-1/2/3 (havuz ekipmanları)
  * VDI 2089 (havuz teknolojisi)
  * TS EN 60598-2-18 (aydınlatma)
  * ASHRAE Handbook (buharlaşma)
  * WHO Guidelines (su kalitesi)
  * TEMA Standards (eşanjör)
  * HI 9.6.1 (NPSH)
"""

from __future__ import annotations
import math
import logging
from typing import List

from core.models.havuz import (
    # Modül 1: Havuz Hacmi
    HavuzHacmiGirdi, HavuzHacmiSonucu,
    # Modül 2: Su Dengesi
    HavuzSuDengesiGirdi, HavuzSuDengesiSonucu,
    # Modül 3: Sirkülasyon
    HavuzSirkulasyonGirdi, HavuzSirkulasyonSonucu,
    # Modül 4: Filtrasyon
    HavuzFiltrasyonGirdi, HavuzFiltrasyonSonucu,
    # Modül 5: Isı Kaybı
    HavuzIsiKaybiGirdi, HavuzIsiKaybiSonucu,
    # Modül 6: Isıtma
    HavuzIsitmaGirdi, HavuzIsitmaSonucu,
    # Modül 7: Kimyasal
    HavuzKimyasalGirdi, HavuzKimyasalSonucu,
    # Modül 8: Pompa
    HavuzPompaGirdi, HavuzPompaSonucu,
    # Modül 9: Boru
    HavuzBoruGirdi, HavuzBoruSonucu,
    # Modül 10: Nem Alma
    HavuzNemAlmaGirdi, HavuzNemAlmaSonucu,
    # Modül 11: Süs/Fıskiye
    HavuzSusFiskiyeGirdi, HavuzSusFiskiyeSonucu,
    # Modül 12: Buhar Entegrasyonu
    HavuzBuharEntegrasyonGirdi, HavuzBuharEntegrasyonSonucu,
    # Üst sınıf
    HavuzProjesi,
)
from data.references import havuz_katalog as kat

logger = logging.getLogger(__name__)


# =====================================================================
#  YARDIMCI FONKSİYONLAR (modül seviyesi)
# =====================================================================
def _su_yogunlugu(sicaklik_c: float) -> float:
    """Su yoğunluğu (kg/m³) — 0-100°C arası Kell (1975) yaklaşımı.

    Hata payı: ±0.1 kg/m³
    """
    t = sicaklik_c
    rho = 1000.0 * (
        1.0
        - ((t + 288.9414) / (508929.2 * (t + 68.12963))) * (t - 3.9863) ** 2
    )
    return rho


def _kinematik_viskozite(sicaklik_c: float) -> float:
    """Su kinematik viskozitesi (m²/s) — 0-100°C arası yaklaşım."""
    t = sicaklik_c
    nu = 1.79e-6 / (1.0 + 0.0337 * t + 0.000221 * t * t)
    return nu


def _colebrook(Re: float, epsilon_mm: float, D_m: float) -> float:
    """Colebrook-White sürtünme katsayısı (NR iterasyonu).

    Args:
        Re: Reynolds sayısı
        epsilon_mm: Boru pürüzlülüğü (mm)
        D_m: Boru iç çapı (m)

    Returns:
        Darcy sürtünme katsayısı f
    """
    if Re < 1.0:
        return 0.0
    if Re < 2300:
        return 64.0 / Re  # Laminar

    epsilon_m = epsilon_mm / 1000.0
    rel_rough = epsilon_m / D_m if D_m > 0 else 0.0

    # İlk tahmin (Swamee-Jain)
    try:
        f = 0.25 / (math.log10(rel_rough / 3.7 + 5.74 / (Re ** 0.9))) ** 2
    except (ValueError, ZeroDivisionError):
        f = 0.02

    # Newton-Raphson iterasyonu
    for _ in range(20):
        f_old = f
        try:
            denom = rel_rough / 3.7 + 2.51 / (Re * math.sqrt(f))
            if denom <= 0:
                break
            f = 1.0 / (-2.0 * math.log10(denom)) ** 2
        except (ValueError, ZeroDivisionError):
            break
        if abs(f - f_old) < 1e-8:
            break
    return f


# =====================================================================
#  HAVUZ MOTORU
# =====================================================================
class HavuzMotoru:
    """
    Havuz sistemleri hesap motoru.

    Kullanım:
        motor = HavuzMotoru()
        sonuc = motor.havuz_hacmi_hesapla(girdi)
    """

    # =================================================================
    #  1) HAVUZ HACMİ
    # =================================================================
    def havuz_hacmi_hesapla(self, girdi: HavuzHacmiGirdi) -> HavuzHacmiSonucu:
        """Havuz hacmi, yüzey alanı, çevre, iç yüzey ve su kütlesi hesabı.

        Kaynak: DIN 19643-1, TS EN 13451-1
        """
        s = HavuzHacmiSonucu()

        # --- 1. Ortalama derinlik ---
        D_ort = (girdi.derinlik_sig_m + girdi.derinlik_derin_m) / 2.0
        s.ortalama_derinlik_m = D_ort

        # --- 2. Havuz tipi kontrolü ---
        if girdi.havuz_tipi not in kat.HAVUZ_TIPLERI:
            s.uyarilar.append(
                f"Havuz tipi '{girdi.havuz_tipi}' katalogda yok. "
                f"Geçerli tipler: {list(kat.HAVUZ_TIPLERI.keys())}"
            )

        # --- 3. Şekil kontrolü ---
        if girdi.sekil not in kat.HAVUZ_SEKILLERI:
            s.uyarilar.append(
                f"Şekil '{girdi.sekil}' katalogda yok. "
                f"Geçerli şekiller: {list(kat.HAVUZ_SEKILLERI.keys())}"
            )

        # --- 4. Şekle göre hacim ve alan ---
        V = 0.0
        A = 0.0
        C = 0.0

        if girdi.sekil == "dikdortgen":
            V = girdi.uzunluk_m * girdi.genislik_m * D_ort
            A = girdi.uzunluk_m * girdi.genislik_m
            C = 2.0 * (girdi.uzunluk_m + girdi.genislik_m)

        elif girdi.sekil == "kare":
            K = girdi.uzunluk_m
            V = K * K * D_ort
            A = K * K
            C = 4.0 * K

        elif girdi.sekil == "oval":
            U = girdi.buyuk_eksen_m if girdi.buyuk_eksen_m > 0 else girdi.uzunluk_m
            G = girdi.kucuk_eksen_m if girdi.kucuk_eksen_m > 0 else girdi.genislik_m
            V = math.pi * (U / 2.0) * (G / 2.0) * D_ort
            A = math.pi * (U / 2.0) * (G / 2.0)
            a, b = U / 2.0, G / 2.0
            h = ((a - b) ** 2) / ((a + b) ** 2) if (a + b) > 0 else 0.0
            C = math.pi * (a + b) * (1.0 + (3.0 * h) / (10.0 + math.sqrt(4.0 - 3.0 * h)))

        elif girdi.sekil == "daire":
            r = girdi.cap_m / 2.0 if girdi.cap_m > 0 else girdi.uzunluk_m / 2.0
            V = math.pi * r * r * D_ort
            A = math.pi * r * r
            C = 2.0 * math.pi * r

        elif girdi.sekil == "L_sekil":
            U1 = girdi.uzunluk_m
            G1 = girdi.genislik_m
            U2 = girdi.buyuk_eksen_m
            G2 = girdi.kucuk_eksen_m
            if U2 > 0 and G2 > 0:
                V = (U1 * G1 + U2 * G2) * D_ort
                A = U1 * G1 + U2 * G2
                C = 2.0 * (U1 + G1) + 2.0 * (U2 + G2)
            else:
                s.uyarilar.append(
                    "L şekil için 2. dikdörtgen girilmedi. "
                    "Manuel hacim/alan kullanılacak."
                )
                V = girdi.ozel_hacim_m3
                A = girdi.ozel_alan_m2
                C = 2.0 * math.sqrt(math.pi * A) if A > 0 else 0.0

        elif girdi.sekil == "serbest_form":
            V = girdi.ozel_hacim_m3
            A = girdi.ozel_alan_m2
            if A > 0:
                C = 2.0 * math.sqrt(math.pi * A)
            if V <= 0 or A <= 0:
                s.uyarilar.append("Serbest form için özel hacim ve alan girilmedi!")

        else:
            s.uyarilar.append(f"Bilinmeyen şekil: {girdi.sekil}")
            return s

        # --- 5. Ana sonuçlar ---
        s.su_hacmi_m3 = V
        s.su_yuzey_alani_m2 = A
        s.cevre_m = C

        # --- 6. İç yüzey alanı ---
        A_duvar = C * D_ort
        s.toplam_ic_yuzey_m2 = A_duvar + A

        # --- 7. Su kütlesi ---
        su_sicakligi = kat.HAVUZ_TIPLERI.get(girdi.havuz_tipi, {}).get(
            "su_sicakligi_c", 28.0
        )
        rho = _su_yogunlugu(su_sicakligi)
        s.su_kutlesi_kg = V * rho

        # --- 8. Uyarılar ---
        if abs(girdi.derinlik_derin_m - girdi.derinlik_sig_m) > 1.0:
            s.uyarilar.append(
                f"Derinlik farkı {abs(girdi.derinlik_derin_m - girdi.derinlik_sig_m):.2f} m > 1.0 m. "
                "Kademeli geçiş düşünün."
            )
        if girdi.derinlik_derin_m < girdi.derinlik_sig_m:
            s.uyarilar.append("Derin kısım sığ kısımdan küçük! Değerleri kontrol edin.")
        if V <= 0:
            s.uyarilar.append("Su hacmi sıfır veya negatif!")
        if A <= 0:
            s.uyarilar.append("Su yüzey alanı sıfır veya negatif!")
        if V > 2500:
            s.uyarilar.append(
                f"Su hacmi {V:.0f} m³ > 2500 m³ (olimpik havuz). Standart dışı büyük havuz."
            )
        if 0 < V < 5:
            s.uyarilar.append(f"Su hacmi {V:.1f} m³ < 5 m³. Çok küçük havuz (spa?).")

        # --- 9. Rapor ---
        s.rapor_metni = self._havuz_hacmi_rapor(girdi, s)

        return s

    def _havuz_hacmi_rapor(self, g: HavuzHacmiGirdi, s: HavuzHacmiSonucu) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HAVUZ HACMİ HESABI (DIN 19643-1)':^100}")
        L.append(sep)

        tip_bilgi = kat.HAVUZ_TIPLERI.get(g.havuz_tipi, {})
        tip_ad = tip_bilgi.get("ad", g.havuz_tipi)
        L.append(f"Havuz Tipi            : {tip_ad}")
        L.append(f"Şekil                 : {g.sekil}")
        L.append(f"Uzunluk × Genişlik    : {g.uzunluk_m:.2f} × {g.genislik_m:.2f} m")
        L.append(f"Derinlik (sığ/derin)  : {g.derinlik_sig_m:.2f} / {g.derinlik_derin_m:.2f} m")
        L.append("")
        L.append("-" * 100)
        L.append("SONUÇLAR")
        L.append("-" * 100)
        L.append(f"Su Hacmi              : {s.su_hacmi_m3:.2f} m³")
        L.append(f"Su Yüzey Alanı        : {s.su_yuzey_alani_m2:.2f} m²")
        L.append(f"Ortalama Derinlik     : {s.ortalama_derinlik_m:.2f} m")
        L.append(f"Çevre                 : {s.cevre_m:.2f} m")
        L.append(f"Toplam İç Yüzey       : {s.toplam_ic_yuzey_m2:.2f} m²")
        L.append(f"Su Kütlesi            : {s.su_kutlesi_kg:.0f} kg")
        L.append("")

        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  2) HAVUZ SU DENGESİ
    # =================================================================
    def havuz_su_dengesi_hesapla(
        self, girdi: HavuzSuDengesiGirdi
    ) -> HavuzSuDengesiSonucu:
        """Havuz su dengesi: taze su, buharlaşma, taşma, denge tankı.

        Kaynak: DIN 19643-1
        """
        s = HavuzSuDengesiSonucu()

        # --- 1. Taze su ihtiyacı ---
        if girdi.kisi_sayisi > 0 and girdi.taze_su_kisi_basi_l_saat > 0:
            gunluk_kisi_basi_m3 = (
                girdi.kisi_sayisi
                * girdi.taze_su_kisi_basi_l_saat
                * girdi.gunluk_kullanim_saati
                / 1000.0
            )
        else:
            gunluk_kisi_basi_m3 = 0.0

        gunluk_yuzde_m3 = girdi.su_hacmi_m3 * girdi.gunluk_taze_su_yuzde / 100.0
        gunluk_taze_su = max(gunluk_kisi_basi_m3, gunluk_yuzde_m3)

        s.gunluk_taze_su_m3 = gunluk_taze_su
        s.saatlik_taze_su_m3 = gunluk_taze_su / 24.0
        s.yillik_taze_su_m3 = gunluk_taze_su * 365.0

        # --- 2. Buharlaşma kaybı ---
        buharlasma_yuzde = girdi.buharlasma_kayip_yuzde + girdi.ruzgar_kayip_yuzde
        gunluk_buharlasma_m3 = girdi.su_hacmi_m3 * buharlasma_yuzde / 100.0
        s.gunluk_buharlasma_m3 = gunluk_buharlasma_m3
        rho = _su_yogunlugu(28.0)
        s.gunluk_buharlasma_kg = gunluk_buharlasma_m3 * rho

        # --- 3. Taşma debisi ---
        if girdi.tasma_var:
            s.tasma_debisi_m3_h = gunluk_taze_su / 8.0 if gunluk_taze_su > 0 else 0.0

        # --- 4. Denge tankı ---
        if girdi.denge_tanki_var:
            tasma_hacmi = s.tasma_debisi_m3_h * (10.0 / 60.0)
            tampon_hacim = girdi.su_hacmi_m3 * 0.02
            s.denge_tanki_hacmi_m3 = tasma_hacmi + tampon_hacim
            s.onerilen_denge_tanki_m3 = s.denge_tanki_hacmi_m3 * 1.2

        # --- 5. Uyarılar ---
        if girdi.su_hacmi_m3 <= 0:
            s.uyarilar.append("Su hacmi sıfır veya negatif!")
        if gunluk_taze_su <= 0:
            s.uyarilar.append("Günlük taze su ihtiyacı sıfır!")
        if girdi.kisi_sayisi > 0 and gunluk_kisi_basi_m3 > girdi.su_hacmi_m3:
            s.uyarilar.append(
                f"Kişi başı taze su ({gunluk_kisi_basi_m3:.2f} m³) "
                f"su hacminden ({girdi.su_hacmi_m3:.2f} m³) büyük!"
            )

        # --- 6. Rapor ---
        s.rapor_metni = self._havuz_su_dengesi_rapor(girdi, s)
        return s

    def _havuz_su_dengesi_rapor(
        self, g: HavuzSuDengesiGirdi, s: HavuzSuDengesiSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HAVUZ SU DENGESİ (DIN 19643-1)':^100}")
        L.append(sep)
        L.append(f"Su Hacmi              : {g.su_hacmi_m3:.2f} m³")
        L.append(f"Kullanıcı Sayısı      : {g.kisi_sayisi}")
        L.append(f"Günlük Kullanım       : {g.gunluk_kullanim_saati:.1f} saat")
        L.append(f"Taşma Var mı          : {'Evet' if g.tasma_var else 'Hayır'}")
        L.append(f"Denge Tankı Var mı    : {'Evet' if g.denge_tanki_var else 'Hayır'}")
        L.append("")
        L.append("-" * 100)
        L.append("SONUÇLAR")
        L.append("-" * 100)
        L.append(f"Günlük Taze Su        : {s.gunluk_taze_su_m3:.3f} m³/gün")
        L.append(f"Saatlik Taze Su       : {s.saatlik_taze_su_m3:.3f} m³/saat")
        L.append(f"Yıllık Taze Su        : {s.yillik_taze_su_m3:.1f} m³/yıl")
        L.append(f"Günlük Buharlaşma     : {s.gunluk_buharlasma_m3:.3f} m³/gün")
        L.append(f"Buharlaşma Kütlesi    : {s.gunluk_buharlasma_kg:.1f} kg/gün")
        if g.tasma_var:
            L.append(f"Taşma Debisi          : {s.tasma_debisi_m3_h:.2f} m³/saat")
        if g.denge_tanki_var:
            L.append(f"Denge Tankı Hacmi     : {s.denge_tanki_hacmi_m3:.3f} m³")
            L.append(f"Önerilen Denge Tankı  : {s.onerilen_denge_tanki_m3:.3f} m³")
        L.append("")
        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")
        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  3) HAVUZ SİRKÜLASYON
    # =================================================================
    def havuz_sirkulasyon_hesapla(
        self, girdi: HavuzSirkulasyonGirdi
    ) -> HavuzSirkulasyonSonucu:
        """Havuz sirkülasyon (turnover) debisi hesabı.

        Kaynak: DIN 19643-1
        """
        s = HavuzSirkulasyonSonucu()

        if girdi.turnover_saati <= 0:
            s.uyarilar.append("Turnover süresi sıfır veya negatif!")
            s.rapor_metni = self._havuz_sirkulasyon_rapor(girdi, s)
            return s

        Q_sirk = girdi.su_hacmi_m3 / girdi.turnover_saati
        s.sirkulasyon_debisi_m3_h = Q_sirk
        s.tasarim_debisi_m3_h = Q_sirk * girdi.tasarim_faktoru

        if girdi.kisi_basi_debi_m3_h > 0:
            s.kisi_yuku_m3_h = girdi.kisi_sayisi * girdi.kisi_basi_debi_m3_h
        else:
            s.kisi_yuku_m3_h = 0.0

        s.toplam_debi_m3_h = max(s.tasarim_debisi_m3_h, s.kisi_yuku_m3_h)

        if s.toplam_debi_m3_h > 0:
            s.gercek_turnover_saati = girdi.su_hacmi_m3 / s.toplam_debi_m3_h

        sirk_bilgi = kat.SIRKULASYON_SURELERI.get(girdi.havuz_tipi, {})
        s.onerilen_turnover_saati = sirk_bilgi.get("saat", girdi.turnover_saati)

        # Uyarılar
        if Q_sirk <= 0:
            s.uyarilar.append("Sirkülasyon debisi sıfır veya negatif!")
        if girdi.su_hacmi_m3 <= 0:
            s.uyarilar.append("Su hacmi sıfır veya negatif!")
        if s.gercek_turnover_saati > s.onerilen_turnover_saati * 1.2:
            s.uyarilar.append(
                f"Gerçek turnover ({s.gercek_turnover_saati:.2f} saat) "
                f"önerilen ({s.onerilen_turnover_saati:.2f} saat) değerinden "
                f"%20'den fazla yüksek!"
            )
        if girdi.tasarim_faktoru < 1.0:
            s.uyarilar.append(
                f"Tasarım faktörü ({girdi.tasarim_faktoru}) < 1.0. "
                "Emniyet payı yetersiz olabilir."
            )

        s.rapor_metni = self._havuz_sirkulasyon_rapor(girdi, s)
        return s

    def _havuz_sirkulasyon_rapor(
        self, g: HavuzSirkulasyonGirdi, s: HavuzSirkulasyonSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HAVUZ SİRKÜLASYON (DIN 19643-1)':^100}")
        L.append(sep)
        L.append(f"Su Hacmi              : {g.su_hacmi_m3:.2f} m³")
        L.append(f"Turnover Süresi       : {g.turnover_saati:.2f} saat")
        L.append(f"Tasarım Faktörü       : {g.tasarim_faktoru:.2f}")
        L.append(f"Kullanıcı Sayısı      : {g.kisi_sayisi}")
        L.append("")
        L.append("-" * 100)
        L.append("SONUÇLAR")
        L.append("-" * 100)
        L.append(f"Sirkülasyon Debisi    : {s.sirkulasyon_debisi_m3_h:.2f} m³/saat")
        L.append(f"Tasarım Debisi        : {s.tasarim_debisi_m3_h:.2f} m³/saat")
        if s.kisi_yuku_m3_h > 0:
            L.append(f"Kişi Yükü             : {s.kisi_yuku_m3_h:.2f} m³/saat")
        L.append(f"Toplam Debi (maks)    : {s.toplam_debi_m3_h:.2f} m³/saat")
        L.append(f"Gerçek Turnover       : {s.gercek_turnover_saati:.2f} saat")
        L.append(f"Önerilen Turnover     : {s.onerilen_turnover_saati:.2f} saat")
        L.append("")
        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")
        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  4) HAVUZ FİLTRASYON
    # =================================================================
    def havuz_filtrasyon_hesapla(
        self, girdi: HavuzFiltrasyonGirdi
    ) -> HavuzFiltrasyonSonucu:
        """Havuz filtrasyon sistemi hesabı.

        Kaynak: DIN 19643-2
        """
        s = HavuzFiltrasyonSonucu()

        if girdi.filtre_hizi_m_h <= 0:
            s.uyarilar.append("Filtre hızı sıfır veya negatif!")
            s.rapor_metni = self._havuz_filtrasyon_rapor(girdi, s)
            return s

        Q = girdi.sirkulasyon_debisi_m3_h
        v = girdi.filtre_hizi_m_h
        A = Q / v
        s.filtre_alani_m2 = A

        if A > 0:
            r_m = math.sqrt(A / math.pi)
            s.filtre_capi_m = 2.0 * r_m
            s.filtre_capi_mm = int(round(2.0 * r_m * 1000.0, -1))

        s.filtre_sayisi = 1
        if girdi.sirkulasyon_debisi_m3_h > 100.0:
            s.onerilen_filtre_sayisi = 2
        else:
            s.onerilen_filtre_sayisi = 1

        v_ters = girdi.ters_yikama_hizi_m_h
        s.ters_yikama_debisi_m3_h = A * v_ters
        s.ters_yikama_su_hacmi_m3 = (
            s.ters_yikama_debisi_m3_h * girdi.ters_yikama_suresi_dk / 60.0
        )

        if girdi.ters_yikama_sikligi_gun > 0:
            s.gunluk_ters_yikama_su_m3 = (
                s.ters_yikama_su_hacmi_m3 / girdi.ters_yikama_sikligi_gun
            )

        if A > 0:
            s.gercek_filtre_hizi_m_h = Q / A

        filtre_bilgi = kat.FILTRASYON_HIZLARI.get(girdi.filtre_tipi, {})
        v_min = filtre_bilgi.get("min_m_h", 10.0)
        v_max = filtre_bilgi.get("max_m_h", 30.0)

        if not (v_min <= girdi.filtre_hizi_m_h <= v_max):
            s.hiz_uygun = False
            s.uyarilar.append(
                f"Filtre hızı ({girdi.filtre_hizi_m_h:.1f} m/h) "
                f"standart dışı! (izin: {v_min:.1f}-{v_max:.1f} m/h)"
            )

        if Q <= 0:
            s.uyarilar.append("Sirkülasyon debisi sıfır veya negatif!")
        if A > 20.0:
            s.uyarilar.append(f"Filtre alanı {A:.2f} m² > 20 m². Birden fazla filtre düşünün.")

        s.rapor_metni = self._havuz_filtrasyon_rapor(girdi, s)
        return s

    def _havuz_filtrasyon_rapor(
        self, g: HavuzFiltrasyonGirdi, s: HavuzFiltrasyonSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HAVUZ FİLTRASYON (DIN 19643-2)':^100}")
        L.append(sep)
        L.append(f"Sirkülasyon Debisi    : {g.sirkulasyon_debisi_m3_h:.2f} m³/saat")
        L.append(f"Filtre Tipi           : {g.filtre_tipi}")
        L.append(f"Filtre Hızı           : {g.filtre_hizi_m_h:.1f} m/saat")
        L.append("")
        L.append("-" * 100)
        L.append("SONUÇLAR")
        L.append("-" * 100)
        L.append(f"Filtre Alanı          : {s.filtre_alani_m2:.3f} m²")
        L.append(f"Filtre Çapı           : {s.filtre_capi_mm} mm ({s.filtre_capi_m:.3f} m)")
        L.append(f"Filtre Sayısı         : {s.filtre_sayisi}")
        L.append(f"Önerilen Filtre Sayısı: {s.onerilen_filtre_sayisi}")
        L.append(f"Ters Yıkama Debisi    : {s.ters_yikama_debisi_m3_h:.2f} m³/saat")
        L.append(f"Ters Yıkama Hacmi     : {s.ters_yikama_su_hacmi_m3:.3f} m³")
        if s.gunluk_ters_yikama_su_m3 > 0:
            L.append(f"Günlük Ters Yıkama    : {s.gunluk_ters_yikama_su_m3:.3f} m³/gün")
        L.append(f"Gerçek Filtre Hızı    : {s.gercek_filtre_hizi_m_h:.2f} m/saat")
        L.append(f"Hız Uygun mu          : {'✅ Evet' if s.hiz_uygun else '❌ Hayır'}")
        L.append("")
        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")
        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  5) HAVUZ ISI KAYBI
    # =================================================================
    def havuz_isi_kaybi_hesapla(
        self, girdi: HavuzIsiKaybiGirdi
    ) -> HavuzIsiKaybiSonucu:
        """Havuz ısı kaybı: buharlaşma + iletim + konveksiyon + radyasyon.

        Kaynak: VDI 2089, ASHRAE Handbook
        """
        s = HavuzIsiKaybiSonucu()

        # --- 1. Sıcaklık farkları ---
        dT_su_hava = girdi.su_sicakligi_c - girdi.hava_sicakligi_c
        dT_su_toprak = girdi.su_sicakligi_c - girdi.toprak_sicakligi_c

        # --- 2. Doyma buhar basıncı (kPa) — Antoine ---
        T_su_K = girdi.su_sicakligi_c + 273.15
        log_P_doyma = 8.07131 - 1730.63 / (233.426 + girdi.su_sicakligi_c)
        P_doyma_kpa = (10.0 ** log_P_doyma) * 0.133322

        # --- 3. Kısmi buhar basıncı ---
        log_P_doyma_hava = 8.07131 - 1730.63 / (233.426 + girdi.hava_sicakligi_c)
        P_doyma_hava_kpa = (10.0 ** log_P_doyma_hava) * 0.133322
        P_kismi_kpa = (girdi.hava_bagil_nem_yuzde / 100.0) * P_doyma_hava_kpa

        # --- 4. Buharlaşma kaybı ---
        v_ruzgar = girdi.ruzgar_hizi_ms
        h_fg = 2450.0
        katsayi = 0.089 + 0.0782 * v_ruzgar
        Q_buh_w = (
            girdi.su_yuzey_alani_m2
            * katsayi
            * max(0.0, P_doyma_kpa - P_kismi_kpa)
            * h_fg
        )
        s.buharlasma_kaybi_w = Q_buh_w

        # --- 5. İletim kaybı ---
        A_taban = girdi.su_yuzey_alani_m2
        A_duvar = max(0.0, girdi.toplam_ic_yuzey_m2 - A_taban)
        s.iletim_duvar_w = A_duvar * girdi.iletim_duvar_u * dT_su_toprak
        s.iletim_taban_w = A_taban * girdi.iletim_taban_u * dT_su_toprak

        # --- 6. Konveksiyon ---
        s.konveksiyon_kaybi_w = (
            girdi.su_yuzey_alani_m2 * girdi.konveksiyon_h_w_m2k * dT_su_hava
        )

        # --- 7. Radyasyon ---
        eps = 0.95
        sigma = 5.67e-8
        T_hava_K = girdi.hava_sicakligi_c + 273.15
        Q_rad_w = (
            eps * sigma * girdi.su_yuzey_alani_m2 * (T_su_K ** 4 - T_hava_K ** 4)
        )
        s.radyasyon_kaybi_w = Q_rad_w

        # --- 8. Toplam ---
        s.toplam_kayip_w = (
            s.buharlasma_kaybi_w
            + s.iletim_duvar_w
            + s.iletim_taban_w
            + s.konveksiyon_kaybi_w
            + s.radyasyon_kaybi_w
        )
        s.toplam_kayip_kw = s.toplam_kayip_w / 1000.0

        # --- 9. Rüzgar düzeltmesi ---
        rk = girdi.ruzgar_kayip_katsayisi
        if rk > 1.0:
            s.ruzgar_duzeltme_w = s.toplam_kayip_w * (rk - 1.0)

        # --- 10. Güneş kazancı ---
        if girdi.gunes_kazanc_w_m2 > 0:
            s.gunes_kazanc_w = girdi.su_yuzey_alani_m2 * girdi.gunes_kazanc_w_m2

        # --- 11. Net ---
        s.net_kayip_w = s.toplam_kayip_w + s.ruzgar_duzeltme_w - s.gunes_kazanc_w
        s.net_kayip_kw = s.net_kayip_w / 1000.0

        # --- 12. Yüzde ---
        toplam = s.toplam_kayip_w
        if toplam > 0:
            s.buharlasma_yuzde = (s.buharlasma_kaybi_w / toplam) * 100.0
            s.iletim_yuzde = ((s.iletim_duvar_w + s.iletim_taban_w) / toplam) * 100.0
            s.konveksiyon_yuzde = (s.konveksiyon_kaybi_w / toplam) * 100.0
            s.radyasyon_yuzde = (s.radyasyon_kaybi_w / toplam) * 100.0

        # --- 13. Uyarılar ---
        if girdi.su_sicakligi_c <= girdi.hava_sicakligi_c:
            s.uyarilar.append(
                "Su sıcaklığı hava sıcaklığından düşük! Isı kaybı yerine kazanç olabilir."
            )
        if s.net_kayip_w <= 0:
            s.uyarilar.append(
                "Net ısı kaybı sıfır veya negatif! Güneş kazancı yüksek olabilir."
            )
        if s.buharlasma_yuzde > 70.0:
            s.uyarilar.append(
                f"Buharlaşma kaybı toplamın %{s.buharlasma_yuzde:.1f}'i. "
                "Örtü (cover) düşünün."
            )
        if not girdi.kapali_havuz and girdi.ortu_var:
            s.uyarilar.append("Açık havuzda örtü var. Kullanımda değilken örtün.")

        s.rapor_metni = self._havuz_isi_kaybi_rapor(girdi, s)
        return s

    def _havuz_isi_kaybi_rapor(
        self, g: HavuzIsiKaybiGirdi, s: HavuzIsiKaybiSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HAVUZ ISI KAYBI (VDI 2089)':^100}")
        L.append(sep)
        L.append(f"Su Sıcaklığı          : {g.su_sicakligi_c:.1f} °C")
        L.append(f"Hava Sıcaklığı        : {g.hava_sicakligi_c:.1f} °C")
        L.append(f"Bağıl Nem             : {g.hava_bagil_nem_yuzde:.1f} %")
        L.append(f"Toprak Sıcaklığı      : {g.toprak_sicakligi_c:.1f} °C")
        L.append(f"Kapalı Havuz          : {'Evet' if g.kapali_havuz else 'Hayır'}")
        L.append(f"Örtü Var mı           : {'Evet' if g.ortu_var else 'Hayır'}")
        L.append(f"Rüzgar Hızı           : {g.ruzgar_hizi_ms:.1f} m/s")
        L.append("")
        L.append("-" * 100)
        L.append("ISI KAYBI BİLEŞENLERİ")
        L.append("-" * 100)
        L.append(f"Buharlaşma            : {s.buharlasma_kaybi_w:>10.1f} W   (%{s.buharlasma_yuzde:.1f})")
        L.append(f"İletim (duvar)        : {s.iletim_duvar_w:>10.1f} W")
        L.append(f"İletim (taban)        : {s.iletim_taban_w:>10.1f} W")
        L.append(f"Konveksiyon           : {s.konveksiyon_kaybi_w:>10.1f} W   (%{s.konveksiyon_yuzde:.1f})")
        L.append(f"Radyasyon             : {s.radyasyon_kaybi_w:>10.1f} W   (%{s.radyasyon_yuzde:.1f})")
        L.append(f"İletim Toplam         : {s.iletim_duvar_w + s.iletim_taban_w:>10.1f} W   (%{s.iletim_yuzde:.1f})")
        L.append("-" * 100)
        L.append(f"Toplam Kayıp          : {s.toplam_kayip_w:>10.1f} W   ({s.toplam_kayip_kw:.2f} kW)")
        if s.ruzgar_duzeltme_w > 0:
            L.append(f"Rüzgar Düzeltmesi     : {s.ruzgar_duzeltme_w:>10.1f} W")
        if s.gunes_kazanc_w > 0:
            L.append(f"Güneş Kazancı         : {s.gunes_kazanc_w:>10.1f} W")
        L.append("-" * 100)
        L.append(f"NET ISI KAYBI         : {s.net_kayip_w:>10.1f} W   ({s.net_kayip_kw:.2f} kW)")
        L.append("")
        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")
        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  6) HAVUZ ISITMA
    # =================================================================
    def havuz_isitma_hesapla(
        self, girdi: HavuzIsitmaGirdi
    ) -> HavuzIsitmaSonucu:
        """Havuz ısıtma yükü ve ısıtıcı kapasitesi hesabı.

        Kaynak: VDI 2089, TEMA Standards
        """
        s = HavuzIsitmaSonucu()

        # --- 1. İlk ısıtma yükü ---
        rho = _su_yogunlugu(28.0)
        m_su = girdi.su_hacmi_m3 * rho
        c_p = 4.186
        dT = girdi.hedef_sicaklik_c - girdi.ilk_sicaklik_c

        if girdi.isitma_suresi_saat > 0 and dT > 0:
            Q_ilk = (m_su * c_p * dT) / (girdi.isitma_suresi_saat * 3600.0)
        else:
            Q_ilk = 0.0
        s.ilk_isitma_yuku_kw = Q_ilk

        # --- 2. Sürekli ---
        s.surekli_isitma_yuku_kw = girdi.net_isi_kaybi_kw

        # --- 3. Toplam ---
        s.toplam_isitma_yuku_kw = max(Q_ilk, s.surekli_isitma_yuku_kw)

        # --- 4. Enerji ---
        s.ilk_isitma_enerjisi_kwh = Q_ilk * girdi.isitma_suresi_saat
        s.gunluk_enerji_kwh = s.surekli_isitma_yuku_kw * 24.0
        s.yillik_enerji_kwh = s.gunluk_enerji_kwh * 150.0

        # --- 5. Isıtıcı seçimi ---
        verim = girdi.isitici_verim_yuzde / 100.0
        if verim > 0:
            s.onerilen_isitici_kw = s.toplam_isitma_yuku_kw / verim
        else:
            s.uyarilar.append("Isıtıcı verimi sıfır veya negatif!")
            s.onerilen_isitici_kw = s.toplam_isitma_yuku_kw

        # --- 6. Buhar eşanjörü ---
        if "Buhar" in girdi.isitma_yontemi:
            P_buhar = girdi.buhar_basinc_bar
            h_buhar = 2501.0 + 1.84 * girdi.buhar_sicaklik_c
            if P_buhar > 1.0:
                h_buhar += 12.0 * math.log(P_buhar)
            h_kondens = 4.186 * 90.0

            dH = h_buhar - h_kondens
            if dH > 0:
                s.buhar_debisi_kg_h = s.toplam_isitma_yuku_kw * 3600.0 / dH

            dT1 = girdi.buhar_sicaklik_c - girdi.hedef_sicaklik_c
            dT2 = 90.0 - girdi.ilk_sicaklik_c
            if dT1 > 0 and dT2 > 0 and abs(dT1 - dT2) > 0.01:
                s.lmtd_c = (dT1 - dT2) / math.log(dT1 / dT2)
            elif dT1 > 0:
                s.lmtd_c = dT1

            U = 4000.0
            if s.lmtd_c > 0 and U > 0:
                s.esanjor_alani_m2 = s.toplam_isitma_yuku_kw * 1000.0 / (U * s.lmtd_c)
                if s.esanjor_alani_m2 < 0.5:
                    s.uyarilar.append(
                        f"Eşanjör alanı {s.esanjor_alani_m2:.2f} m² çok küçük. U değerini kontrol edin."
                    )

        # --- 7. Güneş katkısı ---
        if girdi.gunes_kolektor_alani_m2 > 0:
            s.gunes_katki_kw = (
                girdi.gunes_kolektor_alani_m2 * 0.5 * (girdi.gunes_verim_yuzde / 100.0)
            )
            if s.toplam_isitma_yuku_kw > 0:
                s.gunes_katki_yuzde = (s.gunes_katki_kw / s.toplam_isitma_yuku_kw) * 100.0

        # --- 8. Uyarılar ---
        if dT <= 0:
            s.uyarilar.append("Hedef sıcaklık ilk sıcaklıktan düşük veya eşit! Isıtma gerekmez.")
        if girdi.isitma_suresi_saat <= 0:
            s.uyarilar.append("Isıtma süresi sıfır veya negatif!")
        if s.onerilen_isitici_kw > 500:
            s.uyarilar.append(
                f"Isıtıcı gücü {s.onerilen_isitici_kw:.1f} kW çok yüksek. "
                "Çoklu ısıtıcı veya kademeli çalışma düşünün."
            )

        s.rapor_metni = self._havuz_isitma_rapor(girdi, s)
        return s

    def _havuz_isitma_rapor(
        self, g: HavuzIsitmaGirdi, s: HavuzIsitmaSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HAVUZ ISITMA HESABI (VDI 2089)':^100}")
        L.append(sep)
        L.append(f"Isıtma Yöntemi        : {g.isitma_yontemi}")
        L.append(f"Su Hacmi              : {g.su_hacmi_m3:.2f} m³")
        L.append(f"İlk / Hedef Sıcaklık  : {g.ilk_sicaklik_c:.1f} / {g.hedef_sicaklik_c:.1f} °C")
        L.append(f"Isıtma Süresi         : {g.isitma_suresi_saat:.1f} saat")
        L.append(f"Net Isı Kaybı         : {g.net_isi_kaybi_kw:.2f} kW")
        L.append(f"Isıtıcı Verimi        : %{g.isitici_verim_yuzde:.1f}")
        L.append("")
        L.append("-" * 100)
        L.append("SONUÇLAR")
        L.append("-" * 100)
        L.append(f"İlk Isıtma Yükü       : {s.ilk_isitma_yuku_kw:.2f} kW")
        L.append(f"Sürekli Isıtma Yükü   : {s.surekli_isitma_yuku_kw:.2f} kW")
        L.append(f"Toplam Isıtma Yükü    : {s.toplam_isitma_yuku_kw:.2f} kW")
        L.append(f"İlk Isıtma Enerjisi   : {s.ilk_isitma_enerjisi_kwh:.1f} kWh")
        L.append(f"Günlük Enerji         : {s.gunluk_enerji_kwh:.1f} kWh")
        L.append(f"Yıllık Enerji (150g)  : {s.yillik_enerji_kwh:.1f} kWh")
        L.append(f"Önerilen Isıtıcı      : {s.onerilen_isitici_kw:.2f} kW")
        if s.buhar_debisi_kg_h > 0:
            L.append("-" * 100)
            L.append(f"Buhar Debisi          : {s.buhar_debisi_kg_h:.1f} kg/saat")
            L.append(f"LMTD                  : {s.lmtd_c:.2f} °C")
            L.append(f"Eşanjör Alanı         : {s.esanjor_alani_m2:.3f} m²")
        if s.gunes_katki_kw > 0:
            L.append("-" * 100)
            L.append(f"Güneş Katkısı         : {s.gunes_katki_kw:.2f} kW (%{s.gunes_katki_yuzde:.1f})")
        L.append("")
        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")
        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  7) HAVUZ KİMYASAL DOZAJ
    # =================================================================
    def havuz_kimyasal_hesapla(
        self, girdi: HavuzKimyasalGirdi
    ) -> HavuzKimyasalSonucu:
        """Havuz kimyasal dozaj: klor, pH, algen, flokülant, UV, ozon.

        Kaynak: DIN 19643-3
        """
        s = HavuzKimyasalSonucu()

        # --- 1. Klor ---
        V_su = girdi.su_hacmi_m3
        klor_kayip_mg_l = 1.0
        s.gunluk_klor_kg = V_su * klor_kayip_mg_l / 1000.0
        s.saatlik_klor_kg = s.gunluk_klor_kg / 24.0
        s.yillik_klor_kg = s.gunluk_klor_kg * 365.0

        klor_bilgi = kat.KIMYASAL_DOZAJ_ORANLARI.get(girdi.klor_tipi, {})
        aktif_yuzde = klor_bilgi.get("aktif_yuzde", 100.0)
        if aktif_yuzde > 0:
            s.klor_cozelti_l_gun = (s.gunluk_klor_kg / aktif_yuzde) * 100.0

        # --- 2. pH ---
        ph_fark = girdi.mevcut_ph - girdi.hedef_ph
        if abs(ph_fark) > 0.1:
            doz_kg = abs(ph_fark) * 5.0
            s.gunluk_ph_duzeltici_kg = doz_kg
            s.ph_duzeltme_yonu = "dusurucu" if ph_fark > 0 else "yukseltici"

        # --- 3. Algen ---
        if girdi.algen_kullan:
            algen_bilgi = kat.KIMYASAL_DOZAJ_ORANLARI.get("algen_olusturucu", {})
            doz_mg_l = algen_bilgi.get("doz_mg_l", 0.05)
            s.gunluk_algen_kg = V_su * doz_mg_l / 1000.0

        # --- 4. Flokülant ---
        if girdi.flokulant_kullan:
            flok_bilgi = kat.KIMYASAL_DOZAJ_ORANLARI.get("flokulant", {})
            doz_mg_l = flok_bilgi.get("doz_mg_l", 0.1)
            s.gunluk_flokulant_kg = V_su * doz_mg_l / 1000.0

        # --- 5. UV ---
        if girdi.uv_kullan:
            Q_m3_h = girdi.sirkulasyon_debisi_m3_h
            s.uv_guc_w = Q_m3_h * 40.0 * 0.28

        # --- 6. Ozon ---
        if girdi.ozon_kullan:
            ozon_bilgi = kat.KIMYASAL_DOZAJ_ORANLARI.get("ozon", {})
            doz_mg_l = ozon_bilgi.get("doz_mg_l", 0.5)
            s.ozon_uretim_g_h = girdi.sirkulasyon_debisi_m3_h * doz_mg_l

        # --- 7. Standart kontrolü ---
        ph_limit = kat.SU_KALITE_LIMITLERI.get("ph", {})
        klor_limit = kat.SU_KALITE_LIMITLERI.get("serbest_klor_mg_l", {})
        ph_min = ph_limit.get("min", 6.5)
        ph_max = ph_limit.get("max", 7.6)
        klor_min = klor_limit.get("min", 0.3)
        klor_max = klor_limit.get("max", 1.2)

        s.ph_uygun = ph_min <= girdi.hedef_ph <= ph_max
        s.klor_uygun = klor_min <= girdi.hedef_serbest_klor_mg_l <= klor_max

        # --- 8. Uyarılar ---
        if not s.ph_uygun:
            s.uyarilar.append(
                f"Hedef pH ({girdi.hedef_ph}) standart dışı! İzin: {ph_min}-{ph_max}"
            )
        if not s.klor_uygun:
            s.uyarilar.append(
                f"Hedef klor ({girdi.hedef_serbest_klor_mg_l} mg/L) standart dışı! "
                f"İzin: {klor_min}-{klor_max} mg/L"
            )
        if V_su <= 0:
            s.uyarilar.append("Su hacmi sıfır veya negatif!")

        s.rapor_metni = self._havuz_kimyasal_rapor(girdi, s)
        return s

    def _havuz_kimyasal_rapor(
        self, g: HavuzKimyasalGirdi, s: HavuzKimyasalSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HAVUZ KİMYASAL DOZAJ (DIN 19643-3)':^100}")
        L.append(sep)
        L.append(f"Su Hacmi              : {g.su_hacmi_m3:.2f} m³")
        L.append(f"Sirkülasyon Debisi    : {g.sirkulasyon_debisi_m3_h:.2f} m³/saat")
        L.append(f"Hedef pH              : {g.hedef_ph:.2f}")
        L.append(f"Hedef Klor            : {g.hedef_serbest_klor_mg_l:.2f} mg/L")
        L.append(f"Mevcut pH             : {g.mevcut_ph:.2f}")
        L.append(f"Mevcut Klor           : {g.mevcut_serbest_klor_mg_l:.2f} mg/L")
        L.append("")
        L.append("-" * 100)
        L.append("KİMYASAL DOZAJLARI")
        L.append("-" * 100)
        L.append(f"Günlük Klor           : {s.gunluk_klor_kg:.3f} kg/gün")
        L.append(f"Saatlik Klor          : {s.saatlik_klor_kg:.3f} kg/saat")
        L.append(f"Yıllık Klor           : {s.yillik_klor_kg:.1f} kg/yıl")
        L.append(f"Klor Çözeltisi (%12)  : {s.klor_cozelti_l_gun:.2f} L/gün")
        if s.gunluk_ph_duzeltici_kg > 0:
            L.append(f"pH Düzeltici ({s.ph_duzeltme_yonu}) : {s.gunluk_ph_duzeltici_kg:.3f} kg/gün")
        if s.gunluk_algen_kg > 0:
            L.append(f"Algen                 : {s.gunluk_algen_kg:.4f} kg/gün")
        if s.gunluk_flokulant_kg > 0:
            L.append(f"Flokülant             : {s.gunluk_flokulant_kg:.4f} kg/gün")
        if s.uv_guc_w > 0:
            L.append(f"UV Gücü               : {s.uv_guc_w:.1f} W")
        if s.ozon_uretim_g_h > 0:
            L.append(f"Ozon Üretimi          : {s.ozon_uretim_g_h:.2f} g/saat")
        L.append("")
        L.append("-" * 100)
        L.append("STANDART KONTROLÜ")
        L.append("-" * 100)
        L.append(f"pH Uygun              : {'✅ Evet' if s.ph_uygun else '❌ Hayır'}")
        L.append(f"Klor Uygun            : {'✅ Evet' if s.klor_uygun else '❌ Hayır'}")
        L.append("")
        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")
        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  8) HAVUZ POMPA
    # =================================================================
    def havuz_pompa_hesapla(
        self, girdi: HavuzPompaGirdi
    ) -> HavuzPompaSonucu:
        """Havuz sirkülasyon pompası seçimi.

        Kaynak: TS EN 13451-3, HI 9.6.1, Colebrook-White
        """
        s = HavuzPompaSonucu()

        Q = girdi.tasarim_debisi_m3_h
        s.tasarim_debisi_m3_h = Q
        s.tasarim_debisi_l_s = Q * 1000.0 / 3600.0

        if Q <= 0:
            s.uyarilar.append("Tasarım debisi sıfır veya negatif!")
            s.rapor_metni = self._havuz_pompa_rapor(girdi, s)
            return s

        T_su = 28.0
        rho = _su_yogunlugu(T_su)
        nu = _kinematik_viskozite(T_su)
        g = 9.81

        D_emme_m = girdi.emme_dn_mm / 1000.0
        D_basma_m = girdi.basma_dn_mm / 1000.0
        A_emme = math.pi * (D_emme_m ** 2) / 4.0
        A_basma = math.pi * (D_basma_m ** 2) / 4.0

        Q_m3_s = Q / 3600.0
        s.emme_hiz_ms = Q_m3_s / A_emme if A_emme > 0 else 0.0
        s.basma_hiz_ms = Q_m3_s / A_basma if A_basma > 0 else 0.0

        if nu > 0:
            s.reynolds_emme = s.emme_hiz_ms * D_emme_m / nu
            s.reynolds_basma = s.basma_hiz_ms * D_basma_m / nu

        # Sürtünme katsayıları
        epsilon = 0.007  # PVC-U
        f_emme = _colebrook(s.reynolds_emme, epsilon, D_emme_m)
        f_basma = _colebrook(s.reynolds_basma, epsilon, D_basma_m)

        # Sürtünme kayıpları
        h_f_emme = f_emme * (girdi.emme_hatti_uzunlugu_m / D_emme_m) * (s.emme_hiz_ms ** 2) / (2.0 * g) if D_emme_m > 0 else 0.0
        h_f_basma = f_basma * (girdi.basma_hatti_uzunlugu_m / D_basma_m) * (s.basma_hiz_ms ** 2) / (2.0 * g) if D_basma_m > 0 else 0.0

        s.emme_surtunme_bar = rho * g * h_f_emme / 1e5
        s.basma_surtunme_bar = rho * g * h_f_basma / 1e5

        # Yerel kayıplar
        def yerel_kayip(fittings: dict, v_ms: float) -> float:
            toplam_xi = 0.0
            for isim, adet in fittings.items():
                xi = kat.YEREL_KAYIP_KATSAYILARI.get(isim, 0.0)
                toplam_xi += xi * adet
            return toplam_xi * (v_ms ** 2) / (2.0 * g)

        h_y_emme = yerel_kayip(girdi.emme_fittings, s.emme_hiz_ms)
        h_y_basma = yerel_kayip(girdi.basma_fittings, s.basma_hiz_ms)

        s.emme_yerel_bar = rho * g * h_y_emme / 1e5
        s.basma_yerel_bar = rho * g * h_y_basma / 1e5

        # Ekipman kayıpları
        s.ekipman_kayip_bar = (
            girdi.filtre_kayip_bar
            + girdi.isitici_kayip_bar
            + girdi.kimyasal_kayip_bar
            + girdi.diger_kayip_bar
        )

        # Toplam kayıp
        s.toplam_kayip_bar = (
            s.emme_surtunme_bar
            + s.emme_yerel_bar
            + s.basma_surtunme_bar
            + s.basma_yerel_bar
            + s.ekipman_kayip_bar
        )

        # Toplam basınç
        statik_bar = rho * g * girdi.statik_yukseklik_m / 1e5
        s.toplam_basinc_bar = s.toplam_kayip_bar + statik_bar
        s.toplam_basinc_mss = s.toplam_basinc_bar * 1e5 / (rho * g)

        # Pompa gücü
        H_m = s.toplam_basinc_mss
        P_hidrolik_w = rho * g * Q_m3_s * H_m
        P_hidrolik_kw = P_hidrolik_w / 1000.0

        verim_yuzde = 70.0 if Q < 50 else (75.0 if Q < 200 else 80.0)
        s.pompa_verim_yuzde = verim_yuzde

        if verim_yuzde > 0:
            s.onerilen_pompa_kw = P_hidrolik_kw / (verim_yuzde / 100.0) * girdi.emniyet_faktoru

        # NPSH
        P_atm_pa = 101325.0
        P_buhar_pa = 3780.0
        h_atm = (P_atm_pa - P_buhar_pa) / (rho * g)
        z_emme = 0.5
        s.npsh_mevcut_m = h_atm + z_emme - h_f_emme - h_y_emme
        s.npsh_gerekli_m = 3.5

        # Kontroller
        emme_limit = kat.BORU_CAPLARI["emme_hatti_dn"]["maks_hiz_ms"]
        basma_limit = kat.BORU_CAPLARI["basma_hatti_dn"]["maks_hiz_ms"]

        s.emme_hiz_uygun = s.emme_hiz_ms <= emme_limit
        s.basma_hiz_uygun = s.basma_hiz_ms <= basma_limit
        s.npsh_uygun = s.npsh_mevcut_m >= s.npsh_gerekli_m

        # Uyarılar
        if not s.emme_hiz_uygun:
            s.uyarilar.append(
                f"Emme hızı {s.emme_hiz_ms:.2f} m/s > limit {emme_limit} m/s. Daha büyük DN seçin."
            )
        if not s.basma_hiz_uygun:
            s.uyarilar.append(
                f"Basma hızı {s.basma_hiz_ms:.2f} m/s > limit {basma_limit} m/s. Daha büyük DN seçin."
            )
        if not s.npsh_uygun:
            s.uyarilar.append(
                f"NPSH yetersiz! Mevcut {s.npsh_mevcut_m:.2f} m < gerekli {s.npsh_gerekli_m:.2f} m. Kavitasyon riski."
            )
        if s.toplam_basinc_bar > 3.0:
            s.uyarilar.append(
                f"Toplam basınç {s.toplam_basinc_bar:.2f} bar > 3 bar. Yüksek basınç pompası gerekebilir."
            )

        s.rapor_metni = self._havuz_pompa_rapor(girdi, s)
        return s


    # =================================================================
    #  9) HAVUZ BORU
    # =================================================================
    def havuz_boru_hesapla(
        self, girdi: HavuzBoruGirdi
    ) -> HavuzBoruSonucu:
        """Havuz borulama hesabı: emme, basma, dönüş, taşma kanalı.

        Kaynak: TS EN 13451-3, Manning (taşma kanalı)
        """
        s = HavuzBoruSonucu()

        Q = girdi.tasarim_debisi_m3_h
        if Q <= 0:
            s.uyarilar.append("Tasarım debisi sıfır veya negatif!")
            s.rapor_metni = self._havuz_boru_rapor(girdi, s)
            return s

        # --- Su özellikleri ---
        T_su = girdi.su_sicakligi_c
        rho = _su_yogunlugu(T_su)
        nu = _kinematik_viskozite(T_su)
        g = 9.81
        Q_m3_s = Q / 3600.0

        # --- Yerel kayıp yardımcı ---
        def _yerel_kayip(fittings: dict, v_ms: float) -> float:
            """Yerel kayıp (m) = Σ(ξ × v²/(2g))."""
            toplam_xi = 0.0
            for isim, adet in fittings.items():
                xi = kat.YEREL_KAYIP_KATSAYILARI.get(isim, 0.0)
                toplam_xi += xi * adet
            return toplam_xi * (v_ms ** 2) / (2.0 * g)

        # --- 1. EMME HATTI ---
        D_emme_m = girdi.emme_hatti_dn_mm / 1000.0
        A_emme = math.pi * (D_emme_m ** 2) / 4.0
        s.emme_hiz_ms = Q_m3_s / A_emme if A_emme > 0 else 0.0
        s.emme_reynolds = s.emme_hiz_ms * D_emme_m / nu if nu > 0 else 0.0

        f_emme = _colebrook(s.emme_reynolds, girdi.boru_puruzluluk_mm, D_emme_m)
        h_f_emme = (
            f_emme * (girdi.emme_hatti_uzunlugu_m / D_emme_m) * (s.emme_hiz_ms ** 2) / (2.0 * g)
            if D_emme_m > 0 else 0.0
        )
        h_y_emme = _yerel_kayip(girdi.emme_hatti_fittings, s.emme_hiz_ms)

        s.emme_surtunme_bar = rho * g * h_f_emme / 1e5
        s.emme_yerel_bar = rho * g * h_y_emme / 1e5
        s.emme_toplam_bar = s.emme_surtunme_bar + s.emme_yerel_bar

        # Emme hız limiti
        emme_limit = kat.BORU_CAPLARI["emme_hatti_dn"]["maks_hiz_ms"]
        s.emme_hiz_uygun = s.emme_hiz_ms <= emme_limit
        if not s.emme_hiz_uygun:
            s.uyarilar.append(
                f"Emme hızı {s.emme_hiz_ms:.2f} m/s > limit {emme_limit} m/s!"
            )

        # --- 2. BASMA HATTI ---
        D_basma_m = girdi.basma_hatti_dn_mm / 1000.0
        A_basma = math.pi * (D_basma_m ** 2) / 4.0
        s.basma_hiz_ms = Q_m3_s / A_basma if A_basma > 0 else 0.0
        s.basma_reynolds = s.basma_hiz_ms * D_basma_m / nu if nu > 0 else 0.0

        f_basma = _colebrook(s.basma_reynolds, girdi.boru_puruzluluk_mm, D_basma_m)
        h_f_basma = (
            f_basma * (girdi.basma_hatti_uzunlugu_m / D_basma_m) * (s.basma_hiz_ms ** 2) / (2.0 * g)
            if D_basma_m > 0 else 0.0
        )
        h_y_basma = _yerel_kayip(girdi.basma_hatti_fittings, s.basma_hiz_ms)

        s.basma_surtunme_bar = rho * g * h_f_basma / 1e5
        s.basma_yerel_bar = rho * g * h_y_basma / 1e5
        s.basma_toplam_bar = s.basma_surtunme_bar + s.basma_yerel_bar

        basma_limit = kat.BORU_CAPLARI["basma_hatti_dn"]["maks_hiz_ms"]
        s.basma_hiz_uygun = s.basma_hiz_ms <= basma_limit
        if not s.basma_hiz_uygun:
            s.uyarilar.append(
                f"Basma hızı {s.basma_hiz_ms:.2f} m/s > limit {basma_limit} m/s!"
            )

        # --- 3. DÖNÜŞ HATTI ---
        # Dönüş hattı debisi = tasarım debisi (aynı)
        D_donus_m = girdi.donus_hatti_dn_mm / 1000.0
        A_donus = math.pi * (D_donus_m ** 2) / 4.0
        s.donus_hiz_ms = Q_m3_s / A_donus if A_donus > 0 else 0.0

        # Her dönüş noktasına düşen debi
        if girdi.donus_nokta_sayisi > 0:
            s.donus_nokta_debi_m3_h = Q / girdi.donus_nokta_sayisi

        # Dönüş hattı kayıp (aynı uzunluk varsayımı: basma kadar)
        f_donus = _colebrook(s.donus_hiz_ms * D_donus_m / nu if nu > 0 else 0, girdi.boru_puruzluluk_mm, D_donus_m)
        h_f_donus = (
            f_donus * (girdi.donus_hatti_uzunlugu_m / D_donus_m) * (s.donus_hiz_ms ** 2) / (2.0 * g)
            if D_donus_m > 0 else 0.0
        )
        s.donus_toplam_bar = rho * g * h_f_donus / 1e5

        donus_limit = kat.BORU_CAPLARI["donus_hatti_dn"]["maks_hiz_ms"]
        s.donus_hiz_uygun = s.donus_hiz_ms <= donus_limit
        if not s.donus_hiz_uygun:
            s.uyarilar.append(
                f"Dönüş hızı {s.donus_hiz_ms:.2f} m/s > limit {donus_limit} m/s!"
            )

        # --- 4. TAŞMA KANALI (Manning) ---
        # v = (1/n) × R^(2/3) × S^(1/2)
        # Açık kanal, yarı dolu (dikdörtgen) varsayımı
        if girdi.tasma_var:
            # Taşma debisi ≈ günlük taze su / 8 saat (Modül 2'den)
            # Basit: tasarım debisinin %10'u
            s.tasma_debisi_m3_h = Q * 0.10
            Q_tasma_m3_s = s.tasma_debisi_m3_h / 3600.0

            # Kanal boyutu (mm) → m
            b_kanal_m = girdi.tasma_kanali_dn_mm / 1000.0
            h_su_m = b_kanal_m * 0.5  # yarı dolu

            A_kanal = b_kanal_m * h_su_m
            P_islak = b_kanal_m + 2.0 * h_su_m
            R_hidrolik = A_kanal / P_islak if P_islak > 0 else 0.0

            # Manning n (beton/pvc kaplı ≈ 0.013)
            n_manning = 0.013

            # Eğim (varsayım: 0.5% = 0.005)
            S_egim = 0.005

            if R_hidrolik > 0 and n_manning > 0:
                v_manning = (1.0 / n_manning) * (R_hidrolik ** (2.0 / 3.0)) * math.sqrt(S_egim)
            else:
                v_manning = 0.0

            s.tasma_hiz_ms = v_manning

            # Manning ile taşınabilecek debi
            Q_tasma_kapasite = v_manning * A_kanal  # m³/s

            # Hız kontrolü
            tasma_limit = kat.BORU_CAPLARI["tasma_kanali_dn"]["maks_hiz_ms"]
            s.tasma_hiz_uygun = s.tasma_hiz_ms <= tasma_limit

            if Q_tasma_m3_s > Q_tasma_kapasite:
                s.uyarilar.append(
                    f"Taşma kanalı yetersiz! Gerekli {Q_tasma_m3_s*3600:.2f} m³/h > "
                    f"kapasite {Q_tasma_kapasite*3600:.2f} m³/h."
                )
            if not s.tasma_hiz_uygun:
                s.uyarilar.append(
                    f"Taşma hızı {s.tasma_hiz_ms:.3f} m/s > limit {tasma_limit} m/s!"
                )

        # --- 5. TOPLAM BORU KAYBI ---
        s.toplam_boru_kaybi_bar = s.emme_toplam_bar + s.basma_toplam_bar + s.donus_toplam_bar

        # --- 6. Rapor ---
        s.rapor_metni = self._havuz_boru_rapor(girdi, s)

        return s

    def _havuz_boru_rapor(
        self, g: HavuzBoruGirdi, s: HavuzBoruSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HAVUZ BORULAMA (TS EN 13451-3)':^100}")
        L.append(sep)

        L.append(f"Tasarım Debisi        : {g.tasarim_debisi_m3_h:.2f} m³/saat")
        L.append(f"Boru Malzemesi        : {g.boru_malzemesi}")
        L.append("")
        L.append("-" * 100)
        L.append("EMME HATTI")
        L.append("-" * 100)
        L.append(f"DN                    : {g.emme_hatti_dn_mm} mm")
        L.append(f"Uzunluk               : {g.emme_hatti_uzunlugu_m:.1f} m")
        L.append(f"Hız                   : {s.emme_hiz_ms:.2f} m/s")
        L.append(f"Reynolds              : {s.emme_reynolds:.0f}")
        L.append(f"Sürtünme Kaybı        : {s.emme_surtunme_bar:.4f} bar")
        L.append(f"Yerel Kayıp           : {s.emme_yerel_bar:.4f} bar")
        L.append(f"Toplam                : {s.emme_toplam_bar:.4f} bar")
        L.append(f"Hız Uygun             : {'✅ Evet' if s.emme_hiz_uygun else '❌ Hayır'}")
        L.append("")
        L.append("-" * 100)
        L.append("BASMA HATTI")
        L.append("-" * 100)
        L.append(f"DN                    : {g.basma_hatti_dn_mm} mm")
        L.append(f"Uzunluk               : {g.basma_hatti_uzunlugu_m:.1f} m")
        L.append(f"Hız                   : {s.basma_hiz_ms:.2f} m/s")
        L.append(f"Reynolds              : {s.basma_reynolds:.0f}")
        L.append(f"Sürtünme Kaybı        : {s.basma_surtunme_bar:.4f} bar")
        L.append(f"Yerel Kayıp           : {s.basma_yerel_bar:.4f} bar")
        L.append(f"Toplam                : {s.basma_toplam_bar:.4f} bar")
        L.append(f"Hız Uygun             : {'✅ Evet' if s.basma_hiz_uygun else '❌ Hayır'}")
        L.append("")
        L.append("-" * 100)
        L.append("DÖNÜŞ HATTI")
        L.append("-" * 100)
        L.append(f"DN                    : {g.donus_hatti_dn_mm} mm")
        L.append(f"Uzunluk               : {g.donus_hatti_uzunlugu_m:.1f} m")
        L.append(f"Dönüş Nokta Sayısı    : {g.donus_nokta_sayisi}")
        L.append(f"Her Nokta Debi        : {s.donus_nokta_debi_m3_h:.2f} m³/saat")
        L.append(f"Hız                   : {s.donus_hiz_ms:.2f} m/s")
        L.append(f"Toplam                : {s.donus_toplam_bar:.4f} bar")
        L.append(f"Hız Uygun             : {'✅ Evet' if s.donus_hiz_uygun else '❌ Hayır'}")
        L.append("")

        if g.tasma_var:
            L.append("-" * 100)
            L.append("TAŞMA KANALI (Manning)")
            L.append("-" * 100)
            L.append(f"DN                    : {g.tasma_kanali_dn_mm} mm")
            L.append(f"Uzunluk               : {g.tasma_kanali_uzunlugu_m:.1f} m")
            L.append(f"Taşma Debisi          : {s.tasma_debisi_m3_h:.3f} m³/saat")
            L.append(f"Hız (Manning)         : {s.tasma_hiz_ms:.3f} m/s")
            L.append(f"Hız Uygun             : {'✅ Evet' if s.tasma_hiz_uygun else '❌ Hayır'}")
            L.append("")

        L.append("-" * 100)
        L.append(f"TOPLAM BORU KAYBI     : {s.toplam_boru_kaybi_bar:.4f} bar")
        L.append("")

        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  10) HAVUZ NEM ALMA
    # =================================================================
    def havuz_nem_alma_hesapla(
        self, girdi: HavuzNemAlmaGirdi
    ) -> HavuzNemAlmaSonucu:
        """Kapalı havuz nem alma hesabı.

        Kaynak: VDI 2089
        """
        s = HavuzNemAlmaSonucu()

        # --- 1. Doyma buhar basıncı (Magnus formülü) ---
        def _P_doyma_kpa(T_c: float) -> float:
            """Doyma buhar basıncı (kPa) — Magnus."""
            return 0.61094 * math.exp(17.625 * T_c / (T_c + 243.04))

        P_su = _P_doyma_kpa(girdi.su_sicakligi_c)
        P_ic_hava = _P_doyma_kpa(girdi.ic_hava_sicakligi_c)
        P_dis_hava = _P_doyma_kpa(girdi.dis_hava_sicakligi_c)

        # --- 2. Özgül nem (g/kg) ---
        # x = 622 × P_buhar / (P_atm - P_buhar)
        P_atm = 101.325  # kPa

        def _ozgul_nem(P_buhar_kpa: float) -> float:
            if P_atm <= P_buhar_kpa:
                return 0.0
            return 622.0 * P_buhar_kpa / (P_atm - P_buhar_kpa)

        # İç hava özgül nem (bağıl nem ile)
        P_buhar_ic = (girdi.ic_bagil_nem_yuzde / 100.0) * P_ic_hava
        s.ic_ozgul_nem_g_kg = _ozgul_nem(P_buhar_ic)

        # Dış hava özgül nem
        P_buhar_dis = (girdi.dis_bagil_nem_yuzde / 100.0) * P_dis_hava
        s.dis_ozgul_nem_g_kg = _ozgul_nem(P_buhar_dis)

        s.nem_farki_g_kg = s.dis_ozgul_nem_g_kg - s.ic_ozgul_nem_g_kg

        # --- 3. Buharlaşma (VDI 2089 yaklaşımı) ---
        # m_buh (kg/h) = β × A × (x_doyma_su - x_ic) / 1000
        # β ≈ 25 kg/(m²·h) (kapalı havuz)
        # Alternatif basit: Modül 5'teki formülü kullan

        # Basit yaklaşım: ASHRAE formülü (havuz suyu için)
        v_ruzgar = 0.1  # İç mekan, hafif
        katsayi = 0.089 + 0.0782 * v_ruzgar
        dP = max(0.0, P_su - P_buhar_ic)

        # W_buh (kg/h) = A × katsayı × ΔP (kPa) × 3600 / h_fg
        h_fg = 2450.0  # kJ/kg
        # Q_buh (kW) = A × katsayı × ΔP × h_fg / 1000  (Modül 5'ten)
        Q_buh_w = girdi.su_yuzey_alani_m2 * katsayi * dP * h_fg
        # m_buh (kg/h) = Q_buh / h_fg × 3600
        s.buharlasma_kg_h = (Q_buh_w / 1000.0) * 3600.0 / h_fg
        s.buharlasma_l_s = s.buharlasma_kg_h / 3.6

        # --- 4. Toplam nem yükü (kişi + buharlaşma) ---
        # Kişi başı nem: ~50 g/h (hafif aktivite)
        kisi_nem_g_h = girdi.kisi_sayisi * 50.0
        s.toplam_nem_yuku_kg_h = s.buharlasma_kg_h + kisi_nem_g_h / 1000.0

        # --- 5. Gizli ısı ---
        # Q_gizli = m_buh × h_fg / 3600 (kW)
        s.gizli_isi_kw = s.buharlasma_kg_h * h_fg / 3600.0

        # --- 6. Gerekli nem alma kapasitesi ---
        # Nem yükü + emniyet (%20)
        s.gerekli_nem_alma_kg_h = s.toplam_nem_yuku_kg_h
        s.onerilen_nem_alma_kg_h = s.gerekli_nem_alma_kg_h * 1.2

        # Nem alma kapasitesi (kW)
        s.nem_alma_kapasitesi_kw = s.onerilen_nem_alma_kg_h * h_fg / 3600.0

        # --- 7. Havalandırma debisi ---
        # Q_hava (m³/h) = m_nem (kg/h) / (ρ_hava × Δx/1000)
        # ρ_hava ≈ 1.18 kg/m³ (30°C)
        rho_hava = 1.18
        if abs(s.nem_farki_g_kg) > 0.1:
            # Dış hava daha nemliyse: seyreltme
            # İç hava daha nemliyse: dış hava ile değişim
            dx_kg_kg = abs(s.nem_farki_g_kg) / 1000.0
            s.gerekli_havalandirma_m3_h = s.gerekli_nem_alma_kg_h / (rho_hava * dx_kg_kg)
        else:
            # Eşit nem: minimum havalandırma
            s.gerekli_havalandirma_m3_h = girdi.salon_hacmi_m3 * 3.0  # 3 hava değişimi

        # Önerilen (1.2 × gerekli)
        s.onerilen_havalandirma_m3_h = s.gerekli_havalandirma_m3_h * 1.2

        # Taze hava
        s.taze_hava_m3_h = s.onerilen_havalandirma_m3_h * (girdi.taze_hava_orani_yuzde / 100.0)

        # --- 8. Kontroller ---
        # İç nem limiti: %40-65 (VDI 2089)
        s.nem_uygun = 40.0 <= girdi.ic_bagil_nem_yuzde <= 65.0
        if not s.nem_uygun:
            s.uyarilar.append(
                f"İç bağıl nem {girdi.ic_bagil_nem_yuzde:.1f}% > limit (%40-65). "
                "Küf/korozyon riski."
            )

        # Havalandırma kontrolü
        s.havalandirma_uygun = s.onerilen_havalandirma_m3_h > 0

        # --- 9. Diğer uyarılar ---
        if girdi.salon_hacmi_m3 <= 0:
            s.uyarilar.append("Salon hacmi sıfır veya negatif!")
        if s.buharlasma_kg_h <= 0:
            s.uyarilar.append("Buharlaşma sıfır! Su sıcaklığı düşük olabilir.")

        # --- 10. Rapor ---
        s.rapor_metni = self._havuz_nem_alma_rapor(girdi, s)

        return s

    def _havuz_nem_alma_rapor(
        self, g: HavuzNemAlmaGirdi, s: HavuzNemAlmaSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HAVUZ NEM ALMA (VDI 2089)':^100}")
        L.append(sep)

        L.append(f"Su Sıcaklığı          : {g.su_sicakligi_c:.1f} °C")
        L.append(f"İç Hava               : {g.ic_hava_sicakligi_c:.1f} °C, %{g.ic_bagil_nem_yuzde:.1f}")
        L.append(f"Dış Hava              : {g.dis_hava_sicakligi_c:.1f} °C, %{g.dis_bagil_nem_yuzde:.1f}")
        L.append(f"Salon Hacmi           : {g.salon_hacmi_m3:.1f} m³")
        L.append(f"Yüzey Alanı           : {g.su_yuzey_alani_m2:.1f} m²")
        L.append(f"Kişi Sayısı           : {g.kisi_sayisi}")
        L.append("")
        L.append("-" * 100)
        L.append("PSİKROMETRİK")
        L.append("-" * 100)
        L.append(f"İç Özgül Nem          : {s.ic_ozgul_nem_g_kg:.2f} g/kg")
        L.append(f"Dış Özgül Nem         : {s.dis_ozgul_nem_g_kg:.2f} g/kg")
        L.append(f"Nem Farkı             : {s.nem_farki_g_kg:+.2f} g/kg")
        L.append("")
        L.append("-" * 100)
        L.append("NEM YÜKÜ VE ALMA")
        L.append("-" * 100)
        L.append(f"Buharlaşma            : {s.buharlasma_kg_h:.2f} kg/saat ({s.buharlasma_l_s:.3f} L/s)")
        L.append(f"Toplam Nem Yükü       : {s.toplam_nem_yuku_kg_h:.2f} kg/saat")
        L.append(f"Gizli Isı             : {s.gizli_isi_kw:.2f} kW")
        L.append(f"Gerekli Nem Alma      : {s.gerekli_nem_alma_kg_h:.2f} kg/saat")
        L.append(f"Önerilen Nem Alma     : {s.onerilen_nem_alma_kg_h:.2f} kg/saat")
        L.append(f"Nem Alma Kapasitesi   : {s.nem_alma_kapasitesi_kw:.2f} kW")
        L.append("")
        L.append("-" * 100)
        L.append("HAVALANDIRMA")
        L.append("-" * 100)
        L.append(f"Gerekli Debi          : {s.gerekli_havalandirma_m3_h:.0f} m³/saat")
        L.append(f"Önerilen Debi         : {s.onerilen_havalandirma_m3_h:.0f} m³/saat")
        L.append(f"Taze Hava             : {s.taze_hava_m3_h:.0f} m³/saat")
        L.append("")
        L.append("-" * 100)
        L.append("KONTROLLER")
        L.append("-" * 100)
        L.append(f"Nem Uygun             : {'✅ Evet' if s.nem_uygun else '❌ Hayır'}")
        L.append(f"Havalandırma Uygun    : {'✅ Evet' if s.havalandirma_uygun else '❌ Hayır'}")
        L.append("")

        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  11) SÜS HAVUZU / FISKIYE
    # =================================================================
    def havuz_sus_fiskiye_hesapla(
        self, girdi: HavuzSusFiskiyeGirdi
    ) -> HavuzSusFiskiyeSonucu:
        """Süs havuzu / fıskiye hesabı.

        Kaynak: TS EN 13451-1, TS EN 60598-2-18
        """
        s = HavuzSusFiskiyeSonucu()

        # --- 1. Sirkülasyon debisi ---
        if girdi.sirkulasyon_saati > 0:
            s.sirkulasyon_debisi_m3_h = girdi.su_hacmi_m3 / girdi.sirkulasyon_saati

        # --- 2. Sirkülasyon pompası gücü ---
        # Basit: P = ρ × g × Q × H / (1000 × η)
        rho = _su_yogunlugu(20.0)  # Süs havuzu ~20°C
        g = 9.81
        Q_m3_s = s.sirkulasyon_debisi_m3_h / 3600.0
        H_m = girdi.pompa_basinc_bar * 1e5 / (rho * g)  # bar → m
        verim = 0.70

        P_hidrolik_w = rho * g * Q_m3_s * H_m
        if verim > 0:
            s.pompa_guc_kw = (P_hidrolik_w / 1000.0) / verim

        # --- 3. Fıskiye ---
        if girdi.fiskiye_var and girdi.fiskiye_sayisi > 0:
            # Nozul debisi (yaklaşım: yükseklik ve çapa göre)
            # q (L/s) = 0.5 × √(h) × (d/10)  (ampirik)
            h_m = girdi.fiskiye_yuksekligi_m
            d_mm = girdi.fiskiye_nozul_dn_mm
            q_nozul_l_s = 0.5 * math.sqrt(h_m) * (d_mm / 10.0)
            q_nozul_m3_h = q_nozul_l_s * 3.6

            s.fiskiye_debisi_m3_h = q_nozul_m3_h
            s.fiskiye_toplam_debi_m3_h = q_nozul_m3_h * girdi.fiskiye_sayisi

            # Nozul basıncı: h = v²/(2g) → P = ρgh
            # Yaklaşım: P (bar) = 0.1 × h (m)
            s.fiskiye_nozul_basinc_bar = 0.1 * h_m

            # Fıskiye pompası gücü
            Q_fis_m3_s = s.fiskiye_toplam_debi_m3_h / 3600.0
            H_fis_m = s.fiskiye_nozul_basinc_bar * 1e5 / (rho * g)
            P_fis_w = rho * g * Q_fis_m3_s * H_fis_m
            if verim > 0:
                s.fiskiye_pompa_guc_kw = (P_fis_w / 1000.0) / verim

        # --- 4. Su kaybı ---
        # Buharlaşma (basit): %2/gün
        s.gunluk_buharlasma_m3 = girdi.su_hacmi_m3 * (girdi.su_kaybi_yuzde_gun / 100.0)
        s.gunluk_su_ihtiyaci_m3 = s.gunluk_buharlasma_m3

        # --- 5. Aydınlatma ---
        if girdi.aydinlatma_var and girdi.aydinlatma_sayisi > 0:
            # Toplam ışık akısı: Φ = lux × A
            s.toplam_isik_akisi_lm = girdi.aydinlatma_lux * girdi.su_yuzey_alani_m2

            # LED verim: ~100 lm/W
            led_verim = 100.0
            toplam_guc_w = s.toplam_isik_akisi_lm / led_verim
            s.toplam_guc_w = toplam_guc_w

        # --- 6. Uyarılar ---
        if girdi.su_hacmi_m3 <= 0:
            s.uyarilar.append("Su hacmi sıfır veya negatif!")
        if girdi.sirkulasyon_saati <= 0:
            s.uyarilar.append("Sirkülasyon süresi sıfır veya negatif!")
        if girdi.fiskiye_var and girdi.fiskiye_sayisi <= 0:
            s.uyarilar.append("Fıskiye var ama fıskiye sayısı sıfır!")

        # --- 7. Rapor ---
        s.rapor_metni = self._havuz_sus_fiskiye_rapor(girdi, s)

        return s

    def _havuz_sus_fiskiye_rapor(
        self, g: HavuzSusFiskiyeGirdi, s: HavuzSusFiskiyeSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'SÜS HAVUZU / FISKIYE (TS EN 13451-1)':^100}")
        L.append(sep)

        L.append(f"Su Hacmi              : {g.su_hacmi_m3:.2f} m³")
        L.append(f"Su Yüzey Alanı        : {g.su_yuzey_alani_m2:.2f} m²")
        L.append(f"Sirkülasyon Süresi    : {g.sirkulasyon_saati:.1f} saat")
        L.append(f"Fıskiye Var mı        : {'Evet' if g.fiskiye_var else 'Hayır'}")
        if g.fiskiye_var:
            L.append(f"Fıskiye Sayısı        : {g.fiskiye_sayisi}")
            L.append(f"Fıskiye Yüksekliği    : {g.fiskiye_yuksekligi_m:.2f} m")
        L.append("")
        L.append("-" * 100)
        L.append("SONUÇLAR")
        L.append("-" * 100)
        L.append(f"Sirkülasyon Debisi    : {s.sirkulasyon_debisi_m3_h:.2f} m³/saat")
        L.append(f"Sirkülasyon Pompa     : {s.pompa_guc_kw:.3f} kW")
        if g.fiskiye_var:
            L.append("-" * 100)
            L.append(f"Nozul Debisi          : {s.fiskiye_debisi_m3_h:.3f} m³/saat")
            L.append(f"Toplam Fıskiye Debisi : {s.fiskiye_toplam_debi_m3_h:.3f} m³/saat")
            L.append(f"Nozul Basıncı         : {s.fiskiye_nozul_basinc_bar:.2f} bar")
            L.append(f"Fıskiye Pompa Gücü    : {s.fiskiye_pompa_guc_kw:.3f} kW")
        L.append("-" * 100)
        L.append(f"Günlük Buharlaşma     : {s.gunluk_buharlasma_m3:.3f} m³/gün")
        L.append(f"Günlük Su İhtiyacı    : {s.gunluk_su_ihtiyaci_m3:.3f} m³/gün")
        if g.aydinlatma_var:
            L.append("-" * 100)
            L.append(f"Toplam Işık Akısı     : {s.toplam_isik_akisi_lm:.0f} lm")
            L.append(f"Toplam Güç            : {s.toplam_guc_w:.1f} W")
        L.append("")

        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  12) BUHAR/KONDENS ENTEGRASYONU
    # =================================================================
    def havuz_buhar_entegrasyon_hesapla(
        self, girdi: HavuzBuharEntegrasyonGirdi
    ) -> HavuzBuharEntegrasyonSonucu:
        """Havuz ısıtması için buhar/kondens entegrasyonu.

        Kaynak: TEMA, ASME B31.1
        """
        s = HavuzBuharEntegrasyonSonucu()

        Q_kw = girdi.isitma_yuku_kw * girdi.emniyet_faktoru
        s.gerekli_isitma_kw = Q_kw

        if Q_kw <= 0:
            s.uyarilar.append("Isıtma yükü sıfır veya negatif!")
            s.rapor_metni = self._havuz_buhar_entegrasyon_rapor(girdi, s)
            return s

        # --- 1. Buhar entalpisi (IAPWS yaklaşımı) ---
        P_buhar = girdi.buhar_basinc_bar
        T_buhar = girdi.buhar_sicaklik_c
        h_buhar = 2501.0 + 1.84 * T_buhar
        if P_buhar > 1.0:
            h_buhar += 12.0 * math.log(P_buhar)
        s.entalpi_buhar_kj_kg = h_buhar

        # --- 2. Kondens entalpisi ---
        h_kondens = 4.186 * girdi.kondens_sicaklik_c
        s.entalpi_kondens_kj_kg = h_kondens

        # --- 3. Buhar debisi ---
        dH = h_buhar - h_kondens
        if dH > 0:
            s.buhar_debisi_kg_h = Q_kw * 3600.0 / dH
            s.buhar_isi_kw = Q_kw
        else:
            s.uyarilar.append("Buhar entalpisi < kondens entalpisi! Parametreleri kontrol edin.")

        # --- 4. Kondens ---
        s.kondens_debisi_kg_h = s.buhar_debisi_kg_h
        s.geri_donen_kondens_kg_h = (
            s.kondens_debisi_kg_h * girdi.kondens_geri_donus_yuzde / 100.0
        )

        # Kondens ısı geri kazanımı
        # Q_geri = m_kondens × c_p × (T_kondens - T_şebeke)
        T_sebeke = 15.0
        if girdi.kondens_sicaklik_c > T_sebeke:
            s.kondens_isi_geri_kazanim_kw = (
                s.geri_donen_kondens_kg_h * 4.186 * (girdi.kondens_sicaklik_c - T_sebeke) / 3600.0
            )

        # --- 5. LMTD ---
        dT1 = T_buhar - girdi.su_cikis_sicakligi_c
        dT2 = girdi.kondens_sicaklik_c - girdi.su_giris_sicakligi_c

        if dT1 > 0 and dT2 > 0:
            if abs(dT1 - dT2) > 0.01:
                s.lmtd_c = (dT1 - dT2) / math.log(dT1 / dT2)
            else:
                s.lmtd_c = dT1
        else:
            s.uyarilar.append("LMTD hesaplanamadı! Sıcaklık farkları pozitif olmalı.")

        # --- 6. Eşanjör alanı ---
        # A = Q / (U × LMTD × kirlilik)
        U = girdi.esanjor_u_w_m2k
        kirlilik = girdi.kirlilik_faktoru

        if s.lmtd_c > 0 and U > 0 and kirlilik > 0:
            s.esanjor_alani_m2 = (Q_kw * 1000.0) / (U * s.lmtd_c * kirlilik)
        else:
            s.uyarilar.append("Eşanjör alanı hesaplanamadı!")

        # --- 7. Kontroller ---
        s.lmtd_uygun = s.lmtd_c > 5.0  # LMTD > 5°C olmalı
        s.esanjor_uygun = s.esanjor_alani_m2 > 0

        if not s.lmtd_uygun:
            s.uyarilar.append(
                f"LMTD {s.lmtd_c:.2f}°C < 5°C. Çok küçük sıcaklık farkı — eşanjör verimsiz."
            )

        # --- 8. Rapor ---
        s.rapor_metni = self._havuz_buhar_entegrasyon_rapor(girdi, s)

        return s

    def _havuz_buhar_entegrasyon_rapor(
        self, g: HavuzBuharEntegrasyonGirdi, s: HavuzBuharEntegrasyonSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'BUHAR/KONDENS ENTEGRASYONU (TEMA)':^100}")
        L.append(sep)

        L.append(f"Isıtma Yükü           : {g.isitma_yuku_kw:.2f} kW")
        L.append(f"Emniyet Faktörü       : {g.emniyet_faktoru:.2f}")
        L.append(f"Buhar Basıncı         : {g.buhar_basinc_bar:.2f} bar")
        L.append(f"Buhar Sıcaklığı       : {g.buhar_sicaklik_c:.1f} °C")
        L.append(f"Kondens Sıcaklığı     : {g.kondens_sicaklik_c:.1f} °C")
        L.append(f"Eşanjör Tipi          : {g.esanjor_tipi}")
        L.append(f"U Değeri              : {g.esanjor_u_w_m2k:.0f} W/(m²·K)")
        L.append(f"Su Giriş / Çıkış      : {g.su_giris_sicakligi_c:.1f} / {g.su_cikis_sicakligi_c:.1f} °C")
        L.append("")
        L.append("-" * 100)
        L.append("SONUÇLAR")
        L.append("-" * 100)
        L.append(f"Gerekli Isıtma        : {s.gerekli_isitma_kw:.2f} kW")
        L.append(f"Buhar Entalpisi       : {s.entalpi_buhar_kj_kg:.1f} kJ/kg")
        L.append(f"Kondens Entalpisi     : {s.entalpi_kondens_kj_kg:.1f} kJ/kg")
        L.append(f"Buhar Debisi          : {s.buhar_debisi_kg_h:.1f} kg/saat")
        L.append(f"Kondens Debisi        : {s.kondens_debisi_kg_h:.1f} kg/saat")
        L.append(f"Geri Dönen Kondens    : {s.geri_donen_kondens_kg_h:.1f} kg/saat")
        if s.kondens_isi_geri_kazanim_kw > 0:
            L.append(f"Kondens Isı Geri Kaz. : {s.kondens_isi_geri_kazanim_kw:.2f} kW")
        L.append("-" * 100)
        L.append(f"LMTD                  : {s.lmtd_c:.2f} °C")
        L.append(f"Eşanjör Alanı         : {s.esanjor_alani_m2:.3f} m²")
        L.append("")
        L.append("-" * 100)
        L.append("KONTROLLER")
        L.append("-" * 100)
        L.append(f"LMTD Uygun            : {'✅ Evet' if s.lmtd_uygun else '❌ Hayır'}")
        L.append(f"Eşanjör Uygun         : {'✅ Evet' if s.esanjor_uygun else '❌ Hayır'}")
        L.append("")

        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")

        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)

    # =================================================================
    #  HAVUZ PROJESİ — ORKESTRASYON
    # =================================================================
    def havuz_projesi_hesapla(
        self, proje: HavuzProjesi
    ) -> HavuzProjesi:
        """Tüm havuz modüllerini sırayla hesaplar, veri akışını yönetir.

        Akış:
            1. Havuz Hacmi     → su_hacmi, alan
            2. Su Dengesi      → taze su, buharlaşma
            3. Sirkülasyon     → debi
            4. Filtrasyon      → filtre alanı
            5. Isı Kaybı       → net kayıp
            6. Isıtma          → ısıtıcı
            7. Kimyasal        → klor, pH
            8. Pompa           → basınç, güç
            9. Boru            → hat kayıpları
            10. Nem Alma       → nem kapasitesi
            11. Süs/Fıskiye    → ayrı havuz
            12. Buhar Entegr.  → eşanjör

        Veri akışı politikası:
            * Bağımlı modüller, önceki modülden gelen değerleri KULLANIR
            * Eğer kullanıcı bir alanı DEĞİŞTİRMEDİYSE (varsayılan), otomatik doldurulur
            * Eğer kullanıcı DEĞİŞTİRDİYSE, korunur (manuel override)

        Args:
            proje: HavuzProjesi nesnesi (girdiler dolu olmalı)

        Returns:
            Aynı nesne (sonuçlar dolu)
        """
        # --- Yardımcı: Varsayılan mı? ---
        def _varsayilan_mi(girdi, alan_adi: str, varsayilan: float) -> bool:
            """Bir alanın varsayılan değerde olup olmadığını kontrol eder.

            Args:
                girdi: Girdi dataclass'ı
                alan_adi: Alan adı (str)
                varsayilan: Varsayılan değer (float)

            Returns:
                True: Kullanıcı dokunmadı (varsayılan)
                False: Kullanıcı değiştirdi
            """
            mevcut = getattr(girdi, alan_adi, None)
            if mevcut is None:
                return True
            if isinstance(mevcut, (int, float)):
                return abs(mevcut - varsayilan) < 1e-9
            return False

        # =============================================================
        # 1. HAVUZ HACMİ (temel — diğerlerine besler)
        # =============================================================
        hacim = 0.0
        alan = 0.0
        ic_yuzey = 0.0
        cevre = 0.0

        if proje.havuz_hacmi:
            proje.havuz_hacmi_sonuc = self.havuz_hacmi_hesapla(proje.havuz_hacmi)
            hacim = proje.havuz_hacmi_sonuc.su_hacmi_m3
            alan = proje.havuz_hacmi_sonuc.su_yuzey_alani_m2
            ic_yuzey = proje.havuz_hacmi_sonuc.toplam_ic_yuzey_m2
            cevre = proje.havuz_hacmi_sonuc.cevre_m
        else:
            logger.warning("Proje: havuz_hacmi girdisi yok. Diğer modüller etkilenebilir.")

        # =============================================================
        # 2. SU DENGESİ
        # =============================================================
        if proje.su_dengesi:
            # su_hacmi_m3: varsayılan 67.5 → güncelle
            if _varsayilan_mi(proje.su_dengesi, "su_hacmi_m3", 67.5) and hacim > 0:
                proje.su_dengesi.su_hacmi_m3 = hacim
            # su_yuzey_alani_m2: varsayılan 50.0 → güncelle
            if _varsayilan_mi(proje.su_dengesi, "su_yuzey_alani_m2", 50.0) and alan > 0:
                proje.su_dengesi.su_yuzey_alani_m2 = alan
            proje.su_dengesi_sonuc = self.havuz_su_dengesi_hesapla(proje.su_dengesi)

        # =============================================================
        # 3. SİRKÜLASYON
        # =============================================================
        debi = 0.0
        tasarim_debisi = 0.0

        if proje.sirkulasyon:
            # su_hacmi_m3: varsayılan 67.5 → güncelle
            if _varsayilan_mi(proje.sirkulasyon, "su_hacmi_m3", 67.5) and hacim > 0:
                proje.sirkulasyon.su_hacmi_m3 = hacim
            # su_yuzey_alani_m2: varsayılan 50.0 → güncelle
            if _varsayilan_mi(proje.sirkulasyon, "su_yuzey_alani_m2", 50.0) and alan > 0:
                proje.sirkulasyon.su_yuzey_alani_m2 = alan
            proje.sirkulasyon_sonuc = self.havuz_sirkulasyon_hesapla(proje.sirkulasyon)
            debi = proje.sirkulasyon_sonuc.sirkulasyon_debisi_m3_h
            tasarim_debisi = proje.sirkulasyon_sonuc.tasarim_debisi_m3_h

        # =============================================================
        # 4. FİLTRASYON
        # =============================================================
        if proje.filtrasyon:
            # sirkulasyon_debisi_m3_h: varsayılan 11.25 → güncelle
            if _varsayilan_mi(proje.filtrasyon, "sirkulasyon_debisi_m3_h", 11.25) and debi > 0:
                proje.filtrasyon.sirkulasyon_debisi_m3_h = debi
            proje.filtrasyon_sonuc = self.havuz_filtrasyon_hesapla(proje.filtrasyon)

        # =============================================================
        # 5. ISI KAYBI
        # =============================================================
        net_kayip = 0.0

        if proje.isi_kaybi:
            # su_yuzey_alani_m2: varsayılan 50.0 → güncelle
            if _varsayilan_mi(proje.isi_kaybi, "su_yuzey_alani_m2", 50.0) and alan > 0:
                proje.isi_kaybi.su_yuzey_alani_m2 = alan
            # toplam_ic_yuzey_m2: varsayılan 180.0 → güncelle
            if _varsayilan_mi(proje.isi_kaybi, "toplam_ic_yuzey_m2", 180.0) and ic_yuzey > 0:
                proje.isi_kaybi.toplam_ic_yuzey_m2 = ic_yuzey
            proje.isi_kaybi_sonuc = self.havuz_isi_kaybi_hesapla(proje.isi_kaybi)
            net_kayip = proje.isi_kaybi_sonuc.net_kayip_kw

        # =============================================================
        # 6. ISITMA
        # =============================================================
        if proje.isitma:
            # su_hacmi_m3: varsayılan 67.5 → güncelle
            if _varsayilan_mi(proje.isitma, "su_hacmi_m3", 67.5) and hacim > 0:
                proje.isitma.su_hacmi_m3 = hacim
            # net_isi_kaybi_kw: varsayılan 15.0 → güncelle
            if _varsayilan_mi(proje.isitma, "net_isi_kaybi_kw", 15.0) and net_kayip > 0:
                proje.isitma.net_isi_kaybi_kw = net_kayip
            proje.isitma_sonuc = self.havuz_isitma_hesapla(proje.isitma)

        # =============================================================
        # 7. KİMYASAL
        # =============================================================
        if proje.kimyasal:
            # su_hacmi_m3: varsayılan 67.5 → güncelle
            if _varsayilan_mi(proje.kimyasal, "su_hacmi_m3", 67.5) and hacim > 0:
                proje.kimyasal.su_hacmi_m3 = hacim
            # sirkulasyon_debisi_m3_h: varsayılan 11.25 → güncelle
            if _varsayilan_mi(proje.kimyasal, "sirkulasyon_debisi_m3_h", 11.25) and debi > 0:
                proje.kimyasal.sirkulasyon_debisi_m3_h = debi
            proje.kimyasal_sonuc = self.havuz_kimyasal_hesapla(proje.kimyasal)

        # =============================================================
        # 8. POMPA
        # =============================================================
        if proje.pompa:
            # sirkulasyon_debisi_m3_h: varsayılan 11.25 → güncelle
            if _varsayilan_mi(proje.pompa, "sirkulasyon_debisi_m3_h", 11.25) and debi > 0:
                proje.pompa.sirkulasyon_debisi_m3_h = debi
            # tasarim_debisi_m3_h: varsayılan 13.5 → güncelle
            if _varsayilan_mi(proje.pompa, "tasarim_debisi_m3_h", 13.5):
                if tasarim_debisi > 0:
                    proje.pompa.tasarim_debisi_m3_h = tasarim_debisi
                elif debi > 0:
                    proje.pompa.tasarim_debisi_m3_h = debi * 1.2
            proje.pompa_sonuc = self.havuz_pompa_hesapla(proje.pompa)

        # =============================================================
        # 9. BORU
        # =============================================================
        if proje.boru:
            # tasarim_debisi_m3_h: varsayılan 13.5 → güncelle
            if _varsayilan_mi(proje.boru, "tasarim_debisi_m3_h", 13.5):
                if tasarim_debisi > 0:
                    proje.boru.tasarim_debisi_m3_h = tasarim_debisi
                elif debi > 0:
                    proje.boru.tasarim_debisi_m3_h = debi * 1.2
            proje.boru_sonuc = self.havuz_boru_hesapla(proje.boru)

        # =============================================================
        # 10. NEM ALMA
        # =============================================================
        if proje.nem_alma:
            # su_yuzey_alani_m2: varsayılan 50.0 → güncelle
            if _varsayilan_mi(proje.nem_alma, "su_yuzey_alani_m2", 50.0) and alan > 0:
                proje.nem_alma.su_yuzey_alani_m2 = alan
            proje.nem_alma_sonuc = self.havuz_nem_alma_hesapla(proje.nem_alma)

        # =============================================================
        # 11. SÜS / FISKIYE
        # =============================================================
        if proje.sus_fiskiye:
            proje.sus_fiskiye_sonuc = self.havuz_sus_fiskiye_hesapla(proje.sus_fiskiye)

        # =============================================================
        # 12. BUHAR ENTEGRASYONU
        # =============================================================
        if proje.buhar_entegrasyon:
            # isitma_yuku_kw: varsayılan 20.0 → güncelle (Modül 6'dan)
            if _varsayilan_mi(proje.buhar_entegrasyon, "isitma_yuku_kw", 20.0):
                if proje.isitma_sonuc and proje.isitma_sonuc.toplam_isitma_yuku_kw > 0:
                    proje.buhar_entegrasyon.isitma_yuku_kw = (
                        proje.isitma_sonuc.toplam_isitma_yuku_kw
                    )
            proje.buhar_entegrasyon_sonuc = self.havuz_buhar_entegrasyon_hesapla(
                proje.buhar_entegrasyon
            )

        # =============================================================
        # ÖZET LOG
        # =============================================================
        logger.info(
            f"Havuz projesi hesaplandı: {proje.proje_adi} "
            f"(hacim={hacim:.1f} m³, debi={debi:.1f} m³/h, "
            f"ısı kaybı={net_kayip:.1f} kW)"
        )

        return proje

    def _havuz_pompa_rapor(
        self, g: HavuzPompaGirdi, s: HavuzPompaSonucu
    ) -> str:
        L = []
        sep = "=" * 100
        L.append(sep)
        L.append(f"{'HAVUZ POMPA SEÇİMİ (TS EN 13451-3)':^100}")
        L.append(sep)
        L.append(f"Sirkülasyon Debisi    : {g.sirkulasyon_debisi_m3_h:.2f} m³/saat")
        L.append(f"Tasarım Debisi        : {g.tasarim_debisi_m3_h:.2f} m³/saat")
        L.append(f"Emme DN               : {g.emme_dn_mm} mm")
        L.append(f"Basma DN              : {g.basma_dn_mm} mm")
        L.append(f"Emme Uzunluğu         : {g.emme_hatti_uzunlugu_m:.1f} m")
        L.append(f"Basma Uzunluğu        : {g.basma_hatti_uzunlugu_m:.1f} m")
        L.append(f"Statik Yükseklik      : {g.statik_yukseklik_m:.2f} m")
        L.append("")
        L.append("-" * 100)
        L.append("HESAP SONUÇLARI")
        L.append("-" * 100)
        L.append(f"Emme Hızı             : {s.emme_hiz_ms:.2f} m/s")
        L.append(f"Basma Hızı            : {s.basma_hiz_ms:.2f} m/s")
        L.append(f"Reynolds (emme)       : {s.reynolds_emme:.0f}")
        L.append(f"Reynolds (basma)      : {s.reynolds_basma:.0f}")
        L.append("-" * 100)
        L.append(f"Emme Sürtünme         : {s.emme_surtunme_bar:.4f} bar")
        L.append(f"Emme Yerel            : {s.emme_yerel_bar:.4f} bar")
        L.append(f"Basma Sürtünme        : {s.basma_surtunme_bar:.4f} bar")
        L.append(f"Basma Yerel           : {s.basma_yerel_bar:.4f} bar")
        L.append(f"Ekipman Kayıpları     : {s.ekipman_kayip_bar:.4f} bar")
        L.append("-" * 100)
        L.append(f"Toplam Kayıp          : {s.toplam_kayip_bar:.4f} bar")
        L.append(f"Toplam Basınç         : {s.toplam_basinc_bar:.3f} bar ({s.toplam_basinc_mss:.2f} mss)")
        L.append("-" * 100)
        L.append(f"Pompa Verimi          : %{s.pompa_verim_yuzde:.1f}")
        L.append(f"Önerilen Pompa Gücü   : {s.onerilen_pompa_kw:.2f} kW")
        L.append("-" * 100)
        L.append(f"NPSH Gerekli          : {s.npsh_gerekli_m:.2f} m")
        L.append(f"NPSH Mevcut           : {s.npsh_mevcut_m:.2f} m")
        L.append("")
        L.append("-" * 100)
        L.append("KONTROLLER")
        L.append("-" * 100)
        L.append(f"Emme Hızı Uygun       : {'✅ Evet' if s.emme_hiz_uygun else '❌ Hayır'}")
        L.append(f"Basma Hızı Uygun      : {'✅ Evet' if s.basma_hiz_uygun else '❌ Hayır'}")
        L.append(f"NPSH Uygun            : {'✅ Evet' if s.npsh_uygun else '❌ Hayır'}")
        L.append("")
        if s.uyarilar:
            L.append("-" * 100)
            L.append(f"UYARILAR ({len(s.uyarilar)} adet)")
            L.append("-" * 100)
            for i, u in enumerate(s.uyarilar, 1):
                L.append(f"  {i}. {u}")
            L.append("")
        L.append(sep)
        L.append(f"Standart: {s.standart_referansi}")
        L.append(sep)
        return "\n".join(L)


# =====================================================================
#  MODÜL SEVİYESİ KISAYOLLAR (PEP 8)
# =====================================================================
def havuz_hacmi_hesapla(girdi: HavuzHacmiGirdi) -> HavuzHacmiSonucu:
    """Havuz hacmi hesabı kısayolu."""
    return HavuzMotoru().havuz_hacmi_hesapla(girdi)


def havuz_su_dengesi_hesapla(
    girdi: HavuzSuDengesiGirdi,
) -> HavuzSuDengesiSonucu:
    """Havuz su dengesi hesabı kısayolu."""
    return HavuzMotoru().havuz_su_dengesi_hesapla(girdi)


def havuz_sirkulasyon_hesapla(
    girdi: HavuzSirkulasyonGirdi,
) -> HavuzSirkulasyonSonucu:
    """Havuz sirkülasyon hesabı kısayolu."""
    return HavuzMotoru().havuz_sirkulasyon_hesapla(girdi)


def havuz_filtrasyon_hesapla(
    girdi: HavuzFiltrasyonGirdi,
) -> HavuzFiltrasyonSonucu:
    """Havuz filtrasyon hesabı kısayolu."""
    return HavuzMotoru().havuz_filtrasyon_hesapla(girdi)


def havuz_isi_kaybi_hesapla(
    girdi: HavuzIsiKaybiGirdi,
) -> HavuzIsiKaybiSonucu:
    """Havuz ısı kaybı hesabı kısayolu."""
    return HavuzMotoru().havuz_isi_kaybi_hesapla(girdi)


def havuz_isitma_hesapla(girdi: HavuzIsitmaGirdi) -> HavuzIsitmaSonucu:
    """Havuz ısıtma hesabı kısayolu."""
    return HavuzMotoru().havuz_isitma_hesapla(girdi)


def havuz_kimyasal_hesapla(
    girdi: HavuzKimyasalGirdi,
) -> HavuzKimyasalSonucu:
    """Havuz kimyasal dozaj hesabı kısayolu."""
    return HavuzMotoru().havuz_kimyasal_hesapla(girdi)


def havuz_pompa_hesapla(girdi: HavuzPompaGirdi) -> HavuzPompaSonucu:
    """Havuz pompa hesabı kısayolu."""
    return HavuzMotoru().havuz_pompa_hesapla(girdi)

def havuz_boru_hesapla(girdi: HavuzBoruGirdi) -> HavuzBoruSonucu:
    """Havuz borulama hesabı kısayolu."""
    return HavuzMotoru().havuz_boru_hesapla(girdi)


def havuz_nem_alma_hesapla(
    girdi: HavuzNemAlmaGirdi,
) -> HavuzNemAlmaSonucu:
    """Havuz nem alma hesabı kısayolu."""
    return HavuzMotoru().havuz_nem_alma_hesapla(girdi)


def havuz_sus_fiskiye_hesapla(
    girdi: HavuzSusFiskiyeGirdi,
) -> HavuzSusFiskiyeSonucu:
    """Süs havuzu/fıskiye hesabı kısayolu."""
    return HavuzMotoru().havuz_sus_fiskiye_hesapla(girdi)


def havuz_buhar_entegrasyon_hesapla(
    girdi: HavuzBuharEntegrasyonGirdi,
) -> HavuzBuharEntegrasyonSonucu:
    """Buhar/kondens entegrasyonu kısayolu."""
    return HavuzMotoru().havuz_buhar_entegrasyon_hesapla(girdi)


def havuz_projesi_hesapla(proje: HavuzProjesi) -> HavuzProjesi:
    """Havuz projesi orkestrasyon kısayolu."""
    return HavuzMotoru().havuz_projesi_hesapla(proje)