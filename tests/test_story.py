# -*- coding: utf-8 -*-
"""银幕观察 · 2026 春节档七日 — 题包与参考成品验收测试。

分两层：
  A. 题包与数据层（不启动浏览器）：四部分齐全、数据可复现、独立 oracle、rubric 可判定性、
     来源/授权/去重/设计稿/证据清单/README。
  B. 参考成品层（离线 Playwright）：零网络启动、五种视图几何与 oracle 对账、并列/撤档/份额边界、
     连续变形与打断、播放/速度/循环、减少动态、键盘、深链、复制链接、SVG/CSV 导出、数据表、
     移动端布局、无障碍、尺寸变化重排。

oracle.py 只读 input/data/ 原始字段独立复算，不引用 reference/ 代码。
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import pytest
from PIL import Image

import oracle as O
from conftest import APP_URL, ROOT

VIEWS = ["race", "trend", "share", "value", "bump"]
VIEW_LABELS = {"race": "日榜", "trend": "走势", "share": "份额", "value": "价座", "bump": "名次"}
DAY_LABELS = {d["day"]: d["label"] for d in O.DAYS}
SVG_NS = "{http://www.w3.org/2000/svg}"


# ======================================================================
# 通用断言助手
# ======================================================================

def close(a, b, tol=0.8, msg=""):
    assert abs(a - b) <= tol, f"{msg or '数值不一致'}: {a} vs {b} (±{tol})"


def between(v, lo, hi, tol=0.8, msg=""):
    assert lo - tol <= v <= hi + tol, f"{msg or '数值越界'}: {v} not in [{lo}, {hi}] (±{tol})"


def run_py(*args, timeout=120):
    return subprocess.run([sys.executable, *args], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", timeout=timeout)


def file_text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def read_csv_rows(rel):
    with (ROOT / rel).open(encoding="utf-8", newline="") as fh:
        return list(csv.reader(fh))


def parse_svg(text):
    return ET.fromstring(text)


def svg_marks(root):
    out = []
    for el in root.iter():
        if el.tag == SVG_NS + "path" and el.get("data-testid") == "mark":
            out.append({
                "film": el.get("data-film"), "day": int(el.get("data-day")),
                "x": float(el.get("data-x")), "y": float(el.get("data-y")),
                "w": float(el.get("data-w")), "h": float(el.get("data-h")),
                "r": float(el.get("data-r")), "opacity": float(el.get("opacity", "1")),
                "fill": el.get("fill"), "stroke": el.get("stroke"),
            })
    return out


def svg_lines(root):
    out = []
    for el in root.iter():
        if el.tag == SVG_NS + "path" and el.get("data-testid") == "film-line":
            out.append({"film": el.get("data-film"), "points": int(el.get("data-points", "0")),
                        "opacity": float(el.get("opacity", "1")), "width": float(el.get("stroke-width", "0")),
                        "d": el.get("d", "")})
    return out


def svg_texts(root):
    return [el.text or "" for el in root.iter() if el.tag == SVG_NS + "text"]


# ======================================================================
# A. 题包与数据层
# ======================================================================

def test_four_parts_present():
    """验收 1：四部分齐全，放一个目录/仓库。"""
    for rel in ["brief.md", "rubric.md", "README.md", "SOURCES.md", "LICENSE", "pytest.ini", ".gitignore"]:
        assert (ROOT / rel).is_file(), f"缺少 {rel}"
    # 1) 原始需求：三轮演进 + 验收契约
    brief = file_text("brief.md")
    for token in ["R1", "R2", "R3", "第一轮", "第二轮", "第三轮", "验收契约", "原始需求", "输入素材"]:
        assert token in brief, f"brief.md 缺少 {token}"
    for v in ["日榜", "走势", "份额", "价座", "名次"]:
        assert v in brief, f"brief.md 未覆盖视图 {v}"
    for token in ["600", "减少动态", "取消", "撤档", "最大余数", "竞争排名"]:
        assert token in brief, f"brief.md 未覆盖关键口径/动效 {token}"
    # 2) 输入素材
    for rel in ["input/README.md", "input/generate.py", "input/data/README.md", "input/data/films.json",
                "input/data/meta.json", "input/data/box-office.csv", "input/design/design-notes.md",
                "input/design/tokens.json", "input/design/design-desktop.png", "input/design/design-mobile.png",
                "input/design/make_design.py"]:
        assert (ROOT / rel).is_file(), f"缺少输入素材 {rel}"
    # 3) 参考成品（离线、零构建）
    for rel in ["reference/index.html", "reference/styles.css", "reference/data.js", "reference/engine.js", "reference/app.js"]:
        assert (ROOT / rel).is_file(), f"缺少参考成品 {rel}"
    # 4) rubric 与验收原文
    rubric = file_text("rubric.md")
    for token in ["视觉", "功能", "定量", "来源", "是 / 否", "反例", "验收原文", "达标线"]:
        assert token in rubric, f"rubric.md 缺少 {token}"
    # README 讲清四部分与入口
    readme = file_text("README.md")
    for token in ["brief.md", "input/", "reference/", "rubric.md", "tests/", "evidence/"]:
        assert token in readme, f"README.md 未说明 {token}"
    # 参考成品与题面同处一个仓库
    assert (ROOT / "evidence").is_dir() and (ROOT / "tests").is_dir()


def test_data_reproducible_from_generator():
    """输入数据确定性：generate.py --check 一致；data.js 只含原始字段。"""
    r = run_py("input/generate.py", "--check")
    assert r.returncode == 0, f"generate.py --check 失败：{r.stdout}\n{r.stderr}"
    assert "OK" in r.stdout and "一致" in r.stdout

    with (ROOT / "input/data/box-office.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 56
    assert list(rows[0].keys()) == ["film_id", "day", "gross_wan", "screenings", "audience"]
    assert {r["film_id"] for r in rows} == {f"f{i}" for i in range(1, 9)}
    assert sorted({int(r["day"]) for r in rows}) == [1, 2, 3, 4, 5, 6, 7]
    for d in range(1, 8):
        assert sum(1 for r in rows if int(r["day"]) == d) == 8
    # 原始字段与 oracle 一致
    for r in rows:
        key = f"{r['film_id']}-d{r['day']}"
        o = O.ROWS[key]
        assert float(r["gross_wan"]) == o["gross"]
        assert int(r["screenings"]) == o["screenings"]
        assert int(r["audience"]) == o["audience"]
    # reference/data.js 是同一份原始数据的投影，不得预存派生值
    js = file_text("reference/data.js")
    payload = json.loads(js.split("window.STORY_DATA = ", 1)[1].rstrip().rstrip(";"))
    assert len(payload["rows"]) == 56 and len(payload["films"]) == 8 and len(payload["meta"]["days"]) == 7
    assert set(payload["rows"][0].keys()) == {"film_id", "day", "gross_wan", "screenings", "audience"}
    for k in ["price", "occupancy", "share", "rank", "cum"]:
        assert all(k not in r for r in payload["rows"]), f"data.js 不应预存派生字段 {k}"
    assert len(payload["meta"]["days"]) == 7
    # 生成器可重复执行（写盘结果一致）
    before = hashlib.sha256((ROOT / "input/data/box-office.csv").read_bytes()).hexdigest()
    r2 = run_py("input/generate.py")
    assert r2.returncode == 0, r2.stderr
    after = hashlib.sha256((ROOT / "input/data/box-office.csv").read_bytes()).hexdigest()
    assert before == after, "重复运行 generate.py 后数据发生变化"


def test_oracle_boundaries_ties_and_withdrawal():
    """定量边界：竞争排名并列跳号、最大余数份额、撤档零值、上座率并列、累计。"""
    # 基本规模
    assert len(O.ROWS) == 56 and len(O.FILMS) == 8 and len(O.DAYS) == 7
    # 每日份额合计恒为 100.0
    for d in range(1, 8):
        shares = [O.ROWS[f"{f['id']}-d{d}"]["share"] for f in O.FILMS]
        assert abs(sum(shares) - 100.0) < 1e-9, f"day {d} 份额合计 {sum(shares)}"
        assert all(abs(s * 10 - round(s * 10)) < 1e-9 for s in shares), "份额必须为 1 位小数"
    # 竞争排名：初一按票房 1..8（f1=1, f2=2, f6=3, f4=4, f3=5, f7=6, f5=7, f8=8）；初三《雾港》第 8；初四起撤档不参与
    d1_rank = {f["id"]: O.ROWS[f"{f['id']}-d1"]["rank"] for f in O.FILMS}
    assert d1_rank == {"f1": 1, "f2": 2, "f3": 5, "f4": 4, "f5": 7, "f6": 3, "f7": 6, "f8": 8}
    assert sorted(d1_rank.values()) == [1, 2, 3, 4, 5, 6, 7, 8]
    assert O.ROWS["f5-d3"]["rank"] == 8
    for d in range(4, 8):
        assert O.ROWS[f"f5-d{d}"]["rank"] is None, f"撤档影片 d{d} 不应有名次"
        assert len(O.active_by_day(d)) == 7
    # 并列：初五《第七封信》《霓虹之下》并列第 5（各 11.3%），初七并列第 5（各 11.5%）；后续跳号到第 7
    for d, share in ((5, 11.3), (7, 11.5)):
        r3, r7, r8 = O.ROWS[f"f3-d{d}"], O.ROWS[f"f7-d{d}"], O.ROWS[f"f8-d{d}"]
        assert r3["gross"] == r7["gross"] == (3240.0 if d == 5 else 2540.0)
        assert r3["rank"] == r7["rank"] == 5
        assert r8["rank"] == 7
        assert all(O.ROWS[f"f{fid}-d{d}"]["rank"] != 6 for fid in range(1, 9))
        assert r3["share"] == r7["share"] == share, f"day {d} 并列份额应同取 {share}"
    # 初五份额分配：最大余数法下 f8 与 f6 各 +0.1（5.2% / 16.4%），并列者仍同取 11.3%
    assert O.ROWS["f8-d5"]["share"] == 5.2 and O.ROWS["f6-d5"]["share"] == 16.4
    # 初六无并列（第 6 是《霓虹之下》）
    assert O.ROWS["f7-d6"]["rank"] == 6
    # 上座率并列：初五《铁轨上的风》《霓虹之下》同为 32.0%
    assert O.ROWS["f4-d5"]["occupancy"] == O.ROWS["f7-d5"]["occupancy"] == 32.0
    assert O.ROWS["f4-d5"]["price"] == 49.0 and O.ROWS["f7-d5"]["price"] == 46.0
    # 撤档行：票房/场次/人次为 0，均价留空，名次空，份额 0，累计保持 6,280.0
    for d in range(4, 8):
        r = O.ROWS[f"f5-d{d}"]
        assert (r["gross"], r["screenings"], r["audience"]) == (0.0, 0, 0)
        assert r["price"] is None and r["rank"] is None
        assert r["share"] == 0.0 and r["occupancy"] == 0.0
        assert r["cum"] == 6280.0
    assert O.ROWS["f5-d3"]["cum"] == 6280.0
    # 累计：冠军 46,090.0；冠军与撤档信息
    assert O.ROWS["f1-d7"]["cum"] == 46090.0
    assert O.ROWS["f2-d7"]["cum"] == 40000.0
    assert O.withdrawn()["after_day"] == 3 and O.withdrawn()["after_label"] == "初三"
    # 档期加权指标
    t = O.totals()
    assert t["gross"] == 207540.0
    assert t["audience"] == 45643724 and t["screenings"] == 1500507
    assert t["price"] == 45.5 and t["occupancy"] == 30.4
    # 峰值与冠军
    assert O.peak()["key"] == "f1-d1" and O.peak()["gross"] == 8420.0
    assert O.champion()["film"]["title"] == "长夜将明" and O.champion()["cum"] == 46090.0


def test_oracle_formats_and_kpis():
    """KPI、CSV/数据表期望行、影片档案口径与 oracle 一致。"""
    k = O.kpis()
    assert k["total_gross"] == "207,540.0" and k["total_gross_sub"] == "≈ 20.75 亿元"
    assert k["audience"] == "45,643,724" and k["audience_sub"] == "≈ 4,564.4 万人次"
    assert k["avg_price"] == "45.5"
    assert k["peak"] == "8,420.0" and k["peak_sub"] == "初一 · 《长夜将明》"
    assert k["champion"] == "《长夜将明》" and k["champion_sub"] == "累计 46,090.0 万元"
    assert k["withdrawn"] == "《雾港》" and k["withdrawn_sub"] == "初三后撤档 · 累计 6,280.0 万元"
    # CSV 期望：56 行 × 13 列；表序（日期升序、名次升序、撤档置后）
    rows = O.csv_rows()
    assert len(rows) == 56 and all(len(r) == 13 for r in rows)
    assert rows[0] == ["长夜将明", "剧情", "8.9", "2026-02-17", "周二", "8420.0", "39717", "1588679", "53.0", "40.0", "21.9", "1", "8420.0"]
    assert rows[-1] == ["雾港", "悬疑", "7.2", "2026-02-23", "周一", "0.0", "0", "0", "", "0.0", "0.0", "", "6280.0"]
    # 初五并列行：8 行（7 部已开画 + 撤档《雾港》置后）；f3 与 f7 相邻，份额均为 11.3%
    d5 = [r for r in rows if r[3] == "2026-02-21"]
    assert len(d5) == 8
    assert [r[0] for r in d5] == ["长夜将明", "山海之间", "小满的春天", "铁轨上的风", "第七封信", "霓虹之下", "雪落无声", "雾港"]
    assert [r[11] for r in d5] == ["1", "2", "3", "4", "5", "5", "7", ""]
    assert d5[4][10] == "11.3" and d5[5][10] == "11.3"
    assert d5[6][10] == "5.2" and d5[2][10] == "16.4" and d5[7][10] == "0.0"
    assert d5[7][5] == "0.0" and d5[7][6] == "0" and d5[7][8] == "" and d5[7][12] == "6280.0"
    # 数据表期望：撤档行显示「撤档」「—」
    trs = O.table_rows()
    assert len(trs) == 56 and trs[-1][2] == "撤档" and trs[-1][10] == "—" and trs[-1][11] == "0.0"
    # 影片档案
    f3 = O.film_summary("f3")
    assert (f3["cum"], f3["cum_rank"], f3["best_label"], f3["best_gross"]) == (23680.0, 5, "初一", 4260.0)
    assert (f3["price_min"], f3["price_max"]) == (43.0, 45.0)
    assert (f3["occ_min"], f3["occ_max"]) == (25.0, 30.0)
    f5 = O.film_summary("f5")
    assert (f5["cum"], f5["cum_rank"], f5["active_days"], f5["withdrawn"]) == (6280.0, 8, 3, True)
    assert (f5["price_min"], f5["price_max"]) == (42.0, 43.0)
    assert (f5["occ_min"], f5["occ_max"]) == (18.0, 22.0)
    f1 = O.film_summary("f1")
    assert (f1["cum"], f1["cum_rank"], f1["best_day"], f1["best_gross"]) == (46090.0, 1, 1, 8420.0)
    # 图例/堆叠顺序 = 档期累计降序
    assert O.legend_order() == ["f1", "f2", "f6", "f4", "f3", "f7", "f8", "f5"]


def test_rubric_has_yes_no_items_in_three_families_and_test_mapping():
    """验收 3：rubric 对视觉、功能、定量各有可判定（是/否）条件，并映射到真实用例。"""
    rubric = file_text("rubric.md")
    test_src = file_text("tests/test_story.py")
    defined = set(re.findall(r"^def (test_[a-z0-9_]+)\(", test_src, re.M))
    assert len(defined) >= 35, f"测试数偏少：{len(defined)}"

    rows = []
    for line in rubric.splitlines():
        m = re.match(r"^\|\s*([VFQS]\d+)\s*\|", line)
        if m:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append((m.group(1), cells))
    assert len(rows) >= 24, f"rubric 判定项应 ≥24，实际 {len(rows)}"
    fams = {r[0][0] for r in rows}
    assert fams == {"V", "F", "Q", "S"}, f"四个家族不齐：{fams}"
    for fam in "VFQS":
        assert sum(1 for r in rows if r[0][0] == fam) >= 4, f"{fam} 家族项过少"
    referenced = set()
    for code, cells in rows:
        assert len(cells) >= 5, f"{code} 行结构不完整：{cells}"
        cond, verdict, verify, counter = cells[1], cells[2], cells[3], cells[4]
        assert "是 / 否" in verdict or ("是" in verdict and "否" in verdict), f"{code} 缺是/否判定"
        assert len(cond) >= 12, f"{code} 判定条件过短"
        assert len(counter) >= 4, f"{code} 缺反例/边界"
        names = re.findall(r"test_[a-z0-9_]+", verify)
        referenced.update(names)
        assert names or "人工" in verify, f"{code} 未指向用例或人工复核"
    missing = referenced - defined
    assert not missing, f"rubric 引用了不存在的用例：{sorted(missing)}"
    assert len(referenced) >= 20, f"rubric 至少应引用 20 个不同用例，实际 {len(referenced)}"
    # 验收原文 5 条全部对照
    ac_section = rubric.split("验收原文对照", 1)[1] if "验收原文对照" in rubric else ""
    ac_rows = [l for l in ac_section.splitlines() if re.match(r"^\|\s*[1-5]\s*\|", l)]
    assert len(ac_rows) >= 5, f"验收原文对照应有 5 行，实际 {len(ac_rows)}"
    assert "达标线" in rubric and "P0" in rubric
    assert "需求" in rubric and "映射" in rubric


def test_sources_license_and_compliance():
    """验收 4：素材来源与授权（覆盖训练并允许改写）；无真实数据/外链/第三方库。"""
    sources = file_text("SOURCES.md")
    for token in ["虚构", "原创", "MIT", "训练", "评测", "改写", "无真实", "授权", "去重", "差异"]:
        assert token in sources, f"SOURCES.md 缺少 {token}"
    lic = file_text("LICENSE")
    assert "MIT License" in lic and "Permission is hereby granted" in lic and "Copyright" in lic
    # 明确覆盖训练、评测、改写加工
    assert re.search(r"训练[、，,].*评测", sources), "SOURCES.md 未写明训练/评测授权"
    # 参考成品无外部请求/第三方库/动态加载
    ref_files = ["reference/index.html", "reference/styles.css", "reference/engine.js", "reference/app.js", "reference/data.js"]
    for rel in ref_files:
        txt = file_text(rel).replace("http://www.w3.org/2000/svg", "")
        assert "http://" not in txt and "https://" not in txt, f"{rel} 含外部 URL"
        for bad in ["fetch(", "XMLHttpRequest", "WebSocket", "import(", "new Function", "eval(", "require("]:
            assert bad not in txt, f"{rel} 含动态/网络能力 {bad}"
    # 无第三方库（按词边界匹配，避免 value 里的 vue 之类误报）
    code = file_text("reference/app.js") + file_text("reference/engine.js")
    for lib in ["react", "vue", "jquery", "gsap", "echarts", "three", "d3", "chart.js", "lodash"]:
        assert not re.search(rf"(?<![a-z0-9_]){re.escape(lib)}(?![a-z0-9_])", code, re.I), f"疑似第三方库 {lib}"
    # 严格 CSP：默认全禁，脚本/样式仅同源；index.html 无内联脚本与内联样式
    html = file_text("reference/index.html")
    csp = re.search(r'Content-Security-Policy"\s+content="([^"]+)"', html)
    assert csp, "缺少 CSP meta"
    policy = csp.group(1)
    assert "default-src 'none'" in policy and "script-src 'self'" in policy and "style-src 'self'" in policy
    assert "unsafe-inline" not in policy and "unsafe-eval" not in policy
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html), "index.html 含内联脚本"
    assert "style=" not in html, "index.html 含内联样式属性"
    # 全部内容为虚构：8 部影片与主创；无真实生产数据/凭证/隐私字段
    films = json.loads(file_text("input/data/films.json"))["films"]
    assert len(films) == 8
    for f in films:
        assert f["title"] and f["director"] and f["tagline"] and f["genre"]
        assert 0 <= f["rating"] <= 10
    raw = file_text("input/data/box-office.csv")
    for bad in ["身份证", "手机号", "邮箱", "password", "token", "secret", "api_key"]:
        assert bad not in raw.lower()
    meta = json.loads(file_text("input/data/meta.json"))
    assert "虚构" in meta["note"] and "不含任何真实票房" in meta["note"]


def test_design_assets_and_tokens():
    """输入设计稿与视觉 token：可追溯、与参考成品一致、尺寸符合 1440×960 / 390×844。"""
    tokens = json.loads(file_text("input/design/tokens.json"))
    assert tokens["breakpoints"]["compact"] == 700
    assert tokens["motion"]["duration_ms"] == 600
    assert tokens["motion"]["reduced_motion_ms"] == 0
    assert tokens["motion"]["play_interval_ms"] == {"0.5": 2800, "1": 1400, "2": 700}
    assert tokens["export"] == {"width": 1200, "height": 840}
    assert tokens["colors"]["bg"] == "#0b0d12"
    assert tokens["colors"]["gold"] == "#e8b04b"
    # token 中的影片色 = engine FILM_COLORS = CSS 类 .c-fX
    engine = file_text("reference/engine.js")
    css = file_text("reference/styles.css")
    for fid, color in tokens["colors"]["films"].items():
        assert f"{fid}: '{color}'" in engine, f"engine FILM_COLORS 与 tokens 不一致：{fid}"
        assert re.search(rf"\.c-{fid}\s*\{{\s*background:\s*{re.escape(color)};", css), f"CSS .c-{fid} 与 tokens 不一致"
    # 设计稿尺寸
    for rel, size in [("input/design/design-desktop.png", (1440, 960)), ("input/design/design-mobile.png", (390, 844))]:
        with Image.open(ROOT / rel) as im:
            assert im.size == size, f"{rel} 尺寸 {im.size} != {size}"
            assert im.format == "PNG"
    notes = file_text("input/design/design-notes.md")
    for token in ["布局", "配色", "字体", "动效", "响应式", "600", "无障碍"]:
        assert token in notes, f"design-notes.md 缺少 {token}"
    md = file_text("input/design/make_design.py")
    assert "design-desktop.png" in md and "design-mobile.png" in md
    assert "--check" in md


def test_identify_and_dedup():
    """验收 5：指纹可复算；与同批题包逐字节相同为 0；差异表可核对。"""
    r = run_py("identify.py")
    assert r.returncode == 0, r.stderr
    ident = json.loads(r.stdout)
    assert set(ident) == {"brief", "data", "key"} and all(len(v) == 64 for v in ident.values())
    saved = json.loads(file_text("evidence/identify.txt"))
    assert saved == ident, "evidence/identify.txt 与当前 identify.py 输出不一致"
    # 跨包比对记录：0 个逐字节相同文件，覆盖 ≥5 个同批题包
    cc = file_text("evidence/cross-check.txt")
    assert "逐字节相同文件合计 0 个" in cc
    assert len(re.findall(r"^- \.\./clawhunt-\d+", cc, re.M)) >= 5, "cross-check 覆盖题包不足 5 个"
    assert "语义近似" in cc and "独立" in cc
    # 差异对照表：至少覆盖主题/数据/视图/交互/交付物五个维度
    sources = file_text("SOURCES.md")
    for token in ["主题", "数据", "视图", "交互", "交付物", "11679", "10964", "12870"]:
        assert token in sources, f"SOURCES.md 去重对照缺少 {token}"


def test_evidence_bundle():
    """证据链：实跑输出、截图、导出样例、oracle、摘要与 MANIFEST 可校验。"""
    ev = file_text("evidence/tests.txt")
    m = re.search(r"(\d+) passed", ev)
    assert m, "evidence/tests.txt 缺少 passed 汇总"
    assert int(m.group(1)) >= 35, f"通过用例数偏少：{m.group(1)}"
    assert "failed" not in ev.lower()
    for rel, min_size in [
        ("evidence/oracle.txt", 500), ("evidence/summary.md", 500),
        ("evidence/desktop-race.png", 50000), ("evidence/desktop-trend.png", 50000),
        ("evidence/desktop-share.png", 50000), ("evidence/desktop-value.png", 50000),
        ("evidence/desktop-bump.png", 50000), ("evidence/desktop-race-d4.png", 50000),
        ("evidence/mobile-race-full.png", 80000), ("evidence/mobile-value-full.png", 80000),
        ("evidence/export-race-d1.svg", 3000), ("evidence/export-trend-d4.svg", 3000),
        ("evidence/export-share-d5.svg", 3000), ("evidence/export-value-d1.svg", 3000),
        ("evidence/export-bump-d5.svg", 3000), ("evidence/export-sample.csv", 2000),
        ("evidence/export-race-render.png", 20000),
    ]:
        p = ROOT / rel
        assert p.is_file(), f"缺少证据 {rel}"
        assert p.stat().st_size >= min_size, f"{rel} 过小（{p.stat().st_size}）"
    for rel, size in [("evidence/desktop-race.png", (1440, 960)), ("evidence/mobile-race-full.png", (780, None))]:
        with Image.open(ROOT / rel) as im:
            if size[1] is not None:
                assert im.size == size
            else:
                assert im.size[0] == size[0] and im.size[1] > 3000
    summary = file_text("evidence/summary.md")
    for token in ["passed", "207,540.0", "45.5", "8,420.0", "45,643,724", "Windows", "Docker"]:
        assert token in summary, f"summary.md 缺少 {token}"
    # MANIFEST 校验（不修改文件）
    r = run_py("tests/manifest.py", "--check")
    assert r.returncode == 0, f"manifest --check 失败：{r.stdout}\n{r.stderr}"
    assert "一致" in r.stdout
    # oracle.txt 关键数字与 oracle 一致
    ot = file_text("evidence/oracle.txt")
    for token in ["207,540.0", "45,643,724", "45.5", "30.4", "46,090.0", "6,280.0", "11.3", "32.0"]:
        assert token in ot, f"oracle.txt 缺少 {token}"


def test_readme_acceptance_and_commands():
    """README：启动、最小验收、干净环境定义、复跑命令、工期、边界与限制如实声明。"""
    readme = file_text("README.md")
    for token in ["python -m pytest -q", "generate.py --check", "manifest.py --check", "file://",
                  "离线", "干净环境", "Windows 11", "Playwright", "Chromium", "Docker", "CI",
                  "24h", "2 天", "Firefox", "真机"]:
        assert token in readme, f"README 缺少 {token}"
    # 最小启动验收给出可对照读数
    for token in ["207,540.0", "45,643,724", "45.5", "8,420.0", "长夜将明", "雾港", "56", "52"]:
        assert token in readme, f"README 最小验收缺少读数 {token}"
    # 未验证范围如实声明
    assert "未验证" in readme or "未跑" in readme or "未实跑" in readme


def test_data_integrity_and_dates():
    """输入素材自洽：日期/星期、影片元数据、零值行、量级与 56 行结构。"""
    days = O.DAYS
    assert [d["label"] for d in days] == ["初一", "初二", "初三", "初四", "初五", "初六", "初七"]
    assert [d["date"] for d in days] == [f"2026-02-{n:02d}" for n in range(17, 24)]
    wk = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    for d in days:
        assert d["weekday"] == wk[date.fromisoformat(d["date"]).weekday()]
        assert d["short"] == f"{int(d['date'][5:7])}/{int(d['date'][8:10])}"
    assert len(O.FILMS) == 8
    for f in O.FILMS:
        assert re.fullmatch(r"f[1-8]", f["id"])
        assert 0 <= f["rating"] <= 10 and abs(f["rating"] * 10 - round(f["rating"] * 10)) < 1e-9
    for r in O.ROWS_ORDERED:
        assert isinstance(r["screenings"], int) and isinstance(r["audience"], int)
        if r["gross"] == 0:
            assert (r["screenings"], r["audience"]) == (0, 0)
        else:
            assert r["gross"] > 0 and r["screenings"] > 0 and r["audience"] > 0
            assert 30 <= r["price"] <= 60 and 10 <= r["occupancy"] <= 50
        assert r["share"] >= 0 and 0 <= r["occupancy"] <= 100
    # 累计单调不减
    for f in O.FILMS:
        cums = [O.ROWS[f"{f['id']}-d{d['day']}"]["cum"] for d in days]
        assert cums == sorted(cums)
        assert cums[-1] == round(sum(O.ROWS[f"{f['id']}-d{d['day']}"]["gross"] for d in days), 1)


# ======================================================================
# B. 参考成品层（离线 Playwright）
# ======================================================================

def _visible(app):
    return [m for m in app.marks() if m["visible"]]


def _assert_race(app, day):
    """日榜：8/7 根横条、同比例尺、行序=名次序、并列同名次、撤档占位。"""
    active = O.active_by_day(day)
    marks = _visible(app)
    assert len(marks) == len(active) == (8 if day <= 3 else 7)
    assert {m["key"] for m in marks} == {r["key"] for r in active}
    x0 = marks[0]["x"]
    assert all(abs(m["x"] - x0) < 0.01 for m in marks), "日榜条形应共用起点"
    assert all(abs(m["h"] - marks[0]["h"]) < 0.01 for m in marks)
    base = active[0]
    bm = app.mark(base["key"])
    for r in active[1:]:
        m = app.mark(r["key"])
        close(m["w"] / bm["w"], r["gross"] / base["gross"], 0.004, f"bar width {r['key']}")
    ys = [app.mark(r["key"])["y"] for r in active]
    assert ys == sorted(ys) and len({round(y, 2) for y in ys}) == len(ys), "行序应按名次升序"
    # 标签：名次 / 片名 / 金额
    labels = {l["film"]: l for l in app.race_labels()}
    for r in active:
        lab = labels[r["film_id"]]
        assert lab["visible"] and lab["rank"] == str(r["rank"]), f"标签名次 {r['key']}: {lab}"
        assert lab["title"] == r["title"]
        assert lab["value"] == O.fmt_wan(r["gross"]) + " 万", f"标签金额 {r['key']}: {lab['value']}"
    # 隐藏标记全部 opacity=0
    for m in app.marks():
        if m["key"] not in {r["key"] for r in active}:
            assert m["opacity"] == 0 and not m["visible"], f"隐藏标记 {m['key']} 不应可见"
    # 撤档占位
    ghost = app.ghost()
    if day > O.withdrawn()["after_day"]:
        assert ghost["visible"] and ghost["opacity"] > 0.99
        assert "雾港" in ghost["text"] and "撤档" in ghost["text"]
        f5 = labels["f5"]
        assert f5["rank"] == "" and f5["value"] == "" and f5["title"] == "雾港"
    else:
        assert not ghost["visible"] and ghost["opacity"] == 0
        f5 = labels["f5"]
        assert f5["rank"] == str(O.ROWS[f"f5-d{day}"]["rank"]) and f5["value"] == O.fmt_wan(O.ROWS[f"f5-d{day}"]["gross"]) + " 万"
    # 静态层/线/带
    assert app.static_opacity("race") == 1
    for v in ["trend", "share", "value", "bump"]:
        assert app.static_opacity(v) == 0
    assert all(not l["visible"] for l in app.lines())
    assert app.band()["opacity"] == 0
    texts = app.static_texts("race")
    for t in ["当日票房（万元）", "0", "3,000", "6,000", "9,000"]:
        assert t in texts, f"日榜坐标轴缺 {t}"


def _assert_trend(app, day):
    """走势：52 点、同一 x/y 比例尺、y 与票房线性、f5 线止于初三、选中日大点。"""
    opened = [r for r in O.ROWS_ORDERED if r["gross"] > 0]
    marks = _visible(app)
    assert len(marks) == 52
    assert {m["key"] for m in marks} == {r["key"] for r in opened}
    # x：每日等距，跨片一致
    for fid in [f["id"] for f in O.FILMS]:
        days = [d["day"] for d in O.DAYS if O.ROWS[f"{fid}-d{d['day']}"]["gross"] > 0]
        cxs = [app.mark(f"{fid}-d{d}")["cx"] for d in days]
        steps = [cxs[i + 1] - cxs[i] for i in range(len(cxs) - 1)]
        assert steps and all(abs(s - steps[0]) < 0.05 for s in steps), f"{fid} x 不等距"
    for d in range(1, 8):
        cxs = [app.mark(r["key"])["cx"] for r in opened if r["day"] == d]
        assert max(cxs) - min(cxs) < 0.05, f"day {d} 各片 x 应对齐"
    # y：与票房线性（同一比例尺 0–9,000）
    r0, r1 = opened[0], opened[1]
    c0, c1 = app.mark(r0["key"])["cy"], app.mark(r1["key"])["cy"]
    b = (c1 - c0) / (r1["gross"] - r0["gross"])
    assert b < 0, "票房越高 y 应越小"
    for r in opened:
        close(app.mark(r["key"])["cy"], c0 + b * (r["gross"] - r0["gross"]), 0.2, f"trend y {r['key']}")
    # 选中日点更大；撤档 4 行隐藏
    sel_r = {app.mark(r["key"])["r"] for r in opened if r["day"] == day}
    oth_r = {app.mark(r["key"])["r"] for r in opened if r["day"] != day}
    assert min(sel_r) > max(oth_r) + 1, f"选中日点应更大：{sel_r} vs {oth_r}"
    for d in range(4, 8):
        m = app.mark(f"f5-d{d}")
        assert m["opacity"] == 0 and not m["visible"]
    # 线条：8 条；f5 3 点，其余 7 点；线随点连续
    lines = {l["film"]: l for l in app.lines()}
    assert len(lines) == 8 and all(l["visible"] for l in lines.values())
    for fid, l in lines.items():
        exp = 3 if fid == "f5" else 7
        assert l["points"] == exp, f"{fid} 线点数 {l['points']} != {exp}"
        assert l["d"].count("L") + 1 == exp, f"{fid} 线 d 点数不符"
    # 选中日色带
    band = app.band()
    assert band["opacity"] > 0.99
    close(band["x"] + band["w"] / 2, app.mark(f"f1-d{day}")["cx"], 0.8, "色带中心")
    # 静态层
    assert app.static_opacity("trend") == 1
    texts = app.static_texts("trend")
    for t in ["当日票房（万元）", "0", "3,000", "6,000", "9,000", "初一", "初二", "初三", "初四", "初五", "初六", "初七"]:
        assert t in texts, f"走势坐标轴缺 {t}"
    assert not app.ghost()["visible"]


def _assert_share(app, day):
    """份额：100% 堆叠；段序=累计降序；段宽∝份额；每日合计=绘图宽；选中日段标签。"""
    order = O.legend_order()
    marks = _visible(app)
    assert len(marks) == 52
    P = None
    for d in range(1, 8):
        segs = [app.mark(f"{fid}-d{d}") for fid in order]
        vis = [m for m in segs if m["visible"]]
        assert len(vis) == (8 if d <= 3 else 7)
        assert [m["x"] for m in vis] == sorted(m["x"] for m in vis), f"day {d} 段序应为累计降序"
        for i in range(len(vis) - 1):
            close(vis[i]["x"] + vis[i]["w"], vis[i + 1]["x"], 0.2, f"day {d} 段 {i} 不连续")
        total = sum(m["w"] for m in vis)
        if P is None:
            P = total
        close(total, P, 0.2, f"day {d} 堆叠总宽")
        for fid in order:
            row = O.ROWS[f"{fid}-d{d}"]
            m = app.mark(f"{fid}-d{d}")
            if row["gross"] == 0:
                assert m["opacity"] == 0 and not m["visible"], f"{fid}-d{d} 应为零宽隐藏"
            else:
                close(m["w"] / P, row["share"] / 100, 0.004, f"share width {fid}-d{d}")
    assert P and P > 200
    # 行 y 递增
    ys = [app.mark(f"f1-d{d}")["y"] for d in range(1, 8)]
    assert ys == sorted(ys)
    # 色带覆盖选中行
    band = app.band()
    row_m = app.mark(f"f1-d{day}")
    assert band["opacity"] > 0.99
    assert band["y"] <= row_m["y"] + 0.5 and band["y"] + band["h"] >= row_m["y"] + row_m["h"] - 0.5
    # 段标签：只出现在选中行且宽度达阈值
    labs = app.seg_labels()
    exp = []
    for fid in order:
        row = O.ROWS[f"{fid}-d{day}"]
        m = app.mark(f"{fid}-d{day}")
        if row["gross"] > 0 and m["w"] >= 34 - 0.01:
            exp.append((fid, f"{row['share']:.1f}%"))
    assert len(labs) == len(exp), f"段标签数量 {len(labs)} != {len(exp)}"
    for lab in labs:
        row = O.ROWS[f"{lab['film']}-d{day}"]
        assert lab["text"] == f"{row['share']:.1f}%", f"段标签 {lab}"
        close(lab["x"], app.mark(f"{lab['key']}")["cx"], 0.3, "段标签居中")
    assert exp, "选中行应有段标签"
    assert ("f1", f"{O.ROWS[f'f1-d{day}']['share']:.1f}%") in exp
    # 静态层
    assert app.static_opacity("share") == 1
    texts = app.static_texts("share")
    for t in ["当日票房份额（%）", "0%", "25%", "50%", "75%", "100%", "初一", "初七"]:
        assert t in texts, f"份额坐标轴缺 {t}"
    assert not app.ghost()["visible"]
    assert all(not l["visible"] for l in app.lines())


def _assert_value(app, day):
    """价座：52 气泡；x=均价、y=上座率、面积∝票房；选中日满不透明、其余 0.24；参考线。"""
    opened = [r for r in O.ROWS_ORDERED if r["gross"] > 0]
    marks = _visible(app)
    assert len(marks) == 52
    assert {m["key"] for m in marks} == {r["key"] for r in opened}
    r0, r1 = opened[0], opened[1]
    bx = (app.mark(r1["key"])["cx"] - app.mark(r0["key"])["cx"]) / (r1["price"] - r0["price"])
    assert bx > 0, "均价越高 x 应越大"
    for r in opened:
        close(app.mark(r["key"])["cx"], app.mark(r0["key"])["cx"] + bx * (r["price"] - r0["price"]), 0.3, f"value x {r['key']}")
    by = (app.mark(r1["key"])["cy"] - app.mark(r0["key"])["cy"]) / (r1["occupancy"] - r0["occupancy"])
    assert by < 0, "上座率越高 y 应越小"
    for r in opened:
        close(app.mark(r["key"])["cy"], app.mark(r0["key"])["cy"] + by * (r["occupancy"] - r0["occupancy"]), 0.3, f"value y {r['key']}")
    # 气泡半径与 sqrt(票房) 线性
    small = min(opened, key=lambda r: r["gross"])
    big = max(opened, key=lambda r: r["gross"])
    ra, rb = app.mark(small["key"])["r"], app.mark(big["key"])["r"]
    c = (rb - ra) / (math.sqrt(big["gross"]) - math.sqrt(small["gross"]))
    a = ra - c * math.sqrt(small["gross"])
    assert c > 0
    for r in opened:
        close(app.mark(r["key"])["r"], a + c * math.sqrt(r["gross"]), 0.25, f"bubble r {r['key']}")
    # 透明度：选中日 1，其余 0.24
    for r in opened:
        m = app.mark(r["key"])
        if r["day"] == day:
            close(m["opacity"], 1.0, 0.01, f"选中日 {r['key']}")
        else:
            close(m["opacity"], 0.24, 0.01, f"非选中日 {r['key']}")
    for d in range(4, 8):
        m = app.mark(f"f5-d{d}")
        assert m["opacity"] == 0 and not m["visible"]
    assert app.static_opacity("value") == 1
    texts = app.static_texts("value")
    for t in ["上座率（%）", "平均票价（元）", "低价高座", "高价高座", "低价低座", "高价低座",
              "加权均价 45.5 元", "加权上座率 30.4%", "36", "40", "44", "48", "52", "56", "15", "20", "25", "30", "35", "40", "45"]:
        assert t in texts, f"价座静态层缺 {t}"
    assert app.band()["opacity"] == 0 and not app.ghost()["visible"]
    assert all(not l["visible"] for l in app.lines())


def _assert_bump(app, day):
    """名次：52 点；y=名次（1 在顶）；并列同 y；f5 线止于初三；选中日大点。"""
    ranked = [r for r in O.ROWS_ORDERED if r["rank"] is not None]
    marks = _visible(app)
    assert len(marks) == 52
    assert {m["key"] for m in marks} == {r["key"] for r in ranked}
    r0, r1 = ranked[0], ranked[1]
    by = (app.mark(r1["key"])["cy"] - app.mark(r0["key"])["cy"]) / (r1["rank"] - r0["rank"])
    assert by > 0, "名次越大 y 应越大（第 1 名在顶部）"
    for r in ranked:
        close(app.mark(r["key"])["cy"], app.mark(r0["key"])["cy"] + by * (r["rank"] - r0["rank"]), 0.25, f"bump y {r['key']}")
    # 并列同 y：初五 / 初七 f3 与 f7 并列第 5
    for d in (5, 7):
        assert abs(app.mark(f"f3-d{d}")["cy"] - app.mark(f"f7-d{d}")["cy"]) < 0.05, f"day {d} 并列应同 y"
        assert abs(app.mark(f"f3-d{d}")["y"] - app.mark(f"f7-d{d}")["y"]) < 0.05
    # 撤档：f5 仅 3 个点；其余片 7 个点
    assert len([r for r in ranked if r["film_id"] == "f5"]) == 3
    for d in range(4, 8):
        m = app.mark(f"f5-d{d}")
        assert m["opacity"] == 0 and not m["visible"]
    # 选中日点更大
    sel_r = {app.mark(r["key"])["r"] for r in ranked if r["day"] == day}
    oth_r = {app.mark(r["key"])["r"] for r in ranked if r["day"] != day}
    assert min(sel_r) > max(oth_r) + 1
    # 线条
    lines = {l["film"]: l for l in app.lines()}
    assert len(lines) == 8 and all(l["visible"] for l in lines.values())
    assert lines["f5"]["points"] == 3
    assert all(lines[f"f{i}"]["points"] == 7 for i in range(1, 9) if i != 5)
    # 色带与静态层
    band = app.band()
    assert band["opacity"] > 0.99
    close(band["x"] + band["w"] / 2, app.mark(f"f1-d{day}")["cx"], 0.8, "名次色带")
    assert app.static_opacity("bump") == 1
    texts = app.static_texts("bump")
    for t in ["当日名次（1 = 冠军）", "1", "2", "3", "4", "5", "6", "7", "8", "初一", "初七", "《雾港》初三后撤档"]:
        assert t in texts, f"名次静态层缺 {t}"
    assert not app.ghost()["visible"]


def test_offline_boot_no_network(browser):
    """验收 2：file:// 离线直开，零外部请求、零控制台错误。"""
    ctx = browser.new_context(viewport={"width": 1440, "height": 960}, offline=True)
    page = ctx.new_page()
    reqs, errs = [], []
    page.on("request", lambda r: reqs.append(r.url))
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(APP_URL)
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(150)
    assert errs == [], f"页面错误：{errs}"
    assert reqs, "应至少加载本地文件"
    for u in reqs:
        assert u.startswith("file://") or u.startswith("data:"), f"出现非本地请求：{u}"
    assert not any("http" in u for u in reqs)
    assert page.title() == "七日银幕 · 2026 春节档票房解剖"
    assert page.evaluate("document.querySelectorAll('[data-testid=mark]').length") == 56
    assert page.evaluate("document.querySelectorAll('[data-testid=film-line]').length") == 8
    ctx.close()


