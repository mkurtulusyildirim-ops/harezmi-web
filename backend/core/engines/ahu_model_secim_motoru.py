# core/engines/ahu_model_secim_motoru.py
"""
Klima Santrali Model Seçim Motoru.

Ne yapar:
  * Debi + hava hızına göre en uygun AHU modelini seçer
  * Firma kataloglarından kesit bilgisi alır
  * Hücre dizisi önerir
  * UI'de gösterilecek özet döner

Kullanım:
    motor = AhuModelSecimMotoru()
    sonuc = motor.sec("Ventas", debi_m3h=9250, hava_hizi_ms=2.0)
"""

from __future__ import annotations
import logging
from typing import Dict, Any, Optional

from data.references.ahu_firma_kataloglari import firma_listesi, firma_modulu

logger = logging.getLogger(__name__)


class AhuModelSecimMotoru:
    """Firma kataloglarından AHU modeli seçer."""

    def firma_listesi(self):
        return firma_listesi()

    def sec(self, firma: str, debi_m3h: float,
            hava_hizi_ms: float = 2.0,
            tolerans: float = 0.10) -> Optional[Dict[str, Any]]:
        """
        Firma kataloğundan en uygun modeli seçer.

        Returns:
            {
              "firma": "Ventas",
              "model": "KS 1.30",
              "H": 700, "B": 1195, "L": 700,
              "debi_gercek": 4573,
              "hava_hizi_gercek": 2.0,
              "sapma": 0.023,
              "kesit_ozet": "700 × 1195 × 700 mm",
              "oneri": "..."
            }
            veya None
        """
        if not firma or debi_m3h <= 0:
            return None

        modul = firma_modulu(firma)
        if modul is None:
            logger.warning(f"Firma modülü bulunamadı: {firma}")
            return None

        try:
            # Firma modülünde hangi fonksiyon var?
            if hasattr(modul, "en_uygun_model"):
                # Ventas ve Üntes: en_uygun_model var
                import inspect
                imza = inspect.signature(modul.en_uygun_model)
                parametreler = list(imza.parameters.keys())

                # Ventas: (debi, hava_hizi, tolerans)
                # Üntes: (debi)
                if len(parametreler) >= 2 and "hava_hizi_ms" in parametreler:
                    sonuc = modul.en_uygun_model(debi_m3h, hava_hizi_ms, tolerans)
                else:
                    sonuc = modul.en_uygun_model(debi_m3h)

            elif hasattr(modul, "debi_araligi") and hasattr(modul, "modeller"):
                # Fanmak: kesit tablosu yok, sadece hücre dizisi + debi aralığı
                sonuc = self._fanmak_sec(modul, debi_m3h)
            else:
                logger.warning(f"{firma} modülü model seçimini desteklemiyor")
                return None

            if not sonuc:
                return None
            sonuc["firma"] = firma
            sonuc["kesit_ozet"] = self._kesit_ozet(sonuc)
            sonuc["oneri"] = self._oneri_metni(sonuc, debi_m3h)
            return sonuc
        except Exception as e:
            logger.error(f"Model seçim hatası: {e}", exc_info=True)
            return None

    def _fanmak_sec(self, modul, debi_m3h: float) -> Optional[Dict[str, Any]]:
        """
        Fanmak için model seçer — kesit tablosu yok, sadece debi aralığı var.

        Uygun modeller arasından en küçük olanı seçer.
        """
        uygun = []
        for model in modul.modeller():
            if modul.debi_uygun(model, debi_m3h):
                bilgi = modul.model_bilgisi(model)
                uygun.append({
                    "model": model,
                    "max_debi": bilgi.get("max_debi_m3h", 0),
                    "min_debi": bilgi.get("min_debi_m3h", 0),
                    "aciklama": bilgi.get("aciklama", ""),
                    "hucre_dizisi": bilgi.get("hucre_dizisi", []),
                })

        if not uygun:
            # Hiç uygun model yok → en büyüğü seç
            tumu = []
            for model in modul.modeller():
                bilgi = modul.model_bilgisi(model)
                tumu.append({
                    "model": model,
                    "max_debi": bilgi.get("max_debi_m3h", 0),
                    "min_debi": bilgi.get("min_debi_m3h", 0),
                    "aciklama": bilgi.get("aciklama", ""),
                    "hucre_dizisi": bilgi.get("hucre_dizisi", []),
                })
            if not tumu:
                return None
            secilen = max(tumu, key=lambda x: x["max_debi"])
        else:
            # En küçük uygun model
            secilen = min(uygun, key=lambda x: x["max_debi"])

        # Kesit yok — sadece debi + hücre dizisi
        return {
            "model": secilen["model"],
            "debi_gercek": debi_m3h,
            "max_debi": secilen["max_debi"],
            "min_debi": secilen["min_debi"],
            "aciklama": secilen.get("aciklama", ""),
            "hucre_dizisi": secilen.get("hucre_dizisi", []),
            "H": 0, "B": 0, "L": 0,  # Fanmak kesit tablosu yok
            "sapma": 0.0,
        }

    def _kesit_ozet(self, sonuc: Dict[str, Any]) -> str:
        H = sonuc.get("H", 0)
        B = sonuc.get("B", 0)
        L = sonuc.get("L", 0)
        if H == 0 and B == 0 and L == 0:
            # Fanmak gibi kesit bilgisi olmayan firmalar
            return "(kesit bilgisi katalogda yok)"
        return f"{H} × {B} × {L} mm"

    def _oneri_metni(self, sonuc: Dict[str, Any], hedef_debi: float) -> str:
        sapma = sonuc.get("sapma", 0)
        debi = sonuc.get("debi_gercek", 0)
        sapma_yuzde = sapma * 100

        # Fanmak gibi debi aralığı tabanlı firmalar (kesit yok)
        if sapma_yuzde == 0 and sonuc.get("max_debi", 0) > 0:
            return (
                f"Model {sonuc['model']} — "
                f"hedef {hedef_debi:.0f} m³/h, "
                f"debi aralığı {sonuc.get('min_debi', 0):.0f}–"
                f"{sonuc.get('max_debi', 0):.0f} m³/h. "
                f"{sonuc.get('aciklama', '')}"
            )

        if sapma_yuzde < 2:
            kalite = "Mükemmel uyum"
        elif sapma_yuzde < 5:
            kalite = "Çok iyi uyum"
        elif sapma_yuzde < 10:
            kalite = "İyi uyum"
        else:
            kalite = "Tolerans dışı — manuel kontrol önerilir"

        return (
            f"{kalite} — Model {sonuc['model']} "
            f"(hedef {hedef_debi:.0f} m³/h → gerçek {debi:.0f} m³/h, "
            f"sapma %{sapma_yuzde:.1f})"
        )


# Kısayol
def model_sec(firma, debi_m3h, hava_hizi_ms=2.0):
    return AhuModelSecimMotoru().sec(firma, debi_m3h, hava_hizi_ms)