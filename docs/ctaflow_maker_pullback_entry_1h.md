# 短线执行层：#27 cta_flow_follow_1h 的 maker 限价回踩入场（ctaflow_maker_pullback_entry_1h，2026-11-29 ~22:35 PST；否决，仅文档）

## 查重
- 检索 `docs/STRATEGY_FORMULAS.md`、`docs/*.md`（约 307 篇）、`output/research_*.csv`（1,622 个）、`scratch/dedupe_20261129_2222/DEDUPE.md`，中英文关键词一起：maker / 限价 / 挂单 / 回踩 / pullback / limit entry / 执行层 / ctaflow / #27 / CTA / 趋势跟随者。
- 已测的 maker / 回踩入场都是别的信号：#14 投降∪DVOL 触发后挂 maker 回踩（2026-11-14，弱观察不实现）、`capdvol_maker_limit_entry_exec_1h`、`dayvb_maker_entry_grid`、4h 默认书 15m 回踩 / 开盘 ∓x·ATR 限价 / 快均线回踩（否决）、`stinkbid_maker_limit_event_1h`（#25，独立深挂单策略）、fvg / fib 回撤限价。
- #27（`cta_trend_follower_flow_shock_event_1h`，弱观察，8788 影子）的勿重测只限 W / k / H / 方向 / 周期集合 / σ 窗口 / clip / 篮子·15m·4h；**执行层（入场挂单）从未测过**。#13 的出场 / 仓位已测过很多轮（trailing / normalize / target / severity sizing / maker entry / entry timing / hold 邻域 / P&L 自适应），按要求跳过。

## 公式（PRE_REGISTER.json 在任何 PnL 前锁定，sha256 `ca0d146a6facabf6be9bf7f14e43f4a509be6eb780ec527ac69ca9ab22dded57`）
- 事件：原样复用 #27 先验 `coin_W24_k1.0_follow_H48` 的事件（同一脚本 `scratch/ctaflow1h/run.py` 的 `events()`，同币不重叠）。
- σ_j = 第 i 根（信号根）及之前 168 根 1h 对数收益标准差（≥120 根）。
- 第 i+1 根开盘挂 maker 限价 `Lp = O[i+1]·exp(−d·δ·σ_j)`（d = 方向，做多挂低、做空挂高），有效 N 根（i+1 … i+N）。成交：多单最低价 ≤ Lp·(1−0.1%)、空单最高价 ≥ Lp·(1+0.1%)（穿价 10 bps 才算成交），按 Lp 成交、maker 费。
- 未成交：chase = 第 i+1+N 根开盘吃单；skip = 放弃（该信号记 0）。
- 离场：与基线相同的固定时间，第 i+1+H 根开盘吃单（H = 48）；计官方资金费。
- 费用：实费 maker 0.02% / taker 0.051%；压力 15.1 / 15.1 bps。
- 网格 18 格：δ {0.5, 1.0, 2.0} × N {1, 3, 6} × {chase, skip}；先验 `d1.0_N3_chase`，回退 `d0.5_N1_chase`；同脚本基线 `BASE_taker` = #27 原样（taker 进出）。
- 指标：每个信号的净收益（skip 未成交 = 0），对同一批信号相对 BASE_taker 的差 Δ。8 槽：OKX d8 train(<2024-10-21 深度未见) / test / post(≥2026-03-05)、OKX 未调参 new8 三段、Gate d8 post / 全窗(≥2025-09-24)。

## 数据
官方 OKX 1h USDT 永续 d8 + new8（2022-01-29 → 2026-11-29 20:00 UTC，含官方高低价）、官方 Gate 1h d8（2025-09-24 →）、官方 OKX / Gate 资金费。同脚本基线与 #27 研究逐位一致（OKX d8 +59.3 / +52.8 / +58.2 bps，new8 +13.1 / +26.1 / +112.1，Gate post +51.4 / 全窗 +61.6）。

