# 长线新族：Fama-French 官方日度动量因子（MOM / UMD）趋势 / 波动体制 → 默认 #1 4h 入场闸门（2026-11-29 ~01:50–02:15 PST；否决，仅文档，不改默认、不改纸面）

## 查重
检索 docs/STRATEGY_FORMULAS.md 全部轮换日志、docs/*.md（283 个）、output/research_*.csv 文件名、scratch/ 目录名以及记忆：「Fama / French / UMD / 动量因子 / momentum crash」全部 0 条。已测的美股相关族（S&P 500 / 纳指均线趋势、BTC×纳指相关、股债相关、加密股相对强弱、VIX / SKEW / 认沽认购、Cboe 跨资产波动）看的是指数价格或隐含波动，不是**截面动量因子收益**（赢家减输家组合）。本族的经济假设：动量崩盘 / CTA 去杠杆跨资产同步（Daniel–Moskowitz 2016；Barroso–Santa-Clara 2015 波动管理动量），股票动量因子回撤或高波动时，加密趋势跟随也更容易失效。

## 数据（全部官方，不编造、不插值、不回补）
- Kenneth French Data Library 官方 `F-F_Momentum_Factor_daily_CSV.zip`（由 202609 CRSP 生成；HTTP Last-Modified 2026-10-27 15:18 GMT），日度 1926-11-03 → 2026-09-30，26,237 行；源文件 sha256 见 `scratch/ffmom4h/SOURCE_SHA256.txt`（csv `00b9291e…`）。官方合并序列 `output/ff_momentum_factor_official_daily.csv`。
- 可用时刻（保守）：M 月全部日度值在 **月末 + 50 天 00:00 UTC** 才可用（实测 2026-09 数据于 2026-10-27 发布 = 月末 + 27 天），向前填充到 4h 开盘；等价于每月一次更新的体制。
- 局限：French 随 CRSP 更新会小幅修订历史，只有当前 vintage（无首发版本），残余偏差已注明。
- 交易：OKX / Gate 官方现货 + USDT 永续 4h 深历史（`scratch/deep`；OKX d8 2023-02 起、Gate d8 2022-07 起、OKX d7_noBNB 2022-04 起，至 2026-11-14）+ 官方资金费；未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI）官方 4h 4500 根。实费 现货 taker 10 / 永续 taker 5.1 bps（maker 2），压力 20 / 15.1 bps。

## 公式与预注册
- 序列：`mom` = Σ ln(1 + MOM/100)（累计对数指数）；`momvol` = 最近 63 个交易日 MOM 日收益标准差 × √252。
- 形式（在交易日序列上算，flag=1 为真）：trend_nN：x > 最近 N 个观测均值（N = 63 / 126 / 252；momvol 用 126 / 252）；chg_nN：x − x[N 前] > 0（N = 21 / 126，仅 mom）；z756gt1：756 日 z > 1（仅 momvol）。
- 侧：long_off（flag1 拦新开多）、short_off（flag0 拦新开空）、both、contra_both（flag0 拦多 / flag1 拦空）、cap_short_off（flag1 拦空）、**idle0**（flag0 拦全部新开仓）、**idle1**（flag1 拦全部新开仓）。只拦新开 / 反手，持仓、止损、离场、仓位不变。
- `scratch/ffmom4h/PRE_REGISTER.json`，sha256 `627d6388478e721a8907271ae5ffea497c9877c8cc34f274297355440550b6b1`，2026-11-29 01:51:01 PST 在任何 PnL 前锁定，56 格；先验 `mom_trend_n126_idle0`（动量因子低于 6 个月均值 → 趋势跟随停手），后备 `momvol_trend_n252_idle1`（动量因子高波动 = 崩盘风险 → 停手）。

## 结果（收益 % / 日 Sharpe；同脚本基线 OKX d8 深 +35.14 / 0.71、tune +85.08 / 1.47、post +59.90 / 2.23；Gate d8 −3.63 / 0.09、+84.25 / 1.46、+60.32 / 2.25；OKX d7 +54.92 / 0.75、+92.93 / 1.56、+50.76 / 2.10）

| 格 | 书 | deep | tune | post | post 月 好/差 | 9 片胜 |
|---|---|---|---|---|---|---|
| 先验 mom_trend_n126_idle0 | OKX d8 | +5.75 / 0.25 | +58.38 / 1.15 | +30.51 / 1.48 | 0/4 | **0/9** |
| | Gate d8 | −18.55 / −0.24 | +56.15 / 1.12 | +30.98 / 1.50 | 0/4 | |
| | OKX d7 | +35.14 / 0.61 | +61.95 / 1.21 | +24.46 / 1.33 | 0/4 | |
| 后备 momvol_trend_n252_idle1 | OKX d8 | +52.68 / 0.99 | +39.25 / 1.17 | −3.08 / −0.63 | 1/7 | 3/9 |
| | Gate d8 | +43.88 / 0.75 | +44.00 / 1.25 | −3.10 / −0.63 | 2/6 | |
| | OKX d7 | +84.85 / 1.13 | +48.45 / 1.36 | −4.08 / −0.92 | 1/7 | |
| 最佳非先验 mom_chg_n21_contra_both | OKX d8 | +71.97 / 1.28 | +107.08 / 1.93 | +38.89 / 2.26 | 5/4 | **8/9** |
| | Gate d8 | +30.06 / 0.57 | +113.72 / 1.97 | +39.27 / 2.28 | 5/4 | |
| | OKX d7 | +86.66 / 1.17 | +105.47 / 1.95 | +30.61 / 2.09 | 5/4 | |

- 网格其余：只有 mom_trend_n63_contra_both 与 momvol_trend_n252_cap_short_off 到 6/9，二者 post 收益都低于基线（−19 / −50 pp）；所有 idle0 / idle1 格 ≤ 3/9。没有任何真实格满足「≥6/9 且两所 post 不差」，压力费按脚本规则跳过。
- 邻域（最佳格 chg n）：n10 5/9（tune 塌到 +0.5% / +1.3%）、n42 6/9、n63 6/9（Gate deep −19.3%）；换成 momvol 同形式 0–1/9。post 在整个邻域都比基线少约 20 pp。
- 安慰剂（先验 ±30/90/180、−120、−119、+365 天平移）：最高 6/9（+180d、−90d）——与真实先验 0/9 相比，真实序列反而更差。最佳格平移安慰剂（补充，事后标注，`_supp.csv`）：最高 5/9（−90d），其余 0–3/9，说明 8/9 不是纯噪声，但只体现在 2026-03 前。
- 未调参 new8（`_new8.csv`）：最佳格 pre OKX +26.02 / 0.77 vs +20.98 / 0.61、Gate +25.86 / 0.77 vs +18.75 / 0.58；post OKX +6.74 vs +3.26，Gate +6.14 vs **+16.36**（两所方向相反），月 5/4；先验 post OKX +0.09 vs +3.26、Gate +12.32 vs +16.36；后备两所 post 为负。

## 结论
**否决**，不改默认、不新增参数、不加纸面。先验（动量因子回撤 → 停手）9 片全输，经济假设被否；后备（动量因子高波动 → 停手）post 转负。唯一 8/9 的非先验 mom_chg_n21_contra_both（股票动量 21 日上升 → 不新开空、下降 → 不新开多）提升了 2026-03 前的 Sharpe，安慰剂也追不上，但 post 两所收益少约 21 pp、月度只有 5/4（未达 ≥6/9），new8 的 post 两所方向相反，邻域 tune / deep 不稳定 → 低于弱观察，不值得前向测（每月才更新一次，前向样本积累极慢）。

## 勿重测（never retest by…）
不要换 N / 形式（trend / chg / z）/ 侧 / 可用滞后，不要换成 HML / SMB / RMW / CMA / 市场因子 Mkt-RF、短期反转 ST_Rev、长期反转、行业动量、国际（发达 / 新兴）动量、月度因子文件或 AQR / 其他来源的动量 / 时序动量（TSMOM）因子来重测「股票因子收益体制 → 4h 入场闸门」。

## 文件
- CSV（不入库）：`output/research_ff_momentum_factor_gate_4h.csv`（210 行）、`_supp.csv`（最佳格平移安慰剂）、`_new8.csv`；官方序列 `output/ff_momentum_factor_official_daily.csv`。
- 脚本：`scratch/ffmom4h/{build,mkpre,run,supp,new8}.py`，日志 `run.log`。

## 下一轮（短线）
建议：OKX 官方 BTC / ETH 交割合约（当周 / 次周 / 季度）对永续的年化基差 1h 突变（z ≥ k）→ 8 币永续篮子顺势 / 逆势。季度基差只做过 4h 长线闸门（2026-11-10），资金费结算窗口、标记价溢价共跳、跨所错位 1h 已否决——跑之前须先核对这几条勿重测条款与官方交割合约 1h K 线的可得深度。
