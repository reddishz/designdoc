#!/usr/bin/env python3
"""
DesignDoc 文档检查工具

对 `ued/` 下的设计文档做静态校验：

- 文档编码 / 细项编码格式、唯一性、引用是否存在
- 状态字段：文档 `状态`、细项 `细项状态` 统一取标准四态；L6 追溯矩阵 `追溯状态`
- 旧状态值（`草稿` / `提议` / `采纳` / `登记中` / `使用中` / `验证状态` 等）的迁移提示
- 正文定义 / 本文档清单 / 作用域 README 全局索引三方的编码与状态一致
- 锁定矩阵：标题与引用处的一致性（`--refs CODE` 可反查某编码的全部出现位置）
- 修订号递增时机（仅 `正式→草案` 解冻或 `废弃→草案` 复活时 +1）、修订号不得改小、变更记录倒序
- 维护性变更：`变更记录` 中的 `N（维护）` 行（批次片段 / 类型 / 倒序 / 末尾 `；语义不变`）、与同号语义行的位置、文档修订号只与最新语义行比对
- 产品基线：`baselines/vX.Y.yaml` 与 README `产品版本` 对齐；`items` 须为正式且非 `PLN` 的细项；增量字段相对前驱历史基线复算，首份恒空；`design_doc_version` 为创建时使用的 design-doc 版本（加引号，有后继后不改；不证明成员文档已迁移）
- 有意未入基线：正式∉items 两字段皆无→悬空正式；仅一行或日期无效/原因占位→字段不完整或日期格式 ERROR；原因+合法 YYYY-MM-DD→有意未入（升版不得吞入）；已在 items 不得带这两字段（否则基线含非成员）；`PLN` 不得写 `未入基线原因`；复审日到期 INFO
- design-doc版本（逐篇迁移记录）：README `design-doc版本目标` 与各文档 `design-doc版本` 对照已装规范；低于目标列为待迁移，高于已装规范为 ERROR（规则见 `references/spec-upgrade.md`）
- 技能包 VERSION 与 SKILL.md 版本/日期一致；`--check-skill-update` 对照上游公开 VERSION（规则见 `references/skill-update.md`）
- 基线谱系缓存：`引入版本` / `退出版本` 为产品基线号；立新基线时按成员归属回写（首份取 `items`，其余取 `added` / `removed`）；`初稿` / 初稿期作废不得带；`PLN` 不是成员，已写的 `引入版本` 只提示；有 `退出版本` 则须已 `废弃`
- 废弃流程字段（含 `建议归档日期`）、`替代方案` 值形态与活跃引用
- REF 时效字段齐备性与复查周期（超期提示复核）
- PLN 闭环：`落实情况` 与 `落实记录` 一致、已落实者被目标细项 `来源` 回指；未落实者的 `建议复审日期`（到期提示）
- README 全局索引升序、编码缺口（ERROR：作废项原地保留仍占编号，不存在合法缺口）、
  计数器恒等式（`下一可用编号` = 已用最大编号 + 1）
- 零章节编号引用门禁、文件名与结构合规
- 定义块形态：禁粗体式定义位、锚点行齐备且与编码一致、属性行形态、属性名白名单
  （《属性行定义集（封闭）》，白名单外一律 ERROR）、前三部分连续
- 属性行组段位：治理段（`细项状态` / `修订版本号` / `创建日期` / `最后修订日期`）齐备且居首、基线谱系段（有则）次之、基线外留置段（有意未入时）再次之、追溯段居末
- 修订号不变式：`初稿` → rev = 1、`草案` → rev ≥ 2、`最后修订日期` 不晚于本文档 `变更记录` 最新日期；细项 `草案` 而文档 `正式` 为门控违规
- 正式文档含 TBD / 待定 等未决标记 → ERROR；正式 FR/NFR 缺 `验证方式` → WARNING；缺 `来源` → ERROR
- 正式 FR/NFR 的 `来源` 只指向自身或下层 → 同缺 `来源`（ERROR）
- 正式 `SCN` 没有 FR / NFR 沿 `来源` 链（含经 UC / 其他需求）追溯到它 → INFO（场景无需求承接；作用域尚无 FR / NFR 时不报）
- `--refs CODE`：反查出现位置，并列出依赖两表（谁依赖我 / 我依赖谁）
- 锚点可达性：链接的 `#fragment` 在目标文档的锚点集合（显式 id ∪ 标题 slug）中存在
- ADR / EVAL / REF 的必备小节；`DEC` 不在 L2 定义（允许 L3 / L4 / L5）
- 锁定类型越层定义 → WARNING（`FR` / `NFR` / `AC` / `UC` 只在 L2，`TC` 只在 L6 等；废弃项与无层级文档不判）
- 封闭枚举取值：NFR `类别`、FR / NFR `优先级`、TC `测试类型` / `测试优先级`（取值非法 → ERROR）
- `初稿` / `草案` 对象的定稿提醒（不阻断）
- `--check-templates`：`assets/templates/` 的哨兵房规（成对、唯一 H1、无残留外层围栏、使用说明 / 写作约束 / 技能包路径未混入待复制正文），以及技能包内部 `文件.md#锚点` 可达性
- `--instantiate TPL`：剥除哨兵输出模板实例化后的正文，供预览评估

规则本体的唯一完整表述在 `references/` 专项文件内，本脚本只执行校验、不重复定义
规则；类型码清单优先从 `references/coding-system.md` 的类型码表读取，读取失败时
改用内置快照。
"""

import os
import re
import sys
import calendar
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import unquote
try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore

SKILL_ROOT = Path(__file__).resolve().parents[1]
CODING_SYSTEM_MD = SKILL_ROOT / "references" / "coding-system.md"
_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from skill_update import (  # noqa: E402
    check_skill_update,
    format_report as format_skill_update_report,
    local_contract_error,
)
from baseline_ops import (  # noqa: E402
    BASELINE_REVISION_RE,
    KNOWN_BASELINE_KEYS,
    VERSION_RE as BASELINE_VER_RE,
    bump_full_patch,
    build_snapshot,
    collect_formal_items,
    is_valid_intentional_outside,
    outside_attr_present,
    require_titles,
    compute_delta,
    dump_baseline,
    effective_baseline_revision,
    find_baseline_dir,
    initial_full,
    latest_baseline,
    list_baseline_files,
    load_baseline,
    next_version,
    prune_lineage_cache,
    resolve_prev_path,
    stamp_lineage_cache,
    xy_of,
)


def _baseline_extras(data: Dict) -> Dict:
    """返回不属于 design-doc 的顶层扩展字段（system-design-doc 写入）。"""
    return {k: v for k, v in (data or {}).items() if k not in KNOWN_BASELINE_KEYS}

# 缺省快照：与 references/coding-system.md 的类型码表保持一致
FALLBACK_TYPE_CODES = {
    "GOL", "STK", "SCN", "FR", "NFR", "UC", "PRN", "DEC", "CMP", "IF", "FLW",
    "ALG", "DDU", "TABLE", "GRAPH", "DOM", "ASM", "RSK", "MET", "TC", "AC",
    "CON", "RUL", "ACT", "PLN", "REF",
}
DOC_CODE_PREFIXES = {"L0", "L1", "L2", "L3", "L4", "L5", "L6", "ADR", "EVAL", "REF"}
LEGACY_TYPE_CODES = {"API", "FLD", "DICT", "README", "CHANGELOG"}

# 缺省快照：与 references/coding-system.md ·《属性行定义集（封闭）》保持一致。
# 属性名集是封闭的——白名单外的属性名 MUST 改写进正文段，MUST NOT 自造名承载。
FALLBACK_FIXED_ATTRS = ("细项状态", "修订版本号", "创建日期", "最后修订日期",
                        "引入版本", "退出版本",
                        "未入基线原因", "建议复审日期",
                        "废弃时间", "废弃类别", "废弃原因", "替代方案", "复活时间",
                        "出处", "来源", "依赖")
# 类型码自有属性名白名单快照（允许出现，非强制必填；如 IF.`触发动作` 为 MAY）。
FALLBACK_TYPE_ATTRS: Dict[str, Tuple[str, ...]] = {
    "GOL": (), "STK": ("目标",), "SCN": ("参与者",),
    "FR": ("优先级", "处理规则", "验证方式"),
    "NFR": ("类别", "优先级", "度量标准", "验证方式"),
    "UC": ("参与者",), "PRN": (), "DEC": (), "CMP": ("满足需求",),
    "IF": ("类型", "所属组件", "触发动作"), "FLW": (), "ALG": ("复杂度",),
    "DDU": (), "TABLE": (), "GRAPH": (), "DOM": ("所属组件",), "ACT": (),
    "ASM": (), "RSK": ("概率",),
    "MET": (), "TC": ("测试类型", "测试优先级", "验收标准"),
    "AC": ("验证方式",), "CON": ("取值范围",), "RUL": ("验证方式",),
    "PLN": ("优先级", "预期落点", "落实情况", "登记日期", "建议复审日期",
            "落实记录"),
    "REF": ("类型", "链接", "原始链接", "本地副本", "来源版本", "获取日期",
            "最近核验日期", "复查周期", "失效风险"),
}

# 标准四态：唯一生命周期状态集合（L0-L6 / ADR / EVAL / REF / PLN 共用，不设专属枚举）
DOC_STATUSES = ["初稿", "正式", "草案", "废弃"]
DEFAULT_DOC_STATUS = "初稿"
ITEM_STATUSES = DOC_STATUSES
TRACE_STATUSES = ["未追溯", "已追溯", "不适用"]
# 废弃类别封闭枚举（房规：item-deprecation.md ·《废弃类别（封闭枚举，MANDATORY）》）
DEPRECATION_CATEGORIES = (
    "需求变更", "设计优化", "技术升级", "业务重构", "约束解除", "依赖废弃",
    "重复冗余", "被替代", "评审未通过", "初稿作废", "其他",
)
# REF 旧元信息字段 → 新字段（迁移提示，不判错）
LEGACY_REF_META = {"录入人": "作者", "录入日期": "创建日期"}

# 旧状态值 → 标准四态的迁移兼容层；命中即报 INFO 提示改写，不直接判为无效值。
# `草稿` 无固定映射（值 None）：按 `变更记录` 判定——有定稿条目 → `草案`，
# 从未定稿 → `初稿`，无法判定 → `草案`（保守侧）。
LEGACY_STATUS_MAP: Dict[str, Optional[str]] = {
    "草稿": None,
    "提议": "初稿", "采纳": "正式", "拒绝": "废弃", "取代": "废弃",
    "登记中": "初稿", "有效": "正式",
    "使用中": "正式", "已停用": "废弃",
    "已废弃": "废弃", "已正式": "正式", "已完成定稿": "正式",
    "已采纳": "正式", "已被取代": "废弃",
}
LEGACY_TRACE_MAP = {"待验证": "未追溯", "已验证": "已追溯", "失败": ""}
# PLN 旧的第二套枚举（`规划状态`）与 L6 旧的追溯列名，只用于迁移提示
LEGACY_PLAN_MAP = {
    "待考虑": "初稿", "已纳入规划": "正式",
    "已落实": "正式", "不再考虑": "废弃",
}
LEGACY_TRACE_COLUMN = "验证状态"
TRACE_COLUMN = "追溯状态"

FINALIZE_KW = re.compile(
    r"定稿|转为正式|升为正式|评审通过|正式发布|(?:草稿|初稿|草案)\s*(?:→|->)\s*正式")
UNFREEZE_KW = re.compile(r"解冻|正式\s*(?:→|->)\s*(?:草稿|草案)|转(?:草稿|草案)")
# 变更记录里把已取消的状态机动作写成「回退」时告警；业务「回退路径 / 回退策略」除外。
LEGACY_ROLLBACK_KW = re.compile(r"回退|撤回修订")
BUSINESS_ROLLBACK_KW = re.compile(
    r"回退路径|回退策略|失败或回退|如何回退|异常处理与回退|有跳转或回退")
INIT_KW = re.compile(r"初始|新建|创建|初稿")

# 维护性变更（房规：status-definitions.md ·《维护性变更（第三维度，MANDATORY）》）。
# 维护行首列固定为 `N（维护）`（全角括号、无空格）；说明是一个或多个批次片段，
# 用 `；` 连接、按批次日期倒序（最新在前），整段只在末尾出现一次 `；语义不变`。
# 同一修订号至多一条维护行（存量多条不追溯）；维护行不参与状态 / 修订号推断。
MAINT_MARK_RE = re.compile(r"^(\d+)（维护）$")
MAINT_MARK_HINT_RE = re.compile(r"维护")
MAINT_SEG_RE = re.compile(
    r"^MNT-(\d{4}-\d{2}-\d{2})-(\d{2})\s+"
    r"(命名维护|文字维护|引用维护|结构维护|规范迁移)：(.+)$")
MAINT_TAIL = "；语义不变"


def parse_maintenance_segments(desc: str) -> Optional[List[Tuple[str, str]]]:
    """把维护行说明拆成 `[(批次日期, 片段)]`；不符合格式返回 None。

    形态：`MNT-YYYY-MM-DD-NN {类型}：{说明}`，片段之间用 `；` 连接，
    最新批次在前，整段只在末尾出现一次 `；语义不变`。只在 `；` 后紧跟
    `MNT-` 处切分——说明正文里的 `；` 属于该片段，不拆段。
    """
    text = desc.strip()
    if not text.endswith(MAINT_TAIL) or text.count("语义不变") != 1:
        return None
    body = text[: -len(MAINT_TAIL)]
    if not body:
        return None
    segs: List[Tuple[str, str]] = []
    for raw in re.split(r"；(?=MNT-)", body):
        seg = raw.strip()
        m = MAINT_SEG_RE.match(seg)
        if not m:
            return None
        segs.append((m.group(1), seg))
    return segs


def changelog_state_events(desc: str, doc_code: str) -> Tuple[List[Tuple[str, str, str]], bool]:
    """提取本文档的 (起态, 终态, 动作) 和待人工核对标记；不解析另一份文档。

    分句绑定主体，编码统一用 CODE_TOKEN；逗号可承接主体，分号/句号重置。
    无主体只接受句首独立事件，不把散文中提及的动作当成本文件迁移。
    同句「解冻（正式→草案）」只产生一个事件，不要求历史完整或倒推元信息。
    """
    states = "(?:" + "|".join(DOC_STATUSES + ["草稿"]) + ")"
    event_re = re.compile(
        rf"(?P<start>{states})\s*(?:r\d+\s*)?(?:→|->|转(?:为|入)?|变为)\s*"
        rf"(?P<end>{states})(?:\s*r\d+)?"
        rf"|(?P<stay>已(?:经)?(?:为|是|处于)|保持|仍(?:为|是|处于)?|状态[为是：:])\s*(?P<state>{states})"
        rf"|(?P<edit>{states})期(?:修改|编辑)"
        r"|(?P<action>" + FINALIZE_KW.pattern + "|" + UNFREEZE_KW.pattern
        + r"|受控复活|复活|废弃|作废|初稿创建|创建|新建)")
    subject_re = re.compile(
        r"本文档|本文件|本对象|(?:上游|下游|其他|其它|他)文档|上游|下游|细项|条目|整份|文档")
    pending_re = re.compile(
        r"尚未|未(?:曾|经|予)?|没有|不(?:再|予|会|得)?|无需|无须|禁止|取消|"
        r"待(?:确认|审批|评审)?|拟|计划|准备|将(?:要)?|预计|若|如果|是否")
    events: List[Tuple[str, str, str]] = []
    uncertain = False
    inherited = ""
    for part in re.split(r"([，,；;。\n])", desc):
        if part in ("；", ";", "。", "\n"):
            inherited = ""
            continue
        if not part or part in ("，", ","):
            continue
        clause = part.strip()
        subjects = [(m.start(), m.end(), "self" if m.group(1) == doc_code else "other")
                    for m in CODE_TOKEN.finditer(clause)]
        subjects += [(m.start(), m.end(), "self" if m.group() in
                      ("本文档", "本文件", "本对象", "文档", "整份") else "other")
                     for m in subject_re.finditer(clause)]
        subjects.sort()
        matches = list(event_re.finditer(clause))
        previous_object_end = -1
        for n, m in enumerate(matches):
            left = [s for s in subjects if s[1] <= m.start()]
            next_at = matches[n + 1].start() if n + 1 < len(matches) else len(clause)
            right = [s for s in subjects if m.end() <= s[0] < next_at]
            subject = left[-1][2] if left else inherited
            # 动宾式「解冻细项/编码」：宾语优先于前面的背景主体。
            has_object = bool(m.group("action") and right and re.fullmatch(
                r"[\s（(:：]*(?:修订\s*)?", clause[m.end():right[0][0]]))
            if has_object:
                subject = right[0][2]
            # 新主体的谓语不承接前一对象的否定/计划；动作宾语后的括号迁移仍承接。
            scope_at = (matches[n - 1].end() if n and left
                        and left[-1][0] >= matches[n - 1].end()
                        and left[-1][1] != previous_object_end else 0)
            previous_object_end = right[0][1] if has_object else -1
            prefix = clause[scope_at:m.start()]
            suffix_end = next((s[0] for s in subjects if s[0] >= m.end()
                               and s[1] != previous_object_end), len(clause))
            if pending_re.search(prefix) or re.search(
                    r"(?:待确认|待审批|尚未执行|未确认|未执行)", clause[m.end():suffix_end]):
                continue
            # 引用/影响是背景，不是动作；只有外部对象时直接排除，否则交人工。
            background = re.search(r"对齐|依赖|引用|受(?!控)|关于|讨论", prefix)
            if background and not (left and left[-1][0] >= scope_at + background.end()):
                subject = "other" if subjects and all(s[2] == "other" for s in subjects) else ""
            head = re.fullmatch(
                rf"(?:\d{{4}}-\d{{2}}-\d{{2}}\s*起?[：:]?\s*)?"
                rf"(?:已|已经|经确认|已确认|再次|首次|迁移|{states}(?:期)?)?\s*", prefix)
            tail = clause[m.end():]
            following = re.match(rf"(?:修订|为{states})?\s*(?:[（(:：]|$)", tail)
            # 句首传统独立转换行属于本文档；带冒号时后面的编码只是说明背景。
            if (not subject and not background and not left and head and following
                    and (not right or re.match(rf"(?:修订|为{states})?\s*[:：]", tail))):
                subject = "self"
            if subject:
                inherited = subject
            if subject != "self":
                if not subject and not m.group("stay") and not m.group("edit"):
                    uncertain = True
                continue
            start = (m.group("start") or "").replace("草稿", "草案")
            end = (m.group("end") or "").replace("草稿", "草案")
            action = m.group("action") or ""
            if start:
                action = ("解冻" if (start, end) == ("正式", "草案") else
                          "复活" if (start, end) == ("废弃", "草案") else
                          "定稿" if end == "正式" else "作废" if end == "废弃" else "状态")
            elif m.group("stay") or m.group("edit"):
                start = end = (m.group("state") or m.group("edit")).replace("草稿", "草案")
                action = "编辑"
            elif "复活" in action:
                start, end, action = "废弃", "草案", "复活"
            elif UNFREEZE_KW.fullmatch(action):
                start, end, action = "正式", "草案", "解冻"
            elif FINALIZE_KW.fullmatch(action):
                end, action = "正式", "定稿"
            elif action in ("作废", "废弃"):
                end, action = "废弃", "作废"
            else:
                end, action = "初稿", "创建"
            event = (start, end, action)
            # 动作名与括号中的同一迁移不重复计数，保留更具体的起态。
            duplicate = next((i for i, e in enumerate(events)
                              if e[1:] == event[1:] and (not e[0] or not start or e[0] == start)), None)
            if duplicate is None:
                events.append(event)
            elif start:
                events[duplicate] = event
        if subjects:
            inherited = subjects[-1][2]
    return events, uncertain


def is_legacy_rollback_action(desc: str) -> bool:
    """变更记录是否把已取消的状态机「回退」写成了变更动作。"""
    if BUSINESS_ROLLBACK_KW.search(desc):
        return False
    return bool(LEGACY_ROLLBACK_KW.search(desc))

# 项目编码前缀（可选段）：2-5 位、MUST 以大写字母开头、其余各位 MAY 为大写字母或数字。
# 房规见 references/coding-system.md ·《项目编码规则》；本文件所有编码正则共用本常量，
# 字符集放宽或收紧只改这一处。
PROJECT_PREFIX = r"(?:[A-Z][A-Z0-9]{1,4}-)?"

CODE_TOKEN = re.compile(
    r"(?<![A-Za-z0-9_-])(" + PROJECT_PREFIX + r"([A-Z]{1,5}[0-9]?)-(\d{2,4}))(?![0-9A-Za-z])"
)
ITEM_BOLD_DEF = re.compile(
    r"^\s*[-*+]\s+\*\*(" + PROJECT_PREFIX + r"[A-Z]{1,5}[0-9]?-\d{2,4})\*\*\s*[:：]")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
FENCE_CLOSE = re.compile(r"^\s*(`{3,}|~{3,})\s*$")
SEP_CELL = re.compile(r"^:?-{2,}:?$")
VERSION_RE = re.compile(r"^v\d+\.\d+$")
# design-doc版本（逐篇迁移记录）：与 SKILL.md `metadata.version` 同形，裸数字不带 v
SPEC_VERSION_RE = re.compile(r"^\d+\.\d+$")
SPEC_VERSION_META = re.compile(r'^\s+version:\s*"?(\d+\.\d+)"?\s*$', re.M)


def installed_spec_version() -> str:
    """已装 design-doc 版本：取 SKILL.md `metadata.version`；读不到返回空串。"""
    try:
        text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    except OSError:
        return ""
    m = SPEC_VERSION_META.search(text)
    return m.group(1) if m else ""


def spec_version_key(ver: str) -> Tuple[int, ...]:
    """`10.10` → `(10, 10)`；非法返回空元组。数值比较，不做字符串比较。"""
    if not SPEC_VERSION_RE.match(ver or ""):
        return ()
    return tuple(int(x) for x in ver.split("."))


# 项目根 AGENTS.md 的 design-doc 托管块：`<!-- design-doc:begin block=N -->` … `<!-- design-doc:end -->`。
# 块修订号 N 只在块正文变化时递增，与design-doc版本无关；块源在 assets/snippets/agents-block.md。
AGENTS_BEGIN_RE = re.compile(r"^[ \t]*<!--\s*design-doc:begin\b([^>]*?)-->[ \t]*$", re.M)
AGENTS_END_RE = re.compile(r"^[ \t]*<!--\s*design-doc:end\s*-->[ \t]*$", re.M)
AGENTS_BLOCK_ATTR = re.compile(r"\bblock=(\d+)\s*$")


AGENTS_LEGACY_HEAD = re.compile(r"^#{1,6}[ \t]*设计文档优先", re.M)
# 托管块通用规则条数上限：常驻入口只表达约束，超出说明在复制 workflow 细节
AGENTS_RULE_MAX = 7
AGENTS_RULE_ITEM = re.compile(r"^\d+\.\s", re.M)
AGENTS_RULE_REL = Path(".cursor") / "rules" / "design-doc-bootstrap.mdc"


def _mdc_rule_problem(text: str) -> str:
    """校验常驻规则。返回问题描述；合格返回空串。仅做 frontmatter 的简单 `key: value` 解析。"""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return "缺 frontmatter（首行须为 `---`）"
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return "frontmatter 未闭合"
    meta = {}
    for ln in lines[1:end]:
        if not ln.strip() or ln.lstrip().startswith("#") or ln[:1] in (" ", "\t"):
            continue
        k, sep, v = ln.partition(":")
        if sep:
            meta[k.strip()] = v.strip()
    if meta.get("alwaysApply") != "true":
        return "frontmatter 的 `alwaysApply` 必须为布尔值 `true`"
    body = "\n".join(lines[end + 1:])
    if "AGENTS.md" not in body:
        return "规则正文未指向根 `AGENTS.md`"
    if "编码前设计 Gate" not in body:
        return "规则正文未指向「编码前设计 Gate」"
    return ""


