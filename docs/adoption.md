# 接入指南

## 一、选择接入范围

本包本身放在独立目录，不要求立即修改业务仓库。确定试跑项目后再复制：

| 模板包来源 | 目标项目位置 | 做法 |
|---|---|---|
| 整个模板包（保留内部目录结构） | docs/dev-workflow/ | 首次建议完整复制；已有同名目录时人工比较，不覆盖 |
| adapters/AGENTS.template.md 的适配后内容 | 项目根目录 AGENTS.md | 先填值，再合并；已有规则文件时不得整份覆盖 |
| 按需使用的模板内容 | docs/project.md、docs/changes/ 等 | 复制后填写；正文中指向原模板包的链接需调整 |
| adapters/skills/ 下选用的 Skill 目录 | 可选：业务项目 .agents/skills/ | 仅明确接入 Codex 时复制，重名先比较；其他工具手动读取或按自身机制适配 |

**链接适配：** 整包复制后，包内 README、docs/、templates/、adapters/、scripts/ 继续保持同级关系，原有相对链接不变。例如共享规范位于 `docs/dev-workflow/docs/shared/`。不要把本包 README 替换业务 README。若日后裁剪或重新布局，要同步修正链接。根目录 AGENTS.md 则使用模板中标注的目标项目路径。

目标项目推荐结构：

```text
AGENTS.md
README.md
docs/
  dev-workflow/       # 方法和模板，不放每次运行的海量输出
  project.md          # 当前事实：技术栈、命令、边界
  project-map.md      # 老项目摸底；新项目可随开发补充
  changes/CHG-001.md  # 每个变更一份，编号由项目自行连续分配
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

从 [项目档案模板](../templates/project.md) 建立 `docs/project.md`，确认语言、版本、依赖锁文件、运行方式、测试、构建、配置、端口和发布入口。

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

本包完成自检和打包，只证明模板结构与工具行为；不证明业务命令、Skill客户端发现、定时运行、托管CI或生产可用。
