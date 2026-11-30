# core/engines/katalog_kalicilik.py
"""
Kullanıcı menfez kataloğunun JSON'da kalıcı saklanması.

Excel'den yüklenen ürünler data/references/kullanici_katalog.json
dosyasına yazılır ve uygulama açılışında otomatik yüklenir.
"""

from __future__ import annotations
import json
import logging
import os
from typing import Dict, List

logger = logging.getLogger(__name__)

# Dosya yolu
_KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
KATALOG_DOSYASI = os.path.join(_KOK, "data", "references", "kullanici_katalog.json")


def kaydet(katalog_dict: Dict) -> bool:
    """
    MENFEZ_KATALOG formatındaki sözlüğü JSON'a yazar.
    Sadece kullanıcı eklediği firmaları kaydeder (standart firmalar atlanır).
    """
    from data.references.menfez_katalog import MENFEZ_KATALOG

    # Standart firma isimleri
    standart_firmalar = set(MENFEZ_KATALOG.keys())
    # Kullanıcı eklemeleri (standart dışı) — mevcut JSON'dan bul
    kullanicilar = {}
    for firma, tipler in katalog_dict.items():
        if firma not in standart_firmalar:
            kullanicilar[firma] = tipler
        else:
            # Standart firmaya kullanıcı ürün eklemiş olabilir
            # Farkı tespit etmek zor → kullanıcı etiketi olan firmaları kaydet
            if firma.startswith("KULLANICI:"):
                kullanicilar[firma] = tipler

    try:
        os.makedirs(os.path.dirname(KATALOG_DOSYASI), exist_ok=True)
        with open(KATALOG_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(kullanicilar, f, ensure_ascii=False, indent=2)
        logger.info(f"Kullanıcı kataloğu kaydedildi: {KATALOG_DOSYASI}")
        return True
    except Exception as e:
        logger.error(f"Katalog kaydetme hatası: {e}", exc_info=True)
        return False


def yukle() -> Dict:
    """JSON'dan kullanıcı kataloğunu okur. Dosya yoksa boş sözlük."""
    if not os.path.exists(KATALOG_DOSYASI):
        return {}
    try:
        with open(KATALOG_DOSYASI, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Katalog yükleme hatası: {e}", exc_info=True)
        return {}


def kataloga_uygula(hedef_dict: Dict) -> int:
    """
    Kullanıcı kataloğunu hedef sözlüğe merge eder.
    Returns: yüklenen ürün sayısı.
    """
    kayitli = yukle()
    if not kayitli:
        return 0

    sayac = 0
    for firma, tipler in kayitli.items():
        if firma not in hedef_dict:
            hedef_dict[firma] = {}
        for tip, urunler in tipler.items():
            if tip not in hedef_dict[firma]:
                hedef_dict[firma][tip] = []
            # Var olan kodları atla
            mevcut_kodlar = {u.get("kod") for u in hedef_dict[firma][tip]}
            for urun in urunler:
                if urun.get("kod") not in mevcut_kodlar:
                    hedef_dict[firma][tip].append(urun)
                    sayac += 1
    return sayac


def dosya_var_mi() -> bool:
    return os.path.exists(KATALOG_DOSYASI)


def temizle() -> bool:
    """Kullanıcı kataloğunu siler."""
    try:
        if os.path.exists(KATALOG_DOSYASI):
            os.remove(KATALOG_DOSYASI)
        return True
    except Exception as e:
        logger.error(f"Katalog silme hatası: {e}", exc_info=True)
        return False