# Goldfish Annotated Review Report — 简写层地基修复设计

**Target:** `packages/coding-agent/skills/novel-engine/docs/简写层地基修复设计.md` (full file)
**Mode:** 无人值守 EGM 自动裁决（egm-review-loop 自动验收：PROPOSE FIX 一律 auto accept；CONTEST/ESCALATE/DECLINE 记录不阻塞）
**Run:** 2026-12-01（本次任务；取代 2026-11-30 上一 run 的报告）

---

## 轮 1（7 路全跑，全部 completed，无 not-run）

| Reviewer | 状态 | 发现 |
|---|---|---|
| egm-design | completed | 3 Blocker + 6 Major + 3 Nit |
| egm-structural | completed | 0 Blocker + 5 Major + 4 Nit |
| egm-style | completed | 0 Blocker + 4 Major + 11 Nit |
| egm-implementation-readiness | completed | 5 Blocker + 5 Major + 4 Nit |
| egm-codebase-details | completed | 0 Blocker + 2 Major + 2 Nit（12 项事实断言 11 VERIFIED / 1 WRONG） |
| egm-comprehension | completed | 0 Blocker + 8 Major + 6 Nit |
| egm-zoom-out | completed | 0 Blocker + 4 Major + 6 Nit |

### 裁决明细（auto accept）

