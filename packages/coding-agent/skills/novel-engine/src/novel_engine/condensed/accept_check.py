"""Programmatic acceptance check for external-LLM expanded prose.

Input: an expansion package directory (the one exported by export.py) and the
model-generated prose file. Output: JSON report with blocking/warning findings.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
import jieba
import jieba.posseg as jieba_posseg

try:
    from novel_engine.core.env_bootstrap import load_project_env
except ImportError:  # running standalone from inside a package directory
    def load_project_env() -> None:
        pass

HAN = re.compile(r"[\u3007\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0002fa1f\U00030000-\U000323af]")

# Cognition-boundary forbidden terms by stage. Stage boundaries follow
# character_bible.md C001: stage 1 = chapters 1-316 (no cultivation body-feel),
# stage 2 = 317+ (after N015 ch316 the protagonist confirms the power exists
# and cultivation practice terms become legitimate, so those words stop being
# blocking; only hard spoilers remain).
STAGE1_MAX_CHAPTER = 316
# Stage-1 forbidden terms: cultivation body-feel, pseudo-scientific mechanism
# leaks, setting terms that cross the cognition boundary, and modern/foreign
# vocabulary that breaks the pre-modern village voice.
STAGE1_FORBIDDEN = [
    "气感", "体内暖意", "引气", "吐纳", "灵力运转", "周天", "丹田",
    # pseudo-scientific mechanism phrases (infant/protagonist can't "mark" or "reflect" like a system)
    "感官阈值", "标记为", "安全域", "条件反射", "监控网", "阈值",
    "微扰", "滞涩感", "凝滞感", "扰动", "神经反射",
    # data-science vocabulary: the C002 observer stays vague; no tables,
    # variables, or precise-feedback language
    "变量", "表格", "精准反馈", "共振", "频率", "数据化", "建模", "数据",
    # mechanism/body terms that cross the C001/C002 cognition boundary
    "气机", "余波", "排异", "同频", "调息", "潮气", "浊气",
    # C002 forbidden to name the fog-forbidden-zone entity in stage 1
    "巨大存在",
    # setting leaks that cross the C001/C002 cognition boundary in stage 1
    "神魂残留", "门芯", "沉睡之物", "异界神魂", "阴阳裂隙", "沉碳界法则",
    # modern/foreign vocabulary that breaks the village voice
    "invisible", "双轨监控", "环境感知器", "人设",
    # author-layer mechanism terms: legitimate in beat.cause (author evidence),
    # forbidden in beat.action/outcome (perception layer) and in prose.
    "神魂", "阴阳裂隙", "沉碳界法则", "沉碳界", "异界神魂",
    # self-awareness / logical-synthesis phrases forbidden in perception fields
    # and in prose at month-age < 3
    "意识到", "这意味着", "这说明", "清楚自己", "明白自己", "意识到自己",
]
STAGE2_FORBIDDEN = [
    "人皇鼎碎片完整真相", "仙庭旧部身份", "摄魂阁人造飞升",
    "李淳前世全貌", "太上养魂经完整传承", "血冥教逆炼心魔",
    "乾武帝赎罪动机坐实", "墟界坐标",
]


def stage_forbidden_terms(chapter: int, subject: str | None = None) -> list[str]:
    """Blocking terms for prose acceptance at this chapter.

    Authority = concept_unlocks.json (the same data source the full-mode
    scope_gate uses), not a hand-maintained list:

    - Every term claimed by a still-LOCKED concept is forbidden at
      `chapter`, regardless of the static lists.
    - Terms claimed by an UNLOCKED concept are released (e.g. 炼气 is
      legitimate from ch317, 仙门 from ch653, 筑基 for 陆烬 from ch988).
    - The static STAGE1/STAGE2 lists remain as a fallback for vocabulary
      no concept claims (pseudo-scientific/data/modern words) plus the
      hard late-game spoilers.
    """
    from .concept_terms import forbidden_for_chapter
    base = (list(STAGE1_FORBIDDEN) if chapter <= STAGE1_MAX_CHAPTER else list(STAGE2_FORBIDDEN))
    dynamic = forbidden_for_chapter(chapter, base, subject)
    return list(dict.fromkeys(dynamic))

# R4 语体漂移门（设计 §R4）：现代分析/系统论词汇词表。独立于认知边界词表
#（STAGE1_FORBIDDEN），避免污染其"章阶段"语义——语体漂移是全卷硬约束
#（古风村落叙事不得出现"系统/变量/频率/数据/建模/阈值"一类现代分析措辞，
# 含 ch9 实测漂移词：物理封闭/自我节奏控制/视觉对光影变化敏感），与阶段无关。
MODERN_DRIFT_TERMS = [
    "物理封闭", "自我节奏控制", "视觉对光影变化敏感",
    "系统", "变量", "频率", "数据", "建模", "阈值", "数据化",
    "条件反射", "神经反射", "曲线", "参数", "量化",
    "逻辑化", "规律化", "抽象出", "总结出",
    # T5 语料差集（2026-12-05，设计 §R10 必须覆盖 4 族）：v3 50 章扩写稿实测存在
    # 的语体漂移词（生理性×34 / 肌肉记忆×4 / 气味分子×1 / 认知×57）自动入表。
    "生理性", "肌肉记忆", "气味分子", "认知",
]
# "精准" 不入本表（2026-12-04 v3 收官取证）：v3 扩写 11 章命中"精准"全为
# "精准地踏在石阶上/避开落叶"型动作精确性普通形容词，非 ch9 目标"系统/变量/
# 物理封闭"型现代分析语——词表误报。数据科学短语"精准反馈"由 STAGE1_FORBIDDEN
# 既有覆盖（accept_check.py L41），语体层不重复。


def style_drift_terms(chapter: int, subject: str | None = None) -> list[str]:
    """R4 语体漂移词表（stage_forbidden_terms 的兄弟函数）：章无关，全卷
    生效；subject 参数保留仅为与认知边界函数同签名（词表本身不受正文影响）。"""
    return list(MODERN_DRIFT_TERMS)


def perception_forbidden_terms(chapter: int, subject: str | None = None) -> list[str]:
    """Terms forbidden in beat action/outcome (perception layer) and in prose.

    cause may legitimately keep author-layer mechanism terms as causal
    evidence; action/outcome must stay in what the character can perceive.
    Driven by concept_unlocks.json: locked-concept terms are forbidden at
    this chapter; unlocked-concept terms are released. The `subject` text
    (the beat itself) is used for character-restricted concepts.
    """
    from .concept_terms import forbidden_for_chapter
    base = (list(STAGE1_FORBIDDEN) if chapter <= STAGE1_MAX_CHAPTER else list(STAGE2_FORBIDDEN))
    return forbidden_for_chapter(chapter, base, subject)


# Metadata-leak patterns: scene ids, tags, budget labels that must not appear in prose.
METADATA_PATTERNS = [
    (re.compile("主线第\\s*\\d+\\s*天"), "主线第N天"),
    (re.compile("【?S\\d+(?:-\\d+)?】"), "场景编号S\\d"),
    (re.compile("CH\\d+-E\\d+"), "事件编号CH-E"),
    (re.compile("扩写预算"), "扩写预算标签"),
    (re.compile("扩写重点"), "扩写重点标签"),
    (re.compile("对话意图"), "对话意图标签"),
    (re.compile("情绪转折"), "情绪转折标签"),
    (re.compile("因果依据"), "因果依据标签"),
    (re.compile("\\b正文\\b.*?事实变更"), "正文/事实变更说明段"),
]

# Infant-POV self-analysis phrases that are impossible for a month-age < 3
# character. Module-level so the expand/accept layers share one authority.
INFANT_SELF_AWARENESS = [
    "他意识到", "她意识到", "他明白", "她明白", "他清楚自己", "她清楚自己",
    "他明白自己", "她明白自己", "他意识到自己", "她意识到自己",
    "这意味着", "这说明", "他记得那个", "她记得那个", "他清楚这是", "她清楚这是",
]


# ---------------------------------------------------------------------------
# Gate A: intra_chapter_repeat — paragraph-level near-repeat detection.
# Constants are inlined (NOT imported from the dead cross_scene_repeat.json
# config). 0.6 happens to match that file's sentence-level gate value; the
# min_len=12 paragraph threshold is gate-A-specific.
# ---------------------------------------------------------------------------
from difflib import SequenceMatcher as _SequenceMatcher

GATE_A_MIN_LEN = 12
GATE_A_RATIO = 0.6
GATE_A_SUSPECTED_RECAP = 0.9
# v3 (2026-12-02, post G7-fail root cause): two-tier Gate A. r >= 0.9 (the
# suspected_recap band = true verbatim recap) stays BLOCKING; 0.6 <= r < 0.9
# is a near-repeat WARNING. SequenceMatcher over-estimates same-scene
# text (ch5 para0~85 r=0.61 head-tail echo, ch6 para17~18 r=0.77) and the
# blocking tier mis-fired on those. The warning stays visible in the report
# but never blocks; the true-recap band is still repaired by gate_a_dedup.
GATE_A_BLOCKING_RATIO = GATE_A_SUSPECTED_RECAP

_GATE_A_PUNCT = re.compile(r"[^\u4e00-\u9fff]")


def _gate_a_normalize(paragraph: str) -> str:
    return _GATE_A_PUNCT.sub("", paragraph)


def intra_chapter_pairs(prose: str, min_len: int = GATE_A_MIN_LEN,
                       ratio: float = GATE_A_RATIO) -> list[tuple[int, int, float]]:
    """Paragraph pairs (i, j, ratio) in `prose` with normalized similarity
    >= ratio. Paragraphs = newline-delimited blocks; blocks whose normalized
    form is shorter than min_len CJK chars are skipped. Deterministic, no LLM."""
    paras = [_gate_a_normalize(p) for p in re.split(r"\n+", prose)]
    pairs: list[tuple[int, int, float]] = []
    for i in range(len(paras)):
        a = paras[i]
        if len(a) < min_len:
            continue
        for j in range(i + 1, len(paras)):
            b = paras[j]
            if len(b) < min_len:
                continue
            r = _SequenceMatcher(None, a, b).ratio()
            if r >= ratio:
                pairs.append((i, j, r))
    return pairs


def gate_a_dedup(prose: str, min_len: int = GATE_A_MIN_LEN,
                 blocking_ratio: float = GATE_A_BLOCKING_RATIO,
                 lo: int | None = None) -> tuple[str, list[str]]:
    """Deterministic Gate-A repair: delete the LATER paragraph of each
    r >= blocking_ratio pair. Structural deletion is the only legal fix
    (GATE_REPAIR_TEMPLATE's LLM path leaves verbatim duplicates behind —
    commit-1 evidence: ch4 para34~35 r=1.00 survived a --redraft).

    Paragraphs are the same units `intra_chapter_pairs` reports on
    (newline-delimited blocks), so deleting index j removes exactly the
    reported later half. Output paragraphs rejoin with double newlines
    (normalization: no checker reads paragraph separators — han count,
    beat coverage and the repeat detector all ignore whitespace layout).

    Returns (new_prose, detail): detail = one line per deleted pair, or
    refusal notes when the deletion would push the han count below `lo`
    (original prose returned unchanged; the word_count guard owns that)."""
    s = prose.strip()
    pairs = intra_chapter_pairs(s, min_len, blocking_ratio)
    if not pairs:
        return prose, []
    blocks = re.split(r"\n+", s)
    drop: set[int] = set()
    detail: list[str] = []
    for i, j, r in pairs:
        drop.add(j)
        detail.append(f"para{i}~para{j} ratio={r:.2f}")
    new_prose = "\n\n".join(b for idx, b in enumerate(blocks) if idx not in drop)
    if lo is not None and han_count(new_prose) < lo:
        return prose, [f"gate_a_dedup refused (han {han_count(s)} -> "
                       f"{han_count(new_prose)} < lo {lo}): {d}" for d in detail]
    return new_prose, detail


# Gate B: behavior_drift — out-of-card new-noun in flashback-clause detection
# (OQ4 v1 rule, OQ6 v2 mechanical 225-word stop table inlined per HC2,
# OQ6 v3 2026-12-02 post G7-fail root cause: word-level candidates).
# v2's even-aligned 2-gram candidate rule flagged ordinary flashback-clause
# words (白日 t, 两位 m, 旁边 f) and cross-boundary split noise (栽进→益冰,
# 一棵树→棵树) as out-of-card drift, undigestible by redraft (4 undigested
# chapters > cap 3 aborted the v2 trial). v3 = jieba word-level candidates
# filtered to content-noun POS classes; GATE_B_COMMON_WORDS adds the
# n-class common words the POS filter alone cannot drop.
GATE_B_FLASHBACK_MARKERS = ("想起", "那日", "记得", "回忆")
# Clause window after the marker word: up to the first terminator or 12 chars.
GATE_B_MAX_CLAUSE = 12
# OQ6 v3: content-noun POS classes kept as Gate-B candidates. Verbs/adjectives
# (a), adverbs, numerals/quantifiers (m/mq), spatial (f), time (t), pronouns
# (r) and split-noise are all dropped by the POS filter. 'b' (dual
# noun/verb words) is EXCLUDED: jieba tags ordinary verbal words like 临走时
# as 'b', which ch8's redraft proved false-positive (the gate targets
# out-of-card proper nouns/props, not verbal collocations).
GATE_B_NOUN_POS = ("n", "nz", "ns", "nr", "ni", "ng", "g")
# OQ6 v3 common-word family: n-class ordinary words that legitimately appear in
# flashback clauses (time/aspect words, common collocations). The POS filter
# already drops t/m/f/a classes; these need explicit listing.
GATE_B_COMMON_WORDS = [
    "昨日", "往日", "昔日", "从前", "当初", "多年", "白日", "清晨", "雨夜",
    "此刻", "当时", "鲜明", "对比", "雾里", "鲜明对比", "番话", "临走", "临走时",
    # ch17/21 取证：n 类普通描述词（jieba 误标 n，实为一般名词/体感词），非卡外自创行为
    "散发出", "触感", "根部",
    # ch26/36 取证：通用名词（jieba 误标 n，实为普通器物/场景/文字名词），非卡外自创关键行为
    "布包", "残篇", "笔画", "场景",
    # ch47 取证：普通名词（jieba 误标 n，记忆/身体部位类），非卡外自创关键行为
    "细节", "双手",
    # ch2/7/8 v3 扩写取证：普通名词/体感/器物词（jieba 误标 n，非卡外自创关键行为）；
    # 月龄 = R3 canon 锚点词（月龄基线合规正文，不得被门 B 拦）
    "群村", "石磨", "灰尘", "经验", "药农", "空虚", "水光", "幽光", "月龄", "衣袖", "力道",
    # ch9/11 v3 扩写取证：普通名词（jieba 误标 n，器物/样态/感官类），非卡外自创关键行为
    "碗沿", "模样", "气味",
    # ch20/22 v3 扩写取证：普通名词（jieba 误标 n，见闻/感官/状态类），非卡外自创关键行为
    "见闻", "那串", "睡梦中",
    # ch24/27 v3 扩写取证：普通名词（jieba 误标 n，职业/感官/自然/称谓类），非卡外自创关键行为
    "猎人", "音调", "母亲", "潮水",
    # ch49 v3 扩写取证：普通名词（jieba 误标 n，异样状态类），非卡外自创关键行为
    "异状",
    # T5 语料差集（2026-12-05）：v3 50 章扩写稿历史 gate-B 命中词差集 28 词
    #（33 历史词 − 阳性夹具 情景 − 已列表 灰尘/石磨/群村/那串；语料差集法
    # 替代手工补词，miner 取证 D:/AI/gate_b_corpus_mine_t5.json）。
    "中那", "味道", "婆婆", "孩子", "安静", "废人", "异象", "强力",
    "情形", "断言", "新柴", "方才", "旧事", "村头", "枯树", "汉子",
    "淡青色", "猎户", "老两口", "腥味", "襁褓", "议论", "试图用",
    "质感", "长老", "阴冷", "青色", "黑石",
    # T7 扩写门 B 再熔断开挖（2026-12-05，简报 §4"门 B 再熔断 = T5 语料差集未覆盖，
    # 重挖一次"）：v4 全 50 章扩写稿 gate-B 命中且 T5 词表未覆盖的普通候选词
    #（ch1 蓝光/婴儿、ch8 婴儿/影子、ch16 集市/对方/家仆、ch24 睡姿/背影 +
    # 各章闪回从句偶发 传说/叶子/塞进/失态；均为卡外普通感观/器物/称谓词，
    # 非卡外自创关键行为，非阳性夹具 情景/玉佩/古玉/拳脚，非 registry 专名）。
    "蓝光", "婴儿", "影子", "集市", "对方", "家仆", "睡姿", "背影",
    "传说", "叶子", "塞进", "失态",
    # T7 扩写门 B 再熔断第 2 轮重挖（2026-12-05，简报 §4"重挖一次 ≤2 轮"之第 2 轮；
    # 取证 D:/AI/gate_b_remine_v4_round2.json）：v4 重扩稿（ch23–26 新扩 + ch8/16/25/26
    # 未消化重扩）gate-B 闪回从句命中且 T5/第 1 轮词表仍未覆盖的普通候选词。均为
    # 卡外普通感观/器物/身体/称谓/武学词（非阳性夹具、非 registry 专名、非 R10 语体
    # 4 族），jieba 误标 n 类，非卡外自创关键行为。
    "内生", "力度", "喉结", "大地", "扎根", "断句", "机械", "村民",
    "残页", "痕迹", "米汤", "膝盖", "院子", "黑亮",
    # T7 扩写门 B 再熔断第 3 轮重挖（2026-12-05，用户裁决 A，超出简报 §4 ≤2 轮
    # 预算；取证 D:/AI/gate_b_remine_v4_round3.json）：v4 重扩稿 ch8/25 gate-B
    # 闪回从句命中且第 1/2 轮词表未覆盖的普通候选词。均为卡外普通感观/器物词
    # （非阳性夹具、非 registry 专名、非 R10 语体 4 族），jieba 误标 n 类，非卡外
    # 自创关键行为。「木牌」系 F13 伏笔 anchor，但与门 B 词表独立，入表不影响
    # 「兽群/红光回响 ch1–10 ≥1」门禁（回响判定走 runner _foreshadow_echo_due）。
    "木牌", "线条", "空洞", "焦距",
    # 第 3 轮收口 +1（ch49 重扩仍发「灵魂」；取证 D:/AI/gate_b_remine_v4_round3.json
    # round3_close）：同族闪回从句抽象名词（迷雾中挣扎的灵魂），jieba n 类误标。
    # 边界：此为本任务门 B 词表最后一批；再出未覆盖词 = 停 + 报告，不再入表。
    "灵魂",
]
# Inlined stop-word table (OQ6 v2): the 4 live keys of cross_scene_repeat.json
# (generic_env_terms 36 + abstract_noun_terms 55 + body_part_terms 58 +
# setting_object_terms 76 = 225 entries, verbatim incl. duplicates). HC2:
# inlined constant, NOT an import of the dead config file.
GATE_B_STOP_WORDS = [
    "雾", "迷雾", "浓雾", "雾气", "夜", "夜色", "深夜", "光",
    "光线", "月光", "灯光", "风", "冷风", "天", "天空", "地",
    "地面", "空气", "寒意", "冷意", "黑暗", "黑影", "阴影", "寂静",
    "声音", "脚步", "气息", "时候", "地方", "样子", "病房", "床",
    "门", "窗外", "屏幕", "数字", "一切", "世界", "交织", "人生",
    "光芒", "凉意", "力气", "动作", "动静", "化作", "原地", "原本",
    "变形", "口气", "嗓音", "声响", "声音", "天地", "契机", "寒意",
    "开口", "念头", "情绪", "意识", "捕捉", "捕捉到", "方向", "无人",
    "无力", "日子", "时间", "棱角", "气息", "气音", "沙哑", "生根",
    "用力", "画面", "疼痛", "目光", "目的", "睁开", "睁眼", "神色",
    "答案", "结果", "节奏", "落地", "记忆", "证明", "逻辑", "重量",
    "镜头", "闭眼", "音节", "后背", "唇", "唇线", "喉咙", "嘴唇",
    "嘴角", "头", "心", "心口", "心脏", "手", "手指", "手背",
    "手腕", "手臂", "拇指", "指尖", "指甲", "指腹", "指节", "掌心",
    "皮肤", "目光", "眉头", "眉梢", "眉眼", "眼", "眼眶", "眼睛",
    "眼神", "眼窝", "眼角", "瞳孔", "神情", "神色", "肌肉", "肩",
    "肩上", "肩头", "肩膀", "胸廓", "胸腔", "脚", "脸", "脸庞",
    "脸颊", "血管", "表情", "身体", "轮廓", "静脉", "面颊", "额头",
    "颧骨", "骨头", "骨架", "骨缝", "鼻", "乱石滩", "光痕", "光芒",
    "冻土", "凉意", "土路", "地板", "地皮", "夜色", "夜风", "大氅",
    "天地", "天空", "天花板", "寒意", "山风", "岩石", "床头", "床头柜",
    "床尾", "微光", "斜阳", "村子", "村庄", "村门", "杯子", "林子",
    "枯木", "树林", "树枝", "水杯", "河岸", "河水", "泥土", "浓雾",
    "滴答声", "火光", "火把", "灯火", "玻璃", "病床", "百叶窗", "皱纹",
    "监护仪", "石头", "石子", "碎石", "禁区", "篱笆", "缝隙", "脚步",
    "茅屋", "茅草", "草丛", "草地", "荒坡", "荒草", "荒野", "药液",
    "落叶", "衣服", "衣袍", "补丁", "轮子", "输液瓶", "输液管", "边缘",
    "迷雾", "针头", "门缝", "雾", "雾气", "风", "风箱", "鬼火",
    "黑暗",
]


_REGISTRY_NAMES: set[str] | None = None


def _gate_b_excluded_words(card: dict) -> set[str]:
    """Gate-B exclusion seed (OQ6 v3): word-level union of the inlined
    stop table + OQ6 v3 common-word family + character_registry proper
    names + jieba word-set of the in-card text (all scenes, package-level
    union). Prose-independent; the stop table's words enter as words, not
    as v2 bigrams (candidates are now whole jieba words, so bigram
    exclusion is obsolete and would mis-filter e.g. 玉佩 via 玉佩 bigram)."""
    global _REGISTRY_NAMES
    if _REGISTRY_NAMES is None:
        from .concept_terms import _DEFAULT_CONCEPT_PATH
        try:
            import json as _json
            reg = _json.loads((_DEFAULT_CONCEPT_PATH.parent.parent
                               / "planning" / "character_registry.json").read_text("utf-8"))
            _REGISTRY_NAMES = {n for n in reg.get("characters", [])}
        except Exception:
            _REGISTRY_NAMES = set()
    words: set[str] = set(GATE_B_STOP_WORDS) | set(GATE_B_COMMON_WORDS)
    words |= set(_REGISTRY_NAMES)
    texts: list[str] = []
    for scene in card.get("scenes", []):
        if not isinstance(scene, dict):
            continue
        for field in ("location", "time", "emotion"):
            v = scene.get(field)
            if isinstance(v, str):
                texts.append(v)
        for name in scene.get("cast", []) or []:
            if isinstance(name, str):
                texts.append(name)
        for beat in scene.get("beats", []):
            if not isinstance(beat, dict):
                continue
            for field in ("action", "outcome", "cause"):
                v = beat.get(field)
                if isinstance(v, str):
                    texts.append(v)
    words |= {w for w in jieba.lcut("".join(texts))
              if re.fullmatch(r"[\u4e00-\u9fff]{1,}", w or "")}
    return words


def _gate_b_candidates(clause: str) -> list[str]:
    """OQ6 v3 candidate extraction: jieba word-level, keep only CJK words
    in content-noun POS classes (GATE_B_NOUN_POS). Kills v2's even-aligned
    2-gram split noise (栽进→益冰, 一棵树→棵树) and ordinary functional
    words (白日 t / 两位 m / 旁边 f / 多年 m are non-noun and dropped by
    the POS filter; n-class ordinary words are covered by
    GATE_B_COMMON_WORDS / the stop table)."""
    out: list[str] = []
    for w, f in jieba_posseg.cut(clause):
        c = "".join(ch for ch in w if "\u4e00" <= ch <= "\u9fff")
        if len(c) < 2 or f not in GATE_B_NOUN_POS:
            continue
        out.append(c)
    return out


def behavior_drift_hits(prose: str, card: dict) -> list[tuple[str, str]]:
    """Gate-B out-of-card new-noun detection (OQ6 v3). Returns (word, ctx≤40字)
    pairs: jieba content-noun candidates in the clause after each flashback
    marker (，/。/！/?/newline or ≤12 字) that fall outside the exclusion
    seed (stop table ∪ common words ∪ registry names ∪ in-card word set)."""
    excl = _gate_b_excluded_words(card)
    hits: list[tuple[str, str]] = []
    seen: set[str] = set()
    for m in re.finditer("|".join(GATE_B_FLASHBACK_MARKERS), prose):
        tail = prose[m.end():]
        clause = re.match(r"[^，。！？?\n]*", tail).group(0)[: GATE_B_MAX_CLAUSE]
        # detail context = the sentence containing the marker, ≤40 字 (human
        # review aid; detection itself is decided on the clause window).
        s_start = prose.rfind("。", 0, m.start()) + 1
        s_end = prose.find("。", m.end())
        if s_end == -1 or s_end > m.end() + 60:
            s_end = min(len(prose), m.end() + 40)
        ctx = prose[s_start:s_end][:40]
        for cand in _gate_b_candidates(clause):
            if cand and cand not in excl and cand not in seen:
                seen.add(cand)
                hits.append((cand, ctx))
    return hits

def han_count(text: str) -> int:
    return len(HAN.findall(text))


def load_card(package: Path) -> dict:
    return json.loads((package / "场景扩写卡.json").read_text(encoding="utf-8"))


def load_manifest(package: Path) -> dict:
    return json.loads((package / "manifest.json").read_text(encoding="utf-8"))


def extract_prose(text: str) -> tuple[str, list[str]]:
    """Strip obvious wrapper labels; returns (prose, notes)."""
    notes = []
    prose = text
    if prose.lstrip().startswith("正文"):
        first_nl = prose.find("\n")
        prose = prose[first_nl + 1:] if first_nl != -1 else ""
        notes.append("removed leading '正文' label")
    # Trailing fact-change sections are not part of pure prose for counting.
    m = re.search(r"\n\s*(事实变更清单|修改说明)\s*[:：]?", prose)
    if m:
        notes.append(f"trailing section '{m.group(1)}' excluded from prose")
        prose = prose[: m.start()]
    return prose.strip(), notes


def check_prose(prose: str, card: dict, manifest: dict,
                spec: dict | None = None, verdict: dict | None = None) -> dict:
    blocking, warnings, info = [], [], []
    target = manifest.get("expanded_target_han")
    lo, hi = manifest.get("expanded_range", [4000, 5000])
    han = han_count(prose)

    # 1. Word count
    if not lo <= han <= hi:
        blocking.append({"check": "word_count", "detail": f"han={han}, range=[{lo},{hi}], target={target}"})
    else:
        info.append({"check": "word_count", "detail": f"han={han} in range"})
        if target and abs(han - target) > 0.2 * target:
            warnings.append({"check": "word_count_drift", "detail": f"han={han} vs target {target} (>20% drift)"})

    # 2. Metadata leakage
    for pattern, label in METADATA_PATTERNS:
        hits = pattern.findall(prose)
        if hits:
            severity = "blocking" if label in ("主线第N天", "扩写预算标签", "对话意图标签") else "warning"
            entry = {"check": "metadata_leak", "detail": f"'{label}' x{len(hits)}", "samples": hits[:3]}
            (blocking if severity == "blocking" else warnings).append(entry)

    # 3. Cognition-boundary forbidden terms, driven by concept_unlocks.json
    #    (authoritative data source, shared with the full-mode scope_gate)
    #    plus the static fallback lists. Locked-concept terms are forbidden
    #    at this chapter; unlocked-concept terms are released. The prose
    #    itself is the subject for character-restricted concepts.
    chapter = manifest.get("chapter", 0)
    forbidden = stage_forbidden_terms(chapter, subject=prose)
    hits = [t for t in forbidden if t in prose]
    if hits:
        blocking.append({"check": "cognition_boundary",
                         "detail": f"stage-forbidden terms (ch{chapter}): {hits}",
                         "stage": 1 if chapter <= STAGE1_MAX_CHAPTER else 2,
                         "waivable": True})

    # 3.5 Gate A intra_chapter_repeat: two-tier (v3, post G7-fail root cause).
    # r >= GATE_A_BLOCKING_RATIO (0.9, true verbatim recap) -> blocking
    # (waivable=False; repaired by gate_a_dedup / GATE_REPAIR_TEMPLATE);
    # GATE_A_RATIO <= r < 0.9 (near-repeat, e.g. ch5 head-tail echo 0.61,
    # ch6 same-scene over-estimate 0.77) -> warning only: visible in the
    # report, never blocks acceptance.
    gate_a_pairs = intra_chapter_pairs(prose)
    hard = [(i, j, r) for i, j, r in gate_a_pairs if r >= GATE_A_BLOCKING_RATIO]
    soft = [(i, j, r) for i, j, r in gate_a_pairs if r < GATE_A_BLOCKING_RATIO]
    if hard:
        lines = [f"intra_chapter_repeat: para{i}~para{j} ratio={r:.2f} "
                 f"suspected_recap=True" for i, j, r in hard]
        blocking.append({"check": "intra_chapter_repeat",
                         "detail": "\n".join(lines),
                         "pairs": len(hard),
                         "waivable": False})
    if soft:
        lines = [f"intra_chapter_repeat: para{i}~para{j} ratio={r:.2f} "
                 f"suspected_recap=False (warning)" for i, j, r in soft]
        warnings.append({"check": "intra_chapter_repeat",
                         "detail": "\n".join(lines),
                         "pairs": len(soft)})

    # 3.6 Gate B behavior_drift: out-of-card new-noun in a flashback-marker
    # clause (OQ6 v2). Each candidate -> blocking line (waivable=False).
    gate_b_hits = behavior_drift_hits(prose, card)
    if gate_b_hits:
        lines = [f"behavior_drift: '{w}' @ '{ctx}'" for w, ctx in gate_b_hits]
        blocking.append({"check": "behavior_drift",
                         "detail": "\n".join(lines),
                         "waivable": False})
    # 3.7 R4 语体漂移门 modern_drift：现代分析/系统论词表命中 → blocking
    #（waivable=True，同 cognition_boundary；词表门非结构门，可由 waiver 放行）。
    drift_hits = [t for t in style_drift_terms(chapter) if t in prose]
    if drift_hits:
        blocking.append({"check": "modern_drift",
                         "detail": f"语体漂移现代词（全卷禁用）: {drift_hits}",
                         "samples": drift_hits[:3],
                         "waivable": True})
    # 5. Beat coverage heuristic: each beat's core action phrase must be echoed
    #    somewhere in the prose. CJK is not space-delimited, so we segment the
    #    beat action into 2-char shingles and require a coverage ratio
    #    (default 0.6). This avoids false positives where a natural paraphrase
    #    preserves the content but not the verbatim longest-run signature.
    #    A beat only warns when fewer than the threshold of its shingles appear.
    missing = []
    for b in [b for s in card.get("scenes", []) for b in s.get("beats", [])]:
        action = b.get("action", "")
        cjk = "".join(re.findall(r"[\u4e00-\u9fff]", action))
        if len(cjk) < 4:
            continue  # too short to segment meaningfully
        # 2-char shingles (overlapping) as the content signature
        shingles = [cjk[i:i + 2] for i in range(0, len(cjk) - 1, 2)]
        if not shingles:
            continue
        hit = sum(1 for s in shingles if s in prose)
        ratio = hit / len(shingles)
        if ratio < 0.6:
            # show the longest original CJK run for human context
            runs = re.findall(r"[\u4e00-\u9fff]{2,}", action)
            key = max(runs, key=len) if runs else ""
            missing.append(f"{b['id']}({key}) coverage={ratio:.0%}")
    if missing:
        warnings.append({"check": "beat_coverage",
                         "detail": f"beats whose action content is not echoed "
                                    f"(shingle coverage < 60%): {missing}"})

    # 6. POV drift: if the card declares multiple POV characters, warn the
    #    reviewer to verify each interior-monologue passage matches its scene
    #    card POV. (Heuristic: count declared POVs; the LLM acceptance layer
    #    handles the semantic check.)
    pocs = list({s.get("pov") for s in card.get("scenes", []) if s.get("pov")})
    if len(pocs) > 1:
        warnings.append({"check": "pov_drift",
                         "detail": f"card declares {len(pocs)} POV characters {pocs}; "
                                    "verify each interior-monologue passage matches its scene POV"})

    # 7. Infant POV self-analysis: block self-awareness / logical-synthesis
    #    phrases that are impossible for a month-age < 3 character.
    self_hits = [p for p in INFANT_SELF_AWARENESS if p in prose]
    if self_hits:
        blocking.append({"check": "infant_self_awareness",
                         "detail": f"infant POV self-analysis phrases: {self_hits}",
                         "samples": self_hits[:3],
                         "waivable": True})

    # 8. Quality-layer v0 (G2 + G5): per-dimension quality_notes derived from
    #    the same knob set as the judge. quality_notes is a NEW top-level key
    #    that is NEVER in blocking and NEVER in warnings-blocking logic; it is
    #    informational only. The key is ABSENT when spec is None (back-compat).
    #    In v0 the per-dimension scores come from the judge verdict, not from
    #    a re-scoring here — the caller passes `verdict` alongside `spec`.
    result: dict = {"blocking": blocking, "warnings": warnings, "info": info, "han": han}
    if spec is not None:
        notes: list[dict] = []
        for dim in ("爽点", "钩子", "压抑"):
            knob = spec.get(dim)
            if knob is None:
                continue
            score = None
            if isinstance(verdict, dict) and verdict.get("verdict_error") is None:
                s = verdict.get(dim)
                if isinstance(s, int) and not isinstance(s, bool):
                    score = s
            if score is not None and score < knob:
                notes.append({
                    "check": "quality_note",
                    "dim": dim,
                    "score": score,
                    "threshold": knob,
                    "detail": f"{dim} score {score} below knob {knob} (soft, non-blocking)",
                })
        # R6/T1 (2026-12-05)：judge 第 4 维「一致性」— judge face, not a knob.
        # 一致性 < CONSISTENCY_FLOOR(3) → 同语义 soft quality_note（永不阻断）；
        # legacy verdict（无「一致性」键，v3 历史叶）不带 → 零回归。
        if isinstance(verdict, dict) and verdict.get("verdict_error") is None \
                and "一致性" in verdict:
            from .satisfaction import CONSISTENCY_FLOOR
            con = verdict["一致性"]
            if isinstance(con, int) and not isinstance(con, bool) and con < CONSISTENCY_FLOOR:
                notes.append({
                    "check": "quality_note",
                    "dim": "一致性",
                    "score": con,
                    "threshold": CONSISTENCY_FLOOR,
                    "detail": f"一致性 score {con} below floor {CONSISTENCY_FLOOR} "
                              f"(soft, non-blocking; 时间线/动作空间/事件重演/后果/诊断递进 断裂)",
                })
        result["quality_notes"] = notes

    # 9. 爽点硬验收（L2）：高潮章设计的 payoff beat 必须在正文引爆。
    #    非高潮章 payoff 缺失只记 note，不阻断。arc 读自 committed arc_constraints。
    try:
        from novel_engine.condensed import satisfaction, story_arc
        arc = story_arc.load_arc(satisfaction.arc_path())
        if arc is not None:
            pb = satisfaction.payoff_hard_block(prose, card, arc)
            if pb is not None:
                blocking.append(pb)
    except Exception:
        # arc/satisfaction is an additive layer; a load failure degrades to
        # "no payoff hard check" (back-compat) rather than crashing accept-check.
        pass

    return result


def run(package_dir: Path, prose_path: Path, out_path: Path | None = None,
        spec: dict | None = None, verdict: dict | None = None) -> dict:
    card = load_card(package_dir)
    manifest = load_manifest(package_dir)
    raw = prose_path.read_text(encoding="utf-8-sig")
    prose, notes = extract_prose(raw)
    # spec/verdict propagate to check_prose; the report JSON carries
    # `quality_notes` verbatim (a top-level key, informational only — it is
    # NEVER in blocking, NEVER in warnings, and NEVER gates pass/verdict).
    result = check_prose(prose, card, manifest, spec=spec, verdict=verdict)
    result.update({
        "chapter": manifest.get("chapter"),
        "package": str(package_dir),
        "prose_file": str(prose_path),
        "strip_notes": notes,
        "pass": not result["blocking"],
        "verdict": "PASS" if not result["blocking"] else "BLOCK",
    })
    if out_path:
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main(argv=None) -> int:
    load_project_env()
    parser = argparse.ArgumentParser(description="Programmatic acceptance check for expanded prose")
    parser.add_argument("package", type=Path, help="expansion package directory, e.g. expansion/chapter_0001")
    parser.add_argument("prose", type=Path, help="UTF-8 file containing the model-generated prose")
    parser.add_argument("--out", type=Path, help="write JSON report here (default: <package>/accept_report.json)")
    args = parser.parse_args(argv)
    out = args.out or args.package / "accept_report.json"
    result = run(args.package, args.prose, out)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