def _agents_block_body(text: str) -> Tuple[Optional[int], str]:
    """取首个托管块的 (块修订号, 规范化正文)。正文为起止标记之间的行，去行尾空白与首尾空行。
    无完整块返回 (None, "")。"""
    b = AGENTS_BEGIN_RE.search(text)
    if not b:
        return None, ""
    e = AGENTS_END_RE.search(text, b.end())
    if not e:
        return None, ""
    attr = AGENTS_BLOCK_ATTR.search(b.group(1).strip())
    if not attr:
        return None, ""
    lines = [ln.rstrip() for ln in text[b.end():e.start()].splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return int(attr.group(1)), "\n".join(lines)


def installed_agents_block() -> Tuple[int, str]:
    """已装技能的托管块：(块修订号, 规范化正文)；读不到返回 (0, "")。块源见 assets/snippets/agents-block.md。"""
    try:
        text = (SKILL_ROOT / "assets" / "snippets" / "agents-block.md").read_text(
            encoding="utf-8")
    except OSError:
        return 0, ""
    rev, body = _agents_block_body(text)
    return (rev or 0), body


def installed_agents_block_rev() -> int:
    """已装技能的托管块修订号；读不到返回 0。"""
    return installed_agents_block()[0]


CODE_CELL = re.compile(
    PROJECT_PREFIX + r"([A-Z]{1,5}[0-9]?)-(\d{2,4})(?=$|[ \uff1a:\uff08(\-\u2014\u3001,])")
BOLD_ATTR = re.compile(r"^\s*(?:[-*+]\s*)?\*\*(细项状态|状态)\*\*\s*[:\uff1a]\s*(.*)$")
TITLE_LINK = re.compile(
    r"\[(" + PROJECT_PREFIX + r"[A-Z]{1,5}[0-9]?-\d{2,4})\uff08([^\uff09]+)\uff09\]")
REF_TIME_FIELDS = ("来源版本", "获取日期", "最近核验日期", "复查周期", "失效风险")
REF_FIELD = re.compile(
    r"^\s*(?:[-*+]\s*)?\*\*(" + "|".join(REF_TIME_FIELDS) + r")\*\*\s*[:\uff1a]\s*(.*)$")
STATUS_NOTE_SUFFIX = re.compile(r"[\uff08(][^\uff09)]*[\uff09)]\s*$")
PLN_RECORD_FIELDS = ("建议复审日期", "落实情况", "落实记录", "废弃原因")
# `落实情况` 的封闭值域（房规：coding-system.md ·《PLN 治理规则》第 10 条）
PLN_LANDING_VALUES = ("未落实", "已落实")
# 属性行允许在 `**字段名**` 与冒号之间带一段括号说明，如 `**落实记录**（记录型字段）：`
PLN_FIELD = re.compile(
    r"^\s*(?:[-*+]\s*)?\*\*(" + "|".join(PLN_RECORD_FIELDS) + r")\*\*"
    r"(?:\uff08[^\uff09)]*\uff09|\([^)]*\))?\s*[:\uff1a]\s*(.*)$")
BOLD_ATTR_ANY = re.compile(
    r"^\s*(?:[-*+]\s*)?\*\*[^*\n]{1,24}\*\*"
    r"(?:\uff08[^\uff09)]*\uff09|\([^)]*\))?\s*[:\uff1a]")
EMPTY_MARKS = ("无", "暂无", "-", "—", "n/a")

# ---- 定义块形态与锚点（房规：coding-system.md ·《细项定义块形态》《锚点定义位》）----
ANCHOR_TAG = re.compile(r"""^\s*<a\s+(?:id|name)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
HEADING_LINE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*)$")
# 合规属性行：列表项 + 属性名加粗（允许字段名后带括号说明）
ATTR_LINE_OK = re.compile(
    r"^\s*[-*+]\s+\*\*[^*\n]{1,24}\*\*"
    r"(?:\uff08[^\uff09)]*\uff09|\([^)]*\))?\s*[:\uff1a]")
# 禁止形态一：裸段落（有加粗、无列表符）
ATTR_LINE_NO_BULLET = re.compile(
    r"^\s{0,3}\*\*[^*\n]{1,24}\*\*"
    r"(?:\uff08[^\uff09)]*\uff09|\([^)]*\))?\s*[:\uff1a]")
# 禁止形态二：列表项但属性名未加粗
ATTR_LINE_NO_BOLD = re.compile(r"^\s*[-*+]\s+([^*\n\[\]#]{1,16})\s*[:\uff1a]")
# 禁止形态三：裸段落且属性名未加粗（如 `所属组件：…`）。限定短属性名、
# 不以数字开头（避开 `1. 想法内容：` 类续行）、不含句读（避开散文段落）。
ATTR_LINE_BARE_PLAIN = re.compile(
    r"^\s{0,3}([^*\s>#\-|{\d][^*\n|]{0,11})\s*[:\uff1a]\s*\S")
ATTR_NAME_PROSE = re.compile(r"[\u3002\uff0c\uff1b\uff1f\uff01,;?!]")
MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
INLINE_CODE = re.compile(r"`[^`]*`")
# 属性行拆分：与 ATTR_LINE_OK 同口径，另捕获属性名与值（供三段校验取用）
ATTR_NAME_VALUE = re.compile(
    r"^\s*[-*+]\s+\*\*([^*\n]{1,24})\*\*"
    r"(?:\uff08[^\uff09)]*\uff09|\([^)]*\))?\s*[:\uff1a]\s*(.*)$")
# 《属性行定义集（封闭）》表格解析：固定属性表整格是一个 code span，
# 自有属性表按「`名` → 值形态」的书写式抽名（`—` 即无自有属性，自然抽不到）。
CODE_SPAN_ONLY = re.compile(r"`([^`]+)`")
ATTR_NAME_ARROW = re.compile(r"`([^`]+)`\s*\u2192")
# 属性行组段位（房规：coding-system.md ·《细项定义块形态》）
GOV_SEGMENT = ("细项状态", "修订版本号", "创建日期", "最后修订日期")
LINEAGE_SEGMENT = ("引入版本", "退出版本")
OUTSIDE_BASELINE_SEGMENT = ("未入基线原因", "建议复审日期")
TRACE_SEGMENT = ("出处", "来源", "依赖")  # 追溯段固定序；`依赖` 不豁免依据方向
LAYER_ORDER = ["L0", "L1", "L2", "L3", "L4", "L5", "L6"]  # 自上而下；`来源` 不得只指向下层
REV_VALUE = re.compile(r"^[1-9]\d*$")
DATE_VALUE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_IN_TEXT = re.compile(r"\d{4}-\d{2}-\d{2}")   # 表格单元格内提取日期（可带后缀说明）
# 《依据方向门控》的豁免字段 = `出处` / `来源` + 记录型字段 `落实记录`。
# `依赖` 是生效前提，不在豁免名单。房规单点见 status-definitions.md ·《层级门控》。
TRACE_DIRECTION_EXEMPT = ("出处", "来源")
DEP_EXEMPT_ATTR = re.compile(
    r"^\s*(?:[-*+]\s*)?\*\*(" + "|".join(TRACE_DIRECTION_EXEMPT + ("落实记录",)) + r")\*\*"
    r"(?:\uff08[^\uff09)]*\uff09|\([^)]*\))?\s*[:\uff1a]")
# `依赖` 行由 `_check_dep_item` 专检（指向初稿 = ERROR），依据方向扫描跳过以免 WARNING 重复。
DEP_OWN_ATTR = re.compile(
    r"^\s*(?:[-*+]\s*)?\*\*依赖\*\*"
    r"(?:\uff08[^\uff09)]*\uff09|\([^)]*\))?\s*[:\uff1a]")
NFR_CATEGORIES = (
    "性能效率", "兼容性", "交互能力", "可靠性", "信息安全（Security）", "产品安全（Safety）",
    "可维护性", "灵活性",
)  # ISO/IEC 25010:2023 质量特征（不含功能适合性，功能性归 FR / AC）
NFR_CATEGORY_LEGACY = {   # 10.23 前的旧值 → 迁移提示（不自动改写）
    "性能": "性能效率", "可用性": "可靠性（可用性子特征）", "易用性": "交互能力",
    "可移植性": "灵活性", "安全": "信息安全（Security）或产品安全（Safety），按内容判定",
}
FR_NFR_PRIORITY = ("P0", "P1", "P2")
TC_TEST_TYPES = ("功能", "集成", "系统", "性能", "安全")   # TC `测试类型` 封闭枚举
TC_TEST_TYPE_HINTS = {   # 常见的非枚举写法 → 提示（不自动改写）
    "非功能": "「非功能」不是取值：性能、安全按质量属性选，其余（可靠性、兼容性等）取 `系统`，"
              "质量属性归属由 `验收标准` → AC → NFR `类别` 表达",
}
# 锁定类型 → 唯一允许的定义层（coding-system.md ·《细项定义层级》·「锁定」；自 v4.6 起 MANDATORY）
TYPE_LAYER_LOCK = {
    "GOL": "L0", "MET": "L0", "STK": "L1", "SCN": "L1",
    "FR": "L2", "NFR": "L2", "UC": "L2", "AC": "L2",
    "PRN": "L3", "CMP": "L3", "IF": "L4", "ACT": "L4", "DOM": "L4",
    "ALG": "L5", "DDU": "L5", "TC": "L6",
}
DEP_EXCLUSIVE_ATTRS = (
    "来源", "处理规则", "所属组件", "参与者", "验证方式", "满足需求",
    "目标", "验收标准", "触发动作",
)
# 《本文引用》进表契约位置（coding-system.md ·《本文引用（跨文档钉住）》）
PIN_ATTRS = {"来源", "依赖", "处理规则", "验证方式", "满足需求",
             "所属组件", "参与者", "目标", "验收标准", "触发动作"}
PIN_HEADERS = ("引用对象", "类型", "所在文档", "钉住代际", "钉住日期")
TBD_MARK = re.compile(r"\b(?:TBD|TBS|TBR)\b|待定(?!稿)|待补充|待填写")

# 《据文档实现》第 3 条：审查 / 校验的定稿提示 MUST 含「不得作为实现依据」这一句。
# 房规单点见 SKILL.md ·《据文档实现（消费侧，MANDATORY）》；本处只做落地、不改口径。
NOT_IMPL_BASIS = "；未冻结对象不得作为实现依据（约束本体见 SKILL.md · 据文档实现）"

CHANGELOG_HEADINGS = ("变更记录", "变更历史", "版本历史", "修订记录")
ITEM_LIST_HEADINGS = ("细项编码清单", "细项清单", "全局编码索引", "编码索引")

# 模板哨兵：`assets/templates/` 用 HTML 注释界定「待复制正文」，取代 ```markdown
# 外层围栏（围栏会使正文不可渲染，且与正文内 ```mermaid 等嵌套围栏相互破坏）。
# 房规本体单点承载于 assets/templates/index.md · 模板边界（哨兵）。
TEMPLATE_DIR = SKILL_ROOT / "assets" / "templates"
TPL_BEGIN = re.compile(r"^<!--\s*TEMPLATE:BEGIN(?:\s+(.*?))?\s*-->$")
TPL_END = re.compile(r"^<!--\s*TEMPLATE:END\s*-->$")
TPL_LABEL = re.compile(r"^>\s+\*\*(.+?)\*\*\s*$")
TPL_FENCE_WRAP = re.compile(r"^\s*(?:`{3,}|~{3,})\s*markdown\s*$")
TPL_USAGE_HEAD = re.compile(r"^#{1,6}\s+使用说明\s*$")
# 哨兵内禁止出现的写作约束标签（曾漏进 ued/ 文档）。房规见
# assets/templates/index.md · 模板边界（哨兵）· 待复制正文禁区。
TPL_AUTHORING_LABELS = (
    "编码形式", "项目前缀", "表达强制约束", "逐项重复本块",
    "清单范围", "分配流程", "状态列", "标题列", "维护规则",
    "图放正文段内", "图不代替定义块", "本节可选",
    "状态与落实正交", "本节形态", "时效字段属记录型",
    "闭环约束", "通常为空", "登记视图", "分组依据",
    "无路线图关联", "PRN 与 DEC 的区分",
)
TPL_AUTHORING_LABEL = re.compile(
    r"\*\*(?:" + "|".join(sorted((re.escape(x) for x in TPL_AUTHORING_LABELS),
                                 key=len, reverse=True)) + r")\*\*")
TPL_RFC_WORD = re.compile(r"\b(?:MUST(?:\s+NOT)?|SHALL(?:\s+NOT)?|MAY)\b")
TPL_SKILL_PATH = re.compile(
    r"(?:\.\./)+references/"
    r"|references/[A-Za-z0-9_.-]+\.md"
    r"|assets/(?:templates|guides)/"
    r"|SKILL\.md"
    r"|scripts/check_docs\.py")
TPL_PLACEHOLDER = re.compile(r"\{[^{}]*\}")
# 片段型模板：正文是嵌入宿主文档的片段，容器保留自身标题结构
TPL_FRAGMENT_FILES: Set[str] = set()
# 目录内的索引文件，不是模板，不含哨兵
TPL_NON_FILES = {"index.md"}


def _series_of(code: str) -> str:
    """编码的序列键 = 去掉序号后的前段（**含**项目前缀）。

    编号序列 MUST 按序列键分组，不能只按类型码：`W3T-FR-001` 与 `FR-001` 是两条
    独立序列，合并会把 `{1,2,3}` 与 `{10..15}` 拼成一条而误报缺口与乱序。
    """
    return code.rsplit("-", 1)[0]


def load_type_codes() -> Set[str]:
    """从规范文件读取类型码表首列；失败时改用内置快照。"""
    try:
        text = CODING_SYSTEM_MD.read_text(encoding="utf-8")
    except OSError:
        return set(FALLBACK_TYPE_CODES)
    lines = text.splitlines()
    codes: Set[str] = set()
    in_table = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("### "):
            in_table = stripped.startswith("### 类型码表")
            continue
        if not in_table:
            continue
        if not stripped.startswith("|"):
            if codes and stripped:
                break
            continue
        cells = split_row(line)
        if not cells:
            continue
        head = cells[0].replace("*", "")
        if head in ("类型码", "") or SEP_CELL.match(head):
            continue
        if re.fullmatch(r"[A-Z]{1,5}[0-9]?", head):
            codes.add(head)
    return codes or set(FALLBACK_TYPE_CODES)


def load_attr_whitelist() -> Tuple[Tuple[str, ...], Dict[str, Tuple[str, ...]]]:
    """读《属性行定义集（封闭）》的属性名白名单；失败时改用内置快照。

    返回 `(固定属性名, {类型码: 自有属性名})`。只读属性名，不解析值形态——值形态由
    各项专用校验执行（如 `_check_trace_segment` 判 `来源` / `出处` 的链接互斥）。
    """
    try:
        text = CODING_SYSTEM_MD.read_text(encoding="utf-8")
    except OSError:
        return FALLBACK_FIXED_ATTRS, FALLBACK_TYPE_ATTRS
    fixed: List[str] = []
    typed: Dict[str, Tuple[str, ...]] = {}
    sub = ""
    in_scope = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("### "):
            in_scope = stripped.startswith("### 属性行定义集")
            sub = ""
            continue
        if not in_scope:
            continue
        if stripped.startswith("#### "):
            sub = stripped
            continue
        cells = split_row(line)
        if len(cells) < 2 or is_sep_row(cells):
            continue
        head = cells[0].replace("*", "")
        if head in ("段位", "类型码"):
            continue
        if sub.startswith("#### 固定属性"):
            m = CODE_SPAN_ONLY.fullmatch(cells[1])
            if m and m.group(1) not in fixed:
                fixed.append(m.group(1))
        elif sub.startswith("#### 类型码自有属性"):
            if re.fullmatch(r"[A-Z]{1,5}[0-9]?", head):
                names = ATTR_NAME_ARROW.findall(cells[1])
                typed[head] = tuple(dict.fromkeys(names))
    if not fixed or not typed:
        return FALLBACK_FIXED_ATTRS, FALLBACK_TYPE_ATTRS
    return tuple(fixed), typed


def split_row(line: str) -> List[str]:
    """把 Markdown 表格行拆成去空白单元格列表；非表格行返回 []。"""
    stripped = line.strip()
    if not stripped.startswith("|"):
        return []
    body = stripped.strip("|")
    return [c.strip() for c in body.split("|")]


def is_sep_row(cells: List[str]) -> bool:
    return bool(cells) and all(SEP_CELL.match(c) for c in cells if c != "") and \
        any(SEP_CELL.match(c) for c in cells)


def mask_fences(text: str) -> List[str]:
    """返回把代码围栏内容清空后的行列表（围栏行本身也清空）。"""
    out: List[str] = []
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        opener = FENCE.match(line)
        closer = FENCE_CLOSE.match(line)
        if fence_char:
            out.append("")
            if closer and closer.group(1)[0] == fence_char and len(closer.group(1)) >= fence_len:
                fence_char, fence_len = "", 0
            continue
        if opener:
            fence_char, fence_len = opener.group(1)[0], len(opener.group(1))
            out.append("")
            continue
        out.append(line)
    return out


def heading_slug(text: str) -> str:
    """按 GitHub / cmark-gfm 规则把标题文本转为自动 slug（仅用于锚点可达性判定）。

    小写 → 去行内标记与标点（保留字母数字、下划线、连字符、中日韩文字）
    → 空格转连字符。如《ADR 与 DEC 的定位》→ `adr-与-dec-的定位`。

    细项锚点 MUST NOT 依赖本 slug（会随标题改动而失效，房规见《锚点定义位》）；
    本函数只用于判定小节链接能不能跳得过去。
    """
    s = re.sub(r"<[^>]*>", "", text.strip().lower())
    s = s.replace("`", "").replace("*", "")
    s = re.sub(r"[^\w\u4e00-\u9fff\- ]", "", s)
    return s.replace(" ", "-")


def collect_md_anchors(text: str) -> Set[str]:
    """显式 `<a id>` / `<a name>` ∪ 标题 GFM slug（重复标题加 `-1`、`-2` 后缀）。"""
    out: Set[str] = set()
    seen: Dict[str, int] = {}
    for line in mask_fences(text):
        for m in ANCHOR_TAG.finditer(line):
            out.add(m.group(1).strip().lower())
        hm = HEADING_LINE.match(line)
        if not hm:
            continue
        base = heading_slug(hm.group(2))
        n = seen.get(base, 0)
        out.add(base if n == 0 else f"{base}-{n}")
        seen[base] = n + 1
    return out


def iter_skill_markdown(root: Path, *, exclude_tests: bool = True) -> List[Path]:
    """技能包内待扫的 Markdown。默认跳过 `scripts/tests` 与夹具目录。"""
    root = root.resolve()
    out: List[Path] = []
    for path in sorted(root.rglob("*.md")):
        try:
            rel = path.resolve().relative_to(root)
        except ValueError:
            continue
        if exclude_tests and any(
                part in {"tests", "fixtures", "__pycache__"} for part in rel.parts):
            continue
        out.append(path.resolve())
    return out


def check_package_internal_links(
    root: Path,
    add_issue: Callable[[str, str, str], None],
    *,
    exclude_tests: bool = True,
) -> int:
    """扫描技能包 Markdown 的内部 `file.md#锚点` / 同文档 `#锚点`。

    跳过：外部 URL、`{占位符}`、解析后落在 `root` 之外的路径（示例 ued 文档）、
    代码围栏与行内代码、以及 `assets/templates/` 复制源模板中的同文档锚点
    （那些是实例化后的细项示例，模板自身没有对应标题）。
    """
    root = root.resolve()
    files = iter_skill_markdown(root, exclude_tests=exclude_tests)
    texts: Dict[Path, str] = {}
    anchors: Dict[Path, Set[str]] = {}
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            add_issue("ERROR", "读取技能包文档失败", f"{path}: {exc}")
            continue
        texts[path] = text
        anchors[path] = collect_md_anchors(text)

    tpl_dir = (root / "assets" / "templates").resolve()
    for path, text in texts.items():
        is_copy_tpl = False
        try:
            path.relative_to(tpl_dir)
            is_copy_tpl = path.name not in TPL_NON_FILES
        except ValueError:
            pass
        for lineno, line in enumerate(mask_fences(text), 1):
            if not line:
                continue
            for m in MD_LINK.finditer(INLINE_CODE.sub("", line)):
                target = m.group(1)
                if target.startswith(("http://", "https://", "mailto:", "//")):
                    continue
                if "{" in target or "}" in target:
                    continue
                path_part, _, frag = target.partition("#")
                if not frag:
                    continue
                frag = unquote(frag).strip().lower()
                if not frag:
                    continue
                if path_part:
                    rel = path_part.split("?")[0]
                    dest = (path.parent / rel).resolve()
                    try:
                        dest.relative_to(root)
                    except ValueError:
                        continue
                    if dest.suffix.lower() != ".md":
                        if not dest.exists():
                            add_issue(
                                "ERROR", "技能包链目标不存在",
                                f"{path}:{lineno}: 链接 `{target}` 指向的文件不存在")
                        continue
                    if not dest.exists():
                        add_issue(
                            "ERROR", "技能包链目标不存在",
                            f"{path}:{lineno}: 链接 `{target}` 指向的文件不存在")
                        continue
                    if dest not in anchors:
                        continue
                else:
                    if is_copy_tpl:
                        continue
                    dest = path
                if frag in anchors.get(dest, set()):
                    continue
                try:
                    rel_dest = str(dest.relative_to(root))
                except ValueError:
                    rel_dest = dest.name
                add_issue(
                    "ERROR", "技能包锚点不可达",
                    f"{path}:{lineno}: 链接 `{target}` 的锚点 `#{frag}` 在 "
                    f"{rel_dest} 中无对应目标（既无 `<a id>`，也无同名标题 slug）")
    return len(files)


def template_segments(lines: List[str]) -> Tuple[List[Dict], List[str]]:
    """切出模板哨兵段，返回 (段列表, 配对错误描述)。

    段结构 `{name, begin, end, body}`，`begin` / `end` 为哨兵行号（1 起）；
    未闭合的段 `end` 为 0。哨兵 MUST 成对、不嵌套、各自独占一行。
    """
    segs: List[Dict] = []
    errs: List[str] = []
    cur: Optional[Dict] = None
    for n, line in enumerate(lines, 1):
        begin, end = TPL_BEGIN.match(line), TPL_END.match(line)
        if begin:
            if cur is not None:
                errs.append(f"{n}: `TEMPLATE:BEGIN` 未闭合即再次开启（哨兵 MUST NOT 嵌套）")
                segs.append(cur)
            cur = {"name": (begin.group(1) or "").strip(), "begin": n, "end": 0, "body": []}
        elif end:
            if cur is None:
                errs.append(f"{n}: 孤立的 `TEMPLATE:END`（无配对 `TEMPLATE:BEGIN`）")
                continue
            cur["end"] = n
            segs.append(cur)
            cur = None
        elif cur is not None:
            cur["body"].append(line)
    if cur is not None:
        errs.append(f"{cur['begin']}: `TEMPLATE:BEGIN` 直到文件结束仍未闭合")
        segs.append(cur)
    return segs, errs


def instantiate_template(text: str) -> List[Tuple[str, str]]:
    """把模板还原为「实例化后的文档」：[(段名, 正文)]。

    只保留哨兵之间的内容并删除两行哨兵，等价于 AI 实例化的产物；
    哨兵外的模板名、元信息与使用说明一律不进入结果。
    """
    segs, _errs = template_segments(text.splitlines())
    return [(s["name"], "\n".join(s["body"]).strip("\n") + "\n")
            for s in segs if s["end"]]


def norm(value: str) -> str:
    """去掉单元格里的 markdown 修饰，便于比对。"""
    v = value.replace("*", "").replace("`", "").strip()
    return re.sub(r"\s+", " ", v)


def parse_review_period(text: str) -> Optional[int]:
    """把 REF 的 `复查周期` 文本解析为月数；无法解析返回 None。"""
    t = norm(text)
    if not t or "{" in t or "/" in t:
        return None
    m = re.search(r"(\d+)\s*个?\s*月", t)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d+)\s*年", t)
    if m:
        return int(m.group(1)) * 12
    if "半年" in t:
        return 6
    m = re.search(r"(\d+)\s*(?:天|日)", t)
    if m:
        return max(1, int(m.group(1)) // 30)
    return None


def add_months(base, months: int):
    """日期加月数（溢出则取当月最后一天）。"""
    total = base.month - 1 + months
    year = base.year + total // 12
    month = total % 12 + 1
    day = min(base.day, calendar.monthrange(year, month)[1])
    return base.replace(year=year, month=month, day=day)


def iter_tables(lines: List[str]) -> Iterable[Tuple[int, List[str], List[Tuple[int, List[str]]]]]:
    """遍历表格：产出 (表头行号, 表头单元格, [(行号, 单元格)])。"""
    i = 0
    n = len(lines)
    while i < n:
        head = split_row(lines[i])
        if head and i + 1 < n and is_sep_row(split_row(lines[i + 1])):
            rows: List[Tuple[int, List[str]]] = []
            j = i + 2
            while j < n:
                cells = split_row(lines[j])
                if not cells:
                    break
                rows.append((j, cells))
                j += 1
            yield i, head, rows
            i = j
            continue
        i += 1


def col_index(header: List[str], *names: str) -> Optional[int]:
    clean = [norm(h) for h in header]
    for name in names:
        if name in clean:
            return clean.index(name)
    for idx, cell in enumerate(clean):
        for name in names:
            if name in cell:
                return idx
    return None


@dataclass
class ItemInfo:
    code: str
    type_code: str
    number: int
    path: str
    line: int
    item_status: str = ""
    raw_status: str = ""          # 清单/索引行状态单元格原文，供旧值按所属文档重判
    def_status: str = ""          # 定义块内粗体属性行 `**细项状态**：X` 的值
    heading_level: int = 0        # 定义位标题 # 个数；嵌套机检用
    defined: bool = False
    listed: bool = False


@dataclass
class TermInfo:
    """文档「术语和概念」中的一个术语定义块。"""
    doc_path: str
    line: int
    heading: str
    zh: str = ""
    en: str = ""
    definition: str = ""


@dataclass
class DocInfo:
    """文档信息"""
    path: str
    doc_code: str = ""
    doc_type: str = "UNKNOWN"
    layer: str = ""
    status: str = ""
    status_present: bool = False
    status_category: str = ""
    version: str = ""
    content: str = ""
    is_index: bool = False          # README.md 等作用域索引文件
    is_glossary: bool = False       # 全局术语表 glossary.md（辅助文档，无编码/无四态）
    lines: List[str] = field(default_factory=list)        # 已屏蔽代码围栏
    raw_lines: List[str] = field(default_factory=list)
    meta: Dict[str, str] = field(default_factory=dict)
    items: List[ItemInfo] = field(default_factory=list)
    code_sections: List[Tuple[str, List[Tuple[int, str, int]]]] = field(default_factory=list)
    counters: List[Tuple[str, str]] = field(default_factory=list)

    @property
    def archived(self) -> bool:
        return "/deprecated/" in self.path.replace(os.sep, "/")


class DesignDocChecker:
    """设计文档检查器"""

    def __init__(self, ued_path: str = "./ued", glossary_path: str = "",
                 hosts: Iterable[str] = ()):
        self.ued_path = Path(ued_path)
        # 宿主适配检查按需启用（如 cursor）；默认不检查任何宿主专用文件，design-doc 本体与宿主无关
        self.hosts = frozenset(hosts)
        self.glossary_path = Path(glossary_path) if glossary_path else None
        self.type_codes = load_type_codes()
        self.known_types = self.type_codes | DOC_CODE_PREFIXES | LEGACY_TYPE_CODES
        self.fixed_attrs, self.type_attrs = load_attr_whitelist()
        self.docs: List[DocInfo] = []
        self.codes: Set[str] = set()
        self.code_to_doc: Dict[str, DocInfo] = {}
        self.item_def_doc: Dict[str, DocInfo] = {}   # 细项编码 → 定义所在文档
        self.doc_by_path: Dict[str, DocInfo] = {}    # 归一化路径 → 文档（跨文档锚点解析用）
        self.anchor_cache: Dict[str, Set[str]] = {}  # 路径 → 可达锚点集合
        self.chg_date_cache: Dict[str, str] = {}     # 路径 → 变更记录最新日期
        self.issues: List[Dict] = []
        self.legacy_hits: Set[Tuple[str, str]] = set()   # (文件, 旧值 → 新值)
        self.dep_forward: Dict[str, List[str]] = {}      # A `依赖` B 的正向边
        self._code_index_cache: Optional[Dict[Tuple[str, int], Set[str]]] = None
        self._scope_prefix_cache: Optional[Tuple[str, Set[str]]] = None
        # 系统根术语表的只读辅助作用域：仅用于解析 `定义位置` 与术语存在性
        self.aux_docs: List[DocInfo] = []
        self.aux_code_to_doc: Dict[str, DocInfo] = {}
        self.aux_terms_by_doc: Dict[str, List[TermInfo]] = {}
        self._glossary_aux_loaded = False

    # ------------------------------------------------------------------ 扫描

    def scan_docs(self) -> None:
        """扫描所有文档"""
        self.aux_docs = []
        self.aux_code_to_doc = {}
        self.aux_terms_by_doc = {}
        self._glossary_aux_loaded = False
        self._scope_prefix_cache = None
        if not self.ued_path.exists():
            self.add_issue("CRITICAL", "UED目录不存在", f"未找到 {self.ued_path} 目录")
            return

        for md_file in sorted(self.ued_path.rglob("*.md")):
            # `{scope}/assets/` 是资产区，不是设计文档区：其下全部 .md 跳过扫描
            # （含生图提示、误放入的正式文档）。见 design-assets.md。
            try:
                rel_parts = md_file.resolve().relative_to(self.ued_path.resolve()).parts
            except ValueError:
                rel_parts = ()
            if rel_parts and rel_parts[0] == "assets":
                continue
            try:
                content = md_file.read_text(encoding="utf-8")
            except Exception as exc:  # noqa: BLE001
                self.add_issue("ERROR", "读取文档失败", f"{md_file}: {exc}")
                continue
            self.docs.append(self.parse_doc_info(str(md_file), content))
        if self.glossary_path is not None:
            gp = self.glossary_path.resolve()
            if not any(Path(d.path).resolve() == gp for d in self.docs):
                if gp.is_file():
                    try:
                        self.docs.append(self.parse_doc_info(
                            str(gp), gp.read_text(encoding="utf-8")))
                    except Exception as exc:  # noqa: BLE001
                        self.add_issue("ERROR", "读取术语表失败", f"{gp}: {exc}")
                else:
                    self.add_issue("CRITICAL", "术语表不存在",
                                   f"指定了 --glossary {gp}，但文件不存在")
        self._build_code_maps()

    def _build_code_maps(self) -> None:
        """建立编码 → 文档映射，并重判索引 / 清单行里的旧值 `草稿`。"""
        for doc in self.docs:
            self.doc_by_path[os.path.normpath(doc.path)] = doc
            if doc.doc_code:
                self.codes.add(doc.doc_code)
                self.code_to_doc.setdefault(doc.doc_code, doc)
            for item in doc.items:
                if item.defined:
                    self.item_def_doc.setdefault(item.code, doc)
        self._resolve_legacy_status()

    def _resolve_legacy_status(self) -> None:
        """按被登记编码所属文档重判旧值 `草稿`，消除索引行与源文件的结论分歧。

        索引 / 清单行自身没有 `变更记录`；若不重判，同一编码会在源文件得到
        `初稿`、在索引行得到保守侧 `草案`，进而误报「同一编码状态不一致」。
        """
        for doc in self.docs:
            for item in doc.items:
                if item.raw_status not in LEGACY_STATUS_MAP:
                    continue
                if LEGACY_STATUS_MAP[item.raw_status] is not None:
                    continue          # 有固定映射的旧值与判定文件无关
                ctx = self._status_ctx(item.code, doc)
                if ctx is doc:
                    continue
                stale = f"{item.raw_status} → {item.item_status}"
                fixed = self._norm_status(item.raw_status, doc, ctx)
                if not fixed or fixed == item.item_status:
                    continue
                self.legacy_hits.discard((doc.path, stale))
                item.item_status = fixed

    def parse_doc_info(self, path: str, content: str, report: bool = True) -> DocInfo:
        """解析文档信息：元信息表、细项定义、细项清单/索引表、计数器表。

        `report=False` 用于术语表的只读辅助作用域：只提取编码与术语块，
        不把该文档的字段告警混入当前作用域报告。
        """
        raw_lines = content.splitlines()
        lines = mask_fences(content)
        doc = DocInfo(
            path=path,
            content=content,
            lines=lines,
            raw_lines=raw_lines,
            is_index=Path(path).name.upper() == "README.MD",
            is_glossary=Path(path).name.lower() == "glossary.md",
        )

        doc.meta = self._parse_meta_table(lines, merge_all=doc.is_index)
        if doc.meta.get("文档编号") and not doc.meta.get("文档编码"):
            doc.meta["文档编码"] = doc.meta["文档编号"]
        doc.doc_code = doc.meta.get("文档编码") or ""
        doc.status_present = bool(doc.meta.get("状态") or doc.meta.get("文档状态"))
        doc.status = self._norm_status(doc.meta.get("状态") or doc.meta.get("文档状态") or "", doc)
        doc.version = doc.meta.get("修订版本号") or ""
        if "文档编号" in doc.meta and report:
            self.add_issue("WARNING", "元信息字段名不规范",
                           f"{path}: 字段 `文档编号` 应用 `文档编码`（与索引表列名、编码体系术语一致）")

        if doc.doc_code:
            # 文档编码 = `{项目编码}-{类型}-{序号}` 或 `{类型}-{序号}`；类型段是序号前那
            # 一段。取首段会把项目编码当成文档类型（如 `W3G-ADR-001` 得到 `W3G`），
            # 使层级与文档形态双双丢失、后续按形态分支的校验全部失效。
            parts = doc.doc_code.split("-")
            first = parts[-2] if len(parts) >= 2 else parts[0]
            if first in DOC_CODE_PREFIXES:
                doc.status_category = first
                doc.layer = first if first.startswith("L") else ""
                doc.doc_type = first
            else:
                doc.doc_type = f"UNKNOWN-{first}"

        self._parse_items(doc)
        return doc

    def _parse_meta_table(self, lines: List[str],
                          merge_all: bool = False) -> Dict[str, str]:
        """取「属性 | 值」或「字段 | 值」两列表格作为文档元信息。

        设计文档只取第一张（紧接 H1 的封面表）。README 等索引 `merge_all=True`，
        合并全部两列表格（先出现的键优先），以便读到 `产品版本` 等项目元信息。
        """
        meta: Dict[str, str] = {}
        for _idx, header, rows in iter_tables(lines):
            if len(header) != 2:
                continue
            if norm(header[0]) not in ("属性", "字段"):
                continue
            for _row_idx, cells in rows:
                if len(cells) < 2:
                    continue
                key = norm(cells[0])
                if key and key not in meta:
                    meta[key] = norm(cells[1])
            if not merge_all:
                break
        return meta

    def _norm_status(self, value: str, doc: Optional[DocInfo] = None,
                     ctx: Optional[DocInfo] = None) -> str:
        """归一状态值：去注记后缀、兼容旧值；占位写法视为未填写。

        `doc` 是命中文件（决定报告归属），`ctx` 是判定文件（其 `变更记录` 决定旧值
        `草稿` 的迁移目标）；索引 / 清单行描述的是被登记的编码，二者可以不同。
        """
        v = norm(value)
        if not v:
            return ""
        # 去掉 `（默认）` 等注记后缀，模板与存量文档可能带此写法
        v = STATUS_NOTE_SUFFIX.sub("", v).strip()
        # 占位写法（枚举、模板变量）视为未填写
        if "{" in v or "}" in v or "/" in v or "、" in v:
            return ""
        if v in LEGACY_STATUS_MAP:
            target = LEGACY_STATUS_MAP[v] or self._legacy_draft_target(ctx or doc)
            if doc is not None:
                self.legacy_hits.add((doc.path, f"{v} → {target}"))
            return target
        return v

    def _status_ctx(self, code: str, doc: DocInfo) -> DocInfo:
        """索引 / 清单行的状态判定文件：取该编码所属文档，取不到则用当前文件。

        README 等索引文件自身没有 `变更记录`，若拿当前文件判定，同一个对象的旧值
        `草稿` 会在源文件与索引行得出不同的迁移目标。
        """
        if not code:
            return doc
        return self.code_to_doc.get(code) or self.item_def_doc.get(code) or doc

    def _legacy_draft_target(self, doc: Optional[DocInfo]) -> str:
        """旧值 `草稿` 的迁移目标：按 `变更记录` 判定，无法判定取保守侧 `草案`。"""
        if doc is None:
            return "草案"
        rows = self._changelog_rows(doc)
        if not rows:
            return "草案"
        for _ver, desc, _date in rows:
            if FINALIZE_KW.search(desc):
                return "草案"
        return "初稿"

    def _block_status_attr(self, doc: DocInfo, idx: int) -> str:
        """取定义块内粗体属性行 `**细项状态**：X` 的值（PLN 等以属性块定义细项）。"""
        lines = doc.lines
        hm = re.match(r"^\s{0,3}(#{1,6})\s+", lines[idx])
        level = len(hm.group(1)) if hm else 0
        for j in range(idx + 1, len(lines)):
            line = lines[j]
            nm = re.match(r"^\s{0,3}(#{1,6})\s+", line)
            if nm:
                if level and len(nm.group(1)) <= level:
                    break
                continue
            if level == 0 and self._heading_code(line):
                break
            m = BOLD_ATTR.match(line)
            if m:
                return self._norm_status(m.group(2), doc)
        return ""

    def _parse_items(self, doc: DocInfo) -> None:
        """收集细项：定义位（标题/粗体项）与登记位（含 `细项状态` 列的表格）。"""
        seen: Dict[str, ItemInfo] = {}

        def touch(code: str, type_code: str, number: int, line: int) -> ItemInfo:
            key = f"{code}@{doc.path}"
            item = seen.get(key)
            if item is None:
                item = ItemInfo(code=code, type_code=type_code, number=number,
                                path=doc.path, line=line)
                seen[key] = item
                doc.items.append(item)
            return item

        for i, line in enumerate(doc.lines):
            code = self._heading_code(line)
            if not code:
                continue
            code, t, num = self._split_code(code)
            if not code or t not in self.type_codes:
                continue
            item = touch(code, t, num, i + 1)
            item.defined = True
            hm = HEADING_LINE.match(line)
            if hm:
                item.heading_level = len(hm.group(1))
            if not item.def_status:
                item.def_status = self._block_status_attr(doc, i)

        for head_idx, header, rows in iter_tables(doc.lines):
            status_col = col_index(header, "细项状态")
            plan_col = col_index(header, "规划状态")
            heading = self._nearest_heading(doc.lines, head_idx)
            is_item_list = any(k in heading for k in ITEM_LIST_HEADINGS)
            if status_col is None and plan_col is None and not is_item_list:
                continue
            code_col = col_index(header, "编码")
            if code_col is None:
                continue
            section = heading or "表格"
            for row_idx, cells in rows:
                if code_col >= len(cells):
                    continue
                code, t, num = self._split_code(norm(cells[code_col]))
                if not code or t not in self.known_types:
                    continue
                item = touch(code, t, num, row_idx + 1)
                item.listed = True
                if status_col is not None and status_col < len(cells):
                    item.raw_status = STATUS_NOTE_SUFFIX.sub(
                        "", norm(cells[status_col])).strip()
                    item.item_status = self._norm_status(cells[status_col], doc)
            entries: List[Tuple[int, str, int]] = []
            for r, cells in rows:
                code, _t, num = self._split_code(cells[code_col]) if code_col < len(cells) else ("", "", 0)
                if code:
                    entries.append((r, code, num))
            if entries:
                doc.code_sections.append((section, entries))

        # 定义块的粗体属性行与清单列共用 `item_status`：清单未填时改用定义位
        for item in doc.items:
            if not item.item_status and item.def_status:
                item.item_status = item.def_status

    def _doc_items(self, doc: DocInfo) -> List[ItemInfo]:
        """本文档的细项，排除与**文档自身编码**同名的那一项。

        `REF-{序号}` 既是文档编码格式、`REF` 又是类型码（编码空间重叠），
        因此 REF 文档的 H1 会被解析成一个与 `doc_code` 同名的细项。但文档标题
        不是细项：它不进本文档细项编码清单、不适用定义块形态与锚点房规（引用
        ADR / REF 等整份文档用文档链接、不带锚点）。L0-L6 / ADR 的前缀不是类型码，
        本过滤对它们是空操作。
        """
        if not doc.doc_code:
            return doc.items
        return [it for it in doc.items if it.code != doc.doc_code]

    def _heading_code(self, line: str) -> str:
        """取定义位开头的编码；允许行首带 `~~已废弃~~` 等修饰。"""
        hm = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", line)
        if hm:
            head = re.sub(r"^(?:~~[^~]*~~|（[^）]*）|\[[^\]]*\]\s*)+", "", hm.group(1)).strip()
        else:
            bm = ITEM_BOLD_DEF.match(line)
            if not bm:
                return ""
            head = bm.group(1)
        m = re.match(r"(" + PROJECT_PREFIX + r"[A-Z]{1,5}[0-9]?-\d{2,4})(?![0-9A-Za-z])", head)
        if not m:
            return ""
        code = m.group(1)
        _full, t, _num = self._split_code(code)
        return code if t in self.known_types else ""

    def _split_code(self, text: str) -> Tuple[str, str, int]:
        """把表格单元格解析为 (完整编码, 类型码, 序号)；不是编码开头则返回空。"""
        m = CODE_CELL.match(norm(text))
        if not m:
            return "", "", 0
        return norm(text)[:m.end()], m.group(1), int(m.group(2))


    def _nearest_heading(self, lines: List[str], idx: int) -> str:
        for j in range(idx, -1, -1):
            m = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", lines[j])
            if m:
                return norm(m.group(1))
        return ""

    # -------------------------------------------------------------- 通用工具

    def add_issue(self, level: str, title: str, description: str) -> None:
        """添加问题"""
        self.issues.append({"level": level, "title": title, "description": description})

    def _all_codes(self) -> Dict[str, List[ItemInfo]]:
        by_code: Dict[str, List[ItemInfo]] = defaultdict(list)
        for doc in self.docs:
            for item in doc.items:
                by_code[item.code].append(item)
        return by_code

    def _known_item_codes(self) -> Set[str]:
        known = set(self.code_to_doc)
        for doc in self.docs:
            for item in doc.items:
                known.add(item.code)
        return known

    @staticmethod
    def _code_key(code: str) -> Tuple[str, int]:
        """编码的解析键 `(类型码, 数值序号)`：忽略项目前缀与前导零。

        `RUL-004` 与 `CRM-RUL-004`、`FR-01` 与 `FR-001` 得到同一键。
        """
        m = re.search(r"([A-Z]{1,5}[0-9]?)-(\d{2,4})$", code)
        return (m.group(1), int(m.group(2))) if m else ("", 0)

    def _code_index(self) -> Dict[Tuple[str, int], Set[str]]:
        """解析键 → 已知编码集合（含简写 / 位宽变体）。"""
        if self._code_index_cache is None:
            idx: Dict[Tuple[str, int], Set[str]] = defaultdict(set)
            for code in self._known_item_codes():
                key = self._code_key(code)
                if key[0]:
                    idx[key].add(code)
            self._code_index_cache = idx
        return self._code_index_cache

    def _code_target_doc(self, code: str) -> Optional[DocInfo]:
        return self.item_def_doc.get(code) or self.code_to_doc.get(code)

    def _pin_target_revision(self, code: str, target: DocInfo,
                             is_doc: bool) -> Optional[int]:
        """「本文引用」钉住代际的比较对象。

        文档型引用比较目标文档的 `修订版本号`；细项型引用比较目标细项定义块
        中的 `修订版本号`。目标细项定义缺失或修订号不可读时返回 `None`，
        由调用方跳过比较——不猜测，也不退回文档修订号。
        """
        if is_doc:
            return int(target.version) if target.version.isdigit() else None
        for item in target.items:
            if not (item.defined and item.path == target.path and item.code == code):
                continue
            for name, val, _ln in self._attr_group(target, item.line - 1):
                if name != "修订版本号":
                    continue
                val = val.strip()
                return int(val) if REV_VALUE.match(val) else None
            return None
        return None

    @staticmethod
    def _code_prefix(code: str) -> str:
        """取项目前缀；无前缀（含 `L2-001` 一类文档编码）返回空串。"""
        m = re.match(r"^([A-Z][A-Z0-9]{1,4})-[A-Z]{1,5}[0-9]?-\d{2,4}$", code)
        return m.group(1) if m else ""

    def _scope_project_code(self) -> str:
        """当前作用域根 README 声明的 `project_code`；未声明返回空串。"""
        for doc in self.docs:
            if doc.is_index and Path(doc.path).resolve().parent == self.ued_path.resolve():
                return (doc.meta.get("project_code") or "").strip()
        return ""

    def _local_prefixes(self) -> Tuple[str, Set[str]]:
        """当前作用域的项目编码前缀与已登记编码前缀。"""
        if self._scope_prefix_cache is None:
            scope_prefix = self._scope_project_code()
            local = {self._code_prefix(c) for c in self._known_item_codes()
                     if self._code_prefix(c)}
            self._scope_prefix_cache = (scope_prefix, local)
        return self._scope_prefix_cache

    def _is_local_code(self, code: str) -> bool:
        """编码是否属于当前作用域。

        带其他项目前缀的编码是他作用域引用，存在性与归属由 `check_system.py`
        校验，本检查器只负责本作用域内的引用完整性。无前缀的简写按本作用域解析。
        """
        prefix = self._code_prefix(code)
        if not prefix:
            return True
        scope_prefix, local_prefixes = self._local_prefixes()
        return (prefix == scope_prefix) if scope_prefix else (prefix in local_prefixes)

    def resolve_code(self, code: str) -> str:
        """把简写 / 非补零写法解析为已登记编码；无法唯一解析时原样返回。

        解析范围限于本次扫描的单一作用域；多候选时不按文档位置自动选择，
        由 `check_references` 报歧义。
        """
        if code in self.code_to_doc or code in self.item_def_doc:
            return code
        if not self._is_local_code(code):
            # 他作用域全量编码只保留原义：按 `(类型码, 序号)` 键会把它重映射到
            # 本作用域同键项，依赖边与「指向初稿」判断都会落到错误对象上。
            return code
        key = self._code_key(code)
        if not key[0]:
            return code
        cands = self._code_index().get(key, set()) - {code}
        return next(iter(cands)) if len(cands) == 1 else code

    # -------------------------------------------------------------- 术语表 / 术语块

    TERM_SECTION_RE = re.compile(
        r"^\s{0,3}(#{1,6})\s+(?:\d+(?:[.．]\d+)*[.、]?\s*)?"
        r"(术语和概念|术语与概念)(?:\s*[（(][^）)]*[）)])?\s*$")
    TERM_ATTR_RE = re.compile(
        r"^\s*[-*+]\s*\*\*(中文名称|英文名称|英文标识符|定义来源)\*\*\s*[：:]\s*(.*)$")
    TERM_DEF_RE = re.compile(r"^\s*(?:[-*+]\s*)?\*\*定义\*\*\s*[：:]\s*(.*)$")
    TERM_COLUMNS = ("中文名称", "英文名称", "定义", "定义位置")

    @staticmethod
    def _is_placeholder(text: str) -> bool:
        return "{" in text or "}" in text

    def _parse_term_block(self, doc: DocInfo, start: int, end: int,
                          heading: str) -> TermInfo:
        fields: Dict[str, str] = {}
        definition = ""
        for j in range(start + 1, end):
            line = doc.lines[j]
            m = self.TERM_ATTR_RE.match(line)
            if m:
                fields[m.group(1)] = norm(m.group(2))
                continue
            dm = self.TERM_DEF_RE.match(line)
            if dm and not definition:
                definition = norm(dm.group(1))
                if not definition:
                    for k in range(j + 1, end):
                        if doc.lines[k].strip():
                            definition = norm(doc.lines[k])
                            break
        return TermInfo(
            doc_path=doc.path,
            line=start + 1,
            heading=norm(heading),
            zh=fields.get("中文名称", ""),
            en=fields.get("英文名称", ""),
            definition=definition,
        )

    def _term_sections(self, doc: DocInfo) -> List[Tuple[int, str, str, List[TermInfo]]]:
        """解析「术语和概念」章节：返回 [(起始行, 标题, 井号数, 术语块)]。"""
        lines = doc.lines
        sections: List[Tuple[int, str, str, List[TermInfo]]] = []
        for start, line in enumerate(lines):
            m = self.TERM_SECTION_RE.match(line)
            if not m:
                continue
            hashes, title = m.group(1), m.group(2)
            end = len(lines)
            for j in range(start + 1, len(lines)):
                hm = re.match(r"^\s{0,3}(#{1,6})\s+", lines[j])
                if hm and len(hm.group(1)) <= len(hashes):
                    end = j
                    break
            blocks: List[TermInfo] = []
            k = start + 1
            while k < end:
                hm = re.match(r"^\s{0,3}(#{1,6})\s+(.*)$", lines[k])
                if hm and len(hm.group(1)) == len(hashes) + 1:
                    bend = end
                    for j in range(k + 1, end):
                        nm = re.match(r"^\s{0,3}(#{1,6})\s+", lines[j])
                        if nm and len(nm.group(1)) <= len(hm.group(1)):
                            bend = j
                            break
                    blocks.append(self._parse_term_block(doc, k, bend, hm.group(2)))
                    k = bend
                    continue
                k += 1
            sections.append((start + 1, title, hashes, blocks))
        return sections

    def _glossary_table(self, doc: DocInfo):
        """取术语表本身：返回 (表头行号, 表头, 行) 或 (None, [], [])。"""
        for idx, header, rows in iter_tables(doc.lines):
            clean = [norm(h) for h in header]
            if any(h in clean for h in ("中文名称", "英文名称", "定义位置", "术语")):
                return idx, clean, rows
        return None, [], []

    @staticmethod
    def _term_names_match(term: TermInfo, zh: str, en: str) -> bool:
        return bool((zh and term.zh == zh)
                    or (en and term.en and term.en.casefold() == en.casefold()))

    @staticmethod
    def _term_names_strict(term: TermInfo, zh: str, en: str) -> bool:
        """中英文名称须同时一致；术语块本身缺某语言时按已有语言匹配。"""
        if term.zh and term.en:
            return bool(zh and en and term.zh == zh
                        and term.en.casefold() == en.casefold())
        return bool((zh and term.zh == zh)
                    or (en and term.en and term.en.casefold() == en.casefold()))

    @staticmethod
    def _term_key_value(value: str) -> str:
        return value.casefold()

    def _load_glossary_aux(self) -> None:
        """按系统根注册表加载同级子系统，只读辅助术语定位。

        仅当 `--glossary` 指向系统根 `glossary.md`、且 `-p` 是该根 README
        注册表中登记的子系统目录时启用。辅助文档不进入 `self.docs`，只建
        编码与术语块索引；`废弃` 子系统与 `deprecated/` 归档目录不参与。
        """
        if self._glossary_aux_loaded:
            return
        self._glossary_aux_loaded = True
        if self.glossary_path is None:
            return
        glos = self.glossary_path.resolve()
        if glos.name.lower() != "glossary.md":
            return
        root = glos.parent
        readme = root / "README.md"
        if not readme.is_file():
            return
        try:
            lines = mask_fences(readme.read_text(encoding="utf-8"))
        except OSError:
            return

        registry: List[Tuple[str, str]] = []
        for _idx, header, rows in iter_tables(lines):
            heads = [norm(h) for h in header]
            if not all(h in heads for h in ("subsystem_key", "目录", "状态")):
                continue
            col = {h: i for i, h in enumerate(heads)}
            for _lineno, cells in rows:
                def cell(name: str) -> str:
                    i = col[name]
                    return norm(cells[i]) if i < len(cells) else ""
                directory = Path(cell("目录").strip().strip("/")).as_posix()
                if directory and directory != ".":
                    registry.append((directory, cell("状态")))
            break
        if not registry:
            return

        scope = self.ued_path.resolve()
        try:
            rel = scope.relative_to(root).as_posix()
        except ValueError:
            return
        if rel == "." or rel not in {d for d, _s in registry}:
            return

        seen = {Path(d.path).resolve() for d in self.docs}
        for directory, status in registry:
            if status == "废弃" or directory == rel:
                continue
            sub = (root / directory).resolve()
            if sub.parent != root or not sub.is_dir():
                continue
            for md in sorted(sub.rglob("*.md")):
                if "deprecated" in md.parts or md.name.lower() == "glossary.md":
                    continue
                real = md.resolve()
                if real in seen:
                    continue
                try:
                    content = md.read_text(encoding="utf-8")
                except OSError:
                    continue
                doc = self.parse_doc_info(str(md), content, report=False)
                # 只读：解析期归一旧状态时的命中不得进入迁移报告
                self.legacy_hits = {hit for hit in self.legacy_hits
                                    if hit[0] != doc.path}
                if not doc.doc_code:
                    continue
                seen.add(real)
                self.aux_docs.append(doc)
                self.aux_code_to_doc.setdefault(doc.doc_code, doc)
                blocks = [t for _start, _title, _hashes, terms in self._term_sections(doc)
                          for t in terms]
                if blocks:
                    self.aux_terms_by_doc[doc.path] = blocks

    def check_glossary(self) -> None:
        """全局术语表与文档术语块：唯一定义、固定四列、定义位置可解析。

        房规见 `references/glossary-conventions.md`：术语表固定 `ued/glossary.md`，
        不分配编码、不参与四态；文档用顶层 `## 术语和概念` 承载本文引入的术语。
        系统根术语表跨子系统的 `定义位置` 由只读辅助作用域解析。
        """
        self._load_glossary_aux()
        aux_terms = [t for terms in self.aux_terms_by_doc.values() for t in terms]
        glos = [d for d in self.docs if d.is_glossary]
        terms_by_doc: Dict[str, List[TermInfo]] = {}
        all_terms: List[TermInfo] = []
        used_by_doc: Dict[str, str] = {}
        first_numbered: Dict[str, int] = {}

        for doc in self.docs:
            if doc.is_glossary or doc.archived:
                continue
            for i, line in enumerate(doc.lines):
                if re.match(r"^\s{0,3}##\s+\d+\.", line):
                    first_numbered[doc.path] = i + 1
                    break
            sections = self._term_sections(doc)
            if len(sections) > 1:
                self.add_issue("WARNING", "术语章节重复",
                               f"{doc.path}: 找到 {len(sections)} 个「术语和概念」章节；"
                               "同一文档 MUST 只有一个")
            doc_terms: List[TermInfo] = []
            for line_no, title, hashes, blocks in sections:
                if hashes != "##":
                    self.add_issue("WARNING", "术语章节层级错误",
                                   f"{doc.path}:{line_no} 「{title}」应为顶层 `## 术语和概念`，"
                                   "不是小节标题")
                if title == "术语与概念":
                    self.add_issue("INFO", "术语章节标题待迁移",
                                   f"{doc.path}:{line_no} 建议改用 `术语和概念`")
                if doc.path in first_numbered and line_no > first_numbered[doc.path]:
                    self.add_issue("WARNING", "术语章节位置靠后",
                                   f"{doc.path}:{line_no} 「术语和概念」应位于正文编号章节之前")
                # 术语章节内 MUST NOT 用表格承载定义
                sec_end = len(doc.lines)
                for j in range(line_no, len(doc.lines)):
                    hm = re.match(r"^\s{0,3}(#{1,6})\s+", doc.lines[j])
                    if j > line_no - 1 and hm and len(hm.group(1)) <= len(hashes):
                        sec_end = j
                        break
                for tidx, theader, _trows in iter_tables(doc.lines):
                    if not (line_no - 1 <= tidx < sec_end):
                        continue
                    tclean = [norm(h) for h in theader]
                    if {"术语", "中文名称", "英文名称", "定义"} & set(tclean):
                        self.add_issue("ERROR", "术语章节使用表格",
                                       f"{doc.path}:{tidx + 1} 「术语和概念」MUST 用段落块定义，"
                                       "MUST NOT 用表格")
                        break
                for term in blocks:
                    if self._is_placeholder(term.zh) or self._is_placeholder(term.en) \
                            or self._is_placeholder(term.definition):
                        continue
                    if not term.zh:
                        self.add_issue("ERROR", "术语定义缺失",
                                       f"{doc.path}:{term.line} 术语块缺 `中文名称`")
                    if not term.en:
                        self.add_issue("ERROR", "术语定义缺失",
                                       f"{doc.path}:{term.line} 术语块缺 `英文名称`")
                    if not term.definition:
                        self.add_issue("ERROR", "术语定义缺失",
                                       f"{doc.path}:{term.line} 术语块缺 `定义`")
                    if term.zh and term.en:
                        heading_ok = (term.heading == term.zh
                                      or term.heading.casefold() == term.en.casefold())
                        if not heading_ok:
                            self.add_issue("ERROR", "术语标题与名称不一致",
                                           f"{doc.path}:{term.line} 标题「{term.heading}」"
                                           f"应等于中文名称「{term.zh}」或英文名称「{term.en}」")
                    doc_terms.append(term)
            if doc_terms:
                seen: Dict[Tuple[str, str], TermInfo] = {}
                for term in doc_terms:
                    for lang, value in (("zh", term.zh), ("en", self._term_key_value(term.en))):
                        if not value:
                            continue
                        key = (lang, value)
                        if key in seen:
                            self.add_issue("ERROR", "术语重复定义",
                                           f"{doc.path}:{term.line} 与 {seen[key].line} "
                                           f"重复定义术语「{term.zh or term.en}」")
                        else:
                            seen[key] = term
                terms_by_doc[doc.path] = doc_terms
                all_terms.extend(doc_terms)

            used = (doc.meta.get("所用术语") or "").strip()
            if used:
                used_by_doc[doc.path] = used

        # 跨文档重复定义：同一术语只能有一个权威定义
        by_key: Dict[Tuple[str, str], List[TermInfo]] = defaultdict(list)
        for term in all_terms:
            if term.zh:
                by_key[("zh", term.zh)].append(term)
            if term.en:
                by_key[("en", self._term_key_value(term.en))].append(term)
        reported_pairs: Set[Tuple[str, ...]] = set()
        for key, group in by_key.items():
            paths = sorted({t.doc_path for t in group})
            if len(paths) <= 1:
                continue
            pair = tuple(paths)
            if pair in reported_pairs:
                continue
            reported_pairs.add(pair)
            self.add_issue("ERROR", "术语重复定义",
                           f"术语「{group[0].zh or group[0].en}」在多个文档定义："
                           f"{' / '.join(paths)}；项目内 MUST 只有一个权威定义")

        expected = (self.glossary_path.resolve() if self.glossary_path is not None
                    else (self.ued_path / "glossary.md").resolve())

        if not glos:
            if all_terms:
                for path in sorted(terms_by_doc):
                    self.add_issue("ERROR", "缺少全局术语表",
                                   f"{path}: 定义了术语但缺少 `{expected}`；"
                                   "术语 MUST 登记在唯一全局术语表")
            for path in sorted(used_by_doc):
                self.add_issue("ERROR", "缺少全局术语表",
                               f"{path}: 使用了 `所用术语` 但缺少 `{expected}`")
            return

        if len(glos) > 1:
            self.add_issue("ERROR", "术语表位置非法",
                           "只允许一份全局术语表，当前找到："
                           + " / ".join(sorted(d.path for d in glos)))
        g = next((d for d in glos if Path(d.path).resolve() == expected), None)
        if g is None:
            self.add_issue("ERROR", "术语表位置非法",
                           f"未找到 `{expected}`；全局术语表 MUST 位于该路径")
            return
        for d in glos:
            if Path(d.path).resolve() != expected:
                self.add_issue("ERROR", "术语表位置非法",
                               f"{d.path}: 全局术语表 MUST 固定在 `{expected}`，"
                               "作用域内 MUST NOT 另放 glossary.md")

        # 元信息与修订
        ver = (g.meta.get("修订版本号") or "").strip()
        if not ver:
            self.add_issue("ERROR", "术语表元信息缺失", f"{g.path}: 缺 `修订版本号`")
        elif not REV_VALUE.match(ver):
            self.add_issue("ERROR", "术语表修订号非法",
                           f"{g.path}: `修订版本号` '{ver}' MUST 是单个正整数")
        for field in ("作者", "创建日期", "最后更新"):
            value = (g.meta.get(field) or "").strip()
            if not value or self._is_placeholder(value):
                self.add_issue("ERROR", "术语表元信息缺失", f"{g.path}: 缺 `{field}`")
            elif field in ("创建日期", "最后更新") and not DATE_VALUE.match(norm(value)):
                self.add_issue("WARNING", "术语表日期格式错误",
                               f"{g.path}: `{field}` '{value[:24]}' MUST 为 YYYY-MM-DD")
        if g.meta.get("文档编码") or g.meta.get("状态"):
            self.add_issue("WARNING", "术语表含编码或状态字段",
                           f"{g.path}: 术语表不分配文档编码、不参与四态；"
                           "删除 `文档编码` / `状态` 字段")
        if self._changelog_start(g) is None:
            self.add_issue("WARNING", "术语表缺变更记录",
                           f"{g.path}: 术语表也是文档，MUST 有 `变更记录`")

        _idx, header, rows = self._glossary_table(g)
        if _idx is None:
            self.add_issue("ERROR", "术语表缺少固定四列表",
                           f"{g.path}: 未找到含 `中文名称` / `英文名称` / `定义` / "
                           "`定义位置` 的表格")
            return
        cols = {name: col_index(header, name) for name in self.TERM_COLUMNS}
        missing_cols = [name for name, i in cols.items() if i is None]
        if missing_cols:
            self.add_issue("ERROR", "术语表缺少固定四列表",
                           f"{g.path}: 缺列 {'、'.join(missing_cols)}；"
                           "固定列为 中文名称 / 英文名称 / 定义 / 定义位置")
        used_idx = {i for i in cols.values() if i is not None}
        extra_cols = [header[i] for i in range(len(header))
                      if i not in used_idx and norm(header[i])]
        if extra_cols:
            self.add_issue("ERROR", "术语表列不合规",
                           f"{g.path}: 固定四列之外不得有列 "
                           f"{'、'.join(extra_cols)}；可选信息放到表后的《补充信息》")

        def cell(cells: List[str], name: str) -> str:
            i = cols.get(name)
            return norm(cells[i]) if i is not None and i < len(cells) else ""

        glossary_terms: List[Dict[str, str]] = []
        seen_zh: Dict[str, int] = {}
        seen_en: Dict[str, int] = {}
        for lineno, cells in rows:
            values = {name: cell(cells, name) for name in self.TERM_COLUMNS}
            if not any(values.values()):
                continue
            if any(self._is_placeholder(v) for v in values.values() if v):
                continue
            empty = [name for name in self.TERM_COLUMNS if not values[name]]
            if empty:
                self.add_issue("ERROR", "术语表字段缺失",
                               f"{g.path}:{lineno + 1} 缺 {'、'.join(empty)}")
            zh, en = values["中文名称"], values["英文名称"]
            loc = values["定义位置"]
            if zh:
                if zh in seen_zh:
                    self.add_issue("ERROR", "术语名称重复",
                                   f"{g.path}:{lineno + 1} 中文名称「{zh}」与第 "
                                   f"{seen_zh[zh] + 1} 行重复")
                else:
                    seen_zh[zh] = lineno
            if en:
                ekey = self._term_key_value(en)
                if ekey in seen_en:
                    self.add_issue("ERROR", "术语名称重复",
                                   f"{g.path}:{lineno + 1} 英文名称「{en}」与第 "
                                   f"{seen_en[ekey] + 1} 行重复")
                else:
                    seen_en[ekey] = lineno
            if not zh or not en:
                continue
            row = {"zh": zh, "en": en, "loc": loc, "line": str(lineno + 1)}
            glossary_terms.append(row)
            if not loc:
                continue
            m = re.fullmatch(r"\s*(" + PROJECT_PREFIX + r"[A-Z]{1,5}[0-9]?-\d{2,4})\s*", loc)
            if not m:
                self.add_issue("ERROR", "术语定义位置非法",
                               f"{g.path}:{lineno + 1} `定义位置` '{loc[:32]}' MUST 是"
                               "完整文档编码（不得写路径、文件名、锚点或章节号）")
                continue
            code = m.group(1)
            target = self.code_to_doc.get(code) or self.aux_code_to_doc.get(code)
            if target is None:
                key = self._code_key(code)
                cands = sorted({c for c in self.code_to_doc if self._code_key(c) == key}) \
                    if key[0] else []
                if cands:
                    self.add_issue("ERROR", "术语定义位置非法",
                                   f"{g.path}:{lineno + 1} `定义位置` {code} 不是完整编码；"
                                   f"候选：{' / '.join(cands)}")
                else:
                    self.add_issue("ERROR", "术语定义位置非法",
                                   f"{g.path}:{lineno + 1} `定义位置` {code} 指向的文档不存在")
                continue
            target_terms = (terms_by_doc.get(target.path)
                            or self.aux_terms_by_doc.get(target.path, []))
            if not any(self._term_names_strict(t, zh, en) for t in target_terms):
                elsewhere = [t for t in all_terms if self._term_names_strict(t, zh, en)]
                if not elsewhere:
                    elsewhere = [t for t in aux_terms
                                 if self._term_names_strict(t, zh, en)]
                if elsewhere:
                    self.add_issue("ERROR", "术语定义位置错误",
                                   f"{g.path}:{lineno + 1} 术语「{zh}」定义在 "
                                   f"{elsewhere[0].doc_path}:{elsewhere[0].line}，"
                                   f"但 `定义位置` 写的是 {code}")
                else:
                    self.add_issue("ERROR", "术语定义未找到",
                                   f"{g.path}:{lineno + 1} 术语「{zh}」在 {code} 的"
                                   "「术语和概念」中找不到定义")
                continue

        # 文档定义 → 全局表登记（中英文名称须与同一行一致）
        for term in all_terms:
            if not (term.zh and term.en):
                continue
            if not any(r["zh"] == term.zh
                       and self._term_key_value(r["en"]) == self._term_key_value(term.en)
                       for r in glossary_terms):
                self.add_issue("ERROR", "术语未登记",
                               f"{term.doc_path}:{term.line} 术语「{term.zh}」未登记到 "
                               "`ued/glossary.md`（或名称与表内不一致）")

        # `所用术语`
        for path, raw in sorted(used_by_doc.items()):
            if "[" in raw or "]" in raw or CODE_TOKEN.search(raw):
                self.add_issue("ERROR", "所用术语含链接或编码",
                               f"{path}: `所用术语` 只用逗号/顿号分隔名称，"
                               "MUST NOT 加链接、编码或表格语法")
            for name in re.split(r"[,，、;；]", raw):
                name = name.strip()
                if not name or self._is_placeholder(name):
                    continue
                row = next((r for r in glossary_terms
                            if r["zh"] == name
                            or self._term_key_value(r["en"]) == self._term_key_value(name)), None)
                if row is None:
                    self.add_issue("ERROR", "所用术语无法解析",
                                   f"{path}: `所用术语` 中的「{name}」不在全局术语表")
                    continue
                own = terms_by_doc.get(path, [])
                if any(self._term_names_match(t, name, name) for t in own):
                    self.add_issue("INFO", "所用术语重复本文定义",
                                   f"{path}: 「{name}」已在本文「术语和概念」中定义，"
                                   "SHOULD NOT 再列入 `所用术语`")

        readme = self.ued_path / "README.md"
        text = ""
        if readme.exists():
            try:
                text = readme.read_text(encoding="utf-8")
            except OSError:
                text = ""
        if not re.search(r"\]\([^)]*glossary\.md(?:[#)])", text):
            self.add_issue("WARNING", "README未登记术语表",
                           f"{readme}: 存在全局术语表，但 README 未以链接形式登记 "
                           "`glossary.md`")

    # -------------------------------------------------------------- 检查规则

    def check_doc_meta(self) -> None:
        """文件名、文档编码、文档 `状态`、修订号格式与基线谱系。"""
        for doc in self.docs:
            name = Path(doc.path).name
            if re.search(r"[\u3400-\u9fff]", name):
                self.add_issue("ERROR", "文件名含中文",
                               f"{doc.path}: 文件名 MUST NOT 使用中文（描述用小写英文/拼音、短横线分隔）")
            if doc.is_index:
                continue
            if doc.is_glossary:
                continue                    # 术语表由 check_glossary 单独校验（无编码、无四态）
            if not doc.doc_code:
                self.add_issue("INFO", "无文档编码",
                               f"{doc.path}: 未找到元信息表 `文档编码`；"
                               "若属全局术语表等辅助文件可忽略")
                continue
            if not re.fullmatch(PROJECT_PREFIX + r"(?:L[0-6]|ADR|EVAL|REF)-\d{2,4}", doc.doc_code):
                self.add_issue("ERROR", "文档编码格式错误",
                               f"{doc.path}: {doc.doc_code}（应为 L{{层级}}-序号 / ADR-序号 / "
                               "EVAL-序号 / REF-序号；序号默认三位补零、超过 999 自然四位；"
                               "启用项目编码时前缀加在其前，如 `ERP-L2-003`）")
            if not name.startswith(doc.doc_code + "-"):
                self.add_issue("WARNING", "文件名与文档编码不一致",
                               f"{doc.path}: 文件名应以 `{doc.doc_code}-` 开头")

            category = doc.status_category
            if not category:
                continue
            if not doc.status_present:
                fallback = self._legacy_draft_target(doc)
                self.add_issue("INFO", "文档状态字段缺失",
                               f"{doc.path}: 元信息缺 `状态`，按 `变更记录` 判定为 `{fallback}`"
                               "（无法判定取 `草案`）；请确认后补齐（历史文档常见）")
            elif not doc.status:
                self.add_issue("WARNING", "文档状态未填写",
                               f"{doc.path}: `状态` 仍是占位写法，应填 "
                               f"{'/'.join(DOC_STATUSES)} 之一")
            elif doc.status not in DOC_STATUSES:
                self.add_issue("WARNING", "无效状态值",
                               f"{doc.path}: 状态 '{doc.status}' 不在标准四态内 "
                               f"{'/'.join(DOC_STATUSES)}（L0-L6 / ADR / EVAL / REF / PLN 共用同一枚举）")
            legacy_ver = doc.meta.get("版本") or doc.meta.get("文档版本") or ""
            if legacy_ver:
                self.add_issue("WARNING", "文档元信息仍用版本字段",
                               f"{doc.path}: 元信息 `版本` 已改为整数 `修订版本号`；"
                               f"当前仍为 '{legacy_ver}'。仅 `v1.0` 且无解冻 → `1`，"
                               "否则按变更记录解冻顺位映射，MUST NOT 把 `v2.0` 当成修订号 `2`")
            for old, new in LEGACY_REF_META.items():
                if doc.meta.get(old):
                    self.add_issue("INFO", "元信息字段待迁移",
                                   f"{doc.path}: 字段 `{old}` 应改为 `{new}`（REF 与其他文档统一）")
            if doc.version:
                if not REV_VALUE.match(doc.version):
                    self.add_issue("WARNING", "修订版本号格式错误",
                                   f"{doc.path}: 文档 `修订版本号` '{doc.version}' "
                                   "MUST 是单个正整数（新建为 1、每轮解冻或复活 +1）")
                elif doc.status == "初稿" and int(doc.version) != 1:
                    self.add_issue("WARNING", "文档修订号与状态不一致",
                                   f"{doc.path}: `状态` 为 `初稿` 而 `修订版本号` 为 "
                                   f"{doc.version}；`初稿` = 从未解冻，rev MUST 为 1")
                elif doc.status == "草案" and int(doc.version) < 2:
                    self.add_issue("WARNING", "文档修订号与状态不一致",
                                   f"{doc.path}: `状态` 为 `草案` 而 `修订版本号` 为 "
                                   f"{doc.version}；`草案` 必经解冻或受控复活，"
                                   "rev MUST ≥ 2")
            elif not legacy_ver:
                self.add_issue("WARNING", "文档修订版本号缺失",
                               f"{doc.path}: 元信息缺 `修订版本号`；新建为 `1`，"
                               "此后只在本文档 `正式→草案` 解冻时 +1")
            self._check_lineage_values(
                doc.path, doc.status,
                doc.meta.get("引入版本") or "",
                doc.meta.get("退出版本") or "",
                doc.meta.get("废弃原因") or "")
            if doc.doc_type == "EVAL":
                self._check_eval_meta(doc)

    def _check_eval_meta(self, doc: DocInfo) -> None:
        """EVAL 文档元信息：对照版本 / 评估日期 / 评估类型 / 后续动作。房规见 type-profiles.md。"""
        cv = (doc.meta.get("对照版本") or "").strip()
        if not cv:
            self.add_issue("WARNING", "EVAL缺对照版本",
                           f"{doc.path}: 基线评估报告 MUST 有元信息 `对照版本`（`vX.Y` 或 tip `vX.Y.Z`）")
        elif not (BASELINE_VER_RE.match(cv) or BASELINE_REVISION_RE.match(cv)):
            self.add_issue("WARNING", "EVAL对照版本格式错误",
                           f"{doc.path}: `对照版本` '{cv[:24]}' 应为 v主.次 或 v主.次.补丁")
        ed = (doc.meta.get("评估日期") or "").strip()
        if not ed:
            self.add_issue("WARNING", "EVAL缺评估日期",
                           f"{doc.path}: MUST 有元信息 `评估日期`（YYYY-MM-DD）")
        elif not DATE_VALUE.match(ed):
            self.add_issue("WARNING", "EVAL评估日期格式错误",
                           f"{doc.path}: `评估日期` '{ed[:24]}' MUST 为 YYYY-MM-DD")
        et = (doc.meta.get("评估类型") or "").strip()
        allowed = {"性能", "关键", "回归", "运维复盘", "算法对照", "验收", "其他"}
        if not et:
            self.add_issue("WARNING", "EVAL缺评估类型",
                           f"{doc.path}: MUST 有元信息 `评估类型`")
        elif et not in allowed:
            self.add_issue("WARNING", "EVAL评估类型非法",
                           f"{doc.path}: `评估类型` '{et[:24]}' 不在 "
                           f"{'/'.join(sorted(allowed))}")
        # `后续动作` SHOULD：有值则必须落在封闭枚举；缺行不报（与 type-profiles 一致）
        fa = (doc.meta.get("后续动作") or "").strip()
        fa_allowed = {"无需", "运维调参", "需改设计", "待观察"}
        if fa and fa not in fa_allowed:
            self.add_issue("WARNING", "EVAL后续动作非法",
                           f"{doc.path}: `后续动作` '{fa[:24]}' 不在 "
                           f"{'/'.join(sorted(fa_allowed))}")

    def check_duplicate_codes(self) -> None:
        """检查重复编码（文档编码与细项编码）"""
        code_count: Dict[str, List[str]] = defaultdict(list)
        for doc in self.docs:
            if doc.doc_code:
                code_count[doc.doc_code].append(doc.path)
        for code, paths in code_count.items():
            if len(paths) > 1:
                self.add_issue("ERROR", "重复文档编码", f"{code} 出现在多个文件: {', '.join(paths)}")

        item_count: Dict[str, List[str]] = defaultdict(list)
        for doc in self.docs:
            for item in doc.items:
                if item.defined:
                    item_count[item.code].append(f"{doc.path}:{item.line}")
        for code, sites in item_count.items():
            if len(sites) > 1:
                self.add_issue("ERROR", "重复细项编码",
                               f"{code} 在多处定义: {', '.join(sorted(set(sites)))}")

    def check_definition_codes(self) -> None:
        """定义位 MUST 使用含当前作用域项目前缀的全量编码。

        简写只允许出现在引用中（见 `check_references`）；作用域根 README 声明
        `project_code` 时，文档编码与细项定义 MUST 带同一前缀。
        """
        prefix = self._scope_project_code()
        if not prefix or "{" in prefix or not re.match(r"^[A-Z][A-Z0-9]{1,4}$", prefix):
            return
        for doc in self.docs:
            if doc.archived or doc.is_index or doc.is_glossary:
                continue
            if doc.doc_code:
                actual = self._code_prefix(doc.doc_code)
                if actual != prefix:
                    tail = doc.doc_code.split("-", 1)[1] if actual else doc.doc_code
                    want = f"{prefix}-{tail}"
                    self.add_issue(
                        "ERROR", "文档编码前缀不符",
                        f"{doc.path}: 文档编码 `{doc.doc_code}` 未使用本作用域前缀 "
                        f"`{prefix}`；MUST 写 `{want}`")
            for item in self._doc_items(doc):
                if not item.defined or item.type_code not in self.type_codes:
                    continue
                actual = self._code_prefix(item.code)
                if actual == prefix:
                    continue
                want = f"{prefix}-{item.type_code}-{item.number:03d}"
                self.add_issue(
                    "ERROR", "定义编码前缀不符",
                    f"{doc.path}:{item.line} 定义编码 `{item.code}` 未使用本作用域前缀 "
                    f"`{prefix}`；定义 MUST 使用全量编码 `{want}`")

    def check_references(self) -> None:
        """引用存在性：正文编码须有定义/登记；同作用域简写与 2–4 位写法按解析键归一。

        解析键见 `coding-system.md` ·《序号位宽》与《正式编码与局部简写》：`CRM-RUL-004`
        的全量码、同一作用域内的简写 `RUL-004`、非补零写法 `RUL-04` 可互相解析。
        简写只在本作用域内唯一时放行（可跨文档）；多候选报歧义，不按文档位置
        自动选择。带其他项目前缀的编码视为他作用域引用，交由系统检查器校验。
        """
        known = self._known_item_codes()
        index = self._code_index()
        for doc in self.docs:
            if doc.archived:
                continue
            historical = self._historical_lines(doc)
            reported: Set[str] = set()
            for lineno, line in enumerate(doc.lines, 1):
                if lineno in historical:
                    continue            # 历史记录不随后续改名 / 废弃回写
                for m in CODE_TOKEN.finditer(line):
                    full, type_code = m.group(1), m.group(2)
                    if type_code not in self.known_types or full in reported:
                        continue
                    if full in known:
                        continue
                    # 项目前缀未启用时可能写成 {项目编码}-FR-001 之类占位，跳过含花括号的片段
                    start = max(0, m.start() - 2)
                    if "{" in line[start:m.end() + 1]:
                        continue
                    prefix = self._code_prefix(full)
                    if prefix:
                        if not self._is_local_code(full):
                            continue        # 他作用域引用由 check_system.py 负责
                        reported.add(full)
                        self.add_issue(
                            "WARNING", "引用悬空",
                            f"{doc.path}:{lineno} 引用了本作用域未定义/未登记的编码 {full}")
                        continue
                    key = self._code_key(full)
                    cands = index.get(key, set()) if key[0] else set()
                    if len(cands) == 1:
                        continue            # 同作用域唯一简写，允许跨文档
                    reported.add(full)
                    if len(cands) > 1:
                        self.add_issue(
                            "ERROR", "简写编码歧义",
                            f"{doc.path}:{lineno} 的简写 {full} 可解析到 "
                            f"{' / '.join(sorted(cands))}，MUST 写全量编码")
                    else:
                        self.add_issue(
                            "WARNING", "引用悬空",
                            f"{doc.path}:{lineno} 引用了未定义/未登记的编码 {full}；"
                            "同一子系统内简写 MUST 能唯一解析，跨子系统引用 MUST 写全量编码")

    def check_pin_table(self) -> None:
        """「本文引用」钉住表：行值与契约位置是否一致。

        房规见 `coding-system.md` ·《本文引用（跨文档钉住，MANDATORY）》。检查
        对象是否存在、类型、所在文档、代际与日期形态、重复行、同文档行，以及
        契约位置（`来源` / `依赖` / 链接类属性）的跨文档引用是否都已进表。
        代际落后是派生状态（不推翻已 `正式` 的本文），不报。带他作用域前缀的
        行不做语义列校验——存在性与归属由 `check_system.py` 负责，本检查器
        不重复实现——但其编码仍计入本表完整性：活跃契约位置引用了跨子系统
        对象却无钉住行时照报缺行。`变更记录` 与已 `废弃` 细项的定义块属历史
        内容，不要求补钉；表内钉住行本身仍按本表校验。细项钉对方细项
        `修订版本号`，整份文档钉对方 `修订版本号`；目标细项修订号不可读时
        跳过比较，不猜测。
        """
        for doc in self.docs:
            if doc.archived:
                continue
            pinned: Dict[str, int] = {}
            pinned_foreign: Set[str] = set()
            historical = self._historical_lines(doc)
            for _idx, header, rows in iter_tables(doc.lines):
                cols = {norm(h): i for i, h in enumerate(header)}
                if not all(h in cols for h in PIN_HEADERS):
                    continue
                for lineno, cells in rows:
                    def cell(name: str) -> str:
                        i = cols[name]
                        return norm(cells[i]) if i < len(cells) else ""
                    code_cell = cell("引用对象")
                    m = CODE_TOKEN.search(code_cell)
                    if not m:
                        continue                # 占位行 / 空表体
                    raw = m.group(1)
                    if not self._is_local_code(raw):
                        pinned_foreign.add(raw)   # 语义列由 check_system.py 校验
                        continue
                    code = self.resolve_code(raw)
                    target = self._code_target_doc(code)
                    where = f"{doc.path}:{lineno} `{raw}`"
                    if target is None:
                        self.add_issue("WARNING", "本文引用对象不存在",
                                       f"{where}: 表内对象无定义位")
                        continue
                    if target is doc:
                        self.add_issue("WARNING", "本文引用含同文档对象",
                                       f"{where}: 同文档链接 MUST NOT 进「本文引用」表")
                    if code in pinned:
                        self.add_issue("WARNING", "本文引用重复行",
                                       f"{where}: 与第 {pinned[code]} 行重复")
                    pinned.setdefault(code, lineno)
                    is_doc = code in self.code_to_doc and code not in self.item_def_doc
                    want_type = "文档" if is_doc else "细项"
                    type_val = cell("类型")
                    if type_val and "{" not in type_val and type_val != want_type:
                        self.add_issue("WARNING", "本文引用类型不符",
                                       f"{where}: `类型` 为 '{type_val}'，应为 `{want_type}`")
                    loc = cell("所在文档")
                    if is_doc:
                        if loc and loc not in ("—", "-", "——") and "{" not in loc:
                            self.add_issue("WARNING", "文档型引用所在文档应为 —",
                                           f"{where}: 整份文档引用的 `所在文档` 填 '—'，"
                                           f"当前为 '{loc[:24]}'")
                    else:
                        want_doc = target.doc_code or Path(target.path).stem
                        if not loc or "{" in loc:
                            self.add_issue("WARNING", "本文引用缺所在文档",
                                           f"{where}: 细项引用 MUST 填定义所在文档 `{want_doc}`")
                        elif self.resolve_code(loc) != want_doc and loc != want_doc:
                            self.add_issue("WARNING", "本文引用所在文档不符",
                                           f"{where}: `所在文档` 为 '{loc[:24]}'，"
                                           f"实际定义于 {want_doc}")
                    gen = cell("钉住代际")
                    if gen and "{" not in gen:
                        if not REV_VALUE.match(gen):
                            self.add_issue("WARNING", "钉住代际非法",
                                           f"{where}: `钉住代际` '{gen[:12]}' MUST 为正整数")
                        else:
                            pinned_rev = self._pin_target_revision(code, target, is_doc)
                            if pinned_rev is not None and int(gen) > pinned_rev:
                                self.add_issue("WARNING", "钉住代际超前",
                                               f"{where}: 钉住代际 {gen} 大于对方当前 "
                                               f"{pinned_rev}")
                    date = cell("钉住日期")
                    if date and "{" not in date and not DATE_VALUE.match(date):
                        self.add_issue("WARNING", "钉住日期格式错误",
                                       f"{where}: `钉住日期` '{date[:12]}' MUST 为 YYYY-MM-DD")

            if doc.is_index:
                continue
            required: Dict[str, str] = {}
            required_foreign: Dict[str, str] = {}
            for item in self._doc_items(doc):
                if not (item.defined and item.path == doc.path):
                    continue
                if item.line in historical:
                    continue            # 废弃细项历史定义块不回写、不补钉
                for name, val, _ln in self._attr_group(doc, item.line - 1):
                    if name not in PIN_ATTRS or not val or "{" in val:
                        continue
                    for raw in self._attr_codes(val):
                        if not self._is_local_code(raw):
                            required_foreign.setdefault(
                                raw, f"`{item.code}` 的 `{name}`")
                            continue
                        code = self.resolve_code(raw)
                        target = self._code_target_doc(code)
                        if target is None or target is doc:
                            continue
                        required.setdefault(code, f"`{item.code}` 的 `{name}`")
            # 正文段（非表格 / 非列表 / 非属性行）里的跨文档标准链接同样进表
            for lineno, line in enumerate(doc.lines, 1):
                if lineno in historical:
                    continue            # 历史正文不要求补钉
                stripped = line.lstrip()
                if (not stripped or stripped[0] in "|#>*+-" or ATTR_LINE_OK.match(line)):
                    continue
                for m in MD_LINK.finditer(line):
                    dest = m.group(1)
                    if dest.startswith("#"):
                        continue            # 同文档链接不进表
                    text = m.group(0).split("](")[0][1:]
                    cm = CODE_TOKEN.search(text)
                    if not cm:
                        continue
                    if not self._is_local_code(cm.group(1)):
                        required_foreign.setdefault(
                            cm.group(1), f"第 {lineno} 行正文链接")
                        continue
                    code = self.resolve_code(cm.group(1))
                    target = self._code_target_doc(code)
                    if target is None or target is doc:
                        continue
                    required.setdefault(code, f"第 {lineno} 行正文链接")
            for code, source in sorted(required.items()):
                if code not in pinned:
                    self.add_issue("WARNING", "缺本文引用钉住行",
                                   f"{doc.path}: {source} 指向他文档 {code}，"
                                   "但「本文引用」表无对应钉住行")
            for code, source in sorted(required_foreign.items()):
                if code not in pinned_foreign:
                    self.add_issue("WARNING", "缺本文引用钉住行",
                                   f"{doc.path}: {source} 指向跨子系统对象 {code}，"
                                   "但「本文引用」表无对应钉住行")

    def check_item_status(self) -> None:
        """细项状态、追溯状态取值，第二套枚举迁移提示，以及清单/索引列名合规。"""
        for doc in self.docs:
            reported_plan = False
            for _idx, header, rows in iter_tables(doc.lines):
                plan_col = col_index(header, "规划状态")
                if plan_col is not None:
                    if not reported_plan:
                        reported_plan = True
                        self.add_issue("WARNING", "存在第二套状态枚举",
                                       f"{doc.path}: 表头 {header} 含 `规划状态`；PLN 只用标准四态"
                                       " `细项状态` 表达生命周期，是否已展开改用记录型字段"
                                       " `落实情况` / `落实记录` 承载")
                    for _r, cells in rows:
                        if plan_col < len(cells):
                            v = norm(cells[plan_col])
                            if v in LEGACY_PLAN_MAP:
                                self.legacy_hits.add(
                                    (doc.path,
                                     f"规划状态 {v} → {LEGACY_PLAN_MAP[v]}"
                                     f" + 落实情况 {'已落实' if v == '已落实' else '未落实'}"))
                    continue
                status_col = col_index(header, "状态")
                code_col = col_index(header, "编码")
                if status_col is None or code_col is None:
                    continue
                if col_index(header, "细项状态") is not None:
                    continue
                # 仅当该列承载的确实是细项状态枚举时才要求改名：
                # 文档索引表的 `状态` 指文档状态、追溯矩阵的 `追溯状态`，均合规
                carries_item_code = False
                values: Set[str] = set()
                for _r, cells in rows:
                    row_code = ""
                    if code_col < len(cells):
                        row_code, t, _n = self._split_code(cells[code_col])
                        if t and t not in DOC_CODE_PREFIXES:
                            carries_item_code = True
                    if status_col < len(cells):
                        # 行内状态描述的是 `row_code`，不是当前文件
                        v = self._norm_status(cells[status_col], doc,
                                              self._status_ctx(row_code, doc))
                        if v:
                            values.add(v)
                if carries_item_code and values and values <= set(ITEM_STATUSES):
                    self.add_issue("WARNING", "索引/清单列名不规范",
                                   f"{doc.path}: 表头 {header} 承载细项状态的列应为 `细项状态`"
                                   "（`状态` 专用于文档元信息）")
            for item in doc.items:
                if item.item_status and item.item_status not in ITEM_STATUSES:
                    self.add_issue("WARNING", "细项状态值无效",
                                   f"{doc.path}: {item.code} 的 `细项状态` '{item.item_status}' "
                                   f"应为 {'/'.join(ITEM_STATUSES)}")
                elif item.listed and not item.item_status:
                    self.add_issue("INFO", "细项状态待确认",
                                   f"{doc.path}: {item.code} 未填 `细项状态`，按 `变更记录` 判定"
                                   "（有定稿条目 → `草案`，从未定稿 → `初稿`，无法判定 → `草案`）")
                if item.def_status and item.item_status and item.def_status != item.item_status:
                    self.add_issue("WARNING", "定义位与清单状态不一致",
                                   f"{doc.path}:{item.line} {item.code} 定义块 `**细项状态**` 为 "
                                   f"'{item.def_status}'，清单/索引列为 '{item.item_status}'")

            for _idx, header, rows in iter_tables(doc.lines):
                trace_col = col_index(header, TRACE_COLUMN, LEGACY_TRACE_COLUMN)
                if trace_col is None:
                    continue
                if norm(header[trace_col]) == LEGACY_TRACE_COLUMN:
                    self.add_issue("WARNING", "追溯列名待迁移",
                                   f"{doc.path}: `{LEGACY_TRACE_COLUMN}` 应改为 `{TRACE_COLUMN}`，"
                                   "取值 未追溯/已追溯/不适用（L6 只记追溯覆盖关系，"
                                   "**不记测试执行结果**）")
                for _r, cells in rows:
                    if trace_col >= len(cells):
                        continue
                    raw = norm(cells[trace_col])
                    if not raw or "{" in raw or "/" in raw:
                        continue
                    if raw in LEGACY_TRACE_MAP:
                        mapped = LEGACY_TRACE_MAP[raw]
                        self.legacy_hits.add(
                            (doc.path,
                             f"{raw} → {mapped or '（无对应值：执行结果改记于测试管理系统；已有验证链接者应记 `已追溯`）'}"))
                        continue
                    if raw not in TRACE_STATUSES:
                        self.add_issue("WARNING", "追溯状态值无效",
                                       f"{doc.path}: `{header[trace_col]}` '{raw}' "
                                       f"应为 {'/'.join(TRACE_STATUSES)}")

    def check_legacy_statuses(self) -> None:
        """旧状态值迁移提示（INFO，不阻断）：命中兼容层即提示改写为标准四态。"""
        by_path: Dict[str, Set[str]] = defaultdict(set)
        for path, hit in self.legacy_hits:
            by_path[path].add(hit)
        for path, hits in sorted(by_path.items()):
            self.add_issue("INFO", "状态值待迁移",
                           f"{path}: 使用了旧状态值 {'；'.join(sorted(hits))}；"
                           f"标准四态为 {'/'.join(DOC_STATUSES)}"
                           "（映射表见 references/status-definitions.md · 存量文档迁移）")

    def check_registration_consistency(self) -> None:
        """正文定义、本文档清单、全局索引三方的编码与状态一致。"""
        for doc in self.docs:
            if doc.is_index:
                continue
            for item in self._doc_items(doc):
                if item.defined and not item.listed:
                    self.add_issue("WARNING", "细项未登记入清单",
                                   f"{doc.path}:{item.line} {item.code} 在正文定义，但未出现在"
                                   "带 `细项状态` 列的清单/索引表中")
                elif item.listed and not item.defined:
                    self.add_issue("INFO", "清单条目缺正文定义",
                                   f"{doc.path}:{item.line} {item.code} 已登记但未在本文找到定义位")

        by_code = self._all_codes()
        for code, entries in sorted(by_code.items()):
            statuses = {i.item_status for i in entries if i.item_status}
            if len(statuses) > 1:
                sites = ", ".join(f"{i.path}:{i.line}={i.item_status}" for i in entries)
                self.add_issue("WARNING", "同一编码状态不一致",
                               f"{code}: 正文/清单/索引取值不一 ({sites})")

        index_by_scope: Dict[str, Set[str]] = defaultdict(set)
        for doc in self.docs:
            if doc.is_index:
                index_by_scope[self._scope_of(doc.path)] |= {i.code for i in doc.items if i.listed}
        for doc in self.docs:
            if doc.is_index:
                continue
            registered = index_by_scope.get(self._scope_of(doc.path))
            if registered is None:
                continue
            for item in self._doc_items(doc):
                if item.defined and item.type_code in self.type_codes and item.code not in registered:
                    self.add_issue("WARNING", "细项未登记入全局索引",
                                   f"{doc.path}:{item.line} {item.code} 未出现在作用域 README 的"
                                   "全局编码索引中")

    def check_index_order_and_gaps(self) -> None:
        """编码升序与缺口：清单/索引表内同序列必须升序；已分配序列不得有缺口。

        缺口是 **ERROR**：编号一经分配即永久占用，作废项原地保留、仍占编号，因此
        不存在「合法缺口」（房规见 references/object-model.md ·《锁定矩阵》）。
        """
        for doc in self.docs:
            for section, entries in doc.code_sections:
                by_series: Dict[str, List[Tuple[int, int, str]]] = defaultdict(list)
                for lineno, code, num in entries:
                    if not CODE_TOKEN.match(code):
                        continue
                    by_series[_series_of(code)].append((lineno, num, code))
                for series, rows in sorted(by_series.items()):
                    nums = [r[1] for r in rows]
                    if any(b < a for a, b in zip(nums, nums[1:])):
                        detail = ", ".join(c for _, _, c in rows)
                        self.add_issue("WARNING", "编码未按升序排列",
                                       f"{doc.path}（{section}）: {series} 序列乱序 -> {detail}")
                    dup = sorted({c for _, _, c in rows if [c2 for _, _, c2 in rows].count(c) > 1})
                    if dup:
                        self.add_issue("WARNING", "清单内重复编码",
                                       f"{doc.path}（{section}）: {', '.join(dup)}")

        scope_series: Dict[str, Dict[str, Set[int]]] = defaultdict(lambda: defaultdict(set))
        series_type: Dict[str, str] = {}
        for doc in self.docs:
            scope = self._scope_of(doc.path)
            for item in doc.items:
                series = _series_of(item.code)
                scope_series[scope][series].add(item.number)
                series_type[series] = item.type_code
        for scope, by_series in sorted(scope_series.items()):
            for series, filled in sorted(by_series.items()):
                if not filled:
                    continue
                # 文档编码（L0-L6 / ADR / EVAL / REF）不参与细项编号连续性判定；判定用真实
                # 类型码而非序列键——带项目前缀时序列键形如 `ERP-L2`，不在该集合内
                if series_type.get(series, series) in DOC_CODE_PREFIXES:
                    continue
                upper = max(filled)
                missing = [n for n in range(1, upper + 1) if n not in filled]
                if missing:
                    shown = ", ".join(f"{series}-{n:03d}" for n in missing[:12])
                    self.add_issue("ERROR", "编码序列存在缺口",
                                   f"{scope or '.'}: {series} 缺少 {shown}；编号一经分配即永久"
                                   "占用、作废项原地保留仍占编号，因此不存在合法缺口——"
                                   "MUST 补齐索引条目或废弃记录（存量库的补法见 "
                                   "status-definitions.md ·《存量文档迁移》），"
                                   "MUST NOT 让后续分配跳过")

    def _scope_of(self, path: str) -> str:
        """单一作用域：本检查器一次只校验一个 scope，所有文档同属根（`""`）。"""
        return ""

    def check_counters(self) -> None:
        """README 编码计数器恒等式：`下一可用编号` MUST = 已用最大编号 + 1。

        两端都是 **ERROR**：计数器落后会让新项撞上已分配编号（编号永不复用），超前则
        意味着序列有缺口，而缺口不存在合法形态（房规见 references/object-model.md
        ·《锁定矩阵》）。已用编号按序列键（含项目前缀）归集，与计数器表的
        `类型码` 列（不含前缀）做后缀匹配。
        """
        for doc in self.docs:
            for _idx, header, rows in iter_tables(doc.lines):
                type_col = col_index(header, "类型码")
                next_col = col_index(header, "下一可用编号")
                if type_col is None or next_col is None:
                    continue
                scope = self._scope_of(doc.path)
                max_used: Dict[str, int] = defaultdict(int)
                for other in self.docs:
                    if self._scope_of(other.path) != scope:
                        continue
                    for item in other.items:
                        if item.type_code in self.type_codes:
                            series = _series_of(item.code)
                            max_used[series] = max(max_used[series], item.number)
                for _row_idx, cells in rows:
                    if max(type_col, next_col) >= len(cells):
                        continue
                    type_code = norm(cells[type_col])
                    raw = norm(cells[next_col])
                    if type_code not in self.type_codes:
                        continue
                    if "{" in raw or not raw.isdigit():
                        self.add_issue("INFO", "计数器未填写",
                                       f"{doc.path}: {type_code} 的 `下一可用编号` 为 '{raw}'")
                        continue
                    matched = sorted(s for s in max_used
                                     if s == type_code or s.endswith("-" + type_code))
                    if len(matched) > 1:
                        self.add_issue("ERROR", "同一类型码混用项目前缀",
                                       f"{doc.path}: {type_code} 在本作用域内同时出现 "
                                       f"{', '.join(matched)}，计数器无法确定指向哪条序列；"
                                       "同一作用域同一类型码 MUST 只用一种前缀形态")
                        continue
                    counter = int(raw)
                    top = max_used.get(matched[0], 0) if matched else 0
                    if counter <= top:
                        self.add_issue("ERROR", "计数器落后于实际编号",
                                       f"{doc.path}: {type_code} 下一可用编号 {raw} <= 已用最大编号 {top:03d}；"
                                       "编号永不复用，按此计数器分配会撞上已占用编号")
                    elif counter > top + 1:
                        self.add_issue("ERROR", "计数器提示存在缺口",
                                       f"{doc.path}: {type_code} 下一可用编号 {raw} > 已用最大编号 {top:03d} + 1；"
                                       "作废项原地保留仍占编号，恒等式 MUST 成立；存量库的缺口"
                                       "补法见 status-definitions.md ·《存量文档迁移》，"
                                       "MUST NOT 调低计数器去迁就缺口")

    def _changelog_start(self, doc: DocInfo) -> Optional[int]:
        """定位 `变更记录` 小节标题行下标，无则返回 None。

        取**最后一个**匹配标题：同一文档可能出现多个含「变更记录」字样的标题
        （如正文散文引用），真正的小节在后。
        """
        heading_at = {i: norm(m.group(1)) for i, line in enumerate(doc.lines)
                      if (m := re.match(r"^\s{0,3}#{1,6}\s+(.*)$", line))}
        start = None
        for i in range(len(doc.lines)):
            text = heading_at.get(i, "")
            if text and any(k in text for k in CHANGELOG_HEADINGS):
                start = i
        return start

    def _changelog_rows(self, doc: DocInfo) -> List[Tuple[str, str, str]]:
        """取变更记录表，返回 [(修订号, 变更说明, 日期)]，按文件中的顺序（应为倒序）。"""
        start = self._changelog_start(doc)
        if start is None:
            return []
        for idx, header, rows in iter_tables(doc.lines):
            if idx <= start:
                continue
            ver_col = col_index(header, "修订版本号")
            if ver_col is None:
                ver_col = col_index(header, "版本")
            desc_col = col_index(header, "变更说明", "说明", "内容")
            date_col = col_index(header, "日期", "变更日期", "时间")
            if ver_col is None:
                return []
            out: List[Tuple[str, str, str]] = []
            for _r, cells in rows:
                ver = norm(cells[ver_col]) if ver_col < len(cells) else ""
                desc = norm(cells[desc_col]) if desc_col is not None and desc_col < len(cells) else ""
                date = norm(cells[date_col]) if date_col is not None and date_col < len(cells) else ""
                if ver:
                    out.append((ver, desc, date))
            return out
        return []

    def _changelog_latest_date(self, doc: DocInfo) -> str:
        """取 `变更记录` 表的最新日期（`YYYY-MM-DD`），无则返回空串。

        扫全部日期单元格取**最大值**而不取首行：表 MUST 倒序，但存量文档存在
        乱序与日期缺失，取最大值对两种情形都稳。供「`最后修订日期` MUST NOT 晚于
        本文档 `变更记录` 最新日期」不变式使用（房规见
        `references/status-definitions.md` ·《细项修订版本号》）。

        按文档缓存：本方法由治理段校验逐细项调用，而结果是文档级不变量。
        """
        if doc.path in self.chg_date_cache:
            return self.chg_date_cache[doc.path]
        latest = self._scan_changelog_latest_date(doc)
        self.chg_date_cache[doc.path] = latest
        return latest

    def _scan_changelog_latest_date(self, doc: DocInfo) -> str:
        start = self._changelog_start(doc)
        if start is None:
            return ""
        for idx, header, rows in iter_tables(doc.lines):
            if idx <= start:
                continue
            date_col = col_index(header, "日期", "变更日期", "时间")
            if date_col is None:
                return ""
            dates = []
            for _r, cells in rows:
                if date_col < len(cells):
                    m = DATE_IN_TEXT.search(norm(cells[date_col]))
                    if m:
                        dates.append(m.group(0))
            return max(dates) if dates else ""
        return ""

    def _is_legacy_multi_app(self) -> bool:
        """9.x 多应用结构（应用注册表 / `app_key` / `doc_mode`）需先迁移。"""
        readme = self.ued_path / "README.md"
        if not readme.is_file():
            return False
        try:
            text = readme.read_text(encoding="utf-8")
        except OSError:
            return False
        for _idx, header, _rows in iter_tables(text.splitlines()):
            if "app_key" in [norm(h) for h in header]:
                return True
        return bool(re.search(r"^#{1,6}\s*应用注册表", text, re.M)
                    or re.search(r"^\s*\|\s*doc_mode\s*\|", text, re.M))

    def _is_system_root(self) -> bool:
        """`ued/README.md` 含子系统注册表 → 系统根，应交给 system-design-doc。"""
        readme = self.ued_path / "README.md"
        if not readme.is_file():
            return False
        try:
            text = readme.read_text(encoding="utf-8")
        except OSError:
            return False
        for _idx, header, _rows in iter_tables(text.splitlines()):
            heads = [norm(h) for h in header]
            if "subsystem_key" in heads and any(
                    h in heads for h in ("目录", "directory", "dir")):
                return True
        return False

    DOC_LANG_VALUES = ("中文", "English")

    def check_readme_product_version(self) -> None:
        """作用域根 README 应有 `产品版本`（`vX.Y`）；缺字段 WARNING 不阻断。

        可选 `文档语言`：缺省中文；有值则须为封闭取值（见 runtime-config.md）。
        """
        for doc in self.docs:
            if not doc.is_index:
                continue
            if Path(doc.path).resolve().parent != self.ued_path.resolve():
                continue
            if not (doc.meta.get("project_name")
                    or doc.meta.get("project_code")
                    or doc.meta.get("产品版本")):
                continue
            pv = doc.meta.get("产品版本") or ""
            if not pv:
                self.add_issue("WARNING", "缺产品版本",
                               f"{doc.path}: 作用域 README 项目元信息缺 `产品版本`；"
                               "初值 `v1.0`，仅升产品版本时改")
            elif not VERSION_RE.match(pv):
                self.add_issue("WARNING", "产品版本格式错误",
                               f"{doc.path}: `产品版本` '{pv}' 应为 v主.次（如 v1.0）")
            lang = (doc.meta.get("文档语言") or "").strip()
            if lang and lang not in self.DOC_LANG_VALUES:
                self.add_issue(
                    "WARNING", "文档语言取值非法",
                    f"{doc.path}: `文档语言` '{lang}' 须为 "
                    f"{' / '.join(self.DOC_LANG_VALUES)}；缺省或留空视为中文")
            if "## 应用修订号" not in (doc.content or ""):
                self.add_issue("INFO", "缺应用修订号说明",
                               f"{doc.path}: 作用域 README 宜含 `## 应用修订号` 固定说明"
                               "（应用版本号第四段由应用定义；见 product-version.md）")
            if not self._has_design_doc_footer(doc.content or ""):
                self.add_issue(
                    "INFO", "缺 design-doc 页脚",
                    f"{doc.path}: 作用域 README 正文末宜有低调页脚"
                    "（`---` + `<sub>按 <a href=\"https://github.com/reddishz/designdoc\">"
                    "design-doc</a> 规范维护 · 版本见「design-doc版本目标」</sub>`；"
                    "见 assets/templates/readme-template.md）")

    @staticmethod
    def _has_design_doc_footer(body: str) -> bool:
        """正文末是否有模板页脚：尾部 `---` + 含仓库链接与「版本见「design-doc版本目标」」的 `<sub>`。"""
        lines = [ln.rstrip() for ln in (body or "").splitlines()]
        while lines and not lines[-1].strip():
            lines.pop()
        if not lines:
            return False
        tail = "\n".join(lines[-8:])
        return (
            "github.com/reddishz/designdoc" in tail
            and "<sub>" in tail
            and "版本见「design-doc版本目标」" in tail
            and any(ln.strip() == "---" for ln in lines[-8:])
        )

    @staticmethod
    def _spec_tracked(doc: "DocInfo") -> bool:
        """参与规范迁移进度的文档：归档、索引、术语表与无文档编码类别者不计。"""
        return not (doc.archived or doc.is_index or doc.is_glossary
                    or not doc.status_category)

    def _spec_lagging_docs(self, docs: Iterable["DocInfo"], target: str) -> List[str]:
        """`design-doc版本` 缺失或低于 target 的文档路径（供立新基线时提示，不阻断）。"""
        want = spec_version_key(target)
        lag: List[str] = []
        for doc in docs:
            if not self._spec_tracked(doc):
                continue
            have = spec_version_key((doc.meta.get("design-doc版本") or "").strip())
            if not have or have < want:
                lag.append(doc.path)
        return lag

    def _notice_spec_lag(self, docs: Iterable["DocInfo"], readme_path: Path) -> None:
        """立新基线时：有文档尚未完成规范迁移则提示，不阻止建基线。

        `design_doc_version` 只记录创建时所用 design-doc 版本，不证明成员文档均已迁移；迁移进度
        由各文档 `design-doc版本` 与 README `design-doc版本目标` 表达（见 references/spec-upgrade.md）。
        """
        installed = installed_spec_version()
        if not installed:
            return
        target = installed
        rdoc = next((d for d in self.docs
                     if Path(d.path).resolve() == Path(readme_path).resolve()), None)
        if rdoc is not None:
            raw = (rdoc.meta.get("design-doc版本目标") or "").strip()
            if SPEC_VERSION_RE.match(raw):
                target = raw
        lag = self._spec_lagging_docs(docs, target)
        if lag:
            print(f"INFO: 当前作用域有 {len(lag)} 篇文档尚未完成规范迁移"
                  f"（`design-doc版本` 缺失或低于 {target}）。本次基线仍可正常创建；"
                  "`design_doc_version` 仅记录创建时使用的 design-doc 版本。")

    def _agents_md_candidates(self) -> List[Path]:
        """项目根 AGENTS.md 的候选目录：按位置推定的项目根，加仓库根（含 `.git` / `.svn`
        的最近祖先）。单系统 `ued/` 的父目录；子系统 `ued/{subsystem}/` 取 `ued/` 的父目录。"""
        scope = self.ued_path.resolve()
        parent = scope.parent
        cands = [parent.parent if parent.name == "ued" else parent]
        for p in [scope, *scope.parents]:
            if (p / ".git").exists() or (p / ".svn").exists():
                if p not in cands:
                    cands.append(p)
                break
        return cands

    def check_agents_block(self) -> None:
        """项目根 AGENTS.md 托管块、旧式章节与 design-doc 常驻规则。

        规则本体见 references/project-agents-guide.md。无 `ued/` 时仍执行（接入前即需检查）。
        托管块：缺文件 / 缺块 / 不完整 / 块号落后或超前 / 块号相同但正文与已装块不一致。
        旧式章节：块外残留未带标记的「设计文档优先」章节，须替换为托管块。
        常驻规则（仅 `--host cursor` 启用）：项目 `.cursor/rules/design-doc-bootstrap.mdc` 缺失。
        检查器只能证明机械一致；是否被 Agent 遵循只能靠对话冒烟验证。
        """
        installed, installed_body = installed_agents_block()
        if not installed:
            return
        cands = self._agents_md_candidates()
        files = [c / "AGENTS.md" for c in cands if (c / "AGENTS.md").is_file()]
        if not files:
            self.add_issue("WARNING", "项目缺 AGENTS.md",
                           f"{cands[0] / 'AGENTS.md'}: 项目根没有 AGENTS.md，约束没有常驻入口；"
                           "按 references/project-agents-guide.md 写入 design-doc 托管块"
                           "（写入前须用户确认）")
            self._check_agent_rule(cands[0])
            return
        chosen = None
        text = ""
        for f in files:
            try:
                t = f.read_text(encoding="utf-8")
            except OSError:
                continue
            if AGENTS_BEGIN_RE.search(t):
                chosen, text = f, t
                break
        if chosen is None:
            self.add_issue("WARNING", "AGENTS.md 缺设计优先托管块",
                           f"{files[0]}: 有 AGENTS.md 但没有 design-doc 托管块；"
                           "按 references/project-agents-guide.md 追加整块，不改块外内容")
            try:
                legacy_text = files[0].read_text(encoding="utf-8")
            except OSError:
                legacy_text = ""
            self._check_legacy_section(files[0], text=legacy_text)
            self._check_agent_rule(files[0].parent)
            return
        with_block = []
        for f in files:
            try:
                if AGENTS_BEGIN_RE.search(f.read_text(encoding="utf-8")):
                    with_block.append(f)
            except OSError:
                continue
        if len(with_block) > 1:
            self.add_issue("WARNING", "存在多个带托管块的 AGENTS.md",
                           f"{', '.join(str(f) for f in with_block)}: 多个候选项目根都含 design-doc 托管块；"
                           "检查器采用最近设计目录的上级，请确认唯一的项目根入口，删除或改名其余块")
        self._check_agent_block_in(chosen, text, installed, installed_body)
        self._check_legacy_section(chosen, text=text)
        self._check_agent_rule(chosen.parent)

    def _check_agent_block_in(self, chosen: Path, text: str,
                              installed: int, installed_body: str) -> None:
        begins = AGENTS_BEGIN_RE.findall(text)
        ends = AGENTS_END_RE.findall(text)
        if len(begins) != 1 or len(ends) != 1 or (
                AGENTS_BEGIN_RE.search(text).start() > AGENTS_END_RE.search(text).start()):
            self.add_issue("WARNING", "AGENTS.md 托管块不完整",
                           f"{chosen}: design-doc 托管块的起止标记须各一个且起在止前；"
                           "按 references/project-agents-guide.md 整块重写")
            return
        rev, body = _agents_block_body(text)
        n_rules = len(AGENTS_RULE_ITEM.findall(body or ""))
        if n_rules > AGENTS_RULE_MAX:
            self.add_issue("WARNING", "AGENTS.md 托管块规则过多",
                           f"{chosen}: 托管块含 {n_rules} 条规则，上限 {AGENTS_RULE_MAX} 条；"
                           "常驻入口只表达约束，具体步骤、字段与审批规则留给 Skill 与 workflow，"
                           "按 references/project-agents-guide.md 精简后整块替换")
        if rev is None:
            self.add_issue("WARNING", "AGENTS.md 托管块不完整",
                           f"{chosen}: 起标记缺 `block=N`（N 为整数）；"
                           "按 references/project-agents-guide.md 整块重写")
            return
        if rev > installed:
            self.add_issue("ERROR", "AGENTS.md 托管块超前",
                           f"{chosen}: 块修订号 {rev} 高于已装技能 {installed}；"
                           "技能回退或版本不一致，MUST 恢复对应版本的技能包后再校验")
        elif rev < installed:
            self.add_issue("WARNING", "AGENTS.md 托管块落后",
                           f"{chosen}: 块修订号 {rev} 低于已装技能 {installed}；"
                           "按 references/project-agents-guide.md 整块更新（须用户确认），"
                           "块外内容不动")
        elif body != installed_body:
            self.add_issue("WARNING", "AGENTS.md 托管块正文不一致",
                           f"{chosen}: 块号同为 {rev}，但正文与已装块源不同（被手改，或技能块内容变了"
                           "却未递增块号）；按 references/project-agents-guide.md 整块替换为已装版本"
                           "（须用户确认）。个性化内容请写在块外")

    def _check_legacy_section(self, chosen: Path, text: str) -> None:
        """块外残留旧式「设计文档优先」章节（上一版指南生成，无标记）：与托管块规则并存会冲突。"""
        b = AGENTS_BEGIN_RE.search(text)
        e = AGENTS_END_RE.search(text, b.end()) if b else None
        outside = text if not b or not e else text[:b.start()] + text[e.end():]
        if AGENTS_LEGACY_HEAD.search(outside):
            self.add_issue("WARNING", "AGENTS.md 含旧式设计优先章节",
                           f"{chosen}: 块外有未带标记的「设计文档优先」章节（旧版生成）；与托管块"
                           "并存会出现两套规则。按 references/project-agents-guide.md 删除该章节，"
                           "并以托管块替代（须用户确认）")

    def _check_agent_rule(self, project_root: Path) -> None:
        """Cursor 宿主适配：项目级常驻规则 `.cursor/rules/design-doc-bootstrap.mdc`。

        仅当 `--host cursor` 启用时检查；其他宿主的常驻入口见 project-agents-guide.md「宿主适配」。
        解析 frontmatter（首行 `---`，到下一个 `---` 为止）：`alwaysApply` MUST 为布尔 `true`；
        正文 MUST 指向根 `AGENTS.md` 与「编码前设计 Gate」。注释与正文中的同名字符串不算。
        """
        if "cursor" not in self.hosts:
            return
        rule = project_root / AGENTS_RULE_REL
        if not rule.is_file():
            self.add_issue("WARNING", "缺 design-doc 常驻规则",
                           f"{rule}: 没有 always-apply 常驻规则，改功能前的 Gate 不会每次会话被提醒；"
                           "按 references/project-agents-guide.md 写入（写入前须用户确认）")
            return
        try:
            t = rule.read_text(encoding="utf-8")
        except OSError:
            return
        problem = _mdc_rule_problem(t)
        if problem:
            self.add_issue("WARNING", "缺 design-doc 常驻规则",
                           f"{rule}: {problem}；按 references/project-agents-guide.md 重写")

    def check_spec_versions(self) -> None:
        """design-doc 版本（逐篇迁移记录）：作用域 README `design-doc版本目标` 与各文档 `design-doc版本`。

        规则本体见 references/spec-upgrade.md。文档 `design-doc版本` 只在该篇完成迁移（或
        核对确认无需迁移）后由作者更新，检查器据此列出待迁移清单，不以版本号大小
        机械判定某篇是否需要改动。README 未声明目标或未装规范不可读时跳过待迁移判定。
        旧字段名 `规范版本目标` / `规范版本` → ERROR（只认新名）。
        """
        installed = installed_spec_version()
        legacy_target_paths: Set[str] = set()
        legacy_doc_paths: Set[str] = set()
        for doc in self.docs:
            if doc.archived:
                continue
            if "规范版本目标" in doc.meta:
                legacy_target_paths.add(doc.path)
                self.add_issue(
                    "ERROR", "字段名待迁移",
                    f"{doc.path}: 元信息仍用 `规范版本目标`，须改为 `design-doc版本目标` "
                    "（见 references/spec-upgrade.md · 10.46；改字段名，勿另起一行）")
            if "system-design-doc版本目标" in doc.meta:
                self.add_issue(
                    "ERROR", "字段名待迁移",
                    f"{doc.path}: 作用域 README 误用 `system-design-doc版本目标`；"
                    "本层须为 `design-doc版本目标`（勿对含 `design-doc版本` 子串做全局替换）")
            if self._spec_tracked(doc) and "规范版本" in doc.meta:
                legacy_doc_paths.add(doc.path)
                self.add_issue(
                    "ERROR", "字段名待迁移",
                    f"{doc.path}: 元信息仍用 `规范版本`，须改为 `design-doc版本` "
                    "（见 references/spec-upgrade.md · 10.46；改字段名，勿另起一行）")
            if self._spec_tracked(doc) and "system-design-doc版本" in doc.meta:
                self.add_issue(
                    "ERROR", "字段名待迁移",
                    f"{doc.path}: 误用 `system-design-doc版本`；本作用域须为 `design-doc版本` "
                    "（禁止 `design-doc版本`→`system-design-doc版本` 全局替换，会变成 "
                    "system-system-…）")
            if self._spec_tracked(doc) and any(
                    k.startswith("system-system-design-doc") for k in doc.meta):
                self.add_issue(
                    "ERROR", "字段名待迁移",
                    f"{doc.path}: 元信息出现 `system-system-design-doc…` 双前缀，"
                    "改回 `design-doc版本`（见 references/spec-upgrade.md · 10.46）")
        if not installed:
            return
        target = ""
        for doc in self.docs:
            if not doc.is_index:
                continue
            if Path(doc.path).resolve().parent != self.ued_path.resolve():
                continue
            if not (doc.meta.get("project_name")
                    or doc.meta.get("project_code")
                    or doc.meta.get("产品版本")):
                continue
            raw = (doc.meta.get("design-doc版本目标") or "").strip()
            if not raw:
                if doc.path in legacy_target_paths:
                    continue  # 已报字段名待迁移，勿再催补新行
                self.add_issue("WARNING", "缺design-doc版本目标",
                               f"{doc.path}: 作用域 README 项目元信息缺 `design-doc版本目标`；"
                               f"填当前已装 design-doc 版本 {installed}（升级规范后人工确认再改）")
            elif not SPEC_VERSION_RE.match(raw):
                self.add_issue("WARNING", "design-doc版本目标格式错误",
                               f"{doc.path}: `design-doc版本目标` '{raw}' 应为主.次（如 {installed}）")
            else:
                target = raw
                if raw != installed:
                    self.add_issue("WARNING", "design-doc版本目标与已装规范不一致",
                                   f"{doc.path}: `design-doc版本目标` 为 {raw}，已装规范为 "
                                   f"{installed}；升级后确认影响表并更新目标，或恢复对应技能包")

        for doc in self.docs:
            # 归档文档是历史记录：保留原design-doc版本，不参与迁移进度
            if not self._spec_tracked(doc):
                continue
            sv = (doc.meta.get("design-doc版本") or "").strip()
            if not sv:
                if doc.path in legacy_doc_paths:
                    continue  # 已报字段名待迁移，勿再催补新行
                self.add_issue("WARNING", "文档缺design-doc版本",
                               f"{doc.path}: 元信息缺 `design-doc版本`；填本篇已对齐的 design-doc 版本"
                               f"（当前已装 {installed}），迁移或核对后更新，不随规范升级批量改")
                continue
            key = spec_version_key(sv)
            if not key:
                self.add_issue("WARNING", "design-doc版本格式错误",
                               f"{doc.path}: `design-doc版本` '{sv}' 应为主.次（如 {installed}）")
                continue
            if spec_version_key(installed) < key:
                self.add_issue("ERROR", "文档design-doc版本超前",
                               f"{doc.path}: `design-doc版本` {sv} 高于已装规范 {installed}；"
                               "技能回退或版本不一致，MUST 恢复对应版本的技能包后再校验")
            elif target and key < spec_version_key(target):
                self.add_issue("WARNING", "文档待迁移规范",
                               f"{doc.path}: `design-doc版本` {sv} 低于作用域目标 {target}；"
                               "按 references/spec-upgrade.md 判定性质：格式 / 补记按「规范迁移」"
                               "维护批次处理；改变设计语义的转实质变更；核对无需改动的仅更新"
                               "本字段（不递增修订号）")

    def _scope_dirs_with_product(self) -> List[Tuple[Path, str, str]]:
        """单一作用域：返回根 README 的 (作用域目录, 产品版本, README 路径)。"""
        readme = self.ued_path / "README.md"
        if not readme.is_file():
            return []
        doc = next((d for d in self.docs
                    if Path(d.path).resolve() == readme.resolve()), None)
        if doc is None or not doc.is_index:
            return []
        pv = (doc.meta.get("产品版本") or "").strip()
        if not pv or not VERSION_RE.match(pv):
            return []
        return [(self.ued_path.resolve(), pv, doc.path)]

    def check_product_baselines(self) -> None:
        """校验 `baselines/vX.Y.yaml`：形态、增量可重算；当前版对照活正式集。"""
        if yaml is None:
            for scope, pv, rpath in self._scope_dirs_with_product():
                if find_baseline_dir(scope).is_dir():
                    self.add_issue("WARNING", "缺 PyYAML",
                                   f"{rpath}: 无法校验产品基线（需要 PyYAML）")
                    return
            return

        formal = {it["code"]: it for it in collect_formal_items(self.docs)}
        formal_status: Dict[str, str] = {}
        formal_type: Dict[str, str] = {}
        for doc in self.docs:
            for item in doc.items:
                if item.defined:
                    formal_status[item.code] = item.item_status or item.def_status
                    formal_type[item.code] = item.type_code or ""

        # README 指针指向的当前基线才对照活状态；历史快照只检形态与增量
        checked_files: Set[Path] = set()
        for scope, pv, rpath in self._scope_dirs_with_product():
            bpath = find_baseline_dir(scope) / f"{pv}.yaml"
            if not bpath.is_file():
                self.add_issue("WARNING", "缺产品基线快照",
                               f"{rpath}: `产品版本` 为 {pv}，但缺少 "
                               f"`baselines/{pv}.yaml`；用 --bump-product 生成")
                continue
            self._validate_baseline_file(
                bpath, formal, formal_status, formal_type, live_check=True)
            checked_files.add(bpath.resolve())

        for scope, _pv, _rpath in self._scope_dirs_with_product():
            for bpath in list_baseline_files(scope):
                if bpath.resolve() in checked_files:
                    continue
                self._validate_baseline_file(
                    bpath, formal, formal_status, formal_type, live_check=False)
                checked_files.add(bpath.resolve())

        # 无 README 产品版本指针的 baselines/（如夹具）：按当前版严格对照
        bdir = find_baseline_dir(self.ued_path)
        if bdir.is_dir():
            for bpath in sorted(bdir.glob("v*.yaml")):
                if not BASELINE_VER_RE.match(bpath.stem):
                    continue
                if bpath.resolve() in checked_files:
                    continue
                self._validate_baseline_file(
                    bpath, formal, formal_status, formal_type, live_check=True)

    def _check_baseline_spec_version(self, rel: str, data: Dict) -> None:
        """基线 `design_doc_version`：创建时使用的 design-doc 版本（追溯生成环境，不证明成员文档已迁移），
        有后继后不改。存量缺失仅 INFO，不补写。旧键 `spec_version` → ERROR。"""
        if "spec_version" in data:
            self.add_issue(
                "ERROR", "基线字段名待迁移",
                f"{rel}: 仍含旧键 `spec_version`，须改为 `design_doc_version` "
                "（值与引号保留；见 references/spec-upgrade.md · 10.46）")
        sv = data.get("design_doc_version")
        if sv in (None, ""):
            if "spec_version" in data:
                return  # 已报改键名；值仍在旧键上，勿再报「缺」
            self.add_issue("INFO", "产品基线缺design-doc版本",
                           f"{rel}: 历史基线缺少创建时的 design-doc 版本，无法追溯；保留原状，不补写"
                           "（存量基线按 `不处理存量` 处理，见 references/spec-upgrade.md）")
            return
        if not isinstance(sv, str) or not SPEC_VERSION_RE.match(sv):
            self.add_issue("WARNING", "产品基线design-doc版本格式错误",
                           f"{rel}: `design_doc_version` {sv!r} 应为加引号的主.次（如 \"10.10\"；"
                           "未加引号会被 YAML 解析为浮点）")
            return
        installed = installed_spec_version()
        if installed and spec_version_key(sv) > spec_version_key(installed):
            self.add_issue("ERROR", "产品基线design-doc版本超前",
                           f"{rel}: `design_doc_version` {sv} 高于已装规范 {installed}；"
                           "技能回退或版本不一致，MUST 恢复对应版本的技能包后再校验")

    def _validate_baseline_file(
        self,
        bpath: Path,
        formal: Dict[str, Dict],
        formal_status: Dict[str, str],
        formal_type: Optional[Dict[str, str]] = None,
        live_check: bool = True,
    ) -> None:
        try:
            rel = str(bpath.relative_to(self.ued_path.resolve()))
        except ValueError:
            rel = str(bpath)

        def loc_for(code: str = "") -> str:
            """详情行带上定义文档路径，便于夹具归属。"""
            if code and code in self.item_def_doc:
                return f"{self.item_def_doc[code].path}: {rel}"
            return rel

        try:
            data = load_baseline(bpath)
        except Exception as exc:  # noqa: BLE001
            self.add_issue("ERROR", "产品基线无法解析", f"{rel}: {exc}")
            return
        pv = str(data.get("product_version") or "")
        if pv != bpath.stem:
            self.add_issue("ERROR", "产品基线版本不一致",
                           f"{rel}: 文件名 {bpath.stem} 与字段 product_version "
                           f"'{pv}' 不一致")
        if not VERSION_RE.match(pv):
            self.add_issue("ERROR", "产品基线版本格式错误",
                           f"{rel}: product_version '{pv}' 应为 v主.次")
        fv = str(data.get("baseline_revision") or "").strip()
        if not fv:
            self.add_issue("WARNING", "产品基线缺 baseline_revision",
                           f"{rel}: 缺 `baseline_revision`；存量按 {initial_full(pv)} 理解，"
                           "下次 PATCH/立新基线时补齐")
            fv = initial_full(pv)
        elif not BASELINE_REVISION_RE.match(fv):
            self.add_issue("ERROR", "产品基线 baseline_revision 格式错误",
                           f"{rel}: baseline_revision '{fv}' 应为 v主.次.补丁")
        elif xy_of(fv) != pv:
            self.add_issue("ERROR", "产品基线 baseline_revision 前缀不一致",
                           f"{rel}: baseline_revision '{fv}' 前两段 MUST 等于 "
                           f"product_version '{pv}'")
        if not data.get("created") and not data.get("date"):
            self.add_issue("WARNING", "产品基线缺 created",
                           f"{rel}: 建议有 `created`（可用旧字段 date 迁移）")
        self._check_baseline_spec_version(rel, data)
        if data.get("patch_log") is None and not data.get("note"):
            self.add_issue("WARNING", "产品基线缺 patch_log",
                           f"{rel}: 建议有 `patch_log`（一 tip 一条）")
        items = data.get("items")
        if not isinstance(items, list):
            self.add_issue("ERROR", "产品基线缺 items", f"{rel}: 须有 items 列表")
            return
        codes: List[str] = []
        seen: Set[str] = set()
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                self.add_issue("ERROR", "产品基线 items 形态错误",
                               f"{rel}: items[{i}] 须为 mapping")
                continue
            code = str(it.get("code") or "").strip()
            if not code:
                self.add_issue("ERROR", "产品基线 items 缺 code",
                               f"{rel}: items[{i}] 缺 code")
                continue
            if code in seen:
                self.add_issue("ERROR", "产品基线编码重复",
                               f"{loc_for(code)}: `{code}` 重复")
            seen.add(code)
            codes.append(code)
            member_type = (formal_type or {}).get(code) or str(it.get("type") or "").strip()
            if live_check and member_type == "PLN":
                self.add_issue(
                    "ERROR", "基线含非成员",
                    f"{loc_for(code)}: `{code}` 是规划项（PLN）；"
                    "PLN 只追踪当前不做的想法，MUST NOT 进入产品基线 items")
                continue
            if not live_check:
                # 历史快照不可变：不对照当前细项状态 / revision
                rev = it.get("revision")
                if rev is not None and not (
                    isinstance(rev, int) or (isinstance(rev, str) and str(rev).isdigit())
                ):
                    self.add_issue("ERROR", "产品基线 revision 格式错误",
                                   f"{loc_for(code)}: `{code}` revision 须为正整数")
                continue
            st = formal_status.get(code, "")
            if code not in formal_status:
                self.add_issue("ERROR", "产品基线成员不存在",
                               f"{loc_for(code)}: `{code}` 在基线中，但 ued/ 无定义")
            elif st != "正式":
                self.add_issue("ERROR", "产品基线成员非正式",
                               f"{loc_for(code)}: `{code}` 在基线中，但当前细项状态为 "
                               f"'{st or '（空）'}'（MUST 为正式）")
            elif code not in formal:
                # 正式但不进 collect_formal_items：典型为有意未入仍留在 items。
                # MUST NOT 用空 live 去做 revision 对照（会假报 revision=0 落后）。
                self.add_issue(
                    "ERROR", "基线含非成员",
                    f"{loc_for(code)}: `{code}` 为有意未入基线（两字段齐全）或其"
                    "它非成员正式项，MUST NOT 留在产品基线 items；"
                    "见 product-version · 有意未入基线")
            else:
                live = formal[code]
                try:
                    file_rev = int(it.get("revision") or 0)
                except (TypeError, ValueError):
                    file_rev = -1
                    self.add_issue("ERROR", "产品基线 revision 格式错误",
                                   f"{loc_for(code)}: `{code}` revision 须为正整数")
                if file_rev >= 0 and file_rev != int(live.get("revision") or 0):
                    self.add_issue("WARNING", "产品基线 revision 落后",
                                   f"{loc_for(code)}: `{code}` 基线 revision={file_rev}，"
                                   f"当前正式细项为 {live.get('revision')}；"
                                   "升产品版本时纳入 changed")
        if codes != sorted(codes):
            self.add_issue("WARNING", "产品基线 items 未排序",
                           f"{rel}: items 应按 code 字典序")

        prev_ver = data.get("prev")
        if prev_ver in (None, "null", ""):
            # 首份基线无前驱：增量字段恒空，不承担开发期变更日志。
            expect_added: List[str] = []
            expect_removed: List[str] = []
            expect_changed: List[str] = []
        else:
            prev_s = str(prev_ver).strip()
            if VERSION_RE.match(prev_s) and not BASELINE_REVISION_RE.match(prev_s):
                self.add_issue("WARNING", "产品基线 prev 非 tip",
                               f"{rel}: prev '{prev_s}' 建议改为前一基线 tip "
                               "（基线 v主.次.补丁）")
            elif not BASELINE_REVISION_RE.match(prev_s) and not VERSION_RE.match(prev_s):
                self.add_issue("ERROR", "产品基线 prev 格式错误",
                               f"{rel}: prev '{prev_s}' 应为基线 vX.Y.Z 或两段式 vX.Y")
                return
            prev_path = resolve_prev_path(bpath.parent, prev_s)
            if prev_path is None or not prev_path.is_file():
                self.add_issue("ERROR", "产品基线 prev 缺失",
                               f"{rel}: prev={prev_s} 但找不到 "
                               f"{xy_of(prev_s) or '?'}.yaml")
                return
            try:
                prev_data = load_baseline(prev_path)
            except Exception as exc:  # noqa: BLE001
                self.add_issue("ERROR", "产品基线 prev 无法解析",
                               f"{rel}: {exc}")
                return
            prev_items = list(prev_data.get("items") or [])
            expect_added, expect_removed, expect_changed = compute_delta(
                prev_items, items)

        first_baseline = prev_ver in (None, "null", "")
        for key, expect in (("added", expect_added),
                            ("removed", expect_removed),
                            ("changed", expect_changed)):
            got = [str(x) for x in (data.get(key) or [])]
            if got != list(expect):
                if first_baseline:
                    self.add_issue("ERROR", "产品基线增量不一致",
                                   f"{rel}: 首份基线无前驱，`{key}` MUST 为空")
                else:
                    self.add_issue("ERROR", "产品基线增量不一致",
                                   f"{rel}: `{key}` 与相对 prev 的重算不一致")

    def bump_product_version(
        self,
        major: bool = False,
        patch: bool = False,
        note: str = "",
        force_version: str = "",
    ) -> List[Path]:
        """PATCH 更新当前基线，或 MINOR/MAJOR 新建。返回写入的基线路径列表。"""
        if yaml is None:
            raise RuntimeError("需要 PyYAML（pip install pyyaml）")
        if patch and major:
            raise RuntimeError("--patch 与 --major 互斥")
        if not self.docs:
            self.scan_docs()
        scopes = self._scope_dirs_with_product()
        if not scopes:
            for doc in self.docs:
                if not doc.is_index:
                    continue
                if Path(doc.path).resolve().parent != self.ued_path.resolve():
                    continue
                if doc.meta.get("project_name") or doc.meta.get("project_code"):
                    scopes.append((self.ued_path.resolve(), "", doc.path))
                    break
        if not scopes:
            raise RuntimeError("未找到作用域根 README（`ued/README.md`）；"
                               "系统根请使用 system-design-doc")

        outs: List[Path] = []
        errors: List[str] = []
        for scope, cur_pv, readme_path in scopes:
            try:
                outs.append(self._bump_one_scope(
                    scope, cur_pv, Path(readme_path),
                    major=major, patch=patch, note=note,
                    force_version=force_version))
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{readme_path}: {exc}")
        if errors and not outs:
            raise RuntimeError("; ".join(errors))
        if errors:
            raise RuntimeError(
                "部分作用域升版失败（已写入 "
                + ", ".join(str(p) for p in outs) + "）：" + "; ".join(errors))
        return outs

    def _scoped_docs(self, scope: Path) -> List:
        scope_resolved = scope.resolve()
        scoped = []
        for d in self.docs:
            try:
                p = Path(d.path).resolve()
            except OSError:
                continue
            if p.parent == scope_resolved or scope_resolved in p.parents:
                scoped.append(d)
        return scoped

    def _bump_one_scope(
        self,
        scope: Path,
        cur_pv: str,
        readme_path: Path,
        major: bool = False,
        patch: bool = False,
        note: str = "",
        force_version: str = "",
    ) -> Path:
        # 先于任何写入校验：旧章节或旧表头若被追加新行，会得到新旧混合的基线记录。
        self._require_release_table_migrated(readme_path)
        if patch:
            return self._patch_one_scope(scope, cur_pv, readme_path, note=note)
        return self._new_baseline_one_scope(
            scope, cur_pv, readme_path,
            major=major, note=note, force_version=force_version)

    @staticmethod
    def _require_release_table_migrated(readme: Path) -> None:
        """`## 产品基线` 必须存在，且表头 MUST 为 `| 产品基线 | 日期 | 说明 |`；否则拒绝写入。"""
        text = readme.read_text(encoding="utf-8")
        if "## 产品基线" not in text and (
                "## 发版记录" in text or "## 基线记录" in text):
            raise RuntimeError(
                f"{readme}: 产品基线记录的章节名须为 `## 产品基线`；"
                "请先按 product-version.md · 存量迁移 改章节名与表头，再执行 --bump-product")
        if "## 产品基线" not in text:
            raise RuntimeError(
                f"{readme}: 缺少 `## 产品基线`，无法记入本次基线；"
                "请先补上该章节与表头 `| 产品基线 | 日期 | 说明 |`，再执行 --bump-product")
        section = text.split("## 产品基线", 1)[1].split("\n## ", 1)[0]
        header = next((ln.strip() for ln in section.splitlines()
                       if ln.strip().startswith("|")), "")
        if header and not re.match(r"^\|\s*产品基线\s*\|", header):
            raise RuntimeError(
                f"{readme}: 产品基线表头为 `{header}`，不是 `| 产品基线 | 日期 | 说明 |`；"
                "请先按 product-version.md · 存量迁移 迁移表头与历史行，再执行 --bump-product")

    def _patch_one_scope(
        self,
        scope: Path,
        cur_pv: str,
        readme_path: Path,
        note: str = "",
    ) -> Path:
        if not cur_pv:
            raise RuntimeError("PATCH 需要 README 已有 `产品版本`")
        out = find_baseline_dir(scope) / f"{cur_pv}.yaml"
        if not out.is_file():
            raise RuntimeError(f"PATCH 找不到当前基线 {out}；请先立首份或 MINOR")
        latest = latest_baseline(scope)
        if latest is not None and latest.name != out.name:
            raise RuntimeError(
                f"{out.name} 已有后继 {latest.name}，历史基线只读；"
                "请先把 README `产品版本` 对齐到后继")
        cur_data = load_baseline(out)
        if "spec_version" in cur_data:
            raise RuntimeError(
                f"{out.name} 仍含旧键 `spec_version`，须先改为 `design_doc_version` "
                "再 PATCH（见 references/spec-upgrade.md · 10.46）")
        scoped = self._scoped_docs(scope)
        curr_items = collect_formal_items(scoped or self.docs)
        require_titles(curr_items)
        # 仅有首份基线（通常是 v1.0）在开发期允许成员增删；其余基线的成员集合
        # 在创建时确定，成员进出 MUST 立新基线。
        if cur_data.get("prev") not in (None, "null", ""):
            added_vs_cur, removed_vs_cur, _ = compute_delta(
                list(cur_data.get("items") or []), curr_items)
            if added_vs_cur or removed_vs_cur:
                raise RuntimeError(
                    "当前基线已有前驱，成员进出不能 PATCH；请改用 --minor/--major："
                    f" added={added_vs_cur[:8]} removed={removed_vs_cur[:8]}"
                )
        prev_tip = cur_data.get("prev")
        prev_path = resolve_prev_path(out.parent, prev_tip) if prev_tip not in (
            None, "null", "") else None
        prev_data = None
        if prev_path is not None and prev_path.is_file():
            prev_data = load_baseline(prev_path)
        elif prev_tip not in (None, "null", "") and VERSION_RE.match(str(prev_tip)):
            # 存量两段式 prev
            p2 = out.parent / f"{prev_tip}.yaml"
            if p2.is_file():
                prev_data = load_baseline(p2)

        new_full = bump_full_patch(effective_baseline_revision(cur_data))
        log = list(cur_data.get("patch_log") or [])
        if not log and cur_data.get("note"):
            log.append({
                "baseline_revision": effective_baseline_revision(cur_data),
                "date": str(cur_data.get("updated") or cur_data.get("date") or ""),
                "note": str(cur_data.get("note") or ""),
            })
        created = str(cur_data.get("created") or cur_data.get("date") or "")
        snap = build_snapshot(
            cur_pv, curr_items, prev_data=prev_data, note=note,
            baseline_revision=new_full, prev_tip=prev_tip if prev_data else None,
            created=created, patch_log=log,
            extras=_baseline_extras(cur_data),
        )
        # PATCH 不改 prev；design_doc_version 是创建时盖章，PATCH 原样保留（存量缺失不补）
        snap["prev"] = cur_data.get("prev")
        legacy_sv = cur_data.get("design_doc_version")
        if legacy_sv not in (None, ""):
            if not isinstance(legacy_sv, str):
                # 未加引号时 YAML 已把 10.10 解析为 10.1，原样写回会静默改写历史记录
                raise RuntimeError(
                    f"{out.name} 的 design_doc_version 未加引号（解析为 {legacy_sv!r}）；"
                    "请先手工改为加引号的字符串再 PATCH")
            snap["design_doc_version"] = legacy_sv
        out.write_text(dump_baseline(snap), encoding="utf-8")
        self._append_readme_release_row(
            readme_path, cur_pv, note or "基线 PATCH", out,
            baseline_revision=new_full, update_product_field=False)
        return out

    def _new_baseline_one_scope(
        self,
        scope: Path,
        cur_pv: str,
        readme_path: Path,
        major: bool = False,
        note: str = "",
        force_version: str = "",
    ) -> Path:
        prev_path = latest_baseline(scope)
        prev_data = load_baseline(prev_path) if prev_path else None
        if force_version:
            new_pv = force_version
            if not VERSION_RE.match(new_pv):
                raise RuntimeError(f"--force-version 须为两段式 vX.Y，收到 '{new_pv}'")
        elif not cur_pv and not prev_path:
            new_pv = "v1.0"
        elif cur_pv and not prev_path:
            new_pv = cur_pv
        else:
            base_pv = cur_pv or (prev_data or {}).get("product_version") or "v1.0"
            new_pv = next_version(base_pv, major=major)
        out = find_baseline_dir(scope) / f"{new_pv}.yaml"
        if out.exists():
            raise RuntimeError(f"已存在 {out}，拒绝覆盖；请改号或删除后重试")
        scoped = self._scoped_docs(scope)
        curr_items = collect_formal_items(scoped or self.docs)
        require_titles(curr_items)
        prev_tip = effective_baseline_revision(prev_data) if prev_data else None
        snap = build_snapshot(
            new_pv, curr_items, prev_data=prev_data, note=note,
            baseline_revision=initial_full(new_pv), prev_tip=prev_tip,
            extras=_baseline_extras(prev_data or {}),
        )
        # 创建即盖章：本基线依据的 design-doc 版本，有后继后不改
        snap["design_doc_version"] = installed_spec_version()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(dump_baseline(snap), encoding="utf-8")
        self._notice_spec_lag(scoped or self.docs, readme_path)
        # 谱系按成员归属回写：首份创建时不写，立后继时才按最终 `items` 归属首份
        # 两段，并清掉开发期残留的同版本缓存；本次相对 prev 的 added/removed
        # 归属新两段。非首份基线的成员集合创建即固定，已在创建时盖章，不能按
        # 旧版本重复归属。
        old_pv = str((prev_data or {}).get("product_version") or "").strip()
        old_initial = prev_data is not None and (
            prev_data.get("prev") in (None, "null", ""))
        lineage_added = []
        lineage_removed = []
        if old_initial and old_pv:
            frozen_codes = {
                str(it.get("code") or "").strip()
                for it in prev_data.get("items") or []
                if str(it.get("code") or "").strip()
            }
            lineage_added += [(c, old_pv) for c in frozen_codes]
            prune_lineage_cache(scoped or self.docs, old_pv, frozen_codes)
        lineage_added += [(c, new_pv) for c in snap.get("added") or []]
        lineage_removed += [(c, new_pv) for c in snap.get("removed") or []]
        stamp_lineage_cache(
            scoped or self.docs,
            lineage_added,
            lineage_removed,
        )
        self._append_readme_release_row(
            readme_path, new_pv, note or "升产品版本", out,
            baseline_revision=snap["baseline_revision"], update_product_field=True)
        return out

    def _append_readme_release_row(
        self,
        readme: Path,
        product_ver: str,
        note: str,
        baseline_path: Path,
        baseline_revision: str = "",
        update_product_field: bool = True,
    ) -> None:
        from datetime import date as _date
        text = readme.read_text(encoding="utf-8")
        if update_product_field and re.search(r"^\|\s*产品版本\s*\|", text, re.M):
            text = re.sub(
                r"^(\|\s*产品版本\s*\|\s*)[^|\n]+(\|)\s*$",
                lambda m: f"{m.group(1)}{product_ver} {m.group(2)}",
                text, count=1, flags=re.M,
            )
        today = _date.today().isoformat()
        rel = baseline_path.name
        tip = baseline_revision or product_ver
        # 首列为本次写入后的基线（每次动作一行，版本号各不相同）；
        # 产品基线身份 vX.Y 已在文件名与 `产品版本` 字段中，不重复作为行键。
        row = f"| {tip} | {today} | {note}（`baselines/{rel}`） |"
        if "## 产品基线" in text:
            def _insert(m: re.Match) -> str:
                return m.group(0) + row + "\n"
            text2, n = re.subn(
                r"(## 产品基线\s*\n\s*\|[^\n]+\|\s*\n\|[-:| ]+\|\s*\n)",
                _insert,
                text,
                count=1,
            )
            if n:
                text = text2
            elif f"| {tip} |" not in text.split("## 产品基线", 1)[-1][:800]:
                text = text.replace(
                    "## 产品基线\n",
                    "## 产品基线\n\n| 产品基线 | 日期 | 说明 |\n"
                    "|----------|------|------|\n" + row + "\n",
                    1,
                )
        readme.write_text(text, encoding="utf-8")

    @staticmethod
    def _is_iso_date(text: str) -> bool:
        try:
            datetime.strptime(text, "%Y-%m-%d")
            return True
        except ValueError:
            return False

    def check_version_flow(self) -> None:
        """修订号机制：起始 1、初稿/草案编辑及定稿/作废不变号、解冻/复活 +1。
        变更记录倒序。维护行 `N（维护）` 只占同号代际块，不参与状态 / 修订号推断；
        同号后续维护追加为片段而非新行（存量多行不追溯）。

        房规见 `references/status-definitions.md` ·《变更流程与版本号》与
        《维护性变更》：文档 `修订版本号` 与**最新语义行**比对；维护行归入其修订号
        所在的代际块，位于同号语义行之上；语义行里的「解冻」只在指向本文档时
        触发递增判定（细项解冻不触发）。
        """

        def key(ver: str) -> Optional[int]:
            return int(ver) if ver.isdigit() else None

        for doc in self.docs:
            rows = self._changelog_rows(doc)
            if not rows:
                continue
            if any(VERSION_RE.match(v) for v, _d, _t in rows):
                self.add_issue("WARNING", "变更记录仍用语义化版本",
                               f"{doc.path}: 变更记录首列已改为整数 `修订版本号`；"
                               "按解冻顺位映射为 1, 2, 3…，MUST NOT 把 `v2.0` 写成 `2`")

            semantic: List[Tuple[int, int]] = []          # (行下标, 修订号)
            maint: List[Tuple[int, int, str, str]] = []   # (行下标, 修订号, 日期列, 说明)
            for idx, (ver, desc, date) in enumerate(rows):
                m = MAINT_MARK_RE.match(ver)
                if m:
                    maint.append((idx, int(m.group(1)), date, desc))
                    continue
                if MAINT_MARK_HINT_RE.search(ver) and not VERSION_RE.match(ver) \
                        and not ver.startswith("{"):
                    self.add_issue("WARNING", "维护行标记格式错误",
                                   f"{doc.path}: 变更记录首列 '{ver[:24]}'；维护行 MUST 写 "
                                   "`{当前修订号}（维护）`（全角括号、括号前不留空格）")
                    continue
                k = key(ver)
                if k is not None:
                    semantic.append((idx, k))
                elif ver and not ver.startswith("{") and not VERSION_RE.match(ver):
                    self.add_issue("WARNING", "修订版本号格式错误",
                                   f"{doc.path}: 变更记录修订号 '{ver}' MUST 是正整数")

            if doc.version and doc.version.isdigit() and semantic:
                latest = semantic[0][1]
                if int(doc.version) != latest:
                    self.add_issue("WARNING", "文档修订号与变更记录不一致",
                                   f"{doc.path}: 元信息 `修订版本号` {doc.version} != "
                                   f"变更记录最新语义行 {latest}")

            sem_values = {k for _i, k in semantic}
            sem_first: Dict[int, int] = {}
            for i, k in semantic:
                sem_first.setdefault(k, i)

            for idx, num, date_cell, desc in maint:
                if num not in sem_values:
                    self.add_issue("WARNING", "维护行引用的修订号不存在",
                                   f"{doc.path}: 维护行 `{rows[idx][0]}` 的修订号 {num} "
                                   "未出现在本对象语义行；维护 MUST 沿用当前修订号，"
                                   "MUST NOT 凭空造号")
                elif idx > sem_first[num]:
                    self.add_issue("WARNING", "维护行未置于同号语义行之上",
                                   f"{doc.path}: 维护行 `{rows[idx][0]}` 排在修订号 {num} "
                                   "的语义行之下；同一代际块内维护行 MUST 在语义行之上"
                                   "（表示该号时间线上的最新维护更新，不是新的语义修订）")
                segs = parse_maintenance_segments(desc)
                if segs is None:
                    self.add_issue("WARNING", "维护行说明格式错误",
                                   f"{doc.path}: '{desc[:32]}'；MUST 为一个或多个 "
                                   "`MNT-YYYY-MM-DD-NN {类型}：{说明}` 片段，用 `；` 连接、"
                                   "最新在前，整段只在末尾出现一次 `；语义不变`；"
                                   "类型取 命名维护 / 文字维护 / 引用维护 / 结构维护 / 规范迁移")
                    continue
                dates = [d for d, _s in segs]
                for d in dates:
                    if not self._is_iso_date(d):
                        self.add_issue("WARNING", "维护行说明格式错误",
                                       f"{doc.path}: 批次号日期 '{d}' 不是有效日期")
                for newer, older in zip(dates, dates[1:]):
                    if older > newer:
                        self.add_issue("WARNING", "维护片段未按批次日期倒序",
                                       f"{doc.path}: 维护行 `{rows[idx][0]}` 中片段日期 "
                                       f"{older} 晚于其前面的 {newer}；最新批次应置顶")
                cell_date = DATE_IN_TEXT.search(date_cell or "")
                if cell_date and cell_date.group(0) != dates[0]:
                    self.add_issue("WARNING", "维护行日期与批次号不一致",
                                   f"{doc.path}: 日期列 {cell_date.group(0)} 与最新批次号 "
                                   f"{dates[0]} 不一致")

            prev = None
            for ver, _desc, _date in rows:
                m = MAINT_MARK_RE.match(ver)
                k = int(m.group(1)) if m else key(ver)
                if k is None:
                    continue
                if prev is not None and k > prev:
                    self.add_issue("WARNING", "变更记录未按修订号倒序",
                                   f"{doc.path}: {ver} 晚于其上一行，最新记录应置顶")
                prev = k

            # 术语表无四态：修订号由实质变更决定，不套用文档状态机。
            if doc.is_glossary:
                continue

            old = None
            history_max = 0
            state = ""  # 只沿明确事件前推；元信息不是历史状态，缺失历史不倒推。
            pending_bumps: List[Tuple[str, int, int]] = []
            for idx, cur in reversed(semantic):
                ver, desc, _date = rows[idx]
                if is_legacy_rollback_action(desc):
                    self.add_issue("WARNING", "变更记录声明回退",
                                   f"{doc.path}: '{desc[:28]}' 状态机已取消回退；放弃本轮须在"
                                   "草案期内改正文再定稿，或走 `草案→废弃`。修订号不得改回解冻前")
                events, uncertain = changelog_state_events(desc, doc.doc_code)
                if uncertain:
                    self.add_issue("INFO", "文档状态事件需人工核对",
                                   f"{doc.path}: 修订号 {ver} 的 '{desc[:48]}' 无法确定动作主体；"
                                   "请核对本文档是否发生状态转换及修订号是否应变化")
                actions = {action for _start, _end, action in events}
                bump = next((a for _s, _e, a in events if a in ("解冻", "复活")), "")
                # 「草案期修改」若跨越已知初稿，说明中间历史缺失，不猜测漏写的迁移。
                continuous = not uncertain
                next_state = "" if uncertain else state
                for start, end, action in events:
                    if action == "编辑" and next_state and start != next_state:
                        continuous = False
                    next_state = end
                if old is None:
                    if "创建" in actions and cur != 1:
                        self.add_issue("INFO", "起始修订号非 1",
                                       f"{doc.path}: 历史起始修订号 {ver}（新建文档应从 1 + `初稿` 起）")
                elif bump:
                    if cur == old:
                        self.add_issue("WARNING", f"{bump}未递增修订号",
                                       f"{doc.path}: 本文档解冻（正式→草案）或受控复活（废弃→草案）"
                                       f"均须 +1；本次{bump}应从 {old} +1，当前仍为 {ver}")
                    elif cur != old + 1:
                        self.add_issue("WARNING", f"{bump}修订号跳号",
                                       f"{doc.path}: {bump} MUST +1 且不得跳号（{old} → {ver}）")
                    elif cur <= history_max:
                        self.add_issue("WARNING", "递增未基于历史最大修订号",
                                       f"{doc.path}: {bump}递增到 {ver}，但历史已出现过不低于它的修订号；"
                                       "递增基准 = 该对象当前修订号（单调、不得改小）")
                elif cur != old:
                    if "定稿" in actions:
                        self.add_issue("WARNING", "定稿时递增了修订号",
                                       f"{doc.path}: '{desc[:48]}' 定稿不应变号（{old} → {ver}）")
                    elif "作废" in actions:
                        self.add_issue("WARNING", "作废时变更了修订号",
                                       f"{doc.path}: '{desc[:48]}' 作废不应变号（{old} → {ver}）")
                    elif continuous and state in ("初稿", "草案"):
                        # 历史可能漏写了本文档的转换，待走完时间线再定性。
                        pending_bumps.append((desc, old, cur))
                state = next_state
                old = cur
                history_max = max(history_max, cur)

            if pending_bumps:
                if state and state == doc.status:
                    for desc, older, newer in pending_bumps:
                        self.add_issue("WARNING", "非冻结编辑时变更了修订号",
                                       f"{doc.path}: '{desc[:48]}' 本文档初稿/草案继续编辑"
                                       f"不应变号（{older} → {newer}）；仅解冻或受控复活须 +1")
                elif state:
                    desc, older, newer = pending_bumps[0]
                    self.add_issue("INFO", "变更记录缺少本文档状态转换",
                                   f"{doc.path}: 变更记录推断状态为 '{state}'，元信息为 "
                                   f"'{doc.status}'；'{desc[:48]}' 的修订号 {older} → {newer} "
                                   "无法判定是否由未记录的解冻/复活引起，请人工核对历史，"
                                   "不得仅凭关键词改动修订号")

    CHAPTER_REF_PATTERNS = [
        (re.compile(r"§\s*\d"), "§ 编号引用"),
        (re.compile(r"第\s*[0-9一二三四五六七八九十百]+\s*(?:章|节|小节|条|款)"), "章节编号引用"),
        (re.compile(r"(?:见|参见|详见)\s*[0-9]+(?:\.[0-9]+)+"), "编号式引用"),
        (re.compile(r"[0-9]+(?:\.[0-9]+)+\s*(?:节|小节|章)"), "编号式引用"),
        (re.compile(r"(?:见|参见|详见)\s*(?:上文|下文|前文|后文|上述|前述|上表|下表|上图|下图|上节|下节)"),
         "位置式引用"),
    ]

    def check_chapter_references(self) -> None:
        """零章节编号引用门禁（命中即不通过）。"""
        for doc in self.docs:
            if doc.archived:
                continue
            for lineno, line in enumerate(doc.lines, 1):
                if any(k in line for k in ("禁止", "MUST NOT", "不得", "示例：")):
                    continue
                for pat, kind in self.CHAPTER_REF_PATTERNS:
                    m = pat.search(line)
                    if m:
                        self.add_issue("ERROR", "章节编号引用",
                                       f"{doc.path}:{lineno} 命中{kind} '{m.group(0)}'；"
                                       "引用一律改用细项编码/文档编码")
                        break

    def check_structure(self) -> None:
        """结构完整性：必备小节、细项清单存在。

        key 优先用层级（`L0`-`L6`）；ADR / EVAL / REF 的文档编码不含层级（`doc.layer`
        为空），改用 `doc.doc_type`，否则结构校验会整体静默失效。

        同一层级 MAY 有**多种文档形态**（与 `assets/templates/` 的官方模板一一对应：
        L0 分产品战略 / 产品路线图，L1 分利益相关者需求 / 产品规划总览），命中任一
        形态的完整小节集即视为合规；MUST NOT 拿单一形态的小节集去要求另一种形态。
        均未命中时，按缺失最少（最接近）的形态报缺。
        """
        required: Dict[str, List[Tuple[str, List[Tuple[str, ...]]]]] = {
            "L0": [("产品战略", [("愿景",), ("目标", "成功标准")]),
                   ("产品路线图", [("阶段", "主题"), ("时间线", "演进")])],
            "L1": [("利益相关者需求", [("利益相关者",), ("场景",)]),
                   ("产品规划总览", [("登记口径", "落实"), ("统计", "分布")])],
            "L2": [("系统/产品需求", [("功能需求",), ("非功能需求",)])],
            "L3": [("概念架构", [("架构",), ("组件", "子系统")])],
            "L4": [("逻辑/系统设计", [("模块", "设计概述"), ("数据", "接口")])],
            "L5": [("详细设计（按需视角）",
                    [("目标", "概述", "范围"),
                     ("结构", "单元", "表现", "视觉", "交互", "界面", "UI",
                      "组件", "契约", "数据", "行为", "算法", "流程", "状态",
                      "运行", "并发", "资源", "约束", "配置", "规则", "异常",
                      "错误", "详细设计")]),
                   ("详细设计（传统）", [("算法", "流程"), ("约束", "配置")]),
                   # 可选文档形态：编码规范（见 coding-standards.md）；仅要求范围节
                   ("编码规范",
                    [("规范", "适用", "编码规范")])],
            "L6": [("验证与确认", [("测试",), ("追溯",)])],
            # ADR 的论证负担：完整记录背景、备选方案、选择理由、后果
            # （房规见 coding-system.md ·《ADR 与 DEC 的定位》）
            "ADR": [("架构决策记录",
                     [("背景",), ("备选方案",), ("决策",), ("理由",), ("后果",)])],
            "EVAL": [("基线评估报告",
                      [("摘要", "概述"),
                       ("评价目的", "目的"),
                       ("评价对象", "范围"),
                       ("使用情境", "运行场景", "操作剖面"),
                       ("指标", "判定准则", "判定标准"),
                       ("评价方法", "方法"),
                       ("评价结果", "结果"),
                       ("局限", "假设"),
                       ("结论", "建议")])],
            "REF": [("外部参考资料", [("来源信息",)])],
        }
        for doc in self.docs:
            if doc.is_index or not doc.doc_code:
                continue
            headings = [norm(m.group(1)) for line in doc.lines
                        if (m := re.match(r"^\s{0,3}#{1,6}\s+(.*)$", line))]
            if not any(any(k in h for k in CHANGELOG_HEADINGS) for h in headings):
                self.add_issue("WARNING", "缺少变更记录",
                               f"{doc.path}: 未找到 `变更记录`/`版本历史` 小节")
            if self._doc_items(doc) and not any(any(k in h for k in ITEM_LIST_HEADINGS) for h in headings):
                self.add_issue("WARNING", "缺少细项编码清单",
                               f"{doc.path}: 本文档定义/登记了细项，但文末无 `本文档细项编码清单` 小节")
            key = doc.layer or doc.doc_type
            variants = required.get(key)
            if not variants:
                continue
            best: Optional[Tuple[str, List[Tuple[str, ...]]]] = None
            for form, groups in variants:
                missing = [g for g in groups
                           if not any(any(k in h for k in g) for h in headings)]
                if not missing:
                    best = None
                    break
                if best is None or len(missing) < len(best[1]):
                    best = (form, missing)
            if best:
                form, missing = best
                title = "EVAL缺少必需章节" if key == "EVAL" else "缺少必需章节"
                for group in missing:
                    self.add_issue("WARNING", title,
                                   f"{doc.path}: {key}「{form}」形态文档未找到含 "
                                   f"{'/'.join(group)} 的小节")
            self._check_template_preamble_leak(doc)

    def _check_template_preamble_leak(self, doc: DocInfo) -> None:
        """H1 与首个正文 H2 之间若出现模板前置标签，视为哨兵外说明被抄进实例。

        房规：assets/templates/index.md · 模板边界（哨兵）· 实例化。
        """
        leak = re.compile(
            r"^\s*>\s*\*\*(定位|模板|通用规则|本模板|结构依据|正文边界)\*\*"
        )
        rfc_quote = re.compile(r"^\s*>\s*\*\*MUST(?:\s+NOT)?\*\*")
        seen_h1 = False
        for i, line in enumerate(doc.lines):
            if re.match(r"^\s{0,3}#\s+\S", line):
                seen_h1 = True
                continue
            if not seen_h1:
                continue
            if re.match(r"^\s{0,3}##\s+\S", line):
                break
            if leak.match(line) or rfc_quote.match(line):
                self.add_issue(
                    "WARNING", "疑似模板前置泄漏",
                    f"{doc.path}:{i + 1}: H1 与首个 `##` 之间出现模板前置/"
                    f"RFC 约束 blockquote；实例只应保留元信息表，见 "
                    f"assets/templates/index.md · 模板边界（哨兵）")
                return

    # ------------------------------------------------- 定义块形态与锚点

    def check_def_blocks(self) -> None:
        """定义块形态：禁粗体式定义位、锚点行齐备且与编码一致、属性行形态。

        房规单点承载于 `references/coding-system.md` ·《细项定义块形态》与
        《锚点定义位》；本方法只执行校验。仅针对**定义位**（`item.defined`），
        登记表 / 索引行不适用定义块形态。

        文档自身的 H1 跳过（见 `_doc_items`）：`REF-{序号}` 既是文档编码格式、
        `REF` 又是类型码（编码空间重叠），因此 REF 文档的 H1 会被当成定义位；但
        引用 REF / ADR 等**整份文档**时用文档链接、**不带锚点**，文档标题不适用
        细项锚点房规。
        """
        for doc in self.docs:
            if doc.archived:
                continue
            lines = doc.lines
            for item in self._doc_items(doc):
                if not item.defined or item.path != doc.path:
                    continue
                idx = item.line - 1
                if not (0 <= idx < len(lines)):
                    continue
                if ITEM_BOLD_DEF.match(lines[idx]):
                    self.add_issue(
                        "ERROR", "细项定义块形态不合规",
                        f"{doc.path}:{item.line} `{item.code}`: 以 `- **{item.code}**：…` "
                        "粗体列表项充当定义位——编码不进文档大纲、无属性行组与正文段可"
                        "承载最小要素、不产生任何锚点；MUST 改为四部分：「`<a id>` 锚点行 + "
                        "标题行（`{编码}：{标题}`，全角冒号）+ `- **{属性名}**：{值}` 属性行组 "
                        "+ 正文段」")
                    continue        # 形态整体不合规，锚点与属性行不再重复报
                self._check_def_title_sep(doc, item, idx)
                self._check_def_anchor(doc, item, idx)
                self._check_attr_lines(doc, item, idx)
                self._check_attr_segments(doc, item, idx)
                self._check_block_contiguity(doc, item, idx)

    def _check_def_title_sep(self, doc: DocInfo, item: ItemInfo, idx: int) -> None:
        """定义位标题行 MUST 为 `{编码}：{标题}`：编码后紧跟全角冒号 `：`。

        规范见 `references/coding-system.md` · 细项定义块形态。写成 `### 编码 标题`
        （ASCII 空格 / 半角冒号 / 连字符）时，按标题取值的工具（如基线 `title`）
        读不到标题，故在此拦截而非放行。
        """
        line = doc.lines[idx]
        hm = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", line)
        if not hm:
            return
        head = re.sub(r"^(?:~~[^~]*~~|（[^）]*）|\[[^\]]*\]\s*)+", "", hm.group(1)).strip()
        if not head.startswith(item.code):
            return
        rest = head[len(item.code):]
        if rest.startswith("："):
            return
        self.add_issue(
            "ERROR", "细项标题行分隔符不合规",
            f"{doc.path}:{item.line} `{item.code}`: 标题行 MUST 为 `{{编码}}：{{标题}}`，"
            "编码后紧跟全角冒号 `：`（当前为"
            f"「{rest[:6]}」）；基线 `title` 等按标题取值的工具依赖此形态")

    def _check_def_anchor(self, doc: DocInfo, item: ItemInfo, idx: int) -> None:
        """定义位标题行上方 MUST 有 `<a id="{编码全小写}">`，且锚点值与编码一致。"""
        lines = doc.lines
        want = item.code.lower()
        j = idx - 1
        while j >= 0 and not lines[j].strip():
            j -= 1                  # 允许锚点行与标题行之间有空行
        m = ANCHOR_TAG.match(lines[j]) if j >= 0 else None
        found = m.group(1).strip().lower() if m else ""
        if found == want:
            return
        if found:
            self.add_issue("ERROR", "定义位锚点与编码不符",
                           f"{doc.path}:{item.line} `{item.code}`: 标题行上方的锚点为 "
                           f"`<a id=\"{found}\">`，MUST 为 `<a id=\"{want}\">`（锚点值与编码"
                           "一一对应，MUST NOT 随标题改动而变动）")
        else:
            self.add_issue("ERROR", "定义位缺锚点",
                           f"{doc.path}:{item.line} `{item.code}`: 标题行上方 MUST 有 "
                           f"`<a id=\"{want}\"></a>`；MUST NOT 依赖标题自动 slug（含标题文本，"
                           "改标题即失效），也 MUST NOT 用 `{#编码小写}` 属性语法（在 GitHub 等 "
                           "cmark-gfm 渲染器下不生效）")

    def _check_attr_lines(self, doc: DocInfo, item: ItemInfo, idx: int) -> None:
        """属性行形态：MUST 为 `- **{属性名}**：{值}`；禁裸段落、禁属性名未加粗。

        只判定标题行下方**紧邻的连续非空行**（即属性行组）；组内缩进更深的行是
        多条目值的续行（如 `落实记录` / `业务流程` 的分条），不属属性行，跳过。
        """
        lines = doc.lines
        j = idx + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        group: List[int] = []
        while j < len(lines) and lines[j].strip():
            group.append(j)
            j += 1
        if not group:
            return
        base = len(lines[group[0]]) - len(lines[group[0]].lstrip())
        # 只有组内确实存在合规属性行时，才把同行的裸段落当属性行判定；
        # 否则该组可能整段是叙述文字，不属属性行语义。
        has_ok = any(ATTR_LINE_OK.match(lines[k]) for k in group)
        for k in group:
            line = lines[k]
            if len(line) - len(line.lstrip()) > base:
                continue            # 续行（多条目值），不是属性行
            if ATTR_LINE_OK.match(line):
                continue
            if ATTR_LINE_NO_BULLET.match(line):
                self.add_issue("ERROR", "属性行写成裸段落",
                               f"{doc.path}:{k + 1} `{item.code}` 定义块的属性行 "
                               f"`{line.strip()[:40]}` 缺列表符；MUST 为列表项 "
                               "`- **{属性名}**：{值}`（一个属性独占一行）")
                continue
            m = ATTR_LINE_NO_BOLD.match(line)
            if m and "{" not in m.group(1):
                self.add_issue("WARNING", "属性名未加粗",
                               f"{doc.path}:{k + 1} `{item.code}` 定义块的属性行 "
                               f"`{line.strip()[:40]}` 属性名未加粗；MUST 写成 "
                               f"`- **{m.group(1).strip()}**：…`")
                continue
            bm = ATTR_LINE_BARE_PLAIN.match(line)
            if (has_ok and bm and "{" not in bm.group(1)
                    and not ATTR_NAME_PROSE.search(bm.group(1))):
                self.add_issue("ERROR", "属性行写成裸段落",
                               f"{doc.path}:{k + 1} `{item.code}` 定义块的属性行 "
                               f"`{line.strip()[:40]}` 既无列表符也无粗体；MUST 写成 "
                               f"`- **{bm.group(1).strip()}**：…`")

    def _attr_group(self, doc: DocInfo, idx: int) -> List[Tuple[str, str, int]]:
        """取标题行下方属性行组的 `(属性名, 值, 行号)`。

        与 `_check_attr_lines` 同口径：组 = 标题行下方紧邻的连续非空行，缩进更深
        者是多条目值的续行（如 `落实记录` 的分条），不计入属性行。
        """
        lines = doc.lines
        j = idx + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        group: List[int] = []
        while j < len(lines) and lines[j].strip():
            group.append(j)
            j += 1
        if not group:
            return []
        base = len(lines[group[0]]) - len(lines[group[0]].lstrip())
        out: List[Tuple[str, str, int]] = []
        for k in group:
            if len(lines[k]) - len(lines[k].lstrip()) > base:
                continue                # 续行（多条目值）
            m = ATTR_NAME_VALUE.match(lines[k])
            if m:
                out.append((m.group(1).strip(), m.group(2).strip(), k + 1))
        return out

    def _check_attr_segments(self, doc: DocInfo, item: ItemInfo, idx: int) -> None:
        """属性行组段位：治理 →（有则）谱系 →（有则）基线外留置 →（废弃时）废弃登记 → 内容 → 追溯。

        房规单点承载于 `references/coding-system.md` ·《细项定义块形态》与
        《追溯类属性行命名》；本方法只执行校验。废弃登记与基线外留置的值形态一并在此判。
        """
        attrs = self._attr_group(doc, idx)
        if not attrs:
            return                      # 整组缺失属「缺属性行」，不在本方法职责内
        self._check_gov_segment(doc, item, attrs)
        self._check_lineage_segment(doc, item, attrs)
        self._check_outside_baseline_segment(doc, item, attrs)
        self._check_trace_segment(doc, item, attrs)
        self._check_dep_item(doc, item, attrs)
        self._check_deprecation_values(doc, item, attrs)
        self._check_replacement_value(doc, item, attrs)
        self._check_attr_whitelist(doc, item, attrs)
        self._check_typed_enums(doc, item, attrs)

    def _check_attr_whitelist(self, doc: DocInfo, item: ItemInfo,
                              attrs: List[Tuple[str, str, int]]) -> None:
        """属性名 MUST 取自《属性行定义集（封闭）》：固定属性 + 本类型码自有属性。

        白名单外的属性名一律 ERROR：未登记的语义 MUST 改写进正文段（属性行组后空一行，
        形态自由），MUST NOT 自造属性名承载——自造名使该要素脱离机检与跨文档比对。
        """
        own = self.type_attrs.get(item.type_code, ())
        allowed = set(self.fixed_attrs) | set(own)
        hint = "、".join(f"`{n}`" for n in own) if own else "无自有属性"
        for name, _value, lineno in attrs:
            if name in allowed:
                continue
            self.add_issue(
                "ERROR", "属性名未在定义集内",
                f"{doc.path}:{lineno} `{item.code}` 定义块的属性行 `{name}` 未在"
                "《属性行定义集（封闭）》登记；该类型码允许的自有属性为 "
                f"{hint}（固定属性为治理段 / 基线谱系段 / 基线外留置段 / "
                "废弃登记段 / 追溯段）。"
                "未登记的语义 MUST 改写进正文段（属性行组后空一行，形态自由），"
                "MUST NOT 自造属性名")

    def _check_gov_segment(self, doc: DocInfo, item: ItemInfo,
                           attrs: List[Tuple[str, str, int]]) -> None:
        """治理段：`细项状态` / `修订版本号` / `创建日期` / `最后修订日期` MUST 齐备、按序居首。

        `细项状态` 缺失或不在首行报 ERROR（它同时受 `references/status-definitions.md`
        ·《状态即基线》的「承载位 MUST 两处」约束）；其余三行是治理字段，缺失按
        《存量文档迁移》回填，故报 WARNING 不阻断。
        """
        names = [n for n, _v, _l in attrs]
        pos: Dict[str, int] = {}
        for i, n in enumerate(names):
            pos.setdefault(n, i)
        if "细项状态" not in pos:
            self.add_issue("ERROR", "定义块缺细项状态属性行",
                           f"{doc.path}:{item.line} `{item.code}`: 属性行组 MUST 以 "
                           "`- **细项状态**：{值}` 开头——它与清单 / 索引表的状态列同为"
                           "必备承载位，缺任一处即违规")
            return
        anchored = pos["细项状态"] == 0
        if not anchored:
            self.add_issue("ERROR", "细项状态未位于属性行组首行",
                           f"{doc.path}:{attrs[pos['细项状态']][2]} `{item.code}`: "
                           f"`细项状态` 排在第 {pos['细项状态'] + 1} 行（首行是 "
                           f"`{names[0]}`）；治理段 MUST 按 {' / '.join(GOV_SEGMENT)} "
                           "之序位于属性行组最前")
        for want, slot in (("修订版本号", 1), ("创建日期", 2), ("最后修订日期", 3)):
            if want not in pos:
                self.add_issue("WARNING", "治理段缺行",
                               f"{doc.path}:{item.line} `{item.code}`: 属性行组缺 "
                               f"`- **{want}**：…`；治理段四行 MUST 齐备并按序居首，"
                               "存量文档按《存量文档迁移》回填")
            elif not anchored:
                # 首行错位时槽位判定无意义：把 `细项状态` 移回首位，其余自然归槽。
                # 连带报「顺序错乱」会把 1 处笔误放大成多条 ERROR，且后几条不可独立处置。
                continue
            elif pos[want] != slot:
                self.add_issue("ERROR", "治理段顺序错乱",
                               f"{doc.path}:{attrs[pos[want]][2]} `{item.code}`: "
                               f"`{want}` 排在第 {pos[want] + 1} 行，MUST 排在第 "
                               f"{slot + 1} 行（治理段固定序：{' / '.join(GOV_SEGMENT)}）")
        for field, pat, msg in (("修订版本号", REV_VALUE,
                                 "MUST 是单个正整数（新建为 1、每轮解冻 +1、单调不得改小）"),
                                ("创建日期", DATE_VALUE,
                                 "MUST 为 YYYY-MM-DD；细项首次落盘日，此后不得改"),
                                ("最后修订日期", DATE_VALUE,
                                 "MUST 为 YYYY-MM-DD")):
            if field not in pos:
                continue
            val, lineno = attrs[pos[field]][1], attrs[pos[field]][2]
            if val and "{" not in val and val.lower() not in EMPTY_MARKS \
                    and not pat.match(val):
                self.add_issue("WARNING", f"{field}取值非法",
                               f"{doc.path}:{lineno} `{item.code}`: `{field}` "
                               f"'{val[:24]}' {msg}")
        self._check_rev_invariants(doc, item, attrs, pos)

    def _lineage_present(self, val: str) -> bool:
        return bool(val) and "{" not in val and val.lower() not in EMPTY_MARKS

    def _check_lineage_values(self, loc: str, status: str,
                              intro: str, exitv: str,
                              reason: str = "") -> None:
        """基线谱系缓存取值：有则须为 `vX.Y`；`初稿` / 初稿期作废不得带；退出须已废弃。

        缺缓存不报——写入时机是升产品版本，不是定稿。房规见 product-version.md。
        """
        if self._lineage_present(intro) and not VERSION_RE.match(intro):
            self.add_issue("WARNING", "引入版本格式错误",
                           f"{loc}: `引入版本` '{intro[:24]}' 应为产品版本 v主.次（如 v1.0）")
        if self._lineage_present(exitv) and not VERSION_RE.match(exitv):
            self.add_issue("WARNING", "退出版本格式错误",
                           f"{loc}: `退出版本` '{exitv[:24]}' 应为产品版本 v主.次（如 v1.2）")
        stamped = self._lineage_present(intro) or self._lineage_present(exitv)
        if status == "初稿" and stamped:
            self.add_issue("WARNING", "初稿带基线谱系",
                           f"{loc}: `初稿` 从未进入产品基线，MUST NOT 写 `引入版本` / `退出版本`")
        if status == "废弃" and "初稿期作废" in (reason or "") and stamped:
            self.add_issue("WARNING", "初稿期作废带基线谱系",
                           f"{loc}: 初稿期作废从未进入产品基线，MUST NOT 写 `引入版本` / `退出版本`")
        if self._lineage_present(exitv) and status and status != "废弃":
            self.add_issue("WARNING", "退出版本须已废弃",
                           f"{loc}: 有 `退出版本` 则对象须已 `废弃`（当前 `{status}`）")
        if self._lineage_present(exitv) and not self._lineage_present(intro):
            self.add_issue("WARNING", "退出版本缺引入版本",
                           f"{loc}: 已盖 `退出版本` 则 MUST 同时有 `引入版本`")

    def _check_lineage_segment(self, doc: DocInfo, item: ItemInfo,
                               attrs: List[Tuple[str, str, int]]) -> None:
        """基线谱系段：有则紧随治理段，序为 `引入版本` → `退出版本`。"""
        names = [n for n, _v, _l in attrs]
        pos: Dict[str, int] = {}
        for i, n in enumerate(names):
            pos.setdefault(n, i)
        hits = [(i, n) for i, n in enumerate(names) if n in LINEAGE_SEGMENT]
        intro = attrs[pos["引入版本"]][1].strip() if "引入版本" in pos else ""
        exitv = attrs[pos["退出版本"]][1].strip() if "退出版本" in pos else ""
        reason = attrs[pos["废弃原因"]][1].strip() if "废弃原因" in pos else ""
        status = (attrs[pos["细项状态"]][1].strip() if "细项状态" in pos
                  else item.item_status)
        loc = f"{doc.path}:{item.line} `{item.code}`"
        if hits:
            gov_idxs = [pos[n] for n in GOV_SEGMENT if n in pos]
            start = (max(gov_idxs) + 1) if gov_idxs else 0
            misplaced = False
            for k, (i, n) in enumerate(hits):
                if i != start + k:
                    self.add_issue("ERROR", "基线谱系段位置错乱",
                                   f"{doc.path}:{attrs[i][2]} `{item.code}`: `{n}` 排在第 "
                                   f"{i + 1} 行，MUST 紧随治理段（第 {start + 1} 行起）")
                    misplaced = True
                    break
            order = [n for _i, n in hits]
            expect: List[str] = []
            for seg_name in LINEAGE_SEGMENT:
                expect.extend([seg_name] * order.count(seg_name))
            if not misplaced and order != expect:
                self.add_issue("ERROR", "基线谱系段顺序错乱",
                               f"{doc.path}:{attrs[hits[0][0]][2]} `{item.code}`: 谱系段为 "
                               f"{' → '.join(order)}，MUST 为 {' → '.join(expect)}")
        self._check_lineage_values(loc, status, intro, exitv, reason)
        if item.type_code == "PLN" and self._lineage_present(intro):
            self.add_issue(
                "WARNING", "规划项带引入版本",
                f"{loc}: `PLN` 不是产品基线成员，`引入版本` 不表示实现范围；"
                "历史缓存可删除，不强制迁移")

    def _check_outside_baseline_segment(self, doc: DocInfo, item: ItemInfo,
                                        attrs: List[Tuple[str, str, int]]) -> None:
        """基线外留置段：仅当出现 `未入基线原因` 时校验位置与成对；PLN 的建议复审日仍在内容段。"""
        names = [n for n, _v, _l in attrs]
        pos: Dict[str, int] = {}
        for i, n in enumerate(names):
            pos.setdefault(n, i)
        if item.type_code == "PLN":
            if "未入基线原因" in pos:
                self.add_issue(
                    "ERROR", "规划项带未入基线原因",
                    f"{doc.path}:{attrs[pos['未入基线原因']][2]} `{item.code}`: "
                    "`PLN` 永不进产品基线，MUST NOT 写 `未入基线原因`；复审用 PLN 自有"
                    " `建议复审日期`")
            return
        if "未入基线原因" not in pos:
            return
        hits = [(i, n) for i, n in enumerate(names) if n in OUTSIDE_BASELINE_SEGMENT]
        gov_idxs = [pos[n] for n in GOV_SEGMENT if n in pos]
        lin_idxs = [pos[n] for n in LINEAGE_SEGMENT if n in pos]
        start = (max(lin_idxs) + 1) if lin_idxs else (
            (max(gov_idxs) + 1) if gov_idxs else 0)
        misplaced = False
        for k, (i, n) in enumerate(hits):
            if i != start + k:
                self.add_issue(
                    "ERROR", "基线外留置段位置错乱",
                    f"{doc.path}:{attrs[i][2]} `{item.code}`: `{n}` 排在第 "
                    f"{i + 1} 行，MUST 紧随治理段与（有则）谱系段"
                    f"（第 {start + 1} 行起）")
                misplaced = True
                break
        order = [n for _i, n in hits]
        expect: List[str] = []
        for seg_name in OUTSIDE_BASELINE_SEGMENT:
            expect.extend([seg_name] * order.count(seg_name))
        if not misplaced and order != expect:
            self.add_issue(
                "ERROR", "基线外留置段顺序错乱",
                f"{doc.path}:{attrs[hits[0][0]][2]} `{item.code}`: 基线外留置段为 "
                f"{' → '.join(order)}，MUST 为 {' → '.join(expect)}")

    def check_outside_baseline(self) -> None:
        """有意未入基线 / 悬空正式：对照各作用域当前产品基线 items。

        合法性与 `baseline_ops.is_valid_intentional_outside` 共用：仅有效对才排除升版。
        """
        if yaml is None:
            return
        from datetime import date as _date

        scopes = self._scope_dirs_with_product()
        if not scopes:
            return
        for scope, pv, rpath in scopes:
            bpath = find_baseline_dir(scope) / f"{pv}.yaml"
            if not bpath.is_file():
                continue
            try:
                data = load_baseline(bpath)
            except Exception:  # noqa: BLE001
                continue
            in_items: Set[str] = set()
            for it in data.get("items") or []:
                if isinstance(it, dict) and it.get("code"):
                    in_items.add(str(it.get("code")).strip())
            scope_res = scope.resolve()
            for doc in self.docs:
                try:
                    Path(doc.path).resolve().relative_to(scope_res)
                except ValueError:
                    continue
                for item in doc.items:
                    if not item.defined:
                        continue
                    owner = self.item_def_doc.get(item.code)
                    if owner is not None and owner is not doc:
                        continue
                    status = item.item_status or item.def_status or ""
                    attrs = {n: v for n, v, _ in self._attr_group(doc, item.line - 1)}
                    reason = (attrs.get("未入基线原因") or "").strip()
                    review = (attrs.get("建议复审日期") or "").strip()
                    has_reason = outside_attr_present(reason)
                    has_review_text = outside_attr_present(review)
                    loc = f"{doc.path}:{item.line} `{item.code}`"

                    if item.type_code == "PLN":
                        if has_reason:
                            self.add_issue(
                                "ERROR", "规划项带未入基线原因",
                                f"{loc}: `PLN` MUST NOT 写 `未入基线原因`")
                        continue

                    if item.code in in_items:
                        if has_reason or has_review_text:
                            self.add_issue(
                                "WARNING", "基线成员带未入基线字段",
                                f"{loc}: 已在当前基线 `items` 中，MUST NOT 写 "
                                "`未入基线原因` / 有意未入用的 `建议复审日期`；"
                                f"见 {rpath} → baselines/{pv}.yaml")
                        continue

                    if status != "正式":
                        if has_reason or has_review_text:
                            self.add_issue(
                                "WARNING", "非正式细项带未入基线字段",
                                f"{loc}: 仅 `正式` 且有意未入当前基线时才写 "
                                "`未入基线原因` / `建议复审日期`"
                                f"（当前 `{status or '（空）'}`）")
                        continue

                    if is_valid_intentional_outside(reason, review):
                        due = _date.fromisoformat(review)
                        if due < _date.today():
                            self.add_issue(
                                "INFO", "有意未入待复审",
                                f"{loc}: 建议复审日期 {review} 已过，请重新评估——"
                                "纳入基线 / 续留（改原因与日期）/ 废弃设计")
                        continue

                    if has_reason and has_review_text:
                        # 两行都写了但未构成合法有意未入（日期非法等）→ 不得排除，须修
                        self.add_issue(
                            "ERROR", "未入基线建议复审日期格式",
                            f"{loc}: `建议复审日期` '{review[:40]}' MUST 为有效 "
                            "YYYY-MM-DD；无效留置不得当作有意未入排除出基线候选")
                        continue

                    if has_reason or has_review_text:
                        self.add_issue(
                            "WARNING", "有意未入字段不完整",
                            f"{loc}: 有意未入 MUST 同时写有效的 `未入基线原因` 与 "
                            "`建议复审日期`（YYYY-MM-DD）；缺一或占位不可")
                    else:
                        self.add_issue(
                            "WARNING", "悬空正式",
                            f"{loc}: `正式` 不在当前基线 `items`（{pv}），须补 "
                            "`未入基线原因`+`建议复审日期`，或纳入基线，或调整状态/"
                            "叙事；见 product-version · 有意未入基线")

    def _check_rev_invariants(self, doc: DocInfo, item: ItemInfo,
                              attrs: List[Tuple[str, str, int]],
                              pos: Dict[str, int]) -> None:
        """`修订版本号` / `最后修订日期` 与状态、变更记录的一致性不变式。

        房规见 `references/status-definitions.md` ·《细项修订版本号》「状态与修订号
        的一致性（可机检）」：`初稿` → rev **MUST** = 1；`草案` → **MUST** ≥ 2；
        `最后修订日期` **MUST NOT** 晚于本文档 `变更记录` 的最新日期（细项修订必然
        落在某个文档变更轮次内）。

        取值非单一规范形态时跳过（模板占位符、`初稿 / 正式 / 草案 / 废弃` 一类枚举
        示例、非数字 rev）——形态问题已由「取值非法」与状态值校验覆盖，本方法只判
        语义一致性。报 WARNING 不阻断：两个字段本轮新增，存量文档待回填。
        """
        status = attrs[pos["细项状态"]][1].strip()
        if "修订版本号" in pos:
            val, lineno = attrs[pos["修订版本号"]][1].strip(), attrs[pos["修订版本号"]][2]
            if val.isdigit():
                rev = int(val)
                if status == "初稿" and rev != 1:
                    self.add_issue("WARNING", "修订版本号与状态不一致",
                                   f"{doc.path}:{lineno} `{item.code}`: `细项状态` 为 "
                                   f"`初稿` 而 `修订版本号` 为 {rev}；`初稿` = 从未解冻，"
                                   "rev MUST 为 1（递增时机仅 `正式→草案` 解冻与"
                                   " `废弃→草案` 受控复活）")
                elif status == "草案" and rev < 2:
                    self.add_issue("WARNING", "修订版本号与状态不一致",
                                   f"{doc.path}:{lineno} `{item.code}`: `细项状态` 为 "
                                   f"`草案` 而 `修订版本号` 为 {rev}；`草案` 必经解冻或"
                                   "受控复活，rev MUST ≥ 2（进入草案时 +1）")
        if "最后修订日期" in pos:
            val, lineno = attrs[pos["最后修订日期"]][1].strip(), attrs[pos["最后修订日期"]][2]
            m = DATE_IN_TEXT.search(val)
            latest = self._changelog_latest_date(doc) if m else ""
            if m and latest and m.group(0) > latest:
                self.add_issue("WARNING", "最后修订日期晚于变更记录",
                               f"{doc.path}:{lineno} `{item.code}`: `最后修订日期` "
                               f"{m.group(0)} 晚于本文档 `变更记录` 最新日期 {latest}；"
                               "细项修订必然落在某个文档变更轮次内，MUST 补登变更记录"
                               "或修正日期")

    def _check_trace_segment(self, doc: DocInfo, item: ItemInfo,
                             attrs: List[Tuple[str, str, int]]) -> None:
        """追溯段：`出处` → `来源` → `依赖` MUST 居属性行组末尾，且值形态互斥。

        `来源` / `依赖` 的值 MUST 含标准链接，`出处` 的值 MUST NOT 含链接。
        追溯段本身非强制（Trace 要素为 SHOULD，`依赖` 为 MAY），故仅当出现时校验。
        """
        names = [n for n, _v, _l in attrs]
        hits = [(i, n) for i, n in enumerate(names) if n in TRACE_SEGMENT]
        if not hits:
            return
        tail = len(names) - len(hits)   # 追溯段应有的起始下标
        for k, (i, n) in enumerate(hits):
            if i != tail + k:
                self.add_issue("ERROR", "追溯段未位于属性行组末尾",
                               f"{doc.path}:{attrs[i][2]} `{item.code}`: `{n}` 排在第 "
                               f"{i + 1} 行、其后还有 {len(names) - i - 1} 行（如 "
                               f"`{names[i + 1]}`）；追溯段 MUST 置于属性行组末尾，"
                               "MUST NOT 夹在内容段中间")
                break
        order = [n for _i, n in hits]
        # `来源` / `依赖` MAY 多行，故期望序按实际出现次数展开同名项
        expect: List[str] = []
        for seg_name in TRACE_SEGMENT:
            expect.extend([seg_name] * order.count(seg_name))
        if order != expect:
            self.add_issue("ERROR", "追溯段顺序错乱",
                           f"{doc.path}:{attrs[hits[0][0]][2]} `{item.code}`: 追溯段为 "
                           f"{' → '.join(order)}，MUST 为 {' → '.join(expect)}"
                           "（`出处` → `来源` → `依赖`，无则省略）")
        for i, n in hits:
            val, lineno = attrs[i][1], attrs[i][2]
            blank = (not val) or "{" in val or val.lower() in EMPTY_MARKS
            if n in ("来源", "依赖") and not blank and not MD_LINK.search(val):
                self.add_issue("ERROR", f"{n}值缺链接",
                               f"{doc.path}:{lineno} `{item.code}`: `{n}` 的值 "
                               f"'{val[:30]}' MUST 含标准链接；编码依据用 `来源`、"
                               "前提耦合用 `依赖`、自然语言依据用 `出处`，MUST NOT 互换")
            if n == "出处" and val and MD_LINK.search(val):
                self.add_issue("ERROR", "出处值含链接",
                               f"{doc.path}:{lineno} `{item.code}`: `出处` 的值 MUST NOT "
                               "含链接——编码链接 MUST 由 `来源` 或 `依赖` 承载，"
                               "`出处` 只写自然语言")

    def _attr_codes(self, val: str) -> List[str]:
        """从属性行值取出语义编码 token（含文档编码），去重保序。

        Markdown 链接的**目标路径**先剔除：`](./L2-952-x.md#fr-952)` 里的
        `L2-952` 是路径不是被引对象，被引对象由链接文本承载。
        """
        val = MD_LINK.sub(lambda m: m.group(0).replace(m.group(1), "", 1), val)
        out: List[str] = []
        for m in CODE_TOKEN.finditer(val):
            if m.group(1) not in out:
                out.append(m.group(1))
        return out

    def _check_dep_item(self, doc: DocInfo, item: ItemInfo,
                        attrs: List[Tuple[str, str, int]]) -> None:
        """`依赖` 语义：与 `来源`/专名互斥、禁自指、目标须存在、不得指向初稿。

        房规见 coding-system.md ·《追溯类属性行命名》。`依赖` 不豁免依据方向。
        """
        status_of: Dict[str, str] = {}
        defined: Set[str] = set()
        for d in self.docs:
            for it in self._doc_items(d):
                if it.defined and it.item_status:
                    status_of[it.code] = it.item_status
                if it.defined:
                    defined.add(it.code)

        dep_codes: List[Tuple[str, int]] = []
        named_codes: Dict[str, Set[str]] = {n: set() for n in DEP_EXCLUSIVE_ATTRS}
        has_verify = False
        has_source = False
        source_seen = False
        seen_src_self = False
        seen_src_down: Set[str] = set()
        own_rank = LAYER_ORDER.index(doc.layer) if doc.layer in LAYER_ORDER else None
        for name, val, lineno in attrs:
            blank = (not val) or "{" in val or val.lower() in EMPTY_MARKS
            if name == "验证方式" and not blank:
                has_verify = True
            if name == "来源" and not blank:
                for sc in self._attr_codes(val):
                    sc = self.resolve_code(sc)
                    source_seen = True
                    if sc == item.code:
                        if item.item_status != "废弃" and not seen_src_self:
                            seen_src_self = True
                            self.add_issue(
                                "ERROR", "来源自指",
                                f"{doc.path}:{lineno} `{item.code}`: `来源` MUST NOT 指向本细项")
                        continue            # 自指不是依据
                    tdoc = self._code_target_doc(sc)
                    t_rank = (LAYER_ORDER.index(tdoc.layer)
                              if tdoc is not None and tdoc.layer in LAYER_ORDER else None)
                    # 目标不在本作用域或无层级（ADR / REF / EVAL、`SYS-*` 等）视为有效；
                    # 引用是否存在由 check_references 负责
                    if own_rank is None or t_rank is None or t_rank <= own_rank:
                        has_source = True
                    elif item.item_status != "废弃" and sc not in seen_src_down:
                        seen_src_down.add(sc)
                        self.add_issue(
                            "ERROR", "来源指向下层",
                            f"{doc.path}:{lineno} `{item.code}`（{doc.layer}）: `来源` 指向"
                            f"下层对象 `{sc}`（{tdoc.layer}）；`来源` 表达自上而下的派生依据，"
                            "MUST 指向本层或更上层对象（无层级的 ADR / REF / EVAL 与跨作用域依据除外）")
            if blank:
                continue
            codes = [self.resolve_code(c) for c in self._attr_codes(val)]
            if name == "依赖":
                for c in codes:
                    dep_codes.append((c, lineno))
            elif name in named_codes:
                named_codes[name].update(codes)

        if (item.type_code in ("FR", "NFR") and item.item_status == "正式"
                and not has_verify):
            self.add_issue("WARNING", "正式需求缺验证方式",
                           f"{doc.path}:{item.line} `{item.code}`: `细项状态` 为 `正式` "
                           "的 FR / NFR SHOULD 有 `验证方式` 指向 AC；缺行不阻断定稿")
        if (item.type_code in ("FR", "NFR") and item.item_status == "正式"
                and not has_source):
            why = ("`来源` 只指向自身或下层对象，没有有效的上层依据" if source_seen
                   else "缺 `来源`")
            self.add_issue("ERROR", "正式需求缺来源",
                           f"{doc.path}:{item.line} `{item.code}`: `细项状态` 为 `正式` "
                           f"的 FR / NFR MUST 有指向上层依据（本层或更上层、非自身）的 `来源`：{why}；"
                           "`出处` 不能替代。外部资料登记为 REF 再引用，用户反馈 / 访谈等"
                           "先写成 L1 的 SCN / STK / CON")

        seen_dep: Set[str] = set()
        for c, lineno in dep_codes:
            if c == item.code:
                self.add_issue("ERROR", "依赖自指",
                               f"{doc.path}:{lineno} `{item.code}`: `依赖` MUST NOT "
                               "指向本细项")
            if c in seen_dep:
                continue
            seen_dep.add(c)
            if c in named_codes.get("来源", set()):
                self.add_issue("ERROR", "依赖与来源指向同一对象",
                               f"{doc.path}:{lineno} `{item.code}`: `{c}` 同时出现在 "
                               "`来源` 与 `依赖`；派生用 `来源`，前提用 `依赖`，"
                               "MUST NOT 混写")
            for attr_name in DEP_EXCLUSIVE_ATTRS:
                if attr_name == "来源":
                    continue
                if c in named_codes.get(attr_name, set()):
                    self.add_issue("ERROR", "依赖与专名重复",
                                   f"{doc.path}:{lineno} `{item.code}`: `{c}` 已由 "
                                   f"`{attr_name}` 表达，MUST NOT 再写入 `依赖`")
            if not self._is_local_code(c):
                # 他作用域目标：存在性与归属由 `check_system.py`，目标状态与
                # 跨作用域环由系统根只读检查负责；本地不判，避免误报与漏报互换。
                continue
            if c not in defined and c not in self.codes:
                self.add_issue("ERROR", "依赖目标不存在",
                               f"{doc.path}:{lineno} `{item.code}`: `依赖` 指向 `{c}`，"
                               "但该编码无定义位")
            elif status_of.get(c) == "初稿" and item.item_status in ("正式", "草案"):
                self.add_issue("ERROR", "依赖指向初稿",
                               f"{doc.path}:{lineno} `{item.code}`（{item.item_status}）"
                               f"`依赖` 指向仍为 `初稿` 的 `{c}`；`依赖` 是生效前提，"
                               "MUST 先把被依赖项定稿")
            elif status_of.get(c) == "废弃" and item.item_status != "废弃":
                # 废弃细项的历史依赖不回写；活跃细项仍须收口
                self.add_issue("WARNING", "依赖指向废弃细项",
                               f"{doc.path}:{lineno} `{item.code}`: `依赖` 指向已 `废弃` "
                               f"的 `{c}`；作废流程未收口")

        if seen_dep:
            prev = self.dep_forward.get(item.code, [])
            merged = list(prev)
            for c in seen_dep:
                if c not in merged:
                    merged.append(c)
            self.dep_forward[item.code] = merged

    def _check_typed_enums(self, doc: DocInfo, item: ItemInfo,
                           attrs: List[Tuple[str, str, int]]) -> None:
        """NFR `类别`、FR/NFR `优先级`、TC `测试类型` / `测试优先级` 的封闭枚举。"""
        for name, val, lineno in attrs:
            val = val.strip()
            if (not val) or "{" in val:
                continue
            if item.type_code == "NFR" and name == "类别":
                parts = [p.strip() for p in val.split("/") if p.strip()]
                if parts and all(p in NFR_CATEGORIES for p in parts) and "/" in val:
                    continue            # 模板枚举罗列，尚未选定
                if val not in NFR_CATEGORIES:
                    hint = (f"；旧值，建议改为 {NFR_CATEGORY_LEGACY[val]}"
                            "（人工迁移建议，须核对原需求正文）"
                            if val in NFR_CATEGORY_LEGACY else "")
                    self.add_issue("ERROR", "类别取值非法",
                                   f"{doc.path}:{lineno} `{item.code}`: `类别` '{val}' "
                                   "不在封闭枚举 "
                                   f"{' / '.join(NFR_CATEGORIES)} 内{hint}")
            if item.type_code in ("FR", "NFR") and name == "优先级":
                parts = [p.strip() for p in val.split("/") if p.strip()]
                if parts and all(p in FR_NFR_PRIORITY for p in parts) and "/" in val:
                    continue
                if val not in FR_NFR_PRIORITY:
                    self.add_issue("ERROR", "优先级取值非法",
                                   f"{doc.path}:{lineno} `{item.code}`: `优先级` '{val}' "
                                   "MUST 为 " + " / ".join(FR_NFR_PRIORITY))
            if item.type_code == "TC" and name == "测试类型":
                parts = [p.strip() for p in val.split("/") if p.strip()]
                if parts and all(p in TC_TEST_TYPES for p in parts) and "/" in val:
                    continue            # 模板枚举罗列，尚未选定
                if val not in TC_TEST_TYPES:
                    hint = f"；{TC_TEST_TYPE_HINTS[val]}" if val in TC_TEST_TYPE_HINTS else ""
                    self.add_issue("ERROR", "测试类型取值非法",
                                   f"{doc.path}:{lineno} `{item.code}`: `测试类型` '{val}' "
                                   f"不在封闭枚举 {' / '.join(TC_TEST_TYPES)} 内{hint}")
            if item.type_code == "TC" and name == "测试优先级":
                parts = [p.strip() for p in val.split("/") if p.strip()]
                if parts and all(p in FR_NFR_PRIORITY for p in parts) and "/" in val:
                    continue
                if val not in FR_NFR_PRIORITY:
                    self.add_issue("ERROR", "测试优先级取值非法",
                                   f"{doc.path}:{lineno} `{item.code}`: `测试优先级` '{val}' "
                                   "MUST 为 " + " / ".join(FR_NFR_PRIORITY))

    def _check_replacement_value(self, doc: DocInfo, item: ItemInfo,
                                 attrs: List[Tuple[str, str, int]]) -> None:
        """废弃登记字段 `替代方案` 的值 MUST 为标准链接或「无」。

        房规见 `references/item-deprecation.md` ·《标准标记格式》。只写裸编码会让
        引用方跳不到替代细项的定义位，写散文则侵占了 `废弃原因` 的职责——两者都使
        该字段不可机检跟随，故与 `来源` 同族按值形态判定。字段缺失已由「废弃细项
        缺少必需字段」报，本方法只在字段存在时判形态；非废弃细项误写该字段同样校验
        （值形态与状态无关）。
        """
        for name, val, lineno in attrs:
            if name != "替代方案":
                continue
            val = val.strip()
            if (not val) or "{" in val or val.lower() in EMPTY_MARKS:
                return                  # 模板占位符与「无」均合规
            if not MD_LINK.search(val):
                self.add_issue("ERROR", "替代方案值缺链接",
                               f"{doc.path}:{lineno} `{item.code}`: `替代方案` 的值 "
                               f"'{val[:30]}' MUST 为指向替代细项定义位的标准链接"
                               "（带 `#{编码全小写}` 锚点），无替代时填「无」；MUST NOT "
                               "只写裸编码，也 MUST NOT 写替代思路一类的散文（思路归 "
                               "`废弃原因`）")
            return

    def _check_deprecation_values(self, doc: DocInfo, item: ItemInfo,
                                  attrs: List[Tuple[str, str, int]]) -> None:
        """废弃类别 / 废弃原因 / 复活时间 的取值与一致性。

        房规见 `references/item-deprecation.md` ·《废弃类别（封闭枚举）》与
        `references/status-definitions.md` ·《废弃后受控复活》。
        """
        vals: Dict[str, Tuple[str, int]] = {}
        for name, val, lineno in attrs:
            if name in ("废弃类别", "废弃原因", "废弃时间", "复活时间"):
                vals.setdefault(name, (val.strip(), lineno))

        if "废弃类别" in vals:
            val, lineno = vals["废弃类别"]
            if val and "{" not in val and val not in DEPRECATION_CATEGORIES:
                self.add_issue("ERROR", "废弃类别非法",
                               f"{doc.path}:{lineno} `{item.code}`: `废弃类别` '{val[:24]}' "
                               "不在封闭枚举 "
                               f"{' / '.join(DEPRECATION_CATEGORIES)} 内")

        if "废弃原因" in vals:
            val, lineno = vals["废弃原因"]
            if not val:
                self.add_issue("ERROR", "废弃原因为空",
                               f"{doc.path}:{lineno} `{item.code}`: `废弃原因` MUST 非空"
                               "（可为一句话简述）")

        if "复活时间" in vals:
            val, lineno = vals["复活时间"]
            if val and "{" not in val:
                if not DATE_VALUE.match(val):
                    self.add_issue("WARNING", "复活时间格式错误",
                                   f"{doc.path}:{lineno} `{item.code}`: `复活时间` '{val[:24]}' "
                                   "MUST 为 YYYY-MM-DD")
                if "废弃时间" not in vals:
                    self.add_issue("WARNING", "复活时间缺废弃时间",
                                   f"{doc.path}:{lineno} `{item.code}`: 有 `复活时间` "
                                   "则 MUST 同时保留原 `废弃时间`")
                else:
                    dep = vals["废弃时间"][0]
                    if DATE_VALUE.match(dep) and DATE_VALUE.match(val) and val < dep:
                        self.add_issue("WARNING", "复活时间早于废弃时间",
                                       f"{doc.path}:{lineno} `{item.code}`: `复活时间` "
                                       f"{val} 早于 `废弃时间` {dep}")
            if item.item_status == "初稿":
                self.add_issue("WARNING", "初稿带复活时间",
                               f"{doc.path}:{lineno} `{item.code}`: `初稿` 从未进入基线，"
                               "MUST NOT 有 `复活时间`")

    def _check_block_contiguity(self, doc: DocInfo, item: ItemInfo, idx: int) -> None:
        """定义块前三部分 MUST 连续：标题行与属性行组之间不得插入其他内容。

        房规见 `references/coding-system.md` ·《细项定义块形态》。MUST 读
        `raw_lines`——`doc.lines` 已把围栏抹成空行，插在标题与属性行之间的
        mermaid 图会被静默放过。自行跟踪围栏状态，避免把围栏内的行当成标题或
        属性行。

        仅当**属性行组确实排在插入内容之后**时才报（顺序被打断）；若整块根本没有
        属性行组，属「缺属性行」而非顺序问题，不在本方法职责内。
        """
        raw = doc.raw_lines
        hm = HEADING_LINE.match(raw[idx]) if idx < len(raw) else None
        level = len(hm.group(1)) if hm else 0
        fence_char = ""
        fence_len = 0
        insert_kind = ""        # 插入内容的类型（标题行下首个非属性行）
        insert_at = 0
        j = idx + 1
        while j < len(raw):
            line = raw[j]
            if fence_char:      # 围栏内：只找闭合，不参与任何判定
                closer = FENCE_CLOSE.match(line)
                if (closer and closer.group(1)[0] == fence_char
                        and len(closer.group(1)) >= fence_len):
                    fence_char, fence_len = "", 0
                j += 1
                continue
            opener = FENCE.match(line)
            if opener:
                fence_char = opener.group(1)[0]
                fence_len = len(opener.group(1))
                if not insert_kind:
                    insert_kind, insert_at = "图表 / 代码围栏", j + 1
                j += 1
                continue
            if not line.strip():
                j += 1
                continue
            if ATTR_LINE_OK.match(line):
                if insert_kind:
                    self.add_issue(
                        "ERROR", "定义块顺序被打断",
                        f"{doc.path}:{item.line} `{item.code}`: 标题行与属性行组之间插入了"
                        f"{insert_kind}（第 {insert_at} 行起）；定义块前三部分 MUST 连续，"
                        "其间只允许空行——夹在中间会使属性行组的边界不可机检。MUST 把叙述"
                        "与图示移到属性行组之后的正文段")
                return
            sub = HEADING_LINE.match(line)
            if ANCHOR_TAG.match(line) or (sub and level and len(sub.group(1)) <= level):
                return          # 已到下一个定义位 / 同级小节：本块无属性行组，不在此报
            if not insert_kind:
                if sub:
                    insert_kind = "子标题"
                elif line.lstrip().startswith("|"):
                    insert_kind = "表格"
                else:
                    insert_kind = "散文段落"
                insert_at = j + 1
            j += 1

    def _doc_anchors(self, doc: DocInfo) -> Set[str]:
        """文档的可达锚点集合：显式 `<a id>` / `<a name>` ∪ 标题自动 slug。"""
        key = os.path.normpath(doc.path)
        cached = self.anchor_cache.get(key)
        if cached is not None:
            return cached
        out: Set[str] = set()
        for line in doc.lines:      # doc.lines 已屏蔽围栏，围栏内锚点自然不计
            for m in ANCHOR_TAG.finditer(line):
                out.add(m.group(1).strip().lower())
            hm = HEADING_LINE.match(line)
            if hm:
                out.add(heading_slug(hm.group(2)))
        self.anchor_cache[key] = out
        return out

    def check_anchor_reachability(self) -> None:
        """锚点可达性：链接的 `#fragment` MUST 在目标文档的锚点集合中存在。

        只判定**可解析**的目标：同文档锚点，或相对路径能落到本次扫描范围内文档的
        跨文档锚点；含 `{占位符}` 的模板链接、外部 URL、目标不在扫描范围内的链接
        一律跳过（不误报）。`doc.lines` 已屏蔽围栏，行内代码另行剔除，因此示例
        片段不会被当成真链接。
        """
        for doc in self.docs:
            for idx, line in enumerate(doc.lines):
                for m in MD_LINK.finditer(INLINE_CODE.sub("", line)):
                    target = m.group(1)
                    if target.startswith(("http://", "https://", "mailto:", "//")):
                        continue
                    if "{" in target or "}" in target:
                        continue            # 模板占位符，实例化后才成真链接
                    path_part, _, frag = target.partition("#")
                    if not frag:
                        continue            # 无锚点；文件存在性不属本检查
                    if path_part:
                        tgt_path = os.path.normpath(
                            os.path.join(os.path.dirname(doc.path), path_part))
                        tgt = self.doc_by_path.get(tgt_path)
                        if tgt is None:
                            continue        # 目标不在本次扫描范围
                    else:
                        tgt = doc
                    if frag.lower() in self._doc_anchors(tgt):
                        continue
                    self.add_issue(
                        "WARNING", "锚点不可达",
                        f"{doc.path}:{idx + 1}: 链接 `{target}` 的锚点 `#{frag}` 在 "
                        f"{tgt.path} 中无对应目标（既无 `<a id=\"{frag.lower()}\">`，"
                        "也无同名标题 slug）；细项锚点 MUST 由定义块的锚点行提供")

    def check_dec_layer(self) -> None:
        """`DEC` / `TABLE` / `GRAPH` 定义层级：允许 L3 / L4 / L5，不允许在其他层定义。

        与所在文件是否为 ADR 无关；`DEC` 在 L2 时提示改用 FR / NFR。
        """
        allowed = {"L3", "L4", "L5"}
        carrier = {"DEC", "TABLE", "GRAPH"}
        for doc in self.docs:
            if doc.archived or doc.layer not in LAYER_ORDER:
                continue
            if doc.layer in allowed:
                continue
            for item in self._doc_items(doc):
                if (item.type_code not in carrier or not item.defined
                        or item.path != doc.path or item.item_status == "废弃"):
                    continue
                if item.type_code == "DEC" and doc.layer == "L2":
                    self.add_issue(
                        "WARNING", "DEC 定义层级不允许",
                        f"{doc.path}:{item.line} `{item.code}`: `DEC` 不在 L2 定义（允许 L3 / L4 / L5）；"
                        "产品承诺请改用 `FR` / `NFR`，选型类决策可移至 L3（ADR 或概念架构）或 L4/L5")
                else:
                    self.add_issue(
                        "WARNING", f"{item.type_code} 定义层级不允许",
                        f"{doc.path}:{item.line} `{item.code}`: `{item.type_code}` 只在 L3 / L4 / L5 "
                        f"定义，本文档属 {doc.layer}；说明性表/图默认留在所属细项正文，"
                        "满足升码门禁再独立编码")

    def check_item_nesting(self) -> None:
        """细项定义块不可嵌套：更深标题下的定义块落在上一细项正文区间内 → ERROR。

        房规：coding-system.md ·《细项定义块形态》·「细项不可嵌套」。
        """
        for doc in self.docs:
            if doc.archived:
                continue
            defined = [it for it in self._doc_items(doc)
                       if it.defined and it.path == doc.path and it.heading_level > 0]
            if len(defined) < 2:
                continue
            defined.sort(key=lambda it: it.line)
            lines = doc.lines
            for i, outer in enumerate(defined):
                body_end = len(lines) + 1
                for j in range(outer.line, len(lines)):
                    hm = HEADING_LINE.match(lines[j])
                    if not hm:
                        continue
                    if len(hm.group(1)) <= outer.heading_level and (j + 1) != outer.line:
                        body_end = j + 1
                        break
                for inner in defined[i + 1:]:
                    if inner.line >= body_end:
                        break
                    if inner.heading_level > outer.heading_level:
                        self.add_issue(
                            "ERROR", "细项定义块嵌套",
                            f"{doc.path}:{inner.line} `{inner.code}`: 定义块位于 "
                            f"`{outer.code}`（L{outer.line}）正文段内；细项 MUST 扁平并列于"
                            "文档章节下，MUST NOT 嵌套。关系用 `来源` / `依赖` 表达；"
                            "表/图载体用 `TABLE` / `GRAPH` 并列编码")

    def check_type_layer(self) -> None:
        """锁定类型只能在其所回答的那一层定义（越层 → WARNING）。

        房规见 `references/coding-system.md` ·《细项定义层级（MANDATORY）》·「锁定」：
        `FR` / `NFR` / `AC` / `UC` 只在 L2，`GOL` / `MET` 只在 L0，`STK` / `SCN` 只在 L1，
        `PRN` / `CMP` 只在 L3，`IF` / `ACT` / `DOM` 只在 L4，`ALG` / `DDU` 只在 L5，`TC` 只在 L6。
        该规则自 v4.6 起即为 MANDATORY；检查器按 WARNING 报，让存量文档迁移期不被阻断。
        类型码不得就地改——作废后在正确层新建，原编号永不复用。已 `废弃` 的细项无法再
        迁移，不报；`DEC` 的层级另由 `check_dec_layer` 判定；无层级的文档（ADR / EVAL /
        REF / README）不判。
        """
        for doc in self.docs:
            if doc.archived or doc.layer not in LAYER_ORDER:
                continue
            for item in self._doc_items(doc):
                if not item.defined or item.path != doc.path or item.item_status == "废弃":
                    continue
                want = TYPE_LAYER_LOCK.get(item.type_code)
                if want is None or want == doc.layer:
                    continue
                self.add_issue(
                    "WARNING", "类型码定义层级不符",
                    f"{doc.path}:{item.line} `{item.code}`: `{item.type_code}` 只在 {want} 定义，"
                    f"本文档属 {doc.layer}；其他层只引用，MUST NOT 开同类型定义块。"
                    "类型码不得就地改：在正确层新建并作废本项（原编号永不复用）；"
                    "若本句实为设计手段，应作废后改用 `DDU` / `ALG` / `CON` / `RUL` / `IF` / `FLW` / `DEC`")

    def check_scn_coverage(self) -> None:
        """正式 `SCN` 没有任何 FR / NFR 经 `来源` 链（直接或经 UC / 其他需求）承接 → INFO。

        只判「零承接」；承接是否充分（场景关键内容是否都被覆盖）归评审。
        作用域内尚无任何 FR / NFR 时不报（L2 还没开始写，逐条报只是噪音）。
        """
        src_of: Dict[str, Set[str]] = {}
        starts: List[str] = []
        for doc in self.docs:
            if doc.archived:
                continue
            for item in self._doc_items(doc):
                if not item.defined or item.path != doc.path or item.item_status == "废弃":
                    continue
                srcs = src_of.setdefault(item.code, set())
                for name, val, _ in self._attr_group(doc, item.line - 1):
                    if name == "来源":
                        srcs.update(self.resolve_code(c) for c in self._attr_codes(val))
                if item.type_code in ("FR", "NFR"):
                    starts.append(item.code)
        if not starts:
            return
        # 沿 `来源` 链向上追：FR → UC → SCN、FR → FR → SCN 都算承接
        cited: Set[str] = set()
        stack = list(starts)
        while stack:
            for s in src_of.get(stack.pop(), ()):
                if s not in cited:
                    cited.add(s)
                    stack.append(s)
        for doc in self.docs:
            if doc.archived:
                continue
            for item in self._doc_items(doc):
                if (item.type_code != "SCN" or not item.defined or item.path != doc.path
                        or item.item_status != "正式" or item.code in cited):
                    continue
                self.add_issue(
                    "INFO", "场景无需求承接",
                    f"{doc.path}:{item.line} `{item.code}`: 正式 `SCN` 没有任何 FR / NFR 的 "
                    "`来源` 链（含经 UC / 其他需求）追溯到它；确认是否漏写需求，或该场景不在本期范围（后者在场景正文说明）")

    def _item_block(self, doc: DocInfo, code: str) -> str:
        return "\n".join(doc.lines[i - 1] for i in self._own_lines(doc, code, block=True))

    def _changelog_region(self, doc: DocInfo) -> Set[int]:
        """`变更记录` 小节覆盖的行号（1-based），含标题与表格。"""
        start = self._changelog_start(doc)
        if start is None:
            return set()
        hm = re.match(r"^\s{0,3}(#{1,6})\s+", doc.lines[start])
        level = len(hm.group(1)) if hm else 6
        end = len(doc.lines)
        for j in range(start + 1, len(doc.lines)):
            m = re.match(r"^\s{0,3}(#{1,6})\s+", doc.lines[j])
            if m and len(m.group(1)) <= level:
                end = j
                break
        return set(range(start + 1, end + 1))

    def _historical_lines(self, doc: DocInfo) -> Set[int]:
        """历史内容行号（1-based）：`变更记录` 与已 `废弃` 细项定义块。

        这两处的引用与标题是既有历史：目标后来改名或废弃时不回写旧记录，
        因此不参与引用完整性、标题一致性与「活跃引用废弃对象」判定。
        废弃登记字段的取值校验、治理段与属性行结构检查仍独立执行。
        """
        out = self._changelog_region(doc)
        for item in self._doc_items(doc):
            if item.item_status != "废弃" or not item.defined or item.path != doc.path:
                continue
            out |= self._own_lines(doc, item.code, block=True, rows=False)
        return out

    def _own_lines(self, doc: DocInfo, code: str, block: bool = False,
                   rows: bool = True) -> Set[int]:
        """返回该编码在本文内“属于自己”的行号（1-based）：定义位及其正文块、
        以及表格中以该编码为首列的登记行；用于区分“引用”与“自身定义/登记”。"""
        out: Set[int] = set()
        lines = doc.lines
        for i, line in enumerate(lines):
            if block and self._heading_code(line) == code:
                level = len(line) - len(line.lstrip("#"))
                out.add(i + 1)
                for j in range(i + 1, len(lines)):
                    nm = re.match(r"^\s{0,3}(#{1,6})\s+", lines[j])
                    if nm and len(nm.group(1)) <= level:
                        break
                    out.add(j + 1)
                continue
            if rows and line.lstrip().startswith("|"):
                cells = split_row(line)
                for cell in cells[:2]:
                    if self._split_code(cell)[0] == code:
                        out.add(i + 1)
                        break
        return out

    def check_deprecation(self) -> None:
        """废弃处理规范性：细项废弃（原地）与文档废弃（两阶段）。

        整份 `废弃` MUST 以全部细项已 `废弃` 为前置（缺状态视为未废弃）；
        否则 ERROR「废弃文档仍含未废弃细项」。非细项正文本版不 ERROR。
        """
        deprecated_doc_codes: Set[str] = set()
        deprecated_item_codes: Set[str] = set()

        for doc in self.docs:
            # ---- 文档级废弃（状态精确等于 废弃）----
            if doc.status == "废弃":
                if doc.doc_code:
                    deprecated_doc_codes.add(doc.doc_code)
                text = "\n".join(doc.lines)
                missing_doc_fields: List[str] = [
                    f for f in ("废弃时间", "废弃类别", "废弃原因", "替代方案", "影响范围")
                    if f not in text]
                archive_field = "建议归档日期" if "建议归档日期" in text else (
                    "建议移除日期" if "建议移除日期" in text else "")
                if not doc.archived and not archive_field:
                    missing_doc_fields.append("建议归档日期")
                if archive_field == "建议移除日期":
                    self.add_issue("INFO", "废弃字段名待迁移",
                                   f"{doc.path}: `建议移除日期` 应改名为 `建议归档日期`"
                                   "（到期只归档入 deprecated/，不删除）")
                live = []
                for item in self._doc_items(doc):
                    if item.path != doc.path:
                        continue
                    st = item.item_status or ""
                    if st != "废弃":
                        live.append(f"{item.code}（{st or '缺细项状态'}）")
                if live:
                    shown = ", ".join(live[:8]) + ("…" if len(live) > 8 else "")
                    self.add_issue("ERROR", "废弃文档仍含未废弃细项",
                                   f"{doc.path}: 文档 `状态` 为 `废弃`，但细项尚未全部 "
                                   f"`废弃`：{shown}。整份废弃 MUST 自底向上——"
                                   "先按细项流程作废或把仍生效内容迁出；"
                                   "误标时 MUST 恢复文档状态，MUST NOT 为废文档而批量改细项状态")
                if missing_doc_fields:
                    self.add_issue("ERROR", "废弃文档缺少必需字段",
                                   f"{doc.path}: 缺少 {'、'.join(missing_doc_fields)}")
                cat = (doc.meta.get("废弃类别") or "").strip()
                if cat and "{" not in cat and cat not in DEPRECATION_CATEGORIES:
                    self.add_issue("ERROR", "废弃类别非法",
                                   f"{doc.path}: `废弃类别` '{cat[:24]}' 不在封闭枚举 "
                                   f"{' / '.join(DEPRECATION_CATEGORIES)} 内")
                reason = (doc.meta.get("废弃原因") or "").strip()
                if "废弃原因" in text and (not reason or reason.lower() in EMPTY_MARKS):
                    self.add_issue("ERROR", "废弃原因为空",
                                   f"{doc.path}: `废弃原因` MUST 非空（可为一句话简述）")
                rv = (doc.meta.get("复活时间") or "").strip()
                dep = (doc.meta.get("废弃时间") or "").strip()
                if rv and "{" not in rv:
                    if not DATE_VALUE.match(rv):
                        self.add_issue("WARNING", "复活时间格式错误",
                                       f"{doc.path}: `复活时间` '{rv[:24]}' "
                                       "MUST 为 YYYY-MM-DD")
                    elif DATE_VALUE.match(dep) and rv < dep:
                        self.add_issue("WARNING", "复活时间早于废弃时间",
                                       f"{doc.path}: `复活时间` {rv} 早于 "
                                       f"`废弃时间` {dep}")
                m = re.search(r"建议(?:归档|移除)日期[^0-9]*(\d{4}-\d{2}-\d{2})", text)
                if m and not doc.archived:
                    try:
                        d = datetime.strptime(m.group(1), "%Y-%m-%d").date()
                        if d < datetime.now().date():
                            self.add_issue("INFO", "废弃文档可归档",
                                           f"{doc.path}: 已过建议归档日期 {m.group(1)}，"
                                           "可归档入本作用域 deprecated/（只归档不删除）")
                    except ValueError:
                        self.add_issue("WARNING", "建议归档日期格式错误",
                                       f"{doc.path}: '{m.group(1)}' 非 YYYY-MM-DD")
            else:
                text = "\n".join(doc.lines)
                if "复活时间" in text or (doc.meta.get("复活时间") or "").strip():
                    if "本文档已废弃" in text:
                        self.add_issue("ERROR", "复活后仍保留废弃横幅",
                                       f"{doc.path}: 文档已不在 `废弃` 状态，"
                                       "MUST 删除顶部「本文档已废弃」横幅与标题删除线")
                    if "废弃时间" not in text:
                        self.add_issue("WARNING", "文档复活缺废弃时间",
                                       f"{doc.path}: 有 `复活时间` 则 MUST 保留原 "
                                       "`废弃时间` 与废弃登记")
                    if (doc.meta.get("退出版本") or "").strip():
                        self.add_issue("WARNING", "复活后仍带退出版本",
                                       f"{doc.path}: 复活后 MUST 清空 `退出版本`，"
                                       "待下次立新基线时按成员归属回写")

            # ---- 细项级废弃 ----
            for i, line in enumerate(doc.lines):
                if line.lstrip().startswith("#") and "~~已废弃~~" in line:
                    code = self._heading_code(line)
                    block = self._item_block(doc, code) if code else line
                    missing = [f for f in ("细项状态", "废弃时间", "废弃类别",
                                           "废弃原因", "替代方案")
                               if f not in block]
                    if missing:
                        self.add_issue("ERROR", "废弃细项缺少必需字段",
                                       f"{doc.path}:{i + 1} {code or '未知编码'} 缺少 "
                                       f"{'、'.join(missing)}")
                    if code:
                        deprecated_item_codes.add(code)

            for item in doc.items:
                if item.item_status == "废弃":
                    deprecated_item_codes.add(item.code)
                    if not item.defined:
                        continue
                    block = self._item_block(doc, item.code)
                    if not block:
                        continue
                    missing = [f for f in ("废弃时间", "废弃类别", "废弃原因",
                                           "替代方案") if f not in block]
                    if missing:
                        self.add_issue("ERROR", "废弃细项缺少必需字段",
                                       f"{doc.path}:{item.line} {item.code} 缺少 "
                                       f"{'、'.join(missing)}")
                if item.item_status and item.item_status != "废弃":
                    for i, line in enumerate(doc.lines):
                        # 用定义位取码而非子串包含：`FR-930` 是 `NFR-930` 的子串
                        if line.lstrip().startswith("#") \
                                and self._heading_code(line) == item.code \
                                and "~~已废弃~~" in line:
                            self.add_issue("WARNING", "细项废弃标记与状态不一致",
                                           f"{doc.path}: {item.code} 标题带 `~~已废弃~~` "
                                           f"但 `细项状态` 为 '{item.item_status}'")
                            break

        # 引用完整性：活跃文档引用已废弃对象却未标注
        targets = deprecated_doc_codes | deprecated_item_codes
        patterns = {code: re.compile(r"(?<![0-9A-Za-z_-])" + re.escape(code)
                                     + r"(?![0-9A-Za-z-])") for code in targets}
        for doc in self.docs:
            if doc.archived or doc.status == "废弃":
                continue
            reported: Set[str] = set()
            own = {code: self._own_lines(doc, code, block=True) for code in patterns}
            historical = self._historical_lines(doc)
            for lineno, line in enumerate(doc.lines, 1):
                if lineno in historical:
                    continue            # 历史正文与变更记录不算活跃引用
                for code, pat in sorted(patterns.items()):
                    if code == doc.doc_code or code in reported or not pat.search(line):
                        continue
                    if lineno in own[code] or "~~" in line:
                        continue
                    # 行内已标注废弃 / 作废（如 `变更记录` 里的登记行，规范本就要求记入）
                    # 不算「把已废弃对象当活对象引用」
                    if "废弃" in line or "作废" in line:
                        continue
                    reported.add(code)
                    self.add_issue("WARNING", "活跃文档引用已废弃对象",
                                   f"{doc.path}:{lineno} 引用了已废弃的 {code}，"
                                   "应改指替代细项或同步标注废弃")

    def check_draft_finalization(self) -> None:
        """状态即基线：仍为 `初稿` / `草案` 的文档与细项给出定稿提醒（INFO，不阻断）。"""
        for doc in self.docs:
            if doc.archived:
                continue
            if doc.status == "初稿":
                self.add_issue("INFO", "文档待定稿",
                               f"{doc.path}: 状态为 '初稿'，稳定后请经确认定稿"
                               "（初稿→正式，不加修订号）" + NOT_IMPL_BASIS)
            elif doc.status == "草案":
                self.add_issue("INFO", "草案待定稿",
                               f"{doc.path}: 状态为 '草案'（已从 `正式` 解冻），修订完成后请定稿"
                               "（草案→正式，沿用当前修订号）；放弃本轮须在草案期内改正文再定稿，"
                               "或走 `草案→废弃`，修订号不得改回解冻前" + NOT_IMPL_BASIS)
            pending = sorted({item.code for item in self._doc_items(doc)
                              if item.item_status in ("", "初稿", "草案")})
            if pending:
                shown = ", ".join(pending[:30]) + (" ..." if len(pending) > 30 else "")
                self.add_issue("INFO", "细项待定稿",
                               f"{doc.path}: 仍为 '初稿'/'草案' 的细项（缺字段按 `变更记录` "
                               f"判定）：{shown}" + NOT_IMPL_BASIS)

    def check_status_gating(self) -> None:
        """层级门控：解冻自顶向下、定稿自底向上。

        房规见 `references/status-definitions.md` ·《层级门控》：
        - 解冻方向：细项解冻（`正式→草案`）MUST 先解冻所在文档，故「细项 `草案`
          而文档 `正式`」是结构违规（ERROR）。
        - 定稿方向：文档定稿 MUST 以「全部细项 ∈ {`正式`, `废弃`}」为前置，未满足时
          MUST 列出并提示用户确认（WARNING，人可确认后放行）。
        - 整份废止：文档 `→废弃` MUST 以全部细项已 `废弃` 为前置；实现在
          `check_deprecation`（ERROR「废弃文档仍含未废弃细项」）。非细项正文本版不 ERROR。

        只针对**定义位**（`item.defined`）：登记视图 / 索引行不承载定义，重复计会
        造成同一细项多次报告。缺 `细项状态` 者不参与判定（已由治理段校验报缺行）。
        """
        for doc in self.docs:
            if doc.archived or doc.status != "正式":
                continue
            own = [it for it in self._doc_items(doc)
                   if it.defined and it.path == doc.path]
            drafts = sorted({it.code for it in own if it.item_status == "草案"})
            if drafts:
                shown = ", ".join(drafts[:20]) + (" ..." if len(drafts) > 20 else "")
                self.add_issue("ERROR", "细项草案而文档正式",
                               f"{doc.path}: 文档状态为 `正式`，但细项 {shown} 为 `草案`；"
                               "解冻 MUST 自顶向下——细项 `正式→草案` 前 MUST 先解冻所在"
                               "文档（文档修订号在此 +1），或把细项定稿 / 作废")
            pending = sorted({it.code for it in own
                              if it.item_status in ("初稿", "草案")})
            if pending:
                shown = ", ".join(pending[:20]) + (" ..." if len(pending) > 20 else "")
                self.add_issue("WARNING", "文档定稿前置未满足",
                               f"{doc.path}: 文档状态为 `正式`，但仍有细项未定稿：{shown}；"
                               "定稿 MUST 自底向上——文档 `→正式` MUST 以全部细项 "
                               "`细项状态` ∈ {正式, 废弃} 为前置；向已 `正式` 的文档新增细项"
                               "同受门控，MUST 先解冻文档")

    def check_dependency_direction(self) -> None:
        """依据方向门控：`正式` / `草案` 细项 MUST NOT 依据 `初稿` 细项。

        房规见 `references/status-definitions.md` ·《层级门控》。`初稿` 的标题与业务
        含义仍可改，据它定稿等于把基线建在流沙上（WARNING，与「文档定稿前置未满足」
        同级，人可确认后放行）。

        排除三类行：
        - 定义位标题行（本项自身，不是依据）；
        - **`出处` / `来源` 与记录型字段的值**（`DEP_EXEMPT_ATTR`）：`PLN-001 落实记录 → FR-033` 与
          `FR-033 来源 → PLN-001` 若同受约束，互相回指的两项会谁都定不了稿。豁免只覆盖
          该属性行及其**缩进续行**；`依赖` 不在豁免名单，由 `_check_dep_item` 以 ERROR
          专检指向初稿（本扫描跳过 `依赖` 行以免 WARNING 重复）；
        - 表格中以本项编码为首列的登记行（本项的登记视图，不是依据）。

        只针对**定义位**（`item.defined`），与 `check_status_gating` 同口径。
        """
        status_of: Dict[str, str] = {}
        for doc in self.docs:
            for it in self._doc_items(doc):
                if it.defined and it.item_status:
                    status_of[it.code] = it.item_status

        for doc in self.docs:
            if doc.archived:
                continue
            for it in self._doc_items(doc):
                if not (it.defined and it.path == doc.path):
                    continue
                if it.item_status not in ("正式", "草案"):
                    continue
                hits: Dict[str, int] = {}
                exempt = -1               # >=0：正处在豁免字段的缩进续行中，值 = 该属性行的缩进
                prev = 0
                for lineno in sorted(self._own_lines(doc, it.code, block=True)):
                    line = doc.lines[lineno - 1]
                    if lineno != prev + 1:
                        exempt = -1       # 行号不连续（如别处的登记行），不继承段状态
                    prev = lineno
                    if self._heading_code(line) == it.code:
                        exempt = -1
                        continue
                    if DEP_EXEMPT_ATTR.match(line) or DEP_OWN_ATTR.match(line):
                        exempt = len(line) - len(line.lstrip())
                        continue
                    if exempt >= 0:
                        if not line.strip():
                            continue      # 空行不断定，等下一个非空行再判归属
                        if len(line) - len(line.lstrip()) > exempt:
                            continue      # 缩进更深的续行（嵌套列表 / 折行值），仍属该字段
                        exempt = -1       # 缩进回落：已进入正文段，本行照常判
                    if line.lstrip().startswith("|"):
                        cells = split_row(line)
                        if any(self._split_code(c)[0] == it.code for c in cells[:2]):
                            continue
                    for m in CODE_TOKEN.finditer(line):
                        ref = m.group(1)
                        if ref != it.code and status_of.get(ref) == "初稿":
                            hits.setdefault(ref, lineno)
                if hits:
                    shown = ", ".join(f"{c}（:{ln}）" for c, ln in sorted(hits.items())[:8])
                    self.add_issue("WARNING", "正式或草案细项依据初稿细项",
                                   f"{doc.path}: `{it.code}`（{it.item_status}）依据仍为 `初稿` 的 "
                                   f"{shown}；`初稿` 的标题与业务含义仍可改，据它定稿等于把基线"
                                   "建在流沙上——MUST 先定稿被依据项，或与之在同一修订"
                                   "轮次内一并定稿（引用互指不是 `依赖` 环），或移除该依据")

    def check_layer_references(self) -> None:
        """层级引用关系：下层文档应引用上层文档编码。"""
        layer_order = LAYER_ORDER
        for doc in self.docs:
            if not doc.layer or doc.layer == "L0" or doc.archived:
                continue
            expected_parents = layer_order[:layer_order.index(doc.layer)]
            text = "\n".join(doc.lines)
            if not any(re.search(rf"{p}-\d{{3}}", text) for p in expected_parents):
                self.add_issue("INFO", "缺少上级引用",
                               f"{doc.path} 未引用任何上层文档编码（{'/'.join(expected_parents)}）")

    # ------------------------------------------------- 锁定矩阵与 REF 时效

    def _def_title(self, doc: DocInfo, code: str) -> str:
        """取该编码在本文定义位的标题文本（标题锁定校验用）。"""
        for i, line in enumerate(doc.lines):
            if self._heading_code(line) != code:
                continue
            hm = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", line)
            if hm:
                text = re.sub(r"^(?:~~[^~]*~~|\[[^\]]*\]\s*)+", "", hm.group(1)).strip()
            else:
                bm = ITEM_BOLD_DEF.match(line)
                text = line[bm.end():] if bm else ""
            # 只剥精确的废弃标记；一般删除线属于标题本体
            text = re.sub(r"\s*~~已废弃~~\s*$", "", text).strip()
            text = re.sub(r"^" + PROJECT_PREFIX + r"[A-Z]{1,5}[0-9]?-\d{2,4}\s*[:\uff1a\-\u2014]?\s*", "", text)
            return norm(text)
        return ""

    def check_title_lock(self) -> None:
        """锁定矩阵·标题：引用处标题 MUST 与定义位一致。

        `初稿` 期改标题 MUST 先扫描全部引用处并同步（`--refs CODE` 可反查）；
        `正式` / `草案` / `废弃` 期标题锁定：非语义维护走维护性变更
        （`N（维护）` 行），实质变更 MUST 先废弃再新建编码。
        """
        titles: Dict[str, Tuple[str, str]] = {}
        for doc in self.docs:
            for item in doc.items:
                if not item.defined or item.code in titles:
                    continue
                title = self._def_title(doc, item.code)
                if title and "{" not in title:
                    titles[item.code] = (title, f"{doc.path}:{item.line}")
        if not titles:
            return
        for doc in self.docs:
            if doc.archived:
                continue
            historical = self._historical_lines(doc)
            reported: Set[Tuple[str, str]] = set()
            for lineno, line in enumerate(doc.lines, 1):
                if lineno in historical:
                    continue
                for m in TITLE_LINK.finditer(line):
                    code, raw_title = m.group(1), norm(m.group(2))
                    if code not in titles or not raw_title or "{" in raw_title:
                        continue
                    expect, site = titles[code]
                    if raw_title == expect or (code, raw_title) in reported:
                        continue
                    reported.add((code, raw_title))
                    self.add_issue("WARNING", "引用标题与定义标题不一致",
                                   f"{doc.path}:{lineno} 引用 {code} 写作「{raw_title}」，"
                                   f"定义位为「{expect}」（{site}）；`初稿` 期改标题 MUST 同步"
                                   "全部引用处；`正式` / `草案` / `废弃` 期标题锁定，"
                                   "非语义维护 MUST 走维护性变更（`N（维护）` 行），"
                                   "实质变更 MUST 先废弃再新建编码")

    def check_ref_freshness(self) -> None:
        """REF 时效字段齐备性与复查周期：超期未核验提示复核（WARNING，不阻断）。"""
        required = ("来源版本", "获取日期", "最近核验日期", "复查周期")
        for doc in self.docs:
            if not doc.doc_code.startswith("REF-") or doc.archived or doc.status == "废弃":
                continue
            fields: Dict[str, str] = {}
            for line in doc.lines:
                m = REF_FIELD.match(line)
                if m and m.group(1) not in fields:
                    fields[m.group(1)] = norm(m.group(2))
            missing = [f for f in required if not fields.get(f) or "{" in fields.get(f, "")]
            if missing:
                self.add_issue("WARNING", "REF 时效字段缺失",
                               f"{doc.path}: 缺少 {'、'.join(missing)}"
                               "（记录型字段，用于评估资料是否过期；不参与冻结）")
            last = fields.get("最近核验日期", "")
            months = parse_review_period(fields.get("复查周期", ""))
            m = re.search(r"(\d{4}-\d{2}-\d{2})", last)
            if not m or months is None:
                continue
            try:
                base = datetime.strptime(m.group(1), "%Y-%m-%d").date()
            except ValueError:
                self.add_issue("WARNING", "REF 日期格式错误",
                               f"{doc.path}: `最近核验日期` '{last}' 非 YYYY-MM-DD")
                continue
            due = add_months(base, months)
            if due < datetime.now().date():
                self.add_issue("WARNING", "REF 需复核",
                               f"{doc.path}: 最近核验 {m.group(1)} + 复查周期 "
                               f"'{fields.get('复查周期')}' 已于 {due.isoformat()} 到期，"
                               "请核验来源是否仍有效并更新 `最近核验日期`")

    # ------------------------------------------------------------- PLN 闭环

    def _codes_in(self, text: str) -> List[str]:
        """从一段文本里取出全部已知的**细项**编码（不含文档编码）。"""
        out: List[str] = []
        for m in re.finditer(
                r"(" + PROJECT_PREFIX + r"[A-Z]{1,5}[0-9]?-\d{2,4})(?![0-9A-Za-z])", text):
            code, t, _n = self._split_code(m.group(1))
            if code and t in self.type_codes and code not in out:
                out.append(code)
        return out

    def _pln_field(self, code: str, field: str) -> str:
        """跨文档取 PLN 的记录型字段值：定义块属性行优先，其次登记表同名列。

        PLN 的定义块在所属层级文档（默认 L2），而 `建议复审日期` 也可能只填在
        规划总览的登记表里，因此两边都要看。
        """
        fallback = ""
        for doc in self.docs:
            for i in sorted(self._own_lines(doc, code, block=True)):
                m = PLN_FIELD.match(doc.lines[i - 1])
                if m and m.group(1) == field and norm(m.group(2)):
                    return norm(m.group(2))
            for _h, header, rows in iter_tables(doc.lines):
                c_code = col_index(header, "编码", "PLN 编码")
                c_field = col_index(header, field)
                if c_code is None or c_field is None:
                    continue
                for _r, cells in rows:
                    if (c_code < len(cells) and c_field < len(cells)
                            and self._split_code(cells[c_code])[0] == code
                            and norm(cells[c_field]) and not fallback):
                        fallback = norm(cells[c_field])
        return fallback

    def _pln_targets(self, code: str) -> List[str]:
        """取 PLN 的落实目标编码：`落实记录` 段内的编码 + 登记表同名列（含「落实为」）。"""
        out: List[str] = []
        for doc in self.docs:
            lines = doc.lines
            armed = False
            for i in sorted(self._own_lines(doc, code, block=True)):
                line = lines[i - 1]
                m = PLN_FIELD.match(line)
                if m and m.group(1) == "落实记录":
                    armed = True
                    out += self._codes_in(m.group(2))
                    continue
                if armed:
                    if (BOLD_ATTR_ANY.match(line) or line.lstrip().startswith("|")
                            or re.match(r"^\s{0,3}#{1,6}\s+", line)):
                        armed = False
                    else:
                        out += self._codes_in(line)
            for _h, header, rows in iter_tables(lines):
                c_code = col_index(header, "编码", "PLN 编码")
                c_land = col_index(header, "落实记录", "落实为")
                if c_code is None or c_land is None:
                    continue
                for _r, cells in rows:
                    if (c_code < len(cells) and c_land < len(cells)
                            and self._split_code(cells[c_code])[0] == code):
                        out += self._codes_in(cells[c_land])
        uniq: List[str] = []
        for c in out:
            if not c.startswith("PLN-") and c not in uniq:
                uniq.append(c)
        return uniq

    def check_pln_closure(self) -> None:
        """PLN 闭环：`落实情况` 与 `落实记录` 一致，未落实者有复审兜底，已落实者被回指。

        `细项状态` 与 `落实情况` **正交**：状态只表达想法记录自身的生命周期
        （定论即 `正式`，与是否已展开无关），是否已展开由 `落实情况` 表达。
        房规见 `references/type-profiles.md` ·《规划项生命周期》。
        """
        done: Set[str] = set()
        for doc in self.docs:
            if doc.archived:
                continue
            for item in doc.items:
                if item.type_code != "PLN" or item.code in done:
                    continue
                owner = self.item_def_doc.get(item.code)
                if owner is not None and owner is not doc:
                    continue        # 只在定义位判定，避免登记视图重复报告
                done.add(item.code)
                if self._pln_landed(doc, item):
                    self._check_pln_landing(doc, item)
                elif item.item_status != "废弃":
                    self._check_pln_review(doc, item)

    def _pln_landed(self, doc: DocInfo, item: ItemInfo) -> bool:
        """判定 PLN 是否已落实。

        `落实情况` 是显式判据（封闭值域 `未落实` / `已落实`）。缺字段、占位符或
        值非法时退回按 `落实记录` 是否指向目标细项推断，并提示补齐——存量文档
        迁移期不阻断。
        """
        where = f"{doc.path}:{item.line} `{item.code}`"
        val = self._pln_field(item.code, "落实情况") or ""
        if val.startswith("已落实"):
            return True
        if val.startswith("未落实"):
            return False
        targets = self._pln_targets(item.code)
        inferred = "已落实" if targets else "未落实"
        if not val or "{" in val or val.strip().lower() in EMPTY_MARKS:
            self.add_issue("INFO", "PLN 缺落实情况",
                           f"{where}: MUST 补 `落实情况`（`未落实` / `已落实`）——它是「想法是否"
                           "已全部展开」的显式终局判据，与 `细项状态` 正交；本轮暂按 `落实记录` "
                           f"推断为「{inferred}」")
        else:
            self.add_issue("WARNING", "PLN 落实情况取值非法",
                           f"{where}: `落实情况` '{val}' 不在封闭值域 "
                           f"{' / '.join(PLN_LANDING_VALUES)} 内；本轮暂按 `落实记录` "
                           f"推断为「{inferred}」")
        return bool(targets)

    def _check_pln_review(self, doc: DocInfo, item: ItemInfo) -> None:
        """未落实的 PLN：`建议复审日期` 必填；已到期则提示重新评估（INFO，不阻断）。"""
        where = f"{doc.path}:{item.line} `{item.code}`"
        raw = self._pln_field(item.code, "建议复审日期")
        if not raw or "{" in raw or raw.strip().lower() in EMPTY_MARKS:
            self.add_issue("INFO", "PLN 缺建议复审日期",
                           f"{where}: `落实情况` 为 `未落实` 且 `细项状态` 非 `废弃`，"
                           "MUST 填 `建议复审日期` 作为复审兜底")
            return
        m = re.search(r"(\d{4}-\d{2}-\d{2})", raw)
        if not m:
            self.add_issue("INFO", "PLN 建议复审日期格式",
                           f"{where}: `建议复审日期` '{raw}' 非 YYYY-MM-DD")
            return
        try:
            due = datetime.strptime(m.group(1), "%Y-%m-%d").date()
        except ValueError:
            self.add_issue("INFO", "PLN 建议复审日期格式",
                           f"{where}: `建议复审日期` '{m.group(1)}' 不是有效日期")
            return
        if due < datetime.now().date():
            self.add_issue("INFO", "PLN 待复审",
                           f"{where}: 建议复审日期 {m.group(1)} 已过，请重新评估——"
                           "展开为具体细项（置 `落实情况：已落实` 并写 `落实记录`）、"
                           "延后（更新日期）或 `废弃`")

    def _check_pln_landing(self, doc: DocInfo, item: ItemInfo) -> None:
        """`已落实` 的 PLN：`落实记录` 非空，且每个目标细项的定义块回指本 PLN。"""
        where = f"{doc.path}:{item.line} `{item.code}`"
        targets = self._pln_targets(item.code)
        if not targets:
            self.add_issue("ERROR", "已落实但无落实记录",
                           f"{where}: `落实情况` 为 `已落实`，但 `落实记录` 未指向任何目标"
                           "细项——`已落实` MUST 有非空 `落实记录`；尚在分批展开者应为"
                           " `未落实`（`落实记录` MAY 先记过程条目）")
            return
        for t in targets:
            tdoc = self.item_def_doc.get(t)
            if tdoc is None:
                continue            # 目标不在本次扫描范围，不误报
            if item.code not in self._item_block(tdoc, t):
                self.add_issue("WARNING", "落实目标未回指 PLN",
                               f"{tdoc.path}: `{t}` 的定义块缺 `来源` 回指 "
                               f"`{item.code}`，双向追溯断裂")

    # ------------------------------------------------------------- 引用反查

    def _related_codes(self, code: str) -> List[str]:
        """反查目标：原码 + 同作用域的简写 / 位宽变体（跨项目不做猜测）。"""
        codes = {code}
        target = self._code_target_doc(code)
        key = self._code_key(code)
        if key[0]:
            for c in self._code_index().get(key, set()):
                if c == code:
                    continue
                t = self._code_target_doc(c)
                if target is not None and t is not None:
                    if Path(t.path).resolve().parent == Path(target.path).resolve().parent:
                        codes.add(c)
                elif code not in self.code_to_doc and code not in self.item_def_doc:
                    codes.add(c)
        return sorted(codes, key=len, reverse=True)

    def find_references(self, code: str) -> List[Tuple[str, int, str, str]]:
        """反查某编码的全部出现位置：[(文件, 行号, 定义/登记|引用, 原文)]。

        同时命中同作用域的编码简写与非补零写法。改标题与作废前 MUST 先执行本
        反查，并一并修改全部引用处。
        """
        codes = self._related_codes(code)
        alternation = "|".join(re.escape(c) for c in codes)
        pat = re.compile(r"(?<![0-9A-Za-z_-])(?:" + alternation
                         + r")(?![0-9A-Za-z])")
        out: List[Tuple[str, int, str, str]] = []
        for doc in self.docs:
            own: Set[int] = set()
            for c in codes:
                own |= self._own_lines(doc, c, block=True)
            for lineno, line in enumerate(doc.raw_lines, 1):
                m = pat.search(line)
                if not m:
                    continue
                if lineno not in own:
                    kind = "引用" if m.group(0) == code else "引用（简写）"
                else:
                    kind = "登记" if line.lstrip().startswith("|") else "定义"
                out.append((doc.path, lineno, kind, line.strip()))
        return out

    def collect_dep_graph(self) -> None:
        """从定义块 `依赖` 行重建正向边（`--refs` 与环检测共用）。"""
        self.dep_forward = {}
        for doc in self.docs:
            if doc.archived:
                continue
            for it in self._doc_items(doc):
                if not (it.defined and it.path == doc.path):
                    continue
                attrs = self._attr_group(doc, it.line - 1)
                targets: List[str] = []
                for name, val, _ln in attrs:
                    if name != "依赖":
                        continue
                    if (not val) or "{" in val or val.lower() in EMPTY_MARKS:
                        continue
                    for c in self._attr_codes(val):
                        c = self.resolve_code(c)
                        if c != it.code and c not in targets:
                            targets.append(c)
                if targets:
                    self.dep_forward[it.code] = targets

    def check_dep_cycles(self) -> None:
        """`依赖` 成环：活跃环 ERROR；整环 `废弃` 属历史存量，不再报。

        房规见 `coding-system.md` ·《追溯类属性行命名》：细项 `依赖` 图 MUST 无环。
        `item-deprecation.md` ·《循环依赖废弃》的「同时废弃」是合法出口，因此整环
        都是 `废弃` 时不报；环内只要还有活跃节点，就是结构错误。
        """
        status_of: Dict[str, str] = {}
        for doc in self.docs:
            for it in self._doc_items(doc):
                if it.defined and it.item_status:
                    status_of[it.code] = it.item_status
        color: Dict[str, int] = {}
        reported: Set[frozenset] = set()

        def dfs(node: str, stack: List[str]) -> None:
            color[node] = 1
            stack.append(node)
            for nxt in self.dep_forward.get(node, []):
                state = color.get(nxt, 0)
                if state == 1 and nxt in stack:
                    cyc = stack[stack.index(nxt):] + [nxt]
                    key = frozenset(cyc[:-1])
                    if key not in reported:
                        reported.add(key)
                        live = [n for n in cyc[:-1] if status_of.get(n) != "废弃"]
                        if live:
                            self.add_issue(
                                "ERROR", "依赖成环",
                                f"`{' → '.join(cyc)}`：细项 `依赖` 图 MUST 无环"
                                f"（活跃：{'、'.join(live)}）；MUST NOT 以同轮整体上抬"
                                "规避。按 `item-deprecation.md` ·《循环依赖废弃》同时废弃，"
                                "或重构 / 依赖倒置；整环 `废弃` 后不再报")
                elif state == 0:
                    dfs(nxt, stack)
            stack.pop()
            color[node] = 2

        for src in list(self.dep_forward):
            if color.get(src, 0) == 0:
                dfs(src, [])

    def run_cross_scope_deps(self) -> List[Dict]:
        """系统根只读跨作用域检查：细项 `依赖` 图判环 + 目标状态。

        只在系统根（`README.md` 含子系统注册表）运行，供 system-design-doc 的
        审查流程调用。它不把系统根当作设计作用域：本作用域规则一律不跑，只把各
        子系统的细项 `依赖` 合成一张图。编码按原样使用——全量编码系统内唯一，
        不做跨子系统简写解析或重写；目标存在性与归属仍由 `check_system.py` 负责。

        检出两类问题：跨作用域 `依赖` 指向 `初稿`（`正式` / `草案` 来源），
        以及细项 `依赖` 成环（活跃环，口径与本作用域一致）。
        """
        print("🔍 跨作用域扫描文档...")
        self.scan_docs()
        if not self._is_system_root():
            self.add_issue(
                "ERROR", "跨作用域依赖检查未在系统根运行",
                f"{self.ued_path}: 未找到子系统注册表；该检查须以 `-p ued` 在系统根运行")
            return self.issues

        def _in_system_reserved(doc_path: str) -> bool:
            try:
                rel = Path(doc_path).resolve().relative_to(self.ued_path.resolve())
            except ValueError:
                return False
            return bool(rel.parts) and rel.parts[0] in (
                "architecture", "releases", "references", "assets", "deprecated", "baselines"
            )

        status_of: Dict[str, str] = {}
        defined_in: Dict[str, str] = {}
        for doc in self.docs:
            if doc.archived or _in_system_reserved(doc.path):
                continue
            for it in self._doc_items(doc):
                if it.defined and it.item_status:
                    status_of[it.code] = it.item_status
                    defined_in[it.code] = doc.path

        dep_forward: Dict[str, List[str]] = {}
        for doc in self.docs:
            if doc.archived or _in_system_reserved(doc.path):
                continue
            for it in self._doc_items(doc):
                if not (it.defined and it.path == doc.path):
                    continue
                for lineno in sorted(self._own_lines(doc, it.code, block=True)):
                    line = doc.lines[lineno - 1]
                    if not DEP_OWN_ATTR.match(line):
                        continue
                    for m in CODE_TOKEN.finditer(line):
                        ref = m.group(1)
                        if ref == it.code or ref not in defined_in:
                            continue    # 自指与本作用域同名有本地规则；悬空归 check_system
                        deps = dep_forward.setdefault(it.code, [])
                        if ref not in deps:
                            deps.append(ref)
                        if (status_of.get(ref) == "初稿"
                                and it.item_status in ("正式", "草案")):
                            self.add_issue(
                                "ERROR", "跨作用域依赖指向初稿",
                                f"{doc.path}:{lineno} `{it.code}`（{it.item_status}）"
                                f"`依赖` 指向仍为 `初稿` 的 `{ref}`"
                                f"（{defined_in[ref]}）；`依赖` 是生效前提，"
                                "MUST 先把被依赖项定稿")

        self.dep_forward = dep_forward
        self.check_dep_cycles()
        return self.issues

    def check_tbd_in_formal(self) -> None:
        """文档 `状态` 为 `正式` 时，定义块与概述 MUST NOT 残留 TBD / 待定。

        REF 原文副本豁免。`待定稿` 不命中（否定后顾）。初稿 / 草案文档不报。
        """
        for doc in self.docs:
            if doc.archived or doc.is_index or doc.doc_type == "REF":
                continue
            if doc.status != "正式":
                continue
            for lineno, line in enumerate(doc.lines, 1):
                if not line.strip() or line.lstrip().startswith("|"):
                    continue
                m = TBD_MARK.search(line)
                if m:
                    self.add_issue("ERROR", "正式文档含待定",
                                   f"{doc.path}:{lineno} 命中未决标记 '{m.group(0)}'；"
                                   "文档 `状态` 为 `正式` 时 MUST NOT 残留 TBD / TBS / "
                                   "TBR / 待定 / 待补充 / 待填写")

    # ------------------------------------------------------------------ 执行

    def run_checks(self) -> List[Dict]:
        """运行所有检查"""
        if self._is_system_root():
            self.add_issue(
                "ERROR", "系统根需由 system-design-doc 校验",
                f"{self.ued_path}: `README.md` 含子系统注册表；本检查器一次只校验"
                "单一作用域。请对每个 `ued/{subsystem}` 分别运行本脚本，"
                "系统级改用 system-design-doc/scripts/check_system.py")
            return self.issues

        if self._is_legacy_multi_app():
            self.add_issue(
                "ERROR", "旧多应用结构需迁移",
                f"{self.ued_path}: 检测到 `应用注册表` / `app_key` / `doc_mode`；"
                "10.0 起只支持单一作用域。请按 system-design-doc 的 "
                "migration-from-design-doc.md 迁移为系统 + 子系统结构后再校验")
            return self.issues

        print("🔍 开始扫描文档...")
        self.scan_docs()
        print(f"📄 找到 {len(self.docs)} 个文档")

        print("🔧 运行检查规则...")
        contract_err = local_contract_error()
        if contract_err:
            self.add_issue("ERROR", "技能包 VERSION 契约失败", contract_err)
        self.check_doc_meta()
        self.check_glossary()
        self.check_duplicate_codes()
        self.check_definition_codes()
        self.check_item_status()
        self.check_registration_consistency()
        self.check_references()
        self.check_pin_table()
        self.check_index_order_and_gaps()
        self.check_counters()
        self.check_version_flow()
        self.check_readme_product_version()
        self.check_spec_versions()
        self.check_agents_block()
        self.check_product_baselines()
        self.check_chapter_references()
        self.check_structure()
        self.check_def_blocks()
        self.check_item_nesting()
        self.check_anchor_reachability()
        self.check_dec_layer()
        self.check_type_layer()
        self.check_scn_coverage()
        self.check_deprecation()
        self.check_draft_finalization()
        self.check_status_gating()
        self.check_dependency_direction()
        self.check_dep_cycles()
        self.check_tbd_in_formal()
        self.check_layer_references()
        self.check_legacy_statuses()
        self.check_title_lock()
        self.check_ref_freshness()
        self.check_pln_closure()
        self.check_outside_baseline()
        return self.issues

    # ------------------------------------------------------------------ 输出

    LEVELS = ("CRITICAL", "ERROR", "WARNING", "INFO")

    def level_count(self) -> Dict[str, int]:
        counts: Dict[str, int] = defaultdict(int)
        for issue in self.issues:
            counts[issue["level"]] += 1
        return counts

    def generate_report(self) -> str:
        """生成检查报告（纯文本，可直接落盘）。"""
        items_total = sum(len(d.items) for d in self.docs)
        defined_total = sum(len([i for i in d.items if i.defined]) for d in self.docs)
        archived_total = len([d for d in self.docs if d.archived])
        index_total = len([d for d in self.docs if d.is_index])
        counts = self.level_count()

        report: List[str] = []
        report.append("=" * 80)
        report.append("DesignDoc 文档检查报告")
        report.append("=" * 80)
        report.append("")
        report.append(f"检查目录: {self.ued_path}")
        report.append(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")

        report.append("📊 文档统计:")
        report.append(f"  文档总数: {len(self.docs)}（索引 {index_total}、归档 {archived_total}）")
        report.append(f"  文档编码数: {len(self.codes)}")
        report.append(f"  细项编码数: {items_total}（正文定义 {defined_total}）")
        report.append(f"  问题总数: {len(self.issues)}")
        report.append("")

        doc_type_count: Dict[str, int] = defaultdict(int)
        for doc in self.docs:
            doc_type_count["README/索引" if doc.is_index else doc.doc_type] += 1
        report.append("📑 文档类型分布:")
        for doc_type, count in sorted(doc_type_count.items()):
            report.append(f"  {doc_type}: {count}")
        report.append("")

        report.append("⚠️ 问题统计:")
        for level in self.LEVELS:
            if counts[level]:
                report.append(f"  {level}: {counts[level]}")
        report.append("")

        if self.issues:
            report.append("🔍 问题详情:")
            report.append("")
            for level in self.LEVELS:
                level_issues = [i for i in self.issues if i["level"] == level]
                if not level_issues:
                    continue
                report.append(f"### {level}（{len(level_issues)}）")
                for n, issue in enumerate(level_issues, 1):
                    report.append(f"{n}. {issue['title']}")
                    report.append(f"   {issue['description']}")
                report.append("")

            by_title: Dict[str, int] = defaultdict(int)
            for issue in self.issues:
                by_title[issue["title"]] += 1
            report.append("📌 按检查项汇总:")
            for title, count in sorted(by_title.items(), key=lambda kv: (-kv[1], kv[0])):
                report.append(f"  {title}: {count}")
            report.append("")

        if not self.issues:
            report.append("✅ 未发现问题，文档规范良好。")
        elif counts["CRITICAL"] or counts["ERROR"]:
            report.append("❌ 存在严重问题（CRITICAL/ERROR），修复后方可定稿。")
        else:
            report.append("⚠️ 存在 WARNING/INFO 项，建议在本轮内一并处理。")
        report.append("")
        report.append("=" * 80)
        return "\n".join(report)

    def print_summary(self) -> int:
        """打印摘要并返回退出码（CRITICAL/ERROR 存在时为 1）。"""
        counts = self.level_count()
        print(f"\n📊 检查完成: {len(self.docs)} 个文档, {len(self.issues)} 个问题")
        for level in self.LEVELS:
            if counts[level]:
                icon = "🔴" if level in ("CRITICAL", "ERROR") else "🟡" if level == "WARNING" else "🔵"
                print(f"  {icon} {level}: {counts[level]}")

        if counts["CRITICAL"] or counts["ERROR"]:
            print("\n❌ 存在严重问题，请查看详细报告（-v 或 -o）")
            return 1
        if counts["WARNING"]:
            print("\n⚠️ 存在警告，建议修复")
        else:
            print("\n✅ 文档检查通过")
        return 0


class TemplateChecker:
    """`assets/templates/` 哨兵房规校验。

    只执行校验、不重复定义规则；规则本体见
    `assets/templates/index.md · 模板边界（哨兵）`。
    """

    LEVELS = ("CRITICAL", "ERROR", "WARNING", "INFO")

    def __init__(self, tpl_dir: Optional[Path] = None):
        self.tpl_dir = Path(tpl_dir) if tpl_dir else TEMPLATE_DIR
        self.issues: List[Dict] = []
        self.checked = 0
        self.link_files = 0

    def add_issue(self, level: str, title: str, description: str) -> None:
        self.issues.append({"level": level, "title": title, "description": description})

    def run(self) -> List[Dict]:
        if not self.tpl_dir.exists():
            self.add_issue("CRITICAL", "模板目录不存在", f"未找到 {self.tpl_dir}")
            return self.issues
        for path in sorted(self.tpl_dir.glob("*.md")):
            if path.name in TPL_NON_FILES:
                continue
            self.checked += 1
            try:
                self._check_one(path, path.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                self.add_issue("ERROR", "读取模板失败", f"{path.name}: {exc}")
        self.link_files = check_package_internal_links(SKILL_ROOT, self.add_issue)
        contract_err = local_contract_error()
        if contract_err:
            self.add_issue("ERROR", "技能包 VERSION 契约失败", contract_err)
        return self.issues

    def _check_one(self, path: Path, text: str) -> None:
        name = path.name
        lines = text.splitlines()
        segs, errs = template_segments(lines)
        for err in errs:
            self.add_issue("ERROR", "模板哨兵不配对", f"{name}: {err}")
        if not segs and not errs:
            self.add_issue("ERROR", "模板缺哨兵",
                           f"{name}: 未见 `TEMPLATE:BEGIN` / `TEMPLATE:END`，待复制正文无边界")
            return
        fragment = name in TPL_FRAGMENT_FILES
        inside: Set[int] = set()
        for seg in segs:
            if seg["end"]:
                inside.update(range(seg["begin"], seg["end"] + 1))

        for n, line in enumerate(lines, 1):
            if n in inside:
                continue
            if TPL_FENCE_WRAP.match(line):
                self.add_issue("ERROR", "模板残留外层围栏",
                               f"{name}:{n}: 哨兵外仍有 ```markdown 围栏——正文 MUST 由哨兵界定，"
                               "不再用围栏包裹（围栏会使正文不可渲染）")
            if not fragment and line.startswith("# "):
                self.add_issue("ERROR", "整篇型模板容器自带 H1",
                               f"{name}:{n}: 整篇型模板 MUST NOT 自带 H1；唯一 H1 应在哨兵内"
                               "（即目标文档的标题）")

        for seg in segs:
            if not seg["end"]:
                continue
            body = seg["body"]
            where = f"{name}:{seg['begin']}"
            h1 = [ln for ln in body if ln.startswith("# ")]
            if not fragment and len(h1) != 1:
                self.add_issue("ERROR", "哨兵段 H1 数不合规",
                               f"{where}: 整篇型模板每段 MUST 恰有一个 H1，实得 {len(h1)}")
            for off, ln in enumerate(body, seg["begin"] + 1):
                self._check_body_line(name, off, ln)
            if len(segs) > 1 and seg["name"]:
                label = self._label_above(lines, seg["begin"])
                if label and label.replace("`", "") != seg["name"]:
                    self.add_issue("WARNING", "哨兵段名与可见标签不一致",
                                   f"{where}: 哨兵参数「{seg['name']}」与上方标签「{label}」不符")

        if "正文边界" not in text:
            self.add_issue("WARNING", "模板缺正文边界指针",
                           f"{name}: 未见「正文边界」说明行，AI 可能连带复制哨兵外的元信息")

    def _check_body_line(self, name: str, lineno: int, line: str) -> None:
        """拦截会随实例化漏进目标文档的写作约束与技能包路径。"""
        if TPL_USAGE_HEAD.match(line):
            self.add_issue("ERROR", "使用说明混入待复制正文",
                           f"{name}:{lineno}: `使用说明` MUST 置于哨兵之外（前置），"
                           "否则会被复制进目标文档")
        if TPL_AUTHORING_LABEL.search(line):
            self.add_issue("ERROR", "写作约束混入待复制正文",
                           f"{name}:{lineno}: 写作约束标签 MUST 置于哨兵之外，"
                           "否则会被复制进目标文档")
        stripped = TPL_PLACEHOLDER.sub("", line)
        if TPL_RFC_WORD.search(stripped):
            self.add_issue("ERROR", "写作约束混入待复制正文",
                           f"{name}:{lineno}: RFC 约束词（MUST / MUST NOT / MAY）"
                           " MUST 置于哨兵之外")
        if TPL_SKILL_PATH.search(stripped):
            self.add_issue("ERROR", "技能包路径混入待复制正文",
                           f"{name}:{lineno}: 技能包路径 MUST 置于哨兵之外，"
                           "不得随正文复制进目标文档")

    @staticmethod
    def _label_above(lines: List[str], begin: int) -> str:
        """取哨兵上方最近的 `> **{段名}**` 可见标签；无则返回空串。"""
        for i in range(begin - 2, max(-1, begin - 6), -1):
            match = TPL_LABEL.match(lines[i])
            if match:
                return match.group(1).strip()
            if lines[i].strip() and not lines[i].startswith(">"):
                break
        return ""

    def print_summary(self) -> int:
        """打印模板与技能包锚点校验结果并返回退出码（CRITICAL/ERROR 存在时为 1）。"""
        if not self.issues:
            print(f"✅ 模板哨兵与技能包锚点校验通过："
                  f"{self.checked} 个模板，{self.link_files} 个 Markdown（{self.tpl_dir}）")
            return 0
        order = {level: n for n, level in enumerate(self.LEVELS)}
        for issue in sorted(self.issues, key=lambda x: order.get(x["level"], 9)):
            print(f"[{issue['level']}] {issue['title']}")
            print(f"    {issue['description']}")
        bad = any(i["level"] in ("CRITICAL", "ERROR") for i in self.issues)
        print(f"\n{'❌' if bad else '⚠️'} {self.checked} 个模板 / {self.link_files} 个 Markdown "
              f"共 {len(self.issues)} 个问题")
        return 1 if bad else 0


def _print_instantiated(tpl: str, segment: Optional[str]) -> int:
    """把模板剥除哨兵后输出，供渲染预览与实例化效果评估。"""
    path = Path(tpl)
    if not path.exists():
        path = TEMPLATE_DIR / tpl
    if not path.exists():
        print(f"未找到模板: {tpl}（已尝试 {TEMPLATE_DIR / tpl}）")
        return 1
    segs = instantiate_template(path.read_text(encoding="utf-8"))
    if segment:
        segs = [s for s in segs if s[0] == segment]
    if not segs:
        print(f"{path.name}: 无匹配哨兵段（--segment 需与哨兵参数完全一致）")
        return 1
    for name, body in segs:
        if len(segs) > 1:
            print(f"===== 段：{name or '(未命名)'} =====")
        sys.stdout.write(body)
    return 0


def release_target_version(checker: "DesignDocChecker") -> str:
    """基线前三段：当前基线 `baseline_revision` 去掉前缀 `v`（只读）。

    应用版本号 = 本值 + `.` + 应用修订号（第四段，由应用自定，本工具不读取）。

    单一作用域：按 README `产品版本` 定位当前基线；缺基线或 tip 不合法时抛错。
    """
    if yaml is None:
        raise RuntimeError("需要 PyYAML（pip install pyyaml）")
    if not checker.docs:
        checker.scan_docs()
    scopes = checker._scope_dirs_with_product()
    if not scopes:
        raise RuntimeError("未找到作用域根 README 的 `产品版本`（须为 vX.Y）")
    scope, pv, _ = scopes[0]
    bpath = find_baseline_dir(scope) / f"{pv}.yaml"
    if not bpath.is_file():
        raise RuntimeError(f"缺少当前基线 baselines/{pv}.yaml，无法给出应用版本号")
    fv = effective_baseline_revision(load_baseline(bpath))
    if not BASELINE_REVISION_RE.match(fv):
        raise RuntimeError(f"{bpath.name} 的 baseline_revision 不合法：{fv!r}")
    return fv[1:]


def read_skill_update_target(scope: Path) -> str:
    """从作用域 README 读 `design-doc版本目标`。先忽略围栏代码，再按全量检查的表解析 + `norm`。"""
    readme = Path(scope) / "README.md"
    if not readme.is_file():
        return ""
    try:
        lines = mask_fences(readme.read_text(encoding="utf-8"))
    except OSError:
        return ""
    meta: Dict[str, str] = {}
    for _idx, header, rows in iter_tables(lines):
        if len(header) != 2:
            continue
        if norm(header[0]) not in ("属性", "字段"):
            continue
        for _row_idx, cells in rows:
            if len(cells) < 2:
                continue
            key = norm(cells[0])
            if key and key not in meta:
                meta[key] = norm(cells[1])
    raw = (meta.get("design-doc版本目标") or "").strip()
    return raw if SPEC_VERSION_RE.match(raw) else ""


def reject_skill_update_cli(parser, args) -> None:
    """版本检查独占一组开关；误用直接报错，不静默改跑别的检查。"""
    if args.force_skill_update and not args.check_skill_update:
        parser.error("--force-skill-update 只能与 --check-skill-update 一起使用")
    if not args.check_skill_update:
        return
    conflicts = []
    if args.check_templates:
        conflicts.append("--check-templates")
    if args.instantiate:
        conflicts.append("--instantiate")
    if args.bump_product:
        conflicts.append("--bump-product")
    if args.print_release_version:
        conflicts.append("--print-release-version")
    if args.cross_scope_deps:
        conflicts.append("--cross-scope-deps")
    if args.refs:
        conflicts.append("--refs")
    if conflicts:
        parser.error("--check-skill-update 不能与 " + "、".join(conflicts) + " 同时使用")


def main() -> int:
    """命令行入口。"""
    import argparse

    parser = argparse.ArgumentParser(description="DesignDoc 文档检查工具")
    parser.add_argument("-p", "--path", default="./ued",
                        help="UED 作用域路径（单系统 ued/ 或子系统 ued/{subsystem}/；默认: ./ued）")
    parser.add_argument("--glossary", default="",
                        help="项目全局术语表路径；子系统校验时指向系统根 ued/glossary.md")
    parser.add_argument("-o", "--output", help="输出报告到文件")
    parser.add_argument("-v", "--verbose", action="store_true", help="显示详细信息")
    parser.add_argument("--refs", metavar="CODE",
                        help="反查指定编码的全部出现位置，并列出依赖两表（改标题 / 解冻改内容 / 作废前 MUST 先执行）")
    parser.add_argument("--check-templates", action="store_true",
                        help="校验模板哨兵房规（含写作约束/技能包路径未混入待复制正文），"
                             "以及技能包内部 Markdown 的 #锚点可达性")
    parser.add_argument("--instantiate", metavar="TPL",
                        help="剥除哨兵输出模板实例化后的正文（文件名或路径），供预览评估")
    parser.add_argument("--segment", metavar="NAME",
                        help="配合 --instantiate：只输出指定段名的那一段")
    parser.add_argument("--bump-product", action="store_true",
                        help="更新/新建产品基线：默认 MINOR 新建 vX.Y，当前文件成为历史基线、只读；见 --patch/--major")
    parser.add_argument("--patch", action="store_true",
                        help="配合 --bump-product：PATCH 原地更新当前基线（tip Z+1）；仅首份基线可增删成员，其余仅 revision 同步")
    parser.add_argument("--minor", action="store_true",
                        help="配合 --bump-product：显式 MINOR（与默认相同；与 --patch/--major 互斥）")
    parser.add_argument("--major", action="store_true",
                        help="配合 --bump-product：升主版本（新建 v(X+1).0）")
    parser.add_argument("--note", default="",
                        help="配合 --bump-product：基线说明（写入 patch_log）")
    parser.add_argument("--force-version", default="",
                        help="配合 --bump-product：强制两段式产品版本号（如 v5.17；不可用于 --patch）")
    parser.add_argument("--host", action="append", choices=["cursor"], default=[],
                        help="启用宿主适配检查（可重复）。默认不检查任何宿主专用文件；"
                             "cursor：检查 .cursor/rules/design-doc-bootstrap.mdc")
    parser.add_argument("--print-release-version", action="store_true",
                        help="只读输出当前基线 baseline_revision 去掉前缀 v（单行，即应用版本号前三段）。不读取应用代码")
    parser.add_argument("--cross-scope-deps", action="store_true",
                        help="系统根只读跨作用域细项 `依赖` 检查（跨子系统成环与"
                             "目标状态）；须以 -p ued 在系统根运行，配合 system-design-doc 审查")
    parser.add_argument("--check-skill-update", action="store_true",
                        help="对照上游公开 VERSION，报告已装技能包是否落后（不阻断；"
                             "7 日内默认用缓存。规则见 references/skill-update.md）")
    parser.add_argument("--force-skill-update", action="store_true",
                        help="配合 --check-skill-update：忽略缓存，强制查询上游")
    args = parser.parse_args()
    reject_skill_update_cli(parser, args)

    if args.check_templates:
        tpl_checker = TemplateChecker()
        tpl_checker.run()
        return tpl_checker.print_summary()

    if args.check_skill_update:
        target = read_skill_update_target(Path(args.path))
        result = check_skill_update(force=args.force_skill_update, target=target)
        print(format_skill_update_report(result))
        return 1 if result.get("local_error") else 0

    if args.instantiate:
        return _print_instantiated(args.instantiate, args.segment)

    checker = DesignDocChecker(args.path, glossary_path=args.glossary,
                               hosts=args.host or ())

    if args.print_release_version:
        try:
            print(release_target_version(checker))
        except RuntimeError as exc:
            print(f"❌ {exc}", file=sys.stderr)
            return 1
        return 0

    if args.bump_product:
        if sum(bool(x) for x in (args.patch, args.minor, args.major)) > 1:
            print("❌ --patch / --minor / --major 只能选一个")
            return 1
        if args.patch and args.force_version:
            print("❌ --patch 不可与 --force-version 同用")
            return 1
        try:
            outs = checker.bump_product_version(
                major=args.major, patch=args.patch, note=args.note,
                force_version=args.force_version)
        except Exception as exc:  # noqa: BLE001
            print(f"❌ --bump-product 失败：{exc}")
            return 1
        for out in outs:
            print(f"✅ 已写入产品基线：{out}")
        if outs:
            target = effective_baseline_revision(load_baseline(outs[0]))
            print(f"📌 定基线完成。基线现为 {target[1:]}。"
                  "应用版本号前三段应更新为该值，第四段（应用修订号）由应用自定；"
                  "本工具不读取、不写入应用代码。")
        return 0

    if args.cross_scope_deps:
        checker.run_cross_scope_deps()
        report = checker.generate_report()
        print("\n" + report)
        return checker.print_summary()

    if args.refs:
        checker.scan_docs()
        hits = checker.find_references(args.refs)
        checker.collect_dep_graph()
        if not hits:
            print(f"未找到编码 {args.refs} 的任何出现位置（请确认编码与 --path 范围）")
            return 1
        print(f"🔎 {args.refs} 共出现 {len(hits)} 处（改标题 / 作废前需一并处理）：")
        for path, lineno, kind, text in hits:
            print(f"  [{kind}] {path}:{lineno}  {text[:120]}")
        code = checker.resolve_code(args.refs)
        if code != args.refs:
            print(f"🔗 简写 {args.refs} 按同作用域解析为 {code}")
        dependents = sorted(a for a, bs in checker.dep_forward.items() if code in bs)
        prereqs = checker.dep_forward.get(code, [])
        print(f"📎 谁依赖我（{len(dependents)}）："
              + ("、".join(dependents) if dependents else "无"))
        print(f"📎 我依赖谁（{len(prereqs)}）："
              + ("、".join(prereqs) if prereqs else "无"))
        return 0

    checker.run_checks()
    report = checker.generate_report()

    if args.output:
        Path(args.output).write_text(report + "\n", encoding="utf-8")
        print(f"📄 报告已保存到: {args.output}")
    if args.verbose or not args.output:
        print("\n" + report)

    return checker.print_summary()


if __name__ == "__main__":
    sys.exit(main())
