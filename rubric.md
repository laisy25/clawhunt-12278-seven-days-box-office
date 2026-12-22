# 验收 rubric · 七日银幕 · 2026 春节档票房解剖（Visual Coding SVG 与动画 · 图表切换过渡 · 专家）

> 适用对象：做题者交付的「七日银幕」单页作品，以及本包 `reference/` 参考成品。
> 判定方式：每条只判「是 / 否」；「是」= 判定条件全部满足且可复现；「否」= 任一条件不满足。
> 证据来源：`tests/test_story.py`（41 项离线 Playwright + 独立 oracle，`python -m pytest -q`）、`evidence/`（实跑输出、截图、导出样例、oracle）、人工对照 `input/design/`。
> 标 **P0** 的条目为硬门槛：任一 P0 为「否」即整体不通过（见 §五 达标线）。

## 一、判定材料

| 材料 | 位置 | 用途 |
| --- | --- | --- |
| 题面与契约 | `brief.md`（R1–R3 + §4） | 需求逐条对应、DOM/动效/导出/URL 契约 |
| 输入素材 | `input/data/`、`input/design/` | 原始数据、口径、视觉 token 与目标参考图 |
| 参考成品 | `reference/index.html` + `styles.css` + `data.js` + `engine.js` + `app.js` | 达标样例；断网 `file://` 直开 |
| 自动验收 | `tests/test_story.py`、`tests/oracle.py`、`tests/conftest.py` | 41 项：数据/口径/几何/动效/导出/响应式/无障碍 |
| 证据 | `evidence/tests.txt`、`oracle.txt`、`desktop-*.png`、`mobile-*.png`、`export-*.svg`、`export-sample.csv`、`summary.md`、`MANIFEST.sha256` | 实跑与可复核落点 |

## 二、判定表

### 视觉与动效（V）

| 编号 | 判定条件（可观察、可复现） | 判定 | 主要验证（用例/人工） | 反例（判「否」的情形） |
| --- | --- | --- | --- | --- |
| V1 | 1440×960 首屏完整呈现：品牌/大标题/导语、六 KPI 一行、图表卡（标题+5 tab+SVG+日期+播放/速度+图例）、右侧三卡；首屏图例 bottom ≤ 960；无整页横向溢出；深色影院感 + 暖金强调 + 8 片固定 8 色与 `tokens.json`/`design-desktop.png` 一致 | 是 / 否 | `test_desktop_viewport_layout`、`test_default_state_and_kpis`、人工对照 `evidence/desktop-race.png` | 图例被挤出首屏、KPI 换行/截断、双栏重叠、主色或影片色偏离 token |
| V2 | 五视图编码可辨且同片同色：日榜横条 / 走势折线+点 / 份额 100% 堆叠 / 价座气泡散点 / 名次折线；图例与堆叠顺序 = 累计降序；每视图有轴刻度与轴标题；色带/撤档占位/参考线/象限/注记齐全 | 是 / 否 | `test_trend_geometry_matches_oracle`、`test_share_geometry_and_segment_labels`、`test_value_geometry_and_reference_lines`、`test_bump_geometry_ties_and_withdrawal`、`test_initial_svg_geometry_race` | 视图只是同一张图换标题、图例顺序错误、缺轴标题/刻度、同片换色 |
| V3 | 视图切换为 600ms 连续变形：中帧几何严格位于起点与终点之间（非整层淡入淡出）；隐藏标记由 opacity 0 淡入；`data-animating` 正确；520ms 仍在动、620ms 已收束；easeOutCubic 进度符合（150ms≈0.58、450ms≈0.98） | 是 / 否 | `test_transition_continuity_and_timing` | 硬切、整层淡入、中帧直接跳到终点、时长明显不符、ease 方向错误 |
| V4 | 打断与快速切换：过渡中切新目标时从**当前插值帧**继续（不跳回起点）；连续 4 次切换后最终态 = 最后目标；收束后无残留 rAF（再等 1s 几何不变）；56 标记不重复 | 是 / 否 | `test_transition_interruption_and_rapid_switch`、`test_transition_all_pairs` | 打断后回到起点/终点、残留动画抖动、标记叠加、最终视图不是最后点击 |
| V5 | 日榜换日：条形长度与行位连续重排；并列条等长且相邻（初五/初七 #5）；初四起 7 条 + 第 8 行虚线占位「《雾港》已撤档」；标签在收束后正确 | 是 / 否 | `test_day_switch_race_reorders_and_ties`、`test_race_day_transition_midframe` | 换日时条形瞬移/闪烁、并列条不等长、撤档后仍画 8 条、占位缺失 |
| V6 | 手机 390×844：无整页横向溢出；图表紧凑布局（宽=容器宽、高 380）；5 tab 与 7 日期均在视口内、触控尺寸达标；刻度 ≥ 10px；数据表仅卡片内横滚；标记不越出 SVG | 是 / 否 | `test_mobile_layout_and_touch`、人工对照 `evidence/mobile-race-full.png` | 页面横向滚动、tab/日期挤出屏幕、字号过小、表格撑破页面 |
| V7 | 减少动态与焦点可见：`prefers-reduced-motion: reduce` 下切换瞬时（0ms、无补间），播放仍每 1200ms 推进且无过渡；`:focus-visible` 2px 金色描边；跳过链接与焦点顺序可用 | 是 / 否 | `test_reduced_motion_instant`、`test_accessibility_contract` | 减少动态下仍有补间、播放失效、移除 outline、Tab 无法到达控件 |

