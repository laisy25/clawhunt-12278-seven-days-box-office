# 交付摘要 · 七日银幕 · 2026 春节档票房解剖（ClawHunt #12278）

> 一句话：为虚构媒体「银幕观察」交一道「图表切换过渡 · Visual Coding SVG 与动画 · 专家」题——8 部虚构影片 × 7 天票房，**同一批 56 个数据标记**在日榜 / 走势 / 份额 / 价座 / 名次五种视图间**连续变形**（600ms，可打断、可播放、可导出），供验收方按 33 项是/否 rubric 与 41 项自动测试逐条核对。

## 1. 交付物

| 部分 | 位置 | 说明 |
| --- | --- | --- |
| 原始需求 | `brief.md` | R1–R3 三轮演进 + §4 验收契约（口径、五视图几何、DOM、动效、URL、导出、响应式、不做清单） |
| 输入素材 | `input/` | `data/`（56 行原始 5 列 + 影片/档期/口径）、`design/`（token、设计说明、两张目标参考图、`make_design.py`）、`generate.py` |
| 参考成品 | `reference/` | 离线单页：`index.html` + `styles.css` + `data.js` + `engine.js`（纯函数口径/布局）+ `app.js`（过渡/交互/导出）；严格 CSP、无第三方库、`file://` 直开 |
| 验收 rubric | `rubric.md` | V1–V7 / F1–F11 / Q1–Q10 / S1–S5 共 33 项「是 / 否」+ 反例 + 验收原文对照 + 需求映射 + P0 达标线 |
| 自动验收 | `tests/` | 41 项：11 项题包/数据 + 30 项离线 Playwright；`oracle.py` 独立复算；`conftest.py` 离线夹具 + 冻结虚拟时钟 |
| 证据 | `evidence/` | `tests.txt`、`oracle.txt`、五视图+初四桌面截图、两张手机全页、五份 SVG、CSV、SVG 渲染图、`identify.txt`、`cross-check.txt`、`MANIFEST.sha256` |

## 2. 实跑结果

- 环境：Windows 11 x64（无容器）、Python 3.14.0、pytest 9.2.0、Playwright 1.62.0（Chromium 151.0.7922.34，headless）、Pillow 12.1.1；`offline=True`、`file://` 直开。
- 测试：`python -m pytest -q` → **41 passed**（原始输出见 `evidence/tests.txt`；含 fresh clone 复核记录）。
- 数据：`python input/generate.py --check` → 一致（`box-office.csv` SHA-256 `285c494428e29554f2f27fbbfc5cc4539964f6e540849967980bb111b60390e7`）。
- 设计稿：`python input/design/make_design.py --check` → 与参考成品默认视图逐字节一致（2 个文件）。
- 清单：`python tests/manifest.py --check` → 与磁盘一致；`identify.py` 三列指纹见 `evidence/identify.txt`；与 30 个同批题包逐字节相同文件 0 个（含全部同批交付包）（`evidence/cross-check.txt`）。
- 未验证（如实声明）：Linux / macOS、Firefox / WebKit、真机、Docker / 云 CI；屏幕阅读器仅按 ARIA 规范与 DOM 断言验证。

## 3. 关键读数（独立 oracle 与页面一致）

- 档期总票房 **207,540.0 万元**（≈ 20.75 亿元）；总人次 **45,643,724**；总场次 1,500,507；加权均价 **45.5 元**；加权上座率 **30.4%**。
- 单日最高：初一《长夜将明》**8,420.0 万元**；冠军：《长夜将明》累计 46,090.0 万元；撤档：《雾港》初三后撤档、累计 6,280.0 万元。
- 每日大盘（万元）：38,500.0 / 35,090.0 / 31,230.0 / 25,700.0 / 28,640.0 / 26,280.0 / 22,100.0。
- 并列：初五与初七《第七封信》《霓虹之下》并列第 5（后续第 7）；初五份额各 11.3%，初七各 11.5%；初五《铁轨上的风》《霓虹之下》上座率同为 32.0%。
- 份额舍入：最大余数法；每日合计 100.0%；初五 f8 5.2%、f6 16.4%（余数 2 个）；初七 f4 13.4%、f6 16.7%、f3/f7 11.5%（余数 4 个）。
- 可见标记：日榜初一至初三 8 个、初四至初七 7 个；走势/份额/价座/名次 52 个；DOM 恒为 56 个。

## 4. 机制与难点（为什么是专家级）

1. **同一标记五形态**：56 个 `<path>` 标记 = 条形（圆角矩形）/ 圆点 / 份额段 / 气泡 / 名次点；切换视图只改目标几何（`x/y/w/h/r/opacity`），无 DOM 重建。
2. **连续过渡 + 可打断**：600ms easeOutCubic；新切换从**当前插值帧**重入；快速连点只保留最后目标；空闲后无残留 rAF；日榜换日时条形长度/行位连续重排、撤档条淡出与占位淡入。
3. **线条随标记变形**：走势 ↔ 名次切换时，8 条折线的 `d` 每帧由当前标记中心重算（雾港 3 点、其余 7 点）。
4. **口径边界**：竞争排名（并列同名次、跳号）、最大余数法份额（整数运算、合计恒 100.0%）、撤档零值（均价空、名次空、份额 0、累计不变）、价座气泡面积 ∝ 票房、加权参考线 45.5 元 / 30.4%。
5. **工程收口**：严格 CSP（无内联脚本/样式、无 eval/fetch）、`file://` 零请求；自包含 1200×840 SVG 海报；BOM+CRLF+全引号 CSV；`#view&day&film` 深链（replaceState、hashchange、非法回退）；390 紧凑布局与数据表局部横滚；减少动态瞬时；`:focus-visible` 与 ARIA 语义。

## 5. 限制与边界

- 全部数据与影片为虚构合成，不得当作真实票房引用；不含真实数据/个人信息/凭证/第三方素材。
- 视觉以 `input/design/tokens.json`、`design-notes.md` 为权威；目标参考图由参考成品默认视图重建，跨系统字体回退可能带来像素级差异。
- 导出 SVG 使用系统字体栈；几何、数据、文案与结构不变。
- 不含后端/数据库/账号/采集/地图/第三方图表库/Docker/云 CI（见 `brief.md` §4.13 与 `SOURCES.md` §5）。

## 6. 复跑命令（包根）

```bash
python input/generate.py --check
python -m pytest -q
python input/design/make_design.py --check
python tests/dump_oracle.py
python tests/manifest.py --check
python identify.py
```
