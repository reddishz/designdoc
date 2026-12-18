# 设计文档模板索引

> **说明**：可复制的文档骨架均在本目录（`assets/templates/`）。流程图格式见 [flowchart-guide.md](../guides/flowchart-guide.md)；专项规范见 [references/](../../references/)。

## 编写约定

- **不得包含**工程源码仓库式内容、可直接编译的完整实现、构建/CI/发布命令或格式化工具配置正文等工程流程与工具指南；**允许**算法、规则、约束、逻辑、流程、状态、假定、接口契约、决策说明、详细设计单元、表现与交互规格、局部数据表示、UML/Mermaid 图示，以及按 [coding-standards.md](../../references/coding-standards.md) 编写的可选编码规范（含最小示意/伪代码）。
- **细项编码**：按 [编码体系](../../references/coding-system.md) 执行，默认简洁编码（`{类型码}-{序号}`，默认三位补零、超过 999 自然四位），项目前缀需明确配置。正文中定义的细项须在文末维护**本文档细项编码清单**，并同步更新全局索引。清单之后维护**本文引用**（跨文档契约链接的钉住表，见 [本文引用](../../references/coding-system.md#本文引用跨文档钉住mandatory)）。
- **交叉引用**：只允许引用细项编码或文档编码，不得用章节编号定位；正文引用写作 `[{编码}（{标题}）](锚点)`，表格型追溯可写裸编码。跨文件路径 MUST 以 `./` 或 `../` 开头（见 [交叉引用规则](../../references/coding-system.md#交叉引用规则)）；跨层只由下层引用上层，同层 `依赖` 允许。
- **`{当前用户.作者}`**：按当前作用域 `README.md` 的项目元信息解析，解析不到时回落为技能默认值（解析链单点见 [runtime-config.md](../../references/workflows/runtime-config.md)）。
- **术语和概念**：非必填；术语在项目内只有一个权威定义。文档用顶层 `## 术语和概念` 承载本文引入的术语，项目用唯一的 `ued/glossary.md` 做全局索引；规则见 [glossary-conventions.md](../../references/glossary-conventions.md)。

### 模板边界（哨兵）

模板正文 **MUST** 用 HTML 注释哨兵界定，**MUST NOT** 再用 ` ```markdown ` 外层围栏包裹整篇正文——围栏会把正文降级为不可渲染的代码块（标题、表格、`mermaid` 均失效），且与正文内的 ` ```mermaid ` 等嵌套围栏相互破坏。

| 模板类型 | 适用范围 | 容器形态 | 哨兵内正文 |
|----------|----------|----------|------------|
| **整篇型** | L0-L6 / ADR / REF / PLN / README / 术语表（正文即一份完整文档） | **MUST NOT** 自带 H1；以 `> **模板：{名称}**` 起始的前置 blockquote 承载元信息与使用说明，接 `---` 分隔线 | **MUST** 恰有一个 H1（即目标文档的标题） |

- **哨兵写法**：单段用 `<!-- TEMPLATE:BEGIN -->` / `<!-- TEMPLATE:END -->`；多段用 `<!-- TEMPLATE:BEGIN {段名} -->`，段名 **MUST** 与哨兵上方的 `> **{段名}**` 可见标签一致（哨兵参数内不写反引号）。哨兵 **MUST** 成对、不嵌套，各自独占一行。
- **实例化**：AI 复制哨兵之间的内容并**删除两行哨兵**；哨兵外的模板名、元信息与使用说明 **MUST NOT** 进入目标文档。目标文档从哨兵内 **H1 + 元信息表** 起笔，**MUST NOT** 把前置 blockquote（含「模板：…」「通用规则」「本模板」「结构依据」「正文边界」及历史误用的「定位」标签，或其中的 RFC `MUST`/`MUST NOT` 句）改写粘贴到实例。
- **元信息位置**：使用说明 **MUST** 置于哨兵之外（前置），**MUST NOT** 出现在待复制正文内。前置 **MUST NOT** 使用易被当成正文栏目的标签名（如单独一行的 `> **定位**`）；类型用途写进 `> **模板：…**` 同行括号即可。
- **待复制正文禁区**：哨兵内 **MUST NOT** 含写作约束（如 `编码形式` / `项目前缀` / `表达强制约束` 及 RFC `MUST` / `MUST NOT` / `MAY`）与技能包路径（`references/`、`../../references/`、`assets/guides/`、`SKILL.md`）；占位符 `{...}` 内的填写提示除外。这些只允许出现在哨兵外的使用说明。`--check-templates` 会拦截；实例侧见 `check_docs.py`「疑似模板前置泄漏」。

### 整篇型模板共用

下列事项只在本文件与 `references/` 各写一次。各模板前置说明 **MUST NOT** 复述，只写本类型相对全局规则的增量。

| 事项 | 单点 |
|------|------|
| 占位符与 `{当前用户.作者}` | 上文《编写约定》；解析链见 [runtime-config.md](../../references/workflows/runtime-config.md) |
| 四态、新建默认 `初稿`、缺字段判定 | 下文《状态值标准》；[status-definitions.md](../../references/status-definitions.md) |
| 编码形态、项目前缀、交叉引用、独立定义块 | 上文《编写约定》；[coding-system.md](../../references/coding-system.md) |
| 定义块形态、属性封闭集、`出处` / `来源` / `依赖`、链接类每行一个对象 | [coding-system.md · 细项定义块形态](../../references/coding-system.md#细项定义块形态mandatory) |
| 清单范围、分配、升序与缺口、变更记录倒序、本文引用 | [编码分配管理](../../references/coding-system.md#编码分配管理)；[本文引用](../../references/coding-system.md#本文引用跨文档钉住mandatory) |
| 文档修订号、产品版本、产品基线 | [status-definitions.md · 变更流程与版本号](../../references/status-definitions.md#变更流程与版本号统一mandatory)；[product-version.md](../../references/product-version.md) |
| design-doc版本（封面 `design-doc版本`、README `design-doc版本目标`）与升级影响表 | [spec-upgrade.md](../../references/spec-upgrade.md) |
| 术语定义、全局术语表、`所用术语` | [glossary-conventions.md](../../references/glossary-conventions.md) |
| 维护性变更、维护行 `N（维护）` | [maintenance-change.md](../../references/workflows/maintenance-change.md)；[status-definitions.md · 维护性变更](../../references/status-definitions.md#维护性变更第三维度mandatory) |
| 实例化与哨兵 | 上文《模板边界（哨兵）》 |

关联文档填对应上层文档编码：元信息表已占位，不必在使用说明里重复。标题层级随父小节，**MUST** 比父小节深一级（见定义块形态），模板骨架里的 `###` / `####` 即示例，不必在使用说明里再声明。有同层支撑时在 `来源` 之后写 `依赖`，无则不要写空行；正式 FR / NFR 应当有 `验证方式` 指向 AC。

填写时还遵守：

- **元信息表**紧接 H1，不另设「文档信息」小节。`修订版本号` 起始 `1`；README `产品版本` 为两段 `vX.Y`；基线文件 `baselines/vX.Y.yaml`（tip=`baseline_revision`）。`引入版本` / `退出版本` 由立新基线回写，新建 **MUST NOT** 预填。
- **变更记录**语义行首列是整数修订号，与元信息 `修订版本号` 一致；**MUST NOT** 再写 `v1.0`。语义行只记状态转换（创建 / 解冻 / 复活 / 定稿 / 作废），同一状态内的修改并入当前行、不逐次追加。非语义维护在 `{当前修订号}（维护）` 行（全角括号）写入片段，同号至多一条、后续批次追加到该行；片段格式 `MNT-YYYY-MM-DD-NN {类型}：{说明}`，整行末尾一次 `；语义不变`，**MUST NOT** 新开维护记录表或维护小节。
- **可选小节**（标题含「可选」）无内容时删除该节，不要写「无」占位。
- **可选属性行**（`处理规则`、`依赖`、`取值范围`、`触发动作`、第二条及以后的 `来源`）无对象时删除该行，不要留空链接。一条定义块先写一个主 `来源`；确有多个派生依据再追加行。
- **维护细节**：非语义维护在 `{当前修订号}（维护）` 行写入片段（同号至多一条）；旧称 / 旧路径等写进该片段说明（如 `旧称 → 新称`），需要更多上下文时写正文段或术语表《补充信息》。**MUST NOT** 新增 `曾用名` 一类专用属性行、段位或列。
- **术语行与术语块**：元信息 `所用术语` 只写逗号/顿号分隔的名称，不加链接、编码或括号说明；无重点术语时删除该行。本文未引入术语时整节删除 `## 术语和概念`，不写「无」占位。术语块不是设计细项，**MUST NOT** 写 `细项状态` / `修订版本号`，也不进入细项清单与全局索引；可选段落无内容时删除。
- **FR / NFR 正文首段**按 [需求陈述](../../references/coding-system.md#需求陈述should) 的「系统应当」句式填写。
- **路径占位符**（`{L1 文档相对路径}` 等）实例化后 MUST 以 `./` 或 `../` 开头，MUST NOT 只填文件名（见 [交叉引用规则 · 链接路径](../../references/coding-system.md#链接路径mandatory)）。
- **L2《系统上下文》**写产品边界（谁用、连谁）；**L3 同名小节**写架构边界（信任、集成、部署）。二者都要时各自落在本层，不要互相复制。各层回答哪一句见 [layer-system.md · 分层问题](../../references/layer-system.md#分层问题对层判据)。

## 快速模板选择

### 项目管理模板

| 类型 | 模板名称 | 用途 | 模板位置 |
|------|----------|------|----------|
| README | 项目文档索引 | 全局编码索引、文档导航、编码计数器 | [readme-template.md](readme-template.md) ✅ |
| 术语表 | 全局术语表 | 全项目术语索引与唯一定义位置（无编码、无四态） | [glossary.md](glossary.md) ✅ |

### 设计文档模板（L0-L6）

| 层级 | 模板名称 | 状态值 | 主要内容 | 模板位置 |
|------|----------|--------|----------|----------|
| L0 | 战略与愿景 | 初稿/正式/草案/废弃 | 愿景、目标、成功标准（MET） | [l0-strategy.md](l0-strategy.md) ✅ |
| L0 | 产品路线图 | 初稿/正式/草案/废弃 | 阶段与主题演进（Timeline / Journey 视图） | [l0-roadmap.md](l0-roadmap.md) ✅ |
| L1 | 利益相关者需求 | 初稿/正式/草案/废弃 | 利益相关者、场景需求 | [l1-stakeholder.md](l1-stakeholder.md) ✅ |
| L2 | 系统/产品需求 | 初稿/正式/草案/废弃 | 功能需求、非功能需求（约束，非实现） | [l2-requirements.md](l2-requirements.md) ✅ |
| L3 | 概念架构 | 初稿/正式/草案/废弃 | 原则、组件、宏观决策（非特性清单） | [l3-concept-architecture.md](l3-concept-architecture.md) ✅ |
| L4 | 逻辑/系统设计 | 初稿/正式/草案/废弃 | 系统设计、接口契约、动作 | [l4-system-design.md](l4-system-design.md) ✅ |
| L5 | 详细设计 | 初稿/正式/草案/废弃 | 详细设计单元（DDU）、结构、契约与数据、行为与算法、运行、表现与交互、约束与异常（按需视角） | [l5-detailed-design.md](l5-detailed-design.md) ✅ |
| L5 | 编码规范（可选） | 初稿/正式/草案/废弃 | 源代码实现约束（非文档 ID）；默认不必建；约束升 RUL/CON；见 [coding-standards.md](../../references/coding-standards.md) | [l5-coding-standards.md](l5-coding-standards.md) ✅ |
| L6 | 验证与确认 | 初稿/正式/草案/废弃 | 验证策略、测试场景、需求追溯 | [l6-verification.md](l6-verification.md) ✅ |

### 专项模板

| 类型 | 模板名称 | 状态值 | 用途 | 模板位置 |
|------|----------|--------|------|----------|
| ADR | 架构决策记录 | 初稿/正式/草案/废弃 | 宏观架构级决策的一事一档，与 `DEC` 的切分见 [type-profiles.md · ADR 与 DEC 的定位](../../references/type-profiles.md#adr-与-dec-的定位)；存放于 `L3-architecture/`（ADR 归属 L3），**不设** `adr/` 子目录 | [adr.md](adr.md) ✅ |
| EVAL | 基线评估报告 | 初稿/正式/草案/废弃 | 相对产品基线的内部评估长文（证据）；结构见 [eval-report-profile.md](../../references/eval-report-profile.md)；与 REF/TC/MET 切分见 [type-profiles.md · EVAL](../../references/type-profiles.md#eval-与-adr--ref--tc--met)；存放于 `L6-verification/`，**不设** `eval/` 子目录 | [eval.md](eval.md) ✅ |
| REF | 外部参考资料 | 初稿/正式/草案/废弃 | 管理外部参考资源 | [ref.md](ref.md) ✅ |
| PLN | 产品规划总览 | 初稿/正式/草案/废弃 | 登记当前不做、留待将来考虑的待议想法 | [planning.md](planning.md) ✅ |

### 相关说明（非本目录模板）

| 说明 | 位置 |
|------|------|
| 流程图格式 | [../guides/flowchart-guide.md](../guides/flowchart-guide.md) |
| 系统根 README / 系统发布清单 / 子系统归属片段 | [system-design-doc · 模板](../../../system-design-doc/assets/templates/index.md) |

## 使用方法

1. **选择模板**：根据文档类型打开上表对应文件
2. **复制内容**：取哨兵之间正文，删除两行哨兵；哨兵外的模板名与使用说明不进入目标文档（细则见《模板边界（哨兵）》）
3. **按共用规则填写**：见《整篇型模板共用》；本类型增量见各模板前置说明

## 状态值标准

状态值按 [状态定义](../../references/status-definitions.md) 执行：

- **设计文档**（字段名 `状态`）：初稿/正式/草案/废弃，新建默认 `初稿`
- **编码细项**（字段名 `细项状态`，索引/清单列同名）：同上四态，新建默认 `初稿`；与文档状态**同一枚举、不同字段、各自取值**
- **ADR / EVAL / REF / PLN**：共用同一四态，**不设专属枚举**（ADR 的「拒绝」以 `废弃` + 废弃类别 `评审未通过` 表达，「取代」以 `废弃` + 废弃类别 `被替代` + 替代方案表达；REF 的时效信息记在 `来源版本` / `最近核验日期` 等记录型字段；EVAL 定稿表示可作证据引用，不表示可实现）
- **需求追溯**（字段名 `追溯状态`，记录型）：未追溯/已追溯/不适用（L6 只记追溯覆盖关系，不记测试执行结果）

> 各状态集合、流转与修订号递增时机的完整表述，单点承载于 [status-definitions.md](../../references/status-definitions.md)；产品版本见 [product-version.md](../../references/product-version.md)。

## 结构说明

- **模板**（本目录）：独立 `.md` 文件，按需加载；正文边界由 HTML 注释哨兵界定（见《模板边界（哨兵）》）。
- **专项规范**（[`../../references/`](../../references/)）：编码、层级、状态、审核、废弃等规则完整表述的单点承载处；本目录与其他文件出现不一致时视为规范缺陷，当轮修正。
