"""Uzman PDF köprüsü ve web rapor ucunun regresyon testleri."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from pypdf import PdfReader

from backend.app.main import app
from backend.app import storage as S
from backend.app import reporting_bridge as B
from core.reporting.pdf_registry import pdf_uretici_listesi


class ExpertReports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        S.DB = Path(cls.tmp.name) / "expert_reports.sqlite3"
        cls.client = TestClient(app)
        cls.client.__enter__()
        cls.project = cls.client.get("/api/web/project").json()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        cls.tmp.cleanup()

    def _calculate(self, key):
        schema = self.client.get("/api/web/schema/" + key)
        self.assertEqual(schema.status_code, 200, schema.text[:500])
        calc = self.client.post("/api/web/calculate/" + key, json=schema.json()["example"])
        self.assertEqual(calc.status_code, 200, calc.text[:800])
        return calc.json()

    def test_01_mapping_targets_exist(self):
        producers = set(pdf_uretici_listesi())
        missing = sorted(set(B.REPORT_KEYS.values()) - producers)
        self.assertFalse(missing, f"PDF kayıt defterinde olmayan üretici: {missing}")
        self.assertGreaterEqual(len(B.REPORT_KEYS), 80)

    def test_02_empty_result_is_not_reported(self):
        with self.assertRaises(ValueError):
            B.generate_pdf(self.project, {"module": "kazan", "label": "Kazan", "input": {}, "result": {}})

    def test_03_expert_pdf_endpoint(self):
        for key in [
            "isi-kazanci",
            "kazan",
            "buhar_motoru-kazan_hesapla",
            "havuz_motoru-havuz_hacmi_hesapla",
            "harici_vrf_hesapla",
            "hava-hesapla_v6",
            "kesif",
        ]:
            with self.subTest(module=key):
                result = self._calculate(key)
                response = self.client.get("/api/web/report/expert/" + result["id"])
                self.assertEqual(response.status_code, 200, response.text[:800])
                self.assertTrue(response.content.startswith(b"%PDF"))
                engine = response.headers.get("x-report-engine", "")
                self.assertTrue(engine.startswith(("uzman:", "canli:", "hakedis:")), engine)
                pdf = PdfReader(io.BytesIO(response.content))
                self.assertGreaterEqual(len(pdf.pages), 2)
                text = "".join(page.extract_text() or "" for page in pdf.pages)
                if key == "kesif":
                    self.assertEqual(engine, "hakedis:emlak-konut")
                    self.assertIn("HAKEDİŞ RAPORU", text)
                    continue
                self.assertIn("HAREZMI MEP", text)
                self.assertIn(self.project["name"], text)
                self.assertTrue("Girdiler" in text or "GİRDİ" in text or "GIRDI" in text)

    def test_04_heat_loss_expert_pdf_uses_bim_report(self):
        result = self._calculate("isi-kaybi")
        response = self.client.get("/api/web/report/expert/" + result["id"])
        self.assertEqual(response.status_code, 200, response.text[:800])
        self.assertEqual(response.headers.get("x-report-engine"), "bim:isi-kaybi")
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertGreaterEqual(len(PdfReader(io.BytesIO(response.content)).pages), 2)


    def test_05_yeni_motorlar_uzman_pdf_uretir(self):
        """Konfor, aydınlatma, kanal ağı ve saatlik enerji motorları uzman PDF üretir."""
        beklenen = {
            "konfor-pmv_ppd": ("konfor_pmv_ppd", "ISO 7730"),
            "aydinlatma-lumen": ("aydinlatma_lumen", "12464-1"),
            "hava-paralel_dal": ("kanal_paralel_dal", "ISO 5801"),
            "enerji-saatlik_5r1c": ("enerji_saatlik_5r1c", "52016-1"),
        }
        for modul, (uretici, standart) in beklenen.items():
            with self.subTest(module=modul):
                sonuc = self._calculate(modul)
                yanit = self.client.get("/api/web/report/expert/" + sonuc["id"])
                self.assertEqual(yanit.status_code, 200, yanit.text[:800])
                self.assertEqual(yanit.headers.get("x-report-engine"), "uzman:" + uretici)
                self.assertTrue(yanit.content.startswith(b"%PDF"))
                pdf = PdfReader(io.BytesIO(yanit.content))
                self.assertGreaterEqual(len(pdf.pages), 2)
                metin = "".join(sayfa.extract_text() or "" for sayfa in pdf.pages)
                self.assertIn("HAREZMI MEP", metin)
                self.assertIn(standart, metin)


if __name__ == "__main__":
    unittest.main()
