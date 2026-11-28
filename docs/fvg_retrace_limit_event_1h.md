# 短线新族：1h 公允价值缺口（FVG，三根 K 线位移失衡）回补限价单事件（2026-11-28 ~11:05 PST，研究，不改默认；否决）

## 查重
docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv（1,469 个）、scratch/ 目录：`fair value gap|FVG|ICT|失衡区|liquidity void|三根K` 0 命中。最近的已测族：前日 / 周 / 月高低点突破、枢轴位、整数关口、Donchian / turtle soup、UTC 开盘区间、1h VWAP 回补、maker 区间网格、maker 限价入场（默认书执行层）、15m 影线回补、薄量冲击。FVG 用的是「第 i 根低点 > 第 i−2 根高点」这一三根结构缺口作为价位，并用被动 maker 限价在缺口内挂单（入场费 2 bps），是新的事件定义 + 执行方式，不是重复。

## 公式（因果，收盘可知）
- 每币已收盘第 i 根：多头 FVG：L[i] > H[i−2]，缺口 g = L[i] − H[i−2]；空头 FVG：H[i] < L[i−2]，g = L[i−2] − H[i]。ATR14[i] = 第 i−13..i 根真实波幅均值。事件：g ≥ a·ATR14。
- 挂单价：多头 lim = H[i−2] + f·g（f=0 缺口远端 / 完全回补，f=0.5 中点 CE）；空头对称。挂单有效 i+1..i+W 根。
- 成交：第一根「穿价」的 b：多头 L[b] ≤ lim·(1−5 bps)（空头 H[b] ≥ lim·(1+5 bps)）；成交价 lim，若开盘已越过则用开盘价。
- support = 顺缺口方向被动 maker 挂单（费 2 bps，压力 20 bps）；fade = 同一穿价点逆向（止损单 / taker 5.1 bps，压力 15.1）。b+H 根开盘 taker 离场（5.1 / 15.1）+ 官方资金费（b..b+H−1 收盘结算）。每币 busy 至挂单过期或离场，重叠事件跳过。指标：每笔平均净 bps。
- 预注册 72 格（PRE_REGISTER.json，sha256 `42d0ed692f49d09833266ad9b69f6a255d21935cd4e44f29cfd41f436f60c806`，先于任何 PnL）：a {0.5,1.0,1.5} × f {0,0.5} × W {6,24} × H {6,24,48} × {support,fade}。先验 a1.0_f0.5_W24_H24_support，回退 a1.5_f0_W24_H48_support。

## 数据
OKX 官方 1h USDT 永续默认 8 币（2022-01-29 07:00 → 2026-11-27 19:00 UTC，BNB 自 2022-12-23；1h 连续无缺口）、OKX 未调参 new8（LINK LTC DOT TRX BCH ATOM NEAR UNI，2022-01-29 18:00 →）、Gate 官方 1h d8（2025-09-24 08:00 → 2026-11-27 19:00 UTC，无缺口）；资金费：OKX 官方深历史、Gate 官方。分段：train（深度未见 < 2024-10-21）/ test / post（2026-03-05 起）/ Gate 窗口。无模拟、无回填。

## 结果（净 bps / 笔，真实费）
- 先验 a1.0_f0.5_W24_H24_support：OKX d8 train −23.4 / test +46.2 / post −32.5（n 1,204 / 578 / 342，挂单成交率 0.6，t_post −2.3）；new8 −43.2 / −11.7 / −31.8；Gate post −32.2、窗口 −10.2；压力费 post −60.5；post 月 4/9（OKX、Gate）。随机时点（同币同向同相对挂单距离）安慰剂分位 test 99.9 / post 24.3。1/8。
- 回退 a1.5_f0_W24_H48_support：−67.6 / +52.8 / −25.8；new8 −117.7 / −22.3 / −69.8；Gate post −15.6。1/8。
- 72 格中 0 格 8/8，最高 7/8。support 36 格中位：train −22.4 / test +11.4 / post −22.9（post 为正仅 6/36）；fade 36 格中位：train +5.1 / test −28.7 / post +5.6（test 为正仅 3/36）——两侧在 2024-10→2026-03 与其他时段符号相反，没有稳定方向。
- 最佳非先验 a1.5_f0.5_W6_H48_fade（7/8）：OKX d8 +45.3 / **−61.8** / +116.9（n 234 / 109 / 91，t_post 3.0）、new8 +124.6 / +38.2 / +53.9、Gate post +104.3 / 窗口 +25.0；但 test 随机安慰剂分位 23、压力费 test −81.8、post 月仅 5/9（两所），邻域 W24 同格 test −69.7、H24 test −58.5。
- 同脚本基线（每根都挂 C−0.5·ATR maker 限价，W24 H24）：support OKX d8 −12.5 / −13.7 / −14.6（t −12…−16），Gate post −15.7；fade −2.7…−4.8。被动限价单的逆向选择在 1h 上是系统性的，FVG 位置没有提供足以抵消的增量。

## 结论
**否决**。先验 / 回退 1/8，不满足预注册；7/8 的 fade 格都在 test 段大幅亏损、安慰剂与邻域不过。不进纸面、不加影子子账本、不改默认、无代码改动。
勿重测：换 a / f / W / H / 侧、换穿价阈值、用 15m / 4h、换 ATR 窗口、加入场确认 K 线、改为 taker 入场、或把 FVG 当作默认书入场 / 离场闸门；同类「三根结构缺口 / ICT order block / 失衡区」价位族一并视为已测。

CSV：`output/research_fvg_retrace_limit_event_1h.csv`（不入库）；脚本 scratch/fvg1h/{prereg,run,analyze}.py。
