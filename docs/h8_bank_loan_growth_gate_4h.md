# 长线新族：美联储 H.8 每周商业银行贷款增速（信贷脉冲）体制 → 默认 #1 4h 入场闸门（2026-11-28 ~22:00 PST，研究，不改默认；否决）

## 查重
文档 / `output/research_*.csv`（1,549 个）/ 记忆已测：H.8 **存款**（mmf_h8_cash_gate_4h）、SLOOS 信贷标准、G.19 消费信贷、央行资产负债表、NFCI / STLFSI / HY 利差、M2、联储净流动性等；**没有** H.8 商业银行「贷款与租赁 / 工商业贷款」增速或其加速度。

## 数据（全部官方，不补值）
- FRED（美联储 H.8 转载）`TOTLL`（贷款与租赁总额，周，季调）、`TOTCI`（工商业贷款，周）；2018-01-03 → 2026-11-18，464 周，周间隔全为 7 天，0 缺口。当前 vintage（有修订偏差；已按 观测日（周三）+9 天才可用，发布在周五 +2 天，再留 7 天余量）。
- 特征：13 / 26 周增速 `g_n = L_t / L_{t−n} − 1`（ll13 / ll26 / ci13 / ci26）。文件 `output/h8_bank_loans_official_weekly.csv`（不入库）。
- 价格：官方 OKX / Gate 4h 现货 + USDT 永续，深历史书（至 2026-11-13 20:00 UTC），官方资金费，实费（永续 taker 5.1 / 现货 10 bps；压力 20 / 15.1）。

## 公式
cap_t = 1 当 `g` 的 trend：`g > mean(g, m 周)`（m = 26 / 52）；med104：`g > median(g, 104 周)`；z104：`z(g, 104 周) > 1`。只拦新开 / 反手（已有同向持仓不动）。侧：long_off / short_off / both / contra_both / cap_short_off（cap 时不开空）。

## 预注册
80 格（4 序列 × {trend26, trend52, med104, z104gt1} × 5 侧），PnL 前锁定 `scratch/bankloan4h/PRE_REGISTER.json` sha256 `056c6c4709b2cc5a766e00a1e7cd9b881c5f4bcbff55840df2943e110150af95`。先验（信贷加速 = 风险偏好 → 不空）`ll13_trend_n52_cap_short_off`；回退 `ci13_trend_n52_cap_short_off`。判定：9 片 Sharpe（深未见 / tune / post × OKX d8 / Gate d8 / OKX d7）≥7/9 且 post 月份 ≥6/9。

## 结果（收益 % / 夏普；基线 OKX d8 深 +35.14 / 0.71，tune +85.08 / 1.47，post +59.90 / 2.23；Gate d8 深 −3.63，post +60.32 / 2.25）
- 先验 ll13_trend_n52_cap_short_off：OKX d8 深 +25.27、post **+6.44** / 0.56，月份 3 / 6；Gate post +6.68，月份 3 / 6；**1/9**。回退 ci13…cap_short_off：post +8.78 / +9.02，月份 4 / 5，1/9。
- 最好 7/9 `ci13_z104gt1_both`（非先验）：OKX d8 deep +10.63（vs +35.14，更差）/ tune +101 / post +68.36（月份 3 / 3 平）；Gate post +68.90，月份 3 / 3；OKX d7 月份 2 / 4。post 的提升来自「post 里几乎只在少数周触发后拦空」的少量事件，月份没有稳定领先。邻域 z 0.5 / 0.75 / 1.25 / 1.5 post +63 / +70 / +58 / +36（月份 3–4 / 2–4），1.5 掉到 4/4 且 0 胜。
- 次好 6/9 `ll13_trend_n26_short_off`：OKX 深 +3.79 vs +35.14、Gate 深 −16.66 vs −3.63（深未见两所更差），post 月份 5/2 但仅靠 post 少量差异。
- 安慰剂（先验平移 ±30 / 90 / 180 / −120 / 365 / −119 天）：平移 −90 天 post +66.8 / +68.1，−119 天 +62.0，均远好于真实先验 +6.4 → 没有时间特异性。
- 压力费（20 / 15.1 bps）结论一致；未做 new8（无候选达 watch 门槛）。
- 80 格里没有任何一格同时满足 ≥7/9、月份 ≥6/9、深未见两所不输。

## 结论
**否决**。不改默认、不新增参数、无代码改动、不进观察、不加模拟盘。
**勿重测**：换增速窗口（13 / 26 以外）、MA / z 窗口、方向、改用 BUSLOANS / 消费 / 地产贷款分项、周增速 vs 月增速、换 TOTLL ↔ TOTCI、H.8 证券 / 资产总额、改成事件（周增速冲击）或改 lag。
CSV：`output/research_h8_bank_loan_growth_gate_4h.csv`（不入库）；脚本 `scratch/bankloan4h/{build,run}.py`。
