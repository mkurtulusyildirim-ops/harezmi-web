"""Harezmi MEP marka ve alan adı regresyonları.

- Site ve yönetici paneli tek markayı kullanır: başlık, rozet ve altbilgi.
- KVKK sorumlusu/iletişim varsayılanları markaya ve ``buildmepai.com`` alan adına uyar.
- Eski çalışma adı ne yanıtlarda ne de kaynak/şablon dosyalarında geçer.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from backend.app import commercial as C, limiter as L, registry as R
from backend.app import storage as S
from backend.app.main import app

LOCAL = ("127.0.0.1", 50000)
TITLE = "Harezmi MEP · Mekanik · Elektrik · Tesisat"
ADMIN_TITLE = "Harezmi MEP · Yönetici Paneli"
# Eski çalışma adı bilinçli olarak parçalı yazılır: depoda düz metin olarak geçmez.
OLD_NAME = "jar" + "vis"
ENV_KEYS = (
    "HAREZMI_MODE",
    "HAREZMI_GATEWAY_SECRET",
    "MEK_ADMIN_USERS",
    "MEK_PILOT_USERS",
    "MEK_PILOT_MODULES",
    "HAREZMI_ADMIN_OPEN",
    "HAREZMI_ACCESS_MODE",
    "HAREZMI_PRIVACY_CONTROLLER",
    "HAREZMI_PRIVACY_CONTACT",
)


class Branding(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old_db = S.DB
        self._env = dict(os.environ)
        S.DB = Path(self.tmp.name) / "branding.sqlite3"
        S.init()
        R.load()
        for key in ENV_KEYS:
            os.environ.pop(key, None)
        self.client = TestClient(app, client=LOCAL)
        L.reset()

    def tearDown(self):
        C.USER.set("local")
        os.environ.clear()
        os.environ.update(self._env)
        S.DB = self._old_db
        L.reset()
        self.tmp.cleanup()

    def test_home_page_uses_single_brand(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.text
        self.assertIn(TITLE, html)
        self.assertIn("HAREZMİ</b> MEP", html)
        self.assertIn("og:site_name", html)
        self.assertIn("HAREZMİ MEP", html.replace("</b>", ""))
        self.assertNotIn(OLD_NAME, html.lower())

    def test_admin_page_uses_same_brand(self):
        response = self.client.get("/admin")
        self.assertEqual(response.status_code, 200)
        self.assertIn(ADMIN_TITLE, response.text)
        self.assertNotIn(OLD_NAME, response.text.lower())

    def test_openapi_metadata_matches_brand(self):
        self.assertEqual(app.title, TITLE)

    def test_privacy_defaults_match_brand_and_domain(self):
        payload = self.client.get("/api/web/privacy").json()
        self.assertEqual(payload["controller"], "Harezmi MEP")
        self.assertEqual(payload["contact"], "kvkk@buildmepai.com")

    def test_sources_do_not_contain_old_name(self):
        paths = [ROOT / "templates", ROOT / "static" / "js", ROOT / "backend" / "templates"]
        files = []
        for path in paths:
            files.extend(p for p in path.rglob("*") if p.suffix in {".html", ".js"})
        files.extend([ROOT / "README_WEB.md", ROOT / "agac_olustur.py",
                      ROOT / ".env.production.example", ROOT / "backend" / "config.py",
                      ROOT / "backend" / "app" / "main.py"])
        offenders = [p.relative_to(ROOT).as_posix() for p in files
                     if p.is_file() and OLD_NAME in p.read_text(encoding="utf-8", errors="ignore").lower()]
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
