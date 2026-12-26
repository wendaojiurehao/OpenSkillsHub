"""Bounded, metadata-only admission of public GitHub skills."""

import re
import tempfile
import zipfile
import zlib
from collections import Counter
from pathlib import Path

import pipeline
import registry as reg

REPORT = "reports/intake.json"
LICENSES = {"MIT", "Apache-2.0", "BSD-3-Clause", "MPL-2.0", "GPL-3.0", "AGPL-3.0"}
SEARCHES = {
    "repositories": "topic:agent-skills size:<32768 archived:false fork:false",
    "code": "",
    "events": "",
}


def rejection(row):
    if row["local_path"] or row["findings"] or row["security_status"] != "UNREVIEWED":
        return "static_check"
    evidence = row.get("license_evidence", {})
    if evidence.get("candidate") not in LICENSES or "notice_sha256" in evidence:
        return "license_unclear"
    if (
        not re.fullmatch(r"[\w. -]{1,100}", row["name"])
        or not 12 <= len(row["description"]) <= 2000
        or len(row["source_path"]) > 500
        or row["source_path"].split("/")[-1] != "SKILL.md"
        or re.search(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", row["description"])
        or row["documentation_score"] < 20
    ):
        return "metadata"
    return None


def candidates(state, sources, limit):
    """Resume searches without depending on the current runner's data directory."""
    pending = []
    seen = {s.lower() for s in sources}
    channels = {}
    cursors = state.get("cursors", {})

    def enqueue(items):
        for source in items:
            if source.lower() not in seen and reg.repo(source) == source:
                pending.append(source)
                seen.add(source.lower())

    enqueue(state.get("pending", []))
    if len(pending) < limit:
        for mode, query in SEARCHES.items():
            try:
                found = pipeline.discover(mode, query, True, 100, sources, cursors=cursors)
                enqueue(found)
                channels[mode] = len(found)
            except (OSError, KeyError, TypeError, ValueError) as exc:
                channels[mode] = {"error": type(exc).__name__, "status": getattr(exc, "code", None)}
    return pending[:limit], {
        "time": reg.now(),
        "channels": channels,
        "cursors": cursors,
        "pending": pending[limit:],
        "reviewed": [],
        "admitted": {},
        "skipped": {},
        "retry": [],
    }


def inspect_source(source, old, counts):
    if reg.repo(source) != source:
        raise ValueError("invalid repository")
    meta = reg.get("https://api.github.com/repos/" + source)
    if (
        meta["full_name"] != source
        or meta["private"] is not False
        or meta["visibility"] != "public"
        or meta["archived"]
        or meta["disabled"]
        or meta["fork"]
        or meta["size"] > 32768
    ):
        counts["ineligible_repository"] += 1
        return []
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "candidate.zip"
        reg.get("https://codeload.github.com/" + source + "/zip/HEAD", archive, max_bytes=32_000_000)
        errors = []
        rows = reg.collect(source, old, errors, candidate=archive)
        if errors:
            counts["invalid_package"] += len(errors)
        if not rows and not errors:
            counts["no_skill"] += 1
        return rows


def review(rows, old, sources, limit):
    # Keep seed and previously indexed records stable. Review changed packages
    # before replacing their last accepted content, including on seed sources.
    trusted = {s.lower() for s in sources}
    tracked = sorted({r["repository"] for r in rows if r["repository"].lower() not in trusted})
    state = reg.read(REPORT, {})
    batch, report = candidates(state, [*sources, *tracked], limit)
    rotation = [s for s in state.get("rotation", []) if s in tracked]
    rotation.extend(s for s in tracked if s not in rotation)
    revisit = rotation[:3]
    result = {}
    hashes = {r["package_hash"]: r["id"] for r in old.values()}

    def admit(row, counts):
        uid = row["id"]
        previous = old.get(uid)
        if previous and previous["repository"] != row["repository"]:
            raise ValueError("source ID collision")
        reason = rejection(row)
        digest = row["package_hash"]
        if not reason and digest in hashes and hashes[digest] != uid:
            reason = "duplicate"
        if reason:
            counts[reason] += 1
            report["skipped"][uid] = [row["repository"], reason]
            if previous:
                result[uid] = previous
            return
        hashes[digest] = uid
        row["auto_indexed"] = True
        result[uid] = row
        report["admitted"][uid] = [row["repository"], row["commit_sha"], digest]
        counts["accepted"] += 1

    seed_counts = Counter()
    for row in rows:
        uid = row["id"]
        previous = old.get(uid)
        if previous and previous["package_hash"] == row["package_hash"]:
            if previous.get("auto_indexed"):
                row["auto_indexed"] = True
                if rejection(row):
                    row = previous
            result[uid] = row
        else:
            admit(row, seed_counts)
    report["configured"] = dict(seed_counts)

    for source in [*revisit, *batch]:
        counts = Counter()
        try:
            skills = inspect_source(source, old, counts)
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            RuntimeError,
            EOFError,
            zipfile.BadZipFile,
            zlib.error,
        ) as exc:
            counts[type(exc).__name__] += 1
            if (
                source in batch
                and source not in state.get("retry", [])
                and isinstance(exc, OSError)
                and getattr(exc, "code", 500) not in (404, 410)
            ):
                report["pending"].append(source)
                report["retry"].append(source)
        else:
            for row in skills:
                admit(row, counts)
        report["reviewed"].append({"repository": source, "counts": dict(counts)})

    report["retry"].extend(s for s in state.get("retry", []) if s in report["pending"])
    active = {r["repository"] for r in result.values() if r["repository"].lower() not in trusted}
    report["rotation"] = rotation[3:] + revisit + [s for s in batch if s in active]
    report["new"] = len(set(result) - old.keys())
    return list(result.values()), report
