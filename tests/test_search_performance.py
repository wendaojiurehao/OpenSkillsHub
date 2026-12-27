import json
import statistics
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import catalog_view
import registry
import services


def make_row(
    uid,
    name,
    *,
    description="",
    repository="org/repo",
    categories=(),
    package_hash=None,
    score=0,
    findings=None,
    description_zh=None,
    translation_zh=None,
    **extra,
):
    row = {
        "id": uid,
        "name": name,
        "description": description,
        "repository": repository,
        "categories": list(categories),
        "package_hash": package_hash or uid,
        "documentation_score": score,
        "findings": [] if findings is None else findings,
        "local_path": None,
        "source_url": "https://example.invalid/" + uid,
        "security_status": "UNREVIEWED",
        "license": "unknown",
    }
    if description_zh is not None:
        row["description_zh"] = description_zh
    if translation_zh is not None:
        row["translation_zh"] = translation_zh
    row.update(extra)
    return row


def call_tool(root, mid, name, query="", *, decoder=json.loads):
    response = services.rpc(
        {
            "id": mid,
            "method": "tools/call",
            "params": {"name": name, "arguments": {"query": query}},
        },
        root,
    )
    assert "result" in response, response
    return decoder(response["result"]["content"][0]["text"])


def write_index(root, rows):
    registry.dump(Path(root) / "catalog/index.json", rows)


def test_repeated_mcp_calls_parse_catalog_once_and_reload_after_replace(
    tmp_path, monkeypatch
):
    root = tmp_path
    first = [
        make_row("one", "alpha", description="first", categories=["old"]),
        make_row("two", "beta", description="second", categories=["old"]),
    ]
    second = [
        make_row("one", "alpha", description="first", categories=["new"]),
        make_row("two", "beta", description="second", categories=["new"]),
    ]
    write_index(root, first)

    loads = []
    original_loads = json.loads

    def counting_loads(text, *args, **kwargs):
        loads.append(text)
        return original_loads(text, *args, **kwargs)

    monkeypatch.setattr(json, "loads", counting_loads)

    assert [
        r["id"]
        for r in call_tool(
            root, 1, "search_skills", "alpha", decoder=original_loads
        )
    ] == ["one"]
    assert [
        r["id"]
        for r in call_tool(
            root, 2, "search_skills", "second", decoder=original_loads
        )
    ] == ["two"]
    assert call_tool(root, 3, "list_categories", decoder=original_loads) == ["old"]
    assert len(loads) == 1

    path = root / "catalog/index.json"
    temporary = path.with_suffix(".replacement")
    temporary.write_text(
        json.dumps(second, ensure_ascii=False, indent=1) + "\n", encoding="utf8"
    )
    assert temporary.stat().st_size == path.stat().st_size
    temporary.replace(path)

    assert call_tool(root, 4, "list_categories", decoder=original_loads) == ["new"]
    assert [
        r["id"]
        for r in call_tool(
            root, 5, "search_skills", "alpha", decoder=original_loads
        )
    ] == ["one"]
    assert len(loads) == 2


def test_catalog_cache_is_scoped_by_root_and_bypasses_monkeypatched_read(
    tmp_path, monkeypatch
):
    root_a = tmp_path / "a"
    root_b = tmp_path / "b"
    write_index(root_a, [make_row("a1", "alpha", categories=["cat-a"])])
    write_index(root_b, [make_row("b1", "beta", categories=["cat-b"])])

    assert call_tool(root_a, 1, "list_categories") == ["cat-a"]
    assert call_tool(root_b, 2, "list_categories") == ["cat-b"]
    assert call_tool(root_a, 3, "list_categories") == ["cat-a"]

    current = [make_row("p1", "patched", categories=["patched-a"])]
    calls = []

    def fake_read(*args):
        calls.append(args)
        return current

    monkeypatch.setattr(services, "read", fake_read)
    assert call_tool(root_a, 4, "list_categories") == ["patched-a"]
    current = [make_row("p2", "patched", categories=["patched-b"])]
    assert call_tool(root_a, 5, "list_categories") == ["patched-b"]
    assert len(calls) == 2


