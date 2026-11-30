# core/services/dxf_analiz.py
import os
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import ezdxf
from ezdxf import recover
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, ColorPolicy

from utils.logger import logger


class DxfAnaliz:
    """
    DXF dosyasını güvenli modda okur, PNG'ye render eder
    ve katman/metin/INSERT/geometri verilerini JSON olarak çıkarır.
    """

    def __init__(self, dxf_yolu: str, cikti_klasoru: str = None, dpi: int = 300):
        self.dxf_yolu = dxf_yolu
        self.cikti_klasoru = cikti_klasoru or os.path.dirname(dxf_yolu)
        self.dpi = dpi

        taban = os.path.splitext(os.path.basename(dxf_yolu))[0]
        self.png_yolu = os.path.join(self.cikti_klasoru, f"{taban}.png")
        self.json_yolu = os.path.join(self.cikti_klasoru, f"{taban}_veri.json")

        self.doc = None
        self.auditor = None

    # ------------------------------------------------------------
    def yukle(self) -> bool:
        """DXF'i onarım modunda yükler. Bozuk dosyalarda bile devam eder."""
        try:
            self.doc, self.auditor = recover.readfile(self.dxf_yolu)
            if self.auditor.has_errors:
                logger.warning(
                    f"DXF onarım uyarıları var: {self.dxf_yolu} "
                    f"(hata sayısı: {len(self.auditor.errors)})"
                )
            logger.info(f"DXF yüklendi: {self.dxf_yolu}")
            return True
        except Exception as e:
            logger.error(f"DXF yüklenemedi ({self.dxf_yolu}): {e}")
            return False

    # ------------------------------------------------------------
    def png_olustur(self) -> bool:
        """Model space'i siyah-beyaz PNG olarak render eder (YOLO için ideal)."""
        if not self.doc:
            return False
        try:
            fig = plt.figure()
            ax = fig.add_axes([0, 0, 1, 1])
            ctx = RenderContext(self.doc)

            cfg = Configuration(
                color_policy=ColorPolicy.BLACK,
                background_policy=Configuration.background_policy.WHITE,
            )
            out = MatplotlibBackend(ax)
            Frontend(ctx, out).draw_layout(
                self.doc.modelspace(), finalize=True
            )

            fig.savefig(
                self.png_yolu, dpi=self.dpi,
                bbox_inches='tight', pad_inches=0
            )
            plt.close(fig)
            logger.info(f"PNG oluşturuldu: {self.png_yolu}")
            return True
        except Exception as e:
            logger.error(f"Render hatası: {e}")
            return False

    # ------------------------------------------------------------
    def veri_cikar(self) -> dict:
        """
        Katman, metin, INSERT ve geometri verilerini çıkarır.
        Katman bazlı tip sayaçları DİNAMİK olarak oluşturulur:
        DXF'te hangi tip çıkarsa (3DFACE, SPLINE, vb.) otomatik sayılır.
        """
        if not self.doc:
            return {}

        msp = self.doc.modelspace()
        veri = {
            "dxf_yolu": self.dxf_yolu,
            "png_yolu": self.png_yolu,
            "katmanlar": [],
            "metinler": [],
            "insert_noktalari": [],
            "katman_geometri": {},
            "entity_sayilari": {},
        }

        # 1. Katmanlar (her katman için "toplam" dışında ön tanımlı tip yok)
        for layer in self.doc.layers:
            ad = layer.dxf.name
            veri["katmanlar"].append({
                "ad": ad,
                "renk": layer.dxf.color,
                "acik": layer.is_on(),
                "kilitli": layer.is_locked(),
            })
            veri["katman_geometri"][ad] = {"toplam": 0}

        # 2. Entity'leri dolaş
        for entity in msp:
            tip = entity.dxftype()
            kat = entity.dxf.layer

            # Genel tip sayacı
            veri["entity_sayilari"][tip] = veri["entity_sayilari"].get(tip, 0) + 1

            # Katman bazlı sayaç (DİNAMİK)
            if kat not in veri["katman_geometri"]:
                # Katman tanımlı değilse yine de kaydet (güvenlik için)
                veri["katman_geometri"][kat] = {"toplam": 0}
            veri["katman_geometri"][kat][tip] = (
                veri["katman_geometri"][kat].get(tip, 0) + 1
            )
            veri["katman_geometri"][kat]["toplam"] += 1

            # Metin kayıtları
            if tip == "TEXT":
                veri["metinler"].append({
                    "icerik": entity.dxf.text,
                    "konum": list(entity.dxf.insert)[:2],
                    "katman": kat,
                    "yukseklik": float(entity.dxf.height),
                })
            elif tip == "MTEXT":
                veri["metinler"].append({
                    "icerik": entity.text,
                    "konum": list(entity.dxf.insert)[:2],
                    "katman": kat,
                })
            elif tip == "INSERT":
                veri["insert_noktalari"].append({
                    "blok_adi": entity.dxf.name,
                    "konum": list(entity.dxf.insert)[:2],
                    "katman": kat,
                })

        logger.info(
            f"Veri çıkarıldı: {len(veri['metinler'])} metin, "
            f"{len(veri['insert_noktalari'])} INSERT, "
            f"{len(veri['katmanlar'])} katman, "
            f"{len(veri['entity_sayilari'])} farklı entity tipi"
        )
        return veri

    # ------------------------------------------------------------
    def calistir(self) -> dict:
        """Tüm pipeline: yükle -> PNG -> veri -> JSON kaydet."""
        if not self.yukle():
            return {}
        self.png_olustur()
        veri = self.veri_cikar()

        with open(self.json_yolu, 'w', encoding='utf-8') as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)

        veri["json_yolu"] = self.json_yolu
        return veri