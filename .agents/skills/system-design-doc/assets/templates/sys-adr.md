> **模板：系统级架构决策（`ued/architecture/SYS-ADR-{序号}-{slug}.md`）**
>
> 仅用于影响多个子系统或决定系统整体组织方式的架构决策（拆分/合并、全局通信、信任边界等）。
> 单一子系统内部决策请使用 `design-doc` 的 L3 ADR 模板。
> 规则见 [architecture-description.md](../../references/architecture-description.md#sys-adr-文档规则)；正文边界见 [index.md](index.md)。

---

<!-- TEMPLATE:BEGIN 系统级架构决策 -->
# SYS-ADR-{序号}：{决策主题}

| 字段 | 值 |
|------|----|
| 文档编码 | SYS-ADR-{序号} |
| 状态 | 初稿 |
| 修订版本号 | 1 |
| 最后更新 | {YYYY-MM-DD} |
| system-design-doc版本 | {当前已装system-design-doc版本，取 SKILL.md metadata.version} |
| 影响范围 | {subsystem_key 列表，如 w3sentinel, w3trade} |
| 替代方案 | 无 |

## 背景与问题

{为什么需要做这项系统级架构决策，当前痛点或约束是什么。}

## 决策内容

{明确给出选定的系统级方案与关键边界。}

## 考虑过的备选方案

- **方案 A**：{简述方案与优缺点}
- **方案 B**：{简述方案与优缺点}

## 决策理由

{为什么选定当前方案而不是备选方案，关键权衡依据是什么。}

## 影响与落地要求

- **受影响子系统**：{逐个 `subsystem_key` 说明需要承接的职责或改造点}
- **关联系统级约束**：{[SYS-CON-001（约束标题）](system-architecture.md#sys-con-001) 或无}
- **关联子系统文档**：{相关子系统文档全量编码与相对链接，或无}

## 变更记录

| 修订号 | 日期 | 变更摘要 |
|--------|------|----------|
| 1 | {YYYY-MM-DD} | 初始决策草案 |
<!-- TEMPLATE:END -->