def test_missing_and_invalid_index_keep_error_and_notification_semantics(tmp_path):
    root = tmp_path / "workspace"
    assert call_tool(root, 1, "list_categories") == []

    path = root / "catalog/index.json"
    path.parent.mkdir(parents=True)
    path.write_text("{", encoding="utf8")
    assert (
        services.rpc({"method": "notifications/initialized", "params": {}}, root)
        is None
    )
    invalid = services.rpc(
        {
            "id": 2,
            "method": "tools/call",
            "params": {"name": "search_skills", "arguments": {"query": 5}},
        },
        root,
    )
    assert invalid["error"]["code"] == -32602
    with pytest.raises(ValueError):
        services.rpc(
            {
                "id": 3,
                "method": "tools/call",
                "params": {"name": "list_categories", "arguments": {}},
            },
            root,
        )

    write_index(root, [make_row("fixed", "fixed", categories=["fixed"])])
    assert call_tool(root, 4, "list_categories") == ["fixed"]


def test_repeated_search_reuses_normalized_row_fields(monkeypatch):
    rows = [
        make_row(
            "cache-unique-a",
            "UniqueAlpha",
            description="perf-cache-token-alpha",
            categories=["unique-cat"],
        ),
        make_row(
            "cache-unique-b",
            "UniqueBeta",
            description="perf-cache-token-beta",
            categories=["unique-cat"],
        ),
    ]
    calls = []
    original = services.normalize

    def counting_normalize(text):
        calls.append(text)
        return original(text)

    monkeypatch.setattr(services, "normalize", counting_normalize)

    first = services.search(rows, "perf-cache-token-alpha")
    assert [r["id"] for r in first] == ["cache-unique-a"]
    assert len(calls) > 1
    calls.clear()

    assert [r["id"] for r in services.search(rows, "perf-cache-token-alpha")] == [
        "cache-unique-a"
    ]
    assert len(calls) == 1  # Only the query is normalized on a repeated search.
    calls.clear()

    assert [r["id"] for r in services.search(rows, "unique-cat")] == [
        "cache-unique-a",
        "cache-unique-b",
    ]
    assert len(calls) == 1


def test_search_reflects_row_mutations_without_mutating_rows():
    row = make_row(
        "mutable-1",
        "MutablePDF",
        description="first-token",
        categories=["start"],
        description_zh="初始描述",
    )
    rows = [row]
    before = dict(row)
    assert services.search(rows, "first-token") == [row]
    assert services.search(rows, "初始描述") == [row]
    assert row == before

    row["description"] = "second-token"
    assert services.search(rows, "first-token") == []
    assert services.search(rows, "second-token") == [row]
    row["categories"].append("extra-cat")
    assert services.search(rows, "extra-cat") == [row]
    row["description_zh"] = "更新描述"
    assert services.search(rows, "初始描述") == []
    assert services.search(rows, "更新描述") == [row]


def test_search_cache_invalidates_when_aliases_change(monkeypatch):
    rows = [
        make_row("alias-1", "custom-skill", description="english only"),
    ]
    assert services.search(rows, "新增别名") == []

    monkeypatch.setitem(services.ALIASES, "custom-skill", ("新增别名",))
    assert [r["id"] for r in services.search(rows, "新增别名")] == ["alias-1"]

    monkeypatch.delitem(services.ALIASES, "custom-skill")
    assert services.search(rows, "新增别名") == []
    assert [r["id"] for r in services.search(rows, "english only")] == [
        "alias-1"
    ]


def legacy_rank(rows, q):
    phrase = catalog_view.normalize(q)
    if not phrase:
        return sorted(rows, key=lambda r: -r["documentation_score"])
    terms = phrase.split()
    ranked = []
    for row in rows:
        name = catalog_view.normalize(row["name"])
        aliases = [
            catalog_view.normalize(a)
            for a in catalog_view.ALIASES.get(name, ())
        ]
        fields = [
            row["id"],
            name,
            row["repository"],
            row["description"],
            row.get("description_zh") or "",
            row.get("translation_zh") or "",
            *row["categories"],
            *aliases,
        ]
        text = catalog_view.normalize(" ".join(fields))
        if not all(term in text for term in terms):
            continue
        priority = (
            phrase == row["id"],
            phrase == name,
            phrase in aliases,
            sum(term in name or term in aliases for term in terms),
            phrase in name,
            phrase in (row.get("description_zh") or "").casefold(),
            phrase in text,
            row["documentation_score"],
        )
        ranked.append((priority, row))
    return [
        row for _, row in sorted(ranked, key=lambda pair: pair[0], reverse=True)
    ]


