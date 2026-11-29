# 长线新族：Chande VIDYA 波动指数动态均线替换默认 #1 4h 方向线（2026-11-28 ~18:20–18:35 PST，研究，不改默认；否决）

- 查重：`docs/STRATEGY_FORMULAS.md`、`docs/*.md`、`output/research_*.csv`（1,522 个）、`scratch/ROTATION_LOCK.txt` 检索 VIDYA / CMO / Chande / 波动指数均线 / 自适应均线：0 条已测记录。相邻已测族的自适应驱动不同：KAMA（效率比 ER，2026-11-10 否决）、FRAMA（分形维数，只作入场闸门测过）、HMA / DEMA / EMA / WMA（固定权重，2026-11-10 否决）、Kalman、小波、Laguerre / Ehlers、dollar / volume bar。本族是唯一用「短期 / 长期已实现波动比」或「|CMO| 相对自身中位数」驱动平滑系数的方向线。
- 公式（因果，各市场自己的已收盘 4h K 线；现货、永续分别算后按默认 `combine` 合成）：
  - `VIDYA_t = a·k_t·C_t + (1 − a·k_t)·VIDYA_{t−1}`，`a = 2/(N+1)`，N = 50（快）/ 150（慢），首个完整根用 SMA_N 作种子；`a·k_t` 封顶 1。
  - `VI sdS_L = std(Δln C, S) / std(Δln C, L)`；`VI cmoN = |CMO_N| / 滚动 500 根中位数(|CMO_N|)`。
  - mode fast：`k = clip(VI, 0, kmax)`（高波动时加快，经典 VIDYA）；mode slow：`k = clip(1/VI, 0, kmax)`（高波动时放慢）。
  - 方向 = sign(VIDYA_快 − VIDYA_慢)，确认 2 根；fastonly = 只把快线换成 VIDYA、慢线仍为 SMA150。执行、止损、仓位、趋势线、BTC 体制、波动目标、调仓、费用全部与默认相同（`run_backtest(signals=...)` 钩子）。
- 预注册：27 格 `scratch/vidya4h/PRE_REGISTER.json`，sha256 `152ecb16d7aeee2b0bfac6f532504c4e4e636b48d55d55c59adaef3b85a04fd6`（看 PnL 前锁定；文件内 created_pst 字段写成占位「18:5x」，实际锁定约 18:21 PST）。6 种 VI × fast/slow × kmax 2/3 = 24 格 + 先验邻域 L40/120、L60/180、fastonly。先验 `vi_sd20_100_fast_k3`，回退 `vi_cmo9_fast_k3`；安慰剂 = VI 滞后 540 根、VI 取下一个币。
- 数据：OKX / Gate 官方现货 + USDT 永续 4h 深历史（`scratch/cnmargin4h/deep`，至 2026-11-23 04:00 UTC）+ 官方资金费；三组：OKX d8 自 2023-02-01、Gate d8 自 2022-07-01、OKX d7（去 BNB）自 2022-04-01；分段：深未见 → 2024-10-21、调参窗 → 2026-03-05、post 2026-03-05 →。真实费（永续 taker 5.1 / maker 2 bps）+ 压力（20 / 15.1 bps）。未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI，官方 4500 根）。
- 同脚本基线：OKX d8 深未见 +35.14% / Sharpe 0.71，调参窗 +85.08% / 1.47，post +72.69% / 2.48；Gate d8 −4.32% / 0.08，+84.25% / 1.46，+73.11% / 2.49；OKX d7 +54.92% / 0.75，+92.93% / 1.56，+60.75% / 2.33。
- 结果：
  - 81 个（格 × 组）里 post Sharpe 胜基线的有 0 个。
  - 先验 `vi_sd20_100_fast_k3` 2/9：post OKX +35.19% / 1.43、Gate +35.55% / 1.45（基线 +72.69 / +73.11），逐月 2/7（三组都是）；深未见 OKX 0.05 vs 0.71、Gate −0.30 vs 0.08；压力费同向更差；new8 调参前段两所都更差（OKX −0.20 vs 0.57）。
  - 回退 `vi_cmo9_fast_k3` 0/9：post OKX +53.23% / 1.95、Gate +53.56% / 1.96，逐月 4/5、4/5、3/6。
  - 最好 `vi_sd20_100_fast_k3_fastonly`（k2 与 k3 完全相同，clip 不起作用）6/9（深未见、调参窗全胜），但 post 三组都输：OKX +55.52% / 2.04、Gate +52.74% / 2.04、d7 +55.40% / 2.13，逐月 2/7、1/8、1/8。安慰剂更好：VI 滞后 540 根 post OKX +64.09% / 2.35、Gate +62.47% / 2.36；VI 换币 深未见 OKX 0.98、Gate 0.55（都高于真实格）→ 前段优势是「快线改成 EMA 类的速度效应」，不是波动信息。邻域 sd10_100 / sd40_200 fastonly 的 post 也都输（+44 ~ +56%）。
  - mode slow（高波动时放慢）全部 post 更差（+20 ~ +50%）；cmo20_fast_k2 post 收益最高（OKX +68.25% / 2.24、Gate +71.02% / 2.31）仍低于基线，深未见 OKX 0.03、Gate −0.11。
- 结论：否决，不改默认，不加可选参数，不上纸面。SMA 50/150 的方向线仍然最好；波动驱动的自适应平滑（无论高波动加快还是放慢）都会在 2026-03 后切掉趋势段。不要再测：换 VI 窗口 / kmax / 基准长度、换 CMO 周期、只换慢线、用 ATR 比代替 σ 比、或把 VIDYA 用作入场闸门 / 离场线——同属本族。
- CSV：`output/research_vidya_volatility_adaptive_ma_signal_4h.csv`（主网格）、`_supp.csv`（安慰剂 + fastonly 邻域）、`_stress.csv`、`_new8.csv`（本地，不入库）；脚本 `scratch/vidya4h/run.py`、`new8.py`、`mkpre.py`。
