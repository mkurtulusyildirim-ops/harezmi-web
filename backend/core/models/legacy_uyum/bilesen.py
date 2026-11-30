from dataclasses import dataclass, field
from typing import List, Optional
from core.models.legacy_uyum.malzeme import Katman

@dataclass
class YapiBileseni:
    kod: str
    u_degeri: float
    aciklama: str = ""
    
@dataclass
class YuzeyAltligi:
    rsi: float
    rse: float
    aciklama: str = ""

@dataclass
class DuvarTasarimi:
    kod: str
    yuzey_altligi: YuzeyAltligi
    katmanlar: List[Katman] = field(default_factory=list)
    
    def toplam_isi_direnci(self) -> float:
        r_toplam = self.yuzey_altligi.rsi + self.yuzey_altligi.rse
        for katman in self.katmanlar:
            r_toplam += katman.isi_direnci
        return r_toplam
    
    def u_degeri_hesapla(self) -> float:
        r_toplam = self.toplam_isi_direnci()
        if r_toplam > 0:
            return 1.0 / r_toplam
        return 0.0
