# 短线新族：FOMC 议息周期「偶数周」效应（Cieslak–Morse–Vissing-Jorgensen 2019）→ 8 币永续篮子 1h 事件（2026-11-29 ~13:27–13:45 PST，研究，不改默认；否决）

## 查重
- 中英文同查（docs/STRATEGY_FORMULAS.md、全部 docs/*.md、约 1,599 个 output/research_*.csv、scratch/ROTATION_LOCK.txt、记忆）：`FOMC cycle / even week / 偶数周 / Cieslak / FOMC 周期 / 议息周期 / blackout / 静默期` 均 0 命中。
- 已测且不同：FOMC 决议日 1h（`fomc_event_shortterm_1h`：决议前 6–24h 漂移、首小时顺势 / 逆势、跨决议做多）、FOMC 纪要 1h、美联储讲话 / 证词 1h、FOMC 窗口组合层乘数、日历族（星期 / 时段 / 月末 / 发薪日 / 交割日 / 节假日）。本族看的是**两次议息之间**按交易日计的第几周（CMVJ：美股超额收益集中在第 0、2、4、6 周），不是公告时刻本身；第 0 周与已测决议族重叠，只作对照格。

## 公式与预注册
- `scratch/fomccyc1h/PRE_REGISTER.json`，2026-11-29 13:36:49 PST 锁定（任何 PnL 之前），sha256 `89e374f8a13d725cea85ac12d1b8237cdd7fc143164a53b266eea4733d9655df`，56 格。
- 周期：t = 自最近一次例行 FOMC 决议日（官方 federalreserve.gov 日程，`output/fomc_decision_dates_official.csv`，2021–2027）起的美国工作日数（周一至周五 ET 日期，未剔除 NYSE 假日）；下次决议前一个工作日记为下一周期 t = −1；周 w = ⌊(t+1)/5⌋，第 w 周从 t = 5w−1 开始。
- 入场：`usclose` = 周起始工作日前一工作日 21:00 UTC 那根 1h 开盘（≈美股收盘，与 CMVJ 的收盘对收盘一致）；`usopen` = 周起始工作日 14:00 UTC 开盘。吃单入场，持有 H 小时后开盘吃单离场，8 币等权，持仓期间按官方资金费逐次结算。事件相隔 ≥5 个工作日，不重叠。
- 网格：周集合 {even246, w2, w4, w6, odd135, w0, all} × 方向 {long, short} × H {24, 48} × 锚点 {usclose, usopen}；`all`（每周起点都做）= 结构基线。
- 唯一先验 `even246_long_H48_usclose`（偶数周做多 48h）；回退 `even246_long_H24_usclose`。

## 数据（仅官方，不编造、不插值、不回补）
- OKX USDT 永续 1h d8（BTC ETH BNB SOL XRP ADA DOGE AVAX）2022-01-29 07:00 → 2026-11-29 20:00 UTC，42,374 根，0 缺口；未调参 OKX new8（LINK LTC DOT TRX BCH ATOM NEAR UNI）42,363 根，0 缺口；Gate USDT 永续 1h d8 2025-09-24 08:00 → 2026-11-29 20:00 UTC，10,357 根，0 缺口。本轮用官方 OKX v5 / Gate v4 公共接口补齐到 2026-11-29 20:00 UTC（K 线 OKX +112 / Gate +56 根，资金费 OKX +24 / Gate +16 条，到 16:00 UTC）。
- 资金费：OKX 官方深历史、Gate 官方。无现货替代、无合成数据。
- 切分：OKX d8 / new8 train 2022-02-15 → 2024-10-21（深未见）/ test → 2026-03-05 / post → 末；Gate post 与 gate_window（2025-09-28 →）；共 8 槽。可用 8/8 = 8 槽全正且 train/test n ≥ 5、post/Gate n ≥ 3。真实吃单 5.1 bps/边，压力 15.1 bps/边。
- 安慰剂：FOMC 日期整体平移 ±5 个工作日（奇偶周互换）与 ±10；事件 ±720h / ±168h 平移；200 次同锚点小时、同时段随机工作日；邻域 H36 / H72、周边界 ±1 工作日、换锚点。

## 结果（`output/research_fomc_cycle_even_week_event_1h.csv`，5,147 行；每笔净收益 bps，真实费）

| 格 | OKX 深未见 train | OKX test | OKX post | new8 train / test / post | Gate post / gate_window | 8 槽为正 |
|---|---|---|---|---|---|---|
| 先验 even246 long H48 usclose | −22.1 (n53, t−0.39) | +120.0 (n27, t1.20) | −66.1 (n15, t−0.98) | −28.3 / +124.8 / −64.5 | −64.1 / −96.6 | 2/8 |
| 回退 even246 long H24 usclose | −62.2 (t−1.52) | −30.1 | −64.9 (t−1.28) | −65.0 / −28.1 / −46.0 | −64.0 / −137.9 (t−3.15) | 0/8 |
| 最佳 w2 short H24 usclose（非先验） | +36.8 (n21, t0.47) | +52.3 (n11, t0.54) | +71.2 (n6, t0.94) | +30.8 / +59.1 / +45.3 | +70.3 / +143.4 | 8/8（可用） |
| 结构基线 all long H48 usclose | −35.9 | +102.8 | −98.2 | −33.7 / +107.4 / −47.3 | −96.3 / −76.4 | 2/8 |
| 结构基线 all short H24 usclose | +1.8 | −36.5 | +54.4 | +16.9 / −38.3 / +14.5 | +53.3 / +51.5 | 6/8 |

- 同脚本无条件基线（每 H 小时开一次）：做多 H24 OKX post −20.0 / Gate −19.8，H48 −29.1 / −28.8；做空 H24 −0.4 / −0.6，H48 +8.7 / +8.4。
- 56 格 8 槽为正分布：0:5、1:3、2:12、3:9、4:8、5:8、6:7、7:1、8:3；可用 8/8 共 3 格，**全是做空**：w2_short_H24_usclose、even246_short_H24_usclose（t 1.02 / 0.16 / 0.88）、odd135_short_H48_usopen（奇数周！t 1.03 / 0.20 / 0.64）。偶数周与奇数周做空同时「可用」，说明这里没有奇偶周结构，只是 2022 与 2026-03 后篮子整体下行的做空漂移。
- 先验：深未见与 post 都为负，只有 test 段为正；随机时点分位 OKX post 0.38、Gate post 0.40；FOMC 日期 ±5 工作日平移（奇偶互换）post −118 / −169，与真实同样差；邻域 off+1 / off−1 反而转正（+47 / +18），说明边界一错开结论就变 → 否决。
- 回退：8 槽全负，gate_window t −3.15 → 否决。
- 最佳 w2 short H24（非先验、与 CMVJ 方向相反）：压力费 8 槽仍正（+10.8 ~ +123.4），随机时点分位只有 0.64–0.92（无一 ≥ 0.95），每段 t < 1（post n6，t 0.94）；逐年 OKX d8 2022 +42、2023 −70、2024 +139、2025 +6、2026 +118；post 逐月 4 正 2 负（OKX / Gate 同号，每月 1 笔）；邻域塌陷：周边界 off+1 8 槽全负（post −30.0）、off−1 全负（post −70.4），换 usopen 锚点 test −101 / post −61，H72 test −162.5；FOMC 日期 +5 工作日平移安慰剂 test +90.2（高于真实 +52.3）。
- 结论：**否决**。先验 2/8、回退 0/8；唯一可用的 8/8 是反方向、样本小（post 6 笔）、t < 1、移动一个工作日即塌陷、被平移安慰剂超过的做空格，低于弱观察门槛（post t ≥ 1.5），不实现、不进观察名单、不加纸面影子、不改默认，无代码改动。

## 勿重测（never retest by…）
不要通过改周集合（偶数 / 奇数 / 单周 / 第 0 周）、方向、H、入场锚点（美股收盘 / 开盘 / UTC 0 点 / 其他整点）、周边界偏移、按日历日代替工作日、剔除或加入 NYSE 假日、只取 SEP 会议、加入非例行 / 紧急会议、换成联储理事会（Board）贴现率会议日、静默期（blackout）开始 / 结束、换单币 / BTC 单腿 / BTC 对冲 / new8 / 16 币池、改 15m / 4h 周期，或把「FOMC 周期位置」做成 #1 4h 入场闸门 / 仓位乘子来重测「FOMC 议息周期偶数周」这一机制；也不要把其他央行（ECB / BoE / BoJ）议息周期的周序号作为替身。

## 文件
- `scratch/fomccyc1h/{prereg.py, fomc_run.py, refresh.py}`、`PRE_REGISTER.json(.sha256)`、`score.csv`、`run.log`、`refresh.log`（研究脚本未推送）。
- `output/research_fomc_cycle_even_week_event_1h.csv`（不入库）。

## 下一轮（长线）
选一个未测过、官方历史 ≥ 2022 的 4h 默认书入场闸门 / 出场新族，先中英文同查（含 FOMC 周期 / 静默期已列入本条勿重测）。
