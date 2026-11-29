# 长线新族：日本金融先物取引業協会（FFAJ）官方月度店头 FX 保证金统计（散户总成交额 / 散户日元净空头＝「渡边太太」日元 carry / 总建玉）体制 → 默认 #1 4h 入场闸门（2026-11-28 ~23:47–00:10 PST；否决，docs-only，不改默认、无代码 / 纸面改动）

本文件是 docs/STRATEGY_FORMULAS.md 轮换日志同名一节的独立副本（STRATEGY_FORMULAS.md 超过 GitHub 连接器写入上限，只在本地追加）。

## 查重
`docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、`output/research_*.csv`、`scratch/ROTATION_LOCK.txt` 检索 FFAJ / 金融先物 / 店頭 / 証拠金 / Watanabe / 渡边 / retail fx：**0 条**。不同于：
- `fx_jpy_cny_trend_gate_4h`（2026-11-14 否决，FRED DEXJPUS 汇率**价格**均线趋势；本族用的是散户**持仓与成交量**，不是汇率价格）；
- `jvcea_crypto_stats_gate_4h`（勿重测条款「日本**加密**行业月度统计类 4h 闸门视为全部覆盖」只覆盖加密资产统计，FFAJ 是外汇保证金）；
- 中国两融 / FINRA 融资 / JPX 卖空比率 / JPX 外资流向（都是股票），以及 MoF 居民对外证券投资（机构债券流）。
机制：日本散户外汇保证金（「渡边太太」）是全球最大的散户杠杆 carry 资金之一；净做空日元（借低息日元买高息货币）高于常态 = 低成本日元融资 / 全球风险偏好上升，carry 平仓（如 2024-08）= 全球去杠杆；散户 FX 成交 / 建玉 = 散户投机热度。

## 数据（全部官方，不编造、不插值、不回补）
- FFAJ 官方月度「店頭外国為替証拠金取引の状況」：`www.ffaj.or.jp/wp-content/uploads/2026/11/trading_vol_and_position.xls`（sheet `ALL(TOTAL)`：全通货对取引金額 / 売建 / 買建 / 建玉計，百万日元）与 `open_position_with_mc.xls`（sheet `Data`：日元列 売建 / 買建 / 買越額），2008-11 → 2026-10，216 个月、0 缺月；文件 sha256 存 `scratch/ffajfx4h/SOURCE_SHA256.txt`（trading_vol_and_position `0acdce58…`、open_position_with_mc `09028127…`）。
- 序列：`vol` = 全通货对月成交额；`carry` = −(日元买越额) = 散户日元净空头（百万日元，2026-10 为 3,065,641，即约 3.07 万亿日元净空日元）；`oi` = 全通货对总建玉。
- 可用时点：**月末 + 25 天 00:00 UTC**（FFAJ 实际约在月末后 10–16 天公布，例如 2026-10 数据 11-12 前后；保守加倍），ffill 到 4h 开盘。FFAJ 偶有「修正報告」改历史月（note 页列出），无 vintage 库，残余修订偏差在此注明。
- 官方月表 `output/ffaj_retail_fx_official_monthly.csv`（不入库）。
- 价格：官方 OKX / Gate 4h 现货 + USDT 永续深缓存与官方资金费；实费 perp maker 2 / taker 5.1 bps（现货 10），压力 perp 15.1 / spot 20 bps。同脚本基线 = 默认 #1（MA 50/150 4h）。

## 公式与预注册
flag = 1：`trend_n{6,12}` x > 最近 n 个月均值；`chg_n{3,12}` x − x(n 个月前) > 0；`z36gt1` 36 个月 z > 1。
侧：long_off（flag1 拦新开多）/ short_off（flag0 拦新开空）/ both / contra_both（flag0 拦多、flag1 拦空）/ cap_short_off（flag1 拦新开空）；只拦新开 / 反手，已有同向仓不动。
3 序列 × 5 形式 × 5 侧 = **75 格**，任何 PnL 前于 2026-11-28 23:47:53 PST 锁定 `scratch/ffajfx4h/PRE_REGISTER.json`，sha256 `32c533f797197ae9be71d41970c1ed61cd32312c2fa92271a96f13b46ef5c343`。
经济先验：carry 高于 12 月均值 = 风险偏好 → 允许多、拦新空；低于 = carry 平仓 → 拦新多。指定先验 `carry_trend_n12_contra_both`，回退 `carry_trend_n12_cap_short_off`。安慰剂 = 时间平移 ±30 / ±90 / +180 / −120 / +365 / −119 天。判定：9 片 Sharpe（深未见 <2024-10-21 / tune → 2026-03-05 / post → 2026-11-14 × OKX d8 2023-02→、Gate d8 2022-07→、OKX d7 无 BNB 2022-04→）+ 未调参 new8 + post 月份 ≥6/9 两所更好才改默认。

## 结果（收益 % / 夏普；基线 OKX d8 深 +35.14 / 0.71、tune +85.08 / 1.47、post +59.90 / 2.23；Gate d8 深 −3.63 / 0.09、tune +84.25 / 1.46、post +60.32 / 2.25；OKX d7 深 +54.92 / 0.75、tune +92.93 / 1.56、post +50.76 / 2.10）
- 75 格分布：0/9 17 格、3/9 28 格、6/9 8 格、7/9 1 格、8/9 1 格，**没有 9/9**。
- 指定先验 `carry_trend_n12_contra_both`：**0/9**。post OKX −11.55 / −1.02、Gate −11.29 / −1.00、d7 −10.77（月份 2/7、2/7、3/6）；深未见 OKX +10.50、Gate −15.29、d7 −4.27，全部更差 → **否决**。原因：2026-03 后散户日元净空头处于高位（post 段 flag=1 占 75%），而默认在 post 几乎全是空单 → 被拦掉。
- 回退 `carry_trend_n12_cap_short_off`：4/9，post +3.28 / +3.59 / −0.80（月份 2/7）→ **否决**。
- 先验族内最好 `carry_chg_n12_both`：6/9，post +64.49 / +65.04（月份 4/2），但 tune 三片全崩（OKX −6.74 vs +85.08、Gate −9.33 vs +84.25）；邻域 n1 / n2 / n6 / n9 只有 2–3/9；new8 pre 两所都更差（OKX −8.44 vs +18.94、Gate −8.73 vs +16.89）→ 否决。
- 非先验最好 `vol_trend_n12_cap_short_off`（散户 FX 成交额高于 12 月均值时不新开空）：8/9，但
  - OKX 深未见更差（+28.76 / 0.68 vs +35.14 / 0.71）；Gate 深 +4.96 / 0.21 vs −3.63 / 0.09；d7 深 +47.19 / 0.79 vs +54.92 / 0.75；
  - post 只是近平：OKX +60.71 / 2.29、Gate **+59.61** / 2.30（收益低于基线 +60.32）、d7 +54.29；**post 月份 3/5、3/5、4/5（更差的月份更多）**；
  - 未调参 new8：OKX post +6.88 vs +3.26（月份 2/6）、Gate post **+7.22 vs +16.36**（月份 1/7）；
  - 邻域（补充，事后标注）：n9 7/9、n18 9/9、n24 7/9、n36 6/9 但 post 边际都 ≈0 且月份都是 3/5 或 1/1；n3 3/9；换序列 oi 0/9、carry 4/9；
  - 时移安慰剂：+90 天 6/9 且 post 边际（OKX +68.45、Gate +69.58）比真实对齐更大 → 不是对齐信息。
- CSV（不入库）：`output/research_ffaj_retail_fx_margin_gate_4h.csv`（主表 75 格 + 先验安慰剂 + carry_chg_n12_both 邻域 + 压力费）、`_supp.csv`（vol_trend_n12_cap_short_off 邻域 + 8 个时移安慰剂）、`_new8.csv`（未调参 new8 两所实费 / 压力费）。

## 结论
**否决**，不实现、不进观察名单、不改默认、无代码 / 纸面改动。散户日元 carry 先验在 post 段方向完全相反（−11% vs +60%），全族没有 9/9 的预注册格，唯一 8/9 的散户成交额格 post 逐月输多赢少、Gate post 收益更低、new8 Gate 大幅更差、+90 天安慰剂更强。
截至最新已知月（2026-10，2026-11-25 起可用）：carry 3.07 万亿日元 > 12 月均值 1.65 万亿（flag 1）；vol 8,397 亿 < 12 月均值 9,739 亿（flag 0）。

## 勿重测（never retest by…）
不要通过改 n / z 窗 / 阈值 / 侧 / 滞后重测本族；不要在 FFAJ 全通货对成交额、总建玉、売建 / 買建、日元 / 美元 / 欧元 / 澳元 / 土耳其里拉 / 南非兰特等单一货币净头寸、多空比、顾客区分管理必要额（保证金存款）/ 入出金、交易对别（USDJPY 等）表之间换序列或合成；不要改用 FFAJ 季度 / 年度统计、CFTC 日元 IMM 持仓、个别 FX 公司（GMO / DMM / 外为どっとコム）公开的散户多空比、或日本交易所 くりっく365 数据重测；不要把同一数据改成 1h 发布日事件重测「日本散户 FX 保证金」族。

## 文件
`scratch/ffajfx4h/{build,run,supp,new8}.py`、`PRE_REGISTER.json(.sha256)`、`SOURCE_SHA256.txt`、`*.xls`、`run.log` / `supp.log` / `new8.log`（研究脚本与数据未推送）。

## 下一轮（长线）
美国财政部官方 TIC（Treasury International Capital）月度 S 表「外国对美国长期证券净购买」（treasury.gov 官方 CSV，约 6–7 周滞后）中**外国私人对美股净买入**作为 4h 默认书入场闸门（全球资本流入美国风险资产 = 美元风险偏好）。须先查重 `mof_resident_foreign_bond_flow_gate_4h`、`jpx_foreign_investor_flow_gate_4h`、`fed_custody_gate_4h`（禁换其他央行储备 / 外汇储备）勿重测范围，若判同机制就换题。
