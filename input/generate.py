#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""银幕观察 · 2026 春节档七日 — 输入数据生成器（确定性、无外部依赖）。

用法：
  python input/generate.py            # 重建 input/data/* 与 reference/data.js
  python input/generate.py --check    # 只校验现有文件与生成器一致（不写盘）
  python input/generate.py --print    # 打印派生口径与关键读数（设计/复核用）

数据全部为虚构：8 部影片 × 7 天（2026-02-17 初一 至 2026-02-23 初七）。
原始字段只有 票房（万元，1 位小数）、排片场次、观影人次；平均票价、上座率、
当日份额、当日名次、累计票房均由口径推导（见 input/README.md 与 brief.md §4）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "input" / "data"
REF = ROOT / "reference"

SEED_NOTE = "固定常量表（非随机）；本文件即唯一数据源"

DAYS = [
    {"day": 1, "label": "初一", "date": "2026-02-17", "weekday": "周二", "short": "2/17"},
    {"day": 2, "label": "初二", "date": "2026-02-18", "weekday": "周三", "short": "2/18"},
    {"day": 3, "label": "初三", "date": "2026-02-19", "weekday": "周四", "short": "2/19"},
    {"day": 4, "label": "初四", "date": "2026-02-20", "weekday": "周五", "short": "2/20"},
    {"day": 5, "label": "初五", "date": "2026-02-21", "weekday": "周六", "short": "2/21"},
    {"day": 6, "label": "初六", "date": "2026-02-22", "weekday": "周日", "short": "2/22"},
    {"day": 7, "label": "初七", "date": "2026-02-23", "weekday": "周一", "short": "2/23"},
]

FILMS = [
    {"id": "f1", "title": "长夜将明", "genre": "剧情", "rating": 8.9, "director": "沈知远",
     "tagline": "一桩旧案，在除夕夜重新开口。", "note": ""},
    {"id": "f2", "title": "山海之间", "genre": "动画", "rating": 8.6, "director": "陆青禾",
     "tagline": "少年与神兽，翻过九座山。", "note": ""},
    {"id": "f3", "title": "第七封信", "genre": "爱情", "rating": 7.8, "director": "顾南舟",
     "tagline": "寄不出的七封信，写给同一个人。", "note": ""},
    {"id": "f4", "title": "铁轨上的风", "genre": "动作", "rating": 7.5, "director": "白砚",
     "tagline": "一列失控的货运列车，和一群追风的人。", "note": ""},
    {"id": "f5", "title": "雾港", "genre": "悬疑", "rating": 7.2, "director": "江渡",
     "tagline": "雾散之前，没有人知道港口藏着什么。", "note": "初三后撤档"},
    {"id": "f6", "title": "小满的春天", "genre": "家庭", "rating": 8.1, "director": "苏禾",
     "tagline": "小满和一只会说话的蜗牛，等一场春雨。", "note": ""},
    {"id": "f7", "title": "霓虹之下", "genre": "喜剧", "rating": 7.9, "director": "罗一鸣",
     "tagline": "加班到凌晨三点，生活突然开始讲笑话。", "note": ""},
    {"id": "f8", "title": "雪落无声", "genre": "文艺", "rating": 8.4, "director": "叶秋白",
     "tagline": "一场雪，覆盖了小镇所有的秘密。", "note": ""},
]

# 当日票房（万元，1 位小数）：8 部影片 × 7 天；《雾港》初四起撤档，记为 0。
GROSS = {
    "f1": [8420.0, 7650.0, 6980.0, 5860.0, 6480.0, 5920.0, 4780.0],
    "f2": [6880.0, 6420.0, 5960.0, 5240.0, 5760.0, 5380.0, 4360.0],
    "f3": [4260.0, 3980.0, 3560.0, 3020.0, 3240.0, 3080.0, 2540.0],
    "f4": [5120.0, 4680.0, 4210.0, 3480.0, 3760.0, 3540.0, 2960.0],
    "f5": [2860.0, 2140.0, 1280.0, 0.0, 0.0, 0.0, 0.0],
    "f6": [5640.0, 5280.0, 4820.0, 4260.0, 4680.0, 4420.0, 3680.0],
    "f7": [3480.0, 3220.0, 2860.0, 2480.0, 3240.0, 2540.0, 2540.0],
    "f8": [1840.0, 1720.0, 1560.0, 1360.0, 1480.0, 1400.0, 1240.0],
}

