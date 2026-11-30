# core/engines/vrv_diyagram_motoru.py
"""
VRV borulama ve kablolama diyagramlarını Matplotlib ile çizer.

v7.1 — AKILLI YERLEŞİM:
    * Toplam yaprak sayısı fig_w'yi aşarsa → katları DİKEY dizer
    * Her kat kendi bandında
    * 25 kat bile ekrana sığar
    * 3 kata kadar eski yatay yerleşim korunur

v7.0:
    * Klasik Reingold-Tilford ağaç yerleşimi
    * Yukarıdan aşağıya akış

API:
    motor = VrvDiyagramMotoru(sistem)
    png = motor.borulama_png()
    png = motor.kablolama_png()
"""

from __future__ import annotations
import io
import base64
from typing import Optional, Tuple, List, Dict, Any

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


# =====================================================================
#  RENK PALETİ
# =====================================================================
# =====================================================================
#  RENK PALETİ — v8.0 (Kurumsal gri-lacivert)
# =====================================================================
class R:
    """Havalandırma/ısı kazancı modülü ile uyumlu kurumsal palet."""

    # Boru hatları
    SIVI      = "#2C5282"   # koyu mavi
    GAZ       = "#9B2C2C"   # koyu kırmızı
    KONTROL   = "#38A169"   # yeşil (kontrol ağı)
    ELEKTRIK  = "#B7791F"   # koyu sarı (enerji)

    # Dış ünite (vurgu)
    DIS_FILL  = "#FED7D7"
    DIS_EDGE  = "#9B2C2C"

    # ANA REFNET / KAT — koyu lacivert-gri
    KAT_FILL  = "#E2E8F0"
    KAT_EDGE  = "#2D3748"

    # BLOK
    BLOK_FILL = "#EDF2F7"
    BLOK_EDGE = "#4A5568"

    # ZONA
    ZONA_FILL = "#F7FAFC"
    ZONA_EDGE = "#718096"

    # İÇ ÜNİTE
    IC_FILL   = "#FFFFFF"
    IC_EDGE   = "#2D3748"

    # Şebeke / BMS
    SEB_FILL  = "#FEFCBF"
    SEB_EDGE  = "#B7791F"
    BMS_FILL  = "#EDF2F7"
    BMS_EDGE  = "#4A5568"

    # Arka plan
    BG        = "#FFFFFF"
    GRID      = "#EDF2F7"
    GRID_MAJ  = "#E2E8F0"

    # Başlık ve metin
    TITLE     = "#1A365D"
    SUBTITLE  = "#4A5568"
    TEXT      = "#2D3748"
# =====================================================================
#  YARDIMCILAR
# =====================================================================
def _kutu(ax, x, y, w, h, *, fill, edge, lw=1.4, cift_kenar=False):
    ax.add_patch(Rectangle((x, y), w, h,
                            facecolor=fill, edgecolor=edge,
                            linewidth=lw, zorder=3))
    if cift_kenar:
        pad = 0.06
        ax.add_patch(Rectangle((x + pad, y + pad), w - 2 * pad, h - 2 * pad,
                                facecolor='none', edgecolor=edge,
                                linewidth=0.7, zorder=4))


def _hat(ax, p1, p2, *, color, lw=1.8, zorder=2, linestyle="-"):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]],
            color=color, linewidth=lw, linestyle=linestyle,
            solid_capstyle='butt', zorder=zorder)


def _orthogonal(ax, noktalar, *, color, lw=1.8, zorder=2,
                 linestyle="-", ok_son=False):
    xs = [p[0] for p in noktalar]
    ys = [p[1] for p in noktalar]
    ax.plot(xs, ys, color=color, linewidth=lw, linestyle=linestyle,
            solid_capstyle='butt', solid_joinstyle='miter', zorder=zorder)
    if ok_son and len(noktalar) >= 2:
        ax.annotate("", xy=noktalar[-1], xytext=noktalar[-2],
                    arrowprops=dict(arrowstyle='-|>', color=color,
                                    lw=lw, mutation_scale=9,
                                    shrinkA=0, shrinkB=0),
                    zorder=zorder + 1)


def _etiket(ax, x, y, metin, *, renk="#FFFFFF", kenar="#8899AA",
             yazi_renk=None, fontsize=7.5, pad=0.25, hizala="center"):
    if yazi_renk is None:
        yazi_renk = R.TEXT
    return ax.text(x, y, metin, ha=hizala, va='center',
                   fontsize=fontsize, color=yazi_renk, zorder=6,
                   bbox=dict(boxstyle=f"round,pad={pad}",
                             facecolor=renk, edgecolor=kenar, linewidth=0.7))


