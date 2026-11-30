"""Regression checks for report entitlement, clean startup and catalogue isolation."""
import os,sys,tempfile,unittest,subprocess,json,threading,concurrent.futures
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'backend')]
from backend.app import storage as S,commercial as C,registry as R,catalog_manager as CM
from fastapi import HTTPException

class ReleaseSafety(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old_db=S.DB;S.DB=Path(self.tmp.name)/'test.sqlite3';S.init();R.load()
  self.token=C.USER.set('release-audit');self.project=S.create_project('Release tests')['id']
 def tearDown(self):C.USER.reset(self.token);S.DB=self.old_db;self.tmp.cleanup()
 def draft(self,n):return S.save_result(self.project,'kazan','Test',{'case':n},{'value':n},consume_quota=False)
 def used(self):
  with S.connect() as c:return c.execute('SELECT count(*) FROM report_usage WHERE user_id=?',('release-audit',)).fetchone()[0]
 def test_unlimited_drafts_and_three_issued_reports(self):
  ids=[self.draft(i) for i in range(8)];self.assertEqual(self.used(),0)
  for rid in ids[:3]:S.issue_reports(self.project,[rid])
  self.assertEqual(self.used(),3)
  S.issue_reports(self.project,[ids[0]]);self.assertEqual(self.used(),3)
  with self.assertRaises(HTTPException) as e:S.issue_reports(self.project,[ids[3]])
  self.assertEqual(e.exception.status_code,402)
 def test_delete_does_not_refund_and_same_input_reissue_is_free(self):
  ids=[self.draft(i) for i in range(4)];S.issue_reports(self.project,ids[:3]);S.delete_result(self.project,ids[0])
  self.assertEqual(self.used(),3)
  with self.assertRaises(HTTPException):S.issue_reports(self.project,[ids[3]])
  recreated=self.draft(0);S.issue_reports(self.project,[recreated]);self.assertEqual(self.used(),3)
  self.assertIsNotNone(S.get_result(self.project,recreated))
 def test_aggregate_issuance_rolls_back_on_quota_failure(self):
  ids=[self.draft(i) for i in range(4)]
  with self.assertRaises(HTTPException):S.issue_reports(self.project,ids)
  self.assertEqual(self.used(),0)
 def test_archived_report_download_is_free_in_later_month(self):
  rid=self.draft(0);S.issue_reports(self.project,[rid]);self.assertEqual(self.used(),1)
  with patch.object(C,'month',return_value='2099-01'):S.issue_reports(self.project,[rid])
  self.assertEqual(self.used(),1)
 def test_cross_user_cannot_issue_report(self):
  rid=self.draft(0);token=C.USER.set('stranger')
  try:
   with self.assertRaises(HTTPException) as e:S.issue_reports(self.project,[rid])
   self.assertEqual(e.exception.status_code,404)
  finally:C.USER.reset(token)
 def test_calculation_http_is_free_and_pdf_charges(self):
  from backend.app.main import app
  from fastapi.testclient import TestClient
  env={'HAREZMI_MODE':'production','HAREZMI_GATEWAY_SECRET':'T'*40,'MEK_PILOT_USERS':'release-audit','MEK_PILOT_MODULES':'kazan'}
  headers={'X-Harezmi-Gateway':'T'*40,'X-Harezmi-User':'release-audit','X-Project-ID':self.project}
  with patch.dict(os.environ,env):
   client=TestClient(app);ids=[]
   for i in range(5):
    payload=R.schema('kazan')['example'];payload['isi_yuku_w']=20000+i*1000
    response=client.post('/api/web/calculate/kazan',json=payload,headers=headers)
    self.assertEqual(response.status_code,200,response.text);ids.append(response.json()['id'])
   self.assertEqual(self.used(),0)
   for rid in ids[:3]:
    response=client.get('/api/web/report/'+rid,headers=headers);self.assertEqual(response.status_code,200,response.text[:200])
   self.assertEqual(client.get('/api/web/report/'+ids[3],headers=headers).status_code,402)
   self.assertEqual(client.get('/api/web/report/'+ids[0],headers=headers).status_code,200)
 def test_catalogues_are_isolated_in_concurrent_and_nested_contexts(self):
  from data.references import menfez_katalog as K
  original=json.dumps(K.MENFEZ_KATALOG,sort_keys=True);barrier=threading.Barrier(2)
  def project(tag):return {'data':{'menfez_katalogu':{tag:{'test':[{'kod':tag}]}}}}
  def run(tag,other):
   with CM.motora_uygula(project(tag)):
    barrier.wait(timeout=3)
    return (bool(K.urun_ara(tag,'test')),bool(K.urun_ara(other,'test')))
  with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
   a=pool.submit(run,'AUDIT_A','AUDIT_B');b=pool.submit(run,'AUDIT_B','AUDIT_A')
   self.assertEqual(a.result(),(True,False));self.assertEqual(b.result(),(True,False))
  with CM.motora_uygula(project('AUDIT_A')):
   with CM.motora_uygula(project('AUDIT_B')):self.assertFalse(K.urun_ara('AUDIT_A','test'))
   self.assertTrue(K.urun_ara('AUDIT_A','test'))
  self.assertEqual(json.dumps(K.MENFEZ_KATALOG,sort_keys=True),original)
 def test_unvalidated_chemical_engine_cannot_be_enabled_in_production(self):
  from backend.app import mek_pilot as P
  with patch.dict(os.environ,{'HAREZMI_MODE':'production','MEK_PILOT_MODULES':'havuz_motoru-havuz_kimyasal_hesapla'}):
   with self.assertRaises(HTTPException) as e:P.require_module('havuz_motoru-havuz_kimyasal_hesapla')
   self.assertEqual(e.exception.detail['code'],'engineering_validation_pending')
   self.assertNotIn('havuz_motoru-havuz_kimyasal_hesapla',P.allowed_modules())
 def test_grille_never_falls_back_to_noise_failing_product(self):
  from core.engines.havalandirma_motoru import HavalandirmaMotoru
  project={'data':{'menfez_katalogu':{'AUDIT_NOISE':{'test':[{'kod':'NOISY','q_min':50,'q_max':150,'nr':80,'en':300,'boy':200}]}}}}
  with CM.motora_uygula(project):
   with self.assertRaisesRegex(ValueError,'urun secilmedi'):HavalandirmaMotoru().menfez_sec('AUDIT_NOISE','test',100,max_nr=20)
 def test_fresh_startup_backup_can_be_restored(self):
  code="""import sys,sqlite3
from pathlib import Path
from backend.app import storage as S
S.ROOT=Path(sys.argv[1]);S.DB=S.ROOT/'data'/'web_projects.sqlite3'
S.init()
backup=next((S.ROOT/'data'/'backups').glob('*.sqlite3'))
c=sqlite3.connect(backup)
try:
 assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 assert c.execute('SELECT count(*) FROM projects').fetchone()[0]>=1
finally:
 c.close()
print('BACKUP_OK')
"""
  env={**os.environ,'PYTHONPATH':str(ROOT)+os.pathsep+str(ROOT/'backend'),'PYTHONDONTWRITEBYTECODE':'1'}
  r=subprocess.run([sys.executable,'-c',code,self.tmp.name],cwd=ROOT,env=env,capture_output=True,text=True,timeout=45)
  self.assertEqual(r.returncode,0,r.stderr);self.assertIn('BACKUP_OK',r.stdout)

if __name__=='__main__':unittest.main()
