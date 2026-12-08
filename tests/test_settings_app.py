import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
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
        (self.root / "99-meta/tools").mkdir(parents=True)
        (self.root / "99-meta/tools/embedding.py").write_text(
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
        self.assertFalse((self.root / "99-meta/embedding.json").exists())
        status, saved = self.request("/api/config", {"version":None,"config":config})
        self.assertEqual(status, 200)
        written = json.loads((self.root / "99-meta/embedding.json").read_text(encoding="utf-8"))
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
        self.assertEqual(json.loads((self.root / "99-meta/embedding.json").read_text(encoding="utf-8"))["provider"], "sentence-transformers")

    def test_local_config_and_unsafe_endpoint_validation(self):
        _, initial = self.request("/api/config")
        config = initial["config"]
        config.update({"endpoint":"http://example.org/v1/embeddings", "model":"remote"})
        self.assertEqual(self.request("/api/config", {"version":None,"config":config})[0], 400)
        config.update({"provider":"sentence-transformers", "model":"runtime/models/example", "device":"cpu"})
        status, saved = self.request("/api/config", {"version":None,"config":config})
        self.assertEqual(status, 200)
        written = json.loads((self.root / "99-meta/embedding.json").read_text(encoding="utf-8"))
        self.assertNotIn("endpoint", written)
        status, result = self.request("/api/test", {"version":saved["version"]})
        self.assertEqual(status, 200)
        self.assertNotIn("--allow-remote", result["args"])


if __name__ == "__main__":
    unittest.main()
