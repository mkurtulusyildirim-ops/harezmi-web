# core/models/bom.py
"""
BOM (Bill of Materials) veri modeli.

BOMKalemi: tek bir malzeme satırı (kategori, açıklama, birim, miktar, fiyat).
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class BOMKalemi:
    kategori: str          # "Kanal", "Fitting", "Menfez", "Fleks", "Cihaz"
    aciklama: str          # "Galvaniz Dikdörtgen Kanal 500×300 (0.8mm)"
    birim: str             # "m²", "adet", "m"
    miktar: float = 0.0
    birim_fiyat: float = 0.0
    toplam: float = 0.0    # miktar × birim_fiyat

    # Opsiyonel ek bilgi
    not_: str = ""

    def __post_init__(self):
        if self.toplam == 0.0 and self.birim_fiyat > 0:
            self.toplam = self.miktar * self.birim_fiyat

    def to_row(self) -> list:
        """CSV/Excel satırı."""
        return [
            self.kategori,
            self.aciklama,
            self.birim,
            round(self.miktar, 3),
            round(self.birim_fiyat, 2),
            round(self.toplam, 2),
        ]

    @staticmethod
    def header_row() -> list:
        return ["Kategori", "Açıklama", "Birim", "Miktar", "Birim Fiyat (TL)", "Toplam (TL)"]


@dataclass
class BOMListesi:
    """BOM kalemleri + meta."""
    kalemler: List[BOMKalemi] = field(default_factory=list)
    proje_adi: str = ""
    malzeme: str = ""
    tarih: str = ""

    def toplam_tutar(self) -> float:
        return sum(k.toplam for k in self.kalemler)

    def kategori_toplam(self, kategori: str) -> float:
        return sum(k.toplam for k in self.kalemler if k.kategori == kategori)

    def __len__(self):
        return len(self.kalemler)

    def __iter__(self):
        return iter(self.kalemler)