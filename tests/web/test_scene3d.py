"""Etkileşimli 3B kanal sahnesi ve akış dinamiği ucunun testleri."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import storage as S
from backend.app import scene3d
from backend.app.main import app
from fastapi.testclient import TestClient


class Scene3D(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        cls.old_db = S.DB
        S.DB = Path(cls.tmp.name) / "scene3d.sqlite3"
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        S.DB = cls.old_db
        cls.tmp.cleanup()

    def duct_inputs(self, with_nodes=True):
        inputs = self.client.get("/api/web/schema/hava-hesapla_v6").json()["example"]
        if with_nodes:
            inputs["sistem"]["dugumler"] = {
                "R": {"id": "R", "x": 0, "y": 0, "z": 0},
                "D1": {"id": "D1", "x": 8, "y": 0, "z": 0},
                "D2": {"id": "D2", "x": 10, "y": 4, "z": 0},
                "D3": {"id": "D3", "x": 10, "y": -4, "z": 1.5},
            }
        return inputs

    def calculate(self, inputs, headers=None):
        response = self.client.post("/api/web/calculate/hava-hesapla_v6", json=inputs, headers=headers or {})
        self.assertEqual(response.status_code, 200, response.text[:800])
        return response.json()

    def test_01_saved_coordinates_drive_scene(self):
        saved = self.calculate(self.duct_inputs())
        response = self.client.get("/api/web/scene/" + saved["id"])
        self.assertEqual(response.status_code, 200, response.text[:800])
        scene = response.json()
        self.assertTrue(scene["ok"])
        self.assertEqual(scene["module"], "hava-hesapla_v6")
        self.assertEqual(scene["layout"], "saved")
        self.assertEqual(len(scene["segments"]), 3)
        self.assertAlmostEqual(scene["nodes"]["D1"]["x"], 8.0, places=6)
        self.assertAlmostEqual(scene["nodes"]["D2"]["y"], 4.0, places=6)
        first, second = scene["segments"][0], scene["segments"][1]
        self.assertEqual(first["baslangic_dugumu"], "R")
        self.assertEqual(second["baslangic_dugumu"], "D1")
        self.assertAlmostEqual(first["geometri_m"], 8.0, places=3)
        self.assertGreater(first["hiz_ms"], 0)
        self.assertIn(first["renk"], {"#1e3a8a", "#2563eb", "#16a34a", "#eab308", "#f97316", "#dc2626"})
        self.assertIn("B2", second["etiket"])
        self.assertEqual(len(scene["charts"]), 4)
        self.assertEqual(scene["critical_path"]["segmentler"][0], 1)
        self.assertGreaterEqual(scene["critical_path"]["toplam_pa"], first["dp_pa"])

    def test_02_system_curve_and_fan_curve_are_reported(self):
        saved = self.calculate(self.duct_inputs())
        scene = self.client.get("/api/web/scene/" + saved["id"]).json()
        curves = scene["curves"]
        self.assertEqual(len(curves["q"]), len(curves["sistem"]))
        self.assertEqual(len(curves["q"]), len(curves["fan"]))
        self.assertTrue(curves["yaklasik"])
        self.assertGreater(curves["calisma_noktasi"]["debi_m3h"], 0)
        self.assertGreater(curves["secim_noktasi"]["basinc_pa"], 0)
        self.assertGreater(curves["kesisim"]["debi_m3h"], 0)
        self.assertTrue(any("yaklaşık" in note.lower() for note in scene["notes"]))
        ordered = sorted(zip(curves["q"], curves["sistem"]))
        self.assertEqual([p[1] for p in ordered], sorted(p[1] for p in ordered))

    def test_03_schematic_layout_without_coordinates(self):
        saved = self.calculate(self.duct_inputs(with_nodes=False))
        scene = self.client.get("/api/web/scene/" + saved["id"]).json()
        self.assertEqual(scene["layout"], "schematic")
        lengths = [segment["geometri_m"] for segment in scene["segments"]]
        self.assertTrue(all(length > 0 for length in lengths), lengths)
        self.assertTrue(any("şematik" in note.lower() for note in scene["notes"]))

    def test_04_scene_rejects_missing_or_non_duct_records(self):
        self.assertEqual(self.client.get("/api/web/scene/olmayan-kayit").status_code, 404)
        kazan = self.client.get("/api/web/schema/kazan").json()["example"]
        saved = self.client.post("/api/web/calculate/kazan", json=kazan)
        self.assertEqual(saved.status_code, 200, saved.text[:400])
        self.assertEqual(self.client.get("/api/web/scene/" + saved.json()["id"]).status_code, 422)

    def test_05_scene_is_project_scoped_and_visuals_flags_it(self):
        saved = self.calculate(self.duct_inputs())
        description = self.client.get("/api/web/visuals/" + saved["id"]).json()
        self.assertTrue(description["scene"])
        kazan = self.client.get("/api/web/schema/kazan").json()["example"]
        other = self.client.post("/api/web/calculate/kazan", json=kazan).json()
        self.assertFalse(self.client.get("/api/web/visuals/" + other["id"]).json()["scene"])
        project = self.client.post("/api/web/projects", json={"name": "Sahne kapsamı", "data": {}}).json()
        headers = {"X-Project-ID": project["id"]}
        self.assertEqual(self.client.get("/api/web/scene/" + saved["id"], headers=headers).status_code, 404)


    def test_06_broken_geometry_is_rejected(self):
        base = {"module": "hava-hesapla_v6", "input": {}, "result": {}}
        duplicate = dict(base, result={"kanal_bolumleri": [
            {"no": 1, "uzunluk_m": 4, "debi_m3h": 300, "kesit_tipi": "yuvarlak", "cap_mm": 200},
            {"no": 1, "uzunluk_m": 4, "debi_m3h": 200, "kesit_tipi": "yuvarlak", "cap_mm": 150}]})
        with self.assertRaises(ValueError):
            scene3d.duct_scene(duplicate)
        missing = dict(base, result={"kanal_bolumleri": [
            {"no": 2, "uzunluk_m": 4, "debi_m3h": 300, "kesit_tipi": "yuvarlak", "cap_mm": 200, "dal_kaynagi": 9}]})
        with self.assertRaises(ValueError):
            scene3d.duct_scene(missing)
        cycle = dict(base, result={"kanal_bolumleri": [
            {"no": 1, "uzunluk_m": 4, "debi_m3h": 300, "kesit_tipi": "yuvarlak", "cap_mm": 200, "dal_kaynagi": 2},
            {"no": 2, "uzunluk_m": 4, "debi_m3h": 200, "kesit_tipi": "yuvarlak", "cap_mm": 150, "dal_kaynagi": 1}]})
        with self.assertRaises(ValueError):
            scene3d.duct_scene(cycle)


if __name__ == "__main__":
    unittest.main()