def test_default_state_and_kpis(app):
    """默认态：日榜·初一；KPI 六卡、图例顺序、56 标记/8 可见、初始看点与 live 区。"""
    st = app.state()
    assert st["ready"] == "true" and st["view"] == "race" and st["day"] == 1 and st["film"] == ""
    assert st["animating"] == "false" and st["playing"] == "false"
    assert st["hash"] == "#view=race&day=1"
    assert st["title"] == "日榜 · 初一（2/17）" and st["eyebrow"] == "视图 1 / 5"
    assert st["subtitle"] == "当日票房排名" and "0–9,000" in st["hint"]
    assert "日榜" in st["live"] and "初一" in st["live"]
    assert "日榜" in st["chartDesc"] and "初一" in st["chartDesc"]
    # KPI 六卡
    k = app.kpis()
    exp = O.kpis()
    for key in ["total_gross", "total_gross_sub", "audience", "audience_sub", "avg_price", "peak", "peak_sub", "champion", "champion_sub", "withdrawn", "withdrawn_sub"]:
        assert k[f"kpi-{key.replace('_', '-')}"] == exp[key], f"KPI {key}: {k.get('kpi-' + key.replace('_', '-'))} != {exp[key]}"
    assert len([x for x in k if x.startswith("kpi-") and not x.endswith("-sub")]) == 6
    # 图例顺序 = 累计降序
    leg = app.legend()
    assert [l["film"] for l in leg] == O.legend_order()
    assert [l["title"] for l in leg] == [O.FILM_BY_ID[fid]["title"] for fid in O.legend_order()]
    assert all(not l["pressed"] for l in leg)
    # tabs / days
    tabs = app.tabs()
    assert [t["view"] for t in tabs] == VIEWS
    assert [t["view"] for t in tabs if t["selected"]] == ["race"]
    assert [t["tabindex"] for t in tabs] == ["0", "-1", "-1", "-1", "-1"]
    assert all(t["role"] == "tab" for t in tabs)
    days = app.day_buttons()
    assert [d["day"] for d in days] == [1, 2, 3, 4, 5, 6, 7]
    assert [d["day"] for d in days if d["checked"]] == [1]
    assert days[0]["text"] == "初一 2/17" and days[6]["text"] == "初七 2/23"
    assert all(d["role"] == "radio" for d in days)
    # 标记与几何
    assert len(app.marks()) == 56 and len(_visible(app)) == 8
    assert app.state()["scrollW"] == app.state()["innerW"]
    _assert_race(app, 1)
    # 初始看点
    insight = app.state()["insight"]
    for token in O.insight_expectations(1, "race"):
        assert token in insight, f"初始看点缺 {token}: {insight}"
    # 初始详情 = 档期冠军
    d = app.film_detail()
    assert d["film"] == "f1" and d["chip"] == "档期冠军" and "长夜将明" in d["text"] and "46,090.0" in d["text"]


