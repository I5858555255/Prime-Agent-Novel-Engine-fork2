* **Author:** I5858555255
* **Date:** 2026-11-29

## Overview

`D:\AI\Prime-Agent-Novel-Engine-fork2\新建文件夹\` 是一批**公开收集**的网文写作提示词与参考资料（3 个子文件夹，约 90KB 文本 + 24MB PDF + 3MB DOCX）。本项目的定位是：**学它的"使用方式"（分层文风描述法、爽点公式结构、叙事单元切分、描写公式、AI 词黑名单），用我们自己的语言把适配本项目的部分融入 bible 与提示词；明显冲突或重复的条目降级到 `docs/` 收录，并逐条写明理由。** 不照搬原版文字。

核心结论（7 路 Goldfish 评审一致）：这批材料里**真正有增量价值的只有一块**——引擎目前没有"可操作的文风层"（`bible/style_bible.md` 只有 7 行抽象品味描述，无 语气/用词/句式/段落密度 维度，无 AI 词黑名单，无段落密度规则）。其余的"爽感公式 / 叙事单元 / 人物一致性"引擎**早已用更强的确定性机制实现**（payoff beat、milestone/volume、StateDB、REVIEW 8 维），照搬只会重复造轮子或引入 LLM 漂移——而 README 明确拒绝了漂移。

## Analysis

### 方法 vs 内容：必须切开（最大风险点）
猫腻材料（`1,剧情扩写-猫腻文风.txt`）的**价值是它的 5 层描述结构**（语气/用词/句子结构/句式/节奏张弛），不是它填进去的内容。它的填充内容与本项目 canon **方向相反**：猫腻 = 诙谐幽默、现代古雅融合、引入内心独白/插叙、"1~2 句为一段"；本项目 = 谨慎算计式独白（`style_bible.md`）、"不靠内心独白堆砌"、"避免连续超过 3 段纯描写"（`export.py` 爆款块）。
因此：**5 层骨架作为可复用模板保留（进 docs / 模板层，不动 canon）；每层的具体取值必须从我们自己的三个爆款权威源重新推导**——`export.py:58-70` 爆款块、`quality_judge.py` 爽点/钩子/压抑三维、`config/quality_config.json` 阶段旋钮。丢弃猫腻的独白/插叙/1~2 句条款。只把"填好的内容层"写进 `style_bible.md`（唯一会触发 canon 哈希变化的部分）。

### 文风是唯一真增量，且必须走 文风指南.md 通道（代码审计确认）
`文风指南.md`（= `style_bible.md` 导出）是**唯一在全部扩写路径都可见的文风文本**：外部扩写包、内部 `expand` 初稿、continue 续写轮都从 materials 注入它。而 `export.py` 的爆款块在 continue 轮会被切断（materials 从 `## 全书设定.md` 起截，`expand_run.py:204-206`），三个 REPAIR 模板完全没有 materials 占位。所以**描写公式、爽点间隔的量化规则应写进 `style_bible.md`/文风指南**，而不是只塞 EXPANSION 块。注意：`SAT_REPAIR_TEMPLATE`（`expand_run.py:65-76`，temp 0.5、整章重扩）是当前 4 个 WAIVED 章走的路径，它**没有**文风素材占位——新加的描写公式恰好会缺席在最需要它的地方，需给 SAT_REPAIR 补一个风格摘录占位。

### AI 词黑名单 = 软指引，绝不能进程序检查
猫腻的 仿佛/像/似的/心中充满了/构成了 黑名单，**只能作为 文风指南.md 里的软性建议**。绝不能加进 `accept_check.py` / `concept_unlocks.json`：① 像/仿佛 在合法修仙正文里极常见，硬禁会淹没 BLOCK；② 会破坏 30 个已提交章的复检；③ 本项目的禁用词权威是冻结的（cognition-boundary + stage terms + INFANT_SELF_AWARENESS），扩写/润色共用。证据：30 个扩写草稿里这些词共命中 **290 处（约 10 处/章）**，说明它们确实高频，但正是要用软指引引导改，而非硬阻断。

### 描写公式与爽点间隔：裁剪 + 限定范围
带记忆材料（`1,剧情扩写-带记忆.txt`）的 28 条描写公式里，多数对"凡人 + 雾村 + 婴儿视角"这本书是无效重量（天气/动物/梦境公式用不上）。**取 ~6 条**（打斗、对话、环境五感、心理、伏笔、场景过渡）。章纲（`章纲-001.txt`）的"爽点间隔 800-1000 字 / 每 500 字新情节"是**唯一真正的新维度**，但婴儿视角章节（吸氧证道 V01 的 ch1-30，观察类 beat 上限 30%）满足不了 800-1000 字小爽间隔，**必须限定到"非婴儿章"**，否则会在感知层章节上触发 SAT_REPAIR 死循环、放大现有 4 个 waiver 的失败模式。

