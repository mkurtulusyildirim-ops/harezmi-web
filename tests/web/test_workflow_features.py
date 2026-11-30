"""Yeni proje raporu, PDF/DXF çıkarımı, hakediş ve yetki akışları."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import storage as S
from backend.app.main import app
from fastapi.testclient import TestClient


class WorkflowFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        S.DB = Path(cls.tmp.name) / "workflow.sqlite3"
        cls.client = TestClient(app)
        cls.client.__enter__()
        project = cls.client.post("/api/web/projects", json={"name": "Akış testi", "data": {"kunye": {"sehir": "ANKARA"}}}).json()
        cls.project = project
        cls.headers = {"X-Project-ID": project["id"]}

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        cls.tmp.cleanup()

    def _project_with_room(self, name="İş akışı projesi"):
        from backend.app import registry as R

        R.load()
        project = self.client.post("/api/web/projects", json={"name": name, "data": {"kunye": {"sehir": "ANKARA"}}}).json()
        room_input = R.schema("isi-kaybi")["example"]
        room_input["mahal_adi"] = "Salon"
        room_input["dis_sicaklik_c"] = -12
        data = project["data"]
        data["mahaller"] = [{"ad": "Salon", "alan_m2": 30, "yukseklik_m": 3, "kat": "Zemin", "isi_kaybi_girdisi": room_input}]
        data["designs"] = {"kesif": {"kalemler": [
            {"poz": "1", "aciklama": "Kanal imalatı", "birim": "m", "miktar": 100, "birim_fiyat_tl": 100, "onceki_miktar": 0, "bu_donem_miktar": 10}
        ]}}
        updated = self.client.put("/api/web/project", json={"name": project["name"], "data": data, "revision": project["revision"]}, headers={"X-Project-ID": project["id"]})
        self.assertEqual(updated.status_code, 200, updated.text)
        return updated.json(), {"X-Project-ID": project["id"]}

    def test_01_defaults_preset_and_rooms(self):
        defaults = self.client.get("/api/web/project/defaults")
        self.assertEqual(defaults.status_code, 200)
        self.assertGreater(len(defaults.json()["sehirler"]), 10)
        self.assertIn("Konut", defaults.json()["mahal_sablonlari"])
        project, headers = self._project_with_room()
        preset = self.client.post("/api/web/project/mahaller/preset", json={"bina_tipi": "Konut", "adetler": {"Daire": 2}}, headers=headers)
        self.assertEqual(preset.status_code, 200, preset.text)
        self.assertGreaterEqual(preset.json()["eklenen"], 7)
        summary = self.client.get("/api/web/project/rooms/summary", headers=headers)
        self.assertEqual(summary.status_code, 200)
        self.assertGreaterEqual(len(summary.json()["mahaller"]), 7)
        export = self.client.get("/api/web/project/rooms/export", headers=headers)
        self.assertEqual(export.status_code, 200)
        self.assertTrue(export.content.startswith(b"PK"))

    def test_02_batch_and_project_reports(self):
        project, headers = self._project_with_room("Rapor projesi")
        batch = self.client.post("/api/web/calculate/batch", json={"module": "isi-kaybi"}, headers=headers)
        self.assertEqual(batch.status_code, 200, batch.text)
        self.assertEqual(batch.json()["hesaplanan"], 1)
        summary = self.client.get("/api/web/project/rooms/summary", headers=headers).json()
        self.assertGreater(summary["toplam_isi_kaybi_w"], 0)
        for url, prefix in [
            ("/api/web/report/project", b"%PDF"),
            ("/api/web/report/project/excel", b"PK"),
            ("/api/web/report/project/bom.xlsx", b"PK"),
            ("/api/web/report/project/rooms", b"%PDF"),
        ]:
            with self.subTest(url=url):
                response = self.client.get(url, headers=headers)
                self.assertEqual(response.status_code, 200, response.text[:500])
                self.assertTrue(response.content.startswith(prefix), url)
        bom = self.client.get("/api/web/report/project/bom", headers=headers)
        self.assertEqual(bom.status_code, 200)
        self.assertGreaterEqual(bom.json()["toplam"], 1)
        try:
            import pptx  # noqa: F401
        except ImportError:
            pptx_response = self.client.get("/api/web/report/project/pptx", headers=headers)
            self.assertEqual(pptx_response.status_code, 503)
        else:
            pptx_response = self.client.get("/api/web/report/project/pptx", headers=headers)
            self.assertEqual(pptx_response.status_code, 200, pptx_response.text[:500])
            self.assertTrue(pptx_response.content.startswith(b"PK"))

    def test_03_pdf_inspection_and_import(self):
        from reportlab.pdfgen import canvas

        stream = io.BytesIO()
        pdf = canvas.Canvas(stream)
        pdf.drawString(50, 800, "U DEGERI HESABI")
        pdf.drawString(50, 780, "DD1 Dis Duvar 0,45 U=0,45")
        pdf.drawString(50, 760, "CP1 Pencere 1,80 U=1,80")
        pdf.drawString(50, 740, "Mahal: Salon 30 m2")
        pdf.drawString(50, 720, "DD2 D 4 3 12 1 10 0.45 15")
        pdf.save()
        response = self.client.post("/api/web/inspect/pdf", files={"file": ("rapor.pdf", stream.getvalue(), "application/pdf")}, headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertGreaterEqual(data["kontrol_ozeti"]["bilesen"], 2)
        self.assertEqual(data["kontrol_ozeti"]["mahal"], 1)
        imported = self.client.post("/api/web/inspect/pdf/import", json={
            "bilesenler": data["bilesenler"], "mahaller": data["mahaller"], "dosya": "rapor.pdf"
        }, headers=self.headers)
        self.assertEqual(imported.status_code, 200, imported.text)
        self.assertGreaterEqual(imported.json()["bilesen_eklenen"], 2)
        project = self.client.get("/api/web/project", headers=self.headers).json()
        self.assertIn("DD1", project["data"]["u_kutuphane"]["bilesenler"])

    def test_04_dxf_preview_and_cross_check(self):
        import ezdxf

        doc = ezdxf.new()
        doc.layers.new("KANAL")
        doc.layers.new("MENFEZ")
        model = doc.modelspace()
        model.add_line((0, 0), (10, 5), dxfattribs={"layer": "KANAL"})
        model.add_lwpolyline([(0, 0), (2, 0), (2, 2), (0, 2)], close=True, dxfattribs={"layer": "MENFEZ"})
        model.add_text("MENFEZ 1", dxfattribs={"layer": "MENFEZ", "height": 1}).set_placement((1, 1))
        stream = io.StringIO()
        doc.write(stream)
        response = self.client.post(
            "/api/web/inspect/dxf?disiplin=havalandirma",
            files={"file": ("cizim.dxf", stream.getvalue().encode("utf-8"), "application/dxf")},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(data["varliklar"]["LINE"], 1)
        self.assertIn("<svg", data["onizleme_svg"])
        self.assertIsInstance(data["uyarilar"], list)
        imported = self.client.post("/api/web/inspect/dxf/import", json={"dosya": "cizim.dxf", "disiplin": "havalandirma"}, headers=self.headers)
        self.assertEqual(imported.status_code, 200, imported.text)


    def test_05_hakedis_settings_realization_and_excel(self):
        project, headers = self._project_with_room("Hakediş projesi")
        settings = self.client.put("/api/web/hakedis/ayarlar", json={
            "contract_amount": 100000, "idare": "Test İdaresi", "kdv_yuzde": 20,
            "tevkifat_yuzde": 0, "stopaj_yuzde": 0, "gecici_kabul_yuzde": 0, "avans_yuzde": 0,
        }, headers=headers)
        self.assertEqual(settings.status_code, 200, settings.text)
        realization = self.client.get("/api/web/hakedis/gerceklesme", headers=headers)
        self.assertEqual(realization.status_code, 200, realization.text)
        self.assertEqual(len(realization.json()["kalemler"]), 1)
        saved = self.client.post("/api/web/hakedis/gerceklesme", json={
            "hakedis_no": 1, "tarih": "2026-01-31", "oranlar": {"1": 60}
        }, headers=headers)
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertAlmostEqual(saved.json()["ozet"]["fiziki_ilerleme_yuzde"], 60.0, places=3)
        excel = self.client.get("/api/web/hakedis/full-excel", headers=headers)
        self.assertEqual(excel.status_code, 200, excel.text[:500])
        self.assertTrue(excel.content.startswith(b"PK"))

    def test_06_admin_user_permissions_and_roles(self):
        overview = self.client.get("/api/web/admin/overview")
        self.assertEqual(overview.status_code, 200, overview.text)
        permissions = self.client.get("/api/web/admin/users/demo-user/permissions")
        self.assertEqual(permissions.status_code, 200, permissions.text)
        saved = self.client.put("/api/web/admin/users/demo-user/permissions", json={"modules": ["isi-kaybi", "kesif"]})
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(set(saved.json()["modules"]), {"isi-kaybi", "kesif"})
        current = self.client.get("/api/web/admin/users/demo-user/permissions").json()
        self.assertEqual(set(current["effective"]), {"isi-kaybi", "kesif"})
        self.assertEqual(self.client.put("/api/web/admin/users/demo-user/role", json={"role": "mühendis"}).status_code, 200)
        self.assertEqual(self.client.delete("/api/web/admin/users/demo-user/permissions").status_code, 200)
        self.assertEqual(self.client.delete("/api/web/admin/users/demo-user").status_code, 200)

    def test_07_rag_file_and_agent_tools(self):
        project, headers = self._project_with_room("Asistan projesi")
        search = self.client.post("/api/web/assistant/search", json={"query": "salon"}, headers=headers)
        self.assertEqual(search.status_code, 200, search.text)
        self.assertTrue(search.json()["sonuclar"])
        file_result = self.client.post("/api/web/assistant/file", files={"file": ("not.txt", "Kanal debisi 1200 m3/h".encode(), "text/plain")}, headers=headers)
        self.assertEqual(file_result.status_code, 200, file_result.text)
        self.assertIn("Kanal", file_result.json()["metin"])
        agent = self.client.post("/api/web/assistant/agent", json={"message": "malzeme listesi", "execute": True}, headers=headers)
        self.assertEqual(agent.status_code, 200, agent.text)
        self.assertEqual(agent.json()["tool"], "bom")



    def test_08_project_lifecycle_backup_revisions_and_result_delete(self):
        project, headers = self._project_with_room("Yaşam döngüsü")
        batch = self.client.post("/api/web/calculate/batch", json={"module": "isi-kaybi"}, headers=headers)
        self.assertEqual(batch.status_code, 200, batch.text)
        result_id = batch.json()["satirlar"][0]["id"]
        revisions = self.client.get("/api/web/project/revisions", headers=headers)
        self.assertEqual(revisions.status_code, 200)
        self.assertTrue(revisions.json()["revisions"])
        copied = self.client.post("/api/web/projects/" + project["id"] + "/copy", json={"name": "Yaşam döngüsü kopya"})
        self.assertEqual(copied.status_code, 201, copied.text)
        self.assertEqual(copied.json()["name"], "Yaşam döngüsü kopya")
        deleted_result = self.client.delete("/api/web/results/" + result_id, headers=headers)
        self.assertEqual(deleted_result.status_code, 200, deleted_result.text)
        backup = self.client.get("/api/web/project/backup", headers=headers)
        self.assertEqual(backup.status_code, 200)
        self.assertTrue(backup.content.startswith(b"SQLite format 3"))
        deleted_project = self.client.delete("/api/web/projects/" + copied.json()["id"], headers=headers)
        self.assertEqual(deleted_project.status_code, 200, deleted_project.text)



    def test_09_desktop_export_roundtrip(self):
        project, headers = self._project_with_room("Masaüstü aktarımı")
        exported = self.client.get("/api/web/export/desktop", headers=headers)
        self.assertEqual(exported.status_code, 200, exported.text)
        payload = exported.json()
        self.assertEqual(payload["proje_adi"], "Masaüstü aktarımı")
        self.assertIn("proje_kunyesi", payload)
        self.assertIn("Salon", payload["mahaller"])
        imported = self.client.post("/api/web/import", files={"file": ("masaustu.json", exported.content, "application/json")})
        self.assertEqual(imported.status_code, 201, imported.text)
        self.assertEqual(imported.json()["data"]["mahaller"][0]["ad"], "Salon")


if __name__ == "__main__":
    unittest.main(verbosity=2)

