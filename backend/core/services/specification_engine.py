# services/specification_engine.py
import os
import re
from core.services.vectordb_manager import VectorDBManager

class SpecificationEngine:
    def __init__(self):
        self.yuklenen_metin = ""
        self.dosya_adi = ""
        self.vectordb = VectorDBManager()

    def dosya_oku(self, dosya_yolu):
        self.dosya_adi = os.path.basename(dosya_yolu)
        uzanti = os.path.splitext(dosya_yolu)[1].lower()
        metin = ""

        try:
            if uzanti == ".pdf":
                metin = self._pdf_oku(dosya_yolu)
            elif uzanti == ".docx":
                metin = self._docx_oku(dosya_yolu)
            elif uzanti == ".xlsx":
                metin = self._xlsx_oku(dosya_yolu)
            else:
                return False, "Desteklenmeyen dosya formatı. Lütfen PDF, DOCX veya XLSX yükleyin."

            self.yuklenen_metin = metin
            
            # Vektör Veritabanına Kaydet
            try:
                basarili, mesaj = self.vectordb.belge_ekle(self.dosya_adi, metin)
                if basarili:
                    return True, f"'{self.dosya_adi}' başarıyla okundu ve Harezmi MEK hafızasına (VectorDB) kaydedildi. ({len(metin)} karakter)"
                else:
                    return False, f"Vektör kayıt hatası: {mesaj}"
            except Exception as e:
                return False, f"Vektör veritabanı hatası: {str(e)}"
                
        except Exception as e:
            return False, f"Dosya okuma hatası: {str(e)}"

    def mek_ile_sorgula(self, soru):
        """Harezmi MEK yapay zekâsına gitmeden önce, bu şartname ile ilgili en alakalı parçaları getirir."""
        return self.vectordb.sorgula(soru)

    # ---------- ALTYAPI OKUYUCULAR ----------
    def _pdf_oku(self, dosya_yolu):
        metin = ""
        # 1. Dijital PDF Okuma
        try:
            import pdfplumber
            with pdfplumber.open(dosya_yolu) as pdf:
                for sayfa in pdf.pages:
                    metin += sayfa.extract_text() or ""
        except ImportError:
            pass # Kütüphane yoksa sessizce geç
        
        # 2. Eğer dijital metin yoksa (veya çok azsa), OCR ile tüm sayfaları tara
        if len(metin.strip()) < 50:
            try:
                from pdf2image import convert_from_path
                from PIL import Image
                import pytesseract
                
                # DÜZELTME: Tüm sayfaları OCR ile tara!
                images = convert_from_path(dosya_yolu)
                
                for img in images:
                    # Türkçe ve İngilizce karakter desteği
                    metin += pytesseract.image_to_string(img, lang='tur+eng') + "\n"
                    
                if len(metin.strip()) > 0:
                    print("✅ PDF metin katmanı bulunamadı, ancak OCR ile tüm sayfalar başarıyla tarandı.")
            except ImportError:
                print("⚠️ OCR kütüphaneleri yüklü değil. Taranmış PDF'ler okunamayacak.")
            except Exception as e:
                print(f"⚠️ OCR işlemi sırasında hata: {e}")
                
        return metin

    def _docx_oku(self, dosya_yolu):
        try:
            from docx import Document
            doc = Document(dosya_yolu)
            return "\n".join([para.text for para in doc.paragraphs])
        except ImportError:
            return "Hata: 'python-docx' kütüphanesi yüklü değil. Lütfen 'pip install python-docx' komutunu çalıştırın."

    def _xlsx_oku(self, dosya_yolu):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(dosya_yolu, data_only=True)
            metin = ""
            for sheet in wb.worksheets:
                for row in sheet.iter_rows(values_only=True):
                    metin += " ".join([str(cell) for cell in row if cell is not None]) + "\n"
            return metin
        except ImportError:
            return "Hata: 'openpyxl' kütüphanesi yüklü değil. Lütfen 'pip install openpyxl' komutunu çalıştırın."