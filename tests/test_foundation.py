import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from desktop import desktop_server
from jarvis.agent import Model
from jarvis.config import Settings
from jarvis.instance import instance_lock
from jarvis.backup import backup_database
from jarvis.store import Store
from jarvis.tools import Tools, ToolError
from jarvis.main import create_app


class FoundationTests(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        clean_env = {
            k: v for k, v in os.environ.items()
            if not k.startswith('JARVIS_') and k not in {'GEMINI_API_KEY', 'OPENAI_API_KEY', 'BRAVE_SEARCH_API_KEY'}
        }
        clean_env.update({
            'JARVIS_DATA_DIR': str(root / 'data'), 'JARVIS_WORKSPACE': str(root / 'workspace'),
            'JARVIS_PROVIDER': 'gemini', 'JARVIS_API_KEY': 'other-provider',
            'JARVIS_BASE_URL': 'https://example.invalid',
        })
        self.enterContext(patch.dict(os.environ, clean_env, clear=True))
        self.cfg = Settings()

    def test_gemini_transport_and_missing_key(self):
        model = Model(self.cfg)
        with self.assertRaisesRegex(RuntimeError, 'GEMINI_API_KEY'):
            model.complete([], [])
        os.environ['GEMINI_API_KEY'] = 'fixture'
        model = Model(Settings())
        with patch('jarvis.agent.httpx.post') as post:
            post.return_value = httpx.Response(200, json={'choices': [{'message': {'content': 'ok'}}]})
            self.assertEqual(model.complete([], [])['content'], 'ok')
            self.assertEqual(post.call_args.args[0], 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions')
            self.assertEqual(post.call_args.kwargs['headers']['Authorization'], 'Bearer fixture')

    def test_native_service_lifecycle(self):
        with desktop_server(self.cfg) as url:
            base, token = url.split('#session=')
            with httpx.Client(base_url=base, trust_env=False) as client:
                self.assertEqual(client.get('api/bootstrap').status_code, 403)
                client.headers['x-jarvis-token'] = token
                self.assertEqual(client.get('api/bootstrap').json()['provider'], 'gemini')
                self.assertEqual(client.get('api/bootstrap', headers={'Origin':'http://localhost:999'}).status_code,403)
            with self.assertRaises(RuntimeError), instance_lock(self.cfg.data):
                pass
        with self.assertRaises(httpx.ConnectError), httpx.Client(trust_env=False) as client:
            client.get(base)
        with instance_lock(self.cfg.data):
            pass

    def test_preferences_stream_and_backup(self):
        app = create_app(self.cfg)
        store = app.state.store
        mid = store.create('time', {'steps': 1, 'pending': []})
        store.update(mid,'complete')
        store.event(mid,'complete','fixture finished')
        with TestClient(app) as c:
            c.headers['x-jarvis-token'] = c.get('/api/bootstrap').json()['token']
            self.assertEqual(c.put('/api/preferences',json={'voice_language':'invalid'}).status_code,422)
            self.assertEqual(c.put('/api/preferences',json={'voice_language':'hi-IN'}).status_code,200)
            self.assertIn('fixture finished', c.get('/api/missions/'+mid+'/events').text)
        backup = self.cfg.data.parent / 'backup.db'
        backup_database(Path(store.path), backup)
        with self.assertRaises(FileExistsError):
            backup_database(Path(store.path), backup)
        self.assertEqual(Store(backup).voice_language(),'hi-IN')

    def test_authenticated_write_budget(self):
        with TestClient(create_app(self.cfg)) as c:
            c.headers['x-jarvis-token'] = c.get('/api/bootstrap').json()['token']
            for _ in range(120):
                self.assertEqual(c.delete('/api/memories/nonexistent').status_code,200)
            self.assertEqual(c.delete('/api/memories/nonexistent').status_code,429)
            self.assertEqual(c.get('/api/missions').status_code,200)

    def test_windows_reserved_paths(self):
        if os.name != 'nt':
            self.skipTest('Windows filesystem policy')
        tools = Tools(self.cfg, Store(self.cfg.data/'test.db'))
        for name in ['notes.txt:alias.md', 'AUX.txt', 'draft.']:
            with self.assertRaises(ToolError):
                tools.safe_path(name)

    def test_legacy_waiting_approval_restart_expiry_and_replay(self):
        app = create_app(self.cfg)
        store = app.state.store
        state = {'steps': 1, 'local': True, 'messages': [], 'pending': [
            {'name': 'remember', 'args': {'text': 'reviewed'}, 'id': 'model-id'}]}
        mid = store.create('remember reviewed', state)
        store.update(mid, 'waiting')
        old_token = app.state.agent.review(store.get(mid))['id']
        with TestClient(create_app(self.cfg)) as client:
            client.headers['x-jarvis-token'] = client.get('/api/bootstrap').json()['token']
            path = '/api/missions/' + mid
            def approve(ticket):
                return client.post(path+'/approval', json={'allow': True, 'call_id': ticket}).status_code
            review = client.get(path).json()['pending']
            for stale in [old_token, 'model-id']:
                self.assertEqual(approve(stale), 409)
            with patch('jarvis.agent.time.time', return_value=review['expires'] + 1):
                self.assertEqual(approve(review['id']), 409)
            state['pending'][0]['args']['text'] = 'changed'
            store.update(mid, 'waiting', state)
            self.assertEqual(approve(review['id']), 409)
            fresh = client.get(path).json()['pending']['id']
            self.assertEqual(approve(fresh), 200)
            self.assertEqual(approve(fresh), 409)
        self.assertEqual([r['text'] for r in store.memories()], ['changed'])
