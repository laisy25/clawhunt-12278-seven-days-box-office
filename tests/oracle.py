#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立复算（oracle）：只读 input/data/ 原始字段，不引用 reference/ 任何代码。

口径与 brief.md §4 一致：
  平均票价 = round_half_up(当日票房(万元) × 10000 ÷ 观影人次, 1)   —— 当日票房为 0 时留空
  上座率   = round_half_up(观影人次 ÷ (排片场次 × 100 座) × 100, 1) = round_half_up(人次 ÷ 场次, 1)
  当日名次 = 当日票房 > 0 的影片按票房降序；同票房并列同名次、后续跳号；撤档/未开画不参与
  当日份额 = 最大余数法保留 1 位小数，合计恒为 100.0（余数相同按票房高→film_id 小）
  累计票房 = 该片截至当日的票房之和（撤档后保持不变）
  加权均价 = 档期总票房 × 10000 ÷ 总人次；加权上座率 = 总人次 ÷ (总场次 × 100) × 100
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "input" / "data"
SEATS_PER_SCREEN = 100


def _load():
    films = json.loads((DATA / "films.json").read_text(encoding="utf-8"))["films"]
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    with (DATA / "box-office.csv").open(encoding="utf-8", newline="") as fh:
        raw = list(csv.DictReader(fh))
    return films, meta, raw


FILMS, META, RAW = _load()
DAYS = META["days"]
FILM_BY_ID = {f["id"]: f for f in FILMS}


def half_up(x: float) -> float:
    """非负半入到 1 位小数。"""
    return math.floor(x * 10 + 0.5 + 1e-9) / 10


def _round1(x: float) -> float:
    return math.floor(x * 10 + 0.5 + 1e-9) / 10


def fmt_wan(x: float) -> str:
    return f"{x:,.1f}"


def fmt_int(n: int) -> str:
    return f"{n:,}"


def fmt_pct(x: float) -> str:
    return f"{x:.1f}%"


def derive():
    """返回 (rows_by_key, rows_ordered)。rows_ordered 顺序：日期升序 → 名次升序（撤档置后）→ film_id。"""
    raw_by_day = {}
    for r in RAW:
        raw_by_day.setdefault(int(r["day"]), []).append(r)
    cum = {f["id"]: 0.0 for f in FILMS}
    by_key = {}
    ordered = []
    for d in sorted(DAYS, key=lambda x: x["day"]):
        day = d["day"]
        rows = []
        for r in raw_by_day[day]:
            rows.append({
                "film_id": r["film_id"],
                "day": day,
                "gross": float(r["gross_wan"]),
                "screenings": int(r["screenings"]),
                "audience": int(r["audience"]),
            })
        total = _round1(sum(x["gross"] for x in rows))

        # 名次：竞争排名
        active = sorted([x for x in rows if x["gross"] > 0], key=lambda x: (-x["gross"], x["film_id"]))
        prev_gross = None
        prev_rank = 0
        for i, x in enumerate(active):
            if prev_gross is not None and x["gross"] == prev_gross:
                x["rank"] = prev_rank
            else:
                x["rank"] = i + 1
                prev_gross = x["gross"]
                prev_rank = i + 1
        for x in rows:
            x.setdefault("rank", None)

        # 份额：最大余数法（整数运算）
        total_tenths = int(round(total * 10))
        units, frac = {}, {}
        for x in rows:
            g = int(round(x["gross"] * 10))
            if total_tenths > 0 and g > 0:
                units[x["film_id"]] = (g * 1000) // total_tenths
                frac[x["film_id"]] = (g * 1000) % total_tenths
            else:
                units[x["film_id"]] = 0
                frac[x["film_id"]] = -1
        remain = 1000 - sum(units.values())
        order = sorted(
            [x for x in rows if x["gross"] > 0],
            key=lambda x: (-frac[x["film_id"]], -x["gross"], x["film_id"]),
        )
        for i in range(remain):
            units[order[i]["film_id"]] += 1

        for x in rows:
            fid = x["film_id"]
            x["price"] = half_up(x["gross"] * 10000 / x["audience"]) if x["gross"] > 0 else None
            x["occupancy"] = half_up(x["audience"] / x["screenings"]) if x["gross"] > 0 else 0.0
            x["share"] = units[fid] / 10
            cum[fid] = _round1(cum[fid] + x["gross"])
            x["cum"] = cum[fid]
            x["title"] = FILM_BY_ID[fid]["title"]
            x["genre"] = FILM_BY_ID[fid]["genre"]
            x["rating"] = FILM_BY_ID[fid]["rating"]
            x["date"] = d["date"]
            x["weekday"] = d["weekday"]
            x["label"] = d["label"]
            x["short"] = d["short"]
            x["key"] = f"{fid}-d{day}"
            by_key[x["key"]] = x

        rows.sort(key=lambda x: (1 if x["rank"] is None else 0, x["rank"] if x["rank"] is not None else 99, x["film_id"]))
        ordered.extend(rows)
    return by_key, ordered


