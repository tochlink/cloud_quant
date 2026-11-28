# 长线新族：Mann-Kendall 非参数趋势显著性（官方 OKX / Gate 4h 永续对数收盘）→ 默认 #1 4h 入场闸门（2026-11-28 ~09:52–10:05 PST，研究；否决，仅文档，不改默认）

## 查重
检索 `docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、约 1,461 个 `output/research_*.csv` 文件名与 `scratch` 目录：`mann-kendall / 肯德尔 / runs test / 游程 / Cox-Stuart / Sen slope` 0 个真正命中。已测且不同：回归 t 值 / R² 通道（线性拟合）、52 周新高锚定、信息离散度、均线间距 / 滞回、翻转次数、Hurst / 方差比 / 效率比、小波、CUSUM / BOCPD、Kyle / Amihud / Corwin-Schultz、CLV、Parkinson / GK 噪声比。本族是秩检验：对窗口内所有价格对取符号，抗离群、有界、不假设线性。

## 公式（因果，收盘可知，下一根开盘执行）
- x = 逐币永续 4h 对数收盘；S_t = Σ_{i<j, 最近 N 根} sign(x_j − x_i)；Z_t = S_t / sqrt(N(N−1)(2N+5)/18)（不做并列校正）。与暴力公式逐点一致（单测）。
- p_t = 前 540 根 Z 中严格小于 Z_t 的比例（逐币、因果）。
- `align`（需要型）：p ≤ q 拦新开多，p ≥ 1−q 拦新开空；`anti`（衰竭型）：镜像。只拦新开 / 反手，已有持仓、止损、离场、仓位不变。

## 预注册
`scratch/mktrend4h/PRE_REGISTER.json` sha256 `61b888a314e8008f379d73c28ca0a19864ee80a301f9bedf3f28ee3236264f2b`（2026-11-28 09:53 PST，看 PnL 前）。24 格：N {60,120,240,480} × q {0.1,0.2,0.3} × {align, anti}。先验 `mk_coin_N120_q0.2_align`，回退 `mk_coin_N240_q0.2_anti`。

## 数据与口径
与波动反馈闸门同一 harness：官方 OKX / Gate USDT 永续 + 现货 4h（scratch/cnmargin4h/deep）+ 官方资金费；同一脚本基线（默认 #1 双均线 50/150）。费用真实（永续 taker 5.1 / maker 2、现货 10 bps）+ 压力（永续 15.1 / 现货 20）。切分：深未见 < 2024-10-21；调参 2024-10-21→2026-03-05；post ≥ 2026-03-05。9 段 = OKX d8 / Gate d8 / OKX d7_noBNB × 3 段 Sharpe。

## 结果（收益% / Sharpe）
基线：OKX d8 深未见 +35.14/0.71 · 调参 +85.08/1.47 · post +72.37/2.47；Gate d8 −4.32/0.08 · +84.25/1.46 · +72.80/2.49；OKX d7 +54.92/0.75 · +92.93/1.56 · +60.37/2.32。

| 格 | 9 段 | OKX d8 post | Gate d8 post | 月 OKX / Gate（好/差） | 深未见 OKX / Gate |
|---|---|---|---|---|---|
| 先验 N120 q0.2 align | 3/9 | +69.31 / 2.39 | +69.84 / 2.41 | 0/2 · 0/2 | +35.87 / −3.59 |
| 回退 N240 q0.2 anti | 3/9 | +56.22 / 2.14 | +57.55 / 2.18 | 0/4 · 2/2 | +20.61 / −14.46 |
| 最好非先验 N240 q0.1 align | 7/9 | +69.50 / 2.49 | +70.49 / 2.51 | 4/5 · 5/4 | +39.12 / −1.80 |
| N240 q0.2 align | 6/9 | +72.46 / 2.48 | +73.05 / 2.49 | 5/4 · 4/5 | +36.22 / +0.03 |

- 24 格中 ≥6/9 仅 3 格；最好格 post 收益比基线低（OKX −2.9 pp、Gate −2.3 pp），只有 Sharpe 微升（+0.02）；逐月 4/5、5/4 < 6/9。N60 / N120 q0.1 几乎不拦任何入场（与基线相同）；anti 型整体更差（post −20 ~ −135 pp）。
- 邻域：N180 8/9、q0.15 7/9、q0.25 6/9，但 N360 0/9、N90 3/9，N 维度塌。
- 安慰剂（±30/60 天、+180/−120/±365 天平移、5 块打乱）：`shift−30d` 9/9、`shuf1` 6/9，不低于真实格 → 不可区分。
- 压力费：最好格 post OKX +65.71/2.39 vs +68.03/2.36（收益更低）、Gate +66.65/2.41 vs +68.94/2.39。
- new8（未调参，先验与最好格）：OKX 先验 pre +17.15/0.51 vs +18.28/0.53、post +9.80/0.66 vs +9.54/0.65；最好格 pre +10.00/0.37、post +8.44/0.59（更差）；Gate 先验 pre +15.62/0.48 vs +16.39/0.50、post +23.65/1.28 vs +23.39/1.27；最好格 pre +12.52 / post +23.14（更差）。

## 结论
先验 3/9、回退 3/9 → **否决**；非先验 7/9 post 收益更低、月份 < 6/9、N 邻域塌、安慰剂不输 → 不进观察名单、不加代码、不改默认、不开纸面。

## 勿重测
不要通过改 N / q / 分位窗口 / align↔anti / 单侧，把 Mann-Kendall 换成 Kendall-tau / Spearman / Sen 斜率 / Cox-Stuart / 游程检验 / 带并列校正的版本，换价格源（高低价、现货、篮子、BTC），换仓位缩放或离场触发来重测「价格对符号秩趋势显著性」机制。

## 文件
- CSV（不入库）：`output/research_mann_kendall_trend_gate_4h.csv`、`output/research_mann_kendall_trend_gate_4h_new8.csv`。
- 脚本（不入库）：`scratch/mktrend4h/{mkpre.py, run.py, new8.py}`、`PRE_REGISTER.json`、`run.log`、`new8.log`。
