# 产品基线 PATCH / MINOR / MAJOR

> 人确认 PATCH、立新基线，或 Checkpoint 5 确认动基线时加载。

**MUST 读**：[`product-version.md`](../product-version.md)。

首份基线、MINOR、MAJOR 执行前按 [skill-update.md](../skill-update.md) 做一次技能包版本检查（可用缓存）；PATCH **MUST NOT** 为此检查。有更新只提示。目标 ≠ 已装时先请用户确认。

执行见 [升产品版本（MANDATORY）](../product-version.md#升产品版本mandatory)。先判断这次是「更新当前基线的 revision」还是「立新基线」：

- 更新当前基线（revision 同步、澄清纠错；**首份基线**另可增删成员）：`check_docs.py --bump-product --patch --note '…'`
- 首份之后的成员变化，或人审后决定再立一份基线：`--bump-product --minor`
- 主版本：`--bump-product --major`

**首份基线**（`prev` 为空，通常是 `v1.0`）可在尚无后继时反复增删成员；成员增删只改 `items`，`added` / `removed` 恒空。首份创建时不写谱系，立后继时才按最终 `items` 回写 `引入版本`。PATCH 是同步当前工作集，不是成员变更审批。首份之后，成员集合在创建时固定，成员进出 **MUST** 立新基线。PATCH 不另立基线文件、不留历史内容，也 **MUST NOT** 触碰 `depends_on` / `external_deps`（写入时机见 system-design-doc 版本对齐）。README / 文件名两段 `vX.Y`；tip 为 `baseline_revision`（`vX.Y.Z`），是当前工作 tip 而非不可变快照标识。MINOR/MAJOR 立新基线后，旧文件即成历史基线、只读。不解冻、不改修订号、不改本文引用、不写 git/svn/构建号。定稿 **MUST NOT** 写基线或手填谱系。

**说明用语（写 `--note` / README「说明」前核对）**：成员关系只用 [glossary-conventions.md](../glossary-conventions.md) 所列规范表达，且语义与事实一致（「可入基线」≠「基线成员」等）；**MUST NOT** 使用未收口同义叫法。详见同文「禁未收口指称」与 [product-version.md](../product-version.md) 中 `patch_log` 行。
