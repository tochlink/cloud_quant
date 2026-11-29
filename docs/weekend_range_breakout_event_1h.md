# 周末区间首次突破（Weekend range breakout / fade）→ 8 币永续篮子 1h（短线，2026-11-29，预注册先验否决；非先验低于弱观察 → 纸面影子 #29）

## 查重
docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv（1,575 个）、ROTATION_LOCK、记忆中检索 weekend range / 周末区间 / weekend high-low / sweep / stop hunt / reclaim / prior-day high：无「周末区间被工作日首次突破」的短线事件条目。最近的：周开盘价偏离（`weekly_open_deviation_event_1h`，相对周一开盘价的 z，不是周末高低点区间）、CME 周末跳空（CME 周五收盘 vs 周日开盘）、周末入场闸门 / 周末成交占比闸门（4h 默认书闸门）、UTC 日开盘区间 ORB（4h 默认书闸门）、突破失败 turtle soup（N 日高低点、4h）。排队候选 Kalshi（已被 polymarket 勿重测覆盖）、FDIC（样本太少）、Gate 大单主动成交簇（已作为 avg_trade_size_whale / taker imbalance 重复丢弃）均已处理。

## 公式
- x_t = 8 币（BTC、ETH、BNB、SOL、XRP、ADA、DOGE、AVAX）OKX 官方 1h 永续 ln(收盘) 的均值（btc 信号 = ln BTC 收盘）。
- 周末 = 周六 00:00 ~ 周日 23:00 UTC 共 48 根（≥44 根有效）；WH / WL = 周末 x 最高 / 最低，W = WH − WL。
- 周一 00:00 ~ 周三 23:00 UTC（72 根）每根收盘：x > WH + b·W（向上破）或 x < WL − b·W（向下破）的本周第一根 = 事件（每周最多一次）。
- follow = 顺突破方向；fade = 反向。下一根开盘入场，持有 H 根 1h，8 币等权永续，重叠跳过；taker 5.1 bps / 边（压力 15.1）+ 官方资金费。
- 预注册 36 格（看任何 PnL 之前，2026-11-29 01:13 PST 锁定，sha256 `f83d8ddd80f1e15c0a86b5740560ae76f0f784b33ccdb202d670e88430f19dd0`）：信号 {btc, basket} × b {0, 0.25, 0.5} × {follow, fade} × H {12, 24, 48}。先验 `btc_b0.25_follow_H24`（周末薄流动性区间被工作日资金首次决定性突破后延续），回退 `basket_b0_fade_H12`（周末区间陷阱回归）。

## 数据
OKX 官方 1h USDT 永续 d8（2022-01-29 → 2026-11-27 19:00 UTC）、OKX 未调参 new8（LINK、LTC、DOT、TRX、BCH、ATOM、NEAR、UNI，同期）、Gate 官方 1h d8（2025-09-24 → 2026-11-27）、OKX / Gate 官方资金费。信号只用 OKX 永续收盘。切片：train（<2024-10-21，深层未见）/ test（至 2026-03-05）/ post（2026-03-05 起）/ gate_window（2025-09-24 起）。事件数（basket b0.5）187 周，向上破 94。

## 结果（真实费率，bps / 事件）
| 格 | OKX train | test | post | new8 train / test / post | Gate post / 窗口 | 8 槽 | post t | post 月 OKX / Gate |
|---|---|---|---|---|---|---|---|---|
| 先验 btc_b0.25_follow_H24 | −9.5 | −83.9 | −96.2 | −14.5 / −94.0 / −83.8 | −95.8 / −79.6 | 0/8 | −2.65 | 1/9、1/9 |
| 回退 basket_b0_fade_H12 | −22.2 | −15.4 | +26.8 | −22.5 / −26.3 / +19.0 | +26.4 / +31.4 | 4/8 | 0.71 | 5/9、5/9 |
| 最好 basket_b0.5_fade_H24 | +31.0 | +115.9 | +97.4 | +43.6 / +85.6 / +91.9 | +97.4 / +97.3 | 8/8 | 1.23 | 6/9、6/9 |
| basket_b0.25_fade_H24 | +0.1 | +92.6 | +85.7 | +16.6 / +67.1 / +86.9 | +85.8 / +87.1 | 8/8 | 1.30 | 8/9、8/9 |
| basket_b0.5_fade_H48 | +12.1 | +57.9 | +56.4 | +36.5 / +40.5 / +16.0 | +56.0 / +34.3 | 8/8 | 0.44 | 6/9、6/9 |
| btc_b0.5_fade_H24 | −18.7 | +62.2 | +105.6 | −5.5 / +73.7 / +84.9 | +105.1 / +71.9 | 6/8 | 2.69 | 7/9、7/9 |

