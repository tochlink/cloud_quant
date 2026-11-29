# 长线新族：截面收益偏度（16 币官方永续 cross-sectional skewness / 窄幅领涨 vs 个别币崩盘）体制 → 默认 #1 4h 入场闸门（2026-11-29 ~14:15–14:35 PST，研究，否决）

- 想法：某天 16 个币的 L 日收益在**币与币之间**的分布形状——截面偏度为正 = 少数币暴涨、其余平平（彩票式窄幅领涨 / 投机过热）；为负 = 少数币暴跌（个别币爆雷 / 去杠杆）。文献：Jondeau–Zhang–Zhu 2019 平均偏度、Zhang 2005 截面偏度预测市场收益。用作默认 #1（50/150 双均线）只拦新开仓 / 翻向的体制闸门；持仓、止损、离场、仓位、执行不变。
- 查重（中英同查）：`截面偏度 / 横截面偏度 / cross-sectional skew / XS skew / xs_skew` 在 docs/STRATEGY_FORMULAS.md、docs/*.md、约 1,600 个 output/research_*.csv、ROTATION_LOCK、scratch/dedupe_20261129_*/DEDUPE.md、记忆均 0 命中。已测且不同：截面离散度（二阶矩，market_breadth_dispersion_gate、cs_dispersion_herding）、逐币 / 篮子**时间序列**已实现偏度（higher_moment_lottery_gate、basket_realized_skew 1h 勿重测）、截面排名持续性（xs_rank_persistence_gate_4h）、beta 族（btc_beta_gate「beta 族已覆盖」，故本轮未选 beta 离散度）。
- 数据（仅官方）：OKX / Gate 官方 USDT 永续 4h K 线（D8 `scratch/cnmargin4h/deep`，N8 = LINK LTC DOT TRX BCH ATOM NEAR UNI 复用 `scratch/xsrankp4h/deep`）；按 UTC 日取完整日（6 根）收盘，OKX 面板 2021-02-24 → 2026-11-29、Gate 2022-05-05 → 2026-11-29；缺日 NaN，不插值、不回补、不用现货替代永续；官方资金费；特征按交易所匹配。
- 公式：a_i = ln P_{i,d} − ln P_{i,d−L}；有值币 m ≥ 12 时 G1 = [mean((a−ā)³)/mean((a−ā)²)^1.5]·√(m(m−1))/(m−2)；sm_L = G1 的 30 日均值（min 24）。形式：lvl_n0：sm > 之前所有日 sm 的扩张中位数（min 180 日，shift 1，无前视）；trend_n90：sm > 近 90 日均值；chg_n30：sm − sm[30 日前] > 0。D 日值从 D+1 04:00 UTC 起生效，ffill 到 4h；NaN 放行。侧别：long_off / short_off（flag=0 拦新空）/ contra_both / cap_short_off / idle0。截面偏度结构性为正（OKX sm7 均值 0.66、sm1 0.62）。
- 预注册：{L1, L7, L30} × 3 形式 × 5 侧 = **45 格**。v1 sha `a5005030…` 14:17:33 PST 锁定后，仅看特征分布（未看 PnL）发现偏度几乎恒 > 0，lvl_n0「sm > 0」会是近常数 flag，于 14:18:05 PST 改为相对扩张中位数（v2 sha `daa1165c…be85ff`，amendment 字段写明，其余不变）。先验 `xk7_lvl_n0_long_off`（周收益截面偏度高 = 彩票过热 → 不开新多），回退 `xk30_trend_n90_long_off`。
- 切片：OKX d8（2023-02 起）/ Gate d8（2022-07 起）/ OKX d7_noBNB（2022-04 起）× 深未见（< 2024-10-21）/ 调参段（→ 2026-03-05）/ post（→ 2026-11-23）日度 Sharpe = 9 槽；post 逐月对同脚本基线（与 xs_rank_persistence 同一基线逐位一致）。费率：永续 taker 5.1 bps + 官方资金费；压力档现货 20 / 永续 15.1 bps。

## 结果（output/research_xs_return_skewness_gate_4h.csv 222 行；_new8.csv 12 行）

