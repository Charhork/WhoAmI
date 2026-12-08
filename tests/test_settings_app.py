import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "Node.js is optional")
class SettingsAppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / "app", self.root / "app")
        (self.root / "system/tools").mkdir(parents=True)
        for name in ("search.py", "retrieve.py"):
            shutil.copy(ROOT / "system/tools" / name, self.root / "system/tools" / name)
        (self.root / "system/tools/embedding.py").write_text(
            'import json,sys\nprint(json.dumps({"ok":True,"provider":"openai-compatible","dimensions":12,"args":sys.argv[1:]}))\n', encoding="utf-8")
        env = os.environ.copy()
        env.update({"WHOAMI_PYTHON":sys.executable, "WHOAMI_UI_PORT":"0", "WHOAMI_EMBEDDING_API_KEY":"test-secret", "PYTHONUTF8":"1"})
        self.proc = subprocess.Popen([NODE, str(self.root / "app/server.js")], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, encoding="utf-8", env=env)
        line = self.proc.stdout.readline()
        match = re.search(r"(http://127\.0\.0\.1:\d+)/#([a-f0-9]+)", line)
        if not match:
            self.fail("Could not start local settings app: " + line)
        self.base, self.token = match.groups()

    def tearDown(self):
        self.proc.terminate()
        self.proc.wait(timeout=5)
        self.proc.stdout.close()
        self.proc.stderr.close()
        self.temp.cleanup()

    def request(self, path, body=None, auth=True, origin=None):
        headers = {}
        if auth:
            headers["X-Whoami-Token"] = self.token
        if body is not None:
            headers["Content-Type"] = "application/json"
            headers["Origin"] = origin if origin is not None else self.base
        req = Request(self.base + path, json.dumps(body).encode("utf-8") if body is not None else None, headers)
        try:
            with urlopen(req, timeout=10) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            return error.code, json.loads(error.read().decode("utf-8"))

    def test_config_save_security_conflicts_and_opt_in_test(self):
        self.assertEqual(self.request("/api/config", auth=False)[0], 403)
        status, initial = self.request("/api/config")
        self.assertEqual(status, 200)
        self.assertNotIn("test-secret", json.dumps(initial))
        self.assertTrue(initial["keyAvailable"])
        config = initial["config"]
        config.update({"endpoint":"https://example.org/v1/embeddings", "model":"example-model"})
        self.assertEqual(self.request("/api/config", {"version":None,"config":config}, origin="https://untrusted.example")[0], 403)
        self.assertFalse((self.root / "system/embedding.json").exists())
        status, saved = self.request("/api/config", {"version":None,"config":config})
        self.assertEqual(status, 200)
        written = json.loads((self.root / "system/embedding.json").read_text(encoding="utf-8"))
        self.assertNotIn("test-secret", json.dumps(written))
        self.assertEqual(written["model"], "example-model")
        self.assertEqual(self.request("/api/config", {"version":None,"config":config})[0], 409)
        status, result = self.request("/api/test", {"version":saved["version"]})
        self.assertEqual(status, 200)
        self.assertEqual(result["dimensions"], 12)
        self.assertIn("--allow-remote", result["args"])
        self.assertEqual(self.request("/api/test", {"version":"stale"})[0], 409)
        config.update({"provider":"sentence-transformers", "model":"runtime/models/example", "device":"cpu"})
        status, updated = self.request("/api/config", {"version":saved["version"], "config":config})
        self.assertEqual(status, 200)
        self.assertNotEqual(updated["version"], saved["version"])
        self.assertEqual(json.loads((self.root / "system/embedding.json").read_text(encoding="utf-8"))["provider"], "sentence-transformers")

    def test_local_config_and_unsafe_endpoint_validation(self):
        _, initial = self.request("/api/config")
        config = initial["config"]
        config.update({"endpoint":"http://example.org/v1/embeddings", "model":"remote"})
        self.assertEqual(self.request("/api/config", {"version":None,"config":config})[0], 400)
        config.update({"provider":"sentence-transformers", "model":"runtime/models/example", "device":"cpu"})
        status, saved = self.request("/api/config", {"version":None,"config":config})
        self.assertEqual(status, 200)
        written = json.loads((self.root / "system/embedding.json").read_text(encoding="utf-8"))
        self.assertNotIn("endpoint", written)
        status, result = self.request("/api/test", {"version":saved["version"]})
        self.assertEqual(status, 200)
        self.assertNotIn("--allow-remote", result["args"])

    def test_chat_search_preview_and_explicit_model_call(self):
        wiki = self.root / "data/60-wiki/self"
        wiki.mkdir(parents=True)
        (wiki / "current.md").write_text("# 偏好\n我喜欢喝乌龙茶。\n", encoding="utf-8")
        health = self.root / "data/20-health"
        health.mkdir()
        (health / "profile.md").write_text("乌龙茶健康测试资料\n", encoding="utf-8")
        captured = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                data['_test_authorization'] = self.headers.get('Authorization', '')
                captured.append(data)
                body = json.dumps({'choices': [{'message': {'content': '你喜欢乌龙茶 [1]。'}}]}).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def log_message(self, *args):
                pass

        http = HTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            _, initial = self.request('/api/chat/config')
            config = {'endpoint': f'http://127.0.0.1:{http.server_port}/v1/chat/completions', 'model': 'test-model', 'api_key_env': ''}
            status, saved = self.request('/api/chat/config', {'version': initial['version'], 'config': config, 'apiKey': 'test-private-key'})
            self.assertEqual(status, 200)
            self.assertTrue((self.root / 'system/chat-secret.json').is_file())
            _, reloaded = self.request('/api/chat/config')
            self.assertTrue(reloaded['keyStored'])
            self.assertNotIn('test-private-key', json.dumps(reloaded))
            status, preview = self.request('/api/chat/search', {'question': '我喜欢什么饮料？乌龙茶', 'level': 'deep'})
            self.assertEqual(status, 200)
            self.assertTrue(any('乌龙茶' in item['excerpt'] for item in preview['results']))
            self.assertTrue(all(not item['path'].startswith('data/20-health/') for item in preview['results']))
            self.assertEqual(captured, [])
            self.assertEqual(self.request('/api/chat/answer', {'searchId': preview['searchId'], 'configVersion': saved['version']})[0], 400)
            self.assertEqual(captured, [])
            status, answer = self.request('/api/chat/answer', {'searchId': preview['searchId'], 'configVersion': saved['version'], 'confirm': True})
            self.assertEqual(status, 200)
            self.assertIn('[1]', answer['answer'])
            self.assertEqual(len(captured), 1)
            self.assertEqual(captured[0]['_test_authorization'], 'Bearer test-private-key')
            self.assertIn('乌龙茶', captured[0]['messages'][1]['content'])
            self.assertNotIn('健康测试资料', captured[0]['messages'][1]['content'])
            self.assertEqual(self.request('/api/chat/answer', {'searchId': preview['searchId'], 'configVersion': saved['version'], 'confirm': True})[0], 400)
            history = [{'role': 'user', 'content': '我喜欢什么饮料？乌龙茶'}, {'role': 'assistant', 'content': answer['answer']}]
            status, followup = self.request('/api/chat/search', {'question': '它呢？', 'level': 'quick', 'history': history})
            self.assertEqual(status, 200)
            self.assertTrue(followup['results'])
            self.assertEqual(len(captured), 1)
            status, _ = self.request('/api/chat/answer', {'searchId': followup['searchId'], 'configVersion': saved['version'], 'confirm': True})
            self.assertEqual(status, 200)
            self.assertEqual(captured[1]['messages'][1:3], history)
            status, general = self.request('/api/chat/search', {'question': '你好', 'level': 'general'})
            self.assertEqual(status, 200)
            self.assertEqual(general['results'], [])
            status, _ = self.request('/api/chat/answer', {'searchId': general['searchId'], 'configVersion': saved['version'], 'confirm': True})
            self.assertEqual(status, 200)
            self.assertIn('没有检索个人档案', captured[2]['messages'][0]['content'])
            status, sensitive = self.request('/api/chat/search', {'question': '乌龙茶', 'level': 'deep', 'include_sensitive': True})
            self.assertTrue(any(item['path'].startswith('data/20-health/') for item in sensitive['results']))
            status, changed = self.request('/api/chat/config', {'version': saved['version'], 'config': config, 'forgetKey': True})
            self.assertEqual(status, 200)
            self.assertFalse((self.root / 'system/chat-secret.json').exists())
        finally:
            http.shutdown()
            http.server_close()
            thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
