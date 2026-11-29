# 单币与 BTC 相关性骤降（脱钩）1h 事件（btc_corr_breakdown_decoupling_event_1h）— 已否决（2026-11-29 ~00:20 PST，短线，仅文档）

## 查重
「decoupl / correlation breakdown / 脱钩」在 docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv、ROTATION_LOCK 中 0 条命中。候选里 Hyperliquid 资金费 / 溢价（hyperliquid_funding_premium_shock_event_1h）、整数关口（round_number_level_cross_event_1h）、区间压缩突破（1h_squeeze_breakout_event）都已测过，不做。与 idiosyncratic_shock_1h（按残差收益幅度触发）不同：本族按相关性骤降触发，并把「同幅度残差、无相关性条件」作为同脚本基线；与 basket_r2_coupling_gate_4h（4h 默认书闸门、对留一篮子 R²）不同：这里是单币事件交易。

## 公式（因果，只用已收盘 bar）
- r = 官方 1h 永续收盘对数收益；BTC 为同一交易所 BTC-USDT 永续（new8 用 OKX BTC 永续）。
- ρ_W = 过去 W 根（W = 24 / 72）单币与 BTC 收益的 Pearson 相关；ρ_base = ρ_W 在 i−720..i−1 的中位数（至少 480）。
- β = 单币对 BTC 在 i−720..i−W 的回归斜率（截断到 [0, 2]）；e = 过去 W 根 (r − β·r_BTC) 之和，q = sign(e)。
- 事件：ρ_base ≥ 0.6 且 ρ_W ≤ ρ_base − d（d = 0.3 / 0.5），首次满足才触发；同币在平仓前不再开新事件。
- 方向：follow = q（顺着单币自身走势），fade = −q（赌重新挂钩）。
- 腿：alt = 只做该币；hedged = 该币 q 方向 + BTC 反向 β 倍名义，两腿都收费。
- 下一根开盘吃单进场，持 H = 24 / 48 小时后开盘吃单离场；官方资金费按每条腿计。实费 5.1 bps/边，压力 15.1，挂单 2 bps 只做敏感性。
- 2 × 2 × 2 × 2 × 2 = **32 格**，任何 PnL 前于 2026-11-29 00:04:30 PST 锁定 `scratch/decouple1h/PRE_REGISTER.json`，sha256 `938100a8e1f791cde3060d551a08a94bd61f3443cb613f82ba8282e76501463b`。先验 `W72_d0.3_follow_H48_alt`（脱钩 = 单币自身消息 / 资金流，持续 1–2 天）；回退 `W24_d0.5_fade_H24_hedged`（短暂错位后重新挂钩）。
- 基线（同脚本）：RESID = 同币、同 W 的残差 |e| 首次超过真实事件 |e| 中位数（不要求相关性下降），同方向 / H / 腿；RAND = 200 次同数量、同分段随机时点随机单币。

## 数据
OKX 官方永续 1h：d8（BTC 作参照，交易 ETH/BNB/SOL/XRP/ADA/DOGE/AVAX）与未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI，对 OKX BTC），2022-01-29 → 2026-11-27 19:00 UTC；Gate 官方永续 1h d8，2025-09-24 → 2026-11-27 19:00 UTC；OKX / Gate 官方资金费历史。分段：deep < 2024-10-21（未见），test 至 2026-03-05，post ≥ 2026-03-05。8 槽 = OKX d8 deep/test/post、new8 deep/test/post、Gate post、Gate 全窗口。

## 结果（实费，均值 bps / 笔）
- 32 格中 **0 格 8/8**，最多 7/8（1 格），分布 {0:3, 1:7, 2:3, 3:7, 4:5, 5:4, 6:2, 7:1}。
- **先验 W72_d0.3_follow_H48_alt：6/8**。OKX d8 deep **−7.1**（165 笔，中位 −82）、test +128.9（71）、post +132.6（27 笔，t 0.96，**中位 −8.8**，胜率 48%，月 5/8）；new8 deep +20.0、**test −11.7**（96）、post +34.9（45，月 4/8）；Gate post +86.5（31，中位 −60.4，月 5/8）、窗口 +90.8。压力费 post OKX +112.6、Gate +66.5、new8 +14.9。随机安慰剂分位：OKX post 95.5、Gate post 85.0、new8 post 66.5、OKX deep 46.5。
  - 均值靠少数大赢家，中位数在 deep 与 post 都为负，单笔分布不稳。
  - 邻域崩：W48 3/8（post −41.8）、W120 4/8（deep −173.4）、d0.2 2/8、d0.4 5/8（deep −62.9、new8 test −60.3）、H12 5/8、H36 / H72 7/8；ρ_base 下限 0.5 为 5/8，0.7 为 8/8（事后邻格，不选）。
  - 时移安慰剂 +336h 也有 6/8（OKX post +26.4、Gate +40.1）→ 优势不完全来自事件对齐。
  - RESID 基线（无相关性条件）1/8、OKX post −113.5：相关性条件确有区别，但本身不够稳。
- **回退 W24_d0.5_fade_H24_hedged：3/8**。OKX test −59.6、new8 三段全负（−17.3 / −29.5 / −19.9）、Gate 窗口 −5.4；±168 / ±336h 平移都 0–1/8 → 否决。
- 最高分 W72_d0.5_fade_H48_hedged 7/8：样本极少（OKX test 3 笔、post 8 笔），OKX post −17.2；邻格 W48 1/8、d0.4 3/8、d0.6 3/8 → 不可用。
- 次高 W72_d0.3_follow_H48_hedged 6/8：OKX deep −40.1、new8 test −79.3（随机分位 13.5）→ 不可用。

## 结论
**否决**。不实现、不进观察名单、不改默认、无代码 / 纸面盘改动。先验 deep 未见与 new8 test 为负、中位数为负、邻域（W / d）崩、+336h 平移仍 6/8。

## 勿重测（never retest by…）
不要以改 W / d / ρ_base 窗口或下限 / β 窗口 / H / 方向 / 腿（单币 ↔ 对冲）的方式重测本族；不要把参照换成 ETH 或篮子、把 Pearson 换成 Spearman / Kendall / R² / 协整、把收益换成 15m / 4h，也不要把「相关性骤降」换成「β 骤变」或「相关性骤升」来重测。

## 文件
- `output/research_btc_corr_breakdown_decoupling_event_1h.csv`（主网格 + 邻域 + RESID 基线 + 时移安慰剂原始行，实费 / 压力 / 挂单）、`_scorecard.csv`、`_random_placebo.csv`（均不入库）。
- 脚本 `scratch/decouple1h/{prereg,run,analyze,supp}.py`、`PRE_REGISTER.json(.sha256)`（研究脚本不推送）。

## 下一轮（长线）
4h 默认书入场闸门新数据源，由执行者先查重后选题（本轮预检：TIC 被 fed_custody 勿重测覆盖，G.19 消费信贷已测，均不可用）。