ROWS, ROWS_ORDERED = derive()


def by_day(day: int):
    """表序：名次升序，撤档置后。"""
    return [r for r in ROWS_ORDERED if r["day"] == day]


def active_by_day(day: int):
    return sorted([r for r in by_day(day) if r["gross"] > 0], key=lambda r: (-r["gross"], r["film_id"]))


def legend_order():
    """档期累计降序（并列按 film_id）——图例与份额堆叠顺序。"""
    last = max(d["day"] for d in DAYS)
    items = [(f["id"], ROWS[f"{f['id']}-d{last}"]["cum"]) for f in FILMS]
    return [fid for fid, _ in sorted(items, key=lambda t: (-t[1], t[0]))]


def cum_rank(fid: str) -> int:
    return legend_order().index(fid) + 1


def totals():
    total_gross = _round1(sum(r["gross"] for r in ROWS_ORDERED))
    total_aud = sum(r["audience"] for r in ROWS_ORDERED)
    total_scr = sum(r["screenings"] for r in ROWS_ORDERED)
    return {
        "gross": total_gross,
        "audience": total_aud,
        "screenings": total_scr,
        "price": _round1(total_gross * 10000 / total_aud),
        "occupancy": _round1(total_aud / (total_scr * SEATS_PER_SCREEN) * 100),
        "by_day": {
            d["day"]: {
                "gross": _round1(sum(r["gross"] for r in by_day(d["day"]))),
                "audience": sum(r["audience"] for r in by_day(d["day"])),
                "screenings": sum(r["screenings"] for r in by_day(d["day"])),
                "active": len(active_by_day(d["day"])),
            }
            for d in DAYS
        },
    }


def peak():
    return sorted(ROWS_ORDERED, key=lambda r: (-r["gross"], r["day"], r["film_id"]))[0]


def champion():
    last = max(d["day"] for d in DAYS)
    fid = legend_order()[0]
    return {"film": FILM_BY_ID[fid], "cum": ROWS[f"{fid}-d{last}"]["cum"]}


def withdrawn():
    film = next((f for f in FILMS if "撤档" in (f.get("note") or "")), None)
    if not film:
        return None
    rows = [ROWS[f"{film['id']}-d{d['day']}"] for d in DAYS]
    last_active = max([r["day"] for r in rows if r["gross"] > 0], default=0)
    return {
        "film": film,
        "after_day": last_active,
        "after_label": next(d["label"] for d in DAYS if d["day"] == last_active),
        "cum": rows[-1]["cum"],
        "note": film.get("note", ""),
    }


def film_summary(fid: str):
    rows = [ROWS[f"{fid}-d{d['day']}"] for d in DAYS]
    active = [r for r in rows if r["gross"] > 0]
    best = sorted(active, key=lambda r: (-r["gross"], r["day"]))[0]
    return {
        "film": FILM_BY_ID[fid],
        "cum": rows[-1]["cum"],
        "cum_rank": cum_rank(fid),
        "best_day": best["day"],
        "best_label": best["label"],
        "best_gross": best["gross"],
        "active_days": len(active),
        "price_min": min(r["price"] for r in active),
        "price_max": max(r["price"] for r in active),
        "occ_min": min(r["occupancy"] for r in active),
        "occ_max": max(r["occupancy"] for r in active),
        "withdrawn": bool(withdrawn() and withdrawn()["film"]["id"] == fid),
    }


