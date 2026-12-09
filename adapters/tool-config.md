# 工具适配：规则入口与最小权限

**客户端加载和权限行为未实测。** 接入前按所用版本的官方文档核对，再做只读验证。下文的权限片段仅为手动配置参考，`init` 不应用它们。

## 三条通用做法

1. 工具入口只写三件事：**读哪些文件**、**共享规范在哪里**、**本项目差异**。长规则留在 `docs/dev-workflow/`，不在工具配置里复制第二份。
2. 权限配置是**粗粒度护栏**，不是沙箱。字符串匹配可能被变量拼接、别名、脚本绕过，必须配合工具的审批模式与操作系统权限。
3. 配完先做**只读验证**：让模型复述当前任务、禁止操作、命令来源；再检查它引用的路径是否真实存在。

## 项目级入口

[AGENTS 模板](AGENTS.template.md)生成项目根目录的共用 `AGENTS.md`。除共用文件外，`init` 只为选中的客户端生成下表入口；已有文件请人工合并。入口不重复维护规则正文。

| Agent | `--agents` 名称 | 入口与读取方式 |
|---|---|---|
| Codex | `codex` | 读取根 `AGENTS.md`，不另生成入口 |
| Claude Code | `claude` | 根 `CLAUDE.md` 用 `@AGENTS.md` 导入共用规则 |
| Cursor | `cursor` | `.cursor/rules/dev-workflow.mdc` 用 `alwaysApply: true` 提示读取根 `AGENTS.md` |
| Gemini CLI | `gemini` | 根 `GEMINI.md` 用 `@./AGENTS.md` 导入共用规则 |
| GitHub Copilot | `copilot` | `.github/copilot-instructions.md` 提示读取根 `AGENTS.md`；验证所用 IDE、CLI 或云端功能是否加载 |
| OpenCode | `opencode` | 读取根 `AGENTS.md`，不另生成入口 |

文件生成不等于实际加载。尤其是 Cursor 和 Copilot 中的路径提示，不是文件导入语法；验证是否读取了共用规则。其他客户端或不支持原生入口的版本，可通过[手动提示词](prompts.md)指定读取。Skills 的原生目录另见 [Skill 索引](skills/README.md)。

## Codex：审批与沙箱示例

`~/.codex/config.toml` 示例（审批与沙箱，字段以官方文档为准）：

```toml
approval_policy = "on-request"
sandbox_mode = "workspace-write"
```

意义：以当前版本实测审批/沙箱行为，并对照 L3/L4 的人工边界；该片段本身不能保证拦截或替代业务批准。

## Claude Code：权限示例

`.claude/settings.json` 的 deny 列表示例（拦住高危 Git 与卷删除）：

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

## Cursor：规则加载验证

若项目已有规则或已原生加载 `AGENTS.md`，沿用现有入口即可，避免重复加载。否则按上表添加一条短规则，再验证 Cursor 确实读取了共用入口。规则文件不代替终端与外部动作的权限控制。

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
