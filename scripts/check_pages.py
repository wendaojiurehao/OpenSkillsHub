"""Check a local build or a live Pages deployment in a fresh browser context."""

import json
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlsplit

from playwright.sync_api import expect, sync_playwright


def verify(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel="msedge" if sys.platform == "win32" else None
        )
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "request",
            lambda req: errors.append(req.url) if "/api/" in req.url else None,
        )
        page.on(
            "response",
            lambda res: (
                errors.append(str(res.status) + " " + res.url)
                if res.status >= 400
                else None
            ),
        )
        page.set_default_timeout(30000)
        with page.expect_response(
            lambda res: urlsplit(res.url).path.endswith("/skills.json")
        ) as pending:
            response = page.goto(url, timeout=60000)
        assert response.ok and pending.value.ok
        entries = pending.value.json()
        size = len(entries)
        assert size == len(
            json.loads(Path("catalog/index.json").read_text(encoding="utf8"))
        )
        find = page.locator
        expect(find("#mode")).to_have_text("在线目录")
        expect(find(".open").first).to_be_visible()
        assert find(".brand img").evaluate("(el)=>el.naturalWidth") > 0
        assert "stack.svg" in find(".hero").evaluate(
            "(el)=>getComputedStyle(el).backgroundImage"
        )
        sample = next(r for r in entries if r["findings"] and r["license_evidence"]["paths"])
        find("#q").fill(sample["id"])
        expect(find(".open")).to_have_count(1)
        find(".open").click()
        base = f"https://github.com/{sample['repository']}/blob/{sample['commit_sha']}/"
        links = find("#body a").evaluate_all("(links) => links.map(link => link.href)")
        assert base + quote(sample["license_evidence"]["paths"][0]) in links
        file, line, _ = sample["findings"][0]
        path = sample["source_path"].removesuffix("SKILL.md") + file
        assert base + quote(path) + f"#L{line}" in links
        page.keyboard.press("Escape")
        for traced in (r for r in entries if r.get("license_trace")):
            trace = traced["license_trace"]
            find("#q").fill(traced["id"])
            expect(find(".open")).to_have_count(1)
            find(".open").click()
            expect(find("#body")).to_contain_text(trace["needs_confirmation"])
            expect(find("#body a").filter(has_text="许可线索原文")).to_have_attribute(
                "href", trace["url"]
            )
            page.keyboard.press("Escape")
        find("#q").fill("系统化调试 obra/superpowers")
        expect(find(".open").first).to_have_text("systematic-debugging")
        find("#q").fill("前端设计 anthropics/skills")
        expect(find(".open").first).to_have_text("frontend-design")
        find("#q").fill("frontend-design")
        expect(find(".open").first).to_have_text("frontend-design")
        find(".save").first.click()
        find('[data-view="saved"]').click()
        expect(find("article")).to_have_count(1)
        find('[data-view="local"]').click()
        find(".open").first.click()
        expect(find("#actions button")).to_have_count(1)
        expect(find("#actions button")).to_have_text("复制 ID")
        page.keyboard.press("Escape")
        page.set_viewport_size({"width": 390, "height": 840})
        find('[data-view="all"]').click()
        find("#filter").click()
        find("#archive").select_option("yes")
        expect(find(".open").first).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors, errors
        print(url, size, "records, browser checks passed")
        browser.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        verify(sys.argv[1])
    else:
        with ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory="dist")
        ) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                verify(f"http://127.0.0.1:{server.server_port}/pages/")
            finally:
                server.shutdown()