def test_initial_svg_geometry_race(app):
    """日榜几何：条形宽度∝票房、同一起点、行序=名次、金额标签（超界时内置）、同比例尺。"""
    _assert_race(app, 1)
    marks = {m["key"]: m for m in _visible(app)}
    # 8 部全开画：宽度最大 = 8,420.0 的冠军
    widths = {k: m["w"] for k, m in marks.items()}
    assert max(widths, key=widths.get) == "f1-d1"
    assert min(widths, key=widths.get) == "f8-d1"
    # 金额标签：最长条内置（深色字、右对齐），其余外置
    labels = {l["film"]: l for l in app.race_labels()}
    assert labels["f1"]["valueAnchor"] == "end" and labels["f1"]["valueFill"] == "#14110a"
    assert labels["f2"]["valueAnchor"] == "start" and labels["f2"]["valueFill"] == "#f3efe6"
    # 静态层只显示日榜
    assert app.static_opacity("race") == 1
    assert all(app.static_opacity(v) == 0 for v in ["trend", "share", "value", "bump"])
    assert app.band()["opacity"] == 0
    assert not app.ghost()["visible"]


def test_trend_geometry_matches_oracle(app):
    """走势：52 点同一比例尺、y 与票房线性、f5 线 3 点、选中日大点、色带对齐。"""
    app.click_view("trend")
    st = app.state()
    assert st["view"] == "trend" and st["title"] == "走势 · 初一（2/17）"
    assert st["subtitle"] == "七日票房曲线"
    _assert_trend(app, 1)
    # 选中日 = 初一：初一 8 点大，其余小
    big = [m["key"] for m in _visible(app) if m["r"] > 6]
    assert sorted(big) == sorted(f"f{i}-d1" for i in range(1, 9))
    # f5 线 d 从初一出发、到初三结束
    f5d = app.line("f5")["d"]
    assert f5d.startswith("M") and f5d.count("L") == 2
    assert app.mark("f5-d1")["opacity"] == 1 and app.mark("f5-d3")["opacity"] == 1


