# gorsel_analiz.py
import os
import json
import matplotlib
matplotlib.use('Agg')  # GUI olmayan ortamda çalışması için
import matplotlib.pyplot as plt
import ezdxf
from ezdxf import recover
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, ColorPolicy

class DxfGorselAnaliz:
    def __init__(self, dxf_yolu: str, png_yolu: str = None, dpi: int = 300):
        self.dxf_yolu = dxf_yolu
        self.png_yolu = png_yolu or (os.path.splitext(dxf_yolu)[0] + ".png")
        self.dpi = dpi
        self.doc = None
        self.auditor = None

    def yukle(self) -> bool:
        """DXF'i güvenli modda yükler. Bozuk dosyalarda bile okumaya çalışır."""
        try:
            # recover.readfile, hatalı DXF'lerde bile en iyi çabayı gösterir [citation:1]
            self.doc, self.auditor = recover.readfile(self.dxf_yolu)
            if self.auditor.has_errors:
                print(f"Uyarı: DXF'te onarılamayan hatalar var. Yine de devam ediliyor: {self.dxf_yolu}")
            return True
        except Exception as e:
            print(f"DXF yüklenemedi: {e}")
            return False

    def png_olustur(self) -> bool:
        """Model space'i PNG olarak render eder."""
        if not self.doc:
            return False
        try:
            fig = plt.figure()
            ax = fig.add_axes([0, 0, 1, 1])
            ctx = RenderContext(self.doc)
            
            # Arka planı beyaz yapmak ve renkleri siyah/beyaz'a zorlamak için config
            # Amatör çizimlerde katman rengi karmaşık olabilir, sembol tespiti için kontrast iyidir.
            cfg = Configuration(
                color_policy=ColorPolicy.BLACK,  # Sembol tespiti için siyah-beyaz genelde daha iyidir
                background_policy=Configuration.background_policy.WHITE
            )
            out = MatplotlibBackend(ax)
            Frontend(ctx, out).draw_layout(self.doc.modelspace(), finalize=True)
            
            fig.savefig(self.png_yolu, dpi=self.dpi, bbox_inches='tight', pad_inches=0)
            plt.close(fig)
            print(f"PNG kaydedildi: {self.png_yolu}")
            return True
        except Exception as e:
            print(f"Render hatası: {e}")
            return False

    def veri_cikar(self) -> dict:
        """Katman ve metin verilerini çıkarır (katman bağımsız arama için zemin hazırlar)."""
        if not self.doc:
            return {}
        
        msp = self.doc.modelspace()
        veri = {
            "katmanlar": [],
            "metinler": [],
            "muhtemel_sembol_noktalari": []  # INSERT/Block referansları (pompa, vana blokları için)
        }

        # 1. Katman listesi
        for layer in self.doc.layers:
            veri["katmanlar"].append({"ad": layer.dxf.name, "renk": layer.dxf.color})

        # 2. Metinler (TEXT, MTEXT)
        for entity in msp:
            if entity.dxftype() == "TEXT":
                veri["metinler"].append({
                    "icerik": entity.dxf.text,
                    "konum": list(entity.dxf.insert),
                    "katman": entity.dxf.layer,
                    "yukseklik": entity.dxf.height
                })
            elif entity.dxftype() == "MTEXT":
                veri["metinler"].append({
                    "icerik": entity.text,  # MTEXT içeriği
                    "konum": list(entity.dxf.insert),
                    "katman": entity.dxf.layer
                })
            # 3. Block referansları (Semboller genellikle INSERT olarak gelir)
            elif entity.dxftype() == "INSERT":
                veri["muhtemel_sembol_noktalari"].append({
                    "blok_adi": entity.dxf.name,
                    "konum": list(entity.dxf.insert),
                    "katman": entity.dxf.layer
                })

        return veri

    def calistir(self):
        """Tüm işlemleri sırayla çalıştırır."""
        if not self.yukle():
            return None
        self.png_olustur()
        veri = self.veri_cikar()
        # Veriyi JSON olarak kaydet (sonraki adımlarda YOLO sonuçlarıyla birleştirmek için)
        json_yolu = os.path.splitext(self.png_yolu)[0] + "_veri.json"
        with open(json_yolu, 'w', encoding='utf-8') as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
        print(f"Veri kaydedildi: {json_yolu}")
        return veri