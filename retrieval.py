"""Local bilingual query expansion and optional vector similarity."""

import json
import math
import re
import unicodedata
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


_RELATED_STOPWORDS = {
    "a", "about", "agent", "agents", "all", "also", "an", "and", "any", "are",
    "as", "at", "automation", "based", "be", "between", "by", "can", "data",
    "each", "file", "files", "for", "from", "get", "help", "helps", "how",
    "in", "into", "is", "it", "just", "like", "make", "makes", "more", "most",
    "new", "not", "of", "on", "one", "only", "or", "other", "over", "run",
    "running", "set", "should", "skill", "skills", "such", "support", "supports",
    "text", "than", "that", "the", "their", "them", "then", "there", "these",
    "this", "those", "three", "to", "tool", "tools", "two", "under", "use",
    "used", "using", "via", "what", "when", "where", "which", "while", "who",
    "why", "will", "with", "within", "without", "you", "your",
}
_ZH_STOPWORDS = {
    "一个", "一些", "包括", "并且", "以便", "以及", "之前", "之后", "不是", "不会",
    "不能", "什么", "他们", "你的", "使用", "信息", "其他", "内容", "创建", "工作",
    "工具", "帮助", "当你", "当前", "我们", "或者", "所有", "技能", "提供",
    "支持", "文件", "方式", "时候", "某些", "每个", "没有", "生成", "用于", "的时",
    "相关", "管理", "自动", "处理", "操作", "流程", "任务", "需要", "进行", "通过",
    "那些", "这些", "这个", "这样", "这种", "基于", "完成", "实现", "可以", "如果",
}


def _related_tokens(text):
    tokens = set()
    for part in re.findall(
        r"[a-z0-9]+|[\u4e00-\u9fff]+", unicodedata.normalize("NFKC", text or "").casefold()
    ):
        if part.isascii():
            if len(part) >= 2 and not part.isdigit() and part not in _RELATED_STOPWORDS:
                tokens.add(part)
        elif len(part) == 1:
            if part not in _ZH_STOPWORDS:
                tokens.add(part)
        else:
            tokens.update(
                part[i : i + 2]
                for i in range(len(part) - 1)
                if part[i : i + 2] not in _ZH_STOPWORDS
            )
    return tokens


def _related_features(row):
    name = unicodedata.normalize("NFKC", row.get("name") or "").casefold().strip()
    categories = {
        unicodedata.normalize("NFKC", value).casefold().strip()
        for value in row.get("categories") or []
        if isinstance(value, str) and value.strip()
    }
    primary = unicodedata.normalize(
        "NFKC", row.get("primary_category") or ""
    ).casefold().strip()
    text = " ".join(
        row.get(field) or ""
        for field in ("description", "description_zh", "translation_zh")
    )
    return name, _related_tokens(name), categories, primary, _related_tokens(text)


def _related_score(seed, candidate):
    seed_name, seed_words, seed_cats, seed_primary, seed_text = seed
    name, words, cats, primary, text = candidate
    shared_cats = seed_cats & cats
    shared_name = seed_words & words
    shared_text = seed_text & text
    if not (shared_cats or shared_name or shared_text):
        return 0.0
    score = 3.0 * len(shared_cats)
    if seed_primary and seed_primary == primary:
        score += 1.5
    score += 2.0 * len(shared_name)
    if seed_name and seed_name == name:
        score += 2.0
    if shared_text:
        score += 2.0 * len(shared_text) / math.sqrt(len(seed_text) * len(text))
    return score


def related(rows, uid, limit=5):
    seed = next((row for row in rows if row.get("id") == uid), None)
    if seed is None:
        raise ValueError(f"未知技能 ID · {uid}")
    if limit <= 0:
        return []
    seed_package = seed.get("package_hash")
    seed_features = _related_features(seed)
    ranked = []
    for row in rows:
        findings = row.get("findings")
        if (
            row.get("id") == uid
            or row.get("duplicate_of")
            or row.get("security_status") == "REVIEW_REQUIRED"
            or findings != []
        ):
            continue
        if seed_package is not None and row.get("package_hash") == seed_package:
            continue
        score = _related_score(seed_features, _related_features(row))
        if score > 0:
            ranked.append((score, row))
    ranked.sort(
        key=lambda item: (
            -item[0],
            unicodedata.normalize("NFKC", item[1].get("name") or "").casefold(),
            item[1].get("id") or "",
        )
    )
    result = []
    seen = {seed_package} if seed_package is not None else set()
    for _, row in ranked:
        package = row.get("package_hash")
        if package is not None:
            if package in seen:
                continue
            seen.add(package)
        result.append(row)
        if len(result) >= limit:
            break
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