| 格 | 9 槽 | Sharpe 深/调/post：OKX d8 · Gate d8 · OKX d7 | post 收益 OKX / Gate / d7 | post 月好/差 OKX · Gate · d7 |
|---|---|---|---|---|
| 基线（默认 #1） | — | 0.71/1.47/2.49 · 0.08/1.46/2.51 · 0.75/1.56/2.34 | +72.98% / +73.41% / +60.96% | — |
| 先验 xk7_lvl_n0_long_off | **0/9** | 0.69/1.30/2.41 · 0.00/1.06/2.44 · 0.72/1.34/2.22 | +66.51% / +67.15% / +54.16% | 1/2 · 1/2 · 1/2 |
| 回退 xk30_trend_n90_long_off | **0/9** | 0.46/0.73/2.47 · −0.05/0.71/2.49 · 0.57/0.77/2.28 | +68.46% / +69.12% / +56.02% | 1/2 · 1/2 · 1/2 |
| 最佳非先验 xk1_lvl_n0_short_off | 8/9 | 0.94/1.53/3.01 · 0.07/1.84/2.82 · 1.18/1.56/2.90 | +88.10% / +83.57% / +75.71% | 4/5 · 7/2 · 4/5 |
| 非先验 xk30_chg_n30_idle0 | 8/9 | 0.67/1.69/2.75 · 0.12/1.72/2.78 · 0.76/1.68/2.63 | +80.20% / +81.15% / +68.50% | 4/5 · 6/3 · 5/4 |
| 邻域 阈值 +0.1 | 6/9 | 1.01/1.55/2.22 · 0.07/1.53/3.04 · 1.03/1.57/1.99 | +43.25% / +89.38% / +32.58% | 4/5 · 5/4 · 4/5 |
| 邻域 平滑 M14 | 3/9 | 0.65/0.77/1.77 · 0.14/1.18/2.86 · 0.81/0.84/1.58 | +32.09% / +83.21% / +24.10% | 5/4 · 7/2 · 4/5 |
| 安慰剂（最强）+90 天平移 | 5/9 | 0.93/1.62/2.17 · 0.06/1.75/1.99 · 0.94/1.64/2.06 | +40.32% / +36.54% / +32.03% | 4/5 · 5/4 · 4/5 |

- 先验 / 回退都 0/9：截面偏度高时拦新多只是少开多单，三本书三段都落后。先验 8 个时移安慰剂 ≤ 4/9。
- 最佳非先验 xk1_lvl_n0_short_off（日收益截面偏度低于历史中位数时不开新空）8/9（只输 Gate 深未见 0.07 vs 0.08），post 收益两所 +10–15 pp，8 个时移安慰剂全部更差（≤ 5/9，post 边际 −86 ~ −191 pp），压力档 post 仍更好（OKX +85.72% vs +68.62%，Gate +80.50% vs +69.54%）。**但**：非先验；post 月份 OKX d8 4/5、d7 4/5，未达两所都 ≥ 6/9；邻域脆弱（L3 6/9、阈值 −0.1 7/9 尚可，但阈值 +0.1 OKX post 腰斩到 +43%、M14 OKX post +32%、L21 3/9 且 post 全差、L45 4/9）；调参段收益反而低于基线（+67.0% vs +85.1%，只赢 Sharpe，少开 1/3 单）；new8 未调参 OKX post +18.41% vs +11.63%（月 6/3）但 Gate post +23.82% vs +25.69%（月 3/5）、OKX 前段 +4.67% vs +20.84%。
- new8 先验 / 回退：OKX post +14.06% / +15.77% vs +11.63%，Gate +27.44% / +30.28% vs +25.69%（主书却 0/9，不采信）。

## 结论
**否决**。先验 0/9、回退 0/9；最佳非先验 8/9 且安慰剂分离清楚，但 post 月份 OKX 只 4/5、邻域在阈值 / 平滑 / L 上不稳、new8 Gate post 更差，不满足改默认规则，也不到强观察。不改默认、不加可选闸门或影子子账本，纸面 8788 / 8789 / 8792 不变，无代码改动。

## 勿重测（never retest by…）
不要以改 L 窗 / 平滑 M / 阈值或中位数基准 / trend·chg 的 n / 侧别（含 short_off、idle0、cap_short_off、contra_both）、把 G1 换成分位数偏度（Bowley / Kelly）/ 中位数−均值 / 上下尾比 / 峰度 / 截面最大收益（MAX）/ 截面平均偏度、换币宇宙（8 / 16 / 32 币、只用 D8、加减币）、换 4h / 1h / 周线收益、改可用滞后、改成仓位乘子 / 止损缩放 / 离场或 1h 事件，来重测「截面收益偏度体制 → 默认书」本族。

## 文件
`scratch/xsskew4h/{feat,mkpre,run,new8}.py`、`PRE_REGISTER.json(.sha256)`、`PRE_REGISTER_v1_superseded.json`、`run.log`、`new8.log`（研究脚本未推送）；CSV（不入库）`output/research_xs_return_skewness_gate_4h.csv`、`_new8.csv`。

## 下一轮（短线）
未测 1h 事件族，开跑前中英同查；若无新族记 NOTHING_NEW。
