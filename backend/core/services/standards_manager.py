import json
import os
import glob

class StandardsManager:
    def __init__(self):
        self.library = {}
        self.base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'data'))
        self._load_all()

    def _load_all(self):
        # Standart dosyaları dokümante edildiği gibi data/standards altında da
        # tutulabilir. Alt klasörleri taramak mevcut veri yerleşimini değiştirmez.
        json_dosyalari = glob.glob(os.path.join(self.base_path, "**", "standards_*.json"), recursive=True)
        if not json_dosyalari:
            print("⚠️ Uyarı: data klasöründe 'standards_*.json' dosyası bulunamadı.")
            return
        for dosya_yolu in json_dosyalari:
            try:
                with open(dosya_yolu, 'r', encoding='utf-8') as f:
                    veri = json.load(f)
                # README'deki tek standart nesnesini ve eski sözlük biçimini
                # birlikte destekle: {"id": "NFPA_13", ...} veya {id: veri}.
                if isinstance(veri, dict) and veri.get("id"):
                    self.library[str(veri["id"])] = veri
                elif isinstance(veri, dict):
                    self.library.update({str(k): v for k, v in veri.items() if isinstance(v, dict)})
                else:
                    raise ValueError("Standart JSON kökü nesne olmalıdır.")
                print(f"✅ Yüklendi: {os.path.basename(dosya_yolu)}")
            except Exception as e:
                print(f"⚠️ Hata: {dosya_yolu} yüklenemedi - {e}")

    def get_standards_list(self):
        return list(self.library.keys())

    def get_limit(self, standard_id, limit_key):
        try:
            limit = self.library[standard_id]["limitler"][limit_key]
            # Dokümante edilen limit biçimi {"deger": ..., "birim": ...}.
            # Eski sayısal değerleri de geriye dönük uyum için kabul et.
            return limit.get("deger") if isinstance(limit, dict) else limit
        except KeyError:
            return None

    def get_standard_info(self, standard_id):
        return self.library.get(standard_id, None)
