# Job Hunt Copilot

> 一个 Claude Code 插件：你的专属求职助手。把项目历程沉淀成素材库，按不同岗位和 JD 反复重组叙事——
> 定制简历、写求职信、生成面试讲稿、陪练模拟面试、跟踪投递，还能**分析本地代码仓库自动生成高密度简历项目介绍**。
> 交付 `.docx`（可编辑）与 **XeLaTeX 单页 PDF**（精排终版），全部用自带 Python 脚本生成，不依赖外部托管环境。

## 安装

作为 Claude Code 插件市场安装：

```
/plugin marketplace add MaxQian888/job-hunt-copilot
/plugin install job-hunt-copilot
```

安装后，直接对 Claude 说求职相关需求即可触发（见下方能力清单）。

## 能力一览（10 个模块）

| # | 模块 | 一句话 |
|---|---|---|
| 1 | JD 匹配分析 | 项目相关度排序 + ATS 关键词覆盖/缺口 |
| 2 | 简历定制 | 针对单个 JD 重挑项目、改措辞、出文件 |
| 3 | 求职信 | 用真实项目故事回答"为什么是我+为什么是你们" |
| 4 | 项目叙事重构 | 同一项目按产品/运营/研发/管理角度重组 |
| 5 | 项目讲稿 | 面试口述用的 90–120 秒 JD 定制讲稿（双语） |
| 6 | 项目录入 | 把手动提供的素材按模板提炼进项目库 |
| 7 | 模拟面试 | 选风格/类型后一题题陪练，最后复盘 |
| 8 | 投递追踪 | 单一数据源记录进度、渲染求职看板 |
| 9 | 多方向简历批量 | 一轮确认后，按前端/后端/客户端等多方向各出一份 |
| 10 | 项目分析与介绍生成 | 分析本地代码仓库 → 高密度、可量化的简历项目介绍 |

## 仓库结构

```
job-hunt-copilot/
├── .claude-plugin/
│   ├── plugin.json            # 插件清单
│   └── marketplace.json       # 市场清单（支持 /plugin marketplace add）
├── skills/
│   └── job-hunt-copilot/      # 技能本体
│       ├── SKILL.md           # 主文件：10 个模块 + 触发规则
│       ├── README.md          # 技能详细文档与快速上手
│       ├── references/        # 按需加载的规范（方向 catalog、项目介绍格式）
│       ├── resources/         # 素材库模板 + LaTeX 简历模板
│       ├── scripts/           # 5 个交付脚本（docx / pdf / 仓库扫描 / JD 匹配 / 投递）
│       └── tests/             # stdlib unittest 冒烟测试
├── LICENSE                    # MIT
└── README.md                  # 本文件
```

技能的详细用法、脚本说明与快速上手见 [`skills/job-hunt-copilot/README.md`](skills/job-hunt-copilot/README.md)。

## 运行要求

- **Python 3.8+**；`python-docx` 由出 docx 的脚本缺失时自动安装。
- **XeLaTeX**（仅出 PDF 时需要）：装一个 TeX 发行版即可（Windows: MiKTeX / TeX Live，macOS: MacTeX，Linux: `texlive-xetex` + `texlive-lang-chinese`）。
- `git`（仅"项目分析"统计你本人提交时需要）。

## 隐私须知

- 仓库自带的 `resources/` 是**空白模板**与**虚构示例**，不含任何真实个人信息。
- 你填入的简历/项目素材属于你的私人数据。投递追踪数据 `resources/applications.json` 已被 `.gitignore` 排除；
  若你在 fork 里填入真实简历，请勿将含 PII 的改动提交到公开仓库。
- 生成的 `.docx` / `.pdf` 产物也已被 `.gitignore` 排除。

## License

[MIT](LICENSE) © 2026 Max Qian
