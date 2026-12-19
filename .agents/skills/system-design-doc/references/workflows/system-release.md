# 系统发布（产品集）

## 什么是系统发布

`ued/releases/sys-vX.Y.yaml` 把某一时点**纳入本次组合**的子系统与外部依赖锁成一个可复现的组合，并通过 `architecture_rev` 绑定本次组合所依据的系统架构正式修订。发布是**可选动作**，不要求覆盖全部 `正式` 成员；规范只要求纳入项之间依赖闭合。它是**组合锁**，不是设计基线：

- 不含设计细项；
- 不参与 `design-doc` 的 PATCH / MINOR / MAJOR；
- 不可变：发布后不改，错了发新版本。

## Checkpoint（MUST）

创建系统发布前按 [skill-update.md](../skill-update.md) 做一次技能包版本检查（可用缓存）；有更新只提示。目标 ≠ 已装时先请用户确认。

创建系统发布前，给出短计划并等待人确认：

- 系统版本号 `sys-vX.Y`；
- 本次组合依据的系统架构修订号 `architecture_rev`（必须是 `system-architecture.md` 修订记录中已存在的 `正式` 修订）；
- 参与子系统清单（键 + 当前 `vX.Y` + `baseline_revision`）；
- 外部依赖清单与版本；
- 本轮是否有 MAJOR 接口变更、是否所有消费者已适配；
- 与上一系统版本的差异摘要。

AI **MUST NOT** 自行创建或修改系统发布。

## 前置检查

1. `ued/architecture/system-architecture.md` 存在，且待绑定的 `architecture_rev` 已在其「修订记录」表中标记为 `正式`。
2. 本次纳入的子系统均为 `正式`，均有 README `产品版本` 与对应 `baselines/{vX.Y}.yaml`，且均已在系统架构职责分配表完成登记。
3. 纳入子系统的基线无待 PATCH 的 revision 漂移；有则先 PATCH（成员变化先立新基线）。
4. 纳入子系统的基线已填写 `depends_on` / `external_deps`。
5. 依赖目标均已登记且 `正式`，目标版本基线存在。
6. 纳入的子系统 `design-doc` 检查通过。
7. 本轮 MAJOR 变更的消费者已更新基线。

## 编写发布清单

先选定纳入本次发布的子系统：可以一次纳入全部 `正式` 成员，也可以只纳入本次交付相关的成员；无论哪种，`depends_on` 指向的目标都必须一并纳入。

1. 选择系统版本号：
   - `sys-vX.Y` 只表达系统组合版本，与子系统版本无关；
   - 组合发生不兼容变化（如子系统 MAJOR 升级、接口不兼容、重大系统架构拆分）→ 升 X；
   - 仅新增 / 兼容调整 → 升 Y；
   - 不存在 `sys-vX.Y.Z`，也不存在 PATCH。
2. 新建 `ued/releases/sys-vX.Y.yaml`（已存在则拒绝覆盖）：

   ```yaml
   release: sys-v1.0
   architecture_rev: 1
   created: 2026-11-24
   note: "首个产品集发布"
   subsystems:
     - subsystem: crm
       product_version: v3.1
       baseline_revision: v3.1.2
     - subsystem: oms
       product_version: v2.5
       baseline_revision: v2.5.4
   external_deps:
     - name: identity-provider
       product_version: v4.0
   ```

3. 在系统根 README 的系统发布索引追加一行：

   ```markdown
   | sys-v1.0 | 2026-11-24 | 首个产品集发布 | [清单](releases/sys-v1.0.yaml) |
   ```

4. 运行校验：
   ```bash
   python3 .agents/skills/system-design-doc/scripts/check_system.py -p ued
   ```

## 发布项规则

发布清单 **MUST**：

- 新发布 **MUST** 填写 `architecture_rev`（正整数），且该修订号在 `ued/architecture/system-architecture.md` 的「修订记录」表中真实存在、不大于当前修订号、且 `版本类型 = 正式`（不得引用 `初稿` 或未来修订）；历史存量清单缺此字段时检查器给 WARNING，**MUST NOT** 为补字段而改写已发布的历史清单；
- 每个子系统至多一次；发布时纳入项须为 `正式`（历史清单中事后 `废弃` 的项保留）；
- 不包含 `初稿` 子系统（`废弃` 也不进入新发布）；
- 含 `废弃` 成员的清单只告警而非报错：历史清单允许保留，新发布 **MUST** 移除；
- **不要求覆盖全部 `正式` 成员**：未纳入者只是不在本次组合内；
- 每项 `product_version` 两段，`baseline_revision` 三段且前两段一致；
- 每个 `baseline_revision` 出现在对应基线 `patch_log` 中；
- `depends_on` 的目标也在清单中，版本完全一致；
- 覆盖清单内每个子系统的 `external_deps`，同名同版本；
- 外部依赖无版本冲突；
- `release` 与文件名一致；文件不可变。

## 发布后

- **MUST NOT** 修改该文件，包括「小修小补」。
- 发现错误 → 发新的 `sys-vX.Y`，在 `note` 说明取代关系。
- 子系统后续发版或系统架构后续修订**不会**自动改变已发布清单；要采用新组合或新架构，发新的系统发布。
- 历史发布清单与对应的历史架构修订记录永远保留，用于追溯当时验证过的组合与架构依据。

## 与子系统发版的顺序

```text
系统架构修订定稿（architecture_rev）
→ 子系统设计/实现 → 子系统基线（PATCH/MINOR/MAJOR；依赖按写入时机处理）
→ 纳入的子系统检查通过 → 系统发布（组合锁，绑定 architecture_rev）
```

依赖的写入时机见 [version-alignment.md · 依赖字段的写入时机](../version-alignment.md#依赖字段的写入时机)。

**MUST NOT** 先发系统发布再补子系统基线或补架构修订；也 **MUST NOT** 在系统发布中写入不存在或未验证的版本。
