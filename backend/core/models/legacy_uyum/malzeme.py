from dataclasses import dataclass
from typing import Optional

@dataclass
class Malzeme:
    sira_no: str
    aciklama: str
    lambda_degeri: float
    
    @classmethod
    def from_dataframe_row(cls, row) -> 'Malzeme':
        return cls(
            sira_no=str(row[0]),
            aciklama=str(row[1]),
            lambda_degeri=float(str(row[2]).replace(',', '.'))
        )

@dataclass
class Katman:
    malzeme: Optional[Malzeme] = None
    kalinlik_cm: float = 0.0
    
    @property
    def isi_direnci(self) -> float:
        if self.malzeme and self.kalinlik_cm > 0:
            return (self.kalinlik_cm / 100.0) / self.malzeme.lambda_degeri
        return 0.0