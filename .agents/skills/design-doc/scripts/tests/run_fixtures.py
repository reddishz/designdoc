#!/usr/bin/env python3
"""`check_docs.py` 的规则回归集跑台。

`fixtures/` 下每条夹具是一份最小设计文档（多为 L2，亦含 EVAL 等文档型），刻意触发
（或刻意不触发）某一条校验规则。`glossary_fixtures/` 是自成一体的 `ued/` 场景目录，
验证术语表 / 术语块规则；`skill_link_fixtures/` 验证技能包内部 `#锚点` 可达性。
跑台末尾对本包执行 `--check-templates` 冒烟，并跑哨兵内写作约束 / 技能包路径的正反例。改动 `check_docs.py` 后跑一遍，可确认
既有规则没有静默退化。

跑台只断言**目标问题名**（见 `EXPECT`），忽略夹具因极简结构必然产生的结构性
噪声（见 `NOISE`）——夹具只为验证单条规则，不追求自身是一份合规文档。

用法：
    python3 scripts/tests/run_fixtures.py       # 全量
    python3 scripts/tests/run_fixtures.py -v    # 附带每条夹具的命中详情

测试环境依赖（仅本跑台，非正式规范）：须能 `import yaml`（PyYAML），否则含基线
成员状态等夹具会被检查器跳过而假漏报；缺依赖时本脚本以环境错误退出。
"""
import contextlib
import io
import re
import sys
import subprocess
from collections import defaultdict
from pathlib import Path


def require_test_deps() -> None:
    """跑台前置：基线类夹具依赖 PyYAML；缺则不得伪装成规则回归失败。"""
    try:
        import yaml  # noqa: F401
    except ImportError:
        print(
            "ERROR: 测试环境缺少 PyYAML（`pip install pyyaml`）。\n"
            "基线相关夹具在无 yaml 时会被 check_docs 跳过，不能当作规则漏报。\n"
            "此依赖仅约束 scripts/tests/run_fixtures.py，不改变正式检查规则。",
            file=sys.stderr,
        )
        sys.exit(2)

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"
LINK_FIXTURES = ROOT / "skill_link_fixtures"
CHECKER = ROOT.parent / "check_docs.py"

SECTION = re.compile(r"^###\s+(?:ERROR|WARNING|INFO)")
ITEM = re.compile(r"^\d+\.\s+(.+?)\s*$")
# 夹具名 MAY 带项目编码前缀（如 `W3T-L2-929-prefix-digit.md`），前缀字符集与
# check_docs.py 的 PROJECT_PREFIX 同口径。
# 夹具名：层文档 L{n}-…，或文档型 ADR/EVAL/REF-…；MAY 带项目编码前缀。
FIXTURE = re.compile(
    r"((?:[A-Z][A-Z0-9]{1,4}-)?(?:L\d+|ADR|EVAL|REF)-\d+-[a-z0-9\-]+)\.md"
)
LINK_FILE = re.compile(r"([^/\\]+\.md):")

# 技能包锚点夹具 → 期望命中的目标问题名（空集 = 正例，MUST 零命中）。
LINK_EXPECT = {
    "ok-link.md": set(),
    "target.md": set(),
    "broken-link.md": {"技能包锚点不可达", "技能包链目标不存在"},
}

# 夹具极简（无变更记录表、无清单表、无完整章节、编码从 9xx 起跳）必然触发的
# 结构性问题，与本回归集要验证的规则无关，一律不计入断言。
NOISE = {
    "缺少变更记录", "缺少细项编码清单", "缺少必需章节", "引用悬空",
    "细项未登记入清单", "编码序列存在缺口", "细项待定稿", "文档待定稿",
    "草案待定稿",
    # 夹具不随规范升级补 `design-doc版本`；该项的正反例由 run_spec_version_cases 专测
    "文档缺design-doc版本",
    # 夹具目录没有项目根 AGENTS.md / 常驻规则；该项的正反例由 run_agents_block_cases 专测
    "项目缺 AGENTS.md",
    "缺 design-doc 常驻规则",
}

# 夹具 → 期望命中的目标问题名（空集 = 该规则的正例，MUST 零命中）。
# 夹具名即规则语义，改检查器的问题名时 MUST 同步此表。
EXPECT = {
    # —— 治理段（属性行组首四行） ——
    "L2-902-no-status":           {"定义块缺细项状态属性行"},
    "L2-903-status-not-first":    {"细项状态未位于属性行组首行"},
    "L2-904-gov-order":           {"治理段顺序错乱"},
    "L2-905-gov-missing":         {"治理段缺行"},
    "L2-906-gov-badval":          {"修订版本号取值非法", "创建日期取值非法",
                                   "最后修订日期取值非法"},
    # —— 追溯段（属性行组末尾，出处 → 来源 → 依赖） ——
    "L2-907-trace-mid":           {"追溯段未位于属性行组末尾"},
    "L2-908-trace-order":         {"追溯段顺序错乱"},
    "L2-909-src-nolink":          {"来源值缺链接"},
    "L2-910-origin-link":         {"出处值含链接"},
    # `来源` MAY 多行（每行一个来源对象），同名多行 MUST NOT 被判为顺序错乱
    "L2-928-trace-multi-source":  set(),
    "L2-934-dep-ok-multi":        set(),
    "L2-935-dep-before-src":      {"追溯段顺序错乱"},
    "L2-936-dep-nolink":          {"依赖值缺链接"},
    "L2-937-dep-on-chugao":       {"依赖指向初稿"},
    "L2-938-dep-same-source":     {"依赖与来源指向同一对象"},
    "L2-939-nfr-cat-ok":          set(),
    "L2-940-nfr-cat-bad":         {"类别取值非法"},
    "L2-986-nfr-cat-legacy":      {"类别取值非法"},
    "L2-993-title-sep-ascii":     {"细项标题行分隔符不合规", "类别取值非法"},
    "L2-994-title-sep-ok":        {"类别取值非法"},
    # TC `测试类型` / `测试优先级` 封闭枚举（可靠性等无专属取值者取 `系统`；`非功能` 非取值）
    "L6-987-tc-type-ok":          set(),
    "L6-988-tc-type-nonfunc":     {"测试类型取值非法"},
    "L6-989-tc-prio-bad":         {"测试优先级取值非法"},
    # 锁定类型只在其所回答的层定义；废弃项无法迁移，不报
    "L5-990-fr-wrong-layer":      {"类型码定义层级不符"},
    "L2-991-tc-wrong-layer":      {"类型码定义层级不符"},
    "L5-992-void-wrong-layer-ok": set(),
    "L5-995-ddu-ok":              set(),
    "L4-996-ddu-wrong-layer":     {"类型码定义层级不符"},
    "L5-997-table-graph-ok":      set(),
    "L5-998-item-nest-bad":       {"细项定义块嵌套"},
    "L2-999-table-wrong-layer":   {"TABLE 定义层级不允许"},
    "L2-941-formal-no-verify":    {"正式需求缺验证方式"},
    "L2-942-formal-tbd":          {"正式文档含待定"},
    "L2-943-chugao-tbd-ok":       set(),
    # —— 层级门控（解冻自顶向下、定稿与整份废止自底向上） ——
    "L2-915-gate-draft-item":     {"细项草案而文档正式", "文档定稿前置未满足"},
    "L2-916-gate-new-item":       {"文档定稿前置未满足"},
    "L2-917-gate-ok-draftdoc":    set(),
    # 整份废弃：文档 `废弃` 而仍有未废弃细项 → ERROR；全部已废弃或无细项 → 不报该问题
    "L2-944-docvoid-live-item":   {"废弃文档仍含未废弃细项"},
    "L2-945-docvoid-all-void-ok": set(),
    "L2-946-docvoid-empty-ok":    set(),
    # 依据方向：`正式` / `草案` 细项 MUST NOT 依据 `初稿` 细项；`出处` / `来源` / `落实记录` 豁免，`依赖` 不豁免
    # （932 里 `PLN 落实记录 → FR` 与 `FR 来源 → PLN` 互相回指，若同受约束则两项谁都定不了稿；
    #  933 锁死豁免的**边界**——追溯段固定在属性行组末尾、正文段在其后，豁免若按「段」放行
    #  会把正文段整段吞掉，使带 `来源` 的常态定义块完全不受检）
    "L2-931-dep-on-chugao":       {"正式或草案细项依据初稿细项"},
    "L2-932-dep-trace-exempt":    set(),
    "L2-933-dep-prose-after-trace": {"正式或草案细项依据初稿细项"},
    # —— 修订版本号 / 最后修订日期 的不变式 ——
    "L2-918-rev-draft-one":       {"修订版本号与状态不一致"},
    "L2-919-rev-chugao-two":      {"修订版本号与状态不一致"},
    "L2-920-date-late":           {"最后修订日期晚于变更记录"},
    "L2-921-date-ok":             set(),
    # —— PLN：落实情况与细项状态正交 ——
    "L2-911-pln-landed-norecord": {"已落实但无落实记录"},
    "L2-912-pln-nofield":         {"PLN 缺落实情况"},
    "L2-913-pln-badval":          {"PLN 落实情况取值非法"},
    "L2-914-pln-ok-landed":       set(),
    # —— 废弃登记字段 `替代方案` 的值形态（链接 / 「无」） ——
    "L2-922-dep-bare-code":       {"替代方案值缺链接"},
    "L2-923-dep-link-ok":         set(),
    # —— 初稿期作废：与 `正式→废弃` 走同一条流程，编号原地保留、`修订版本号` 保持 1 ——
    # 作废项状态为 `废弃`，因此所在文档仍可定稿（不触发「文档定稿前置未满足」）
    "L2-930-chugao-void-ok":      set(),
    # —— 属性名白名单（《属性行定义集（封闭）》）——
    # 反例覆盖三类野属性名：散文槽位、规范关键字 / 写作提要词、跨类型码误用
    "L2-926-attr-wild":           {"属性名未在定义集内"},
    "L2-927-attr-prose-ok":       set(),
    # —— 项目编码前缀（字符集见 coding-system.md ·《项目编码规则》）——
    # 带前缀时：文档编码的层级段 MUST 取自序号前一段，细项编码 MUST 切为
    # 项目编码 + 类型码（前缀含数字时不得被当成类型码的一部分）
    "W3T-L2-929-prefix-digit":    set(),
    # —— 全合规正例：仅余「目标细项未回指 PLN」，因夹具内 FR 刻意不回指 ——
    "L2-901-ok-full":             {"落实目标未回指 PLN"},
    # —— 文档修订号 / 基线谱系 ——
    "L2-947-legacy-docver":       {"文档元信息仍用版本字段"},
    "L2-948-lineage-chugao":      {"初稿带基线谱系"},
    "L2-949-lineage-exit":        {"退出版本须已废弃"},
    "L2-950-unfreeze-noinc":      {"解冻未递增修订号"},
    "L2-951-void-lineage":        {"初稿期作废带基线谱系"},
    # —— 产品基线 baselines/vX.Y.yaml ——
    "L2-952-baseline-ok":         set(),
    "L2-953-baseline-informal":   {"产品基线成员非正式"},
    # —— 本文引用钉住表 / 简写解析 ——
    # 同一作用域内简写（可跨文档）不报；歧义与缺钉住行必报
    "W3T-L2-959-prefix-target":   set(),
    "L2-960-pin-missing":         {"缺本文引用钉住行"},
    "L2-961-pin-ok":              set(),
    "L2-962-shorthand-cross":     set(),
    "L2-980-shorthand-ambiguous": {"简写编码歧义"},
    # 序号位宽：2–4 位均可解析（写入默认三位补零，超过 999 自然四位）
    "L2-963-width-ok":            set(),
    # —— 废弃类别 / 原因与废弃后受控复活 ——
    "L2-964-void-bad-category":   {"废弃类别非法"},
    "L2-965-void-empty-reason":   {"废弃原因为空"},
    "L2-966-revive-ok":           set(),
    "L2-967-revive-banner":       {"细项废弃标记与状态不一致"},
    "L2-968-revive-early":        {"复活时间早于废弃时间"},
    "L2-969-doc-revive-banner":   {"复活后仍保留废弃横幅"},
    "L2-970-doc-revive-ok":       set(),
    # —— 维护性变更：`变更记录` 维护行 ——
    # 维护行沿用当前修订号（全角括号、无空格），位于同号语义行之上；说明为一个或
    # 多个批次片段（`；` 连接、最新在前、末尾一次 `；语义不变`）；同号后续维护
    # 追加片段而非新起一行（存量多行保留、不追溯）
    "L2-971-maint-row-ok":        set(),
    "L2-972-maint-row-misplaced": {"维护行未置于同号语义行之上"},
    "L2-973-maint-row-ghost":     {"维护行引用的修订号不存在"},
    "L2-974-maint-row-badmark":   {"维护行标记格式错误"},
    "L2-975-maint-row-desc":      {"维护行说明格式错误"},
    # 旧称不再有专用属性：写进定义块即按自造属性名报错
    "L2-976-oldname-field":       {"属性名未在定义集内"},
    # 同号多批次合并为一行（最新在前）；片段乱序必报
    "L2-981-maint-merge-ok":      set(),
    "L2-979-maint-order-bad":     {"维护片段未按批次日期倒序"},
    # 存量同号多行保留不迁移，不新增告警
    "L2-982-maint-legacy-dup-ok": set(),
    # 语义行里的「解冻」指向细项 / 上游文档时，不触发本文档递增判定
    "L2-983-item-unfreeze-ok":    set(),
    "L2-984-upstream-unfreeze-ok": set(),
    # 作废是状态转换：文档 `→废弃` 写一条语义行，修订号不变
    "L2-985-docvoid-row-ok":      set(),
    # —— EVAL 文档级基线评估报告 ——
    "EVAL-901-ok":                set(),
    "EVAL-902-no-scope":          {"EVAL缺少必需章节"},
    "EVAL-903-bad-meta":          {"EVAL对照版本格式错误", "EVAL评估日期格式错误",
                                   "EVAL评估类型非法", "EVAL后续动作非法"},
    "EVAL-904-preamble-leak":     {"疑似模板前置泄漏"},
}

# 术语表夹具是自成一体的 `ued/` 场景目录（各含 README、可选 glossary.md 与
# L2 文档）。它们不能放进 `fixtures/`：只要目录里出现 glossary.md，检查器就会
# 对**所有**夹具启用术语校验，污染既有断言。
GLOSSARY_FIXTURES = ROOT / "glossary_fixtures"

GLOSSARY_TITLES = {
    "术语章节重复", "术语章节层级错误", "术语章节标题待迁移", "术语章节位置靠后",
    "术语章节使用表格", "术语定义缺失", "术语标题与名称不一致", "术语重复定义",
    "缺少全局术语表", "术语表位置非法", "术语表元信息缺失", "术语表修订号非法",
    "术语表日期格式错误", "术语表含编码或状态字段", "术语表缺变更记录",
    "术语表缺少固定四列表", "术语表列不合规", "术语表字段缺失", "术语名称重复",
    "术语定义位置非法", "术语定义位置错误", "术语定义未找到", "术语未登记",
    "所用术语含链接或编码", "所用术语无法解析", "所用术语重复本文定义",
    "README未登记术语表", "文档修订号与变更记录不一致",
}

# 场景目录名 → 期望命中的问题名（空集 = 正例，MUST 零命中）。
GLOSSARY_EXPECT = {
    "ok":                        set(),
    "ok-empty":                  set(),
    "duplicate-definition":      {"术语重复定义"},
    "duplicate-name":            {"术语名称重复"},
    "missing-registration":      {"术语未登记"},
    "bad-location":              {"术语定义位置非法"},
    "shorthand-location":        {"术语定义位置非法"},
    "wrong-doc-location":        {"术语定义位置错误"},
    "term-not-found":            {"术语定义未找到"},
    "used-term-missing":         {"所用术语无法解析"},
    "used-term-link":            {"所用术语含链接或编码", "所用术语无法解析"},
    "used-term-own":             {"所用术语重复本文定义"},
    "no-glossary":               {"缺少全局术语表"},
    "no-glossary-used":          {"缺少全局术语表"},
    "missing-english":           {"术语定义缺失"},
    "heading-mismatch":          {"术语标题与名称不一致"},
    "extra-column":              {"术语表列不合规"},
    "missing-column":            {"术语表缺少固定四列表"},
    "glossary-field-missing":    {"术语表字段缺失"},
    "glossary-bad-date":         {"术语表日期格式错误"},
    "glossary-state-field":      {"术语表含编码或状态字段"},
    "table-in-doc-term-section": {"术语章节使用表格"},
    "term-section-nested":       {"术语章节层级错误", "术语章节标题待迁移"},
    "term-section-late":         {"术语章节位置靠后"},
    "term-section-duplicate":    {"术语章节重复"},
    "glossary-meta":             {"术语表修订号非法", "术语表元信息缺失",
                                  "术语表缺变更记录"},
    "rev-mismatch":              {"文档修订号与变更记录不一致"},
    "readme-no-link":            {"README未登记术语表"},
    "app-glossary":              {"术语表位置非法"},
    "maint-ok":                  set(),
}


def parse(report):
    """把检查报告解析为 {夹具名: {问题名, ...}}。

    报告排版为 `### ERROR（N）` 分节 → `N. 问题名` → 缩进详情行（含夹具路径）。
    同一问题名可挂多条详情行；归属同一夹具时只记一次（断言看的是"有没有命中"，
    不是"命中几次"）。
    """
    got = defaultdict(set)
    cur = None
    for line in report.split("\n"):
        if SECTION.match(line):
            cur = None                      # 跨分节不复用问题名
            continue
        m = ITEM.match(line)
        if m:
            cur = m.group(1).strip()
            continue
        if cur:
            f = FIXTURE.search(line)
            if f:
                got[f.group(1)].add(cur)
    return {k: v - NOISE for k, v in got.items()}


