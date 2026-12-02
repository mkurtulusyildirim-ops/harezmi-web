"""Keşif/hakediş hesap, PDF ve Excel regresyon testleri."""
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader

from backend.app.main import app
from backend.app import storage as S


class Hakedis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        S.DB = Path(cls.tmp.name) / "hakedis.sqlite3"
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        cls.tmp.cleanup()

    def _example(self):
        schema = self.client.get("/api/web/schema/kesif")
        self.assertEqual(schema.status_code, 200, schema.text[:500])
        example = schema.json()["example"]
        example.update(
            fiyat_farki_uygula=True,
            b_katsayisi=1.0,
            sozlesme_bedeli_tl=2000.0,
            hakedis_no=3,
            donem_tarihi="2026-11-23",
            endeksler=[
                {"ad": "İşçilik", "baz": 100, "guncel": 120, "planlanan": 110, "katsayi": 0.6},
                {"ad": "Demir", "baz": 100, "guncel": 130, "planlanan": 120, "katsayi": 0.4},
            ],
        )
        return example

    def _calculate(self, payload=None):
        response = self.client.post("/api/web/calculate/kesif", json=payload or self._example())
        self.assertEqual(response.status_code, 200, response.text[:800])
        return response.json()

    def test_01_price_difference_and_progress(self):
        data = self._calculate()
        result = data["result"]
        # %60 * 1.20 + %40 * 1.30 = 1.24 güncel; planlanan 1.14; efektif 1.14.
        self.assertAlmostEqual(result["fiyat_farki_detayi"]["pn_guncel"], 1.24, places=6)
        self.assertAlmostEqual(result["fiyat_farki_detayi"]["pn_planlanan"], 1.14, places=6)
        self.assertAlmostEqual(result["fiyat_farki_tl"], 140.0, places=2)
        self.assertAlmostEqual(result["brut_tl"], 1140.0, places=2)
        self.assertAlmostEqual(result["net_odenecek_tl"], 1368.0, places=2)
        item = result["kalemler"][0]
        self.assertAlmostEqual(item["gerceklesme_yuzde"], 100.0, places=2)
        self.assertEqual(item["durum"], "Tamamlandı")
        self.assertAlmostEqual(result["kumulatif_gerceklesme_yuzde"], 50.0, places=2)
        self.assertTrue(result["net_odenecek_yaziyla"])

    def test_02_overrun_is_rejected(self):
        payload = self._example()
        payload["kalemler"][0]["miktar"] = 1
        payload["kalemler"][0]["onceki_miktar"] = 1
        payload["kalemler"][0]["bu_donem_miktar"] = 1
        response = self.client.post("/api/web/calculate/kesif", json=payload)
        self.assertEqual(response.status_code, 422)
        self.assertIn("sözleşme miktarını aşıyor", response.text)

    def test_03_hakedis_pdf(self):
        data = self._calculate()
        response = self.client.get("/api/web/report/expert/" + data["id"])
        self.assertEqual(response.status_code, 200, response.text[:800])
        self.assertEqual(response.headers.get("x-report-engine"), "hakedis:emlak-konut")
        pdf = PdfReader(io.BytesIO(response.content))
        self.assertEqual(len(pdf.pages), 2)
        text = "".join(page.extract_text() or "" for page in pdf.pages)
        self.assertIn("HAKEDİŞ RAPORU", text)
        self.assertIn("Fiyat Farkı", text)

    def test_04_hakedis_excel(self):
        data = self._calculate()
        response = self.client.get("/api/web/export/hakedis/" + data["id"])
        self.assertEqual(response.status_code, 200, response.text[:800])
        self.assertTrue(response.content.startswith(b"PK"))
        workbook = load_workbook(io.BytesIO(response.content), data_only=True)
        self.assertIn("Hakedis", workbook.sheetnames)
        self.assertIn("Endeksler", workbook.sheetnames)
        sheet = workbook["Hakedis"]
        self.assertIn("HAKEDİŞ TABLOSU", str(sheet["A1"].value))
        self.assertEqual(sheet["F7"].value, 1000.0)
        self.assertEqual(sheet["F13"].value, 140.0)  # Fiyat Farkı satırı

    def test_05_non_hakedis_export_is_rejected(self):
        schema = self.client.get("/api/web/schema/kazan").json()
        calc = self.client.post("/api/web/calculate/kazan", json=schema["example"])
        self.assertEqual(calc.status_code, 200, calc.text[:500])
        response = self.client.get("/api/web/export/hakedis/" + calc.json()["id"])
        self.assertEqual(response.status_code, 422)

    def test_06_pdf_motoru_masaustu_bagimliligi_gerektirmez(self):
        """Hakediş PDF motoru passlib ve yazılabilir veritabanı olmadan yüklenmeli.

        Üretim imajında ``passlib`` kurulu değildir ve ``backend`` dizini
        salt-okunurdur. PDF motoru import anında masaüstü veritabanını
        (``core.hakedis.database``) içe aktarırsa expert PDF sessizce genel
        "canli" raporuna düşer. CI bu davranışı Linux'ta yakalar; test burada
        da aynı sözleşmeyi doğrular.
        """
        script = "\n".join([
            "import pathlib, sys",
            "db = pathlib.Path('backend') / 'hakedis_data.db'",
            "vardi = db.exists()",
            "sys.modules['passlib'] = None",
            "sys.modules['passlib.context'] = None",
            "from core.hakedis.pdf_generator import generate_pdf",
            "assert callable(generate_pdf)",
            "assert 'core.hakedis.database' not in sys.modules, 'PDF motoru masaustu veritabanini ice aktardi'",
            "assert db.exists() == vardi, 'PDF motoru masaustu veritabani dosyasi olusturdu'",
            "print('ok')",
        ])
        env = dict(
            os.environ,
            PYTHONPATH=os.pathsep.join([str(ROOT), str(ROOT / "backend")]),
            PYTHONUTF8="1",
        )
        proc = subprocess.run(
            [sys.executable, "-c", script],
            cwd=str(ROOT), capture_output=True, text=True, timeout=180, env=env,
        )
        self.assertEqual(proc.returncode, 0, (proc.stdout + proc.stderr)[-1500:])
        self.assertIn("ok", proc.stdout)


if __name__ == "__main__":
    unittest.main()
