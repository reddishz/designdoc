# 产品基线

**产品基线**是某一两段身份 `vX.Y` 下可实现细项的快照文件（`baselines/vX.Y.yaml`），与设计对象的[修订版本号](status-definitions.md#变更流程与版本号统一mandatory)正交。README 的 `产品版本` 字段只是沿用的字段名，表示当前产品基线的身份 `vX.Y`。版本号规则以本文为准。

本技能 **MUST NOT** 在 README 维护第二份引入/退出总表，**MUST NOT** 在设计文档里登记代码仓库、构建号或包路径。消费方可自行从基线快照衍生「功能特性」视图；技能只维护基线快照本身。

## 两段式与基线

版本号分两层：**产品基线**用两段 `vA.B` 标识一份基线文件（身份）；该基线当前的修订用三段 `vA.B.C` 表示，称**基线**。应用版本号在此之上再加第四段，见[应用版本号](#应用版本号四段规定式)。

| 用途 | 形态 | 例子 |
|------|------|------|
| README `产品版本`、基线**文件名**、`product_version` 字段（产品基线身份） | 两段 `vX.Y` | `v5.26`、`baselines/v5.26.yaml` |
| 当前 tip、`baseline_revision`、`prev`、EVAL 精确对照（基线） | 三段 `vX.Y.Z` | `v5.26.2`、`prev: v5.25.3` |
| 应用版本号前三段（见[应用版本号](#应用版本号四段规定式)） | `X.Y.Z`（基线去掉 `v`） | `5.26.2` |
| 应用版本号（完整四段） | `X.Y.Z.D`，第四段由应用定义 | `5.26.2.20261201093000` |

**MUST NOT** 按 `vX.Y.Z` 再建基线文件（禁止一 patch 一文件）。`baseline_revision` 的前两段 **MUST** 与本文件 `product_version` 一致。

## 产品版本（记录型）

| 项 | 规则 |
|----|------|
| 承载 | 当前作用域 `README.md` 项目元信息字段 `产品版本`，取值 `vX.Y` |
| 初值 | `v1.0`（尚无基线文件时） |
| 写入 | 仅[三种动作](#三种动作)中的 MINOR/MAJOR 时改两段号；**PATCH 不改** README `产品版本` |
| 产品基线记录 | 作用域 README `## 产品基线` 表首列为**产品基线**（`vX.Y.Z`）；每次 `--bump-product` 追加一行。只记设计侧修订，**MUST NOT** 把应用修订号写入本表。缺少 `## 产品基线`、章节仍叫 `## 发版记录` 或 `## 基线记录`，或表头不是 `产品基线` 时，`--bump-product` 拒绝执行、不写文件 |
| 多子系统 | 每个子系统 README 各自一份；系统根 `ued/README.md` **MUST NOT** 充当子系统产品版本源（系统发布清单见 [system-design-doc](../../system-design-doc/references/version-alignment.md)） |
| 共享库 | 无特殊规则：按普通子系统持有自己的 `产品版本` 与 `baselines/`；**MUST NOT** 设固定 `shared/` 作用域 |

立新基线（MINOR/MAJOR）**不解冻**任何设计文档，**不改**修订号，**不改**本文引用钉住表；同时回写 `引入版本` / `退出版本` 缓存（首份基线在立后继时按当时 `items` 回写，见[基线谱系缓存](#基线谱系缓存)）。PATCH 只更新当前工作集，不回写谱系；成员增删仅限首份基线。`引入`/`退出` 取值仍为两段 `vX.Y`（成员归属文件），不是 `vX.Y.Z`。

定稿 **MUST NOT** 写 `baselines/`。AI **MUST NOT** 未经确认自行 `--bump-product`。

### 相对当前基线的漂移

对照作用域 README 当前 `产品版本` 对应的 `baselines/{vX.Y}.yaml` 与**当前应入基线**的正式细项（`细项状态=正式`、类型码不是 `PLN`、且**非**[有意未入](#有意未入基线记录型mandatory)）：

| 类 | 含义 |
|----|------|
| 尚无基线文件 | 无 `baselines/{当前产品版本}.yaml`（及尚无任何 `baselines/v*.yaml`）→「待建首份基线」 |
| 悬空正式 | 正式 ∉ `items`，且两字段皆无 → 缺陷：补字段、纳入，或调整状态/叙事；人确认纳入时首份 PATCH、非首份立新基线 |
| 有意未入字段不完整 / 日期无效 | 正式 ∉ `items`，仅有其中一行，或原因占位，或日期非合法 `YYYY-MM-DD` → 先修成有效对或纳入；**不得**排除出基线候选；**MUST NOT** 与悬空正式混称 |
| 有意未入 | 正式 ∉ `items`，且两字段**均有效**（原因非占位 + 合法日期）→ **不**计为须纳入的漂移；升版扫描**不得**自动并入；到期只提示复审 |
| 已退出成员集 | 基线有、当前已不可入基线（非正式、类型为 `PLN`、或有意未入）→ 首份 PATCH 从 `items` 移除；非首份立新基线时进 `removed` |
| revision 落后 | 两处都有，但活正式 `修订版本号` > 基线 `revision` → 首份 PATCH 直接同步 `items.revision`（增量字段仍空）；非首份 PATCH 计入 `changed` |

标题差异（维护性名称调整）不计入漂移，见[维护性变更与基线快照](#维护性变更与基线快照)。

无待建且须处理的漂移皆空 → 不必更新基线。（有意未入不阻塞「不必更新」。）

### 有意未入基线（记录型，MANDATORY）

**问题**：`正式` 表示设计已定论；当前 `items` 表示本产品版本的实现范围。二者可以暂时不一致，但必须可识别、可复审，不能静默搁置。

**SSoT**：是否成员**只**看当前 `baselines/{产品版本}.yaml` 的 `items`。对象上**不**写「已纳入」镜像。

**适用**：一切可入基线的类型（`细项状态=正式` 且类型码不是 `PLN`）。`PLN` 永不进 `items`，继续用自身的落实 / 复审字段，**MUST NOT** 写 `未入基线原因`。

**字段**（记录型，不解冻、不加修订号；段位见 [coding-system.md · 属性行定义集](coding-system.md#属性行定义集封闭)）：

| 字段 | 何时 | 规则 |
|------|------|------|
| `未入基线原因` | 有意未入时 MUST | 一句话说明为何当前不当实现依据；MUST NOT 为占位（`无` / `暂无` / `{…}` 等） |
| `建议复审日期` | 有意未入时 MUST | 可解析的 `YYYY-MM-DD`；到期只提示复核，不自动改四态、不自动改 yaml |

两字段**同时有效** = 有意未入（合法例外；升版/`collect_formal_items` 才排除）。仅一行、原因占位、或日期非合法日历日 → **不是**有意未入（仍进基线候选；检查器报不完整或日期格式）。**不设**「暂缓 / 本版不纳入」等枚举；动机写在原因里。复审结论三选一：纳入基线（PATCH / 立新基线）/ 续留（改原因与日期）/ 设计作废。

**禁止**：

- 已在当前 `items` 中仍写上述字段  
- 仅写其中一行，或以无效日期 / 占位冒充有意未入  
- 用这两字段代替 `废弃`（设计失效走废弃）  
- 把未入基线的正式细项当作实现依据（实现门禁不变）  
- 把有意未入当作「风险已接受」的证据（风险接受须另有 NFR / CON / 缓解或明确接受留痕）

**与叙事（L0 / AC）**：有意未入的能力，L0 范围与相关 AC **MUST NOT** 写成「本版已交付 / 本版已具备」；可改口为非本版交付，或待入基线后再作实现验收。L6 追溯可标 `未追溯` 或注明未入基线。

## 产品基线（MANDATORY）

| 项 | 规则 |
|----|------|
| 含义 | 相对某两段产品版本：允许作为实现依据的细项集合（含各 tip 上的 revision） |
| 成员条件 | `细项状态 = 正式`，类型码不是 `PLN`，且**未**按[有意未入基线](#有意未入基线记录型mandatory)留齐两字段 |
| 非成员 | `初稿` / `草案` / `废弃`；**`PLN`（不论 `落实情况`）**；**有意未入（两字段齐全）**；**EVAL 不是基线成员** |
| 承载 | `baselines/vX.Y.yaml`（**一两段版本一文件**） |
| 可变性 | **首份基线**（作用域内最早一份，通常是 `v1.0`）在尚无后继时可用 PATCH 原地增删成员与同步 revision；**其他基线**创建后成员集合固定，仅 revision 同步可 PATCH；任一基线一旦有 `vX.Y` 后继即只读 |
| SSoT | `baselines/*.yaml`；对象上 `引入版本` / `退出版本` 为缓存 |

文档整篇 `正式` ≠ 可实现。实现门禁见下文。

**EVAL**：`对照版本` SHOULD 指向某一份产品基线 `vX.Y`（历史基线，或该文件当时的 tip）；对应文件是 `baselines/vX.Y.yaml`。若引用当前工作 tip `vX.Y.Z`，**MUST** 同时记录日期，并注明该 tip 会被后续 PATCH 覆盖、不可复现。

### 当前基线与历史基线

- **当前基线**是最新的 `vX.Y` 文件。**首份基线**（`prev` 为空，通常是 `v1.0`）是初始开发基线，允许在尚无后继时用 PATCH 增删成员、同步 revision、纠错。
- **首份之后**，成员集合在创建时固定；成员进出 **MUST** 立新基线。当前基线仍可用 PATCH 同步 revision、纠错。
- **历史基线**只读：一旦存在更新的 `vX.Y` 后继，该文件 **MUST NOT** 再修改。
- 只读发生在立新基线时（MINOR/MAJOR）。PATCH 不产生新的基线文件。
- **PATCH 不保留历史内容**：`items` 原地覆盖，旧 tip 的成员与 revision 不单独保存；`baseline_revision` 是当前工作 tip，不是不可变快照标识。需要可复现的对照时，使用已有后继的 `vX.Y` 基线。
- 例：`v1.0.0` → PATCH `v1.0.1`（+FR-002）→ PATCH `v1.0.2`（−FLW-001）→ MINOR `v1.1.0`（`v1.0.yaml` 自此只读；此后成员变化须立 `v1.2`）。

### 首份基线的开发期例外

| 规则 | 首份基线（通常 `v1.0`） | 其他基线 |
|------|------------------------|----------|
| 成员增删 | PATCH 原地修改 | **MUST** 立新基线（MINOR/MAJOR） |
| revision 变化 | PATCH 原地同步 | PATCH 原地同步 |
| 澄清纠错 | PATCH 原地修改 | PATCH 原地修改 |
| 出现后继之后 | 永久只读 | 永久只读 |

「首份」以 `prev` 为空判定，不写死版本字符串；存量项目从 `v5.26` 起家时，`v5.26` 就是首份基线。

### 文件布局

```text
ued/baselines/                 # 单系统；多子系统结构为 ued/{subsystem}/baselines/
  v5.25.yaml          # 历史：只读
  v5.26.yaml          # 当前：可 PATCH revision（首份基线另可增删成员）
```

### 快照 schema

```yaml
product_version: v5.26          # 与文件名一致；两段式
baseline_revision: v5.26.2           # 本文件当前基线（tip）
created: 2026-10-13             # 本 vX.Y 文件首次建立；此后不变
updated: 2026-10-13             # 最近一次写入（含 PATCH）
prev: v5.25.3                   # 新建本文件时前一基线 tip；PATCH 不改；首版 null
design_doc_version: "10.10"           # 创建基线时使用的 design-doc 版本（加引号）；仅追溯生成环境，不代表成员文档均已迁移；有后继后不改
patch_log:
  - baseline_revision: v5.26.0
    date: 2026-10-13
    note: "立新基线说明"
  - baseline_revision: v5.26.2
    date: 2026-10-13
    note: "纠错说明"
added:   [CODE, ...]            # 相对 prev 历史基线的成员差异；首份恒空
removed: [CODE, ...]
changed: [CODE, ...]            # 相对 prev 的 revision 增补；首份恒空
items:
  - code: FR-001
    type: FR
    title: "..."
    revision: 2
    doc: L2-001
# 以下为可选扩展块，仅多子系统结构由 system-design-doc 写入；本技能 MUST 原样保留
# depends_on:
#   - subsystem: oms
#     product_version: v2.5
# external_deps:
#   - name: identity-provider
#     product_version: v4.0
```

| 块 | 规则 |
|----|------|
| `baseline_revision` | MUST；前两段 = `product_version`；新建为 `vX.Y.0`；PATCH 时 Z+1；是当前工作 tip，不是不可变快照标识 |
| `created` / `updated` | MUST；新建时相同；PATCH 只改 `updated` |
| `prev` | 首版 `null`；否则 MUST 为完整基线 `vX.Y.Z`，且 `baselines/{其两段}.yaml` 存在；**MUST NOT** 按 patch 建文件名 |
| `design_doc_version` | MUST（新建时由检查器 / `--bump-product` 盖章）；取值为创建基线时使用的 design-doc 版本，仅用于追溯基线生成环境，**不代表**成员文档均已完成该版本迁移（迁移进度见各文档 `design-doc版本`）；**MUST** 加引号（未加引号的 `10.10` 会被 YAML 解析为 `10.1`）；创建后 PATCH 与立新基线均 **MUST NOT** 改写旧文件的值。存量缺失仅 INFO，按[design-doc版本记录](spec-upgrade.md)处理：历史基线保留原状，**MUST NOT** 补写，更不得为凑齐而改写成当前版本 |
| `patch_log` | MUST；每升一次 tip（含 `.0`）追加一条；**MUST NOT** 改写旧条；只记版本/日期/说明，不保存当次 `items`。**新写**的 `note` 与 README `## 产品基线`「说明」列若指称成员关系，**MUST** 使用 [glossary-conventions.md](glossary-conventions.md) 所列基线成员**规范表达**（各有语义：如「可入基线」≠「基线成员」；选用须与事实一致），适用 T6（治理用语）与「禁未收口指称」；**MUST NOT** 为统一用语改写历史 `note` |
| `added`/`removed`/`changed` | 只表达**基线版本之间**的成员与 revision 差异；相对 `prev` 指向的历史基线重算（累计值，不是相对上一 PATCH），首份基线无前驱、三块恒空；**MUST NOT** 记录开发期操作历史 |
| `items` | 首份基线的 PATCH 可增删成员（只改 `items`，不写增量字段）；其他基线创建后成员不变；按 `code` 字典序 |
| `depends_on` / `external_deps` | 可选扩展块；仅多子系统结构由 system-design-doc 写入。本技能升版 **MUST** 原样保留，**MUST NOT** 删除或改写；PATCH **MUST NOT** 触碰依赖块。写入时机见 [system-design-doc · 依赖字段的写入时机](../../system-design-doc/references/version-alignment.md#依赖字段的写入时机) |

存量缺 `baseline_revision` 时检查器 WARNING，并按 `vX.Y.0` 理解；`prev` 若仍为两段 `vX.Y`，按该文件解析，WARNING 建议改为当时 tip。

### 三种动作

| 动作 | 何时 | 文件 | 版本号 |
|------|------|------|--------|
| **PATCH** | 首份基线：revision 同步、成员增删、澄清纠错（成员增删只改 `items`，增量字段恒空）；其他基线：仅 revision 同步与澄清纠错；均不另立基线文件 | **更新当前** `vX.Y.yaml` | `baseline_revision` 的 Z+1；README 两段号不变 |
| **MINOR** | 首份之后成员集合需变化（**MUST**）；或人审后决定再立一份基线 | **新建** `vX.(Y+1).yaml`；旧文件成为历史基线、只读 | README→新两段；`baseline_revision`=`vX.(Y+1).0`；`prev`=旧 tip |
| **MAJOR** | 见[询问规则](#何时询问) | **新建** `v(X+1).0.yaml` | README→`v(X+1).0`；`baseline_revision`=`v(X+1).0.0` |

首份基线可以反复增删成员；首份之后，成员变化 **MUST** 立新基线。成员未变化时，只在人审后决定再立一份基线时走 MINOR/MAJOR。进基线的依据是人的审查，基线即此后的设计标准。

工具：`check_docs.py --bump-product --patch|--minor|--major`（见脚本帮助）。

### 维护性变更与基线快照

- **不动基线**：非语义维护（统一用语、名称调整等）**MUST NOT** 改动 `baselines/vX.Y.yaml`。成员集合与 `revision` 均不变，`added` / `removed` / `changed` 均由 `code` 与 `revision` 计算，标题维护不会进入 `changed`。见 [status-definitions.md · 维护性变更](status-definitions.md#维护性变更第三维度mandatory)。
- **标题是快照**：`items.title` 记录写基线当时的标题，允许暂时落后于现行标题；标题滞后**不构成**漂移，**MUST NOT** 为刷新标题单独立新基线或 PATCH。
- **自然刷新**：下一次 PATCH / MINOR 重写 `items` 时按现行标题更新；历史基线文件仍为只读快照。
- **实现门禁**：只比对 `code` 是否存在、`revision` 是否对齐，**不比对标题**。

## 升产品版本（MANDATORY）

含 **PATCH**（更新当前工作集）与 **MINOR/MAJOR**（立新基线文件）。**执行时机**：用户确认或 Checkpoint 5 确认。AI **MUST NOT** 自行执行。

### 何时询问

定稿与提交提示阶段（Checkpoint 5）只要用户未选「暂不提交」，**MUST** 呈现[漂移](#相对当前基线的漂移)短表。然后：

1. **询问首份基线（MUST，尚无 `baselines/v*.yaml`）**：默认建议沿用 README 当前 `vX.Y` 生成文件（`baseline_revision`=`vX.Y.0`），**MUST NOT** 因尚无文件就默认劝升次版本。
2. **首份基线有漂移 → 建议 PATCH（MUST 问）**：默认把首份工作集更新到最新正式集（revision 同步、成员增删；`baseline_revision` Z+1），不改 README 两段号。PATCH 是同步动作，不是成员变更审批；成员增删只改 `items`，不写 `added`/`removed`。用户否决 → 不改基线，变动仍不可实现。
3. **非首份基线的漂移**：
   - 仅 revision 落后 → 建议 PATCH（MUST 问）。
   - 有悬空正式 / 人确认拟纳入的正式∉items / 已退出成员集 → **MUST** 建议 MINOR 立新基线（成员集合不能原地改）；用户否决 → 新编码不可实现、退出仍未反映。有意未入**不计**须纳入漂移，升版**MUST NOT**自动并入。
4. **询问主版本（SHOULD）**：在已决定「要 MINOR / MAJOR / 首份」或人决定立新基线时，命中任一条再问是否 MAJOR（`v(X+1).0`）；否决则保持 MINOR（或首份沿用号）：
   - L0 目标 / 愿景类细项解冻或新定稿 ≥ 1
   - 新 ADR 定稿，或 ADR 废弃 ≥ 1
   - 有替代编码的废弃 ≥ 1
   - 新定稿的 FR / NFR / DEC ≥ 8，或解冻修订的 FR / NFR / DEC ≥ 5
   - AC / ALG 等支撑细项条数 **MUST NOT** 单独触发主版本询问
5. 顺序：短表 → 首份或 PATCH/MINOR 判断 → 若走立新基线且命中再问 MAJOR。无漂移且人未要求立新基线 → **MUST NOT** 追问。

### 执行步骤

**PATCH**

1. 打开当前 `baselines/{README 产品版本}.yaml`。
2. 判首份：`prev` 为空即首份。首份允许成员增删；非首份若扫描出相对当前 `items` 的成员进出，**MUST** 停下改走 MINOR/MAJOR。
3. 增量字段：首份基线无前驱，`added` / `removed` / `changed` **MUST** 均为空；其他基线按相对 `prev` 历史基线重算（累计值，不是相对上一次 PATCH）。
4. `baseline_revision` Z+1；刷 `updated`；追加 `patch_log`；重写 `items` 与增量三块。
5. **MUST NOT** 改 README `产品版本`；`## 产品基线` **MUST** 追加一行（首列为本次产品基线）。
6. **MUST NOT** 改谱系缓存：PATCH 只同步 revision；首份的成员在立后继时按当时 `items` 回写，其他基线的成员变化在立新基线时按 `added` / `removed` 回写。

**MINOR / MAJOR（立新基线）**

1. 定号：MINOR `vX.(Y+1)`，MAJOR `v(X+1).0`；首份 MAY 沿用当前两段号。
2. 新建 `baselines/{新 vX.Y}.yaml`（已存在则停下）；`baseline_revision`=`{新}.0`；`prev`=当前文件 tip；`created`=`updated`=当天。当前文件自此成为历史基线，**MUST NOT** 再改。
3. 回写谱系：为首份立后继时，其 `items` 中的成员归属**首份两段**（开发期增删不另记）；本次相对 prev 的 `added` / `removed` 归属**新两段**；`退出版本` 只写给当前已 `废弃` 的条目。
4. 更新 README `产品版本` 与 `## 产品基线`。**MUST NOT** 写 git / svn / 构建号 / 包路径。

## 据文档实现与产品基线

改功能/修缺陷须先走 [before-code-change.md](workflows/before-code-change.md)。实现门禁见 [implement-from-design.md](workflows/implement-from-design.md)：目标细项 MUST `正式` 且出现在**当前** `baselines/{产品版本}.yaml` 的 `items` 中，且 revision 对齐（落后则先 PATCH）。正式∉items → **MUST NOT** 实现：有意未入本版不实现；悬空正式先处置；人确认纳入时首份 PATCH、已有前驱立新基线后再实现。

### 应用版本号（四段，规定式）

应用版本号为四段 `A.B.C.D`。**结构由本规范规定**；各段的归属与含义如下：

| 段 | 含义 | 谁定义 | 何时变化 |
|----|------|--------|----------|
| `A.B.C` | 基线（当前基线 `baseline_revision` 去掉前缀 `v`） | 设计文档（本技能）：由产品基线决定 | 只随基线动作：PATCH 动 `C`；MINOR 动 `B` 且 `C` 归零；MAJOR 动 `A` 且 `B`、`C` 归零 |
| `D` | 应用修订号 | 应用：本规范只规定它位于第四段，**不规定**取值、生成方式、单调性或重置规则 | 由应用自行决定 |

示例：基线 `v5.26.2`，应用版本号 `5.26.2.20261201093000`（第四段为应用生成的格式化时间戳）。

- **锁定**：前三段只由基线确定，只在基线动作时改变。应用设计中引用前三段时 **MUST** 以基线为准，**MUST NOT** 另立一套前三段。
- **第四段（应用定义，推荐默认）**：设计文档 **MUST NOT** 追踪或解释第四段的值。**推荐**默认采用格式化时间戳（如 `YYYYMMDDHHMMSS`）；应用 MAY 改为其他格式，只要第四段仍位于末尾并以 `.` 与前三段连接。
- **提示**：`--bump-product` 完成后 **MUST** 打印前三段。`check_docs.py -p <作用域> --print-release-version` 可随时只读取出前三段（单行）。
- **应用设计的方案层（SHOULD）**：应用设计可把四段的载体（文件、字段、读取路径）、单一来源（不得多处手写）与第四段的生成规则具体设计出来；等式「前三段 = 基线去掉 `v`」记为 `RUL`，`验证方式` 指向 TC；载体、生成规则等外部给定或已选定的做法，按其性质记为 `CON` / `DEC`。
- **README 固定说明**：作用域 README 的 `## 应用修订号` 用本产品自己的话说出规则：前三段取 `baselines/` 中当前产品基线的 `baseline_revision` 去掉 `v`，第四段由本应用生成、默认 `YYYYMMDDHHMMSS`（模板见 [readme-template.md](../assets/templates/readme-template.md)）。**MUST NOT** 写成「见上表」这类位置式引用，README 同样受[章节编号引用](coding-system.md)检查。应用改了第四段的生成方式，就改这一段。**不**记录第四段的当次取值。缺少该章节时检查器 INFO，不阻断。
- **边界**：设计文档**不规定**应用何时构建、发布或如何展示版本号，**MUST NOT** 写代码、脚本或构建命令，**MUST NOT** 登记构建号或包路径。`check_docs.py` 不读取、不写入应用代码。

## 基线谱系缓存

| 项 | 规则 |
|----|------|
| 真源 | `baselines/*.yaml` |
| 写入者 | 仅 MINOR/MAJOR 立新基线时回写（首份按立后继时的 `items` 归属 + 本次 `added` / `removed`）；PATCH 不改 |
| 取值 | 两段 `vX.Y` |
| 禁止 | 定稿/解冻/日常编辑手填；`初稿` 不得带谱系；`PLN` 不是成员，不得新写 `引入版本` |

首份基线创建时不写谱系；立后继时按当时 `items` 把成员归属首份版本，并清掉开发期残留的同版本 `引入版本` / `退出版本`（曾在工作集加入、立后继前已退出的成员不保留首份谱系）。首份之后的成员变化只发生在立新基线时，按 `added` / `removed` 归属新版本，不重复归属旧版本。PATCH 只同步 revision，不写谱系。

## 存量迁移

1. 补 README `产品版本`（若缺）。
2. 首份或存量文件补 `baseline_revision`（缺则视为 `vX.Y.0`）、`created`/`updated`、`patch_log`；`prev` 两段式可逐步改为基线。
3. 存量章节若仍为 `## 发版记录` 或 `## 基线记录`，或表头仍为 `产品版本` / `基线`，**MUST** 先改章节名为 `## 产品基线`、表头为 `| 产品基线 | 日期 | 说明 |`，并把各行首列改为当时的产品基线 `vX.Y.Z`；历史行可按 `patch_log` 对照，不删行。检查器在章节名或表头未迁移时拒绝 `--bump-product`。
4. 首份基线若带非空 `added` / `removed` / `changed`（旧口径把开发期成员记入增量），置空；`items` 不变。
5. **MUST NOT** 把历史 `vX.Y.yaml` 拆成多个 `vX.Y.Z.yaml`。
6. 当前基线 `items` 含 `PLN` 的，在下一次基线动作中移出（首份可 PATCH，非首份须立新基线）。已有后继的历史基线不改。`PLN` 上已写下的 `引入版本` 不强制删除。
