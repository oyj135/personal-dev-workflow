# 个人 AI 辅助开发工作流

本包不维护版本号：改动以 Git 提交记录为准。

面向个人全栈开发者：AI 深度参与，规则与工具解耦；以稳定、易维护、方便复用为目标。支持 Java、Python、PHP/Typecho、前端应用等技术栈；部署以 VPS + Docker Compose 为主要场景，但不强制容器化。

## 从哪里开始

- **查看以参考文章改造后的完整主线** → [十节点交付流水线](docs/shared/pipeline.md)。
- **让 AI 定期巡检、收拢问题而不擅自修复** → [触发与 Inbox](docs/shared/automation.md)。

- **从零创建项目** → [新项目工作流](docs/workflows/new-project.md)。
- **给已有代码增加功能、修复问题或做重构** → [老项目工作流](docs/workflows/existing-project.md)。
- **不知道如何复制使用** → [接入指南](docs/adoption.md)。
- **开始一次具体改动** → [日常迭代流程](docs/shared/change-cycle.md)。
- **换 AI 工具 / 中断后续做** → [AI 协作与交接](docs/shared/ai-collaboration.md)。

两条工作流独立描述启动步骤，共用迭代、质量和发布规则，避免复制维护同一规范。新项目首版交付后转入老项目流程；同一老项目不必每次全仓库摸底，只补充本次相关变化。

## 最小使用路径

1. 阅读接入指南，建立项目档案，填写真实运行和验证命令。
2. 按新/老项目入口完成启动或摸底，不强行补齐所有历史文档。
3. 复制一份变更记录，写清目标、非目标、验收标准、风险和任务。
4. 以 **L0–L4** 判断实际动作风险，填好任务的自动化等级与授权包（commit / push / tag / 打包）；AI 在批准范围内实现并验证，本人检查实际 diff 和验收结果。生产高风险动作仅人工执行。
5. 需要发布时做发布检查；发现重复摩擦时调整流程。

小改动只需一份短变更记录（或用 [轻量变更模板](templates/change-lite.md)）。高风险改动增加方案、恢复准备和明确批准。**不用每次创建全部模板，不用每次都走全部阶段。**

## 交付流水线主线

```text
需求判断 → 确认需求与验收 → 原型设计（如适用） → 技术方案 → 任务拆解
    → 批准后实现 → 测试联调 → 代码审查 → 部署准备/人工上线 → 日志排查 → 复盘
```

新项目从需求判断起步，老项目从相关摸底和本次变更切入。每个节点的触发、输入、动作、产物和人工 Gate 统一见[流水线规范](docs/shared/pipeline.md)。定时/事件发现先进入 Inbox，由本人判断是否转任务，不直接授权修复。测试通过、本人验收、合并、发布是不同状态。

已准备十个[薄 Skill](adapters/skills/README.md)、[四类周期任务提示词](adapters/automations.md)和[可选 PR 审查适配](adapters/github-review.md)。这些都是待接入素材，不是已安装的运行系统；先手动跑通一个节点，再启用所需自动化。

## 自检与打包

本包提供单一工具入口（Python 3.9+，仅用标准库，不联网；`check`只读，`pack`写dist，`new-change`仅新建指定目录中的CHG）：

```bash
python scripts/wf.py check        # 链接、占位符、模板与 Skill front matter
python -m unittest discover -s scripts -p 'test_*.py' -v
python scripts/wf.py pack         # 生成 dist/*.zip + sha256 + 校验记录
python scripts/wf.py new-change --title "增加文章目录" --type 功能 --risk L2 --output-dir /目标项目/docs/changes
```

`check` 与 `pack` 失败以非零退出码结束，可直接接入将来的 CI。`pack` 以日期命名产物（如 `personal-dev-workflow-20261206.zip`），不依赖版本号，并做复制测试与逐文件回读比对。
`--output-dir` 必须替换成真实目标路径（Windows 用 `D:/项目/docs/changes`）；不传时仍写模板包自己的 `changes/`，并非业务项目。生成时会调整模板相对链接。旧 `--risk R0…R3` 兼容映射，但新记录统一输出 L 值。

## 目录结构