**PROPOSE FIX（已应用到文档，全部 Blocker + 全部 Major + 有价值 Nit）**
1. design-R1-1（Blocker）：门 A 阴性夹具"ch1–30 无复读章"为错误断言——实测 ch3=13 对 / ch19=1 / ch23=15（ratio=1.0 时间跳回顾型）；阴性夹具改 ch28（实测 0 对）+ 基率记录入"风险与缓解"；≥0.9 段落对标记 suspected_recap，repair 指示删块。
2. design-R1-2（Blocker）：expand 侧无 reset 机制（reset_operation_budget 仅 run 侧）→ 恢复路径定稿：run halted = 既有 reset；expand 门 A/B 未消化 = driver 无初稿全量重扩 + 1 次重试（仿旧根 expand_all.py），halt 三分法入"风险与缓解"。
3. design-R1-3（Blocker）：REPAIR_TEMPLATE 禁止结构删改，修不了门 A/B → 新增 GATE_REPAIR_TEMPLATE + _collect_violations 适配（1.1/1.6/1.7 落测试）。
4. design-R1-4（Major）：审计自动批准洗出 → 无人值守契约：pending_human=0 才放行批次；loader 对被跳章打 warning。
5. design-R1-5（Major）：escalation 谎报死循环 → 生成器显式输出 + 审计从 core_event 重导、不一致/缺失=needs_regenerate；条目 2 次仍败批次挂起。
6. design-R1-6（Major）：门 B 标记词误报 → OQ4 v1 定稿为"标记词且卡外新名词共现"双条件 + 阴性夹具 2（卡内回忆型）。
7. design-R1-7（Major）：G7 无定量阈值 → G7 表（7 指标公式 + 旧根 ch1–10 基线实测值）+ 硬失败判据（任一指标严格劣 OR 门 A/B 未消化 halted >3 章）。
8. design-R1-8（Major）：预算交互未定 → "风险与缓解"预算节（expand 最坏调用构成 vs 16/900s 上限，driver extend-budget；halt 三分法）。
9. design-R1-9（Major）：批次窗口规则跨文件语义 → 1.4 定稿：绝对章号窗口、ch1–50 合并条目集计算、条目写回逐文件。
10. design-R1-10/11/12（Nit，应用）：dialogue_role 裁掉（零 schema 级联硬约束）；band 表 = satisfaction.py 新模块常量 PAYOFF_BANDS（既有常量字节冻结）；非 climax L2 说明入案。
11. structural-R1-1/2/3/4/5（Major，应用）：门 B 规则三处不一致 → OQ4 单一权威措辞；Technical 1.6 测试枚举与 1.7 漂移 → Technical Plan 收敛为范围节（指向 Detailed）；loader 修改补进 Technical 提交 2 头 + 2.2/2.4；OQ 双登记 → "Open Questions"降为前瞻引用（单一事实源=遗留待定定稿节）；新增"风险与缓解" H2。
12. style-R1-1/2/3/4（Major，应用）：门 A 参数出处表述（0.6 巧合同源/12 本门新定/8 与 ngram=4 不引用）；气色 卡内 11→12（实读修正）；ch43 档保留定稿；冻结清单补 gold_set_20/plot_graph（3.1 与 G5 一致化）。
13. style Nits（择要应用）：升级阶梯单调性→升级密度窗口（名实相符）；climax 回归锁指错（既有测试不锁 ensure_climax_payoff → 新增断言）；婴儿带 type 口径三处对齐；插入点表述统一（cognition 之后）；族计数语义定稿（词表命中求和）；生成器 6 字段行格式 + 解析器指认；"5 bible"→"6 份 bible"（load_canon 实读）；TRIZ IFR 括注删除；Q-门/Q-批 首用注释；路径口径统一。
14. impl-R1-1..5（Blocker，应用）：生成器 4→6 字段 + _generate_batch 解析（maxsplit=3→5）+ 两处条目构造点；escalation 字段 schema 定稿（0–3 int、条目顶层、生成器输出 + 审计重导）；POV 校验落点纠正（contracts 无 POV 输入 → 审计 10 章窗口规则，备选 B 修订）；冻结测试测量法 = 钉死 sha256 基线（非 git plumbing）+ satisfaction 按标识符值断言；gold_set 机制落点纠正（load_gold_set 根级 override + viral_loop:148 消费者，drift.py 纯函数不动）。
15. impl-R1-7..12（Major，应用）：门 B 名词算法 = 2-gram 候选 + 词表差集（无 NER）；band 来源；提交 2 标题修正（含 2 个代码文件 + 单测）；CUJ-1 Then 验收测试 test_mid_outline_v01_ch21_50_loads_28；7 指标测量法（= G7 表）；提交 1 测试合成夹具纪律（不得对活文件跑审计写回，--no-write/tmp）。
16. codebase-R1-1/2（Major，应用）：OQ3 基数修正（F004 既有 ch5 隐晦档计入 = 基数 1，"首中间档 ch43"为文档误标——定稿 = 新增 ch9/ch10 两档 → 3）；冻结集 = load_canon 全 6 份 bible 输入（见 CONTEST-1）。
17. codebase Nits（应用）：审计写回 L396-401 → L503–513（全文修正）；sentence_min_norm_len=8 不引用说明。
18. comprehension（全部应用）：新增"管线地图与术语"节（首用定义 beat/判官/AI 词密度/钩子分/head/verdicts/canon_hash/场景扩写卡）；CUJ When 步骤可 trace（driver 序列）；OQ2/OQ3 决策程序 = 定稿值；canon 5 份→列全。
19. zoom-out（全部应用）：POV 窗口校验落审计（YAGNI 纠正）；dialogue_floor 字段裁掉（自证式规则，备选 G4-1 新增）；门 B 机械可实施性（名词算法定稿）；gold_set_20_v2 staging（占位随提交 3、人工打分留观不阻塞）；测试并入 test_audit_decision_rules.py（hermetic harness 复用）+ 夹具仓库内内嵌（不指向封存根）；action_family_quota 防孤儿测试。

**CONTEST（记录，不回改；引硬约束原文）**
- CONTEST-1：硬约束 #1 原文"5 份 bible 全程字节不变" vs 实读 load_canon（runner.py:54–63）哈希 **6** 份 bible（author_intent/character/decision_rules/ending/style/world）+ milestones。裁决：文档/测试按 6 份（= 硬约束的严格超集，冻结 6 份必然冻结 5 份，不违反约束 #1；按 5 份会漏 1 个 canon 输入使对照根启动即报 canon changed）。待人工复核：是否把硬约束 #1 措辞更新为 6 份。
- CONTEST-2：硬约束 #6 OQ3 定稿"前 10 章 F 线索 ≥3 条（F004 中间档落 ch9–10）" vs registry 实读 F004 既有 ch5 隐晦提示档（基数=1，非 0）。裁决：维持 ≥3 目标不变，定稿 = 新增 ch9/ch10 两档 + 既有 ch5 档 = 3；ch43 档保留（新增非替换）。ch5 档在 OQ3 定稿口径中显式计入。待人工复核：≥3 是否应理解为"新增 ≥2 档"（本 run 按"总数 ≥3"执行，结果一致）。

