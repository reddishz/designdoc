# 决策卡（首次接入）

> 本卡只回答「先读哪页、什么会阻断」。规则正文与取值仍是唯一表述处，本卡不复述；两者冲突时以规则正文为准并按规范缺陷修正。

## 按任务选择

| 你要做什么 | MUST 先读 | 硬阻断（不满足则停） |
|------------|-----------|----------------------|
| 改功能 / 修缺陷 / 改行为 / 改 `ued/` 文档（项目有 `ued/` 或已声明采用本技能） | [before-code-change.md](workflows/before-code-change.md)（编码前设计 Gate） | 未输出 Gate 记录就动手；设计需改而未先改文档；`正式` 文档未经确认解冻就改；实现依据不在**当前**产品基线或 revision 落后 |
| 项目接入 / 根 `AGENTS.md` | [project-agents-guide.md](project-agents-guide.md) | 项目没有常驻入口声明；未经用户确认写入 `AGENTS.md` |
| 成熟系统 / 已有文档或代码后纳入 `ued/`（存量回填 / 代码补设计） | [reverse-from-existing.md](workflows/reverse-from-existing.md) | 未完成阶段 A 与 Checkpoint A 就从代码成批落细项；把实现默认当成正确设计；阶段 B 呈交表缺列（含「为何不是上一层」）就落项；把 Checkpoint B 当成定稿/基线/改代码授权，或当成可跳过正式文档 HP1 解冻；仅凭代码或 Checkpoint B 把 FR/NFR/CON/DEC 写成正式；漂移未三选一却写成正式；本轮有意跳层无排除理由 |
| 新建 / 改编码、标题、类型码 | [allocate-and-lock.md](workflows/allocate-and-lock.md) + [锁定矩阵](object-model.md#锁定矩阵mandatory) | 删除或复用已分配编码；就地改编码 ID / 类型码 / `正式`·`草案` 标题的语义 / 正式含义 |
| 统一用语 / 修正措辞或路径 / 名称与标题非语义调整，语义不变 | [maintenance-change.md](workflows/maintenance-change.md) | 与实质变更或状态转换混提交；跳过 `--refs` 与全文扫描；改动修订号 / 基线 / 钉住 |
| 废弃 / 受控复活 | [item-deprecation.md](item-deprecation.md) / [doc-deprecation.md](doc-deprecation.md) + [状态定义](status-definitions.md) | 废弃字段不齐；仍有活细项就整份废弃；复活条件未逐条满足或未取得人确认 |
| 定稿 / 发版 / 基线变更 | [lifecycle.md](workflows/lifecycle.md)（Checkpoint 5）与 [baseline-change.md](workflows/baseline-change.md) | 未经人确认的定稿 / `--bump-product`；未跑检查；正式∉`items` 且两字段皆无（悬空正式）或仅一行（字段不完整） |
| 维护术语 / 解决术语冲突 / 未收口叫法 / 是否新概念 | [glossary-conventions.md](glossary-conventions.md) | 同一术语在不同文档各定义一次；用第二张表或应用命名空间并存同名不同义；用未登记同义叫法替代权威用语；未经确认在正文引入新术语 |
| 审查设计文档 | [review-guidelines.md](review-guidelines.md) | 包内或文档间存在未解消冲突；把冲突留给「优先级表」 |

## 最小命令集

```bash
python3 .agents/skills/design-doc/scripts/check_docs.py -p <ued路径>
python3 .agents/skills/design-doc/scripts/check_docs.py -p <ued路径> --refs {编码}
python3 .agents/skills/design-doc/scripts/check_docs.py --check-templates
python3 .agents/skills/design-doc/scripts/check_docs.py --check-skill-update
```

检查通过 ≠ 语义正确；定稿、废弃、复活与基线动作仍须人确认。

## 读多少

只读 `SKILL.md` + 本卡 + 上表对应的**一个** workflow，再按该 workflow 的「MUST 另读」打开单点规则。其余文件按需，不整包预读。落实中规范卡点再读 [feedback.md](feedback.md)。
