# 短线新族：单币「量能确认 / 稀薄」大幅冲击（W 小时 z 冲击 × 成交量分位）1h 事件（2026-11-28 ~10:15 PST，研究，不改默认；否决）

## 查重
docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv（1,463 个）：已有成交量冲击（basket_volume_shock、gate_longtail_volsurge）、量价相关闸门、吸收（放量不推进）、15m 影线冲击、特质冲击、篮子急跌反弹，均不含「单币 W 小时大幅位移 × 同窗成交量的因果分位（稀薄 vs 放量）」二分后的顺 / 逆向事件。

## 公式
- 每币已收盘第 i 根：R = ln(C[i]/C[i−W])；σ = 截至 i−W 的 720 根 1h 对数收益标准差；z = R/(σ√W)。Vol = 第 i−W+1..i 根成交量之和；vp = 此前 720 个滚动 W 窗成交量之和中低于 Vol 的比例（因果）。thin：vp ≤ 0.30；thick：vp ≥ 0.70。事件：|z| ≥ k 且量能状态成立。
- contra = 逆冲击方向（z>0 做空），follow = 顺冲击。下一根开盘入场，持有 H 根，按币计、同币重叠跳过。费用 taker 5.1 bps / 边（压力 15.1）+ 官方资金费。指标：每笔平均 bps。
- 预注册 48 格（sha256 `b049855da432b13c81c7228df230e50f3d34204967af2d0416a069e2736c6791`，PRE_REGISTER.json，先于任何 PnL）：W {6,24} × k {3,4} × {thin,thick} × {contra,follow} × H {12,24,48}。先验 W24_k3_thin_contra_H24，回退 W6_k3_thin_contra_H24。

## 数据
OKX 官方 1h USDT 永续默认 8 币（2022-01-29 → 2026-11-27 19:00 UTC）、OKX 未调参 new8、Gate 官方 1h d8（2025-09-24 →）、官方资金费。分段：train（深度未见 < 2024-10-21）/ test / post（2026-03-05 起）/ Gate 窗口。

## 结果
- **结构性发现**：thin 的 24 格（含先验与回退）在所有数据上事件数为 0 —— |z| ≥ 3 的大幅位移在 OKX 8 币 5 年里从未出现在同窗成交量处于最低 30% 分位时；大波动必然伴随放量，「稀薄冲击」这一前提不成立。先验与回退 = 空。
- 剩余 24 格（thick）：0 格全 8 切片为正，最高 7/8。
- 非先验最佳 W6_k4_thick_contra_H24（6h |z|≥4 放量冲击后逆向，持有 24h）：okx_d8 train +39.4 / test +71.4 / post +84.4 bps（n 395 / 214 / 102，t_post 1.8）；new8 +77.4 / +169.8 / **−12.6**；gate post +84.9、窗口 +87.5；压力费 test +51.4 / post +64.4；随机时点安慰剂分位 test 100 / post 99.5；post 月 7/9（OKX、Gate）；但时间平移安慰剂 ±24h / ±168h post 全为负（−55 … −728）。邻域不稳：k3 同窗 post +4.6、H48 −5.4；W24 同类 post −108。
- 基线（W24 k3 不分量能）：contra post −52 … −210，follow post +32 … +189，train / test 与 post 方向相反，量能分位未带来稳定增量。
## 结论
**否决**（先验 / 回退为空，不满足预注册）。W6_k4_thick_contra_H24 为 7/8 的事后非先验格，样本 post 仅 102 笔、48 格多重比较、new8 post 为负、与已否决的特质冲击 / 15m 影线 / 篮子急跌反弹同源，只记「弱观察（未实现）」，不进纸面、不加影子子账本、不改默认、无代码改动。
勿重测：换 W / k / vp 分位阈值 / H / 方向、用 thin 放宽阈值（k<3 或 vp≤0.5）、改用 15m 或 4h、改用篮子或 BTC 代替单币、成交额（美元量）代替成交量；也勿把 W6_k4_thick_contra 当作闸门或 #13/#14 的离场条件重复评估。

CSV：`output/research_thin_volume_impulse_fade_event_1h.csv`（不入库）；脚本 scratch/thinmove1h/。