**ESCALATE（记录不阻塞）**
- ESC-1：钩子分跨根对照的判官一致性——旧根 64 verdicts 为历史判官 leaf（含 4/4/2 黄金窗口档与 stage-1 回退档混用），新根同章重判走现行 knob 解析；G7 指标 7 判"不劣于"时按"同判官模型 + 同 prompt_ver"口径，不强制同 knob_set_hash（旋钮冻结保证 knob 解析同源）。判官漂移本身由既有 drift 机制（judge_calibration）监控，非本批验收门禁。

**DECLINE（Nit，记录不改）**
- 列表符号三套并存（`*` / `*   ` / `-`）；Technical/Detailed 双节 40% 重述（已由"Technical 收敛为范围节"缓解，未全删——Detailed 保持逐文件权威）；个别行号引用近似（ch6 闪回 L63→L62 已在夹具行注明实测值——**R5 复核更正：实测 = L63，"L62" 为 R1 误记，R4 曾一度对齐到 L62，CAP 轮已全部回正 L63**）。

### 轮 1 后文档状态
- "Open Questions" 4 项全部定稿 → 「遗留待定 → OQ1–OQ4 定稿」单一事实源（OQ1 族词表+上限 3、OQ2 POV≤4/10ch + 对话≥2/ch、OQ3 F 线索≥3 + F004 ch9/ch10 定稿文本（已过全部确定性审计路由实测）、OQ4 门 B v1 权威措辞 + 夹具）。
- 新增"风险与缓解"节、备选 G4-1（dialogue_floor 裁掉）、备选 G4-2（F-anchor 进 ch9–10 boundary_note 不可行——_check_f_anchor 锚点命中 4 词在 ch1–20 全不可写：跨界 stage-1 锁定至 ch20，线粒体/活化氧/地球 无 stage-1 解锁规划且属机制真语汇；OQ3 计数改读 registry clue_plan，普通 boundary_note 承载揭示措辞，两路都不撞审计路由）。
- G7 表 = 7 指标公式 + 旧根 ch1–10 实测基线（payoff 5/10、族 9.8/章、婴儿 POV 8/10、对话 1.8、AI 词 8.0/章、钩子 2.9）。


---

## 轮 2（7 路全跑；0 新 Blocker；R1 修复全部验证 clean）

| Reviewer | 状态 | 发现 |
|---|---|---|
| egm-design | completed | 0 Blocker + 2 Major + 3 Nit（R1 修复验证 clean） |
| egm-structural | completed | CLEAN |
| egm-style | completed | CLEAN |
| egm-implementation-readiness | completed | CLEAN |
| egm-codebase-details | completed | 0 Blocker/Major（12 项事实断言全 VERIFIED） |
| egm-comprehension | completed | CLEAN |
| egm-zoom-out | completed | CLEAN |

**R2 应用修复（auto accept）**：G7 表重排（指标 5 = payoff 兑现深度，与指标 1 异源；行 2 OQ1 族词表重指；行 4 "不劣于旧根"；ESC-1 移除）；1.4 揭示下限 registry-only；L13/L80/L116 陈旧引用；L14 driver/band/L2/现网定义；CUJ1 扩到 ch1–50；AI 词基线改可复算 274/30=9.1。

**R2 追加定稿（本轮新增 OQ 项）**：OQ5 升级密度窗口分级标记词表（32 词全 2 字词，落 `action_family_quota.json` 两键）+ OQ6 门 B 算法细化（v1 版：卡内词表/共现窗口/通用词表 2 键 91 词内联/判定式 + 3 夹具）。

**轮 2 判定：非 clean（OQ5/OQ6 追加 + R2 修复应用）→ 进轮 3（自动裁决）。**

---

## 轮 3（7 路全跑；Design/ZoomOut 各 1–2 Major，其余 CLEAN）

