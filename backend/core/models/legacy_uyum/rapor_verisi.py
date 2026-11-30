# models/rapor_verisi.py
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class KanalVeri:
    """PDF'ten çekilen kanal hesap verisi"""
    no: int
    uzunluk: float
    debi: float
    kesit: str
    hiz: float
    basinc_kaybi: float

@dataclass
class MahalIsiKaybiVeri:
    """PDF'ten çekilen ısı kaybı mahal verisi"""
    mahal_adi: str
    toplam_isi_kaybi: float
    alan: float
    hacim: float