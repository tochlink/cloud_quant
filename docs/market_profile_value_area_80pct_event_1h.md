# 成交量分布价值区「80% 规则」1h 事件（market_profile_value_area_80pct_event_1h）— 已否决（2026-11-28 ~22:05 PST，短线，仅文档）

## 选题与查重
- 任务候选全部不做：(a) Kalshi KXBTC 隐含中位数 = 重复（`polymarket_prob_jump_event_1h` 勿重测明确禁止「换 Kalshi 等其他预测市场」）；(b) FDIC 银行倒闭事件太少（2023 年以来个位数），过不了 post ≥ 8 笔；(c) 8 币资金费中位数符号翻转 = 重复（`basket_funding_extreme_event_1h` 禁资金费水平 / z / 广度，`gate_funding_heat_breadth_gate_4h` 禁「中位费率 / 改成 1h 事件」）。
- 新题：Market Profile 价值区（value area，VA）「80% 规则」。docs/STRATEGY_FORMULAS.md、docs/*.md、1,550 个 output/research_*.csv、ROTATION_LOCK、scratch 目录名中「value area / 80% rule / naked POC / 价值区」短线 0 条；成交量分布只在 2026-11-10 作为 4h 趋势书入场闸门测过（POC / VA 位置过滤），从没做过日内价值区回归事件。不同于已否决的枢轴点、日 / 周开盘偏离、日历高低点突破、估算清算价位磁吸、整数关口（都不用成交量分布）。
- 为什么可能有大边际：目标是价值区另一侧（VA 宽常见 1.5–4%），每币每天最多 1 笔，目标出场可挂 maker 限价单。

## 公式（因果，只用已收盘 1h）
- 价值区：前 W 个 UTC 日（W = 1 / 3，24W 根官方 1h 永续）每根成交量按 [ln L, ln H] 均匀摊入 B = 60 个对数价格箱；POC = 量最大箱；从 POC 向两侧每次并入较大的相邻箱，直到 ≥ 70% 总量 → VAL / VAH。
- 设置：当日 00:00 UTC 开盘价在 VA 之外（> VAH 或 < VAL）。
- 触发：当日首次出现连续 k 根（k = 1 / 2）1h 收盘回到 [VAL, VAH] 内（信号 bar 00:00–19:00 UTC）。
- 方向：rule = 朝 VA 另一侧（上方开盘 → 做空，目标 VAL；下方 → 做多，目标 VAH）；anti = 反向（目标为入场价对称同距离）。
- 入场：下一根开盘吃单（若开盘已越过目标则跳过）。出场：tgt = 目标价挂 maker 限价（需穿越 1 bp 才算成交，跳空则按开盘价），否则 H 小时（12 / 24）后开盘吃单；time = 只按时间出场。
- 费用：真实 吃单 5.1 bps + maker 出场 2.0 / 吃单出场 5.1；压力 每边 15.1 bps；官方资金费计入。单币不重叠、每天最多 1 笔。
- 32 格 PRE_REGISTER（sha256 `7258652a7b9311184c9dfbc24501e479dcbf824dd28ea895d8415d6f4c825fde`，2026-11-28 21:59:15 PST 锁定，任何 PnL 之前）。先验 `W1_k2_rule_tgt_H24`（经典 80% 规则），回退 `W1_k1_rule_time_H12`。同脚本基线：把 VA 换成前 W 日价格区间的 15%–85% 带（不含成交量信息）。

## 数据
OKX 官方 USDT 永续 1h：d8（BTC/ETH/BNB/SOL/XRP/ADA/DOGE/AVAX）与未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI），2022-01-29 → 2026-11-27 19:00 UTC；Gate 官方 USDT 永续 1h d8，2025-09-24 → 2026-11-27 19:00 UTC；OKX / Gate 官方资金费。分段：train < 2024-10-21（深历史未见）、test 至 2026-03-05、post ≥ 2026-03-05。无模拟、无回补、无现货替代。

## 结果（真实费，均值 bps / 笔；8 槽 = OKX d8 train/test/post、new8 train/test/post、Gate post / 全窗）
- 32 格 0 格 8/8，最多 6/8（W3_k1_anti_tgt_H24，各槽只有 0–9 bps，post +0.3）。rule（80% 规则本身）16 格全部 ≤ 1/8。
- **先验 W1_k2_rule_tgt_H24：1/8**。OKX d8 −21.4（1,672 笔）/ −5.9（848）/ **post −23.7（389，t −1.90）**；new8 −22.3 / −0.7 / +16.6；Gate post −24.0、全窗 −22.0；post 月份 OKX 3/9、Gate 2/9；压力费 post −45.2 / −45.6。邻域（VA 60% / 80%、k3、H18 / 36、B40 / 80）OKX post 全负（−9 ~ −33）。随机入场安慰剂分位 OKX post 9、Gate 14 —— 比随机还差。
- **回退 W1_k1_rule_time_H12：0/8**。OKX d8 −11.8 / −34.2 / −25.3（t −3.04），new8 −8.0 / −26.6 / −8.4，Gate −21.8 / −23.1。
- 同脚本价格带基线同样为负（先验参数 OKX −18.9 / −38.3 / −12.4，Gate −13.0）：VA 回归的亏损不是成交量信息独有的，回到区间内的价格在 crypto 1h 上倾向继续出区间而不是穿越区间。
- 反向（anti，接受失败后顺原方向）最好 W1_k2_anti_tgt_H24：**4/8**。OKX d8 −2.3 / −1.3 / **post +34.4（389 笔，t 3.64，月份 7/9）**，Gate post +36.2（月份 9/9）、全窗 +28.5，压力费 post +12.6 / +14.3，随机安慰剂分位 100，±168h 平移 −22 ~ −37；但深历史未见段两池都为负（d8 −2.3、new8 −2.4），未调参 new8 post −5.9，k3 邻域 post 降到 +12 / Gate +3。只在 2026-03 后的行情里成立，未见历史与未调参币池都不支持 → 不进观察名单。

## 结论
**否决**。不实现、不进观察名单、不加纸面、不改默认，无代码改动。80% 规则（回到价值区 → 穿越到另一侧）在 OKX / Gate 永续 1h 上稳定为负，比随机入场和无成交量的价格带基线都差；反向只在 post 段有效，深历史与 new8 不成立。

## 勿重测（never retest by…）
改 W / k / H / VA 百分比 / 箱数 B / 方向（rule ↔ anti）/ 出场（目标 / 时间 / 止损）/ 触发时段，改用 TPO（时间）分布代替成交量分布、换 naked POC 回补 / POC 磁吸、换周 / 会话（亚 / 欧 / 美）价值区、换 15m / 4h 频率、只做 BTC / ETH 或篮子聚合、maker 限价入场在 VA 边缘，或把价值区当 4h 闸门的方式重测本族。

## 文件
- CSV（不入库）：`output/research_market_profile_value_area_80pct_event_1h.csv`（970 行：8 槽记分卡、32 格 + 2 基线 × 真实 / 压力 × 分段、邻域 15 格、±168h 平移与 200 次随机入场安慰剂）。
- 脚本：`scratch/vaprofile1h/{prereg,run,analyze,supp}.py`，`PRE_REGISTER.json(.sha256)`。

下一轮（长线）：换一个新的官方数据源做 4h 默认书入场闸门（先在 docs / output 文件名 / ROTATION_LOCK 中查重）。
