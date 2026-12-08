"""可选本地或远程 embedding；缓存只保存向量和内容哈希。"""
import argparse
import hashlib
from contextlib import closing
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import sys
from urllib.parse import urlsplit

import requests

import directory_index


class EmbeddingError(RuntimeError):
    pass


class _NoNetrc(requests.auth.AuthBase):
    """显式禁用 requests 自动读取 .netrc 凭据；授权仅来自配置的环境变量。"""
    def __call__(self, request):
        return request


def load_config(root, allowed):
    path = Path(root) / "system/embedding.json"
    try:
        with path.open(encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError) as exc:
        raise EmbeddingError(f"无法读取 embedding 配置 {path}：{exc}") from exc
    if not isinstance(cfg, dict) or cfg.get("provider") not in ("openai-compatible", "sentence-transformers"):
        raise EmbeddingError("provider 必须是 openai-compatible 或 sentence-transformers")
    if any(name in cfg for name in ("api_key", "token", "secret")):
        raise EmbeddingError("不要把密钥写入配置文件，请使用 api_key_env 指向环境变量")
    provider, model = cfg["provider"], cfg.get("model")
    if not isinstance(model, str) or not model.strip():
        raise EmbeddingError("需要配置 model")
    endpoint, key, device = None, "", None
    if provider == "openai-compatible":
        if not allowed:
            raise EmbeddingError("远程 embedding 会发送问题和选中范围的新文本；需用户明确同意后使用 --allow-remote")
        endpoint = cfg.get("endpoint")
        if not isinstance(endpoint, str):
            raise EmbeddingError("需要配置 endpoint")
        url = urlsplit(endpoint)
        if not url.hostname or url.username or url.password or url.query or url.fragment:
            raise EmbeddingError("endpoint 必须是不带凭据、查询参数或片段的完整地址")
        if url.scheme != "https" and not (url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1", "::1")):
            raise EmbeddingError("远程 endpoint 必须使用 HTTPS；本机回环地址可使用 HTTP")
        env_name = cfg.get("api_key_env", "")
        if not isinstance(env_name, str) or (env_name and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", env_name)):
            raise EmbeddingError("api_key_env 必须为环境变量名，不能在配置中写密钥")
        key = os.environ.get(env_name, "") if env_name else ""
        if env_name and not key:
            raise EmbeddingError(f"环境变量 {env_name} 未设置")
    else:
        model_path = Path(model).expanduser()
        if not model_path.is_absolute():
            model_path = Path(root) / model_path
        if not model_path.is_dir():
            raise EmbeddingError("本地模型目录不存在；请先自行下载，再将 model 配置为本地目录")
        model = str(model_path.resolve())
        device = cfg.get("device", "cpu")
        if not isinstance(device, str) or not re.fullmatch(r"cpu|mps|cuda(?::\d+)?", device):
            raise EmbeddingError("device 应为 cpu、mps、cuda 或 cuda:序号")
    batch = cfg.get("batch_size", 16)
    max_chars = cfg.get("max_chunk_chars", 1200)
    score = cfg.get("min_score", 0.0)
    if not isinstance(batch, int) or isinstance(batch, bool) or not 1 <= batch <= 64:
        raise EmbeddingError("batch_size 必须在 1 到 64 之间")
    if not isinstance(max_chars, int) or isinstance(max_chars, bool) or not 100 <= max_chars <= 8000:
        raise EmbeddingError("max_chunk_chars 必须在 100 到 8000 之间")
    if not isinstance(score, (float, int)) or isinstance(score, bool) or not math.isfinite(score) or not -1 <= score <= 1:
        raise EmbeddingError("min_score 必须在 -1 到 1 之间")
    revision = cfg.get("revision", "1")
    if not isinstance(revision, str):
        raise EmbeddingError("revision 必须是字符串")
    ident = json.dumps([provider, endpoint, model, revision, "document-v2"], ensure_ascii=True, separators=(",", ":"))
    namespace = hashlib.sha256(ident.encode("utf-8")).hexdigest()
    return {"provider": provider, "endpoint": endpoint, "model": model, "key": key,
            "device": device, "batch_size": batch, "max_chars": max_chars,
            "min_score": score, "namespace": namespace}


def _scope(path, scopes):
    return any(path == s or path.startswith(s.rstrip("/") + "/") for s in scopes)


def chunks(root, scopes, include_sensitive, include_demo, max_chars, source=None, exact_date=None, since=None, until=None):
    from datetime import date
    root = Path(root)
    files, errors = directory_index.inventory(root, include_sensitive, include_demo, scopes)
    out = []
    for entry in files:
        rel = entry["path"]
        path = root / rel
        if entry.get("kind") != "file" or not _scope(rel, scopes) or path.suffix.lower() not in (".md", ".txt"):
            continue
        try:
            before = path.stat()
            lines = path.read_text(encoding="utf-8").splitlines()
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise OSError("读取期间文件发生变化")
        except (OSError, UnicodeError) as exc:
            errors.append({"path": rel, "error": str(exc)})
            continue
        if source and source.casefold() not in (rel + "\n" + "\n".join(lines[:15])).casefold():
            continue
        heading, buffer, start, start_column = "", [], 0, 0
        def flush():
            nonlocal buffer, start, start_column
            if not buffer:
                return
            text = "\n".join(buffer)
            context = rel + "\n" + heading + "\n" + text
            if exact_date and exact_date not in context:
                buffer = []
                return
            dates = []
            for value in re.findall(r"\b\d{4}-\d{2}-\d{2}\b", context):
                try:
                    dates.append(date.fromisoformat(value))
                except ValueError:
                    pass
            if since or until:
                lo = date.fromisoformat(since) if since else date.min
                hi = date.fromisoformat(until) if until else date.max
                if not any(lo <= value <= hi for value in dates):
                    buffer = []
                    return
            out.append({"path": rel, "line": start, "column": start_column, "heading": heading, "text": text,
                        "matched_dates": [d.isoformat() for d in dates],
                        "_size": after.st_size, "_mtime_ns": after.st_mtime_ns})
            buffer = []
        for number, line in enumerate(lines, 1):
            if "<!-- whoami-message:" in line:
                continue
            if not line.strip():
                flush()
                continue
            if re.match(r"^#{1,6}\s", line):
                flush()
                heading = line
                continue
            for i in range(0, len(line), max_chars):
                piece = line[i:i + max_chars]
                if buffer and sum(len(x) for x in buffer) + len(piece) + len(buffer) > max_chars:
                    flush()
                if not buffer:
                    start = number
                    start_column = i
                buffer.append(piece)
                if i + max_chars < len(line):
                    flush()
        flush()
    return out, errors


def _request(cfg, texts, kind="document"):
    if cfg["provider"] == "sentence-transformers":
        return _local_vectors(cfg, texts, kind)
    headers = {"Content-Type": "application/json"}
    if cfg["key"]:
        headers["Authorization"] = "Bearer " + cfg["key"]
    try:
        response = requests.post(cfg["endpoint"], headers=headers,
                                 json={"model": cfg["model"], "input": texts},
                                 timeout=60, allow_redirects=False, auth=_NoNetrc())
    except requests.RequestException as exc:
        raise EmbeddingError(f"远程 embedding 请求失败（{type(exc).__name__}）") from exc
    if not 200 <= response.status_code < 300:
        raise EmbeddingError(f"远程 embedding 返回 HTTP {response.status_code}")
    try:
        data = response.json()["data"]
        if not isinstance(data, list) or len(data) != len(texts):
            raise ValueError("数量不一致")
        vectors = [None] * len(texts)
        for item in data:
            idx, vector = item["index"], item["embedding"]
            if not isinstance(idx, int) or isinstance(idx, bool) or not 0 <= idx < len(texts) or vectors[idx] is not None:
                raise ValueError("索引无效")
            if not isinstance(vector, list) or not vector or len(vector) > 65536 or any(not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x) for x in vector):
                raise ValueError("向量无效")
            vectors[idx] = vector
        if len({len(vector) for vector in vectors}) != 1:
            raise ValueError("向量维度不一致")
        return vectors
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise EmbeddingError("远程 embedding 返回格式或向量无效") from exc


def _local_vectors(cfg, texts, kind="document"):
    keys = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY")
    old = {key: os.environ.get(key) for key in keys}
    try:
        for key in keys:
            os.environ[key] = "1"
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise EmbeddingError("未安装本地模型的可选依赖；请参照 embedding 说明自行安装") from exc
        if "_encoder" not in cfg:
            cfg["_encoder"] = SentenceTransformer(cfg["model"], device=cfg["device"],
                                                   local_files_only=True, trust_remote_code=False)
        encoder = cfg["_encoder"]
        method = getattr(encoder, "encode_query" if kind == "query" else "encode_document", None) or encoder.encode
        result = method(texts, batch_size=cfg["batch_size"], show_progress_bar=False)
        vectors = result.tolist() if hasattr(result, "tolist") else result
        if not isinstance(vectors, list) or len(vectors) != len(texts):
            raise EmbeddingError("本地模型返回的向量数量不正确")
        for vector in vectors:
            if not isinstance(vector, list) or not vector or len(vector) > 65536 or any(not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x) for x in vector):
                raise EmbeddingError("本地模型返回了无效向量")
        if len({len(vector) for vector in vectors}) != 1:
            raise EmbeddingError("本地模型返回的向量维度不一致")
        return vectors
    except EmbeddingError:
        raise
    except Exception as exc:
        raise EmbeddingError(f"本地模型加载或推理失败（{type(exc).__name__}）；请检查模型文件与可选依赖") from exc
    finally:
        for key, value in old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _cosine(a, b):
    if len(a) != len(b):
        raise EmbeddingError("向量维度与缓存不一致；请修改模型 revision 后重试")
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if not math.isfinite(na) or not math.isfinite(nb):
        raise EmbeddingError("远程向量数值超出可计算范围")
    score = sum((x / na) * (y / nb) for x, y in zip(a, b)) if na and nb else 0.0
    if not math.isfinite(score):
        raise EmbeddingError("远程向量相似度无效")
    return score


