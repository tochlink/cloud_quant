# 长线新族：符号频率 / 趋势纯度（最近 W 根 4h 永续收益中为正的比例，官方 OKX / Gate）→ 默认 #1 4h 方向性入场闸门（2026-11-28 ~12:40–13:10 PST；否决，仅文档，不改默认、不改纸面）

## 查重
检索 `docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、`output/research_*.csv` 文件名、`ROTATION_LOCK.txt`：sign fraction / up-bar fraction / hit ratio / 上涨 K 线占比 / 正收益占比 / 趋势纯度均无命中。相邻但不同：连续同向游程（close_streak_runs）、效率比 / Hurst / 方差比 / DFA（路径幅度比）、跳跃占比（bipower）、高阶矩、站上均线广度（截面）。

## 公式（因果，收盘已知，下根开盘成交）
f_t = 最近 W 根 4h 永续对数收益中 >0 的比例。agree：f ≤ q 拦新开多，f ≥ 1−q 拦新开空；anti 镜像。只拦新开仓 / 反手；持仓、止损、离场、仓位不变。scope bk = 币池等权平均收益，coin = 逐币。

## 预注册
36 格：scope {bk, coin} × W {30, 60, 120} × q {0.40, 0.45, 0.50} × {agree, anti}。先验 `sf_coin_W60_q0.45_agree`，回退 `sf_bk_W120_q0.45_agree`。首次锁定 12:40 PST（sha 4046220766bd4404…，看 PnL 前）；12:55 PST 机器还原后重建环境并完整重跑，数字逐位一致（`scratch/signfrac4h/PRE_REGISTER.json` 为重建版）。

## 数据与口径
官方 OKX / Gate USDT 永续 + 现货 4h（`scratch/cnmargin4h/deep`，至 2026-11-23）+ 官方资金费；与波动聚集研究同一 harness，同脚本基线（默认 #1）。9 段 = OKX d8 / Gate d8 / OKX d7_noBNB × 深未见(<2024-10-21) / 调参 / post(≥2026-03-05) Sharpe。费用真实 + 压力 20/15.1 bps。new8 未跑（主证据已否决）。

## 结果（收益% / Sharpe）
基线 post：OKX d8 +72.37/2.47，Gate d8 +72.80/2.49；深未见 OKX +35.14、Gate −4.32。
- 先验 sf_coin_W60_q0.45_agree：1/9；post OKX +71.55/2.46（月 2 好 5 差）、Gate +69.66/2.41（3/4）；深未见 OKX 34.7、Gate −6.3。
- 回退 sf_bk_W120_q0.45_agree：0/9；post OKX +71.54、Gate +72.21，月 3/5、2/6；深未见 Gate −22.4。
- 36 格最好 6/9（sf_bk_W30_q0.4_agree：post OKX +72.99/2.49、Gate +73.47/2.50，仅 +0.6~0.7pp；月 1/2、2/1，仅 3 个月有差异——几乎不触发）。
- 邻域：W90 / W180 与基线逐位相同（从不触发），W45 Gate 深未见 −6.7（劣于基线），q±0.025 同样稀疏。
- 安慰剂（时移 ±30/60/180/365 天 + 5 次块洗牌，OKX d8）：post +50.6~+73.5%，随机时点同样有 3–4 个月“更好”，无时间特异性。

## 结论
否决：先验 1/9、回退 0/9；最好格是极稀疏触发的噪声，邻域塌缩，安慰剂不区分。不改默认，不加纸面，无代码改动。
**永不再测**：改 W / q / scope / 方向，或正收益占比的变体（中位数收益符号、上涨 K 线占比百分位、加权符号频率、1d/1w 周期同类占比）。
CSV：`output/research_sign_fraction_trend_purity_gate_4h.csv`（213 行）。
