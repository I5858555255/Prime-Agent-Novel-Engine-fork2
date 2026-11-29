# EGM Review Report — 公开提示词学习与前期留存设计

*   **对象**：`packages/coding-agent/skills/novel-engine/docs/公开提示词学习与前期留存设计.md`（Status 保持 Proposed，评审只改文档不改状态）
*   **模式**：无人值守自动裁决（PROPOSE FIX → 自动应用；CONTEST/ESCALATE/DECLINE → 记录不阻塞；5 轮 cap 或 2 连续 clean 轮收敛，cap/churn 时 accept and proceed）
*   **评审组**：design_critic / structural / style / implementation_readiness / codebase_details / comprehension / zoom_out（7 路 × 5 轮）
*   **findings 存档**：`C:\Users\ZHANG\.t3\scratch\2026-11-30-egm-review\findings{-r2,-r3,-r4,-r5}\*.md`
*   **日期**：2026-11-30

## 收敛轨迹

| 轮 | 结论 | 新 Blocker/Major | 处置 |
|---|---|---|---|
| R1 | NOT CLEAN | 多路 Major（D2 时序、归档重导出、knob 登记位置、mark_verified reason 缺失等） | 全批 PROPOSE FIX 应用 |
| R2 | NOT CLEAN | 少量 Major/Nit（`--as-is` 缺位、D2 step 重排、C7–C11 措辞） | 全批应用（含全文件重写一次——早期批量编辑损坏后重写收口） |
| R3 | NOT CLEAN | 1 Major（L139 行号引用陈旧等 11 项） | 全批应用 |
| R4 | NOT CLEAN | 1 Major（M-r4-1 婴儿章边界复核措辞缺决策规则；codebase 数据级 Major「月龄依据句与实跑 story_day 相反」） | 全批应用（4 处边界点统一「章号约定 ch1–30，复核降级 sanity check 不改变判据」+ story_day 数据翻正） |
| R5（cap） | NOT CLEAN（7/7 均 NOT CLEAN，0 Blocker） | 廉价项已修；churn 型重复项按 cap 规则 accept-and-proceed | 见下 |

**收敛判定**：5 轮 cap 到达。R4→R5 无新增 Blocker；R5 全部 Major 在 cap 裁决时点已廉价修毕（下表），剩余为跨轮重复出现的 churn 型措辞（月龄依据句多站点重述、G 行超长等），按任务规则「cap 时默认 accept and proceed，不追问」。

## R5 逐路裁决（cap 轮）

| 路 | Verdict | 发现 | 裁决 |
|---|---|---|---|
| design_critic | NOT CLEAN | M1「4/4/2 在 ch1–4 路径是软指标非门禁」ESCALATE；M2「L371 引用不存在的 manifest `expanded_draft` 哈希字段」；N1 成本行漏 continue/repair 轮 | M2 上批已修；M1 廉价诚实化修复（L38/L42/L125/L199/L343/L383 六处「判官钩子维保证」→ 软指标+门禁说明）；N1 已修（L264）；M1 的 ESCALATE 实质 = 设计已记录的 Q2 作者决策（软指标），记录不阻塞 |
| structural | NOT CLEAN | 1 Major（L263/L300/L392 残留「ch30→31 跨月龄」旧措辞） | 已修（三处与 L104 收口一致） |
| style | NOT CLEAN | 4 Major（月龄依据 5 处重述、sanity 谓词不一致、G7 无数字下限、step 8 与 step 6 矛盾）+ 6 Nit | sanity 谓词与 step 8 矛盾、G7 数字下限（L42/L198/L383 `<29 处` 与 `<9.7/章` 两条件）已修；「月龄依据 5 处重述」为 churn 型，accept-and-proceed 留痕；其余 Nit（行超长/术语锚定）accept 留痕 |
| implementation_readiness | NOT CLEAN | 3 Major（「ch30→31」残留 3 处；D1 waiver 文件生成规则未定死；工作树已含 A/B1 代码与提交顺序叙事冲突 ESCALATE）+ 3 Nit | 第 1 项已修；第 2 项已定死（L366：全 waivable → 自动生成 `audit/reexpansion/waiver_chNNNN.json` stamp-through；含 non-waivable → BLOCK 走 R1 回退）；第 3 项 ESCALATE 裁决：不 revert——B1（canon 变更）与 B2（migrate-canon/unverify）同属 commit B 原子落地，「canon 已改而迁移命令不存在」的中间态不单独提交、对使用方不可见；Nit 行号锚点已修 |
| codebase_details | NOT CLEAN | 2 Major ESCALATE（同 ImplReady #3；提交 A 交付物已落地属 plan-state 陈旧）+ 2 Nit（行号漂移 2–39 行、L115「批次为 30 章窗口」不精确） | ESCALATE 同上裁决；行号漂移已修（`expand_run.py:359→:398`、`L65-76→L67-80`、`L374→L413`、`export.py L295→L297`、资源行标注「提交 A 后行号」）；L115 已修（中纲 30 章批次文件粒度 vs `plan_batch=10` 区分） |
| comprehension | NOT CLEAN | 1 Major（L104「0–3 月龄带」平凡真自矛盾）+ 4 Nit（L153/L139 前向引用、L371 `expanded_draft` 子句、L343 trial 调用方） | Major 已修（4 处统一为「ch30 的 `story_day`=33 天未跨主角 3 月龄认知边界」可执行谓词）；4 Nit 全部已修 |
| zoom_out | NOT CLEAN | 1 Major advisory（retention_window 平面暂无生产消费点，Q4=b 作者决策）+ 4 Nit | Major 记录（Q4=b 已记录的作者决策，窗口平面为 trial/telemetry，非验收门禁——L343/L125 已写明）；Nit 行号/plan-state 已修；`retention_window.json` 的 `version` 字段无消费者——YAGNI 留痕（字段保留供后续消费，不删，schema 兼容） |

## 累计裁决统计（R1–R5）

*   **PROPOSE FIX 应用**：R1 ~20 项、R2 ~15 项、R3 11 项、R4 6 项（含数据翻正 1 项）、R5 17 项——全部落入文档与代码树。
*   **ESCALATE 记录不阻塞**：3 项（Q4=b retention 平面消费点、Q2 4/4/2 软指标性质、工作树代码先于提交边界落地）——均已有作者/任务决策依据或提交顺序化解，无人工决策点。
*   **CONTEST/DECLINE**：1 项（R4 月龄依据句与实跑 `story_day` 数据相反——codebase 以 `manuscript.sqlite3` 实查 ch1=0…ch30=33 天翻正文档表述）。
*   **churn accept-and-proceed（cap）**：月龄依据多站点重述、G 行超长、术语锚定类措辞——不影响可执行性，不修。

## 文档终态检查（cap 时点）

*   4 处边界站点（L19/L104/L263/L392）措辞一致：边界判据 = 章号约定 ch1–30；sanity check 仅用已提交 ch1–30 数据、可执行谓词「ch30 的 `story_day`=33 天未跨 3 月龄认知边界」、不改变判据。
*   旧错误表述残留 0（`ch30→31 跨月龄` / `gap_days 备查` / `manifest 记录 expanded_draft 哈希` / `expand_run.py:359` 全文 0 命中）。
*   D2 8 步序列每步含输入/输出/失败处置；C1–C11 每项含文件+改动+测试；B1/B2 含精确文本；A 项含精确追加内容。
*   G7 验收全部可机器复算（grep 口径 + 数字下限）。
