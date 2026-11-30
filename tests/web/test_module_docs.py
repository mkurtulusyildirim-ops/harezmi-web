"""Modül "Hakkında" belgeleri: veri tutarlılığı, birleştirme ve HTTP uçları."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.app.main import app
from backend.app import module_docs as D, module_docs_data as DD, registry as R, storage as S
from fastapi.testclient import TestClient


class DocsData(unittest.TestCase):
    def test_layers_are_consistent(self):
        self.assertEqual(D.dogrula(), [])
        for tab in R.TABS:
            with self.subTest(tab=tab):
                self.assertTrue(tab in DD.AILELER or tab in DD.ARACLAR, f'{tab} sekmesi belgesiz')
                self.assertFalse(tab in DD.AILELER and tab in DD.ARACLAR, f'{tab} iki katmanda')
        for key in DD.MODUL_EK:
            self.assertIn(key, R.ITEMS)

    def test_summary_lists_every_tab(self):
        ozet = D.ozet()
        self.assertEqual([satir['tab'] for satir in ozet], sorted(R.TABS))
        for satir in ozet:
            beklenen = [k for k, v in R.ITEMS.items() if v['tab'] == satir['tab']]
            self.assertEqual(satir['moduller'], beklenen)

    def test_document_merges_family_and_module(self):
        belge = D.belge(2, 'isi-kaybi')
        self.assertEqual(belge['sekme'], R.TABS[2])
        self.assertEqual(belge['modul'], 'isi-kaybi')
        self.assertEqual(belge['modul_etiketi'], R.ITEMS['isi-kaybi']['label'])
        self.assertIn('aile', belge['katmanlar'])
        self.assertIn('modul', belge['katmanlar'])
        self.assertTrue(belge['baslik'])
        self.assertTrue(belge['yontem'])
        self.assertGreaterEqual(len(belge['formuller']), 2)
        adlar = [f['ad'].casefold() for f in belge['formuller']]
        self.assertEqual(len(adlar), len(set(adlar)), 'Formül adları tekrarlanmamalı')
        for formul in belge['formuller']:
            self.assertTrue(formul['ad'])
            self.assertTrue(formul['ifade'])

    def test_tool_tab_document(self):
        belge = D.belge(0)
        self.assertEqual(belge['baslik'][:5], 'Proje')
        self.assertEqual(belge['katmanlar'], ['arac'])
        self.assertTrue(belge['kullanim'])

    def test_every_tab_has_formulas_standards_and_sources(self):
        """Her sekmede yöntem, kullanım, ipucu, formül, standart, kaynak ve hesap notu bulunmalı."""
        for tab in R.TABS:
            with self.subTest(tab=tab):
                belge = D.belge(tab)
                self.assertTrue(belge['yontem'], f'{tab}: yöntem yok')
                self.assertTrue(belge['kullanim'], f'{tab}: kullanım adımı yok')
                self.assertTrue(belge['ipuclari'], f'{tab}: ipucu yok')
                self.assertTrue(belge['notlar'], f'{tab}: hesap notu yok')
                self.assertTrue(belge['formuller'], f'{tab}: formül yok')
                self.assertTrue(belge['standartlar'], f'{tab}: standart yok')
                self.assertTrue(belge['kaynaklar'], f'{tab}: kaynak yok')
                for formul in belge['formuller']:
                    self.assertTrue(formul['ifade'], f'{tab}: ifadesiz formül')
                for not_ in belge['notlar']:
                    self.assertTrue(str(not_).strip(), f'{tab}: boş hesap notu')
                kodlar = [s['kod'].casefold() for s in belge['standartlar']]
                self.assertEqual(len(kodlar), len(set(kodlar)), f'{tab}: standart kodu tekrarı')
                basliklar = [k['baslik'].casefold() for k in belge['kaynaklar']]
                self.assertEqual(len(basliklar), len(set(basliklar)), f'{tab}: kaynak tekrarı')

    def test_guide_steps_target_simple_inputs(self):
        """Rehber adımları yalnızca basit girdilere ve sabit çapalara işaret etmeli."""
        belge = D.belge(2, 'isi-kaybi')
        self.assertTrue(belge['girdiler'], 'Isı kaybı girdi tablosu boş')
        self.assertTrue(belge['rehber'], 'Isı kaybı rehberi boş')
        basit = {g['ad'] for g in belge['girdiler']
                 if g['tip'] in ('sayı', 'tamsayı', 'metin', 'seçim', 'evet/hayır')}
        alan_adimlari = 0
        for adim in belge['rehber']:
            hedef = adim['hedef']
            self.assertTrue(adim['baslik'] and adim['metin'])
            self.assertTrue(hedef.startswith('[') or hedef.startswith('#'), hedef)
            if hedef.startswith('[data-field='):
                alan_adimlari += 1
                self.assertIn(hedef.split('"')[1], basit, hedef)
        self.assertGreaterEqual(alan_adimlari, 1)
        self.assertLessEqual(alan_adimlari, D.REHBER_GIRDI_SAYISI)
        # Araç sekmelerinde form şeması yok; rehber ön yüzdeki yedek adımlardan üretilir.
        self.assertEqual(D.belge(19)['rehber'], [])

    def test_unknown_tab_and_module(self):
        with self.assertRaises(KeyError):
            D.belge(999)
        with self.assertRaises(KeyError):
            D.belge('x')
        with self.assertRaises(KeyError):
            D.belge(2, 'bilinmeyen-modul')
        with self.assertRaises(KeyError):
            D.belge(18, 'isi-kaybi')


class DocsEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        S.DB = Path(cls.tmp.name) / 'docs.sqlite3'
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        cls.tmp.cleanup()

    def test_index(self):
        res = self.client.get('/api/web/docs')
        self.assertEqual(res.status_code, 200, res.text[:400])
        veri = res.json()
        self.assertEqual(veri['errors'], [])
        self.assertEqual(len(veri['tabs']), len(R.TABS))

    def test_module_document(self):
        res = self.client.get('/api/web/docs/2', params={'module': 'isi-kaybi'})
        self.assertEqual(res.status_code, 200, res.text[:400])
        veri = res.json()
        self.assertEqual(veri['modul'], 'isi-kaybi')
        self.assertTrue(veri['formuller'])
        self.assertTrue(veri['moduller'])

    def test_tab_document_without_module(self):
        res = self.client.get('/api/web/docs/18')
        self.assertEqual(res.status_code, 200, res.text[:400])
        self.assertEqual(res.json()['modul'], '')

    def test_errors(self):
        self.assertEqual(self.client.get('/api/web/docs/999').status_code, 404)
        self.assertEqual(self.client.get('/api/web/docs/2', params={'module': 'yok'}).status_code, 404)
        self.assertEqual(self.client.get('/api/web/docs/18', params={'module': 'isi-kaybi'}).status_code, 404)


class DocsFrontend(unittest.TestCase):
    def test_drawer_markup_and_assets(self):
        html = (ROOT / 'templates' / 'base.html').read_text(encoding='utf-8')
        for parca in ('id="docs-open"', 'id="docs-drawer"', 'id="docs-body"',
                      'id="docs-backdrop"', 'aria-controls="docs-drawer"', 'module_docs.js'):
            self.assertIn(parca, html)

    def test_drawer_script_and_hooks(self):
        js = (ROOT / 'static' / 'js' / 'module_docs.js').read_text(encoding='utf-8')
        self.assertIn("/api/web/docs/", js)
        self.assertIn('HarezmiDocs', js)
        self.assertIn('mek:module', js)
        css = (ROOT / 'static' / 'css' / 'workspace.css').read_text(encoding='utf-8')
        self.assertIn('.docs-drawer', css)
        self.assertIn('.formula-card', css)
        workspace = (ROOT / 'static' / 'js' / 'workspace.js').read_text(encoding='utf-8')
        self.assertIn('Yöntem ve formüller', workspace)
        self.assertIn("new CustomEvent('mek:module'", workspace)

    def test_guide_assets_and_hooks(self):
        """Adım adım rehber betiği, stilleri ve veri çapaları yerinde olmalı."""
        base = (ROOT / 'templates' / 'base.html').read_text(encoding='utf-8')
        self.assertIn('module_guide.js', base)
        self.assertIn('module_docs.js', base)
        rehber = (ROOT / 'static' / 'js' / 'module_guide.js').read_text(encoding='utf-8')
        for parca in ('HarezmiGuide', 'guide-bubble', 'guide-spot', 'guide-layer',
                      'mek:form-hazir', 'localStorage', 'Adım '):
            self.assertIn(parca, rehber)
        css = (ROOT / 'static' / 'css' / 'workspace.css').read_text(encoding='utf-8')
        for parca in ('.guide-layer', '.guide-spot', '.guide-bubble', '.guide-open',
                      '.guide-never', '.docs-cta'):
            self.assertIn(parca, css)
        js = (ROOT / 'static' / 'js' / 'module_docs.js').read_text(encoding='utf-8')
        self.assertIn('docs-cta', js)
        self.assertIn('HarezmiGuide.start', js)
        self.assertIn('girdiler', js)
        workspace = (ROOT / 'static' / 'js' / 'workspace.js').read_text(encoding='utf-8')
        self.assertIn("mek:form-hazir", workspace)
        self.assertIn('dataset.field', workspace)
        sekme1 = (ROOT / 'templates' / 'sekme1.html').read_text(encoding='utf-8')
        self.assertGreaterEqual(sekme1.count('data-tour='), 5)


if __name__ == '__main__':
    unittest.main(verbosity=2)
