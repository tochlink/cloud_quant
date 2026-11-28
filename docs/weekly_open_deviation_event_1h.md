# 周开盘价偏离事件（Weekly-open deviation）→ 8 币永续篮子 1h（短线，2026-11-28，否决）

## 查重
docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv（1,430 个）中无「周开盘 / weekly open / Monday open」作为短线事件的条目。最近的只有：周线（1w）趋势入场闸门（4h 默认书过滤）、UTC 日开盘区间闸门（4h 闸门）、CME 周末跳空、星期 / 时段日历闸门。本族是独立的 1h 事件交易：以 BTC / 篮子相对「本周一 00:00 UTC 开盘价」的标准化偏离为触发，顺势或逆势。

## 公式
- W0 = 周一 00:00 UTC 那根 1h 的开盘价；对周二 ~ 周五的每根已收盘 1h（距周开 24 ≤ h ≤ 120 根）：dev = ln(c / W0)（篮子 = 8 币 log 均值），σ_h = std(前 720 根 1h 对数收益，shift 1) × √h，z = dev / σ_h。
- 事件 = 每周每个方向第一次 z ≥ k（上穿）或 z ≤ −k（下穿）。contra = 向周开盘回归（上穿做空 / 下穿做多）；follow = 顺势。下一根开盘入场，持有 H 根 1h，等权 8 币永续，重叠事件跳过。
- 费用：taker 5.1 bps / 边（压力 15.1），加官方资金费。
- 参数网格（预注册 48 格）：信号 {btc, basket} × k {1.0, 1.5, 2.0, 2.5} × {contra, follow} × H {12, 24, 48}。先验 btc_k1.5_contra_H24，回退 basket_k1.5_contra_H48。预注册 sha256 `8441d977d1e77cfa0a56e4131dcddb7a325751a172327d9d1c2b857735fbb5d1`（PRE_REGISTER.json，任何 PnL 之前锁定）。

## 数据
OKX 官方 1h USDT 永续（BTC、ETH、BNB、SOL、XRP、ADA、DOGE、AVAX；2022-01-29 → 2026-11-27 19:00 UTC）、OKX 未调参 new8（LINK、LTC、DOT、TRX、BCH、ATOM、NEAR、UNI，同期）、Gate 官方 1h d8（2025-09-24 → 2026-11-27）、OKX / Gate 官方资金费。信号只用 OKX 永续收盘，无外部数据。切片：train（<2024-10-21，深层未见）/ test（至 2026-03-05）/ post（2026-03-05 起）/ gate_window。

## 结果（真实费率，bps / 事件）
| 格 | OKX train | test | post | Gate post | Gate 窗口 | new8 post | post 月 OKX / Gate |
|---|---|---|---|---|---|---|---|
| 先验 btc_k1.5_contra_H24 | −5.1 | −57.5 | −39.6 | −40.8 | −70.9 | −59.2 | 3/9、3/9 |
| 回退 basket_k1.5_contra_H48 | +0.5 | +25.1 | −1.7 | −3.2 | +125.8 | −31.6 | 7/9、7/9 |
- 48 格中 8 个切片全部为正的：0 格；最高 6/8（btc_k1.5_follow_H48，train +15.4 / test +25.5 / post +166.6，但 new8 train −35 / test −73，Gate 同期 test −75.8，post 只 16 笔 t 1.1；basket_k2.0_follow_H24 post 仅 6 笔）。
- 先验 post 为负，t −0.6，随机时点安慰剂分位 21 ~ 34（不优于随机）；回退 post ≈ 0、安慰剂分位 52；压力费率 15.1 bps 下先验 post −59.6 / −60.8，回退 −21.7 / −23.2。
- 同事件基线（btc k1.5，全部事件 always long / short，post）：long H12 / 24 / 48 = −24 / −7 / +48，short = +4 / −13 / −68 bps，顺势 H48 的正值与单边多头基线同方向（post 为牛段）。
- post 样本只有 3 ~ 39 笔（k 越大越少），任何 post 正值都不足以改默认。

## 结论
**否决**。不进纸面、不加影子子账本、不改默认、无代码改动。周开盘价不是有效的短线参照 / 磁吸位。
勿重测：换 k、H、方向、信号（BTC / ETH / 篮子 / 单币）、σ 窗口、周起点（周日 / 周一 8:00 / 其他时区）、月开盘 / 日开盘 / 季开盘价偏离，或把偏离用作 4h 闸门。

CSV：`output/research_weekly_open_deviation_event_1h.csv`（不入库）；脚本 scratch/weeklyopen1h/。
