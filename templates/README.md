# 模板索引

复制后填写，不把占位符视为已验证事实。按需选择，不是每次全部创建。项目实际文档建议放到 docs/project.md、docs/project-map.md、docs/changes/、docs/decisions/、docs/releases/。

| 模板 | 什么时候用 |
|---|---|
| [立项简报](project-brief.md) | 新项目确定方向、MVP 与非目标 |
| [项目档案](project-profile.md) | 新旧项目都用；保存真实技术栈与命令 |
| [项目地图](project-map.md) | 首次接入老项目；后续增量维护 |
| [变更记录](change.md) | 每项功能/bug/重构的目标、任务和验证 |
| [ADR 决策](decision.md) | 重要且有长期影响的取舍，不为琐事写 |
| [发布记录](release.md) | 对外发布或生产部署 |
| [复盘记录](retrospective.md) | 重要发布、故障或重复流程摩擦 |
| [PR / 合并审查](pull-request.md) | 可选PR；不用PR时并入变更记录 |
| [提交消息](commit-message.md) | 规范提交与breaking说明；不自动安装hook |

最轻量的文案/样式改动，可以删去变更模板中的不适用节，但保留目标、范围、验收、风险、验证和状态。不用复制目录状态来回移动文件：一份文件的状态字段即可。已有 issue/PR 平台时可引用为事实来源。
