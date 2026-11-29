# 长线新族：Eurostat 欧元区 HICP 通胀（官方首发 vintage）→ 4h 默认书 #1 入场闸门（2026-11-28 ~17:45–18:15 PST，研究；否决，仅文档，不改默认、无纸面变更）

- 查重：候选 10 项（Eurostat HICP、KCFSI 堪萨斯联储金融压力、Sentix、PPI 木材、日本 Tankan、台湾出口、Destatis、加拿大统计局、韩国出口 KITA、欧元区失业率）在 `docs/*.md`（含 STRATEGY_FORMULAS.md）、`output/research_*.csv` 文件名、`scratch/ROTATION_LOCK.txt`、`pushed.md` 中 Eurostat / HICP / 欧元区通胀 / KCFSI / Sentix / lumber 均 0 命中（UMCSENT / NFCI / OFR / 美国 CPI / JOLTS 等均已有）。Eurostat 官方 SDMX API 本机可下载但数据只到 2025-12（更新于 2026-02-06），盖不住 post 窗，故改用 ALFRED 里 Eurostat 官方 HICP 的实时 vintage（到 2026-10）。
- 数据：Eurostat 欧元区 HICP 总指数 `CP0000EZ19M086NEST` 与 04.5.2 天然气 `CP0452EZ19M086NEST`，ALFRED 实时 vintage 2015-02-24 → 2026-11-18，136 / 137 个首发观测（数据月 2015-01 → 2026-10；缺 2015-05、2016-03、2019-01、2019-06、2026-01、2026-02，不回补）。首发口径，序列取负，flag=1 = 通胀高于趋势；vintage 日 +1 天 00:00 UTC 起可用。
- 公式（PnL 前锁定 `scratch/hicp4h/PRE_REGISTER.json`，sha256 `bc78e06a…`，120 格）：hy = −HICP yoy、hacc = −3 月年化环比、gy = −天然气 yoy；trend n 6/12、chg n 3/12、z36 k 0.5/1/1.5/2；5 侧；只拦新开仓。先验 hy_trend_n6_long_off（通胀高于 6 期均值 → 拦新多），回退 hacc_chg_n3_long_off。
- 回测：同 psav4h 管线（默认 #1，OKX d8 / Gate d8 / OKX d7 noBNB，真实费与压力费，深未见 < 2024-10-21，调参 → 2026-03-05，post → 2026-11-14）。

## 结果（`output/research_eurostat_hicp_inflation_gate_4h.csv` 444 行；`_supp.csv`；`_new8.csv`）

| 格子 | 9 段 | OKX 深未见 / 调参 Sharpe | OKX post | Gate 深未见 / 调参 | Gate post | post 月胜 / 负 |
|---|---|---|---|---|---|---|
| 基线 默认 #1 | — | 0.71 / 1.47 | +59.90% / 2.23 | 0.09 / 1.46 | +60.32% / 2.25 | — |
| 先验 hy_trend_n6_long_off | 5/9 | 0.67 / 1.71 | +39.53% / 1.86 | 0.44 / 1.69 | +39.78% / 1.87 | 1/3、1/3 |
| 回退 hacc_chg_n3_long_off | 3/9 | 0.94 / 0.87 | +59.90%（post 未触发） | 0.42 / 0.85 | +60.32% | 0/0 |
| 最高（非先验）hy_chg_n3_both | 8/9 | 0.61 / 1.67 | +62.86% / 2.51 | 0.36 / 1.60 | +63.47% / 2.53 | 4/2、4/2 |
| hacc_chg_n12_both | 8/9 | 0.61 / 1.67 | +59.49% / 2.42 | 0.36 / 1.60 | +60.24% / 2.45 | 5/2、5/2 |

- 120 格分布：0/9 13、1/9 24、2/9 28、3/9 29、4/9 6、5/9 9、6/9 8、7/9 1、8/9 2；无 9/9。
- 先验否决：post −20 pp、月份 1/3，压力费 post 36.9 vs 55.9；先验平移安慰剂 post 同为 39.5 或 59.9（触发窗对齐，无信息）。回退 post 从未触发。
- 最高格 hy_chg_n3_both 为非先验（方向 both）：post 仅 +10 pp，月份 4/2（< 6/9 门槛）；邻域 n=2 post +67 但深未见 −0.07~−0.31，n=4/6/9 post 约 +44（低于基线）、深未见 ≤0.23，n=18/24 约 +46 → 刀锋；事后平移安慰剂 +180 天更好（OKX post +70.57% / 2.55 vs +62.86% / 2.51），±30/90/−120/365/−119 天 post 18–54%；未调参 new8 反而稳（OKX post +15.36% vs +3.26%、Gate +31.63% vs +16.36%，月份 5/1、6/0）但不足以抵消前述。
- 结论：**否决**，不实现、不进观察名单、不改默认、无纸面变更、无代码改动。
- 勿重测：不要换 n / z 窗 / k / 侧；不要在 HICP 总指数 yoy / 3 月年化 / 04.5.2 天然气 yoy 间换序列，也不要改用电力（04.5.1）、核心 HICP、各成员国 HICP、Eurostat 直连快报、OECD 欧元区 CPI 等「欧元区通胀」替身；不要改发布滞后。
- 文件：`output/research_eurostat_hicp_inflation_gate_4h.csv`、`_supp.csv`、`_new8.csv`、`output/eurostat_hicp_firstrelease.csv`（不入库）；脚本 `scratch/hicp4h/{fetch,build,run,supp,new8}.py`。
