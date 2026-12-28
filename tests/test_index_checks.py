import pytest

from scripts import check_index_branch as checks

BRANCH = "index-update-42-1"
SHA = "a" * 40
REPO = "org/repo"
SUCCESS = {
    "id": 76, "event": "pull_request", "path": ".github/workflows/check.yml",
    "pull_requests": [{"number": 24}],
    "head_repository": {"full_name": REPO}, "head_branch": BRANCH, "head_sha": SHA,
    "status": "completed", "conclusion": "success", "run_attempt": 1,
}


def simulate(monkeypatch, *responses, job=None):
    states = iter(responses)

    def api(path):
        if path == f"commits/{BRANCH}":
            return {"sha": SHA}
        if path.startswith("actions/workflows/check.yml/runs?"):
            assert f"event=pull_request&head_sha={SHA}&branch={BRANCH}" in path
            return {"workflow_runs": [{"id": 76}]}
        if path == "actions/runs/76/jobs":
            assert job is not None
            return {"jobs": [job]}
        assert path == "actions/runs/76"
        return next(states)

    monkeypatch.setattr(checks, "api", api)
    monkeypatch.setattr(checks.time, "sleep", lambda _: None)


def test_wait_only_for_pull_request_checks(monkeypatch):
    simulate(monkeypatch, dict(SUCCESS, conclusion="action_required"),
             dict(SUCCESS, status="queued", conclusion=None), SUCCESS)
    checks.verify(REPO, BRANCH, SHA, "42", 24)


@pytest.mark.parametrize("change", [
    {"id": 77}, {"event": "workflow_dispatch"}, {"path": ".github/workflows/pages.yml"},
    {"head_repository": {"full_name": "other/repo"}}, {"head_branch": "main"},
    {"head_sha": "b" * 40}, {"pull_requests": [{"number": 25}]}, {"conclusion": "cancelled"},
    {"status": "waiting"}, {"conclusion": "failure", "run_attempt": 3},
])
def test_unrelated_or_unsuccessful_run_never_passes(monkeypatch, change):
    simulate(monkeypatch, SUCCESS | change)
    with pytest.raises((ValueError, RuntimeError)):
        checks.verify(REPO, BRANCH, SHA, "42", 24)


def test_no_checks_for_another_branch_or_revision(monkeypatch):
    simulate(monkeypatch)
    with pytest.raises(ValueError):
        checks.verify(REPO, BRANCH, SHA, "99", 24)
    with pytest.raises(ValueError):
        checks.verify(REPO, BRANCH, "b" * 40, "42", 24)


def test_wait_for_runner_retry_but_stop_on_test_failure(monkeypatch):
    failed = dict(SUCCESS, conclusion="failure")
    mac = {"name": "compatibility (macos-latest)", "conclusion": "cancelled", "steps": []}
    simulate(monkeypatch, failed, dict(SUCCESS, run_attempt=2), job=mac)
    checks.verify(REPO, BRANCH, SHA, "42", 24)
    simulate(monkeypatch, failed, job=dict(mac, steps=[{"conclusion": "failure"}]))
    with pytest.raises(RuntimeError):
        checks.verify(REPO, BRANCH, SHA, "42", 24)


def test_check_deadline(monkeypatch):
    simulate(monkeypatch)
    times = iter([0, 3600])
    monkeypatch.setattr(checks.time, "monotonic", lambda: next(times))
    with pytest.raises(TimeoutError):
        checks.verify(REPO, BRANCH, SHA, "42", 24)
