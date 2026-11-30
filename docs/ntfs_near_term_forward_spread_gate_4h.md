# 长线新族：Engstrom–Sharpe 近期远期利差（NTFS，美债官方票面收益率曲线）→ 默认 #1 4h 入场闸门（2026-11-29 ~20:30–20:55 PST，研究，否决）

## 查重
- 原定短线「OKX 官方 1h 标记价 vs 成交价影线背离」与 2026-11-28 已否决的 `okx_mark_trade_range_ratio_event_1h`（成交价 / 标记价 1h 振幅比、上下插针超出量）**同一机制**，其勿重测条款已覆盖 → 放弃。
- 备选逐个查重（docs/STRATEGY_FORMULAS.md、docs/*.md、`output/research_*.csv`、bot 存储笔记，中英文关键词一起检索）：4h K 线相位集成（`research_4h_bar_phase_offset_*` 已测）、TIC（`mof_resident_foreign_bond_flow_gate_4h` 勿重测覆盖）、US Mint 金银币销量（官网 Cloudflare 拦截、只有第三方镜像，且属 GLD / 黄金需求族边界）、MOVE / 债市波动（`ust_yield_vol_gate_4h`）、FHFA、Hacker News、地磁、月相、npm 等均已测。
- `near-term forward / 近期远期 / Engstrom / 降息预期 / rate-cut expectations / policy path / fed funds futures` 0 命中。已测利率族：DGS10 / 2s10s / WTI 均线趋势（长端斜率）、Kim–Wright 期限溢价、TIPS 实际利率、JGB、SOFR−IORB、债市已实现波动、H.15 商业票据利差（DCPF3M−DTB3，信用利差）。NTFS 是**短端预期政策路径**（市场对未来约 18 个月加 / 降息的定价），不是长端斜率或期限溢价。

## 公式与数据
- 数据：美国财政部官方 Daily Treasury Par Yield Curve CSV（home.treasury.gov `daily-treasury-rates.csv/{1990..2026}`，与 ust_yield_vol 同一批官方文件），9,229 个交易日 1990-01-02 → 2026-11-20；3M / 1Y / 2Y 任一缺值的 4 行丢弃，不补；最大间隔 4 天。`output/ust_ntfs_official_daily.csv`（sha256 4f1892b4…5246，不入库）。
- `NTFS = (2·y2 − y1) − y3m`（百分点；短端票面≈零息，f(1y→2y) 为 1–2 年远期）。D 日收盘值 D+1 08:00 UTC 才使用，ffill 到 4h。最新 2026-11-20 NTFS = +0.43。
- 体制占比（NTFS>0）：深未见 2022→2024-10-21 30.5%，调参段 5.6%，2026-03-05 后 96.6% —— 水平形式几乎就是分段哑变量（已在 PRE_REGISTER 注明）。
- 格子：1 序列 × 9 形式（`lvl>{−0.5,0,0.5}`、`>SMA{60,120}`、`60/20 日变化>0`、`z252>{0,1}`）× 4 侧（long_off / short_off / both / contra_both）= 36 格 + 同脚本基线；`scratch/ntfs4h/PRE_REGISTER.csv` 于 **2026-11-29 20:37:12 PST** 在任何 PnL 前锁定，sha256 `3342cd7cfcbc89acf091cb48a0a3c7fa6658a015cbc490d0bee304415ac79524`。
- 唯一先验（Engstrom–Sharpe 2019）：NTFS ≤ 0 = 市场定价降息 / 衰退风险 → 拦新开多；回退：NTFS 60 日下降 → 拦新开多。只拦新开仓 / 翻向，持仓、止损、离场、仓位不变。
- 验证：官方 OKX d8（2023-02→）/ Gate d8（2022-07→）/ OKX d7_noBNB（2022-04→）4h 现货 + 永续，deep_unseen → 2024-10-21，tune → 2026-03-05，post → 2026-11-14；真实费（永续 maker 2 / taker 5.1 bps），压力（现货 20 / 永续 15.1）；官方资金费；平移安慰剂；邻域；未调参 new8（OKX / Gate 各最近 4500 根）。

## 侧别映射更正（如实披露）
- 复用的 harness 中 `long_off` = flag=1 时拦新多（与 ust_yield_vol 一致），而 PRE_REGISTER 文字照抄了 GLD 模板「flag=0 时拦新多」。因此网格里名为 `ntfs_lvlgt0_long_off` 的格实际是「NTFS>0 时拦新多」，与锁定的经济假设相反。
- 更正方式：不新增任何假设，只用取负序列 `negntfs = −NTFS` 精确实现锁定的先验 / 回退（`negntfs_lvlgt0_long_off` = NTFS ≤ 0 拦新多；`negntfs_chg_n60_long_off` = NTFS 60 日下降拦新多），同样跑安慰剂、邻域、压力费、new8（`_sidefix.csv`）。36 格原网格结果照常保留（按 harness 语义解读）。

## 结果（同脚本基线：post OKX d8 +59.90% / Sharpe 2.23，Gate d8 +60.32% / 2.25，d7 +50.76% / 2.10；deep OKX +35.14%、Gate −3.63%、d7 +54.92%；tune +85.08% / +84.25% / +92.93%）
- **锁定先验（更正后）`negntfs_lvlgt0_long_off`：0/9**。调参段几乎全程 NTFS<0 → 新多几乎全被拦：tune OKX +16.57% / Gate +15.37% / d7 +25.14%（基线 +85…+93%）；deep 也输（OKX +21.20%、Gate −11.71%、d7 +32.88%）；post NTFS>0 → 与基线完全相同（月份 0/0）。压力费同形。new8：pre OKX +30.47% vs +17.74%、Gate +27.80% vs +15.64%，post 不变。
- **回退（更正后）`negntfs_chg_n60_long_off`：3/9**（只赢三本书的 deep：OKX +44.83%、Gate +23.56%、d7 +65.89%）；tune 全输（+76.01 / +74.50 / +85.72），post 全输（OKX +50.38% / 1.99，Gate +51.20% / 2.02，月份 1/3、2/2）；压力费 post −9 pp；new8 post 也略差（OKX +2.40 vs +3.26，Gate +15.34 vs +16.36）。
- 原网格（harness 语义）最好非先验 `ntfs_chg_n60_short_off`（NTFS 60 日下降时拦新空）**8/9**：post OKX +62.42% / 2.31、Gate +63.31% / 2.33、d7 +53.18% / 2.18，但 **post 月份 1/3、3/1、2/2**（远未达 ≥6/9）、OKX d8 deep 输（+29.76 vs +35.14）；邻域 n40 6/9、n30 4/9、n15 3/9、n10 3/9（post 掉到 +29.6%）、n5 1/9、n3 2/9；**平移安慰剂 +30 天、−14 天都是 9/9（强于真实）**，−7 天 8/9；new8 post 两所月份 3/2、2/2、pre 变差（OKX +14.62 vs +17.74）。事后非先验、被安慰剂追平 → 不提升。
- 另：harness 语义的 `ntfs_lvlgt0.5_short_off` post +69.1% / 2.61（月份 6/3、5/4）但只 5/9：tune 段 +59.5% vs +85.1%、Gate deep −16.1% —— 纯 post 分段哑变量效果。

## 结论
**否决**，不实现、不进观察、不加模拟盘、不改默认，无代码改动。市场定价的短端政策路径（NTFS）对默认书新开仓没有稳定增量：锁定先验在 2022–2026 大部分时间拦掉所有新多、调参段收益腰斩；回退只赢深未见；唯一 8/9 是事后格、post 月份不足且被平移安慰剂超过。

## 勿重测
不要通过改阈值 / 均线 / 变化长度 / z 窗 / 侧 / 滞后，或换期限组合（6M / 1Y / 18M / 21M 远期、零息 vs 票面、Fed 官方 NTFS 序列、SOFR / 联邦基金期货隐含路径、2Y−3M / 1Y−3M / 3M−FF 等短端利差、OIS 定价的降息次数、CME FedWatch 概率），或改成 1h「NTFS 跳变」事件、单币闸门、仓位缩放来重测「市场定价的政策利率路径」同一机制。

## 文件
- CSV（不入库）：`output/research_ntfs_near_term_forward_spread_gate_4h.csv`（36 格 + 安慰剂 + 邻域 + 压力费，204 行）、`_supp.csv`（8/9 格平移安慰剂）、`_sidefix.csv`（更正后先验 / 回退 + 安慰剂 + 邻域 + 压力费）、`_new8.csv`、`_new8_sidefix.csv`；官方日度 `output/ust_ntfs_official_daily.csv`。
- 脚本（不推送）：`scratch/ntfs4h/{build,prereg,run,supp,supp2,new8,new8b}.py`、`PRE_REGISTER.csv(.sha256)`。

## 下一轮（短线）
未测 1h 事件族（先查重，中英文关键词一起检索；1h 事件搜索已高度饱和，优先非价格、非宏观日历的新官方数据源）。
