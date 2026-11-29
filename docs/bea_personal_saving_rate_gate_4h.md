# 长线新族：BEA 个人储蓄率 / 实际可支配收入（官方首发版本，ALFRED 实时 vintage）→ 4h 默认书 #1 入场闸门（2026-11-28 ~15:50–16:05 PST，研究；否决，仅文档，不改默认、无纸面变更）

- 查重：原定 (a) ECB TARGET2：`euro_sovereign_spread_gate_4h.md` 勿重测已列 TARGET2，且 `ecb_eurosystem_balance_sheet_gate_4h` 禁止换各国央行（NCB）科目 → 重复；(b) BTC Runes / OP_RETURN 4h：`btc_witness_bytes_burst_event_1h.md` 勿重测明确禁止「改用 Ordinals / Runes / BRC-20 计数、OP_RETURN 字节……或改成 4h 闸门」→ 重复。改测新族：在 `docs/*gate_4h*.md`、`docs/STRATEGY_FORMULAS.md`、`output/research_*.csv` 文件名、`scratch/ROTATION_LOCK.txt` 搜 PSAVERT / saving rate / 储蓄率 / DSPIC96 / personal income / 个人收入：0 条闸门测试；`bea_pce_gdp_release_event_1h` 的勿重测只禁止把储蓄率当 **1h 发布日事件**重测。也不同于 G.19 消费信贷（家庭借贷）、UMich / 零售 / 工业产出实体闸门、M2、初请失业金。
- 机制：家庭储蓄率 = 散户「闲钱缓冲」。2020–21 年刺激导致储蓄率飙升与加密牛市同步；储蓄率 / 实际可支配收入下行 = 缓冲变薄 → 先验 risk-off（拦新多）。
- 数据（只用官方，不编造、不插值、不回补）：BEA《Personal Income and Outlays》，经圣路易斯联储 ALFRED 实时 vintage 取 `PSAVERT`（个人储蓄率 %，季调）与 `DSPIC96`（实际可支配个人收入，SAAR），2015-02-02 → 2026-11-25 共 143 个 vintage、141 个首发观测（数据月 2014-12 → 2026-10）。首发口径：只用首次公布新月份 M 的那份 vintage 自己的数据算 `sav = PSAVERT[M]`、`sav_d12 = PSAVERT[M] − PSAVERT[M−12]`、`rdpi_yoy = DSPIC96[M]/DSPIC96[M−12] − 1`，不受修订污染（储蓄率修订很大）。2019-02、2025-10 因政府停摆没有单独首发，不补。vintage 日 +1 天 00:00 UTC 起可用（官方 08:30 ET 发布，保守）。最新首发：2026-10 储蓄率 4.1%（12 个月 −0.8 pp），实际可支配收入同比 +1.61%。表：`output/bea_personal_saving_rate_firstrelease.csv`。
- 公式（PnL 前锁定 `scratch/psav4h/PRE_REGISTER.json`，sha256 `b9b84683…`，120 格）：序列 sav / sav_d12 / rdpi_yoy；flag = 1 表示**家庭缓冲走弱**：trend（x < 最近 n 次发布均值，n 6 / 12）、chg（x − x[−n] < 0，n 3 / 12）、z（36 次发布 z < −k，k 0.5 / 1 / 1.5 / 2）；侧 long_off（flag 时拦新多）/ short_off（非 flag 时拦新空）/ both / contra_both / cap_short_off（flag 时拦新空）。只拦新开仓，已有同向仓保留。**先验 sav_trend_n6_long_off，回退 rdpi_yoy_chg_n3_long_off**，安慰剂锚 = 先验（±30 / ±90 / +180 / −120 / +365 / −119 天平移）；事后另对最高格做同样平移（`_supp.csv`，标注事后）。
- 回测：同脚本默认 #1（ma 50/150 4h，`scratch/g17ip4h/run.py` 结构），官方 OKX / Gate 永续 + 官方资金费，真实费 maker 2 / taker 5.1 bps，压力费 spot 20 / perp 15.1 bps；OKX d8（2023-02 →）、Gate d8（2022-07 →）、OKX d7 不含 BNB（2022-04 →）；深未见 < 2024-10-21，调参窗 → 2026-03-05，post → 2026-11-14；未调参 new8（最近 4500 根，2024-12 起）。

## 结果（`output/research_bea_personal_saving_rate_gate_4h.csv` 432 行；`_supp.csv`；`_new8.csv`）

