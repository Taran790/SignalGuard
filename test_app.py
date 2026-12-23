"""Run with python -m unittest. Never accesses actual user data."""
import os, tempfile, unittest, secrets
from pathlib import Path
tmp=tempfile.TemporaryDirectory()
os.environ['DATA_DIR']=tmp.name
os.environ.pop('LOCAL_DEMO',None)
from app import app, sessions, limiter
class WebTest(unittest.TestCase):
    def setUp(self):
        self.c=app.test_client()
        limiter.clear()
        self.user=dict(email='reader@example.org',password=secrets.token_urlsafe(24))
        self.h={'X-SignalGuard':'1','Origin':'https://localhost'}
    def post(self,path,obj):
        return self.c.post(path,json=obj,headers=self.h,base_url='https://localhost')
    def test_login(self):
        for p in ['/history','/research.pdf','/model.js','/status','/session','/paper-1.jpg']:
            self.assertEqual(self.c.get(p).status_code,401)
        self.assertEqual(self.post('/register',dict(self.user,email='invalid')).status_code,400)
        r=self.post('/register',self.user)
        self.assertEqual(r.status_code,200)
        for k in ['Secure','HttpOnly','SameSite=Lax']:self.assertIn(k,r.headers['Set-Cookie'])
        self.assertEqual(self.post('/register',self.user).status_code,409)
        self.assertEqual(self.c.post('/logout',json={}).status_code,403)
        self.assertEqual(self.c.post('/logout',headers={**self.h,'Origin':'https://other.example'},json={}).status_code,403)
        scans=[dict(name='Demo',chat=[[0,'private example text'],[1,'Hello']],score=55,date='Today')]
        self.assertEqual(self.post('/history',scans).status_code,200)
        for f in Path(tmp.name).glob('*'):
            for secret in [self.user['email'],self.user['password'],'private example text']:self.assertNotIn(secret.encode(),f.read_bytes())
        self.assertEqual(self.post('/logout',{}).status_code,200)
        self.assertEqual(self.c.get('/session').status_code,401)
        self.assertEqual(self.post('/register',dict(self.user,email='another@example.org')).status_code,200)
        self.assertEqual(self.c.get('/history').json['scans'],[])
        sessions.clear()
        self.assertEqual(self.post('/login',dict(self.user,password=secrets.token_urlsafe(20))).status_code,401)
        self.assertEqual(self.post('/login',self.user).status_code,200)
        self.assertEqual(self.c.get('/history').json['scans'],scans)
        for name in ['research.pdf','app.js','model.js']+[f'paper-{n}.jpg' for n in range(1,9)]:
            with self.c.get('/'+name) as r:self.assertEqual(r.status_code,200)
        self.assertEqual(self.c.get('/app.py').status_code,404)
        self.assertEqual(self.post('/predict',dict(k=10,rows=[])).status_code,400)
        if os.getenv('TEST_MODELS'):
            self.assertEqual(self.c.get('/status').json['available'],[2,5,10])
            for k in [2,5,10]:
                result=self.post('/predict',dict(k=k,rows=[[i%2,'Hello there'] for i in range(k)])).json
                self.assertEqual(result['k'],k)
                self.assertTrue(0<=result['prob']<=1)
                print('Verified',k,'messages',result['ms'],'ms')


