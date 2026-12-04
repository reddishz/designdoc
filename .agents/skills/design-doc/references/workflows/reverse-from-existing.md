# 逆向接入（先有产品，后落设计）

> 成熟系统、已有文档/代码、要把设计纳入 `ued/` 时加载。绿田从零新建仍用 [create-document.md](create-document.md)。

**MUST 另读**：[`layer-system.md`](../layer-system.md)、[`allocate-and-lock.md`](allocate-and-lock.md)、[`before-code-change.md`](before-code-change.md)（Gate 与本流程 Checkpoint 的衔接）。落单篇时再读 [create-document.md](create-document.md)。

## 总原则

1. **代码不是设计权威。** 实现只是证据候选；未经人审，MUST NOT 把代码行为写成「系统应当」、`CON` 或 `DEC`。
2. **不逐篇映射资料。** 只纳入需要被定义、引用、维护或验证的设计内容；不为「资料齐全」给每份材料开文档或编码。盘点材料（承接/排除说明）MAY 放在 `ued/` 之外，不必进设计正文。
3. **证据不足不补全。** 无法确认的意图用 `初稿` + 说明标缺口与拟补充途径（代码反推或其他），不擅自写成已定论。
4. **单一权威（含语言）。** 同一设计对象不得因语言或载体出现两份互相独立的权威。表述语言见作用域 README 可选 `文档语言`（缺省中文；见 [runtime-config.md](runtime-config.md)）。

## 阶段 A：已有设计落盘

**输入**：现有设计/需求文档、已确认的外部约束与依赖、已明确的架构结论等。

1. **盘点单位是可识别的设计内容，不是源文件整篇。** 同一源文件可拆成多条承接，也可只承接其中一部分并对其余给出排除理由；对每条给出**承接**（层/类型，落盘后补编码）或**排除理由**。代码只作索引线索，不作权威。
2. 已确定的设计对象按现有类型落文档/细项（状态默认 `初稿`），不另造层级或类型。
3. 缺**局部细节**时，可审慎对照代码补一句一格；**MUST NOT** 据此新开大块章节、成批细项或整篇文档。
4. 本阶段通常尚无产品基线，不急定稿；定稿走人确认后的既有生命周期即可。
5. **Checkpoint A**：确认盘点完整（每条设计内容有承接或排除）、阶段 A 范围内对象已落齐，并确认「可进入阶段 B」。未通过 **MUST NOT** 开始阶段 B。

## 阶段 B：从实现补全设计

目标是**补全设计**，不是先登记 `REF`，也不另建暂存区或中间对象类型。

1. **梳理**：对照代码列出实现事实，并整理「拟新增细项 / 拟补全细项」工作清单（当轮对话即可）。
2. **比对**：与阶段 A 对照，分为 **一致** / **实现漂移** / **意图不明** / **纯实现细节（不形成独立设计对象）**。第四桶不落细项，也不升为 `DDU` 等；仅当满足既有升码/粒度门禁时才进入拟落项清单。
3. **Checkpoint B（人审）**：呈交清单、分桶结果与处理选项（改设计 / 改代码 / 标遗留）；人审裁定漂移与不明项。一致项可按人审范围直接补全；纯实现细节默认不落项。
4. 人审通过后，按 [create-document.md](create-document.md) / [allocate-and-lock.md](allocate-and-lock.md) **直接**落或补设计细项；未通过的不写入或按人意标遗留。未确认缺口保留说明。
5. 定稿与基线仍走 [lifecycle.md](lifecycle.md) / [baseline-change.md](baseline-change.md)；AI **MUST NOT** 自行定稿或 `--bump-product`。

若取证结论要改动既有 **`正式`** 文档的语义，按 [before-code-change.md](before-code-change.md) 判定 **B** 解冻，**MUST NOT** 借本流程绕过。

## 与 Gate、基线

- 编辑 `ued/` 前仍输出 Gate 记录；纯逆向回填取判定 **C**。本流程的 Checkpoint A / B **替代** C 的 HP1 / HP2，且**不进入实现**（见 [before-code-change.md · 逆向回填](before-code-change.md#逆向回填成熟系统补齐设计)）。
- 回填期文档保持 `初稿`；首份基线前，回填设计不作为实现依据。
- 回填期实测/评价：MAY 写 EVAL（候选设计，见 [type-profiles.md · EVAL](../type-profiles.md#eval-与-adr--ref--tc--met)），或材料暂放 `ued/` 外；不新造证据类型。