```
personal-dev-workflow/
├── README.md
├── AGENTS.md
├── docs/
│   ├── adoption.md
│   ├── workflows/
│   └── shared/
├── templates/
├── adapters/
└── scripts/
```

- **`README.md`**：唯一入口。选路径、看最小流程、查导航；本包没有第二个总入口。
- **`AGENTS.md`**：本仓库自用的 AI 约束入口。限定 AI 在此文档包内的阅读顺序、事实边界与执行规则；复制到业务项目时改用 `adapters/AGENTS.template.md`。
- **`docs/adoption.md`**：接入。如何复制进项目、复制后链接如何适配、首次试跑做什么；不确定怎么用时从这里开始。
- **`docs/workflows/`**：一次性启动路径。新项目从 0 到 1、老项目先摸底再改；只在项目启动阶段读，不参与日常改动。
- **`docs/shared/`**：反复使用的规则。迭代闭环、Git、质量、发布、风险、AI 协作、复盘，外加原则索引；每次改动都查这里。
- **`templates/`**：填空载体。变更、任务卡、巡检报告、自动化契约等记录模板与索引；需要留下书面记录时取用，不必每次全部创建。
- **`adapters/`**：给 AI 工具的接入层。根目录入口、调用话术、最小权限配置参考、十个 Skill 素材、周期任务与可选 PR 适配；接入或换工具时读。
- **`scripts/`**：本地工具。链接与占位符校验、打包、变更记录脚手架，单一 Python 入口；提交前与分发前运行。

`docs/` 内部按使用频次划分：`workflows/` 在项目启动时读一次，`shared/` 在每次改动时查。两者不重复描述同一规则——启动步骤引用共享规范，不复制正文。

## 内容导航

| 内容 | 路径 |
|---|---|
| 复制、适配与首次试跑 | [接入指南](docs/adoption.md) |
| 十节点、六层落地与人工 Gate | [交付流水线](docs/shared/pipeline.md) |
| 三类触发、运行契约与 Inbox 分流 | [自动化规范](docs/shared/automation.md) |
| 新项目从 0 到 1 | [新项目](docs/workflows/new-project.md) |
| 老项目接入与持续维护 | [老项目](docs/workflows/existing-project.md) |
| 每次变更的闭环 | [日常迭代](docs/shared/change-cycle.md) |
| 原则索引（单一权威源） | [原则索引](docs/shared/principles.md) |
| 分支、提交、合并、冲突与 tag | [Git 规范](docs/shared/git.md) |
| 权限和风险 | [风险边界](docs/shared/risk-and-permissions.md) |
| 测试、审查、完成定义 | [质量规范](docs/shared/quality.md) |
| Compose 发布、恢复和运维 | [发布规范](docs/shared/release.md) |
| AI 入口和上下文交接 | [AI 协作](docs/shared/ai-collaboration.md) |
| 复盘与开源准备 | [持续改进](docs/shared/improvement.md) |
| 填空材料 | [模板索引](templates/README.md)（含[轻量变更](templates/change-lite.md)） |
| 本仓库的 AI 约束 | [AGENTS.md](AGENTS.md) |
| 给业务项目的 AI 入口 | [AGENTS 模板](adapters/AGENTS.template.md) |
| 各工具权限最小配置 | [工具配置示例](adapters/tool-config.md) |
| 手动调用 AI 的话术 | [提示词](adapters/prompts.md) |
| 十个按节点调用的 Skill 素材 | [Skill 索引](adapters/skills/README.md) |
| 四类周期任务（未启用） | [自动化提示词](adapters/automations.md) |
| 可选 GitHub 审查（未启用） | [PR 适配](adapters/github-review.md) |

## 边界

这是文档模板包，不是编排引擎。创建目录或 AGENTS.md 不会自动运行任务、测试或部署；本包未安装 Skills、MCP、定时任务或 CI，没有修改任何业务项目。工具原生读取规则因产品而异，按接入指南验证。

模板中的项目名、需求和命令是填空示例，不代表已读取你的仓库，也不是实际测试或部署结果。真实项目试跑与服务器验证尚未完成。未选择许可证，不代表已经授予公开再分发许可；公开前先确认来源和授权。