def legacy_search(rows, q, *, unique=False):
    matches = legacy_rank(rows, q)
    if not unique:
        return matches
    packages = {}
    for row in matches:
        packages.setdefault(row["package_hash"], row)
    return list(packages.values())


def test_search_matches_legacy_ordering_deduplication_and_bilingual_rules():
    rows = [
        make_row(
            "pdf-id",
            "PDF",
            description="Extract text",
            repository="openai/skills",
            categories=["办公自动化"],
            package_hash="pkg-pdf",
            score=20,
        ),
        make_row(
            "pdf-dup",
            "pdf-copy",
            description="PDF backup",
            repository="other/skills",
            categories=["办公自动化"],
            package_hash="pkg-pdf",
            score=10,
        ),
        make_row(
            "xlsx-id",
            "xlsx",
            description="Spreadsheet work",
            repository="anthropics/skills",
            categories=["办公自动化"],
            package_hash="pkg-xlsx",
            score=30,
        ),
        make_row(
            "frontend-id",
            "frontend-design",
            description="Build interfaces",
            repository="anthropics/skills",
            categories=["前端开发"],
            package_hash="pkg-frontend",
            score=15,
            description_zh="前端界面设计",
            translation_zh="制作网页",
        ),
        make_row(
            "lit-id",
            "literature-review",
            description="Review papers",
            repository="org/research",
            categories=["学术研究"],
            package_hash="pkg-lit",
            score=15,
        ),
        make_row(
            "tie-a",
            "tie-one",
            description="stable tie alpha",
            repository="org/ties",
            categories=["其他"],
            package_hash="pkg-tie-a",
            score=5,
        ),
        make_row(
            "tie-b",
            "tie-two",
            description="stable tie beta",
            repository="org/ties",
            categories=["其他"],
            package_hash="pkg-tie-b",
            score=5,
        ),
    ]
    original_shape = [dict(row) for row in rows]
    queries = [
        "",
        "  PDF  ",
        "pdf-id",
        "PDF处理",
        "PDF文档",
        "Ｅｘｃｅｌ表格",
        "Excel",
        "文献综述",
        "文献检索",
        "前端设计 anthropics/skills",
        "openai/skills PDF",
        "办公自动化",
        "stable tie",
        "PDF backup other/skills",
        "missing-token",
        "A/B",
    ]
    for query in queries:
        for unique in (False, True):
            expected = legacy_search(rows, query, unique=unique)
            actual = services.search(rows, query, unique=unique)
            assert [r["id"] for r in actual] == [r["id"] for r in expected], query
    assert rows == original_shape


def benchmark(root=Path("."), repeat=3):
    """Print a local comparison against the pre-optimization search path."""
    root = Path(root).resolve()
    queries = [
        "pdf",
        "Excel表格",
        "文献综述",
        "前端设计 anthropics/skills",
        "openai/skills PDF",
        "测试",
        "office",
        "A/B",
    ]

    def legacy_message(mid, query):
        rows = registry.read(root / "catalog/index.json", [])
        out = legacy_search(rows, query, unique=True)[:8]
        return json.dumps(out, ensure_ascii=False)

    def current_message(mid, query):
        response = services.rpc(
            {
                "id": mid,
                "method": "tools/call",
                "params": {
                    "name": "search_skills",
                    "arguments": {"query": query},
                },
            },
            root,
        )
        return response["result"]["content"][0]["text"]

    def median_per_query(function):
        samples = []
        for _ in range(repeat):
            started = time.perf_counter()
            for mid, query in enumerate(queries):
                function(mid, query)
            samples.append((time.perf_counter() - started) / len(queries))
        return statistics.median(samples)

    legacy = median_per_query(legacy_message)
    services._load_catalog.cache_clear()
    services._normalized_fields.cache_clear()
    started = time.perf_counter()
    current_message(0, queries[0])
    cold = time.perf_counter() - started
    warm = median_per_query(current_message)
    for mid, query in enumerate(queries):
        assert legacy_message(mid, query) == current_message(mid, query), query
    print(f"legacy repeated per query:   {legacy * 1000:.2f} ms")
    print(f"current cold first query:    {cold * 1000:.2f} ms")
    print(f"current repeated per query:  {warm * 1000:.2f} ms")
    print(f"repeated speedup:            {legacy / warm:.1f}x")
    return {"legacy": legacy, "cold": cold, "warm": warm, "speedup": legacy / warm}


if __name__ == "__main__":
    benchmark()
