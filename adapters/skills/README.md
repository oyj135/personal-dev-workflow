# Skill 适配素材索引

这些目录是待接入业务项目的薄入口，不是本仓库已安装的 Skill，也不是编排引擎。十节点以[流水线规范](../../docs/shared/pipeline.md)为唯一编排来源；运行契约与 Inbox 见[自动化规范](../../docs/shared/automation.md)，整包接入见[接入指南](../../docs/adoption.md)。

## 选择入口

| 节点 | 目录 | 用途 |
|---|---|---|
| 01 | `wf-idea-review` | 想法评审草稿 |
| 02 | `wf-product-design` | 产品设计与独立原型草稿 |
| 03 | `wf-tech-spec` | 技术方案草稿 |
| 04 | `wf-task-breakdown` | 需要拆分目标、梳理依赖或安排独立任务时起草任务表 |
| 05 | `wf-implementation` | 实施用户指定并批准的任务，含符合免 CHG 条件的微小改动 |
| 06 | `wf-test-triage` | 只读测试巡检与失败分诊 |
| 07 | `wf-review-gate` | 只读审查指定 PR 或 diff，按需留档 |
| 08 | `wf-deploy-readiness` | 对外发布制品或生产部署的准备与证据核对 |
| 09 | `wf-log-triage` | 只读日志分析与告警分诊 |
| 10 | `wf-postmortem` | 复盘与改进建议草稿 |

每个目录仅含 `SKILL.md`；按编号定位规范中的节点，不从此表推导额外流程或授权。

## 手动使用或接入原生 Skills

`init` 分发 Skill 素材并生成[项目规则入口](../tool-config.md#项目级入口)，不安装原生 Skills。手动使用时，让 AI 从业务项目根目录读取 `docs/adapters/skills/<name>/SKILL.md`，按[使用约定](../../docs/shared/pipeline.md#使用约定)和对应节点执行。

如果希望客户端原生发现，可参考下表。路径相对**业务项目根目录**，表中只列一条项目级路径；原生发现与调用仍须在所用客户端版本实测。

| Agent | 项目级目录 | 如何核对 |
|---|---|---|
| Codex | `.agents/skills/<name>/SKILL.md` | 在 Codex 中用 `$` 查找所选 Skill [2] |
| Claude Code | `.claude/skills/<name>/SKILL.md` | 检查 `/` 菜单是否出现对应命令 [3] |
| Cursor | 先使用上方手动方式 | 如要启用原生发现，按所用版本确认目录并试跑 |
| Gemini CLI | `.gemini/skills/<name>/SKILL.md` | 用 `/skills list` 核对 [4] |
| GitHub Copilot | `.github/skills/<name>/SKILL.md` | 所用 IDE、CLI 或云端功能须支持 Agent Skills [5] |
| OpenCode | `.opencode/skills/<name>/SKILL.md` | 核对该 Skill 是否可由 `skill` 工具加载 [6] |

选定客户端和 Skill 后，先检查目标目录是否重名，只复制需要的完整目录。冲突时比较，不覆盖，也不改全局配置。复制后，Skill 中的 `docs/` 仍从业务项目根目录解析。

用只读任务核对实际加载路径、项目规则和所选节点。在回复中说明客户端版本与试跑结果，未实测就写“未验证”。已有项目档案且获准写入时，可按需记录证据。

## 使用边界

- 项目档案可选。事实核实、审批与证据要求见[使用约定](../../docs/shared/pipeline.md#使用约定)。各 Skill 只补充当前节点的操作和停止条件。
- 实施任务按[迭代流程](../../docs/shared/change-cycle.md)选择记录。测试分诊与代码审查的权限见流水线节点 06、07。
- 本包仅提供 Skill 素材。目标客户端的原生发现与业务项目的只读试跑均**未验证**。

## Sources

- [2] https://learn.chatgpt.com/docs/build-skills — Codex：Agent Skills
- [3] https://code.claude.com/docs/en/skills — Claude Code：Agent Skills
- [4] https://geminicli.com/docs/cli/skills/ — Gemini CLI：Agent Skills
- [5] https://docs.github.com/en/copilot/concepts/agents/about-agent-skills — GitHub Copilot：Agent Skills
- [6] https://opencode.ai/docs/skills/ — OpenCode：Agent Skills
