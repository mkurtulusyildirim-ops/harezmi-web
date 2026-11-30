# services/vectordb_manager.py
import chromadb
from sentence_transformers import SentenceTransformer
from config import Config

class VectorDBManager:
    def __init__(self, koleksiyon_adi="proje_sartnameleri"):
        try:
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            print(f"⚠️ Model yüklenirken hata oluştu: {e}")
            self.model = None
            
        self.db_path = str(Config.VECTORDB_DIR)
        Config.VECTORDB_DIR.mkdir(parents=True, exist_ok=True)
        
        self.client = chromadb.PersistentClient(path=self.db_path)
        self.koleksiyon = self.client.get_or_create_collection(name=koleksiyon_adi)

    def metni_parcala(self, metin, chunk_size=500):
        """Uzun metni belirtilen karakter sayısına göre parçalara böler."""
        parcalar = []
        for i in range(0, len(metin), chunk_size):
            parca = metin[i:i+chunk_size]
            if parca.strip():
                parcalar.append(parca)
        return parcalar

    def belge_ekle(self, belge_adi, metin):
        """Metni parçalara böler, vektörleştirir ve veritabanına ekler."""
        if self.model is None:
            return False, "Model yüklenemedi. 'pip install sentence-transformers torch' komutunu kontrol edin."

        try:
            parcalar = self.metni_parcala(metin)
            if not parcalar:
                return False, "Metin çok kısa veya parçalanamıyor."
            
            # Mevcut parçaları temizle (Önceki şartnameyi sil)
            self.koleksiyon.delete(where={"belge_adi": belge_adi})
            
            id_list = []
            metin_list = []
            
            for idx, parca in enumerate(parcalar):
                id_list.append(f"{belge_adi}_chunk_{idx}")
                metin_list.append(parca)
                
            # Vektörleri oluştur
            vektorler = self.model.encode(metin_list).tolist()
            
            # Veritabanına ekle
            self.koleksiyon.add(
                documents=metin_list,
                embeddings=vektorler,
                ids=id_list,
                metadatas=[{"belge_adi": belge_adi} for _ in parcalar]
            )
            return True, f"{len(parcalar)} parça başarıyla vektör veritabanına kaydedildi."
            
        except Exception as e:
            return False, f"Vektör veritabanına kayıt sırasında hata oluştu: {str(e)}"

    def sorgula(self, soru, k=3):
        """Kullanıcının sorusuna en uygun 3 parçayı bulur ve döndürür."""
        if self.model is None:
            return []
        try:
            soru_vektor = self.model.encode([soru]).tolist()[0]
            sonuc = self.koleksiyon.query(
                query_embeddings=[soru_vektor],
                n_results=k
            )
            return sonuc["documents"][0] if sonuc["documents"] else []
        except Exception as e:
            print(f"Sorgu hatası: {e}")
            return []