- 方向结论：**顺突破全部为负**（18 个 follow 格 0 个过 3/8 以上，post 全负），先验的经济假设（周末区间突破延续）错误；fade 是它的镜像（同一事件，方向相反），所以 fade 的 8/8 不是独立发现。
- 36 格 8/8 共 3 格（全是 basket fade，b ≥ 0.25）。邻域：basket fade H24 在 b 0 / 0.25 / 0.5 为 +27 / +86 / +97（post），H12 / H48 同号但更弱；btc fade H24 同号但深层未见为负。
- 最好格 basket_b0.5_fade_H24：压力费 15.1 bps 下 OKX train +11.0 / test +95.9 / post +77.4，new8 +23.6 / +65.6 / +71.9，Gate post +77.4，全部为正；全样本 187 笔均值 +62.4 bps、t 2.19；去掉最大一笔 +52.2、去掉最差一笔 +71.3。
- 随机周一~周三时点安慰剂（同方向、同笔数，1000 次）：OKX train / test / post 分位 87 / 99 / 97，Gate test / post 90.5 / 95。
- 结构安慰剂「周中区间」（周二 + 周三区间 → 周四~周六首次突破，同规则）：最好格 OKX train / test / post −73 / −156 / −36，Gate post −36，new8 −74 / −153 / −28，全部为负 → 效应是周末区间特有的，不是一般区间突破回归。
- 时间平移：±168h 平移 post +15.6 / −29.7（远弱于真实 +97），+24h 平移 −45.8。
- 同事件基线（btc b0.25 事件时点，单边持有 H24，post）：always long −60.6、always short +40.2（test 为 +52.1 / −72.5）；fade 在 test 与 post 都超过两个单边基线，不是单纯的 post 熊市做空。
- 弱点：post 只有 22 笔，t 1.23（预注册弱观察门槛 t ≥ 1.5 未达到）；按年 2022 +11.9、2023 +71.8、**2024 −23.6**、2025 +165.7、2026 +94.3；单笔最差 −1079 bps（2026-08-19 向上破后做空）；深层未见只有 +31（t 0.92）。

## 结论
**预注册先验否决（0/8），回退否决（4/8）。** 非先验 basket_b0.5_fade_H24 8/8、安慰剂（随机时点、周中结构、平移）全部弱于真实、压力费全正，但 post t 1.23 < 1.5、2024 年为负 → **低于弱观察**，不改默认。按 kean「有希望的候选要上纸面前向验证」的要求，加为默认关闭的影子子账本 **#29 weekend_range_fade_1h**（`qtw/wkndrange_shadow.py`，`QTW_SHADOW_WKNDRANGE=1`，只在 8788 paper-default 打开；每币 0.125×权益、8 币合计 1.0×、持有 24h、taker 5.1 bps），只记账不下单，不碰实盘。

勿重测：换 b、H、方向、信号（BTC / ETH / 篮子 / 单币）、周末定义（周五 20:00 UTC 起 / 周日 / CME 休市窗口 / 其他时区）、突破窗口（周一 / 周一~周五）、用 high/low 代替收盘、或把周末区间用作 4h 闸门；周中 / 日内区间首次突破（结构安慰剂已为负）。

CSV：`output/research_weekend_range_breakout_event_1h.csv`（3,348 行，不入库）；脚本 scratch/wkndrange1h/（PRE_REGISTER.json、run.py、analyze.py、diag.py）。
