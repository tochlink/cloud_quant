# 8 币资金费中位数符号翻转（Median funding sign flip）→ 8 币永续篮子 1h（短线，2026-11-29，预注册先验否决）

## 查重
STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv、ROTATION_LOCK 检索 sign flip / 符号翻转 / 过零 / zero-cross：无「资金费中位数翻转」事件族。最近邻：`basket_funding_extreme_event_1h`（均值资金费 z 分数的水平极值）、`basket_funding_regime_gate_4h` / `funding_momentum_gate_4h` / `gate_funding_heat_breadth_gate_4h`（4h 闸门）、`hyperliquid_funding_premium_shock`、`gate_funding_interval_shortening`。本族是跨币中位数「符号」在持续 m 个结算点后的翻转事件。排队候选「Gate 指数成分公告」：仓库内无官方公告数据源，丢弃。

## 公式
- 每个 OKX 结算点 s（00/08/16 UTC），med_s = 8 币官方 realized funding 的截面中位数（≥6 币有数据）。
- 事件：sign(med_s) ≠ sign(med_{s-1}），且前 m 个结算点（s-m..s-1）符号全部与 med_{s-1} 相同。过滤 flip：both / neg（正→负）/ pos（负→正）。
- 入场 = s+1h 起第一根 1h 开盘；follow：翻负做空、翻正做多；contra 相反。8 币等权，持有 H 根，重叠跳过；taker 5.1 bps/边（压力 15.1）+ 官方资金费。
- 预注册 24 格（看 PnL 前 2026-11-29 02:22 PST 锁定，sha256 `9623f336eab62bd92cad32187c62238ec8950a3772c24108281914995f5355f2`）：m {3,6} × flip {both,neg,pos} × {follow,contra} × H {24,48}。先验 `m6_neg_contra_H24`（长期正资金费后翻负 = 多头洗盘，反转做多），回退 `m3_both_contra_H24`。

## 数据
OKX 官方深历史资金费 + 1h 永续 d8（2022-01-29 起）/ 未调参 new8（LINK LTC DOT TRX BCH ATOM NEAR UNI）、Gate 官方 1h d8（2025-09-24 起）。切片 train(<2024-10-21 深层未见) / test(至 2026-03-05) / post / gate_window。事件数：m3 both 255（正翻 87）、m6 both 112（正翻 22）。

## 结果（真实费率，bps/事件，OKX d8 train / test / post；8 槽 = 8 个切片均值>0 的个数）
| 格 | train | test | post | post n / t | 8 槽 |
|---|---|---|---|---|---|
| 先验 m6_neg_contra_H24 | −196.8 | +9.8 | −39.2 | 29 / −0.8 | 1/8 |
| 回退 m3_both_contra_H24 | +16.0 | −32.8 | −12.3 | 65 / −0.4 | 2/8 |
| 最好 m6_pos_contra_H48（唯一 8/8） | +99.5 | +185.6 | +19.0 | 5 / 0.2 | 8/8（train 仅 3 笔） |
| m6_both_follow_H24 | +134.2 | −16.5 | +23.2 | 34 / 0.5 | 7/8 |

- 24 格仅 1 格 8/8，且 train 3 笔、post 5 笔，t 0.2，纯小样本；follow / contra 在 train 与 test 符号相反（train 偏 follow、test 偏 contra），方向不稳定。预注册先验与回退均不达标。无弱观察 → 不加影子账本，不改默认，无代码改动。

## 结论
**先验否决（1/8），回退否决（2/8），整族否决。** 无纸面变更。

勿重测：换 m、flip 方向、follow/contra、H、用均值/分位数代替中位数、用 Gate 资金费作信号、用 sign 之外的阈值（z / 绝对值）、单币翻转。

CSV：`output/research_basket_median_funding_sign_flip_event_1h.csv`；脚本 scratch/fundflip1h/。
