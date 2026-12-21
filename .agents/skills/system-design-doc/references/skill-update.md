# 技能包版本发现与对齐

本技能以源码发布：默认分支上的正式提交即当前发布。项目把技能包拷进仓库后，本地不会自动知道上游已前进。本文规定如何发现落后、何时提示、以及人确认后如何对齐。文档迁移仍走 [spec-upgrade.md](spec-upgrade.md)。口径与 [design-doc · skill-update](../../design-doc/references/skill-update.md) 相同，版本号与读取点各自独立。

安装可用复制、链接，或 `npx skills add`（见仓库 README）。无论哪条通道，**已装 = 生效**；`npx skills update` 与手工替换一样，须人确认后才覆盖。版本检查不依赖 Node 或 skills CLI。

更早、尚未包含本机制的拷贝无法凭空获得检查能力，不在本文补救。

## 版本模型

| 概念 | 含义 |
|------|------|
| **已装版本** | 当前生效的本技能包版本（项目内或用户目录全局安装）。Agent **只执行**这一版规则。同一项目同时存在项目内与全局副本时，以项目内副本为该项目已装版本；项目接入仍以项目内为准 |
| **项目目标** | 系统根 README `system-design-doc版本目标`。常态 **MUST** 等于已装版本 |
| **文档版本** | 该篇 `system-design-doc版本`。可暂时落后于目标 |
| **上游版本** | 正式源上 [VERSION](../VERSION) 所载版本 |

- 生效版本 = 已装版本。**MUST NOT** 在已装新包的同时假装仍按旧目标执行。
- 有意停在旧规范：不替换技能包，已装与目标一起停住。
- 目标 ≠ 已装：只视为升级未完成，**MUST** 提示。写新系统文档、定稿、创建系统发布前，**MUST** 请用户选定：确认目标改为已装，或退回与目标一致的技能包。**MUST NOT** 默默混用。
- 已装低于目标：规则不够，**MUST NOT** 声称已按目标工作。
- 上游版本只用于发现「正式源是否已前进」，**MUST NOT** 据此自动改项目目标或技能包。

## 发布契约

本包根目录 [VERSION](../VERSION) 与 `SKILL.md` 的 `metadata.version` / `metadata.released` **MUST** 同版本、同日期。取值：`version` 为裸数字 `主.次`；`released` 为真实日历日 `YYYY-MM-DD`。

```text
version: 2.9
released: 2026-12-21
```

上游读取点（当前）：

`https://raw.githubusercontent.com/reddishz/designdoc/master/.agents/skills/system-design-doc/VERSION`

机器 **MUST NOT** 解析 README 充当版本接口。可用环境变量 `SYSTEM_DESIGN_DOC_VERSION_URL` 改读取点；`SYSTEM_DESIGN_DOC_NO_NETWORK=1` 关闭网络检查。

只读取该公开文件。请求不携带项目名、路径、文档内容或用户标识。访问公开 URL 仍会留下常规网络元信息（如 IP、时间）。网络失败（含超时、畸形或截断的 HTTP 响应）**MUST NOT** 阻断本地工作，也 **MUST NOT** 以未捕获异常退出。无同一读取点缓存时，结果记为 `无法查询`；有缓存则标明来自缓存。

## 检查

命令：

```bash
python3 .agents/skills/system-design-doc/scripts/check_system.py --check-skill-update
python3 .agents/skills/system-design-doc/scripts/check_system.py --check-skill-update --force-skill-update
```

`--force-skill-update` **MUST** 与 `--check-skill-update` 一起使用。`--check-skill-update` **MUST NOT** 与 `--print-member-commands` 同用。误用时检查器直接报错，**MUST NOT** 改跑其他检查。系统根 README 的 `system-design-doc版本目标` 按全量检查同一套口径读取：先忽略围栏代码，再做 `parse_meta` 与 `norm`。

比较已装版本与上游版本，结果四态：`已对齐` / `有更新` / `无法查询` / `已装超前`。另报告本地 `VERSION` 与 `SKILL.md` 是否一致，以及（若给了系统根）目标是否等于已装。

跨度与发布年龄只说明落后程度，**MUST NOT** 据此推断是否须批量改系统层文档。是否迁移，**MUST** 在技能包更新后按新包 [spec-upgrade.md](spec-upgrade.md) 影响表判定：出现 `需迁移` 才要求处理存量文档。

### 节流

两个参数分开：

| 参数 | 默认 | 用途 |
|------|------|------|
| 检查间隔 | 7 天 | 距上次成功查询不足此时长 → 工作流检查用缓存，不重复上网 |
| 发布年龄 | 30 天 / 90 天 | 只写入提示语气（「发布已超过 N 天」），**不**禁止查询 |

- 用户主动检查或 `--force-skill-update`：**MUST** 上网（除非已关闭网络）。
- 其余约定时机：先看缓存；满 7 天可再查。缓存中的读取点 **MUST** 等于当前有效 URL（默认上游或 `SYSTEM_DESIGN_DOC_VERSION_URL`）；不一致则视为无缓存，立即按当前读取点查询。
- 关网或本次查询失败时，仅可回退**同一读取点**的旧缓存；读取点已变则 **MUST NOT** 拿旧地址的版本充当当前上游。
- 缓存落在用户缓存目录，**MUST NOT** 写入项目仓库。与 design-doc 的缓存分开。

### 提示

- `已对齐`：默认可沉默；主动检查时可说已对齐。
- `有更新`：说明已装、上游、发布日；跨度大或发布已超过 90 天时，建议安排升级技能包。不阻断当前工作，不自动改文件。
- `无法查询`：说明未能确认是否最新；有旧缓存则标明来自缓存。
- `已装超前`：已装高于当前读取点上的版本。提示核对本包是否为正式发布，或读取点是否指错源。不阻断当前工作，不自动改文件。
- 同一会话同一结论只说一次。

## 时机

**MUST** 检查（走同一入口与缓存策略）：

- 系统接入 / 首次建立注册表与系统架构
- 新建系统架构或 `SYS-ADR`
- 定稿 / 审查收口
- 创建系统发布
- 用户主动询问规范是否最新

**MUST NOT** 检查：子系统内部实现与修缺陷、普通维护、子系统基线 PATCH、每次打开对话。子系统内部的 design-doc 版本检查仍走 design-doc 自己的入口。

## 升级（人确认后）

1. 更新已装技能包（先列出将覆盖的文件；**MUST NOT** 擅自覆盖或提交）。
2. 将 `system-design-doc版本目标` 改为新的已装版本。
3. 按新包 [spec-upgrade.md](spec-upgrade.md) 汇总跨版动作并逐篇处理。
4. 运行 `check_system.py`：目标 = 已装，待迁移收敛。

**MUST NOT**：自动升级、检查当下按跨度下令改文档、改历史发布清单、做使用统计。
