"""Single-owner, local retrieval. Only approved chunks enter the search space."""

import hashlib
import json
import os
import re
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path

from . import documents as legacy


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tokens(text):
    return re.findall(r"[^\W_]+", text.lower())


def clean(text):
    if legacy.SECRET_CONTENT.search(text) or re.search(
        r"ignore (all |any )?(previous|prior|system)|system prompt|<\|im_start",
        text,
        re.IGNORECASE,
    ):
        return ""
    return re.sub(r"[\w.+-]+@[\w.-]+|\b\d{3}-\d{2}-\d{4}\b", "[redacted]", text)


@dataclass(frozen=True)
class Folder:
    root: Path

    def files(self):
        for parent, dirs, names in os.walk(self.root):

            def allowed(n, parent=parent):
                return (
                    not n.startswith(".")
                    and not legacy.SENSITIVE.search(n)
                    and not (Path(parent) / n).is_symlink()
                )

            dirs[:] = sorted(
                n for n in dirs if allowed(n) and n not in legacy.SKIP_DIRS
            )
            for name in sorted(names):
                path = Path(parent) / name
                if (
                    allowed(name)
                    and path.suffix.lower()
                    in legacy.EXTENSIONS | {".pdf", ".js", ".ts", ".go", ".rs", ".java"}
                    and path.is_file()
                    and path.stat().st_nlink == 1
                    and path.resolve().is_relative_to(self.root)
                ):
                    with path.open("rb") as stream:
                        raw = stream.read(legacy.MAX_FILE_BYTES + 1)
                    if len(raw) <= legacy.MAX_FILE_BYTES:
                        yield path.relative_to(self.root).as_posix(), raw


def parse(name, raw):
    if name.lower().endswith(".pdf"):
        from io import BytesIO

        from pypdf import PdfReader

        pdf = PdfReader(BytesIO(raw))
        if pdf.is_encrypted or len(pdf.pages) > 100:
            return ""
        return clean(
            "\n".join(page.extract_text() or "" for page in pdf.pages)[
                : legacy.MAX_FILE_BYTES
            ]
        )
    try:
        return clean(raw.decode()) if b"\0" not in raw else ""
    except UnicodeError:
        return ""


def policy(config):
    roots = legacy.approved_roots(config)
    if any(
        a.is_relative_to(b)
        for i, a in enumerate(roots)
        for j, b in enumerate(roots)
        if i != j
    ):
        raise ValueError("Approved roots must be disjoint")
    return json.dumps(
        [
            [str(r) for r in roots],
            sorted(config.rag_denied),
            config.rag_size,
            config.rag_overlap,
        ]
    )


def database(c, write=False):
    path = (
        Path(c.documents_index_path)
        .expanduser()
        .with_name(Path(c.documents_index_path).name + ".rag")
    )
    if path.is_symlink():
        raise ValueError("Unsafe index")
    if write and not path.exists():
        path.parent.mkdir(exist_ok=True, parents=True)
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    return sqlite3.connect(
        path.resolve().as_uri() + ("?mode=rw" if write else "?mode=ro"), uri=True
    )


def sync(c, connector=Folder):
    from contextlib import closing

    with closing(database(c, True)) as db:
        return _sync(c, connector, db)


def _sync(c, connector, db):
    size, overlap = c.rag_size, c.rag_overlap
    if not 0 <= overlap < size <= 4096:
        raise ValueError("Invalid chunk settings")
    current = policy(c)
    with db:
        db.execute("BEGIN IMMEDIATE")
        if (
            db.execute("select count(*) from sqlite_master").fetchone()[0]
            and not db.execute(
                "select 1 from sqlite_master where name='rag_policy'"
            ).fetchone()
        ):
            raise ValueError("Unrecognized database")
        db.execute("create table if not exists rag_policy(value text)")
        db.execute(
            "create virtual table if not exists passages using fts5(doc UNINDEXED,version UNINDEXED,id UNINDEXED,body)"
        )
        old = dict(db.execute("select distinct doc,version from passages"))
        if db.execute("select value from rag_policy").fetchone() != (current,):
            db.execute("delete from passages")
            old.clear()
        db.execute("delete from rag_policy")
        db.execute("insert into rag_policy values (?)", (current,))
        seen = set()
        changed = duplicates = inserted = 0
        for i, root in enumerate(legacy.approved_roots(c), 1):
            for name, raw in connector(root).files():
                doc = f"{i}/{name}"
                if doc in c.rag_denied:
                    continue
                version = digest(raw)
                if version in seen:
                    duplicates += 1
                    continue
                seen.add(version)
                if len(seen) > legacy.MAX_FILES:
                    raise ValueError("Too many documents")
                if old.pop(doc, None) == version:
                    continue
                db.execute("delete from passages where doc=?", (doc,))
                body = parse(name, raw)
                for j, start in enumerate(range(0, len(body), size - overlap), 1):
                    inserted += 1
                    if inserted > legacy.MAX_CHUNKS:
                        raise ValueError("Too many passages")
                    db.execute(
                        "insert into passages values (?,?,?,?)",
                        (doc, version, f"{doc}#{j}", body[start : start + size]),
                    )
                    if start + size >= len(body):
                        break
                changed += 1
        db.executemany("delete from passages where doc=?", [(d,) for d in old])
        count = db.execute("select count(*) from passages").fetchone()[0]
        if count > legacy.MAX_CHUNKS:
            raise ValueError("Too many passages")
    return {
        "changed": changed,
        "deleted": len(old),
        "duplicates": duplicates,
        "chunks": count,
    }


