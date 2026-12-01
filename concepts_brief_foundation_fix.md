# 简写层地基修复（ch1–50 测试批 + 新输出根 + 爽感上简写）

* **Author:** I5858555255
* **Date:** 2026-12-01

## Overview

ch1–10 成稿被判定"地基没打好"（推进慢、beat 同质、设定悬空、人物扁平、语言模板化）。根因取证定位在**简写层**（中纲数据/场景卡/伏笔排程/POV/时间锚/对话配额/payoff 缺位），扩写层是放大器（章内近重复段、行为反漂移）。本 brief 重定简写层地基规范，范围锁定 **V01 前 2 份中纲（ch1–50 测试批）**：中纲 + 简写 + 扩写全部重新生成；旧输出根 `novel-condensed-3800`（head 33 / verdicts 64 / canon `6a8c2e81`）原样封存作对照；新输出根试产。爽感升格为简写层一等设计元素（beat 级下限 + 中纲级升级阶梯）。

**7 路 Goldfish 评审后的核心修正：你的"7 缺口 + 2 门"目标全部保留，但机制面从 9 个新东西收缩为 4 个数据层重写 + 3 个新程序门 + 1 个既有机制泛化**——因为取证推翻了原 brief 的三处事实（下述"事实修正"），照原表述实施会写空代码或污染封存对照。

## 事实修正（评审 + 独立复核，均有代码/数据证据）

1. **`cross_scene_repeat.json` 是死配置**：本 fork 无任何 Python 消费者（属已删除的 full-mode 管线，`docs/superpowers/orchestrator-boundary.md` 所述 `gates.py` 不在仓库）。`density_requirements.json`、`boundary_reprise.json`、`forbidden.json` 同属孤儿。原 brief 说"现有门只拦字面 4-gram"描述的是**不存在的门**——真实在跑的反重复只有 `contracts.validate_plan` 的 SequenceMatcher 0.85（≥3 章连续命中才报错）+ PLAN 提示词软规则。**语义族配额必须是新写门，不能"扩展 cross_scene_repeat"**（改死文件 = 写没人调的代码）。
2. **"ch1/2/5/9 缺中纲条目"是误诊**：缺失集合 = 两份文件的 `meta.node_chapters_in_range`（ch1-20: [1,2,5,9,17]；ch21-50: [43,50]）——这些是 **milestone 节点章，设计上由 plot_graph/milestone 系统供给**（`generate_mid_outline.py:381-386` 刻意跳过；`validate_plan:124-127` 硬校验节点覆盖）。真实缺陷是：**非节点章（ch3/4/6/7/8/10…）的 core_event 全是日常照护（姜水/取水/送粮/整理旧物），零升级阶梯**；ch21–50 批更糟——进山采药×~10、整理旧物×~6 同质化写在已批准数据里。
3. **ch21–50 中纲当前整份 inert**（新发现，Blocker）：28 条 entries 全部**没有** per-entry `status` 字段（只有 `meta.status=approved` + approved_note），而 `mid_outline_loader._extract_entries:46-48` 只吃 `status=="approved"` 的条目 → **ch21–50 的 PLAN 今天零中纲约束**，文件 meta 的"用户审阅放行"印章造成假象。测试批要成立，必须先经 `audit_mid_outline.py` 重写 per-entry status 落地，否则重生成后一半批次仍是自由发挥。
4. **canon_hash 范围比原 brief 假设窄**：`load_canon` 只哈希 5 份 `bible/*.md` + `condensed_milestones.json`。中纲/伏笔/quality_config/arc_constraints **都不是 canon**——改它们不触发守卫。但反向风险：**这些共享源码树配置被两根共用**，改 `arc_constraints.json`（climax_at 阶梯）/`quality_config.json`（旋钮值）/`satisfaction.py` 常量会**静默污染封存对照根**（含 ch1–33 未来任何 resume 与 ch51+ 续产）。测试批必须让它们字节不变。
5. **反漂移证据纠正**：原"木牌气色"例子是 **ch10 的合法行为**（场景卡 11 处"气色"，扩写稿回声）。ch6 真实漂移是**闪回段**（`expanded_draft_ch0006.md:63` "他想起那天在雾里捡到陆烬的情景"——ch6 三个场景卡均无此 beat，扩写自创）。新门用 ch6:63 做阳性测试夹具。
6. **ch5 payoff intensity=3.68 浮点**（DRAFT 规范 1–5 整数，无代码强转）——"payoff 上简写"落地时必须加 int 强转，ch5 实案例做夹具。

## Analysis

### 7 缺口的正确落点（评审共识 + 逐条核实）

