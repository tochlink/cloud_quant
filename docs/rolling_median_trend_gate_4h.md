# 长线新族：滚动中位数（稳健）趋势确认 → 默认 #1 4h 方向性入场闸门（2026-11-28 ~13:20–13:40 PST；否决，仅文档，不改默认、不改纸面）

## 查重
检索 `docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、`output/research_*.csv` 文件名、`ROTATION_LOCK.txt`、`scratch/ltdedupe_20261128/DEDUPE.md`：rolling median price / 中位数均线 / 中位数价格趋势均无命中。相邻但不同：均值型双均线 / KAMA / FRAMA / 波动时钟均线（信号层换均线）、中位数收益（事件统计，非趋势信号）、Theil-Sen 斜率。本族用“中位数代替均值”的稳健趋势状态，仅作为新开仓确认。

## 公式（因果，收盘已知，下根开盘成交）
mm：s = (med_fast − med_slow) / med_slow，med_N 为最近 N 根 4h 永续收盘价的滚动中位数，fast = slow/3（50/150、40/120、60/180）。pm：s = (close − med_N) / med_N。agree：s ≤ −eps 拦新开多，s ≥ +eps 拦新开空；anti 镜像。只拦新开仓 / 反手；持仓、止损、离场、仓位不变。

## 预注册
24 格：变体 {mm, pm} × W {120, 150, 180} × eps {0, 0.01} × {agree, anti}。先验 `med_mm_W150_e0.0_agree`，回退 `med_pm_W150_e0.0_agree`。PRE_REGISTER.json sha256 0a459d3a98c27cab11c497f019e275ce7967fcf78171b89b72c00814765e2c9f，看 PnL 前锁定（`scratch/medma4h/`）。

## 数据与口径
官方 OKX / Gate USDT 永续 + 现货 4h（`scratch/cnmargin4h/deep`，至 2026-11-23）+ 官方资金费；与符号频率研究同一 harness，同脚本基线（默认 #1）。9 段 = OKX d8 / Gate d8 / OKX d7_noBNB × 深未见(<2024-10-21) / 调参 / post(≥2026-03-05) Sharpe。费用真实；未达观察门槛故压力费档跳过；new8 未跑。

## 结果（收益% / Sharpe）
基线：post OKX d8 +72.37/2.47，Gate d8 +72.80/2.49；深未见 OKX +35.14，Gate −4.32。
- 先验 med_mm_W150_e0.0_agree：6/9，但 post 明显更差：OKX +56.74/2.15（月 2 好 7 差），Gate +60.63/2.25（月 3/6）；深未见 OKX +41.6、Gate +7.97 略好；调参段更好（OKX 87.0 vs 85.1，Gate 98.3 vs 84.3）。post 月数远低于 ≥6/9 门槛。
- 回退 med_pm_W150_e0.0_agree：3/9，post OKX +68.76、Gate +69.27，深未见 Gate −15.29。
- 24 格最好 7/9（med_pm_W180_e0.01_agree：post OKX +71.88/2.47、Gate +72.75/2.50，仅差 ±0.5pp，几乎不触发，月 2/4、3/3）。
- 邻域（围绕最好格 pm_W180_e0.01）：W144 5/9、W225 2/9（post OKX +71.82/2.45 略差）、eps0.02 6/9 且与基线逐位相同（从不触发）——没有稳定平台。
- 安慰剂（时移 ±30/60/180/365 天 + 5 次块洗牌）：时移 −30 天的 PLC 得 9/9、−365 天 8/9，高于真实格，无时间特异性。
- 机制诊断：mm 中位数差与均值双均线几乎同向，先验格 post 约一半时间在拦一侧（拦多占比 0.533 / 拦空 0.465），等于把默认再次过滤一遍，post 趋势被砍。

## 结论
否决：先验 post 两所均更差且月数 2/7、3/6；最好格只是稀疏触发的噪声，安慰剂得分更高。不改默认，不加纸面，无代码改动。
**永不再测**：改 W / eps / fast 比例 / 方向，或中位数的变体（滚动中位数均线交叉、价格对中位数偏离、截尾 / Winsor 均线、分位数均线、Hampel 滤波趋势）。
CSV：`output/research_rolling_median_trend_gate_4h.csv`（123 行）。