def rank(root, question, scopes, cfg, include_sensitive=False, include_demo=False, source=None,
         exact_date=None, since=None, until=None, limit=20, cached_only=False):
    items, errors = chunks(root, scopes, include_sensitive, include_demo, cfg["max_chars"],
                           source, exact_date, since, until)
    if not items:
        return [], errors, False
    cache = Path(root) / "system/cache/embedding.sqlite3"
    try:
        cache.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if cache.parent.is_symlink() or cache.is_symlink():
            raise EmbeddingError("缓存路径不能是符号链接")
        try:
            fd = os.open(cache, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        except FileExistsError:
            pass
    except OSError as exc:
        raise EmbeddingError(f"无法创建本地向量缓存（{type(exc).__name__}）") from exc
    namespace = cfg["namespace"]
    unique = {}
    for item in items:
        text = (item["heading"] + "\n" + item["text"]).strip()
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        item["_digest"] = digest
        unique[digest] = text
    try:
        with closing(sqlite3.connect(str(cache), timeout=30)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS vectors (namespace TEXT NOT NULL, digest TEXT NOT NULL, vector TEXT NOT NULL, PRIMARY KEY(namespace,digest))")
            cached = {digest: json.loads(value) for digest, value in db.execute("SELECT digest,vector FROM vectors WHERE namespace=?", (namespace,)) if digest in unique}
            missing = [(digest, text) for digest, text in unique.items() if digest not in cached]
            # 提交前先取得全部新向量；失败不写入不完整批次。
            if cfg["provider"] == "openai-compatible":
                print(f"远程 embedding：发送查询和 {0 if cached_only else len(missing)} 个新增或变更的段落；缓存仅保留向量与哈希。", file=sys.stderr)
            else:
                print(f"本地 embedding：处理查询和 {len(missing)} 个新增或变更的段落。", file=sys.stderr)
            if cached_only and not cached:
                return [], errors, False
            query_cache = cfg.setdefault("_query_vectors", {})
            if question not in query_cache:
                query_cache[question] = _request(cfg, [question], kind="query")[0]
            vectors = query_cache[question]
            for start in range(0, 0 if cached_only else len(missing), cfg["batch_size"]):
                batch = missing[start:start + cfg["batch_size"]]
                answers = _request(cfg, [text for _, text in batch])
                cached.update((pair[0], vector) for pair, vector in zip(batch, answers))
            for vector in cached.values():
                _cosine(vectors, vector)
            if not cached_only:
                db.executemany("INSERT OR IGNORE INTO vectors(namespace,digest,vector) VALUES(?,?,?)",
                               [(namespace, digest, json.dumps(cached[digest], separators=(",", ":"))) for digest, _ in missing])
    except (sqlite3.Error, ValueError, TypeError) as exc:
        raise EmbeddingError(f"向量缓存不可用（{type(exc).__name__}），请检查本地缓存") from exc
    results = []
    changed = set()
    versions = {}
    for item in items:
        rel = item["path"]
        if item["_digest"] not in cached:
            continue
        if rel not in versions:
            try:
                stat = (Path(root) / rel).stat()
                versions[rel] = (stat.st_size, stat.st_mtime_ns)
            except OSError:
                versions[rel] = None
        if versions[rel] != (item.pop("_size"), item.pop("_mtime_ns")):
            if rel not in changed:
                errors.append({"path": rel, "error": "检索期间文件已变化，请重试"})
                changed.add(rel)
            continue
        score = _cosine(vectors, cached[item.pop("_digest")])
        if score >= cfg["min_score"]:
            results.append({**item, "message": None, "similarity": round(score, 6), "retrieval": "semantic"})
    results.sort(key=lambda item: (-item["similarity"], item["path"], item["line"]))
    return results[:limit], errors, len(results) >= limit


def index_status(root, scopes, cfg):
    """Inspect the non-sensitive index without creating a cache or calling a model."""
    items, errors = chunks(root, scopes, False, False, cfg["max_chars"])
    unique = {}
    for item in items:
        text = (item["heading"] + "\n" + item["text"]).strip()
        unique[hashlib.sha256(text.encode("utf-8")).hexdigest()] = text
    cache = Path(root) / "system/cache/embedding.sqlite3"
    if cache.is_symlink() or cache.parent.is_symlink():
        raise EmbeddingError("缓存路径不能是符号链接")
    cached, updated = set(), None
    if cache.is_file():
        try:
            with closing(sqlite3.connect(f"{cache.resolve().as_uri()}?mode=ro", uri=True, timeout=30)) as db:
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='vectors'").fetchone():
                    cached = {row[0] for row in db.execute("SELECT digest FROM vectors WHERE namespace=?", (cfg["namespace"],))}
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='index_runs'").fetchone():
                    row = db.execute("SELECT updated_at FROM index_runs WHERE namespace=?", (cfg["namespace"],)).fetchone()
                    updated = row[0] if row else None
        except sqlite3.Error as exc:
            raise EmbeddingError(f"向量缓存不可用（{type(exc).__name__}）") from exc
    def fingerprint(digests):
        return hashlib.sha256(json.dumps(sorted(digests), separators=(",", ":")).encode("ascii")).hexdigest()
    return {"total": len(unique), "indexed": len(set(unique) & cached),
            "pending": len(set(unique) - cached), "updated_at": updated,
            "errors": len(errors), "build_snapshot": fingerprint(set(unique) - cached),
            "rebuild_snapshot": fingerprint(unique), "_texts": unique, "_cached": cached}


def build_index(root, scopes, cfg, rebuild=False, expected_snapshot=None):
    """Compute only missing vectors, or atomically replace the active model's vectors."""
    from datetime import datetime, timezone
    status = index_status(root, scopes, cfg)
    if status["errors"]:
        raise EmbeddingError("部分档案读取失败，未更新索引，请检查文件权限。")
    snapshot = status["rebuild_snapshot" if rebuild else "build_snapshot"]
    if expected_snapshot is not None and snapshot != expected_snapshot:
        raise EmbeddingError("档案或索引已变化，请重新查看状态并确认。")
    texts = status.pop("_texts")
    cached = status.pop("_cached")
    pending = [(digest, text) for digest, text in texts.items() if rebuild or digest not in cached]
    vectors = []
    for start in range(0, len(pending), cfg["batch_size"]):
        batch = pending[start:start + cfg["batch_size"]]
        vectors.extend(_request(cfg, [text for _, text in batch], kind="document"))
    if vectors and len({len(vector) for vector in vectors}) != 1:
        raise EmbeddingError("不同批次返回的向量维度不一致，未更新索引。")
    cache = Path(root) / "system/cache/embedding.sqlite3"
    cache.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if cache.is_symlink() or cache.parent.is_symlink():
        raise EmbeddingError("缓存路径不能是符号链接")
    try:
        try:
            fd = os.open(cache, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        except FileExistsError:
            pass
        updated = datetime.now(timezone.utc).isoformat()
        with closing(sqlite3.connect(str(cache), timeout=30)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS vectors (namespace TEXT NOT NULL, digest TEXT NOT NULL, vector TEXT NOT NULL, PRIMARY KEY(namespace,digest))")
            db.execute("CREATE TABLE IF NOT EXISTS index_runs (namespace TEXT PRIMARY KEY, updated_at TEXT NOT NULL)")
            if rebuild:
                db.execute("DELETE FROM vectors WHERE namespace=?", (cfg["namespace"],))
            db.executemany("INSERT OR REPLACE INTO vectors(namespace,digest,vector) VALUES(?,?,?)",
                           [(cfg["namespace"], pair[0], json.dumps(vector, separators=(",", ":"))) for pair, vector in zip(pending, vectors)])
            db.execute("INSERT OR REPLACE INTO index_runs(namespace,updated_at) VALUES(?,?)", (cfg["namespace"], updated))
    except (OSError, sqlite3.Error) as exc:
        raise EmbeddingError(f"无法更新本地索引（{type(exc).__name__}）") from exc
    return {"processed": len(pending), "updated_at": updated}


def clear_cache(root):
    path = Path(root) / "system/cache/embedding.sqlite3"
    if not path.exists():
        return 0
    if path.is_symlink() or path.parent.is_symlink():
        raise EmbeddingError("缓存路径不能是符号链接")
    try:
        with closing(sqlite3.connect(str(path), timeout=30)) as db, db:
            db.execute("PRAGMA secure_delete=ON")
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='vectors'").fetchone():
                raise EmbeddingError("缓存数据库缺少向量表，未做修改")
            count = db.execute("SELECT COUNT(*) FROM vectors").fetchone()[0]
            db.execute("DELETE FROM vectors")
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='index_runs'").fetchone():
                db.execute("DELETE FROM index_runs")
            return count
    except sqlite3.Error as exc:
        raise EmbeddingError(f"无法清理向量缓存（{type(exc).__name__}）") from exc


def download_model(root, repository, destination, revision=None):
    """仅在用户显式调用此命令时从 Hugging Face 下载；不覆盖已有目录。"""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*", repository):
        raise EmbeddingError("模型仓库应为 Hugging Face 的 org/model 格式")
    root = Path(root).resolve()
    target = Path(destination).expanduser().resolve()
    if target.is_relative_to(root) and not target.is_relative_to(root / "runtime/models"):
        raise EmbeddingError("项目目录内请将模型放到 runtime/models/，避免误提交")
    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:
        raise EmbeddingError("未安装可选下载依赖；请参照 embedding 说明自行安装") from exc
    try:
        target.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        raise EmbeddingError(f"无法创建模型目录（{type(exc).__name__}）；不会覆盖已有目录") from exc
    try:
        snapshot_download(repo_id=repository, local_dir=str(target), revision=revision, token=False)
    except Exception as exc:
        raise EmbeddingError(f"下载失败（{type(exc).__name__}）；已保留可能不完整的目录 {target}") from exc
    return target


def main():
    parser = argparse.ArgumentParser(description="管理可重建的本地 embedding 缓存")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("clear-cache", help="清除缓存中的向量")
    download = sub.add_parser("download-model", help="用户主动下载 Hugging Face 本地模型")
    download.add_argument("--repo", required=True)
    download.add_argument("--destination", required=True)
    download.add_argument("--revision", default=None)
    test = sub.add_parser("test", help="使用固定测试文本测试用户配置")
    test.add_argument("--allow-remote", action="store_true", help="允许向远程服务发送固定测试文本")
    args = parser.parse_args()
    try:
        if args.command == "clear-cache":
            count = clear_cache(directory_index.search.ROOT)
            print(f"已从本地缓存移除 {count} 个向量；源文件未修改。")
        elif args.command == "download-model":
            print(f"模型下载完成：{download_model(directory_index.search.ROOT, args.repo, args.destination, args.revision)}")
        else:
            cfg = load_config(directory_index.search.ROOT, args.allow_remote)
            vectors = _request(cfg, ["WhoAmI embedding connection test."])
            print(json.dumps({"ok": True, "provider": cfg["provider"], "dimensions": len(vectors[0])}))
        return 0
    except EmbeddingError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
