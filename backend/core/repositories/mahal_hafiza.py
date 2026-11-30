import json
import os
from typing import Dict, Any

class MahalHafiza:
    def __init__(self, dosya_adi="mahal_hafizasi.json"):
        self.dosya_yolu = os.path.join(os.path.dirname(__file__), "..", dosya_adi)

    def kaydet(self, mahal_adi: str, veri: Dict[str, Any]) -> bool:
        tum_mahaller = self.yukle()
        tum_mahaller[mahal_adi] = veri
        try:
            with open(self.dosya_yolu, "w", encoding="utf-8") as f:
                json.dump(tum_mahaller, f, ensure_ascii=False, indent=4)
            return True
        except Exception as e:
            print(f"Mahal kaydetme hatası: {e}")
            return False

    def yukle(self) -> Dict[str, Any]:
        if os.path.exists(self.dosya_yolu):
            try:
                with open(self.dosya_yolu, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                pass
        return {}

    def mahal_yukle(self, mahal_adi: str) -> Dict[str, Any]:
        tum = self.yukle()
        return tum.get(mahal_adi, {})

    def sil(self, mahal_adi: str) -> bool:
        tum = self.yukle()
        if mahal_adi in tum:
            del tum[mahal_adi]
            try:
                with open(self.dosya_yolu, "w", encoding="utf-8") as f:
                    json.dump(tum, f, ensure_ascii=False, indent=4)
                return True
            except Exception as e:
                print(f"Mahal silme hatası: {e}")
        return False