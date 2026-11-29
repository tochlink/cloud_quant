# 长线出场族：#10 持仓中尾部厚度离场（ES/σ fatness in-trade exit）→ 可选策略 #10 ma_trend_crowd_es（2026-11-29 ~02:49–03:06 PST；先验否决，非先验单点低于弱观察，仅文档）

## 查重（本轮原计划被判为重复）
- 原计划「#10 止损后若信号仍在且价格收复原入场价则半仓再入场」：`docs/STRATEGY_FORMULAS.md` 第 3341 行记录 2026-11-10 13:40 已测「止损后再入场」（`scratch/stopre.py`，`output/research_stop_reentry_rules.csv`）——K 根冷却 / **收复入场价** / 新极值全部更差；另有 `research_reentry_after_stop.csv`、`research_reentry_confirm_after_stop.csv`、`research_post_stop_size_haircut_*.csv`（止损后下一笔减仓）。半仓 = 再入场 × 止损后减仓两个已测机制的组合 → 同一机制，不重测。
- 改测：持仓**中**按持仓方向尾部厚度离场。`rg` ES / 尾部 + 离场 / 减仓 / exit：只有 ES NORM **定仓**（入场时乘子，#10 本身）与「不归一 ES 模式只是降低敞口」；从未把 ES/σ 尾部厚度当作持仓中的离场条件。不同于已测的 ATR / 半波动 / 波动收缩 / MAE / 拥挤资金费止损宽度族（那些改止损距离，本族不改止损，只在尾部变厚时提前全平）。

## 公式（因果，只用已收盘 bar）
- 基线 = #10 原样：side_crowd_cap 5、side_crowd_mult 1.25、name_es_w 120、name_es_k 2，其余生产默认（perp_both 10×、官方资金费、ATR 止损锁定到信号改变）。同一补丁脚本 mode=off 跑基线。
- F = `qtw.strategy.es_tail_fatness`（持仓市场收盘对数收益最近 W 根，F = 尾部 5% ES / (σ·正态 ES/σ)，正态 ≈ 1）；多头取左尾 F_L、空头取右尾 F_S，用第 i−1 根。
- 第 i 根开盘（信号离场之后、入场之前），持仓满足条件 → 按第 i 根开盘价全平（原因「尾部离场」，实费），锁定到信号改变（与止损同口径）：
  - abs：F > t，t ∈ {1.3, 1.4, 1.5}（约为历史 75–95 分位，阈值按 F 分布而非 PnL 设定）；
  - rel：F / F[入场根−1] > r，r ∈ {1.15, 1.25, 1.4}；
  - pct：F > 该币该侧 F 最近 1080 根滚动 q 分位，q ∈ {0.9, 0.95}；
  - × W ∈ {60, 120, 240} = 24 格。

## 预注册（看 PnL 前锁定）
`scratch/esexit4h/PRE_REGISTER.json` sha256 `c698e9bc7dbf15981f8b9dca0ecacce167fa7219f1f3ce19429b8157eeace130`（02:52 PST）。先验 **rel_W120_r1.25**（与 #10 定仓同窗、「入场后尾部变厚」最直接），回退 **abs_W120_t1.4**；安慰剂（先验格与最好格）：fav（换成顺向尾部）、shift540（F 再滞后 540 根）。

## 数据
官方 OKX / Gate USDT 永续 + 现货 4h（`scratch/cnmargin4h/deep`，到 2026-11-23 04:00 UTC）与官方资金费；9 段 = OKX d8（2023-02-01 起）/ Gate d8（2022-07-01 起）/ OKX d7_noBNB（2022-04-01 起）× 深未见（< 2024-10-21）/ 调参（→ 2026-03-05）/ post（→ 2026-11-23）日 Sharpe；post 逐月对基线；未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI，各所最近 4500 根官方 4h）；实费（永续 maker 2 / taker 5.1 bps）+ 压力费（20 / 15.1 bps）。

