# 短线新族：OKX 官方季度交割合约年化基差突变 / 极值 → 8 币永续篮子 1h 事件（okx_dated_futures_basis_shock_event_1h）

2026-11-30 ~02:40–03:10 PST，研究，不改默认，不进纸面；**否决**。

## 查重
- docs/STRATEGY_FORMULAS.md、docs/*.md（312 个）、`output/research_*.csv`（1,632 个）中英文同查：`交割 / 当季 / 次季 / 季度合约 / 期限结构 / delivery / dated futures / quarterly / calendar basis / futures basis`。
- 已测且不同：2026-11-10「期货期限结构：季度交割合约年化基差闸门」（4h 长线默认书闸门，只用 2026-04 起上线的现行合约）；2026-11-14 `basis_extreme_1h`（**永续 vs 现货**基差，单币，交易被偏离的币本身 / 期现收敛套）；`inverse_perp_volume_share_shock_event_1h`（币本位成交占比，非基差）。
- 交割合约（币本位季度）对永续的年化基差作为 **1h 短线事件 → 8 币篮子** 从未测过（ethena / ff_momentum 两节的「下一轮建议」曾点名）。

## 数据（全部官方，不模拟、不插值、不回补）
- 信号：OKX 官方历史行情归档 `GET /api/v5/public/market-data-history?module=2&instType=FUTURES&instFamilyList=BTC-USD|ETH-USD`（月度 / 当月日度 zip，static.okx.com），交割链 1m K 线 → 每合约 1h 收盘（必须有 :59 分钟那根，否则空）。永续腿：OKX 官方 BTC-USD-SWAP / ETH-USD-SWAP 1h 收盘（`output/okx_inverse_perp_official_1h.csv`）。
- 重要：约 2023-08-20 之前的归档 **合约名被重新标注**（如 2022-01 文件里出现 BTC-USD-260626），无法得知真实到期日 → 只保留真名合约（dte ≤ 200 天），信号历史 2023-08-20 16:00 → 2026-11-28 15:00 UTC，28,704 小时，0 缺口（预注册附录，看任何 PnL 前写入）。
- 交易：OKX 官方 8 币 USDT 永续 1h（2022-01-29 → 2026-11-29 20:00 UTC）、未调参 OKX new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI）、Gate 官方 8 币永续 1h（2025-09-24 →）；官方资金费。

## 公式（因果，只用已收盘 bar；预注册 `scratch/dfbasis1h/PRE_REGISTER.json`，sha256 `a824dbf7e7d84ceef8ad1687b27686f0e357949bb5154984a2e4e0945f776d0c`）
- F_q：到期月为 3/6/9/12（最后一个周五 08:00 UTC 交割）的币本位季度合约中，剩余天数 dte ≥ 21 的最近一个。
- 年化基差 b_t = ln(F_q,t / P_swap,t) × 365 / dte_t；series ∈ {btc, eth, avg=(btc+eth)/2}。
- kind：chg4 / chg24 = 同一合约内 b 的 4h / 24h 变化（跨换月为空）；lvl = b 水平。
- z = (x − mean_720) / std_720（均用到上一根）；事件 = 首次 z ≥ k（high）或 z ≤ −k（low），k ∈ {2, 3}；dir ∈ {follow, contra}；下一根 1h 开盘等权 8 币，持有 H ∈ {24, 48}，不重叠。
- 单笔 = mean_i(d·(O_{e+H}/O_e − 1) − d·资金费) − 2×taker（实费 5.1 bps / 压力 15.1 bps）。
- 144 格；先验（看 PnL 前写定）：`avg_chg24_k2_high_follow_H48`（基差急升 = 杠杆多头抢跑 → 顺势）、`avg_chg24_k2_low_contra_H48`（基差急跌 = 去杠杆 → 反弹）；备用 `btc_lvl_k2_high_contra_H48`（基差过高 = 拥挤 → 反向）。
- 8 槽：OKX d8 train(深未见 ≤2024-10-21) / test / post(≥2026-03-05)、new8 同三段、Gate post + Gate 窗口（≥2025-09-28）。

## 结果（实费，均值 bps / 笔；`output/research_okx_dated_futures_basis_shock_event_1h.csv`、`_score.csv`）
- 144 格 8 槽为正分布：{0:8, 1:12, 2:23, 3:12, 4:51, 5:18, 6:17, 7:2, 8:1}，可用 8/8 只有 1 格（≈ 机会水平）。
- 先验 `avg_chg24_k2_high_follow_H48`：1/8；post OKX −54.6（n63，t −1.1）、new8 −53.4、Gate −53.4。
- 先验 `avg_chg24_k2_low_contra_H48`：4/8；train +95.4、test +36.9，但 post OKX −76.3（t −1.5）、new8 −47.8、Gate −75.1（压力 −95）。
- 备用 `btc_lvl_k2_high_contra_H48`：2/8；train −111.6、post OKX +0.6 / Gate −1.0 / new8 −28.3。
- 唯一 8/8（非先验）`avg_lvl_k3_high_contra_H48`（基差 z ≥ 3 → 做空篮子 48h）：OKX train +4.0（n17，中位 −43）、test +133.8（n11）、post +64.1（n36，t 0.8）；new8 +100 / +167 / +69；Gate post +62.6。但：
  - 压力费 OKX train −16、post +44（t 0.6）；
  - 邻域 6 个里 OKX deep train 5 个为负（H36 −30、H72 −169、W1440 −230、W336 −139、k2.5 −119、k3.5 −131）；
  - 平移安慰剂 +2160h post +85 > 真实 +64；随机时点安慰剂 post 分位 0.845（OKX）/ 0.845（Gate）< 0.9；
  - 同期做空基线 H48 post +8.7 bps，信号多为 2026 下跌段的空头 β。
- 7/8 的 `avg_chg24_k2_high_contra_H24`（post t 2.1）OKX train −4.1，非先验、不满足任何观察门槛。

## 结论
**否决**：先验 / 备用全部失败（post 三处为负），唯一 8/8 是 144 选 1 的非先验格，深未见段≈0、邻域在深段崩、随机 / 平移安慰剂不可区分。不实现、不改默认、不加纸面。

## 勿重测（never retest by…）
不要以改 k / z 窗口 W / L（chg2/4/8/12/24/48/72）/ H / high↔low / follow↔contra、在 btc / eth / avg 间互换、改用 USDT 本位交割合约（BTC-USDT-YYMMDD）、当周 / 次周 / 次季合约、季度−次季日历价差、不年化原始基差、或改用 Deribit / CME / Binance 交割基差的方式重测「交割基差 1h 冲击 / 极值 → 永续篮子」。

## 文件
- 脚本：`scratch/dfbasis1h/{fetch.py, basis.py, run.py, PRE_REGISTER.json, PRE_REGISTER_ADDENDUM.txt}`（不入库）
- CSV：`output/research_okx_dated_futures_basis_shock_event_1h.csv`、`output/research_okx_dated_futures_basis_shock_event_1h_score.csv`（不入库）

## 下一轮（长线）
先中英文查重再选；本族与 4h 季度基差闸门都不要再排。
