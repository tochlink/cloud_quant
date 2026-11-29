# 长线结构族：影子信号账本趋势缩放（shadow-signal-book trend sizing，4h 默认书，2026-11-29 00:20 PST，研究，否决）

- 想法：按 kean「随盈亏 / 趋势实时调仓」要求，用**全书无摩擦信号盈亏**（不是已实现交易盈亏、也不是实盘权益、也不是逐币影子权益）判断“趋势策略当下是否有利可图”，不利时缩仓。
- 查重：已测已实现盈亏反馈（side_pnl_feedback）、权益回撤 / 权益均线节流、逐币影子权益过滤、逐币 Kelly、开仓浮盈宽度、止损簇冷却。全书影子信号账本未测。
- 公式：`r_j = (1/8)·Σ_s SIG_s[j−2]·(close_j/close_{j−1} − 1)`（官方永续收盘、无费用无止损、滞后两根）；sum：最近 M 根 Σr < 0 → 乘子 h；eqma：影子权益 < SMA_M → h；boost：<0→h、>0→1.25。乘子乘到新开仓风险 / 权重上限与调仓 name_mult，止损、信号、锁定不变。
- 预注册：15 格，`scratch/shadoweq4h/PRE_REGISTER.json` sha256 `0f8e90699d1d390516a4fdc38ed9970870a93001a412329335cc476bb8466d32`，看 PnL 前锁定。先验 sum_M180_h0.5，回退 eqma_M180_h0.5；对照 csum / ceqma（反向）；安慰剂 lag540。
- 数据：OKX / Gate 官方现货 + 永续 4h（deep pkl），OKX d8 2023-02→、Gate d8 2022-07→、OKX d7_noBNB 2022-04→（未调参对照）；官方资金费；真实费率（压力档另算）。切分：deep 未见 < 2024-10-21 / tune → 2026-03-05 / post → 2026-11-14。
- 结果（9 片夏普胜出 / post 月度）：先验 sum_M180_h0.5 **1/9**（OKX d8 post +44.39 / 夏普 2.07 vs 基线 +59.90 / 2.23，deep +12.6 vs +35.1），回退 eqma_M180_h0.5 **0/9**（post +39.91）；最好 sum_M180_h0.5_sidewise 仅 4/9、post 边际合计 −17.4；全部 15 格 post 收益边际均为负，月度最多 6/9（反向对照 ceqma，仅 Gate），boost 0/9，安慰剂 lag540 1–3/9。缩仓全面砍掉盈利趋势仓。
- 结论：**否决**。不实现、不进观察名单、不改默认、无代码 / 纸面盘改动。
- 勿重测：改 M、h、sum / 权益均线 / boost、分侧、反向、滞后或平滑方式，或把影子账本换成 BTC / 篮子等权 / 含费用版 / 含止损版 / 实盘权益——都是同一「信号自身盈亏趋势 → 缩放仓位」机制。
- CSV：`output/research_shadow_signal_book_trend_sizing_4h.csv`（不入库）；脚本 `scratch/shadoweq4h/`（不推送）。
