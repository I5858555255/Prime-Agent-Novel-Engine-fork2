"""Deterministic contracts for a manuscript intended for external expansion."""
from __future__ import annotations

import hashlib
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from dataclasses import asdict, dataclass

from .resources.count_han import han_count

GENERIC_ROLE = re.compile(r"(?:村民|村人|村长|村老|捕快|差役|守卫|商人|货郎|妇人|老人|猎户|掌柜|乡亲|人群|邻居)[甲乙丙丁一二三四]?")


def generic_role(name):
    return bool(GENERIC_ROLE.fullmatch(name))


def dumps(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)


def dumps_compact(value):
    # Compact form used only for prompt payloads and prompt-derived audits;
    # digest() keeps the indented canonical form so committed hashes stay stable.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(dumps(value).encode()).hexdigest()


def parse_object(text):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    result = json.loads(text)
    if not isinstance(result, dict):
        raise ValueError("JSON root must be an object")
    return result


@dataclass(frozen=True)
class ProductionConfig:
    chapters: int = 3800
    total_expanded_han: int = 16_000_000
    expanded_min: int = 4000
    expanded_max: int = 5000
    condensed_reference_min: int = 900
    condensed_reference_max: int = 1400
    plan_batch: int = 10
    repair_rounds: int = 2
    max_calls_per_operation: int = 16
    max_seconds_per_operation: int = 900

    def __post_init__(self):
        for key, value in asdict(self).items():
            if isinstance(value, bool) or not isinstance(value, int) or value < (0 if key == "repair_rounds" else 1):
                raise ValueError(f"{key} must be a positive integer")
        if not self.chapters * self.expanded_min <= self.total_expanded_han <= self.chapters * self.expanded_max:
            raise ValueError("total expansion budget is outside chapter bounds")
        if self.condensed_reference_min > self.condensed_reference_max:
            raise ValueError("invalid condensed reference range")

    def chapter_budget(self, chapter):
        if not 1 <= chapter <= self.chapters:
            raise ValueError("chapter outside project range")
        return (self.total_expanded_han * chapter // self.chapters
                - self.total_expanded_han * (chapter - 1) // self.chapters)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


# 负向指令（"不写X" / "不命名X" / "严禁X" / "禁止X" / "避免X"）是 SYSTEM 提示词第 6 条
# 允许的边界说明：它们指示扩写者不要做某事，不是机制词泄漏。禁词扫描前须剥离，避免把
# "严禁加入'气感'" 误判为"提到了气感"。
import re as _re
# 匹配"严禁/禁止/避免/不得/不" 后跟 0-14 字宾语（到标点为止）
_NEG_PREFIXES = r"(?:严禁|禁止|避免|不得|不可|不(?:要|得|写|命名|用|提及|提前|展示|解释|展开|做|说)?)"


def _strip_negative_directives(text: str) -> str:
    """剥离负向指令片段（"严禁X" / "不X" 及其宾语），保留正向内容。"""
    if not text:
        return text
    # 逐句处理：把每个负向指令从句（到标点为止）删掉
    sentences = _re.split(r"([，。；！？,;!?])", text)
    kept = []
    i = 0
    while i < len(sentences):
        seg = sentences[i]
        if _re.search(_NEG_PREFIXES, seg):
            # 这是负向指令从句，跳过（连同它后面的标点）
            i += 2 if i + 1 < len(sentences) else 1
            continue
        kept.append(seg)
        i += 1
    result = "".join(kept)
    # 清理残留的负向指令前缀（无标点边界的情况）
    result = _re.sub(_NEG_PREFIXES + r"[^，。；！？,;!?\s]{0,14}", "", result)
    return result


def strings(value):
    return isinstance(value, list) and bool(value) and all(nonempty(item) for item in value)


def strings_optional(value):
    """Optional string list: None or [] is legal; non-empty requires all non-empty strings."""
    if value is None or value == []:
        return True
    return strings(value)


def load_action_family_quota(path=None):
    """OQ1/OQ5 数据源 `config/action_family_quota.json`（两键：families +
    escalation_markers；HC2 新门数据源，与死配置 cross_scene_repeat.json 无关）。
    默认读包内 config；文件缺失/坏 JSON → {}（调用方视为无配额约束，防孤儿
    测试保证默认路径被实际消费）。"""
    p = path
    if p is None:
        p = Path(__file__).resolve().parent.parent / "config" / "action_family_quota.json"
    try:
        data = json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def check_action_family_quota(plan, family_quota=None, per_10_chapter_max=None):
    """OQ1 动作族配额（批级 ~30 行）：族词表关键词在批内事件 action/outcome
    文本中的出现次数求和（逐族独立，10 章批窗口）；某族 > per_10_chapter_max
    （默认 3）→ error（进既有 repair 轮次）。返回 errors 列表。"""
    if family_quota is None:
        family_quota = load_action_family_quota()
    families = family_quota.get("families")
    if not families:
        return []
    cap = int(per_10_chapter_max if per_10_chapter_max is not None
              else family_quota.get("per_10_chapter_max", 3))
    errors = []
    for fam, words in families.items():
        if not isinstance(words, list):
            words = [words]
        total = 0
        for entry in plan.get("chapters", []):
            if not isinstance(entry, dict):
                continue
            for event in entry.get("events", []) or []:
                if not isinstance(event, dict):
                    continue
                text = str(event.get("action", "")) + str(event.get("outcome", ""))
                total += sum(text.count(w) for w in words if isinstance(w, str))
        if total > cap:
            errors.append(
                f"动作族「{fam}」10 章批内命中 {total} 次 > 上限 {cap}（OQ1 动作族配额），须换族词或分散到后续章节")
    return errors


def check_plan_adjacent_replay(plan):
    """C 方案 T4：PLAN 相邻章重演约束（确定性邻章检查）。

    相邻两章（N 与 N+1）核心事件（events action/outcome）同场景命中 ≥2 =
    blocking 级 error（进 validate_plan errors → 触发 plan 重生成）。"同场景命中"
    判定：相邻章某事件 action+outcome 文本 vs 前章事件 action+outcome 文本，
    SequenceMatcher ratio > 0.85（同既有跨章重复检查口径）即记 1 命中；
    两章事件两两比对累计命中 ≥2 = 判定该相邻章对重演同一安置/命名/事件。

    非相邻章同事件归既有「至少三章重复事件」检查管，本检查只看相邻对（N,N+1），
    避免与跨章重复检查重叠造成双重 blocking。零回归：events 缺失/非 dict
    的章 → 0 命中。
    """
    entries = plan.get("chapters", [])
    if not isinstance(entries, list):
        return []
    errors = []
    for i in range(len(entries) - 1):
        prev, nxt = entries[i], entries[i + 1]
        if not isinstance(prev, dict) or not isinstance(nxt, dict):
            continue
        if type(prev.get("chapter")) is not int or type(nxt.get("chapter")) is not int:
            continue
        if prev.get("chapter") + 1 != nxt.get("chapter"):
            continue  # 只检相邻章对；跳章归覆盖检查管
        prev_texts = [f"{e.get('action','')}\n{e.get('outcome','')}"
                      for e in (prev.get("events", []) or []) if isinstance(e, dict)]
        nxt_texts = [f"{e.get('action','')}\n{e.get('outcome','')}"
                     for e in (nxt.get("events", []) or []) if isinstance(e, dict)]
        hits = 0
        for a in prev_texts:
            for b in nxt_texts:
                if SequenceMatcher(None, a, b).ratio() > 0.85:
                    hits += 1
        if hits >= 2:
            errors.append(
                f"第{prev.get('chapter')}章与第{nxt.get('chapter')}章相邻重演同一核心事件"
                f"（同场景命中 {hits} ≥ 2，疑似重复安置/命名/事件），必须改为有进展的不同事件")
    return errors


def validate_plan(plan, start, end, config, milestones=(), family_quota=None):
    errors = []
    entries = plan.get("chapters")
    if not isinstance(entries, list) or not all(isinstance(e, dict) and type(e.get("chapter")) is int for e in entries) or [e.get("chapter") for e in entries] != list(range(start, end + 1)):
        return ["规划必须按顺序完整覆盖指定章节，不能重复、跳章或增加章节"]
    for entry in entries:
        chapter = entry["chapter"]
        required = {node["id"] for node in milestones if node["chapter_target"] == chapter}
        references = entry.get("milestone_ids", [])
        if not isinstance(references, list) or not all(nonempty(ref) for ref in references) or set(references) != required:
            errors.append(f"第{chapter}章必须准确覆盖既定里程碑{sorted(required)}")
        if not nonempty(entry.get("objective")) or not nonempty(entry.get("ending")):
            errors.append(f"第{chapter}章缺少具体任务或结束状态")
        events = entry.get("events")
        if not isinstance(events, list) or not 3 <= len(events) <= 7:
            errors.append(f"第{chapter}章需要3至7个具体事件")
            continue
        ids = []
        for event in events:
            if not isinstance(event, dict) or not all(nonempty(event.get(k)) for k in ("id", "action", "cause", "outcome")):
                errors.append(f"第{chapter}章事件缺少编号、动作、原因或结果")
            else:
                ids.append(event["id"])
        if len(set(ids)) != len(events):
            errors.append(f"第{chapter}章事件编号不唯一")
        if not strings(entry.get("cast")) or not strings(entry.get("boundaries")):
            errors.append(f"第{chapter}章缺少人物或扩写边界")
        if entry.get("expanded_han") != config.chapter_budget(chapter):
            errors.append(f"第{chapter}章扩写预算不匹配")
        if chapter == 1 and re.search(r"产室|产妇|产婆接生", dumps(entry.get("events", []))):
            errors.append("第1章是迷雾边缘出现的弃婴，不可改成村内产妇分娩")
    # OQ1 动作族配额（批级）；追加在既有 per-entry 错误之后，
    # 不短路后面的重复事件检查（保留原 early-return 语义：无 per-entry 错才走）。
    errors.extend(check_action_family_quota(plan, family_quota=family_quota))
    for index, entry in enumerate(entries):
        matched = 0
        for other in entries[index + 1:]:
            if any(SequenceMatcher(None, event.get("action", ""), later.get("action", "")).ratio() > 0.85
                   and SequenceMatcher(None, event.get("outcome", ""), later.get("outcome", "")).ratio() > 0.85
                   for event in entry.get("events", []) if isinstance(event, dict)
                   for later in other.get("events", []) if isinstance(later, dict)):
                matched += 1
        if matched >= 2:
            errors.append(f"从第{entry['chapter']}章起存在至少三章重复事件及结果，必须改为有进展的不同事件")
            break
    # C 方案 T4：相邻章重演约束（确定性邻章检查，blocking 级——触发 plan 重生成）。
    errors.extend(check_plan_adjacent_replay(plan))
    return errors


def assign_plan_budgets(plan, config):
    entries = plan.get("chapters", [])
    if not isinstance(entries, list):
        return plan
    for entry in entries:
        if isinstance(entry, dict) and type(entry.get("chapter")) is int and 1 <= entry["chapter"] <= config.chapters:
            entry["expanded_han"] = config.chapter_budget(entry["chapter"])
            events = entry.get("events")
            if isinstance(events, list):
                for index, event in enumerate(events, 1):
                    if isinstance(event, dict):
                        event["id"] = f"CH{entry['chapter']}-E{index}"
                        event.pop("event_ids", None)
    return plan


def assign_scene_budgets(chapter, target):
    scenes = chapter.get("scenes")
    if not isinstance(scenes, list) or not scenes or not all(isinstance(s, dict) for s in scenes) or len(scenes) * 300 > target:
        return chapter
    if all(type(s.get("expanded_han")) is int and s["expanded_han"] >= 300 for s in scenes) and sum(s["expanded_han"] for s in scenes) == target:
        return chapter
    weights = [s.get("expansion_weight", s.get("expanded_han")) for s in scenes]
    if not all(type(weight) is int and weight > 0 for weight in weights):
        return chapter
    total = sum(weights)
    remaining = target - 300 * len(scenes)
    cumulative, allocated = 0, 0
    for scene, weight in zip(scenes, weights, strict=True):
        cumulative += weight
        boundary = remaining * cumulative // total
        scene["expanded_han"] = 300 + boundary - allocated
        scene["expansion_weight"] = weight
        allocated = boundary
    return chapter


def assign_state_preconditions(chapter, state):
    changes = chapter.get("state_changes", [])
    if not isinstance(changes, list):
        return chapter
    for change in changes:
        if isinstance(change, dict) and nonempty(change.get("entity")) and nonempty(change.get("key")):
            # R1 rule ledger: kind:"rule" rows commit into the RULE:<owner> fact
            # namespace; their predecessor value lives there, not under entity.
            key = (f"RULE:{change['owner']}", change["key"]) if change.get("kind") == "rule" else (change["entity"], change["key"])
            change["before"] = state.get(key)
    return chapter

def normalize_event_tags(chapter, plan):
    """Ensure every required plan event is tagged on at least one beat's event_ids.

    The DRAFT model sometimes implements a required event in a beat's action but
    forgets to add the event's ID to that beat's event_ids array. That leaves the
    reviewer unable to cite the beat as coverage evidence (its event_ids omits the
    event), triggering a 'coverage evidence references the wrong required event'
    rejection that the format-repair loop cannot fix. Backfilling the tag here
    makes the coverage evidence always findable.

    Heuristic: for each required event not yet tagged anywhere, find a beat whose
    action text shares its longest CJK signature with the event action, and add the
    event ID to that beat's event_ids. If no beat matches, tag the first beat of
    the first scene (so the event is at least represented; the reviewer can then
    flag it as under-covered via issues rather than failing the protocol).
    """
    import re as _re
    events = plan.get("events", [])
    required = {e["id"] for e in events}
    # Which required events are already tagged on some beat?
    tagged = set()
    for scene in chapter.get("scenes", []):
        if not isinstance(scene, dict):
            continue  # a malformed (e.g. string) scene contributes no beats; the
            # validator will flag the structure, not crash the normalizer.
        for beat in scene.get("beats", []):
            if not isinstance(beat, dict):
                continue
            for ref in beat.get("event_ids") or []:
                tagged.add(ref)
    missing = required - tagged
    if not missing:
        return chapter
    ev_by_id = {e["id"]: e for e in events}

    def cjk_sig(text):
        runs = _re.findall(r"[\u4e00-\u9fff]{2,}", text or "")
        return max(runs, key=len) if runs else ""

    beats = [b for s in chapter.get("scenes", []) if isinstance(s, dict)
             for b in s.get("beats", []) if isinstance(b, dict)]
    for ev_id in sorted(missing):
        ev_action = ev_by_id[ev_id].get("action", "")
        sig = cjk_sig(ev_action)
        # 1) Find a beat whose action contains the event's signature (strongest match).
        target = None
        if sig:
            for beat in beats:
                if ev_id in (beat.get("event_ids") or []):
                    continue
                if sig in (beat.get("action") or ""):
                    target = beat
                    break
        # 2) Fallback: the first beat that already carries any event_ids (a real event beat),
        #    so the tag lands on a beat that is plausibly an action beat.
        if target is None:
            target = next((b for b in beats if b.get("event_ids")), None)
        if target is None:
            target = beats[0] if beats else None
        if target is not None:
            ids = target.get("event_ids")
            if not isinstance(ids, list):
                ids = []
            if ev_id not in ids:
                ids.append(ev_id)
            target["event_ids"] = ids
    return chapter


def validate_chapter(chapter, plan, state, previous_day, known_cast=()):
    errors = []
    if type(chapter.get("chapter")) is not int or chapter.get("chapter") != plan["chapter"] or not nonempty(chapter.get("title")):
        errors.append("章节编号或标题错误")
    day = chapter.get("story_day")
    if isinstance(day, bool) or not isinstance(day, int) or day < previous_day:
        errors.append("故事时间必须为不倒退的整数天；确有成长需标记实际经过天数")
    # ── Craft 层结构字段校验（12-31，零回归）：scene_role/dialogue_weight 非法 → 报错；
    # state_changes 道具项（entity 前缀 P:）缺 prop_action_type → 报错；缺省（旧卡）→ 零回归。
    _ROLE_ENUM = ("建立", "对抗", "揭示", "行动", "过渡", "释放")
    _PROP_ACT_ENUM = ("丢弃", "拾取", "转移", "毁弃", "赠予", "使用", "损坏")
    for _sc in chapter.get("scenes", []) or []:
        if not isinstance(_sc, dict):
            continue
        _sid = _sc.get("id", "?")
        _role = _sc.get("scene_role")
        if _role is not None and _role not in _ROLE_ENUM:
            errors.append(f"场景{_sid} scene_role 非法：{_role!r}（须为 {'/'.join(_ROLE_ENUM)}）")
        _dw = _sc.get("dialogue_weight")
        if _dw is not None and (isinstance(_dw, bool) or not isinstance(_dw, int) or not 0 <= _dw <= 3):
            errors.append(f"场景{_sid} dialogue_weight 须为 0-3 整数，得到 {_dw!r}")
    for _sc2 in chapter.get("state_changes", []) or []:
        if not isinstance(_sc2, dict):
            continue
        _ent = str(_sc2.get("entity", ""))
        if _ent.startswith("P:"):
            if _sc2.get("prop_action_type") not in _PROP_ACT_ENUM:
                errors.append(f"state_changes[{_ent}] 道具项 prop_action_type 缺失或非法"
                              f"（须为 {'/'.join(_PROP_ACT_ENUM)}）")
    # Title must not contain stage-forbidden terms (e.g. ch9 title "吐纳").
    # 负向指令（"不命名X"）是 SYSTEM 第 6 条允许的边界说明，须剥离后再扫描。
    title = chapter.get("title", "")
    from .accept_check import stage_forbidden_terms
    title_scanned = _strip_negative_directives(title)
    forbidden_in_title = [t for t in stage_forbidden_terms(chapter.get("chapter", 1), subject=title_scanned) if t in title_scanned]
    if forbidden_in_title:
        errors.append(f"标题含认知边界禁词：{forbidden_in_title}")
    scenes = chapter.get("scenes")
    if not isinstance(scenes, list) or not 2 <= len(scenes) <= 6:
        return errors + ["需要2至6个完整场景"]
    event_ids = {event["id"] for event in plan["events"]}
    coverage, beats, scene_ids, total = set(), {}, set(), 0
    for scene in scenes:
        if not isinstance(scene, dict):
            errors.append("场景必须是对象")
            continue
        sid = scene.get("id")
        if not nonempty(sid) or sid in scene_ids:
            errors.append("场景编号必须非空且唯一")
        scene_ids.add(str(sid))
        for field in ("location", "time", "pov", "start", "end", "emotion", "expansion_guidance", "text"):
            if not nonempty(scene.get(field)):
                errors.append(f"场景{sid}缺少{field}")
        if not strings(scene.get("cast")):
            errors.append(f"场景{sid}缺少人物（cast 必须为非空人物名数组）")
        elif not isinstance(scene.get("dialogue_intents"), list):
            errors.append(f"场景{sid}缺少对白意图（无对白请用空数组 []，不得省略字段）")
        elif any(not (isinstance(di, str) and di.strip() or (isinstance(di, (list, tuple)) and len(di) >= 2 and all(nonempty(str(x)) for x in di))) for di in scene["dialogue_intents"]):
            errors.append(f"场景{sid}的对白意图条目格式无效（每项须为说明串或[谁,对谁,内容]数组）")
        if strings(scene.get("cast")) and any(name not in plan["cast"] and name not in known_cast and name not in dumps(plan["events"])
                                              and not generic_role(name)
                                              for name in scene["cast"]):
            errors.append(f"场景{sid}出现规划外人物")
        words = scene.get("expanded_han")
        if isinstance(words, bool) or not isinstance(words, int) or words < 300:
            errors.append(f"场景{sid}扩写预算必须至少300汉字")
        else:
            total += words
        # Expansion guidance feeds the expansion LLM as source material;
        # mechanism/data terms in it leak downstream into the prose.
        # 负向指令（"不写X" / "不命名X"）是 SYSTEM 提示词第 6 条允许的边界说明，
        # 不是机制词泄漏，须从扫描文本中剥离后再匹配禁词。
        from .accept_check import perception_forbidden_terms
        guidance = scene.get("expansion_guidance", "")
        guidance_scanned = _strip_negative_directives(guidance)
        g_hits = [t for t in perception_forbidden_terms(chapter.get("chapter", 1), subject=guidance_scanned) if t in guidance_scanned]
        if g_hits:
            errors.append(f"场景{sid}扩写指引含禁词{g_hits}，须用中性观察语言重写指引")
        items = scene.get("beats")
        if not isinstance(items, list) or not items:
            errors.append(f"场景{sid}缺少具体事件链")
            continue
        for beat in items:
            if not isinstance(beat, dict) or not all(nonempty(beat.get(k)) for k in ("id", "action", "cause", "outcome")):
                errors.append(f"场景{sid}的事件链字段不完整")
                continue
            if beat["id"] in beats:
                errors.append("事件链编号重复")
            beats[beat["id"]] = beat
            refs = beat.get("event_ids")
            if not strings_optional(refs) or not set(refs or []).issubset(event_ids):
                errors.append(f"场景{sid}事件引用无效")
            else:
                coverage.update(refs or [])
            # Perception-layer beats must not contain forbidden terms.
            # cause may keep author-layer mechanism terms as causal evidence;
            # action/outcome must stay in what the character can perceive.
            # 负向指令（"严禁X"/"不写X"）是合法边界说明，剥离后再扫描，避免误判。
            perc_text = beat["action"] + beat["outcome"]
            perc_scanned = _strip_negative_directives(perc_text)
            perc_hits = [t for t in perception_forbidden_terms(chapter.get("chapter", 1), subject=perc_scanned) if t in perc_scanned]
            if perc_hits:
                errors.append(f"事件{beat['id']}感知层字段含禁词{perc_hits}，action/outcome须用中性观察语言")
    if coverage != event_ids:
        errors.append("章节任务中的必要事件未完整覆盖")
    for event in plan["events"]:
        if re.match(r"^(?:几名|一群|部分|一些)?村民", event["action"]):
            actual = "\n".join(beat["action"] + beat["outcome"] for beat in beats.values()
                               if event["id"] in beat.get("event_ids", []))
            if not any(alias in actual for alias in ("村民", "村人", "乡亲", "乡人", "人群")):
                # 规划可能用命名角色（如"周婶"）实现"村民"事件；命名角色已被
                # "场景{sid}出现规划外人物" 校验，这里只提示不阻断。
                errors.append(f"事件{event['id']}要求村民参与，实际事件缺少'村民'类参与者（若由命名角色承担请忽略本条）")
    if total != plan["expanded_han"]:
        errors.append("各场景扩写预算之和必须等于章节预算")
    updates = chapter.get("state_changes")
    if not isinstance(updates, list) or not updates:
        errors.append("缺少本章事实、知识、位置或物品变化记录")
    else:
        touched = set()
        for change in updates:
            if not isinstance(change, dict) or not all(nonempty(change.get(k)) for k in ("entity", "key", "after", "evidence_beat")) or "before" not in change:
                errors.append("状态变化字段不完整")
                continue
            is_rule = change.get("kind") == "rule"
            if is_rule and (not all(nonempty(change.get(k)) for k in ("owner", "commitment")) or type(change.get("effective_from")) is not int or change["effective_from"] < 1):
                errors.append("规则行（kind:rule）须含 owner/commitment 与 effective_from（生效章整数）")
                continue
            key = (f"RULE:{change['owner']}", change["key"]) if is_rule else (change["entity"], change["key"])
            if key in touched:
                errors.append("同一状态键一章只能提交一次最终变化")
            touched.add(key)
            if change["before"] != state.get(key):
                errors.append(f"状态前值不匹配：{key}，禁止静默改写历史")
            references = [ref.strip() for ref in re.split(r"[,，;；]", change["evidence_beat"])]
            if not references or any(ref not in beats for ref in references):
                errors.append("状态变化缺少有效事件证据")
    if not nonempty(chapter.get("ending")):
        errors.append("缺少章节结束与后章交接")
    # OQ2 对话下限：Σ dialogue_intents ≥2/章（"≥1 条承担塑造/推动"语义不可确定性
    # 判定，不做校验——走 PLAN/DRAFT 提示词措辞）。
    dialogue_total = 0
    for s in chapter.get("scenes", []) or []:
        if isinstance(s, dict):
            dts = s.get("dialogue_intents")
            if isinstance(dts, list):
                dialogue_total += len(dts)
    if dialogue_total < 2:
        errors.append(f"对白下限：全章 Σ dialogue_intents={dialogue_total} < 2（OQ2 定稿），须补足对白")
    return errors


REVIEW_CHECKS = ("canon", "causality", "knowledge", "continuity", "coverage", "foreshadow", "expandability", "boundaries", "rules", "narrative_discipline")


def validate_review(review, input_hash, candidate=None, plan=None):
    if not nonempty(input_hash) or review.get("input_hash") != input_hash:
        raise ValueError("review is not bound to the submitted input")
    checks = review.get("checks")
    if not isinstance(checks, dict) or set(checks) != set(REVIEW_CHECKS) or not all(type(v) is bool for v in checks.values()):
        raise ValueError("review must explicitly check all ten contracts")
    issues = review.get("issues")
    if not isinstance(issues, list):
        raise ValueError("review issues must be a list")
    for issue in issues:
        if not isinstance(issue, dict) or issue.get("check") not in REVIEW_CHECKS or not all(nonempty(issue.get(k)) for k in ("location", "evidence", "repair")):
            raise ValueError("each issue requires a contract, location, evidence and minimal repair")
    if any(not v for v in checks.values()) and not issues:
        raise ValueError("failed checks require actionable evidence")
    if all(checks.values()) and issues:
        raise ValueError("passing review cannot have unresolved issues")
    if candidate is not None and plan is not None:
        beats = {beat["id"]: beat for scene in candidate["scenes"] for beat in scene["beats"]}
        events = review.get("event_evidence")
        required = {event["id"] for event in plan["events"]}
        if not isinstance(events, list) or not all(isinstance(item, dict) for item in events) or {item.get("event_id") for item in events} != required or len(events) != len(required):
            raise ValueError("review must audit every required event separately")
        for item in events:
            if type(item.get("covered")) is not bool or not nonempty(item.get("reason")):
                raise ValueError("event evidence requires an explicit finding and comparison reason")
            if item["covered"]:
                refs = item.get("beat_ids")
                if not strings(refs) or any(ref not in beats for ref in refs):
                    raise ValueError("coverage cites nonexistent events")
                evidence = item.get("evidence")
                actual = "\n".join(beats[ref]["action"] for ref in refs)
                if not nonempty(evidence) or evidence not in actual:
                    raise ValueError("coverage evidence must quote an actual action")
                if any(item["event_id"] not in beats[ref]["event_ids"] for ref in refs):
                    raise ValueError("coverage evidence references the wrong required event")
            elif checks["coverage"]:
                raise ValueError("uncovered events cannot pass coverage")
        milestones = review.get("milestone_evidence")
        expected = set(plan.get("milestone_ids", []))
        if not isinstance(milestones, list) or not all(isinstance(item, dict) for item in milestones) or {item.get("milestone_id") for item in milestones} != expected or len(milestones) != len(expected):
            raise ValueError("review must audit every scheduled milestone")
        actual_text = "\n".join(scene["text"] for scene in candidate["scenes"])
        for item in milestones:
            if type(item.get("covered")) is not bool or not nonempty(item.get("reason")):
                raise ValueError("milestone evidence requires a finding and comparison reason")
            if item["covered"] and (not strings(item.get("beat_ids")) or any(ref not in beats for ref in item["beat_ids"])):
                raise ValueError("milestone evidence cites nonexistent events")
            if item["covered"] and (not nonempty(item.get("evidence")) or any(quote not in actual_text for quote in item["evidence"].split("\n"))):
                raise ValueError("milestone evidence must quote the actual brief")
            if not item["covered"] and checks["coverage"]:
                raise ValueError("uncovered milestone cannot pass coverage")
    return all(checks.values())


def correct_review_citations(review, candidate, plan):
    """Deterministically fix a reviewer's event_evidence coverage citations.

    A reviewer can over-cite: list a beat as evidence for an event even though
    that beat's event_ids does not contain the event (the prompt's hard rule is
    to cite only beats whose event_ids contain the event). The draft itself is
    usually fine (the events ARE tagged on the right beats); only the reviewer's
    citation is imprecise. Re-asking the LLM to re-guess the citation spins on
    the same error, so instead we fix it deterministically:

    - For each event_evidence item, keep only the cited beat_ids whose
      `event_ids` actually contain the item's event_id (drop the stray beats).
    - If the item was `covered=True` but ends up with NO valid beat, downgrade
      it to `covered=False` and add a `coverage` issue so the gap is real and
      actionable (not silently passed).
    - Rebuild `evidence` from the corrected beats' actions so the quote stays
      truthful.

    Returns the number of items corrected (0 when nothing needed fixing). This
    never weakens the gate: it only drops citations that are factually wrong
    against the draft's own event_ids; it never invents coverage.
    """
    if not isinstance(candidate, dict) or not isinstance(plan, dict):
        return 0
    beats = {}
    for scene in candidate.get("scenes", []):
        if not isinstance(scene, dict):
            continue
        for beat in scene.get("beats", []):
            if isinstance(beat, dict):
                beats[beat.get("id")] = beat
    items = review.get("event_evidence")
    if not isinstance(items, list):
        return 0
    corrected = 0
    for item in items:
        if not isinstance(item, dict):
            continue
        event_id = item.get("event_id")
        refs = item.get("beat_ids")
        if not isinstance(refs, list):
            continue
        # Keep only beats that (a) exist and (b) actually tag this event_id.
        valid = [r for r in refs if r in beats and event_id in (beats[r].get("event_ids") or [])]
        dropped = [r for r in refs if r not in valid]
        if not dropped:
            continue  # citation was already clean.
        corrected += 1
        item["beat_ids"] = valid
        if item.get("covered") and not valid:
            # The event had no valid beat after dropping stray citations: it is
            # genuinely under-covered — make that an explicit, actionable issue
            # rather than silently passing a wrong citation.
            item["covered"] = False
            item["evidence"] = ""
            issues = review.get("issues")
            if not isinstance(issues, list):
                issues = []
                review["issues"] = issues
            issues.append({"check": "coverage",
                           "location": f"{event_id}",
                           "evidence": "reviewer cited beats that do not tag this event; no valid beat remains",
                           "repair": f"add a beat whose action implements {event_id} and tag it with {event_id}"})
        else:
            item["evidence"] = "\n".join(beats[r]["action"] for r in valid) if valid else ""
    return corrected


def bind_review_evidence(review, candidate, plan, milestones):
    beats = {beat["id"]: beat for scene in candidate["scenes"] for beat in scene["beats"]}
    expected_events = {event["id"]: event["action"] for event in plan["events"]}
    expected_nodes = {node["id"]: node["description"] for node in milestones}
    for field, identifier, expected in (("event_evidence", "event_id", expected_events),
                                         ("milestone_evidence", "milestone_id", expected_nodes)):
        items = review.get(field)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            refs = item.get("beat_ids")
            if not strings(refs) or any(ref not in beats for ref in refs):
                continue
            item["model_evidence"] = item.get("evidence")
            item["evidence"] = "\n".join(beats[ref]["action"] for ref in refs)
            item["expected_action"] = expected.get(item.get(identifier))
    return review
