# 长线新族：欧元区主权利差（ECB 官方收益率曲线：全部欧元区中央政府债 − AAA 评级）碎片化压力 → 默认 #1 4h 入场闸门（2026-11-28 ~11:15–11:30 PST，研究；否决，仅文档，不改默认）

## 查重
- 检索 `docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、约 1,726 个 `output/research_*.csv` 文件名、`scratch/` 目录名：`sovereign spread / 主权利差 / BTP / G_N_A / G_N_C / AAA 收益率 / 碎片化 / fragmentation / CISS` 0 个完成研究（Bund 只在 JGB 节的查重句里顺带出现，没有对应研究）。
- 区别于已否决：ECB Eurosystem 周度资产负债表（流动性**数量**，ILM）、美国金融条件 / 金融压力 / 美国高收益**公司**信用利差（NFCI / STLFSI / HY OAS）、美债 10Y / 2s10s / Kim-Wright 期限溢价 / 美债已实现波动 / JGB 10Y / 盈亏平衡通胀（利率**水平或波动**，不是跨发行人主权信用利差）、EM 汇率压力、ifo / ZEW（调查）。
- 原定 TARGET2 余额**没跑**：ECB 资产负债表族的勿重测条款已禁止“换欧元区各国央行（NCB）科目”，TARGET2 债权 / 负债属 NCB 资产负债表科目，按查重规则跳过。

## 数据（只用官方，不插值、不回补）
- ECB Data Portal `YC` 数据集（Svensson 即期利率，TARGET 营业日）：`B.U2.EUR.4F.G_N_C.SV_C_YM.SR_10Y` / `SR_2Y`（全部欧元区中央政府债）与 `B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y` / `SR_2Y`（AAA 评级）。
- 2016-01-04 → 2026-11-26，2,784 个营业日；缺 8 个营业日（2018–2020 年 12-24 / 12-31、2021-12-14、2024-12-31，ECB 当日未发布），只做前值保持。最新 spr10 = 0.618 pp，spr2 = 0.177 pp。
- 可用时刻：D 日数值在下一 TARGET 营业日 12:00 UTC 才使用（ECB 约 12:00 CET 发布）。存 `output/ecb_euro_sovereign_spread_official_daily.csv`（不入库）。
- 交易：官方 OKX / Gate 4h 现货 + 永续深历史（到 2026-11-23 04:00 UTC；OKX 12,600 根，Gate 9,990 根），官方资金费，真实费率（永续 maker 0.02% / taker 0.051%），压力费 taker 15.1 bps。

## 公式（因果，闸门只拦新开 / 反手；已有持仓、止损、离场、仓位不变）
- spr10 = all_10y − aaa_10y，spr2 = all_2y − aaa_2y（百分点）。
- flag = 1（利差偏宽 / 走阔）：trend `s > SMA_n(s)`，n ∈ {20, 60, 120} 营业日；chg `s − s[−n] > 0`，n ∈ {20, 60}；z `(s − 均值250)/标准差250 > k`，k ∈ {1, 1.5, 2}。
- 侧：long_off（flag=1 不开多）/ short_off（flag=0 不开空）/ both / contra_both（flag=0 不开多、flag=1 不开空）/ cap_short_off（flag=1 不开空）。
- 2 序列 × 8 形式 × 5 侧 = **80 格**，看 PnL 前锁定（`scratch/eufrag4h/PRE_REGISTER.json`，sha256 `c2b26ae6…`）。经济先验：利差走阔 = 主权压力 = risk-off → 不开新多。先验 `spr10_trend_n60_long_off`，回退 `spr10_chg_n20_long_off`。

## 结果（Sharpe 胜同脚本基线计数，OKX d8 / Gate d8 / OKX d7 × deep_unseen（< 2024-10-21）/ tune_pre / post（2026-03-05 → 2026-11-23），满分 9）
- 同脚本基线：OKX d8 deep +35.14% / 0.71、tune +85.08% / 1.47、post +72.98% / 2.49；Gate d8 deep −4.32% / 0.08、tune +84.25% / 1.46、post +73.41% / 2.51。
- **先验 spr10_trend_n60_long_off：0/9**。post OKX +50.79% / 2.17、Gate +51.08% / 2.18（低约 22 pp），post 月份 1 胜 / 3 负；deep OKX +26.50 / Gate −13.86 也更差。压力费同向（post +47.90 / +48.23 vs +68.62 / +69.54）。
- **回退 spr10_chg_n20_long_off：3/9**（只赢 deep），post OKX +66.30 / Gate +67.39（更差），月份 1/3。
- 最好非先验 `spr10_trend_n20_cap_short_off` / `contra_both`：6/9，post OKX +80.31% / 2.74、Gate +80.49% / 2.75（+7 pp），但 **deep 未见三套全部更差**（Gate −16.74 / −31.60 vs −4.32），post 月份只有 5/4（达不到 ≥6/9）；邻域 n10 / n15 0/9、n25 4/9、n30 5/9、n40 3/9 → 不稳定；平移安慰剂（先验 −7 天、回退 −14 天）同样 6/9。
- new8（未调参，官方 4,500 根，2024-12-04 起）：先验 pre OKX +6.97 vs +18.28、Gate +6.01 vs +16.39（更差），post 略好（+13.55 vs +11.64；+28.33 vs +25.69）；最好非先验 n20 cap_short_off post OKX +28.75 vs +11.64、Gate +44.81 vs +25.69（月 7/2），但 pre 两所都更差 → 只是 2026 年利差走阔恰逢加密下跌的单段效应。
- 实现注记：模板 `is_econ` 用后缀匹配，`contra_both` 被当作 econ 侧多跑了一组安慰剂 / 压力费，不影响先验 / 回退判定。

## 结论
先验 0/9、回退 3/9，post 两所都更差；最好非先验只靠 tune + post，未见历史三套全输，月份 5/4，邻域塌、安慰剂同分 → **否决**。不进观察名单、不加代码、不改默认、不开纸面。

## 勿重测
不要通过改 n / z 窗口 / k / 方向 / 侧 / 滞后，换期限（2Y / 5Y / 10Y / 30Y、远期利率）、换 AAA 以外基准（德债 Bund、法债 OAT）或单一国家利差（BTP−Bund、西 / 葡 / 希腊−Bund），换 ECB CISS / SovCISS 压力指数、TARGET2 余额、ECB TPI / OMT / PEPP 再投资公告，或改成 1h「利差跳升」事件的方式重测欧元区主权碎片化族。

## 文件
- CSV（不入库）：`output/research_euro_sovereign_spread_gate_4h.csv`（414 行，含安慰剂 / 邻域 / 压力费）、`output/research_euro_sovereign_spread_gate_4h_new8.csv`、官方日序列 `output/ecb_euro_sovereign_spread_official_daily.csv`。
- 脚本（不入库）：`scratch/eufrag4h/{fetch.py, run.py, new8.py, plog.py}`、`PRE_REGISTER.json`、`run.log`、`new8.log`。
- 下一轮（短线）：CFTC 官方周五 COT（TFF）发布时点，CME 比特币期货杠杆基金净头寸周变化冲击 → 8 币永续篮子 1h 事件（先核对 cftc_cot_positioning / cftc_tff_crossasset 4h 闸门的勿重测范围）。
