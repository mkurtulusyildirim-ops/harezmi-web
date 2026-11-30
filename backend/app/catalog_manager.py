"""Proje bazlı menfez kataloğu.

Masaüstündeki ``katalog_import`` / ``katalog_kalicilik`` modüllerinin web
karşılığıdır. Kullanıcı kataloğu global JSON dosyasına değil, aktif
projenin verisine yazılır; böylece hesaplar proje bazında yalıtılmış kalır.
"""
from __future__ import annotations

import copy
import os
import tempfile
from contextlib import contextmanager
from typing import Any

ANAHTAR = "menfez_katalogu"


def proje_katalogu(proje: dict) -> dict:
    data = proje.get("data", {}) or {}
    katalog = data.get(ANAHTAR) or {}
    return katalog if isinstance(katalog, dict) else {}


def standart_firmalar() -> list[str]:
    from data.references.menfez_katalog import MENFEZ_KATALOG

    return sorted(MENFEZ_KATALOG.keys())


def firmalar(proje: dict | None = None) -> list[str]:
    from data.references.menfez_katalog import MENFEZ_KATALOG

    isimler = set(MENFEZ_KATALOG.keys())
    if proje:
        isimler.update(proje_katalogu(proje).keys())
    return sorted(isimler)


def ozet(katalog: dict) -> dict:
    firmalar_ = []
    urun_sayisi = 0
    for firma, tipler in sorted(katalog.items()):
        tip_sayisi = 0
        for urunler in (tipler or {}).values():
            tip_sayisi += len(urunler or [])
        urun_sayisi += tip_sayisi
        firmalar_.append({"firma": firma, "tip_sayisi": len(tipler or {}), "urun_sayisi": tip_sayisi})
    return {"firma_sayisi": len(firmalar_), "urun_sayisi": urun_sayisi, "firmalar": firmalar_}


def birlestir(hedef: dict, urunler: list[dict]) -> tuple[int, int]:
    """Okunan ürünleri katalog sözlüğüne ekler/günceller."""
    eklenen = guncellenen = 0
    for item in urunler:
        firma = str(item.get("firma", "")).strip()
        tip = str(item.get("tip", "")).strip()
        urun = item.get("urun") or {}
        if not firma or not tip or not urun.get("kod"):
            continue
        hedef.setdefault(firma, {}).setdefault(tip, [])
        mevcut = next((u for u in hedef[firma][tip] if u.get("kod") == urun["kod"]), None)
        if mevcut:
            mevcut.update(urun)
            guncellenen += 1
        else:
            hedef[firma][tip].append(urun)
            eklenen += 1
    return eklenen, guncellenen


def ice_aktar(proje: dict, icerik: bytes, dosya_adi: str) -> dict:
    """Excel/CSV içeriğini proje kataloğuna aktarır (kalıcı yazma çağıranda)."""
    from core.engines.katalog_import import excel_oku

    uzanti = os.path.splitext(dosya_adi or "")[1].lower()
    if uzanti not in (".xlsx", ".xlsm", ".csv"):
        raise ValueError("Yalnızca .xlsx, .xlsm veya .csv katalog dosyası yükleyin.")
    gecici = tempfile.NamedTemporaryFile(delete=False, suffix=uzanti)
    try:
        gecici.write(icerik)
        gecici.close()
        urunler, hatalar = excel_oku(gecici.name)
    finally:
        try:
            os.unlink(gecici.name)
        except OSError:
            pass
    if not urunler and hatalar:
        raise ValueError("Katalog okunamadı: " + "; ".join(hatalar[:5]))
    katalog = copy.deepcopy(proje_katalogu(proje))
    eklenen, guncellenen = birlestir(katalog, urunler)
    return {
        "katalog": katalog,
        "eklenen": eklenen,
        "guncellenen": guncellenen,
        "okunan": len(urunler),
        "hatalar": hatalar[:200],
        "ozet": ozet(katalog),
    }


@contextmanager
def motora_uygula(proje: dict | None):
    """Use an isolated per-context catalogue; never mutate global product data."""
    from data.references import menfez_katalog as referans
    catalogue=copy.deepcopy(referans.MENFEZ_KATALOG)
    birlestir(catalogue,[{'firma':firma,'tip':tip,'urun':urun}
        for firma,tipler in proje_katalogu(proje or {}).items()
        for tip,urunler in (tipler or {}).items() for urun in (urunler or [])])
    token=referans.PROJE_KATALOGU.set(catalogue)
    try:yield
    finally:referans.PROJE_KATALOGU.reset(token)
