# 创建新文档

> 新建 `ued/` 下整篇文档时加载。成熟系统从已有文档/代码纳入设计时，先走 [reverse-from-existing.md](reverse-from-existing.md)，再按需用本流程落单篇。

**MUST 另读**：[`assets/templates/index.md`](../../assets/templates/index.md)、[`layer-system.md`](../layer-system.md)。增量能力先完成 [change-feature.md](change-feature.md)。

1. 确认 `ued/` 目录结构；增量则先向上核对。按 [skill-update.md](../skill-update.md) 做一次技能包版本检查（可用缓存）；有更新只提示，不阻断起草。目标 ≠ 已装时先请用户确认，再写新文档。
2. 从 `assets/templates/` 取模板；**默认按需裁剪，禁止无指令全量生成 L0–L6**。
3. 按模板生成，**MUST NOT** 含工程实现源码或构建/CI 命令；编码规范允许的最小示意/伪代码除外。
4. **Checkpoint 1**：暂停，确认大纲与核心细项（增量时含上层是否同步）。
5. 确认后按 [allocate-and-lock.md](allocate-and-lock.md) 分配编码。
6. 立即更新当前作用域 `README.md` 与文档末尾清单（状态默认 `初稿`）。单系统改 `ued/README.md`；多子系统结构改 `ued/{subsystem}/README.md`（系统根注册表由 system-design-doc 维护）。
7. 自检：与上层无冲突；标题适度宽泛；类型码只在定义层写定义块——详细设计里的「系统应当」先落到 L2 的 FR/NFR；按 [review-guidelines.md](../review-guidelines.md) 过锁定与措辞。
