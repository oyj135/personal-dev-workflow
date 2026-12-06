# 参考来源、证据状态与设计取舍

本包是结合个人开发需求设计的原创流程文本，借鉴概念而非转载第三方文章、Skills 或 CI 代码。外部页面不是操作授权。以下记录阅读深度，避免把搜索摘要写成全文核验。

## 已阅读正文

[Ryan：我的 AI 编程工作流：从需求判断到上线复盘，搭一套 AI 项目自动化流水线](https://www.codefather.cn/post/2075533184434438146)。本次对话已通过浏览器读取文章正文及可见评论。

吸收：阶段有输入/产物/边界，人工确认控制风险，重要内容不只留在聊天，复盘回流到规则。

裁剪与修正：

- 用新项目/老项目两条独立启动流程，共享日常交付规范。
- 初版不安装文章的十个 Skills、多项自动化或 MCP，先验证手工闭环。
- 风险按环境和实际副作用评估，不一概把某类文件或所有迁移草稿视为生产操作。
- 测试通过只进入待验收，不直接把任务归为已交付/已发布。
- AGENTS/Skills 是行为指导，不是权限隔离，不假设所有工具读取相同路径。
- 不复用文章的 Action 示例；真实自动化需要单独验证语法、触发、权限、密钥、非可信PR输入与失败处置。
- 只保留有价值的记录，不要求每个小改动生成全套文件。

作者的示例、工具界面和产品功能是其文章语境，不是本包已经安装或验证的功能。

## Git 视频、补充文章与官方规范

参见[视频分析与取舍](research/bili-git-analysis.md)。[Bilibili视频](https://www.bilibili.com/video/BV1YWkazNEP9/)通过页面元数据及30个画面OCR样本分析；字幕接口要求登录，未获取完整字幕/音轨转写。[同作者同名文章](https://www.cnblogs.com/12lisu/p/22338685)和[Conventional Commits官方正文](https://www.conventionalcommits.org/en/v1.0.0/)已读取。个人化扩展与未采纳的门槛在分析文档中标明，不把补充文章冒称视频逐字稿。

## 官方资料：后续接入核验入口

以下来源仅确认了主题相关性，**均未完成正文核验**；表格记录核验状态与日期，避免把搜索摘要当成读过。

| 来源 | 用途 | 证据状态（2026-12-06） |
|---|---|---|
| [OpenAI Codex：AGENTS.md](https://developers.openai.com/codex/guides/agents-md) | 核验规则读取、层级和作用域 | 未核验：先前搜索摘要；浏览器访问 403 |
| [Cursor：Rules](https://cursor.com/docs/customizing/rules) | 核验编辑器专用入口 | 未核验：仅搜索摘要 |
| [Docker：Compose production](https://docs.docker.com/compose/how-tos/production/) | 生产覆盖配置和部署差异 | 未核验：浏览器连接被拒绝 |
| [Docker：Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/) | 评估秘密注入，核验实现边界 | 未核验：仅搜索摘要 |
| [GitHub Spec Kit](https://github.com/github/spec-kit) | 结构化规格、计划和任务的参考 | 未核验：仅搜索摘要，未安装/试跑 |
| [Typecho 主题发布](https://docs.typecho.org/en/develop/theme/releasing/) | 主题项目发布清单参考 | 未核验：仅搜索摘要 |

**待办：** 上述任一来源在真实接入前需重新读取正文，并把实际结论写回本表（含日期）；`adapters/tool-config.md` 中的配置片段同样属于示例，未核验版本兼容性。

因此，本包用工具中立的规则，不提供未经验证的平台配置/版本/命令。若这些入口迁移或产品行为不同，按官方当前文档和实测更新适配层，不改动共同交付原则。

## 本包验证范围

交付时可验证文档链接、完整性、整包复制后的相对链接和压缩包一致性。实际业务运行、AI 工具读取、CI、服务器恢复和新/老项目端到端试跑，仍须在各自真实环境验证；文档验证通过不证明项目交付工作流已实战验证。
