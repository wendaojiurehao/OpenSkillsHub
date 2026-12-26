import json
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest

import intake
import pipeline
import registry
import services
import skillhub


def test_mcp_reports_package_version():
    project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf8"))["project"]
    response = services.rpc({"id": 1, "method": "initialize"})
    assert response["result"]["serverInfo"]["version"] == project["version"]


def test_notice_is_scoped_to_exact_content(tmp_path, monkeypatch):
    content = b"Apache License 2.0. See upstream."
    digest = registry.sha(content)
    monkeypatch.setitem(pipeline.REVIEWED_NOTICES, digest, "Apache-2.0")
    with zipfile.ZipFile(tmp_path / "demo.zip", "w") as z:
        z.writestr("repo/license", "GNU AFFERO GENERAL PUBLIC LICENSE Version 3")
        z.writestr("repo/skill/LICENSE.TXT", content)
        z.writestr("repo/other/COPYING", content + b" changed")
        paths = pipeline.license_paths(z.namelist())
        evidence = pipeline.find_license(z, "repo/skill/SKILL.md", paths)
        assert evidence == {
            "paths": ["skill/LICENSE.TXT"],
            "candidate": "Apache-2.0",
            "notice_sha256": digest,
        }
        assert pipeline.find_license(z, "repo/other/SKILL.md", paths)["candidate"] == "unknown"
        assert pipeline.find_license(z, "repo/third/SKILL.md", paths)["candidate"] == "AGPL-3.0"
        assert intake.rejection({
            "local_path": None, "findings": [], "security_status": "UNREVIEWED",
            "license_evidence": evidence,
        }) == "license_unclear"


def test_installed_snapshot_is_read_only(tmp_path, monkeypatch, capsys):
    root = tmp_path / "lib/openskillshub_data"
    registry.dump(root / "catalog/index.json", [{"id": "x", "categories": ["demo"]}])
    monkeypatch.setattr(skillhub, "__file__", str(tmp_path / "lib/skillhub.py"))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["skillhub", "doctor"])
    skillhub.main()
    assert json.loads(capsys.readouterr().out)["catalog"] == "bundled"
    request = {"method": "tools/call", "id": 1, "params": {"name": "list_categories"}}
    assert json.loads(services.rpc(request, root)["result"]["content"][0]["text"]) == ["demo"]
    for args in [["install", "x", "--dest", "out"], ["serve", "--dest", "out"], ["sync"]]:
        monkeypatch.setattr(sys, "argv", ["skillhub", *args])
        with pytest.raises(SystemExit) as error:
            skillhub.main()
        assert error.value.code == 2
    assert not (tmp_path / "out").exists()
    assert not (tmp_path / "data").exists()
