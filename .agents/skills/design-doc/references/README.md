# 专项规范（references）

与 [`SKILL.md`](../SKILL.md) 配合：主文件只做路由；**规则**在本目录根下各文件，**流程**在 [`workflows/`](workflows/)。包内任何两处不一致均视为**规范缺陷**，发现当轮修正（**MUST NOT** 用优先级掩盖冲突）。

## 流程（workflows）

| 文件 | 何时加载 |
|------|----------|
| [workflows/change-feature.md](workflows/change-feature.md) | 增量加功能/需求 |
| [workflows/create-document.md](workflows/create-document.md) | 创建新设计文档 |
| [workflows/reverse-from-existing.md](workflows/reverse-from-existing.md) | 成熟系统逆向接入：先已有设计，后从实现补全（须人审） |
| [workflows/allocate-and-lock.md](workflows/allocate-and-lock.md) | 分配编码；含义/锁定变更 |
| [workflows/maintenance-change.md](workflows/maintenance-change.md) | 非语义维护（用语、措辞、名称、引用、结构） |
| [workflows/lifecycle.md](workflows/lifecycle.md) | 废弃；定稿与 Checkpoint 5 |
| [workflows/baseline-change.md](workflows/baseline-change.md) | 基线 PATCH/MINOR/MAJOR |
| [workflows/before-code-change.md](workflows/before-code-change.md) | 编码前设计 Gate：改功能/修缺陷/改行为/改 ued/ 文档前（有 ued/ 或项目声明采用） |
| [workflows/implement-from-design.md](workflows/implement-from-design.md) | 据已定设计实现代码 |
| [workflows/runtime-config.md](workflows/runtime-config.md) | 解析作者/项目编码与作用域 README |

## 规范细则（rules）

| 文件 | 内容 |
|------|------|
| [object-model.md](object-model.md) | 对象与字段写入者、信息项角色、锁定矩阵、动作 |
| [coding-system.md](coding-system.md) | 编码形态、类型码、定义块、引用、本文引用与分配 |
| [type-profiles.md](type-profiles.md) | IF/ACT/PLN、UC/FR/FLW、ADR/DEC、EVAL、CMP/DDU、TABLE/GRAPH 及 L5 分工 |
| [eval-report-profile.md](eval-report-profile.md) | EVAL 正文自包含口径 |
| [layer-system.md](layer-system.md) | L0–L6、按需启用、目录命名 |
| [status-definitions.md](status-definitions.md) | 四态、门控、修订号、维护性变更与实质变更、存量迁移 |
| [product-version.md](product-version.md) | 产品版本、基线、PATCH/MINOR/MAJOR |
| [security-threat-analysis.md](security-threat-analysis.md) | 信息安全威胁识别（STRIDE）：适用条件、分析步骤、与现有类型的承接、边界 |
| [spec-upgrade.md](spec-upgrade.md) | design-doc版本（逐篇）、作用域design-doc版本目标、基线 `design_doc_version`、升级影响表 |
| [skill-update.md](skill-update.md) | 已装技能包与上游正式源的版本发现、节流与对齐 |
| [feedback.md](feedback.md) | 落实设计时的规范卡点、向用户提示反馈、授权起草与 GitHub/邮件入口 |
| [item-deprecation.md](item-deprecation.md) | 细项废弃 |
| [doc-deprecation.md](doc-deprecation.md) | 整份文档废弃与归档 |
| [glossary-conventions.md](glossary-conventions.md) | 产品概念与术语管理（T1–T6）；与 system-design-doc 架构命名分界 |
| [design-assets.md](design-assets.md) | 产品设计资产：定义、纳入、组织（组织单元 / 根文件）、引用与维护 |
| [coding-standards.md](coding-standards.md) | 编码规范（可选）：内容领域、规则属性、与 Style/工程习惯边界；L5 文档形态 |
| [review-guidelines.md](review-guidelines.md) | 审核检查项 |

## 操作与辅助

| 文件 | 内容 |
|------|------|
| [project-agents-guide.md](project-agents-guide.md) | 项目接入：根 AGENTS.md 托管块（核心，与宿主无关）、宿主适配、旧式章节迁移、冒烟验证、检查器报告 |

## 非模板资源

| 资源 | 说明 |
|------|------|
| [flowchart-guide.md](../assets/guides/flowchart-guide.md) | 流程图与设计图示格式示例 |
| [check_docs.py](../scripts/check_docs.py) | 静态检查（只执行规则，不定义规则） |
