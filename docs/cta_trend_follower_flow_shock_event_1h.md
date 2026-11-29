# 短线新族：趋势跟随资金（CTA）仓位代理 24h 快速换仓 → 逐币永续顺势 / 逆势（1h，2026-11-28 ~21:26–21:45 PST；先验弱观察 → 影子 #27 纸面 8788，默认不变）

## 查重
- `docs/STRATEGY_FORMULAS.md`、`docs/*.md`（约 260 篇）、约 1,550 个 `output/research_*.csv`、`scratch/ROTATION_LOCK.txt`、scratch 目录名检索 CTA / trend-follower / 趋势跟随者 / implied move / expected move：0 个已测条目。
- 相近但不同：2026-11-10「时间序列动量多回看期投票」与 TSMOM / Donchian 替换 4h 信号层（连续持仓，否决）；1h 日 / 周 / 月前高前低突破、布林挤压 1h、turtle soup（单一价位突破）；均线邻域一致度 4h 仓位乘子；已实现波动期限结构倒挂（波动比，不是仓位代理）。本族的触发是**多周期、波动缩放的趋势跟随仓位代理在 24h 内的换仓量**（被迫调仓资金流），持有固定 H。
- 诚实说明：与突破 / TSMOM 有亲缘，所以同脚本基线用「单一 168h 动量变号」。

## 公式（因果，只用已收盘官方 1h 永续 K 线）
- r = ln(C_t/C_{t−1})；σ = r 在 t−168…t−1 的样本标准差（≥120）。
- L ∈ {24, 72, 168, 336, 720}：s_L = clip((ln C_t − ln C_{t−L}) / (σ·√L), −1, 1)；P_t = 五个 s_L 均值 ∈ [−1, 1]（CTA 仓位代理）。篮子版 P_b = 8 币 P 的均值（≥6 币）。
- F = P_t − P_{t−W}；|F| ≥ k 触发；follow = sign(F)，fade = −sign(F)。下一根开盘吃单进，持有 H 根后开盘吃单出；逐币同币不重叠（篮子版一次一笔、8 币等权）；扣官方资金费。
- 预注册 `scratch/ctaflow1h/PRE_REGISTER.json`，sha256 `1fb5a66ada3ca50a6b2f8c815b27ea4304df7e6c509672bac35d1ee86677f843`，2026-11-28 21:27 PST 在任何 PnL 之前锁定：scope{coin, basket} × W{6, 24} × k{0.6, 1.0} × {follow, fade} × H{24, 48} = 32 格；先验 `coin_W24_k1.0_follow_H48`，回退 `basket_W24_k0.6_follow_H24`；基线 `BASE_flip168_{follow,fade}_H{24,48}`。
- 评分 8 槽：OKX d8 deep(<2024-10-21) / test / post(≥2026-03-05)；OKX 未调参 new8（LINK LTC DOT TRX BCH ATOM NEAR UNI）三段；Gate d8 post / 全窗（2025-09-24→）。真实费 taker 5.1 bps / 边，压力 15.1 bps / 边。

## 数据
官方 OKX 1h USDT 永续 d8 + new8（2022-01-29 → 2026-11-27 19:00 UTC），官方 Gate 1h d8（2025-09-24 →），官方 OKX / Gate 资金费。无模拟、无回填、无现货替代。

## 结果（每笔净 bps，真实费）
| 格 | OKX deep | test | post | new8 deep | test | post | Gate post | Gate 全窗 | 分 |
|---|---|---|---|---|---|---|---|---|---|
| **先验 coin_W24_k1.0_follow_H48** | +59.3 (n201, t1.37) | +52.8 (132) | +58.2 (60, t0.72) | +13.1 | +26.1 | +112.1 | +51.4 (59) | +61.6 (97) | **8/8** |
| 回退 basket_W24_k0.6_follow_H24 | +5.8 | +11.8 | −73.1 | −32.9 | +27.2 | −52.7 | −76.4 | −44.8 | 3/8 |
| 基线 BASE_flip168_follow_H48 | +30.3 | −6.4 | −20.6 | +8.3 | +60.7 | +28.1 | −27.4 | −18.6 | 4/8 |

- 32 格中只有先验 8/8；其余最好 7/8 为 `basket_W6_k0.6_fade_H24/H48`（OKX deep 为负、n 很小）。
- 先验压力费：OKX post +38.2、Gate post +31.4、new8 post +92.1；new8 deep −6.9。中位数 test / post 为负（−58 / −15 bps），胜率 47–48%，收益来自右尾。post 月份 OKX 4/9、Gate 4/9（new8 7/9）。
- 邻域（预注册，不参与选格）：k0.8 → OKX post −30.7、Gate −32.7（邻域崩）；k1.2 → post +255 但 OKX deep −87、new8 deep −144；W12 post +170 但 deep / new8 负；W48 post +7；H36 post +68、H72 post +131（持有期方向稳定）。
- 安慰剂：随机同币同段同数量时点 200 次 → OKX 全段 98.5 分位、deep 94、post 86；new8 全段 93；Gate 全窗 95.5。事件时间平移 +168h：OKX post −0.7、deep −16.6；−168h：post +22.4；+336h：post +114（强于真实，警示）。

## 结论
**弱观察（WEAK WATCH）**：先验 8/8、压力费 post 两所为正、胜过随机安慰剂与 ±168h 平移，满足预注册弱观察条款；但 post t 仅 0.72、post 月份 4/9、k 邻域（0.6 / 0.8 / 1.2）不稳、+336h 平移更强，不满足强观察。只做纸面前向检验：新增默认关闭的影子子账本 **#27 `cta_flow_follow_1h`**（`qtw/ctaflow_shadow.py`，`QTW_SHADOW_CTAFLOW=1` 只在 8788 paper-default 打开，`/api/shadow/ctaflow`），每笔名义 0.125×权益，taker 进出，持有 48h；默认书、实盘均不变。

## 勿重测
不要靠改 W（6/12/24/48）、k（0.6–1.2）、H（24–72）、follow/fade、周期集合 {24…720}、σ 窗口、clip 方式，或换篮子 / 15m / 4h 层、换 tanh / 连续仓位代理来重测本族；前向检验只看 #27 纸面结果。

- CSV（不入库）：`output/research_cta_trend_follower_flow_shock_event_1h.csv`（grid + nbhd + 平移 / 随机安慰剂）、`..._scorecard.csv`；脚本 `scratch/ctaflow1h/{prereg,run,supp}.py`。