class Encoder:
    def __init__(self, model, texts):
        if model == "lsa":
            from sklearn.decomposition import TruncatedSVD
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.pipeline import make_pipeline

            tf = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
            if len(set(texts)) == 1:
                # A single distinct sample has zero variance for SVD.
                self.model = tf.fit(texts)
                self.encode = lambda values: self.model.transform(values).toarray()
                return
            self.model = make_pipeline(
                tf, TruncatedSVD(n_components=min(64, len(texts)), random_state=42)
            ).fit(texts)
            self.encode = self.model.transform
        else:
            from sentence_transformers import SentenceTransformer

            self.model = SentenceTransformer(
                model, local_files_only=True, trust_remote_code=False
            )
            self.encode = self.model.encode


def fusion(*lists):
    scores = {}
    for ranking in lists:
        for position, key in enumerate(ranking, 1):
            scores[key] = scores.get(key, 0) + 1 / (60 + position)
    return sorted(scores, key=scores.get, reverse=True)


class Search:
    def __init__(self, c):
        self.config = c
        self.db = database(c)
        self.version = self.db.execute("pragma data_version").fetchone()
        self.check()
        self.rows = dict(self.db.execute("select id,body from passages order by id"))
        self.client = self.ranker = self.bm = None

    def check(self):
        if self.db.execute("pragma data_version").fetchone() != self.version:
            raise ValueError("Index changed during search")
        if self.db.execute("select value from rag_policy").fetchone() != (
            policy(self.config),
        ):
            raise ValueError("Reindex after policy change")

    def prepare(self):
        from qdrant_client import QdrantClient, models

        self.encoder = Encoder(self.config.rag_encoder, list(self.rows.values()))
        values = self.encoder.encode(list(self.rows.values())).tolist()
        client = QdrantClient(":memory:")
        client.create_collection(
            "docs",
            vectors_config=models.VectorParams(
                size=len(values[0]), distance=models.Distance.COSINE
            ),
        )
        client.upload_collection("docs", vectors=values, ids=list(range(len(values))))
        self.client = client

    def search(self, q, mode, k=5):
        self.check()
        words = tokens(q)[:12]
        if not words or not self.rows:
            return []
        keys = list(self.rows)
        if mode == "fts":
            expr = " OR ".join(f'"{w}"' for w in words)
            return [
                r[0]
                for r in self.db.execute(
                    "select id from passages where passages match ? order by rank limit ?",
                    (expr, k),
                )
            ]
        ranks = []
        if mode in ("bm25", "hybrid", "rerank"):
            from rank_bm25 import BM25Okapi

            if self.bm is None:
                self.bm = BM25Okapi([tokens(x) or [""] for x in self.rows.values()])
            scores = self.bm.get_scores(words)
            ranks.append(
                [
                    keys[j]
                    for j in sorted(range(len(keys)), key=lambda j: -scores[j])
                    if scores[j] > 0
                ][: max(k, 30)]
            )
        if mode in ("dense", "hybrid", "rerank"):
            if self.client is None:
                self.prepare()
            vec = self.encoder.encode([q])[0].tolist()
            ranks.append(
                [
                    keys[p.id]
                    for p in self.client.query_points(
                        "docs", query=vec, limit=max(k, 30), score_threshold=0.10
                    ).points
                ]
            )
        if not ranks:
            raise ValueError("Unknown backend")
        result = fusion(*ranks)
        if mode == "rerank" and result:
            if self.ranker is None:
                from sentence_transformers import CrossEncoder

                self.ranker = CrossEncoder(
                    self.config.rag_reranker,
                    local_files_only=True,
                    trust_remote_code=False,
                )
            candidates = result[:30]
            scores = self.ranker.predict([(q, self.rows[key]) for key in candidates])
            result = [key for _, key in sorted(zip(scores, candidates), reverse=True)]
        return result[:k]

    def close(self):
        self.db.close()
        if self.client:
            self.client.close()


# A worker owns its SQLite connection. A reindex invalidates cached model state.
_worker = threading.local()


def lookup(c, q):
    from .errors import BackendError

    try:
        path = Path(str(Path(c.documents_index_path).expanduser()) + ".rag")
        if path.is_symlink():
            raise ValueError("Unsafe index")
        stat = path.stat()
        key = (
            path.resolve(),
            stat.st_ino,
            stat.st_mtime_ns,
            policy(c),
            c.rag_encoder,
            c.rag_reranker,
        )
        search = getattr(_worker, "search", None)
        if (
            search is None
            or _worker.key != key
            or search.db.execute("pragma data_version").fetchone() != search.version
        ):
            if search:
                search.close()
                _worker.search = None
            search = Search(c)
            _worker.search = search
            _worker.key = key
        result = [
            {"title": i, "excerpt": search.rows[i], "url": None, "kind": "document"}
            for i in search.search(q, c.rag_mode, 3)
        ]
        search.check()
        return result
    except Exception as exc:
        raise BackendError(
            "rag_unavailable",
            "Check approved folders, local models and the April retrieval index.",
        ) from exc


if __name__ == "__main__":
    from .config import load_config

    print(sync(load_config()))
