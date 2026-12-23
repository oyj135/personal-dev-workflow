# Git 规范：个人开发与 AI 协作

> 适用原则：P2 授权分层、P3 先识别现状（定义见[原则索引](principles.md)）。

本规范同时服务新、老项目。提交格式核对 [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/)；哪些条款照搬规范、哪些按单人项目调整，直接写在各节说明里。

## 我要做什么 → 读哪一节

本文件混合了高频动作与低频兜底，按目的跳读即可，不必通读。

| 你现在要做的 | 读 |
|---|---|
| 开一项新任务、决定分支模型 | §1 §2 |
| 写提交信息、判断 type / scope / breaking | §3 |
| 提交前确认暂存范围，避免混入无关文件 | §4 |
| 合并回 main、squash、同步与冲突 | §5 |
| 线上版本出问题、回退坏提交、禁止操作清单 | §6 |
| 定版本号、打 tag、判断会触发什么自动化 | §7 |
| 决定要不要引入 hooks / CI / commitlint | §8 |

## 1. 默认模型：main + 短期任务分支

```text
main ─────────────●────────────●──────→（可发布，不等于每次合并自动上线）
       ╲         ╱ ╲         ╱
        feature/*   bugfix/*
```

- `main` 保存已审查、满足必要检查的集成结果，保持可发布；实际线上版本由发布记录/tag/制品标识确认，不默认等于最新 main。
- 一项有边界的变更使用一个短期分支；尽量缩短存活时间，不为凑天数跳过验收。
- 默认不用长期 `develop`、`release` 分支。确有并行维护版本、发布冻结需要时，再记录 ADR 扩展模型。
- 个人项目可选 PR。无 PR 时在 CHG 引用审查和验收证据，免 CHG 的本地提交按第 4 节留证。
- AI 多任务并行使用独立分支或 worktree；最终整合状态必须再验证。
- **老项目先识别既有分支模型，不直接改名 master/main、不删除 develop、不改写历史。** 模型迁移单列任务，经本人确认后执行。

## 2. 分支命名与任务关联

有变更号时使用 `<类型>/<变更号>-<英文短描述>`，无编号时可用 `<类型>/<英文短描述>`。

| 类型 | 用途 | 示例 |
|---|---|---|
| feature/ | 新功能 | feature/chg-001-article-toc |
| bugfix/ | 普通缺陷 | bugfix/chg-002-mobile-menu |
| hotfix/ | 修复实际已发布版本的问题 | hotfix/chg-003-asset-path |
| docs/ | 文档 | docs/chg-004-install-guide |
| chore/ | 工具、构建、依赖维护 | chore/chg-005-update-tooling |

采用小写英文、数字、连字符和斜线，描述应说明目的；编号可用 issue 号或本地 CHG 编号。不强制引入 JIRA，不规定 hotfix 分支一定携带版本号。分支名不能包含秘密；现有项目命名不同则先沿用并记录差异。分支类型与 commit type 不要求机械一一对应。

## 3. 提交格式：Conventional Commits + 本项目约定

```text
<type>[optional scope][!]: <description>

[可选正文：为什么修改、约束、兼容与实际验证]

[可选脚注，如 Refs: CHG-001、BREAKING CHANGE: ...]
```

默认 type 使用小写；scope 按模块填写，可选。摘要可中文或英文，清楚简短，不写“update”“fix bug”这种无信息摘要。本包建议摘要尽量不超过约 72 个字符，但这只是可调整的本地可读性建议，**不是 Conventional Commits 的硬性要求**；不强制英文祈使语法和单次变更固定行数。

| type | 语义 |
|---|---|
| feat | 新增功能 |
| fix | 修复缺陷 |
| docs | 仅文档变更 |
| style | 仅格式且不改变行为；界面视觉变化按目的用 fix/feat，不因修改 CSS 就一律 style |
| refactor | 不增加功能、不修 bug 的结构调整 |
| perf | 性能改善 |
| test | 增补/调整测试 |
| build / ci | 构建依赖/打包；持续集成配置 |
| chore | 其他维护，不能用于掩盖真实功能或破坏性变更 |
| revert | 回退变更，并在正文/脚注说明被撤销提交 |

