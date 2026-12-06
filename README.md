# 个人 AI 辅助开发工作流

本包不维护版本号：改动以 Git 提交记录为准；成熟度与阻塞见 [STATUS.md](STATUS.md)。

面向个人全栈开发者：AI 深度参与，规则与工具解耦；以稳定、易维护、方便复用为目标。支持 Java、Python、PHP/Typecho、前端应用等技术栈；部署以 VPS + Docker Compose 为主要场景，但不强制容器化。

## 从哪里开始

- **从零创建项目** → [新项目工作流](docs/workflows/new-project.md)。
- **给已有代码增加功能、修复问题或做重构** → [老项目工作流](docs/workflows/existing-project.md)。
- **不知道如何复制使用** → [接入指南](docs/adoption.md)。
- **开始一次具体改动** → [日常迭代流程](docs/shared/change-cycle.md)。
- **换 AI 工具 / 中断后续做** → [AI 协作与交接](docs/shared/ai-collaboration.md)。

两条工作流独立描述启动步骤，共用迭代、质量和发布规则，避免复制维护同一规范。新项目首版交付后转入老项目流程；同一老项目不必每次全仓库摸底，只补充本次相关变化。

## 最小使用路径

1. 阅读接入指南，建立项目档案，填写真实运行和验证命令。
2. 按新/老项目入口完成启动或摸底，不强行补齐所有历史文档。
3. 复制一份变更记录，写清目标、非目标、验收标准、风险和任务。
4. 批准时一次填好**授权包**（commit / push / tag / 打包 / 生产）；AI 在批准范围内实现并验证，本人检查实际 diff 和验收结果。
5. 需要发布时做发布检查；发现重复摩擦时调整流程。

小改动只需一份短变更记录（或用 [轻量变更模板](templates/change-lite.md)）。高风险改动增加方案、恢复准备和明确批准。**不用每次创建全部模板，不用每次都走全部阶段。**

## 自检与打包

本机没有 `make`，因此只提供单一入口（Python 3.9+，仅用标准库，不联网、不改业务仓库）：

```bash
python scripts/wf.py check        # 链接、占位符、front matter
python scripts/wf.py pack         # 生成 dist/*.zip + sha256 + 校验记录
python scripts/wf.py new-change --title "增加文章目录" --type 功能 --risk R1
```

`check` 与 `pack` 失败以非零退出码结束，可直接接入将来的 CI。`pack` 以日期命名产物（如 `personal-dev-workflow-20261206.zip`），不依赖版本号。`pack` 会做复制测试与逐文件回读比对，并排除 `changes/`（本包自身记录不随包分发）。

## 内容导航

| 内容 | 路径 |
|---|---|
| 复制、适配与首次试跑 | [接入指南](docs/adoption.md) |
| 新项目从 0 到 1 | [新项目](docs/workflows/new-project.md) |
| 老项目接入与持续维护 | [老项目](docs/workflows/existing-project.md) |
| 每次变更的闭环 | [日常迭代](docs/shared/change-cycle.md) |
| 原则索引（单一权威源） | [原则索引](docs/shared/principles.md) |
| 成熟度、里程碑与阻塞 | [STATUS.md](STATUS.md) |
| 分支、提交、合并、冲突与 tag | [Git 规范](docs/shared/git.md) |
| Git 视频解读与个人化取舍 | [视频分析](docs/research/bili-git-analysis.md) |
| 权限和风险 | [风险边界](docs/shared/risk-and-permissions.md) |
| 测试、审查、完成定义 | [质量规范](docs/shared/quality.md) |
| Compose 发布、恢复和运维 | [发布规范](docs/shared/release.md) |
| AI 入口和上下文交接 | [AI 协作](docs/shared/ai-collaboration.md) |
| 复盘与开源准备 | [持续改进](docs/shared/improvement.md) |
| 填空材料 | [模板索引](templates/README.md)（含[轻量变更](templates/change-lite.md)） |
| 两条流程的示例 | [新项目](examples/new-project-example.md) / [Typecho 老项目](examples/typecho-change-example.md) |
| 给 AI 的根目录入口 | [AGENTS 模板](adapters/AGENTS.template.md) |
| 各工具权限最小配置 | [工具配置示例](adapters/tool-config.md) |
| 手动调用 AI 的话术 | [提示词](adapters/prompts.md) |
| 来源与取舍 | [参考说明](docs/references.md) |

## 边界

这是文档模板包，不是编排引擎。创建目录或 AGENTS.md 不会自动运行任务、测试或部署；本包未安装 Skills、MCP、定时任务或 CI，没有修改任何业务项目。工具原生读取规则因产品而异，按接入指南验证。

示例中的项目、需求和命令是教学用例，不代表已读取你的仓库，也不是实际测试或部署结果。真实项目试跑、服务器验证和开源许可证选择尚未完成。未选择许可证，不代表已经授予公开再分发许可；公开前先确认来源和授权。
