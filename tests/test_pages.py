import json
from pathlib import Path

import pytest

from scripts.build_pages import ASSETS, build


def test_pages_bundle(tmp_path):
    directory = tmp_path / "OpenSkillsHub"
    count = build(directory)
    assert count == len(
        json.loads(Path("catalog/index.json").read_text(encoding="utf8"))
    )
    assert {p.name for p in directory.iterdir()} == {
        *ASSETS,
        "index.html",
        "skills.json",
    }
    html = (directory / "index.html").read_text(encoding="utf8")
    assert 'data-catalog="./skills.json"' in html
    assert 'href="/' not in html and 'src="/' not in html
    assert 'url("/' not in (directory / "app.css").read_text(encoding="utf8")
    rows = json.loads((directory / "skills.json").read_text(encoding="utf8"))
    assert len(rows) == count
    assert all(r["review_priority"] and r["license_state"] for r in rows)
    assert all("reviewer" not in r and "decision" not in r for r in rows)
    assert all(
        r["local_path"] in [None, "仓库已归档"] and "token" not in r for r in rows
    )
    (directory / "unrelated.txt").touch()
    with pytest.raises(ValueError):
        build(directory)
