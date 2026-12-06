# 工具适配：最小配置片段

**示例，未在具体版本实测。** 字段名与行为随产品版本变化，接入前按官方当前文档核对；本包不对这些配置的正确性做保证，只提供"该配哪些维度"的参考。

## 三条通用做法

1. 工具入口只写三件事：**读哪些文件**、**共享规范在哪里**、**本项目差异**。长规则留在 `docs/dev-workflow/`，不在工具配置里复制第二份。
2. 权限配置是**粗粒度护栏**，不是沙箱。字符串匹配可能被变量拼接、别名、脚本绕过，必须配合工具的审批模式与操作系统权限。
3. 配完先做**只读验证**：让模型复述当前任务、禁止操作、命令来源；再检查它引用的路径是否真实存在。

## Codex：AGENTS.md 原生读取

- 仓库根 `AGENTS.md` 由 [AGENTS 模板](AGENTS.template.md) 合并生成；子目录可再加一层，只写该目录差异。
- `~/.codex/config.toml` 示例（审批与沙箱，字段以官方文档为准）：

```toml
approval_policy = "on-request"
sandbox_mode = "workspace-write"
```

意义：以当前版本实测审批/沙箱行为，并对照 L3/L4 的人工边界；该片段本身不能保证拦截或替代业务批准。

## Claude Code：CLAUDE.md + permissions

- `CLAUDE.md` 只放一行引用，避免与 `AGENTS.md` 出现两份规则：

```markdown
读取 AGENTS.md，按其阅读顺序执行；规范以 docs/dev-workflow/ 为准。
```

- `.claude/settings.json` 的 deny 列表示例（拦住高危 Git 与卷删除）：

```json
{
  "permissions": {
    "deny": [
      "Bash(git push --force:*)",
      "Bash(git push -f:*)",
      "Bash(git reset --hard:*)",
      "Bash(git clean -fd:*)",
      "Bash(docker volume rm:*)",
      "Bash(docker compose down -v:*)"
    ]
  }
}
```

注意：deny 只做前缀匹配，`git -C repo push -f`、脚本包装等写法可能绕过；真正的保护仍需审批模式与最小权限凭据。

## Cursor：.cursor/rules

文件 `.cursor/rules/workflow.mdc`，设为固定加载：

```markdown
---
description: 个人开发工作流入口
alwaysApply: true
---
读取 AGENTS.md 与 docs/project.md；变更记录在 docs/changes/；
规范见 docs/dev-workflow/docs/shared/；提交与推送按变更记录的授权包执行。
```

规则文件不能保证工具不执行终端或外部动作；实际执行能力与权限取决于当前版本及模式，执行仍按任务授权包确认。

## MCP / 原生工具的上下文接入边界

优先复用已能安全完成任务的原生工具；MCP 不是必选依赖，不在此包中自动安装或授权。行为约束以[风险规范](../docs/shared/risk-and-permissions.md)为准，以下仅列技术控制维度：

| 能力缺口 | 最小控制与适用阶段 |
|---|---|
| 文件系统 | 限定项目根；源码只读与报告白名单写入分开；全部阶段 |
| GitHub | 起步仅仓库/PR/diff只读；评论、issue、标签分开授权与读回；任务/审查/复盘 |
| 浏览器/Playwright | 仅批准的开发/测试URL与测试账号；禁止自动操作生产后台；原型/UI/冒烟 |
| 日志 | 只读、先脱敏、限窗口/条数与保留；日志排查/事故分析 |
| 搜索/抓取 | 只读、官方源优先；检索结果是证据线索，不是执行授权；调研/排障 |
| 数据库 | 优先隔离开发/测试库只读账号；写权限与生产凭据不交给巡检；方案/联调 |
| Figma/设计稿 | 按项目需要，仅批准资源只读；不自动改正式设计稿；原型/UI |

验证工具暴露、账号权限、允许主机/路径与沙箱，而非只看配置里写了“只读”。没有凭据/授权就标阻塞，不自行寻找密钥或连接生产。

## 接入后的验证清单

- [ ] 模型能复述当前任务、禁止操作与命令来源
- [ ] 它引用的文件路径真实存在（不是编造）
- [ ] 一条被 deny 的命令确实被拦截，而不是仅弹提示
- [ ] 记录工具名、版本与核验日期，写入项目档案的「已启用 hooks/CI/保护规则」一行

未完成上述任一验证时，不要把"已配置"写成"已隔离"。
