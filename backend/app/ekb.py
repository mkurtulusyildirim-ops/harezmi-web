"""TS 825 enerji kimlik belgesi (EKB) köprüsü.

Masaüstü ``EnerjiSimulasyonuEngine`` motorunu proje künyesi ve aktif
projenin U kütüphanesiyle besler. Böylece web arayüzü, boş bir
``bilesen_u_map`` ile yaklaşık sonuç üretmez; gerçekten kaydedilmiş
bileşen U değerlerini kullanır.
"""
from __future__ import annotations

import math
from typing import Any

# Bileşen tipi metninde aranan anahtarlar -> motorun beklediği kodlar
_KATEGORILER = {
    "duvar": ("duvar",),
    "pencere": ("pencere", "kapı", "kapi", "cam", "doğrama", "dograma"),
    "cati": ("çatı", "cati", "çati", "teras"),
    "taban": ("taban", "döşeme", "doseme", "zemine", "zemin"),
}
_MOTOR_KODLARI = {
    "duvar": ("DD1", "DUVAR"),
    "pencere": ("CP1", "PENCERE"),
    "cati": ("CT1", "CATI", "ÇATI"),
    "taban": ("TB1", "TABAN"),
}


def _sayi(deger: Any, varsayilan: float) -> float:
    try:
        sonuc = float(str(deger).replace(",", "."))
    except (TypeError, ValueError):
        return varsayilan
    return sonuc if math.isfinite(sonuc) and sonuc > 0 else varsayilan


def bilesen_u_degeri(bilesen: Any) -> float | None:
    """U kütüphanesindeki bir kaydın U değerini güvenli biçimde okur."""
    if isinstance(bilesen, dict):
        for anahtar in ("u_val", "u", "U", "u_w_m2k"):
            if anahtar in bilesen:
                try:
                    deger = float(bilesen[anahtar])
                except (TypeError, ValueError):
                    continue
                if math.isfinite(deger) and deger > 0:
                    return deger
        return None
    try:
        deger = float(bilesen)
    except (TypeError, ValueError):
        return None
    return deger if math.isfinite(deger) and deger > 0 else None


def bilesen_u_map(kutuphane: dict | None) -> tuple[dict[str, float], list[str]]:
    """Proje U kütüphanesini motorun beklediği koda eşler.

    Önce kayıtlı kodlar aynen aktarılır (``DD1``, ``CP1`` ...). Kodlar
    kullanıcı tanımlıysa ``bilesen_tipi`` metnine göre ortalama U değeri
    standart motor kodlarına yazılır. Eksik kategoriler varsayılan
    değerlerle hesaplanır ve çağırana bildirilir.
    """
    kutuphane = kutuphane or {}
    eslesme: dict[str, float] = {}
    gruplar: dict[str, list[float]] = {anahtar: [] for anahtar in _KATEGORILER}
    for kod, bilesen in (kutuphane.get("bilesenler") or {}).items():
        u = bilesen_u_degeri(bilesen)
        if u is None:
            continue
        eslesme[str(kod)] = u
        tip = str(bilesen.get("bilesen_tipi", "")) if isinstance(bilesen, dict) else ""
        tip = tip.casefold()
        for kategori, kelimeler in _KATEGORILER.items():
            if any(kelime in tip for kelime in kelimeler):
                gruplar[kategori].append(u)
                break
    for kategori, degerler in gruplar.items():
        if not degerler:
            continue
        ortalama = sum(degerler) / len(degerler)
        for kod in _MOTOR_KODLARI[kategori]:
            eslesme.setdefault(kod, round(ortalama, 4))
    # Saydam (kapı/pencere) U değerleri ayrı sözlükte tutulur.
    saydamlar = kutuphane.get("saydamlar") or {}
    if "CP1" not in eslesme:
        pencere_degerleri = []
        for kod, deger in saydamlar.items():
            u = bilesen_u_degeri(deger)
            if u is None:
                continue
            if str(kod) in _MOTOR_KODLARI["pencere"]:
                eslesme[str(kod)] = u
            else:
                pencere_degerleri.append(u)
        if pencere_degerleri:
            eslesme["CP1"] = round(sum(pencere_degerleri) / len(pencere_degerleri), 4)

    eksikler = [
        kategori for kategori, degerler in gruplar.items()
        if not degerler and not any(kod in eslesme for kod in _MOTOR_KODLARI[kategori])
    ]
    if "CP1" not in eslesme and not saydamlar:
        eksikler.append("pencere")
    return eslesme, eksikler


def proje_geometrisi(kunye: dict | None) -> dict[str, float]:
    """Künyedeki alan/kat/yükseklik bilgisinden motor geometrisini üretir."""
    kunye = kunye or {}
    kat = max(1, int(_sayi(kunye.get("kat_sayisi"), 3)))
    yukseklik = _sayi(kunye.get("bina_yuksekligi_m"), kat * 3.0)
    toplam_alan = _sayi(kunye.get("toplam_alan_m2"), 1000.0)
    taban_alani = toplam_alan / kat
    # Motor tabanı genişlik * (genişlik * 0.8) olarak kurar.
    genislik = math.sqrt(max(taban_alani, 1.0) / 0.8)
    return {"genislik": round(genislik, 3), "yukseklik": round(yukseklik, 3)}


def hesapla(proje: dict, override: dict | None = None) -> dict:
    """Aktif proje için EKB ve yıllık enerji ihtiyacını hesaplar."""
    from core.services.enerji_simulasyonu_engine import EnerjiSimulasyonuEngine

    override = override or {}
    data = proje.get("data", {}) or {}
    kunye = dict(data.get("kunye", {}) or {})
    geometri = proje_geometrisi(kunye)
    u_map, eksikler = bilesen_u_map(data.get("u_kutuphane") or {})
    if isinstance(override.get("bilesen_u_map"), dict):
        for kod, deger in override["bilesen_u_map"].items():
            u = bilesen_u_degeri(deger)
            if u is not None:
                u_map[str(kod)] = u
    proje_veri = {
        "genislik": override.get("genislik", geometri["genislik"]),
        "yukseklik": override.get("yukseklik", geometri["yukseklik"]),
        "sehir": override.get("sehir") or kunye.get("sehir") or "İSTANBUL",
        "bina_tipi": kunye.get("bina_tipi", ""),
    }
    sonuc = EnerjiSimulasyonuEngine.hesapla_ekb_ve_enerji(proje_veri, u_map)
    return {
        "sonuc": sonuc,
        "girdi": proje_veri,
        "u_map": u_map,
        "eksik_bilesenler": eksikler,
        "kaynak": {
            "proje": proje.get("name", ""),
            "u_kutuphanesi": "proje" if u_map else "varsayılan",
            "kunye": {k: kunye.get(k) for k in ("sehir", "bina_tipi", "toplam_alan_m2", "kat_sayisi", "bina_yuksekligi_m")},
        },
        "not": "TS 825 yaklaşık yıllık enerji ihtiyacıdır; saatlik bina simülasyonu değildir.",
    }