def _load_checker():
    import importlib.util
    spec = importlib.util.spec_from_file_location("check_docs", CHECKER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_skill_links(issues):
    """把技能包锚点问题归到夹具文件名。"""
    got = defaultdict(set)
    for issue in issues:
        m = LINK_FILE.search(issue["description"])
        if m:
            got[m.group(1)].add(issue["title"])
    return dict(got)


def run_skill_link_fixtures(verbose):
    """正反夹具：ok-link 零命中；broken-link 必报不可达与缺文件。"""
    check_docs = _load_checker()
    issues = []
    check_docs.check_package_internal_links(
        LINK_FIXTURES, lambda lv, title, desc: issues.append(
            {"level": lv, "title": title, "description": desc}),
        exclude_tests=False)
    got = parse_skill_links(issues)
    on_disk = {p.name for p in LINK_FIXTURES.glob("*.md")}
    fails = []
    for name in sorted(LINK_EXPECT):
        want, have = LINK_EXPECT[name], got.get(name, set())
        missing, unexpected = want - have, have - want
        if missing or unexpected:
            fails.append((name, missing, unexpected))
        if verbose:
            mark = "FAIL" if (missing or unexpected) else "ok  "
            print(f"  [{mark}] {name}")
    orphan = sorted(on_disk - set(LINK_EXPECT))
    stale = sorted(set(LINK_EXPECT) - on_disk)
    print(f"技能包锚点夹具 {len(LINK_EXPECT)} 条，通过 "
          f"{len(LINK_EXPECT) - len(fails)} 条")
    for name, missing, unexpected in fails:
        print(f"  FAIL {name}")
        if missing:
            print(f"       漏报：{'、'.join(sorted(missing))}")
        if unexpected:
            print(f"       误报：{'、'.join(sorted(unexpected))}")
    for name in orphan:
        print(f"  FAIL {name}：夹具存在但未在 LINK_EXPECT 登记期望")
        fails.append((name, set(), set()))
    for name in stale:
        print(f"  FAIL {name}：LINK_EXPECT 登记的夹具已不在 skill_link_fixtures/")
        fails.append((name, set(), set()))
    return 1 if (fails or orphan or stale) else 0


def run_glossary_fixtures(verbose):
    """术语表 / 术语块场景：逐目录跑完整检查，只断言术语相关的问题名。"""
    check_docs = _load_checker()
    scenarios = sorted(p for p in GLOSSARY_FIXTURES.iterdir() if p.is_dir())
    got = {}
    for scenario in scenarios:
        checker = check_docs.DesignDocChecker(str(scenario))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        got[scenario.name] = {i["title"] for i in checker.issues
                              if i["title"] in GLOSSARY_TITLES}

    on_disk = {p.name for p in scenarios}
    fails = []
    for name in sorted(GLOSSARY_EXPECT):
        want, have = GLOSSARY_EXPECT[name], got.get(name, set())
        missing, unexpected = want - have, have - want
        if missing or unexpected:
            fails.append((name, missing, unexpected))
        if verbose:
            mark = "FAIL" if (missing or unexpected) else "ok  "
            print(f"  [{mark}] {name}")
    orphan = sorted(on_disk - set(GLOSSARY_EXPECT))
    stale = sorted(set(GLOSSARY_EXPECT) - on_disk)
    total = len(GLOSSARY_EXPECT)
    print(f"术语表场景 {total} 条，通过 {total - len(fails)} 条")
    for name, missing, unexpected in fails:
        print(f"  FAIL {name}")
        if missing:
            print(f"       漏报：{'、'.join(sorted(missing))}")
        if unexpected:
            print(f"       误报：{'、'.join(sorted(unexpected))}")
    for name in orphan:
        print(f"  FAIL {name}：场景存在但未在 GLOSSARY_EXPECT 登记期望")
    for name in stale:
        print(f"  FAIL {name}：GLOSSARY_EXPECT 登记的场景已不在 glossary_fixtures/")
    return 1 if (fails or orphan or stale) else 0


def run_baseline_bump_cases():
    """产品基线动作：首份基线 PATCH 可增删成员且增量恒空；非首份成员变化须立
    新基线；首份创建不写谱系，冻结时按最终 items 归属，并清掉开发期残留。"""
    import tempfile
    import yaml

    check_docs = _load_checker()
    readme_text = """# 基线测试

## 项目元信息

| 字段 | 值 |
|------|----|
| project_name | 基线测试 |
| project_code | BASE |
| 产品版本 | v1.0 |

## 产品基线

| 产品基线 | 日期 | 说明 |
|----------|------|------|
"""

    def doc_text(code, num, title, status):
        return f"""# L2-{num:03d}-bump

## 文档信息

| 属性 | 值 |
| ---- | -- |
| 文档编码 | L2-{num:03d} |
| 层级 | L2 - 系统需求 |
| 修订版本号 | 1 |
| 状态 | 初稿 |
| 作者 | 测试 |
| 创建日期 | 2026-01-15 |
| 最后更新 | 2026-01-15 |

## 需求定义

<a id="{code.lower()}"></a>
### {code}：{title}

- **细项状态**：{status}
- **修订版本号**：1
- **创建日期**：2026-01-15
- **最后修订日期**：2026-01-15
- **优先级**：P1
- **验证方式**：单元测试
"""

    fails = []

    def check(name, cond):
        if not cond:
            fails.append(name)

    def load(root, pv):
        return yaml.safe_load((root / "baselines" / f"{pv}.yaml").read_text(
            encoding="utf-8"))

    def bump(root, **kw):
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.bump_product_version(**kw)

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(readme_text, encoding="utf-8")
        a = root / "L2-901-bump.md"
        b = root / "L2-902-bump.md"
        c = root / "L2-903-bump.md"
        d = root / "L2-904-bump.md"
        a.write_text(doc_text("FR-901", 901, "甲", "正式"), encoding="utf-8")
        b.write_text(doc_text("FR-902", 902, "乙", "草案"), encoding="utf-8")
        c.write_text(doc_text("FR-903", 903, "丙", "草案"), encoding="utf-8")
        d.write_text(doc_text("FR-904", 904, "丁", "正式"), encoding="utf-8")

        bump(root, note="首份")
        v10 = load(root, "v1.0")
        check("首份 items",
              [i["code"] for i in v10["items"]] == ["FR-901", "FR-904"])
        check("首份 prev", v10.get("prev") in (None, "null"))
        check("首份增量恒空",
              v10["added"] == [] and v10["removed"] == [] and v10["changed"] == [])
        check("首份创建不写谱系",
              "**引入版本**" not in a.read_text(encoding="utf-8")
              and "**退出版本**" not in a.read_text(encoding="utf-8")
              and "**引入版本**" not in d.read_text(encoding="utf-8")
              and "**退出版本**" not in d.read_text(encoding="utf-8"))

        b.write_text(b.read_text(encoding="utf-8").replace(
            "**细项状态**：草案", "**细项状态**：正式"), encoding="utf-8")
        bump(root, patch=True, note="首份纳入 FR-902")
        v10 = load(root, "v1.0")
        check("首份 PATCH 纳入 items",
              [i["code"] for i in v10["items"]] == ["FR-901", "FR-902", "FR-904"])
        check("首份 PATCH 纳入不记增量",
              v10["added"] == [] and v10["removed"] == [] and v10["changed"] == [])
        check("首份 PATCH 升 tip", v10["baseline_revision"] == "v1.0.1")
        check("首份 PATCH 不回写谱系",
              "**引入版本**" not in b.read_text(encoding="utf-8"))
        check("PATCH 不改 README 两段号",
              "| 产品版本 | v1.0 |" in (root / "README.md").read_text(encoding="utf-8"))
        release_rows = [
            ln for ln in (root / "README.md").read_text(encoding="utf-8").splitlines()
            if ln.startswith("| v1.0")]
        check("基线记录每次动作一行且首列为基线",
              len(release_rows) == 2
              and {r.split("|")[1].strip() for r in release_rows}
              == {"v1.0.0", "v1.0.1"})

        c.write_text(c.read_text(encoding="utf-8").replace(
            "**细项状态**：草案", "**细项状态**：正式"), encoding="utf-8")
        bump(root, patch=True, note="首份再纳入 FR-903")
        v10 = load(root, "v1.0")
        check("首份 PATCH 再次纳入",
              [i["code"] for i in v10["items"]]
              == ["FR-901", "FR-902", "FR-903", "FR-904"])
        check("首份 PATCH 累计不记增量",
              v10["added"] == [] and v10["removed"] == [] and v10["changed"] == [])
        check("首份 PATCH 再升 tip", v10["baseline_revision"] == "v1.0.2")

        c.write_text(c.read_text(encoding="utf-8").replace(
            "**细项状态**：正式", "**细项状态**：废弃"), encoding="utf-8")
        bump(root, patch=True, note="首份退出 FR-903")
        v10 = load(root, "v1.0")
        check("首份 PATCH 退出 items",
              [i["code"] for i in v10["items"]] == ["FR-901", "FR-902", "FR-904"])
        check("首份 PATCH 退出不记增量",
              v10["added"] == [] and v10["removed"] == [] and v10["changed"] == [])
        check("首份 PATCH 退出升 tip", v10["baseline_revision"] == "v1.0.3")
        check("首份 PATCH 未写谱系",
              "**引入版本**" not in c.read_text(encoding="utf-8")
              and "**退出版本**" not in c.read_text(encoding="utf-8"))

        d.write_text(d.read_text(encoding="utf-8").replace(
            "**细项状态**：正式", "**细项状态**：废弃"), encoding="utf-8")
        bump(root, patch=True, note="首份退出 FR-904")
        v10 = load(root, "v1.0")
        check("首份 PATCH 再退出 items",
              [i["code"] for i in v10["items"]] == ["FR-901", "FR-902"])
        check("首份 PATCH 再退出不记增量",
              v10["added"] == [] and v10["removed"] == [] and v10["changed"] == [])
        check("首份 PATCH 再退出升 tip", v10["baseline_revision"] == "v1.0.4")

        d.write_text(d.read_text(encoding="utf-8").replace(
            "- **最后修订日期**：2026-01-15\n- **优先级**：P1",
            "- **最后修订日期**：2026-01-15\n- **引入版本**：v1.0\n"
            "- **退出版本**：v1.0\n- **优先级**：P1"), encoding="utf-8")
        check("注入残留谱系",
              "**引入版本**：v1.0" in d.read_text(encoding="utf-8")
              and "**退出版本**：v1.0" in d.read_text(encoding="utf-8"))

        bump(root, note="冻结 v1.0")
        v11 = load(root, "v1.1")
        check("v1.1 prev", str(v11.get("prev")) == "v1.0.4")
        check("v1.1 无增量",
              v11["added"] == [] and v11["removed"] == [] and v11["changed"] == [])
        check("冻结按最终 items 回写首份成员",
              "**引入版本**：v1.0" in a.read_text(encoding="utf-8")
              and "**引入版本**：v1.0" in b.read_text(encoding="utf-8"))
        check("冻结清除初始成员残留谱系",
              "**引入版本**" not in d.read_text(encoding="utf-8")
              and "**退出版本**" not in d.read_text(encoding="utf-8"))
        check("冻结不为已退出成员写谱系",
              "**引入版本**" not in c.read_text(encoding="utf-8")
              and "**退出版本**" not in c.read_text(encoding="utf-8"))

        c.write_text(c.read_text(encoding="utf-8").replace(
            "**细项状态**：废弃", "**细项状态**：正式"), encoding="utf-8")
        try:
            bump(root, patch=True, note="非首份纳入 FR-903")
            check("非首份拒绝新增成员 PATCH", False)
        except RuntimeError as exc:
            check("非首份拒绝新增成员 PATCH", "成员进出不能 PATCH" in str(exc))
        c.write_text(c.read_text(encoding="utf-8").replace(
            "**细项状态**：正式", "**细项状态**：废弃"), encoding="utf-8")

        a.write_text(a.read_text(encoding="utf-8").replace(
            "**细项状态**：正式", "**细项状态**：废弃"), encoding="utf-8")
        try:
            bump(root, patch=True, note="非首份退出 FR-901")
            check("非首份拒绝删除成员 PATCH", False)
        except RuntimeError as exc:
            check("非首份拒绝删除成员 PATCH", "成员进出不能 PATCH" in str(exc))
        a.write_text(a.read_text(encoding="utf-8").replace(
            "**细项状态**：废弃", "**细项状态**：正式"), encoding="utf-8")

        b.write_text(
            b.read_text(encoding="utf-8")
            .replace("- **修订版本号**：1", "- **修订版本号**：2")
            .replace("- **最后修订日期**：2026-01-15", "- **最后修订日期**：2026-02-01"),
            encoding="utf-8")
        bump(root, patch=True, note="同步 revision")
        v11 = load(root, "v1.1")
        check("非首份 PATCH revision items",
              [i["code"] for i in v11["items"]] == ["FR-901", "FR-902"])
        check("非首份 PATCH revision 增量",
              v11["added"] == [] and v11["removed"] == [] and v11["changed"] == ["FR-902"])
        check("非首份 PATCH 升 tip", v11["baseline_revision"] == "v1.1.1")

        a.write_text(a.read_text(encoding="utf-8").replace(
            "**细项状态**：正式", "**细项状态**：废弃"), encoding="utf-8")
        bump(root, note="冻结 v1.1")
        v12 = load(root, "v1.2")
        check("v1.2 items", [i["code"] for i in v12["items"]] == ["FR-902"])
        check("v1.2 净差异",
              v12["added"] == [] and v12["removed"] == ["FR-901"]
              and v12["changed"] == [])
        check("冻结回写漂移退出",
              "**退出版本**：v1.2" in a.read_text(encoding="utf-8")
              and "**引入版本**：v1.0" in a.read_text(encoding="utf-8"))
        check("非首份不重复归属引入版本",
              "**引入版本**：v1.0" in b.read_text(encoding="utf-8")
              and "**引入版本**：v1.1" not in b.read_text(encoding="utf-8"))
        check("v1.0 历史快照保持",
              [i["code"] for i in load(root, "v1.0")["items"]] == ["FR-901", "FR-902"])
        v11_hist = load(root, "v1.1")
        check("v1.1 历史增量保留",
              v11_hist["added"] == [] and v11_hist["removed"] == []
              and v11_hist["changed"] == ["FR-902"])

        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        baseline_noise = [
            i for i in checker.issues
            if any(k in i["title"] for k in ("基线", "谱系", "产品版本"))
        ]
        check("冻结结果通过基线校验", not baseline_noise)

        readme = root / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8").replace(
            "| 产品版本 | v1.2 |", "| 产品版本 | v1.1 |"), encoding="utf-8")
        try:
            bump(root, patch=True, note="越权")
            check("历史基线拒绝 PATCH", False)
        except RuntimeError as exc:
            check("历史基线拒绝 PATCH", "历史基线只读" in str(exc))

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(readme_text, encoding="utf-8")
        (root / "L2-904-bump.md").write_text(
            doc_text("FR-904", 904, "丁", "正式"), encoding="utf-8")
        (root / "baselines").mkdir()
        (root / "baselines" / "v1.0.yaml").write_text(yaml.safe_dump({
            "product_version": "v1.0",
            "baseline_revision": "v1.0.0",
            "created": "2026-01-15",
            "updated": "2026-01-15",
            "prev": None,
            "patch_log": [{"baseline_revision": "v1.0.0", "date": "2026-01-15",
                           "note": "首份"}],
            "added": ["FR-904"],
            "removed": [],
            "changed": [],
            "items": [{"code": "FR-904", "type": "FR", "title": "丁",
                       "revision": 1, "doc": "L2-904"}],
        }, allow_unicode=True), encoding="utf-8")
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        check("首份非空增量被拒绝",
              any(i["title"] == "产品基线增量不一致"
                  and "首份基线无前驱" in i["description"]
                  for i in checker.issues))

    # 标题取值：只读细项自己的定义位；格式不符取空，不得回退到上一个标题
    import baseline_ops
    doc_lines = [
        "### XX-RUL-001：甲规则", "", "- **细项状态**：正式", "",
        "### XX-RUL-002 乙规则（ASCII 空格）", "", "- **细项状态**：正式",
    ]
    check("标题取值：全角冒号取本项标题",
          baseline_ops.extract_item_title(doc_lines, 1) == "甲规则")
    check("标题取值：ASCII 空格取空，不串位",
          baseline_ops.extract_item_title(doc_lines, 5) == "")
    try:
        baseline_ops.require_titles([{"code": "XX-RUL-002", "title": ""}])
        rejected = False
    except RuntimeError as exc:
        rejected = "XX-RUL-002" in str(exc)
    check("空标题拒绝写入基线", rejected)

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(readme_text, encoding="utf-8")
        (root / "L2-901-bump.md").write_text(
            doc_text("FR-901", 901, "甲", "正式"), encoding="utf-8")
        pln = root / "L2-905-bump.md"
        pln.write_text(
            doc_text("PLN-901", 905, "将来再做", "正式"), encoding="utf-8")
        bump(root, note="首份不含 PLN")
        v10 = load(root, "v1.0")
        check("正式 PLN 不进首份 items",
              [i["code"] for i in v10["items"]] == ["FR-901"])
        bump(root, note="冻结不含 PLN")
        check("冻结不给 PLN 写引入版本",
              "**引入版本**" not in pln.read_text(encoding="utf-8"))
        pln.write_text(pln.read_text(encoding="utf-8").replace(
            "- **最后修订日期**：2026-01-15\n",
            "- **最后修订日期**：2026-01-15\n- **引入版本**：v1.0\n"),
            encoding="utf-8")
        current = root / "baselines" / "v1.1.yaml"
        data = yaml.safe_load(current.read_text(encoding="utf-8"))
        data["items"] = list(v10["items"]) + [{
            "code": "PLN-901", "type": "PLN", "title": "将来再做",
            "revision": 1, "doc": "L2-905",
        }]
        current.write_text(
            yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
            encoding="utf-8")
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        titles = {(i["level"], i["title"]) for i in checker.issues}
        check("当前基线含 PLN 报 ERROR", ("ERROR", "基线含非成员") in titles)
        check("PLN 已写引入版本报 WARNING", ("WARNING", "规划项带引入版本") in titles)
        # 历史 v1.0 不含 PLN，不因当前规则回溯报错
        check("历史基线无 PLN 不误报",
              not any("v1.0.yaml" in i["description"] and i["title"] == "基线含非成员"
                      for i in checker.issues))
        check("README 缺 `## 应用修订号` 报 INFO",
              ("INFO", "缺应用修订号说明") in titles)
        check("README 缺页脚报 INFO",
              ("INFO", "缺 design-doc 页脚") in titles)

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(
            readme_text.replace("| 产品基线 | 日期 | 说明 |", "| 产品版本 | 日期 | 说明 |"),
            encoding="utf-8")
        (root / "L2-901-bump.md").write_text(
            doc_text("FR-901", 901, "甲", "正式"), encoding="utf-8")
        refused = False
        try:
            bump(root, note="旧表头")
        except RuntimeError as exc:
            refused = "产品基线表头" in str(exc)
        check("旧表头基线记录拒绝 --bump-product", refused)
        check("旧表头拒绝时不写基线", not (root / "baselines").exists())

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(
            readme_text.replace("## 产品基线\n\n| 产品基线 | 日期 | 说明 |\n|----------|------|------|\n", ""),
            encoding="utf-8")
        (root / "L2-901-bump.md").write_text(
            doc_text("FR-901", 901, "甲", "正式"), encoding="utf-8")
        refused = False
        try:
            bump(root, note="缺章节")
        except RuntimeError as exc:
            refused = "缺少 `## 产品基线`" in str(exc)
        check("缺少基线记录章节拒绝 --bump-product", refused)
        check("缺章节拒绝时不写基线", not (root / "baselines").exists())

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(
            readme_text.replace("## 产品基线", "## 发版记录"),
            encoding="utf-8")
        (root / "L2-901-bump.md").write_text(
            doc_text("FR-901", 901, "甲", "正式"), encoding="utf-8")
        refused = False
        try:
            bump(root, note="旧章节名")
        except RuntimeError as exc:
            refused = "须为 `## 产品基线`" in str(exc)
        check("旧章节名发版记录拒绝 --bump-product", refused)
        check("旧章节名拒绝时不写基线", not (root / "baselines").exists())

    if fails:
        print("FAIL 产品基线 PATCH/冻结用例未通过")
        for name in fails:
            print(f"     未通过：{name}")
        return 1
    print("产品基线 PATCH/冻结用例通过")
    return 0


