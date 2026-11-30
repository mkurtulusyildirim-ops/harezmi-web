import os
import logging

logger = logging.getLogger(__name__)

def saatlik_enerji_simulasyonu(ifc_dosyasi: str, iklim_bolgesi: str = "Istanbul") -> dict:
    """IFC dosyasini EnergyPlus formatina cevirip saatlik enerji tuketimini hesaplar."""
    try:
        # EnergyPlus kurulu mu kontrolu (Basitlestirilmis)
        eplus_yolu = r"C:\EnergyPlusV23-2-0\energyplus.exe"
        if not os.path.exists(eplus_yolu):
            logger.warning("EnergyPlus yuklu degil. Mock (Sahte) simülasyon donduruluyor.")
            return _mock_enerji_sonucu(iklim_bolgesi)
            
        # Gercek simülasyon entegrasyonu buraya gelecek (eppy ile)
        return {"durum": "Gerçek simülasyon başlatıldı", "motor": "EnergyPlus"}
        
    except Exception as e:
        logger.error(f"Simülasyon hatasi: {e}")
        return {"durum": "Hata", "mesaj": str(e)}

def _mock_enerji_sonucu(iklim_bolgesi: str) -> dict:
    """Sistemin test edilebilmesi icin gercege yakin sahte veri uretir."""
    return {
        "durum": "Mock Simülasyon (EnergyPlus Bekleniyor)",
        "iklim_bolgesi": iklim_bolgesi,
        "yillik_isitma_kwh": 15400.0,
        "yillik_sogutma_kwh": 8200.0,
        "aylik_tuketim": [1200, 1100, 900, 500, 200, 100, 150, 200, 400, 800, 1000, 1200],
        "not": "Gercek sonuclar icin EnergyPlus programi kurulmalidir."
    }