# 设计用的目标均价（元，1 位小数）与目标上座率（%，1 位小数）。
# 实际存储的是整数「观影人次」「排片场次」，均价/上座率由原始字段反推（见 derive）。
PRICE_TARGET = {
    "f1": [53.0, 52.0, 52.0, 51.0, 53.0, 52.0, 51.0],
    "f2": [47.0, 46.0, 46.0, 45.0, 47.0, 46.0, 45.0],
    "f3": [45.0, 44.0, 44.0, 43.0, 45.0, 44.0, 43.0],
    "f4": [49.0, 48.0, 48.0, 47.0, 49.0, 48.0, 47.0],
    "f5": [43.0, 42.0, 42.0, 0.0, 0.0, 0.0, 0.0],
    "f6": [41.0, 40.0, 40.0, 39.0, 41.0, 40.0, 39.0],
    "f7": [46.0, 45.0, 45.0, 44.0, 46.0, 45.0, 44.0],
    "f8": [39.0, 38.0, 38.0, 37.0, 39.0, 38.0, 37.0],
}

OCC_TARGET = {
    "f1": [40.0, 39.0, 38.0, 36.0, 39.0, 38.0, 35.0],
    "f2": [41.0, 40.0, 39.0, 37.0, 40.0, 39.0, 36.0],
    "f3": [30.0, 29.0, 28.0, 26.0, 29.0, 28.0, 25.0],
    "f4": [33.0, 32.0, 31.0, 29.0, 32.0, 31.0, 28.0],
    "f5": [22.0, 20.0, 18.0, 0.0, 0.0, 0.0, 0.0],
    "f6": [35.0, 34.0, 33.0, 31.0, 34.0, 33.0, 30.0],
    "f7": [26.0, 25.0, 24.0, 22.0, 32.0, 27.0, 21.0],
    "f8": [19.0, 18.0, 17.0, 15.0, 18.0, 17.0, 14.0],
}

SEATS_PER_SCREEN = 100
WITHDRAWN_AFTER_DAY = {"f5": 3}


def half_up(x: float) -> int:
    """非负半入取整（避免 Python 银行家舍入）。"""
    return int(x + 0.5)


def build_rows() -> list[dict]:
    rows: list[dict] = []
    for d in DAYS:
        for film in FILMS:
            fid, day = film["id"], d["day"]
            gross = GROSS[fid][day - 1]
            if gross <= 0:
                audience, screenings = 0, 0
            else:
                audience = half_up(gross * 10000 / PRICE_TARGET[fid][day - 1])
                screenings = half_up(audience / OCC_TARGET[fid][day - 1])
            rows.append({
                "film_id": fid,
                "day": day,
                "gross_wan": round(gross, 1),
                "screenings": screenings,
                "audience": audience,
            })
    return rows


