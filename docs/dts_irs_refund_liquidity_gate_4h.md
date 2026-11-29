# 长线：美国财政部每日报表（DTS）IRS 退税流动性 → 默认 #1 4h 入场闸门（2026-11-28 ~19:30 PST，研究，否决）

## 查重
- 原计划的 CFTC COT（CME 比特币 / 以太坊 TFF 资管 / 杠杆基金净持仓）已在 2026-11-14 测过（`cftc_cot_positioning_gate_4h` lag4d / lag11d：BTCAM_n13_contra_both 弱观察，其余否决；`cftc_tff_crossasset_spec_gate_4h` 否决）→ 按规则换题，不重测。
- 检索 docs/*.md、STRATEGY_FORMULAS.md、1,526 个 `output/research_*.csv` 文件名、ROTATION_LOCK：refund / tax refund / 退税 / IRS 退税 / 家庭转移支付 0 条。DTS 以前只用于 TGA 余额 1h 冲击（`tga_dts_shock_event_1h`）、MTS 月度财政闸门（`us_treasury_fiscal_gate_4h`），DTS 预扣税被点名为月度税收同族；**退税（财政部付给家庭的现金）从未测过**。

## 数据（官方，不补值）
- 美国财政部 Daily Treasury Statement 表 II 支出，官方 API `api.fiscaldata.treasury.gov/.../accounting/dts/deposits_withdrawals_operating_cash`，2015-01-02 → 2026-11-25（200,281 行支出记录）。
- 个人退税 EFT：`IRS Tax Refunds Individual (EFT)`（→2023-02-13）与 `Taxes - Individual Tax Refunds (EFT)`（2023-02-14→）为同一行改名，每个 DTS 日都有值；企业退税 EFT 同理。
- 按周（周五结束）合计，621 周，无断周；最后一个不完整周丢弃。已知时点 = 当周最后记录日之后的下一个联邦工作日（含节假日规则）+1 天 00:00 UTC（DTS 在下一工作日约美东 16:00 发布）。
- 表：`output/dts_irs_refunds_official_weekly.csv`（不入库）。

## 公式（PRE_REGISTER.json sha256 f909a52f…，看 PnL 前锁定 120 格）
- 序列：iy = ln(4 周个人退税合计 / 52 周前同期 4 周)；iq = 13 周版本；by = 企业退税 4 周同比。同比用来去掉报税季（2–4 月）的强季节性。
- flag=1（退税流动性走弱）：trend_n：x < 最近 n 周均值，n ∈ {4, 13}；chg_n：x − x[−n] < 0，n ∈ {4, 13}；z52lt_k：52 周 z < −k，k ∈ {0.5, 1, 1.5, 2}。
- 侧：long_off（flag=1 不开新多）/ short_off（flag=0 不开新空）/ both / contra_both / cap_short_off；只拦新开仓，已有仓不动。
- 先验 `iy_trend_n13_long_off`（散户可投资现金流入低于季度趋势 → 不开新多），回退 `iq_chg_n4_long_off`。
- 回测：与 `scratch/hicp4h/run.py` 同脚本的默认 #1（实际费率；压力 现货 20 / 永续 15.1 bps），OKX d8（2023-02→）、Gate d8（2022-07→）、OKX d7 去 BNB；deep_unseen →2024-10-21、tune_pre →2026-03-05、post →2026-11-14；new8 未调参币。

## 结果（收益% / Sharpe）
| 计划 | 段 | 基线 | 先验 iy_trend_n13_long_off | 9/9 最佳 iq_chg_n13_cap_short_off |
|---|---|---|---|---|
| OKX d8 | deep | +35.14 / 0.71 | +84.72 / 1.38 | +49.43 / 0.96 |
| OKX d8 | tune | +85.08 / 1.47 | +40.59 / 0.95 | +105.48 / 1.82 |
| OKX d8 | post | +59.90 / 2.23 | +55.89 / 2.21（月 1/2） | +59.99 / 2.27（月 0/1） |
| Gate d8 | deep | −3.63 / 0.09 | +42.30 / 0.66 | +18.07 / 0.40 |
| Gate d8 | tune | +84.25 / 1.46 | +40.01 / 0.94 | +107.47 / 1.85 |
| Gate d8 | post | +60.32 / 2.25 | +56.48 / 2.23（月 1/2） | +60.41 / 2.28（月 0/1） |
| OKX d7 | post | +50.76 / 2.10 | +46.31 / 2.03 | +50.85 / 2.14 |
- 先验 3/9（只赢 deep，tune 与 post 三套都输）；压力费 post OKX +52.40 vs 基线 +55.94，Gate +53.16 vs +56.78。回退 `iq_chg_n4_long_off` 1/9。
- 安慰剂（先验时间平移 ±30/±90/+180/−120/+365/−119 天）：deep 段 −30/+90/−90 天平移也把 OKX deep 抬到 +55~60%（基线 +35%），tune 段多数平移好于真实 → deep 增益不是时点特有。
- 9/9 的 `iq_chg_n13_cap_short_off`：post 只多 +0.09 pp，post 期间 flag 占比 11%，逐月 0 胜 1 负；邻域 n3 / n6 / n8 / n10 post 塌到 OKX +29~32%、Gate +30~32%（n2 / n17 / n26 接近基线）→ 不稳定。new8 未调参：post Sharpe OKX 0.06 vs 0.28、Gate 0.82 vs 1.00（更差）。
- 其余 6/9（`by_chg_n4_short_off` post +64.3 / +65.2 但月 3/5、deep 更差；`by_z52lt0.5_both` deep 三套大亏）均不满足。

## 结论
**否决**，不改默认、不加纸面。IRS 退税同比（个人 / 企业，4 周 / 13 周）对默认书新开仓没有稳定信息：先验只在 deep 有效且被平移安慰剂复制，post 两所都更差；唯一 9/9 是几乎不触发的近似基线，邻域塌陷。
- 勿重测：不要通过改 n / k / z 窗、侧、滞后、周 / 日 / 月合计、同比 / 环比 / 水平，在个人 / 企业 / 支票 / EFT / 经济刺激支付（EIP）/ 预付儿童税收抵免（CTC）/ 波多黎各退税之间换序列，或换成 DTS 其他家庭转移支付行（社保、SNAP、失业金）来重测本族。
- 文件：`output/research_dts_irs_refund_liquidity_gate_4h.csv`（主网格 + 安慰剂 + 邻域 + 压力，447 行）、`output/research_dts_irs_refund_liquidity_gate_4h_new8.csv`、`output/dts_irs_refunds_official_weekly.csv`（均不入库）；脚本 `scratch/irsrefund4h/{fetch,build,run,new8}.py`、`PRE_REGISTER.json(.sha256)`（研究脚本不推送）。
