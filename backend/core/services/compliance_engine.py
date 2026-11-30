from core.services.standards_manager import StandardsManager

class ComplianceEngine:
    def __init__(self):
        self.standards_manager = StandardsManager()

    def degerlendir(self, standard_id, limit_key, mevcut_deger, birim=""):
        limit = self.standards_manager.get_limit(standard_id, limit_key)
        if limit is None:
            return "HATA", f"{standard_id} standardındaki '{limit_key}' limiti bulunamadı."
        try:
            mevcut_deger_float = float(mevcut_deger)
        except (ValueError, TypeError):
            return "HATA", "Geçersiz sayısal değer."

        if "max_" in limit_key:
            if mevcut_deger_float > limit:
                return "STANDART_DIŞI", f"⚠️ Standart dışı! Maksimum {limit} {birim} olmalı, ancak {mevcut_deger_float} {birim} ölçüldü."
            elif mevcut_deger_float > (limit * 0.9):
                return "UYARI", f"⚠️ Sınırda! Maks. {limit} {birim} (Mevcut: {mevcut_deger_float} {birim})"
            else:
                return "UYGUN", f"✅ Uygun. (Limit: {limit} {birim})"
        elif "min_" in limit_key:
            if mevcut_deger_float < limit:
                return "STANDART_DIŞI", f"⚠️ Standart dışı! Minimum {limit} {birim} olmalı, ancak {mevcut_deger_float} {birim} ölçüldü."
            else:
                return "UYGUN", f"✅ Uygun. (Limit: {limit} {birim})"
        return "UYARI", f"Karşılaştırma formatı tanımsız."