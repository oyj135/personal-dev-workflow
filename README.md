# 个人 开发工作流

个人开发的可复用工作流文档与模板包，包含项目初始化 CLI 和文档自检工具。它帮助你让 AI 在明确的目标、范围与权限内参与需求梳理、开发、验证和交付，适用于多种技术栈与 AI 编程助手。

[查看流程图](#工作流概览) · [快速开始](#快速开始)

## 选择项目模式

初始化时要明确选择项目类型，因为两种模式会安装不同的启动流程和专属模板；CLI 不会根据目录内容替你猜测。

| 模式 | 适用场景 | 专属内容 |
|---|---|---|
| `new-project` | 从零开始的新项目 | 新项目启动流程、立项简报模板 |
| `existing-project` | 已有代码的项目，不论规模或是否已有 AI 规则 | 已有项目启动流程、项目地图模板 |

## 快速开始

需要 Node.js 22 或更高版本。npm 用户直接用 `npx`，不必克隆本仓库。在目标项目根目录运行：

```bash
# 新项目：先进入已经创建好的项目目录，再预览
npx personal-dev-workflow@latest init new-project --dry-run

# 已有代码的项目：在项目根目录预览
npx personal-dev-workflow@latest init existing-project --dry-run
```

确认预览的路径后，去掉 `--dry-run` 再运行对应命令以写入文件。如果从其他目录运行，可用 `--target` 指向一个已存在的项目目录：

```bash
npx personal-dev-workflow@latest init new-project --target "../my-project" --dry-run
```

`--target` 不会替你创建目录；省略时使用当前目录。`--dry-run` 只预检并显示计划写入的路径，不会改动文件。

### 交互式选择 Agent，也可以跳过

在交互终端运行下面的命令，可以按提示选择项目类型和 Agent：

```bash
npx personal-dev-workflow@latest init --dry-run
```

首次运行时，`npx` 可能会先询问是否安装 `personal-dev-workflow`；输入 `y` 后才会进入 CLI。省略项目模式时，CLI 会先询问新项目还是已有项目；省略 `--agents` 时，接着显示 Agent 菜单：

```text
可选：为所选 AI 工具生成专属入口；跳过后仍会继续初始化通用工作流。
  1. Codex
  2. Claude Code
  3. Cursor
  4. Gemini CLI
  5. GitHub Copilot
  6. OpenCode
  0. 跳过 Agent 入口（继续初始化）
选择 Agent（逗号分隔编号可多选；回车或 0 跳过 Agent 入口，q 取消初始化）：
```

按回车或输入 `0` 会跳过专属入口、继续初始化共用工作流；输入 `q` 会取消初始化。也可以逗号分隔选择多个 Agent，或通过 `--agents` 显式指定：

```bash
npx personal-dev-workflow@latest init existing-project --agents codex,claude --dry-run
```

支持 `codex`、`claude`、`cursor`、`gemini`、`copilot`、`opencode`、`all` 和 `none`。Codex 与 OpenCode 使用生成的根目录 `AGENTS.md`，其他工具按需生成对应入口文件。详细行为见[工具适配说明](adapters/tool-config.md)。

在非交互终端中必须显式指定项目模式；如果没有指定 `--agents`，只生成共用入口。所有参数与交互规则见[接入指南](docs/adoption.md)。

## 初始化会做什么

CLI 会安装共用工作流材料、生成业务项目根目录的 `AGENTS.md`，并加入上表对应的启动流程和专属模板。

已有文件冲突时，CLI 会停止而不覆盖目标文件。

## 工作流概览

只读咨询和独立的手动代码审查可以直接回复。需要修改项目时，从[新项目流程](docs/workflows/new-project.md)或[已有项目流程](docs/workflows/existing-project.md)进入日常迭代。

**CHG（Change）是一项改动的变更记录。** 图中按改动范围和风险选择记录方式，虚线表示按需执行的交付动作。

```mermaid
flowchart TD
    accTitle: 从项目启动到日常开发与交付
    accDescr: 新项目先确认目标，已有项目先核实现状。微改可免建 CHG，其他改动选用轻量或完整记录。核对授权后实现并验证，由你验收。对外发布或生产部署还需单独授权。
    newProject("新项目<br/>确认首版目标") --> scope["明确改动范围和验收标准"]
    existingProject("已有项目<br/>核实现状和检查基线") --> scope

    scope -->|符合微改条件| micro["免 CHG"]
    scope -->|单模块 L2 小改| lite["轻量 CHG"]
    scope -->|跨模块等其他改动| full["完整 CHG"]

    micro --> approval["核对本次执行授权"]
    lite --> approval
    full --> approval
    approval --> work["实现改动、验证并审查差异"]
    work --> result["汇报改动和验证结果"]
    result -->|必需检查通过| accept("由你验收")
    result -.->|满足条件且获授权| delivery("提交、推送或本地打包")
    accept -.->|获准后| release("发布制品或人工部署<br/>核验实际结果")

    classDef record fill:#eaf2ff,stroke:#527ab0,color:#17365d
    classDef human fill:#ddf6ea,stroke:#328063,color:#154c3b
    class micro,lite,full record
    class approval,accept human
```

交付流水线的十个节点可按任务选用或合并。你负责确认关键方案和对外操作，AI 复用仍然有效的批准和验证证据。实际权限由工具和运行环境控制。详见[原则索引](docs/shared/principles.md)。

### 如何选择变更记录

- **免 CHG**　修正一处错别字等符合微改条件的任务，直接在回复中说明改动和验证结果。
- **轻量 CHG**　适用于范围清楚的单模块低风险（L2）小功能、修复，以及需要跟踪的微改。
- **完整 CHG**　用于其余改动，例如跨模块重构、权限调整或数据迁移。

同一项改动持续更新同一份文件，例如 `docs/changes/CHG-001.md`，集中记录目标、范围、风险、验收与证据、批准依据和当前状态。轻量记录升级为完整记录时沿用原编号。详见[日常迭代](docs/shared/change-cycle.md#按改动大小裁剪)。

项目接入后，在业务项目根目录按需选择一条命令。默认生成完整记录，`--lite` 生成轻量记录。

```bash
python docs/scripts/wf.py new-change --title "本次真实目标" --risk L2 --output-dir docs/changes
python docs/scripts/wf.py new-change --lite --title "修复列表空状态文案" --type 缺陷 --risk L2 --output-dir docs/changes
```

用 `--output-dir` 明确指定记录目录。编号规则及自检范围见[接入指南](docs/adoption.md#创建变更记录)。

## 文档导航

| 内容 | 文档 |
|---|---|
| 初始化、手动接入、首次试跑 | [接入指南](docs/adoption.md) |
| 新项目从想法到首个可维护版本 | [新项目工作流](docs/workflows/new-project.md) |
| 已有项目中的功能、修复与重构 | [已有项目工作流](docs/workflows/existing-project.md) |
| 日常改动的定义、实现与验证 | [共享迭代流程](docs/shared/change-cycle.md) |
| 交付阶段与人工 Gate | [十节点交付流水线](docs/shared/pipeline.md) |
| 风险等级与动作授权 | [风险与权限](docs/shared/risk-and-permissions.md) |
| 项目文档模板的选取 | [模板索引](templates/README.md) |
| AI 工具入口与 Skills 素材 | [工具适配](adapters/tool-config.md) · [Skill 索引](adapters/skills/README.md) |
| 自动化与 GitHub PR 适配素材 | [自动化提示词](adapters/automations.md) · [PR 审查适配](adapters/github-review.md) |

## 接入后的工作流目录

```text
<业务项目>/
├── AGENTS.md                    # 共用 AI 协作入口
├── <所选 Agent 入口>             # 仅在选择对应 Agent 时生成
└── docs/
    ├── adoption.md              # 接入与试跑指南
    ├── shared/                  # 迭代、质量、Git、权限、发布等共用规范
    ├── workflows/
    │   └── <所选项目流程>.md     # new-project.md 或 existing-project.md
    ├── templates/               # 按需取用的项目文档模板
    ├── adapters/                # AI 工具、提示词、Skills 与自动化适配素材
    ├── scripts/
    │   └── wf.py                # 文档检查与变更记录脚手架
    ├── project.md               # 可选：项目事实档案
    ├── project-map.md            # 可选：已有项目摸底记录
    └── changes/                 # 可选：需要时创建变更记录
```

初始化只安装所选项目流程；`project.md`、`project-map.md` 和 `changes/` 等记录按需创建，不会自动生成。README、已有 AI 规则和项目档案保持原状。完整推荐结构见[接入指南](docs/adoption.md)。本项目采用 [MIT 许可证](LICENSE)。
