# 长线新族：单币对留一篮子 4h 收益 R²（系统性联动占比，官方 OKX / Gate 永续）→ 默认 #1 4h 对称入场闸门（2026-11-28 ~10:19–10:30 PST，研究；否决，仅文档，不改默认）

## 查重
检索 `docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、`output/research_*.csv` 文件名与 `output/paper_candidates_log.csv`：`R² / r-squared / 决定系数 / systematic share / 系统性占比 / co-movement / 联动 / beta R2 / downside beta / tail dependence` 作为单币入场闸门 0 个真正命中。相关但不同（已测）：pairwise_corr_spike（篮子平均两两相关突升）、absorption_ratio PCA（篮子特征值集中度）、corr_sizing / corr_cluster_budget（按相关簇缩仓）、correlated_twin_entry_deferral（相关对第二笔延后）、idiosyncratic_residual_momentum（残差动量 sleeve）、asymmetric_btc_beta_sizing（对 BTC 的 beta 水平缩仓）、cs_dispersion_herding 1h 冲击、金融湍流（马氏距离）。本族是逐币「自身收益有多少由篮子解释」相对自身历史的分位，只管该币自己的新开仓。

## 公式（因果，收盘可知，下一根开盘执行）
- r = 逐币永续 4h 对数收益；m₋ᵢ = 同一宇宙中其他币的平均收益（≥3 个有效）。
- R²ᵢ,t = corr(rᵢ, m₋ᵢ；最近 N 根)²；p_t = 前 540 根 R² 中严格小于当前值的比例（逐币、因果）。
- `sys`（需要系统性）：p ≤ q 时拦该币多空两侧新开仓（脱钩 = 特质/消息驱动，趋势不可靠）；`idio`（避免羊群）：p ≥ 1−q 时拦两侧新开仓（与篮子高度同涨同跌 = 冗余相关敞口）。只拦新开 / 反手，已有持仓、止损、离场、仓位不变。

## 预注册
`scratch/r2couple4h/PRE_REGISTER.json` sha256 `a448d0b3c42888c75010a029ea4072853b72d057f461f0d19a836695827b70fd`（文件写入 2026-11-28 10:21:29 PST，看 PnL 前；JSON 内 locked_at 字段手填为 10:35 PST，属笔误，以文件 mtime 与 run.log 先后为准）。24 格：N {60,120,240,480} × q {0.1,0.2,0.3} × {sys, idio}。先验 `r2_coin_N120_q0.2_sys`，回退 `r2_coin_N240_q0.2_idio`。

## 数据与口径
与 Mann-Kendall / 波动聚集闸门同一 harness：官方 OKX / Gate USDT 永续 + 现货 4h（scratch/cnmargin4h/deep）+ 官方资金费；同一脚本基线（默认 #1）。费用真实（永续 taker 5.1 / maker 2、现货 10 bps）+ 压力（永续 15.1 / 现货 20）。切分：深未见 < 2024-10-21（OKX d8 自 2023-02-01、Gate d8 自 2022-07-01、OKX d7_noBNB 自 2022-04-01）；调参 2024-10-21→2026-03-05；post 2026-03-05→2026-11-28。9 段 = 3 本 × 3 段 Sharpe。

## 结果（收益% / Sharpe）
基线：OKX d8 深未见 +35.14/0.71 · 调参 +85.08/1.47 · post +72.37/2.47；Gate d8 −4.32/0.08 · +84.25/1.46 · +72.80/2.49；OKX d7 +54.92/0.75 · +92.93/1.56 · +60.37/2.32。

| 格 | 9 段 | OKX d8 post | Gate d8 post | 月 OKX / Gate（好/差） | 深未见 OKX / Gate |
|---|---|---|---|---|---|
| 先验 N120 q0.2 sys | 3/9 | +69.75 / 2.50 | +66.28 / 2.47 | 3/5 · 3/5 | +36.43 / −15.11 |
| 回退 N240 q0.2 idio | 8/9 | +71.66 / 2.51 | +72.49 / 2.53 | 2/7 · 3/6 | +40.32 / +3.52 |
| 最好非先验 N240 q0.3 idio | 8/9 | +75.99 / 2.62 | +76.79 / 2.64 | 5/4 · 6/3 | +32.48 / −2.80 |
| N120 q0.2 idio | 7/9 | +74.81 / 2.54 | +80.09 / 2.65 | 3/2 · 3/2 | +43.26 / −1.14 |

- 先验 sys 方向整体差（sys 格 ≤6/9，调参段大幅掉）：「需要系统性联动」假设被否。
- 回退 8/9 但 post 收益两所都低于基线（−0.7 / −0.3 pp），逐月 2/7、3/6。
- 最好非先验 N240 q0.3 idio：post 两所更好、压力费同向（OKX +72.66/2.54 vs +68.03/2.36，Gate +73.25/2.56 vs +68.94/2.39），但 OKX 月份 5/4 < 6/9，OKX 深未见收益更低（+32.48 vs +35.14，Sharpe 仅 +0.01），d7 深未见输。
- 邻域：q0.25 / q0.35 6/9 post 更好，但 N90 7/9 post 更差（OKX +64.06、Gate +60.91）、N180 4/9 post 更差、N360 0/9 → N 维度塌。
- 安慰剂（±30/60 天、+180/−120/±365 天平移、5 块打乱）：最高 6/9（shift+30d、shuf3），post 均不优于基线。
- new8（未调参）：三格 pre 与 post 两所全部更差。OKX 基线 pre +18.28/0.53、post +9.54/0.65；先验 −0.26 / +4.69，回退 +6.95 / +2.87，最好格 +12.34 / +1.74。Gate 基线 +16.39 / +23.39；先验 −3.33 / +18.74，回退 +5.53 / +15.89，最好格 +9.20 / +14.26。压力费同向。

## 结论
先验 3/9、回退 post 更差且月份 2/7 → **否决**；非先验 N240 q0.3 idio 8/9 但 OKX 月份 < 6/9、N 邻域塌、new8 两所 pre/post 全输 → 不进观察名单、不加代码、不改默认、不开纸面。

## 勿重测
不要通过改 N / q / 分位窗口 / sys↔idio / 单侧，把 R² 换成相关系数 ρ、beta、残差波动占比、对 BTC 或对 ETH 的 R²、等权↔市值加权篮子、PCA 第一主成分载荷、秩相关，换价格源（现货、高低价）或时间框架，换成仓位缩放 / 离场触发来重测「单币与篮子联动度」入场闸门机制。

## 文件
- CSV（不入库）：`output/research_basket_r2_coupling_gate_4h.csv`、`output/research_basket_r2_coupling_gate_4h_new8.csv`。
- 脚本（不入库）：`scratch/r2couple4h/{mkpre.py, run.py, new8.py}`、`PRE_REGISTER.json`、`run.log`、`new8.log`。
