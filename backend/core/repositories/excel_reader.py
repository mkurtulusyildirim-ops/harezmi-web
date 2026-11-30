import pandas as pd
import os
from typing import Dict, Optional, Tuple
from config import Config

class ExcelReader:
    """Excel veri okuma ve yönetme servisi"""
    
    def __init__(self):
        self.df_malzeme = None
        self.df_sehir = None
        self.df_sizdirganlik = None
        self.df_bina_durum = None
        self.df_em_faktor = None
        self.df_isletme = None       # Sayfa_C
        
    def excel_yukle(self) -> bool:
        if not os.path.exists(Config.EXCEL_YOLU):
            return False
            
        try:
            xl = pd.ExcelFile(Config.EXCEL_YOLU)
            
            if "sayfa_A" in xl.sheet_names:
                df_a = xl.parse("sayfa_A", header=0)
                self.df_malzeme = df_a.dropna(subset=[df_a.columns[0], df_a.columns[1], df_a.columns[2]])
            
            if "Sayfa_B" in xl.sheet_names:
                self.df_sehir = xl.parse("Sayfa_B", header=0)
            
            if "Sayfa_C" in xl.sheet_names:
                self.df_isletme = xl.parse("Sayfa_C", header=0)
            
            if "Sayfa_D" in xl.sheet_names:
                self.df_sizdirganlik = xl.parse("Sayfa_D", header=0)
            
            if "Sayfa_E" in xl.sheet_names:
                self.df_bina_durum = xl.parse("Sayfa_E", header=0)
            
            if "Sayfa_G" in xl.sheet_names:
                self.df_em_faktor = xl.parse("Sayfa_G", header=0)
                
            return True
            
        except Exception as e:
            print(f"Excel yükleme hatası: {e}")
            return False
    
    def malzeme_bul(self, sira_no: str) -> Optional[Dict]:
        if self.df_malzeme is None:
            return None
        res = self.df_malzeme[self.df_malzeme.iloc[:, 0].astype(str) == sira_no]
        if not res.empty:
            return {
                'aciklama': str(res.iloc[0, 1]),
                'lambda': float(str(res.iloc[0, 2]).replace(',', '.'))
            }
        return None
    
    def sehir_bilgisi_al(self, sehir_adi: str) -> Optional[Tuple[float, str]]:
        if self.df_sehir is None:
            return None
        res = self.df_sehir[self.df_sehir.iloc[:, 0].astype(str) == sehir_adi]
        if not res.empty:
            td = float(str(res.iloc[0, 1]).replace(',', '.'))
            ruzgar = str(res.iloc[0, 2])
            return (td, ruzgar)
        return None
    
    def sizdirganlik_katsayisi_al(self, pencere_tipi: str) -> float:
        if self.df_sizdirganlik is None:
            return 2.0
        res = self.df_sizdirganlik[self.df_sizdirganlik.iloc[:, 0].astype(str) == pencere_tipi]
        if not res.empty:
            return float(str(res.iloc[0, 1]).replace(',', '.'))
        return 2.0
    
    def bina_cevre_katsayisi_al(self, bina_durum: str) -> float:
        if self.df_bina_durum is None:
            return 0.9
        res = self.df_bina_durum[self.df_bina_durum.iloc[:, 0].astype(str) == bina_durum]
        if not res.empty:
            return float(str(res.iloc[0, 1]).replace(',', '.'))
        return 0.9
    
    @property
    def malzeme_nolari(self) -> list:
        if self.df_malzeme is not None:
            return self.df_malzeme.iloc[:, 0].astype(str).tolist()
        return []
    
    @property
    def sehir_listesi(self) -> list:
        if self.df_sehir is not None:
            return [str(val).strip() for val in self.df_sehir.iloc[:, 0].tolist() 
                   if str(val).strip() != "nan"]
        return []
    
    @property
    def em_listesi(self) -> list:
        if self.df_em_faktor is not None:
            return self.df_em_faktor.iloc[:, 0].dropna().astype(str).tolist()
        return []
    
    def em_katsayisi_al(self, em_secim: str) -> float:
        if self.df_em_faktor is not None:
            res = self.df_em_faktor[self.df_em_faktor.iloc[:, 0].astype(str) == em_secim]
            if not res.empty:
                deger = str(res.iloc[0, 1]).replace(',', '.')
                try:
                    return float(deger)
                except ValueError:
                    return 1.0
        return 1.0
    
    def isletme_katsayisi_B17_al(self, isletme_id: int) -> float:
        """Sayfa_C'den işletme türüne göre B17 katsayısını döndürür"""
        if self.df_isletme is not None:
            res = self.df_isletme[self.df_isletme.iloc[:, 0].astype(int) == isletme_id]
            if not res.empty:
                return float(str(res.iloc[0, 1]).replace(',', '.'))
        return 7.0
    
    def zd_orani_tablosu_al(self, isletme_id: int, d_degeri: float) -> float:
        """Sayfa_C'den D değerine göre ZD oranını döndürür"""
        if self.df_isletme is not None:
            satir = self.df_isletme[self.df_isletme.iloc[:, 0].astype(int) == isletme_id]
            if not satir.empty:
                if d_degeri <= 0.34:
                    return float(str(satir.iloc[0, 1]).replace(',', '.'))
                elif d_degeri <= 0.80:
                    return float(str(satir.iloc[0, 2]).replace(',', '.'))
                elif d_degeri <= 1.73:
                    return float(str(satir.iloc[0, 3]).replace(',', '.'))
                else:
                    return float(str(satir.iloc[0, 4]).replace(',', '.'))
        return 7.0