def run_single_scope_and_extension_cases():
    """单一作用域守卫、外部术语表、基线扩展字段保留。"""
    import tempfile
    import yaml

    check_docs = _load_checker()
    fails = []

    def check(name, cond):
        if not cond:
            fails.append(name)

    readme = """# 作用域

| 字段 | 值 |
|------|----|
| project_name | 作用域 |
| project_code | SCP |
| 产品版本 | v1.0 |

## 产品基线

| 产品基线 | 日期 | 说明 |
|----------|------|------|
"""

    doc = """# SCP-L2-001-示例

| 属性 | 值 |
|------|----|
| 文档编码 | SCP-L2-001 |
| 层级 | L2 - 系统/产品需求 |
| 修订版本号 | 1 |
| 状态 | 初稿 |
| 作者 | tester |
| 创建日期 | 2026-01-01 |
| 最后更新 | 2026-01-01 |

## 术语和概念

### 订单

- **中文名称**：订单
- **英文名称**：Order

**定义**：客户提交的购买请求。

## 需求定义

<a id="scp-fr-001"></a>
### SCP-FR-001：下单

- **细项状态**：正式
- **修订版本号**：1
- **创建日期**：2026-01-01
- **最后修订日期**：2026-01-01
- **优先级**：P1
- **验证方式**：单元测试

## 变更记录

| 修订版本号 | 日期 | 作者 | 变更说明 |
|------------|------|------|----------|
| 1 | 2026-01-01 | tester | 初稿创建 |
"""

    glossary = """# 全局术语表

| 属性 | 值 |
|------|----|
| 修订版本号 | 1 |
| 作者 | tester |
| 创建日期 | 2026-01-01 |
| 最后更新 | 2026-01-01 |

## 术语

| 中文名称 | 英文名称 | 定义 | 定义位置 |
|----------|----------|------|----------|
| 订单 | Order | 客户提交的购买请求。 | SCP-L2-001 |

## 变更记录

| 修订版本号 | 日期 | 作者 | 变更说明 |
|------------|------|------|----------|
| 1 | 2026-01-01 | tester | 初稿创建 |
"""

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "ued"
        root.mkdir()
        (root / "README.md").write_text(
            "# 系统\n\n## 子系统注册表\n\n"
            "| subsystem_key | 子系统名称 | 目录 | 编码前缀 | 状态 |\n"
            "|---------------|------------|------|----------|------|\n"
            "| crm | CRM | `crm/` | CRM | 正式 |\n",
            encoding="utf-8")
        crm = root / "crm"
        crm.mkdir()
        (crm / "README.md").write_text(readme, encoding="utf-8")
        (crm / "SCP-L2-001-sample.md").write_text(doc, encoding="utf-8")
        (root / "glossary.md").write_text(glossary, encoding="utf-8")

        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        check("系统根被拒",
              any(i["title"] == "系统根需由 system-design-doc 校验"
                  for i in checker.issues))

        checker = check_docs.DesignDocChecker(
            str(crm), glossary_path=str(root / "glossary.md"))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        glossary_errors = [i for i in checker.issues
                           if i["title"] in GLOSSARY_TITLES and i["level"] == "ERROR"]
        check("外部术语表可用", not glossary_errors)
        check("带前缀定义通过",
              not any(i["title"] in ("定义编码前缀不符", "文档编码前缀不符")
                      for i in checker.issues))

        bad = doc.replace("SCP-FR-001", "FR-001").replace(
            "scp-fr-001", "fr-001").replace("SCP-L2-001", "SCP-L2-002")
        (crm / "SCP-L2-002-bad.md").write_text(bad, encoding="utf-8")
        checker = check_docs.DesignDocChecker(
            str(crm), glossary_path=str(root / "glossary.md"))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        check("定义使用简写报错",
              any(i["title"] == "定义编码前缀不符" and i["level"] == "ERROR"
                  for i in checker.issues))
        (crm / "SCP-L2-002-bad.md").unlink()

        sample = crm / "SCP-L2-001-sample.md"
        original = sample.read_text(encoding="utf-8")
        sample.write_text(original + "\n跨子系统引用 `OTH-FR-001`。\n", encoding="utf-8")
        checker = check_docs.DesignDocChecker(
            str(crm), glossary_path=str(root / "glossary.md"))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        check("他作用域前缀引用不判悬空",
              not any(i["title"] == "引用悬空" and "OTH-FR-001" in i["description"]
                      for i in checker.issues))
        sample.write_text(original, encoding="utf-8")

        (crm / "glossary.md").write_text(glossary, encoding="utf-8")
        checker = check_docs.DesignDocChecker(
            str(crm), glossary_path=str(root / "glossary.md"))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        check("子系统内术语表非法",
              any(i["title"] == "术语表位置非法" for i in checker.issues))

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "ued"
        root.mkdir()
        (root / "README.md").write_text(
            "# 旧结构\n\n| 字段 | 值 |\n|------|----|\n| doc_mode | multi_app |\n\n"
            "## 应用注册表\n\n| app_key | 应用名称 | 目录 |\n"
            "|---------|----------|------|\n| crm | CRM | crm/ |\n",
            encoding="utf-8")
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        check("旧多应用结构被拒",
              any(i["title"] == "旧多应用结构需迁移" for i in checker.issues))

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(readme, encoding="utf-8")
        (root / "SCP-L2-001-sample.md").write_text(doc, encoding="utf-8")

        def bump(**kw):
            checker = check_docs.DesignDocChecker(str(root))
            with contextlib.redirect_stdout(io.StringIO()):
                checker.bump_product_version(**kw)

        def load(pv):
            return yaml.safe_load((root / "baselines" / f"{pv}.yaml").read_text(
                encoding="utf-8"))

        bump(note="首份")
        first = load("v1.0")
        first["depends_on"] = [{"subsystem": "oms", "product_version": "v2.5"}]
        first["external_deps"] = [{"name": "identity-provider",
                                   "product_version": "v4.0"}]
        (root / "baselines" / "v1.0.yaml").write_text(
            yaml.safe_dump(first, allow_unicode=True, sort_keys=False),
            encoding="utf-8")

        bump(patch=True, note="PATCH 保留扩展")
        check("PATCH 保留 depends_on",
              load("v1.0").get("depends_on") == first["depends_on"])
        check("PATCH 保留 external_deps",
              load("v1.0").get("external_deps") == first["external_deps"])

        bump(note="MINOR 继承扩展")
        v11 = load("v1.1")
        check("MINOR 继承 depends_on", v11.get("depends_on") == first["depends_on"])
        check("MINOR 继承 external_deps",
              v11.get("external_deps") == first["external_deps"])

    if fails:
        print("FAIL 单一作用域 / 扩展字段用例未通过")
        for name in fails:
            print(f"     未通过：{name}")
        return 1
    print("单一作用域 / 扩展字段用例通过")
    return 0


def run_cross_scope_glossary_cases():
    """系统根术语表的跨子系统 `定义位置`：只读辅助作用域的启停与隔离边界。"""
    import tempfile

    check_docs = _load_checker()
    fails = []

    def check(name, cond):
        if not cond:
            fails.append(name)

    def scope_doc(code, prefix, zh, en, definition, terms=True, changelog=True,
                  status="正式"):
        term_block = (
            "## 术语和概念\n\n"
            f"### {zh}\n\n"
            f"- **中文名称**：{zh}\n"
            f"- **英文名称**：{en}\n\n"
            f"**定义**：{definition}\n\n"
        ) if terms else ""
        changelog_block = (
            "## 变更记录\n\n"
            "| 修订版本号 | 日期 | 作者 | 变更说明 |\n"
            "|------------|------|------|----------|\n"
            "| 1 | 2026-01-01 | tester | 初稿创建 |\n"
        ) if changelog else ""
        return (
            f"# {code}-示例\n\n"
            "| 属性 | 值 |\n|------|----|\n"
            f"| 文档编码 | {code} |\n"
            "| 层级 | L2 - 系统/产品需求 |\n"
            "| 修订版本号 | 1 |\n"
            f"| 状态 | {status} |\n"
            "| 作者 | tester |\n"
            "| 创建日期 | 2026-01-01 |\n"
            "| 最后更新 | 2026-01-01 |\n\n"
            f"{term_block}"
            "## 需求定义\n\n"
            f'<a id="{prefix.lower()}-fr-001"></a>\n'
            f"### {prefix}-FR-001：示例\n\n"
            "- **细项状态**：正式\n"
            "- **修订版本号**：1\n"
            "- **创建日期**：2026-01-01\n"
            "- **最后修订日期**：2026-01-01\n\n"
            f"{changelog_block}"
        )

    def build(root, *, registry=True, scope_registered=True,
              oms_status="正式", oms_terms=True, oms_loc="OMS-L2-001",
              oms_deprecated_dir=False, oms_changelog=True,
              oms_doc_status="正式"):
        root.mkdir(parents=True, exist_ok=True)
        if registry:
            rows = []
            if scope_registered:
                rows.append("| crm | CRM | `crm/` | CRM | 正式 |")
            if oms_status:
                rows.append(f"| oms | OMS | `oms/` | OMS | {oms_status} |")
            (root / "README.md").write_text(
                "# 系统\n\n## 子系统注册表\n\n"
                "| subsystem_key | 子系统名称 | 目录 | 编码前缀 | 状态 |\n"
                "|---------------|------------|------|----------|------|\n"
                + "\n".join(rows) + "\n",
                encoding="utf-8")
        else:
            (root / "README.md").write_text(
                "# 单系统\n\n[全局术语表](glossary.md)\n", encoding="utf-8")

        crm = root / "crm"
        crm.mkdir()
        (crm / "README.md").write_text(
            "# CRM\n\n[全局术语表](../glossary.md)\n", encoding="utf-8")
        (crm / "CRM-L2-001-order.md").write_text(
            scope_doc("CRM-L2-001", "CRM", "订单", "Order", "客户提交的购买请求。"),
            encoding="utf-8")

        oms_dir = root / "oms" / ("deprecated" if oms_deprecated_dir else "")
        oms_dir.mkdir(parents=True)
        (oms_dir / "OMS-L2-001-waybill.md").write_text(
            scope_doc("OMS-L2-001", "OMS", "运单", "Waybill", "物流运输单据。",
                      terms=oms_terms, changelog=oms_changelog,
                      status=oms_doc_status),
            encoding="utf-8")

        rows = ["| 订单 | Order | 客户提交的购买请求。 | CRM-L2-001 |"]
        if oms_loc:
            rows.append(f"| 运单 | Waybill | 物流运输单据。 | {oms_loc} |")
        (root / "glossary.md").write_text(
            "# 全局术语表\n\n"
            "| 属性 | 值 |\n|------|----|\n"
            "| 修订版本号 | 1 |\n| 作者 | tester |\n"
            "| 创建日期 | 2026-01-01 |\n| 最后更新 | 2026-01-01 |\n\n"
            "## 术语\n\n"
            "| 中文名称 | 英文名称 | 定义 | 定义位置 |\n"
            "|----------|----------|------|----------|\n"
            + "\n".join(rows) + "\n\n"
            "## 变更记录\n\n"
            "| 修订版本号 | 日期 | 作者 | 变更说明 |\n"
            "|------------|------|------|----------|\n"
            "| 1 | 2026-01-01 | tester | 初稿创建 |\n",
            encoding="utf-8")

    @contextlib.contextmanager
    def scenario(**opts):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "ued"
            build(root, **opts)
            checker = check_docs.DesignDocChecker(
                str(root / "crm"), glossary_path=str(root / "glossary.md"))
            with contextlib.redirect_stdout(io.StringIO()):
                checker.run_checks()
            yield checker, root

    def errors(checker):
        return {i["title"] for i in checker.issues
                if i["title"] in GLOSSARY_TITLES and i["level"] == "ERROR"}

    with scenario(oms_changelog=False, oms_doc_status="草稿") as (checker, root):
        oms_dir = str(root / "oms")
        check("跨子系统定义位置可解析", not errors(checker))
        check("辅助文档不进入当前作用域",
              all(oms_dir not in d.path for d in checker.docs))
        check("辅助文档缺陷不混入报告",
              not any(oms_dir in i["description"] for i in checker.issues))

    with scenario(oms_terms=False) as (checker, _root):
        check("辅助文档缺术语报未找到", "术语定义未找到" in errors(checker))

    with scenario(oms_loc="OMS-L2-999") as (checker, _root):
        check("辅助作用域不存在的编码报非法", "术语定义位置非法" in errors(checker))

    with scenario(oms_status="废弃") as (checker, _root):
        check("废弃子系统不参与解析", "术语定义位置非法" in errors(checker))

    with scenario(scope_registered=False) as (checker, _root):
        check("未登记作用域不启用辅助解析", "术语定义位置非法" in errors(checker))

    with scenario(oms_deprecated_dir=True) as (checker, _root):
        check("归档目录不参与解析", "术语定义位置非法" in errors(checker))

    with scenario(registry=False, oms_loc="") as (checker, _root):
        check("无系统注册表时单系统行为不变", not errors(checker))

    if fails:
        print("FAIL 跨子系统术语表用例未通过")
        for name in fails:
            print(f"     未通过：{name}")
        return 1
    print("跨子系统术语表用例通过")
    return 0


def run_pin_scope_and_history_cases():
    """本文引用作用域、钉住代际对象与历史内容豁免的正反例。"""
    import tempfile

    check_docs = _load_checker()
    fails = []

    def check(name, cond):
        if not cond:
            fails.append(name)

    def doc(code, layer, rev, body, changelog):
        return (
            f"# {code}-示例\n\n"
            "| 属性 | 值 |\n|------|----|\n"
            f"| 文档编码 | {code} |\n"
            f"| 层级 | {layer} |\n"
            f"| 修订版本号 | {rev} |\n"
            "| 状态 | 正式 |\n"
            "| 作者 | tester |\n"
            "| 创建日期 | 2026-01-01 |\n"
            "| 最后更新 | 2026-01-05 |\n\n"
            f"{body}\n\n"
            "## 变更记录\n\n"
            "| 修订版本号 | 日期 | 作者 | 变更说明 |\n"
            "|------------|------|------|----------|\n"
            f"{changelog}\n")

    def item(code, title, status, rev, extra=""):
        suffix = " ~~已废弃~~" if status == "废弃" else ""
        return (
            f'<a id="{code.lower()}"></a>\n'
            f"### {code}：{title}{suffix}\n\n"
            f"- **细项状态**：{status}\n"
            f"- **修订版本号**：{rev}\n"
            "- **创建日期**：2026-01-01\n"
            "- **最后修订日期**：2026-01-01\n"
            f"{extra}\n")

    def scenario(files):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "ued"
            root.mkdir()
            for name, text in files.items():
                (root / name).write_text(text, encoding="utf-8")
            checker = check_docs.DesignDocChecker(str(root))
            with contextlib.redirect_stdout(io.StringIO()):
                checker.run_checks()
            return checker

    def hits(checker, title):
        return [i for i in checker.issues if i["title"] == title]

    def desc_has(checker, title, needle):
        return any(needle in i["description"] for i in hits(checker, title))

    deprecated_fields = (
        "- **废弃时间**：2026-01-02\n"
        "- **废弃类别**：被替代\n"
        "- **废弃原因**：已被替代\n"
        "- **替代方案**：无\n")

    l2_body = (
        "## 需求\n\n"
        + item("CRM-FR-001", "登录", "正式", 3)
        + item("CRM-FR-002", "注册", "废弃", 2, deprecated_fields)
        + item("CRM-FR-003", "约束", "正式", 7)
        + item("CRM-FR-007", "临时标注 ~~待删~~", "正式", 1)
        + item("CRM-FR-006", "坏登记", "废弃", 1,
               "- **废弃时间**：2026-01-02\n"
               "- **废弃类别**：被替代\n"
               "- **替代方案**：无\n"))

    l2_changelog = (
        "| 5 | 2026-01-05 | tester | 现行 |\n"
        "| 4 | 2026-01-04 | tester | 历史引用 L5-002 与 "
        "[CRM-FR-002（历史旧称）](./CRM-L2-001-requirements.md#crm-fr-002) |\n")

    l4_body = (
        "## 本文引用\n\n"
        "| 引用对象 | 类型 | 所在文档 | 钉住代际 | 钉住日期 |\n"
        "|----------|------|----------|----------|----------|\n"
        "| CRM-FR-001 | 细项 | CRM-L2-001 | 4 | 2026-01-01 |\n"
        "| CRM-FR-002 | 细项 | CRM-L2-001 | 2 | 2026-01-01 |\n"
        "| CRM-FR-003 | 细项 | CRM-L2-001 | 6 | 2026-01-01 |\n"
        "| CRM-L2-001 | 文档 | — | 6 | 2026-01-01 |\n"
        "| CRM-L2-002 | 文档 | — | 2 | 2026-01-01 |\n"
        "| OMS-L2-001 | 细项 | OMS-L2-001 | 99 | 2026-1-1 |\n"
        "| OMS-FR-009 | 文档 | — | 99 | 2026-1-1 |\n"
        "| OMS-FR-003 | 细项 | OMS-L2-001 | 1 | 2026-01-01 |\n"
        "| CRM-FR-007 | 细项 | CRM-L2-001 | 1 | 2026-01-01 |\n\n"
        "## 动作\n\n"
        '<a id="crm-act-001"></a>\n'
        "### CRM-ACT-001：旧动作 ~~已废弃~~\n\n"
        "- **细项状态**：废弃\n"
        "- **修订版本号**：1\n"
        "- **创建日期**：2026-01-01\n"
        "- **最后修订日期**：2026-01-01\n"
        "- **废弃时间**：2026-01-02\n"
        "- **废弃类别**：被替代\n"
        "- **废弃原因**：动作退场\n"
        "- **替代方案**：无\n"
        "- **来源**：[CRM-FR-001（登录）](./CRM-L2-001-requirements.md#crm-fr-001)\n"
        "- **依赖**：[CRM-FR-002（废弃旧称）](./CRM-L2-001-requirements.md#crm-fr-002)\n"
        "- **依赖**：[CRM-FR-005（补充）](./CRM-L2-002-extra.md#crm-fr-005)\n\n"
        "参见 [CRM-FR-002（废弃旧称）](./CRM-L2-001-requirements.md#crm-fr-002)。\n\n"
        '<a id="crm-act-002"></a>\n'
        "### CRM-ACT-002：新动作\n\n"
        "- **细项状态**：正式\n"
        "- **修订版本号**：1\n"
        "- **创建日期**：2026-01-01\n"
        "- **最后修订日期**：2026-01-01\n"
        "- **来源**：[OMS-FR-003（订单）](../oms/OMS-L2-001-order.md#oms-fr-003)\n"
        "- **来源**：[CRM-FR-005（补充）](./CRM-L2-002-extra.md#crm-fr-005)\n\n"
        "参见 [CRM-FR-002（过期旧称）](./CRM-L2-001-requirements.md#crm-fr-002)。\n"
        "外部契约见 [OMS-L2-001（订单）](../oms/OMS-L2-001-order.md) 与 OMS-FR-001。\n"
        "标题核对 [CRM-FR-007（临时标注）](./CRM-L2-001-requirements.md#crm-fr-007)。\n"
        "另见 [OMS-FR-004（订单行）](../oms/OMS-L2-001-order.md#oms-fr-004)。\n"
        "另见 CRM-FR-999。\n")

    files = {
        "README.md": (
            "# CRM 设计文档索引\n\n"
            "| 属性 | 值 |\n|------|----|\n"
            "| project_code | CRM |\n| 产品版本 | v1.0 |\n"),
        "CRM-L2-001-requirements.md": doc(
            "CRM-L2-001", "L2", 5, l2_body, l2_changelog),
        "CRM-L2-002-extra.md": doc(
            "CRM-L2-002", "L2", 2,
            "## 需求\n\n" + item("CRM-FR-005", "补充", "正式", 1),
            "| 2 | 2026-01-02 | tester | 现行 |\n"
            "| 1 | 2026-01-01 | tester | 初建 |\n"),
        "CRM-L4-001-system.md": doc(
            "CRM-L4-001", "L4", 5, l4_body,
            "| 5 | 2026-01-05 | tester | 现行 |\n"
            "| 4 | 2026-01-04 | tester | 历史 [CRM-FR-002（变更旧称）]"
            "(./CRM-L2-001-requirements.md#crm-fr-002) |\n"),
    }
    checker = scenario(files)

    # 跨作用域引用：存在性 / 归属由 check_system.py 负责，本检查器不重复报
    check("跨作用域钉住行不报对象不存在", not hits(checker, "本文引用对象不存在"))
    check("跨作用域正文引用不报悬空", not desc_has(checker, "引用悬空", "OMS-"))
    missing_pins = hits(checker, "缺本文引用钉住行")
    check("跨作用域已钉引用不报缺行",
          not any("OMS-FR-003" in i["description"] for i in missing_pins))
    check("跨作用域未钉引用仍报缺行",
          any("OMS-FR-004" in i["description"] for i in missing_pins))
    check("跨作用域钉住行不做类型校验", not hits(checker, "本文引用类型不符"))
    check("跨作用域钉住行不做所在文档校验",
          not hits(checker, "文档型引用所在文档应为 —")
          and not hits(checker, "本文引用所在文档不符"))
    check("跨作用域钉住行不做日期校验", not hits(checker, "钉住日期格式错误"))

    # 本地无效引用仍须报错
    check("本地无效引用仍报悬空", desc_has(checker, "引用悬空", "CRM-FR-999"))

    # 钉住代际：文档比较文档修订号，细项比较目标细项修订号
    supers = hits(checker, "钉住代际超前")
    check("细项钉住代际用细项修订号",
          any("`CRM-FR-001`" in i["description"] for i in supers))
    check("细项钉住代际不误用文档修订号",
          not any("`CRM-FR-003`" in i["description"] for i in supers))
    check("文档钉住代际用文档修订号",
          any("`CRM-L2-001`" in i["description"] for i in supers))
    check("文档钉住代际不超前时不报",
          not any("`CRM-L2-002`" in i["description"] for i in supers))
    check("跨作用域钉住代际不比较",
          not any("`OMS-" in i["description"] for i in supers))

    # 历史内容：不随后续改名 / 废弃而要求改写
    check("变更记录历史引用不报悬空",
          not desc_has(checker, "引用悬空", "L5-002"))
    check("变更记录历史标题不强制改写",
          not desc_has(checker, "引用标题与定义标题不一致", "变更旧称"))
    check("废弃细项历史标题不强制改写",
          not desc_has(checker, "引用标题与定义标题不一致", "废弃旧称"))
    check("废弃细项历史依赖不报收口",
          not hits(checker, "依赖指向废弃细项"))
    check("废弃细项历史属性不要求补钉",
          not any("CRM-ACT-001" in i["description"] and "CRM-FR-005" in i["description"]
                  for i in missing_pins))
    check("活跃细项缺钉仍报",
          any("CRM-ACT-002" in i["description"] and "CRM-FR-005" in i["description"]
              for i in missing_pins))

    # 活跃内容仍须报错
    active = hits(checker, "活跃文档引用已废弃对象")
    l4_lines = files["CRM-L4-001-system.md"].splitlines()
    active_line = next(i for i, line in enumerate(l4_lines, 1) if "过期旧称" in line)
    check("活跃正文引用废弃对象仍告警",
          any(f":{active_line} 引用了已废弃的" in i["description"] for i in active))
    check("活跃正文标题不一致仍告警",
          desc_has(checker, "引用标题与定义标题不一致", "过期旧称"))
    check("一般删除线不从标题剥离",
          desc_has(checker, "引用标题与定义标题不一致", "临时标注"))
    l4_doc = next(d for d in checker.docs if d.doc_code == "CRM-L4-001")
    check("废弃标记仍从标题剥离",
          checker._def_title(l4_doc, "CRM-ACT-001") == "旧动作")

    # 废弃登记的结构检查不被历史豁免吞掉
    check("废弃登记缺字段仍报错", hits(checker, "废弃细项缺少必需字段"))

    if fails:
        print("FAIL 本文引用作用域 / 钉住代际 / 历史豁免用例未通过")
        for name in fails:
            print(f"     未通过：{name}")
        return 1
    print("本文引用作用域 / 钉住代际 / 历史豁免用例通过")
    return 0


