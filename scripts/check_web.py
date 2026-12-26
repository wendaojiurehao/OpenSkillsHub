"""Local smoke test. Requires Playwright and Edge or Chromium."""

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def verify(browser, dest=None):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    args = [sys.executable, "skillhub.py", "serve", "--port", str(port)]
    if dest:
        args += ["--dest", str(dest)]
    process = subprocess.Popen(args, stderr=subprocess.DEVNULL)
    page = browser.new_page(
        viewport={"width": 1400, "height": 850}, color_scheme="light"
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(6000)
    try:
        for _ in range(80):
            if process.poll() is not None:
                raise RuntimeError("server stopped")
            try:
                with urllib.request.urlopen(url, timeout=1):
                    break
            except OSError:
                time.sleep(0.1)
        page.goto(url)
        find = page.locator
        first = find(".open").first
        expect(first).to_be_visible()
        if dest:
            find('[data-view="local"]').click()
            first.click()
            page.get_by_text("安装预览", exact=True).click()
            expect(find("#caption")).to_have_text("安装预览")
            assert not list(dest.iterdir())
            page.get_by_text("确认安装", exact=True).click()
            expect(find("#detail")).not_to_be_visible()
            assert list(dest.glob("*/SKILL.md"))
            first.click()
            page.get_by_text("卸载预览", exact=True).click()
            page.get_by_text("确认卸载", exact=True).click()
            expect(find("#detail")).not_to_be_visible()
            assert not list(dest.iterdir())
        else:
            expect(find("#mode")).to_have_text("只读模式")
            assert find(".glyph svg path").evaluate_all(
                "(nodes)=>nodes.every(n=>n.getTotalLength()>0)"
            )
            if os.getenv("HUB_SHOTS"):
                Path("data").mkdir(exist_ok=True)
                page.screenshot(path="data/hub.png")
            find(".save").first.click()
            find('[data-view="saved"]').click()
            expect(find("article")).to_have_count(1)
            page.reload()
            find('[data-view="saved"]').click()
            expect(find("article")).to_have_count(1)
            find(".save").first.click()
            expect(find(".empty")).to_be_visible()
            find('[data-view="all"]').click()
            page.keyboard.press("/")
            expect(find("#q")).to_be_focused()
            find("#q").fill("frontend-design")
            expect(first).to_have_text("frontend-design")
            find("#q").fill("frontend-desgin")
            find(".suggestion").first.click()
            expect(first).to_have_text("frontend-design")
            find("#q").fill("Ｅｘｃｅｌ表格")
            expect(first).to_have_text("xlsx")
            find("#clear").click()
            high = find('#shortcuts [data-value="high"]')
            high.click()
            expect(find(".flag").first).to_have_text("优先复核")
            first.click()
            expect(find("#body .warn")).to_contain_text("非文档命中")
            page.keyboard.press("Escape")
            high.click()
            unknown = find('#shortcuts [data-value="unknown"]')
            unknown.click()
            first.click()
            expect(find("#body dl")).to_contain_text("许可未确认")
            page.keyboard.press("Escape")
            unknown.click()
            find("#rows").click()
            expect(find("#list")).to_have_class("rows")
            find("#next").click()
            expect(find("#pages [aria-current]")).to_have_text("2")
            find("#filter").click()
            find("#archive").select_option("yes")
            expect(find(".flag").first).to_have_text("已归档")
            find("#repo").select_option("obra/superpowers")
            find("#risk").select_option("review")
            expect(find(".empty")).to_be_visible()
            find("#risk").select_option("unreviewed")
            expect(first).to_be_visible()
            first.click()
            expect(find("#actions button")).to_have_count(1)
            page.keyboard.press("Escape")
            find("#reset").click()
            find("#filter").click()
            find("#grid").click()
            find("#theme").click()
            find("#filter").click()
            for w in [320, 390, 768, 1024]:
                page.set_viewport_size({"width": w, "height": 844})
                assert page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), w
                if w == 390 and os.getenv("HUB_SHOTS"):
                    expect(find("#toast")).to_be_hidden()
                    page.mouse.move(0, 0)
                    page.screenshot(path="data/mobile.png", animations="disabled")
            find("#q").fill("no-result-!xyz")
            expect(find(".empty")).to_be_visible()
        assert not errors, errors
    finally:
        page.close()
        process.terminate()
        process.wait(timeout=10)


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(
            channel="msedge" if sys.platform == "win32" else None
        )
        verify(browser)
        dest = Path(tmp) / "skills"
        dest.mkdir()
        verify(browser, dest)
        browser.close()
        print("Web checks passed")