def derive(rows: list[dict]) -> list[dict]:
    """与 brief.md §4 一致的口径；供 --print 与自检使用（不写盘）。"""
    films = {f["id"]: f for f in FILMS}
    out = []
    cum = {f["id"]: 0.0 for f in FILMS}
    for day in range(1, len(DAYS) + 1):
        day_rows = [r for r in rows if r["day"] == day]
        total = round(sum(r["gross_wan"] for r in day_rows), 1)
        # 名次：当日票房 > 0 的影片降序，同票房并列、后续跳号；撤档/未开画不参与。
        active = sorted([r for r in day_rows if r["gross_wan"] > 0],
                        key=lambda r: (-r["gross_wan"], r["film_id"]))
        rank = {}
        prev_gross = None
        prev_rank = 0
        for i, r in enumerate(active):
            if prev_gross is not None and r["gross_wan"] == prev_gross:
                rank[r["film_id"]] = prev_rank
            else:
                rank[r["film_id"]] = i + 1
                prev_gross = r["gross_wan"]
                prev_rank = i + 1
        # 份额：最大余数法保留 1 位小数，合计恰为 100.0。
        units = {}
        exact = {}
        for r in day_rows:
            if total > 0:
                exact[r["film_id"]] = r["gross_wan"] / total * 1000.0
                units[r["film_id"]] = int(exact[r["film_id"]])
            else:
                exact[r["film_id"]] = 0.0
                units[r["film_id"]] = 0
        remain = 1000 - sum(units.values())
        order = sorted([r for r in day_rows if r["gross_wan"] > 0],
                       key=lambda r: (-(exact[r["film_id"]] - units[r["film_id"]]), -r["gross_wan"], r["film_id"]))
        for r in order[:remain]:
            units[r["film_id"]] += 1
        for r in day_rows:
            fid = r["film_id"]
            cum[fid] = round(cum[fid] + r["gross_wan"], 1)
            if r["gross_wan"] > 0:
                price = round(r["gross_wan"] * 10000 / r["audience"], 1)
                occ = round(r["audience"] / r["screenings"], 1)
            else:
                price = None
                occ = 0.0
            out.append({
                **r,
                "title": films[fid]["title"],
                "price": price,
                "occupancy": occ,
                "share": round(units[fid] / 10.0, 1),
                "rank": rank.get(fid),
                "cum_wan": cum[fid],
            })
    return out


def build_meta() -> dict:
    return {
        "story": "七日银幕 · 2026 春节档票房解剖",
        "publisher": "银幕观察 SCREEN OBSERVER（虚构）",
        "festival": "2026 春节档",
        "range": "2026-02-17（初一）至 2026-02-23（初七）",
        "unit": "万元",
        "seats_per_screen": SEATS_PER_SCREEN,
        "days": DAYS,
        "note": "全部影片、主创、票房与场次均为虚构合成，仅用于出题与评测；不含任何真实票房或个人信息。",
        "seed_note": SEED_NOTE,
    }


def csv_text(rows: list[dict]) -> str:
    lines = ["film_id,day,gross_wan,screenings,audience"]
    for r in rows:
        lines.append(f"{r['film_id']},{r['day']},{r['gross_wan']:.1f},{r['screenings']},{r['audience']}")
    return "\n".join(lines) + "\n"


def data_js_text(films: list[dict], meta: dict, rows: list[dict]) -> str:
    payload = {
        "meta": meta,
        "films": films,
        "rows": rows,
    }
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    return (
        "// 由 input/generate.py 生成；请勿手改。\n"
        "// 原始字段：film_id / day / gross_wan（万元）/ screenings / audience；\n"
        "// 平均票价、上座率、当日份额、名次、累计票房由 reference/engine.js 按 brief.md §4 推导。\n"
        "window.STORY_DATA = " + body + ";\n"
    )


def write_all() -> dict[str, str]:
    rows = build_rows()
    meta = build_meta()
    files = {
        "input/data/films.json": json.dumps({"films": FILMS}, ensure_ascii=False, indent=2) + "\n",
        "input/data/meta.json": json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        "input/data/box-office.csv": csv_text(rows),
        "reference/data.js": data_js_text(FILMS, meta, rows),
    }
    for rel, text in files.items():
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
    return files


def check_all() -> tuple[bool, list[str]]:
    rows = build_rows()
    meta = build_meta()
    expect = {
        "input/data/films.json": json.dumps({"films": FILMS}, ensure_ascii=False, indent=2) + "\n",
        "input/data/meta.json": json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        "input/data/box-office.csv": csv_text(rows),
        "reference/data.js": data_js_text(FILMS, meta, rows),
    }
    bad = []
    for rel, text in expect.items():
        p = ROOT / rel
        if not p.exists():
            bad.append(f"缺文件 {rel}")
            continue
        if p.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            bad.append(f"内容不一致 {rel}")
    return (not bad), bad