| # | 缺口 | 落点 | 机制面 |
|---|---|---|---|
| 1 | 升级事件轴 | **数据**：`mid_outline_V01_ch1-20/21-50.json` core_event 经既有 `generate_mid_outline.py`→`audit_mid_outline.py`→人工批准 通道重写（生成器已内置"爽点章须写清谁被打脸/峰值情绪 + 章末钩子"要求，L197/200）；node 章（1/2/5/9/17/43/50）不动条目、改由 milestone/plot_graph 层供给升级语义 | 不新增 spine schema；升级阶梯 = 审计新规则（单调性 + 每 N 章实质推进节点 + per-entry status 落地） |
| 2 | beat 语义族去重 | **新门**（小）：`contracts.validate_plan` 批量级"动作族配额"（~30 行，复用 SequenceMatcher 基建 + 小份 hand-maintained 族分类 JSON），非节点章批次内同动作族超配额即报错 | 新配置 `config/action_family_quota.json`（不碰死文件） |
| 3 | 揭示排程 | **数据**：`foreshadow/registry.json` F004 clue_plan 加 ch9–10 中间档；陈老根"废弃武者"揭示节奏进中纲 `boundary_note`（既有 F-anchor 审计已交叉校验）；**`character_bible.md` 不动**（它是 canon，改即 churn 哈希且污染 A/B） | 无新 loader：clue_plan 已被 `generate_mid_outline:169-175` 注入生成提示词，缺的是**下限**（现审计只有密度上限 `_DENSITY_MAX=3`，无"前 10 章必须有 N 条线索"的下限校验）→ 审计加下限规则 |
| 4 | POV 规则 | **数据+门**：中纲条目加 `pov` 声明（婴儿 POV 配额：每 10 章 ≤N 章纯婴儿 POV + 必须陈老根 POV 收束）；`contracts.validate_chapter` 新子检查 | 确定性校验，非提示词软规则 |
| 5 | 时间锚渲染 | **数据**：中纲 core_event 带 story_day 锚点措辞要求 + PLAN/DRAFT 提示词"时间推进必须落文本"一条 + 扩写验收 `check_prose` 加锚点在场性检查（story_day 数字或等价措辞） | 小改，3 处 |
| 6 | 对话配额 | **数据+门**：中纲条目加 `dialogue_floor`（每章 ≥2 条对话意图且至少 1 条承担塑造/推动）；`validate_plan` 计数校验；现有 dialogue_intents 通道不变 | 提示词 1 条 + 校验 1 个 |
| 7 | 爽感上简写 | **复用既有 payoff 字段，不加新 DRAFT 字段**（新字段级联 3800 章已提交 payload 重摘要，灾难性）。落地 = 三件事：① DRAFT 提示词按 band 定下限（ch1–30 婴儿带 ≥1/章 intensity 1–2 解压抑/温情类；ch31–90 ≥1 intensity≥2；climax_at 章维持 ≥3）② `satisfaction.ensure_climax_payoff` 泛化为 `ensure_payoff_floor(chapter, arc)`（runner 的 prepare 处替换调用；climax 章行为字节不变，由 `test_satisfaction.py` 既有断言锁）③ intensity int 强转 | 零 schema 级联 |
| 门 A | 章内近重复段 | **新门**：`accept_check.check_prose` 加章内近重复检测（ch6 实锤 4 组 8 行偏移复读；参数可借死配置里的 `sentence_similarity=0.6`/`sentence_ngram=4` 两个数字**内联**，不把门接到死文件上） | 阻断级 |
| 门 B | 行为反漂移 | **新门**：`check_prose` 加"正文不得自创场景卡之外的关键行为"（阳性夹具 = ch6:63 闪回段；阴性 = ch10 木牌气色） | 阻断级（仅拦"自创关键行为"，不拦文风展开） |

### 封存对照的完整性（新风险，必须写进实施）

对照实验要成立，三件配套（评审 Design B2 + Structural C）：
1. **旋钮/arc/常量字节冻结**：测试批不改 `quality_config.json` 旋钮值、`arc_constraints.json`、`satisfaction.py` 常量——否则新根判官基准漂移，对照失效。新地基的"爽感阶梯"只走数据层（中纲 payoff 字段 + DRAFT band 规则），不动全局旋钮。
2. **双 gold set**：`gold_set_20.json`（判官标定基准，恰覆盖 ch1–20）冻结归属旧根；新根首产 ch1–20 后人工打分建第二套，`drift` 模块按根选 gold set（机制仿 `quality_config` 的根级 override 路径）。
3. **ch51+ 续产隔离声明**：中纲文件是两根共享的活数据源——ch1–50 中纲重生成后，旧根若将来 resume ch34+ 会吃到新中纲。封存对照根**冻结在 33 章，永不 resume**（写入封存说明）；ch51+ 续产只在新根发生。

### TRIZ 矛盾消解（Catalyst）

"确定性 StateDB、拒绝 LLM 漂移" vs "LLM 重写中纲升级轴"：不冲突——既有 `generate→audit→人工批准` 通道就是答案：**LLM 提案、审计+人工把守、JSON 是承诺态**。升级轴是预计算可重放的数据工件，权威在批准门不在生成器。只要重生成走该通道、产物落 `config/planning/` 已批准 JSON，漂移哲学不破。直接手写 JSON 进 config 目录才是真漂移。

## Goals vs. Non-Goals

