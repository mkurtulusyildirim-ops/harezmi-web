# core/services/sembol_tespit.py
import os
from ultralytics import YOLO
from utils.logger import logger


class SembolTespit:
    """
    Eğitilmiş YOLOv11 modeliyle PNG üzerinde sembol tespiti yapar.
    Model bir kez yüklenir; tekrar tekrar inference yapılabilir.
    """

    _model_cache = {}  # Aynı modeli tekrar yüklememek için sınıf düzeyi cache

    def __init__(self, model_yolu: str, guven_esigi: float = 0.4):
        self.model_yolu = model_yolu
        self.guven_esigi = guven_esigi

        if model_yolu not in SembolTespit._model_cache:
            logger.info(f"YOLO modeli yükleniyor: {model_yolu}")
            SembolTespit._model_cache[model_yolu] = YOLO(model_yolu)
        self.model = SembolTespit._model_cache[model_yolu]

    def tespit_et(self, png_yolu: str) -> list:
        """
        PNG üzerinde inference yapar, tespit listesi döner.
        Her tespit: {"sinif", "guven", "xyxy", "merkez"}
        """
        if not os.path.exists(png_yolu):
            logger.error(f"PNG bulunamadı: {png_yolu}")
            return []

        sonuclar = self.model(png_yolu, conf=self.guven_esigi, verbose=False)
        tespitler = []
        for r in sonuclar:
            for box in r.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                tespitler.append({
                    "sinif": r.names[int(box.cls)],
                    "guven": float(box.conf),
                    "xyxy": [x1, y1, x2, y2],
                    "merkez": [(x1 + x2) / 2, (y1 + y2) / 2],
                })
        logger.info(f"{len(tespitler)} sembol tespit edildi: {png_yolu}")
        return tespitler