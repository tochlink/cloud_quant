# 估算清算价位「磁吸」1h 事件（est_liquidation_level_magnet_event_1h）— 已否决（2026-11-28 ~20:00 PST，短线，仅文档）

## 查重
「liquidation heatmap / cluster / magnet / 清算密集 / 爆仓价位」在 docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv、ROTATION_LOCK 中 0 条命中。已否决的清算 / OI / 主动买卖微观结构 1h 事件用的是真实清算数据，本族不用任何清算数据，只用官方 1h K 线（OHLCV）合成的估算价位图；也不同于 turtle soup、pivot、整数关口。

## 公式（因果，只用已收盘 bar）
- 开仓假设：过去 W 小时（W = 72 / 168）每小时成交量 V_s 在典型价 P_s = (H+L+C)/3 处，多空各半，杠杆 25 / 50 / 100 平分（每档 V_s/6）；维持保证金 0.5%。
- 多头清算价 = P_s × {0.965, 0.985, 0.995}；空头清算价 = P_s × {1.035, 1.015, 1.005}。
- 存活：其后任一根 low ≤ 多头清算价则该档已爆、移除；high ≥ 空头清算价同理。
- 近价质量：LB = 价位 ≥ C_t(1−d) 的存活多头清算量，SA = 价位 ≤ C_t(1+d) 的存活空头清算量，d = 2% / 4%。
- 信号：I = (SA − LB)/(SA + LB)，要求 SA + LB ≥ 5% × W 小时总成交量；|I| 上穿 θ（0.6 / 0.8）触发。
- 交易：magnet 方向 = sign(I)（朝更密的清算池走），repel 反向；下一根开盘吃单，持 H = 6 / 24 / 48 小时，单币不重叠，等名义。
- 费用：吃单 5.1 bps/边（压力 15.1），官方资金费按持有结算计。
- 基线（同脚本同事件）：方向改为 W 小时收益反向（magnet）/ 顺向（repel），检验价位图是否只是 W 小时反转 / 动量的代理。
- 48 格，PRE_REGISTER sha e04a6666…，PnL 前锁定。先验 W168_d2_th0.6_magnet_H24；回退 W72_d4_th0.8_repel_H24。

## 数据
OKX 官方永续 1h：d8（BTC/ETH/BNB/SOL/XRP/ADA/DOGE/AVAX）与未调参的 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI），2022-01-30 → 2026-11-27 19:00 UTC（42,308 根）；Gate 官方永续 1h d8，2025-09-25 → 2026-11-27 19:00 UTC（10,292 根）；OKX / Gate 官方资金费历史。分段：deep < 2024-10-21（未见），test 至 2026-03-05，post ≥ 2026-03-05。

## 结果（真实费，均值 bps / 笔）
- 48 格中 0 格 8/8，最多 6/8。
- **先验 W168_d2_th0.6_magnet_H24：3/8**。OKX d8 deep −4.2（2,369 笔）、test +16.2、**post −32.0（952 笔，t −3.7）**；new8 post −25.2（t −2.2）；Gate 窗口 −15.5、post −35.4；压力费 post −52.0 / −55.4；post 月份 3/9、3/9；比 W 反转基线（−7.3 / −11.3）还差。随机方向 100 次 post p = 1.00。
- **回退 W72_d4_th0.8_repel_H24：4/8**。OKX post +21.9（193 笔，t 0.9，月 6/9），但 deep −18.4、new8 deep −13.4、new8 post −26.2、Gate post −6.8；±168h 平移安慰剂 OKX post −127.7 / −10.7。
- 最好 W72_d4_th0.8_magnet_H48：6/8，test 很强（OKX +74.0 t 2.5、new8 +56.0），但 OKX post −3.9（161 笔）、new8 deep −24.5；post 不如基线（OKX +13.7、Gate +33.3）；邻格 H24 只有 1/8（test −34.7）；压力费 post 两所为负。
- 解读：「磁吸」只在 2024-10 → 2026-03 的趋势/反转结构里成立，2026-03 后翻转，基本被 W 小时反转基线解释；价位图本身没有稳定增量。

## 结论
**否决**。不实现、不进观察名单、不改默认、无代码 / 纸面盘改动。

## 勿重测
不要以改 W / d / θ / H / 杠杆档 / 维持保证金 / 典型价定义、改质量门槛、magnet ↔ repel、改用 OI 变化加权开仓量、换 15m / 4h 频率、只做 BTC / ETH、或把估算清算图当 4h 闸门的方式重测本族。

## 文件
- `output/research_est_liquidation_level_magnet_event_1h.csv`（主网格 + 基线原始行）、`_scorecard.csv`、`_placebo.csv`（均不入库）。
- 脚本 `scratch/liqmag1h/{prereg,run,analyze,supp}.py`、`PRE_REGISTER.json(.sha256)`（研究脚本不推送）。

## 下一轮（长线）
OKX 官方永续在册合约数（用 instruments 的 listTime / 下架记录重建）90 天增速 → 默认书 4h 入场闸门（产品扩张 = 风险偏好）；先查重 gate_longtail_breadth、上线后漂移、交易所公告类族，若重复则换题。
