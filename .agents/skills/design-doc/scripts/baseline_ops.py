"""产品基线快照（baselines/vX.Y.yaml）的读写、差分与升版/补丁。

规则本体见 references/product-version.md；本模块只执行，不另定语义。
"""
from __future__ import annotations

import re
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore

# 两段式：文件名 / README / product_version
VERSION_RE = re.compile(r"^v\d+\.\d+$")
# 基线 tip（vX.Y.Z）：baseline_revision / prev
BASELINE_REVISION_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
HEADING_TITLE = re.compile(
    r"^\s{0,3}#{1,6}\s+"
    r"(?:[A-Z][A-Z0-9]{1,4}-)?[A-Z]{1,5}[0-9]?-\d{2,4}\s*[:：]\s*(.+?)\s*$"
)
ATTR_REV = re.compile(
    r"^\s*[-*+]\s+\*\*修订版本号\*\*\s*[:：]\s*(\d+)\s*$"
)
ATTR_FIELD = re.compile(
    r"^(\s*[-*+]\s+\*\*(.+?)\*\*\s*[:：]\s*)(.*)$"
)
_LINEAGE_AFTER = ("最后修订日期", "创建日期", "修订版本号", "细项状态")
# 本模块自有的顶层字段；其余顶层字段（如系统级扩展 depends_on /
# external_deps）不属于 design-doc，升版时必须原样保留。
KNOWN_BASELINE_KEYS = {
    "product_version", "baseline_revision", "created", "updated", "date",
    "prev", "design_doc_version", "spec_version",  # spec_version：10.46 前旧键，不进 extras、不写出
    "patch_log", "note", "added", "removed", "changed",
    "items",
}


def version_key(ver: str) -> Tuple[int, int]:
    xy = xy_of(ver)
    m = VERSION_RE.match(xy or "")
    if not m:
        return (-1, -1)
    a, b = xy[1:].split(".", 1)
    return int(a), int(b)


def xy_of(ver: str) -> str:
    """`v5.26.2` / `v5.26` → `v5.26`；无法识别则空串。"""
    ver = (ver or "").strip()
    m = BASELINE_REVISION_RE.match(ver)
    if m:
        return f"v{m.group(1)}.{m.group(2)}"
    if VERSION_RE.match(ver):
        return ver
    return ""


def baseline_revision_key(ver: str) -> Tuple[int, int, int]:
    m = BASELINE_REVISION_RE.match((ver or "").strip())
    if not m:
        return (-1, -1, -1)
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def initial_full(xy: str) -> str:
    xy = xy_of(xy) or "v1.0"
    return f"{xy}.0"


def bump_full_patch(full: str) -> str:
    m = BASELINE_REVISION_RE.match((full or "").strip())
    if not m:
        return initial_full(full)
    return f"v{m.group(1)}.{m.group(2)}.{int(m.group(3)) + 1}"


def next_version(ver: str, major: bool = False) -> str:
    a, b = version_key(ver)
    if a < 0:
        return "v1.0"
    if major:
        return f"v{a + 1}.0"
    return f"v{a}.{b + 1}"


def effective_baseline_revision(data: Dict[str, Any]) -> str:
    """读取 tip；存量缺字段时回落为 `{product_version}.0`。"""
    fv = str(data.get("baseline_revision") or "").strip()
    if BASELINE_REVISION_RE.match(fv):
        return fv
    pv = str(data.get("product_version") or "").strip()
    return initial_full(pv) if VERSION_RE.match(pv) else ""


def load_baseline(path: Path) -> Dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if yaml is None:
        raise RuntimeError("需要 PyYAML 以读写 baselines/*.yaml")
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 根节点须为 mapping")
    return data


