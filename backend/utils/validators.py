from typing import Any, Optional

class Validators:
    """
    Girdi doğrulama yardımcı sınıfı.
    Tüm metodlar static'tir, doğrudan sınıf üzerinden çağrılır.
    """
    
    @staticmethod
    def float_yap(deger: Any, varsayilan: float = 0.0) -> float:
        """
        Verilen değeri float'a dönüştürür. Dönüştürülemezse varsayılan değeri döner.
        Virgülü noktaya çevirir.
        """
        if deger is None:
            return varsayilan
        if isinstance(deger, str):
            deger = deger.strip()
            if deger == "":
                return varsayilan
            deger = deger.replace(',', '.')
        try:
            return float(deger)
        except (ValueError, TypeError):
            return varsayilan
    
    @staticmethod
    def int_yap(deger: Any, varsayilan: int = 0) -> int:
        """
        Verilen değeri int'e dönüştürür. Dönüştürülemezse varsayılan değeri döner.
        """
        if deger is None:
            return varsayilan
        if isinstance(deger, str):
            deger = deger.strip()
            if deger == "":
                return varsayilan
            deger = deger.replace(',', '.')
        try:
            return int(float(deger))
        except (ValueError, TypeError):
            return varsayilan
    
    @staticmethod
    def pozitif_kontrol(deger: float, hata_mesaji: Optional[str] = None) -> Optional[str]:
        """
        Değerin pozitif olup olmadığını kontrol eder.
        Pozitif değilse hata mesajını döner, pozitifse None döner.
        """
        if deger <= 0:
            if hata_mesaji is None:
                return "Değer pozitif olmalıdır"
            return hata_mesaji
        return None
    
    @staticmethod
    def bos_mu(deger: str) -> bool:
        """String'in boş veya sadece boşluk içerip içermediğini kontrol eder."""
        return not deger or not deger.strip()