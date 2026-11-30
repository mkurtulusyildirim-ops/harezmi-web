# -*- coding: utf-8 -*-
"""Harezmi Jarvis - Referans Veri Deposu"""

import json
import sys
from typing import Any, Dict, List, Optional

try:
    from utils.logger import get_logger
    logger = get_logger("ReferenceRepository")
except ImportError:
    import logging
    logger = logging.getLogger("ReferenceRepository")

try:
    from config import Config
except ImportError:
    Config = None


class ReferenceRepository:
    """Tum referans verileri tek cati altinda toplayan depo."""

    _cache: Dict[str, Any] = {}
    _cache_dolu: bool = False

    def __init__(self, force_reload=False):
        if force_reload:
            self._cache.clear()
            self._cache_dolu = False
        if not self._cache_dolu:
            self._yukle()

    def _yukle(self):
        logger.info("Referans verileri yukleniyor...")
        self._cache["u_referans"] = self._yukle_kaynak(
            "u_referans.json", "u_referans",
            ["_MALZEME_VERITABANI", "BILESEN_TIPLERI"]
        )
        self._cache["ashrae"] = self._yukle_kaynak(
            "ashrae_veritabani.json", "ashrae_veritabani", ["CAM_TIPLERI"]
        )
        self._cache["havalandirma"] = self._yukle_kaynak(
            "havalandirma_veritabani.json", "havalandirma_veritabani", ["MAHAL_HAVALANDIRMA"]
        )
        self._cache["sehir"] = self._yukle_sehir_verisi()
        self._cache_dolu = True
        logger.info(f"Referans verileri yuklendi: {list(self._cache.keys())}")

    def _yukle_kaynak(self, json_adi, modul_adi, zorunlu=None):
        if Config and Config.REFERENCES_DIR.exists():
            json_yol = Config.REFERENCES_DIR / json_adi
            if json_yol.exists():
                try:
                    with open(json_yol, "r", encoding="utf-8") as f:
                        veri = json.load(f)
                    if zorunlu:
                        eksik = [k for k in zorunlu if k not in veri]
                        if not eksik:
                            return veri
                    else:
                        return veri
                except Exception:
                    pass
        try:
            modul = self._modul_import_et(modul_adi)
            return {k: v for k, v in vars(modul).items() if not k.startswith("__") and not callable(v)}
        except ImportError as e:
            logger.error(f"{modul_adi} bulunamadi: {e}")
            return {}

    def _modul_import_et(self, modul_adi):
        if Config and str(Config.PROJE_KOK) not in sys.path:
            sys.path.insert(0, str(Config.PROJE_KOK))
        import importlib
        for yol in [modul_adi, f"data.{modul_adi}", f"data.references.{modul_adi}"]:
            try:
                return importlib.import_module(yol)
            except ImportError:
                continue
        raise ImportError(f"{modul_adi} bulunamadi")

    def _yukle_sehir_verisi(self):
        u_ref = self._cache.get("u_referans", {})
        if "_SEHIR_VERITABANI" in u_ref and u_ref["_SEHIR_VERITABANI"]:
            return u_ref["_SEHIR_VERITABANI"]
        if Config:
            json_yol = Config.REFERENCES_DIR / "sehir_veritabani.json"
            if json_yol.exists():
                try:
                    with open(json_yol, "r", encoding="utf-8") as f:
                        return json.load(f)
                except Exception:
                    pass
        try:
            modul = self._modul_import_et("city_db")
            if hasattr(modul, "CityDatabase"):
                db = modul.CityDatabase()
                return {s: db.get_city_data(s) for s in db.get_cities()}
        except Exception:
            pass
        logger.warning("Sehir verisi yuklenemedi.")
        return {}

    @property
    def malzeme_veritabani(self):
        return self._cache.get("u_referans", {}).get("_MALZEME_VERITABANI", {})

    def malzeme_listesi(self):
        return list(self.malzeme_veritabani.keys())

    def malzeme_ara(self, kod):
        veri = self.malzeme_veritabani.get(kod)
        if not veri:
            return None
        if isinstance(veri, dict):
            return {"kod": kod, "ad": veri.get("ad", ""), "lambda": veri.get("lambda", 0.0),
                    "mu": veri.get("mu", 15), "c": veri.get("c", 1000)}
        if isinstance(veri, (list, tuple)):
            return {"kod": kod,
                    "ad": veri[0] if len(veri) > 0 else "",
                    "lambda": veri[1] if len(veri) > 1 else 0.0,
                    "mu": veri[2] if len(veri) > 2 else 15,
                    "c": veri[3] if len(veri) > 3 else 1000}
        return None

    @property
    def bilesen_tipleri(self):
        return self._cache.get("u_referans", {}).get("BILESEN_TIPLERI", {})

    def bilesen_tipi_ara(self, tip_adi):
        veri = self.bilesen_tipleri.get(tip_adi)
        if not veri:
            return None
        if isinstance(veri, (list, tuple)) and len(veri) >= 2:
            return {"rsi": float(veri[0]), "rse": float(veri[1])}
        return None

    @property
    def sehir_veritabani(self):
        return self._cache.get("sehir", {})

    def sehir_listesi(self):
        return sorted(list(self.sehir_veritabani.keys()))

    def sehir_getir(self, sehir_adi):
        return self.sehir_veritabani.get(sehir_adi.strip().upper())

    def sehir_td_getir(self, sehir_adi):
        v = self.sehir_getir(sehir_adi)
        if not v:
            return -3.0
        return float(v.get("td", v.get("Kis_KT", -3.0)))

    def sehir_bolge_getir(self, sehir_adi):
        v = self.sehir_getir(sehir_adi)
        if not v:
            return 2
        try:
            return int(v.get("bolge", 2))
        except Exception:
            return 2

    def ts825_limit(self, bolge, tip="duvar"):
        limitler = self._cache.get("u_referans", {}).get("TS825_LIMITLER", {})
        if isinstance(limitler, dict):
            bd = limitler.get(bolge, limitler.get(str(bolge), {}))
            if isinstance(bd, dict):
                return float(bd.get(tip, 0.70))
        return 0.70

    def cam_tipleri_listesi(self):
        return list(self._cache.get("ashrae", {}).get("CAM_TIPLERI", {}).keys())

    def cam_tipi_ara(self, cam_adi):
        return self._cache.get("ashrae", {}).get("CAM_TIPLERI", {}).get(cam_adi)

    def mahal_havalandirma_listesi(self):
        return list(self._cache.get("havalandirma", {}).get("MAHAL_HAVALANDIRMA", {}).keys())

    def mahal_havalandirma_ara(self, mahal_tipi):
        return self._cache.get("havalandirma", {}).get("MAHAL_HAVALANDIRMA", {}).get(mahal_tipi)

    def cache_temizle(self):
        self._cache.clear()
        self._cache_dolu = False

    def istatistik(self):
        return {
            "malzeme_sayisi": len(self.malzeme_listesi()),
            "bilesen_tipi_sayisi": len(self.bilesen_tipleri),
            "sehir_sayisi": len(self.sehir_listesi()),
            "cam_tipi_sayisi": len(self.cam_tipleri_listesi()),
            "mahal_havalandirma_sayisi": len(self.mahal_havalandirma_listesi()),
        }
