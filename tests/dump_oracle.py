#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""导出独立复算的关键数字（rubric 对照用）。

用法（包根）：
    python tests/dump_oracle.py                    # 打印并写入 evidence/oracle.txt
    python tests/dump_oracle.py --out <路径>
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle as O  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def build_text() -> str:
    t = O.totals()
    k = O.kpis()
    lines = []
    lines.append("# 独立复算（oracle）· 七日银幕 · 2026 春节档")
    lines.append("# 只读 input/data/ 原始字段；不引用 reference/ 代码。")
    lines.append("")
    lines.append("## 档期总览")
    lines.append(f"总票房 {O.fmt_wan(t['gross'])} 万元（≈ {t['gross'] / 10000:.2f} 亿元）")
    lines.append(f"总观影人次 {O.fmt_int(t['audience'])}；总场次 {O.fmt_int(t['screenings'])}")
    lines.append(f"加权均价 {t['price']:.1f} 元；加权上座率 {t['occupancy']:.1f}%")
    pk = O.peak()
    ch = O.champion()
    wd = O.withdrawn()
    lines.append(f"单日最高：{pk['label']}《{pk['title']}》{O.fmt_wan(pk['gross'])} 万元")
    lines.append(f"档期冠军：《{ch['film']['title']}》累计 {O.fmt_wan(ch['cum'])} 万元")
    lines.append(f"撤档：《{wd['film']['title']}》{wd['after_label']}后撤档，累计 {O.fmt_wan(wd['cum'])} 万元")
    lines.append("")
    lines.append("## 每日名次与份额（表序：名次升序，撤档置后）")
    for d in range(1, 8):
        rows = O.by_day(d)
        total = t["by_day"][d]["gross"]
        lines.append(f"### {O.DAYS[d - 1]['label']}（{O.DAYS[d - 1]['date']}，{O.DAYS[d - 1]['weekday']}）总票房 {O.fmt_wan(total)} 万元")
        for r in rows:
            rank = "撤档" if r["rank"] is None else f"#{r['rank']}"
            price = "—" if r["price"] is None else f"{r['price']:.1f}"
            lines.append(
                f"  {rank:>3} {r['film_id']}《{r['title']}》 票房 {O.fmt_wan(r['gross'])} | 份额 {r['share']:.1f}% | "
                f"场次 {O.fmt_int(r['screenings'])} | 人次 {O.fmt_int(r['audience'])} | 均价 {price} | 上座率 {r['occupancy']:.1f}% | 累计 {O.fmt_wan(r['cum'])}"
            )
        lines.append("")
    lines.append("## 并列与边界")
    for d in range(1, 8):
        for rank, gross, fids in O.ties(d):
            names = "、".join(f"《{O.FILM_BY_ID[x]['title']}》" for x in fids)
            lines.append(f"- {O.DAYS[d - 1]['label']}：{names} 并列第 {rank}，各 {O.fmt_wan(gross)} 万元，份额各 {O.ROWS[fids[0] + '-d' + str(d)]['share']:.1f}%")
    lines.append(f"- 上座率并列：初五《铁轨上的风》《霓虹之下》同为 {O.ROWS['f4-d5']['occupancy']:.1f}%（均价 49.0 / 46.0 元）")
    lines.append(f"- 撤档：初四起《雾港》票房 0.0、均价空、上座率 0.0、份额 0.0、名次空、累计 {O.fmt_wan(O.ROWS['f5-d7']['cum'])}")
    lines.append("")
    lines.append("## 影片档案（累计名次 = 累计降序）")
    for fid in O.legend_order():
        s = O.film_summary(fid)
        lines.append(
            f"- {fid}《{s['film']['title']}》{s['film']['genre']} {s['film']['rating']:.1f} 分 / 导演 {s['film']['director']}："
            f"累计 {O.fmt_wan(s['cum'])} 万元（第 {s['cum_rank']} 名）；最高单日 {s['best_label']} {O.fmt_wan(s['best_gross'])}；"
            f"均价 {s['price_min']:.1f}–{s['price_max']:.1f} 元；上座率 {s['occ_min']:.1f}–{s['occ_max']:.1f}%；开画 {s['active_days']} 天"
            + ("；初三后撤档" if s["withdrawn"] else "")
        )
    lines.append("")
    lines.append("## KPI（与页面 data-testid 对应）")
    for key, val in k.items():
        lines.append(f"- {key}: {val}")
    lines.append("")
    lines.append("## 导出/数据表抽查")
    csv_rows = O.csv_rows()
    table_rows = O.table_rows()
    lines.append(f"- CSV：{len(csv_rows)} 行 × {len(O.CSV_COLS)} 列；表头 = {', '.join(O.CSV_COLS)}")
    lines.append(f"- CSV 首行：{csv_rows[0]}")
    lines.append(f"- CSV 末行：{csv_rows[-1]}")
    lines.append(f"- 数据表首行：{table_rows[0]}")
    lines.append(f"- 数据表末行：{table_rows[-1]}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "evidence" / "oracle.txt"))
    args = ap.parse_args()
    text = build_text()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes((text + "\n").encode("utf-8"))
    print(text)
    print(f"\n[ok] 已写入 {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