### 功能与交互（F）

| 编号 | 判定条件（可观察、可复现） | 判定 | 主要验证（用例/人工） | 反例（判「否」的情形） |
| --- | --- | --- | --- | --- |
| F1 | 视图切换：点击 5 tab 与 tablist `←/→/Home/End` 均生效，焦点随选中移动，roving tabindex 正确；`data-view`、标题、看点、hash 同步 | 是 / 否 | `test_keyboard_tabs_and_days`、`test_transition_all_pairs` | 键盘切不动、焦点留在旧 tab、hash 不更新 |
| F2 | 日期切换：点击 7 日期与 radiogroup `←/→/Home/End`（含回绕）生效；`data-day`、标题、看点、hash 同步 | 是 / 否 | `test_keyboard_tabs_and_days`、`test_day_switch_race_reorders_and_ties` | 方向键不回绕、aria-checked 不更新、日期与图表不一致 |
| F3 | 播放：1×/2×/0.5× 分别每 1400/700/2800ms 推进一天；初七→初一循环；暂停停止；播放中手动改日期重置计时；按钮文本与 `aria-pressed`、`data-playing` 同步 | 是 / 否 | `test_play_pause_speed_and_loop` | 速度无效、不循环、暂停后仍推进、改日期被旧计时抢跑 |
| F4 | 悬停提示：tooltip 含片名、日期、票房、份额、名次、均价、上座率、累计；移出隐藏；撤档前《雾港》与走势数据正确 | 是 / 否 | `test_tooltip_content_and_hide` | 提示缺字段/数字错、移出后不消失、隐藏标记可触发提示 |
| F5 | 选中影片：点击标记选中并定位到该日；再点同一标记取消；图例选中/取消；`Esc` 取消；五视图描白边、线宽 2.2→3.2、价座该片各日满透明；档案卡切换正确 | 是 / 否 | `test_mark_click_and_legend_selection`、`test_selected_film_highlight_all_views`、`test_film_detail_all_films` | 点击不定位日期、选中后高亮缺失、Esc 无效、档案数字错 |
| F6 | URL 深链：加载恢复 view/day/film；操作后 `replaceState` 写规范 hash 且历史条数不增；`hashchange` 生效；非法值逐项回退并写回规范 hash | 是 / 否 | `test_hash_deeplink_and_history` | 刷新丢状态、pushState 堆历史、非法 hash 白屏或卡死、回退后 hash 仍非法 |
| F7 | 复制链接：写入当前完整 URL（含 hash），提示「链接已复制」；剪贴板拒绝且 `execCommand` 失败时降级并提示「复制失败…手动复制」 | 是 / 否 | `test_copy_link_and_fallback` | 复制内容不含 hash、失败时静默无提示、未处理 Promise 拒绝 |
| F8 | 导出 SVG：当前视图 1200×840 自包含海报；文件名 `silver-screen-2026-<view>-d<day>.svg`；无 script/图片/外链/foreignObject；只含可见标记（8/7 或 52）；线条仅走势/名次；选中影片描白边；可在浏览器独立打开渲染 | 是 / 否 | `test_export_svg_race`、`test_export_svg_all_views_and_film` | 导出空文件、含外链/脚本、几何与当前视图不符、隐藏标记被导出、文件名错 |
| F9 | 导出 CSV：UTF-8 BOM + CRLF + 全字段引号；57 行（表头 + 56）13 列；逐格等于 oracle；撤档行名次/均价留空；与当前视图/日期无关 | 是 / 否 | `test_export_csv_exact` | 缺 BOM、裸 LF、未全引号、行序错、撤档行填 0 或填名次、随视图变化 |
| F10 | 数据表：展开/收起与 `aria-expanded` 同步；13 列 × 56 行；行序 = 日期→名次→撤档置后；逐格等于 oracle；撤档行显示「撤档」「—」；不造成整页横滚 | 是 / 否 | `test_data_table_matches_oracle` | 行数/列数错、排序错、撤档显示为 0、展开撑破页面 |
| F11 | 尺寸变化：1440→900→390→1440 瞬时重排（无过渡），保持 view/day/film 与 hash；标记不重复；紧凑/桌面几何正确 | 是 / 否 | `test_resize_relayout` | 重排后状态丢失、动画重播、标记重复、布局与视口不符 |

