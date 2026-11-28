# 长线新族：波动聚集强度（日绝对收益路径的滞后 1 日自相关，官方 OKX / Gate 4h 永续）→ 默认 #1 4h 对称入场闸门（2026-11-28 ~09:45–10:00 PST，研究；否决，仅文档）

## 查重
在 `docs/STRATEGY_FORMULAS.md`（全部轮换记录）、全部 `docs/*.md`、约 1,458 个 `output/research_*.csv` 文件名、`/workspace/scratch` 目录名与 `ROTATION_LOCK.txt` 中检索 `vol persistence / volatility persistence / 波动持续 / 波动自相关 / 波动率自相关 / volatility autocorr / vol clustering / clustering / 波动聚集 / 长记忆 / long memory / squared return`：0 命中。区别于：波动反馈闸门（8804，**有符号**前一天收益 → 后一天绝对收益，方向性不对称；两者 rho 逐币相关均值 −0.02，几乎正交）、GARCH / EWMA 仓位（波动**水平**预测）、波动体制 / vol-of-vol（波动水平 / 离散度）、方差比 / 效率比 / Hurst / DFA（**有符号**收益自相关）、跳跃占比（bipower）、K 线内噪声比（Parkinson / GK）。

## 公式（因果，收盘可知，与 #1 信号同一时刻，下一根开盘执行）
- r_s = ln C_s − ln C_{s−1}（官方 USDT 永续 4h 收盘）。
- y_s = Σ_{k=0..5} |r_{s−k}|（一天的绝对收益路径），x_s = y_{s−6}（前一天）。
- rho_t = Pearson corr(x_s, y_s)，s ∈ (t−W, t]（波动的可预测性 / 聚集强度）。scope `bk` = 本书币池等权平均对数收益（≥3 币）；`coin` = 每个币自己。
- p_t = 前 540 根 rho 中严格小于 rho_t 的比例。
- `weak`：p ≤ q 时两侧都不新开仓（波动不可预测 → 2×ATR 止损与波动目标仓位失准）；`strong`：p ≥ 1−q 时两侧都不新开仓（持续湍流体制）。只拦新开 / 反手，已有持仓、止损、离场、仓位不变。

## 预注册（看 PnL 前锁定）
`scratch/volclust4h/PRE_REGISTER.json` sha256 `519ef6f7a67306fafd481c366a19a1b7952315c6fbc9e2f4698c08d829ea4016`（2026-11-28 09:47 PST）。36 格：scope {bk, coin} × W {90, 180, 540} × q {0.1, 0.2, 0.3} × {weak, strong}。先验 `vc_coin_W180_q0.2_weak`，回退 `vc_bk_W540_q0.2_weak`。

## 数据
官方 OKX / Gate USDT 永续 + 现货 4h K 线（`scratch/cnmargin4h/deep`，至 2026-11-23 04:00 UTC；默认 #1 现货+永续合成信号）与官方资金费；与波动反馈闸门同一 harness、同一脚本基线。new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI，未调参）用 qtw 官方缓存最近 4500 根（2024-11-08 → 2026-11-28 12:00 UTC）。费用：真实（永续 taker 5.1 / maker 2 bps，现货 10）+ 压力（永续 15.1 / 现货 20）。切分：深未见 < 2024-10-21；调参段 2024-10-21 → 2026-03-05；post ≥ 2026-03-05。9 段 = OKX d8 / Gate d8 / OKX d7_noBNB × 3 段 Sharpe。

## 结果（收益% / Sharpe；月 = post 逐月 好/差）
基线：OKX d8 深未见 +35.14/0.71 · 调参 +85.08/1.47 · post +72.37/2.47；Gate d8 −4.32/0.08 · +84.25/1.46 · +72.80/2.49；OKX d7 +54.92/0.75 · +92.93/1.56 · +60.37/2.32。

