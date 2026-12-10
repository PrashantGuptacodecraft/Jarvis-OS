import base64, io, json, tempfile, time, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from jarvis.main import create_app
from jarvis.tools import Tools, ToolError
from jarvis.store import Store
from jarvis.advanced import allowed_document, extract_document, search_documents

class AdvancedTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();root=Path(self.tmp.name);data=root/'data';data.mkdir();ws=root/'workspace';ws.mkdir()
        self.cfg=SimpleNamespace(data=data,workspace=ws,provider='local',model='test',brave_key='',max_steps=8,port=8765,vision_model='')
        self.app=create_app(self.cfg)
    def tearDown(self):self.tmp.cleanup()
    def auth(self,c):c.headers['x-jarvis-token']=c.get('/api/bootstrap').json()['token']
    def wait(self,c,mid,status):
        for _ in range(160):
            m=c.get('/api/missions/'+mid).json()
            if m['status']==status:return m
            time.sleep(.025)
        self.fail(f'Expected {status}; got {m}')
    def test_local_workflow_two_approvals(self):
        with TestClient(self.app) as c:
            self.auth(c);mid=c.post('/api/missions',json={'objective':'workflow:\ncreate folder reports\nremember workflow approved\nlist files'}).json()['id']
            m=self.wait(c,mid,'waiting');self.assertEqual(m['pending']['name'],'make_directory');self.assertFalse((self.cfg.workspace/'reports').exists())
            c.post(f'/api/missions/{mid}/approval',json={'allow':True,'call_id':m['pending']['id']})
            for _ in range(160):
                n=c.get(f'/api/missions/{mid}').json()
                if n['status']=='waiting' and n['pending']['id']!=m['pending']['id']:break
                time.sleep(.025)
            self.assertEqual(n['pending']['name'],'remember');self.assertTrue((self.cfg.workspace/'reports').is_dir())
            c.post(f'/api/missions/{mid}/approval',json={'allow':True,'call_id':n['pending']['id']});m=self.wait(c,mid,'complete');self.assertEqual(len(json.loads(m['answer'])),3)
    def test_schedule_claim_once_and_pause(self):
        s=self.app.state.store;a=self.app.state.agent;past=(datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat();sid=s.add_schedule('test','time',5,past)
        mid=s.claim_schedule(a.initial_state);self.assertIsNotNone(mid);self.assertIsNone(s.claim_schedule(a.initial_state));self.assertEqual(s.rows('SELECT last_mission FROM schedules WHERE id=?',(sid,))[0]['last_mission'],mid)
        s.execute('UPDATE schedules SET next_run=?,enabled=0 WHERE id=?',(past,sid));self.assertIsNone(s.claim_schedule(a.initial_state));a.pool.shutdown()
    def test_live_scheduler(self):
        with TestClient(self.app) as c:
            self.auth(c);r=c.post('/api/schedules',json={'name':'Daily','objective':'time','interval_minutes':5,'start':datetime.now(timezone.utc).isoformat()});self.assertEqual(r.status_code,201);sid=r.json()['id']
            for _ in range(160):
                schedule=c.get('/api/schedules').json()[0]
                if schedule['last_mission']:break
                time.sleep(.025)
            self.assertIsNotNone(schedule['last_mission']);self.wait(c,schedule['last_mission'],'complete');self.assertEqual(c.patch('/api/schedules/'+sid,json={'enabled':False}).status_code,200);self.assertEqual(c.get('/api/schedules').json()[0]['enabled'],0)
            self.assertEqual(c.delete('/api/schedules/'+sid).json()['deleted'],True)
    def test_revision_hash_undo(self):
        t=Tools(self.cfg,Store(self.cfg.data/'revision.db'));p=self.cfg.workspace/'sample.py';p.write_bytes(b'print(1)\r\n');old=t.file_revision('sample.py')
        with self.assertRaises(ToolError):t.edit_file('sample.py','bad','print(2)')
        r=t.edit_file('sample.py',old['sha256'],'print(2)');self.assertTrue(r['verified']);self.assertEqual(p.read_text(),'print(2)');p.write_text('external')
        with self.assertRaises(ToolError):t.undo_edit(r['revision_id'])
        p.write_text('print(2)');self.assertTrue(t.undo_edit(r['revision_id'])['verified']);self.assertEqual(p.read_bytes(),b'print(1)\r\n')
        with self.assertRaises(ToolError):t.undo_edit(r['revision_id'])
    def test_search_and_protected_files(self):
        p=self.cfg.workspace;(p/'project.md').write_text('React project roadmap');(p/'.env').write_text('React secret');(p/'secret.txt').write_text('React secret');(p/'other.txt').write_text('notes');t=Tools(self.cfg,Store(self.cfg.data/'search.db'))
        self.assertEqual([r['path'] for r in t.search_documents('React')],['project.md']);self.assertIn('roadmap',t.read_document('project.md')['content'])
        for n in ['.env','secret.txt']:
            with self.assertRaises(ToolError):t.read_document(n)
        try:(p/'alias.md').symlink_to(p/'project.md')
        except OSError:return  # Windows may require developer mode for symlinks
        with self.assertRaises(ToolError):t.read_document('alias.md')
    def test_vision_consent_and_capture(self):
        with TestClient(self.app) as c:
            self.auth(c);body={'image':'data:image/png;base64,AAAA','question':'Explain','consent':False};self.assertEqual(c.post('/api/vision/analyze',json=body).status_code,403)
            body['consent']=True;self.assertEqual(c.post('/api/vision/analyze',json=body).status_code,422)
            with patch('jarvis.main.screenshot',return_value='data:image/jpeg;base64,AAAA'):
                self.assertIn('image',c.post('/api/vision/capture').json())
            with patch('jarvis.main.vision',return_value='image analysis'):
                self.assertEqual(c.post('/api/vision/analyze',json=body).json()['answer'],'image analysis')
    def test_stop_all(self):
        with TestClient(self.app) as c:
            self.auth(c);ids=[c.post('/api/missions',json={'objective':'remember '+str(i)}).json()['id'] for i in range(2)]
            for mid in ids:self.wait(c,mid,'waiting')
            self.assertEqual(c.post('/api/missions/stop-all').json()['cancelled'],2)
            for mid in ids:self.assertEqual(c.get('/api/missions/'+mid).json()['status'],'cancelled')
    def test_file_creation_local(self):
        with TestClient(self.app) as c:
            self.auth(c);mid=c.post('/api/missions',json={'objective':'create file sample.md\n# Sample\nHello'}).json()['id'];m=self.wait(c,mid,'waiting');c.post(f'/api/missions/{mid}/approval',json={'allow':True,'call_id':m['pending']['id']});self.wait(c,mid,'complete');self.assertEqual((self.cfg.workspace/'sample.md').read_text(),'# Sample\nHello')
if __name__=='__main__':unittest.main()