def test_share_geometry_and_segment_labels(app):
    """份额：100% 堆叠、段序=累计降序、段宽∝份额、选中日段标签；切到初五更新并列份额。"""
    app.click_view("share")
    st = app.state()
    assert st["view"] == "share" and st["title"] == "份额 · 初一（2/17）"
    assert st["subtitle"] == "当日票房份额"
    _assert_share(app, 1)
    labs = {l["film"]: l["text"] for l in app.seg_labels()}
    assert labs["f1"] == "21.9%" and labs["f2"] == "17.9%" and labs["f5"] == "7.4%"
    # 切到初五：7 段 + 7 标签；f3/f7 并列 11.3%
    app.click_day(5)
    _assert_share(app, 5)
    labs5 = {l["film"]: l["text"] for l in app.seg_labels()}
    assert "f5" not in labs5 and labs5["f3"] == "11.3%" and labs5["f7"] == "11.3%"
    assert labs5["f1"] == "22.6%" and labs5["f2"] == "20.1%"
    # 选中行色带在初五
    band = app.band()
    row = app.mark("f1-d5")
    assert band["y"] <= row["y"] + 0.5 and band["y"] + band["h"] >= row["y"] + row["h"] - 0.5


def test_value_geometry_and_reference_lines(app):
    """价座：x=均价、y=上座率、面积∝票房、选中日/其余透明度、参考线与象限、初五上座率并列。"""
    app.click_view("value")
    st = app.state()
    assert st["view"] == "value" and st["title"] == "价座 · 初一（2/17）"
    assert st["subtitle"] == "均价 × 上座率"
    _assert_value(app, 1)
    # 初一 8 个满透明气泡
    full = [m["key"] for m in _visible(app) if m["opacity"] > 0.9]
    assert sorted(full) == sorted(f"f{i}-d1" for i in range(1, 9))
    # 切到初五：f4 与 f7 上座率同为 32.0 → 同一 y；当日 7 个满透明
    app.click_day(5)
    _assert_value(app, 5)
    close(app.mark("f4-d5")["cy"], app.mark("f7-d5")["cy"], 0.05, "初五上座率并列应同 y")
    assert abs(app.mark("f4-d5")["cx"] - app.mark("f7-d5")["cx"]) > 10, "两片均价不同，x 应分开"
    full5 = [m["key"] for m in _visible(app) if m["opacity"] > 0.9]
    assert len(full5) == 7 and "f5-d5" not in full5


def test_bump_geometry_ties_and_withdrawal(app):
    """名次：y=名次（1 在顶）、并列同 y、f5 线止于初三、撤档注记、选中日大点。"""
    app.click_view("bump")
    st = app.state()
    assert st["view"] == "bump" and st["title"] == "名次 · 初一（2/17）"
    assert st["subtitle"] == "每日名次变化"
    _assert_bump(app, 1)
    # 初一：8 点大，f5 第 7
    close(app.mark("f5-d1")["cy"], app.mark("f5-d2")["cy"], 0.05, "f5 初一初二同为第 7")
    assert app.mark("f5-d3")["cy"] > app.mark("f5-d1")["cy"], "f5 初三跌至第 8"
    # 切到初五：f3/f7 并列第 5 同 y；f8 第 7
    app.click_day(5)
    _assert_bump(app, 5)
    assert abs(app.mark("f3-d5")["cy"] - app.mark("f7-d5")["cy"]) < 0.05
    assert app.mark("f8-d5")["cy"] > app.mark("f3-d5")["cy"]
    assert app.mark("f5-d5")["opacity"] == 0
    # 切到初七：并列仍在
    app.click_day(7)
    _assert_bump(app, 7)
    assert abs(app.mark("f3-d7")["cy"] - app.mark("f7-d7")["cy"]) < 0.05


