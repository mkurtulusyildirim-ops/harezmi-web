import sys,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from backend.app import storage as S,registry as R
from backend.app.main import app
from fastapi.testclient import TestClient

class Pilot(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.old=S.DB;S.DB=Path(cls.tmp.name)/'test.db';cls.client=TestClient(app);cls.client.__enter__()
 @classmethod
 def tearDownClass(cls):cls.client.__exit__(None,None,None);S.DB=cls.old;cls.tmp.cleanup()
 def test_access_and_module_gate(self):
  key='x'*40;headers={'X-Harezmi-Gateway':key,'X-Harezmi-User':'alice'}
  with patch.dict(os.environ,{'HAREZMI_MODE':'production','HAREZMI_GATEWAY_SECRET':key,'MEK_PILOT_USERS':'alice','MEK_PILOT_MODULES':'isi-kaybi'}):
   self.assertEqual(self.client.get('/api/web/catalog').status_code,401)
   self.assertEqual(self.client.get('/api/web/catalog',headers={**headers,'X-Harezmi-User':'bob'}).status_code,403)
   self.assertEqual(self.client.get('/api/web/catalog',headers=headers).json()['modules'][0]['key'],'isi-kaybi')
   project=self.client.post('/api/web/projects',headers=headers,json={'name':'Pilot','data':{}}).json()['id'];headers['X-Project-ID']=project
   blocked=next(k for k in R.ITEMS if k!='isi-kaybi')
   self.assertEqual(self.client.post('/api/web/calculate/'+blocked,headers=headers,json={}).status_code,403)
   # Gate is inside the shared engine, covering BIM and generic routes alike.
   from backend.app.mek_pilot import require_module
   from fastapi import HTTPException
   with self.assertRaises(HTTPException):require_module('u-hesabi')
  with patch.dict(os.environ,{'HAREZMI_MODE':'production','HAREZMI_GATEWAY_SECRET':key,'MEK_PILOT_USERS':'','MEK_PILOT_MODULES':''}):
   self.assertEqual(self.client.get('/api/web/catalog',headers=headers).status_code,403)
 def test_ui_locale_does_not_change_math(self):
  schema=R.schema('isi-kaybi');body=schema['example']
  p=self.client.post('/api/web/projects',json={'name':'Locale test','data':{}}).json()['id'];headers={'X-Project-ID':p}
  outputs=[self.client.post('/api/web/calculate/isi-kaybi?lang='+lang,headers=headers,json=body).json() for lang in ['tr','en','de']]
  self.assertTrue(all('result' in x for x in outputs),outputs)
  self.assertEqual(outputs[0]['result'],outputs[1]['result']);self.assertEqual(outputs[1]['result'],outputs[2]['result'])
  page=self.client.get('/sekme2').text;self.assertIn('mek-language',page);self.assertIn('MEK',page)

if __name__=='__main__':unittest.main(verbosity=2)
