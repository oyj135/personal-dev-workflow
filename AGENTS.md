# AGENTS.md

本仓库是「个人 AI 辅助开发工作流」的**文档模板包**，不是业务代码仓库。本文件约束 AI 在本仓库内的工作方式。复制到业务项目时改用 [业务项目入口模板](adapters/AGENTS.template.md)，不要直接搬这一份。

## 阅读顺序

1. 本文件与 [README](README.md)：确认结构与边界。
2. [原则索引](docs/shared/principles.md)：P1–P8，与任何文档措辞冲突时以此为准。
3. 与任务相关的规范：[docs/shared/](docs/shared/) 下对应文件。
4. 改动模板前先看[模板索引](templates/README.md)的选取说明，避免重复造模板。

## 事实边界

- 本仓库没有业务代码。文档验证用 `python scripts/wf.py check`；Python 工具回归用 `python -m unittest discover -s scripts -p 'test_*.py' -v`；初始化 CLI 回归用 `npm test`。工具测试不等于业务项目试跑。
- 本仓库只维护工作流文档、模板和必要工具。npm 素材范围见 `package.json` 的 `files`，不维护独立分发副本或校验清单。
- npm 包 `personal-dev-workflow` 已发布。发布新 npm 版本、配置远程或推送须另行授权。
- `package.json` 保留 npm 所需的版本字段。历史以 Git 提交为准，不维护 CHANGELOG，不新增 tag。
- 包内项目名、命令、验收结果均为模板内容，不代表已在任何业务项目中执行过。

## 执行规则

- 改动前说明涉及的文件与影响面；范围以当次指令为准，不顺手扩展。
- 不新增外围内容（研究素材、教学示例、成熟度自评、本仓库自己的变更记录目录），除非用户明确要求。
- 删除文件或成段裁剪前，先列出清单并取得确认，不批量删除。
- 改完必须跑 `check`，0 断链才算完成；改动脚本时同时跑工具回归。
- 同一条规则只写一处：新增条款写入 [principles.md](docs/shared/principles.md)，其他文档改为引用，不复制正文。
- 本仓库内每次与工作流试跑、反馈或复盘直接相关的对话结束前，按[试跑反馈记录](docs/workflow-trial-feedback.md)追加一条。
- 结论按事实报告：改了什么、实际检查结果、未运行项与原因、剩余风险。未验证的写"未验证"。
- 提交用中文 conventional commits（`docs` / `chore` / `refactor` / `feat`），一个目的一次提交；验证通过后直接提交，不再逐次询问。无远程，不执行推送。

## 工具说明

本文件只有被工具读取后才起作用，不是权限隔离。首次在新工具中启用时，先验证它确实读取了本文件，再依赖其中的约束。