def _blueprint_zemin(ax, xlim, ylim, *, adim=0.5, major=2.5):
    x0, x1 = xlim
    y0, y1 = ylim
    x = x0
    while x <= x1:
        ax.axvline(x, color=R.GRID, linewidth=0.35, zorder=0)
        x += adim
    y = y0
    while y <= y1:
        ax.axhline(y, color=R.GRID, linewidth=0.35, zorder=0)
        y += adim
    x = x0
    while x <= x1:
        ax.axvline(x, color=R.GRID_MAJ, linewidth=0.6, zorder=0)
        x += major
    y = y0
    while y <= y1:
        ax.axhline(y, color=R.GRID_MAJ, linewidth=0.6, zorder=0)
        y += major


# =====================================================================
#  AĞAÇ DÜĞÜMÜ
# =====================================================================
class _Dugum:
    def __init__(self, tip: str, ad: str, obje: Any = None):
        self.tip = tip
        self.ad = ad
        self.obje = obje
        self.cocuklar: List["_Dugum"] = []
        self.parent: Optional["_Dugum"] = None

        self.x: float = 0.0
        self.y: float = 0.0
        self.w: float = 1.6
        self.h: float = 0.7

        self.alt_genislik: float = 0.0

    def ekle(self, cocuk: "_Dugum"):
        cocuk.parent = self
        self.cocuklar.append(cocuk)