### 定量结果（Q）

| 编号 | 判定条件（可观察、可复现） | 判定 | 主要验证（用例/人工） | 反例（判「否」的情形） |
| --- | --- | --- | --- | --- |
| Q1 | 派生口径全量正确：均价 = round(票房×10000÷人次, 1)；上座率 = round(人次÷场次, 1)；撤档零票房均价留空、上座率 0.0；56 行逐格与独立 oracle 一致 | 是 / 否 | `test_oracle_formats_and_kpis`、`test_data_table_matches_oracle` | 均价/上座率舍入错、撤档行除零得 NaN、累计重算错 |
| Q2 | 竞争排名：当日票房>0 才参与；同票房并列同名次、后续跳号；初五与初七《第七封信》《霓虹之下》并列第 5、后续第 7；初四起《雾港》无名次；日榜行序与标签一致 | 是 / 否 | `test_oracle_boundaries_ties_and_withdrawal`、`test_day_switch_race_reorders_and_ties` | 并列给 5、6、后续不跳号；撤档仍占名次；并列条顺序不稳 |
| Q3 | 最大余数法份额：每日合计恰为 100.0%；初五并列各 11.3%，《雪落无声》5.2%、《小满的春天》16.4%；初七并列各 11.5%；份额段宽合计 = 绘图宽 | 是 / 否 | `test_oracle_boundaries_ties_and_withdrawal`、`test_share_geometry_and_segment_labels` | 简单四舍五入导致合计 99.9/100.1；并列者份额不同；段宽合计不等于绘图宽 |
| Q4 | 档期聚合与 KPI：总票房 207,540.0 万元、总人次 45,643,724、加权均价 45.5 元、单日最高 8,420.0（初一《长夜将明》）、冠军《长夜将明》46,090.0 万、撤档《雾港》6,280.0 万；六 KPI 文本逐项一致 | 是 / 否 | `test_default_state_and_kpis`、`test_oracle_formats_and_kpis` | 总票房/人次错、加权均价用算术平均、单日最高或冠军错 |
| Q5 | 走势定量：52 个可见点（f5 仅 3 点）；x 每日等距且跨片对齐；y 与票房线性（同一 0–9,000 万比例尺）；选中日点更大；色带对齐选中日；线点数 3/7 | 是 / 否 | `test_trend_geometry_matches_oracle` | 各片各自缩放、x 错位、撤档点仍绘制、色带偏移 |
| Q6 | 份额定量：段序 = 累计降序；每行段首尾相接；段宽 ∝ 份额；选中行段标签仅宽段出现且文本正确（初一 8 个、初五 7 个）；初五 f3/f7 同为 11.3% | 是 / 否 | `test_share_geometry_and_segment_labels` | 段序按 film_id 原序、段间有空隙、标签出现在非选中行/窄段、份额错 |
| Q7 | 价座定量：x 与均价线性、y 与上座率线性（上座率越高越靠上）；半径与 sqrt(票房) 线性；选中日 1、其余 0.24；初五 f4/f7 上座率 32.0 同 y；参考线 45.5 元 / 30.4%；四象限文字 | 是 / 否 | `test_value_geometry_and_reference_lines` | 用线性半径、坐标轴反向、透明度不分日、参考线位置错、缺象限 |
| Q8 | 名次定量：52 个可见点（f5 仅 3 点）；y 与名次线性（第 1 名在顶）；并列同 y（初五/初七）；f5 线 3 点、其余 7 点；注记「《雾港》初三后撤档」 | 是 / 否 | `test_bump_geometry_ties_and_withdrawal` | 并列点上下错开、第 1 名在底、f5 线延伸出 0 名次、缺注记 |
| Q9 | 看点文案定量一致：5 视图 × 初一/初三/初四/初五/初七 的「本期看点」包含 oracle 生成的冠军/亚军/份额/并列/撤档/增量/极值/加权指标等关键片段；live 区与 `chart-desc` 同步 | 是 / 否 | `test_insights_match_oracle_all_views` | 文案写死、切换后不更新、数字与图表不一致、漏并列/撤档 |
| Q10 | 任意两两视图切换（20 组）收束后：可见数（日榜 8、其余 52）、几何线性关系、线/带/静态层、并列与撤档全部回到目标视图口径 | 是 / 否 | `test_transition_all_pairs` | 某对视图切换后几何残留、可见数错、线未隐藏/未显示 |

