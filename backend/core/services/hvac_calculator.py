from core.services.standards_manager import StandardsManager
from core.services.compliance_engine import ComplianceEngine

class HVACCalculator:
    def __init__(self):
        self.standards_manager = StandardsManager()
        self.compliance_engine = ComplianceEngine()

    def as_hrae_62_1_taze_hava_hesapla(self, mahal_tipi, kisi_sayisi, alan_m2):
        tablo = self.standards_manager.library.get("ASHRAE_62_1", {}).get("tablolar", {}).get("Rp_ve_Ra_degerleri", {})
        if not tablo:
            raise RuntimeError("ASHRAE 62.1 Rp/Ra tablosu yüklenmemiş; varsayılan ofis katsayısı kullanılmadı.")
        degerler = tablo.get(mahal_tipi)
        if not degerler:
            raise ValueError(f"ASHRAE 62.1 tablosunda mahal türü bulunamadı: {mahal_tipi}")
        Rp, Ra = degerler["Rp"], degerler["Ra"]
        return round((Rp * kisi_sayisi) + (Ra * alan_m2), 2)