def test_day_switch_race_reorders_and_ties(app):
    """日榜切换日期：条形重排、并列同名次、撤档占位、标签与看点同步。"""
    app.click_day(5)
    st = app.state()
    assert st["day"] == 5 and st["hash"] == "#view=race&day=5"
    _assert_race(app, 5)
    labels = {l["film"]: l for l in app.race_labels()}
    assert labels["f3"]["rank"] == "5" and labels["f7"]["rank"] == "5" and labels["f8"]["rank"] == "7"
    assert labels["f1"]["rank"] == "1" and labels["f2"]["rank"] == "2"
    # f3 与 f7 条宽相同，f3 在 f7 上方（并列按 film_id 稳定）
    close(app.mark("f3-d5")["w"], app.mark("f7-d5")["w"], 0.01, "并列条宽")
    assert app.mark("f3-d5")["y"] < app.mark("f7-d5")["y"]
    assert "并列第 5" in st["insight"] and "撤档" in st["insight"] and "7 部影片" in st["insight"]
    # 初四：7 条 + 撤档占位；无并列
    app.click_day(4)
    _assert_race(app, 4)
    labels4 = {l["film"]: l for l in app.race_labels()}
    assert [labels4[f"f{i}"]["rank"] for i in [1, 2, 6, 4, 3, 7, 8]] == ["1", "2", "3", "4", "5", "6", "7"]
    assert "7 部影片" in app.state()["insight"] and "并列" not in app.state()["insight"]
    # 初三：8 条，雾港第 8；占位隐藏
    app.click_day(3)
    _assert_race(app, 3)
    assert app.race_label("f5")["rank"] == "8"
    assert "8 部影片全部开画" in app.state()["insight"]
    # 初七：并列第 5、f8 第 7
    app.click_day(7)
    _assert_race(app, 7)
    labels7 = {l["film"]: l for l in app.race_labels()}
    assert labels7["f3"]["rank"] == "5" and labels7["f7"]["rank"] == "5" and labels7["f8"]["rank"] == "7"
    assert "并列第 5" in app.state()["insight"]


def test_mark_click_and_legend_selection(app):
    """选中影片：点标记定位日期并选中、再点取消、图例选中、Esc 取消、详情/高亮/线宽同步。"""
    app.click_view("trend")
    # 点初四《铁轨上的风》点：选中 + 日期定位到初四
    app.page.locator('[data-testid="mark"][data-film="f4"][data-day="4"]').click()
    app.wait_idle()
    st = app.state()
    assert st["film"] == "f4" and st["day"] == 4 and st["hash"] == "#view=trend&day=4&film=f4"
    d = app.film_detail()
    assert d["film"] == "f4" and d["chip"] == "已选中"
    for token in ["铁轨上的风", "27,750.0 万元", "第 4 名", "初一 5,120.0 万元", "47.0–49.0 元", "28.0–33.0%", "7 天", "导演：白砚"]:
        assert token in d["text"], f"详情缺 {token}: {d['text']}"
    assert app.legend()[3]["pressed"] is True and app.legend()[3]["film"] == "f4"
    for m in _visible(app):
        if m["film"] == "f4":
            assert m["selected"] and m["stroke"] == "#ffffff"
        else:
            assert not m["selected"] and m["stroke"] == "none"
    assert app.line("f4")["width"] == 3.2
    assert app.line("f1")["width"] == 2.2
    # 再点同一标记 → 取消选中，日期保留
    app.page.locator('[data-testid="mark"][data-film="f4"][data-day="4"]').click()
    app.wait_idle()
    st = app.state()
    assert st["film"] == "" and st["day"] == 4 and st["hash"] == "#view=trend&day=4"
    d = app.film_detail()
    assert d["film"] == "f1" and d["chip"] == "档期冠军" and "长夜将明" in d["text"]
    assert app.line("f4")["width"] == 2.2
    # 图例选《第七封信》
    app.click_legend("f3")
    st = app.state()
    assert st["film"] == "f3" and st["hash"] == "#view=trend&day=4&film=f3"
    d = app.film_detail()
    for token in ["第七封信", "23,680.0 万元", "第 5 名", "初一 4,260.0 万元", "43.0–45.0 元", "25.0–30.0%"]:
        assert token in d["text"], f"f3 详情缺 {token}"
    assert app.legend()[4]["pressed"] is True
    # Esc 取消
    app.page.keyboard.press("Escape")
    app.wait_idle()
    assert app.state()["film"] == "" and app.state()["hash"] == "#view=trend&day=4"
    # 图例选撤档影片《雾港》
    app.click_legend("f5")
    d = app.film_detail()
    assert d["film"] == "f5" and d["chip"] == "已选中"
    for token in ["雾港", "6,280.0 万元", "第 8 名", "初一 2,860.0 万元", "42.0–43.0 元", "18.0–22.0%", "3 天", "初三后撤档"]:
        assert token in d["text"], f"f5 详情缺 {token}: {d['text']}"
    # 日榜里点条形：选中并保持日期
    app.click_view("race")
    app.page.locator('[data-testid="mark"][data-film="f3"][data-day="4"]').click()
    app.wait_idle()
    st = app.state()
    assert st["film"] == "f3" and st["day"] == 4 and st["hash"] == "#view=race&day=4&film=f3"
    assert app.mark("f3-d4")["selected"] and app.mark("f3-d4")["stroke"] == "#ffffff"


def test_tooltip_content_and_hide(app):
    """悬停提示：影片/日期/票房/份额/名次/均价/上座率/累计；移出隐藏；撤档前与走势均正确。"""
    app.page.hover('[data-testid="mark"][data-film="f1"][data-day="1"]')
    app.page.wait_for_timeout(120)
    tip = app.tooltip()
    assert not tip["hidden"]
    for token in ["长夜将明", "初一（2/17）", "8,420.0 万元", "份额 21.9%", "名次 #1", "均价 53.0 元", "上座率 40.0%", "累计 8,420.0 万元"]:
        assert token in tip["text"], f"tooltip 缺 {token}: {tip['text']}"
    app.page.mouse.move(8, 8)
    app.page.wait_for_timeout(120)
    assert app.tooltip()["hidden"], "移出后 tooltip 应隐藏"
    # 初三《雾港》第 8（走势里悬停）
    app.click_view("trend")
    app.page.hover('[data-testid="mark"][data-film="f5"][data-day="3"]')
    app.page.wait_for_timeout(120)
    tip = app.tooltip()
    for token in ["雾港", "初三（2/19）", "1,280.0 万元", "名次 #8", "均价 42.0 元", "上座率 18.0%", "累计 6,280.0 万元"]:
        assert token in tip["text"], f"f5 tooltip 缺 {token}"
    app.page.mouse.move(8, 8)
    # 走势里悬停初七《长夜将明》
    app.page.hover('[data-testid="mark"][data-film="f1"][data-day="7"]')
    app.page.wait_for_timeout(120)
    tip = app.tooltip()
    for token in ["长夜将明", "初七（2/23）", "4,780.0 万元", "份额 21.6%", "名次 #1", "均价 51.0 元", "上座率 35.0%", "累计 46,090.0 万元"]:
        assert token in tip["text"], f"trend tooltip 缺 {token}: {tip['text']}"
    app.page.mouse.move(8, 8)
    app.page.wait_for_timeout(100)
    assert app.tooltip()["hidden"]


def test_keyboard_tabs_and_days(app):
    """键盘：tablist 方向键/Home/End、日期 radiogroup 方向键与回绕、1–5 视图、P 播放、roving tabindex。"""
    app.page.locator('[data-testid="view-tab"][data-view="race"]').focus()
    app.page.keyboard.press("ArrowRight")
    app.wait_idle()
    st = app.state()
    assert st["view"] == "trend"
    assert app.page.evaluate("document.activeElement.dataset.view") == "trend"
    assert [t["tabindex"] for t in app.tabs()] == ["-1", "0", "-1", "-1", "-1"]
    assert [t["view"] for t in app.tabs() if t["selected"]] == ["trend"]
    app.page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["view"] == "bump" and app.page.evaluate("document.activeElement.dataset.view") == "bump"
    app.page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["view"] == "race"
    app.page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["view"] == "bump", "tablist 左方向键应回绕"
    # 日期 radiogroup
    app.click_view("race")
    app.page.locator('[data-testid="day-btn"][data-day="1"]').focus()
    app.page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["day"] == 2 and app.page.evaluate("document.activeElement.dataset.day") == "2"
    assert [d["day"] for d in app.day_buttons() if d["checked"]] == [2]
    app.page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["day"] == 7
    app.page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["day"] == 1, "日期右方向键应回绕到初一"
    app.page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["day"] == 7
    app.page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["day"] == 1
    # 图表区：左右键切日期、1–5 切视图、P 播放
    app.page.locator('[data-testid="chart-wrap"]').focus()
    app.page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["day"] == 2
    app.page.keyboard.press("3")
    app.wait_idle()
    assert app.state()["view"] == "share"
    app.page.keyboard.press("5")
    app.wait_idle()
    assert app.state()["view"] == "bump"
    app.page.keyboard.press("p")
    app.page.wait_for_timeout(120)
    assert app.state()["playing"] == "true" and app.play_button()["pressed"] is True
    app.page.keyboard.press("p")
    app.page.wait_for_timeout(120)
    assert app.state()["playing"] == "false" and app.play_button()["pressed"] is False
    # 空格：焦点在图表区时播放/暂停
    app.page.locator('[data-testid="chart-wrap"]').focus()
    app.page.keyboard.press("Space")
    app.page.wait_for_timeout(120)
    assert app.state()["playing"] == "true"
    app.page.keyboard.press("Space")
    app.page.wait_for_timeout(120)
    assert app.state()["playing"] == "false"


def test_play_pause_speed_and_loop(clock_app):
    """播放：1×/2×/0.5× 间隔、暂停、初七→初一循环、手动改日期重置计时、按钮状态。"""
    app = clock_app
    play = app.page.locator('[data-testid="play-toggle"]')
    speed = app.page.locator('[data-testid="speed-select"]')
    assert app.state()["day"] == 1 and app.state()["playing"] == "false"
    assert app.play_button()["text"] == "▶ 播放" and app.play_button()["pressed"] is False

    # 1×：每 1400ms 推进一天
    play.click()
    assert app.state()["playing"] == "true"
    assert app.play_button()["text"] == "⏸ 暂停" and app.play_button()["pressed"] is True
    app.run(1400)
    assert app.state()["day"] == 2 and app.state()["animating"] == "true", "1× 应在 1400ms 推进到初二"
    app.run(650)
    assert app.state()["animating"] == "false" and app.state()["day"] == 2
    app.run(1400)
    assert app.state()["day"] == 3 and app.state()["animating"] == "false"
    # 暂停后不再推进
    play.click()
    assert app.state()["playing"] == "false" and app.play_button()["text"] == "▶ 播放"
    app.run(3000)
    assert app.state()["day"] == 3

    # 2×：每 700ms 一天
    speed.select_option("2")
    play.click()
    app.run(1400)
    app.run(650)
    assert app.state()["day"] == 5, f"2× 1.4s 应推进两天到初五，实际 {app.state()['day']}"
    play.click()
    assert app.state()["playing"] == "false"

    # 0.5×：每 2800ms 一天
    speed.select_option("0.5")
    play.click()
    app.run(1400)
    assert app.state()["day"] == 5, "0.5× 在 1.4s 时不应推进"
    app.run(1500)
    app.run(650)
    assert app.state()["day"] == 6, "0.5× 应在 2.8s 推进到初六"
    play.click()

    # 初七 → 初一循环
    speed.select_option("2")
    app.click_day(7, wait=False)
    app.run(700)
    assert app.state()["day"] == 7 and app.state()["animating"] == "false"
    play.click()
    app.run(700)
    app.run(650)
    assert app.state()["day"] == 1, "播放到初七后应回到初一"
    play.click()

    # 播放中手动改日期：重置计时，从新日期继续
    speed.select_option("1")
    app.click_day(1, wait=False)
    app.run(700)
    play.click()
    app.run(800)
    app.click_day(5, wait=False)
    app.run(650)
    app.run(500)
    assert app.state()["day"] == 5, "手动改日期后 1.15s 内不应被旧计时推进"
    app.run(300)
    app.run(650)
    assert app.state()["day"] == 6, "重置后的 1.4s 应推进到初六"
    play.click()
    assert app.state()["playing"] == "false" and app.state()["animating"] == "false"
    # 播放态下日期/视图仍写入 hash
    assert app.state()["hash"] == "#view=race&day=6"


