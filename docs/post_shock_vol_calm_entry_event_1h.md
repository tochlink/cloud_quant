# 短线新族：冲击后「波动回落」再入场 1h 事件（post-shock vol-calm delayed entry）

2026-11-28 ~22:36–22:45 PST，7x24 短线研究；**否决**，仅文档，不改默认、不上模拟盘、无代码。

## 查重
`docs/STRATEGY_FORMULAS.md`、`docs/*.md`、`output/research_*.csv`、`output/paper_candidates_log.csv`、`scratch/ROTATION_LOCK.txt` 检索 aftershock / Omori / calm / 波动回落入场 / delayed entry：0 条。
相近但不同：已测的冲击族（basket flash crash rebound、meltup、volume shock、idiosyncratic shock、hawkes jump）都在冲击后**立即**入场；`capitulation_dvol_normalize_exit_1h` 把波动回落用作**离场**；`capitulation_entry_timing_1h` 只对投降事件做固定延迟。本族 = 任何 1h 冲击之后，**等到实现波动回落到冲击前水平才入场**，并以同脚本「同一批冲击立即入场」为基线。

## 公式（PRE_REGISTER 32 格，sha256 `3a782163f7b501cfad7a9d0240dc564b4158e8d7d0e6f3e5a534bfdd2bfe61cc`，22:36 PST 任何 PnL 前锁定）
- r_i = ln(C_i / C_{i−1})（官方 1h 永续收盘；篮子 = 8 币 r 的均值，≥6 币有值）
- σ_s = r 在 s−168 … s−1 的标准差（≥120 根），在冲击根 s 冻结
- 冲击：|r_s| ≥ k·σ_s，q = sign(r_s)
- 回落：s+2 … s+48 内第一根 i 满足 std(r_{i−5..i}) ≤ m·σ_s；48h 内不回落 → 不交易
- 方向：follow = q，fade = −q；第 i+1 根开盘 taker 入场，持有 H 根开盘 taker 离场；计官方资金费
- 网格：scope {coin, basket} × k {4, 6} × m {1.0, 1.5} × {follow, fade} × H {24, 48}
- 先验 `basket_k4_m1.0_follow_H48`，回退 `coin_k4_m1.0_follow_H48`
- 基线：`BASE_imm_{coin,basket}_k4_{follow,fade}_H48`（同冲击立即入场）
- 8 槽：OKX d8 深历史（<2024-10-21）/ 调参段 / 后段（≥2026-03-05）、OKX 未调参 new8 三段、Gate d8 后段、Gate 全窗口（2025-09-24 起）；真实 taker 0.051%，压力 0.151%

## 数据
官方 OKX 1h USDT 永续 d8（2022-01-29 → 2026-11-27 19:00 UTC）、未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI），官方 Gate 1h 永续 d8，官方 OKX / Gate 资金费。无模拟、无补数、无现货替代。

## 结果（净 bps / 笔，真实费率）
| 格 | 分数 | OKX 深 / 调参 / 后段 | new8 深 / 调参 / 后段 | Gate 后段 / 全窗 | OKX 后段 t | 月份 OKX |
|---|---|---|---|---|---|---|
| 先验 basket_k4_m1.0_follow_H48 | 0/8 | −4.4 / −41.0 / −6.4 | −69.1 / −66.0 / −30.0 | −7.3 / −52.5 | −0.09 | 5/9 |
| 回退 coin_k4_m1.0_follow_H48 | 0/8 | −6.0 / −10.3 / −61.6 | −28.7 / −83.7 / −60.5 | −49.8 / −71.2 | −2.25 | 2/9 |
| 最好非先验 coin_k6_m1.0_fade_H48 | 7/8 | −7.7 / +49.0 / +45.8 | +10.9 / +120.2 / +49.9 | +43.9 / +97.0 | 1.20 | 6/9 |
| 基线 立即 coin_k6_fade_H48 | — | −14.4 / +64.5 / +5.3 | +90.1 / +156.1 / +167.6 | +6.7 / +5.2 | — | — |
| 基线 立即 basket_k4_fade_H48 | 8/8 | +25.9 / +46.1 / +43.5 | +48.2 / +42.2 / +45.1 | +29.8 / +29.6 | 0.55 | 5/9 |

- follow 16 格全部 ≤5/8，coin follow 后段全部为负 → 冲击后「等平静再顺势」没有信息漂移。
- fade 只在 coin k6 有 7/8，但深历史为负、后段 t 1.2；new8 三段都输给同冲击立即入场；邻域 k5 深 −30.4、m1.25 深 −12.0、H36 深 −17.1；−168h 平移深 +6.8 / 调参 +33.2 / Gate 全窗 +32.7（平移也能赚，非事件特有）。
- 篮子立即反转基线 8/8 属已测的篮子急跌 / 急涨反弹族，不在本族范围。

## 结论
**否决**：先验 / 回退 0/8；等待波动回落既不能让顺势成立，也不能稳定改善反转（相对立即入场基线不占优）。不实现、不改默认、不上模拟盘。

## 勿重测
不要通过换 k、m、回落窗口（6h RV / ATR / Parkinson）、最长等待、H、方向、coin / basket 或换成 15m / 4h 来重测「冲击后等波动回落再入场」；也不要把回落条件改成成交量回落或点差回落。

## 文件
- CSV（不入库）：`output/research_post_shock_vol_calm_entry_event_1h.csv`（网格 + 邻域 + 平移安慰剂，896 行）、`output/research_post_shock_vol_calm_entry_event_1h_scorecard.csv`
- 脚本（不推送）：`scratch/aftercalm1h/{prereg,run,analyze,supp}.py`、`PRE_REGISTER.json(.sha256)`
- 下一轮（长线）：新官方数据源 4h 闸门（先查重）。