def dump_baseline(data: Dict[str, Any]) -> str:
    if yaml is None:
        raise RuntimeError("需要 PyYAML 以读写 baselines/*.yaml")
    lines: List[str] = []
    lines.append(f"product_version: {data['product_version']}")
    fv = data.get("baseline_revision") or initial_full(data["product_version"])
    lines.append(f"baseline_revision: {fv}")
    created = data.get("created") or data.get("date") or date.today().isoformat()
    updated = data.get("updated") or created
    lines.append(f"created: {created}")
    lines.append(f"updated: {updated}")
    prev = data.get("prev")
    if prev:
        lines.append(f"prev: {prev}")
    else:
        lines.append("prev: null")
    spec = data.get("design_doc_version")
    if spec not in (None, ""):
        # 必须加引号：未加引号的 10.10 会被 YAML 解析为浮点数 10.1
        lines.append(f'design_doc_version: "{spec}"')
    log = data.get("patch_log")
    if log is None and data.get("note"):
        log = [{"baseline_revision": fv, "date": updated,
                "note": str(data.get("note") or "")}]
    if log:
        lines.append("patch_log:")
        for entry in log:
            lines.append(f"  - baseline_revision: {entry.get('baseline_revision')}")
            lines.append(f"    date: {entry.get('date')}")
            note = str(entry.get("note") or "").replace('"', '\\"')
            lines.append(f'    note: "{note}"')
    else:
        lines.append("patch_log: []")
    lines.append("")
    for key in ("added", "removed", "changed"):
        vals = data.get(key) or []
        if not vals:
            lines.append(f"{key}: []")
        else:
            lines.append(f"{key}:")
            for c in vals:
                lines.append(f"  - {c}")
    extras = {k: v for k, v in data.items() if k not in KNOWN_BASELINE_KEYS}
    if extras:
        lines.append("")
        for key in sorted(extras):
            block = yaml.safe_dump(
                {key: extras[key]}, allow_unicode=True, sort_keys=False)
            lines.extend(block.rstrip().splitlines())
    lines.append("")
    lines.append("items:")
    for it in data.get("items") or []:
        lines.append(f"  - code: {it['code']}")
        lines.append(f"    type: {it['type']}")
        title = str(it.get("title") or "").replace('"', '\\"')
        lines.append(f'    title: "{title}"')
        lines.append(f"    revision: {int(it['revision'])}")
        lines.append(f"    doc: {it['doc']}")
    lines.append("")
    return "\n".join(lines)