| 格 | 9 段 | OKX d8 post | Gate d8 post | 月 OKX / Gate | 深未见 OKX / Gate / d7 |
|---|---|---|---|---|---|
| 先验 vc_coin_W180_q0.2_weak | 5/9 | +66.89 / 2.40 | +68.23 / 2.44 | 2/5 · 2/5 | +31.10 / +1.67 / +61.19 |
| 回退 vc_bk_W540_q0.2_weak | 5/9 | +64.41 / 2.27 | +64.80 / 2.29 | 3/5 · 4/4 | +24.82 / −2.49 / +60.90 |
| 最好非先验 vc_bk_W180_q0.1_strong | 7/9 | +73.77 / 2.50 | +74.83 / 2.53 | 3/3 · 3/3 | +36.83 / −9.27 / +26.42 |

- 规律：weak 模式普遍抬高调参段（+98~130%）但 post 三书全部变差；strong 模式 post 略好但调参段 / 深未见常变差 → 两侧都不一致。
- 0 格同时满足「深未见三书更好 + post 两所更好」。
- 最好格压力费：post OKX +69.84/2.40 vs +68.03/2.36、Gate +70.88/2.43 vs +68.94/2.39，但深未见 Gate −17.89 vs −14.40、d7 +16.34 vs +41.68 更差。
- 邻域（最好格）：W120 / W270 / W360 / q0.05 / q0.15 post 都略好（+71.97 ~ +76.85），但深未见 OKX 5 格中 4 格更差（+24.55 ~ +37.88 vs +35.14）、Gate 4/5 更差。
- 安慰剂（最好格，8 个平移 + 5 个 180 根块打乱）：最高 6/9（−120 天平移，post +73.56 / +73.79，与真实格几乎一样）→ 真实格不突出。另以 weak 锚 vc_bk_W180_q0.1_weak 做的 13 个安慰剂最高 7/9（shuf5）。

## new8（未调参）
- 先验：OKX pre +22.14/0.60 vs +18.28/0.53、post +17.04/1.02 vs +9.54/0.65（月 6/1）；Gate pre +19.57/0.56 vs +16.39/0.50、post +33.71/1.67 vs +23.39/1.27（月 6/1）；压力费同向。**但核心 d8 / d7 三书 post 全部更差、月 2/5**，不一致。
- 回退：pre 更好、post 两所明显更差（OKX +1.00 vs +9.54，Gate +0.68 vs +23.39）。
- 最好非先验：pre 两所更差（OKX +7.52 vs +18.28，Gate +5.87 vs +16.39），post 大幅更好（+46.5 / +46.8，单段趋势捕获），不一致。

## 结论
**否决**（仅文档）：先验 / 回退 5/9 且核心书 post 更差；最好非先验 7/9 边际极薄（post OKX +1.4 pp / Sharpe +0.03，Gate +2.0 pp / +0.04）、逐月 3/3、Gate 深未见更差、邻域深未见塌、安慰剂 6/9 与之相当。不改默认、不写代码、不开纸面实例（8788 / 8789 / 8792 / 8801–8805 未动）。

## 勿重测（never retest by…）
不要通过改 W / q / 分位窗口 / h（日长）/ weak↔strong / 单侧 / scope（单币 ↔ 篮子 ↔ BTC）重测本族；不要把 |r| 换成 r² / 高低价区间 / ATR、把滞后 1 日换成滞后 1 根 / 1 周 / 多滞后 ACF 和 / Ljung–Box Q / 长记忆 d 估计、换 GARCH α+β 持续性 / HAR-RV 系数、换 Spearman / Kendall、换成仓位缩放或离场触发、换 1h / 1d 周期、或换 new8 / 16 币池来重测同一「波动可预测性 / 波动聚集强度」机制。

## 文件
- CSV（不入库）：`output/research_volatility_clustering_gate_4h.csv`（36 格 + 13 安慰剂 + 5 邻域 + 压力费行）、`output/research_volatility_clustering_gate_4h_supp.csv`（最好格 13 安慰剂 + 诊断）、`output/research_volatility_clustering_gate_4h_new8.csv`。
- 脚本（不入库）：`scratch/volclust4h/{mkpre.py, run.py, supp.py, new8.py}`、`PRE_REGISTER.json(.sha256)`、`run.log`、`supp.log`、`new8.log`。
- 下一轮（短线）：另行查重后再定。
