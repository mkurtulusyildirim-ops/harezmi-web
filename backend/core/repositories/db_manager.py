# services/db_manager.py
import sqlite3
import os
import logging
from datetime import datetime
from contextlib import contextmanager, closing
from typing import Dict, List, Any, Optional, Tuple
from config import Config

logger = logging.getLogger(__name__)

class DBManager:
    """
    Emlak Konut ve Bakanlık Kurumsal Denetim Şartnamelerine %100 Uyumlu,
    Müellif İzlenebilirlik ve Sürüm Kontrolü Destekli Veri Tabanı Yöneticisi.
    """
    def __init__(self):
        # Eğer Config içinde DB_PATH yoksa güvenli bir varsayılan patika atar
        self.db_path = getattr(Config, 'DB_PATH', 'data/jarvis_mekanik.db')
        self._ensure_db()

    @contextmanager
    def safe_connection(self):
        """Bağlantı sızıntılarını ve kilitlenmeleri (Database Locked) önleyen Context Manager."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Verilere ismen (sözlük gibi) erişim sağlar
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Veri tabanı işlem hatası (Rollback yapıldı): {e}")
            raise e
        finally:
            conn.close()

    def _ensure_db(self) -> None:
        """Tabloları kurumsal denetim parametreleri (Zaman damgası, revizyon, müellif) ile oluşturur."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        # `with sqlite3.connect(...)` yalnızca commit/rollback yapar; bağlantıyı
        # kapatmaz. `closing` ile dosya tanıtıcısı deterministik olarak bırakılır.
        with closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            
            # 1. Yapısal Bileşenler Tablosu (U Değerleri)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bilesenler (
                    kod TEXT PRIMARY KEY,
                    u_degeri REAL,
                    aciklama TEXT
                )
            ''')
            
            # 2. Saydam Bileşenler Tablosu (Pencereler/Camlar)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS saydamlar (
                    kod TEXT PRIMARY KEY,
                    u_degeri REAL,
                    aciklama TEXT
                )
            ''')
            
            # 3. Projeler Tablosu (Kurumsal İzlenebilirlik ve Revizyon Eklenmiş)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS projeler (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    adi TEXT UNIQUE,
                    mueallif_kullanici TEXT,
                    firma_adi TEXT,
                    revizyon_no INTEGER DEFAULT 0,
                    olusturma_tarihi TEXT,
                    son_guncelleme TEXT,
                    veri_json TEXT,
                    FOREIGN KEY(mueallif_kullanici) REFERENCES kullanicilar(kullanici_adi)
                )
            ''')
            
            # 4. Mahaller Tablosu (Proje İlişkisi kurulmuş yapı)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS mahaller (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    proje_adi TEXT,
                    mahal_no TEXT,
                    adi TEXT,
                    veri_json TEXT,
                    UNIQUE(proje_adi, mahal_no),
                    FOREIGN KEY(proje_adi) REFERENCES projeler(adi) ON DELETE CASCADE
                )
            ''')
            
            # 5. Kullanıcılar ve Denetim Yetki Rolleri Tablosu
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS kullanicilar (
                    kullanici_adi TEXT PRIMARY KEY,
                    sifre_hash TEXT,
                    rol TEXT,
                    firma TEXT,
                    hesap_yapan TEXT,
                    aktif_proje TEXT
                )
            ''')
            conn.commit()

    def get_connection(self):
        """Eski kodların (main.py vb.) kırılmaması için geriye dönük uyumluluk desteği."""
        return sqlite3.connect(self.db_path)

    # ==========================================
    # PROJE YÖNETİMİ MODÜLÜ (RESMİ KURUM FORMATI)
    # ==========================================
    def proje_kaydet(self, adi: str, mueallif: str = "", firma: str = "", veri_json: str = "{}") -> None:
        """Proje verilerini sürüm ve zaman damgası takibi ile güvenli kaydeder."""
        su_an = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            # Mevcut revizyon numarasını kontrol et
            cursor.execute("SELECT revizyon_no FROM projeler WHERE adi=?", (adi,))
            row = cursor.fetchone()
            
            if row:
                yeni_rev = row['revizyon_no'] + 1
                cursor.execute('''
                    UPDATE projeler 
                    SET revizyon_no=?, son_guncelleme=?, veri_json=?, mueallif_kullanici=?, firma_adi=?
                    WHERE adi=?
                ''', (yeni_rev, su_an, veri_json, mueallif, firma, adi))
                logger.info(f"Proje Güncellendi (Rev-{yeni_rev}): {adi}")
            else:
                cursor.execute('''
                    INSERT INTO projeler (adi, mueallif_kullanici, firma_adi, revizyon_no, olusturma_tarihi, son_guncelleme, veri_json)
                    VALUES (?, ?, ?, 0, ?, ?, ?)
                ''', (adi, mueallif, firma, su_an, su_an, veri_json))
                logger.info(f"Yeni Proje Kaydedildi (Rev-0): {adi}")

    def proje_meta_getir(self, adi: str) -> Optional[Dict[str, Any]]:
        """Rapor kapağına basılacak resmi imza föyü verilerini çeker."""
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT adi, mueallif_kullanici, firma_adi, revizyon_no, son_guncelleme FROM projeler WHERE adi=?", (adi,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def proje_yukle(self, adi: str) -> Optional[str]:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT veri_json FROM projeler WHERE adi=?", (adi,))
            row = cursor.fetchone()
            return row['veri_json'] if row else None

    def safe_proje_listesi(self) -> List[str]:
        """Eski DB sütun uyuşmazlığına karşı korumalı liste çözücü."""
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT adi FROM projeler ORDER BY son_guncelleme DESC")
                return [row['adi'] for row in cursor.fetchall()]
            except sqlite3.OperationalError:
                cursor.execute("SELECT adi FROM projeler ORDER BY adi ASC")
                return [row['adi'] for row in cursor.fetchall()]

    def proje_listesi(self) -> List[str]:
        """Eski kod çağrılarını kırmamak için ana yönlendirici."""
        return self.safe_proje_listesi()

    def proje_sil(self, adi: str) -> None:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM projeler WHERE adi=?", (adi,))

    # ==========================================
    # MAHAL YÖNETİMİ MODÜLÜ (PROJE BAĞLANTILI)
    # ==========================================
    def mahal_kaydet(self, proje_adi: str, mahal_no: str, adi: str, veri_json: str) -> None:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO mahaller (proje_adi, mahal_no, adi, veri_json)
                VALUES (?, ?, ?, ?)
            ''', (proje_adi, mahal_no, adi, veri_json))

    def mahal_yukle(self, adi: str) -> Optional[str]:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT veri_json FROM mahaller WHERE adi=?", (adi,))
            row = cursor.fetchone()
            return row['veri_json'] if row else None

    def mahal_sil(self, adi: str) -> None:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM mahaller WHERE adi=?", (adi,))

    def tum_mahaller(self) -> Dict[str, str]:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT adi, veri_json FROM mahaller")
            return {row['adi']: row['veri_json'] for row in cursor.fetchall()}

    def proje_mahallerini_getir(self, proje_adi: str) -> Dict[str, str]:
        """İlgili projeye ait tüm mahalleri sıralı bir dict olarak döndürür."""
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT mahal_no, veri_json FROM mahaller WHERE proje_adi=? ORDER BY mahal_no ASC", (proje_adi,))
            return {row['mahal_no']: row['veri_json'] for row in cursor.fetchall()}

    # ==========================================
    # BİLEŞENLER VE SAYDAMLAR (U DEĞERLERİ)
    # ==========================================
    def bilesen_ekle(self, kod: str, u_degeri: float, aciklama: str = "") -> None:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT OR REPLACE INTO bilesenler (kod, u_degeri, aciklama) VALUES (?, ?, ?)", (kod, u_degeri, aciklama))

    def bilesen_ara(self, kod: str) -> Optional[float]:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT u_degeri FROM bilesenler WHERE kod=?", (kod,))
            row = cursor.fetchone()
            return row['u_degeri'] if row else None

    def tum_bilesenler(self) -> Dict[str, float]:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT kod, u_degeri FROM bilesenler")
            return {row['kod']: row['u_degeri'] for row in cursor.fetchall()}

    def saydam_ekle(self, kod: str, u_degeri: float, aciklama: str = "") -> None:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT OR REPLACE INTO saydamlar (kod, u_degeri, aciklama) VALUES (?, ?, ?)", (kod, u_degeri, aciklama))

    def saydam_ara(self, kod: str) -> Optional[float]:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT u_degeri FROM saydamlar WHERE kod=?", (kod,))
            row = cursor.fetchone()
            return row['u_degeri'] if row else None

    def tum_saydamlar(self) -> Dict[str, float]:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT kod, u_degeri FROM saydamlar")
            return {row['kod']: row['u_degeri'] for row in cursor.fetchall()}

    # ==========================================
    # KULLANICI VE YETKİLENDİRME GÜVENLİĞİ
    # ==========================================
    def kullanici_kaydet(self, kullanici_adi: str, sifre_hash: str, rol: str, firma: str = "", hesap_yapan: str = "", proje_ismi: str = "") -> None:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO kullanicilar (kullanici_adi, sifre_hash, rol, firma, hesap_yapan, aktif_proje)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (kullanici_adi, sifre_hash, rol, firma, hesap_yapan, proje_ismi))

    def kullanici_ara(self, kullanici_adi: str) -> Optional[Tuple[Any, ...]]:
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT sifre_hash, rol, firma, hesap_yapan, aktif_proje FROM kullanicilar WHERE kullanici_adi=?", (kullanici_adi,))
            row = cursor.fetchone()
            return tuple(row) if row else None
    def tum_kullanicilari_getir(self) -> List[Dict[str, Any]]:
        """Veritabanında kayıtlı tüm kullanıcıları bir liste halinde döndürür."""
        with self.safe_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT kullanici_adi, rol, firma, hesap_yapan, aktif_proje FROM kullanicilar")
            return [dict(row) for row in cursor.fetchall()]