# ---------- 导出与数据表期望 ----------

CSV_COLS = ["影片", "类型", "评分", "日期", "星期", "当日票房(万元)", "排片场次", "观影人次",
            "平均票价(元)", "上座率(%)", "当日份额(%)", "当日名次", "累计票房(万元)"]


def csv_cells(row) -> list[str]:
    return [
        row["title"],
        row["genre"],
        f"{row['rating']:.1f}",
        row["date"],
        row["weekday"],
        f"{row['gross']:.1f}",
        str(row["screenings"]),
        str(row["audience"]),
        "" if row["price"] is None else f"{row['price']:.1f}",
        f"{row['occupancy']:.1f}",
        f"{row['share']:.1f}",
        "" if row["rank"] is None else str(row["rank"]),
        f"{row['cum']:.1f}",
    ]


def csv_rows() -> list[list[str]]:
    return [csv_cells(r) for r in ROWS_ORDERED]


def table_rows() -> list[list[str]]:
    out = []
    for r in ROWS_ORDERED:
        out.append([
            r["date"],
            r["weekday"],
            "撤档" if r["rank"] is None else str(r["rank"]),
            r["title"],
            r["genre"],
            f"{r['rating']:.1f}",
            fmt_wan(r["gross"]),
            fmt_pct(r["share"]),
            fmt_int(r["screenings"]),
            fmt_int(r["audience"]),
            "—" if r["price"] is None else f"{r['price']:.1f}",
            f"{r['occupancy']:.1f}",
            fmt_wan(r["cum"]),
        ])
    return out


def kpis() -> dict:
    t = totals()
    pk = peak()
    ch = champion()
    wd = withdrawn()
    return {
        "total_gross": fmt_wan(t["gross"]),
        "total_gross_sub": f"≈ {t['gross'] / 10000:.2f} 亿元",
        "audience": fmt_int(t["audience"]),
        "audience_sub": f"≈ {t['audience'] / 10000:,.1f} 万人次",
        "avg_price": f"{t['price']:.1f}",
        "peak": fmt_wan(pk["gross"]),
        "peak_sub": f"{pk['label']} · 《{pk['title']}》",
        "champion": f"《{ch['film']['title']}》",
        "champion_sub": f"累计 {fmt_wan(ch['cum'])} 万元",
        "withdrawn": f"《{wd['film']['title']}》" if wd else "无",
        "withdrawn_sub": f"{wd['after_label']}后撤档 · 累计 {fmt_wan(wd['cum'])} 万元" if wd else "—",
    }


def ties(day: int):
    """当日并列组：[(rank, gross, [film_id...])]（按票房降序）。"""
    active = active_by_day(day)
    groups = []
    seen = set()
    for r in active:
        if r["gross"] in seen:
            continue
        same = [x for x in active if x["gross"] == r["gross"]]
        if len(same) > 1:
            seen.add(r["gross"])
            groups.append((r["rank"], r["gross"], [x["film_id"] for x in same]))
    return groups


def value_extremes(day: int):
    """价座视图看点：均价最高与上座率最高（并列按票房高→film_id）。"""
    active = active_by_day(day)
    hi_price = sorted(active, key=lambda r: (-r["price"], -r["gross"], r["film_id"]))[0]
    hi_occ = sorted(active, key=lambda r: (-r["occupancy"], -r["gross"], r["film_id"]))[0]
    return hi_price, hi_occ


