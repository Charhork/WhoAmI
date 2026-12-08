import io
import json
from contextlib import closing, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "system/tools"))
import embedding
import retrieve


class FakeResponse:
    status_code = 200

    def __init__(self, texts):
        self.texts = texts

    def json(self):
        return {"data": [{"index": i, "embedding": ([1.0, 0.0] if "离职" in t or "职业" in t else [0.0, 1.0])}
                         for i, t in enumerate(self.texts)]}


class EmbeddingTests(unittest.TestCase):
    def setup_root(self, root):
        root = Path(root)
        cfg = root / "system/embedding.json"
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(json.dumps({"provider":"openai-compatible", "endpoint":"http://127.0.0.1:8080/v1/embeddings",
                                   "model":"test-model", "api_key_env":"TEST_WHOAMI_KEY", "min_score":0.5}), encoding="utf-8")
        source = root / "data/60-wiki/self/current.md"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("# 职业\n\n考虑离职去新的岗位。\n", encoding="utf-8")
        return source

    def test_remote_requires_explicit_consent_and_valid_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.setup_root(tmp)
            with mock.patch("embedding.requests.post") as post, mock.patch.dict(os.environ, {"TEST_WHOAMI_KEY":"test-secret"}):
                with self.assertRaises(embedding.EmbeddingError):
                    retrieve.retrieve(tmp, "职业情况", ["跳槽"], semantic=True)
                post.assert_not_called()
                self.assertFalse((Path(tmp) / "system/cache").exists())
            cfg = Path(tmp) / "system/embedding.json"
            data = json.loads(cfg.read_text(encoding="utf-8"))
            data["endpoint"] = "http://example.com/v1/embeddings"
            cfg.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(embedding.EmbeddingError):
                embedding.load_config(tmp, True)

    def test_openai_compatible_http_request_against_local_fixture(self):
        received = []
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                received.append((self.path, self.headers.get("Authorization"), body))
                data = json.dumps(FakeResponse(body["input"]).json()).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                self.setup_root(tmp)
                cfg = Path(tmp) / "system/embedding.json"
                data = json.loads(cfg.read_text(encoding="utf-8"))
                data["endpoint"] = f"http://127.0.0.1:{server.server_port}/v1/embeddings"
                cfg.write_text(json.dumps(data), encoding="utf-8")
                with mock.patch.dict(os.environ, {"TEST_WHOAMI_KEY":"test-secret"}):
                    result = retrieve.retrieve(tmp, "职业选择", ["跳槽"], semantic=True, allow_remote=True)
                self.assertEqual(result["results"][0]["retrieval"], "semantic")
                self.assertEqual(received[0][0], "/v1/embeddings")
                self.assertEqual(received[0][1], "Bearer test-secret")
                self.assertEqual(received[0][2]["model"], "test-model")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_connection_test_sends_only_fixed_synthetic_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.setup_root(tmp)
            sent = []
            def fake_post(url, **kw):
                sent.extend(kw["json"]["input"])
                return FakeResponse(kw["json"]["input"])
            out = io.StringIO()
            with mock.patch.object(embedding.directory_index.search, "ROOT", Path(tmp)), \
                 mock.patch.object(sys, "argv", ["embedding.py", "test", "--allow-remote"]), \
                 mock.patch("embedding.requests.post", side_effect=fake_post), \
                 mock.patch.dict(os.environ, {"TEST_WHOAMI_KEY":"test-secret"}), redirect_stdout(out):
                self.assertEqual(embedding.main(), 0)
            self.assertEqual(sent, ["WhoAmI embedding connection test."])
            self.assertTrue(json.loads(out.getvalue())["ok"])

    def test_semantic_cache_reuses_unchanged_and_refreshes_changed(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self.setup_root(tmp)
            sent = []
            def fake_post(url, **kwargs):
                self.assertFalse(kwargs["allow_redirects"])
                self.assertIsInstance(kwargs["auth"], embedding._NoNetrc)
                self.assertEqual(kwargs["headers"]["Authorization"], "Bearer test-secret")
                sent.append(kwargs["json"]["input"])
                return FakeResponse(kwargs["json"]["input"])
            with mock.patch("embedding.requests.post", side_effect=fake_post), mock.patch.dict(os.environ, {"TEST_WHOAMI_KEY":"test-secret"}):
                result = retrieve.retrieve(tmp, "职业选择", ["跳槽"], semantic=True, allow_remote=True)
                self.assertEqual(result["level"], "deep")
                self.assertEqual(result["results"][0]["retrieval"], "semantic")
                self.assertIn("离职", result["results"][0]["text"])
                self.assertEqual(len(sent), 2)
                retrieve.retrieve(tmp, "职业选择", ["跳槽"], semantic=True, allow_remote=True)
                self.assertEqual(len(sent), 3)  # 第二次只发送查询
                source.write_text("# 职业\n\n离职以后计划学习新东西。\n", encoding="utf-8")
                result = retrieve.retrieve(tmp, "职业选择", ["跳槽"], semantic=True, allow_remote=True)
                self.assertEqual(len(sent), 5)
                self.assertIn("学习", result["results"][0]["text"])
                cfg = Path(tmp) / "system/embedding.json"
                options = json.loads(cfg.read_text(encoding="utf-8"))
                options["revision"] = "new"
                cfg.write_text(json.dumps(options), encoding="utf-8")
                retrieve.retrieve(tmp, "职业选择", ["跳槽"], semantic=True, allow_remote=True)
                self.assertEqual(len(sent), 7)
            cache = Path(tmp) / "system/cache/embedding.sqlite3"
            with closing(sqlite3.connect(cache)) as db:
                stored = db.execute("SELECT digest,vector FROM vectors").fetchall()
            self.assertEqual(len(stored), 3)
            self.assertNotIn("离职", str(stored))

    def test_sensitive_text_not_sent_without_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.setup_root(tmp)
            sensitive = Path(tmp) / "data/20-health/private.md"
            sensitive.parent.mkdir()
            sensitive.write_text("秘密离职词", encoding="utf-8")
            sent = []
            def fake_post(_url, **kwargs):
                sent.extend(kwargs["json"]["input"])
                return FakeResponse(kwargs["json"]["input"])
            with mock.patch("embedding.requests.post", side_effect=fake_post), mock.patch.dict(os.environ, {"TEST_WHOAMI_KEY":"test-secret"}):
                retrieve.retrieve(tmp, "职业选择", ["跳槽"], level="deep", semantic=True, allow_remote=True)
                self.assertFalse(any("秘密离职词" in text for text in sent))

    def test_no_hidden_fallback_or_key_leak_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.setup_root(tmp)
            with mock.patch("embedding.requests.post", side_effect=embedding.requests.RequestException("test-secret")), \
                 mock.patch.dict(os.environ, {"TEST_WHOAMI_KEY":"test-secret"}):
                with self.assertRaises(embedding.EmbeddingError) as raised:
                    retrieve.retrieve(tmp, "职业选择", ["跳槽"], semantic=True, allow_remote=True)
                self.assertNotIn("test-secret", str(raised.exception))

    def test_removed_file_not_returned_and_cache_can_be_cleared(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self.setup_root(tmp)
            with mock.patch("embedding.requests.post", side_effect=lambda url, **kw: FakeResponse(kw["json"]["input"])) as post, \
                 mock.patch.dict(os.environ, {"TEST_WHOAMI_KEY":"test-secret"}):
                result = retrieve.retrieve(tmp, "职业选择", ["跳槽"], level="quick", semantic=True, allow_remote=True)
                self.assertTrue(result["results"])
                self.assertEqual(post.call_count, 2)
                source.unlink()
                result = retrieve.retrieve(tmp, "职业选择", ["跳槽"], level="quick", semantic=True, allow_remote=True)
                self.assertEqual(result["results"], [])
                self.assertEqual(post.call_count, 2)
                self.assertEqual(embedding.clear_cache(tmp), 1)
                cache = Path(tmp) / "system/cache/embedding.sqlite3"
                with closing(sqlite3.connect(cache)) as db:
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM vectors").fetchone()[0], 0)

    def test_change_during_remote_request_is_not_returned(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self.setup_root(tmp)
            calls = []
            def fake_post(url, **kw):
                calls.append(1)
                if len(calls) == 2:
                    source.write_text("# 职业\n\n内容已经变化\n", encoding="utf-8")
                return FakeResponse(kw["json"]["input"])
            with mock.patch("embedding.requests.post", side_effect=fake_post), mock.patch.dict(os.environ, {"TEST_WHOAMI_KEY":"test-secret"}):
                result = retrieve.retrieve(tmp, "职业选择", ["跳槽"], level="quick", semantic=True, allow_remote=True)
                self.assertEqual(result["results"], [])
                self.assertIn("文件已变化", result["errors"][0]["error"])

    def test_local_model_is_opt_in_and_does_not_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.setup_root(tmp)
            model = Path(tmp) / "runtime/models/test"
            model.mkdir(parents=True)
            cfg = Path(tmp) / "system/embedding.json"
            cfg.write_text(json.dumps({"provider":"sentence-transformers", "model":"runtime/models/test", "device":"cpu", "min_score":0.5}), encoding="utf-8")
            calls = []
            class FakeModel:
                def __init__(self, path, **kwargs):
                    calls.append((path, kwargs, os.environ.get("HF_HUB_OFFLINE")))
                def encode(self, texts, **kwargs):
                    return [[1.0, 0.0] for _ in texts]
            module = SimpleNamespace(SentenceTransformer=FakeModel)
            with mock.patch.dict(sys.modules, {"sentence_transformers":module}), \
                 mock.patch("embedding.requests.post") as post:
                retrieve.retrieve(tmp, "职业选择", ["跳槽"], level="quick")
                self.assertEqual(calls, [])
                result = retrieve.retrieve(tmp, "职业选择", ["跳槽"], level="quick", semantic=True)
                self.assertEqual(result["results"][0]["retrieval"], "semantic")
                self.assertEqual(len(calls), 1)
                self.assertTrue(calls[0][1]["local_files_only"])
                self.assertFalse(calls[0][1]["trust_remote_code"])
                self.assertEqual(calls[0][2], "1")
                post.assert_not_called()

    def test_download_is_explicit_and_never_overwrites_existing_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "runtime/models/example"
            downloads = []
            module = SimpleNamespace(snapshot_download=lambda **kwargs: downloads.append(kwargs))
            with mock.patch.dict(sys.modules, {"huggingface_hub": module}):
                output = embedding.download_model(tmp, "example/model", target)
                self.assertEqual(output, target.resolve())
                self.assertEqual(len(downloads), 1)
                self.assertFalse(downloads[0]["token"])
                with self.assertRaises(embedding.EmbeddingError):
                    embedding.download_model(tmp, "example/model", target)
                self.assertEqual(len(downloads), 1)
                with self.assertRaises(embedding.EmbeddingError):
                    embedding.download_model(tmp, "example/model", Path(tmp) / "data/60-wiki/models/model")
                self.assertEqual(len(downloads), 1)

    def test_index_status_incremental_build_and_atomic_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self.setup_root(tmp)
            sent = []
            def fake_post(_url, **kw):
                sent.append(kw['json']['input'])
                return FakeResponse(kw['json']['input'])
            with mock.patch.dict(os.environ, {"TEST_WHOAMI_KEY": "test-secret"}), \
                 mock.patch('embedding.requests.post', side_effect=fake_post):
                cfg = embedding.load_config(tmp, True)
                status = embedding.index_status(tmp, retrieve.LEVELS['deep'], cfg)
                self.assertEqual((status['total'], status['pending']), (1, 1))
                self.assertFalse((Path(tmp) / 'system/cache').exists())
                self.assertEqual(sent, [])
                self.assertEqual(embedding.build_index(tmp, retrieve.LEVELS['deep'], cfg)['processed'], 1)
                self.assertEqual(embedding.build_index(tmp, retrieve.LEVELS['deep'], cfg)['processed'], 0)
                self.assertEqual(len(sent), 1)
                source.write_text('# 职业\n\n离职以后学习新东西。\n', encoding='utf-8')
                self.assertEqual(embedding.index_status(tmp, retrieve.LEVELS['deep'], cfg)['pending'], 1)
                self.assertEqual(embedding.build_index(tmp, retrieve.LEVELS['deep'], cfg)['processed'], 1)
                with mock.patch('embedding._request', side_effect=embedding.EmbeddingError('failed')):
                    with self.assertRaises(embedding.EmbeddingError):
                        embedding.build_index(tmp, retrieve.LEVELS['deep'], cfg, rebuild=True)
                self.assertEqual(embedding.index_status(tmp, retrieve.LEVELS['deep'], cfg)['pending'], 0)
                cfg['namespace'] = 'another-model'
                self.assertEqual(embedding.index_status(tmp, retrieve.LEVELS['deep'], cfg)['pending'], 1)

    def test_local_model_uses_query_and_document_encoders(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.setup_root(tmp)
            model = Path(tmp) / 'model'
            model.mkdir()
            config = Path(tmp) / 'system/embedding.json'
            config.write_text(json.dumps({'provider': 'sentence-transformers', 'model': str(model)}), encoding='utf-8')
            calls = []
            class FakeModel:
                def __init__(self, *args, **kwargs): pass
                def encode(self, texts, **kwargs): raise AssertionError('generic encoder used')
                def encode_document(self, texts, **kwargs): calls.append('document'); return [[1., 0.] for _ in texts]
                def encode_query(self, texts, **kwargs): calls.append('query'); return [[1., 0.] for _ in texts]
            with mock.patch.dict(sys.modules, {'sentence_transformers': SimpleNamespace(SentenceTransformer=FakeModel)}):
                cfg = embedding.load_config(tmp, False)
                embedding.build_index(tmp, retrieve.LEVELS['deep'], cfg)
                embedding.rank(tmp, '问题', retrieve.LEVELS['deep'], cfg, cached_only=True)
            self.assertEqual(calls, ['document', 'query'])


if __name__ == "__main__":
    unittest.main()
