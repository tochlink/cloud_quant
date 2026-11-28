# 长线新族：美国轻型车总销量（FRED TOTALSA，ALFRED 实时 vintage）→ 4h 默认书 #1 入场闸门（2026-11-28 ~05:30 PST；否决，仅文档）

- 查重：docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv（1,431 个）中 TOTALSA / vehicle sales / light vehicle / auto sales / 汽车销量 均 0 命中；与 RSAFS、PCE、消费信贷、UMCSENT 不同。
- 机制：大宗可信贷消费需求（车销量）= 早周期风险偏好。销量走弱 → 拦新开多（long_off）；走强 → 拦新开空（cap_short_off）；contra_both 为反向假设。
- 数据：ALFRED 官方实时 vintage 260 个（2013-01-31 → 2026-11-25，最大间隔 63 天），每个 vintage 只用自身序列，V+1 00:00 UTC 起可用，日频前向填充到 4h。表 output/totalsa_vehicle_sales_official_monthly.csv。
- 格（20 格看 PnL 前锁定，sha256 95270ecf…，scratch/veh4h/PRE_REGISTER.json）：trend_n6 / trend_n12 / yoy / mom3 / accel_n3 × long_off / cap_short_off / both / contra_both。先验 veh_yoy_long_off；回退 veh_trend_n12_long_off。
- 基线：同脚本默认 #1（MA 50/150 4h，8 永续），OKX d8 / Gate d8 / OKX d7_noBNB；真实费率（永续 maker 0.02 / taker 0.051%，现货 0.08/0.10；压力 20/15.1 bps，未触发）。切片：deep_unseen（< 2024-10-21）/ tune_pre / post（≥ 2026-03-05）。
- 结果（output/research_vehicle_sales_gate_4h.csv，105 行）：
  - 基线 OKX d8：deep +35.14% / Sh 0.71，tune +85.08% / 1.47，post +72.37% / 2.47；Gate d8：deep −4.32% / 0.08，tune +84.25% / 1.46，post +72.80% / 2.49。
  - 先验 veh_yoy_long_off：4/9；post OKX +56.24%（Sh 2.18，月 1/3）/ Gate +56.96%，劣于基线。回退 veh_trend_n12_long_off：post 持平但 tune 大降（OKX +48.9%/1.06）。
  - 全部 20 格最高 5/9（veh_mom3_cap_short_off、veh_yoy_cap_short_off）：post 好看（OKX +83.89%/2.79，Gate +84.59%/2.81，月 4/2）但 deep unseen 全输（OKX −6.8% vs +35.1%，Gate −28.2% vs −4.3%）。
  - 平移 / 块洗牌安慰剂：shuf3 同样 6/9，平移 ±30/60/365d 的 post 不稳定 → 无时序信息；邻域 trend_n9 无稳定性。无 ≥6/9 且双所 post 不劣的真实格，故未做压力费率与 new8。
- 结论：**否决**，不实现、不进观察名单、不改默认；仅文档。
- 勿重测：换 n / 形态 / 方向，或换 TOTALSA 同族（LAUTOSA、轻卡、乘用车、进口车、ALTSALES）、美国汽车库销比、Wards / Cox 车销量。
