# core/engines/ahu_sema_motoru.py
"""
Klima Santrali Şema Motoru — Katalog Stili.

Fanmak kataloğundaki gibi basit blok diyagram üretir.
Her hücre bir kutu, içinde ikon + etiket, üstünde ölçü çizgisi.

Kullanım:
    from core.engines.ahu_sema_motoru import AhuSemaMotoru
    motor = AhuSemaMotoru()
    fig = motor.ciz(hucre_dizisi, baslik="Ventas KS 1.30", debi=9250)
    fig.savefig("ahu_sema.png", dpi=150, bbox_inches="tight")
"""

from __future__ import annotations
import logging
from typing import List, Optional

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, Circle
from matplotlib.lines import Line2D

logger = logging.getLogger(__name__)


# Renk paleti (katalog stili — beyaz zemin, ince çizgiler)
RENK = {
    "arka": "#FFFFFF",
    "kenar": "#1A365D",
    "metin": "#1A365D",
    "oku": "#2B6CB0",
    "vurgu": "#E53E3E",
    "gri": "#A0AEC0",
}


# Hücre tipi → kısa etiket
HUCRE_ETIKET = {
    "filtre": "FİLTRE",
    "on_isitici": "ÖN ISITICI",
    "isitici": "ISITICI",
    "son_isitici": "SON ISITICI",
    "sogutucu": "SOĞUTUCU",
    "nemlendirici": "NEMLENDİRİCİ",
    "fan": "FAN",
    "karisim_kutusu": "KARIŞIM",
    "isi_geri_kazanim": "ISI GERİ K.",
    "susturucu": "SUSTURUCU",
    "elektrikli_isitici": "ELEK. ISITICI",
    "ultraviolet": "UV",
    "dren_tepesi": "DREN",
    "isi_pompasi": "ISI POMPASI",
    "diger": "DİĞER",
}