def insight_expectations(day: int, view: str) -> list[str]:
    """返回该视图/日期「本期看点」必须包含的关键片段（由 oracle 数字生成）。"""
    t = totals()
    d = next(x for x in DAYS if x["day"] == day)
    active = active_by_day(day)
    top, second = active[0], active[1]
    out = []
    tie_groups = ties(day)
    if view == "race":
        out += [f"{d['label']}《{top['title']}》以 {fmt_wan(top['gross'])} 万元领跑", f"占当日 {fmt_pct(top['share'])}", f"《{second['title']}》{fmt_wan(second['gross'])} 万元次之"]
        for rank, gross, fids in tie_groups:
            out += [f"并列第 {rank}", f"各 {fmt_wan(gross)} 万元"]
        if day > withdrawn()["after_day"]:
            out += [f"《{withdrawn()['film']['title']}》已撤档", f"当日 {len(active)} 部影片参与排名"]
        else:
            out += ["当日 8 部影片全部开画"]
    elif view == "trend":
        ch = champion()
        pk = peak()
        first, last = t["by_day"][1], t["by_day"][max(x["day"] for x in DAYS)]
        out += [f"《{ch['film']['title']}》七日累计 {fmt_wan(ch['cum'])} 万元居首", f"{pk['label']} {fmt_wan(pk['gross'])} 万元为档期单日最高",
                f"大盘从初一的 {fmt_wan(first['gross'])} 万元", f"至初七的 {fmt_wan(last['gross'])} 万元"]
        if day == 1:
            out += ["档期首日"]
        else:
            prev = t["by_day"][day - 1]
            delta = _round1(t["by_day"][day]["gross"] - prev["gross"])
            out += [f"当前{d['label']}大盘 {fmt_wan(t['by_day'][day]['gross'])} 万元", f"较{next(x['label'] for x in DAYS if x['day'] == day - 1)}{'增加' if delta >= 0 else '减少'} {fmt_wan(abs(delta))} 万元"]
    elif view == "share":
        out += [f"{d['label']}《{top['title']}》份额 {fmt_pct(top['share'])}", f"占当日票房 {fmt_wan(top['gross'])} 万元", f"《{second['title']}》{fmt_pct(second['share'])}"]
        for rank, gross, fids in tie_groups:
            names = "与".join(f"《{FILM_BY_ID[x]['title']}》" for x in fids)
            out += [f"{names}并列第 {rank}", f"各 {fmt_wan(gross)} 万元"]
        if day > withdrawn()["after_day"]:
            out += ["撤档后份额为 0"]
        else:
            out += [f"《{withdrawn()['film']['title']}》份额 {fmt_pct(ROWS[withdrawn()['film']['id'] + '-d' + str(day)]['share'])}"]
        out += ["当日份额合计 100.0%"]
    elif view == "value":
        hp, ho = value_extremes(day)
        out += [f"{d['label']}：均价最高《{hp['title']}》{hp['price']:.1f} 元", f"上座率 {hp['occupancy']:.1f}%",
                f"上座率最高《{ho['title']}》{ho['occupancy']:.1f}%", f"均价 {ho['price']:.1f} 元",
                f"档期加权均价 {t['price']:.1f} 元", f"加权上座率 {t['occupancy']:.1f}%"]
    elif view == "bump":
        top3 = "、".join(r["title"] for r in active[:3])
        out += [f"{d['label']}前三：{top3}"]
        if day > withdrawn()["after_day"]:
            out += [f"《{withdrawn()['film']['title']}》{withdrawn()['after_label']}后撤档，不参与当日排名"]
        else:
            f5 = ROWS[withdrawn()["film"]["id"] + "-d" + str(day)]
            out += [f"《{f5['title']}》当日第 {f5['rank']}"]
        for rank, gross, fids in tie_groups:
            names = "与".join(f"《{FILM_BY_ID[x]['title']}》" for x in fids)
            out += [f"{names}并列第 {rank}"]
        out += ["《长夜将明》七日稳居第 1"]
    return out


if __name__ == "__main__":
    import json as _json
    print(_json.dumps({"kpis": kpis(), "totals": totals(), "legend_order": legend_order()}, ensure_ascii=False, indent=2))