### 来源、合规与可复现（S）

| 编号 | 判定条件（可观察、可复现） | 判定 | 主要验证（用例/人工） | 反例（判「否」的情形） |
| --- | --- | --- | --- | --- |
| S1 | 四部分齐全并放一个目录/仓库：原始需求（`brief.md`，三轮演进 + §4 契约）、输入素材（`input/data` + `input/design`）、参考成品（`reference/`，离线可运行 + 说明）、验收 rubric（`rubric.md`）；README 给出启动与一键复核 | 是 / 否 | `test_four_parts_present`、`test_readme_acceptance_and_commands` | 缺任一部分、素材与成品分离、无运行说明 |
| S2 | 数据可复现：`input/generate.py --check` 一致；`data.js` 只含 5 个原始字段（无预存派生值）；日期/星期/影片/零值行自洽 | 是 / 否 | `test_data_reproducible_from_generator`、`test_data_integrity_and_dates` | 数据手改后与生成器不符、派生值写死进数据、日期与星期错 |
| S3 | 来源与授权：全部虚构/原创，来源可追溯；MIT 授权明确覆盖 AI 模型训练、评测与改写加工；无真实票房/个人信息/凭证；参考成品无外链、无第三方库、严格 CSP（无内联脚本/样式、无 eval/fetch） | 是 / 否 | `test_sources_license_and_compliance`、`test_offline_boot_no_network` | 含真实影片/真实票房、无授权或未覆盖训练/改写、外链 CDN、内联脚本、`unsafe-eval` |
| S4 | 不与其他单重复：主题=春节档票房数据故事、核心机制=56 标记五视图连续变形；指纹（brief/data/key）可复算；与同批题包逐字节相同文件 0 个；差异表覆盖主题/数据/视图/交互/交付物 | 是 / 否 | `test_identify_and_dedup`、`test_rubric_has_yes_no_items_in_three_families_and_test_mapping` | 与既有题包同题同数据、指纹相同、无差异说明、rubric 引用不存在用例 |
| S5 | 证据链与设计稿：`evidence/tests.txt` 为实跑输出（≥35 passed、无 failed）；`oracle.txt`、五视图截图、两张手机全页截图、五份 SVG、CSV、渲染图、摘要、`MANIFEST.sha256` 齐全且 `--check` 一致；设计稿尺寸 1440×960 / 390×844，token 与参考成品一致 | 是 / 否 | `test_evidence_bundle`、`test_design_assets_and_tokens` | 只有口头通过、缺截图/导出样例、清单不一致、设计稿与 token 脱节 |

