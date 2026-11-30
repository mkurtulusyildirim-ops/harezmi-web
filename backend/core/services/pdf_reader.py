# core/services/pdf_reader.py
import re
import pdfplumber
import pandas as pd
from typing import List, Dict, Any


class PDFOkuyucu:
    def __init__(self):
        self.veri = []

    # ------------------------------------------------------------
    def raporu_oku(self, pdf_dosya_yolu: str) -> Dict[str, Any]:
        """PDF'teki tabloları çıkarır (kaynaklı PDF'ler için)."""
        tum_tablolar = []
        try:
            with pdfplumber.open(pdf_dosya_yolu) as pdf:
                for sayfa in pdf.pages:
                    tablolar = sayfa.extract_tables()
                    for tablo in tablolar:
                        if tablo:
                            tum_tablolar.append(tablo)
            return {
                "durum": "basarili",
                "tablolar": tum_tablolar,
                "sayfa_sayisi": len(pdf.pages)
            }
        except Exception as e:
            return {"durum": "hata", "hata_mesaji": str(e)}

    # ------------------------------------------------------------
    def metin_oku(self, pdf_dosya_yolu: str) -> str:
        """PDF'teki tüm metni tek bir string olarak döndürür."""
        try:
            with pdfplumber.open(pdf_dosya_yolu) as pdf:
                parcalar = []
                for sayfa in pdf.pages:
                    metin = sayfa.extract_text() or ""
                    parcalar.append(metin)
                return "\n".join(parcalar)
        except Exception as e:
            return f"HATA: {e}"

    # ------------------------------------------------------------
    def havalandirma_ozet_verisi(self, pdf_dosya_yolu: str) -> Dict[str, Any]:
        """
        Havalandırma kanal raporundan yapısal veri çıkarır.
        Rapor formatı (Harezmi Jarvis çıktısı):

            MENFEZ VE FLEKS BAĞLANTI BİLGİLERİ
            ...
            1 Tek Sıra Kanatlı Menfez 1 300x200 2.31 3.09 3.9 Ø200 ...
            2 Tek Sıra Kanatlı Menfez 1 300x200 ...
            3 Tek Sıra Kanatlı Menfez 1 300x200 ...
            4 Yok - - - - - - -

            Toplam Menfez Kaybı : 11.6 Pa
        """
        metin = self.metin_oku(pdf_dosya_yolu)

        if metin.startswith("HATA:"):
            return {"durum": "hata", "hata": metin}

        sonuc = {
            "durum": "basarili",
            "menfez_sayisi": 0,
            "menfez_tipleri": [],
            "kanal_bolum_sayisi": 0,
            "toplam_menfez_kaybi_pa": None,
            "toplam_debi_m3h": None,
            "kritik_hat_esp_pa": None,
        }

        # Menfez satırları
        menfez_satirlari = re.findall(
            r'\d+\s+Tek\s+S[ıi]ra\s+Kanatl[ıi]\s+Menfez',
            metin
        )
        sonuc["menfez_sayisi"] = len(menfez_satirlari)
        sonuc["menfez_tipleri"] = ["Tek Sıra Kanatlı Menfez"] * len(menfez_satirlari)

        # Kanal bölüm sayısı
        kanal_satirlari = re.findall(r'^\s*\d+\s+\d+\.\d+\s+\d+', metin, re.MULTILINE)
        sonuc["kanal_bolum_sayisi"] = len(kanal_satirlari)

        # Toplam Menfez Kaybı (Pa)
        m = re.search(r'Toplam\s+Menfez\s+Kayb[ıi]\s*:\s*([\d.]+)\s*Pa', metin)
        if m:
            sonuc["toplam_menfez_kaybi_pa"] = float(m.group(1))

        # Cihaz Debisi (max)
        m = re.search(r'Cihaz\s+Debisi\s*\(max\)\s*:\s*([\d.]+)\s*m³/h', metin)
        if m:
            sonuc["toplam_debi_m3h"] = float(m.group(1))

        # ESP (kritik hat + ortak ekipman)
        m = re.search(
            r'ESP\s*\(kritik\s+hat\s*\+\s*ortak\s+ekipman\)\s*:\s*([\d.]+)\s*Pa',
            metin
        )
        if m:
            sonuc["kritik_hat_esp_pa"] = float(m.group(1))

        return sonuc

    # ------------------------------------------------------------
    def isitma_ozet_verisi(self, pdf_dosya_yolu: str) -> Dict[str, Any]:
        """
        Isıtma boru çapı raporundan özet veri çıkarır.
        Rapor formatı: "N adet radyatör", "Toplam Yük: XX kW" vb.
        """
        metin = self.metin_oku(pdf_dosya_yolu)
        if metin.startswith("HATA:"):
            return {"durum": "hata", "hata": metin}

        sonuc = {
            "durum": "basarili",
            "radyator_sayisi": 0,
            "toplam_yuk_kw": None,
            "toplam_boru_uzunlugu_m": None,
        }

        # "X adet radyatör" veya "X radyatör"
        m = re.search(r'(\d+)\s+(?:adet\s+)?[Rr]adyat', metin)
        if m:
            sonuc["radyator_sayisi"] = int(m.group(1))

        # Toplam ısı yükü (kW)
        m = re.search(r'[Tt]oplam\s+[Yy][üu]k\s*:\s*([\d.]+)\s*kW', metin)
        if m:
            sonuc["toplam_yuk_kw"] = float(m.group(1))

        # Toplam boru uzunluğu (m)
        m = re.search(r'[Tt]oplam\s+[Bb]oru\s+[Uu]zunlu[ğg]u\s*:\s*([\d.]+)\s*m', metin)
        if m:
            sonuc["toplam_boru_uzunlugu_m"] = float(m.group(1))

        return sonuc

    # ------------------------------------------------------------
    def tabloyu_dataframe_cevir(self, ham_tablo: List[List]) -> pd.DataFrame:
        if not ham_tablo or len(ham_tablo) < 2:
            return pd.DataFrame()

        basliklar = ham_tablo[0]
        veriler = ham_tablo[1:]

        temiz_basliklar = []
        sayac = {}
        for b in basliklar:
            baslik = str(b).strip() if b else "Bilinmeyen"
            if baslik in sayac:
                sayac[baslik] += 1
                temiz_basliklar.append(f"{baslik}_{sayac[baslik]}")
            else:
                sayac[baslik] = 0
                temiz_basliklar.append(baslik)

        df = pd.DataFrame(veriler, columns=temiz_basliklar)
        return df