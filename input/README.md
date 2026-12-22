# 输入素材说明（发给做题者）

本目录是「七日银幕」题目的全部输入；不含参考实现。`reference/`、`rubric.md`、`tests/`、`evidence/` 由验收方持有。

```
input/
├── README.md              本文件：素材怎么用
├── generate.py            确定性生成器：重建 input/data/* 与 reference/data.js；--check 校验一致
├── data/
│   ├── box-office.csv     原始数据：56 行（8 片 × 7 天）× 5 列
│   ├── films.json         8 部虚构影片元数据（片名/类型/评分/导演/宣传语/备注）
│   ├── meta.json          档期、日期、单位、座位数、虚构声明
│   └── README.md          数据字典与全部口径（公式/舍入/排名/份额/撤档/边界）
└── design/
    ├── tokens.json        视觉与动效 token（颜色/字号/间距/动效/断点/导出尺寸）
    ├── design-notes.md    布局、编码、动效、响应式、无障碍的权威说明
    ├── design-desktop.png 1440×960 默认视图（日榜·初一）视觉目标参考
    ├── design-mobile.png  390×844 默认视图视觉目标参考
    └── make_design.py     从 reference/ 重建两张设计稿（--check 校验字节一致）
```

## 怎么用

1. **先读 `brief.md`**：三轮演进（R1–R3）+ §4 验收契约；§4 是自动验收的依据（DOM、动效、导出、URL、响应式）。
2. **数据与口径**：`input/data/README.md` 给出 5 个原始字段与全部派生公式、舍入、并列/撤档/份额边界；`input/data/*` 是唯一数据源，**不要手改**，也不要把派生值预存进数据文件。
3. **视觉与动效**：以 `input/design/tokens.json` 与 `design-notes.md` 为准；两张 PNG 是默认视图的视觉目标参考。
4. **交付**：一个离线单页作品（HTML + CSS + JS）+ 运行说明；建议附 `tests/` 与 `evidence/`（实跑输出、截图、导出样例、哈希清单）。运行只需桌面 Chromium，`file://` 直开，零构建、零网络。
5. **自测**：至少覆盖 `brief.md` §4 的每条契约；数据与派生值建议用独立脚本复算（不要只测自己的实现）；动效建议用可控时钟或中帧断言（如 600ms 过渡在 150ms/450ms 的进度、打断后从当前帧继续）。
6. **合规**：全部内容原创/可追溯；不得替换为真实票房/真实影片/个人信息；授权需覆盖 AI 模型训练、评测与改写加工。

## 数据与口径的权威顺序

`brief.md` §4.1–4.4 = `input/data/README.md` > `input/design/design-notes.md` > `tokens.json` > 设计稿 PNG。

## 复现命令（包根）

```bash
python input/generate.py --check     # 校验数据与生成器一致（不写盘）
python input/generate.py             # 重建 input/data/* 与 reference/data.js
python input/design/make_design.py   # 重建两张设计稿（需 Playwright + Chromium）
```

## 来源与授权

见仓库 `SOURCES.md` 与 `LICENSE`：全部影片、主创、票房、场次与文案为原创虚构；正式交付后 MIT 授权覆盖 AI 模型训练、评测与改写加工；无真实数据、无第三方素材、无外链。
