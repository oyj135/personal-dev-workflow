# Skill 适配素材索引

这些目录是待接入业务项目的薄入口，不是本仓库已安装的 Skill，也不是编排引擎。十节点以[流水线规范](../../docs/shared/pipeline.md)为唯一编排来源；运行契约与 Inbox 见[自动化规范](../../docs/shared/automation.md)，整包接入见[接入指南](../../docs/adoption.md)。

## 选择入口

| 节点 | 目录 | 用途 |
|---|---|---|
| 01 | `wf-idea-review` | 想法评审草稿 |
| 02 | `wf-product-design` | 产品设计与原型草稿 |
| 03 | `wf-tech-spec` | 技术方案草稿 |
| 04 | `wf-task-breakdown` | 任务拆解草稿 |
| 05 | `wf-implementation` | 仅实施用户指定、真实批准且状态可执行的任务 |
| 06 | `wf-test-triage` | 只读测试巡检与失败分诊 |
| 07 | `wf-review-gate` | 只读审查与门禁建议 |
| 08 | `wf-deploy-readiness` | 部署准备清单草稿，不执行生产动作 |
| 09 | `wf-log-triage` | 只读日志分析与告警分诊 |
| 10 | `wf-postmortem` | 复盘与改进建议草稿 |

每个目录仅含 `SKILL.md`；按编号定位规范中的节点，不从此表推导额外流程或授权。

## 手动使用或接入原生 Skills

`init` 只生成[项目规则入口](../tool-config.md#项目级入口)，不安装原生 Skills。通用方式是让 AI 读取项目规则、`docs/project.md`（如已建立；缺失则先核实事实与路径）和指定的 `docs/adapters/skills/<name>/SKILL.md`，一次只选当前所需的节点。

如果希望客户端原生发现，可参考下表。路径相对**业务项目根目录**，表中只列一条项目级路径；原生发现与调用仍须在所用客户端版本实测。

| Agent | 项目级目录 | 如何核对 |
|---|---|---|
| Codex | `.agents/skills/<name>/SKILL.md` | 在 Codex 中用 `$` 查找所选 Skill [2] |
| Claude Code | `.claude/skills/<name>/SKILL.md` | 检查 `/` 菜单是否出现对应命令 [3] |
| Cursor | 先使用上方手动方式 | 如要启用原生发现，按所用版本确认目录并试跑 |
| Gemini CLI | `.gemini/skills/<name>/SKILL.md` | 用 `/skills list` 核对 [4] |
| GitHub Copilot | `.github/skills/<name>/SKILL.md` | 所用 IDE、CLI 或云端功能须支持 Agent Skills [5] |
| OpenCode | `.opencode/skills/<name>/SKILL.md` | 核对该 Skill 是否可由 `skill` 工具加载 [6] |

选定客户端和 Skill 后，先检查目标目录是否重名，只复制需要的完整目录；冲突时比较，不覆盖，也不改全局配置。用只读任务核对实际加载路径、项目规则和所选节点；将客户端版本与试跑证据写入项目档案，未实测就写“未验证”。

## 使用边界

- 每个 Skill 都回到业务项目现有规则、`docs/project.md`（如已建立）和整包规范；只按需选入口，不要求每次创建全部文档或跑遍十节点；若项目档案尚未建立，先核实事实与路径。
- 小改动可以仅用 CHG 任务表，不强制创建任务卡；实现不自挑 backlog，测试通过仅待验收，不等于已验收或已发布。
- 草稿节点不改源码；巡检只读代码，仅能写批准的报告目录，失败不自主修复；生产 L4 动作只能由人工执行。
- 本包仅提供 Skill 素材。目标客户端的原生发现与业务项目的只读试跑均**未验证**。

## Sources

- [2] https://learn.chatgpt.com/docs/build-skills — Codex：Agent Skills
- [3] https://code.claude.com/docs/en/skills — Claude Code：Agent Skills
- [4] https://geminicli.com/docs/cli/skills/ — Gemini CLI：Agent Skills
- [5] https://docs.github.com/en/copilot/concepts/agents/about-agent-skills — GitHub Copilot：Agent Skills
- [6] https://opencode.ai/docs/skills/ — OpenCode：Agent Skills