def run_dep_graph_cases():
    """细项 `依赖`：外部编码原义、成环口径（活跃 ERROR / 整环废弃豁免）、
    系统根只读跨作用域检查。"""
    import tempfile

    check_docs = _load_checker()
    fails = []

    def check(name, cond):
        if not cond:
            fails.append(name)

    def scope_readme(code, name):
        return (
            "# 作用域\n\n"
            "| 字段 | 值 |\n|------|----|\n"
            f"| project_name | {name} |\n"
            f"| project_code | {code} |\n"
            "| 产品版本 | v1.0 |\n\n"
            "## 产品基线\n\n"
            "| 产品基线 | 日期 | 说明 |\n"
            "|----------|------|------|\n"
            "| v1.0 | 2026-01-01 | 初建 |\n")

    def item(code, title, status, deps=(), deprecated=False):
        suffix = " ~~已废弃~~" if deprecated else ""
        lines = [
            f'<a id="{code.lower()}"></a>',
            f"### {code}：{title}{suffix}",
            "",
            f"- **细项状态**：{status}",
            "- **修订版本号**：1",
            "- **创建日期**：2026-01-01",
            "- **最后修订日期**：2026-01-01",
        ]
        if deprecated:
            lines += [
                "- **废弃时间**：2026-01-02",
                "- **废弃类别**：被替代",
                "- **废弃原因**：测试存量环",
                "- **替代方案**：无",
            ]
        else:
            lines += ["- **优先级**：P1", "- **验证方式**：单元测试"]
        for target, target_title, url in deps:
            lines.append(f"- **依赖**：[{target}（{target_title}）]({url})")
        return "\n".join(lines) + "\n"

    def doc(code, layer, body):
        return (
            f"# {code}-示例\n\n"
            "| 属性 | 值 |\n|------|----|\n"
            f"| 文档编码 | {code} |\n"
            f"| 层级 | {layer} |\n"
            "| 修订版本号 | 1 |\n"
            "| 状态 | 初稿 |\n"
            "| 作者 | tester |\n"
            "| 创建日期 | 2026-01-01 |\n"
            "| 最后更新 | 2026-01-01 |\n\n"
            f"## 需求\n\n{body}\n"
            "## 变更记录\n\n"
            "| 修订版本号 | 日期 | 作者 | 变更说明 |\n"
            "|------------|------|------|----------|\n"
            "| 1 | 2026-01-01 | tester | 初建 |\n")

    def run_scope(root):
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        return checker

    def hits(checker, title):
        return [i for i in checker.issues if i["title"] == title]

    # —— 跨作用域编码原义：外部全量编码不得按 (类型码, 序号) 重映射 ——
    with tempfile.TemporaryDirectory() as td:
        beta = Path(td) / "beta"
        beta.mkdir()
        (beta / "README.md").write_text(scope_readme("BET", "乙"), encoding="utf-8")
        (beta / "BET-L2-001.md").write_text(doc("BET-L2-001", "L2", (
            item("BET-DOM-001", "本地领域", "正式")
            + item("BET-ACT-001", "动作甲", "正式", [
                ("ALP-DOM-001", "外部领域",
                 "../alpha/ALP-L2-001.md#alp-dom-001")])
            + item("BET-ACT-002", "动作乙", "正式", [
                ("DOM-001", "本地领域", "#bet-dom-001")]))),
            encoding="utf-8")
        checker = run_scope(beta)
        check("外部编码不重映射",
              checker.resolve_code("ALP-DOM-001") == "ALP-DOM-001")
        check("外部依赖边保留原义",
              checker.dep_forward.get("BET-ACT-001") == ["ALP-DOM-001"])
        check("外部依赖不报目标不存在",
              not any("ALP-DOM-001" in i["description"]
                      for i in hits(checker, "依赖目标不存在")))
        check("同作用域简写照旧解析",
              checker.dep_forward.get("BET-ACT-002") == ["BET-DOM-001"])

    # —— 依赖成环：活跃 ERROR；整环 `废弃` 属历史存量，不报 ——
    with tempfile.TemporaryDirectory() as td:
        cyc = Path(td) / "cyc"
        cyc.mkdir()
        (cyc / "README.md").write_text(scope_readme("CYC", "环"), encoding="utf-8")
        (cyc / "CYC-L2-001.md").write_text(doc("CYC-L2-001", "L2", (
            item("CYC-FR-001", "甲", "正式", [
                ("CYC-FR-002", "乙", "#cyc-fr-002")])
            + item("CYC-FR-002", "乙", "正式", [
                ("CYC-FR-001", "甲", "#cyc-fr-001")])
            + item("CYC-FR-003", "丙", "废弃", [
                ("CYC-FR-004", "丁", "#cyc-fr-004")], deprecated=True)
            + item("CYC-FR-004", "丁", "废弃", [
                ("CYC-FR-003", "丙", "#cyc-fr-003")], deprecated=True))),
            encoding="utf-8")
        checker = run_scope(cyc)
        live = hits(checker, "依赖成环")
        check("活跃依赖环报 ERROR",
              any(i["level"] == "ERROR" and "CYC-FR-001" in i["description"]
                  for i in live))
        check("整环废弃不报依赖成环",
              not any("CYC-FR-003" in i["description"] for i in live))

    # —— 系统根只读跨作用域检查 ——
    registry = (
        "# 系统\n\n"
        "## 子系统注册表\n\n"
        "| subsystem_key | 子系统名称 | 目录 | 编码前缀 | 状态 |\n"
        "|---------------|------------|------|----------|------|\n"
        "| alpha | 甲 | `alpha/` | ALP | 初稿 |\n"
        "| beta | 乙 | `beta/` | BET | 初稿 |\n")

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "ued"
        (root / "alpha").mkdir(parents=True)
        (root / "beta").mkdir()
        (root / "architecture").mkdir()
        (root / "README.md").write_text(registry, encoding="utf-8")
        (root / "architecture" / "system-architecture.md").write_text(
            "# 系统架构描述\n\n<a id=\"sys-con-001\"></a>\n"
            "### SYS-CON-001：统一 UTC\n\n- **细项状态**：初稿\n",
            encoding="utf-8")
        (root / "alpha" / "README.md").write_text(
            scope_readme("ALP", "甲"), encoding="utf-8")
        (root / "beta" / "README.md").write_text(
            scope_readme("BET", "乙"), encoding="utf-8")
        alpha_doc = root / "alpha" / "ALP-L2-001.md"
        beta_doc = root / "beta" / "BET-L2-001.md"

        alpha_doc.write_text(doc("ALP-L2-001", "L2", (
            item("ALP-FR-001", "甲需求", "初稿")
            + item("ALP-FR-002", "甲目标", "正式"))), encoding="utf-8")
        beta_doc.write_text(doc("BET-L2-001", "L2", (
            item("BET-FR-001", "乙需求", "草案", [
                ("ALP-FR-001", "甲需求",
                 "../alpha/ALP-L2-001.md#alp-fr-001")])
            + item("BET-FR-002", "乙目标", "正式", [
                ("ALP-FR-002", "甲目标",
                 "../alpha/ALP-L2-001.md#alp-fr-002"),
                ("SYS-CON-001", "统一 UTC",
                 "../architecture/system-architecture.md#sys-con-001")]))), encoding="utf-8")

        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_cross_scope_deps()
        check("跨作用域依赖指向初稿",
              any("BET-FR-001" in i["description"] and "ALP-FR-001" in i["description"]
                  for i in hits(checker, "跨作用域依赖指向初稿")))
        check("跨作用域检查跳过 architecture 目录",
              not any("SYS-CON-001" in i["description"] for i in checker.issues))
        check("跨作用域依赖图按原义记录",
              "ALP-FR-001" in checker.dep_forward.get("BET-FR-001", []))

        alpha_doc.write_text(doc("ALP-L2-001", "L2", (
            item("ALP-FR-001", "甲需求", "正式")
            + item("ALP-FR-002", "甲目标", "正式", [
                ("BET-FR-002", "乙目标",
                 "../beta/BET-L2-001.md#bet-fr-002")]))), encoding="utf-8")
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_cross_scope_deps()
        check("跨子系统依赖环报 ERROR",
              any(i["level"] == "ERROR" and "ALP-FR-002" in i["description"]
                  for i in hits(checker, "依赖成环")))

        checker = check_docs.DesignDocChecker(str(root / "beta"))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_cross_scope_deps()
        check("非系统根拒绝跨作用域检查",
              hits(checker, "跨作用域依赖检查未在系统根运行"))

        # 子系统在 `来源` 引用 SYS-CON-001 且在「本文引用」表登记 → 不报悬空/不报缺钉住
        beta_sys_ref = (
            doc("BET-L2-001", "L2", (
                "<a id=\"bet-fr-003\"></a>\n"
                "### BET-FR-003：时间统一\n\n"
                "- **细项状态**：正式\n"
                "- **修订版本号**：1\n"
                "- **来源**：[SYS-CON-001（统一 UTC）](../../architecture/system-architecture.md#sys-con-001)\n\n"
                "## 本文引用\n\n"
                "| 引用对象 | 类型 | 所在文档 | 钉住代际 | 钉住日期 |\n"
                "|----------|------|----------|----------|----------|\n"
                "| SYS-CON-001 | 细项 | system-architecture | 1 | 2026-01-01 |\n"
            ))
        )
        beta_doc.write_text(beta_sys_ref, encoding="utf-8")
        c_sub = check_docs.DesignDocChecker(str(root / "beta"))
        with contextlib.redirect_stdout(io.StringIO()):
            c_sub.scan_docs()
            c_sub.check_references()
            c_sub.check_pin_table()
        check("子系统来源引用 SYS-CON-001 且已钉住无告警",
              not any("SYS-CON-001" in i["description"] for i in c_sub.issues))

        # 漏写「本文引用」钉住行 → 正常报缺钉住
        beta_doc.write_text(
            beta_sys_ref.replace(
                "| SYS-CON-001 | 细项 | system-architecture | 1 | 2026-01-01 |\n", ""),
            encoding="utf-8")
        c_sub2 = check_docs.DesignDocChecker(str(root / "beta"))
        with contextlib.redirect_stdout(io.StringIO()):
            c_sub2.scan_docs()
            c_sub2.check_references()
            c_sub2.check_pin_table()
        check("子系统引用 SYS-CON-001 漏钉住正常告警",
              any(i["title"] == "缺本文引用钉住行" and "SYS-CON-001" in i["description"]
                  for i in c_sub2.issues))

    if fails:
        print("FAIL 细项依赖图用例未通过")
        for name in fails:
            print(f"     未通过：{name}")
        return 1
    print("细项依赖图用例通过")
    return 0


