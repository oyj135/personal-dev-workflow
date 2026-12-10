# 模板索引

复制后填写，不把占位符视为已验证事实。按需选择，不是每次全部创建。项目实际文档建议放到 `docs/project.md`、`docs/project-map.md`、`docs/changes/`、`docs/decisions/`、`docs/releases/`。

每个模板顶部有一段 **YAML front matter**（`status`、`risk`、`chg` 等），它是机器可读的状态来源；正文不再重复写「状态：……」，避免两处不一致。`python docs/scripts/wf.py new-change` 会按模板生成下一份编号记录并填好头部字段。

初始化时仅分发所选项目模式的专属模板及本索引；新项目获得立项简报，已有项目获得项目地图。其余共用模板按需取用。本包源目录保留全部模板索引；初始化后的目标项目索引会隐藏未分发模式的专属模板。

| 模板 | 什么时候用 |
|---|---|
| [立项简报](project-brief.md) | 新项目确定方向、MVP 与非目标 |
| [项目档案](project.md) | 新旧项目都用；保存真实技术栈与命令。复制后即 `docs/project.md` |
| [项目地图](project-map.md) | 首次接入已有项目；后续增量维护 |
| [变更记录](change.md) | 每项功能/bug/重构的目标、任务和验证 |
| [轻量变更](change-lite.md) | 文案、局部样式等小改动；到升级触发条件就换完整模板 |
| [任务卡](task.md) | 复杂/并行任务需独立执行边界；小任务继续使用 CHG 表格 |
| [巡检报告](triage-report.md) | 测试、审查、日志、部署发现的单次证据与 Inbox 分流 |
| [自动化运行契约](automation.md) | 准备定时/事件任务时先定义权限、预算、去重、通知、回收与真实批准 |
| [ADR 决策](decision.md) | 重要且有长期影响的取舍，不为琐事写 |
| [发布记录](release.md) | 对外发布或生产部署 |
| [复盘记录](retrospective.md) | 重要发布、故障或重复流程摩擦 |
| [PR / 合并审查](pull-request.md) | 可选 PR；不用 PR 时并入变更记录 |
| [提交消息](commit-message.md) | 规范提交与 breaking 说明；不自动安装 hook |

选择使用 CHG 记录时，最轻量的改动可删去不适用小节，但保留**目标、范围、验收、风险、证据、状态**六项；符合[微小改动条件](../docs/shared/change-cycle.md#微小改动可免-chg)时无需创建 CHG。不用复制目录状态来回移动文件：一份文件的 `status` 字段即可。已有 issue/PR 平台时可引用为事实来源。任务与报告的状态各描述自身对象，不能代替 CHG 的整体验收或发布状态；新记录风险统一使用 L0–L4。
