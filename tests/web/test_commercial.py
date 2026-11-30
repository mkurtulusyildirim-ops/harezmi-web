import sys,tempfile,unittest,concurrent.futures,os
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
sys.path.insert(0,str(root/'backend'))
from backend.app import storage as S,commercial as C,registry as R
from fastapi import HTTPException
class Tests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.old=S.DB;S.DB=Path(self.temp.name)/'test.db';S.init();self.token=C.USER.set('alice');R.load();self.p=S.create_project('Alice')['id']
 def tearDown(self):C.USER.reset(self.token);S.DB=self.old;self.temp.cleanup()
 def save(self,i):return S.save_result(self.p,'u-hesabi','Test',{'proje_adi':'Test','sehir':'İstanbul','bilesen_tipi':'Duvar','kod':str(i),'katmanlar':[],'saydamlar':[]},{'value':i})
 def test_limit_and_redownload(self):
  first=self.save(1);self.assertEqual(first,self.save(1));self.save(2);self.save(3)
  with self.assertRaises(HTTPException) as e:self.save(4)
  self.assertEqual(e.exception.status_code,402);self.assertIsNotNone(S.get_result(self.p,first))
 def test_ownership(self):
  C.USER.set('bob');self.assertEqual(S.list_projects(),[])
  with self.assertRaises(HTTPException):S.get_project(self.p)
  with self.assertRaises(HTTPException):S.update_project(self.p,'stolen',{},1)
 def test_next_month(self):
  for i in range(3):self.save(i)
  old=C.month;C.month=lambda:'2099-01'
  try:self.save(4)
  finally:C.month=old
 def test_concurrent_limit(self):
  def attempt(i):
   token=C.USER.set('alice')
   try:self.save(i);return True
   except HTTPException as e:self.assertEqual(e.status_code,402);return False
   finally:C.USER.reset(token)
  with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:out=list(pool.map(attempt,range(12)))
  self.assertEqual(sum(out),3)
 def test_per_tab(self):
  for i in range(3):self.save(i)
  key=next(k for k,v in R.ITEMS.items() if v['tab']==2)
  S.save_result(self.p,key,'Other',{},{} )
 def test_payment_idempotency_and_first_cohort(self):
  with S.connect() as c:C.activate_verified_payment(c,'verified-event','alice','starter','2099-01-01T00:00:00+00:00',9900)
  with S.connect() as c:C.activate_verified_payment(c,'verified-event','alice','starter','2099-01-01T00:00:00+00:00',9900)
  with S.connect() as c:
   self.assertEqual(c.execute('SELECT count(*) FROM paid_members').fetchone()[0],1)
   self.assertEqual(C.plan(c),'starter')
  for i in range(20):self.save(i)
  with self.assertRaises(HTTPException):self.save(21)
 def test_second_cohort_needs_new_prices(self):
  with S.connect() as c:c.execute('INSERT INTO paid_members VALUES(?,?,?)',('last',1000,1))
  with self.assertRaises(ValueError):
   with S.connect() as c:C.activate_verified_payment(c,'event','alice','starter','2099-01-01T00:00:00+00:00',9900)
  with S.connect() as c:self.assertEqual(c.execute('SELECT count(*) FROM subscriptions').fetchone()[0],0)
 def test_thermal_bridge_units(self):
  from core.engines.ts2164_motoru import TS2164HesaplamaMotoru as T
  for dt in (20,40):
   out=T.eleman_isi_kaybi_hesapla(10,1,dt,psi=.1,psi_uzunluk=10,chi=.2,chi_adet=2)
   self.assertAlmostEqual(out['kopru_ek'],1.4*dt)
 def test_bonus_after_regular_and_carries_months(self):
  token=C.BONUS.set({'1':2})
  try:
   for i in range(4):self.save(i)
   with S.connect() as c:self.assertEqual(C.status(c)['bonus_remaining']['1'],1)
   self.save(3)
   old=C.month;C.month=lambda:'2099-02'
   try:
    for i in range(4,8):self.save(i)
    with self.assertRaises(HTTPException):self.save(8)
   finally:C.month=old
  finally:C.BONUS.reset(token)
 def test_gateway_fail_closed(self):
  from backend.app.main import app
  from fastapi.testclient import TestClient
  old=dict(os.environ)
  try:
   os.environ['HAREZMI_MODE']='production';os.environ['HAREZMI_GATEWAY_SECRET']='x'*40;os.environ['MEK_PILOT_USERS']='alice,bob';os.environ['MEK_PILOT_MODULES']='u-hesabi'
   client=TestClient(app)
   self.assertEqual(client.get('/api/web/projects',headers={'X-Harezmi-User':'alice'}).status_code,401)
   h={'X-Harezmi-User':'bob','X-Harezmi-Gateway':'x'*40}
   self.assertEqual(client.get('/api/web/projects',headers=h).json(),[])
  finally:os.environ.clear();os.environ.update(old)
 def test_public_u_pdf_cannot_bypass_quota(self):
  from backend.app.main import app
  from fastapi.testclient import TestClient
  old=dict(os.environ)
  try:
   os.environ['HAREZMI_MODE']='production';os.environ['HAREZMI_GATEWAY_SECRET']='x'*40;os.environ['MEK_PILOT_USERS']='alice';os.environ['MEK_PILOT_MODULES']='u-hesabi'
   h={'X-Harezmi-User':'alice','X-Harezmi-Gateway':'x'*40,'X-Project-ID':self.p}
   payload=dict(proje_adi='U testi',sehir='İSTANBUL',bilesen_tipi='1- Dış Duvar',kod='DD1',katmanlar=[dict(kod='Test',d_cm=20,lamda=.5)],saydamlar=[],u_val=999)
   client=TestClient(app)
   response=client.post('/api/sekme1/pdf',json=payload,headers=h)
   self.assertEqual(response.status_code,200,response.text[:100] if response.status_code!=200 else '')
   self.assertTrue(response.content.startswith(b'%PDF'))
   self.save(2);self.save(3)
   response=client.post('/api/sekme1/pdf',json={**payload,'kod':'DD2'},headers=h)
   self.assertEqual(response.status_code,402)
   self.assertEqual(client.post('/api/sekme1/pdf',json=payload,headers=h).status_code,200)
  finally:os.environ.clear();os.environ.update(old)
if __name__=='__main__':unittest.main(verbosity=2)
