"""OCR, DWG köprüsü, 8760 profil, pursantaj ağacı, BIM kopyası ve ses izi testleri."""
import io
import math
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import storage as S
from backend.app.main import app
from fastapi.testclient import TestClient


def _wav(frequency=440, seconds=1.2, rate=16000):
    stream = io.BytesIO()
    with wave.open(stream, "wb") as target:
        target.setnchannels(1)
        target.setsampwidth(2)
        target.setframerate(rate)
        target.writeframes(b"".join(
            struct.pack("<h", int(12000 * math.sin(2 * math.pi * frequency * i / rate)))
            for i in range(int(rate * seconds))
        ))
    return stream.getvalue()


class AdvancedFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        S.DB = Path(cls.tmp.name) / "advanced.sqlite3"
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        cls.tmp.cleanup()

    def _create_project(self, name="Gelişmiş test", data=None):
        project = self.client.post("/api/web/projects", json={"name": name, "data": data or {}}).json()
        return project, {"X-Project-ID": project["id"]}

    def test_01_capabilities_and_ocr_scanned_pdf(self):
        capabilities = self.client.get("/api/web/system/capabilities")
        self.assertEqual(capabilities.status_code, 200, capabilities.text)
        self.assertIn("ocr", capabilities.json())
        self.assertIn("dwg", capabilities.json())
        try:
            from PIL import Image, ImageDraw, ImageFont
            from reportlab.pdfgen import canvas
            from reportlab.lib.utils import ImageReader
        except ImportError:
            self.skipTest("OCR test paketleri kurulu değil")
        image = Image.new("RGB", (1600, 420), "white")
        draw = ImageDraw.Draw(image)
        font = None
        for candidate in (Path("C:/Windows/Fonts/arial.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")):
            if candidate.exists():
                font = ImageFont.truetype(str(candidate), 76)
                break
        if font is None:
            font = ImageFont.load_default()
        draw.text((50, 120), "DD1 DIS DUVAR U=0.45", fill="black", font=font)
        pdf = io.BytesIO()
        writer = canvas.Canvas(pdf)
        writer.drawImage(ImageReader(image), 20, 470, width=560, height=147)
        writer.save()
        _, headers = self._create_project("OCR projesi")
        response = self.client.post("/api/web/inspect/pdf", files={"file": ("taranmis.pdf", pdf.getvalue(), "application/pdf")}, headers=headers)
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertTrue(data["ocr"]["ocr_applied"], data["ocr"])
        self.assertIn("DD1", data["metin_onizleme"].upper())
        self.assertGreaterEqual(data["kontrol_ozeti"]["bilesen"], 1)
        image_file = io.BytesIO()
        image.save(image_file, "PNG")
        extracted = self.client.post("/api/web/assistant/file", files={"file": ("etiket.png", image_file.getvalue(), "image/png")}, headers=headers)
        self.assertEqual(extracted.status_code, 200, extracted.text)
        self.assertIn("DD1", extracted.json()["metin"].upper())

    def test_02_dwg_conversion_gateway(self):
        import ezdxf
        from backend.app import cad_convert

        doc = ezdxf.new()
        doc.layers.new("KANAL")
        doc.modelspace().add_line((0, 0), (5, 5), dxfattribs={"layer": "KANAL"})
        dxf_stream = io.StringIO()
        doc.write(dxf_stream)
        _, headers = self._create_project("DWG projesi")
        with patch.object(cad_convert, "convert_dwg", return_value=(dxf_stream.getvalue().encode(), "test-converter")):
            response = self.client.post(
                "/api/web/inspect/dxf",
                files={"file": ("plan.dwg", b"AC1027" + b"0" * 32, "application/acad")},
                headers=headers,
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["donusturucu"], "test-converter")
        self.assertIn("KANAL", [row["ad"] for row in response.json()["katmanlar"]])

    def test_03_hourly_energy_profile(self):
        _, headers = self._create_project("Saatlik enerji")
        schema = self.client.get("/api/web/schema/enerji-saatlik", headers=headers)
        self.assertEqual(schema.status_code, 200, schema.text)
        response = self.client.post("/api/web/calculate/enerji-saatlik", json={
            "sehir": "ANKARA", "isitma_yuku_kw": 20, "sogutma_yuku_kw": 10,
            "bina_alani_m2": 800, "yaz_kt": 34, "kis_td": -12,
        }, headers=headers)
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()["result"]
        self.assertEqual(result["saat_sayisi"], 8760)
        self.assertEqual(len(result["saatlik_isitma_kw"]), 8760)
        self.assertEqual(len(result["aylik_sogutma_kwh"]), 12)
        self.assertEqual(len(result["tipik_gun_elektrik_kwh"]), 24)
        self.assertGreater(result["pik_sogutma_kw"], 0)
        report = self.client.get("/api/web/report/" + response.json()["id"], headers=headers)
        self.assertEqual(report.status_code, 200, report.text[:500])
        self.assertTrue(report.content.startswith(b"%PDF"))
        csv_response = self.client.get("/api/web/export/energy-hourly/" + response.json()["id"], headers=headers)
        self.assertEqual(csv_response.status_code, 200, csv_response.text[:300])
        self.assertIn("saat,dis_sicaklik_c", csv_response.text)
        self.assertEqual(len(csv_response.text.strip().splitlines()), 8761)

    def test_04_pursantaj_tree_and_excel(self):
        data = {"designs": {"kesif": {"kalemler": [
            {"poz": "1.1", "aciklama": "Kanal imalatı", "birim": "m", "miktar": 100, "birim_fiyat_tl": 10,
             "grup_yolu": ["Mekanik", "Havalandırma"]},
            {"poz": "1.2", "aciklama": "Menfez montajı", "birim": "adet", "miktar": 20, "birim_fiyat_tl": 50,
             "grup_yolu": ["Mekanik", "Havalandırma"]},
            {"poz": "2.1", "aciklama": "Boru imalatı", "birim": "m", "miktar": 50, "birim_fiyat_tl": 20,
             "grup_yolu": ["Mekanik", "Isıtma"]},
        ]}}}
        _, headers = self._create_project("Pursantaj projesi", data)
        response = self.client.get("/api/web/hakedis/gerceklesme", headers=headers)
        self.assertEqual(response.status_code, 200, response.text)
        tree = response.json()["pursantaj_agaci"]
        self.assertEqual(tree["children"][0]["ad"], "Mekanik")
        self.assertGreaterEqual(tree["grup_sayisi"], 3)
        self.assertAlmostEqual(tree["sozlesme_tl"], 3000.0, places=2)
        excel = self.client.get("/api/web/hakedis/full-excel", headers=headers)
        self.assertEqual(excel.status_code, 200, excel.text[:500])
        from openpyxl import load_workbook
        workbook = load_workbook(io.BytesIO(excel.content), read_only=True)
        self.assertIn("Pursantaj", workbook.sheetnames)

    def test_05_project_copy_carries_bim_models(self):
        import json
        from backend.app import bim

        project, headers = self._create_project("BIM kopya")
        with S.connect() as connection:
            bim.create_schema(connection)
            connection.execute(
                "INSERT INTO bim_models VALUES(?,?,?,?,?,?,?)",
                ("model-1", project["id"], "model.ifc", "abc", json.dumps({"elements": []}), b"IFC", S.now()),
            )
        copied = self.client.post("/api/web/projects/" + project["id"] + "/copy", json={"name": "BIM kopya 2"})
        self.assertEqual(copied.status_code, 201, copied.text)
        with S.connect() as connection:
            rows = connection.execute("SELECT * FROM bim_models WHERE project_id=?", (copied.json()["id"],)).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["original"], b"IFC")
        self.assertNotEqual(rows[0]["id"], "model-1")

    def test_06_voiceprint_enroll_and_verify(self):
        _, headers = self._create_project("Ses profili")
        samples = [("files", ("ornek1.wav", _wav(440), "audio/wav")), ("files", ("ornek2.wav", _wav(445), "audio/wav"))]
        enrolled = self.client.post("/api/web/assistant/voice/enroll", files=samples, headers=headers)
        self.assertEqual(enrolled.status_code, 200, enrolled.text)
        self.assertEqual(enrolled.json()["ornek_sayisi"], 2)
        status = self.client.get("/api/web/assistant/voice/status", headers=headers)
        self.assertTrue(status.json()["kayitli"])
        verified = self.client.post("/api/web/assistant/voice/verify", files={"file": ("test.wav", _wav(442), "audio/wav")}, headers=headers)
        self.assertEqual(verified.status_code, 200, verified.text)
        self.assertGreater(verified.json()["benzerlik"], 0.8)
        self.assertIn("uyari", verified.json())

    def test_07_agent_new_tools(self):
        from backend.app import ai_agent

        self.assertEqual(ai_agent.plan("8760 saatlik enerji profili")["tool"], "enerji_saatlik")
        self.assertEqual(ai_agent.plan("hakediş pursantaj ağacı")["tool"], "pursantaj")
        self.assertEqual(ai_agent.plan("BIM model listesi")["tool"], "bim_listesi")
        _, headers = self._create_project("Ajan araçları", {"designs": {"kesif": {"kalemler": [
            {"poz": "1", "aciklama": "Test kalemi", "birim": "adet", "miktar": 2, "birim_fiyat_tl": 100,
             "grup_yolu": ["Test grubu"]},
        ]}}})
        response = self.client.post("/api/web/assistant/agent", json={"message": "pursantaj ağacı", "execute": True}, headers=headers)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["tool"], "pursantaj")
        self.assertIn("pursantaj_agaci", response.json()["result"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
