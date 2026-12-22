#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建 evidence/ 中的截图、导出样例与指纹。

用法（包根，需 Playwright + Chromium）：
    python tests/capture_evidence.py

产物：
    evidence/desktop-race.png / desktop-trend.png / desktop-share.png / desktop-value.png / desktop-bump.png / desktop-race-d4.png
    evidence/mobile-race-full.png / mobile-value-full.png
    evidence/export-race-d1.svg / export-trend-d4.svg / export-share-d5.svg / export-value-d1.svg / export-bump-d5.svg
    evidence/export-sample.csv
    evidence/export-race-render.png
    evidence/identify.txt

不重建：evidence/tests.txt（pytest 实跑输出）、evidence/cross-check.txt（cross_check.py）、
evidence/MANIFEST.sha256（manifest.py）、evidence/summary.md（人工汇总）、evidence/oracle.txt（dump_oracle.py）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REF = (ROOT / "reference" / "index.html").as_uri()
EV = ROOT / "evidence"
sys.path.insert(0, str(ROOT))
import identify as ID  # noqa: E402

DESKTOP_SHOTS = [
    ("desktop-race.png", "race", 1),
    ("desktop-trend.png", "trend", 1),
    ("desktop-share.png", "share", 1),
    ("desktop-value.png", "value", 1),
    ("desktop-bump.png", "bump", 1),
    ("desktop-race-d4.png", "race", 4),
]
EXPORTS = [
    ("export-race-d1.svg", "race", 1),
    ("export-trend-d4.svg", "trend", 4),
    ("export-share-d5.svg", "share", 5),
    ("export-value-d1.svg", "value", 1),
    ("export-bump-d5.svg", "bump", 5),
]


def open_app(browser, **opts):
    ctx = browser.new_context(offline=True, accept_downloads=True, **opts)
    page = ctx.new_page()
    page.goto(REF)
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(300)
    return ctx, page


def goto_state(page, view, day):
    page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
    page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
    page.locator(f'[data-testid="day-btn"][data-day="{day}"]').click()
    page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
    page.wait_for_timeout(160)


def main() -> int:
    EV.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        # 1) 桌面五视图 + 初四（撤档占位）
        ctx, page = open_app(browser, viewport={"width": 1440, "height": 960})
        for name, view, day in DESKTOP_SHOTS:
            goto_state(page, view, day)
            page.screenshot(path=str(EV / name), full_page=False)
            print(f"[ok] evidence/{name}")
        ctx.close()

        # 2) 手机全页（默认日榜 / 价座）
        for name, view in [("mobile-race-full.png", "race"), ("mobile-value-full.png", "value")]:
            ctx, page = open_app(browser, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
            if view != "race":
                page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
                page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
                page.wait_for_timeout(200)
            page.screenshot(path=str(EV / name), full_page=True)
            print(f"[ok] evidence/{name}")
            ctx.close()

        # 3) 导出：SVG（5 视图）+ CSV
        ctx, page = open_app(browser, viewport={"width": 1440, "height": 960})
        for name, view, day in EXPORTS:
            goto_state(page, view, day)
            with page.expect_download() as dl:
                page.locator('[data-testid="export-svg"]').click()
            dl.value.save_as(str(EV / name))
            print(f"[ok] evidence/{name}（{dl.value.suggested_filename}）")
        with page.expect_download() as dl:
            page.locator('[data-testid="export-csv"]').click()
        dl.value.save_as(str(EV / "export-sample.csv"))
        print(f"[ok] evidence/export-sample.csv（{dl.value.suggested_filename}）")
        ctx.close()

        # 4) 渲染导出的 SVG 海报（1200×840）
        ctx = browser.new_context(viewport={"width": 1200, "height": 840}, offline=True)
        page = ctx.new_page()
        page.goto((EV / "export-race-d1.svg").as_uri())
        page.wait_for_timeout(350)
        page.screenshot(path=str(EV / "export-race-render.png"), full_page=False)
        print("[ok] evidence/export-race-render.png")
        ctx.close()
        browser.close()

    # 5) 指纹
    ident = ID.identify(ROOT)
    (EV / "identify.txt").write_bytes((json.dumps(ident, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print("[ok] evidence/identify.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
