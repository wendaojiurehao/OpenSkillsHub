"""Local bilingual query expansion and optional vector similarity."""

import json
import math
import re
import urllib.request
from pathlib import Path

import registry as reg

STEPS = {
    "论文|毕业|研究|文献": [
        "literature-review",
        "citation-management",
        "statistical-analysis",
        "scientific-writing",
        "docx",
    ],
    "金融|股票|量化|回测": [
        "financial data",
        "time series",
        "backtest",
        "statistical-analysis",
    ],
    "网站|前端|网页": ["frontend-design", "webapp-testing", "deploy"],
    "答辩|演示|幻灯片": ["scientific-slides", "pptx"],
    "报表|财务|表格": ["xlsx", "spreadsheet", "pdf"],
}


def workflow(rows, q):
    from services import search

    if not q.strip():
        return []
    steps = list(
        dict.fromkeys(
            t
            for pattern, tasks in STEPS.items()
            if re.search(pattern, q)
            for t in tasks
        )
    ) or [q]
    safe = [r for r in rows if r.get("findings") == [] and not r.get("duplicate_of")]
    used = set()
    result = []
    for task in steps:
        matches = [
            r
            for r in search(safe, task)
            if r["id"] not in used
            and (
                task == q
                or all(
                    t in (r["name"] + " " + r["description"]).lower()
                    for t in task.split()
                )
            )
        ]
        if not matches:
            result.append({"step": task, "match": None})
            continue
        r = matches[0]
        used.add(r["id"])
        result.append(
            {
                "step": task,
                "match": r["id"],
                "name": r["name"],
                "source": r.get("source_url"),
                "archived": bool(r.get("local_path")),
                "reason": r.get("description_zh") or r["description"],
                "status": r.get("security_status"),
            }
        )
    return result


def embed(texts, model):
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/embed",
        data=json.dumps({"model": model, "input": texts}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as response:
        return json.load(response)["embeddings"]


def vector(rows, q, model):
    if not rows:
        return []
    path = Path("data/vectors") / (reg.sha(model.encode()) + ".json")
    try:
        cache = reg.read(path, {})
    except (ValueError, RecursionError):
        cache = {}
    if not isinstance(cache, dict):
        cache = {}
    texts = {
        r["id"]: r["name"]
        + " "
        + r["description"]
        + " "
        + (r.get("description_zh") or "")
        for r in rows
    }
    keys = {k: reg.sha(v.encode()) for k, v in texts.items()}
    query = embed([q], model)[0]
    pending = {}
    for uid, key in keys.items():
        vector = cache.get(key)
        if not isinstance(vector, list) or len(vector) != len(query) or not all(
            type(value) in (int, float) and math.isfinite(value) for value in vector
        ):
            pending[key] = uid
    todo = list(pending.values())
    for i in range(0, len(todo), 32):
        ids = todo[i : i + 32]
        for k, v in zip(ids, embed([texts[j] for j in ids], model), strict=True):
            cache[keys[k]] = v
        if i % 512 == 0:
            reg.dump(path, cache)
    if todo:
        reg.dump(path, cache)

    def cosine(r):
        v = cache[keys[r["id"]]]
        return sum(a * b for a, b in zip(query, v, strict=True)) / (
            math.hypot(*query) * math.hypot(*v) or 1
        )

    return sorted(rows, key=cosine, reverse=True)


def latent(rows, q):
    """Compute a low rank approximation to TF-IDF using a fixed random seed."""
    from collections import Counter

    import numpy as np

    def words(t):
        tokens = re.findall(r"[a-z0-9]+|[一-鿿]+", t.lower())
        return Counter(
            w
            for token in tokens
            for w in (
                [token]
                if token.isascii()
                else [token[i : i + 2] for i in range(max(1, len(token) - 1))]
            )
        )

    docs = [
        words(
            " ".join(
                [r["name"]] * 4
                + [
                    r["description"],
                    r.get("translation_zh") or "",
                    r.get("description_zh") or "",
                    *r["categories"],
                ]
            )
        )
        for r in rows
    ]
    freq = Counter(w for d in docs for w in d)
    vocab = {w: i for i, (w, _) in enumerate(freq.most_common(8000))}

    def vectorize(d):
        v = np.zeros(len(vocab), dtype=np.float32)
        for w, n in d.items():
            if w in vocab:
                v[vocab[w]] = (1 + math.log(n)) * math.log(1 + len(rows) / freq[w])
        return v / max(float(np.linalg.norm(v)), 1e-8)

    query = vectorize(words(q))
    if not query.any():
        return []
    matrix = np.stack([vectorize(d) for d in docs])
    basis = matrix @ np.random.default_rng(42).standard_normal(
        (len(vocab), 96), dtype=np.float32
    )
    for _ in range(2):
        basis = np.linalg.qr(basis, mode="reduced")[0]
        basis = matrix @ (matrix.T @ basis)
    u = np.linalg.qr(basis, mode="reduced")[0]
    direct = matrix @ query
    score = 0.6 * direct + 0.4 * (u @ (u.T @ direct))
    return [
        dict(rows[i], similarity=round(float(score[i]), 5))
        for i in np.argsort(-score, kind="stable")
        if score[i] > 0
    ]
