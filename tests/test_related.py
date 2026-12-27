import pytest

import registry
import retrieval


def make_row(
    uid,
    name,
    *,
    description="",
    categories=(),
    primary=None,
    package=None,
    findings=None,
    status=None,
    **extra,
):
    row = {
        "id": uid,
        "name": name,
        "description": description,
        "categories": list(categories),
        "primary_category": primary or (categories[0] if categories else ""),
        "package_hash": package or uid,
        "findings": [] if findings is None else findings,
        "duplicate_of": None,
    }
    if status is not None:
        row["security_status"] = status
    row.update(extra)
    return row


def test_unknown_id_and_empty_limit():
    rows = [make_row("a", "pdf-editor", categories=["office"])]
    with pytest.raises(ValueError):
        retrieval.related(rows, "missing")
    assert retrieval.related(rows, "a", limit=0) == []
    assert retrieval.related(rows, "a", limit=-1) == []


def test_no_relevance_returns_empty():
    seed = make_row(
        "seed",
        "quant-backtest",
        description="vectorized market backtesting engine",
        categories=["quant"],
    )
    other = make_row(
        "other",
        "wedding-invitation",
        description="floral calligraphy stationery templates",
        categories=["design"],
    )
    assert retrieval.related([seed, other], "seed") == []


def test_shared_categories_name_and_content_are_ranked():
    seed = make_row(
        "seed",
        "pdf-editor",
        description="edit pdf documents",
        categories=["office"],
    )
    same_category = make_row(
        "category",
        "spreadsheet",
        description="format tables",
        categories=["office"],
    )
    same_name = make_row(
        "name",
        "pdf-converter",
        description="convert images",
        categories=["docs"],
    )
    same_content = make_row(
        "content",
        "invoice-reader",
        description="read pdf invoices",
        categories=["finance"],
    )
    result = retrieval.related(
        [seed, same_content, same_name, same_category], "seed"
    )
    assert [row["id"] for row in result] == ["category", "name", "content"]


def test_filters_duplicates_risk_and_missing_evidence():
    seed = make_row(
        "seed",
        "pdf-editor",
        description="edit pdf documents",
        categories=["office"],
        package="pkg-seed",
    )
    same_package = make_row(
        "copy",
        "pdf-editor-copy",
        description="edit pdf documents",
        categories=["office"],
        package="pkg-seed",
    )
    duplicate = make_row(
        "dup",
        "pdf-helper",
        description="edit pdf documents",
        categories=["office"],
        package="pkg-dup",
        duplicate_of="canonical",
    )
    risky = make_row(
        "risk",
        "pdf-helper",
        description="edit pdf documents",
        categories=["office"],
        findings=[["SKILL.md", 1, "deletion"]],
        status="REVIEW_REQUIRED",
    )
    flagged_without_evidence = make_row(
        "flagged",
        "pdf-helper",
        description="edit pdf documents",
        categories=["office"],
        status="REVIEW_REQUIRED",
    )
    missing_findings = make_row(
        "no-findings",
        "pdf-helper",
        description="edit pdf documents",
        categories=["office"],
    )
    missing_findings.pop("findings")
    preferred = make_row(
        "preferred",
        "pdf-editor",
        description="edit pdf documents",
        categories=["office"],
        package="pkg-shared",
        status="UNREVIEWED",
    )
    weaker_same_package = make_row(
        "weaker",
        "notes",
        description="take notes",
        categories=["office"],
        package="pkg-shared",
    )
    rows = [
        seed,
        same_package,
        duplicate,
        risky,
        flagged_without_evidence,
        missing_findings,
        weaker_same_package,
        preferred,
    ]
    result = retrieval.related(rows, "seed")
    assert result == [preferred]
    assert result[0] is preferred
    assert all(row["findings"] == [] for row in result)


def test_stable_order_limit_and_input_independence():
    seed = make_row(
        "seed",
        "pdf-editor",
        description="edit pdf documents",
        categories=["office"],
    )
    beta = make_row("b", "beta", categories=["office"])
    alpha = make_row("a", "alpha", categories=["office"])
    gamma = make_row("c", "gamma", categories=["office"])
    forward = retrieval.related([seed, beta, alpha, gamma], "seed")
    backward = retrieval.related([gamma, alpha, beta, seed], "seed")
    assert [row["id"] for row in forward] == ["a", "b", "c"]
    assert [row["id"] for row in backward] == ["a", "b", "c"]
    assert retrieval.related([seed, beta, alpha, gamma], "seed", limit=2) == forward[:2]


def test_chinese_content_overlap():
    seed = make_row(
        "seed",
        "tdd",
        description="write tests first",
        description_zh="用测试驱动软件开发",
        categories=["quality"],
    )
    other = make_row(
        "other",
        "qa-guide",
        description="quality process",
        description_zh="软件测试与质量保障",
        categories=["testing"],
    )
    assert retrieval.related([seed, other], "seed") == [other]


def test_real_catalog_smoke():
    rows = registry.read("catalog/index.json")
    uid = "b6d1a4791d87b89a"
    results = retrieval.related(rows, uid)
    assert 1 <= len(results) <= 5
    assert len({row["package_hash"] for row in results}) == len(results)
    by_id = {row["id"]: row for row in rows}
    seed = by_id[uid]
    assert all(row["id"] != uid for row in results)
    assert all(row["package_hash"] != seed["package_hash"] for row in results)
    assert all(row["findings"] == [] for row in results)
    assert all(any(row is original for original in rows) for row in results)
    assert retrieval.related(rows, uid, limit=1) == results[:1]
