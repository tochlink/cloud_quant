# 短线新族：UTC 日线宽幅 K 线（WRB）收在极端 → 次日顺势 / 逆势，逐币 1h 永续事件（2026-11-28 ~16:35 PST，研究，不改默认；否决）

- 查重：docs/STRATEGY_FORMULAS.md、docs/*.md（252 个）、`output/research_*.csv`（1,506 个）、bot 存储笔记检索 `wide range|WRB|marubozu|range exhaustion|ADR|follow-through|大阳线|长实体`：0 条。近邻已否决：日线反转形态（`daily_reversal_candle_event_1h`，要求 N 日新高 / 新低处的反转形态）、1h 厚时段冲击（`thick_hour_shock_fade_event_1h`）、日开盘偏离（`daily_open_deviation_event_1h`）、区间扩张作 4h 默认书入场时机（2026-11-10）、squeeze 突破。本族首次把**日线真实波幅 ≥ k×ATR20 且收在极端**作为独立短线事件，按每币一天至多一笔、低频大波幅设计（每笔目标远大于 10 bps 往返吃单费）。
- 预注册：`scratch/wrb1h/PRE_REGISTER.json`，sha256 `2002a6ff28dee8e3714ad3aa33f142d39be48dc824232b557e60b9d8e784cead`，72 格，看任何 PnL 前锁定，之后未改。先验 `k2.0_q0.2_any_follow_H24`，回退 `k2.0_q0.2_any_fade_H24`。
- 数据：OKX 官方 USDT 永续 1h（d8 BTC ETH BNB SOL XRP ADA DOGE AVAX，2022-01-30 → 2026-11-27 19:00 UTC；未调参 new8 LINK LTC DOT TRX BCH ATOM NEAR UNI 同期），Gate 官方 USDT 永续 1h d8（2025-09-25 起，Gate API 1h 只能回溯约 10k 根）；OKX 官方深历史资金费、Gate 官方资金费逐次结算计入。无模拟、无现货冒充永续、无插值 / 回补。

## 公式（因果，逐币）
- UTC 日 d 由 24 根官方 1h 聚合（缺一根即该日无效）：O / H / L / C / V。`TR_d = max(H_d, C_{d−1}) − min(L_d, C_{d−1})`；`ATR20_d = mean(TR_{d−20..d−1})`（不含当日）；`CLV_d = (C_d − L_d)/(H_d − L_d)`。
- 事件：`TR_d ≥ k·ATR20_d` 且 多头 WRB `CLV ≥ 1−q` / 空头 WRB `CLV ≤ q`；`vconf` 另需 `V_d ≥ 1.5·median(V_{d−20..d−1})`。
- 交易：d+1 日 00:00 UTC 那根开盘吃单入场，follow = 顺 WRB 方向、fade = 反向；持有 H 根后开盘离场；同币不重叠；每事件等名义。
- 网格：k ∈ {1.5, 2.0, 2.5} × q ∈ {0.2, 0.33} × {any, vconf} × {follow, fade} × H ∈ {12, 24, 48}。同脚本基线：k = 0（只要求收在极端）。
- 费用：真实吃单 5.1 bps/边，压力 15.1 bps/边，加官方资金费。
- 评分 8 槽：OKX d8 deep（< 2024-10-21，未见）/ test（→ 2026-03-05）/ post，OKX new8 三段，Gate d8 全窗口 / post。可用 = 8/8 为正且 OKX d8 每段 ≥ 30 笔；强观察另需 post t ≥ 2、两所压力费 post > 0、post 月度 ≥ 6/9、胜 k=0 基线、邻域同号、安慰剂（±168h 平移、随机方向）。

## 结果（`output/research_daily_wide_range_bar_event_1h.csv`、`_scorecard.csv`，均不入库）
- **72 格没有一格 7/8 或 8/8**（最好 6/8 共 6 格，全部是 fade）。
- **先验 k2.0_q0.2_any_follow_H24：2/8**。OKX d8 deep −57.5 bps（199 笔，t −1.5）、test **−134.5**（153 笔，t −2.7）、post +36.8（72 笔，t 0.7）；new8 deep −154.3（t −4.1）/ test −172.6 / post −105.0；Gate 窗口 −45.8、post +44.6。顺势在未见历史上明显亏损。
- **回退 k2.0_q0.2_any_fade_H24：6/8**。未见历史很强：OKX d8 deep +37.1（t 1.0）、test +114.1（t 2.3）；new8 deep +133.9（t 3.5）、test +152.2（t 2.9）、post +84.6；但 **post OKX d8 −57.2（72 笔，t −1.0）、Gate post −65.0**，压力费 post 两所 −77 / −85，post 月度 4/8。邻域 k1.5 同形（post OKX −18.5、Gate −15.8，月度 3/9、4/9）。
- 安慰剂：fade 事件整体平移 +168h 后 OKX d8 deep 仍 +46.9、test +15.5（与真实相当），说明 2026-03 前的逆势收益主要是高波动期普遍的均值回归，并非 WRB 特有；随机方向 40 次均值 −11 ~ +4 bps（≈ 费用）。
- 结论：**否决**。不实现、不进观察名单、不改默认、无代码 / 纸面盘改动。2026-03 后 d8 两所逆势转负、顺势在长历史亏损，未达任何观察线。
- 勿再测：改 k、q、H、vconf 阈值、顺 / 逆；换 ATR 窗口、换日界（UTC 08 / 16 或亚欧美时段日线）、换 4h / 周线宽幅棒、篮子级 WRB、加 CLV / 实体比 / 影线过滤、maker 入场变体——都是同一「宽幅棒收在极端 → 次日延续 / 反转」机制。
- 脚本：`scratch/wrb1h/{prereg,run,analyze,supp}.py`（研究脚本不推送）。
