"""Web parite açıklarının kapatıldığını doğrulayan regresyon testleri."""
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import storage as S, registry as R
from backend.app.main import app
from fastapi.testclient import TestClient


class ParityFixes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.old_db = S.DB
        S.DB = Path(cls.tmp.name) / "parity.sqlite3"
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        S.DB = cls.old_db
        cls.tmp.cleanup()

    def project(self, data=None):
        response = self.client.post("/api/web/projects", json={"name": "Parite", "data": data or {}})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["id"]

    def headers(self, project_id):
        return {"X-Project-ID": project_id}

    def test_sekme1_script_is_valid(self):
        page = self.client.get("/sekme1")
        self.assertEqual(page.status_code, 200)
        self.assertNotIn("})sat.map", page.text)
        self.assertIn("glaser.y_Psat", page.text)

    def test_ekb_uses_project_u_library(self):
        data = {
            "kunye": {"sehir": "İSTANBUL", "bina_tipi": "Ofis", "toplam_alan_m2": 900,
                      "kat_sayisi": 3, "bina_yuksekligi_m": 9},
            "u_kutuphane": {
                "bilesenler": {
                    "DIS-DUVAR": {"kod": "DIS-DUVAR", "bilesen_tipi": "Dış Duvar", "u_val": 0.30},
                    "CAM": {"kod": "CAM", "bilesen_tipi": "Pencere", "u_val": 1.50},
                    "CATI": {"kod": "CATI", "bilesen_tipi": "Çatı", "u_val": 0.20},
                    "DOSEME": {"kod": "DOSEME", "bilesen_tipi": "Taban", "u_val": 0.35},
                },
                "saydamlar": {},
            },
        }
        pid = self.project(data)
        response = self.client.post("/api/web/ekb", headers=self.headers(pid), json={})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertAlmostEqual(body["u_map"]["DD1"], 0.30)
        self.assertAlmostEqual(body["u_map"]["CP1"], 1.50)
        self.assertAlmostEqual(body["u_map"]["CT1"], 0.20)
        self.assertAlmostEqual(body["u_map"]["TB1"], 0.35)
        self.assertIn(body["sonuc"]["ekb_sinifi"], list("ABCDEF"))
        saved = self.client.get("/api/web/project", headers=self.headers(pid)).json()
        self.assertAlmostEqual(saved["data"]["ekb_sonucu"]["sonuc"]["ozgul_tuketim"],
                                body["sonuc"]["ozgul_tuketim"])
        self.assertEqual(body["revision"], saved["revision"])

    def test_menfez_catalog_import_and_selection(self):
        csv_data = (
            "firma,tip,kod,en,boy,cap,net_alan,zeta,nr,q_min,q_max\n"
            "TestFirma,Tek Sıra Kanatlı Menfez,TST-200x200,200,200,,0.030,1.2,24,120,340\n"
        ).encode("utf-8")
        pid = self.project()
        imported = self.client.post(
            "/api/web/menfez-katalog/import", headers=self.headers(pid),
            files={"file": ("katalog.csv", csv_data, "text/csv")},
        )
        self.assertEqual(imported.status_code, 200, imported.text)
        self.assertEqual(imported.json()["eklenen"], 1)
        catalog = self.client.get("/api/web/menfez-katalog", headers=self.headers(pid)).json()
        self.assertIn("TestFirma", catalog["katalog"])
        schema = self.client.get("/api/web/schema/hava-menfez_sec", headers=self.headers(pid)).json()
        self.assertIn("TestFirma", schema["schema"]["properties"]["firma"]["enum"])
        body = schema["example"]
        body.update(firma="TestFirma", tip="Tek Sıra Kanatlı Menfez", hedef_debi_m3h=200)
        result = self.client.post("/api/web/calculate/hava-menfez_sec", headers=self.headers(pid), json=body)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["result"]["katalog_kod"], "TST-200x200")
        template = self.client.get("/api/web/menfez-katalog/sablon")
        self.assertEqual(template.status_code, 200)
        self.assertTrue(template.content.startswith(b"PK"))

    def test_peyzaj_validation_is_wired(self):
        schema = self.client.get("/api/web/schema/peyzaj_hidrofor_motoru-hesapla").json()
        pid = self.project()
        response = self.client.post("/api/web/calculate/peyzaj_hidrofor_motoru-hesapla",
                                    headers=self.headers(pid), json=schema["example"])
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()["result"]
        self.assertIn("dogrulama", result)
        self.assertIn("dogrulama_ozeti", result)

    def test_hakedis_import_and_period_history(self):
        pid = self.project()
        template = self.client.get("/api/web/import/hakedis/sablon")
        self.assertEqual(template.status_code, 200)
        self.assertTrue(template.content.startswith(b"PK"))
        imported = self.client.post(
            "/api/web/import/hakedis", headers=self.headers(pid),
            files={"file": ("hakedis.xlsx", template.content,
                            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        self.assertEqual(imported.status_code, 200, imported.text)
        body = imported.json()
        self.assertEqual(body["okunan_kalem"], 3)
        self.assertEqual(body["inputs"]["kdv_yuzde"], 20)
        library = self.client.get("/api/web/hakedis/kutuphane", headers=self.headers(pid)).json()["kalemler"]
        self.assertEqual(len(library), 3)
        calculated = self.client.post("/api/web/calculate/kesif", headers=self.headers(pid),
                                      json=body["inputs"])
        self.assertEqual(calculated.status_code, 200, calculated.text)
        saved = self.client.post("/api/web/hakedis/donemler", headers=self.headers(pid),
                                 json={"result_id": calculated.json()["id"], "donem": "2026-06"})
        self.assertEqual(saved.status_code, 201, saved.text)
        periods = self.client.get("/api/web/hakedis/donemler", headers=self.headers(pid)).json()["donemler"]
        self.assertEqual(len(periods), 1)
        self.assertEqual(periods[0]["donem"], "2026-06")
        deleted = self.client.delete("/api/web/hakedis/donemler/0", headers=self.headers(pid))
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(deleted.json()["donemler"], [])


    def test_heat_loss_inputs_are_written_back_to_rooms(self):
        pid = self.project()
        body = R.schema("isi-kaybi")["example"]
        body["mahal_adi"] = "Salon X"
        response = self.client.post("/api/web/calculate/isi-kaybi", headers=self.headers(pid), json=body)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json().get("mahal_kaydedildi"))
        project = self.client.get("/api/web/project", headers=self.headers(pid)).json()
        room = next(r for r in project["data"]["mahaller"] if r["ad"] == "Salon X")
        self.assertEqual(room["isi_kaybi_girdisi"]["mahal_adi"], "Salon X")
        self.assertEqual(project["revision"], response.json()["revision"])

    def test_desktop_hakedis_export_can_be_imported(self):
        wb = Workbook()
        ws = wb.active
        ws.title = "Is_Kalemleri"
        ws.append(["ID", "Üst ID", "Açıklama", "Seviye", "Grup Pursantaj", "Alt Pursantaj", "Yol"])
        ws.append([1, 0, "Mekanik", 1, 100, 0, "Mekanik"])
        ws.append([2, 1, "Kanal", 2, 0, 60, "Mekanik / Kanal"])
        ws.append([3, 1, "Menfez", 2, 0, 40, "Mekanik / Menfez"])
        stream = io.BytesIO()
        wb.save(stream)
        pid = self.project()
        imported = self.client.post(
            "/api/web/import/hakedis?uygula=false", headers=self.headers(pid),
            files={"file": ("masaustu.xlsx", stream.getvalue(),
                            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        self.assertEqual(imported.status_code, 200, imported.text)
        body = imported.json()
        self.assertEqual(body["okunan_kalem"], 2)
        self.assertEqual({k["aciklama"] for k in body["kalemler"]}, {"Mekanik / Kanal", "Mekanik / Menfez"})
        self.assertTrue(all(k["miktar"] > 0 for k in body["kalemler"]))

    def test_admin_override_and_agent(self):
        self.assertEqual(self.client.get("/admin").status_code, 200)
        overview = self.client.get("/api/web/admin/overview")
        self.assertEqual(overview.status_code, 200)
        self.assertGreater(len(overview.json()["modules"]), 10)
        saved = self.client.post("/api/web/admin/modules", json={"modules": ["isi-kaybi"]})
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertTrue(self.client.get("/api/web/admin/overview").json()["override_active"])
        reset = self.client.delete("/api/web/admin/modules")
        self.assertEqual(reset.status_code, 200)
        self.assertFalse(self.client.get("/api/web/admin/overview").json()["override_active"])
        pid = self.project(data={"kunye": {"sehir": "ANKARA", "toplam_alan_m2": 600}})
        agent = self.client.post("/api/web/assistant/agent", headers=self.headers(pid),
                                 json={"message": "/hesapla isi-kaybi", "use_llm": False})
        self.assertEqual(agent.status_code, 200, agent.text)
        answer = agent.json()
        self.assertEqual(answer["tool"], "hesapla")
        self.assertEqual(answer["module"], "isi-kaybi")
        self.assertTrue(answer["id"])
        ekb = self.client.post("/api/web/assistant/agent", headers=self.headers(pid),
                               json={"message": "EKB sınıfını hesapla", "use_llm": False})
        self.assertEqual(ekb.status_code, 200, ekb.text)
        self.assertEqual(ekb.json()["tool"], "ekb")


    def test_admin_is_fail_closed_in_production(self):
        old = dict(os.environ)
        try:
            os.environ.update({
                "HAREZMI_MODE": "production",
                "HAREZMI_GATEWAY_SECRET": "z" * 40,
                "MEK_PILOT_USERS": "admin-user",
                "MEK_PILOT_MODULES": "isi-kaybi",
                "MEK_ADMIN_USERS": "",
            })
            headers = {"X-Harezmi-Gateway": "z" * 40, "X-Harezmi-User": "admin-user"}
            self.assertEqual(self.client.get("/api/web/admin/overview", headers=headers).status_code, 403)
            os.environ["MEK_ADMIN_USERS"] = "admin-user"
            response = self.client.get("/api/web/admin/overview", headers=headers)
            self.assertEqual(response.status_code, 200, response.text)
            self.assertTrue(response.json()["is_admin"])
        finally:
            os.environ.clear()
            os.environ.update(old)


if __name__ == "__main__":
    unittest.main(verbosity=2)