# =====================================================================
#  AĞAÇ YERLEŞİMİ — v7.1 (Akıllı)
# =====================================================================
class _AgacYerlestim:
    """
    Akıllı ağaç yerleşimi.

    Kural:
        * Toplam yaprak sayısı fig_w'ye sığıyorsa → klasik yatay yerleşim
        * Sığmıyorsa → katları DİKEY dizer (her kat kendi bandında)
    """

    X_ARALIK = 2.0
    Y_ARALIK = 1.5
    MAX_YAPRAK_GENISLIK = 24.0
    KAT_BANT_YUK = 2.0

    def __init__(self, sistem):
        self.sistem = sistem
        self.kok: Optional[_Dugum] = None

    # -----------------------------------------------------------------
    def agac_kur(self):
        s = self.sistem
        kok_grup = s.kok_grup
        if kok_grup is None:
            return

        self.kok = _Dugum("kok", "ANA REFNET", kok_grup)
        self.kok.w = 1.6
        self.kok.h = 0.7

        katlar = [g for g in kok_grup.alt_gruplar if g.tip.value == "kat"]
        if not katlar:
            katlar = kok_grup.alt_gruplar

        for kat in katlar:
            kat_dugum = _Dugum("kat", kat.ad, kat)
            kat_dugum.w = 1.6
            kat_dugum.h = 0.85
            self.kok.ekle(kat_dugum)
            self._kat_alti_ekle(kat_dugum, kat)

    def _kat_alti_ekle(self, parent_dugum, kat):
        for blok in kat.alt_gruplar:
            blok_dugum = _Dugum("blok", blok.ad, blok)
            blok_dugum.w = 1.5
            blok_dugum.h = 0.65
            parent_dugum.ekle(blok_dugum)
            self._zonalari_ekle(blok_dugum, blok)

        for z in kat.zonalar:
            uniteler = z.ic_uniteler or (
                [z.secili_ic_unite] if z.secili_ic_unite else [])
            if uniteler:
                zona_dugum = _Dugum("zona", z.ad, z)
                zona_dugum.w = 1.5
                zona_dugum.h = 0.6
                parent_dugum.ekle(zona_dugum)
                self._ic_uniteleri_ekle(zona_dugum, z)

    def _zonalari_ekle(self, parent_dugum, grup):
        for z in grup.zonalar:
            uniteler = z.ic_uniteler or (
                [z.secili_ic_unite] if z.secili_ic_unite else [])
            if uniteler:
                zona_dugum = _Dugum("zona", z.ad, z)
                zona_dugum.w = 1.5
                zona_dugum.h = 0.6
                parent_dugum.ekle(zona_dugum)
                self._ic_uniteleri_ekle(zona_dugum, z)

    def _ic_uniteleri_ekle(self, parent_dugum, zona):
        uniteler = zona.ic_uniteler or (
            [zona.secili_ic_unite] if zona.secili_ic_unite else [])
        for j, u in enumerate(uniteler):
            ad = u.model
            if len(uniteler) > 1:
                ad = f"{u.model} (İÜ-{j+1})"
            ic_dugum = _Dugum("ic", ad, u)
            ic_dugum.w = 1.5
            ic_dugum.h = 0.5
            parent_dugum.ekle(ic_dugum)

    # -----------------------------------------------------------------
    #  YARDIMCILAR
    # -----------------------------------------------------------------
    def _yaprak_sayisi(self, dugum: _Dugum) -> int:
        if not dugum.cocuklar:
            return 1
        return sum(self._yaprak_sayisi(c) for c in dugum.cocuklar)

    def _seviye_sayisi(self, dugum: _Dugum) -> int:
        if not dugum.cocuklar:
            return 1
        return 1 + max(self._seviye_sayisi(c) for c in dugum.cocuklar)

    def _max_derinlik(self, dugum: _Dugum) -> int:
        if not dugum.cocuklar:
            return 1
        return 1 + max(self._max_derinlik(c) for c in dugum.cocuklar)

    def _alt_genislik_hesapla(self, dugum: _Dugum) -> float:
        if not dugum.cocuklar:
            dugum.alt_genislik = dugum.w
            return dugum.w

        toplam = 0
        for c in dugum.cocuklar:
            toplam += self._alt_genislik_hesapla(c)
            toplam += 0.4

        toplam -= 0.4
        dugum.alt_genislik = max(toplam, dugum.w)
        return dugum.alt_genislik

    # -----------------------------------------------------------------
    #  AKILLI YERLEŞİM — ANA METOD
    # -----------------------------------------------------------------
    def yerlestim_hesapla_akilli(self, fig_w: float, fig_h: float):
        """
        Akıllı yerleşim:
            * Toplam yaprak sayısı → gerekli genişlik
            * fig_w'ye sığıyorsa normal yerleşim
            * Sığmıyorsa katları alt alta dizer
        """
        if self.kok is None:
            return

        # Alt genişlikleri hesapla
        self._alt_genislik_hesapla(self.kok)

        # Gerekli toplam genişlik
        gerekli_w = self.kok.alt_genislik + 2.0

        if gerekli_w <= fig_w:
            # Sığıyor → normal yatay yerleşim
            self._yerlestim_yatay(fig_w, fig_h)
        else:
            # Sığmıyor → katları alt alta diz
            self._yerlestim_dikey(fig_w, fig_h)

    # -----------------------------------------------------------------
    #  YATAY (Klasik) YERLEŞİM
    # -----------------------------------------------------------------
    def _yerlestim_yatay(self, fig_w: float, fig_h: float):
        """Klasik ağaç — yatay genişleme."""
        seviye_say = self._seviye_sayisi(self.kok)

        y_ust = fig_h - 2.0
        y_alt = 0.9

        toplam_yuk = seviye_say * self.Y_ARALIK
        mevcut = y_ust - y_alt
        if toplam_yuk > mevcut and seviye_say > 0:
            self.Y_ARALIK = mevcut / seviye_say

        kenar = 1.0
        self.kok.x = kenar + self.kok.alt_genislik / 2

        self._koordinat_ata(self.kok, y_ust, 0)

    def _koordinat_ata(self, dugum: _Dugum, y_ust: float, seviye: int):
        dugum.y = y_ust - seviye * self.Y_ARALIK

        if dugum.cocuklar:
            ilk_x = dugum.x - dugum.alt_genislik / 2
            simdi_x = ilk_x
            for c in dugum.cocuklar:
                c.x = simdi_x + c.alt_genislik / 2
                self._koordinat_ata(c, y_ust, seviye + 1)
                simdi_x += c.alt_genislik + 0.4

    # -----------------------------------------------------------------
    #  DİKEY (Sıkışık) YERLEŞİM — katlar alt alta
    # -----------------------------------------------------------------
    def _yerlestim_dikey(self, fig_w: float, fig_h: float):
        """
        Katları alt alta dizer.
        Her kat kendi bandında, alt ağacı sağında.
        """
        # Kök en üstte, ortada
        kenar = 1.0
        self.kok.x = fig_w / 2
        self.kok.y = fig_h - 1.0

        y_ust = fig_h - 1.8
        y_alt = 0.9

        kat_dugumleri = [c for c in self.kok.cocuklar if c.tip == "kat"]

        if not kat_dugumleri:
            self._yerlestim_yatay(fig_w, fig_h)
            return

        n_kat = len(kat_dugumleri)

        # Her kata bir bant
        bant_yuk = (y_ust - y_alt) / n_kat

        # Her katın alt genişliğini yeniden hesapla
        for c in self.kok.cocuklar:
            self._alt_genislik_hesapla(c)

        # En geniş katın genişliği → sağ taraf
        maks_genislik = max(c.alt_genislik for c in kat_dugumleri)
        # Kat kutusu burada olacak
        kat_x = 2.5

        # Her katı kendi bandına yerleştir
        for i, kat in enumerate(kat_dugumleri):
            kat_ust = y_ust - i * bant_yuk
            kat_alt = kat_ust - bant_yuk + 0.3
            kat_y = (kat_ust + kat_alt) / 2

            kat.x = kat_x
            kat.y = kat_y

            # Kat'ın alt ağacını SAĞA doğru yerleştir
            self._yerlestim_saga(kat, kat_x + 2.5, kat_y)

    def _yerlestim_saga(self, dugum: _Dugum, baslangic_x: float, y: float):
        """
        Bir düğümün çocuklarını SAĞA doğru dizer.
        Alt ağaç yatay yayılır.
        """
        cocuklar = dugum.cocuklar
        if not cocuklar:
            return

        # Çocukların Y'si — parent'ın biraz altında
        cocuk_y = y - 0.7

        # Çocukların toplam genişliği
        toplam_w = sum(c.alt_genislik for c in cocuklar) + \
                    0.3 * (len(cocuklar) - 1)

        # Bu düğümün altındaki alanın ortasından başla
        simdi_x = baslangic_x
        for c in cocuklar:
            c.x = simdi_x + c.alt_genislik / 2
            c.y = cocuk_y

            # Recursive — bu çocuğun alt ağacı
            self._yerlestim_saga(c, c.x + 0.5, cocuk_y)

            simdi_x += c.alt_genislik + 0.3

    # -----------------------------------------------------------------
    def tum_dugumler(self) -> List[_Dugum]:
        sonuc = []
        if self.kok:
            self._dfs_topla(self.kok, sonuc)
        return sonuc

    def _dfs_topla(self, dugum: _Dugum, sonuc: List[_Dugum]):
        sonuc.append(dugum)
        for c in dugum.cocuklar:
            self._dfs_topla(c, sonuc)