## 结果（Δ = 相对 BASE_taker，bps / 信号，实费）
| 格 | OKX 深 / test / post | new8 深 / test / post | Gate post / 全窗 | 分 | post 月 Δ>0 OKX / Gate | OKX post maker 成交率 |
|---|---|---|---|---|---|---|
| **先验 d1.0_N3_chase** | −1.8 / −29.0 / −20.3 | +13.0 / −29.1 / +10.7 | −20.7 / −32.6 | **2/8** | 3/9、3/9 | 52% |
| 回退 d0.5_N1_chase | +9.0 / −28.1 / −14.3 | +5.9 / −14.1 / +4.2 | −15.2 / −24.9 | 3/8 | 5/9、5/9 | 54% |
| 最好 chase（d2.0_N6_chase） | +14.8 / −9.5 / −4.8 | +26.8 / −42.6 / +42.2 | −7.7 / −24.6 | 3/8 | 4/9、4/9 | 41% |
| skip 版（9 格） | OKX post Δ −52 ~ −110 | — | Gate post Δ −55 ~ −109 | 0–2/8 | ≤5/9 | — |

- 18 格**没有一格超过 3/8**；OKX test、OKX post、Gate post、Gate 全窗、new8 test 五个槽在**全部 18 格**里 Δ 都为负。
- 先验每信号净收益：OKX post +58.2 → +37.9（t 0.72 → 0.53），Gate post +51.4 → +30.8；new8 post +112.1 → +122.8 是唯一改善的 post 槽。
- 压力费（maker 也按 15.1 bps）：先验 Δ OKX post −21.7、Gate post −22.1，同号为负。
- 邻域（d0.75 / d1.5 × N3，d1.0 × N2 / N4，chase）：2–3/8，OKX post Δ −8.1 ~ −17.7，Gate post −10.1 ~ −19.8。
- 随机安慰剂（同币同段同数量的随机时点 + 随机方向，200 次，同一挂单规则）：随机入场的 Δ 均值在每个槽都约 −3 bps（maker 省下的费用 ≈ 被成交单的逆向选择抵消）；**真实事件的 Δ 在 OKX test / post、Gate post / 全窗、new8 test 都落在随机分布的 0.5–5 分位**（明显更差），只有 new8 train / post 在 87–97 分位。±168h 平移：先验 Δ −168h 4/8、+168h 2/8。
- 机制解读：#27 是顺势（跟随 CTA 被迫调仓）事件，收益来自右尾——不回头的单子正是挂单接不到、只能在 N 根后以更差价格追进（chase）或直接错过（skip）的那部分；回踩成交的单子则偏向趋势失败。挂单省下的 3.1 bps 费用远小于这一逆向选择成本（约 −20 ~ −30 bps / 信号）。

## 结论
**否决**：先验 2/8、回退 3/8，post 月 3/9 / 5/9，压力费同号为负，邻域一致为负，相对随机安慰剂显著更差（顺势事件挂单回踩 = 系统性逆向选择）。#27 影子继续用 taker 入场，不改代码、不改默认、不改纸面。

## 勿重测（never retest by…）
不要通过改 δ（0.5–2.0σ）/ N（1–6 根）/ chase↔skip / 穿价阈值 / σ 窗口 / ATR 替代 σ / 固定百分比偏移 / 多档阶梯挂单 / 15m 挂单，或把出场改成挂单离场，来重测「#27 cta_flow 顺势事件的 maker 限价回踩入场」；也不要把同一挂单回踩规则搬到其他**顺势 / 突破类** 1h 事件（逆向选择同源）。

## 文件
- CSV（不入库）：`output/research_ctaflow_maker_pullback_entry_1h.csv`（3,680 行：grid / nbhd / shift / placebo_random，real + stress）。
- 脚本（不入库）：`scratch/ctamaker1h/{PRE_REGISTER.json, PRE_REGISTER.json.sha256, run.py, analyze.py, run.log}`。
- 说明：CSV 里 stress 段的 `maker_fill_rate` 对 chase 格显示 1.00 是统计口径瑕疵（stress 下 maker 与 taker 费率相同无法区分），不影响收益 / Δ。

## 下一个想法
短线：#25 深挂单接针（stink bid）的前向纸面仍 0 笔；可考虑逆势类事件（#13 / #14 / 篮子急跌反弹）在**出场侧**用 maker 限价止盈（#13 已测过 target exit，需先查重）——或转向长线（4h）新族，先查重。
