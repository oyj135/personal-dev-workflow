# 个人 开发工作流

个人开发的可复用工作流文档与模板包，包含项目初始化 CLI 和文档自检工具。它帮助你让 AI 在明确的目标、范围与权限内参与需求梳理、开发、验证和交付，适用于多种技术栈与 AI 编程助手。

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

先根据项目状态选择[新项目流程](docs/workflows/new-project.md)或[已有项目流程](docs/workflows/existing-project.md)，再按当前任务选取需要的共享规范和模板。日常改动以目标、范围、验收、风险和验证证据为中心；交付流水线的十个节点可以按任务裁剪或合并，不要求每次都创建十份文档。

工作流强调从证据出发、先识别项目现状、按风险处理权限，并由人确认关键方案和外部副作用。原则定义集中在[原则索引](docs/shared/principles.md)；这里的文档规则是工作指导，不是文件系统或命令权限隔离。

**CHG（Change）是一项改动的变更记录。** 例如 `docs/changes/CHG-001.md` 集中记录目标、范围、风险、验收与证据、批准依据和当前状态。符合条件的微小改动可直接验证并回复。边界清楚的单模块 L2 小功能和修复可选轻量记录，跨模块或较高风险改动使用完整记录。详见[日常迭代](docs/shared/change-cycle.md#按改动大小裁剪)。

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