# =====================================================================
#  ANA SINIF
# =====================================================================
class VrvDiyagramMotoru:
    def __init__(self, sistem):
        self.sistem = sistem

    def _aktif_zonalar(self) -> List:
        s = self.sistem
        return [z for z in s.tum_zonalar()
                if z.ic_uniteler or z.secili_ic_unite]

    # =================================================================
    #  BORULAMA
    # =================================================================
    def borulama_png(self, dosya_yolu: Optional[str] = None) -> bytes:
        s = self.sistem

        if not s.hiyerarsi_var_mi():
            return self._borulama_duz_png(dosya_yolu)

        aktif = self._aktif_zonalar()
        n_zona = len(aktif)
        if n_zona == 0:
            raise ValueError("İç ünite seçili zona yok.")

        toplam_iu = sum(
            len(z.ic_uniteler) if z.ic_uniteler else 1
            for z in aktif
        )

        # Ağacı kur
        agac = _AgacYerlestim(s)
        agac.agac_kur()
        if agac.kok is None:
            raise ValueError("Ağaç kurulamadı.")

        # Toplam yaprak ve seviye
        yaprak_say = agac._yaprak_sayisi(agac.kok)
        seviye_say = agac._seviye_sayisi(agac.kok)

        # Kat sayısı
        kat_sayisi = len([g for g in s.tum_gruplar()
                          if g.tip.value == "kat"])
        if kat_sayisi == 0:
            kat_sayisi = len(s.kok_grup.alt_gruplar) if s.kok_grup else 1

        # Figür genişliği — sabit maksimum (v7.2: PDF için 18)
        gerekli_w = yaprak_say * 2.0 + 2.0
        fig_w = min(18.0, max(14.0, gerekli_w))

        # Figür yüksekliği (v7.2: PDF için maks 12 birim)
        if gerekli_w > fig_w:
            fig_h = min(12.0, max(8.0, 2.5 + kat_sayisi * 1.5))
        else:
            fig_h = min(12.0, max(8.0, 2.5 + seviye_say * 1.4))

        # Yerleşim
        agac.Y_ARALIK = 1.5
        agac.X_ARALIK = 2.0
        agac.yerlestim_hesapla_akilli(fig_w, fig_h)

        # X sınırlarını yeniden hesapla (dikey yerleşimde farklı olabilir)
        tum = agac.tum_dugumler()
        if not tum:
            raise ValueError("Düğüm yok.")

        min_x = min(d.x - d.w / 2 for d in tum)
        max_x = max(d.x + d.w / 2 for d in tum)
        min_y = min(d.y - d.h / 2 for d in tum)
        max_y = max(d.y + d.h / 2 for d in tum)

        # Figür boyutunu içeriğe göre ayarla
        icerik_w = max_x - min_x + 2.0
        icerik_h = max_y - min_y + 2.5

        fig_w = max(fig_w, icerik_w + 1.0)
        fig_h = max(fig_h, icerik_h + 1.5)

        # Subplot kur
        fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=150)
        ax.set_xlim(0, fig_w)
        ax.set_ylim(0, fig_h)
        ax.set_aspect('equal', adjustable='box')
        ax.axis('off')

        ax.add_patch(Rectangle((0, 0), fig_w, fig_h,
                                facecolor=R.BG, edgecolor='none', zorder=-1))
        _blueprint_zemin(ax, (0, fig_w), (0, fig_h), adim=0.5, major=2.5)

        # Dış ünite (sol üst)
        d = s.secili_dis_unite
        dis_x, dis_y = 0.3, fig_h - 1.6
        dis_w, dis_h = 2.0, 1.1

        _kutu(ax, dis_x, dis_y, dis_w, dis_h,
              fill=R.DIS_FILL, edge=R.DIS_EDGE, lw=1.8, cift_kenar=True)

        ax.text(dis_x + dis_w / 2, dis_y + dis_h * 0.72,
                "DIŞ ÜNİTE", ha='center', va='center',
                fontsize=9, fontweight='bold', color=R.DIS_EDGE, zorder=5)
        ax.text(dis_x + dis_w / 2, dis_y + dis_h * 0.42,
                d.model if d else "-", ha='center', va='center',
                fontsize=7.5, color=R.DIS_EDGE, zorder=5)
        ax.text(dis_x + dis_w / 2, dis_y + dis_h * 0.15,
                f"{d.kapasite_sog_kw:.1f}/{d.kapasite_isit_kw:.1f} kW" if d else "",
                ha='center', va='center',
                fontsize=6.5, color=R.DIS_EDGE, zorder=5)

        # Kök düğümüne hat
        kok = agac.kok
        dis_cikis = (dis_x + dis_w, dis_y + dis_h / 2)

        _orthogonal(ax, [dis_cikis,
                          (kok.x - kok.w / 2 - 0.3, dis_cikis[1]),
                          (kok.x - kok.w / 2 - 0.3, kok.y),
                          (kok.x - kok.w / 2, kok.y)],
                     color=R.SIVI, lw=2.4, zorder=2, ok_son=False)

        sivi_cap = s.ana_sivi_boru.cap_mm if s.ana_sivi_boru else 12.70
        gaz_cap = s.ana_gaz_boru.cap_mm if s.ana_gaz_boru else 25.40
        _etiket(ax, dis_cikis[0] + 0.5, dis_cikis[1] + 0.4,
                f"Ø{sivi_cap:.2f}/{gaz_cap:.2f}",
                renk="#F0F6FF", kenar=R.SIVI, yazi_renk=R.SIVI,
                fontsize=7.5)

        # Tüm düğümler
        tum = agac.tum_dugumler()

        # Önce hatları çiz
        for dugum in tum:
            if dugum.parent is None:
                continue

            parent = dugum.parent
            p_alt = (parent.x, parent.y - parent.h / 2)
            d_ust = (dugum.x, dugum.y + dugum.h / 2)

            # Orta Y
            orta_y = (p_alt[1] + d_ust[1]) / 2

            # L-şekilli hat
            _orthogonal(ax, [p_alt,
                              (p_alt[0], orta_y),
                              (dugum.x, orta_y),
                              d_ust],
                         color=R.SIVI, lw=1.6, zorder=2, ok_son=False)

            # Ok başı
            ax.annotate("", xy=d_ust, xytext=(d_ust[0], d_ust[1] + 0.15),
                        arrowprops=dict(arrowstyle='-|>', color=R.SIVI,
                                        lw=1.6, mutation_scale=8,
                                        shrinkA=0, shrinkB=0),
                        zorder=3)

        # Sonra kutuları çiz
        for dugum in tum:
            if dugum.tip == "kok":
                fill, edge = R.KAT_FILL, R.KAT_EDGE
                yazi_renk = R.KAT_EDGE
                fs = 8.5
                alt_yazi = ""
            elif dugum.tip == "kat":
                fill, edge = R.KAT_FILL, R.KAT_EDGE
                yazi_renk = R.KAT_EDGE
                fs = 8.5
                alt_yazi = ""
                for r in s.refnetler:
                    if r.grup_id == dugum.obje.id:
                        alt_yazi = r.model
                        break
            elif dugum.tip == "blok":
                fill, edge = R.BLOK_FILL, R.BLOK_EDGE
                yazi_renk = R.BLOK_EDGE
                fs = 8
                alt_yazi = ""
                for r in s.refnetler:
                    if r.grup_id == dugum.obje.id:
                        alt_yazi = r.model
                        break
            elif dugum.tip == "zona":
                fill, edge = R.ZONA_FILL, R.ZONA_EDGE
                yazi_renk = R.ZONA_EDGE
                fs = 7.5
                alt_yazi = ""
            else:
                fill, edge = R.IC_FILL, R.IC_EDGE
                yazi_renk = R.IC_EDGE
                fs = 7
                alt_yazi = ""

            x = dugum.x - dugum.w / 2
            y = dugum.y - dugum.h / 2
            _kutu(ax, x, y, dugum.w, dugum.h,
                  fill=fill, edge=edge, lw=1.4)

            if alt_yazi:
                ax.text(dugum.x, dugum.y + dugum.h * 0.18,
                        dugum.ad, ha='center', va='center',
                        fontsize=fs, fontweight='bold',
                        color=yazi_renk, zorder=5)
                ax.text(dugum.x, dugum.y - dugum.h * 0.22,
                        alt_yazi, ha='center', va='center',
                        fontsize=fs - 1.5, color=yazi_renk, zorder=5)
            else:
                ax.text(dugum.x, dugum.y,
                        dugum.ad, ha='center', va='center',
                        fontsize=fs, fontweight='bold',
                        color=yazi_renk, zorder=5)

        # Başlık
        ax.text(fig_w / 2, fig_h - 0.3,
                "BORULAMA DİYAGRAMI (Hiyerarşik)",
                ha='center', va='center',
                fontsize=13, fontweight='bold',
                color=R.TITLE, zorder=5)

        # Alt bilgi
        ax.plot([0.5, fig_w - 0.5], [0.35, 0.35],
                color=R.SUBTITLE, linewidth=0.6, zorder=1)
        toplam_kap = s.toplam_ic_kapasite_kw()
        ax.text(fig_w / 2, 0.15,
                f"Toplam İç Kapasite: {toplam_kap:.1f} kW   •   "
                f"Zona: {n_zona}   •   İç Ünite: {toplam_iu}   •   "
                f"Refnet: {len(s.refnetler)}   •   "
                f"Kat: {kat_sayisi}   •   Firma: {s.firma}",
                ha='center', va='center',
                fontsize=7.5, color=R.SUBTITLE, zorder=5)

        buf = io.BytesIO()
        plt.tight_layout()
        plt.savefig(buf, format='png', dpi=150,
                    facecolor=R.BG, edgecolor='none',
                    bbox_inches='tight')
        plt.close(fig)
        buf.seek(0)
        veri = buf.getvalue()
        buf.close()
        if dosya_yolu:
            with open(dosya_yolu, 'wb') as f:
                f.write(veri)
        return veri

    # =================================================================
    #  DÜZ LİSTE
    # =================================================================
    def _borulama_duz_png(self, dosya_yolu=None) -> bytes:
        s = self.sistem
        aktif = self._aktif_zonalar()
        n = len(aktif)
        if n == 0:
            raise ValueError("İç ünite seçili zona yok.")

        fig_h = max(6.0, 2.0 + n * 0.75)
        fig_w = 13.0
        fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=150)
        ax.set_xlim(0, 14)
        ax.set_ylim(0, fig_h)
        ax.set_aspect('equal', adjustable='box')
        ax.axis('off')
        ax.add_patch(Rectangle((0, 0), 14, fig_h,
                                facecolor=R.BG, edgecolor='none', zorder=-1))
        _blueprint_zemin(ax, (0, 14), (0, fig_h), adim=0.5, major=2.5)

        d = s.secili_dis_unite
        dis_x, dis_y = 1.6, fig_h - 2.3
        dis_w, dis_h = 3.0, 1.4
        _kutu(ax, dis_x, dis_y, dis_w, dis_h,
              fill=R.DIS_FILL, edge=R.DIS_EDGE, lw=1.8, cift_kenar=True)
        ax.text(dis_x + dis_w / 2, dis_y + dis_h * 0.74,
                "DIŞ ÜNİTE", ha='center', va='center',
                fontsize=11, fontweight='bold', color=R.DIS_EDGE, zorder=5)
        ax.text(dis_x + dis_w / 2, dis_y + dis_h * 0.44,
                d.model if d else "-", ha='center', va='center',
                fontsize=9.5, color=R.DIS_EDGE, zorder=5)

        ref_x, ref_y = 7.3, dis_y + dis_h / 2 - 0.5
        ref_w, ref_h = 2.6, 1.0
        dis_cikis = (dis_x + dis_w, dis_y + dis_h / 2)
        ref_giris = (ref_x, ref_y + ref_h / 2)
        _hat(ax, dis_cikis, ref_giris, color=R.SIVI, lw=2.4, zorder=2)

        _kutu(ax, ref_x, ref_y, ref_w, ref_h,
              fill=R.KAT_FILL, edge=R.KAT_EDGE, lw=1.6)
        r_model = s.refnetler[0].model if s.refnetler else "REFNET"
        ax.text(ref_x + ref_w / 2, ref_y + ref_h * 0.68,
                "ANA REFNET", ha='center', va='center',
                fontsize=10, fontweight='bold', color=R.KAT_EDGE, zorder=5)
        ax.text(ref_x + ref_w / 2, ref_y + ref_h * 0.28,
                r_model, ha='center', va='center',
                fontsize=7.5, color=R.KAT_EDGE, zorder=5)

        ic_x = 11.2
        ic_w, ic_h = 2.4, 0.62
        ref_cikis = (ref_x + ref_w, ref_y + ref_h / 2)
        ust = fig_h - 1.6
        alt = 0.9
        span = ust - alt
        step = span / max(n, 1)
        y_merkezler = [ust - i * step - step * 0.5 for i in range(n)]

        for i, (z, ic_y) in enumerate(zip(aktif, y_merkezler)):
            uniteler = z.ic_uniteler or (
                [z.secili_ic_unite] if z.secili_ic_unite else [])
            if not uniteler:
                continue
            ad = z.ad
            if len(uniteler) > 1:
                ad = f"{z.ad} (×{len(uniteler)})"
            _kutu(ax, ic_x, ic_y - ic_h / 2, ic_w, ic_h,
                  fill=R.IC_FILL, edge=R.IC_EDGE, lw=1.3)
            ax.text(ic_x + ic_w / 2, ic_y + ic_h * 0.22, ad,
                    ha='center', va='center',
                    fontsize=8.5, fontweight='bold',
                    color=R.IC_EDGE, zorder=5)
            modeller = ", ".join(u.model for u in uniteler[:2])
            if len(uniteler) > 2:
                modeller += "..."
            ax.text(ic_x + ic_w / 2, ic_y - ic_h * 0.22,
                    f"{modeller}  ({uniteler[0].kapasite_sog_kw:.1f} kW)",
                    ha='center', va='center',
                    fontsize=7, color=R.IC_EDGE, zorder=5)
            orta_x = (ref_cikis[0] + ic_x) / 2
            _orthogonal(ax, [ref_cikis, (orta_x, ref_cikis[1]),
                              (orta_x, ic_y), (ic_x, ic_y)],
                         color=R.SIVI, lw=1.4, zorder=2)

        ax.text(7, fig_h - 0.35, "BORULAMA DİYAGRAMI",
                ha='center', va='center',
                fontsize=14, fontweight='bold', color=R.TITLE, zorder=5)
        toplam_kap = s.toplam_ic_kapasite_kw()
        toplam_iu = sum(len(z.ic_uniteler) if z.ic_uniteler else 1 for z in aktif)
        ax.text(7, 0.15,
                f"Toplam İç Kapasite: {toplam_kap:.1f} kW   •   "
                f"Zona: {n}   •   İç Ünite: {toplam_iu}   •   "
                f"Refnet: {len(s.refnetler)}   •   Firma: {s.firma}",
                ha='center', va='center',
                fontsize=7.5, color=R.SUBTITLE, zorder=5)

        buf = io.BytesIO()
        plt.tight_layout()
        plt.savefig(buf, format='png', dpi=150,
                    facecolor=R.BG, edgecolor='none',
                    bbox_inches='tight')
        plt.close(fig)
        buf.seek(0)
        veri = buf.getvalue()
        buf.close()
        if dosya_yolu:
            with open(dosya_yolu, 'wb') as f:
                f.write(veri)
        return veri

    # =================================================================
    #  KABLOLAMA
    # =================================================================
    def kablolama_png(self, dosya_yolu=None) -> bytes:
        s = self.sistem
        aktif = self._aktif_zonalar()
        n = len(aktif)
        toplam_iu = sum(
            len(z.ic_uniteler) if z.ic_uniteler else
            (1 if z.secili_ic_unite else 0)
            for z in aktif)
        satir_sayisi = max(toplam_iu, n)
        fig_h = max(6.0, 2.0 + satir_sayisi * 0.6)
        fig_w = 13.0
        fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=150)
        ax.set_xlim(0, 14)
        ax.set_ylim(0, fig_h)
        ax.set_aspect('equal', adjustable='box')
        ax.axis('off')
        ax.add_patch(Rectangle((0, 0), 14, fig_h,
                                facecolor=R.BG, edgecolor='none', zorder=-1))
        _blueprint_zemin(ax, (0, 14), (0, fig_h), adim=0.5, major=2.5)

        d = s.secili_dis_unite
        seb_x, seb_y = 0.9, fig_h - 1.9
        seb_w, seb_h = 2.4, 0.95
        _kutu(ax, seb_x, seb_y, seb_w, seb_h,
              fill=R.SEB_FILL, edge=R.SEB_EDGE, lw=1.6, cift_kenar=True)
        ax.text(seb_x + seb_w / 2, seb_y + seb_h * 0.68,
                "ŞEBEKE", ha='center', va='center',
                fontsize=10.5, fontweight='bold', color=R.SEB_EDGE, zorder=5)
        ax.text(seb_x + seb_w / 2, seb_y + seb_h * 0.28,
                "380V / 3~ / 50Hz", ha='center', va='center',
                fontsize=7.5, color=R.SEB_EDGE, zorder=5)

        dis_x, dis_y = 5.6, fig_h - 2.5
        dis_w, dis_h = 3.2, 1.6
        seb_cikis = (seb_x + seb_w, seb_y + seb_h / 2)
        dis_giris = (dis_x, dis_y + dis_h / 2)
        _orthogonal(ax, [seb_cikis,
                          (seb_cikis[0] + 0.3, seb_cikis[1]),
                          (seb_cikis[0] + 0.3, dis_giris[1]),
                          dis_giris],
                     color=R.ELEKTRIK, lw=2.6, zorder=2, ok_son=True)

        _kutu(ax, dis_x, dis_y, dis_w, dis_h,
              fill=R.DIS_FILL, edge=R.DIS_EDGE, lw=1.8, cift_kenar=True)
        ax.text(dis_x + dis_w / 2, dis_y + dis_h * 0.72,
                "DIŞ ÜNİTE", ha='center', va='center',
                fontsize=11, fontweight='bold', color=R.DIS_EDGE, zorder=5)
        ax.text(dis_x + dis_w / 2, dis_y + dis_h * 0.42,
                d.model if d else "-", ha='center', va='center',
                fontsize=9.5, color=R.DIS_EDGE, zorder=5)

        ic_x = 11.0
        ic_w, ic_h = 2.6, 0.55
        dis_cikis = (dis_x + dis_w, dis_y + dis_h * 0.35)
        ust = fig_h - 1.7
        alt = 0.9
        span = ust - alt
        step = span / max(satir_sayisi, 1)
        bara_x = 9.6
        bara_ust = ust - step * 0.5
        bara_alt = alt + step * 0.5 if satir_sayisi > 1 else bara_ust

        if satir_sayisi > 1:
            ax.plot([bara_x, bara_x], [bara_ust, bara_alt],
                    color=R.KONTROL, linewidth=2.0,
                    solid_capstyle='round', zorder=2)
        _orthogonal(ax, [dis_cikis, (bara_x, dis_cikis[1]), (bara_x, bara_ust)],
                     color=R.KONTROL, lw=2.0, zorder=2, ok_son=False)

        satir = 0
        for z in aktif:
            uniteler = z.ic_uniteler or (
                [z.secili_ic_unite] if z.secili_ic_unite else [])
            for u in uniteler:
                ic_y = ust - satir * step - step * 0.5
                satir += 1
                etiket = z.ad
                if len(uniteler) > 1:
                    idx = uniteler.index(u) + 1
                    etiket = f"{z.ad} (İÜ-{idx})"
                _kutu(ax, ic_x, ic_y - ic_h / 2, ic_w, ic_h,
                      fill=R.IC_FILL, edge=R.IC_EDGE, lw=1.3)
                ax.text(ic_x + ic_w / 2, ic_y + ic_h * 0.22,
                        etiket, ha='center', va='center',
                        fontsize=8, fontweight='bold',
                        color=R.IC_EDGE, zorder=5)
                ax.text(ic_x + ic_w / 2, ic_y - ic_h * 0.22,
                        u.model, ha='center', va='center',
                        fontsize=7, color=R.IC_EDGE, zorder=5)
                _hat(ax, (bara_x, ic_y), (ic_x, ic_y),
                     color=R.KONTROL, lw=1.6, zorder=2)
                ax.annotate("", xy=(ic_x, ic_y), xytext=(ic_x - 0.15, ic_y),
                            arrowprops=dict(arrowstyle='-|>', color=R.KONTROL,
                                            lw=1.6, mutation_scale=9,
                                            shrinkA=0, shrinkB=0),
                            zorder=3)

        bms_x, bms_y = 4.5, 0.7
        bms_w, bms_h = 5.0, 0.75
        _kutu(ax, bms_x, bms_y, bms_w, bms_h,
              fill=R.BMS_FILL, edge=R.BMS_EDGE, lw=1.3)
        ax.text(bms_x + bms_w / 2, bms_y + bms_h / 2,
                "Merkezi Kontrol / BMS  (Modbus TCP)",
                ha='center', va='center', fontsize=8.5,
                color=R.BMS_EDGE, zorder=5)
        ax.plot([dis_x + dis_w / 2, dis_x + dis_w / 2, bms_x + bms_w / 2],
                [dis_y, bms_y + bms_h, bms_y + bms_h],
                color=R.BMS_EDGE, linewidth=1.2,
                linestyle=(0, (4, 3)), zorder=2)

        ax.text(7, fig_h - 0.35, "KABLOLAMA DİYAGRAMI",
                ha='center', va='center', fontsize=14,
                fontweight='bold', color=R.TITLE, zorder=5)
        ax.text(7, 0.15,
                f"Toplam İç Ünite: {toplam_iu}   •   Zona: {n}   •   "
                f"Kontrol: Daisy Chain   •   Kablo: NYM + LIYCY ekranlı",
                ha='center', va='center', fontsize=7.5,
                color=R.SUBTITLE, zorder=5)

        buf = io.BytesIO()
        plt.tight_layout()
        plt.savefig(buf, format='png', dpi=150,
                    facecolor=R.BG, edgecolor='none',
                    bbox_inches='tight')
        plt.close(fig)
        buf.seek(0)
        veri = buf.getvalue()
        buf.close()
        if dosya_yolu:
            with open(dosya_yolu, 'wb') as f:
                f.write(veri)
        return veri

    @staticmethod
    def png_to_base64(png_bytes: bytes) -> str:
        b64 = base64.b64encode(png_bytes).decode('ascii')
        return f"data:image/png;base64,{b64}"


def borulama_png(sistem, dosya_yolu=None) -> bytes:
    return VrvDiyagramMotoru(sistem).borulama_png(dosya_yolu)


def kablolama_png(sistem, dosya_yolu=None) -> bytes:
    return VrvDiyagramMotoru(sistem).kablolama_png(dosya_yolu)