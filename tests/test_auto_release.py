import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

from scripts import auto_release as release


@pytest.mark.parametrize("path", [
    "README.md", "docs/usage.md", "CHANGELOG.md", "reports/latest.json", "categories/1-1.md",
    "catalog/index.json", "tests/test_hub.py", ".github/workflows/auto-release.yml",
])
def test_non_product_change_skips_release(path):
    assert release.plan("1.0.0", "1.0.0", [path]) == ("skip", "1.0.0")


@pytest.mark.parametrize("path", [
    "skillhub.py", "services.py", "web/app.js", "web/index.html", "scripts/build_pages.py",
    "requirements.txt", "pyproject.toml",
])
def test_single_bump_then_publication_and_stop(path):
    assert release.plan("0.6.9", "0.6.9", [path, "README.md"]) == ("bump", "0.6.10")
    assert release.plan("0.6.10", "0.6.9", [path]) == ("publish", "0.6.10")
    assert release.plan("0.6.10", "0.6.10", []) == ("skip", "0.6.10")


@pytest.mark.parametrize("current", ["0.5.0", "0.6.00", "v1.0", "0.6.0rc1"])
def test_bad_or_older_versions_stop(current):
    with pytest.raises(ValueError):
        release.plan(current, "0.6.0", ["services.py"])


def test_local_git_release_cycle(tmp_path, monkeypatch):
    script = Path(release.__file__).resolve()
    monkeypatch.chdir(tmp_path)

    def git(*args):
        subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.org", *args],
                       check=True, capture_output=True)

    def run(version):
        return subprocess.check_output(
            [sys.executable, str(script), version, "--write"], text=True
        ).splitlines()

    git("init")
    Path("pyproject.toml").write_text('[project]\nversion="0.6.0"\n', encoding="utf8")
    Path("services.py").write_text('{"version": "0.6.0"}\n', encoding="utf8")
    Path("CHANGELOG.md").write_text("## 0.6.0 · 2026-12-27\n", encoding="utf8")
    git("add", ".")
    git("commit", "-m", "initial")
    git("tag", "v0.6.0")
    assert run("v0.6.0")[0] == "action=skip"
    Path("skillhub.py").write_text("pass\n")
    git("add", "skillhub.py")
    git("commit", "-m", "feature")
    assert run("v0.6.0") == ["action=bump", "version=0.6.1"]
    assert tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"] == "0.6.1"
    assert '"0.6.1"' in Path("services.py").read_text()
    assert Path("CHANGELOG.md").read_text(encoding="utf8").count("## 0.6.1") == 1
    git("commit", "-am", "version")
    assert run("v0.6.0")[0] == "action=publish"
    git("tag", "v0.6.1")
    assert run("v0.6.1")[0] == "action=skip"


def workflow(name):
    return yaml.safe_load(Path(f".github/workflows/{name}.yml").read_text(encoding="utf8"))


def test_only_checked_main_can_propose_and_merge():
    auto = workflow("auto-release")
    assert auto.get("on", auto.get(True))["workflow_run"]["branches"] == ["main"]
    jobs = auto["jobs"]
    guard = jobs["plan"]["if"]
    for check in ["head_sha == github.sha", "head_repository.full_name == github.repository",
                  "conclusion == 'success'", "PAUSE_AUTO_RELEASE"]:
        assert check in guard
    verify = jobs["verify"]["steps"][0]
    assert "needs.propose.outputs.revision" in verify["env"]["REVISION"]
    assert "workflows/check.yml/dispatches" in verify["run"]
    assert ".head_sha == env.REVISION" in verify["run"]
    assert "verify" in jobs["merge"]["needs"]
    merge = jobs["merge"]["steps"][0]["run"]
    for check in [".head.sha == env.REVISION", ".base.sha == env.GITHUB_SHA",
                  "github-actions[bot]", 'sha="$REVISION"', "gh workflow run check.yml"]:
        assert check in merge
    assert "action == 'publish'" in jobs["publish"]["if"]


def test_retry_only_unassigned_macos_runner():
    retry = workflow("retry-runner")["jobs"]["retry"]
    assert "run_attempt < 3" in retry["if"]
    code = retry["steps"][0]["run"]
    for guard in ["length == 1", "macos-latest", "(.steps | length) == 0",
                  "not acquired by Runner of type hosted", "rerun-failed-jobs"]:
        assert guard in code


def test_trusted_merge_permissions_and_commit_lock():
    trusted = workflow("trusted-merge")
    assert trusted["permissions"] == {}
    job = trusted["jobs"]["merge"]
    assert "event == 'pull_request'" in job["if"]
    assert "conclusion == 'success'" in job["if"]
    assert "head_repository.full_name == github.repository" in job["if"]
    assert "actor.id == 197871020" in job["if"]
    assert "PAUSE_OWNER_MERGE" in job["if"]
    assert all("uses" not in step for step in job["steps"])
    merge = job["steps"][-1]["run"]
    assert '.mergeable_state == "clean"' in merge
    assert 'sha="$REVISION"' in merge
    assert "gh workflow run check.yml" in merge
    assert "gh workflow run pages.yml" in merge


@pytest.mark.skipif(not shutil.which("jq"), reason="jq is included on Ubuntu CI")
def test_owner_gate_rejects_untrusted_or_stale_pull_requests():
    steps = workflow("trusted-merge")["jobs"]["merge"]["steps"]
    expression = re.search(r"jq -e '(\.state .*?)' <<< \"\$pr\"", steps[0]["run"], re.DOTALL)[1]
    repo = "wendaojiurehao/OpenSkillsHub"
    env = dict(os.environ, GITHUB_REPOSITORY=repo, BRANCH="feat/example", HEAD_SHA="tip", BASE_SHA="base")
    head = {"repo": {"full_name": repo}, "sha": "tip", "ref": "feat/example"}
    pr = {"state": "open", "draft": False, "user": {"id": 197871020},
          "base": {"ref": "main", "sha": "base"}, "head": head, "labels": []}

    def eligible(**changes):
        result = subprocess.run(
            ["jq", "-e", expression], text=True, input=json.dumps(pr | changes),
            check=False, capture_output=True, env=env,
        )
        assert result.returncode in (0, 1), result.stderr
        return result.returncode == 0

    assert eligible()
    assert not eligible(user={"id": 1})
    assert not eligible(draft=True)
    assert not eligible(labels=[{"name": "manual-merge"}])
    assert not eligible(head=dict(head, sha="replaced"))
    assert not eligible(head=dict(head, repo={"full_name": "someone/fork"}))
    assert not eligible(base={"ref": "main", "sha": "other"})
    env["BRANCH"] = "untrusted/example"
    assert not eligible(head=dict(head, ref=env["BRANCH"]))