示例：

```text
feat(article): 增加文章目录导航
fix(menu): 修复移动端菜单遮挡正文
ci: 增加主题语法检查
feat(config)!: 移除旧版主题配置键

BREAKING CHANGE: 旧配置键 tocEnabled 改为 articleToc，升级前需迁移配置。
Refs: CHG-001
```

上例键名纯属教学示例。任何 type 都可能有破坏性变更；用 `!` 或 `BREAKING CHANGE:` 标记，不能只靠 feat/fix 猜版本。`feat`/`fix` 与版本的对应仍要结合明确的兼容契约；其他类型没有自动的版本升级含义，除非带 breaking 标记。规范标题也不证明测试通过或授权发布。

## 4. 提交前：只提交你确认过的内容

符合[微小改动条件](change-cycle.md#微小改动可免-chg)且本人明确批准本次本地提交时，按本节核对暂存内容，在回复或提交说明中留存范围与验证结果即可。无需为此补建 CHG、PR 或工单。其他交付动作按[授权包与执行条件](risk-and-permissions.md#授权包与执行条件)核对。

先阅读以下命令的输出；它们用于本地检查，不会自动替你提交。路径和分支按实际项目改写。

```bash
git status --short --branch
git diff
git diff --check
git diff --cached
```

- status 会显示未跟踪文件，diff 不会展示未跟踪文件内容，要另行检查。
- `git diff --check` 不等于测试/秘密扫描；额外执行项目档案中的必要检查。
- 每个提交聚焦一个可解释、可审查的目的。相关源码和必要测试可以同一个提交，不为格式把完整改动拆得不可用。
- 暂存采用明确路径，必要时分块暂存；不默认 `git add .` 混入已有工作、生成包、秘密或无关修改。
- 暂存后检查 `git diff --cached --check` 和完整 `git diff --cached`；测试对象应与准备交付的内容一致。若只暂存部分内容，不能把含额外未暂存修复的工作区测试当作该提交已验证。
- 大改动按逻辑拆解，生成文件/锁文件解释来源。行数是提醒，不是质量证明。
- `.gitignore` 不能移除已经被追踪的秘密；发现泄漏先通知本人、撤销/轮换凭据并评估历史/远程副本，不只删当前文件。

## 5. 默认合并策略：squash merge

一个任务分支默认整合成一个规范提交；有价值的独立提交需要保留时，可以另选 merge commit，但在项目档案里固定策略，不随 AI 喜好切换。**以下仅为已获授权、工作区干净且基线已确认后的示例，不是一键通用脚本。**
任务分支提交、远程 CI 与本人验收的顺序按[检查与授权边界](principles.md#检查与授权边界)执行。

```bash
# 只读检查和远程引用更新；fetch 也会访问网络并更新本地远程引用
git status --short --branch
git fetch origin
git log --oneline --graph --decorate -12

# 开始一项新任务前：确认当前 main、本地改动和远程关系均符合预期
git switch main
git merge --ff-only origin/main
git switch -c feature/chg-001-article-toc

# 完成实现和验证后，明确检查并暂存真实文件
# git add -- <已确认的真实路径>   （占位示意，不直接执行）
# git commit -m "feat(article): 增加文章目录导航"

# 个人本地 squash 路径：任务分支已提交且干净，准备整合
git switch main
git merge --ff-only origin/main
git merge --squash feature/chg-001-article-toc
# 此时检查 staged diff、运行最终集成检查、取得验收，再创建整合提交
git commit -m "feat(article): 增加文章目录导航"
# 推送前确认授权、远程目标和是否触发 CI/发布；不要顺手执行生产部署
# git push origin main
```

远程在操作过程中仍可能更新，推送被拒绝时 fetch 后重新评估，不强推。PR 路径使用[PR 模板](../../templates/pull-request.md)，必要检查作用于实际合并结果；用 squash 时规范检查最终 squash 标题，而不是只检查随后会被丢弃的临时提交。没有 PR 时在变更记录写出集成前后提交、diff 审查、检查与本人验收。

合并、推送分别核对 [CHG 授权包与执行条件](risk-and-permissions.md#授权包与执行条件)。受阻后按[检查与授权边界](principles.md#检查与授权边界)复核，原批准仍适用且执行条件恢复时继续，只对授权缺失或变化的动作补充确认。

### 同步与冲突

- 不默认 `git pull` 混合下载与整合；先 fetch，再选择已约定的方式。
- `--ff-only` 失败说明分叉，停止检查，不自动 reset 或强推。
- 已共享任务分支默认用 merge 同步 main，不擅自 rebase 已共享历史。私有分支需要 rebase 时须先确认工作区、备份引用与权限。
- 冲突逐块理解并补相关检查，不批量选 ours/theirs。暂存文件、索引和工作区在 squash 后需要特别检查。
- AI 遇冲突先报告位置、原因和解决计划；不能为“看起来干净”删除未提交工作。
- squash 合入后，Git 可能仍认为任务分支未被合并，`git branch -d` 会拒绝删除；这是预期，不自动用 `-D`。先确认整合提交已包含全部目标改动，再单独批准清理。

## 6. 紧急修复与撤销

若线上版本落后 main，hotfix 应从**实际已发布的 tag/提交**创建，而不是误把 main 当生产。先核验发布记录和制品对应；修复通过后明确发布补丁、并把修复同步回 main/仍维护的分支，避免后续重新引入问题。

对共享历史里的坏提交，优先新增 `git revert <实际提交>` 撤销，而非 reset/force push 重写历史；merge commit 的 revert 需要确认 mainline，不能盲套命令。撤销后重新验证并记录，恢复代码不代表数据库/配置也已恢复。个人未共享提交需要重写时，也先保护工作区、明确批准；reflog 只辅助找回本地引用，不是数据备份。

默认禁止 AI 自主执行：`reset --hard`、`clean -fd`、强制推送（含 `--force-with-lease`）、rebase 共享分支、覆盖/移动发布 tag、删除远程分支，以及绕过 hooks/CI。上述动作即使出现在授权包中也需要重新确认具体对象与恢复方式；更安全参数不等于免审批。

## 7. Tag 与发布边界

版本默认采用 `vMAJOR.MINOR.PATCH`，针对明确公共契约评估破坏性变更、兼容新增、兼容修复；0.x 仍要说明兼容风险，不以“还未正式版”忽略升级说明。主题的配置键、模板依赖、支持运行版本也可能是兼容契约。

创建 tag 需单独批准名称与目标提交，核验该提交已通过最终验收。推送该 tag 还须明确授权远程目标和触发的自动化。

```bash
# 仅当 HEAD 已核验为目标发布提交且同名 tag 不存在时创建
git tag -a v0.1.1 -m "Release v0.1.1"
git show --no-patch v0.1.1
# 仅在确认远程和 tag 事件副作用、得到推送许可后：
# git push origin v0.1.1
```

只推送指定 tag，不默认 `git push --tags`。公开发布 tag 不移动、不复用；需要修复则创建新版本。推 tag、合入 main 都可能触发外部自动化；先查 CI 和权限，不能把“允许推送”等同于“允许生产部署”。tag、Release 页面、制品和生产状态是不同状态，要在[发布记录](../../templates/release.md)对齐提交与制品。

## 8. 自动化按需增强

第一阶段人工检查分支/提交格式和真实 diff；第二阶段把稳定的检查放入 CI，再按需要加 commitlint/hooks。纯 Java/PHP 项目不为检查提交格式强行引入整套 Node 工具链。

hooks 可跳过且不会因克隆自动可靠安装，不能当唯一门禁；CI 规则要正确处理 main、tag、机器人、fork PR、detached HEAD 和 squash 场景。自动化实际安装和权限配置另列任务，不默认已启用。个人仓库若启用强制外部审批人数，要先确认是否会导致自己无法合并；人工自审不冒充独立审批。
