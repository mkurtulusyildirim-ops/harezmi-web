import unittest,sys,io,copy,hashlib,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from backend.app.main import app
from backend.app import storage as S,registry as R,bim
from backend.app.heat_loss_report import build,audit
from fastapi.testclient import TestClient
from pypdf import PdfReader

class ReportTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.old=S.DB;S.DB=Path(cls.temp.name)/'report.sqlite3';cls.client=TestClient(app);cls.client.__enter__()
 @classmethod
 def tearDownClass(cls):cls.client.__exit__(None,None,None);S.DB=cls.old;cls.temp.cleanup()
 def record(self):
  inputs=R.schema('isi-kaybi')['example'];inputs['mahal_alan_m2']=20
  result=R.calculate('isi-kaybi',inputs)
  # Independent arithmetic for this explicitly defined reference case.
  self.assertAlmostEqual(result['toplam_w'],20*.5*23*1.12+1200*60*23/3600)
  return {'id':'report-id','module':'isi-kaybi','label':'Isı kaybı','created':'2026-11-15T09:00:00+00:00','input':inputs,'result':result}
 def test_readable_sections_and_result_unchanged(self):
  record=self.record();original=copy.deepcopy(record);pdf=build({'name':'Referans örnek'},record);reader=PdfReader(pdf);text='\n'.join(p.extract_text() for p in reader.pages)
  for heading in ['SONUÇ ÖZETİ','GİRDİLER VE KAYNAKLARI','HESAP ADIMLARI','TEKNİK EK','717,6']:self.assertIn(heading,text)
  self.assertEqual(len(reader.pages),4);self.assertEqual(record,original)
 def test_missing_sources_and_arithmetic_mismatch_visible(self):
  record=self.record();record['input'].pop('ic_sicaklik_c');record['result']['toplam_w']+=100
  checks=audit(record,None);self.assertTrue(any(tag=='SAYISAL FARK' for tag,_ in checks))
  text=''.join(p.extract_text() for p in PdfReader(build({'name':'Eksik veri'},record)).pages)
  self.assertIn('Kaydedilmedi',text);self.assertIn('SAYISAL FARK',text)
 def test_stale_model_and_source_not_hidden_in_appendix(self):
  record=self.record();ctx={'model_id':'old-model','model_sha256':'a'*64,'filename':'model.ifc','guid':'test-guid','ifc_schema':'IFC4','name':'Mahal A','ifc_type':'IfcSpace','storey':'Zemin','stale':True,'confirmed_by_user':True,'applied_fields':{'mahal_alan_m2':{'value':20,'source':'Qto.NetFloorArea','unit':'m²'}}}
  reader=PdfReader(build({'name':'Model değişimi'},record,ctx));text=''.join(p.extract_text() for p in reader.pages)
  self.assertIn('YENİDEN HESAP GEREKLİ',reader.pages[0].extract_text());self.assertIn('BIM: Qto.NetFloorArea',text);self.assertIn('test-guid',text)
 def test_long_names_and_multiple_elements_paginate(self):
  record=self.record();record['result']['elemanlar']=[{**record['result']['elemanlar'][0],'ad':'Uzun eleman adı '*15} for _ in range(45)]
  reader=PdfReader(build({'name':'Uzun proje adı '*20},record));self.assertGreater(len(reader.pages),4)
 def test_endpoint_downloads_new_template_without_new_result(self):
  r=self.record();rid=S.save_result('default',r['module'],r['label'],r['input'],r['result']);before=len(S.results('default'))
  response=self.client.get('/api/web/report/'+rid);self.assertEqual(response.status_code,200)
  self.assertIn('SONUÇ ÖZETİ',PdfReader(io.BytesIO(response.content)).pages[0].extract_text());self.assertEqual(len(S.results('default')),before)
if __name__=='__main__':unittest.main(verbosity=2)