| Reviewer | 状态 | 发现 |
|---|---|---|
| egm-design | completed | NOT CLEAN：2 Major（expand 侧 failure.json 语义；3.4 数据依赖残留）+ 1 Nit（120s 超时陈旧值） |
| egm-structural | completed | CLEAN |
| egm-style | completed | CLEAN |
| egm-codebase-details | completed | CLEAN（R2 6 项事实断言全复现） |
| egm-comprehension | completed | CLEAN |
| egm-zoom-out | completed | 1 Major（`--merge V01` 扫到 ch51+ 批外文件误触发 POV 缺失） |
| egm-implementation-readiness | completed | R2 修复验证 CLEAN |

**R3 应用修复（auto accept）**：
1. failure.json 语义定稿——expand 侧**质量** halt（门 A/B 未消化）**无** failure.json（`mark_verified` 拒绝即止，driver 记 un-digested 清单）；**配额** halt 才写 `failure.json`（`reason=quota`，`runner.py:1096–1100`），唯一续跑 = 下日历月配额重置（L58/L63/3.4 三处同口径）。
2. 读超时 120s → 实读 `expand_run._llm` httpx `read=300`（300s）。
3. 3.4 步骤序重排：run --end 10 → ch1–10 逐章 expand → 7 指标 checkpoint（扩写完成才出数）→ run --end 50 + ch11–50 expand → FOUNDATION_REPORT。
4. `--merge <vid> <start> <end>` 章范围化：只取章号 ∈ [start,end] 条目，ch51+ 批外旧条目排除（防 POV 缺失/批次挂起误触发）；违例窗口仅 `escalation=0` 条 needs_regenerate。
5. G4-2 "laundering" 注释 + G7 行 1/行 6 门禁判据（同章位 ch1–10 基线 8.0）+ OQ5 两键同文件 + ch11 阴性夹具实跑验证。

**轮 3 判定：非 clean（R3 修复应用）→ 进轮 4（自动裁决）。**

---

## 轮 4（7 路全跑；Codebase 1 Major + 4 Nit，ImplReadiness 1 Major + 3 Nit，Structural 1 Major + 2 Nit，其余 CLEAN/已裁决）

| Reviewer | 状态 | 发现 |
|---|---|---|
| egm-design | completed | 3 Major（L134 步骤序陈旧 / OQ6 字面 2-gram vs ch11 夹具矛盾 / 指标 7 零 verdict 路径未定义）+ 1 Nit |
| egm-structural | completed | 1 Major（L134 3.4 摘要陈旧 + driver/g7_metrics 未钉）+ 2 Nit |
| egm-style | completed | 1 Major（OQ6 中间版停用表示例失真）+ 3 Nit |
| egm-codebase-details | completed | 0 Blocker/Major 事实（8 项全 VERIFIED）；算法缺口 1 Major（OQ6 字面 any-2-gram 在 ch11 虚词 bigram 上误报）+ 1 Nit（"整句"过度声明） |
| egm-comprehension | completed | CLEAN + 2 Nit（L223 缺 escalation_markers 键；OQ5 "2–4 字词"→2 字词） |
| egm-zoom-out | completed | CLEAN + 1 Nit（Technical L134 箭头链缺 expand 步） |
| egm-implementation-readiness | completed | 1 Major（指标 3 数据源 + 主 POV 规则未钉）+ 3 Nit（ch6:62 行号 / test_g7_metrics 用例 / g7_metrics 未入提交 3 文件清单） |

