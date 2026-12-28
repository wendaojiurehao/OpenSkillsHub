"""Wait for the actual pull_request checks required by main branch protection."""

import json
import os
import re
import subprocess
import time


def api(path):
    args = ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"]
    return json.loads(subprocess.check_output(args))


def verify(repo, branch, sha, run_id, number):
    if not re.fullmatch(rf"index-update-{re.escape(run_id)}-[1-9][0-9]*", branch):
        raise ValueError("Unexpected index branch")
    if not re.fullmatch("[a-f0-9]{40}", sha) or api(f"commits/{branch}")["sha"] != sha:
        raise ValueError("Index branch changed before dispatch")
    query = (
        "actions/workflows/check.yml/runs?event=pull_request"
        f"&head_sha={sha}&branch={branch}&per_page=10"
    )
    check_id = None
    deadline = time.monotonic() + 55 * 60
    while time.monotonic() < deadline:
        if check_id is None:
            runs = api(query)["workflow_runs"]
            if not runs:
                time.sleep(10)
                continue
            check_id = runs[0]["id"]
            if type(check_id) is not int or check_id <= 0:
                raise ValueError("Missing check run ID")
            print(f"Checking https://github.com/{repo}/actions/runs/{check_id}", flush=True)
        path = f"actions/runs/{check_id}"
        run = api(path)
        if (
            run["id"] != check_id or run["event"] != "pull_request"
            or run["path"] != ".github/workflows/check.yml"
            or run["head_repository"]["full_name"] != repo
            or run["head_branch"] != branch or run["head_sha"] != sha
            or not any(pr["number"] == number for pr in run["pull_requests"])
        ):
            raise ValueError("Check run does not match the requested index revision")
        if run["status"] == "completed":
            if run["conclusion"] == "success":
                return
            if run["conclusion"] == "action_required":
                print(f"PR #{number}: workflow approval required; check INDEX_PR_TOKEN", flush=True)
                time.sleep(30)
                continue
            # Allow retry-hosted-runner to restart a job that never received a Mac.
            if run["conclusion"] != "failure" or run["run_attempt"] >= 3:
                raise RuntimeError(f"Index checks: {run['conclusion']}")
            failed = [job for job in api(path + "/jobs")["jobs"]
                      if job["conclusion"] not in ("success", "skipped")]
            if not (
                len(failed) == 1 and failed[0]["name"] == "compatibility (macos-latest)"
                and failed[0]["conclusion"] in ("cancelled", "failure")
                and not failed[0]["steps"]
            ):
                raise RuntimeError("Index checks failed")
        elif run["status"] not in ("queued", "pending", "in_progress", "requested"):
            raise RuntimeError(f"Unexpected check status: {run['status']}")
        time.sleep(20)
    raise TimeoutError("Index checks did not finish in 55 minutes")


if __name__ == "__main__":
    verify(os.environ["GITHUB_REPOSITORY"], os.environ["BRANCH"],
           os.environ["HEAD_SHA"], os.environ["GITHUB_RUN_ID"], int(os.environ["NUMBER"]))
