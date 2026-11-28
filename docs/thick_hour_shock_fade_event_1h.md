# 短线新族：周内小时季节性冲击 × 结构性冷 / 热时段 → 逐币 1h 永续事件（2026-11-28 ~12:45–13:30 PST；先验否决，非先验热时段反转列弱观察 → 影子子账本 #24）

- 族名：预注册 `thin_hour_shock_event_1h`（`scratch/thinhour1h/PRE_REGISTER.json`，sha256 `b7468ecdb30792c80faafdd52499c7d6f483119f94dec0e83e62fed447d8e921`，看任何 PnL 前锁定，之后未改）。脚本 `scratch/thinhour1h/{prereg,run,analyze,supp,clus,parity}.py`（研究脚本不推送）。
- 结果 CSV（不入库）：`output/research_thick_hour_shock_fade_event_1h.csv`（scorecard / grid / supp 邻域 + 安慰剂 / cluster 聚类稳健四段）。

## 查重
docs/STRATEGY_FORMULAS.md、docs/*.md、`output/research_*.csv`（1,476 个）中检索 hour-of-week / 周内小时 / 季节调整 / seasonal adj / 同时段 / 周末冲击：0 条。已否决的近邻：纯 1h 冲击（σ168 z）顺 / 逆（低量冲击 `low_volume_impulse_event_1h` 的同脚本基线）、低量 / 放量冲击（CGW，按**本根实际成交量**）、单币特质冲击（L24/72 相对篮子）、闪崩 / 插针 / 投降（篮子级）、固定时段季节性（只看时钟、不看冲击）。本族首次用**该币自己同一周内小时的典型波动**做冲击尺度，并用**同时段历史成交量占比**（结构性流动性，不是本根成交量）区分冷 / 热时段。

## 公式（因果，逐币，只用已收盘 K 线）
- `r_i = ln(C_i / C_{i−1})`；`scale_i = mean(|r_{i−168k}|, k = 1..12)`（有效 ≥ 8 周）；`z_i = r_i / scale_i`。
- `rel_i = median(V_{i−168k}, k = 1..12) / median(V_{i−2016..i−1})`（全时段 ≥ 1,500 根）。
- 事件：`|z| ≥ k`，且 thin：`rel ≤ τ` 或 thick：`rel ≥ 1/τ`。方向 fade = −sign(r)、follow = sign(r)。第 i+1 根开盘吃单入场，第 i+1+H 根开盘离场；同币不重叠；扣官方资金费；每边 5.1 bps（压力 15.1）。
- 预注册 32 格：τ {0.6, 0.75} × k {4, 6} × {thin, thick} × {fade, follow} × H {12, 24}。先验 `thin_tau0.75_k4.0_fade_H12`（冷时段 = 薄盘口上的扫止损，流动性回来后回吐），回退 `thin_tau0.6_k6.0_fade_H24`。同脚本基线：不分时段的季节性冲击 `BASE_all_*`、经典 σ168 冲击 `BASE_sig168_*`。
- 8 槽：OKX d8 train（深度未见 < 2024-10-21）/ test / post（≥ 2026-03-05）、未调参 new8 三段、Gate d8 post / 窗口。可用 = 8/8 为正。

## 数据
OKX 官方 1h USDT 永续 d8（2022-01-29 07:00 → 2026-11-27 19:00 UTC）、未调参 new8（LINK LTC DOT TRX BCH ATOM NEAR UNI）、Gate 官方 1h d8（2025-09-24 08:00 →）；OKX 官方深历史资金费 / Gate 官方资金费。无模拟、无回填。

## 结果（净 bps / 笔，真实费）
- **先验 thin_tau0.75_k4_fade_H12：4/8** — OKX d8 +3.5 / **−32.6** / +10.0（1,282 / 664 / 343 笔），new8 +14.0 / −12.3 / +7.2，Gate post −2.5、窗口 −15.9；压力费 post −10.0 / −22.5。否决。
- **回退 thin_tau0.6_k6_fade_H24：6/8** — +39.2 / **−28.6** / +63.1，new8 +64.8 / −35.7 / +91.3，Gate +39.3 / +92.7；test 两套币池都亏。否决。
- 冷时段 follow 全部为负；冷时段 fade 的 test 段 8 格全负 → 「冷时段扫止损回吐」假设不成立。
- **非先验 thick（热时段）fade 一致为正**；8/8 只有 2 格：
  - `thick_tau0.6_k6_fade_H24`：OKX d8 **+158 / +92 / +139**（135 / 51 / 50 笔，post t 2.60），new8 +166 / +246 / +150，Gate post +174、窗口 +152；压力费 post +119 / +154；post 逐月 OKX 4/6、Gate 4/5（有事件的月份）。
  - `thick_tau0.6_k6_fade_H12`：+17 / +37 / +84，new8 +94 / +61 / +52，Gate +66 / +94。
  - 热时段 follow 全部大幅为负（−40 ~ −200），与 fade 镜像。事件集中在工作日 13–16 UTC（美股开盘 / 美国数据），周末无事件。
- 邻域（逐笔均值，8 槽）：k 4 / 5 / 7、τ 0.55 / 0.65、H 6 / 12 / 36 / 48 全部或几乎全部为正（k4 new8 train / test −12；τ0.75 OKX train −38）。
- 同时段随机安慰剂（同币、同为热时段的随机根、同方向序列，200 次）：分位 97.5–100（各槽）；±168h 平移（同周内小时）均值多为负或小正。
- 同脚本基线：不分时段 `BASE_all_k6_fade_H24` 7/8（test −47.7）；经典 σ168 冲击 k3 / k4 fade 0–3/8、post −3 ~ −19 → 热时段条件有明确增量。
- **聚类稳健（按触发小时汇总）**：`thick_tau0.6_k6_fade_H24` t：OKX d8 1.69 / **0.63** / 1.69，new8 1.56 / 1.31 / 1.31，Gate 2.30 / 2.18；OKX test 段 97% 的盈利来自同一个小时（多币同时冲击），按小时等权均值 test −46 bps。

## 结论
**先验与回退否决（4/8、6/8）**；非先验「热时段季节性冲击反转」逐笔 8/8、邻域与安慰剂好、每笔边际远大于费用，但：非预注册、聚类 t < 2（OKX 三段）、test 段靠单一小时、post 逐月 4/6 未达 6/9 → **弱观察**。不改默认；作为可选短线策略 #24 `thick_hour_shock_fade_1h` 进影子子账本（8788 等实例的 shadow_books，只记录、live 关）做真实纸面前向检验。实现 `qtw/strategies.py::sig_thick_hour_shock_fade`（与研究逐事件一致：OKX d8 236/236、Gate 55/55），影子取 2,300 根 1h（`bars` 字段，`qtw/shadow.py`）；单币名义上限 12.5%，50×ATR 灾难线，持有 24h。

勿重测（never retest by…）：改 τ / k / H / 周数 / scale 口径（均值 / 中位数 / RMS）、冷↔热 / 顺↔逆、成交额代替成交量、按时钟固定时段代替 rel、加趋势 / 资金费 / BTC 体制过滤、改 15m / 4h、篮子级或 BTC 单币版本，或用「同时段波动 / 成交量季节性归一」再包装 1h 冲击顺逆。热时段反转只在影子里前向复核（至少 20 笔、跨 ≥ 4 个月后再评）。

下一轮（长线）：换未测长线族（先查重）。