**R4 应用修复（auto accept）**：
1. **OQ6 定稿 v2**（本轮核心）：候选窗口 = 标记词后**从句段**（至首个 ，/。/！/? 或换行，且 ≤12 字）；候选词提取 = 虚词字符集（43 字）分段 + **偶数位 2-gram**；停用表 2 键 91 词 → **4 键 225 词**（`generic_env`/`abstract_noun`/`body_part`/`setting_object` 全内联）；三夹具全量实跑锁定（ch6:63 阳 fired={情景}；ch10 阴 无标记词；ch11 阴 fired={}——陶罐/粟米 全卡内、半碗 不产生候选）。**v1 字面 any-2-gram 规则在 ch11 虚词 bigram（里的/碗粟/米眉）上误报，v2 为夹具驱动重定稿。**
2. L134 钉定 driver（`D:\AI\novel-condensed-3800-v2\driver.py` 不进仓库）+ `g7_metrics.py` [Create, 提交 3 §3.5] + 步骤序与 Detailed §3.4 对齐。
3. G7 行 3：指标 3 数据源 = `场景扩写卡.json`（两根同位），主 POV = scenes[].pov 多数（平票 = 非婴儿）；中纲 pov 仅服务 1.4 审计。
4. G7 行 1/5 方向列 = 设计目标 + G7 门禁 = 不劣于旧根（行 3 补"POV 越少越优，不劣 = ≤8"口径）。
5. 门 A detail 定稿格式（para 对 + ratio + suspected_recap，起始句文本不入 detail）；L212 修复节 failure.json 语义改"expand 侧质量 halted 无 failure.json"。
6. §3.5 新增：`g7_metrics.py` 纯函数模块 + `hard_fail(table) -> dict`（机器可读原因列表）+ 零 verdict preflight + `test_g7_metrics.py` 合成根单测用例定稿。
7. OQ5 全表 32 词（实数修正）；1.3 补 `escalation_markers` 键；门 B 术语统一 CJK 2-gram；ch6 阳性夹具行号 63↔62 对齐（R4 定为 L62，R5 复核见下）。

**轮 4 判定：非 clean（R4 修复应用）→ 进轮 5（自动裁决，5 轮上限）。**

---

## 轮 5 = CAP 轮（3 路窄域验证：Design/Codebase/Structural；上限规则：结果照录、残留 accept-and-proceed，循环终止）

| Reviewer | 状态 | 发现 |
|---|---|---|
| egm-design | completed | **无新 Blocker/Major**；1 Minor（ch6 行号 62 应为 63，标注级）+ 4 Nit |
| egm-codebase-details | completed | CLEAN：4 项事实全 VERIFIED（spec=None 静默降级路径 runner:1111–1121 + expand_run:370/443；verify 子命令；OQ6 v2 ch11/ch6 夹具独立复现；hard_fail dict 无 bool 残留）+ 1 Nit（L286 双模块引用） |
| egm-structural | completed | 1 Major（L31 首提 ch6:63 未同步——经实读该行 R4 前已是 63，R4 只改了 L209/L249，无残留）+ 2 Nit（"33 词"实数 32；行 3 不劣口径） |

**CAP 轮应用（上限规则：全部记录 + 事实性更正直接应用）**：
- M1（Design/Structural 同案）：R4 把 ch6 阳性夹具行号对齐到 "L62" 系**事实错误**——grep 实读 `expanded_draft_ch0006.md` 闪回句在 **L63**（L62 为空行）。L209/L249/L302/L304/L31 全部回正 **ch6:63 / 实测 L63**。（夹具字符串本体不受影响，纯标注更正。）
- N1（Structural）：OQ5 "全表 33 词" → **32 词**（L1=11/L2=11/L3=10，实数）。
- N2（Design）：OQ6 4 键 225 词理由改"语料级保守覆盖"（ch11 夹具在 2 键表下本可通过，4 键为跨章保守选择）。
- N3（Design）：`g7_table` 输出显式含 `zero_verdicts` 字段，`hard_fail(table)` 为纯函数仅读 table。
- N4（Design，记录不改）：零 verdict preflight 仅 ch1–10（= G7 门禁范围）；ch11–50 spec=None 不可达（V01 覆盖 1–316，断档必在 ch1 先炸 → preflight 拦停整批），接受。
- L286 双模块引用（Codebase Nit）：`runner.py:1111–1121` → spec=None，`expand_run.py:370/443` 门跳过 judge/verdict。

## 循环终止（auto-arbitration）

**判定：5 轮上限达成，CAP 轮 0 新 Blocker/Major → 收敛，accept-and-proceed 进入 Phase 2。**
残留记录（不阻塞，实施时对照）：M1/N1/N2/N3 已全部应用；N4 接受；CONTEST-1/2、ESC-1 维持 R1 记录；R5 后文档 tag = #0764（308 行）。
**轮 1 判定：非 clean（5 Blocker 全应用）→ 进轮 2（自动裁决策略）。**