### "爽感公式/叙事单元融入 plan" 基本是重复造轮子（YAGNI 结论）
DRAFT 已 1:1 编码爽感公式（`prompts.py:86-89` payoff beat: type/release_of/trigger/intensity + 高潮章前置到场景前 1/3 + "负面情节不得悬置超 1 场景"）；EXPANSION 已有 爽点前置/打脸节奏/钩子强度（`export.py:65-70`）；SAT_REPAIR 已把它操作化。`大纲-001.txt` 的**八要素/十序列是整书幕级框架，与已锁定的 988 章 吸氧证道 弧线 + milestone 系统冲突，直接排除**。不要给 PLAN JSON 加新字段——那会级联到 `validate_plan`（`contracts.py`）+ `test_contract_prompt_consistency.py` 的最小 fixture + 3800 章已提交 payload，代价与收益不成正比。

### 降级项（学不到适配点，进 docs，逐条写理由）
- `生成人物.txt` / `生成随机人物关系.txt` / `生成剧情灵感.txt`：随机生成工具，与既定 canon（陆烬/陈老根 等已定角色 + character_registry 纪律）冲突。用户明确指示忽略。
- `图谱形成边的提示词.txt`：LLM 关系图谱 vs 项目"拒绝漂移"的 StateDB 确定性检索设计哲学直接冲突。
- `废才 1.0/2.0`：交互对话流不适用；2.0 的"8 方面一致性"与现有 REVIEW 8 维**近似但不等同**（REVIEW 是 8 个 JSON 布尔检查 canon/causality/knowledge/continuity/coverage/foreshadow/expandability/boundaries，查 condensed JSON；废才 2.0 是 4 组各 2 项的散文层检查）——降级时**写清这个区别**，别写"重复"。
- `细纲提取师/节奏提取师/网文章节分析师`：章节分析输出范式，引擎已有 8 维 REVIEW + 扩写验收，不重复造分析层。
- `润色提示词.md`（伪代码编辑逻辑，与引擎 REPAIR/`synonym_repair` 机制重复）+ `剧情扩写-002.txt`（扩写提示词家族的变体）：降级。
- `宝剑网文教程_精华主题.pdf`(24MB) / `【矛盾和冲突】.docx`(3MB)：**不入库**（无 git-lfs，24MB 进历史是永久膨胀），保留在外部/被 gitignore 的本地目录，只做提炼。

### 工程事实（纠正原假设的错误框架）
原假设说"迁移 identity 让 30 章哈希链保持有效"——**框架错了**。已提交章的哈希链（`chapters.hash` = digest(payload)、`parent_hash` 链）**不含 canon_hash**，canon 变更从不会破坏链；verdict 绑定 `prose_sha256 + knob_set_hash`，也从不绑 canon。canon 守卫（`runner.py:74-87`）挡的只是**下一次 run 过不了守卫**。真正的"迁移"是一段**元数据级新代码**（`--migrate-canon`）：断言预算未变、把旧 `canon.json` 快照到 `audit/canon/<old_hash>.json`、写 `previous_identity_<old>`、重写 `identity`——不动 chapters/verdicts/knobs/exports。**但有两个次生代价原假设漏了**：① 迁移后 ch1-30 是旧 canon 导出的，`export.py` compact 归档会因"shared canon differs"永久报冲突，必须**重新导出 ch1-30**（或把它们排除出 compact 归档）；② 全书在 ch31 处出现**两个文风 regime 的接缝**，而 8 维 REVIEW（纯逻辑）与 3 维判官（爽点/钩子/压抑，风格无关）**都测不出风格连续性**——这条接缝没有任何门禁能发现。
另：`style_bible.md` 在**源码树**（`runner.load_canon` 读 `source/bible/*.md`），编辑的是这份；`mid_outline_*.json` 容忍读取，**无需重新生成**。
## Open Question: 前期留存——爽感之外，ch1–4 是否够"抓人"

这是进 egm-draft 前作者要求先想清楚的问题：**一本爆款书，前期章节的设定是否足以让读者"想续读"？其中涉及爽感，但不该只有爽感。** 用引擎数据（非感觉）回答。

**引擎已建模"续读欲望"，且不止爽感**：判官三维 = 爽点/钩子/压抑（`quality_judge.py`）；arc 还带 `hook_density`（5 章窗口 ≥4 钩子、占比 0.4）+ 伏笔 8 维。"不只有爽感"在机制上是存在的。

**但前期数据确实欠火候（ch1–4 证据）**：
- ch1–4 场景卡 payoff beat **全为 0**——引擎把第一个爽点押在 ch5（`arc.climax_at=[5,10,15,20]`），前 4 章读者吃不到任何爽点兑现。
- ch1–4 章末全是**氛围式收束**（"消失在迷雾""安睡、木牌挂门边""木牌投下摇晃暗影"），按判官自己的 rubric（钩子 0 = "日子依旧平静"类弱钩子）会踩弱钩子区。
- Stage-1 旋钮（爽点3/钩子3/压抑2）对黄金开篇窗口 **无前置加码**——ch1–3 本该是全书最激进的留存设计，却给整段 Stage-1 一个平的 3/3/2。