## 结果（实费；收益 % / Sharpe）
基线 #10：OKX d8 深 +50.75 / 0.91、调参 +111.30 / 1.80、post +76.46 / 2.75；Gate d8 +29.84 / 0.51、+106.16 / 1.76、+74.39 / 2.68；OKX d7 +97.82 / 1.04、+118.58 / 1.80、+76.07 / 2.74。

| 格 | 9 段 | OKX d8 深 / 调参 / post | Gate d8 深 / 调参 / post | post 月 OKX / Gate / d7 | 离场次数 |
|---|---|---|---|---|---|
| **先验 rel_W120_r1.25** | 2/9 | +35.49 / +109.55 / +67.59 | +11.62 / +103.76 / +65.66 | 2/4 · 3/4 · 3/4 | 44 / 58 / 60 |
| 回退 abs_W120_t1.4 | 6/9 | +58.06 / +100.87 / +77.98 | +41.32 / +95.57 / +75.92 | 3/3 · 4/2 · 4/2 | 14 / 22 / 19 |
| 最好非先验 abs_W60_t1.4 | 9/9 | +61.53 / +131.41 / +79.38 (2.97) | +50.57 / +129.17 / +77.39 (2.90) | 5/3 · 5/3 · 6/2 | 66 / 83 / 89 |
| 邻域 abs_W60_t1.3 | 5/9 | post +68.93 | post −7.25 pp | 3/5 · 3/5 · 3/5 | 108 / 144 / 148 |
| 邻域 abs_W60_t1.5 | 7/9 | post −0.15 pp | post −1.63 pp | 2/3 · 2/3 · 3/2 | 29 / 38 / 41 |

- rel 族全部 ≤ 6/9，W60 rel 大幅更差（post −14 … −46 pp）；pct 族 ≤ 6/9，W120 / W240 调参段 −37 … −47 pp。
- 压力费：abs_W60_t1.4 post OKX +73.99 vs +70.76、Gate +72.16 vs +68.92，月 5/3、5/3；先验 post −8.2 / −8.5 pp。
- 安慰剂：abs_W60_t1.4 fav 1/9（post −60 pp）、shift540 1/9（post −14 … −16 pp）；先验 fav 3/9、shift540 0/9 → 尾部方向与时序确有信息，但不足以成为策略。
- 未调参 new8：abs_W60_t1.4 OKX pre +36.52 vs +38.49、post +17.55 vs +16.07（月 5/2）；Gate pre +35.76 vs +37.02、post +29.83 vs +28.89（月 5/2）→ pre 两所略差、post 略好，增量很小。先验 new8 pre 两所 −6 pp。

## 结论
- **否决**。先验 rel_W120_r1.25 2/9、post 两所 −8.9 / −8.7 pp；回退 6/9、调参段 −10 pp。唯一 9/9 的 abs_W60_t1.4 是非先验单点：post 只 +2.6 … +3.0 pp，逐月 5/3、5/3（< 6/9），t 1.3 / 1.5 两侧邻域立刻翻负，new8 pre 更差 → 低于弱观察。不改默认、不改 #10、不加纸面、无代码改动。

## 勿重测（never retest by…）
不要以换 W / 阈值 t / r / q / 滚动分位窗口 / α、改成半仓减仓或分批、加最短持仓、换左右尾或双尾、改锁定方式、移植到默认 #1 或其他策略的方式重测「持仓中 ES/σ 尾部厚度离场」；也不要再测「止损后收复入场价（半仓）再入场」（2026-11-10 已否决）。

## 文件
CSV（不入库）`output/research_es_fatness_in_trade_exit_4h.csv`（block = main / plc / stress）、`output/research_es_fatness_in_trade_exit_4h_new8.csv`；脚本 `scratch/esexit4h/{hook,mkpre,run,new8,board}.py`、`PRE_REGISTER.json(.sha256)`、日志 `main_*.log / plc_*.log / stress_*.log / new8.log`。

## 下一轮（短线，轮换）
先查重后选单笔结构性边际大的 1h 事件新族；本轮顺手核对的长线候选 TIC（被 fed_custody 勿重测覆盖）、ECB CISS（被 euro_sovereign_spread 勿重测覆盖）、OKX 保险基金 4h（官方无历史）均不可选。
