# census_construction_spending_gate_4h —— 美国 Census 营建支出（首发版本）→ 4h 默认书入场闸门（已否决，docs-only）

日期：2026-11-28 16:40 PST（7x24 长线 executor）。脚本 `scratch/conspend4h/{fetch,build,run,new8,summ}.py`；结果 `output/research_census_construction_spending_gate_4h.csv`（+ `_new8.csv`）；官方首发表 `output/census_construction_spending_firstrelease.csv`（均不入库）。

## 查重
docs/*.md、docs/STRATEGY_FORMULAS.md、output/research_*.csv 文件名、scratch/ROTATION_LOCK.txt 中 construction spending / 营建支出 / 建筑支出 / TTLCONS / PNRESCONS / TLRESCONS 均 0 条。不同于已否决的按揭 / 营建开工（HOUST / PERMIT，开工套数而非支出金额）、FHFA 房价、G.17 工业产出、耐用品订单（DGORDER / NEWORDER）、BFS 企业申请；它们的勿重测条款没有列出营建支出。

## 数据（官方、真实发布滞后、不回补）
US Census Bureau C30「Value of Construction Put in Place」，经圣路易斯联储 ALFRED 实时 vintage：TTLCONS（总营建支出，SAAR 百万美元）与 PNRESCONS（私人非住宅），140 个 vintage，2015-01-02 → 2026-11-02（最新月 2026-09）。只取**首发**：每个首次公布新月份 M 的 vintage，只用该 vintage 内的数据算变换；2025-09、2025-11、2026-02 因政府停摆合并发布、从未单独首发 → 不补。可用时刻 = vintage 日 +1 天 00:00 UTC（发布 10:00 ET，保守）。

## 公式（120 格，PnL 前锁定，PRE_REGISTER.json sha256 29fca6e2…，run.py sha256 eaa7c0c1…）
- 序列：cons_yoy = TTLCONS[M]/TTLCONS[M−12]−1；cons_m3 = TTLCONS[M]/TTLCONS[M−3]−1；pnr_yoy = PNRESCONS 同比。
- 形式（flag=1 = 实体投资走弱）：trend_n（x < 最近 n 次发布均值，n=6/12）、chg_n（x − x[−n] < 0，n=3/12）、z36lt_k（36 次发布 z < −k，k=0.5/1/1.5/2）。
- 侧：long_off（flag=1 拦新开多）/ short_off（flag=0 拦新开空）/ both / contra_both / cap_short_off（flag=1 拦新开空）。闸门只拦新开仓，已持仓同向延续不受影响。
- 经济先验 long_off / both；**先验 cons_yoy_trend_n6_long_off，回退 pnr_yoy_chg_n3_long_off**；安慰剂锚 = 先验的时间平移 ±30 / ±90 / +180 / −120 / +365 / −119 天。
- 回测：同脚本默认 #1（双均线 50/150 4h），费用 maker 2 / taker 5.1 bps，压力 20 / 15.1 bps；OKX d8（2023-02 起）、Gate d8（2022-07 起）、OKX d7 无 BNB（2022-04 起）；deep < 2024-10-21、tune → 2026-03-05、post → 2026-11-14；new8 未调参币。

## 结果
基线 post：OKX d8 +59.90% / Sharpe 2.23，Gate d8 +60.32% / 2.25，OKX d7 +50.76% / 2.10。
- 先验 cons_yoy_trend_n6_long_off：**3/9**（只赢 deep 三格：OKX 1.35 vs 0.71、Gate 0.61 vs 0.09），tune 0.68 vs 1.47、post OKX +39.53% / 1.86、Gate +39.78% / 1.87（−20 pp），月 1/3。压力费用同样输。new8 post 略好（OKX +5.05 vs +3.26%，Gate +18.82 vs +16.36%，月 3/1）但主集合 post 大输。
- 回退 pnr_yoy_chg_n3_long_off：**0/9**，post OKX +34.91% / Gate +35.23%，月 1/3；new8 post 也更差。
- 最佳非先验 cons_yoy_z36lt1.5_cap_short_off（反经济方向：营建走弱时拦新开空）：9/9，post OKX +65.51% / 2.39、Gate +66.40% / 2.41（+5.6 / +6.1 pp），但 post 月只有 3/2、2/3（远低于 ≥6/9）；deep 优势很小（Gate 0.16 vs 0.09）；邻域呈刀刃：k=1.25 9/9（月 3/3、2/4），k=1.0 2/9（post −20 pp），k=0.75 2/9，k=1.75 / 2.0 1/9，k=0.5 2/9（post −46 pp），k=2.5 不触发。z<−1.5 仅在少数几次发布触发，属于事件极少的拟合。
- 安慰剂（先验平移）最高 3/9，与先验本身相当（±30 / −90 天结果几乎相同 = 月频信号对平移不敏感，无独立信息）。
- 占用率：cons_yoy 的 trend / chg / z<1 在 tune 段（2024-10 → 2026-03）几乎 100% 为 1，整个 tune 段等于"关多"，说明本族主要是一个低频体制开关，与币价趋势无稳定关系。

## 结论
**否决（docs-only）**。先验 3/9、回退 0/9，post 两所都输基线约 20–25 pp；唯一 9/9 是反经济方向、月份不达标、邻域刀刃的非先验格。不改代码、不改默认、不加 paper。

## 勿重测
不要通过改 n / k / 窗口 / 侧 / 滞后来重测本族；不要在 TTLCONS / PNRESCONS / 私人住宅 PRRESCONS / 公共 TLPBLCONS / 分类别（制造业、商业、办公、数据中心、公路等）之间互换或组合，不要换成同比 / 环比 / 3 个月 / 水平 / 实际（平减）/ 非季调，也不要改用修订值、预期差、营建就业、AIA 建筑账单指数、Dodge 营建开工等其他"营建活动"序列，或其他国家的营建数据来重测「营建 / 实体投资走弱 → 默认 #1 入场闸门」同一机制；也不要把 C30 发布日改成 1h 事件来绕过本条。
