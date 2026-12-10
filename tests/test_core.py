import json, tempfile, time, unittest
from pathlib import Path
from types import SimpleNamespace
from fastapi.testclient import TestClient
from jarvis.main import create_app
from jarvis.tools import Tools, ToolError
from jarvis.store import Store

class FakeModel:
    def complete(self,messages,tools):
        if any(m['role']=='tool' for m in messages):
            return {'role':'assistant','content':'Tool result: '+messages[-1]['content']}
        return {'role':'assistant','content':'','tool_calls':[{'id':'write-1','type':'function','function':{'name':'write_file','arguments':json.dumps({'path':'report.md','content':'# Verified report'})}}]}

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); root=Path(self.tmp.name); data=root/'data'; data.mkdir(); workspace=root/'workspace';workspace.mkdir()
        self.cfg=SimpleNamespace(data=data,workspace=workspace,provider='local',model='test',brave_key='',max_steps=5,port=8765)
    def tearDown(self):self.tmp.cleanup()
    def connect(self,app):
        c=TestClient(app);c.__enter__();self.addCleanup(c.__exit__,None,None,None);c.headers['x-jarvis-token']=c.get('/api/bootstrap').json()['token'];return c
    def poll(self,c,mid,status):
        for i in range(100):
            m=c.get('/api/missions/'+mid).json()
            if m['status']==status:return m
            if m['status'] in ('failed','cancelled','interrupted','complete') and status!=m['status']:self.fail(str(m))
            time.sleep(.025)
        self.fail('Timeout waiting for '+status)
    def mission(self,c,objective):return c.post('/api/missions',json={'objective':objective}).json()['id']
    def test_dashboard_and_security(self):
        with TestClient(create_app(self.cfg)) as c:
            self.assertEqual(c.get('/').status_code,200);self.assertEqual(c.get('/static/app.js').status_code,200)
            self.assertEqual(c.get('/api/missions').status_code,403)
            self.assertEqual(c.get('/api/bootstrap',headers={'host':'attacker.example'}).status_code,403)
            self.assertEqual(c.get('/api/bootstrap',headers={'origin':'https://attacker.example'}).status_code,403)
    def test_local_and_memory_approval(self):
        with TestClient(create_app(self.cfg)) as c:
            c.headers['x-jarvis-token']=c.get('/api/bootstrap').json()['token']
            mid=self.mission(c,'system info');m=self.poll(c,mid,'complete');self.assertIn('disk_free_gb',m['answer'])
            mid=self.mission(c,'remember I prefer TypeScript');m=self.poll(c,mid,'waiting');self.assertEqual(c.get('/api/memories').json(),[])
            self.assertEqual(c.post('/api/missions/'+mid+'/approval',json={'allow':True,'call_id':'wrong'}).status_code,409)
            self.assertEqual(c.post('/api/missions/'+mid+'/approval',json={'allow':True,'call_id':m['pending']['id']}).status_code,200)
            self.poll(c,mid,'complete');self.assertEqual(c.get('/api/memories').json()[0]['text'],'I prefer TypeScript')
            mid=self.mission(c,'recall TypeScript');self.assertIn('I prefer TypeScript',self.poll(c,mid,'complete')['answer'])
    def test_deny_and_cancel(self):
        with TestClient(create_app(self.cfg)) as c:
            c.headers['x-jarvis-token']=c.get('/api/bootstrap').json()['token']
            mid=self.mission(c,'remember private');m=self.poll(c,mid,'waiting');c.post('/api/missions/'+mid+'/approval',json={'allow':False,'call_id':m['pending']['id']});self.assertIn('denied',self.poll(c,mid,'complete')['answer']);self.assertEqual(c.get('/api/memories').json(),[])
            mid=self.mission(c,'remember cancelled');m=self.poll(c,mid,'waiting');self.assertEqual(c.post('/api/missions/'+mid+'/cancel').status_code,200);self.assertEqual(c.get('/api/missions/'+mid).json()['status'],'cancelled')
    def test_model_tool_execution(self):
        self.cfg.provider='compatible'
        with TestClient(create_app(self.cfg,FakeModel())) as c:
            c.headers['x-jarvis-token']=c.get('/api/bootstrap').json()['token'];mid=self.mission(c,'Create a report');m=self.poll(c,mid,'waiting');p=self.cfg.workspace/'report.md';self.assertFalse(p.exists());c.post('/api/missions/'+mid+'/approval',json={'allow':True,'call_id':m['pending']['id']});m=self.poll(c,mid,'complete');self.assertEqual(p.read_text(),'# Verified report');self.assertIn('true',m['answer']);self.assertTrue(any(e['kind']=='tool_result' for e in m['events']))
    def test_path_and_no_overwrite(self):
        tools=Tools(self.cfg,Store(self.cfg.data/'test.db'))
        for p in ['../outside.txt',str(self.cfg.data/'outside.txt')]:
            with self.assertRaises(ToolError):tools.write_file(p,'test')
        with self.assertRaises(ToolError):tools.write_file('bad.exe','test')
        self.assertTrue(tools.write_file('safe.txt','hello')['verified'])
        with self.assertRaises(FileExistsError):tools.write_file('safe.txt','overwritten')
        self.assertEqual(tools.read_file('safe.txt')['content'],'hello')
    def test_reminder_skill_and_recovery(self):
        app=create_app(self.cfg);s=app.state.store;mid=s.create('old mission',{'pending':[]});s.update(mid,'running');
        with TestClient(app) as c:
            c.headers['x-jarvis-token']=c.get('/api/bootstrap').json()['token'];self.assertEqual(c.get('/api/missions/'+mid).json()['status'],'interrupted')
            self.assertEqual(c.post('/api/reminders',json={'text':'test','due':'2026-12-10T10:00:00+05:30'}).status_code,201)
            self.assertEqual(c.get('/api/reminders').json()[0]['due'],'2026-12-10T04:30:00+00:00')
            self.assertEqual(c.post('/api/skills',json={'name':'List','objective':'list files'}).status_code,201);self.assertEqual(c.get('/api/skills').json()[0]['name'],'List')

if __name__=='__main__':unittest.main()
