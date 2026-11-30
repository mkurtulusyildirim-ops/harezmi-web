import json
import os
from typing import Dict, Any
from config import Config

class HafizaYoneticisi:
    """JSON tabanlı bileşen hafıza yönetimi (yapı elemanları + saydamlar + detaylar)"""

    def __init__(self):
        self.dosya_yolu = Config.HAFIZA_DOSYASI

    def yukle(self) -> Dict[str, Any]:
        if os.path.exists(self.dosya_yolu):
            try:
                with open(self.dosya_yolu, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # Eski formatları yeni yapıya dönüştür
                if "bilesenler" not in data:
                    data = {
                        "bilesenler": data if isinstance(data, dict) else {},
                        "saydamlar": {},
                        "detaylar": {}
                    }
                if "detaylar" not in data:
                    data["detaylar"] = {}
                return data
            except:
                pass
        return {"bilesenler": {}, "saydamlar": {}, "detaylar": {}}

    def kaydet(self, bilesenler: dict, saydamlar: dict = None, detaylar: dict = None) -> bool:
        data = self.yukle()
        data["bilesenler"] = bilesenler
        if saydamlar is not None:
            data["saydamlar"] = saydamlar
        if detaylar is not None:
            data["detaylar"] = detaylar
        try:
            with open(self.dosya_yolu, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            return True
        except Exception as e:
            print(f"Hata: {e}")
            return False

    def bilesen_ekle(self, kod: str, u_degeri: float, detay: dict = None) -> bool:
        data = self.yukle()
        data["bilesenler"][kod] = round(u_degeri, 4)
        if detay is not None:
            if "detaylar" not in data:
                data["detaylar"] = {}
            data["detaylar"][kod] = detay
        return self.kaydet(data["bilesenler"], data.get("saydamlar", {}), data.get("detaylar", {}))

    def saydam_ekle(self, kod: str, u_degeri: float) -> bool:
        data = self.yukle()
        if "saydamlar" not in data:
            data["saydamlar"] = {}
        data["saydamlar"][kod] = round(u_degeri, 4)
        return self.kaydet(data["bilesenler"], data["saydamlar"], data.get("detaylar", {}))

    def bilesen_sil(self, kod: str) -> bool:
        data = self.yukle()
        if kod in data["bilesenler"]:
            del data["bilesenler"][kod]
        if kod in data["detaylar"]:
            del data["detaylar"][kod]
        return self.kaydet(data["bilesenler"], data["saydamlar"], data["detaylar"])

    def saydam_sil(self, kod: str) -> bool:
        data = self.yukle()
        if "saydamlar" in data and kod in data["saydamlar"]:
            del data["saydamlar"][kod]
            return self.kaydet(data["bilesenler"], data["saydamlar"], data.get("detaylar", {}))
        return False

    def bilesen_ara(self, kod: str) -> float:
        data = self.yukle()
        return data["bilesenler"].get(kod, None)

    def saydam_ara(self, kod: str) -> float:
        data = self.yukle()
        return data.get("saydamlar", {}).get(kod, None)

    def bilesen_detay_kaydet(self, kod: str, detay: dict) -> bool:
        data = self.yukle()
        if "detaylar" not in data:
            data["detaylar"] = {}
        data["detaylar"][kod] = detay
        return self.kaydet(data["bilesenler"], data.get("saydamlar", {}), data["detaylar"])

    def bilesen_detay_sil(self, kod: str) -> bool:
        data = self.yukle()
        if kod in data["detaylar"]:
            del data["detaylar"][kod]
        if kod in data["bilesenler"]:
            del data["bilesenler"][kod]
        return self.kaydet(data["bilesenler"], data["saydamlar"], data["detaylar"])

    @property
    def tum_bilesenler(self) -> dict:
        return self.yukle()["bilesenler"]

    @property
    def tum_saydamlar(self) -> dict:
        return self.yukle().get("saydamlar", {})

    @property
    def tum_detaylar(self) -> dict:
        return self.yukle().get("detaylar", {})