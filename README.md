# 个人 AI 辅助开发工作流

面向个人开发者的可复用工作流文档模板包，配有项目初始化 CLI 和文档自检工具。它帮助你让 AI 在明确范围和权限内参与需求梳理、开发、验证与交付；适用于多种技术栈，不要求采用特定 AI 客户端或部署方式。

本仓库维护的是规则、模板和必要工具，不是业务代码，也不是自动运行工作流的编排引擎。模板中的项目名称、命令和验收内容均为示例，必须替换为目标项目的真实事实。

## 快速开始

### 命令初始化

需要 Node.js 22 或更高版本。npm 包已发布，可直接通过 `npx` 运行，无需克隆本仓库。`--target` 必须指向已经存在的项目目录；先用 `--dry-run` 预览，确认后去掉该参数执行写入。

```bash
# 将路径替换为已存在的项目目录；路径相对于当前目录
npx personal-dev-workflow init new-project --target "../my-project" --agents codex --dry-run
npx personal-dev-workflow init existing-project --target "../my-existing-project" --agents codex --dry-run
```

选择 `new-project` 或 `existing-project` 其中一种。`--agents` 可选：支持 `codex`、`claude`、`cursor`、`gemini`、`copilot`、`opencode`，也可用 `all` 或 `none`。交互终端可以省略模式和 Agent 选择；非交互环境必须指定模式。确认预览后，使用同一命令并移除 `--dry-run`。

初始化会写入所选模式所需的共享规则、启动流程、模板和根目录 `AGENTS.md`，并按选择生成 AI 工具入口。它不会自动创建项目档案 `docs/project.md`，也不会安装 Skills、配置 MCP、CI、定时任务或权限。详细选项、冲突处理和手动接入步骤见[接入指南](docs/adoption.md)。

### 按需手动接入

已有项目需要保留现有文件，或不使用 Node.js 时，可按[接入指南](docs/adoption.md)手动选择并比较需要的文档和模板。不要把本仓库的 `AGENTS.md` 复制到业务项目；业务项目入口应从[AGENTS 模板](adapters/AGENTS.template.md)开始。

## 怎么使用这套工作流

1. 根据项目状态选择[新项目流程](docs/workflows/new-project.md)或[已有项目流程](docs/workflows/existing-project.md)。新项目从目标和首个可验收切片开始；已有项目先了解相关代码、规则和检查基线，再做本次改动。
2. 按需填写项目事实，并从[模板索引](templates/README.md)选择需要的模板。模板是素材，不必全部复制或填写。
3. 日常改动走[共享迭代流程](docs/shared/change-cycle.md)：明确目标、验收和范围，评估风险，分步实现，运行适用检查并审阅实际 diff。符合条件的微小改动可以不建变更记录。
4. 参考[交付流水线](docs/shared/pipeline.md)选择本次适用的节点。十个节点可以合并或裁剪，不代表每项改动都要创建十份文件或走完全部阶段。
5. 需要周期巡检或事件处理时，先阅读[自动化规范](docs/shared/automation.md)并定义运行契约；发现问题不等于获得修复授权。

权限与风险按[风险规范](docs/shared/risk-and-permissions.md)判断；测试通过、本人验收、合并和发布是不同状态。各文档遵循[原则索引](docs/shared/principles.md)中的 P1–P8。

接入后的项目需要建立变更记录时，可在项目根目录运行以下命令，并将输出目录指向项目自己的 `docs/changes/`：

```bash
python docs/scripts/wf.py new-change --title "本次改动" --type 功能 --risk L2 --output-dir docs/changes
```

必须指定目标项目的输出目录；不指定时，脚手架会写入工具包自己的 `changes/`，不会自动识别业务项目。更多接入细节见[接入指南](docs/adoption.md)。

## 文档导航

| 需要了解 | 从这里开始 |
|---|---|
| 复制、初始化、手动接入和首次试跑 | [接入指南](docs/adoption.md) |
| 新项目从想法到首个可维护版本 | [新项目流程](docs/workflows/new-project.md) |
| 给已有项目做功能、修复或重构 | [已有项目流程](docs/workflows/existing-project.md) |
| 一项改动的定义、实现、验证与交付 | [日常迭代](docs/shared/change-cycle.md) |
| 阶段、触发、产物和人工 Gate | [交付流水线](docs/shared/pipeline.md) |
| 风险等级与动作授权 | [风险与权限](docs/shared/risk-and-permissions.md) |
| 模板选择与使用条件 | [模板索引](templates/README.md) |
| AI 工具入口和最小权限参考 | [工具适配](adapters/tool-config.md) |
| 按节点调用的 Skill 素材 | [Skill 索引](adapters/skills/README.md) |
| 周期任务提示词（未启用） | [自动化提示词](adapters/automations.md) |
| 有 GitHub PR 时的可选适配 | [PR 审查适配](adapters/github-review.md) |

## 仓库开发与检查

以下命令在本仓库源码根目录运行。Python 工具使用标准库；初始化 CLI 要求 Node.js 22 或更高版本。

```bash
# 检查 Markdown 本地链接、占位符及模板和 Skill 元数据
python scripts/wf.py check

# Python 文档工具回归
python -m unittest discover -s scripts -p 'test_*.py' -v

# 初始化 CLI 回归
npm test
```

`check` 是文档结构自检，不代表业务项目命令、AI 客户端加载、自动化调度或生产部署已经验证。修改本仓库工具时，除 `check` 外还应运行相应工具回归。

## 仓库结构

| 路径 | 内容 |
|---|---|
| `docs/shared/` | 迭代、质量、Git、风险、发布、自动化等共享规范 |
| `docs/workflows/` | 新项目与已有项目的启动流程 |
| `templates/` | 按需使用的项目档案、变更、任务、发布等记录模板 |
| `adapters/` | AI 工具入口、提示词、Skill 与自动化适配素材 |
| `bin/` | Node.js 项目初始化 CLI |
| `scripts/` | Python 文档检查与变更记录工具 |
| `tests/` | 初始化 CLI 测试 |

根目录 [AGENTS.md](AGENTS.md) 只约束本模板仓库；复制到业务项目时使用 `adapters/AGENTS.template.md`。源码采用 [MIT 许可证](LICENSE)。
