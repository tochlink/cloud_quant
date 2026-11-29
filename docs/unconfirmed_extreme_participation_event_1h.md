# 低参与度新高低点（Unconfirmed extreme / 成交参与度）→ 8 币永续篮子 1h（短线，2026-11-29，预注册先验否决，非先验样本过小 → 否决）

## 查重
docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv（1,591 个）、ROTATION_LOCK、记忆检索 volume-price divergence / exhaustion / unconfirmed breakout / participation / 量价背离：最近的有 turtle soup（N 日高低点假突破，4h，只看价格，不看成交参与度）、low_volume_impulse（单根低量冲击）、absorption_volume_no_progress（放量无进展）、basket_volume_shock（成交量冲击单独事件）、price_volume_correlation 闸门、OBV/VWAP。没有「价格创 72h / 168h 新高低点 × 过去 24h 相对成交量（相对自身 30 日中位数）的参与度分层」的事件条目。Kalshi / FDIC / funding sign-flip 已按指令排除。

## 公式
- x = BTC ln 收盘（btc）或 8 币 ln 收盘均值（basket）；事件 = 第 i 根 x[i] 严格大于（上）/ 小于（下）前 W 根（W ∈ {72, 168}）的最大 / 最小。
- 参与度 P[i] = 过去 24 根 relvol 均值，relvol = 成交量 / 自身滚动 720 根中位数（shift 1），basket 为 8 币平均。lowpart：P < 0.8；highpart：P > 1.5。
- follow = 顺新高低方向；fade = 反向。下一根开盘入场，持 H ∈ {12, 24, 48} 根，8 币等权，重叠跳过，taker 5.1 bps / 边（压力 15.1）+ 官方资金费。
- 预注册 48 格（看 PnL 前锁定，sha256 `f16add8c1f0c2d37e8f7fa9e6f6d4f3d6fc0006d8548401145ce83b5c01d6b89`）；先验 `basket_W168_lowpart_fade_H24`，回退 `btc_W72_highpart_follow_H24`。

## 数据
OKX 官方 1h USDT 永续 d8（2022-01-29 → 2026-11-27 19:00 UTC，含官方成交量）、OKX 未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI）、Gate 官方 1h d8（2025-09-24 →）、OKX / Gate 官方资金费。信号只用 OKX d8。切片 train(<2024-10-21 深层未见) / test / post(2026-03-05 起) / gate_window。事件数：basket W168 lowpart 76、highpart 1715、全部 2858；btc W72 highpart 2134。

## 结果（真实费率，bps / 事件）
| 格 | OKX train / test / post | new8 train / test / post | Gate post / 窗口 | 8 槽 | n train/test/post | post t | post 月 OKX / Gate |
|---|---|---|---|---|---|---|---|
| 先验 basket_W168_lowpart_fade_H24 | +107.7 / +102.6 / +36.4 | +45.0 / +164.3 / +56.2 | +34.9 / −1.5 | 7/8 | 18/10/7 | 0.7 | 3/9、3/9 |
| 回退 btc_W72_highpart_follow_H24 | −4.8 / −28.6 / −25.0 | −27.8 / −47.4 / −42.0 | −24.7 / −36.1 | 0/8 | 282/142/75 | −0.7 | 3/9、3/9 |
| 唯一 8/8 basket_W168_lowpart_fade_H48 | +161.8 / +45.0 / +220.8 | +46.1 / +83.4 / +172.0 | +219.7 / +151.8 | 8/8 | 18/9/6 | 2.8 | 3/9、3/9 |

- 48 格中 8/8 仅 1 格、7/8 共 3 格（均为 basket lowpart fade / btc W72 highpart fade）。
- 8/8 格总共只有 33 个事件（4.8 年，每年约 7 次），post 仅 6 笔、月数 3/9（不到 ≥6/9 门槛）；邻域 H12 6/8（post t 0.4）、H24 7/8（post t 0.7）、W72 同方向塌陷（basket_W72_lowpart_fade_H24 5/8）。
- 随机时点安慰剂（1000/200 次）：OKX train / test / post / 窗口 分位 94 / 61 / 93 / 89.5，test 61 < 80。时间平移：−24h −222（test）、+24h +115，符号随平移翻转 → 路径噪声，不是结构。压力费 15.1 bps 仍为正（+141.8 / +25.0 / +200.8）但样本过小。
- 无过滤基线（所有新高低点，basket W168 H48，post）：follow −15.9、fade −4.5；train follow +60.7 / fade −81.1，无过滤时没有稳定方向，过滤后的 fade 来自极少数事件。
- 高参与度（highpart）两个方向、btc 全部格均无稳定符号。

## 结论
**预注册先验否决（7/8，月 3/9，post t 0.7），回退否决（0/8）。** 非先验 8/8 仅 33 个事件、随机安慰剂 test 61 分位、邻域塌陷 → 否决，不改默认、不加纸面影子。样本稀少无法靠更多数据补，不建 recorder（深历史已有官方数据）。

勿重测：换 W / H / 方向 / 参与度阈值（0.8 / 1.5）/ 参与度窗口（24 根）/ 信号（BTC / ETH / 篮子 / 单币）/ 用成交额或 taker 量替代成交量、把参与度当 4h 闸门。

CSV：`output/research_unconfirmed_extreme_participation_event_1h.csv`（3,696 行，不入库）；脚本 scratch/unconfext1h/（PRE_REGISTER.json、go.py、analyze.py）。

## 下一个想法
长线（4h）：先查重后选新族（本族已否决，勿重复）。
