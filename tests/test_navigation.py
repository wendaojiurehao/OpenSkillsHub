import re
from pathlib import Path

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