**判断**：前期"拉住读者"是这批章的真实短板，且是**结构问题不是文风问题**——修它要动**数据/canon 层**（ch1–3 补早期 payoff beat + 强钩子收尾 + 提高前期旋钮档位），比提示词层重得多，牵动已锁定的 128 份中纲 + `story_arc` + `quality_config.json`。它**超出本次"学文风"的范围**，应单列。

## Goals vs. Non-Goals

**In-Scope Goals:**
- 学猫腻 5 层**方法**，把**重新推导后的**可操作文风层（语气/用词/句式/段落密度 + AI 词软黑名单 + 描写公式 ~6 条 + 爽点间隔量化）写进 `bible/style_bible.md` → 自动进每章 文风指南.md。
- 给 `SAT_REPAIR_TEMPLATE`（及可选 REPAIR_EXPAND）补一个风格摘录占位，让重扩路径也拿到新文风素材。
- 把 爽点间隔 / 描写公式 限定的量化规则落进 EXPANSION 块（`export.py`）与 文风指南，范围限定"非婴儿章"。
- 降级项逐文件写理由进 skill 级 `docs/参考方法-*.md`；大 PDF/DOCX 保持外部。
- 新增 `--migrate-canon` 元数据迁移命令 + 测试（30 章 verify 仍过、ch1-30 导出包在迁移后仍有效或明确重导出）。
- 新 docs 全部登记进根 `README.md` 文档指引 + 修 `SKILL.md` 目录树。

**Out-of-Scope Non-Goals:**
- 不把猫腻内容（诙谐基调/独白/插叙/1~2 句段）填进 canon。
- 不给 PLAN / DRAFT JSON 加新字段（爽感公式已有更强实现，八要素/十序列与锁定弧线冲突）。
- 不把 AI 词黑名单进 `accept_check` / `concept_unlocks`（保持冻结权威）。
- 不造 LLM 关系图谱、不造随机角色生成器（与 StateDB 确定性设计冲突）。
- 不重标定判官旋钮（旋钮集 hash 内容无关，冻结即可；只允许新增不删除）。
- 不把 24MB PDF 入库。

## Alternatives Weighed

- **A. 替换全书文风为猫腻式**：被否。与既有 爆款 canon 与判官标定基准直接冲突，已完成的 30 章 26 PASS/4 WAIVED 验收基准失效。用户已选"丰富爆款描述"，即保留方向。
- **B. 猫腻与爆款双轨并存（按章/卷选风格）**：被否。判官按现风格标定，双轨会让 文风指南.md 自相矛盾，扩写 LLM 收到冲突指令，风格漂移。
- **C. 只把 5 层方法 + 黑名单降级到 docs，不进生产链路**：被否（用户明确要"融入"）。但其中"骨架进 docs/模板层、不动 canon"的**拆分**被采纳——只有填好的内容层才进 canon。
- **照搬 28 条描写公式 + 八要素 + 十序列**：被否。重复造轮子 + 引入漂移 + 婴儿章不可满足，YAGNI。只取裁剪后 ~6 条 + 爽点间隔一个真新维度。
- **手工改 `manuscript.sqlite3` 的 identity 行**：被否（对提交栅栏做未测、不可审计的手术）。改为新增 `--migrate-canon` 命令。

## Key Decisions & Staging for Next Steps

1. **方法与内容分离**（`egm-inventive-catalyst`）：5 层骨架 = 模板层（docs/模板，不动 canon）；填好的内容 = canon。学技术不折腾 canon，改方向才折腾 canon。
2. **两级两段交付**（`egm-structural` + `egm-design`）：先把**无 canon 影响**的提示词/docs 工作（EXPANSION 块、文风指南软指引、降级 docs）做成绿色独立提交；`style_bible.md` 内容层 + `--migrate-canon` 是**独立、显式迁移**的第二个提交，依赖前者验证通过。
3. **验收基准**（`egm-zoom-out`）：1-30 章是迁移**前**的产物，对变更不作数；证明价值的样本必须是 ch31+ 在新 canon 下跑出的章。写进完成标准。
4. **canon 变更的次生代价写明**（`egm-design`）：① 迁移后 ch1-30 需重导出或排除 compact 归档；② ch31 文风接缝无门禁可测——要么接受、要么加一个风格连续性观测项。
5. **旋钮冻结**（`egm-design`）：canon 变更不改 `quality_config.json` 已有 knob_set（hash 内容无关，改了就静默 re-baseline 26 PASS）；需要新档位就**追加**不替换。
6. `/egm-draft` 将把本 brief 的 "Alternatives Weighed" 原样带入正式设计文档；下一轮迭代需补：每层文风取值的**具体文字**（语气/用词/句式各填什么，从三权威源推导）、`--migrate-canon` 的精确接口与测试断言、docs 注册清单。
