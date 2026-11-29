# 长线新族：Ethena 官方链上 sUSDe 汇率隐含收益（合成美元基差 / carry 收益）体制 → 默认 #1 4h 入场闸门（2026-11-29 ~02:30–02:55 PST；否决，仅文档，不改默认、不改纸面）

## 查重
- 检索 `docs/STRATEGY_FORMULAS.md` 全部轮换日志、`docs/*.md`（286 篇）、`output/research_*.csv`（1,583 个）文件名、`scratch/` 目录与记忆：`sUSDe / Ethena 收益 / staked USDe yield` 只有 2026-11-21 的「下一轮（长线）」指针（STRATEGY_FORMULAS 9059 行），从未测过。
- 不同于已否决：USDe **供给**铸 / 赎 1h 冲击（`usde_supply_shock_event_1h`，勿重测只覆盖供给冲击 / 其他合成美元的供给）、OKX / Gate 资金费水平 / 动量 / 广度闸门（交易所自身费率）、Sky SSR / DSR（治理设定的储蓄利率）、rETH 质押 APR、Pendle 隐含利率、OKX / USDT 借贷利率。sUSDe 汇率是 Ethena 把多所 delta 中性基差 + 质押收益扣除储备金后**实际分给质押者**的收益，官方链上可得。
- 顺带排除（本轮查重撞已测族）：FINRA 保证金债务（`research_finra_margin_debt_gate_4h.csv` 已测）、Bitfinex 借贷利率（okx_coin_lending 勿重测已禁）、纽约 / 首尔天气（NOAA 官方日值滞后约一周，情绪效应当天即失效，不做）、KOFIA 韩国投资者预托金（官方站点本机 TLS 失败，不回补）。

## 数据（全部官方，不编造、不插值、不回补）
- 以太坊主网 archive `eth_call`：sUSDe（StakedUSDeV2）`0x9D39A5DE30e57443BfF2A8307A4256c8797A3497` 的 `convertToAssets(1e18)`，每天取时间戳 ≥ 00:00 UTC 的第一个区块（区块时间都在 00:00:00–00:00:23 UTC），2023-11-17 → 2026-11-29 共 1,109 天、0 个日历缺口；首个收益日 2024-01-18。最新 2026-11-29 汇率 1.260677（同时 live `eth_call` 1.260751，一致）。官方序列 `output/ethena_susde_official_daily.csv`。
- 可用时刻：采样区块时间 + 1h，向前填充到 4h 开盘；序列 NaN 时闸门失败开放（= 基线）。
- 局限：sUSDe 2024-01 才开始分收益，深未见段（< 2024-10-21）里闸门真正生效的只有 2024-02/03 → 10-21（apr30 trend_n180 / z180 只到 2024-08 起），深未见证据很薄，已在预注册中写明。
- 交易：OKX / Gate 官方现货 + USDT 永续 4h 深历史（`scratch/cnmargin4h/deep`，至 2026-11-23；OKX d8 2023-02 起、Gate d8 2022-07 起、OKX d7_noBNB 2022-04 起）+ 官方资金费；未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI）官方 4h 4500 根。实费 现货 taker 10 / 永续 taker 5.1 bps（maker 2），压力 20 / 15.1 bps。

## 公式与预注册
- 序列：`apr7` = (r_D / r_{D−7})^(365/7) − 1，`apr30` = (r_D / r_{D−30})^(365/30) − 1（%）。全样本 apr30 中位数 5.4%，最高 36%；当前 apr7 4.92% / apr30 5.08%。
- 形式（日序列，flag=1 为真）：trend_nN：x > 最近 N 日均值（N = 30 / 90 / 180）；chg_nN：x − x[N 天前] > 0（N = 7 / 30）；z180gt1：180 日 z > 1。
- 侧：long_off（flag1 拦新开多）、short_off（flag0 拦新开空）、both、contra_both（flag0 拦多 / flag1 拦空）、cap_short_off（flag1 拦空）。只拦新开 / 反手，持仓、止损、离场、仓位不变。
- `scratch/susde4h/PRE_REGISTER.json`，sha256 `0c7979caa3772591a4b715f6f4f0b428f1b6697acbdd2a9e3aefde8c5ba14185`，2026-11-29 02:34:51 PST 在任何 PnL 前锁定，60 格；**先验** `apr30_trend_n90_cap_short_off`（基差收益高于 90 日均 = 杠杆需求扩张 = risk-on → 不新开空），**后备** `apr7_z180gt1_long_off`（7 日收益飙升 = 多头拥挤 → 不新开多）。

## 结果（收益 % / 日 Sharpe；同脚本基线 OKX d8 深 +35.14 / 0.71、tune +85.08 / 1.47、post +72.98 / 2.49；Gate d8 −4.32 / 0.08、+84.25 / 1.46、+73.40 / 2.51；OKX d7 +54.92 / 0.75、+92.93 / 1.56、+60.96 / 2.34）