## 三、验收原文对照（ClawHunt #12278 五条）

| # | 验收原文 | 交付物 / 证据 | 主要用例 | 判定 |
| --- | --- | --- | --- | --- |
| 1 | 一道完整的「图表切换过渡·Visual Coding SVG 与动画·专家」题：原始需求、输入素材、参考成品、rubric 四部分齐全，放一个目录/仓库 | `brief.md` + `input/` + `reference/` + `rubric.md`；`README.md`；`MANIFEST.sha256` | `test_four_parts_present`、`test_readme_acceptance_and_commands`、`test_evidence_bundle` | 是 / 否 |
| 2 | 参考成品能在干净环境启动运行，与原始需求逐条对应，达可交付水准 | 离线成品 + `evidence/tests.txt`（41 passed）+ 五视图/手机截图 + 导出样例 | `test_offline_boot_no_network`、`test_default_state_and_kpis`、`test_transition_continuity_and_timing`、`test_transition_all_pairs` | 是 / 否 |
| 3 | rubric 对视觉、功能、定量结果各有可判定（是/否）的达标条件 | `rubric.md` 33 项（V7/F11/Q10/S5）+ 反例 + 验收原文对照 + 需求映射 + 达标线 | `test_rubric_has_yes_no_items_in_three_families_and_test_mapping` | 是 / 否 |
| 4 | 附素材来源与授权说明（覆盖训练并允许改写） | `SOURCES.md`、`LICENSE`（MIT）；全部虚构/原创；无真实数据/外链/第三方库 | `test_sources_license_and_compliance`、`test_design_assets_and_tokens` | 是 / 否 |
| 5 | 属指定场景与题型，不与其他单重复 | 场景=春节档票房数据故事、机制=56 标记五视图连续变形；`SOURCES.md` §3 差异表；`identify.py` + `cross-check.txt`（0 个相同文件） | `test_identify_and_dedup`、`test_data_reproducible_from_generator` | 是 / 否 |

## 四、需求 → 测试映射

| 需求（brief） | 覆盖用例 |
| --- | --- |
| R1 五视图 + 日期 + 读数 + 数据表 + 口径 | `test_default_state_and_kpis`、`test_initial_svg_geometry_race`、`test_trend_geometry_matches_oracle`、`test_share_geometry_and_segment_labels`、`test_value_geometry_and_reference_lines`、`test_bump_geometry_ties_and_withdrawal`、`test_day_switch_race_reorders_and_ties`、`test_insights_match_oracle_all_views`、`test_film_detail_all_films`、`test_data_table_matches_oracle` |
| R2 连续过渡 + 打断 + 播放 + 键盘 + 悬停/选中 + 减少动态 + URL | `test_transition_continuity_and_timing`、`test_transition_interruption_and_rapid_switch`、`test_transition_all_pairs`、`test_race_day_transition_midframe`、`test_play_pause_speed_and_loop`、`test_keyboard_tabs_and_days`、`test_tooltip_content_and_hide`、`test_mark_click_and_legend_selection`、`test_selected_film_highlight_all_views`、`test_reduced_motion_instant`、`test_hash_deeplink_and_history` |
| R3 复制链接 + SVG/CSV 导出 + 手机 + 无障碍 + 工程质量 | `test_copy_link_and_fallback`、`test_export_svg_race`、`test_export_svg_all_views_and_film`、`test_export_csv_exact`、`test_mobile_layout_and_touch`、`test_accessibility_contract`、`test_resize_relayout`、`test_offline_boot_no_network` |
| §4.2–4.4 口径与边界（并列 / 份额 / 撤档 / 零值） | `test_oracle_boundaries_ties_and_withdrawal`、`test_oracle_formats_and_kpis`、`test_share_geometry_and_segment_labels`、`test_value_geometry_and_reference_lines`、`test_bump_geometry_ties_and_withdrawal`、`test_race_day_transition_midframe` |
| 四部分 + 来源 + 去重 + 证据 + 设计稿 | `test_four_parts_present`、`test_data_reproducible_from_generator`、`test_data_integrity_and_dates`、`test_sources_license_and_compliance`、`test_design_assets_and_tokens`、`test_identify_and_dedup`、`test_evidence_bundle`、`test_readme_acceptance_and_commands`、`test_rubric_has_yes_no_items_in_three_families_and_test_mapping` |