| 格子 | 9 段 | OKX 深未见 / 调参 Sharpe | OKX post 收益 / Sharpe | Gate 深未见 / 调参 | Gate post | post 月胜 / 负（OKX、Gate） |
|---|---|---|---|---|---|---|
| 基线 默认 #1 | — | 0.71 / 1.47 | +59.90% / 2.23 | 0.09 / 1.46 | +60.32% / 2.25 | — |
| **先验 sav_trend_n6_long_off** | 3/9 | 0.04 / 1.51 | +32.78% / 1.56 | −0.26 / 1.49 | +33.08% / 1.58 | 0/4、0/4 |
| **回退 rdpi_yoy_chg_n3_long_off** | 3/9 | 0.85 / 1.01 | +59.90% / 2.23（post 未触发） | 0.17 / 0.98 | +60.32% / 2.25 | 0/0、0/0 |
| 最高（非先验、非经济侧）sav_z36lt1_cap_short_off | 7/9 | 0.93 / 1.47 | +70.72% / 2.57 | 0.37 / 1.46 | +71.21% / 2.58 | 4/2、4/2 |
| sav_chg_n12_short_off | 7/9 | 0.95 / 1.97 | +57.05% / 2.18 | 0.25 / 1.94 | +57.50% / 2.19 | 1/1、1/1 |
| sav_z36lt1.5_cap_short_off | 3/9 | 0.71 / 1.47 | +67.15% / 2.48 | 0.09 / 1.46 | +68.28% / 2.51 | 3/3、4/2 |

- 120 格分布：0/9 34 格、1/9 16、2/9 20、3/9 30、4/9 7、5/9 5、6/9 6、7/9 2；无 8/9、9/9。
- 先验否决：储蓄率 2024 起长期在 6 期均线下方摆动，拦多太多 → 深未见 OKX 0.04 vs 0.71、Gate −0.26 vs 0.09，post −27 pp、月份 0/4；先验平移安慰剂 0–5/9（+30d 5/9 高于真实 3/9）。回退在 post 从未触发（post 与基线完全相同），调参窗 Sharpe 1.01 vs 1.47 → 否决。
- 最高格 sav_z36lt1_cap_short_off（储蓄率 36 期 z < −1 时不开新空 = 「家庭缓冲极薄时不追空」，与先验方向相反）：post 两家 +10.8 / +10.9 pp、Sharpe 2.57 / 2.58 vs 2.23 / 2.25；压力费 post OKX +67.69% / 2.49 vs +55.94% / 2.12、Gate +68.21% / 2.50 vs +56.78% / 2.15；new8 post OKX +10.37% / 0.80 vs +3.26% / 0.28、Gate +22.92% / 1.41 vs +16.36% / 1.00（月份 3/3、3/3）；事后平移安慰剂 ±30 / ±90 / +180 / −120 / +365 / −119 天每家只 0–1 个 Sharpe 胜、post 全 ≤ 基线。**但**：①post 月份只 4/2（9 个月里仅 6 个月有差异，< 6/9 门槛）；②深未见的胜利只来自 2022 年一次发布（深未见 flag 占比 1/20），z1.25 邻格 post 相同但深未见与基线一样（3/9）；③邻域断裂：z0.75 post −25 pp（+34.18% / 1.82）、z0.25 / z2.5 0/9；④调参窗 flag 占比 0%（2024-10 → 2026-03 从未触发），所以 post 优势就是 2026 年储蓄率跌到 2.6–3.6% 这一段与空头不利行情的单段重合；⑤非经济先验侧。→ 不满足改默认 / 强观察条件。
- 结论：**否决**，不实现、不进观察名单、不改默认、无纸面变更、无代码改动。
- 勿重测（never retest via）：不要换 n / z 窗 / 阈值 k / 侧 / 滞后；不要在储蓄率水平 / 12 个月变化 / 实际可支配收入同比、首发 / 修订值之间换序列；不要改用个人收入（名义）、个人支出 / PCE 实际消费、个人储蓄额（PMSAVE）、超额储蓄估算、转移支付收入（政府社会福利）、家庭净值（Z.1）、消费信贷（G.19 已测）、M2（已测）等「美国家庭流动性缓冲」替身重测；BEA 发布日 1h 事件已另测否决（`bea_pce_gdp_release_event_1h`）。
- 文件：`output/research_bea_personal_saving_rate_gate_4h.csv`、`_supp.csv`、`_new8.csv`、`output/bea_personal_saving_rate_firstrelease.csv`（均不入库）；脚本 `scratch/psav4h/{fetch,build,run,supp,new8}.py`、`run.log`（不推送）。
- 下一轮（短线）：Kalshi 官方公开 API 的 BTC 价格区间合约（KXBTC 日 / 小时合约）隐含分布中位数相对现价偏移 1h 冲击 → 8 币永续篮子顺势 / 逆势；先查重 polymarket / kalshi / 预测市场（已有 Polymarket 相关条目），并须确认官方历史覆盖 2024-10-21 切分，否则换题。
