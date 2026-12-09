# 接入指南

## 一、初始化或手动接入

**命令初始化。** 当前未发布到 npm；在源码仓库目录用 Node.js 22+ 执行：

```bash
node bin/dev-workflow.cjs init --target "../my-project" --agents "claude,cursor" --dry-run
```

`--target` 必须是已有目录，省略则使用当前目录。去掉 `--dry-run` 才会写入。发布后可在业务项目根目录运行 `npx personal-dev-workflow init`。省略 `--agents` 时，交互终端可多选；回车仅生成共用入口，输入 `q` 取消。非交互环境默认只生成共用入口，可用 `--agents` 指定工具（名称见 `init --help`），或显式选择 `all` / `none`。

`init` 安装工作流素材，并生成根 `AGENTS.md`、`docs/project.md` 和所选的[工具入口](../adapters/tool-config.md#项目级入口)。预检发现目标已存在或下级父路径不是普通目录（包括符号链接和 Windows 联接点）时，整次停止，不写入。已有项目遇到冲突时手动合并。写入失败会尝试清理本次新增内容；强制中断后如有残留，先检查再重试。初始化不会启用 Skills、MCP、CI、调度或权限配置。

**手动接入。** 无需 Node，或已有目录需要保留时，按表选取并人工比较：

| 来源 | 目标项目位置 | 做法 |
|---|---|---|
| 工作流的 `README.md`、`docs/`、`templates/`、`adapters/`、`scripts/wf.py` | `docs/dev-workflow/` | 保留内部层级；不复制源码仓库的根 `AGENTS.md`、Git 元数据或测试，不替换业务 README |
| `adapters/AGENTS.template.md` | 项目根目录 `AGENTS.md` | 按项目填写；已有规则则合并，不覆盖 |
| `templates/project.md` | `docs/project.md` | 按事实填写；已有档案则复用 |
| [工具入口示例](../adapters/tool-config.md#项目级入口) | 各 Agent 的项目规则路径 | 按需添加短引用，不复制共用规则正文 |

`templates/` 是按需取用的素材，不是每次都要填写的业务记录；保留它可维持规范的相对链接和 `new-change` 功能。已有 issue、PRD 或发布系统可继续使用。若裁剪布局或手工取用带相对链接的模板，须同步修正链接。

目标项目推荐结构：

```text
AGENTS.md
README.md
docs/
  dev-workflow/       # 方法和模板，不放每次运行的海量输出
  project.md          # 当前事实：技术栈、命令、边界
  project-map.md      # 老项目摸底；新项目可随开发补充
  changes/CHG-001.md  # 需要书面记录时创建，编号由项目自行分配
  decisions/         # 仅重要 ADR
  releases/          # 发布记录，按 tag 或版本命名
  tasks/             # 可选独立任务卡；小任务留在 CHG 内
  prototypes/        # 仅需要原型时创建
  specs/             # 仅复杂方案需要单独文件时创建
  automations/       # 先批准运行契约，再配置调度器
  inbox/             # test/ review/ deploy/ logs/；问题不等于授权任务
  reports/           # 周期/发布/事故复盘，按需生成
```

以上是目标项目的产物位置，不是在模板包内创建空目录。已有项目使用真实路径映射；README、现有 AI 规则与分支/部署模型保持原状。主线与适用节点见[交付流水线](shared/pipeline.md)。

**创建变更记录：** 从目标项目根运行以下命令前，先确认模板包位置与输出目录。`--output-dir` 不传会写到包内 `changes/`，不能把它当作自动识别业务仓库。

```bash
python docs/dev-workflow/scripts/wf.py new-change --title "本次真实目标" --risk L2 --output-dir docs/changes
```

脚手架会重定向模板的本地相对链接；手工复制模板仍需调整链接。当前脚本只生成 CHG，不创建任务队列或授予执行权限。

## 二、填写事实而非猜命令

填写 `docs/project.md`；手动接入且尚无档案时，用[项目档案模板](../templates/project.md)创建。确认语言、版本、依赖锁文件、运行方式、测试、构建、配置、端口和发布入口。

- 模板中的 `待填写` 不得留在可执行入口中。没有对应能力就填“暂无/不适用 + 原因 + 替代检查”。
- Spring Boot / Maven 示例不能直接用于 Typecho；也不能因为熟悉 Redis 就让每个项目都引入 Redis。
- 绝不把真实密码、Token、私钥、生产连接串写进档案、提示词或日志。
- 如果工具没有原生支持指定入口，手动要求读取该入口和当前任务即可。首次用只读任务测试其是否真的读到了规则。

## 三、按项目类型启动

新项目走 [新项目流程](workflows/new-project.md)，先交付最薄的端到端功能；已有仓库走 [老项目流程](workflows/existing-project.md)，先建立原有检查基线。

如果已有 README、规格或任务平台，将其作为已有事实来源；用链接引用，不创建互相冲突的第二份需求。已有外层工作流也先做边界识别，不擅自迁移或删除。

## 四、完成首次试跑

选择一个可独立验收的普通功能，不要用生产迁移或大重构做第一次实验。分别验证：

- AI 能否定位规则、当前任务与允许修改范围。
- 是否先写验收标准，再做实现。
- 原有失败和本次新增失败是否区分。
- diff 是否仅覆盖批准范围；未提交的原有工作是否保留。
- 授权包是否被正确执行：写「是」的 commit/push 不再逐次追问，未声明的 tag/生产是否仍被拦住。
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
