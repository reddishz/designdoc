# design-doc

与 AI 协作编写标准化的产品设计文档：分层清楚、编码可追溯；定稿并进入当前产品基线后，才作为实现依据。

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Skill](https://img.shields.io/badge/design--doc-v10.69-blue.svg)](./.agents/skills/design-doc/SKILL.md)
[![Skill](https://img.shields.io/badge/system--design--doc-v2.9-blue.svg)](./.agents/skills/system-design-doc/SKILL.md)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Standard-green.svg)](https://agentskills.io/specification)

把本仓库的 skill 装进项目后，直接对 AI 说「写一份 L4 系统设计」即可。多数项目从需求（L2）和系统设计（L4）起步，不必一次生成全套。单系统用 `design-doc`；由多个子系统组成的系统另加 `system-design-doc` 管注册表、依赖钉住与系统发布。

## 实际案例

- [iSouQuote](https://isou.net/)：项目规划、成本测算与报价。设计文档见 [isou.net/design](https://isou.net/design)；索引、产品基线与编码一览见 [设计文档索引](https://srs.pub/case/isou-ued.html)。
- [OpenDMR](https://github.com/reddishz/OpenDMR)：宝锋 DM-32 / DM-32UV 开源 DMR 固件。设计文档见 [`ued/`（develop）](https://github.com/reddishz/OpenDMR/tree/develop/ued)。

## 为什么使用 design-doc？

| 没有它时 | 有它之后 |
|---------|---------|
| 文档格式不统一，每个团队各有风格 | 统一模板，AI 按同一套规范写 |
| 结构混乱，审阅困难 | L0–L6 分层，按需选用 |
| 需求改了找不到影响面 | 每条设计有唯一编码，互相用编码引用 |
| 草稿被拿去写代码，正式内容被随手改掉 | 只有进了当前产品基线的正式内容才拿去写代码；改正式内容要解冻 |
| 对不对全靠人眼 | 有审核清单，也可以跑检查脚本 |

## 功能特性

- **分层文档** — 从战略、需求、架构到详细设计与验证；未指定时默认写 L2 或 L4
- **单一作用域** — `design-doc` 一次只维护一个系统或一个子系统；多子系统结构下每个 `ued/{子系统}/` 各有一套元信息、编码索引和产品基线
- **系统与子系统** — 配套的 `system-design-doc` 确立系统架构权威（`ued/architecture/` 定义子系统职责分配、系统交互、`SYS-CON` 约束与 `SYS-ADR` 决策），并维护 5 列子系统注册表、跨子系统依赖钉住和绑定 `architecture_rev` 的不可变系统发布清单
- **现成模板** — 含产品路线图、规划总览、架构决策（ADR）和外部资料（REF）
- **全局编码** — 文档和细项都有唯一编号，正文用编码跳转，不用「见上一节」
- **四种状态** — 初稿 / 正式 / 草案 / 废弃。正式后不就地改含义；废弃保留编号，便于追溯
- **术语单一权威** — 全局术语表固定为 `ued/glossary.md`，每个术语只有一个权威定义；概念指称须可追溯权威、禁止未收口同义叫法；新术语按判定流程先定义再使用
- **维护性变更** — 统一用语、修正措辞或引用路径、名称非语义调整等不改含义的维护，在变更记录留下 `N（维护）` 行（同号一条，后续批次追加为片段），不改状态、修订号或基线，与实质变更分开处理
- **产品基线** — 每个产品版本一份可实现细项清单；首份基线可在开发期增删成员，后续基线成员变化立新基线，写代码只认当前版
- **按文档实现** — 改功能/修 bug 先对照设计文档；实现只依据已定稿且已入当前产品基线的内容，未入基线会先拦住
- **可检查** — `check_docs.py` 核对编码、状态、引用是否对得上；`--check-skill-update` 提示已装技能包是否落后上游
- **多 IDE** — Cursor、Windsurf、Claude Code、VS Code 等可自动发现本 skill

## 版本演进

只列主线；各版细则见提交记录。

| 版本 | 主要变化 |
|------|----------|
| v10.69 | 版本发现把畸形/截断 HTTP 收成可报告结果；误用检查开关直接报错；目标版本按全量检查口径读取并忽略围栏内示意表。全局安装仍允许，但项目接入与已装版本以项目内技能目录为准（配套 system-design-doc v2.9） |
| v10.68 | 版本发现缓存绑定读取点；发布日须为真实日期；对照结果补 `已装超前`；安装说明不再禁止全局安装（配套 system-design-doc v2.8） |
| v10.67 | 安装说明补 `npx skills add`；版本发现与对齐同样落到 system-design-doc v2.7 |
| v10.66 | 落实设计卡住时向用户提示反馈：GitHub Issues 或邮件 |
| v10.65 | 技能包版本发现：VERSION/released、上游对照、约定时机提示 |
| v10.64 | L1 出处可定位；STK 实质差异拆分；场景优先级不继承 FR；矩阵不适用须理由 |
| v10.63 | 访谈/故事/纪要不另立「素材」；要素融入 L1 STK/SCN/CON |
| v10.62 | L1 识别提示（买/用/批/供/约束）；访谈/故事确认后进 STK/SCN，勿整份塞 REF |
| v10.61 | 有 L2 无 L1：须补最小 STK/SCN 或 README 留据；审查与逆向裁层对齐 |
| v10.60 | 审查轻量补：验证总策略覆盖适用 FR/NFR；跨层设计闭环编排（不新增类型/矩阵） |
| v10.59 | 审查收口：逆向回填仍须正式文档 HP1；E0–E3/裁层留据口径；L4 `触发动作` 可选标注；EVAL `关键` 语义 |
| v10.58 | 有意未入基线：`未入基线原因`+`建议复审日期`；YAML 仍为成员真源；悬空正式可检 |
| v10.57 | 细化逆向接入：证据等级、落槽表、手段剥离、漂移三选一与 Checkpoint B 呈交表（存量不强制重写） |
| v10.56 | 一致性收口：EVAL `评估类型`/`后续动作`、IF `触发动作` 入封闭集、依赖互斥与本文引用补全、PLN 登记/创建日期分工、审查清单补漏 |
| v10.55 | 禁未收口指称接上架构权威；清除「适用范围」残留语义（配套 system-design-doc v2.6） |
| v10.54 | 与 system-design-doc 划清术语职责：产品概念归 design-doc；架构实体/关系归系统技能；撤回子系统适用范围导向（配套 system-design-doc v2.5） |
| v10.53 | 收口术语：名称/定义分权；算法局部≠临时量；基线用语按语义分列；外部标准登记规则；说明文本术语扫描 |
| v10.52 | 概念与术语管理 T1–T6：权威优先、相关才定义、内涵定义、禁未收口指称；基线说明用语对齐；借鉴 ISO 704/10241-1 且规则自包含 |
| v10.51 | 扩 RUL 定义含实现约束；划清产品级质量规则与工程习惯；编码规范模板 `来源` 标明可选 |
| v10.50 | 收口编码规范：不变量 5 与规范力/许可领域/冲突优先级/迁移双权威；模板增例外表与待确认节 |
| v10.49 | 新增可选《编码规范》L5 文档形态：内容领域与规则属性框架；默认不必写；门禁级规则用 RUL/CON，不新增类型码 |
| v10.48 | 收口《产品设计资产》：划清与验证证据/插图边界；组织单元与根文件并存；路径示例与 `assets/` 跳过扫描回归 |
| v10.47 | 新增《产品设计资产》：非文档型交付物的定义/纳入/组织/引用/维护；检查器跳过作用域 `assets/` 下 `.md` |
| v10.46 | 版本字段改名（`design-doc版本目标` / `design-doc版本` / `design_doc_version`）；作用域 README 末低调 design-doc 页脚；配套 system-design-doc v2.4（`system-design-doc版本*`） |
| v10.45 | 澄清逆向盘点按设计内容、阶段 B 增「纯实现细节」桶；EVAL 允许首份基线前评价候选设计 |
| v10.44 | 新增成熟系统逆向接入两阶段流程（含 Gate C 衔接、盘点完整与分桶人审）；作用域 README 可选 `文档语言`（缺省中文） |
| v10.43 | 新增载体细项 `TABLE` / `GRAPH`（L3–L5，共用现有治理）；细项定义块不可嵌套（检查器 ERROR）；升码门禁见 type-profiles |
| v10.42 | 修正 v10.41 模板：`## 应用修订号` 改为按 `baseline_revision` 指代前三段，去掉「见上表」。该句会进入项目 README，位置式引用在 README 上同样是 ERROR，不为 README 开豁免 |
| v10.41 | 生成的 README 用产品自己的说法：记录表为 `## 产品基线`，列名 `产品基线`；`## 应用修订号` 写成前三段取当前产品基线、第四段由本应用生成（默认 `YYYYMMDDHHMMSS`），不再转述规范 |
| v10.40 | 收口基线范围：基线是人审之后的设计标准；成员未变化时只在人审后再立一份基线。去掉对外发版、里程碑、评估基线与为发行而冻结，历史基线改为有后继后只读。README 章节改为 `## 基线记录`，缺少或仍叫发版记录时 `--bump-product` 拒绝执行 |
| v10.39 | 收口版本模型：字段 `full_version` 改名 `baseline_revision`（无兼容读取，system-design-doc 同步）；`产品版本` 仅为沿用的字段名，表示产品基线身份 `vX.Y`；应用版本号只规定结构与归属（前三段取基线，第四段由应用定义、推荐默认时间戳），删除对外展示、构建与落实的 MUST；`--bump-product` 发现发版记录表头未迁移时先拒绝 |
| v10.38 | 规定应用版本号为四段 `A.B.C.D`：前三段为当前产品基线的基线 `vX.Y.Z`（`baseline_revision` 去掉 `v`，设计文档决定，只随基线动作变化），第四段为应用修订号（应用定义，建议默认格式化时间戳，设计文档不追踪）；删除规范中的外部版本规范字样，统一用产品基线身份 `vX.Y` 与基线 `vX.Y.Z`；发版记录首列改为基线，每次动作一行；作用域 README 模板新增 `## 应用修订号` 固定说明（缺失 INFO）。`--print-release-version` 仍单行输出前三段；基线成员语义不变 |
| v10.37 | 产品基线不再收录 `PLN`：正式规划项只表示想法已定论，不进入 `items`，也不再获得新的 `引入版本`；当前基线若仍含 `PLN` 报 ERROR，历史只读基线不改 |
| v10.36 | 补齐全类型通用的 `来源` 方向机检：检查器新增 ERROR「来源自指」与「来源指向下层」，覆盖全部 `L0`–`L6` 活跃细项（无层级的横切文档 `ADR`/`REF`/`EVAL` 与跨作用域依据照常豁免）；负例测试收紧为精确校验严重级别并补齐 `DDU` 下层/自指/横切来源回归用例 |
| v10.35 | 完善 `DDU` 概念定义与追溯边界：明确 `DDU` 既涵盖单架构组件内部结构单元，也涵盖跨架构组件共用构件或通用机制；厘清 `DDU` 的 `出处`（体系外由来）、`来源`（派生依据，非归属关系）、`依赖`（生效前提）与正文/图示（一般调用协作）分工；加强 `DDU` 全场景零 ERROR 回归测试（跨两份 L3 文档、无 L3 场景、`出处` 校验与 `来源` 悬空） |
| v10.34 | 精简 `DDU` 与 L5 模板边界：移除 `DDU` 的 `所属组件` 自有属性，统一通过通用 `来源`（可多行）与 `依赖` 关联上层组件、契约、需求或同层单元；收紧 `DEC` 仅记多备选方案取舍（独立规格体系与共用构件归 `DDU` / `RUL`）；L5 模板支持按主题关联多个上层文档并补齐跨 `CMP`、跨 L5 与 Mermaid 未编码类回归用例 |
| v10.33 | 扩展 L5 详细设计为六类按需视角（结构、契约与数据、行为与算法、运行与资源、表现与交互、约束与异常处理）；新增 L5 锁定类型码 `DDU`（详细设计单元，自有属性 `所属组件` → L3 `CMP`），明确区分 L3 架构组件与 L5 详细设计单元并限定设计粒度边界；明确 L5 类型分工、数据表示的层级归属与 UML/Mermaid 图示规则（图文冲突以文字与正式细项为准）；澄清禁止可执行源码/脚本/构建命令与合法详细设计规格的边界；检查器放宽 L5 必需章节并修复 REF 文档 H1 误报「细项待定稿」 |
| v10.32 | 修正基线 `title` 取值缺陷：只读细项自己的标题行，格式不符不再回退取上一个标题（原缺陷会把别的细项的标题静默记入基线）；基线写入前遇空标题拒绝；检查器新增 ERROR「细项标题行分隔符不合规」，执行已有的「标题行用全角冒号」MUST |
| v10.31 | 修正 v10.30 表述：设计文档不写代码，但应用设计的方案层可以也应当具体设计应用版本号的载体、格式与读取，并约束代码（SHOULD）；等式记 `RUL` + TC，载体与格式按性质记 `CON` / `DEC`，「基线之后才改代码」是流程、不进应用设计约束。取代 v10.30 中「不规定代码如何实现」「可选」的措辞，规则与检查器无变化 |
| v10.30 | 应用版本号作为固定指导：锁定（取基线 `baseline_revision` 去掉 `v`，只随基线动作变化）、提示（定基线时打印并提示更新）、落实（基线之后的代码步骤）、对齐（实现收尾对照表固定含「应用版本号」行，须比对代码实际值）；另有只读 `--print-release-version`。不规定代码如何实现，工具不读写应用代码，不新增编码、属性或检查器规则 |
| v10.29 | 明确 B / C 闭环顺序：解冻确认不作为定稿确认；定稿与基线动作同次确认、不拆开；基线动作未决则不改代码。不改设计语义，检查器无变化 |
| v10.28 | 新增《信息安全威胁分析（STRIDE）》：适用条件、六类威胁、分析步骤（含验证缓解措施）、与 RSK / Safety / 可靠性的边界；评审增信息安全威胁审查入口；L3《安全架构概要》与 L4 模板增入口提示；不新增类型、属性或检查器规则 |
| v10.27 | 借鉴 ATAM（CMU/SEI-2000-TR-004）完善设计论证与评审（不引入评估流程、不新增类型）：ADR 后果增质量目标影响与权衡边界；涉及架构决策或质量目标的 RSK 写明决策、质量响应与判断理由；L3 评审增重要性 × 感知风险提示；NFR 口径补 ATAM 场景概念映射；检查器无变更 |
| v10.26 | 借鉴 SQuaRE（25030 / 25019 / 25002）完善质量需求概念与评审：L6 追溯矩阵为选用汇总（列可裁剪）；MET 评价依据可来自 AC / EVAL / 外部监控（引用按关系语义区分）；新增《质量术语与质量需求的目标实体》；评审增目标实体与条件、MET 评价路径、矩阵与引用一致三项；SCN `预期结果` 选填；检查器无变更 |
| v10.25 | 依据 w3trade 案例核对修正：NFR 可验证口径分数值型 / 判定型；属性存在性定级（SHOULD 不机检）；新增《TC 测试类型与追溯》；锁定类型越层定义补记 v4.6 生效并加 WARNING；检查器新增测试类型 / 测试优先级枚举 ERROR |
| v10.24 | 修正 25010 吸收的三处语义：功能适合性子特征单列、不并入 29148 Complete；适用性表改三种判断；旧类别映射仅作人工建议 |
| v10.23 | NFR 类别按 ISO/IEC 25010:2023 改名（安全拆 Security / Safety）并给迁移提示；新增产品质量属性参考；基线整体判断增加质量属性适用性表 |
| v10.22 | 定稿增加全局交互扫描（候选之外的关键交互）；集合 Consistent 措辞改为「归入集合层面的缺陷」；比对阈值与方式记入质量报告 |
| v10.21 | 集合一致 / 可行 / 可理解补定义与判据；新增比对范围（候选取并集，全量兜底 NFR、总括词需求与 CON，小规模全量）；「只记一次」扩到集合（按根因固定顺序）；须人审增集合质量判断一行 |
| v10.20 | 正式 FR / NFR 的 `来源` 只指向自身或下层同缺来源（ERROR）；SCN 承接沿 `来源` 链追溯；修正 10.19 措辞（无编码依据归 `REF` 或 L1 的 `SCN` / `STK` / `CON`，删「Correct 的集合版」） |
| v10.19 | 正式 FR / NFR 的 `来源` 升为 MUST（缺则 ERROR）；新增 INFO「场景无需求承接」；澄清集合「完整」与「可确认」的区别及 `来源` 的覆盖范围 |
| v10.18 | 需求集合由索引与基线文件界定，定稿做增量检查、基线成员变化时做整体判断；A 类为阻断项，用户接受须记理由；逻辑连接词与 Appropriate 粒度补充 |
| v10.17 | 需求质量对齐 29148:2018：特征对应表、Correct 须人审、需求集合检查（定稿前）；定稿确认前呈现质量报告，问题按证据强度分 A / B / C；单数允许多个条件，模糊词按 5.2.7 扩充 |
| v10.16 | 文档 `作者` 统一取作用域 README 的 `author`，缺失用默认值；每次写入或修改文档时按当前值写入 |
| v10.15 | `DEC` 定义层级放宽为 L3 / L4 / L5，不再对 ADR 做特例；L2 定义 DEC 报 WARNING |
| v10.14 | 托管块精简为 6 条约束（`block=4`），步骤细则交给 Skill 与 workflow；检查器限制规则条数（上限 7） |
| v10.13 | 编码前设计 Gate 新增 M（维护性变更）判定，Gate 记录早于任何编辑，B/C/D 本回合结束等待确认；托管块 `block=3`；宿主适配与宿主无关，Cursor 规则检查改为 `--host cursor` 按需启用；多个带托管块的 AGENTS.md 报告 |
| v10.12 | 新增编码前设计 Gate（动手前输出 Gate 记录，四种判定，改 `ued/` 同样适用）、实现中范围漂移即停与完成后逐条对照；项目接入：根 `AGENTS.md` 托管块（检查块号与正文）、项目级 always-apply 常驻规则、旧式章节迁移；检查器无 `ued/` 时仍检查接入项；术语口径表，「落码」统一为「分配编码」 |
| v10.11 | 新增design-doc版本记录：文档封面 `design-doc版本` 逐篇记录已对齐的规范，作用域 README `design-doc版本目标` 声明升级要求，基线 `design_doc_version` 盖章创建时规范；升级影响表见 `references/spec-upgrade.md` |
| v10.0 | 移除内置多应用模式：`design-doc` 只管单一作用域，多子系统拆到独立 skill `system-design-doc`（注册表、依赖钉住、系统发布）；共享库按普通子系统登记，不再固定 `shared/` |
| v9.0 | 把变更分为维护性与实质性：不改含义的整理记 `N（维护）`，不动状态、修订号与基线；首份基线在开发期可原地增删成员 |
| v8.0 | 全局术语表 `ued/glossary.md` 与文档术语块，一个术语只有一个权威定义 |
| v7.0 | Skill 入口改为按场景路由，流程拆入 `workflows/`；动代码前须先对照设计 |
| v6.0 | 文档与细项统一用整数修订号；产品版本 `vX.Y` 与文档修订分离，并引入产品基线（v6.1 起为 `baselines/vX.Y.yaml`） |
| v5.0 | 跨文档引用钉住被引文档的修订号，避免按旧代际理解新内容 |
| v4.0 | 规范按对象模型拆分：对象、状态、引用、版本各归独立文档，便于按需查阅 |
| v3.0 | 状态即基线：草稿免仪式、正式冻结；废弃只作用于正式对象，并加入定稿提示 |

## 快速开始

### 1. 安装

默认装进**当前项目**的 `.agents/skills/`，便于随仓库共享、按项目钉住版本。单系统装 `design-doc`；多子系统同时装 `system-design-doc`。两个 skill 规则独立，各自带检查器。本机各项目共用时，也可以全局安装。

复制或链接：

```bash
# 在你的项目根执行；路径按本仓库实际位置改
cp -R /path/to/designdoc/.agents/skills/design-doc .agents/skills/design-doc
# 多子系统再加：
# cp -R /path/to/designdoc/.agents/skills/system-design-doc .agents/skills/system-design-doc
```

或用 skills CLI（需 Node.js），在项目根执行：

```bash
npx skills add reddishz/designdoc --skill design-doc
# 多子系统再加：
npx skills add reddishz/designdoc --skill system-design-doc
```

- 项目安装是默认：技能随仓库走，协作者拿到同一版。需要本机各项目共用时，用 `npx skills add ... -g` 装到用户目录即可。
- 下文检查命令按项目内路径写。只做了全局安装时，把命令里的技能目录改成实际安装位置再跑。
- 装上技能不等于项目已接入。项目接入仍要求技能位于该项目的 `.agents/skills/`：根 `AGENTS.md` 托管块和 Cursor 常驻规则写死这一路径，且托管块正文须与技能块源逐字一致，不能靠改路径迁就全局安装。全局安装不能替代项目内这份目录。
- 复制、链接、项目级或全局的 `npx skills add`，已装版本都是当前生效规则。同一项目同时有项目内与全局副本时，以项目内副本为该项目已装版本。仅全局安装、项目内没有副本时，各项目共用该全局已装版本；升级该全局包会同时改变这些项目的已装。若某项目的 `design-doc版本目标` 仍钉在旧版，即进入「升级未完成」，须确认改目标或退回技能包。
- 有意停在旧规范：不要替换技能包，也不要跑 `npx skills update`。
- 升级须人确认后再覆盖文件；文档是否迁移，分别按各技能的 spec-upgrade 影响表判定。版本检查用各技能自己的 `--check-skill-update`，不依赖 Node。

### 2. 开始写

```
帮我写一份用户认证系统的系统设计文档（L4）
```

AI 会选用模板、分配编码，并默认标为「初稿」。提交前会问你哪些条目要定稿。

若要改功能、修 bug 或按文档写代码，它会先对照 `ued/`：该改设计则先改文档；实现时再看状态与当前产品基线，未定稿或未入基线的不会直接拿去改代码。

### 3. 登记项目信息（推荐）

在作用域 `README.md` 里写项目名和作者即可，不必另配模式开关。**单系统**直接把文档放在 `ued/` 下；**多子系统**由 `system-design-doc` 在 `ued/README.md` 维护子系统注册表，每个 `ued/{子系统}/` 再按同一套字段登记。

| 字段 | 说明 |
|------|------|
| `project_name` | 项目 / 子系统名称 |
| `author` / `maintainer` | 默认作者 |
| `project_code` | 可选前缀；留空则用 `FR-001` 这样的简洁编码 |
| `scope` | 作用域范围（可选） |
| `产品版本` | 沿用的字段名，值为当前产品基线身份 `vX.Y`（如 `v1.0`），对应 `baselines/vX.Y.yaml`；与文档修订号无关，**不是**应用版本 |

写法见 [README 模板](./.agents/skills/design-doc/assets/templates/readme-template.md)。缺字段时 skill 会用默认值继续工作，并提醒补齐。

### 4. 检查文档（可选）

```
python3 .agents/skills/design-doc/scripts/check_docs.py -p ued
python3 .agents/skills/design-doc/scripts/check_docs.py --check-skill-update
```

多子系统结构下，对每个子系统分别检查，并把项目术语表指过去：

```
python3 .agents/skills/design-doc/scripts/check_docs.py -p ued/{子系统} --glossary ued/glossary.md
python3 .agents/skills/system-design-doc/scripts/check_system.py -p ued
python3 .agents/skills/system-design-doc/scripts/check_system.py --check-skill-update
```

改标题或作废某条编码前，加上 `--refs {编码}` 可列出它出现过的所有位置。

## 文档层级

各层回答哪一句、写什么，以 [层级定义](./.agents/skills/design-doc/references/layer-system.md#层级定义) 为准。摘要：

| 层级 | 名称 | 核心问题 |
|-----|------|----------|
| L0 | 战略与愿景 | 为什么做 |
| L1 | 利益相关者需求 | 谁需要什么 |
| L2 | 系统 / 产品需求 | 必须满足什么 |
| L3 | 概念架构 | 准备用怎样的系统组织来满足 |
| L4 | 逻辑 / 系统设计 | 这个组织如何落成契约与结构 |
| L5 | 详细设计 | 局部机制如何算、如何转、如何配 |
| L6 | 验证与确认 | 如何证明满足要求 |

多数项目先写 L2 和 L4，其他层用到再补。

## 系统与子系统

当项目由多个子系统组成时，用配套的 [system-design-doc](./.agents/skills/system-design-doc/SKILL.md)：

- 系统根 `ued/README.md` 只写当前结构、架构入口、5 列子系统注册表与系统发布索引；**不持有**产品版本或基线
- `ued/architecture/system-architecture.md` 是子系统职责分配、系统交互与系统级约束（`SYS-CON`）的唯一真源，重大跨子系统决策记为 `SYS-ADR-*.md`；子系统内部 `CMP` 仅表达内部逻辑组件
- 每个 `ued/{子系统}/` 仍按 `design-doc` 维护，各自有产品版本与 `baselines/`
- 共享库没有特殊目录：需要时按普通子系统登记，可以有一个或几个，也可以不建
- 子系统的基线可钉住它依赖的其他子系统版本（精确 `vX.Y`）；系统发布清单按需锁定一组精确版本与 `architecture_rev`，避免接口错配，不要求覆盖全部正式子系统
- 接口不兼容变更走 MAJOR；消费方钉住精确版本，PATCH 不改公开语义

## 支持的 IDE

| IDE | 支持状态 |
|-----|---------|
| Cursor | ✅ 自动发现 |
| Windsurf | ✅ 自动发现 |
| Claude Code | ✅ 自动发现 |
| VS Code | ✅ 自动发现 |
| GitHub Copilot | ✅ 自动发现 |

## 相关技能

本仓库另含 [system-design-doc](./.agents/skills/system-design-doc/SKILL.md)，用于多子系统的系统级编排；两者可单独使用，也可搭配。

动笔写设计文档之前，若想先把问题想清楚，可以搭配 [multi-angle-thinking](https://github.com/reddishz/multi-angle-thinking)：从规划、事实、感受、风险、价值、创意六个角度讨论，再落到本仓库的分层文档。

## 了解更多

`design-doc` 规范入口是 [SKILL.md](./.agents/skills/design-doc/SKILL.md)，模板在 [模板库](./.agents/skills/design-doc/assets/templates/index.md)；`system-design-doc` 入口是 [SKILL.md](./.agents/skills/system-design-doc/SKILL.md)。其余细则：

- [规范索引](./.agents/skills/design-doc/references/README.md)
- [对象模型](./.agents/skills/design-doc/references/object-model.md) — 谁能改什么、如何作废与解冻
- [编码体系](./.agents/skills/design-doc/references/coding-system.md)
- [层级与目录](./.agents/skills/design-doc/references/layer-system.md)
- [状态定义](./.agents/skills/design-doc/references/status-definitions.md)
- [术语与概念](./.agents/skills/design-doc/references/glossary-conventions.md)
- [产品版本与基线](./.agents/skills/design-doc/references/product-version.md)
- [design-doc版本与逐篇迁移](./.agents/skills/design-doc/references/spec-upgrade.md)
- [design-doc 技能包版本发现](./.agents/skills/design-doc/references/skill-update.md)
- [system-design-doc 技能包版本发现](./.agents/skills/system-design-doc/references/skill-update.md)
- [使用卡点与反馈](./.agents/skills/design-doc/references/feedback.md)
- [审核指南](./.agents/skills/design-doc/references/review-guidelines.md)
- [检查脚本](./.agents/skills/design-doc/scripts/check_docs.py)

Agent Skills / IDE 手册见 [docs/](./docs/README.md)。产品需求写法见 [srs.pub](https://srs.pub/)。案例：[iSouQuote · design](https://isou.net/design)、[OpenDMR · ued](https://github.com/reddishz/OpenDMR/tree/develop/ued)。

## 许可证

[MIT License](./LICENSE) — 可用于商业和非商业项目
