import re
from pathlib import Path

import pytest

import skillhub


def test_generated_navigation(tmp_path, monkeypatch):
    config = skillhub.reg.config("categories")
    groups = skillhub.reg.read("config/navigation.json")
    assert all(k in config for g in groups for k in g["labels"])
    rows = skillhub.reg.read("catalog/index.json")
    homepages = [Path("README.md"), Path("README_EN.md")]
    pages = {p: p.read_text(encoding="utf8") for p in homepages}
    monkeypatch.chdir(tmp_path)
    for p, s in pages.items():
        p.write_text(s, encoding="utf8")
    monkeypatch.setattr(skillhub.reg, "config", lambda _: config)
    monkeypatch.setattr(skillhub.reg, "read", lambda *_: groups)
    for _ in range(2):
        skillhub.pages(rows)
        for p, s in pages.items():
            assert p.read_text(encoding="utf8") == s
    for p in [*homepages, *Path("categories").glob("*.md")]:
        for link in re.findall(
            r"\]\(((?:categories/)?\d+-\d+\.md)\)", p.read_text(encoding="utf8")
        ):
            assert (p.parent / link).is_file()


def test_new_topics_remain_visible():
    assert "Extra" in skillhub.directory([], {"Extra": ("categories/90-1.md", 1)}, True)


def test_regeneration_retires_only_generated_pages(tmp_path, monkeypatch):
    row = skillhub.reg.read("catalog/index.json")[0]
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(skillhub.reg, "config", lambda _: row["categories"][:1])
    prefix = b"Intro  \r\n<!-- generated -->\r\n"
    suffix = b"<!-- /generated -->\r\nNotes  \r\n\r\n"
    for file in ("README.md", "README_EN.md"):
        Path(file).write_bytes(prefix + suffix)
    skillhub.pages([dict(row, duplicate_of=None)] * 101)
    assert Path("categories/1-2.md").exists()
    manual = Path("categories/9-1.md")
    manual.write_bytes(b"manual notes")
    skillhub.pages([dict(row, duplicate_of=None)])
    retired = Path("categories/1-2.md").read_text(encoding="utf8")
    assert "../README.md#分类导航" in retired and row["id"] not in retired
    assert manual.read_bytes() == b"manual notes"
    for file in ("README.md", "README_EN.md"):
        text = Path(file).read_bytes()
        assert text.startswith(prefix) and text.endswith(suffix)


def test_invalid_second_template_stops_before_writing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    template = b"<!-- generated -->old<!-- /generated -->"
    Path("README.md").write_bytes(template)
    Path("README_EN.md").write_bytes(template * 2)
    with pytest.raises(ValueError, match="README_EN"):
        skillhub.pages([])
    assert Path("README.md").read_bytes() == template
    assert not Path("rankings").exists()
