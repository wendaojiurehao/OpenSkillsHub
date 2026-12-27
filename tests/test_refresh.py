from pathlib import Path

import pytest
import yaml

from scripts.check_refresh import check_file, check_snapshot, handwritten


@pytest.mark.parametrize(
    "path",
    [
        "categories/2-1.md",
        "reports/weekly/2026-W51.json",
        "reports/daily/2026-12-21.json",
        "reports/monthly/2026-12.json",
    ],
)
def test_generated_file(path):
    check_file(path)


@pytest.mark.parametrize(
    "path",
    [
        ".github/workflows/sync.yml",
        "skills/demo/SKILL.md",
        "config/archives.json",
        "reports/initial.json",
        "categories/../README.md",
    ],
)
def test_non_catalog_file(path):
    with pytest.raises(ValueError):
        check_file(path)


def test_only_generated_readme_text_can_change():
    text = "intro<!-- generated -->table<!-- /generated -->end"
    assert handwritten(text) == handwritten(text.replace("table", "new"))
    assert handwritten(text) != handwritten(text + "edit")
    with pytest.raises(ValueError):
        handwritten("missing")


def test_refresh_requires_complete_evidence():
    rows = [{"id": "a", "repository": "org/a", "local_path": "skills/a", "package_hash": "abc"}]
    data = {
        "rows": rows,
        "previous": rows,
        "report": {"processed": ["org/a"], "pending": [], "errors": [], "records": 1},
        "sources": ["org/a"],
        "archives": {"a": "abc"},
        "observation": {"day": "today", "ok": 1, "failures": {}},
        "stats": {"today": {"org/a": {"stargazers_count": 0}}},
    }
    check_snapshot(**data)
    for change in [
        {"report": dict(data["report"], errors=["parse"])},
        {"report": dict(data["report"], pending=["org/b"])},
        {"previous": rows + [{"repository": "org/b"}]},
        {"sources": ["org/a", "org/b"]},
        {"archives": {}},
        {"stats": {"today": {"org/a": {"error": "HTTPError"}}}},
        {"observation": dict(data["observation"], failures={"org/a": {}})},
    ]:
        with pytest.raises(ValueError):
            check_snapshot(**(data | change))


def test_only_validated_main_refresh_can_publish():
    jobs = yaml.safe_load(Path(".github/workflows/sync.yml").read_text(encoding="utf8"))["jobs"]
    propose = jobs["propose"]
    assert propose["needs"] == "collect"
    assert "refs/heads/main" in propose["if"]
    assert "inputs.propose" in propose["if"]
    steps = {step["id"]: step for step in propose["steps"] if "id" in step}
    assert 'test "$(git write-tree)" = "$CHECKED_TREE"' in steps["pr"]["run"]
    assert "steps.pr.outputs.number" in steps["merge"]["if"]
    assert "AUTO_INDEX_MERGE" in steps["merge"]["if"]
    assert propose["permissions"]["actions"] == "read"
    checks = steps["checks"]["run"]
    assert "check.yml/runs?event=pull_request&head_sha=$HEAD_SHA" in checks
    assert ".head_branch == env.EXPECTED_BRANCH" in checks
    assert 'success) echo "passed=true"' in checks
    assert "action_required|waiting)" in checks
    assert "sleep 10" in checks.split("action_required|waiting)", 1)[1].split(";;", 1)[0]
    assert "steps.checks.outputs.passed == 'true'" in steps["merge"]["if"]
    assert 'sha="$HEAD_SHA"' in steps["merge"]["run"]
    assert ".base.sha == env.GITHUB_SHA" in steps["merge"]["run"]
    assert jobs["publish"]["if"] == "needs.propose.outputs.merged == 'true'"
    assert jobs["publish"]["permissions"] == {"actions": "write"}


def test_both_workflows_install_semantic_dependencies():
    for workflow, job in [("sync", "collect"), ("check", "test")]:
        path = Path(f".github/workflows/{workflow}.yml")
        steps = yaml.safe_load(path.read_text(encoding="utf8"))["jobs"][job]["steps"]
        assert any(
            'pip install -r requirements.txt ".[semantic]"' in step.get("run", "") for step in steps
        )


def test_checks_avoid_duplicate_pr_push_runs():
    workflow = yaml.safe_load(Path(".github/workflows/check.yml").read_text(encoding="utf8"))
    triggers = workflow.get("on", workflow.get(True))
    assert set(triggers) == {"push", "pull_request", "workflow_dispatch", "workflow_call"}
    assert triggers["workflow_call"]["inputs"]["revision"]["required"]
    assert triggers["push"] == {"branches": ["main"]}
    assert triggers["pull_request"] is None
    assert triggers["workflow_dispatch"] is None


def test_workflow_queries_match_check_trigger_scope():
    workflow = yaml.safe_load(Path(".github/workflows/check.yml").read_text(encoding="utf8"))
    triggers = workflow.get("on", workflow.get(True))
    release = yaml.safe_load(Path(".github/workflows/release.yml").read_text(encoding="utf8"))
    release_code = release["jobs"]["draft"]["steps"][-2]["run"]
    assert "event=push&head_sha=$GITHUB_SHA&branch=main" in release_code
    assert "main" in triggers["push"]["branches"]
    sync = yaml.safe_load(Path(".github/workflows/sync.yml").read_text(encoding="utf8"))
    checks = next(step["run"] for step in sync["jobs"]["propose"]["steps"] if step.get("id") == "checks")
    assert "event=pull_request&head_sha=$HEAD_SHA" in checks
    assert triggers["pull_request"] is None


def test_release_preview_defaults_to_build_only_and_pins_publication():
    workflow = yaml.safe_load(Path(".github/workflows/release.yml").read_text(encoding="utf8"))
    triggers = workflow.get("on", workflow.get(True))
    assert set(triggers) == {"workflow_dispatch"}
    assert triggers["workflow_dispatch"]["inputs"]["create_draft"]["default"] is False
    assert workflow["permissions"] == {"contents": "read"}
    draft = workflow["jobs"]["draft"]
    assert draft["needs"] == "build"
    assert "refs/heads/main" in draft["if"] and "inputs.create_draft" in draft["if"]
    code = draft["steps"][-2]["run"]
    assert 'gh release create "v$VERSION" --draft' in code
    assert '.head_sha == env.GITHUB_SHA and .conclusion == "success"' in code
    assert "sha256sum --check" in code
    assert '.path == ".github/workflows/check.yml"' in code
    assert '.head_branch == "main"' in code and 'actions/runs/$CHECKED_RUN' in code
    publish = draft["steps"][-1]
    assert "inputs.checked_run != ''" in publish["if"]
    assert "PAUSE_AUTO_RELEASE" in publish["if"]
    assert publish["run"].index("sha256sum --check") < publish["run"].index("--draft=false")
    assert '.targetCommitish == env.GITHUB_SHA' in publish["run"]