def sanity(rows: list[dict]) -> list[str]:
    """自检：关键边界（并列、撤档、份额合计）必须成立。"""
    problems = []
    derived = derive(rows)
    for day in range(1, len(DAYS) + 1):
        day_rows = [r for r in derived if r["day"] == day]
        shares = sum(r["share"] for r in day_rows)
        if abs(shares - 100.0) > 1e-9:
            problems.append(f"day {day} 份额合计 {shares} != 100.0")
    for day, fid in [(5, "f3"), (5, "f7"), (7, "f3"), (7, "f7")]:
        r = next(x for x in derived if x["day"] == day and x["film_id"] == fid)
        if r["rank"] != 5:
            problems.append(f"day {day} {fid} 期望并列第 5，实际 {r['rank']}")
    for r in derived:
        if r["film_id"] == "f5" and r["day"] >= 4:
            if r["gross_wan"] != 0 or r["rank"] is not None or r["share"] != 0.0:
                problems.append(f"撤档行异常 {r}")
    occ5 = {r["film_id"]: r["occupancy"] for r in derived if r["day"] == 5}
    if occ5["f4"] != occ5["f7"]:
        problems.append(f"初五上座率未并列：f4={occ5['f4']} f7={occ5['f7']}")
    return problems


def print_summary(rows: list[dict]) -> None:
    derived = derive(rows)
    print("day | total | ranks (film:gross:rank) | shares sum")
    for day in range(1, len(DAYS) + 1):
        day_rows = [r for r in derived if r["day"] == day]
        total = round(sum(r["gross_wan"] for r in day_rows), 1)
        active = sorted([r for r in day_rows if r["rank"]], key=lambda r: (r["rank"], -r["gross_wan"], r["film_id"]))
        print(f"d{day} | {total:.1f} | " + " ".join(f"{r['film_id']}:{r['gross_wan']:.1f}:#{r['rank']}" for r in active)
              + f" | {sum(r['share'] for r in day_rows):.1f}")
    total_gross = round(sum(r["gross_wan"] for r in derived), 1)
    total_aud = sum(r["audience"] for r in derived)
    total_scr = sum(r["screenings"] for r in derived)
    print(f"\n总票房 {total_gross:.1f} 万 | 总人次 {total_aud} | 总场次 {total_scr}")
    print(f"加权均价 {total_gross * 10000 / total_aud:.4f} 元 | 加权上座率 {total_aud / (total_scr * SEATS_PER_SCREEN) * 100:.4f}%")
    print("\nfilm | cum | prices | occ")
    for f in FILMS:
        fr = [r for r in derived if r["film_id"] == f["id"]]
        print(f"{f['id']} {f['title']} | {fr[-1]['cum_wan']:.1f} | "
              + ",".join("—" if r["price"] is None else f"{r['price']:.1f}" for r in fr)
              + " | " + ",".join(f"{r['occupancy']:.1f}" for r in fr))
    print("\nties gross:", [(r["day"], r["film_id"], r["gross_wan"], r["rank"]) for r in derived if r["rank"] == 5 and r["gross_wan"] == 3240.0 or r["gross_wan"] == 2540.0])
    print("ties occ:", [(r["day"], r["film_id"], r["occupancy"]) for r in derived if r["day"] == 5 and r["occupancy"] == 32.0])
    print("\nsha256 of box-office.csv:", hashlib.sha256(csv_text(rows).encode()).hexdigest())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--print", action="store_true")
    args = ap.parse_args()
    rows = build_rows()
    problems = sanity(rows)
    if args.check:
        ok, bad = check_all()
        if problems:
            print("数据自检失败：")
            for p in problems:
                print("  -", p)
        if ok and not problems:
            print("OK: input/data/* 与 reference/data.js 均与生成器一致（4 个文件）")
            print(f"box-office.csv sha256 = {hashlib.sha256(csv_text(rows).encode()).hexdigest()}")
            return 0
        for b in bad:
            print("  -", b)
        return 1
    write_all()
    print("已写入 input/data/films.json、input/data/meta.json、input/data/box-office.csv、reference/data.js")
    if problems:
        print("数据自检失败：")
        for p in problems:
            print("  -", p)
        return 1
    if args.print:
        print_summary(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