def test_transition_continuity_and_timing(clock_app):
    """视图切换连续过渡：600ms、easeOutCubic、中帧非起点非终点、隐藏标记淡入、时长边界。"""
    app = clock_app
    start = app.mark("f1-d1")
    hidden0 = app.mark("f1-d2")
    assert start["x"] == 120 and hidden0["opacity"] == 0
    app.click_view("trend", wait=False)
    assert app.state()["animating"] == "true" and app.state()["view"] == "trend"
    app.run(150)
    mid1 = app.mark("f1-d1")
    mid1_hidden = app.mark("f1-d2")
    assert app.state()["animating"] == "true"
    app.run(300)
    mid2 = app.mark("f1-d1")
    mid2_hidden = app.mark("f1-d2")
    assert app.state()["animating"] == "true"
    app.run(500)
    end = app.mark("f1-d1")
    end_hidden = app.mark("f1-d2")
    assert app.state()["animating"] == "false" and app.state()["view"] == "trend"
    assert end["x"] < start["x"], "日榜条应飞向走势点（x 变小）"
    # 中帧严格位于起点与终点之间
    p1 = (start["x"] - mid1["x"]) / (start["x"] - end["x"])
    p2 = (start["x"] - mid2["x"]) / (start["x"] - end["x"])
    assert 0.45 < p1 < 0.72, f"150ms 进度 {p1:.3f} 应接近 easeOutCubic 0.578"
    assert 0.90 < p2 < 1.0, f"450ms 进度 {p2:.3f} 应接近 easeOutCubic 0.984"
    assert p1 < p2
    assert start["x"] - 0.5 > mid1["x"] > end["x"] + 0.5
    # 隐藏标记从 0 淡入到 1
    assert 0.3 < mid1_hidden["opacity"] < 0.8, f"150ms 淡入透明度 {mid1_hidden['opacity']}"
    assert mid2_hidden["opacity"] > 0.9
    assert end_hidden["opacity"] == 1 and end_hidden["visible"]
    # 时长：520ms 仍在动，620ms 已收束
    app.click_view("value", wait=False)
    app.run(520)
    assert app.state()["animating"] == "true", "520ms 时应仍在过渡"
    app.run(100)
    assert app.state()["animating"] == "false" and app.state()["view"] == "value"
    assert len(_visible(app)) == 52


def test_transition_interruption_and_rapid_switch(clock_app):
    """打断与快速切换：从当前插值帧重入、不跳回起点、最终态=最后目标、无残留动画。"""
    app = clock_app
    app.click_view("trend", wait=False)
    app.run(200)
    mid = app.mark("f1-d1")
    assert 0.1 < mid["opacity"] <= 1 and mid["x"] < 120
    # 中途切到价座：下一帧前几何保持当前插值（不跳回日榜起点）
    app.click_view("value", wait=False)
    now = app.mark("f1-d1")
    close(now["x"], mid["x"], 0.05, "打断瞬间应保持当前帧")
    app.run(16)
    after = app.mark("f1-d1")
    assert after["x"] > mid["x"], "应朝新目标继续前进"
    app.run(200)
    app.click_view("bump", wait=False)
    app.run(120)
    app.click_view("race", wait=False)
    app.run(50)
    assert app.state()["animating"] == "true"
    app.run(800)
    st = app.state()
    assert st["animating"] == "false" and st["view"] == "race" and st["day"] == 1
    assert len(app.marks()) == 56
    _assert_race(app, 1)
    # 收束后无残留 rAF：再等 1s 几何不变
    snap1 = [(m["key"], m["x"], m["y"], m["w"], m["opacity"]) for m in app.marks()]
    app.run(1000)
    snap2 = [(m["key"], m["x"], m["y"], m["w"], m["opacity"]) for m in app.marks()]
    assert snap1 == snap2, "空闲后仍有残留动画"
    # 快速改日期：最终 = 初七，并列与撤档正确
    app.click_day(5, wait=False)
    app.run(100)
    app.click_day(3, wait=False)
    app.run(100)
    app.click_day(7, wait=False)
    app.run(800)
    st = app.state()
    assert st["day"] == 7 and st["animating"] == "false"
    _assert_race(app, 7)
    labels = {l["film"]: l for l in app.race_labels()}
    assert labels["f3"]["rank"] == "5" and labels["f7"]["rank"] == "5" and labels["f8"]["rank"] == "7"
    assert app.ghost()["visible"]
    snap3 = [(m["key"], m["x"], m["y"], m["w"], m["opacity"]) for m in app.marks()]
    app.run(500)
    snap4 = [(m["key"], m["x"], m["y"], m["w"], m["opacity"]) for m in app.marks()]
    assert snap3 == snap4


def test_reduced_motion_instant(reduced_app):
    """prefers-reduced-motion：切换瞬时（0ms）、无补间、播放仍逐步推进（1.2s/天）。"""
    app = reduced_app
    assert app.page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches") is True
    app.click_view("trend", wait=False)
    app.run(20)
    st = app.state()
    assert st["view"] == "trend" and st["animating"] == "false", "减少动态下不应有过渡动画"
    assert len(_visible(app)) == 52
    close(app.mark("f1-d1")["x"], 62 - 7, 0.5, "减少动态应直接落到目标几何")
    assert app.band()["opacity"] > 0.99
    # 切日期瞬时
    app.click_day(5, wait=False)
    app.run(20)
    assert app.state()["day"] == 5 and app.state()["animating"] == "false"
    close(app.mark("f1-d5")["r"], 7, 0.05)
    close(app.mark("f1-d1")["r"], 4.5, 0.05)
    assert app.mark("f5-d5")["opacity"] == 0
    # 播放：每 1.2s 一天，仍无补间
    play = app.page.locator('[data-testid="play-toggle"]')
    play.click()
    app.run(1250)
    assert app.state()["day"] == 6 and app.state()["animating"] == "false"
    app.run(1250)
    assert app.state()["day"] == 7 and app.state()["animating"] == "false"
    play.click()
    assert app.state()["playing"] == "false"
    app.run(1500)
    assert app.state()["day"] == 7


