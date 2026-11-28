# 长线新族：回升 / 回撤路径不对称（窗口内最大回升 MDU vs 最大回撤 MDD，官方 OKX / Gate 4h 永续）→ 默认 #1 4h 方向性入场闸门（2026-11-28 ~14:12–14:25 PST；否决，仅文档，不改默认、不改纸面）

## 查重
检索 `docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、`output/research_*.csv` 文件名（约 1480 个）、`scratch/ROTATION_LOCK.txt`、`scratch/ltdedupe_20261128/DEDUPE.md`：drawup / 最大回升 / 回撤不对称 / rolling MDD / 窗口内最大回撤（作闸门）均 0 命中。候选 (a) 方差比 / Hurst（`research_variance_ratio_regime.csv`、`research_hurst_rs_regime_gate_*`）、(b) Amihud（2026-11-10 已测）、(c) Kaufman 效率比（`research_efficiency_ratio_gate.csv`）均已测，故选 (d)。相邻但不同：Ulcer Index（只看回撤均方根、作仓位乘子）、Donchian / 区间位置 / Williams %R / Fisher（当前收盘在通道中的位置，不看路径顺序）、符号频率、ER / Hurst / VR（路径幅度比，不分上下行极值）。

## 公式（因果，收盘已知，下根开盘成交）
x = 最近 W 根官方 4h 永续对数收盘价。MDD_W = max_{i≤j}(x_i − x_j)（窗口内最大峰谷回撤），MDU_W = max_{i≤j}(x_j − x_i)（窗口内最大谷峰回升）。A = (MDU − MDD) / (MDU + MDD) ∈ [−1, 1]。
scope coin = 逐币；bk = 币池等权对数指数（平均对数收益累加）。agree：A ≤ −q 拦新开多，A ≥ +q 拦新开空；anti 镜像（A ≥ q 拦新开多＝不追过度拉升，A ≤ −q 拦新开空）。只拦新开仓 / 反手；持仓、止损、离场、仓位不变。

## 预注册（看 PnL 前锁定）
36 格：scope {coin, bk} × W {60, 120, 180} × q {0, 0.25, 0.5} × {agree, anti}。先验 `dda_coin_W120_q0.25_agree`，回退 `dda_bk_W180_q0.25_agree`。`scratch/ddasym4h/PRE_REGISTER.json` sha256 59fbd2b52ea9284592a31f58688c51d84ecdf238fd43cfbf88293c2353c7ef6d，本地 git commit aeaf3b46（PnL 前）。

## 数据与口径
官方 OKX / Gate USDT 永续 + 现货 4h（`scratch/cnmargin4h/deep`，2021-02-22 → 2026-11-23）+ 官方资金费；与符号频率 / 滚动中位数研究同一 harness，同脚本基线（默认 #1）。9 段 = OKX d8（2023-02 起）/ Gate d8（2022-07 起）/ OKX d7_noBNB（2022-04 起）× 深未见(<2024-10-21) / 调参 / post(≥2026-03-05) Sharpe。费用真实（永续 taker 5.1 / maker 2 bps）+ 压力 20/15.1 bps。new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI，官方 4h 最近 4500 根，2024-11-08 起）未调参。

## 结果（收益% / Sharpe）
基线：post OKX d8 +72.37/2.47，Gate d8 +72.80/2.49；深未见 OKX +35.14，Gate −4.32。
- 先验 dda_coin_W120_q0.25_agree：0/9，与基线逐笔相同（虽 27–30% 时间处于拦截态，但 MA 交叉入场时 A 从未落到 −0.25 以下——与默认信号冗余）。new8 也与基线相同。
- 回退 dda_bk_W180_q0.25_agree：0/9；post OKX +44.79/1.84、Gate +45.23/1.86（−27pp），深未见 OKX 14.32、Gate −11.30。
- 36 格最好 8/9 dda_coin_W60_q0.0_agree：post OKX +72.46/2.48、Gate +72.88/2.49（仅 +0.1pp），月 2/1、2/1（几乎不改变交易）；邻域 W48/W75/q0.125 均 6/9 且 post 与基线持平或略差；它的 13 个安慰剂最高 6/9。
- 非先验 post 增益最大 dda_bk_W180_q0.5_anti（不追篮子过度拉升 / 过度下跌）：6/9（调参段三组全差：OKX 82.94 vs 85.08，Gate 81.15 vs 84.25）；post OKX +75.28/2.54、Gate +76.14/2.56（+2.9/+3.3pp），月 3/3、3/3（未达 ≥6/9）；深未见 OKX 50.03、Gate 6.72（好于基线）；new8 pre/post 两所均更好（OKX post 19.44/1.15 vs 9.54/0.65，Gate 34.67/1.71 vs 23.39/1.27，月 3/2、4/2）；压力费 post OKX 70.66 vs 68.03、Gate 72.20 vs 68.94。补充（事后）邻域：W225 9/9、q0.625 8/9、W270 7/9、W144 5/9、q0.375 5/9、coin 版 2/9；补充安慰剂：时移 +30 天 8/9、−60 天 7/9（≥ 真实格 6/9），其余 1–6/9。
- 安慰剂（锚 coin_W60_q0.0_agree，时移 ±30/60/180/−120/±365 天 + 5 次块洗牌）：最高 6/9（−365 天，post 与基线逐位相同）。

## 结论
否决：先验 0/9（与默认冗余、从不改变交易）、回退 0/9（post −27pp）。唯一像样的 bk_W180_q0.5_anti 是事后从 anti 方向挑出的，post 月数仅 3/3、调参段全差，且时移安慰剂得分（8/9、7/9）高于真实格，不满足默认更改门槛（unseen 成立 + post 两所 ≥6/9 月更好），也未到 strong watch，不加纸面。不改默认，无代码改动。可在 post 月数增加后作为“篮子过度延伸不追”弱观察复核（不另起家族）。
**永不再测**：改 W / q / scope / 方向，或回撤—回升不对称的变体（MDD/MDU 比值、对数 vs 简单收益、只用回撤深度或只用回升幅度、Calmar 式回升/回撤比、1d/1w 同类、截面排名版）。
CSV：`output/research_drawup_drawdown_asymmetry_gate_4h.csv`（207 行）、`_supp.csv`（63 行）、`_new8.csv`（20 行）。脚本 `scratch/ddasym4h/run.py`、`supp.py`、`new8.py`（不入库）。
