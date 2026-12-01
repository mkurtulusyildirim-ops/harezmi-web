"""Gerçek HTTP uçlarıyla izole entegrasyon ve hesap/grafik kontrolleri."""
import sys,io,json,math,unittest,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from backend.app.main import app
from backend.app import storage as S,registry as R,visuals as V
from fastapi.testclient import TestClient
from pypdf import PdfReader
from PIL import Image

class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        S.DB=Path(cls.tmp.name)/'tests.sqlite3'
        cls.client=TestClient(app);cls.client.__enter__()
        cls.results={};cls.stats=dict(modules=0,pages=0,charts=0,diagrams=0,pdfs=0)

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None,None,None)
        Path(__file__).with_name('revision_test_results.json').write_text(json.dumps(cls.stats,ensure_ascii=False,indent=2),encoding='utf8')
        cls.tmp.cleanup()

    def test_01_pages(self):
        for tab in R.TABS:
            with self.subTest(tab=tab):
                res=self.client.get('/sekme'+str(tab));self.assertEqual(res.status_code,200);self.stats['pages']+=1

    def test_02_modules(self):
        self.assertFalse(R.ERRORS)
        for key in R.ITEMS:
            with self.subTest(module=key):
                schema=self.client.get('/api/web/schema/'+key)
                self.assertEqual(schema.status_code,200)
                res=self.client.post('/api/web/calculate/'+key,json=schema.json()['example'])
                if key=='havuz_motoru-havuz_kimyasal_hesapla':
                    self.assertEqual(res.status_code,403)
                    continue
                self.assertEqual(res.status_code,200,res.text[:500])
                self.results[key]=res.json();self.stats['modules']+=1

    def test_03_charts_diagrams(self):
        for key,value in self.results.items():
            with self.subTest(module=key):
                rid=value['id'];desc=self.client.get('/api/web/visuals/'+rid)
                self.assertEqual(desc.status_code,200)
                desc=desc.json()
                for i in range(len(desc['charts'])):
                    res=self.client.get('/api/web/graphics/'+rid+'/chart-'+str(i));self.assertEqual(res.status_code,200,res.text[:200] if res.status_code!=200 else '')
                    self.assertTrue(res.content.startswith(b'\x89PNG'))
                    im=Image.open(io.BytesIO(res.content));self.assertGreater(im.width,300);self.stats['charts']+=1
                for d in desc['diagrams']:
                    res=self.client.get('/api/web/graphics/'+rid+'/'+d['kind']);self.assertEqual(res.status_code,200,res.text[:500] if res.status_code!=200 else '')
                    self.assertTrue(res.content.startswith(b'\x89PNG'));self.stats['diagrams']+=1
                    if key in ['ahu-hucre','harici_vrf_hesapla']:
                        (Path(__file__).parent/(d['kind']+'_preview.png')).write_bytes(res.content)

    def test_04_pdf_reports(self):
        for key in ['isi-kaybi','isi-kazanci','ahu-hucre','harici_vrf_hesapla','genlesme','boru','boyler']:
            with self.subTest(module=key):
                res=self.client.get('/api/web/report/'+self.results[key]['id']);self.assertEqual(res.status_code,200)
                pdf=PdfReader(io.BytesIO(res.content));self.assertGreater(len(pdf.pages),0)
                report_text=''.join(p.extract_text() for p in pdf.pages)
                self.assertTrue(any(v in report_text for v in ('SONUÇLAR','SONUÇ ÖZETİ','SONUÃ‡LAR','SONUÃ‡ ÖZETÄ°')), report_text[:500]);self.stats['pdfs']+=1

    def test_05_numeric_chains(self):
        # Radyatör bağlantısında 1500 W / 10 K → 0.129 m³/h (1000 kat hata yok).
        result=self.results['baglanti']['result']
        self.assertAlmostEqual(result['debi_m3h'],1500/(4180*10)*3.6,places=6)
        # Boyler: masaüstü kişi sayısına göre 0.70 eşzamanlılık (önceki webde sabit 0.30 idi).
        result=self.results['boyler']['result'];self.assertEqual(result['girdiler']['Eş Zamanlı'],.7)
        # Isı pompası, kazan, radyatör ve eşanjör gerçek işlem adımları üretir.
        for key in ['isi-pompasi','kazan','radyator','esanjör','baglanti','boyler','akumulasyon']:
            self.assertGreater(len(self.results[key]['result']['hesap_adimlari']),2,key)
        # Kütlesel debi: özgül ısı, yoğunluk ve seçilen sıcaklık rejimi tam kullanılır.
        b=self.results['boru']['result'];h=b['hatlar'][0]
        self.assertAlmostEqual(h['debi_m3h'],25000/(4197*20)/971.8*3600,places=8)
        self.assertAlmostEqual(b['emniyetli_kayip_mss'],b['toplam_sistem_kayip_mss']*1.1,places=8)
        r=self.results['isi-kazanci']['result']
        for k in ['saatlik_w','saatlik_duvar_w','saatlik_gunes_w','saatlik_ic_yuk_w']:self.assertEqual(len(r[k]),24)
        self.assertAlmostEqual(r['serpantin_toplam_kw'],r['serpantin_duyulur_kw']+r['serpantin_gizli_kw'],places=6)

    def test_06_project_isolation(self):
        p=self.client.post('/api/web/projects',json={'name':'İkinci test projesi'}).json()
        self.assertEqual(self.client.get('/api/web/results',headers={'X-Project-ID':p['id']}).json(),[])
        self.assertEqual(self.client.get('/api/web/visuals/'+self.results['kazan']['id'],headers={'X-Project-ID':p['id']}).status_code,404)
        self.assertEqual(self.client.post('/api/web/calculate/kazan',json={'isi_yuku_w':-1}).status_code,422)

    def test_07_u_motor(self):
        from core.hesap_motoru import UValueCalculator
        payload=dict(proje_adi='U testi',sehir='İSTANBUL',bilesen_tipi='1- Dış Duvar',kod='DD1',katmanlar=[dict(kod='Test',d_cm=20,lamda=.5),dict(kod='Test2',d_cm=5,lamda=.04)],saydamlar=[])
        res=self.client.post('/api/sekme1/hesapla',json=payload);self.assertEqual(res.status_code,200,res.text)
        expected=1/(.13+.04+.2/.5+.05/.04)
        self.assertAlmostEqual(res.json()['u_val'],expected,places=9)
        self.assertEqual(len(res.json()['hesap_adimlari']),6)
        self.assertEqual(self.client.post('/api/sekme1/hesapla',json={**payload,'katmanlar':[]}).status_code,422)
        self.assertEqual(self.client.post('/api/sekme1/kaydet',json=dict(islem='bilesen',kod='DD1',icerik=payload)).status_code,200)

    def test_08_file_inspection(self):
        import ezdxf
        doc=ezdxf.new();doc.layers.new('TEST_KANAL');doc.modelspace().add_line((0,0),(10,5),dxfattribs={'layer':'TEST_KANAL'});text=io.StringIO();doc.write(text)
        res=self.client.post('/api/web/inspect/dxf',files={'file':('test.dxf',text.getvalue().encode(),'application/dxf')})
        self.assertEqual(res.status_code,200,res.text);self.assertEqual(res.json()['varliklar']['LINE'],1)
        report=self.client.get('/api/web/report/'+self.results['isi-kaybi']['id'])
        res=self.client.post('/api/web/inspect/pdf',files={'file':('test.pdf',report.content,'application/pdf')})
        self.assertEqual(res.status_code,200,res.text);self.assertGreater(res.json()['sayfa_sayisi'],0)
        self.assertEqual(self.client.post('/api/web/inspect/pdf',files={'file':('bad.pdf',b'not-pdf','application/pdf')}).status_code,422)

    def test_09_desktop_import(self):
        source=dict(proje_kunyesi=dict(kurumsal_proje_adi='Aktarım örneği',sehir='İSTANBUL',kat_sayisi=3),bilesenler={'DD1':.4},detaylar={'DD1':dict(katmanlar=[dict(kod='TEST',d='10',lamda='0.04')])},saydamlar={},mahaller={'Oda 1':dict(metadata={'ti':20},alan=30,yukseklik=3,elemanlar=[dict(kod='DD1',yon='Kuzey',l=4,h=3,adet=1,bosluk=2,u=.4)],hesap_ozeti={'toplam_isi':500})})
        res=self.client.post('/api/web/import',files={'file':('masaustu.json',json.dumps(source,ensure_ascii=False).encode(),'application/json')})
        self.assertEqual(res.status_code,201,res.text);project=res.json()
        self.assertEqual(project['data']['mahaller'][0]['ad'],'Oda 1')
        self.assertEqual(project['data']['u_kutuphane']['bilesenler']['DD1']['katmanlar'][0]['d_cm'],10)
        inputs=project['data']['mahaller'][0]['isi_kaybi_girdisi'];self.assertEqual(inputs['elemanlar'][0]['yon'],'K')
        res=self.client.post('/api/web/calculate/isi-kaybi',json=inputs,headers={'X-Project-ID':project['id']})
        self.assertEqual(res.status_code,200,res.text);self.assertAlmostEqual(res.json()['result']['elemanlar'][0]['net_alan_m2'],10)

    def test_10_design_save_and_reopen(self):
        schema=self.client.get('/api/web/schema/vrf-tasarim').json();inputs=schema['example']
        revision=self.client.get('/api/web/project').json()['revision']
        res=self.client.put('/api/web/design/vrf-tasarim',json={'inputs':inputs,'revision':revision})
        self.assertEqual(res.status_code,200,res.text)
        saved=self.client.get('/api/web/design/vrf-tasarim').json()
        self.assertEqual(saved['inputs']['sistem']['kok_grup']['alt_gruplar'][1]['ad'],'Kat 2')
        recalculated=self.client.post('/api/web/calculate/vrf-tasarim',json=saved['inputs'])
        self.assertEqual(recalculated.status_code,200,recalculated.text)
        result=recalculated.json()['result'];self.assertEqual(len(result['hesap_adimlari']),8)
        self.assertTrue(result['borulama']['hiyerarsi_kullanildi']);self.assertEqual(result['mahal_sayisi'],4)
        self.assertEqual(self.client.put('/api/web/design/vrf-tasarim',json={'inputs':inputs,'revision':revision}).status_code,409)
        export=self.client.get('/api/web/export').json()
        self.assertIn('vrf-tasarim',export['data']['designs'])

    def test_11_channel_coordinates_and_cycles(self):
        inputs=self.client.get('/api/web/schema/hava-hesapla_v6').json()['example']
        system=inputs['sistem'];system['dugumler']={'R':{'id':'R','x':0,'y':0,'z':0},'D1':{'id':'D1','x':3,'y':4,'z':2}}
        res=self.client.post('/api/web/calculate/hava-hesapla_v6',json=inputs)
        self.assertEqual(res.status_code,200,res.text);self.assertEqual(res.json()['result']['sistem']['dugumler']['D1']['x'],3)
        system['segmentler'][0]['dal_kaynagi']=3
        self.assertEqual(self.client.post('/api/web/calculate/hava-hesapla_v6',json=inputs).status_code,422)

    def test_12_ahu_order_matches_diagram_input(self):
        inputs=self.client.get('/api/web/schema/ahu-hucre').json()['example']
        cells=inputs['ks']['hucreler'];cells.reverse()
        for i,c in enumerate(cells):c['sira']=i
        res=self.client.post('/api/web/calculate/ahu-hucre',json=inputs)
        self.assertEqual(res.status_code,200,res.text)
        self.assertEqual([c['tip'] for c in res.json()['result']['hucre_sonuclari']],[c['tip'] for c in cells])

if __name__=='__main__':
    program=unittest.main(verbosity=2,exit=False)
    stats={**getattr(Integration,'stats',{}),'success':program.result.wasSuccessful(),'tests_run':program.result.testsRun,'failures':len(program.result.failures),'errors':len(program.result.errors)}
    Path(__file__).with_name('revision_test_results.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    sys.exit(0 if program.result.wasSuccessful() else 1)
