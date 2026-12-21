#!/usr/bin/env python3
"""技能包版本发现：本地 VERSION 契约、上游公开 VERSION、缓存节流。

规则见 references/skill-update.md。本模块不上传项目内容。
与 design-doc 的同名模块互不导入。
"""

from __future__ import annotations

import http.client
import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Tuple

SKILL_ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = SKILL_ROOT / "VERSION"
SKILL_MD = SKILL_ROOT / "SKILL.md"
DEFAULT_URL = (
    "https://raw.githubusercontent.com/reddishz/designdoc/"
    "master/.agents/skills/system-design-doc/VERSION"
)
CACHE_DAYS = 7
AGE_NOTICE_DAYS = 30
AGE_STALE_DAYS = 90
VERSION_RE = re.compile(r"^\d+\.\d+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
META_VERSION_RE = re.compile(r'^\s+version:\s*"?(\d+\.\d+)"?\s*$', re.M)
META_RELEASED_RE = re.compile(r'^\s+released:\s*"?(\d{4}-\d{2}-\d{2})"?\s*$', re.M)


def parse_version_text(text: str) -> Tuple[str, str]:
    """解析 VERSION 短文件，返回 (version, released)；失败返回空串。"""
    version = ""
    released = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key, val = key.strip(), val.strip().strip('"')
        if key == "version":
            version = val
        elif key == "released":
            released = val
    if not VERSION_RE.match(version) or not valid_released(released):
        return "", ""
    return version, released


def valid_released(released: str) -> bool:
    """`YYYY-MM-DD` 且为真实日历日。"""
    if not DATE_RE.match(released or ""):
        return False
    try:
        datetime.strptime(released, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def read_skill_metadata() -> Tuple[str, str]:
    try:
        text = SKILL_MD.read_text(encoding="utf-8")
    except OSError:
        return "", ""
    vm = META_VERSION_RE.search(text)
    rm = META_RELEASED_RE.search(text)
    return (vm.group(1) if vm else "", rm.group(1) if rm else "")


def read_local_version() -> Tuple[str, str, str]:
    """返回 (version, released, error)。error 非空表示本包契约失败。"""
    meta_ver, meta_rel = read_skill_metadata()
    try:
        file_ver, file_rel = parse_version_text(VERSION_FILE.read_text(encoding="utf-8"))
    except OSError:
        return meta_ver, meta_rel, "技能包缺 VERSION 文件"
    if not file_ver:
        return meta_ver, meta_rel, "VERSION 无法解析（须含 version 与 released）"
    if not meta_ver:
        return file_ver, file_rel, "SKILL.md 缺 metadata.version"
    if file_ver != meta_ver:
        return file_ver, file_rel, (
            f"VERSION 为 {file_ver}，SKILL.md metadata.version 为 {meta_ver}")
    if meta_rel and file_rel != meta_rel:
        return file_ver, file_rel, (
            f"VERSION released 为 {file_rel}，SKILL.md metadata.released 为 {meta_rel}")
    if not meta_rel:
        return file_ver, file_rel, "SKILL.md 缺 metadata.released"
    return file_ver, file_rel, ""


def version_key(ver: str) -> Tuple[int, ...]:
    if not VERSION_RE.match(ver or ""):
        return ()
    return tuple(int(x) for x in ver.split("."))


def cache_path() -> Path:
    override = os.environ.get("SYSTEM_DESIGN_DOC_UPDATE_CACHE", "").strip()
    if override:
        return Path(override)
    xdg = os.environ.get("XDG_CACHE_HOME", "").strip()
    root = Path(xdg) if xdg else Path.home() / ".cache"
    return root / "system-design-doc" / "skill-update.json"


def load_cache() -> Optional[Dict]:
    path = cache_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def save_cache(payload: Dict) -> None:
    path = cache_path()
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass


def cache_fresh(cache: Optional[Dict], today: date) -> bool:
    if not cache:
        return False
    raw = str(cache.get("checked_at") or "")
    try:
        checked = datetime.strptime(raw[:10], "%Y-%m-%d").date()
    except ValueError:
        return False
    return (today - checked) < timedelta(days=CACHE_DAYS)


def cache_for_url(cache: Optional[Dict], url: str) -> Optional[Dict]:
    """仅当缓存记录的读取点等于当前有效 URL 时才可复用。"""
    if not cache:
        return None
    if str(cache.get("url") or "") != url:
        return None
    return cache


def fetch_upstream(url: str, timeout: float = 5.0) -> Tuple[str, str, str]:
    """返回 (version, released, error)。"""
    req = urllib.request.Request(
        url, headers={"User-Agent": "system-design-doc-skill-update"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError, ValueError,
            http.client.HTTPException) as exc:
        return "", "", f"无法查询上游：{exc}"
    version, released = parse_version_text(text)
    if not version:
        return "", "", "上游 VERSION 无法解析"
    return version, released, ""


def released_age_days(released: str, today: date) -> Optional[int]:
    try:
        d = datetime.strptime(released, "%Y-%m-%d").date()
    except ValueError:
        return None
    return (today - d).days


def check_skill_update(*, force: bool = False, today: Optional[date] = None,
                       target: str = "") -> Dict:
    """执行一次发现检查，返回可打印的结果字典。不抛网络异常。"""
    today = today or date.today()
    local_ver, local_rel, local_err = read_local_version()
    result = {
        "local_version": local_ver,
        "local_released": local_rel,
        "local_error": local_err,
        "target": target,
        "upstream_version": "",
        "upstream_released": "",
        "status": "无法查询",
        "source": "",
        "hint": "",
        "age_days": released_age_days(local_rel, today) if local_rel else None,
    }
    if local_err:
        result["hint"] = local_err
        return result

    no_net = os.environ.get("SYSTEM_DESIGN_DOC_NO_NETWORK", "").strip() in (
        "1", "true", "yes")
    url = os.environ.get("SYSTEM_DESIGN_DOC_VERSION_URL", "").strip() or DEFAULT_URL
    cache = cache_for_url(load_cache(), url)

    if not force and cache_fresh(cache, today) and cache.get("upstream_version"):
        result["upstream_version"] = str(cache.get("upstream_version") or "")
        result["upstream_released"] = str(cache.get("upstream_released") or "")
        result["source"] = "缓存"
    elif no_net:
        if cache and cache.get("upstream_version"):
            result["upstream_version"] = str(cache.get("upstream_version") or "")
            result["upstream_released"] = str(cache.get("upstream_released") or "")
            result["source"] = "缓存（已关闭网络）"
        else:
            result["source"] = "已关闭网络"
            result["hint"] = "未能确认是否最新"
            return result
    else:
        up_ver, up_rel, err = fetch_upstream(url)
        if err:
            if cache and cache.get("upstream_version"):
                result["upstream_version"] = str(cache.get("upstream_version") or "")
                result["upstream_released"] = str(cache.get("upstream_released") or "")
                result["source"] = "缓存（本次未能查询）"
                result["hint"] = err + "；未能确认是否最新"
            else:
                result["source"] = "网络失败"
                result["hint"] = err + "；未能确认是否最新"
                return result
        else:
            result["upstream_version"] = up_ver
            result["upstream_released"] = up_rel
            result["source"] = "网络"
            save_cache({
                "checked_at": today.isoformat(),
                "upstream_version": up_ver,
                "upstream_released": up_rel,
                "url": url,
            })

    local_k, up_k = version_key(local_ver), version_key(result["upstream_version"])
    if not up_k:
        result["status"] = "无法查询"
        result["hint"] = result["hint"] or "未能确认是否最新"
        return result
    if local_k == up_k:
        result["status"] = "已对齐"
    elif local_k < up_k:
        result["status"] = "有更新"
    else:
        result["status"] = "已装超前"
        result["hint"] = "已装版本高于上游正式源，请核对本包是否为正式发布"

    hints = []
    if result["hint"]:
        hints.append(result["hint"])
    age = result["age_days"]
    if result["status"] == "有更新":
        hints.append(
            f"已装 {local_ver}（发布于 {local_rel}），上游 {result['upstream_version']}"
            f"（发布于 {result['upstream_released'] or '未知'}）。"
            "建议安排升级技能包；是否改系统层文档须在升级后按 spec-upgrade 影响表判定。")
        if age is not None and age >= AGE_STALE_DAYS:
            hints.append(f"本包发布已超过 {AGE_STALE_DAYS} 天，较久未同步。")
        elif age is not None and age >= AGE_NOTICE_DAYS:
            hints.append(f"本包发布已超过 {AGE_NOTICE_DAYS} 天。")
        if local_k and up_k and (up_k[0] > local_k[0] or (
                len(up_k) > 1 and len(local_k) > 1 and up_k[1] - local_k[1] >= 10)):
            hints.append("版本跨度较大，只说明较久未同步，不代表必须批量改文档。")
    if target and local_ver and target != local_ver:
        hints.append(
            f"项目目标 {target} 与已装 {local_ver} 不一致，升级未完成；"
            "写新系统文档、定稿或创建系统发布前须确认目标或退回技能包。")
    result["hint"] = " ".join(hints)
    return result


def format_report(result: Dict) -> str:
    lines = [
        "system-design-doc 技能包版本",
        f"- 已装：{result.get('local_version') or '未知'}"
        + (f"（发布于 {result['local_released']}）" if result.get("local_released") else ""),
        f"- 上游：{result.get('upstream_version') or '未知'}"
        + (f"（发布于 {result['upstream_released']}）" if result.get("upstream_released") else ""),
        f"- 状态：{result.get('status')}",
        f"- 查询：{result.get('source') or '—'}",
    ]
    if result.get("target"):
        lines.append(f"- 项目目标：{result['target']}")
    if result.get("local_error"):
        lines.append(f"- 本包契约：{result['local_error']}")
    if result.get("hint"):
        lines.append(f"- 说明：{result['hint']}")
    return "\n".join(lines)


def local_contract_error() -> str:
    return read_local_version()[2]