**In-Scope Goals:**
- G1 两份中纲（ch1-20/21-50）升级事件轴重写：非节点章 core_event 全部含升级/揭示/兑现要素；ch21–50 per-entry status 经审计落地；node 章升级语义经 milestone 层供给
- G2 爽感上简写：DRAFT payoff 按 band 下限 + `ensure_payoff_floor` 泛化 + intensity 强转（climax 行为字节不变）
- G3 三个新程序门：动作族配额（validate_plan）、章内近重复（check_prose）、行为反漂移（check_prose）；揭示下限（审计）
- G4 POV 配额 + 对话配额 + 时间锚渲染（数据字段 + 校验 + 提示词各 1 处）
- G5 双 gold set + 旋钮/arc/常量字节冻结 + 对照根封存说明
- G6 新输出根 `D:\AI\novel-condensed-3800-v2` 试产 ch1–50，旧根封存

**Out-of-Scope Non-Goals:**
- 不动 `character_bible.md`/`world_bible.md`（canon，churn 哈希污染对照）
- 不动 `quality_config.json` 旋钮值 / `arc_constraints.json` / `satisfaction.py` 常量（对照基准）
- 不新增 DRAFT beat schema 字段（级联 3800 章 payload）
- 不把门接到 4 个死配置（cross_scene_repeat 等）——参数数字可内联引用，消费者新写
- 不重生成 ch51+ 中纲（V01 其余 9 批 / 全书 128 批，测试批验收后另立项）
- 不 resume 旧根（封存）
- 不复活 full-mode 死管线（gates.py 等）

## Alternatives Weighed

- **A. 照原 brief 表述做"7 个新机制"**：被否（评审推翻 3 处事实）——扩展死配置 = 写无人调的代码；"补 node 章条目" = 与 milestone 硬校验冲突；"canon 变更触发守卫" = 与 load_canon 实际范围不符。
- **B. 最小 4 项（ZoomOut 案：弃语义族门/降 POV 为数据）**：部分采纳——动作族门保留但缩小为 ~30 行 validate_plan 子检查（族分类来自 ch2/5/9 实锤的 4 个动作族，不做通用分类学）；POV 进数据不进独立门。全弃会把"人物扁平/视角摇摆"这两条你的批评漏掉。
- **C. 只重生成 ch1–20（1 份中纲）**：被否（你定 2 份）；且评审证实 ch21–50 整份 inert，不修 status 则 2 份=1 份半。
- **D. 改 bible 加揭示排程**：被否——bible 是 canon，改即 churn 哈希污染 A/B；揭示节奏天然是 `registry.json` clue_plan + 中纲 boundary_note 的数据。

## Key Decisions & Staging for Next Steps

1. **机制面收敛**（ZoomOut+Codebase）：4 数据重写 + 3 新门 + 1 泛化 + 1 审计下限，共 10 个实施点，全部避开 canon 与 schema 级联
2. **对照完整性三件套**（Design B2/B3 + Structural C）：旋钮/arc/常量字节冻结、双 gold set、旧根永不 resume——写进实施清单，缺一对照失效
3. **重生成只走 generate→audit→人工批准通道**（Catalyst IFR）：升级轴权威在批准门；测试批内"人工批准"由你执行（或授权自动批准 + 审计全过放行，需你定）
4. **实施顺序**：① 门与校验（contracts/accept_check/审计，纯代码 + 单测，零数据风险）→ ② 两份中纲重生成 + status 落地 + 审计 → ③ DRAFT payoff band + ensure_payoff_floor → ④ 新根试产 ch1–10 首批 → ⑤ 你验收首批质量再铺 ch11–50 → ⑥ 新根 gold set 人工打分
5. **验收基准**：对照 = 新根 ch1–10 vs 旧根 ch1–10 同章位（升级节点密度、动作族重复率、POV 配额、对话数、payoff 兑现、AI 词密度、钩子分 7 项指标），旧根 290/30 章 AI 词 + ch6 重复段 4 组当病灶基准

## Author Decisions (2026-12-01)

- **Q-批 = 审计自动批准**：中纲重生成后不逐条人工审——`audit_mid_outline.py` 确定性规则全过即自动写 per-entry `status: "approved"`（审计需先补齐新规则：升级阶梯单调性、动作族配额、揭示下限、POV/对话配额，全过=approved；任一失败=保持 unapproved 并回炉重生成）。权威从"人眼"转移到"确定性审计规则集"，规则集本身在实施提交时由作者过目定稿。
- **Q-门 = blocking**：门 A（章内近重复段）与门 B（行为反漂移）做成 accept-check **blocking** 项（过不了不盖章、进 bounded repair 重扩，重扩仍不过按现网 halted 机制落 failure）。已知代价记录在案：ch1–50 里模型反复修不掉近重复/自创行为时会触发 halted（同 ch3 有界修复耗尽的既有路径），靠 repair_rounds 消化；waiver 流不受影响（`payoff_not_ignited` 等既有 waivable 检查与本批新门无关）。