def items_by_code(items: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for it in items or []:
        code = str(it.get("code") or "").strip()
        if code:
            out[code] = it
    return out


def compute_delta(
    prev_items: List[Dict[str, Any]],
    curr_items: List[Dict[str, Any]],
) -> Tuple[List[str], List[str], List[str]]:
    prev = items_by_code(prev_items)
    curr = items_by_code(curr_items)
    added = sorted(set(curr) - set(prev))
    removed = sorted(set(prev) - set(curr))
    changed = sorted(
        c for c in set(curr) & set(prev)
        if int(curr[c].get("revision") or 0) > int(prev[c].get("revision") or 0)
    )
    return added, removed, changed


def extract_item_title(lines: List[str], item_line: int) -> str:
    """取细项**自己**定义位的标题文本；取不到返回空串。

    只读定义位那一行（标题行 `{编码}：{标题}`，全角冒号）。格式不符时返回空串，
    **MUST NOT** 回退去取上一个标题——那会把别的细项的标题静默记到本项名下。
    空标题由调用方（`require_titles`）拒绝写入基线，标题行格式由检查器报 ERROR。
    """
    idx = item_line - 1
    if not (0 <= idx < len(lines)):
        return ""
    m = HEADING_TITLE.match(lines[idx])
    return m.group(1).strip() if m else ""


def require_titles(items: List[Dict[str, Any]]) -> None:
    """基线写入前的保护：任一正式细项标题为空即拒绝，不写入错误或缺失的标题。"""
    empty = [r["code"] for r in items if not str(r.get("title") or "").strip()]
    if empty:
        shown = "、".join(empty[:10]) + (f" 等 {len(empty)} 项" if len(empty) > 10 else "")
        raise RuntimeError(
            f"以下细项的标题行不是 `编码：标题`（全角冒号）形态，无法取得标题：{shown}；"
            "请先改正标题行（检查器同口径报 ERROR），再立基线")


def extract_item_revision(lines: List[str], item_line: int) -> int:
    idx = max(0, item_line - 1)
    j = idx + 1
    while j < len(lines) and not lines[j].strip():
        j += 1
    while j < len(lines) and lines[j].strip():
        m = ATTR_REV.match(lines[j])
        if m:
            return int(m.group(1))
        j += 1
    return 1


# 基线成员 = 正式，且不是规划项。PLN 的「正式」只表示想法记录已定论。
# 有意未入基线（两字段均有效）虽正式也不进 items，见 product-version.md。
NON_BASELINE_TYPES = frozenset({"PLN"})
OUTSIDE_EMPTY_MARKS = frozenset({"无", "暂无", "-", "—", "n/a", ""})
OUTSIDE_DATE_VALUE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ATTR_OUTSIDE_REASON = re.compile(
    r"^\s*[-*+]\s+\*\*未入基线原因\*\*\s*[:：]\s*(.+?)\s*$"
)
ATTR_OUTSIDE_REVIEW = re.compile(
    r"^\s*[-*+]\s+\*\*建议复审日期\*\*\s*[:：]\s*(.+?)\s*$"
)


def outside_attr_present(val: str) -> bool:
    """原因/日期取值非空、非占位（与检查器 EMPTY_MARKS 口径一致）。"""
    v = (val or "").strip()
    return bool(v) and "{" not in v and v.lower() not in OUTSIDE_EMPTY_MARKS


def is_valid_outside_review_date(val: str) -> bool:
    """建议复审日期：须为可解析的 YYYY-MM-DD（日历有效）。"""
    v = (val or "").strip()
    if not outside_attr_present(v) or not OUTSIDE_DATE_VALUE.match(v):
        return False
    try:
        date.fromisoformat(v)
    except ValueError:
        return False
    return True


def parse_outside_baseline_attrs(
    lines: List[str], item_line: int
) -> Tuple[str, str]:
    """从定义块属性行组读取 `未入基线原因` / `建议复审日期`（缺则空串）。"""
    idx = max(0, item_line - 1)
    j = idx + 1
    while j < len(lines) and not lines[j].strip():
        j += 1
    reason = review = ""
    while j < len(lines) and lines[j].strip():
        line = lines[j]
        if line.lstrip().startswith("#"):
            break
        m = ATTR_OUTSIDE_REASON.match(line)
        if m:
            reason = m.group(1).strip()
        m = ATTR_OUTSIDE_REVIEW.match(line)
        if m:
            review = m.group(1).strip()
        j += 1
    return reason, review


def is_valid_intentional_outside(reason: str, review: str) -> bool:
    """两字段均有效才认定有意未入：原因非占位 + 合法复审日。"""
    return outside_attr_present(reason) and is_valid_outside_review_date(review)


def has_intentional_outside_baseline(lines: List[str], item_line: int) -> bool:
    """定义块是否构成合法有意未入（无效日期 / 占位不得排除出基线候选）。"""
    reason, review = parse_outside_baseline_attrs(lines, item_line)
    return is_valid_intentional_outside(reason, review)


def is_baseline_member(item, lines: Optional[List[str]] = None) -> bool:
    """可进入产品基线 `items`：已定义、`正式`、非 `PLN`、且非有意未入基线。"""
    if not getattr(item, "defined", False):
        return False
    status = (getattr(item, "item_status", None) or getattr(item, "def_status", "") or "").strip()
    if status != "正式":
        return False
    if (getattr(item, "type_code", "") or "") in NON_BASELINE_TYPES:
        return False
    if lines is not None and has_intentional_outside_baseline(lines, item.line):
        return False
    return True


def collect_formal_items(docs) -> List[Dict[str, Any]]:
    """收集当前应进入基线 `items` 的正式细项（排除 PLN 与有意未入）。"""
    rows: List[Dict[str, Any]] = []
    seen = set()
    for doc in docs:
        if getattr(doc, "is_index", False) or getattr(doc, "archived", False):
            continue
        doc_code = doc.doc_code or Path(doc.path).stem
        for item in doc.items:
            if not is_baseline_member(item, doc.lines):
                continue
            if item.code in seen:
                continue
            seen.add(item.code)
            rev = extract_item_revision(doc.lines, item.line)
            title = extract_item_title(doc.lines, item.line)
            rows.append({
                "code": item.code,
                "type": item.type_code,
                "title": title,
                "revision": rev,
                "doc": doc_code,
            })
    rows.sort(key=lambda r: r["code"])
    return rows


def resolve_prev_path(bdir: Path, prev: Any) -> Optional[Path]:
    """`prev` 为基线（vX.Y.Z）或两段式时，解析到 `baselines/vX.Y.yaml`。"""
    if prev in (None, "null", ""):
        return None
    xy = xy_of(str(prev))
    if not xy:
        return None
    path = bdir / f"{xy}.yaml"
    return path if path.is_file() else path  # 返回期望路径，由调用方判 exists


def build_snapshot(
    product_version: str,
    curr_items: List[Dict[str, Any]],
    prev_data: Optional[Dict[str, Any]] = None,
    note: str = "",
    when: Optional[str] = None,
    baseline_revision: str = "",
    prev_tip: Any = None,
    created: str = "",
    patch_log: Optional[List[Dict[str, str]]] = None,
    extras: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    prev_items = list((prev_data or {}).get("items") or [])
    added, removed, changed = compute_delta(prev_items, curr_items)
    if not prev_data:
        # 首份基线没有前驱：增量字段表示版本间差异，不记开发期操作历史。
        added, removed, changed = [], [], []
        tip_prev = None
    else:
        tip_prev = prev_tip
        if tip_prev is None:
            tip_prev = effective_baseline_revision(prev_data)
    today = when or date.today().isoformat()
    fv = baseline_revision or initial_full(product_version)
    created_s = created or today
    log = list(patch_log or [])
    if not any(str(e.get("baseline_revision")) == fv for e in log):
        log.append({"baseline_revision": fv, "date": today, "note": note or ""})
    return {
        "product_version": product_version,
        "baseline_revision": fv,
        "created": created_s,
        "updated": today,
        "prev": tip_prev,
        "patch_log": log,
        "added": added,
        "removed": removed,
        "changed": changed,
        "items": deepcopy(curr_items),
        **deepcopy(extras or {}),
    }


def find_baseline_dir(scope_dir: Path) -> Path:
    return scope_dir / "baselines"


def list_baseline_files(scope_dir: Path) -> List[Path]:
    bdir = find_baseline_dir(scope_dir)
    if not bdir.is_dir():
        return []
    files = [p for p in bdir.glob("v*.yaml") if VERSION_RE.match(p.stem)]
    return sorted(files, key=lambda p: version_key(p.stem))


def latest_baseline(scope_dir: Path) -> Optional[Path]:
    files = list_baseline_files(scope_dir)
    return files[-1] if files else None


def _attr_group_range(lines: List[str], item_line: int) -> Tuple[int, int]:
    idx = max(0, item_line - 1)
    j = idx + 1
    while j < len(lines) and not lines[j].strip():
        j += 1
    start = j
    while j < len(lines) and lines[j].strip() and ATTR_FIELD.match(lines[j]):
        j += 1
    return start, j


def set_item_attr(lines: List[str], item_line: int, field: str, value: str) -> bool:
    start, end = _attr_group_range(lines, item_line)
    if start >= end:
        return False
    indent = re.match(r"^(\s*)", lines[start]).group(1) if start < len(lines) else ""
    bullet = f"{indent}- **{field}**：{value}"
    for i in range(start, end):
        m = ATTR_FIELD.match(lines[i])
        if m and m.group(2) == field:
            if m.group(3).strip() == value:
                return False
            lines[i] = f"{m.group(1)}{value}"
            return True
    names = []
    for i in range(start, end):
        m = ATTR_FIELD.match(lines[i])
        names.append(m.group(2) if m else "")
    if field == "退出版本" and "引入版本" in names:
        insert_at = start + names.index("引入版本") + 1
    else:
        insert_at = start + 1
        for anchor in _LINEAGE_AFTER:
            if anchor in names:
                insert_at = start + names.index(anchor) + 1
                break
    lines.insert(insert_at, bullet)
    return True


def _item_locations(docs) -> Dict[str, Tuple[Path, int, str]]:
    """编码 → (文件, 行号, 细项状态)；供谱系回写与清理共用。"""
    out: Dict[str, Tuple[Path, int, str]] = {}
    for doc in docs:
        path = Path(getattr(doc, "path", "") or "")
        if not path:
            continue
        for item in getattr(doc, "items", []) or []:
            if not getattr(item, "defined", True):
                continue
            code = getattr(item, "code", "") or ""
            line = getattr(item, "line", 0) or 0
            status = (getattr(item, "item_status", "")
                      or getattr(item, "def_status", "")).strip()
            if code and line:
                out[code] = (path, line, status)
    return out


def stamp_lineage_cache(
    docs,
    added,
    removed,
    version: str = "",
) -> List[Path]:
    """立新基线时回写 `引入版本` / `退出版本`（值为两段 `vX.Y`）。

    条目可写编码或 `(编码, 版本)`；立后继时用后者把工作期内的成员进出
    归属到其实际所在的产品版本。`退出版本` 只写给当前已 `废弃` 的条目。
    """
    from collections import defaultdict

    def _pairs(entries) -> List[Tuple[str, str]]:
        out: List[Tuple[str, str]] = []
        for entry in entries or []:
            if isinstance(entry, (tuple, list)) and len(entry) == 2:
                out.append((str(entry[0]), str(entry[1])))
            else:
                out.append((str(entry), version))
        return out

    code_loc = _item_locations(docs)

    jobs: Dict[Path, List[Tuple[int, str, str]]] = defaultdict(list)
    for code, ver in _pairs(added):
        if code in code_loc and ver:
            path, line, _ = code_loc[code]
            jobs[path].append((line, "引入版本", ver))
    for code, ver in _pairs(removed):
        if code in code_loc and ver:
            path, line, status = code_loc[code]
            if status == "废弃":
                jobs[path].append((line, "退出版本", ver))

    changed: List[Path] = []
    for path, ops in jobs.items():
        if not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8")
        lines = raw.splitlines()
        dirty = False
        for item_line, field, ver in sorted(ops, key=lambda t: t[0], reverse=True):
            if set_item_attr(lines, item_line, field, ver):
                dirty = True
        if dirty:
            ending = "\n" if raw.endswith("\n") else ""
            path.write_text("\n".join(lines) + ending, encoding="utf-8")
            changed.append(path)
    return changed


def prune_lineage_cache(
    docs,
    version: str,
    keep_codes: Set[str],
    fields: Tuple[str, ...] = ("引入版本", "退出版本"),
) -> List[Path]:
    """清除与立后继时的最终成员集合冲突的自动谱系缓存。

    仅删除值等于 `version` 且编码不在 `keep_codes` 的字段；其他版本与其他
    元数据原样保留。
    """
    if not version:
        return []
    from collections import defaultdict

    code_loc = _item_locations(docs)
    jobs: Dict[Path, List[Tuple[int, str, str]]] = defaultdict(list)
    for code, (path, line, _) in code_loc.items():
        if code in keep_codes:
            continue
        for field in fields:
            jobs[path].append((line, field, version))

    changed: List[Path] = []
    for path, ops in jobs.items():
        if not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8")
        lines = raw.splitlines()
        dirty = False
        for item_line, field, ver in sorted(ops, key=lambda t: t[0], reverse=True):
            start, end = _attr_group_range(lines, item_line)
            for i in range(start, end):
                m = ATTR_FIELD.match(lines[i])
                if m and m.group(2) == field and m.group(3).strip() == ver:
                    del lines[i]
                    dirty = True
                    break
        if dirty:
            ending = "\n" if raw.endswith("\n") else ""
            path.write_text("\n".join(lines) + ending, encoding="utf-8")
            changed.append(path)
    return changed
