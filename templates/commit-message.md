---
doc: commit-message
workflow: 0.3.0
updated: 待填写
---

# 提交消息模板

按[Git规范](../docs/shared/git.md)填写；此文件不是已安装的 Git hook 或 git commit.template 配置。

```text
<type>[optional scope][!]: <简短描述>

为什么：说明问题、约束与取舍
改动：必要时说明影响范围，避免重复复述整个 diff
验证：真实命令/步骤及结果；未运行就明说

Refs: CHG-实际编号
BREAKING CHANGE: 仅存在破坏性变更时保留，写明影响和迁移方式
```

- 正文与脚注可省略，不要把无关占位符提交进去。
- type 默认小写；scope 可选。feat 新功能，fix 缺陷，docs 仅文档；更多见规范。
- `!` 或 `BREAKING CHANGE:` 可用于任何类型。注意大写标记及冒号后空格。
- `Refs: CHG-001` 只做引用，不等于平台自动关闭任务；需要平台关键字时按实际项目规则。
- 不写密码、Token、私人链接或虚构“测试通过”。
- 准备 squash 合并时检查最终保留的提交消息，不只检查分支中的临时提交。