def run_template_body_hygiene_cases():
    """哨兵内写作约束 / 技能包路径 MUST 报；干净正文 MUST 不报。"""
    import importlib.util

    spec = importlib.util.spec_from_file_location("check_docs", CHECKER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cases = [
        ("leak-label", """> **模板：x**
>
> **正文边界**：TEMPLATE:BEGIN

<!-- TEMPLATE:BEGIN -->
# L2-001-x

> **编码形式**：默认使用简洁编码（{类型码}-{三位序号}）
<!-- TEMPLATE:END -->
""", {"写作约束混入待复制正文"}),
        ("leak-path", """> **模板：x**
>
> **正文边界**：TEMPLATE:BEGIN

<!-- TEMPLATE:BEGIN -->
# L2-001-x

口径见 references/coding-system.md
<!-- TEMPLATE:END -->
""", {"技能包路径混入待复制正文"}),
        ("ok-body", """> **模板：x**
>
> **正文边界**：TEMPLATE:BEGIN

<!-- TEMPLATE:BEGIN -->
# L2-001-x

见 {文档相对路径}
<!-- TEMPLATE:END -->
""", set()),
    ]
    fails = []
    for name, text, want in cases:
        checker = mod.TemplateChecker()
        checker._check_one(Path(f"{name}.md"), text)
        have = {i["title"] for i in checker.issues}
        missing = want - have
        unexpected = (have & {"写作约束混入待复制正文", "技能包路径混入待复制正文",
                              "使用说明混入待复制正文"}) - want
        if missing or unexpected:
            fails.append((name, missing, unexpected, have))
            print(f"  FAIL {name}")
            if missing:
                print(f"       漏报：{'、'.join(sorted(missing))}")
            if unexpected:
                print(f"       误报：{'、'.join(sorted(unexpected))}")
    if fails:
        print("FAIL 模板正文禁区正反例未通过")
        return 1
    print("模板正文禁区正反例通过")
    return 0


def run_version_flow_cases():
    """纯内存构造语义时间线，直接校验公开检查入口的全部问题名及数量。"""
    mod = _load_checker()
    initial = [(1, "初稿创建")]
    formal = initial + [(1, "定稿（初稿→正式）")]
    draft = formal + [(2, "解冻修订（正式→草案）")]
    void = formal + [(1, "本文档正式→废弃")]
    cases = []

    def case(name, history, want=(), code="L2-001", status="草案"):
        cases.append((name, code, status, history, tuple(want)))

    # 原始用户场景既可独立追加，也可追加在同一创建/解冻语义行内。
    for code, status, history, text in [
        ("DAT-L4-001", "草案", draft,
         "经确认解冻 DAT-DOM-001、DAT-IF-001：两项由正式 r1 转草案 r2；文档已为草案 r2，不再加号"),
        ("FEAT-L4-001", "草案", draft,
         "经确认解冻 FEAT-IF-001：由正式 r1 转草案 r2；文档已为草案 r2，不再加号"),
        ("RES-L5-001", "初稿", initial,
         "对齐已确认解冻的数据与特征契约：RES-ALG-001 显式依赖 DAT-IF-001 r2、FEAT-IF-001 r2；研究保持初稿，不定稿、不改基线"),
    ]:
        rev, desc = history[-1]
        case(code + "-独立", history + [(rev, text)], code=code, status=status)
        case(code + "-合并", history[:-1] + [(rev, desc + "；" + text)], code=code, status=status)
        case(code + "-合并过程", history[:-1] + [(rev, desc + "；" + status + "期修改：" + text)],
             code=code, status=status)
        case(code + "-细项变更不能增号", history + [(rev + 1, text)],
             ("非冻结编辑时变更了修订号",), code, status)

    # 任何外部动作都不能遮蔽明确的自身迁移，也不能让细项定稿变成文档定稿。
    own_unfreezes = [
        "本文档正式→草案",
        "本文档由正式 r1 转为草案 r2",
        "本文档正式→草案；解冻细项 FR-001",
        "解冻细项 FR-001，受上游解冻影响，本文档正式→草案",
        "本文档正式→草案；细项定稿",
        "细项定稿；本文档正式→草案",
        "本文档解冻；细项 FR-001 初稿→正式",
        "上游文档 L1-002 在完成全部联调并确认接口兼容性和风险后解冻；本文档正式→草案",
        "L2-001 正式→草案；L2-002 定稿",
        "L2-002 解冻；L2-001 正式→草案",
        "解冻 L2-001（正式→草案）；细项定稿",
        "解冻修订（正式→草案）；草案期修改：经确认解冻 FR-001（正式→草案）",
        "本文档正式→草案；草案期修改：细项 FR-001 定稿",
        "细项不定稿而本文档正式→草案",
        "本文档正式→草案而细项解冻待确认",
        "本文档正式→草案而细项待确认解冻",
    ]
    for i, text in enumerate(own_unfreezes):
        for rev, want in [(1, ("解冻未递增修订号",)), (2, ()), (3, ("解冻修订号跳号",))]:
            case(f"自身解冻-{i}-r{rev}", formal + [(rev, text)], want)

    external = [
        "细项 FR-001 正式→草案",
        "细项FR-001正式→草案",
        "FR-001 正式 r1 转草案 r2",
        "解冻细项 FR-001；文档保持草案",
        "上游在完成兼容性验证并且所有评审者确认风险已解决以后解冻",
        "其他文档在完成全部必要的联调和兼容性验证以后正式→草案",
        "L2-002 正式→草案",
        "L2-002 定稿；细项 FR-001 受控复活",
        "上游文档 L1-001，正式→草案",
        "本文档引用不变；解冻 L2-002",
    ]
    for i, text in enumerate(external):
        case(f"外部事件-{i}", draft + [(2, text)])
        case(f"外部事件不能增号-{i}", draft + [(3, text)], ("非冻结编辑时变更了修订号",))
    # 项目前缀与位宽由共用 CODE_TOKEN 决定，不限于示例中的项目。
    for code in ("W3T-L2-01", "A9-ADR-1234", "ABCDE-L5-001"):
        case(code + "-自身", formal + [(2, code + " 正式→草案")], code=code)
        case(code + "-自身不增", formal + [(1, code + " 解冻")], ("解冻未递增修订号",), code)
        case(code + "-外部", draft + [(2, "OTHER-L2-001 正式→草案")], code=code)

    for text in ("本文档未解冻", "本文档不解冻", "本文档无需解冻", "本文档待确认解冻",
                 "拟解冻本文档（正式→草案）", "本文档计划正式→草案", "本文档解冻待确认",
                 "本文档解冻（正式→草案）待确认", "解冻本文档（正式→草案）待确认",
                 "尚未确认本文档解冻", "是否解冻本文档", "本文档取消解冻"):
        case("未发生-" + text, formal + [(1, text)], status="正式")
        case("未发生不增号-" + text, draft + [(3, text)], ("非冻结编辑时变更了修订号",))
    case("否定外部不遮蔽自身", formal + [(2, "细项不定稿；本文档正式→草案")])

    for text in ("本文档受控复活（废弃→草案）", "本文档废弃 r1 转草案 r2",
                 "受控复活为草案", "L2-001 废弃→草案；细项定稿"):
        for rev, want in [(1, ("复活未递增修订号",)), (2, ()), (3, ("复活修订号跳号",))]:
            case(f"复活-{text}-r{rev}", void + [(rev, text)], want)
    case("复活后继续编辑不能增号", void + [(2, "受控复活"), (3, "补充细项说明")],
         ("非冻结编辑时变更了修订号",))

    for status, history in [("初稿", initial), ("草案", draft)]:
        rev = history[-1][0]
        for text in ("继续修改正文", f"{status}期修改", f"本文档保持{status}"):
            case(status + "-编辑-" + text, history + [(rev, text)], status=status)
            case(status + "-编辑增号-" + text, history + [(rev + 1, text)],
                 ("非冻结编辑时变更了修订号",), status=status)
        for text in (f"{status}定稿", f"本文档{status}→正式", "定稿"):
            case(status + "-定稿-" + text, history + [(rev, text)], status="正式")
            case(status + "-定稿增号-" + text, history + [(rev + 1, text)],
                 ("定稿时递增了修订号",), status="正式")
    for status, history in [("初稿", initial), ("正式", formal), ("草案", draft)]:
        rev = history[-1][0]
        for text in ("本文档作废", f"本文档{status}→废弃"):
            case(status + "-作废-" + text, history + [(rev, text)], status="废弃")
            case(status + "-作废增号-" + text, history + [(rev + 1, text)],
                 ("作废时变更了修订号",), status="废弃")

    case("模糊主体", formal + [(1, "讨论中提及解冻带来的影响")], ("文档状态事件需人工核对",))
    for text in ("解冻方案讨论", "定稿条件说明", "复活流程说明"):
        case("句首关键词不是独立事件-" + text, formal + [(1, text)], ("文档状态事件需人工核对",))
    case("自身背景不是迁移", formal + [(1, "本文档对齐已确认解冻的契约")],
         ("文档状态事件需人工核对",))
    case("不从元信息猜历史", [(1, "补充内容"), (2, "补充更多内容")])
    case("不强制补全历史", initial + [(11, "草案期修改"), (12, "解冻修订（正式→草案）")])
    case("同号编辑多行", draft + [(2, "补充内容"), (2, "继续修改")])
    case("模糊事件中断推断", draft + [(2, "讨论中提及解冻影响"), (3, "补充内容")],
         ("文档状态事件需人工核对",))
    case("多次真解冻不增号", formal + [(1, "解冻修订"), (1, "定稿"), (1, "解冻修订")],
         ("解冻未递增修订号", "解冻未递增修订号"))
    maintenance = ("2（维护）", "MNT-2026-01-01-01 文字维护：解冻、复活、定稿及回退措辞；语义不变")
    case("维护不参与状态推断", draft + [(2, "继续编辑"), maintenance])
    case("维护不遮蔽非法编辑增号", draft + [maintenance, (3, "继续编辑")],
         ("非冻结编辑时变更了修订号",))
    case("历史缺失转换只作人工核对",
         initial + [(2, "2026-10-27 起：补充口径；解冻 RES-NFR-001")],
         ("变更记录缺少本文档状态转换",), status="草案")
    case("历史完整仍判编辑增号", draft + [(3, "继续编辑")],
         ("非冻结编辑时变更了修订号",))
    case("迁移创建行归属本文档",
         [(1, "迁移创建：从原总体架构文档拆出角色定义与术语；细项编码统一")])
    case("首次创建行归属本文档", [(1, "首次创建。按 v8 改为固定四列全局索引")])
    # 日期前缀是常见写法，不应让句首的本文档事件变成主体不明。
    case("日期前缀创建行", [(1, "2026-10-27 起：初稿创建；补回撤分级评估 TRD-ALG-005")])
    case("日期前缀草案编辑", draft + [(2, "2026-10-27 起：草案期修改")])
    case("日期前缀外部解冻", initial + [(1, "2026-10-27 起：解冻细项 FR-001；文档保持初稿")],
         status="初稿")
    case("模型初始化不是创建事件", initial + [(1, "模型初始化与训练说明")], status="初稿")

    fails = []
    checker = mod.DesignDocChecker(str(ROOT))
    for name, code, status, history, want in cases:
        rows = [f"| {rev} | 2026-01-01 | {text} |" for rev, text in reversed(history)]
        latest = next(str(rev) for rev, _text in reversed(history) if str(rev).isdigit())
        doc = mod.DocInfo(path=str(ROOT / (code + "-memory.md")), doc_code=code,
                          status=status, version=latest,
                          lines=["## 变更记录", "", "| 修订版本号 | 日期 | 变更说明 |",
                                 "| --- | --- | --- |", *rows])
        checker.docs = [doc]
        checker.issues = []
        checker.check_version_flow()
        have = {issue["title"] for issue in checker.issues}
        # 不滤噪声，并检查数量；解析空跑、重复事件/重复报告都不能假通过。
        if (len(checker._changelog_rows(doc)) != len(history) or have != set(want)
                or len(checker.issues) != len(want)):
            fails.append(name)
            print(f"  FAIL 修订时间线 {name}: 期望 {want}，实际 "
                  f"{[issue['title'] for issue in checker.issues]}")
    print(f"修订时间线纯内存用例 {len(cases)} 条，通过 {len(cases) - len(fails)} 条")
    return 1 if fails else 0


def run_spec_version_cases():
    """design-doc版本（逐篇迁移记录）：README `design-doc版本目标` 与文档 `design-doc版本` 的判定；
    基线 `design_doc_version` 创建即盖章、PATCH 保留、未加引号按浮点报错。只断言design-doc版本相关问题名。"""
    import tempfile
    import yaml

    check_docs = _load_checker()
    installed = check_docs.installed_spec_version()
    if not installed:
        print("FAIL 无法读取已装 design-doc 版本（SKILL.md metadata.version）")
        return 1
    spec_titles = {
        "缺design-doc版本目标", "design-doc版本目标格式错误", "design-doc版本目标与已装规范不一致",
        "文档缺design-doc版本", "design-doc版本格式错误", "文档design-doc版本超前", "文档待迁移规范",
        "产品基线缺design-doc版本", "产品基线design-doc版本格式错误", "产品基线design-doc版本超前",
        "字段名待迁移", "基线字段名待迁移", "缺 design-doc 页脚",
    }
    readme_tpl = """# design-doc版本测试

## 项目元信息

| 字段 | 值 |
|------|----|
| project_name | design-doc版本测试 |
| project_code | SPEC |
| 产品版本 | v1.0 |
{target_row}
## 产品基线

| 产品基线 | 日期 | 说明 |
|----------|------|------|
"""

    def doc_text(num, sv_row):
        return f"""# L2-{num:03d}-spec

| 属性 | 值 |
| ---- | -- |
| 文档编码 | L2-{num:03d} |
| 层级 | L2 - 系统需求 |
| 修订版本号 | 1 |
| 状态 | 初稿 |
| 作者 | 测试 |
| 创建日期 | 2026-01-15 |
| 最后更新 | 2026-01-15 |
{sv_row}
## 需求定义

<a id="fr-{num:03d}"></a>
### FR-{num:03d}：甲

- **细项状态**：初稿
- **修订版本号**：1
- **创建日期**：2026-01-15
- **最后修订日期**：2026-01-15
- **优先级**：P1
- **验证方式**：单元测试
"""

    def sv(v):
        return f"| design-doc版本 | {v} |\n"

    def run(root):
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            issues = checker.run_checks()
        out = defaultdict(set)
        for i in issues:
            if i["title"] in spec_titles:
                out[i["title"]].add(i["description"].split(":", 1)[0].split("/")[-1])
        return out

    fails = []

    def expect(name, got, want):
        if set(got) != set(want):
            fails.append((name, sorted(got), sorted(want)))

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(readme_tpl.replace(
            "{target_row}", f"| design-doc版本目标 | {installed} |\n"), encoding="utf-8")
        (root / "L2-901-spec.md").write_text(doc_text(901, sv(installed)), encoding="utf-8")
        (root / "L2-902-spec.md").write_text(doc_text(902, ""), encoding="utf-8")
        (root / "L2-903-spec.md").write_text(doc_text(903, sv("9.0")), encoding="utf-8")
        (root / "L2-904-spec.md").write_text(doc_text(904, sv("99.0")), encoding="utf-8")
        (root / "L2-905-spec.md").write_text(doc_text(905, sv("10.x")), encoding="utf-8")
        got = run(root)
        expect("文档缺design-doc版本仅 902", got.get("文档缺design-doc版本", set()), {"L2-902-spec.md"})
        expect("文档待迁移仅 903", got.get("文档待迁移规范", set()), {"L2-903-spec.md"})
        expect("文档超前仅 904", got.get("文档design-doc版本超前", set()), {"L2-904-spec.md"})
        expect("格式错误仅 905", got.get("design-doc版本格式错误", set()), {"L2-905-spec.md"})
        expect("目标与已装一致", got.get("design-doc版本目标与已装规范不一致", set()), set())
        expect("目标已声明", got.get("缺design-doc版本目标", set()), set())
        expect("901 无任何design-doc版本问题",
               {k for k, v in got.items() if "L2-901-spec.md" in v}, set())

        # 归档文档（deprecated/）不参与迁移统计：无字段、落后、超前均不报
        (root / "deprecated").mkdir()
        (root / "deprecated" / "L2-906-spec.md").write_text(doc_text(906, ""), encoding="utf-8")
        (root / "deprecated" / "L2-907-spec.md").write_text(doc_text(907, sv("99.0")), encoding="utf-8")
        got = run(root)
        expect("归档文档不被要求迁移",
               {n for v in got.values() for n in v if n in ("L2-906-spec.md", "L2-907-spec.md")},
               set())

        # README 目标缺失 → 缺目标；目标不等于已装 → 不一致；待迁移判定随之跳过
        (root / "README.md").write_text(readme_tpl.replace(
            "{target_row}", "| design-doc版本目标 | 9.0 |\n"), encoding="utf-8")
        got = run(root)
        expect("目标 9.0 与已装不一致",
               got.get("design-doc版本目标与已装规范不一致", set()), {"README.md"})
        expect("目标 9.0 时 903 不再判待迁移（9.0 不低于 9.0）",
               got.get("文档待迁移规范", set()), set())

        (root / "README.md").write_text(readme_tpl.replace("{target_row}", ""),
                                        encoding="utf-8")
        got = run(root)
        expect("缺目标", got.get("缺design-doc版本目标", set()), {"README.md"})
        expect("缺目标时不判待迁移", got.get("文档待迁移规范", set()), set())

    # 基线：创建即盖章（加引号）、PATCH 保留、未加引号报错、超前报错
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(readme_tpl.replace(
            "{target_row}", f"| design-doc版本目标 | {installed} |\n"), encoding="utf-8")
        (root / "L2-901-spec.md").write_text(doc_text(901, sv(installed)), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            check_docs.DesignDocChecker(str(root)).bump_product_version(note="首份")
        expect("文档均已对齐时立基线不提示迁移",
               [] if "尚未完成规范迁移" not in out.getvalue() else ["多余提示"], [])
        bpath = root / "baselines" / "v1.0.yaml"
        text = bpath.read_text(encoding="utf-8")
        expect("新基线盖章", [] if f'design_doc_version: "{installed}"' in text else ["缺"], [])
        data = yaml.safe_load(text)
        expect("盖章值为字符串", [] if data.get("design_doc_version") == installed else ["错"], [])

        with contextlib.redirect_stdout(io.StringIO()):
            check_docs.DesignDocChecker(str(root)).bump_product_version(
                patch=True, note="纠错")
        data = yaml.safe_load(bpath.read_text(encoding="utf-8"))
        expect("PATCH 保留 design_doc_version",
               [] if data.get("design_doc_version") == installed else ["丢失"], [])
        got = run(root)
        expect("合规基线无design-doc版本问题",
               {k for k in got if k.startswith("产品基线")}, set())

    # 立新基线不被迁移进度阻塞：有文档落后时只提示数量，基线照常创建并盖章
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(readme_tpl.replace(
            "{target_row}", f"| design-doc版本目标 | {installed} |\n"), encoding="utf-8")
        (root / "L2-901-spec.md").write_text(doc_text(901, sv(installed)), encoding="utf-8")
        (root / "L2-902-spec.md").write_text(doc_text(902, sv("9.0")), encoding="utf-8")
        (root / "L2-903-spec.md").write_text(doc_text(903, ""), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            check_docs.DesignDocChecker(str(root)).bump_product_version(note="首份")
        text = out.getvalue()
        expect("落后文档只提示数量",
               [] if "INFO: 当前作用域有 2 篇文档尚未完成规范迁移" in text
               and "本次基线仍可正常创建" in text else ["缺提示"], [])
        bfile = root / "baselines" / "v1.0.yaml"
        expect("落后文档不阻止建基线并仍盖章",
               [] if bfile.is_file()
               and yaml.safe_load(bfile.read_text(encoding="utf-8")).get("design_doc_version") == installed
               else ["被阻止或未盖章"], [])

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(readme_tpl.replace(
            "{target_row}", f"| design-doc版本目标 | {installed} |\n"), encoding="utf-8")
        bdir = root / "baselines"
        bdir.mkdir()
        base = """product_version: v1.0
baseline_revision: v1.0.0
created: 2026-01-15
updated: 2026-01-15
prev: null
patch_log: []
added: []
removed: []
changed: []
{sv}
items: []
"""
        (bdir / "v1.0.yaml").write_text(base.replace("{sv}", "design_doc_version: 10.10"),
                                        encoding="utf-8")
        got = run(root)
        expect("未加引号报格式错误", got.get("产品基线design-doc版本格式错误", set()),
               {"v1.0.yaml"})
        (bdir / "v1.0.yaml").write_text(base.replace("{sv}", 'design_doc_version: "99.0"'),
                                        encoding="utf-8")
        got = run(root)
        expect("基线超前报错", got.get("产品基线design-doc版本超前", set()), {"v1.0.yaml"})
        (bdir / "v1.0.yaml").write_text(base.replace("{sv}", ""), encoding="utf-8")
        got = run(root)
        expect("存量缺失仅提示", got.get("产品基线缺design-doc版本", set()), {"v1.0.yaml"})
        chk = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            miss = [i for i in chk.run_checks() if i["title"] == "产品基线缺design-doc版本"]
        expect("存量缺失为 INFO 且声明不补写",
               [] if miss and all(i["level"] == "INFO" and "不补写" in i["description"]
                                  and "能确定时" not in i["description"] for i in miss)
               else ["不符"], [])
        # 未加引号的历史 design_doc_version：PATCH 须拒绝，不得静默改写为 10.1
        (bdir / "v1.0.yaml").write_text(base.replace("{sv}", "design_doc_version: 10.10"),
                                        encoding="utf-8")
        refused = False
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                check_docs.DesignDocChecker(str(root)).bump_product_version(
                    patch=True, note="纠错")
        except RuntimeError:
            refused = True
        expect("未加引号 design_doc_version 的基线拒绝 PATCH", [] if refused else ["未拒绝"], [])

        # 10.46：旧键 spec_version → ERROR，并拒绝 PATCH
        (bdir / "v1.0.yaml").write_text(
            base.replace("{sv}", 'spec_version: "10.10"'), encoding="utf-8")
        got = run(root)
        expect("旧键 spec_version 报基线字段名待迁移",
               got.get("基线字段名待迁移", set()), {"v1.0.yaml"})
        expect("旧键时不再报缺design-doc版本",
               got.get("产品基线缺design-doc版本", set()), set())
        refused_legacy = False
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                check_docs.DesignDocChecker(str(root)).bump_product_version(
                    patch=True, note="纠错")
        except RuntimeError as exc:
            refused_legacy = "spec_version" in str(exc)
        expect("含旧键 spec_version 的基线拒绝 PATCH",
               [] if refused_legacy else ["未拒绝"], [])

    # 10.46：旧字段名与缺页脚
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        legacy_readme = readme_tpl.replace(
            "{target_row}", "| 规范版本目标 | 10.45 |\n")
        (root / "README.md").write_text(legacy_readme, encoding="utf-8")
        (root / "L2-901-spec.md").write_text(
            doc_text(901, "| 规范版本 | 10.45 |\n"), encoding="utf-8")
        got = run(root)
        expect("README 旧字段名报错", got.get("字段名待迁移", set()),
               {"README.md", "L2-901-spec.md"})
        expect("旧字段名时不催补缺目标", got.get("缺design-doc版本目标", set()), set())
        expect("旧字段名时不催补缺文档版本", got.get("文档缺design-doc版本", set()), set())
        chk = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            issues = chk.run_checks()
        foot = [i for i in issues if i["title"] == "缺 design-doc 页脚"]
        expect("缺页脚 INFO",
               [] if foot and all(i["level"] == "INFO" for i in foot) else ["不符"], [])
        # 正文中部偶有仓库链接 + <sub> 不算页脚
        (root / "README.md").write_text(
            readme_tpl.replace(
                "{target_row}", f"| design-doc版本目标 | {installed} |\n")
            + "\n见 <a href=\"https://github.com/reddishz/designdoc\">repo</a> "
            + "与 <sub>note</sub>，但无正式页脚。\n",
            encoding="utf-8")
        (root / "L2-901-spec.md").write_text(doc_text(901, sv(installed)), encoding="utf-8")
        chk = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            issues = chk.run_checks()
        expect("中部链接不算页脚仍 INFO",
               [] if any(i["title"] == "缺 design-doc 页脚" for i in issues)
               else ["漏报"], [])
        (root / "README.md").write_text(
            readme_tpl.replace(
                "{target_row}", f"| design-doc版本目标 | {installed} |\n")
            + "\n---\n\n"
            + '<sub>按 <a href="https://github.com/reddishz/designdoc">design-doc</a> '
            + "规范维护 · 版本见「design-doc版本目标」</sub>\n",
            encoding="utf-8")
        chk = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            issues = chk.run_checks()
        expect("有页脚则无缺页脚 INFO",
               [] if not any(i["title"] == "缺 design-doc 页脚" for i in issues)
               else ["仍报"], [])
        # 双前缀 / 错技能字段
        (root / "L2-901-spec.md").write_text(
            doc_text(901, "| system-system-design-doc版本 | 10.46 |\n"),
            encoding="utf-8")
        got = run(root)
        expect("双前缀报字段名待迁移",
               [] if "L2-901-spec.md" in got.get("字段名待迁移", set()) else ["漏报"], [])

    # 维护类型枚举含「规范迁移」；未知类型仍不得通过
    ok_seg = check_docs.parse_maintenance_segments(
        "MNT-2026-01-01-01 规范迁移：章节顺序对齐；语义不变")
    bad_seg = check_docs.parse_maintenance_segments(
        "MNT-2026-01-01-01 迁移：章节顺序对齐；语义不变")
    expect("规范迁移为合法维护类型", [] if ok_seg else ["拒收"], [])
    expect("未知维护类型仍拒收", [] if bad_seg is None else ["误收"], [])

    print("\n".join(f"  FAIL {n}：期望 {w}，实际 {g}" for n, g, w in fails))
    if fails:
        print("FAIL design-doc版本用例未通过")
        return 1
    print("design-doc版本（逐篇迁移记录）用例通过")
    return 0


def run_design_assets_scan_cases():
    """`{scope}/assets/` 下全部 .md 不作为设计文档扫描；区外文档与基线仍正常。"""
    import tempfile

    check_docs = _load_checker()
    installed = check_docs.installed_spec_version() or "10.48"
    fails = []

    def expect(name, ok):
        if not ok:
            fails.append(name)

    readme = f"""# 资产扫描测试

## 项目元信息

| 字段 | 值 |
|------|----|
| project_name | 资产扫描测试 |
| project_code | AST |
| 产品版本 | v1.0 |
| design-doc版本目标 | {installed} |

## 产品基线

| 产品基线 | 日期 | 说明 |
|----------|------|------|
"""
    doc = f"""# L2-001-assets-scan

| 属性 | 值 |
| ---- | -- |
| 文档编码 | L2-001 |
| 层级 | L2 - 系统需求 |
| 修订版本号 | 1 |
| 状态 | 初稿 |
| 作者 | 测试 |
| 创建日期 | 2026-01-15 |
| 最后更新 | 2026-01-15 |
| design-doc版本 | {installed} |

## 需求定义

<a id="fr-001"></a>
### FR-001：甲

- **细项状态**：初稿
- **修订版本号**：1
- **创建日期**：2026-01-15
- **最后修订日期**：2026-01-15
- **优先级**：P1
- **验证方式**：单元测试
"""
    # 误放入 assets/ 的「正式设计文档」与无编码过程材料：若跳过失败会进入 docs / 出问题
    decoy = """# 误放的设计文档

| 属性 | 值 |
| ---- | -- |
| 文档编码 | L5-999 |
| 层级 | L5 - 详细设计 |
| 状态 | 正式 |

## 设计目标

不应被扫描。
"""
    prompt_md = "# 生图提示\n\n过程材料，无文档编码。\n"

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "README.md").write_text(readme, encoding="utf-8")
        (root / "L2-001-assets-scan.md").write_text(doc, encoding="utf-8")
        brand = root / "assets" / "brand"
        sources = brand / "_sources"
        sources.mkdir(parents=True)
        (brand / "logo.svg").write_text("<svg/>", encoding="utf-8")
        (sources / "prompt.md").write_text(prompt_md, encoding="utf-8")
        (root / "assets" / "L5-visual-design.md").write_text(decoy, encoding="utf-8")

        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            issues = checker.run_checks()
        scanned_paths = [Path(d.path) for d in checker.docs]
        scanned_names = {p.name for p in scanned_paths}
        expect("assets 内 Markdown 不进入 docs",
               not any("assets" in p.parts for p in scanned_paths))
        expect("区外设计文档仍扫描", "L2-001-assets-scan.md" in scanned_names)
        expect("作用域 README 仍扫描",
               any(p.name == "README.md" and "assets" not in p.parts
                   for p in scanned_paths))
        # 跳过失败时至少会有描述路径含 assets/ 的问题（无编码 / 元信息等）
        assets_issues = [i for i in issues
                         if "/assets/" in i.get("description", "").replace("\\", "/")
                         or i.get("description", "").startswith("assets/")]
        expect("无指向 assets/ 路径的检查问题", not assets_issues)
        with contextlib.redirect_stdout(io.StringIO()):
            check_docs.DesignDocChecker(str(root)).bump_product_version(note="首份")
        expect("有 assets 时仍可立基线",
               (root / "baselines" / "v1.0.yaml").is_file())

    print("\n".join(f"  FAIL {n}" for n in fails))
    if fails:
        print("FAIL 设计资产扫描排除用例未通过")
        return 1
    print("设计资产扫描排除用例通过")
    return 0


def run_skill_update_cases():
    """VERSION 契约、缓存节流、上游对照（file URL，不访问外网）。"""
    import os
    import tempfile
    from datetime import date

    sys.path.insert(0, str(CHECKER.parent))
    import skill_update  # noqa: E402

    fails = []
    ver, rel, err = skill_update.read_local_version()
    if err or ver != skill_update.read_skill_metadata()[0]:
        fails.append(("本包 VERSION 契约", err or ver))

    parsed = skill_update.parse_version_text("version: 10.68\nreleased: 2026-12-19\n")
    if parsed != ("10.68", "2026-12-19"):
        fails.append(("解析 VERSION", parsed))
    if skill_update.parse_version_text("nope") != ("", ""):
        fails.append(("非法 VERSION 应失败", "parsed"))
    if skill_update.parse_version_text("version: 10.68\nreleased: 2026-13-40\n") != ("", ""):
        fails.append(("非法日历日应失败", "2026-13-40"))
    if skill_update.parse_version_text("version: 10.68\nreleased: 2026-02-30\n") != ("", ""):
        fails.append(("不存在的日期应失败", "2026-02-30"))
    if skill_update.parse_version_text("version: 10.68\nreleased: 2024-02-29\n") != (
            "10.68", "2024-02-29"):
        fails.append(("闰日应通过", "2024-02-29"))

    with tempfile.TemporaryDirectory() as tmp:
        cache = Path(tmp) / "cache.json"
        upstream = Path(tmp) / "VERSION"
        other = Path(tmp) / "OTHER"
        missing = Path(tmp) / "MISSING"
        upstream.write_text("version: 10.99\nreleased: 2026-12-20\n", encoding="utf-8")
        other.write_text("version: 10.01\nreleased: 2026-12-21\n", encoding="utf-8")
        env_keys = {
            "DESIGN_DOC_UPDATE_CACHE": str(cache),
            "DESIGN_DOC_VERSION_URL": upstream.resolve().as_uri(),
            "DESIGN_DOC_NO_NETWORK": "",
        }
        old = {k: os.environ.get(k) for k in env_keys}
        try:
            os.environ.update(env_keys)
            first = skill_update.check_skill_update(force=True, today=date(2026, 12, 19))
            if first.get("status") != "有更新" or first.get("upstream_version") != "10.99":
                fails.append(("强制查询应发现上游 10.99", first))
            if first.get("source") != "网络":
                fails.append(("强制查询来源应为网络", first.get("source")))
            second = skill_update.check_skill_update(force=False, today=date(2026, 12, 20))
            if second.get("source") != "缓存":
                fails.append(("7 日内应走缓存", second.get("source")))
            os.environ["DESIGN_DOC_VERSION_URL"] = other.resolve().as_uri()
            os.environ["DESIGN_DOC_NO_NETWORK"] = "1"
            blocked = skill_update.check_skill_update(force=False, today=date(2026, 12, 20))
            if blocked.get("status") != "无法查询" or blocked.get("source") != "已关闭网络":
                fails.append(("关网且读取点已变时不得回退旧缓存", blocked))
            os.environ["DESIGN_DOC_NO_NETWORK"] = ""
            switched = skill_update.check_skill_update(force=False, today=date(2026, 12, 20))
            if switched.get("source") != "网络" or switched.get("upstream_version") != "10.01":
                fails.append(("切换读取点后不得复用旧缓存", switched))
            if switched.get("status") != "已装超前":
                fails.append(("上游低于已装应为已装超前", switched.get("status")))
            os.environ["DESIGN_DOC_VERSION_URL"] = missing.resolve().as_uri()
            missed = skill_update.check_skill_update(force=False, today=date(2026, 12, 20))
            if missed.get("status") != "无法查询" or missed.get("upstream_version"):
                fails.append(("读取点已变且查询失败时不得回退旧缓存", missed))
            os.environ["DESIGN_DOC_VERSION_URL"] = upstream.resolve().as_uri()
            skill_update.check_skill_update(force=True, today=date(2026, 12, 19))
            third = skill_update.check_skill_update(force=False, today=date(2026, 12, 27))
            if third.get("source") != "网络":
                fails.append(("满 7 日应再查", third.get("source")))
            if cache.is_file():
                leftover = list(cache.parent.glob("*.tmp"))
                if leftover:
                    fails.append(("缓存写入后不应留下临时文件", leftover))
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    fails.extend(_skill_update_truncated_http_fails(skill_update, "DESIGN_DOC"))
    fails.extend(_skill_update_cli_fails())
    fails.extend(_skill_update_parity_fails())

    for name, detail in fails:
        print(f"  FAIL 技能包版本发现：{name}：{detail}")
    print(f"技能包版本发现用例{'全部通过' if not fails else '有失败'}")
    return 1 if fails else 0


def _skill_update_truncated_http_fails(mod, env_prefix: str):
    """上游声明的长度大于实写字节时，须落入无法查询，不得抛 HTTPException。"""
    import os
    import tempfile
    import threading
    from datetime import date
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class _Truncated(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b"version: 10.99\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", "500")
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True

        def log_message(self, *_args):
            return

    fails = []
    httpd = HTTPServer(("127.0.0.1", 0), _Truncated)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            env_keys = {
                f"{env_prefix}_UPDATE_CACHE": str(Path(tmp) / "cache.json"),
                f"{env_prefix}_VERSION_URL":
                    f"http://127.0.0.1:{httpd.server_address[1]}/VERSION",
                f"{env_prefix}_NO_NETWORK": "",
            }
            old = {k: os.environ.get(k) for k in env_keys}
            try:
                os.environ.update(env_keys)
                try:
                    result = mod.check_skill_update(force=True, today=date(2026, 12, 21))
                except Exception as exc:  # noqa: BLE001
                    fails.append(("截断响应不得抛异常", type(exc).__name__))
                else:
                    if result.get("status") != "无法查询":
                        fails.append(("截断响应应为无法查询", result))
                    if "无法查询上游" not in str(result.get("hint") or ""):
                        fails.append(("截断响应应说明无法查询上游", result.get("hint")))
            finally:
                for k, v in old.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v
    finally:
        httpd.shutdown()
        httpd.server_close()
    return fails


def _skill_update_cli_fails():
    """误用版本检查开关须直接失败；目标版本按全量检查的 norm 口径读取。"""
    import os
    import tempfile

    fails = []
    force_only = subprocess.run(
        [sys.executable, str(CHECKER), "--force-skill-update"],
        capture_output=True, text=True)
    if force_only.returncode == 0 or "force-skill-update" not in (
            force_only.stderr + force_only.stdout):
        fails.append(("--force-skill-update 单独使用应报错",
                      (force_only.returncode, force_only.stderr[-200:])))
    mixed = subprocess.run(
        [sys.executable, str(CHECKER), "--check-templates", "--check-skill-update"],
        capture_output=True, text=True)
    mixed_out = mixed.stderr + mixed.stdout
    if mixed.returncode == 0 or "不能与" not in mixed_out:
        fails.append(("--check-templates 与 --check-skill-update 同用应报错",
                      (mixed.returncode, mixed_out[-200:])))
    with tempfile.TemporaryDirectory() as tmp:
        scope = Path(tmp) / "ued"
        scope.mkdir()
        (scope / "README.md").write_text(
            "# t\n\n| 字段 | 值 |\n|------|----|\n"
            "| project_name | t |\n| design-doc版本目标 | **10.60** |\n",
            encoding="utf-8")
        env = os.environ.copy()
        env["DESIGN_DOC_NO_NETWORK"] = "1"
        env["DESIGN_DOC_UPDATE_CACHE"] = str(Path(tmp) / "cache.json")
        proc = subprocess.run(
            [sys.executable, str(CHECKER), "-p", str(scope), "--check-skill-update"],
            capture_output=True, text=True, env=env)
        if "项目目标：10.60" not in proc.stdout:
            fails.append(("加粗目标版本应按 norm 读出", proc.stdout))
        (scope / "README.md").write_text(
            "# t\n\n```markdown\n| 字段 | 值 |\n|------|----|\n"
            "| design-doc版本目标 | 99.99 |\n```\n\n"
            "| 字段 | 值 |\n|------|----|\n"
            "| project_name | t |\n| design-doc版本目标 | 10.60 |\n",
            encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(CHECKER), "-p", str(scope), "--check-skill-update"],
            capture_output=True, text=True, env=env)
        if "项目目标：10.60" not in proc.stdout or "99.99" in proc.stdout:
            fails.append(("围栏内假目标不得覆盖真实目标", proc.stdout))
    return fails


def _skill_update_parity_fails():
    """两包 skill_update 副本对同一输入须给出同一判定，防止后续漂移。"""
    import importlib.util

    other = (CHECKER.parents[2] / "system-design-doc" / "scripts" / "skill_update.py")
    fails = []
    if not other.is_file():
        print("  SKIP 两包对照：未安装 system-design-doc，单包 fixtures 不要求对照")
        return fails
    spec = importlib.util.spec_from_file_location("system_skill_update_parity", other)
    if spec is None or spec.loader is None:
        fails.append(("无法加载对照副本", str(other)))
        return fails
    peer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(peer)
    sys.path.insert(0, str(CHECKER.parent))
    import skill_update  # noqa: E402

    samples = [
        "version: 10.68\nreleased: 2026-12-19\n",
        "version: 10.68\nreleased: 2026-13-40\n",
        "nope",
        "version: 2.8\nreleased: 2024-02-29\n",
    ]
    for text in samples:
        if skill_update.parse_version_text(text) != peer.parse_version_text(text):
            fails.append(("两副本 VERSION 解析不一致", text))
        if skill_update.valid_released("2026-02-30") != peer.valid_released("2026-02-30"):
            fails.append(("两副本日期校验不一致", "2026-02-30"))
    if skill_update.version_key("10.9") != peer.version_key("10.9"):
        fails.append(("两副本版本比较键不一致", "10.9"))
    fails.extend(_skill_update_truncated_http_fails(peer, "SYSTEM_DESIGN_DOC"))
    return fails


def run_check_templates_smoke():
    """本包 `--check-templates` 必须通过（哨兵 + 技能包内部锚点）。"""
    proc = subprocess.run(
        [sys.executable, str(CHECKER), "--check-templates"],
        capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        sys.stdout.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        print("FAIL --check-templates 冒烟未通过")
        return 1
    print("--check-templates 冒烟通过")
    return 0


def run_agents_block_cases():
    """项目根 AGENTS.md 托管块、旧式章节、常驻规则。块正文取真实块源，正文比对才有意义。
    只断言 AGENTS 相关问题名。"""
    import tempfile

    check_docs = _load_checker()
    installed, body = check_docs.installed_agents_block()
    if not installed or not body:
        print("FAIL 无法读取已装托管块（assets/snippets/agents-block.md）")
        return 1
    snippets = ROOT.parent.parent / "assets" / "snippets"
    src = (snippets / "agents-block.md").read_text(encoding="utf-8")
    rule_src = (snippets / "design-doc-bootstrap.mdc").read_text(
        encoding="utf-8")
    titles = {
        "项目缺 AGENTS.md", "AGENTS.md 缺设计优先托管块", "AGENTS.md 托管块不完整",
        "AGENTS.md 托管块落后", "AGENTS.md 托管块超前", "AGENTS.md 托管块正文不一致",
        "AGENTS.md 含旧式设计优先章节", "缺 design-doc 常驻规则",
        "存在多个带托管块的 AGENTS.md", "AGENTS.md 托管块规则过多",
    }
    # 已装托管块的通用规则不得超过上限
    _rules = check_docs.AGENTS_RULE_ITEM.findall(body)
    if len(_rules) > check_docs.AGENTS_RULE_MAX:
        fails_pre = [f"已装托管块规则 {len(_rules)} 条，超过上限 {check_docs.AGENTS_RULE_MAX}"]
        print("  FAIL " + fails_pre[0])
        return 1
    readme = """# 托管块测试

## 项目元信息

| 字段 | 值 |
|------|----|
| project_name | 托管块测试 |
| project_code | AGB |
| 产品版本 | v1.0 |

## 产品基线

| 产品基线 | 日期 | 说明 |
|----------|------|------|
"""

    def block(rev=None, extra_body=""):
        text = src if rev is None else src.replace(f"block={installed}", f"block={rev}")
        return text.replace("<!-- design-doc:end -->", extra_body + "<!-- design-doc:end -->")

    def run(scope, hosts=("cursor",)):
        checker = check_docs.DesignDocChecker(str(scope), hosts=hosts)
        with contextlib.redirect_stdout(io.StringIO()):
            issues = checker.run_checks()
        return {i["title"] for i in issues if i["title"] in titles}

    fails = []

    def expect(name, got, want):
        if set(got) != set(want):
            fails.append((name, sorted(got), sorted(want)))

    with tempfile.TemporaryDirectory() as td:
        proj = Path(td)
        scope = proj / "ued"
        scope.mkdir()
        (scope / "README.md").write_text(readme, encoding="utf-8")
        agents = proj / "AGENTS.md"
        rule = proj / ".cursor" / "rules" / "design-doc-bootstrap.mdc"

        expect("无 AGENTS 无规则", run(scope), {"项目缺 AGENTS.md", "缺 design-doc 常驻规则"})

        rule.parent.mkdir(parents=True)
        rule.write_text(rule_src, encoding="utf-8")
        expect("规则有、AGENTS 缺", run(scope), {"项目缺 AGENTS.md"})

        agents.write_text("# 项目\n\n只有项目自己的说明。\n", encoding="utf-8")
        expect("有文件无块", run(scope), {"AGENTS.md 缺设计优先托管块"})

        agents.write_text("# 项目\n\n" + block(), encoding="utf-8")
        expect("块正常", run(scope), set())

        over = "".join(f"{i}. 规则 {i}\n" for i in range(1, check_docs.AGENTS_RULE_MAX + 2))
        agents.write_text("# 项目\n\n<!-- design-doc:begin block=%d -->\n## 设计优先\n%s<!-- design-doc:end -->\n"
                          % (installed, over), encoding="utf-8")
        expect("规则超过上限", run(scope), {"AGENTS.md 托管块规则过多", "AGENTS.md 托管块正文不一致"})
        agents.write_text("# 项目\n\n" + block(), encoding="utf-8")

        agents.write_text("# 项目\n\n项目自有说明。\n\n" + block()
                          + "\n## 其他\n块外内容随意。\n", encoding="utf-8")
        expect("块外内容不影响", run(scope), set())

        agents.write_text("# 项目\n\n" + block(installed + 1), encoding="utf-8")
        expect("块超前", run(scope), {"AGENTS.md 托管块超前"})

        if installed > 1:
            agents.write_text("# 项目\n\n" + block(installed - 1), encoding="utf-8")
            expect("块落后", run(scope), {"AGENTS.md 托管块落后"})

        agents.write_text("# 项目\n\n" + block(extra_body="手改一行\n"), encoding="utf-8")
        expect("同号正文被手改", run(scope), {"AGENTS.md 托管块正文不一致"})

        agents.write_text("# 项目\n\n" + block().replace("## 设计优先（design-doc）", "## 改了标题"),
                          encoding="utf-8")
        expect("同号标题改动也算不一致", run(scope), {"AGENTS.md 托管块正文不一致"})

        agents.write_text("# 项目\n\n<!-- design-doc:begin block=1 -->\n正文\n",
                          encoding="utf-8")
        expect("缺止标记", run(scope), {"AGENTS.md 托管块不完整"})

        agents.write_text("# 项目\n\n<!-- design-doc:begin -->\n正文\n"
                          "<!-- design-doc:end -->\n", encoding="utf-8")
        expect("起标记缺 block=N", run(scope), {"AGENTS.md 托管块不完整"})

        agents.write_text("# 项目\n\n" + block() + block(), encoding="utf-8")
        expect("块重复", run(scope), {"AGENTS.md 托管块不完整"})

        agents.write_text("# 项目\n\n<!-- design-doc:end -->\n<!-- design-doc:begin block=1 -->\n",
                          encoding="utf-8")
        expect("止在起前", run(scope), {"AGENTS.md 托管块不完整"})

        # 旧式章节：块外残留「设计文档优先」（无标记），与托管块并存即报
        agents.write_text("# 项目\n\n## 设计文档优先（有 ued/ 时 MUST）\n\n旧规则\n\n"
                          + block(), encoding="utf-8")
        expect("旧式章节与块并存", run(scope), {"AGENTS.md 含旧式设计优先章节"})

        agents.write_text("# 项目\n\n## 设计文档优先（有 ued/ 时 MUST）\n\n旧规则\n",
                          encoding="utf-8")
        expect("旧式章节无块", run(scope),
               {"AGENTS.md 缺设计优先托管块", "AGENTS.md 含旧式设计优先章节"})

        # 块内出现同名标题不算旧式章节
        agents.write_text("# 项目\n\n" + block(), encoding="utf-8")

        # 常驻规则：缺 alwaysApply 或未指向 design-doc 即报
        rule.write_text("---\ndescription: x\n---\n\n无关内容\n", encoding="utf-8")
        expect("规则内容不合格", run(scope), {"缺 design-doc 常驻规则"})
        rule.write_text(rule_src, encoding="utf-8")
        rule.unlink()
        expect("规则缺失", run(scope), {"缺 design-doc 常驻规则"})

        # 规则解析负例：alwaysApply 必须是 frontmatter 中的布尔 true；正文须指向 AGENTS.md 与 Gate
        bad_rules = {
            "frontmatter 为 false、正文含同名字符串": (
                "---\ndescription: design-doc\nalwaysApply: false\n---\n\nalwaysApply: true design-doc AGENTS.md 编码前设计 Gate\n"),
            "true 只在注释里": (
                "---\ndescription: design-doc\n# alwaysApply: true\n---\n\nAGENTS.md 编码前设计 Gate\n"),
            "alwaysApply 值非布尔": (
                "---\ndescription: x\nalwaysApply: 'true'\n---\n\nAGENTS.md 编码前设计 Gate\n"),
            "正文未指向 AGENTS.md": (
                "---\ndescription: x\nalwaysApply: true\n---\n\n编码前设计 Gate\n"),
            "正文未指向 Gate": (
                "---\ndescription: x\nalwaysApply: true\n---\n\n见 AGENTS.md\n"),
            "无 frontmatter": "alwaysApply: true\nAGENTS.md 编码前设计 Gate\n",
            "frontmatter 未闭合": "---\nalwaysApply: true\nAGENTS.md 编码前设计 Gate\n",
        }
        for name, text in bad_rules.items():
            rule.write_text(text, encoding="utf-8")
            expect(f"规则负例：{name}", run(scope), {"缺 design-doc 常驻规则"})
        rule.write_text(rule_src, encoding="utf-8")
        expect("规则恢复合格", run(scope), set())

        # 宿主无关：未启用 cursor 宿主时，缺规则文件不报；AGENTS 托管块检查照常
        rule.unlink()
        expect("未启用 cursor 不查规则", run(scope, hosts=()), set())
        agents.write_text("# 项目\n\n无块\n", encoding="utf-8")
        expect("未启用 cursor 仍查 AGENTS", run(scope, hosts=()), {"AGENTS.md 缺设计优先托管块"})
        agents.write_text("# 项目\n\n" + block(), encoding="utf-8")
        rule.write_text(rule_src, encoding="utf-8")

    # 多个候选项目根都带托管块：报 WARNING，不静默择一
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td)
        (repo / ".git").mkdir()
        (repo / "AGENTS.md").write_text("# 仓库根\n\n" + block(), encoding="utf-8")
        sub_proj = repo / "project-a"
        scope = sub_proj / "ued"
        scope.mkdir(parents=True)
        (scope / "README.md").write_text(readme, encoding="utf-8")
        (sub_proj / "AGENTS.md").write_text("# 子项目\n\n" + block(), encoding="utf-8")
        (sub_proj / ".cursor" / "rules").mkdir(parents=True)
        (sub_proj / ".cursor" / "rules" / "design-doc-bootstrap.mdc").write_text(rule_src, encoding="utf-8")
        expect("两个带块的 AGENTS.md", run(scope), {"存在多个带托管块的 AGENTS.md"})
        (repo / "AGENTS.md").write_text("# 仓库根\n\n无块\n", encoding="utf-8")
        expect("仅一个带块的 AGENTS.md", run(scope), set())

    # 无 ued/ 的新项目：AGENTS 与规则检查仍执行（接入前即需要）
    with tempfile.TemporaryDirectory() as td:
        proj = Path(td)
        scope = proj / "ued"
        expect("无 ued 无 AGENTS 仍报缺文件", run(scope), {"项目缺 AGENTS.md", "缺 design-doc 常驻规则"})
        (proj / "AGENTS.md").write_text("# 项目\n\n" + block(), encoding="utf-8")
        (proj / ".cursor" / "rules").mkdir(parents=True)
        (proj / ".cursor" / "rules" / "design-doc-bootstrap.mdc").write_text(rule_src, encoding="utf-8")
        expect("无 ued 但 AGENTS 与规则齐全", run(scope), set())

    # 子系统 `ued/{subsystem}/`：项目根取 `ued/` 的父目录
    with tempfile.TemporaryDirectory() as td:
        proj = Path(td)
        scope = proj / "ued" / "core"
        scope.mkdir(parents=True)
        (scope / "README.md").write_text(readme, encoding="utf-8")
        expect("子系统缺 AGENTS", run(scope), {"项目缺 AGENTS.md", "缺 design-doc 常驻规则"})
        (proj / "AGENTS.md").write_text("# 项目\n\n" + block(), encoding="utf-8")
        (proj / ".cursor" / "rules").mkdir(parents=True)
        (proj / ".cursor" / "rules" / "design-doc-bootstrap.mdc").write_text(rule_src, encoding="utf-8")
        expect("子系统读项目根的块与规则", run(scope), set())

    for name, got, want in fails:
        print(f"  FAIL AGENTS 托管块：{name}：得到 {got}，期望 {want}")
    print(f"AGENTS 托管块用例{'全部通过' if not fails else '有失败'}")
    return 1 if fails else 0


def run_dec_layer_cases():
    """DEC 定义层级：允许 L3 / L4 / L5；L2 定义给 WARNING；ADR 文件不做特例。"""
    import tempfile

    readme = """# DEC 层级测试

## 项目元信息

| 字段 | 值 |
|------|----|
| project_name | DEC 层级测试 |
| project_code | DCT |
| 产品版本 | v1.0 |

## 产品基线

| 产品基线 | 日期 | 说明 |
|----------|------|------|
"""

    def doc(code, layer, dec_code):
        return f"""# {code} 测试文档

| 属性 | 值 |
|:---|:---|
| 文档编码 | {code} |
| 层级 | {layer} |
| 修订版本号 | 1 |
| 状态 | 正式 |
| 作者 | 测试 |
| 创建日期 | 2026-11-25 |
| 最后更新 | 2026-11-25 |

## 决策

<a id="{dec_code.lower()}"></a>
### {dec_code}：测试决策

- **细项状态**：正式
- **修订版本号**：1
- **创建日期**：2026-11-25
- **最后修订日期**：2026-11-25

**选定**：采用方案甲。

## 变更记录

| 版本 | 日期 | 说明 |
|------|------|------|
| 1 | 2026-11-25 | 初稿 |
"""

    def titles_for(layer, doc_type_code, dec_code):
        with tempfile.TemporaryDirectory() as td:
            scope = Path(td) / "ued"
            sub = scope / ("L2-requirements" if layer == "L2" else
                           "L3-architecture" if layer == "L3" else
                           "L4-interface" if layer == "L4" else "L5-detail-design")
            sub.mkdir(parents=True)
            (scope / "README.md").write_text(readme, encoding="utf-8")
            (sub / f"DCT-{doc_type_code}.md").write_text(
                doc(f"DCT-{doc_type_code}", layer, dec_code), encoding="utf-8")
            checker = _load_checker().DesignDocChecker(str(scope))
            with contextlib.redirect_stdout(io.StringIO()):
                issues = checker.run_checks()
            return [i for i in issues if i["title"] == "DEC 定义层级不允许"]

    fails = []
    cases = [
        ("L2 定义 DEC 报 WARNING", "L2", "L2-001", "DCT-DEC-001", 1),
        ("L3 定义 DEC 不报", "L3", "L3-001", "DCT-DEC-002", 0),
        ("L4 定义 DEC 不报", "L4", "L4-001", "DCT-DEC-003", 0),
        ("L5 定义 DEC 不报", "L5", "L5-001", "DCT-DEC-004", 0),
    ]
    for name, layer, code, dec_code, want in cases:
        got = titles_for(layer, code, dec_code)
        if len(got) != want:
            fails.append((name, len(got), want))
    for name, got, want in fails:
        print(f"  FAIL DEC 层级：{name}：得到 {got} 条，期望 {want} 条")
    print(f"DEC 层级用例{'全部通过' if not fails else '有失败'}")
    return 1 if fails else 0


def run_trace_coverage_cases():
    """正式 FR / NFR 缺 `来源` → ERROR；正式 SCN 无 FR / NFR 承接 → INFO（作用域无 FR / NFR 时不报）。"""
    import tempfile

    readme = """# 追溯覆盖测试

## 项目元信息

| 字段 | 值 |
|------|----|
| project_name | 追溯覆盖测试 |
| project_code | TRC |
| 产品版本 | v1.0 |

## 产品基线

| 产品基线 | 日期 | 说明 |
|----------|------|------|
"""

    def block(code, title, extra_attr=""):
        return f"""<a id="{code.lower()}"></a>
### {code}：{title}

- **细项状态**：正式
- **修订版本号**：1
- **创建日期**：2026-11-26
- **最后修订日期**：2026-11-26
{extra_attr}
测试内容。

"""

    def doc(code, layer, body):
        return f"""# {code} 测试文档

| 属性 | 值 |
|:---|:---|
| 文档编码 | {code} |
| 层级 | {layer} |
| 修订版本号 | 1 |
| 状态 | 正式 |
| 作者 | 测试 |
| 创建日期 | 2026-11-26 |
| 最后更新 | 2026-11-26 |

## 内容

{body}
## 变更记录

| 版本 | 日期 | 说明 |
|------|------|------|
| 1 | 2026-11-26 | 初稿 |
"""

    def titles(l1_body, l2_body, l3_body=None):
        with tempfile.TemporaryDirectory() as td:
            scope = Path(td) / "ued"
            (scope / "L1-stakeholder").mkdir(parents=True)
            (scope / "README.md").write_text(readme, encoding="utf-8")
            (scope / "L1-stakeholder" / "TRC-L1-001.md").write_text(
                doc("TRC-L1-001", "L1", l1_body), encoding="utf-8")
            if l3_body is not None:
                (scope / "L3-architecture").mkdir()
                (scope / "L3-architecture" / "TRC-L3-001.md").write_text(
                    doc("TRC-L3-001", "L3", l3_body), encoding="utf-8")
            if l2_body is not None:
                (scope / "L2-requirements").mkdir()
                (scope / "L2-requirements" / "TRC-L2-001.md").write_text(
                    doc("TRC-L2-001", "L2", l2_body), encoding="utf-8")
            checker = _load_checker().DesignDocChecker(str(scope))
            with contextlib.redirect_stdout(io.StringIO()):
                issues = checker.run_checks()
            return [i["title"] for i in issues
                    if i["title"] in ("正式需求缺来源", "场景无需求承接")]

    scn = block("TRC-SCN-001", "下单场景")
    src = "- **来源**：[TRC-SCN-001（下单场景）](../L1-stakeholder/TRC-L1-001.md#trc-scn-001)\n"
    fails = []
    cases = [
        ("正式 FR 缺来源 → ERROR；SCN 无承接 → INFO",
         scn, block("TRC-FR-001", "下单", "- **优先级**：P1\n"),
         ["正式需求缺来源", "场景无需求承接"]),
        ("正式 FR 有来源 → 不报", scn,
         block("TRC-FR-001", "下单", "- **优先级**：P1\n" + src), []),
        ("尚无 FR / NFR → SCN 不报", scn, None, []),
        ("正式 NFR 缺来源 → ERROR", scn,
         block("TRC-NFR-001", "响应", "- **类别**：性能\n") + block("TRC-FR-001", "下单", src),
         ["正式需求缺来源"]),
    ]
    self_src = "- **来源**：[TRC-FR-001（下单）](#trc-fr-001)\n"
    low_src = "- **来源**：[TRC-CMP-001（组件）](../L3-architecture/TRC-L3-001.md#trc-cmp-001)\n"
    uc_src = "- **来源**：[TRC-UC-001（下单用例）](#trc-uc-001)\n"
    scn_via_uc = block("TRC-UC-001", "下单用例", src) + block("TRC-FR-001", "下单", uc_src)
    cases += [
        ("来源只指向自身 → ERROR", scn,
         block("TRC-FR-001", "下单", self_src), ["正式需求缺来源", "场景无需求承接"]),
        ("来源只指向下层 → ERROR", scn,
         block("TRC-FR-001", "下单", low_src), ["正式需求缺来源", "场景无需求承接"],
         block("TRC-CMP-001", "组件")),
        ("经 UC 链承接 SCN → 不报", scn, scn_via_uc, []),
    ]
    for case in cases:
        name, l1, l2, want = case[:4]
        l3 = case[4] if len(case) > 4 else None
        got = sorted(titles(l1, l2, l3))
        if got != sorted(want):
            fails.append((name, got, sorted(want)))
    for name, got, want in fails:
        print(f"  FAIL 追溯覆盖：{name}：得到 {got}，期望 {want}")
    print(f"追溯覆盖用例{'全部通过' if not fails else '有失败'}")
    return 1 if fails else 0


def run_l5_ddu_and_ref_cases():
    """v10.33/10.34：L5 按需视角、多来源与跨文件引用 DDU、Mermaid 未编码类、REF H1 回归。"""
    import tempfile
    check_docs = _load_checker()
    fails = []

    def run_docs(files: dict):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "README.md").write_text(
                "# 测试项目\n\n## 项目元信息\n\n| 字段 | 值 |\n|---|---|\n"
                "| project_name | 测试 |\n| project_code | |\n| 产品版本 | v1.0 |\n",
                encoding="utf-8",
            )
            for relpath, content in files.items():
                p = root / relpath
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
            checker = check_docs.DesignDocChecker(str(root))
            with contextlib.redirect_stdout(io.StringIO()):
                checker.run_checks()
            return checker.issues

    # 1. 跨两份 L3 文档的多 CMP 来源 DDU + Mermaid 未编码普通类 + 跨 L5 文件引用与依赖 DDU
    l3_doc1 = (
        "# L3-001 业务核心架构\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L3-001 |\n| 层级 | L3 - 概念架构 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 1. 架构目标\n\n业务核心组件分解。\n\n## 2. 组件划分\n\n"
        "<a id=\"cmp-001\"></a>\n### CMP-001：订单管理\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n\n订单组件。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| CMP-001 | 组件 | 订单管理 | 正式 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    l3_doc2 = (
        "# L3-002 交互层架构\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L3-002 |\n| 层级 | L3 - 概念架构 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 1. 架构目标\n\n交互层组件分解。\n\n## 2. 组件划分\n\n"
        "<a id=\"cmp-002\"></a>\n### CMP-002：客户端界面层\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n\n界面组件。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| CMP-002 | 组件 | 客户端界面层 | 正式 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    l5_multi = (
        "# L5-001 内部结构与共用交互单元\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L5-001 |\n| 层级 | L5 - 详细设计 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n"
        "| 关联文档 | L3-001、L3-002 |\n\n"
        "## 1. 设计目标\n\n按主题汇总跨组件的详细设计单元。\n\n"
        "## 2. 内部结构与详细设计单元\n\n"
        "```mermaid\nclassDiagram\n"
        "    class StateManager\n"
        "    class InternalHelper\n"
        "    class TempDto\n"
        "    StateManager --> InternalHelper\n"
        "    InternalHelper --> TempDto\n```\n\n"
        "<a id=\"ddu-001\"></a>\n### DDU-001：订单状态管理器\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **来源**：[CMP-001（订单管理）](../L3-architecture/L3-001.md#cmp-001)\n\n"
        "负责状态迁移一致性。\n\n"
        "<a id=\"ddu-002\"></a>\n### DDU-002：共用交互构件\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **来源**：\n"
        "  - [CMP-001（订单管理）](../L3-architecture/L3-001.md#cmp-001)\n"
        "  - [CMP-002（客户端界面层）](../L3-architecture/L3-002.md#cmp-002)\n\n"
        "跨两份 L3 文档中架构组件复用的交互构件。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| DDU-001 | 详细设计单元 | 订单状态管理器 | 正式 |\n"
        "| DDU-002 | 详细设计单元 | 共用交互构件 | 正式 |\n\n"
        "## 本文引用\n\n| 引用对象 | 类型 | 所在文档 | 钉住代际 | 钉住日期 |\n"
        "|---|---|---|---|---|\n"
        "| CMP-001 | 组件 | L3-001 | r1 | 2026-01-15 |\n"
        "| CMP-002 | 组件 | L3-002 | r1 | 2026-01-15 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    l5_cross = (
        "# L5-002 表现与交互细节\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L5-002 |\n| 层级 | L5 - 详细设计 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n"
        "| 关联文档 | L3-002、L5-001 |\n\n"
        "## 1. 设计目标\n\n引用同层 DDU 定义交互规则。\n\n"
        "## 2. 表现与交互设计\n\n"
        "<a id=\"rul-001\"></a>\n### RUL-001：状态反馈规则\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **来源**：[CMP-002（客户端界面层）](../L3-architecture/L3-002.md#cmp-002)\n"
        "- **依赖**：[DDU-002（共用交互构件）](./L5-001-struct.md#ddu-002)\n\n"
        "共用交互构件在异步提交期间禁止重复触发。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| RUL-001 | 规则 | 状态反馈规则 | 正式 |\n\n"
        "## 本文引用\n\n| 引用对象 | 类型 | 所在文档 | 钉住代际 | 钉住日期 |\n"
        "|---|---|---|---|---|\n"
        "| CMP-002 | 组件 | L3-002 | r1 | 2026-01-15 |\n"
        "| DDU-002 | 详细设计单元 | L5-001 | r1 | 2026-01-15 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    raw1 = run_docs({
        "L3-architecture/L3-001.md": l3_doc1,
        "L3-architecture/L3-002.md": l3_doc2,
        "L5-detail-design/L5-001-struct.md": l5_multi,
        "L5-detail-design/L5-002-interact.md": l5_cross,
    })
    err1 = [(i["title"], i["description"]) for i in raw1 if i["level"] == "ERROR"]
    warn1 = {i["title"] for i in raw1} & {"缺少必需章节"}
    if err1 or warn1:
        fails.append(("跨两份 L3 文档多 CMP 来源/跨 L5 依赖 DDU/Mermaid 普通类应零 ERROR",
                      (err1, sorted(warn1))))

    # 2. 无 L3 / 无 CMP 场景：DDU 仅以 IF/FR 为来源，及仅写自然语言出处 + 同层依赖，均应零 ERROR
    l0_doc = (
        "# L0-001 愿景\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L0-001 |\n| 层级 | L0 - 战略与愿景 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 1. 愿景\n\n稳定交付。\n\n## 2. 目标\n\n"
        "<a id=\"gol-001\"></a>\n### GOL-001：稳定交付\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n\n稳定交付能力。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| GOL-001 | 业务目标 | 稳定交付 | 正式 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    l2_doc = (
        "# L2-001 核心需求\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L2-001 |\n| 层级 | L2 - 系统/产品需求 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n"
        "| 关联文档 | L0-001 |\n\n"
        "## 1. 功能需求\n\n"
        "<a id=\"fr-001\"></a>\n### FR-001：提交订单\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **优先级**：P0\n"
        "- **来源**：[GOL-001（稳定交付）](../L0-vision/L0-001.md#gol-001)\n\n"
        "系统应当支持提交订单。\n\n"
        "## 2. 非功能需求\n\n无额外非功能需求。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| FR-001 | 功能需求 | 提交订单 | 正式 |\n\n"
        "## 本文引用\n\n| 引用对象 | 类型 | 所在文档 | 钉住代际 | 钉住日期 |\n"
        "|---|---|---|---|---|\n"
        "| GOL-001 | 业务目标 | L0-001 | r1 | 2026-01-15 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    l4_doc = (
        "# L4-001 接口契约\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L4-001 |\n| 层级 | L4 - 逻辑/系统设计 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n"
        "| 关联文档 | L2-001 |\n\n"
        "## 1. 设计概述\n\n接口契约设计。\n\n## 2. 接口定义\n\n"
        "<a id=\"if-001\"></a>\n### IF-001：订单提交契约\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **来源**：[FR-001（提交订单）](../L2-requirements/L2-001.md#fr-001)\n\n"
        "提交订单的边界契约。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| IF-001 | 接口契约 | 订单提交契约 | 正式 |\n\n"
        "## 本文引用\n\n| 引用对象 | 类型 | 所在文档 | 钉住代际 | 钉住日期 |\n"
        "|---|---|---|---|---|\n"
        "| FR-001 | 功能需求 | L2-001 | r1 | 2026-01-15 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    l5_no_l3 = (
        "# L5-001 无 L3 场景下的详细设计\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L5-001 |\n| 层级 | L5 - 详细设计 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n"
        "| 关联文档 | L2-001、L4-001 |\n\n"
        "## 1. 设计目标\n\n未启用 L3 时直接承接 L2/L4 并沉淀通用机制。\n\n"
        "## 2. 内部结构与详细设计单元\n\n"
        "<a id=\"ddu-001\"></a>\n### DDU-001：请求调度单元\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **来源**：\n"
        "  - [IF-001（订单提交契约）](../L4-system-design/L4-001.md#if-001)\n"
        "  - [FR-001（提交订单）](../L2-requirements/L2-001.md#fr-001)\n\n"
        "直接承接契约与需求的调度单元。\n\n"
        "<a id=\"ddu-002\"></a>\n### DDU-002：重试退避机制\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **出处**：既有工程实践沉淀\n"
        "- **依赖**：[DDU-001（请求调度单元）](#ddu-001)\n\n"
        "以体系外工程惯例为出处并依赖同层调度单元。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| DDU-001 | 详细设计单元 | 请求调度单元 | 正式 |\n"
        "| DDU-002 | 详细设计单元 | 重试退避机制 | 正式 |\n\n"
        "## 本文引用\n\n| 引用对象 | 类型 | 所在文档 | 钉住代际 | 钉住日期 |\n"
        "|---|---|---|---|---|\n"
        "| IF-001 | 接口契约 | L4-001 | r1 | 2026-01-15 |\n"
        "| FR-001 | 功能需求 | L2-001 | r1 | 2026-01-15 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    raw2 = run_docs({
        "L0-vision/L0-001.md": l0_doc,
        "L2-requirements/L2-001.md": l2_doc,
        "L4-system-design/L4-001.md": l4_doc,
        "L5-detail-design/L5-001-nol3.md": l5_no_l3,
    })
    err2 = [(i["title"], i["description"]) for i in raw2 if i["level"] == "ERROR"]
    warn2 = {i["title"] for i in raw2} & {"缺少必需章节"}
    if err2 or warn2:
        fails.append(("无 L3 场景（IF/FR 来源 + 仅出处与同层依赖）应零 ERROR",
                      (err2, sorted(warn2))))

    # 3. 负例：DDU 来源悬空（WARNING）、出处含链接 / 来源指向 L6 下层 / 来源自指（ERROR）
    l6_doc = (
        "# L6-001 验证测试\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L6-001 |\n| 层级 | L6 - 验证与确认 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 1. 测试场景\n\n"
        "<a id=\"tc-001\"></a>\n### TC-001：下单并发验证\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n\n验证并发提交。\n\n"
        "## 2. 追溯矩阵\n\n略。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| TC-001 | 测试场景 | 下单并发验证 | 正式 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    l5_neg = (
        "# L5-009 追溯反例\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L5-009 |\n| 层级 | L5 - 详细设计 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 草案 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 1. 设计目标\n\n验证追溯反例。\n\n"
        "## 2. 内部结构\n\n"
        "<a id=\"ddu-001\"></a>\n### DDU-001：悬空来源单元\n\n"
        "- **细项状态**：草案\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **来源**：[CMP-999（不存在组件）](../L3-architecture/L3-001.md#cmp-999)\n\n"
        "来源指向不存在编码。\n\n"
        "<a id=\"ddu-002\"></a>\n### DDU-002：出处含链接单元\n\n"
        "- **细项状态**：草案\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **出处**：[CMP-001（订单管理）](../L3-architecture/L3-001.md#cmp-001)\n\n"
        "出处违规包含链接。\n\n"
        "<a id=\"ddu-003\"></a>\n### DDU-003：来源指向下层单元\n\n"
        "- **细项状态**：草案\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **来源**：[TC-001（下单并发验证）](../L6-verification/L6-001.md#tc-001)\n\n"
        "来源违规指向 L6 下层测试用例。\n\n"
        "<a id=\"ddu-004\"></a>\n### DDU-004：来源自指单元\n\n"
        "- **细项状态**：草案\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **来源**：[DDU-004（来源自指单元）](#ddu-004)\n\n"
        "来源违规指向自身。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| DDU-001 | 详细设计单元 | 悬空来源单元 | 草案 |\n"
        "| DDU-002 | 详细设计单元 | 出处含链接单元 | 草案 |\n"
        "| DDU-003 | 详细设计单元 | 来源指向下层单元 | 草案 |\n"
        "| DDU-004 | 详细设计单元 | 来源自指单元 | 草案 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建 |\n"
    )
    raw3 = run_docs({
        "L3-architecture/L3-001.md": l3_doc1,
        "L6-verification/L6-001.md": l6_doc,
        "L5-detail-design/L5-009-neg.md": l5_neg,
    })
    leveled3 = {(i["level"], i["title"]) for i in raw3}
    for must_lv, must_title in (
        ("WARNING", "引用悬空"),
        ("ERROR", "出处值含链接"),
        ("ERROR", "来源指向下层"),
        ("ERROR", "来源自指"),
    ):
        if (must_lv, must_title) not in leveled3:
            fails.append((f"DDU 追溯反例必报 {must_lv}「{must_title}」",
                          sorted(leveled3)))

    # 3b. 正例：DDU 来源指向横切文档 ADR 与 REF（无层级）应豁免且零 ERROR
    adr_doc = (
        "# ADR-001 状态管理方案决策\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | ADR-001 |\n| 层级 | L3 - 架构决策记录 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 1. 背景\n\n背景。\n\n## 2. 备选方案\n\n方案 A/B。\n\n"
        "## 3. 决策\n\n选 A。\n\n## 4. 理由\n\n理由。\n\n## 5. 后果\n\n后果。\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    ref_doc = (
        "# REF-001 外部规范快照\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | REF-001 |\n| 类别 | 外部参考资料 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 来源信息\n\n- 链接：https://example.com\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    l5_crosscut = (
        "# L5-008 横切来源单元\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L5-008 |\n| 层级 | L5 - 详细设计 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n"
        "| 关联文档 | ADR-001、REF-001 |\n\n"
        "## 1. 设计目标\n\n承接横切文档 ADR 与 REF。\n\n"
        "## 2. 内部结构\n\n"
        "<a id=\"ddu-001\"></a>\n### DDU-001：协议适配单元\n\n"
        "- **细项状态**：正式\n- **修订版本号**：1\n"
        "- **创建日期**：2026-01-15\n- **最后修订日期**：2026-01-15\n"
        "- **来源**：\n"
        "  - [ADR-001（状态管理方案决策）](../L3-architecture/ADR-001.md)\n"
        "  - [REF-001（外部规范快照）](../references/REF-001-snap.md)\n\n"
        "承接架构决策与外部规范的适配单元。\n\n"
        "## 本文档细项编码清单\n\n| 编码 | 类型 | 标题 | 细项状态 |\n|---|---|---|---|\n"
        "| DDU-001 | 详细设计单元 | 协议适配单元 | 正式 |\n\n"
        "## 本文引用\n\n| 引用对象 | 类型 | 所在文档 | 钉住代际 | 钉住日期 |\n"
        "|---|---|---|---|---|\n"
        "| ADR-001 | 架构决策记录 | ADR-001 | r1 | 2026-01-15 |\n"
        "| REF-001 | 外部参考资料 | REF-001 | r1 | 2026-01-15 |\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    raw3b = run_docs({
        "L3-architecture/ADR-001.md": adr_doc,
        "references/REF-001-snap.md": ref_doc,
        "L5-detail-design/L5-008-crosscut.md": l5_crosscut,
    })
    err3b = [(i["title"], i["description"]) for i in raw3b if i["level"] == "ERROR"]
    if err3b:
        fails.append(("DDU 来源指向无层级 ADR/REF 应豁免且零 ERROR", err3b))

    # 4. 传统型 L5（仅含算法与配置，无设计目标小节）：保持兼容，零 ERROR 且不报缺少必需章节
    l5_trad = (
        "# L5-002 传统算法设计\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L5-002 |\n| 层级 | L5 - 详细设计 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 初稿 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 算法设计\n\n核心计算。\n\n## 约束与配置\n\n阈值范围。\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建 |\n"
    )
    raw4 = run_docs({"L5-detail-design/L5-002-trad.md": l5_trad})
    err4 = [(i["title"], i["description"]) for i in raw4 if i["level"] == "ERROR"]
    if err4 or "缺少必需章节" in {i["title"] for i in raw4}:
        fails.append(("传统算法/配置型 L5 应保持兼容且零 ERROR",
                      (err4, sorted({i["title"] for i in raw4}))))

    # 4b. 编码规范形态：仅有范围节 + 组织节，不报缺少必需章节
    l5_cs = (
        "# L5-010 编码规范\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L5-010 |\n| 层级 | L5 - 详细设计 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 初稿 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 1. 规范范围与适用性\n\n适用本固件 C 代码。\n\n"
        "## 2. 代码组织与命名\n\n模块按目录划分。\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建 |\n"
    )
    raw4b = run_docs({"L5-detail-design/L5-010-coding-standards.md": l5_cs})
    if "缺少必需章节" in {i["title"] for i in raw4b}:
        fails.append(("编码规范形态 L5 不应报缺少必需章节",
                      sorted({i["title"] for i in raw4b})))

    # 5. 既无目标/视角也无传统章节的 L5：仍应报缺少必需章节
    l5_bad = (
        "# L5-003 缺章节\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | L5-003 |\n| 层级 | L5 - 详细设计 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 初稿 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 杂项\n\n内容。\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建 |\n"
    )
    iss5 = {i["title"] for i in run_docs({"L5-detail-design/L5-003-bad.md": l5_bad})}
    if "缺少必需章节" not in iss5:
        fails.append(("缺章节的 L5 仍应报缺少必需章节", sorted(iss5)))

    # 6. 正式 REF 文档的 H1 标题不应被 check_draft_finalization 误报为「细项待定稿」且零 ERROR
    ref_doc = (
        "# REF-001 外部规范快照\n\n"
        "| 属性 | 值 |\n|---|---|\n"
        "| 文档编码 | REF-001 |\n| 类别 | 外部参考资料 |\n"
        "| 修订版本号 | 1 |\n| 状态 | 正式 |\n| 作者 | 测试 |\n"
        "| 创建日期 | 2026-01-15 |\n| 最后更新 | 2026-01-15 |\n\n"
        "## 来源信息\n\n- 链接：https://example.com\n\n"
        "## 变更记录\n\n| 修订版本号 | 日期 | 作者 | 变更说明 |\n|---|---|---|---|\n"
        "| 1 | 2026-01-15 | 测试 | 初稿创建并定稿 |\n"
    )
    raw6 = run_docs({"references/REF-001-snap.md": ref_doc})
    err6 = [(i["title"], i["description"]) for i in raw6 if i["level"] == "ERROR"]
    iss6 = [i for i in raw6 if i["title"] == "细项待定稿"]
    if err6 or iss6:
        fails.append(("正式 REF 文档 H1 不应误报细项待定稿且应零 ERROR", (err6, iss6)))

    for name, detail in fails:
        print(f"  FAIL L5/DDU/REF：{name}：{detail}")
    print(f"L5/DDU 与 REF 回归用例{'全部通过' if not fails else '有失败'}")
    return 1 if fails else 0