## 五、达标线

- **P0 硬门槛**（任一为「否」即整体不通过）：V1、V3、V4、V5、V6、F1、F2、F3、F5、F6、F8、F9、Q1、Q2、Q3、Q4、Q5、Q7、Q8、Q9、S1、S3。
- **总分**：33 项中 ≥ 30 项为「是」且全部 P0 为「是」→ 通过；30 项以下或任一 P0 为「否」→ 不通过。
- **允许的人工复核项**：V1/V2/V6 的视觉气质与 `design-*.png` 对照（自动断言覆盖布局、尺寸、颜色 token 与溢出；审美一致由验收方人工确认）；其余条目均可用 `python -m pytest -q` 自动复核。
- **复核命令**：`python input/generate.py --check` → `python -m pytest -q` → `python tests/manifest.py --check`；期望 `41 passed`、`[ok] MANIFEST.sha256 与磁盘一致`。

## 六、关键反例与边界样例（验收时优先抽查）

1. **并列跳号**：初五与初七《第七封信》《霓虹之下》并列第 5 → 名次序列 `1,2,3,4,5,5,7`；日榜两条等长且相邻，名次标签均为 `5`；名次图同 y；份额分别 11.3% / 11.5%。
2. **撤档**：初四起《雾港》票房 0、均价空、名次空、份额 0.0、累计 6,280.0；日榜 7 条 + 第 8 行占位；走势/名次 3 点；份额不占段；价座不画气泡；共 52 个可见标记。
3. **份额舍入**：最大余数法；每日合计 100.0%；初五 f8 5.2%、f6 16.4%；初七 f3/f7 11.5%。
4. **价座并列**：初五 f4 与 f7 上座率同为 32.0% → 同 y；均价 49.0 vs 46.0 → x 分开。
5. **打断**：切走势 200ms 后切价座，几何从当前帧继续；连续 4 次切换后最终 = 最后目标；空闲 1s 后几何不变。
6. **减少动态**：切视图/日期瞬时；播放仍 1.2s/天；不出现 `data-animating="true"`。
7. **导出**：SVG 只含可见标记（日榜 8/7、其余 52）、无脚本/外链；CSV 57 行 × 13 列全引号、BOM、CRLF，与视图/日期无关。
8. **手机**：390×844 无整页横滚；数据表局部横滚；图表刻度 ≥ 10px；日期按钮 ≥ 42px 高。

## 七、复跑与判定记录

```bash
python input/generate.py --check     # 数据与生成器一致
python -m pytest -q                  # 41 passed（离线 Chromium；无需网络）
python tests/manifest.py --check     # 文件清单哈希一致
python identify.py                   # brief / data / key 三列指纹
```

判定记录建议：按 §二 逐项填「是 / 否」，附失败用例名与证据文件；P0 项逐条复核；人工视觉项对照 `evidence/desktop-*.png`、`evidence/mobile-*.png` 与 `input/design/design-*.png`。
