# 美股收盘杠杆 ETF 再平衡压力 1h 事件（us_close_leveraged_etf_rebalance_event_1h）— 已否决（2026-11-29 ~00:48 PST，短线，仅文档）

## 查重
「leveraged ETF / 杠杆 ETF / rebalance close / 尾盘 / US close / 美股收盘」在 docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv（约 1,570 个）、scratch/ROTATION_LOCK.txt 中 0 条事件测试。近邻但不同：`intraday_momentum_event_1h`（UTC 锚点 0/8/13，与美股收盘无关）、`intraday_session_seasonality_1h`（无条件固定时段）、`nyse_open_impulse_event_1h`（开盘）、`gate_leveraged_token_flow_gate_4h`（杠杆代币成交额多空比，4h 闸门）、`us_market_holiday_window_event_1h`（假日）。同时段另一执行者在做 `okx_copytrade_leadtrader_event_1h`，未触碰。

## 机制与公式（因果，只用已收盘 bar）
- 美股杠杆 / 反向加密 ETF（2x BTC：BITX 2023-06-27 起，后有 BITU；2x ETH：ETHU 2024-06-04 起）每天收盘前必须再平衡：所需交易 = L(L−1)·AUM·r_day，方向总与当日涨跌相同，在 15:00–16:00 ET 通过 CME 期货 / 掉期执行。先验：大涨 / 大跌日收盘前最后一小时顺势，收盘后回吐。
- 日历：NYSE 交易日（官方全日休市表 `scratch/usholiday1h/us_nyse_holidays_official.csv`），跳过半日市（感恩节次日、12-24、07-03）；时间按 America/New_York（含夏令时）换成 UTC 1h 开盘。
- `R_pre = ln(C[14:00–15:00 ET 根] / O[前一交易日 16:00 ET 根])`（15:00 ET 已知）；`R_post` 同理用 15:00–16:00 ET 根收盘（16:00 ET 已知）。`z = R / std(前 60 个交易日 R，至少 40)`，逐币、逐 pre/post 分别算。
- 事件 |z| ≥ k（k = 1 / 2），q = sign(R)。pre：15:00 ET 开盘入场，持 H = 1 / 2 小时，follow = q、fade = −q；post：16:00 ET 开盘入场，持 H = 4 / 12，fade / follow。
- 标的：own = BTC 按自身 z、ETH 按自身 z 各做一笔；basket = 按 BTC 的 z 做本宇宙等权篮子（new8 两种都用 BTC 信号做 new8 篮子）。
- 吃单 5.1 bps/边（压力 15.1，挂单 2 只做敏感性）+ 官方资金费。4 × 2 × 2 × 2 = **32 格**，2026-11-29 00:44:53 PST（任何 PnL 前）锁定 `scratch/levetfclose1h/PRE_REGISTER.json`，sha256 `9186bb23c023ab39cf2a2aa22a6516accee42156f4be5d9565cec45e57b38b63`。先验 `pre_follow_k2_H1_own`，回退 `post_fade_k2_H4_own`。
- 分段：preetf < 2023-06-27（结构安慰剂：尚无 2x BTC ETF）、deep 2023-06-27 → 2024-10-21（未见）、test → 2026-03-05、post ≥ 2026-03-05。8 槽 = OKX d8 deep/test/post、new8 deep/test/post、Gate post、Gate 全窗口。基线 / 安慰剂：锚点改 11:00 ET 与 03:00 ET 的同一规则、k = 0 无条件、随机方向 200 次。

## 数据
OKX 官方 USDT 永续 1h d8（2022-01-29 → 2026-11-27 19:00 UTC）与未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI），Gate 官方 1h d8（2025-09-24 起），OKX 深历史 / Gate 官方资金费。无模拟、无现货冒充、无插值。

## 结果（实费，均值 bps / 笔）
- 32 格：**0 格 8/8**，分布 {0:12, 1:5, 2:4, 3:4, 4:4, 5:1, 6:1, 7:1}。
- **先验 pre_follow_k2_H1_own：0/8**。OKX d8 deep −14.8（46 笔）、test −0.9、post −6.7（25 笔，t −0.61）；new8 −7.9 / −18.9 / −10.3；Gate post −6.7、窗口 −8.4。**毛收益** ETF 时代 deep −4.6、post +3.5（低于 10.2 bps 往返费）；反而**无 ETF 的 preetf 段毛 +42.6**——与机制方向相反。随机方向分位 OKX post 64.5、deep 31.0。邻域 k1.5 post −18.7，k0 −13.7。
- **回退 post_fade_k2_H4_own：0/8**（deep −54.6、post −24.8、new8 post −45.4）。
- 唯一 7/8 `post_follow_k2_H4_basket`（与回退方向相反）：OKX d8 deep +5.2 / test **−3.0** / post +26.3（**14 笔**，t 0.56，月 1/5），Gate post +27.0（月 1/5）；随机分位 74.5–82.5；**03:00 ET 锚点安慰剂 post +94.5、11:00 ET +8.0**（同规则在非收盘时刻同样或更强 → 不是收盘再平衡）；邻域 H2 deep −41.3、H8 deep −44.7、k2.5 deep −44.4。
- 结论：美股收盘前后的 BTC / ETH 没有可交易的杠杆 ETF 再平衡顺势 / 收盘后回吐；毛效应在 ETF 时代 ≈ 0，ETF 出现前反而更大。

## 结论
**否决**。不实现、不进观察名单、不改默认、无代码 / 纸面改动（8788 / 8789 / 8792 纸面、live 关，8790 / 8791 / 8787 未触碰）。

## 勿重测（never retest by…）
不要以改 k / H / pre↔post / follow↔fade / own↔basket / z 窗、改用 CME 结算时刻（15:00 CT）、15m 或 5m 精度、按 ETF AUM 或 L(L−1)·AUM 加权、换 2x ETH / SOL / XRP / MSTR 杠杆 ETF（MSTU / MSTX）、杠杆代币（Gate / Binance 3L/3S）每日再平衡时刻、或改锚其他市场收盘（伦敦 / 东京 / CME 周五）的方式重测「收盘再平衡压力」机制。

## 文件
- `output/research_us_close_leveraged_etf_rebalance_event_1h.csv`（1,600 行：主网格 + 锚点安慰剂 + 邻域 / k0 基线，实费 / 压力 / 挂单 / 毛）、`_scorecard.csv`、`_random_placebo.csv`（均不入库）。
- 脚本 `scratch/levetfclose1h/{prereg,run,analyze,supp}.py`、`PRE_REGISTER.json(.sha256)`（研究脚本不推送）。

## 下一轮（长线）
4h 默认书入场闸门新数据源，由执行者先查重后选题。