class AhuSemaMotoru:
    """Katalog stili AHU blok diyagramı."""

    def __init__(self):
        self.hucre_genislik = 1.0   # birim
        self.hucre_yukseklik = 1.0
        self.bosluk = 0.05

    def ciz(self, hucre_dizisi: List[str],
            baslik: str = "KLİMA SANTRALİ",
            debi: float = 0.0,
            alt_etiket: str = "",
            yukseklik: float = 3.0) -> Figure:
        """
        Blok diyagram çizer.

        Args:
            hucre_dizisi: ["filtre", "isitici", "fan", ...] — hücre tipleri
            baslik: Üst başlık (ör. "Ventas KS 1.30")
            debi: Hava debisi (m³/h) — alt bilgi
            alt_etiket: Alt etiket (ör. "Kesit: 1030 × 1360 × 700")
            yukseklik: Figure yüksekliği (inch)

        Returns:
            matplotlib.figure.Figure
        """
        n = len(hucre_dizisi)
        if n == 0:
            return self._bos_figure("Hücre dizisi boş")

        # Figure boyutu
        genislik = max(10.0, n * 1.3 + 2.0)

        fig = Figure(figsize=(genislik, yukseklik), dpi=100,
                     facecolor=RENK["arka"])
        ax = fig.add_subplot(111)
        ax.set_facecolor(RENK["arka"])
        ax.axis("off")

        # Yerleşim
        toplam_genislik = n * (self.hucre_genislik + self.bosluk)
        x_baslangic = (10.0 - toplam_genislik) / 2 + 1.0  # görsel orta
        y_alt = 1.0
        y_ust = y_alt + self.hucre_yukseklik

        # === 1. Başlık ===
        ax.text(5.0, 3.7, baslik,
                fontsize=13, fontweight="bold",
                color=RENK["metin"], ha="center", va="top")

        # === 2. Hücre blokları ===
        x = x_baslangic
        for i, tip in enumerate(hucre_dizisi):
            self._hucre_ciz(ax, tip, x, y_alt,
                            self.hucre_genislik, self.hucre_yukseklik,
                            sira=i + 1)
            x += self.hucre_genislik + self.bosluk

        # === 3. Hava akış oku ===
        self._akis_oku_ciz(ax, x_baslangic, y_alt - 0.3, x - self.bosluk)

        # === 4. Ölçü çizgisi (üstte) ===
        self._olcu_cizgisi_ciz(ax, x_baslangic, y_ust + 0.15,
                               x - self.bosluk, n)

        # === 5. Alt bilgi şeridi ===
        if debi > 0 or alt_etiket:
            alt_metin = []
            if debi > 0:
                alt_metin.append(f"Debi: {debi:.0f} m³/h")
            if alt_etiket:
                alt_metin.append(alt_etiket)
            ax.text(5.0, 0.35, "  |  ".join(alt_metin),
                    fontsize=9, color=RENK["metin"],
                    ha="center", va="bottom",
                    bbox=dict(boxstyle="round,pad=0.4",
                              facecolor="#F7FAFC",
                              edgecolor=RENK["gri"],
                              linewidth=0.8))

        # Kenar boşlukları
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 4.0)

        return fig

    # =================================================================
    #  HÜCRE ÇİZİMİ
    # =================================================================
    def _hucre_ciz(self, ax, tip: str, x: float, y: float,
                   w: float, h: float, sira: int = 0):
        """Tek bir hücre kutusu + ikon + etiket."""
        # Kutu
        kutu = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="square,pad=0",
            linewidth=1.5,
            edgecolor=RENK["kenar"],
            facecolor="white",
            zorder=2,
        )
        ax.add_patch(kutu)

        # İkon (kutunun üst kısmı)
        self._ikon_ciz(ax, tip, x + w/2, y + h * 0.65, w * 0.55)

        # Etiket (kutunun alt kısmı)
        etiket = HUCRE_ETIKET.get(tip, tip.upper())
        ax.text(x + w/2, y + h * 0.20, etiket,
                fontsize=7, fontweight="bold",
                color=RENK["metin"],
                ha="center", va="center",
                wrap=True)

    # =================================================================
    #  İKON ÇİZİMİ — minimalist
    # =================================================================
    def _ikon_ciz(self, ax, tip: str, cx: float, cy: float, boyut: float):
        """Minimalist sembolik ikon çizimi."""
        r = boyut / 2
        cizgi = RENK["kenar"]

        if tip == "filtre":
            # Paralel dikey çizgiler
            for i in range(5):
                xi = cx - r + (2 * r) * i / 4
                ax.add_line(Line2D([xi, xi], [cy - r, cy + r],
                                   color=cizgi, linewidth=1.0, zorder=3))

        elif tip in ("isitici", "on_isitici", "son_isitici", "elektrikli_isitici"):
            # Isı dalgası (3 dalga)
            import numpy as np
            x_vals = np.linspace(cx - r, cx + r, 30)
            y_vals = cy + (r * 0.4) * np.sin(np.linspace(0, 3 * np.pi, 30))
            ax.plot(x_vals, y_vals,
                    color=RENK["vurgu"], linewidth=1.5, zorder=3)

        elif tip == "sogutucu":
            # Kar tanesi benzeri — 6 çizgi
            import numpy as np
            for aci in range(0, 360, 60):
                rad = np.radians(aci)
                dx = r * np.cos(rad)
                dy = r * np.sin(rad)
                ax.add_line(Line2D([cx, cx + dx], [cy, cy + dy],
                                   color=RENK["oku"], linewidth=1.5, zorder=3))

        elif tip == "nemlendirici":
            # 3 damla
            for dx, dy_off, rr in [(-r*0.5, -r*0.2, r*0.3),
                                    (0, r*0.2, r*0.35),
                                    (r*0.5, -r*0.2, r*0.3)]:
                ax.add_patch(Circle(
                    (cx + dx, cy + dy_off), radius=rr,
                    facecolor="none", edgecolor=RENK["oku"],
                    linewidth=1.2, zorder=3))

        elif tip == "fan":
            # Pervane — 3 kanat
            import numpy as np
            ax.add_patch(Circle(
                (cx, cy), radius=r,
                facecolor="none", edgecolor=cizgi,
                linewidth=1.3, zorder=3))
            for aci in (0, 120, 240):
                rad = np.radians(aci)
                dx = r * 0.85 * np.cos(rad)
                dy = r * 0.85 * np.sin(rad)
                ax.add_line(Line2D([cx, cx + dx], [cy, cy + dy],
                                   color=cizgi, linewidth=1.5, zorder=3))
            ax.add_patch(Circle(
                (cx, cy), radius=r*0.15,
                facecolor=cizgi, edgecolor="none", zorder=4))

        elif tip == "karisim_kutusu":
            # Y şekli
            ax.add_line(Line2D([cx - r, cx], [cy + r*0.8, cy],
                               color=cizgi, linewidth=1.5, zorder=3))
            ax.add_line(Line2D([cx - r, cx], [cy - r*0.8, cy],
                               color=cizgi, linewidth=1.5, zorder=3))
            ax.add_line(Line2D([cx, cx + r], [cy, cy],
                               color=cizgi, linewidth=1.5, zorder=3))

        elif tip == "isi_geri_kazanim":
            # Çapraz kutu
            ax.add_patch(Polygon(
                [(cx - r, cy - r), (cx + r, cy + r),
                 (cx + r, cy - r), (cx - r, cy + r)],
                closed=True, facecolor="none",
                edgecolor=RENK["vurgu"], linewidth=1.2, zorder=3))

        elif tip == "susturucu":
            # Paralel yatay çizgiler
            for i in range(4):
                yi = cy - r + (2 * r) * i / 3
                ax.add_line(Line2D([cx - r, cx + r], [yi, yi],
                                   color=cizgi, linewidth=1.0, zorder=3))

        elif tip == "ultraviolet":
            # Mor çubuk
            ax.add_patch(Polygon(
                [(cx - r*0.4, cy - r), (cx + r*0.4, cy - r),
                 (cx + r*0.4, cy + r), (cx - r*0.4, cy + r)],
                closed=True,
                facecolor="#805AD5", edgecolor="none",
                alpha=0.7, zorder=3))

        elif tip == "isi_pompasi":
            # Kompresör + ısı dalgası
            ax.add_patch(Circle(
                (cx - r*0.5, cy), radius=r*0.4,
                facecolor="none", edgecolor=RENK["vurgu"],
                linewidth=1.3, zorder=3))
            import numpy as np
            x_vals = np.linspace(cx, cx + r, 20)
            y_vals = cy + (r * 0.3) * np.sin(np.linspace(0, 3 * np.pi, 20))
            ax.plot(x_vals, y_vals,
                    color=RENK["vurgu"], linewidth=1.5, zorder=3)

        else:
            # Bilinmeyen — basit kutu
            ax.add_patch(Polygon(
                [(cx - r, cy - r), (cx + r, cy - r),
                 (cx + r, cy + r), (cx - r, cy + r)],
                closed=True, facecolor="none",
                edgecolor=RENK["gri"], linewidth=1.2,
                linestyle="--", zorder=3))

    # =================================================================
    #  HAVA AKIŞ OKU
    # =================================================================
    def _akis_oku_ciz(self, ax, x_bas: float, y: float, x_son: float):
        """Alt tarafta soldan sağa hava akış oku."""
        ok = FancyArrowPatch(
            (x_bas, y), (x_son, y),
            arrowstyle="-|>", mutation_scale=15,
            linewidth=1.8,
            color=RENK["oku"], zorder=3)
        ax.add_patch(ok)
        ax.text((x_bas + x_son) / 2, y - 0.15, "HAVA AKIŞI",
                fontsize=7, color=RENK["oku"],
                ha="center", va="top", style="italic")

    # =================================================================
    #  ÖLÇÜ ÇİZGİSİ (üstte)
    # =================================================================
    def _olcu_cizgisi_ciz(self, ax, x_bas: float, y: float,
                          x_son: float, hucre_sayisi: int):
        """Üstte toplam genişlik ölçü çizgisi + hücre bölmeleri."""
        # Ana ölçü çizgisi
        ax.add_line(Line2D([x_bas, x_son], [y, y],
                           color=RENK["metin"], linewidth=0.8))
        # Uç işaretleri
        for xx in (x_bas, x_son):
            ax.add_line(Line2D([xx, xx], [y - 0.1, y + 0.1],
                               color=RENK["metin"], linewidth=0.8))
        # Ortada etiket
        ax.text((x_bas + x_son) / 2, y + 0.15,
                f"{hucre_sayisi} HÜCRE",
                fontsize=7, color=RENK["metin"],
                ha="center", va="bottom")

    # =================================================================
    #  BOŞ FIGURE
    # =================================================================
    def _bos_figure(self, mesaj: str) -> Figure:
        fig = Figure(figsize=(10, 2), dpi=100, facecolor=RENK["arka"])
        ax = fig.add_subplot(111)
        ax.axis("off")
        ax.text(0.5, 0.5, mesaj,
                fontsize=12, style="italic",
                color=RENK["gri"],
                ha="center", va="center")
        return fig


# Modül seviyesinde kısayol
def ciz(hucre_dizisi, baslik="KLİMA SANTRALİ", debi=0.0, alt_etiket=""):
    return AhuSemaMotoru().ciz(hucre_dizisi, baslik, debi, alt_etiket)