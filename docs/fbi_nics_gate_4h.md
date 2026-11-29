# fbi_nics_gate_4h —— FBI 官方 NICS 枪支背景调查月度总数 → 4h 默认书入场闸门（已否决，docs-only）

日期：2026-11-28 ~17:25 PST（7x24 长线 executor）。脚本 `scratch/nics4h/{build,run,supp,new8,summ}.py`；结果 `output/research_fbi_nics_gate_4h.csv`（主网格 + 先验安慰剂 + 邻域 + STRESS，444 行）、`output/research_fbi_nics_gate_4h_supp.csv`（9/9 最佳格的时间平移安慰剂，事后、已标注）、`output/research_fbi_nics_gate_4h_new8.csv`（new8 未调参）；官方月度表 `output/fbi_nics_official_monthly.csv`（均不入库）。

## 查重
docs/*.md、docs/STRATEGY_FORMULAS.md、output/research_*.csv 文件名、scratch/ 目录名中 NICS / firearm / background check / 枪支 / gun 均 0 条。选题前排除的候选：纽约联储 CMDI 公司债市场压力（= financial_stress_credit 的 HY OAS / NFCI / STLFSI 信用压力同族）、SEC fails-to-deliver（finra_short_volume 勿重测已点名）、日本央行基础货币（= ECB / SNB / 美联储净流动性 央行资产负债表同族）、美国 TIC 跨境证券流（= mof_resident_foreign_bond_flow 跨境组合流同族）、费城联储 ADS（= nyfed_wei / us_gdpnow 实时景气同族）、Hacker News / arXiv 提及（= wikipedia / GDELT / Google Trends 关注度同族）、太阳黑子（= geomagnetic 空间天气同族）、美国铸币局金银币销量（官网 403，无法机读）。

## 数据（官方、真实发布滞后、不回补）
FBI CJIS「NICS Firearm Background Checks: Month/Year」PDF（https://www.fbi.gov/file-repository/cjis/nics_firearm_checks_-_month_year.pdf ，Last-Modified 2026-11-29 00:53 GMT，PDF 生成于 2026-11-02）。用 `pdftotext -bbox` 解析 Tableau 版面：335 个完整月 1998-12 → 2026-10，0 缺口（1998-11 只含 11-30 一天，剔除）；每年 12 个月之和逐年等于官方 Grand Total，全部年份之和等于官方 Program-to-Date 548,899,543。官方不发布 vintage（行政计数、未季调；Wayback 本机不可达，无法核对历史修订），按原值使用。可用时刻 = M+1 月 10 日 00:00 UTC（官方约 M+1 月 2 日发布，保守）。最新：2026-10 = 2,221,553 次，同比 −5.4%。

## 公式（120 格，PnL 前锁定：PRE_REGISTER.json sha256 17bb1dc3a96d1018ddd55279f1d32b3e67960bffba6dc0d11b24eab2df228e22，run.py 1c30ca9f…，build.py 7ddc59d8…，2026-11-28 17:15 PST）
- 序列：yoy = 100·ln(X_M / X_{M−12})；y3 = 100·ln(3 月和 / 一年前同 3 月和)；lvl12 = 100·ln(12 月滚动和)。
- 形式（flag=1 = 枪支需求走弱）：trend_n（x < 最近 n 次均值，n=6/12）、chg_n（x − x[−n] < 0，n=3/12）、z36lt_k（36 次 z < −k，k=0.5/1/1.5/2）。
- 侧：long_off（flag=1 拦新开多）/ short_off（flag=0 拦新开空）/ both / contra_both / cap_short_off（flag=1 拦新开空）。只拦新开仓。
- 经济先验（零售可支配现金 / 恐慌对冲需求退潮 → risk-off）long_off / both；**先验 yoy_trend_n6_long_off，回退 y3_chg_n3_long_off**；安慰剂 = 先验平移 ±30 / ±90 / +180 / −120 / +365 / −119 天（另对 9/9 最佳格补做同一组平移）。
- 回测：同脚本默认 #1（双均线 50/150 4h，模板 scratch/conspend4h/run.py），费用 maker 2 / taker 5.1 bps，压力 20 / 15.1 bps；OKX d8（2023-02 起）、Gate d8（2022-07 起）、OKX d7 无 BNB（2022-04 起）；deep < 2024-10-21（未见）、tune → 2026-03-05、post → 2026-11-14；new8 未调参币（官方 OKX / Gate 4h，最近 4500 根）。

## 结果
基线 post：OKX d8 +59.90% / Sharpe 2.23，Gate d8 +60.32% / 2.25，OKX d7 +50.76% / 2.10；deep Sharpe 0.71 / 0.09 / 0.75；tune 1.47 / 1.46 / 1.56。
- 网格：1 格 9/9、1 格 7/9、7 格 6/9；lvl12 的 z0.5 / z1 全程为 1、多个 z 格从不触发（退化）。
- **先验 yoy_trend_n6_long_off：0/9**。post 与基线完全相同（post 段 flag 占用仅 0.11 且基线主要持空），deep OKX 0.35 vs 0.71、Gate −0.14 vs 0.09，tune 1.10 / 1.08 vs 1.47 / 1.46；压力费 deep OKX +3.51% vs +24.67%。new8 post = 基线。先验安慰剂最高 3/9（与先验同级或更好 → 无信息）。
- **回退 y3_chg_n3_long_off：0/9**。post = 基线；deep 0.70 / 0.02 vs 0.71 / 0.09，tune 1.21 / 1.19。
- **最佳非先验 yoy_chg_n3_short_off（NICS 同比 3 个月内上升时拦新开空）：9/9**。post OKX +79.05% / 2.86、Gate +79.52% / 2.87、d7 +69.84% / 2.80（约 +19 pp）；deep Sharpe 0.74 / 0.18 / 1.11 vs 0.71 / 0.09 / 0.75（优势很小）；tune 1.67 / 1.65 / 1.72。压力费 post OKX +76.96% / 2.81 vs +55.94% / 2.12、Gate +77.44% / 2.82 vs +56.78% / 2.15。自身平移安慰剂 8 个全部更差（最高 2/9，post +3.4% ~ +30.4%，+365 天 = 基线）。new8 未调参 post 更好（OKX +15.17% vs +3.26%，Gate +29.38% vs +16.36%）但 pre 更差（OKX 0.49 vs 0.57、Gate 0.47 vs 0.53），月 5/4。
  - **但 post 月只有 5/3（三个组合都是），低于 ≥6/9**；**邻域刀刃**：n=2 6/9 post OKX +23.0%，n=4 3/9 +8.5%，n=6 / 9 / 18 6/9 约 +45%，n=24 1/9 +16.1% —— 6 个邻居 post 全部低于基线（−14 ~ −51 pp），只有 n=3 恰好落在 2026-06~08 NICS 同比回升窗口上。同形 yoy_chg_n3_both 7/9（deep OKX 0.22 vs 0.71、Gate −0.13 vs 0.09）。
- 占用率：yoy / y3 的 trend / chg 在 tune 段 0.56–0.81，post 段 0–0.56；本族是低频月度体制开关。

## 结论
**否决（docs-only），未达强观察**。先验 0/9、回退 0/9；唯一 9/9 是非先验 short_off 格，post 月 5/3 不达标、邻域在 n=2/4/6/9/18/24 全部 post 跑输基线（刀刃）、deep 优势极小、new8 pre 更差。不改代码、不改默认、不加 paper。

## 勿重测
不要通过改 n / k / 窗口 / 侧 / 滞后来重测本族；不要在总数 / 手枪 handgun / 长枪 long gun / permit / permit recheck / 二手 private sale / 分州（含剔除肯塔基、伊利诺伊等 permit 重查州）/ NSSF 调整后 NICS（NSSF-adjusted）之间互换，不要换成同比 / 环比 / 3 个月 / 12 月和 / 季调 / 水平 / 百分位，也不要改用枪支制造与进口（ATF AFMER）、枪支股（SWBI / RGR）、弹药销量、FBI 犯罪统计等「枪支 / 恐慌对冲需求」序列，或把 NICS 月度发布日改成 1h 事件来绕过本条。
