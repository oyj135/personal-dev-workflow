# 模板索引

复制后填写，不把占位符视为已验证事实。按需选择，不是每次全部创建。项目实际文档建议放到 `docs/project.md`、`docs/project-map.md`、`docs/changes/`、`docs/decisions/`、`docs/releases/`。

模板顶部的 **YAML front matter**（`status`、`risk`、`chg` 等）记录当前状态。按[改动大小](../docs/shared/change-cycle.md#按改动大小裁剪)判断能否免 CHG，或选用轻量、完整变更记录。

初始化时仅分发所选项目模式的专属模板及本索引；新项目获得立项简报，已有项目获得项目地图。其余共用模板按需取用。本包源目录保留全部模板索引；初始化后的目标项目索引会隐藏未分发模式的专属模板。

| 模板 | 什么时候用 |
|---|---|
| [立项简报](project-brief.md) | 新项目确定方向、MVP 与非目标 |
| [项目档案](project.md) | 新旧项目都用；保存真实技术栈与命令。复制后即 `docs/project.md` |
| [项目地图](project-map.md) | 首次接入已有项目；后续增量维护 |
| [完整变更](change.md) | 复杂、跨模块或较高风险的改动，记录方案、任务、验证和批准依据 |
| [轻量变更](change-lite.md) | 范围清晰的单模块 L2 小功能、修复或需要跟踪的微改 |
| [任务卡](task.md) | 需要独立执行或并行时界定分工，其他任务沿用 CHG 表格 |
| [巡检报告](triage-report.md) | 测试、审查、日志、部署发现的单次证据与 Inbox 分流 |
| [自动化运行契约](automation.md) | 准备定时/事件任务时先定义权限、预算、去重、通知、回收与真实批准 |
| [ADR 决策](decision.md) | 重要且有长期影响的取舍，不为琐事写 |
| [发布记录](release.md) | 对外发布或生产部署 |
| [复盘记录](retrospective.md) | 重要发布、故障或重复流程摩擦 |
| [PR / 合并审查](pull-request.md) | 需要 PR 或合并审查时引用已有验收与检查证据 |
| [提交消息](commit-message.md) | 规范提交与 breaking 说明；不自动安装 hook |

已有 issue、PR 或报告时直接引用。任务与报告各自记录进度，CHG 的 `status` 记录整体验收和发布状态。新记录风险统一使用 L0–L4。用 `python docs/scripts/wf.py new-change` 生成编号与链接，选项见[接入指南](../docs/adoption.md)。
