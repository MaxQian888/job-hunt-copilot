# Job Hunt Copilot

一个 Claude skill：你的专属求职助手。把你的项目历程沉淀成素材库，按不同岗位和 JD 反复重组叙事——
定制简历、写求职信、生成面试讲稿、陪练模拟面试、跟踪投递进度。所有 `.docx` 交付都用自带 Python 脚本
生成，不依赖任何外部托管环境。

## 它解决什么问题

求职后期同时投十几个岗位，每个岗位都要重挑项目、改措辞、调结构，靠手工既慢又容易做飘、丢条目。
本 skill 把"可量化、确定性"的环节（JD 关键词覆盖、项目相关度排序、投递看板、Markdown→docx）固化成脚本，
把"需要判断力"的环节（挑哪些项目、怎么重组叙事）留给模型，配上你的真实素材库，稳定产出定制化求职材料。

## 仓库结构

```
job-hunt-copilot/
├── SKILL.md                       # skill 主文件：10 个功能模块 + 触发规则
├── README.md                      # 本文件（人类可读）
├── references/
│   ├── role_directions.md         # 岗位方向 catalog（多方向简历生成的依据）
│   └── project_intro_format.md    # 项目介绍标准格式规范（高密度技术风格 + 红线）
├── resources/                     # 你的素材库（填你自己的内容）
│   ├── self_profile.md            # 个人背景档案
│   ├── resume_base.md             # 基础简历（全量版本）
│   ├── project_template.md        # 项目录入模板
│   ├── resume_template.tex        # 单页 PDF 简历模板（XeLaTeX，填 % FILL 区块）
│   └── projects/                  # 项目历程库（一个项目一个 .md）
│       └── 示例项目_可删除.md      # 填写示例，看完可删
├── scripts/                       # 自带脚本（用 python 直接调用）
│   ├── build_docx.py              # Markdown → 排版整洁的 .docx
│   ├── build_pdf.py               # 填好的 .tex → 单页 PDF（XeLaTeX）
│   ├── scan_repo.py               # 扫描本地仓库 → 写项目介绍所需的确定性事实
│   ├── analyze_jd_match.py        # JD ↔ 项目库匹配 + ATS 关键词覆盖
│   └── track_application.py       # 投递记录增改查 + 求职看板
└── tests/                         # 脚本冒烟测试（stdlib unittest）
```

> `resources/applications.json`（投递记录）不需要预先创建，第一次用投递追踪时由脚本自动生成。

## 快速上手

1. **填素材库**（也可以直接把简历/项目文档发给 Claude，说「帮我整理进 resume_base / 录入项目」）：
   - `resources/self_profile.md` — 基本背景、技能、求职偏好
   - `resources/resume_base.md` — 你最完整的历史简历，全量放入不用筛选
   - `resources/projects/` — 每个项目复制 `project_template.md` 填一份；`示例项目_可删除.md` 看完可删
2. **开始用**：直接对 Claude 说你的需求，例如：
   - 「帮我看看这个 JD 我能不能过 ATS」（模块一）
   - 「针对这个岗位帮我改简历」（模块二）
   - 「帮我写求职信 / 项目讲稿」（模块三 / 五）
   - 「给前端、后端各生成一份简历」（模块九 ← 多方向批量）
   - 「分析这个代码仓库，把它写成简历项目」（模块十 ← 项目分析）
   - 「模拟面试」（模块七）
   - 「记一下我今天投了字节的 AI 产品岗」（模块八）

## 脚本速查

| 脚本 | 用途 | 示例 |
|---|---|---|
| `scripts/build_docx.py` | Markdown → `.docx`（简历/求职信/讲稿） | `python scripts/build_docx.py --in resume.md --out resume.docx --style resume` |
| `scripts/build_pdf.py` | 填好的 `.tex` → 单页 PDF（XeLaTeX） | `python scripts/build_pdf.py --in resume_filled.tex --out resume.pdf` |
| `scripts/scan_repo.py` | 扫描本地仓库，输出写项目介绍的确定性事实 | `python scripts/scan_repo.py --path ../my-project --author 我` |
| `scripts/analyze_jd_match.py` | JD ↔ 项目库匹配，项目排序 + 关键词覆盖/缺口 | `python scripts/analyze_jd_match.py --jd-text "..." --projects resources/projects` |
| `scripts/track_application.py` | 投递记录增改查 + 看板 | `python scripts/track_application.py board` |

`build_docx.py` 的 `--style` 有三档：`resume`（紧凑单页）/ `letter`（求职信宽行距）/ `pitch`（讲稿）。
出**精排单页 PDF** 时走 `resume_template.tex`（填 `% FILL` 区块）→ `build_pdf.py`，格式见 `references/project_intro_format.md`。

## 功能模块概览（详见 `SKILL.md`）

1. **JD 匹配分析** — 拿到 JD 先算项目相关度排序与 ATS 关键词覆盖/缺口
2. **简历定制** — 针对单个 JD 重挑项目、改措辞、出 `.docx`
3. **求职信 / Cover Letter** — 用 1-2 个真实项目故事回答"为什么是我+为什么是你们"
4. **项目叙事重构** — 同一项目按产品/运营/研发/管理角度重组
5. **项目讲稿生成** — 为面试口述生成 90-120 秒 JD 定制讲稿（双语）
6. **项目文件录入** — 把原始素材按模板提炼进项目库
7. **模拟面试** — 选风格/类型后一题一题陪练，最后复盘
8. **投递追踪 / 求职看板** — 单一数据源记录进度，渲染看板
9. **多方向简历批量生成** — 一轮确认后，按前端/后端/客户端等多个方向各出一份定制简历
10. **项目分析与介绍生成** — 分析一个本地代码仓库，按标准格式写出高密度、可量化的简历项目介绍

## 运行要求

- Python 3.8+
- `python-docx`：`build_docx.py` 在缺失时会自动 `pip install`，无需手动准备
- **XeLaTeX**（仅出 PDF 时需要）：`build_pdf.py` 依赖 `latexmk` / `xelatex`。装一个 TeX 发行版即可——
  Windows: [MiKTeX](https://miktex.org) 或 TeX Live；macOS: MacTeX；Linux: `texlive-xetex` + `texlive-lang-chinese`。
  不出 PDF 则无需安装。
- `scan_repo.py` 的 git 统计需要 `git` 在 PATH 中（非 git 仓库会自动跳过该项）。
- 所有脚本都已把 stdout/stderr 重配为 UTF-8，在 Windows GBK 控制台也不会乱码

## 运行测试

```bash
cd job-hunt-copilot
python -m unittest discover -s tests -v
```

测试只依赖标准库；`test_build_docx` 首次运行会触发 `python-docx` 自动安装。
