# 长线新族：波动反馈 / 杠杆效应状态（corr(前一天收益, 随后一天绝对收益路径)，官方 OKX / Gate 4h 永续）→ 默认 #1 4h 方向性入场闸门（2026-11-28 ~08:40–08:55 PST，研究；先验 / 回退否决，非先验格弱观察 → 纸面 8804，不改默认）

## 查重
本轮候选 (a) Lo-MacKinlay 方差比（`output/research_variance_ratio_regime.csv`，2026-11-10，VR(q) 入场闸门已否决）、(b) Kaufman 效率比（`research_efficiency_ratio_gate.csv`）、(c) 站上均线广度与 (d) 截面收益离散度（`research_market_breadth_dispersion_gate.csv`、`cs_dispersion_herding_shock_event_1h`）都已测过 → 跳过。自选新族 (e)：在 `docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、约 1,452 个 `output/research_*.csv` 文件名、`/workspace/scratch` 目录名与 `ROTATION_LOCK.txt` 中检索 `leverage effect / 杠杆效应 / volatility feedback / 波动反馈 / return-vol corr / 收益-波动相关 / inverse leverage / GJR / EGARCH / news impact`：0 个真正命中（唯一命中是一句「单纯降杠杆效应」的描述）。区别于：下行半方差闸门（下行波动水平）、分位尾部不对称 / 高阶矩（无条件分布形状）、波动体制 / GARCH 仓位（波动水平预测）、1h 已实现偏度冲击、方差比 / 效率比 / Hurst / 分形（有符号收益的自相关）、价量相关（成交量）。

## 公式（因果，收盘可知，与 #1 信号同一时刻，下一根开盘执行）
- r_s = ln C_s − ln C_{s−1}（官方 USDT 永续 4h 收盘）。
- x_s = Σ_{k=6..11} r_{s−k}（前一天收益），y_s = Σ_{k=0..5} |r_{s−k}|（随后一天的绝对收益路径）。
- rho_t = Pearson corr(x_s, y_s)，s ∈ (t−W, t]。scope `bk` = 本书币池等权平均对数收益（≥3 币）；scope `coin` = 每个币自己。
- p_t = 前 540 根（90 天）rho 中严格小于 rho_t 的比例。
- `align`：p ≤ q 拦新开多（典型杠杆效应：下跌后放波动、上涨后平静 → 上行脆弱），p ≥ 1−q 拦新开空（反杠杆：上涨后放波动 → 轧空风险）。`anti` 为镜像。只拦新开仓 / 反手，已有同向持仓、止损、离场、仓位不变。

## 预注册（看 PnL 前锁定）
`scratch/levfb4h/PRE_REGISTER.json` sha256 `28b08874f3ca7473837d35531d61abc9755498a6445c6ed399bc0d6351aadd8e`（2026-11-28 08:39 PST）。36 格：scope {bk, coin} × W {90, 180, 540} × q {0.1, 0.2, 0.3} × {align, anti}。先验 `lf_bk_W180_q0.2_align`，回退 `lf_coin_W540_q0.2_align`。

## 数据
官方 OKX / Gate USDT 永续 + 现货 4h K 线（`scratch/cnmargin4h/deep`，至 2026-11-23 04:00 UTC；默认 #1 现货+永续合成信号）与官方资金费，同一脚本基线（与金融动荡闸门研究同一 harness）。new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI）用 qtw 官方缓存最近 4500 根。费用：真实（永续 taker 5.1 / maker 2 bps，现货 10）+ 压力（永续 15.1 / 现货 20）。切分：深未见 < 2024-10-21；调参段 2024-10-21 → 2026-03-05；post ≥ 2026-03-05。9 段 = OKX d8 / Gate d8 / OKX d7_noBNB × 3 段 Sharpe。

## 结果（收益% / Sharpe；月 = post 逐月 好/差）
基线：OKX d8 深未见 +35.14/0.71 · 调参 +85.08/1.47 · post +72.37/2.47；Gate d8 −4.32/0.08 · +84.25/1.46 · +72.80/2.49；OKX d7 +54.92/0.75 · +92.93/1.56 · +60.37/2.32。

| 格 | 9 段 | OKX d8 post | Gate d8 post | 月 OKX / Gate | 深未见 OKX / Gate / d7 |
|---|---|---|---|---|---|
| 先验 lf_bk_W180_q0.2_align | 0/9 | +67.40 / 2.36 | +67.27 / 2.36 | 2/5 · 3/5 | +15.22 / −14.12 / +36.89 |
| 回退 lf_coin_W540_q0.2_align | 0/9 | +39.41 / 1.68 | +42.02 / 1.74 | 1/8 · 2/7 | +14.21 / −19.42 / +29.09 |
| 最好非先验 lf_coin_W90_q0.2_align | 9/9 | +75.09 / 2.54 | +76.11 / 2.57 | 4/4 · 5/3 | +42.56 / +6.07 / +68.62 |
| 同簇 lf_bk_W90_q0.1_align | 9/9 | +73.15 / 2.49 | +73.58 / 2.51 | 1/0 · 2/0 | +41.83 / +8.44 / +61.73 |

- 36 格中 12 格 ≥ 6/9，集中在 W90 align（bk q0.1 9/9、bk q0.2 8/9、coin q0.1 8/9、coin q0.2 9/9）；W540 align 全部 0–2/9。
- 最好格拦截占比：多 ≈ 0.20–0.25、空 ≈ 0.20–0.22，三段稳定。
- 压力费（最好格）：post OKX +71.42/2.45 vs +68.03/2.36、Gate +72.38/2.48 vs +68.94/2.39、d7 +59.26/2.29 vs +56.99/2.22，三书 3/3 段更好，但逐月 3/5。
- 生产代码路径（`volfb_gate_enabled`，回测 LGB 同口径逐币拦截）复现：调参段 / post 与研究钩子完全一致，深未见 OKX +43.45/0.84、Gate +4.84/0.21（研究钩子 +42.56 / +6.07，止损后再入场语义差异）。

## new8（未调参）
最好格：OKX pre +24.06/0.64 vs +18.28/0.53、post +9.83/0.68 vs +9.54/0.65（月 5/4）；Gate pre +24.02/0.64 vs +16.39/0.50、post +24.76/1.36 vs +23.39/1.27（月 5/4）。压力费 OKX post 7.60 vs 8.02 略差，Gate 22.35 vs 22.27 持平。先验 new8：pre 两所都更差（OKX +7.05 vs +18.28、Gate +10.20 vs +16.39），post OKX 更好（+13.53 vs +9.54）、Gate 更差（+17.66 vs +23.39），不一致。

## 邻域 / 安慰剂
- 邻域（围绕最好格）：q 0.15 → 9/9（post +74.35 / +75.41），q 0.25 → 7/9；但 W 120 → 1/9、W 270 → 1/9、W 360 → 4/9（深未见与调参段塌）。W 维度不稳。
- 安慰剂 13 个（±30/60 天、+180/−120/±365 天平移、5 个 180 根块打乱）：0–4/9，真实格 9/9 明显突出。

## 结论
先验 / 回退 0/9 → **否决**（不改默认）。非先验 `lf_coin_W90_q0.2_align` 9/9、安慰剂干净、q 邻域稳、new8 两所 pre/post 都更好、压力费仍更好，但 post 边际薄（OKX +2.7 pp / Sharpe +0.07，Gate +3.3 pp / +0.08）、逐月 4/4、5/3（< 6/9）、W 邻域塌 → **弱观察**：做成可选闸门 `volfb_gate_*`（默认关），纸面前向检验 **8804 paper-volfb**（`QTW_VOLFB_GATE=1`，只纸面、实盘关）。

## 代码
- `qtw/volfb_gate.py`（`rho_series` / `pct_series` / `block_mask` / `state`，回测与引擎同一函数，逐币；历史不足或数据过旧时失败开放）。
- `qtw/settings.py`：`volfb_gate_enabled`（默认 False）、`volfb_gate_w`（90）、`volfb_gate_q`（0.2）、`volfb_gate_window`（540）+ 校验 + `QTW_VOLFB_GATE=1`。
- `qtw/backtest.py`：逐币 FBL / FBS 掩码（第 i 根开盘用 [i−1]），新开与反手（SAR）都检查；`summary.volfb_gate` 给拦截根数。
- `qtw/engine.py`：开启时 K 线需求 ≥ W + window + 22 根；逐币 `volfb_rho` / `volfb_pct` / `volfb_block_long|short` / `volfb_ok`，说明文字，开仓过滤。
- `tests/test_volfb_gate.py`（5 项）：与显式公式一致、不看未来、align 掩码 / 关闭 / 失败开放、设置校验与环境变量、回测逐币推迟入场。全量 583 项通过。

## 勿重测（never retest by…）
不要通过改 W / q / 分位窗口 / h（日长）/ align↔anti / 单侧 / scope（单币 ↔ 篮子 ↔ BTC）来重测本族；不要把 Pearson 换成 Spearman / Kendall、把 |r| 换成 r² / 高低价区间 / Parkinson、把前一天收益换成前一根或前一周、换 GJR / EGARCH 不对称参数 γ、换成仓位缩放或离场触发、换 1h / 1d 周期、或换 new8 / 16 币池来重测同一「收益 → 后续波动」不对称机制。8804 前向结果出来前不要在现有历史上再挖本族。

## 文件
- CSV（不入库）：`output/research_volatility_feedback_gate_4h.csv`（36 格 + 13 安慰剂 + 5 邻域 + 压力费行）、`output/research_volatility_feedback_gate_4h_new8.csv`。
- 脚本（不入库）：`scratch/levfb4h/{mkpre.py, run.py, new8.py, parity.py}`、`PRE_REGISTER.json(.sha256)`、`run.log`、`new8.log`。
- 纸面：`data/paper-volfb/run.sh`（8804，本地）。2026-11-28 08:52 PST 开 8 个空单（与 #1 同向；当时 8 币 rho 分位都 ≤ 0.05 → 只拦多，不拦空）。
- 下一轮（短线）：另行查重后再定。
