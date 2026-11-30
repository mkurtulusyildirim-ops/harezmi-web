"""Masaüstü havalandırma modülleriyle web paritesini doğrulayan testler."""
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import storage as S, registry as R
from backend.app import ai_agent, reporting_bridge
from backend.app.main import app
from core.engines.havalandirma_motoru import HavalandirmaMotoru
from core.engines.yardimci_hesap_motoru import YardimciHesapMotoru
from core.services.duct_friction_calculator import DuctFrictionCalculator
from core.services.water_pipe_calculator import WaterPipeCalculator
from fastapi.testclient import TestClient


class VentilationParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        cls.old_db = S.DB
        S.DB = Path(cls.tmp.name) / "ventilation.sqlite3"
        cls.client = TestClient(app)
        cls.client.__enter__()
        cls.motor = HavalandirmaMotoru()
        cls.yardimci = YardimciHesapMotoru()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        S.DB = cls.old_db
        cls.tmp.cleanup()

    def project(self, data=None):
        response = self.client.post("/api/web/projects", json={"name": "Havalandırma parite", "data": data or {}})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["id"]

    def test_siginak_taze_hava_desktop_formulu(self):
        result = self.motor.siginak_taze_hava()
        self.assertTrue(result["basarili"])
        self.assertAlmostEqual(result["debi_ls"], 530.0, places=3)
        self.assertAlmostEqual(result["debi_m3h"], 1908.0, places=3)
        self.assertAlmostEqual(result["toplam_basinc_pa"], 143.0, places=3)
        expected_kw = (0.53 * 143.0) / (0.70 * 1000.0) * 1.15
        self.assertAlmostEqual(result["fan_gucu_kw"], expected_kw, places=4)
        expected_cap = math.sqrt(4.0 * (0.53 / 8.0) / math.pi) * 1000.0
        self.assertAlmostEqual(result["kanal_cap_mm"], expected_cap, places=1)
        self.assertAlmostEqual(result["hava_degisim"], 1908.0 / 350.0, places=2)
        self.assertTrue(any("10 defa/h" in u for u in result["uyarilar"]))

    def test_siginak_havalandirma_duman_ve_wc_ayrisimi(self):
        result = self.motor.siginak_havalandirma_detayli()
        self.assertTrue(result["basarili"])
        self.assertAlmostEqual(result["taze_hava_m3h"], 1908.0, places=3)
        self.assertAlmostEqual(result["duman_m3h"], 7000.0, places=3)
        self.assertAlmostEqual(result["wc_m3h"], 360.0, places=3)
        self.assertAlmostEqual(result["egzoz_m3h"], 7360.0, places=3)
        self.assertGreater(result["kanal_taze_mm"], 0)
        self.assertGreater(result["kanal_egzoz_mm"], result["kanal_taze_mm"])
        self.assertGreater(result["duman_kanal_mm"], 0)

    def test_merdiven_basinclandirma_detayli(self):
        result = self.motor.basinclandirma_merdiven_detayli()
        self.assertTrue(result["basarili"])
        cevre = 2.0 * (1.0 + 2.1)
        sizinti = cevre * 0.003 + 1.0 * 0.010
        rho = 1.293 * (273.15 / (35.0 + 273.15))
        dp = 50.0 * (rho / 1.2)
        q_m3h = 0.827 * (sizinti * 10) * math.sqrt(dp) * 3600.0
        self.assertAlmostEqual(result["kapi_sizinti_alan_m2"], sizinti, places=4)
        self.assertAlmostEqual(result["toplam_sizinti_alan_m2"], sizinti * 10, places=4)
        self.assertAlmostEqual(result["debi_m3h"], q_m3h, places=1)
        self.assertAlmostEqual(result["fan_basinc_pa"], dp + 100.0, places=2)
        self.assertAlmostEqual(result["kapi_acma_kuvveti_n"], 0.02 * 2.1 * 50.0 + 50.0, places=2)
        self.assertTrue(result["uygun"])

    def test_asansor_basinclandirma_piston_etkisi(self):
        result = self.motor.basinclandirma_asansor_detayli()
        self.assertTrue(result["basarili"])
        cevre = 2.0 * (1.2 + 2.1)
        sizinti = cevre * 0.004 + 1.2 * 0.015
        rho = 1.293 * (273.15 / (35.0 + 273.15))
        dp = 50.0 * (rho / 1.2)
        q_kacak = 0.827 * (sizinti * 10) * math.sqrt(dp)
        q_piston = 2.5 * 1.0
        expected = (q_kacak + 0.3 * q_piston) * 3600.0
        self.assertAlmostEqual(result["debi_m3h"], expected, places=1)
        self.assertAlmostEqual(result["debi_piston_m3h"], 9000.0, places=2)
        self.assertAlmostEqual(result["fan_basinc_pa"], dp + 120.0, places=2)
        self.assertTrue(result["uygun"])

    def test_otopark_co_ve_duman_hesabi(self):
        result = self.motor.otopark_havalandirma_detayli()
        self.assertTrue(result["basarili"])
        co_toplam = 50 * 0.8 * 2.0
        q_co = (co_toplam * 1e6) / ((25.0 - 2.0) * 1.2 * 1000.0)
        self.assertAlmostEqual(result["debi_co_m3h"], q_co, places=1)
        self.assertAlmostEqual(result["debi_m3h"], 9000.0, places=1)
        self.assertAlmostEqual(result["hava_degisim"], 6.0, places=2)
        self.assertAlmostEqual(result["duman_m3h"], 30000.0, places=1)
        self.assertLess(result["co_konsantrasyon_ppm"], 10.0)
        self.assertGreater(result["kanal_cap_mm"], 0)
        self.assertGreater(result["duman_fan_gucu_kw"], result["fan_gucu_kw"])

    def test_yardimci_hesaplar(self):
        akustik = self.yardimci.fan_akustik_hesapla()
        self.assertAlmostEqual(akustik["lw_dba"], 99.0, places=1)
        self.assertAlmostEqual(akustik["nc"], 94.0, places=1)
        self.assertGreater(akustik["gerekli_susturucu_m"], 0)

        kanal = self.yardimci.kanal_surtunme_hesapla()
        cap_m = kanal["cap_mm"] / 1000.0
        beklenen = DuctFrictionCalculator().darcy_weisbach(kanal["hiz_ms"], cap_m, 30.0)
        self.assertAlmostEqual(kanal["basinc_kaybi_pa"], beklenen["basinc_kaybi_pa"], places=1)

        su = self.yardimci.su_boru_kaybi_hesapla()
        beklenen_su = WaterPipeCalculator().hazen_williams(100.0, 50.0, 30.0, c=130)
        self.assertAlmostEqual(su["basinc_kaybi_bar"], beklenen_su, places=5)

        sprinkler = self.yardimci.sprinkler_uzak_alan_hesapla()
        self.assertGreater(sprinkler["toplam_debi_lpm"], 300)
        self.assertGreater(sprinkler["toplam_ihtiyac_bar"], 0.5)

        ashrae = self.yardimci.ashrae_62_1_taze_hava()
        self.assertAlmostEqual(ashrae["debi_cfm"], 229.17, places=1)
        self.assertAlmostEqual(ashrae["debi_m3h"], 389.36, places=1)


    def test_rag_hibrit_vektor_aramasi(self):
        from backend.app import ai_rag
        project = {
            "id": "p1", "name": "RAG testi",
            "data": {"kunye": {"sehir": "Ankara"}, "mahaller": [{"ad": "Salon", "alan_m2": 30}]},
        }
        result = ai_rag.search(project, [], "salon")
        self.assertEqual(result["yontem"], "hibrit_anahtar_kelime_vektor")
        self.assertTrue(result["sonuclar"])
        self.assertGreater(result["sonuclar"][0]["vektor_skor"], 0)

    def test_registry_schema_ve_ajan_eslesmesi(self):
        R.load()
        for key in (
            "hava-siginak_taze_hava", "hava-siginak_havalandirma",
            "hava-basinclandirma_merdiven", "hava-basinclandirma_asansor",
            "hava-otopark_havalandirma", "hava-fan_akustik",
            "hava-kanal_surtunme", "hava-ashrae_62_1",
            "sihhi-su_boru_kaybi", "yangin-sprinkler_uzak_alan",
        ):
            schema = R.schema(key)
            self.assertIn("schema", schema)
            self.assertTrue(schema["example"])
            self.assertIsNotNone(reporting_bridge.report_key(key), key)
        self.assertIn("filtre", R.schema("hava-siginak_taze_hava")["schema"]["properties"])
        self.assertEqual(ai_agent.plan("sığınak taze hava")["module"], "hava-siginak_taze_hava")
        self.assertEqual(ai_agent.plan("fan akustik")["module"], "hava-fan_akustik")
        self.assertEqual(ai_agent.plan("ASHRAE 62.1 taze hava")["module"], "hava-ashrae_62_1")

    def test_api_schema_ve_hesap_calistirma(self):
        pid = self.project()
        headers = {"X-Project-ID": pid}
        schema = self.client.get("/api/web/schema/hava-siginak_taze_hava", headers=headers)
        self.assertEqual(schema.status_code, 200, schema.text)
        result = self.client.post(
            "/api/web/calculate/hava-siginak_taze_hava",
            headers=headers,
            json=schema.json()["example"],
        )
        self.assertEqual(result.status_code, 200, result.text)
        body = result.json()["result"]
        self.assertAlmostEqual(body["debi_m3h"], 1908.0, places=1)
        report = self.client.get(f"/api/web/report/{result.json()['id']}", headers=headers)
        self.assertEqual(report.status_code, 200, report.text[:500])
        self.assertTrue(report.content.startswith(b"%PDF"))
        catalog = self.client.get("/api/web/catalog", headers=headers)
        self.assertEqual(catalog.status_code, 200, catalog.text)
        keys = {row["key"] for row in catalog.json()["modules"]}
        self.assertIn("hava-siginak_taze_hava", keys)
        self.assertIn("hava-fan_akustik", keys)

    def test_bim_hesap_sonucu_ifc_pset_olarak_yazilir(self):
        import io
        import json
        import tempfile
        import ifcopenshell
        from backend.app import bim
        from tests.web import bim_fixture

        pid = self.project()
        model, guid = bim_fixture.create()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.ifc"
            model.write(str(path))
            content = path.read_bytes()

        with S.connect() as connection:
            bim.create_schema(connection)
            connection.execute(
                "INSERT INTO bim_models VALUES(?,?,?,?,?,?,?)",
                ("model-1", pid, "model.ifc", "digest", json.dumps({"schema": "IFC4", "elements": []}), content, S.now()),
            )
        rid = S.save_result(
            pid, "hava-siginak_taze_hava", "Sığınak taze hava",
            {"alan_m2": 100.0},
            {"debi_m3h": 1908.0, "toplam_basinc_pa": 143.0},
            context={
                "model_id": "model-1", "model_sha256": "digest", "guid": guid,
                "filename": "model.ifc", "ifc_schema": "IFC4", "guid_type": "IfcSpace",
                "name": "Test Mahali", "storey": "Zemin", "applied_fields": {},
                "confirmed_by_user": True,
            },
        )
        response = self.client.get(f"/api/web/bim/export/{rid}", headers={"X-Project-ID": pid})
        self.assertEqual(response.status_code, 200, response.text[:500])
        self.assertTrue(response.content.startswith(b"ISO-10303-21"))
        self.assertIn(b"Harezmi_Hesap", response.content)
        self.assertIn(b"Harezmi_Module", response.content)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "result.ifc"
            path.write_bytes(response.content)
            exported = ifcopenshell.open(str(path))
            element = exported.by_guid(guid)
            self.assertIsNotNone(element)
            psets = ifcopenshell.util.element.get_psets(element)
            self.assertIn("Harezmi_Hesap", psets)
            self.assertEqual(psets["Harezmi_Hesap"]["Harezmi_Module"], "hava-siginak_taze_hava")
            self.assertAlmostEqual(psets["Harezmi_Hesap"]["Sonuc_debi_m3h"], 1908.0, places=1)


if __name__ == "__main__":
    unittest.main(verbosity=2)

