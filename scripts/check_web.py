"""Local smoke test. Requires Playwright and Edge or Chromium."""

import os
import re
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
            expect(find("#manage")).to_be_visible()
            expect(find("#manage-total")).to_contain_text("已安装 0 个技能")
            expect(find("#manage-note")).to_contain_text("commit_sha")
            first.click()
            expect(find("#detail")).to_be_focused()
            page.get_by_text("安装预览", exact=True).click()
            expect(find("#caption")).to_have_text("安装预览")
            expect(
                page.get_by_role("dialog", name=re.compile("安装预览"))
            ).to_be_visible()
            expect(find("#detail")).to_be_focused()
            assert not list(dest.iterdir())
            page.get_by_text("返回", exact=True).click()
            expect(find("#caption")).to_have_text("技能详情")
            expect(
                page.get_by_role("dialog", name=re.compile("技能详情"))
            ).to_be_visible()
            expect(find("#detail")).to_be_focused()
            page.get_by_text("安装预览", exact=True).click()
            expect(find("#caption")).to_have_text("安装预览")
            assert not list(dest.iterdir())
            page.get_by_text("确认安装", exact=True).click()
            expect(find("#detail")).not_to_be_visible()
            assert list(dest.glob("*/SKILL.md"))
            expect(find("#manage-total")).to_contain_text("已安装 1 个技能")
            expect(find("#manage-summary")).to_contain_text("版本一致")
            expect(find("#manage-summary [data-state='same'] b")).to_have_text("1")
            expect(find(".flag").first).to_have_text("版本一致")
            find("#manage-summary [data-state='same']").click()
            expect(find("article")).to_have_count(1)
            find("#manage-summary [data-state='different']").click()
            expect(find(".empty")).to_be_visible()
            find("#manage-summary [data-state='all']").click()
            expect(first).to_be_visible()
            for w in [320, 390, 768, 1024]:
                page.set_viewport_size({"width": w, "height": 844})
                assert page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), w
            page.set_viewport_size({"width": 1400, "height": 850})
            first.click()
            expect(find("#body dl")).to_contain_text("已安装版本")
            expect(find("#body dl")).to_contain_text("版本状态")
            expect(find("#body dl")).to_contain_text("版本一致")
            expect(find("#body dl")).to_contain_text("本地锁")
            expect(find("#body")).to_contain_text("已安装版本与当前索引一致")
            page.get_by_text("卸载预览", exact=True).click()
            expect(find("#caption")).to_have_text("卸载预览")
            expect(find("#detail")).to_be_focused()
            page.keyboard.press("Escape")
            expect(find("#detail")).to_be_hidden()
            expect(first).to_be_focused()
            first.click()
            page.get_by_text("卸载预览", exact=True).click()
            page.get_by_text("确认卸载", exact=True).click()
            expect(find("#detail")).not_to_be_visible()
            assert not list(dest.iterdir())
            expect(find("#manage-total")).to_contain_text("已安装 0 个技能")
            expect(find(".flag").first).to_have_text("已归档")
            page.evaluate(
                """() => {
                  const id = "0000000000000000";
                  local.installed = [{
                    id,
                    revision: "a".repeat(40),
                    catalog: null,
                    state: "unknown",
                    reason: "missing_entry",
                    history: 0,
                    pin: null,
                  }];
                  local.summary = {
                    same: 0,
                    different: 0,
                    locked: 0,
                    unknown: 1,
                    total: 1,
                  };
                  syncLocalRows();
                  switchTo("local");
                }"""
            )
            expect(find("article").first.locator(".open")).to_have_text(
                "0000000000000000"
            )
            expect(find("article").first.locator(".flag")).to_have_text("无法比较")
            expect(find("article").first.locator(".save")).to_have_count(0)
        else:
            expect(find("#mode")).to_have_text("只读模式")
            expect(find("#manage")).to_be_hidden()
            status = page.evaluate("fetch('/api/manage').then(r => r.json())")
            assert status["token"] is None and status["installed"] == []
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
            expect(first).to_have_attribute("aria-haspopup", "dialog")
            first.click()
            expect(find("#detail")).to_be_focused()
            expect(
                page.get_by_role("dialog", name=re.compile("技能详情"))
            ).to_be_visible()
            assert "underline" in page.evaluate(
                "getComputedStyle(document.querySelector('#body a')).textDecorationLine"
            )
            page.keyboard.press("Tab")
            expect(find("#close")).to_be_focused()
            page.keyboard.press("Shift+Tab")
            expect(find("#actions button").last).to_be_focused()
            page.keyboard.press("Tab")
            expect(find("#close")).to_be_focused()
            expect(find("#body .warn")).to_contain_text("非文档命中")
            expect(find("#body")).not_to_contain_text("已安装版本")
            page.keyboard.press("Escape")
            expect(find("#detail")).to_be_hidden()
            expect(first).to_be_focused()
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
            expect(find("#active-filters")).to_be_visible()
            expect(find("#active-filters")).to_contain_text("本地归档")
            expect(find("#filter-count")).to_have_text("1")
            find("#active-filters .filter-chip").click()
            expect(find("#archive")).to_have_value("")
            expect(find("#active-filters")).to_be_hidden()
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
            expect(find("#active-filters")).to_be_hidden()
            expect(find("#filter-count")).to_be_hidden()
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
            page.evaluate(
                """() => {
                  localStorage.setItem("hub.saved", JSON.stringify({ broken: true }));
                  localStorage.setItem("hub.layout", "invalid");
                  localStorage.setItem("hub.dark", "auto");
                }"""
            )
            page.reload()
            expect(find(".open").first).to_be_visible()
            expect(find("#list")).to_have_class("grid")
            assert not page.evaluate(
                "document.documentElement.classList.contains('dark')"
            )
            for width in (320, 390):
                page.set_viewport_size({"width": width, "height": 640})
                find(".open").first.click()
                expect(find("#detail")).to_be_visible()
                expect(find("#detail")).to_be_focused()
                box = page.evaluate(
                    """() => {
                      const d = document.getElementById("detail");
                      const dl = d.querySelector("#body dl");
                      const rect = d.getBoundingClientRect();
                      const dd = [...dl.querySelectorAll("dd")];
                      return {
                        left: rect.left, right: rect.right,
                        top: rect.top, bottom: rect.bottom,
                        columns: getComputedStyle(dl).gridTemplateColumns.split(" ").length,
                        width: dd[0].getBoundingClientRect().width,
                        dlWidth: dl.getBoundingClientRect().width,
                        clipped: dd.some((x) => x.scrollWidth > x.clientWidth + 1),
                        pageOverflow: document.documentElement.scrollWidth > innerWidth,
                        lineHeight: parseFloat(getComputedStyle(dl).lineHeight),
                      };
                    }"""
                )
                assert box["left"] >= 0 and box["right"] <= width + 0.5, (width, box)
                assert box["top"] >= 0 and box["bottom"] <= 640 + 0.5, (width, box)
                assert box["columns"] == 1, (width, box)
                assert box["width"] > box["dlWidth"] * 0.75, (width, box)
                assert not box["clipped"] and not box["pageOverflow"], (width, box)
                assert box["lineHeight"] >= 20, (width, box)
                find("#close").click()
                expect(find("#detail")).to_be_hidden()
                expect(find(".open").first).to_be_focused()
            page.set_viewport_size({"width": 1400, "height": 850})
            find('[data-view="saved"]').click()
            expect(find(".empty")).to_contain_text("点击技能右上角的书签即可收藏")
            page.route(
                url + "/",
                lambda route: route.fulfill(
                    status=200,
                    content_type="text/html; charset=utf-8",
                    body=Path("web/index.html")
                    .read_text(encoding="utf8")
                    .replace("<html ", '<html data-catalog="/api/skills" ', 1),
                ),
            )
            page.goto(url)
            expect(find("#mode")).to_have_text("在线目录")
            find("#filter").click()
            find("#archive").select_option("yes")
            expect(find("#active-filters .filter-chip")).to_contain_text("仓库归档")
            page.unroute(url + "/")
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