def test_hash_deeplink_and_history(app):
    """URL 深链：加载恢复、操作写入规范 hash、replaceState 不堆历史、hashchange 生效、非法回退。"""
    page = app.page
    page.goto("about:blank")
    page.goto(APP_URL + "#view=value&day=5&film=f2")
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(120)
    st = app.state()
    assert (st["view"], st["day"], st["film"]) == ("value", 5, "f2")
    assert st["hash"] == "#view=value&day=5&film=f2"
    # 选中影片全亮；选中日满透明；其余 0.24
    close(app.mark("f2-d5")["opacity"], 1.0, 0.01)
    close(app.mark("f2-d1")["opacity"], 1.0, 0.01, "选中影片的非选中日也应满透明")
    close(app.mark("f1-d5")["opacity"], 1.0, 0.01)
    close(app.mark("f1-d1")["opacity"], 0.24, 0.01)
    assert app.mark("f2-d5")["selected"] and app.mark("f2-d5")["stroke"] == "#ffffff"
    assert app.legend()[1]["pressed"] is True and app.film_detail()["film"] == "f2"
    assert app.static_opacity("value") == 1 and app.static_opacity("race") == 0
    # 操作后 replaceState 不增加历史条目
    hist0 = app.state()["historyLen"]
    app.click_view("share")
    app.click_day(2)
    app.click_legend("f1")
    st = app.state()
    assert (st["view"], st["day"], st["film"]) == ("share", 2, "f1")
    assert st["hash"] == "#view=share&day=2&film=f1"
    assert st["historyLen"] == hist0, "replaceState 不应堆叠历史"
    # hashchange：手动改地址
    page.evaluate("location.hash = '#view=bump&day=3'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["day"], st["film"]) == ("bump", 3, "")
    assert st["hash"] == "#view=bump&day=3"
    assert app.film_detail()["film"] == "f1" and app.film_detail()["chip"] == "档期冠军"
    # 非法 hash：逐项回退并写回规范 hash
    page.evaluate("location.hash = '#view=pie&day=99&film=f9'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["day"], st["film"]) == ("race", 1, "")
    assert st["hash"] == "#view=race&day=1"
    # 部分 hash：缺省项补齐
    page.evaluate("location.hash = '#day=4'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["day"], st["film"]) == ("race", 4, "")
    assert st["hash"] == "#view=race&day=4"
    page.evaluate("location.hash = '#view=trend&film=f3'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["day"], st["film"]) == ("trend", 1, "f3")
    assert st["hash"] == "#view=trend&day=1&film=f3"
    assert app.mark("f3-d1")["selected"]


def test_copy_link_and_fallback(app):
    """复制链接：写入当前 URL（含 hash）、提示；剪贴板不可用时降级并给出明确失败提示。"""
    app.click_view("trend")
    app.click_day(4)
    url = app.page.evaluate("location.href")
    assert url.endswith("#view=trend&day=4")
    app.page.evaluate(
        """() => { window.__copied = []; Object.defineProperty(navigator, 'clipboard', {
             value: { writeText: async (t) => { window.__copied.push(t); } }, configurable: true }); }"""
    )
    app.page.locator('[data-testid="copy-link"]').click()
    app.page.wait_for_timeout(200)
    assert app.page.evaluate("window.__copied") == [url], "应复制含 hash 的完整 URL"
    assert "链接已复制" in app.page.locator('[data-testid="link-status"]').inner_text()
    assert url in app.page.locator('[data-testid="link-status"]').inner_text()
    toast = app.page.locator('[data-testid="toast"]')
    assert not toast.is_hidden() and "已复制" in toast.inner_text()
    # 失败路径：clipboard 拒绝 + execCommand 返回 false → 明确提示手动复制
    app.page.evaluate(
        """() => { Object.defineProperty(navigator, 'clipboard', {
             value: { writeText: () => Promise.reject(new Error('denied')) }, configurable: true });
           document.execCommand = () => false; }"""
    )
    app.page.locator('[data-testid="copy-link"]').click()
    app.page.wait_for_timeout(250)
    status = app.page.locator('[data-testid="link-status"]').inner_text()
    assert "复制失败" in status and "手动复制" in status, f"失败提示不明确：{status}"


def _export_svg(app, tmp_path, name):
    with app.page.expect_download() as dl:
        app.page.locator('[data-testid="export-svg"]').click()
    d = dl.value
    path = tmp_path / name
    d.save_as(str(path))
    raw = path.read_text(encoding="utf-8")
    assert d.suggested_filename == name, f"SVG 文件名 {d.suggested_filename} != {name}"
    assert "http" not in raw.replace("http://www.w3.org/2000/svg", ""), "导出 SVG 含外部 URL"
    assert "<script" not in raw.lower() and "<image" not in raw.lower() and "foreignObject" not in raw
    root = ET.fromstring(raw)
    assert root.tag == SVG_NS + "svg"
    assert root.get("width") == "1200" and root.get("height") == "840"
    assert root.get("viewBox") == "0 0 1200 840"
    return root, raw


def test_export_svg_race(app, tmp_path):
    """导出 SVG（日榜）：1200×840 自包含海报、数据与当前视图一致、可独立打开渲染。"""
    root, raw = _export_svg(app, tmp_path, "silver-screen-2026-race-d1.svg")
    marks = svg_marks(root)
    assert len(marks) == 8
    active = O.active_by_day(1)
    assert {m["film"] for m in marks} == {r["film_id"] for r in active}
    x0 = marks[0]["x"]
    assert all(abs(m["x"] - x0) < 0.01 for m in marks)
    bm = next(m for m in marks if m["film"] == "f1")
    for r in active[1:]:
        m = next(m for m in marks if m["film"] == r["film_id"])
        close(m["w"] / bm["w"], r["gross"] / active[0]["gross"], 0.004, f"export bar {r['film_id']}")
    texts = svg_texts(root)
    for t in ["银幕观察 SCREEN OBSERVER", "七日银幕 · 2026 春节档票房解剖", "当日票房（万元）", "0", "3,000", "6,000", "9,000"]:
        assert t in texts, f"导出 SVG 缺文本 {t}"
    for r in active:
        assert O.fmt_wan(r["gross"]) + " 万" in texts, f"导出 SVG 缺金额 {r['title']}"
    for f in O.FILMS:
        assert f["title"] in texts, f"导出 SVG 缺图例 {f['title']}"
    assert any("日榜 · 初一" in t for t in texts)
    assert any("虚构" in t for t in texts)
    assert len(svg_lines(root)) == 0, "日榜不应导出线条"
    assert root.find(".//" + SVG_NS + "title") is not None
    assert root.find(".//" + SVG_NS + "desc") is not None
    # 独立打开渲染
    ctx = app.page.context.browser.new_context(viewport={"width": 1200, "height": 840}, offline=True)
    p2 = ctx.new_page()
    errs = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.goto((tmp_path / "silver-screen-2026-race-d1.svg").as_uri())
    p2.wait_for_timeout(250)
    assert errs == [], f"导出 SVG 打开报错：{errs}"
    bbox = p2.evaluate("(() => { const b = document.querySelector('svg').getBBox(); return {w: b.width, h: b.height}; })()")
    assert bbox["w"] > 1100 and bbox["h"] > 700, f"导出 SVG 渲染尺寸异常：{bbox}"
    assert p2.evaluate("document.querySelectorAll('path[data-testid=mark]').length") == 8
    ctx.close()


def test_export_svg_all_views_and_film(app, tmp_path):
    """导出 SVG（走势/份额/价座/名次/选中影片）：标记数、线点、段宽、透明度、并列与撤档与当前态一致。"""
    # 走势 · 初四
    app.click_view("trend")
    app.click_day(4)
    root, _ = _export_svg(app, tmp_path, "silver-screen-2026-trend-d4.svg")
    marks = svg_marks(root)
    assert len(marks) == 52
    assert len([m for m in marks if m["film"] == "f5"]) == 3
    assert not any(m["film"] == "f5" and m["day"] >= 4 for m in marks)
    lines = {l["film"]: l for l in svg_lines(root)}
    assert len(lines) == 8 and lines["f5"]["points"] == 3
    assert all(lines[f"f{i}"]["points"] == 7 for i in range(1, 9) if i != 5)
    texts = svg_texts(root)
    for t in ["初一", "初二", "初三", "初四", "初五", "初六", "初七", "当日票房（万元）"]:
        assert t in texts, f"走势导出缺 {t}"
    assert any("走势 · 初四" in t for t in texts)
    # 份额 · 初五
    app.click_view("share")
    app.click_day(5)
    root, _ = _export_svg(app, tmp_path, "silver-screen-2026-share-d5.svg")
    marks = svg_marks(root)
    assert len(marks) == 52
    P = None
    for d in range(1, 8):
        segs = [m for m in marks if m["day"] == d]
        assert len(segs) == (8 if d <= 3 else 7)
        segs.sort(key=lambda m: m["x"])
        for i in range(len(segs) - 1):
            close(segs[i]["x"] + segs[i]["w"], segs[i + 1]["x"], 0.25, f"export share d{d} 不连续")
        total = sum(m["w"] for m in segs)
        if P is None:
            P = total
        close(total, P, 0.25)
    texts = svg_texts(root)
    assert texts.count("11.3%") == 2, "初五并列份额 11.3% 应出现两次"
    for t in ["0%", "25%", "50%", "75%", "100%", "当日票房份额（%）"]:
        assert t in texts, f"份额导出缺 {t}"
    # 价座 · 初一
    app.click_view("value")
    app.click_day(1)
    root, _ = _export_svg(app, tmp_path, "silver-screen-2026-value-d1.svg")
    marks = svg_marks(root)
    assert len(marks) == 52
    for m in marks:
        if m["day"] == 1:
            close(m["opacity"], 1.0, 0.01)
        else:
            close(m["opacity"], 0.24, 0.01)
    texts = svg_texts(root)
    for t in ["加权均价 45.5 元", "加权上座率 30.4%", "低价高座", "高价高座", "低价低座", "高价低座", "上座率（%）", "平均票价（元）"]:
        assert t in texts, f"价座导出缺 {t}"
    # 名次 · 初五
    app.click_view("bump")
    app.click_day(5)
    root, _ = _export_svg(app, tmp_path, "silver-screen-2026-bump-d5.svg")
    marks = svg_marks(root)
    assert len(marks) == 52
    f3 = next(m for m in marks if m["film"] == "f3" and m["day"] == 5)
    f7 = next(m for m in marks if m["film"] == "f7" and m["day"] == 5)
    close(f3["y"], f7["y"], 0.05, "导出名次并列应同 y")
    assert len([m for m in marks if m["film"] == "f5"]) == 3
    lines = {l["film"]: l for l in svg_lines(root)}
    assert lines["f5"]["points"] == 3
    texts = svg_texts(root)
    for t in ["当日名次（1 = 冠军）", "《雾港》初三后撤档", "1", "8"]:
        assert t in texts, f"名次导出缺 {t}"
    # 选中影片 · 走势 · 初一
    app.click_view("trend")
    app.click_day(1)
    app.click_legend("f2")
    root, _ = _export_svg(app, tmp_path, "silver-screen-2026-trend-d1.svg")
    marks = svg_marks(root)
    assert len(marks) == 52
    for m in marks:
        if m["film"] == "f2":
            assert m["stroke"] == "#ffffff", "选中影片应描白边"
        else:
            assert m["stroke"] in (None, "none")
    lines = {l["film"]: l for l in svg_lines(root)}
    assert lines["f2"]["width"] == 3.2 and lines["f1"]["width"] == 2.2
    texts = svg_texts(root)
    assert any("走势 · 初一" in t for t in texts)


def test_export_csv_exact(app, tmp_path):
    """导出 CSV：BOM + CRLF + 全字段引号；56 行 × 13 列逐格等于 oracle；与视图/日期无关。"""
    with app.page.expect_download() as dl:
        app.page.locator('[data-testid="export-csv"]').click()
    d = dl.value
    assert d.suggested_filename == "silver-screen-2026-box-office.csv"
    p1 = tmp_path / "a.csv"
    d.save_as(str(p1))
    raw = p1.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf"), "CSV 应以 UTF-8 BOM 开头"
    assert raw.count(b"\r\n") == 57, f"CRLF 行数 {raw.count(b'\r\n')} 应为 57（表头+56）"
    assert raw.replace(b"\r\n", b"").count(b"\n") == 0, "不应有裸 LF"
    text = raw.decode("utf-8-sig")
    lines = text.split("\r\n")
    assert lines[-1] == ""
    assert len(lines) == 58
    for ln in lines[:57]:
        assert ln.startswith('"') and ln.endswith('"'), f"字段未全引号：{ln[:40]}"
        assert ln.count('","') == 12, f"列数异常：{ln[:60]}"
    parsed = list(csv.reader(io.StringIO(text)))
    assert parsed[0] == O.CSV_COLS
    assert len(parsed) == 57
    assert parsed[1:] == O.csv_rows(), "CSV 逐格与 oracle 不一致"
    # 撤档行：名次/均价留空
    last = parsed[-1]
    assert last[0] == "雾港" and last[11] == "" and last[8] == "" and last[9] == "0.0"
    # 切到别的视图/日期后导出：数据仍是完整 56 行且逐字节一致
    app.click_view("bump")
    app.click_day(5)
    with app.page.expect_download() as dl2:
        app.page.locator('[data-testid="export-csv"]').click()
    p2 = tmp_path / "b.csv"
    dl2.value.save_as(str(p2))
    assert p2.read_bytes() == raw, "CSV 不应随视图/日期变化"


def test_data_table_matches_oracle(app):
    """数据表：可展开/收起、13 列、56 行、逐格等于 oracle、撤档显示「撤档」「—」、表内局部横滚。"""
    assert app.table()["hidden"] is True
    assert app.table()["expanded"] == "false"
    assert app.page.locator('[data-testid="table-toggle"]').inner_text().strip() == "展开数据表"
    app.page.locator('[data-testid="table-toggle"]').click()
    app.page.wait_for_timeout(150)
    t = app.table()
    assert t["hidden"] is False and t["expanded"] == "true"
    assert app.page.locator('[data-testid="table-toggle"]').inner_text().strip() == "收起数据表"
    assert t["headers"] == ["日期", "星期", "名次", "影片", "类型", "评分", "当日票房(万元)", "份额(%)",
                            "排片场次", "观影人次", "平均票价(元)", "上座率(%)", "累计票房(万元)"]
    assert t["rowCount"] == 56 and len(t["rows"]) == 56
    assert t["rows"] == O.table_rows(), "数据表逐格与 oracle 不一致"
    assert t["rows"][-1][2] == "撤档" and t["rows"][-1][10] == "—"
    assert any("《雾港》" not in r[3] and r[3] == "雾港" and r[2] == "撤档" for r in t["rows"])
    # 表内局部横滚，不撑破页面
    sw = app.page.evaluate("(() => { const w = document.querySelector('[data-testid=data-table-wrap]'); return {tw: w.scrollWidth, cw: w.clientWidth, sw: document.documentElement.scrollWidth, iw: window.innerWidth}; })()")
    assert sw["sw"] == sw["iw"], "数据表不应造成整页横向溢出"
    app.page.locator('[data-testid="table-toggle"]').click()
    app.page.wait_for_timeout(120)
    assert app.table()["hidden"] is True and app.table()["expanded"] == "false"


def test_insights_match_oracle_all_views(clock_app):
    """五种视图 × 五个日期的「本期看点」：关键数字/片名/并列/撤档均来自 oracle。"""
    app = clock_app
    subs = {"race": "当日票房排名", "trend": "七日票房曲线", "share": "当日票房份额", "value": "均价 × 上座率", "bump": "每日名次变化"}
    for view in VIEWS:
        app.click_view(view, wait=False)
        app.run(700)
        for day in [1, 3, 4, 5, 7]:
            app.click_day(day, wait=False)
            app.run(700)
            st = app.state()
            d = O.DAYS[day - 1]
            assert st["view"] == view and st["day"] == day
            assert st["title"] == f"{VIEW_LABELS[view]} · {d['label']}（{d['short']}）"
            assert st["subtitle"] == subs[view]
            assert st["eyebrow"] == f"视图 {VIEWS.index(view) + 1} / 5"
            insight = st["insight"]
            assert insight.endswith("。") and len(insight) >= 24
            for token in O.insight_expectations(day, view):
                assert token in insight, f"[{view} · {d['label']}] 看点缺 {token}：{insight}"
            assert f"当前：{VIEW_LABELS[view]} · {d['label']}（{d['short']}）" in st["live"]
            assert insight in st["chartDesc"]
            assert app.state()["animating"] == "false"


def test_film_detail_all_films(clock_app):
    """影片档案：默认冠军；逐片选中后累计/名次/最高单日/均价与上座率区间/开画天数/导演正确；撤档注明。"""
    app = clock_app
    d = app.film_detail()
    assert d["film"] == "f1" and d["chip"] == "档期冠军"
    for token in ["长夜将明", "剧情", "8.9 分", "一桩旧案", "46,090.0 万元", "第 1 名", "初一 8,420.0 万元", "51.0–53.0 元", "35.0–40.0%", "7 天", "导演：沈知远"]:
        assert token in d["text"], f"默认档案缺 {token}"
    for fid in O.legend_order():
        app.click_legend(fid, wait=False)
        app.run(350)
        s = O.film_summary(fid)
        d = app.film_detail()
        assert d["film"] == fid and d["chip"] == "已选中"
        tokens = [s["film"]["title"], f"{s['cum']:,.1f} 万元", f"第 {s['cum_rank']} 名",
                  f"{s['best_label']} {s['best_gross']:,.1f} 万元",
                  f"{s['price_min']:.1f}–{s['price_max']:.1f} 元",
                  f"{s['occ_min']:.1f}–{s['occ_max']:.1f}%",
                  f"{s['active_days']} 天", f"导演：{s['film']['director']}"]
        if s["withdrawn"]:
            tokens += ["初三后撤档", "（初三后撤档）"]
        for token in tokens:
            assert token in d["text"], f"{fid} 档案缺 {token}：{d['text']}"
        assert app.legend()[O.legend_order().index(fid)]["pressed"] is True
    app.page.keyboard.press("Escape")
    app.run(350)
    assert app.state()["film"] == ""
    d = app.film_detail()
    assert d["film"] == "f1" and d["chip"] == "档期冠军"


def test_mobile_layout_and_touch(mobile_app):
    """手机 390×844：无整页横滚、紧凑图表、触控可切视图/日期/图例、数据表局部横滚、标记不出界。"""
    app = mobile_app
    st = app.state()
    assert st["innerW"] == 390 and st["scrollW"] == 390, "手机端不得整页横向溢出"
    assert st["svgW"] == st["wrapW"] and 300 <= st["wrapW"] <= 360, f"手机图表宽 {st['wrapW']}"
    assert st["svgH"] == 380, "紧凑布局高度应为 380"
    assert st["title"] == "日榜 · 初一（2/17）" and len(_visible(app)) == 8
    # 视图 tab 与日期按钮都在视口内、触控尺寸足够
    rects = app.page.evaluate(
        """() => ({
          tabs: [...document.querySelectorAll('[data-testid=view-tab]')].map(e => { const b = e.getBoundingClientRect(); return {w: b.width, h: b.height, right: b.right}; }),
          days: [...document.querySelectorAll('[data-testid=day-btn]')].map(e => { const b = e.getBoundingClientRect(); return {w: b.width, h: b.height, right: b.right}; }),
          wrap: (() => { const b = document.querySelector('[data-testid=chart-wrap]').getBoundingClientRect(); return {x: b.x, right: b.right, w: b.width}; })(),
          tickFs: (() => { const t = document.querySelector('[data-testid=static-race] text'); return t ? parseFloat(getComputedStyle(t).fontSize) : 0; })(),
        })"""
    )
    assert len(rects["tabs"]) == 5 and all(t["right"] <= 390.5 and t["h"] >= 34 for t in rects["tabs"])
    assert len(rects["days"]) == 7 and all(d["right"] <= 390.5 and d["w"] >= 38 and d["h"] >= 38 for d in rects["days"])
    assert rects["wrap"]["x"] >= 0 and rects["wrap"]["right"] <= 390.5
    assert rects["tickFs"] >= 9.5, f"手机刻度字号过小：{rects['tickFs']}"
    # 触控：切到初五 → 7 条 + 撤档占位；点图例选片；切价座
    app.click_day(5)
    assert app.state()["day"] == 5 and len(_visible(app)) == 7
    _assert_race(app, 5)
    app.click_legend("f2")
    assert app.state()["film"] == "f2" and app.film_detail()["film"] == "f2"
    app.click_view("value")
    st = app.state()
    assert st["view"] == "value" and st["svgW"] == st["wrapW"]
    assert len(_visible(app)) == 52
    for m in _visible(app):
        assert m["x"] >= -0.6 and m["x"] + m["w"] <= st["svgW"] + 0.6, f"标记横向出界 {m['key']}"
        assert m["y"] >= -0.6 and m["y"] + m["h"] <= st["svgH"] + 0.6, f"标记纵向出界 {m['key']}"
    # 数据表：局部横滚、页面不溢出
    app.page.locator('[data-testid="table-toggle"]').click()
    app.page.wait_for_timeout(150)
    tbl = app.page.evaluate(
        """() => { const w = document.querySelector('[data-testid=data-table-wrap]'); return {
          tw: w.scrollWidth, cw: w.clientWidth, sw: document.documentElement.scrollWidth, iw: window.innerWidth,
          rows: document.querySelectorAll('[data-testid=data-table] tbody tr').length }; }"""
    )
    assert tbl["rows"] == 56
    assert tbl["tw"] > tbl["cw"] + 100, "手机端数据表应在卡片内局部横滚"
    assert tbl["sw"] == tbl["iw"] == 390, "展开数据表后仍不得整页横滚"


def test_desktop_viewport_layout(app):
    """桌面 1440×960：首屏含完整图表/控件/图例、六 KPI 一行、双栏不重叠、无横向溢出。"""
    st = app.state()
    assert st["innerW"] == 1440 and st["scrollW"] == 1440
    assert 900 <= st["wrapW"] <= 1000 and st["svgW"] == st["wrapW"] and st["svgH"] == 440
    m = app.page.evaluate(
        """() => {
          const r = (s) => { const b = document.querySelector(s).getBoundingClientRect(); return {x: b.x, y: b.y, w: b.width, h: b.height, right: b.right, bottom: b.bottom}; };
          const kpis = [...document.querySelectorAll('.kpi')].map(e => { const b = e.getBoundingClientRect(); return {top: b.top, w: b.width}; });
          const kv = [...document.querySelectorAll('.kpi-value')].map(e => ({sw: e.scrollWidth, cw: e.clientWidth}));
          const tabs = [...document.querySelectorAll('[data-testid=view-tab]')].map(e => { const b = e.getBoundingClientRect(); return {w: b.width, h: b.height}; });
          const days = [...document.querySelectorAll('[data-testid=day-btn]')].map(e => { const b = e.getBoundingClientRect(); return {w: b.width, h: b.height}; });
          return {legend: r('[data-testid=legend]'), panel: r('.chart-panel'), side: r('.side'), kpis, kv, tabs, days,
                  title: r('[data-testid=chart-title]'), controls: r('.controls')};
        }"""
    )
    assert len(m["kpis"]) == 6 and len({round(k["top"], 1) for k in m["kpis"]}) == 1, "六张 KPI 应同一行"
    assert all(k["w"] >= 180 for k in m["kpis"])
    assert all(k["sw"] <= k["cw"] + 1 for k in m["kv"]), "KPI 数字被截断"
    assert m["panel"]["right"] <= m["side"]["x"] + 0.5, "图表与侧栏重叠"
    assert m["legend"]["bottom"] <= 960.5, f"首屏应包含图例（bottom={m['legend']['bottom']:.1f}）"
    assert m["title"]["bottom"] <= 960 and m["controls"]["bottom"] <= 960
    assert all(t["h"] >= 32 for t in m["tabs"]) and all(d["w"] >= 40 and d["h"] >= 40 for d in m["days"])
    # 五视图都在首屏内可切换
    for v in VIEWS:
        app.click_view(v)
        assert app.state()["view"] == v


def test_accessibility_contract(app):
    """无障碍：跳过链接、tablist/radiogroup 语义与 roving tabindex、aria-live、焦点可见、表格语义。"""
    a = app.page.evaluate(
        """() => {
          const q = (s) => document.querySelector(s);
          const skip = q('a.skip');
          return {
            skipHref: skip.getAttribute('href'), skipText: skip.textContent.trim(), mainId: q('main').id,
            svgRole: q('#chart').getAttribute('role'), svgLabelled: q('#chart').getAttribute('aria-labelledby'),
            desc: q('#chart-desc').textContent,
            tabsRole: q('[data-testid=view-tabs]').getAttribute('role'), tabControls: q('[data-testid=view-tab]').getAttribute('aria-controls'),
            dayRole: q('[data-testid=day-group]').getAttribute('role'), dayLabel: q('[data-testid=day-group]').getAttribute('aria-label'),
            legendRole: q('[data-testid=legend]').getAttribute('role'),
            liveRole: q('[data-testid=live-status]').getAttribute('role'), liveAria: q('[data-testid=live-status]').getAttribute('aria-live'),
            statusRole: q('[data-testid=link-status]').getAttribute('role'), statusAria: q('[data-testid=link-status]').getAttribute('aria-live'),
            toggleExpanded: q('[data-testid=table-toggle]').getAttribute('aria-expanded'), toggleControls: q('[data-testid=table-toggle]').getAttribute('aria-controls'),
            caption: q('[data-testid=data-table] caption') ? q('[data-testid=data-table] caption').textContent : '',
            thScope: [...document.querySelectorAll('[data-testid=data-table] thead th')].every(th => th.getAttribute('scope') === 'col'),
            playPressed: q('[data-testid=play-toggle]').getAttribute('aria-pressed'),
            legendPressed: [...document.querySelectorAll('[data-testid=legend-item]')].every(e => e.hasAttribute('aria-pressed')),
          };
        }"""
    )
    assert a["skipHref"] == "#main" and a["skipText"] and a["mainId"] == "main"
    assert a["svgRole"] == "img" and "chart-heading" in a["svgLabelled"] and "chart-desc" in a["svgLabelled"]
    assert len(a["desc"]) > 20
    assert a["tabsRole"] == "tablist" and a["tabControls"] == "chart"
    assert a["dayRole"] == "radiogroup" and a["dayLabel"] == "选择日期"
    assert a["legendRole"] == "group"
    assert a["liveRole"] == "status" and a["liveAria"] == "polite"
    assert a["statusRole"] == "status" and a["statusAria"] == "polite"
    assert a["toggleExpanded"] == "false" and a["toggleControls"] == "data-table-wrap"
    assert "2026 春节档" in a["caption"] and a["thScope"] is True
    assert a["playPressed"] == "false" and a["legendPressed"] is True
    # CSS：焦点可见与减少动态
    css = file_text("reference/styles.css")
    assert ":focus-visible" in css and "prefers-reduced-motion" in css
    # 键盘 Tab：跳过链接 → 当前 tab；焦点可见（outline 实线 2px）
    app.page.keyboard.press("Tab")
    assert app.page.evaluate("document.activeElement.className").find("skip") >= 0
    app.page.keyboard.press("Tab")
    assert app.page.evaluate("document.activeElement.dataset.view") == "race"
    outline = app.page.evaluate("(() => { const s = getComputedStyle(document.activeElement); return s.outlineStyle + '|' + s.outlineWidth; })()")
    assert outline.startswith("solid|2"), f"焦点可见样式缺失：{outline}"
    # 键盘切视图后 live 区更新
    app.page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert "走势" in app.state()["live"] and "初一" in app.state()["live"]
    app.click_day(5)
    assert "初五" in app.state()["live"] and "走势" in app.state()["live"]
    assert app.state()["live"].startswith("当前：走势")


def test_resize_relayout(app):
    """尺寸变化：1440→900→390→1440 保持状态、瞬时重排、无重复标记、无整页溢出。"""
    app.click_view("trend")
    app.click_day(3)
    app.click_legend("f2")
    st = app.state()
    assert (st["view"], st["day"], st["film"]) == ("trend", 3, "f2")
    close(app.mark("f1-d1")["x"], 62 - 4.5, 0.6, "桌面非选中日点 x")
    assert len(app.marks()) == 56
    # 900：单栏但仍是桌面布局
    app.page.set_viewport_size({"width": 900, "height": 800})
    app.page.wait_for_timeout(450)
    st = app.state()
    assert st["scrollW"] == 900 and st["svgW"] == st["wrapW"]
    assert (st["view"], st["day"], st["film"]) == ("trend", 3, "f2"), "resize 不应丢状态"
    assert st["animating"] == "false"
    close(app.mark("f1-d1")["x"], 62 - 4.5, 0.6, "900 宽桌面布局 x")
    # 390：紧凑布局
    app.page.set_viewport_size({"width": 390, "height": 844})
    app.page.wait_for_timeout(450)
    st = app.state()
    assert st["scrollW"] == 390 and st["svgW"] == st["wrapW"] and st["svgH"] == 380
    assert (st["view"], st["day"], st["film"]) == ("trend", 3, "f2")
    close(app.mark("f1-d1")["x"], 44 - 3.5, 0.6, "390 紧凑布局 x")
    assert len(app.marks()) == 56
    # 回到 1440
    app.page.set_viewport_size({"width": 1440, "height": 960})
    app.page.wait_for_timeout(450)
    st = app.state()
    assert st["scrollW"] == 1440 and st["svgH"] == 440
    assert (st["view"], st["day"], st["film"]) == ("trend", 3, "f2")
    close(app.mark("f1-d1")["x"], 62 - 4.5, 0.6, "恢复桌面布局 x")
    _assert_trend(app, 3)
    assert len(app.marks()) == 56 and app.state()["hash"] == "#view=trend&day=3&film=f2"


def test_selected_film_highlight_all_views(clock_app):
    """选中影片：五视图描白边、线加粗、价座非选中日也满透明；取消后恢复。"""
    app = clock_app
    app.click_legend("f2", wait=False)
    app.run(350)
    for view in VIEWS:
        app.click_view(view, wait=False)
        app.run(700)
        for m in _visible(app):
            if m["film"] == "f2":
                assert m["selected"] and m["stroke"] == "#ffffff", f"{view} 选中影片应描白边：{m['key']}"
            else:
                assert not m["selected"] and m["stroke"] == "none", f"{view} 其他影片不应描边：{m['key']}"
        if view in ("trend", "bump"):
            assert app.line("f2")["width"] == 3.2 and app.line("f1")["width"] == 2.2
        if view == "value":
            for m in _visible(app):
                if m["film"] == "f2":
                    close(m["opacity"], 1.0, 0.01, "选中影片非选中日也应满透明")
                elif m["day"] == 1:
                    close(m["opacity"], 1.0, 0.01)
                else:
                    close(m["opacity"], 0.24, 0.01)
    # 取消选中
    app.click_view("trend", wait=False)
    app.run(700)
    app.page.keyboard.press("Escape")
    app.run(350)
    assert app.state()["film"] == ""
    assert app.line("f2")["width"] == 2.2 and app.line("f1")["width"] == 2.2
    for m in _visible(app):
        assert not m["selected"] and m["stroke"] == "none"
    assert app.legend()[1]["pressed"] is False


def test_transition_all_pairs(clock_app):
    """任意视图两两切换（20 组）：最终几何/可见数/线/带/静态层均落到目标视图。"""
    app = clock_app
    checkers = {"race": _assert_race, "trend": _assert_trend, "share": _assert_share, "value": _assert_value, "bump": _assert_bump}
    pairs = 0
    for a in VIEWS:
        for b in VIEWS:
            if a == b:
                continue
            app.click_view(a, wait=False)
            app.run(700)
            app.click_view(b, wait=False)
            app.run(700)
            st = app.state()
            assert st["view"] == b and st["animating"] == "false", f"{a}->{b} 未收束"
            assert len(app.marks()) == 56, f"{a}->{b} 标记数异常"
            checkers[b](app, 1)
            pairs += 1
    assert pairs == 20


def test_race_day_transition_midframe(clock_app):
    """日榜换日：条形长度/行位连续重排、撤档条淡出与占位淡入、并列与标签在收束后正确。"""
    app = clock_app
    start = app.mark("f8-d1")
    f5_start = app.mark("f5-d1")
    ghost0 = app.ghost()
    assert f5_start["opacity"] == 1 and not ghost0["visible"]
    app.click_day(5, wait=False)
    assert app.state()["animating"] == "true"
    app.run(250)
    mid = app.mark("f8-d1")
    f5_mid = app.mark("f5-d1")
    ghost_mid = app.ghost()
    assert app.state()["animating"] == "true"
    app.run(500)
    end = app.mark("f8-d1")
    assert app.state()["animating"] == "false"
    # f8：初一第 8 行 → 初五第 7 行（上移）；票房 1,840.0 → 1,480.0（变短）
    assert end["y"] < mid["y"] < start["y"], f"f8 行位应连续上移：{start['y']} → {mid['y']} → {end['y']}"
    assert end["w"] < mid["w"] < start["w"], f"f8 条长应连续变短：{start['w']} → {mid['w']} → {end['w']}"
    # 撤档：f5 条淡出、占位淡入
    assert 0.05 < f5_mid["opacity"] < 0.95, f"f5 中帧透明度 {f5_mid['opacity']}"
    assert 0.05 < ghost_mid["opacity"] < 0.95, f"占位中帧透明度 {ghost_mid['opacity']}"
    assert f5_start["opacity"] == 1 and app.mark("f5-d1")["opacity"] == 0
    assert ghost0["opacity"] == 0 and app.ghost()["opacity"] == 1 and app.ghost()["visible"]
    # 收束后：并列第 5、f8 第 7、雾港占位
    _assert_race(app, 5)
    labels = {l["film"]: l for l in app.race_labels()}
    assert labels["f3"]["rank"] == "5" and labels["f7"]["rank"] == "5" and labels["f8"]["rank"] == "7"
    assert labels["f5"]["rank"] == "" and labels["f5"]["value"] == ""
    assert "并列第 5" in app.state()["insight"] and "撤档" in app.state()["insight"]


# === PART4 ===


