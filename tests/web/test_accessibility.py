"""Temel erişilebilirlik sözleşmesi: dil, skip-link, ana içerik ve odak stilleri."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


class AccessibilityContract(unittest.TestCase):
    def test_base_template_landmarks(self):
        html = (ROOT / "templates" / "base.html").read_text(encoding="utf-8")
        self.assertIn('lang="tr"', html)
        self.assertIn('class="skip-link"', html)
        self.assertIn('id="workspace"', html)
        self.assertIn('aria-label="Ana menü"', html)
        self.assertIn('aria-live="polite"', html)

    def test_css_visible_focus_and_skip_link(self):
        css = (ROOT / "static" / "css" / "workspace.css").read_text(encoding="utf-8")
        self.assertIn(":focus-visible", css)
        self.assertIn(".skip-link:focus", css)
        self.assertIn("outline:3px solid", css)

    def test_workspace_id_is_unique(self):
        # Skip-link hedefi <main id="workspace"> tek olmalı; iç yerleşim kabı aynı kimliği kullanamaz.
        templates = ROOT / "templates"
        count = sum(path.read_text(encoding="utf-8").count('id="workspace"')
                    for path in templates.rglob("*.html"))
        self.assertEqual(count, 1)

    def test_workspace_sets_aria_current(self):
        js = (ROOT / "static" / "js" / "workspace.js").read_text(encoding="utf-8")
        self.assertIn("aria-current", js)
        self.assertIn("setAttribute('aria-label'", js)
        self.assertRegex(js, re.escape("Modül ara"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