| 格 | 书 | deep | tune | post | post 月 好/差 | 9 片胜 |
|---|---|---|---|---|---|---|
| 先验 apr30_trend_n90_cap_short_off | OKX d8 | +35.14 / 0.71 | +51.47 / 1.12 | **+4.25 / 0.37** | 3/5 | **0/9** |
| | Gate d8 | −4.32 / 0.08 | +46.91 / 1.06 | +4.63 / 0.39 | 3/5 | |
| | OKX d7 | +54.92 / 0.75 | +56.19 / 1.20 | −0.87 / 0.04 | 3/5 | |
| 后备 apr7_z180gt1_long_off | OKX d8 | +35.14 / 0.71 | +83.39 / 1.45 | +54.54 / 2.19 | 1/3 | **0/9** |
| | Gate d8 | −4.32 / 0.08 | +81.90 / 1.43 | +55.10 / 2.22 | 1/3 | |
| | OKX d7 | +54.92 / 0.75 | +91.21 / 1.54 | +44.64 / 1.93 | 1/3 | |
| 最佳非先验 apr30_trend_n180_short_off | OKX d8 | +50.88 / 0.93 | +62.72 / 1.47 | +82.26 / 2.85 | 5/3 | 7/9 |
| | Gate d8 | +6.80 / 0.24 | +55.47 / 1.38 | +82.91 / 2.87 | 5/3 | |
| | OKX d7 | +71.37 / 0.90 | +59.44 / 1.43 | +69.70 / 2.70 | 5/4 | |
| 最高胜片 apr30_trend_n180_both | OKX / Gate d8 | +50.88 / +6.80 | +59.90 / +52.28 | +58.89 / +59.36 | 5/4 · 5/4 | 8/9 |

- 网格 60 格：≥6/9 的 8 格全部是「收益低于均线 → 不新开空」（short_off / both）一类，与先验（拦空方向在 flag1）正好相反；先验所在的 cap_short_off 在 2026-03 后几乎拦掉全部空单，post 收益从 +73% 掉到 +4%。
- 最佳格 7/9 的胜片来自 deep（实际只有 2024-08 → 10-21 约 2.5 个月生效，等于「这段不开空」）和 post（+9.3 / +9.5 pp）；**tune 两所都大幅更差**（OKX +62.7 vs +85.1、Gate +55.5 vs +84.3）；post 逐月 5/3、5/3（< 6/9）。
- 邻域（short_off，n）：n20 9/9 但 post 只 +1 pp、月 3/4；n45 6/9 月 2/6；n90 6/9 月 1/6；n120 6/9 月 5/2、6/1；n150 6/9 月 6/3、7/2——post 改善只在长窗（120–180）成立，且这些长窗 tune 都输 25–40 pp；整体不稳。
- 安慰剂：先验平移（±30/90/180、−120、−119、+365 天）最高 6/9（+365d，post +8 pp，与真实最佳格相近）；最佳格平移（补充，事后标注，`_supp.csv`）最高 5/9，post 全部 ≤ 真实格——真实格不是纯噪声，但只体现在 post。
- 压力费（20 / 15.1 bps）：最佳格 post OKX +78.99 vs +68.62、Gate +80.20 vs +69.54，tune 依旧更差。
- 未调参 new8（`_new8.csv`）：最佳格 pre OKX −12.0% vs +21.0%、Gate −10.7% vs +18.8%（大幅更差），post +13.8 vs +11.6、+27.2 vs +25.7；先验 pre / post 两所都转负；后备 new8 两所 pre / post 都更好（OKX post +28.9 vs +11.6、Gate +45.9 vs +25.7，月 4/0），但在 d8 默认币 post 少 18 pp —— 方向不一致。

## 结论
**否决**，不改默认、不新增参数、不加纸面、无代码改动。先验（基差收益走高 → 不新开空）9 片全输且 post 崩到 +4%，后备（收益飙升 → 不新开多）d8 post −18 pp。唯一像样的非先验 apr30_trend_n180_short_off 是「反先验」方向，tune 两所 −22 / −29 pp、post 逐月 5/3、new8 pre 两所 −33 / −30 pp，深未见几乎没有有效样本 → 低于弱观察，不值得前向测。

## 勿重测（never retest by…）
不要换 N / 形式（trend / chg / z）/ 侧 / 可用滞后 / 采样时刻，不要在 apr7 / apr30 / apr1 / 其他窗口之间互换，不要改用 sUSDe totalAssets / 质押率 / RewardsReceived 事件金额、USDe 储备基金、Ethena 官网 API 收益、或其他合成美元 / 收益型稳定币（USDtb、Resolv stUSR、Elixir sdeUSD、Usual USD0++、Level slvlUSD、Falcon sUSDf 等）的汇率隐含收益来重测「合成美元基差收益体制 → 4h 入场闸门」。

## 文件
- CSV（不入库）：`output/research_ethena_susde_yield_gate_4h.csv`（252 行，主网格 + 先验平移安慰剂 + 邻域 + 压力费）、`_supp.csv`（最佳格平移安慰剂）、`_new8.csv`；官方序列 `output/ethena_susde_official_daily.csv`。
- 脚本：`scratch/susde4h/{fetch,build,mkpre,run,supp,new8}.py`，日志 `run.log / supp.log / new8.log`。

## 下一轮（短线）
建议：一个未测过、官方 1h 时点可得的事件族（先查重 docs / 侧文档 / output / 记忆）。候选方向：OKX 官方 BTC / ETH 交割合约（当周 / 次周 / 季度）对永续年化基差 1h 突变 → 8 币永续篮子（上轮已提，须先核对季度基差 4h 闸门、资金费结算窗口、标记价溢价共跳、跨所错位 1h 的勿重测条款与交割合约 1h K 线可得深度）。
