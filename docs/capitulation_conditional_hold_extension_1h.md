# #13 / #14 出场侧：到期时按篮子浮盈亏符号「条件延长持有」（capitulation_conditional_hold_extension_1h）— 2026-11-30 — 先验否决；非先验「赢家延长 12h」弱观察 → 影子 #30 / #31

- 查重（中英文同时检索 docs/STRATEGY_FORMULAS.md、docs/*.md、1,636 个 output/research_*.csv、记忆：条件持有 / 延长持有 / 浮亏延长 / 赢家延长 / conditional hold / hold extension / extend loser / let winners run / time-exit extension）：
  #13 / #14 已测固定持有 12–96h、单币 / 篮子止损、收复 f×跌幅目标离场、DVOL 回落离场、回吐（追踪）保护、持有中再触发延长、入场延迟 / 分批、权重、仓位、对冲、maker、体制、P&L 乘子；
  **没有**「只在原定到期那一根按篮子浮盈亏符号决定是否再持有 E 根」的测试（与追踪 / 回吐不同：不看峰值、只在到期点做一次二元决定）。
- 预注册（任何 PnL 之前锁定，scratch/capext1h/PRE_REGISTER.json，sha256 `0a3fcf01751075b7319611c996309439de3736c91d759b097ae80b629bb71257`，06:04 PST）：
  - 书：B13 = 投降（篮子 24h 对数收益均值 ≤ −10% 且 ≥ 7/8 下跌），H = 24；B14 = 投降 ∪ ETH DVOL z168 ≥ 3，H = 48。等权做多 8 币永续，下一根开盘吃单，不重叠。
  - 决策量：`cum = Σ w (C_{e+H−1} − O_e)/O_e`（到期前一根收盘，开盘离场前已知，无前视）。
  - 规则：Lfix_E（cum < 0 则持有到 e+H+E）、Lbe_E（cum < 0 则继续持有，首个 cum ≥ 0 收盘后开盘离场，最迟 e+H+E）、Wfix_E（cum > 0 则持有到 e+H+E）；E = 12 / 24 / 48 → 18 格。
  - 先验 B14_Lfix_E24（均值回复未完成就多等一天；48–72h 平台），回退 B13_Lfix_E24。通过条件：8 切片 ≥ 7/8 不差于同脚本基线（含 OKX post 与 Gate post）、压力费 OKX 三段同向、E12/E48 邻域同向、随机延长安慰剂分位 ≥ 0.9；改默认另需 post 逐月 ≥ 6/9 两所更好。
- 数据：OKX 官方 1h 永续 d8 2022-01-29 → 2026-11-29 20:00 UTC（42,374 根）、未调参 new8 OKX 官方 1h 永续、Gate 官方 1h 永续 d8 2025-09-24 → 2026-11-29；官方资金费；Deribit 官方 DVOL（本轮用公共接口 `get_volatility_index_data` 补到 2026-11-30，与旧文件重叠 142 根最大差 0.23）。
  切片：train（深历史未见，2022-02-15 → 2024-10-21）/ test（→ 2026-03-05）/ post（→ 2026-11-29）；Gate gate_all / post。费用：吃单 5.1 bps / 边 + 资金费；压力 15.1 bps。
- 结果（真实费，每笔净 bps；OKX d8 train / test / post · new8 train / test / post · Gate all / post）：
  - 基线 B14 H48：217 / 185 / 191 · 213 / 180 / 304 · 150 / 191（58 / 38 / 14 笔）。基线 B13 H24：194 / 211 / 255 · 251 / 137 / 320 · 174 / 255（28 / 18 / 3 笔）。
  - **先验 B14_Lfix_E24：158 / 171 / 132 · 132 / 174 / 256 · 112 / 133 → 0/8，否决**（压力费同向，Sharpe 0.89 / 1.15 / 1.17 vs 1.26 / 1.47 / 1.79）。Lfix / Lbe 在 B14 全部 E 都差于基线：亏损单继续跌，「多等一天」不是均值回复。
  - 回退 B13_Lfix_E24：195 / 269 / 254 · 229 / 219 / 320 · 317 / 255（new8 train 差；post 3 笔无亏损单，无法检验）；随机延长安慰剂分位（OKX train+test）0.72 < 0.9 → 否决。
  - **非先验 Wfix_E12（到期浮盈 > 0 再持有 12h）**：B14 221 / 201 / 327 · 214 / 273 / 481 · 227 / 328（8/8 不差，Sharpe 1.28 / 1.53 / 2.43 · 1.22 / 1.91 / 3.21 · 1.43）；B13 220 / 256 / 418 · 288 / 197 / 484 · 279 / 418（8/8）。压力费同向。Wfix_E24 / E48 深历史变差（B14 train 194 / 258 但 new8 183；B13 train 166 / 163）。
  - 事后诊断（非预注册，`_posthoc.csv`）：B14_Wfix 邻域 E6–E15 在 test / post 全为正增益（+5…+137 bps），但深历史 train 只有 −4…+17；E3 / E18 / E24 有负。随机延长（同样笔数、不看盈亏）安慰剂分位：B14 OKX d8 train 0.82 / test 0.84 / post 0.90 / 全段 0.94，new8 0.78 / 1.00 / 0.90 / 1.00，Gate 0.94；B13 0.58 / 0.88 / 0.52（无信息）。
  - post 逐月（B14_Wfix_E12 − 基线，OKX；Gate 同号）：3 月 0、5 月 0、6 月 +90、7 月 −22、8 月 +1,199、9 月 +298、10 月 −55、11 月 +406 → 4 好 / 2 平 / 2 差，增益集中在 2026-08 一个月。
- 结论：先验「亏损延长」**否决**（#13 / #14 亏损单不会在多等 24h 后回本）；非先验「赢家延长 12h」**弱观察**：test / post / new8 / Gate 一致为正、随机延长安慰剂合并段 ≥ 0.94，
  但深历史增益 ≈ +3 bps、post 逐月 4/8 且集中、本质与 54–60h 固定持有（post 好 / train 差）同一现象。**不改 #13 / #14**，只做纸面前向检验。
- 代码（可选，不改 #13 / #14）：`qtw/shadow.py::_maybe_win_extend` + 注册表 `win_ext` 字段；新增影子子账本 #30 `capitulation_dvol_1h_wext`（#14 + 赢家延长 12h）、#31 `capitulation_1h_wext`（#13 + 赢家延长 12h），
  状态「观察」，live 不涉及。只在**准时**到期那根（now_close == 到期）判断，整篮浮盈 = Σ d·qty·(收盘 − 入场)/Σ 名义（不含费 / 资金费），> 0 → 本事件全部到期单 `expires_at += 12h`、记 `win_ext_from` / `win_ext_cum`（只延长一次，重启保留）；停机晚到不延长。
  测试 `tests/test_shadow_win_ext.py`（5）。shadow.py / strategies.py 不在热加载清单内 → 运行中的实例重启后才有 #30 / #31；本轮另起纸面实例 8812（data/paper-wext，同时跑 #13 / #14 / #30 / #31，成对对照）。
- 不再重测：#13 / #14 到期时按浮盈亏符号延长 / 缩短（改 E、改阈值 0 → ±x%、改 Lbe / Lfix、改「整篮 / 逐币」、加 DVOL / 资金费条件）。赢家延长只按 #30 / #31 纸面前向结果（≥ 15 次 post 事件）再评估。
- CSV（不入库）：`output/research_capitulation_conditional_hold_extension_1h.csv`（kind = grid / placebo / trade）、`output/research_capitulation_conditional_hold_extension_1h_posthoc.csv`（nbhd / placebo_random_ext / post_month）。
  脚本：`scratch/capext1h/{run,diag}.py`（在 scratch/capit 下运行），DVOL 补数 `scratch/capext1h/deribit_dvol_1h_ext.csv`。