def run_outside_baseline_cases():
    """有意未入基线：悬空正式 / 成对字段 / 成员不得带字段。"""
    import tempfile
    import yaml

    check_docs = _load_checker()
    titles = {
        "悬空正式", "有意未入字段不完整", "基线成员带未入基线字段",
        "有意未入待复审", "规划项带未入基线原因", "未入基线建议复审日期格式",
    }
    readme = """# 有意未入测试

## 项目元信息

| 字段 | 值 |
|------|----|
| project_name | 有意未入测试 |
| project_code | OUT |
| 产品版本 | v1.0 |
| design-doc版本目标 | {sv}

## 产品基线

| 产品基线 | 日期 | 说明 |
|----------|------|------|
""".replace("{sv}", check_docs.installed_spec_version() or "10.58")

    def fr_block(code, status, extra=""):
        return f"""<a id="{code.lower()}"></a>
### {code}：样例

- **细项状态**：{status}
- **修订版本号**：1
- **创建日期**：2026-01-15
- **最后修订日期**：2026-01-15
{extra}- **优先级**：P1
- **来源**：[OUT-GOL-001（目标）](../L0-vision/L0-001.md#out-gol-001)

系统应当提供样例能力。
"""

    def l2(body):
        return f"""# OUT-L2-001

| 属性 | 值 |
| ---- | -- |
| 文档编码 | OUT-L2-001 |
| 层级 | L2 - 系统需求 |
| 修订版本号 | 1 |
| 状态 | 初稿 |
| 作者 | 测试 |
| 创建日期 | 2026-01-15 |
| 最后更新 | 2026-01-15 |
| design-doc版本 | {check_docs.installed_spec_version() or "10.58"} |

## 需求定义

{body}
"""

    fails = []

    def run_root(files, items):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "L2-requirements").mkdir()
            (root / "baselines").mkdir()
            (root / "README.md").write_text(readme, encoding="utf-8")
            for rel, text in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
            (root / "baselines" / "v1.0.yaml").write_text(
                yaml.safe_dump({
                    "product_version": "v1.0",
                    "baseline_revision": "v1.0.0",
                    "created": "2026-01-15",
                    "updated": "2026-01-15",
                    "prev": None,
                    "patch_log": [{"baseline_revision": "v1.0.0",
                                   "date": "2026-01-15", "note": "t"}],
                    "added": [], "removed": [], "changed": [],
                    "items": items,
                    "design_doc_version": check_docs.installed_spec_version() or "10.58",
                }, allow_unicode=True, sort_keys=False),
                encoding="utf-8")
            checker = check_docs.DesignDocChecker(str(root))
            with contextlib.redirect_stdout(io.StringIO()):
                issues = checker.run_checks()
            return {i["title"] for i in issues if i["title"] in titles}

    # 1. 悬空正式
    got = run_root(
        {"L2-requirements/OUT-L2-001.md": l2(fr_block("OUT-FR-001", "正式"))},
        [])
    if "悬空正式" not in got:
        fails.append(("悬空正式应 WARNING", sorted(got)))

    # 2. 有意未入齐全 → 无悬空
    ok_extra = (
        "- **未入基线原因**：本版工期不足，暂不实现\n"
        "- **建议复审日期**：2099-12-31\n"
    )
    got = run_root(
        {"L2-requirements/OUT-L2-001.md": l2(fr_block("OUT-FR-001", "正式", ok_extra))},
        [])
    if got & {"悬空正式", "有意未入字段不完整"}:
        fails.append(("有意未入齐全不应悬空", sorted(got)))

    # 3. 缺复审日
    got = run_root(
        {"L2-requirements/OUT-L2-001.md": l2(fr_block(
            "OUT-FR-001", "正式", "- **未入基线原因**：暂缓\n"))},
        [])
    if "有意未入字段不完整" not in got:
        fails.append(("缺复审日应不完整", sorted(got)))

    # 4. 已在 items 仍写字段 → 成员带字段 + 基线含非成员；不得假报 revision 落后
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "L2-requirements").mkdir()
        (root / "baselines").mkdir()
        (root / "README.md").write_text(readme, encoding="utf-8")
        (root / "L2-requirements" / "OUT-L2-001.md").write_text(
            l2(fr_block("OUT-FR-001", "正式", ok_extra)), encoding="utf-8")
        (root / "baselines" / "v1.0.yaml").write_text(
            yaml.safe_dump({
                "product_version": "v1.0",
                "baseline_revision": "v1.0.0",
                "created": "2026-01-15",
                "updated": "2026-01-15",
                "prev": None,
                "patch_log": [{"baseline_revision": "v1.0.0",
                               "date": "2026-01-15", "note": "t"}],
                "added": [], "removed": [], "changed": [],
                "items": [{"code": "OUT-FR-001", "type": "FR", "title": "样例",
                           "revision": 1, "doc": "OUT-L2-001"}],
                "design_doc_version": check_docs.installed_spec_version() or "10.58",
            }, allow_unicode=True, sort_keys=False),
            encoding="utf-8")
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            issues = checker.run_checks()
        titles4 = {i["title"] for i in issues}
        if "基线成员带未入基线字段" not in titles4:
            fails.append(("成员带字段应 WARNING", sorted(titles4 & titles)))
        if "基线含非成员" not in titles4:
            fails.append(("有意未入仍在 items 应 ERROR 基线含非成员",
                          sorted(t for t in titles4 if "基线" in t or "未入" in t)))
        if "产品基线 revision 落后" in titles4:
            fails.append(("有意未入在 items 不得假报 revision 落后",
                          [i["description"] for i in issues
                           if i["title"] == "产品基线 revision 落后"]))

    # 5. 仅建议复审日期 → 不完整（非悬空）
    got = run_root(
        {"L2-requirements/OUT-L2-001.md": l2(fr_block(
            "OUT-FR-001", "正式", "- **建议复审日期**：2099-12-31\n"))},
        [])
    if "有意未入字段不完整" not in got:
        fails.append(("仅复审日应不完整", sorted(got)))
    if "悬空正式" in got:
        fails.append(("仅复审日不应再报悬空正式", sorted(got)))

    # 6. collect_formal_items / bump 不得吞入有意未入
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "L2-requirements").mkdir()
        (root / "baselines").mkdir()
        (root / "README.md").write_text(readme, encoding="utf-8")
        body = (
            fr_block("OUT-FR-001", "正式")
            + "\n"
            + fr_block("OUT-FR-002", "正式", ok_extra)
        )
        (root / "L2-requirements" / "OUT-L2-001.md").write_text(
            l2(body), encoding="utf-8")
        (root / "baselines" / "v1.0.yaml").write_text(
            yaml.safe_dump({
                "product_version": "v1.0",
                "baseline_revision": "v1.0.0",
                "created": "2026-01-15",
                "updated": "2026-01-15",
                "prev": None,
                "patch_log": [{"baseline_revision": "v1.0.0",
                               "date": "2026-01-15", "note": "t"}],
                "added": [], "removed": [], "changed": [],
                "items": [],
                "design_doc_version": check_docs.installed_spec_version() or "10.58",
            }, allow_unicode=True, sort_keys=False),
            encoding="utf-8")
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        from baseline_ops import collect_formal_items
        codes = {r["code"] for r in collect_formal_items(checker.docs)}
        if "OUT-FR-002" in codes:
            fails.append(("有意未入不得进 collect_formal_items", sorted(codes)))
        if "OUT-FR-001" not in codes:
            fails.append(("悬空正式仍应可被收集待纳入", sorted(codes)))

    # 7. 非法复审日不得当作有意未入排除；应报日期格式 ERROR
    bad_date = (
        "- **未入基线原因**：工期不足\n"
        "- **建议复审日期**：明年再说\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "L2-requirements").mkdir()
        (root / "baselines").mkdir()
        (root / "README.md").write_text(readme, encoding="utf-8")
        (root / "L2-requirements" / "OUT-L2-001.md").write_text(
            l2(fr_block("OUT-FR-001", "正式", bad_date)), encoding="utf-8")
        (root / "baselines" / "v1.0.yaml").write_text(
            yaml.safe_dump({
                "product_version": "v1.0",
                "baseline_revision": "v1.0.0",
                "created": "2026-01-15",
                "updated": "2026-01-15",
                "prev": None,
                "patch_log": [{"baseline_revision": "v1.0.0",
                               "date": "2026-01-15", "note": "t"}],
                "added": [], "removed": [], "changed": [],
                "items": [],
                "design_doc_version": check_docs.installed_spec_version() or "10.58",
            }, allow_unicode=True, sort_keys=False),
            encoding="utf-8")
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            issues = checker.run_checks()
        titles7 = {i["title"] for i in issues}
        if "未入基线建议复审日期格式" not in titles7:
            fails.append(("非法日期应 ERROR 格式", sorted(titles7 & titles)))
        from baseline_ops import collect_formal_items
        codes = {r["code"] for r in collect_formal_items(checker.docs)}
        if "OUT-FR-001" not in codes:
            fails.append(("非法日期不得排除出基线候选", sorted(codes)))

    # 8. 合法但已过期 → 仍有意未入（排除）；INFO 待复审；不改基线
    expired = (
        "- **未入基线原因**：本版不做\n"
        "- **建议复审日期**：2020-01-01\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "L2-requirements").mkdir()
        (root / "baselines").mkdir()
        (root / "README.md").write_text(readme, encoding="utf-8")
        (root / "L2-requirements" / "OUT-L2-001.md").write_text(
            l2(fr_block("OUT-FR-001", "正式", expired)), encoding="utf-8")
        (root / "baselines" / "v1.0.yaml").write_text(
            yaml.safe_dump({
                "product_version": "v1.0",
                "baseline_revision": "v1.0.0",
                "created": "2026-01-15",
                "updated": "2026-01-15",
                "prev": None,
                "patch_log": [{"baseline_revision": "v1.0.0",
                               "date": "2026-01-15", "note": "t"}],
                "added": [], "removed": [], "changed": [],
                "items": [],
                "design_doc_version": check_docs.installed_spec_version() or "10.58",
            }, allow_unicode=True, sort_keys=False),
            encoding="utf-8")
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            issues = checker.run_checks()
        titles8 = {i["title"] for i in issues}
        if "有意未入待复审" not in titles8:
            fails.append(("过期应 INFO 待复审", sorted(titles8 & titles)))
        if titles8 & {"悬空正式", "有意未入字段不完整", "未入基线建议复审日期格式"}:
            fails.append(("过期合法对不应再报悬空/不完整/格式",
                          sorted(titles8 & titles)))
        from baseline_ops import collect_formal_items
        codes = {r["code"] for r in collect_formal_items(checker.docs)}
        if "OUT-FR-001" in codes:
            fails.append(("过期有意未入仍须排除出候选", sorted(codes)))
        data = yaml.safe_load((root / "baselines" / "v1.0.yaml").read_text(
            encoding="utf-8"))
        if data.get("items"):
            fails.append(("过期复审不得自动改写基线 items", data.get("items")))

    # 9. 取消留置字段后重新进入基线候选（可逆）
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "L2-requirements").mkdir()
        (root / "baselines").mkdir()
        (root / "README.md").write_text(readme, encoding="utf-8")
        (root / "baselines" / "v1.0.yaml").write_text(
            yaml.safe_dump({
                "product_version": "v1.0",
                "baseline_revision": "v1.0.0",
                "created": "2026-01-15",
                "updated": "2026-01-15",
                "prev": None,
                "patch_log": [{"baseline_revision": "v1.0.0",
                               "date": "2026-01-15", "note": "t"}],
                "added": [], "removed": [], "changed": [],
                "items": [],
                "design_doc_version": check_docs.installed_spec_version() or "10.58",
            }, allow_unicode=True, sort_keys=False),
            encoding="utf-8")
        path = root / "L2-requirements" / "OUT-L2-001.md"
        path.write_text(l2(fr_block("OUT-FR-001", "正式", ok_extra)),
                        encoding="utf-8")
        checker = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker.run_checks()
        from baseline_ops import collect_formal_items
        if "OUT-FR-001" in {r["code"] for r in collect_formal_items(checker.docs)}:
            fails.append(("取消前应排除", "still in collect"))
        path.write_text(l2(fr_block("OUT-FR-001", "正式")), encoding="utf-8")
        checker2 = check_docs.DesignDocChecker(str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            checker2.run_checks()
        codes2 = {r["code"] for r in collect_formal_items(checker2.docs)}
        if "OUT-FR-001" not in codes2:
            fails.append(("取消留置后应重新进入基线候选", sorted(codes2)))

    for name, detail in fails:
        print(f"  FAIL 有意未入：{name}：{detail}")
    print(f"有意未入基线回归用例{'全部通过' if not fails else '有失败'}")
    return 1 if fails else 0


def main():
    require_test_deps()
    verbose = "-v" in sys.argv or "--verbose" in sys.argv
    proc = subprocess.run(
        [sys.executable, str(CHECKER), "-p", str(FIXTURES)],
        capture_output=True, text=True, timeout=600)
    got = parse(proc.stdout + "\n" + proc.stderr)

    on_disk = {p.stem for p in FIXTURES.glob("*.md")}
    orphan = sorted(on_disk - set(EXPECT))      # 新增夹具未登记期望
    stale = sorted(set(EXPECT) - on_disk)       # 期望表里的夹具已不存在

    fails = []
    for stem in sorted(EXPECT):
        want, have = EXPECT[stem], got.get(stem, set())
        missing, unexpected = want - have, have - want
        if missing or unexpected:
            fails.append((stem, missing, unexpected))
        if verbose:
            mark = "FAIL" if (missing or unexpected) else "ok  "
            print(f"  [{mark}] {stem}")
            if missing:
                print(f"           漏报：{'、'.join(sorted(missing))}")
            if unexpected:
                print(f"           误报：{'、'.join(sorted(unexpected))}")

    total = len(EXPECT)
    print(f"\n夹具 {total} 条，通过 {total - len(fails)} 条")
    if not verbose:
        for stem, missing, unexpected in fails:
            print(f"  FAIL {stem}")
            if missing:
                print(f"       漏报：{'、'.join(sorted(missing))}")
            if unexpected:
                print(f"       误报：{'、'.join(sorted(unexpected))}")
    for stem in orphan:
        print(f"  FAIL {stem}：夹具存在但未在 EXPECT 登记期望")
    for stem in stale:
        print(f"  FAIL {stem}：EXPECT 登记的夹具已不在 fixtures/")
    rc = 1 if (fails or orphan or stale) else 0
    rc |= run_glossary_fixtures(verbose)
    rc |= run_skill_link_fixtures(verbose)
    rc |= run_baseline_bump_cases()
    rc |= run_single_scope_and_extension_cases()
    rc |= run_cross_scope_glossary_cases()
    rc |= run_pin_scope_and_history_cases()
    rc |= run_dep_graph_cases()
    rc |= run_template_body_hygiene_cases()
    rc |= run_version_flow_cases()
    rc |= run_spec_version_cases()
    rc |= run_outside_baseline_cases()
    rc |= run_agents_block_cases()
    rc |= run_dec_layer_cases()
    rc |= run_trace_coverage_cases()
    rc |= run_l5_ddu_and_ref_cases()
    rc |= run_design_assets_scan_cases()
    rc |= run_skill_update_cases()
    rc |= run_check_templates_smoke()
    return 1 if rc else 0


if __name__ == "__main__":
    sys.exit(main())
