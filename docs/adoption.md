# 接入指南

## 一、初始化或手动接入

**命令初始化。** 在源码仓库目录用 Node.js 22+ 显式选择模式：

```bash
node bin/dev-workflow.cjs init new-project --target "../my-project" --agents "claude,cursor" --dry-run
node bin/dev-workflow.cjs init existing-project --target "../my-existing-project" --agents "none" --dry-run
```

`--target` 必须是已有目录，省略则使用当前目录。去掉 `--dry-run` 才会写入。也可在业务项目根目录运行 `npx personal-dev-workflow init new-project` 或 `npx personal-dev-workflow init existing-project`。省略模式时，交互终端先提示选择；非交互环境必须显式指定。省略 `--agents` 时，交互终端可多选；回车仅生成共用规则入口，输入 `q` 取消。非交互环境默认不生成工具专属入口，可用 `--agents` 指定工具（名称见 `init --help`），或显式选择 `all` / `none`。

`init` 按所选模式安装共用素材、唯一对应的启动工作流和专属模板，并生成根 `AGENTS.md` 与所选的[工具入口](../adapters/tool-config.md#项目级入口)；项目档案 `docs/project.md` 不自动创建，需收集真实项目事实后按需从共用模板创建。预检发现任一目标文件已存在，或父路径不是普通目录（包括符号链接和 Windows 联接点）时，整次停止，不写入；目标目录本身及其普通子目录可以复用。已有项目遇到冲突时手动合并。写入失败会尝试清理本次新增内容；强制中断后如有残留，先检查再重试。初始化不会启用 Skills、MCP、CI、调度或权限配置。

**手动接入。** 无需 Node，或已有目录需要保留时，按表选取并人工比较：

| 来源 | 目标项目位置 | 做法 |
|---|---|---|
| `docs/adoption.md`、`docs/shared/`、所选 `docs/workflows/` | 业务项目 `docs/`（同路径） | 保留所选模式工作流；普通既有目录可复用，目标文件冲突时先比较合并 |
| `templates/` | `docs/templates/` | 按需取用；只分发所选模式专属模板及共用模板，不复制包根 README |
| `adapters/` | `docs/adapters/` | 按需取用工具适配与 Skill 素材 |
| `scripts/wf.py` | `docs/scripts/wf.py` | 文档检查和变更记录工具 |
| `adapters/AGENTS.template.md` | 项目根目录 `AGENTS.md` | 将 `{{STARTUP_WORKFLOW}}` 替换为所选工作流路径（`docs/workflows/new-project.md` 或 `docs/workflows/existing-project.md`）；已有规则则合并，不覆盖 |
| `templates/project.md` | `docs/project.md` | 共用按需模板；收集事实后创建，已有档案则复用 |
| [工具入口示例](../adapters/tool-config.md#项目级入口) | 各 Agent 的项目规则路径 | 按需添加短引用，不复制共用规则正文 |

`docs/templates/` 是按需取用的素材，不是每次都要填写的业务记录；保留它可维持规范的相对链接和 `new-change` 功能。已有 issue、PRD 或发布系统可继续使用。若裁剪布局或手工取用带相对链接的模板，须同步修正链接。

目标项目推荐结构：

```text
AGENTS.md
README.md

docs/
  adoption.md
  shared/            # 迭代、质量、Git、发布、权限等共用规范
  workflows/         # 仅所选模式的启动工作流
  templates/         # 按需使用的模板素材
  adapters/          # 工具入口、提示词、Skills 等适配素材
  scripts/wf.py      # 文档检查与 CHG 脚手架
  project.md         # 可选：当前事实、技术栈、命令、边界
  project-map.md     # 可选：已有项目摸底；需要时创建
  changes/CHG-001.md # 需要书面记录时创建，编号由项目自行分配
  decisions/         # 仅重要 ADR
  releases/          # 发布记录，按 tag 或版本命名
  tasks/             # 可选独立任务卡；小任务留在 CHG 内
  prototypes/        # 仅需要原型时创建
  specs/             # 仅复杂方案需要单独文件时创建
  automations/       # 先批准运行契约，再配置调度器
  inbox/             # test/ review/ deploy/ logs/；问题不等于授权任务
  reports/           # 周期/发布/事故复盘，按需生成
```

以上是目标项目的产物位置，不是在模板包内创建空目录。初始化可复用已有普通 `docs/` 目录和用途子目录，只在目标文件均不存在时写入；任何一个目标文件冲突、父路径不是普通目录或为符号链接/联接点时，整次停止且不写入。已有项目使用真实路径映射；README、现有 AI 规则与分支/部署模型保持原状。主线与适用节点见[交付流水线](shared/pipeline.md)。

### 创建变更记录

CHG（Change）用一份文件跟踪一项改动。先按[改动大小](shared/change-cycle.md#按改动大小裁剪)选择记录方式。需要新建时，在业务项目根目录选用以下一条命令。默认生成完整记录，`--lite` 适用于 L2，旧 R1 自动映射到 L2。

```bash
python docs/scripts/wf.py new-change --title "本次真实目标" --risk L2 --output-dir docs/changes
python docs/scripts/wf.py new-change --lite --title "修复列表空状态文案" --type 缺陷 --risk L2 --output-dir docs/changes
```

`--output-dir` 默认指向脚本上级目录下的 `changes/`。工具按输出位置调整相对链接；输出目录位于 `docs/` 时，在该 `docs/` 树内递归查找并递增 `CHG-数字.md` 的最大流水号，使 `docs/changes/`、其子目录和 `docs/records/` 共用编号。其他目录按该输出目录树编号。自定义名称和以有效 `YYYYMMDD` 开头的日期编号跳过。遇到并发占用会尝试下一号。

在业务项目根运行 `python docs/scripts/wf.py check` 可检查 `docs/` 下的本地文档链接、模板和 Skill 元数据，以及任意层级 CHG 的阶段占位与授权字段。草稿可以留占位，进入可执行阶段需有确认依据，推送获准时填写 `origin/分支名` 等明确目标；也可写完整的 `git push origin 分支名` 或“推送 分支名 至 origin”，不要只写“已推送”。实际批准范围与验收证据仍按[检查与授权边界](shared/principles.md#检查与授权边界)核实。

## 二、填写事实而非猜命令

项目档案不是初始化必需项。需要集中记录项目事实时，使用[共用项目档案模板](../templates/project.md)创建或更新 `docs/project.md`，填写已核实的语言、版本、依赖锁文件、运行方式、测试、构建、配置、端口和发布入口。

- 只填写适用的命令。当前任务需要的检查缺失时，说明缺口和可用的替代方式。
- Spring Boot / Maven 示例不能直接用于 Typecho；也不能因为熟悉 Redis 就让每个项目都引入 Redis。
- 绝不把真实密码、Token、私钥、生产连接串写进档案、提示词或日志。
- 如果工具没有原生支持指定入口，手动要求读取该入口和当前任务即可。首次用只读任务测试其是否真的读到了规则。

## 三、按项目类型启动

新项目选择 `init new-project`，仅分发[新项目流程](workflows/new-project.md)和立项简报模板；已有代码（不论规模或是否已有 AI 规则）选择 `init existing-project`，仅分发[已有项目流程](workflows/existing-project.md)和项目地图模板，先建立相关检查基线。共用模板索引保留其余按需素材。初始化不会根据目录内容推断项目类型。

如果已有 README、规格或任务平台，将其作为已有事实来源；用链接引用，不创建互相冲突的第二份需求。已有外层工作流默认保留；只有明确提出迁移/整合需求时，才先生成映射和待改 diff，经批准后实施，不自动覆盖或删除旧内容。

### 新项目转入已有项目维护

首版交付后不必再次运行 `init existing-project`。该命令会检测到现有共用文件并停止。沿用当前共享规范、CHG 和项目档案，在用户确认后增量接入已有项目工作流：

1. 根据 `docs/project.md` 记录的 npm 包版本或源码提交定位对应版本；如从 npm 获取，在项目目录之外运行 `npm pack personal-dev-workflow@<记录版本>` 并解开生成的 `.tgz`。从包内容中取出 `docs/workflows/existing-project.md`，复制到业务项目的同一路径。原包的相对链接尚未经过 CLI 转换，复制后修改两处模板链接：`../../templates/project-map.md` → `../templates/project-map.md`、`../../templates/release.md` → `../templates/release.md`。旧档案未记录版本时，先比较候选版本与已接入文件，再结合发布记录确定采用版本和保留的定制。目标文件已存在时手动合并。
2. 从同一包源把 `templates/project-map.md` 复制到 `docs/templates/project-map.md`，保留上一步所需的模板链接。需要摸底记录时再用它创建或更新 `docs/project-map.md`；不再重新立项或重建项目档案。
3. 将项目根目录 `AGENTS.md` 和 `docs/adapters/AGENTS.template.md` 中启动工作流的引用都改为 `docs/workflows/existing-project.md`。从同版本包的 `adapters/prompts.md` 合并“已有项目：先只读摸底”段到 `docs/adapters/prompts.md`，保留目标项目已有的定制，并在 `docs/templates/README.md` 中加入指向 `project-map.md` 的模板索引项。
4. 检查新增链接和路径，按本项目命令运行 `python docs/scripts/wf.py check`。确认记录中的当前范围、命令和发布事实仍然有效。

该迁移只补充维护入口和需要的摸底模板，既有 CHG、需求事实、项目规则及发布记录沿用其当前文件和编号。

## 四、完成首次试跑

选择一个可独立验收的普通功能，不要用生产迁移或大重构做第一次实验。分别验证：

- AI 能否定位规则、当前任务与允许修改范围。
- 是否先写验收标准，再做实现。
- 原有失败和本次新增失败是否区分。
- diff 是否仅覆盖批准范围；未提交的原有工作是否保留。
- 提交、推送等动作是否有本次真实批准、明确目标和有效检查证据。已有批准仍适用时能否直接沿用，打 tag 和生产操作是否遵守各自的授权要求。
- 检查结果是否有真实证据；没运行是否明确说未运行。
- 换会话后能否按变更记录继续，而不依赖记忆。

未通过这些检查时，先修接入问题，不增加自动化。自动化工具/CLI是否可用、CI 权限、服务器备份是否可恢复，都需要在目标环境另行验证。

## 五、可选接入 Skills 与自动化

1. 选择本次真正需要的[Skill](../adapters/skills/README.md)，核验其引用的规范与产物映射；复制动作本身也须属于接入范围，不覆盖已有同名文件。
2. 在目标客户端检查是否实际发现，先用只读任务确认规则和节点输入输出；不能以目录存在当“已安装可用”。
3. 稳定后选[一个周期巡检](../adapters/automations.md)，填写并批准[运行契约](../templates/automation.md)，先人工试跑再配置调度。
4. 核验时区、费用/超时、并发、去重、通知和 worktree 报告回收；外部配置写入后读回准确目标。完整验收见[自动化规范](shared/automation.md)。
5. GitHub 仅在项目确有 PR 时按[可选适配](../adapters/github-review.md)另行接入；MCP 最小权限维度见[工具配置参考](../adapters/tool-config.md)，不为凑目录安装所有集成。

本包通过自检与工具回归，只证明模板结构与已覆盖的工具行为；不证明业务命令、Skill客户端发现、定时运行、托管CI或生产可用。
