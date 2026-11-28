# 长线新族：以太坊官方代币化黄金（PAXG + XAUT）链上总供给 → 4h 默认书 #1 入场闸门（2026-11-28 ~04:16 PST，研究，不改默认；否决）

## 查重
- `rg PAXG / XAUT supply / 代币化黄金 / tokenized gold / 铸造`（docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv、scratch/ROTATION_LOCK.txt）：只有 `xaut_gold_shock_event_1h`（XAUT **价格** 1h 冲击）与 GLD 实物黄金 ETF 持仓 4h 闸门（勿重测只覆盖其他黄金 ETF / WGC）、代币化美债 1h 申赎（勿重测只覆盖美债基金）。本族看的是**加密原生资金在链上铸造 / 赎回黄金代币的数量（盎司）**，从未测过。

## 数据（官方，不编造、不回补）
- 以太坊主网 `eth_call totalSupply()`，每个 UTC 日终区块（复用官方日终区块表），PAXG `0x45804880De22913dAFE09f4980848ECE6EcbAf78`（18 位，1 枚 = 1 金衡盎司）、XAUT `0x68749665FF8D2d112Fa859AA293F07A622782F38`（6 位）。2021-04-05 → 2026-11-27 共 2,063 天，0 日历缺口；XAUT 前 209 天合约不存在（NaN），且 2021-11 → 2025 初 XAUT 总供给恒为 246,524.33 oz（Tether 在国库地址内调度，总供给不动），故 XAUT 单列在深度段不触发；tg 在 2022–2024 实际≈PAXG。最新：PAXG 442,870 oz、XAUT 827,418 oz。
- D 日数据 D+1 01:00 UTC 起用，前向填充 ≤3 天。官方日表 `output/tokenized_gold_supply_official_daily.csv`（不入库）。

## 公式（看 PnL 前锁定 PRE_REGISTER.json，sha256 fe821281…8354，60 格）
- 序列 tg = ln(PAXG+XAUT oz)、paxg、xaut；flag=1（链上黄金累积 = 加密资金避险）：chg_n7 / chg_n30（n 日对数变化 > 0）、trend_n30 / trend_n90（> SMA_n）、z180gt1（30 日对数变化在 180 日窗 z > 1）。
- 侧：cap_long_off（flag=1 拦新多）、calm_short_off（flag=0 拦新空）、both、contra_both（反向）。只拦新开仓，已有仓 / 止损 / 离场不变。先验 `tg_chg_n30_cap_long_off`，回退 `tg_z180gt1_both`。
- 评估：OKX d8（2023-02 起）/ Gate d8（2022-07 起）/ OKX d7 无 BNB（2022-04 起）× deep（→2024-10-21 未见）/ tune（→2026-03-05）/ post（→2026-11-23）= 9 个 Sharpe 切片，同脚本基线，真实费率 + 压力费；new8 未调参币；平移 / 打乱安慰剂；邻域。

## 结果（真实官方 OKX / Gate 永续 4h）
- 基线：OKX d8 deep +35.14% / 0.71、tune +85.08 / 1.47、post +72.98 / 2.49；Gate d8 −4.32 / 0.08、+84.25 / 1.46、+73.41 / 2.51。
- **先验 tg_chg_n30_cap_long_off：3/9**。只赢 post（OKX +74.72 / 2.54，Gate +75.51 / 2.56，月份 1 好 / 2 差）；deep 三组全输（OKX +29.6 / 0.66，Gate −9.49 / −0.02，d7 +34.6 vs +54.9），tune 崩塌（OKX +19.6 vs +85.1：2025 金价牛市 PAXG 持续铸造，flag 占比 0.99，几乎拦掉全部新多）。new8 未调参 pre / post 两所都更好（OKX post +15.8 vs +11.6，Gate +30.3 vs +25.7，月份 3/0），但与 d8 tune 崩塌矛盾。
- **回退 tg_z180gt1_both：3/9**，post −23 点（OKX +49.8，Gate +50.0），tune 崩塌；new8 pre 转负。
- 全格最好 5/9（非先验 tg/paxg_trend_n90_calm_short_off）：post 落后 26 点（+46.8 / +46.9），月份 3/4；邻域 n14/20/45 3/9、n120 6/9、n180 3/9 → 锯齿。
- 安慰剂：先验 −30 天平移 5/9 > 真实 3/9；+30d / ±60 / ±180 / ±365 / 打乱 3/9 左右，与真实不可区分。
- 无格满足 ≥6/9 且两所 post 不差，未跑压力费主网格；new8 压力费同向。

## 结论
**否决**。默认 / 纸面 / 代码不变，仅文档。链上黄金铸造是金价行情的跟随量（2025 金牛期持续 = 拦多 = 错过加密主升），不是加密避险的领先信号。

## 勿重测
不要通过改 n / z 窗 / 阈值 / 侧、在 PAXG / XAUT / 合计 / 美元市值（×金价）/ 铸造或赎回笔数 / 唯一地址 / 交易所钱包余额之间互换、扣除 Tether / Paxos 国库余额改用流通量、换其他链（Tron / Solana XAUT0、BNB 链 PAXG）、换其他代币化商品（白银 / KAU / DGX / CACHE），或改成 1h 铸造突发事件来重测「链上代币化黄金需求」同一机制。

## 文件
- CSV：`output/research_tokenized_gold_supply_gate_4h.csv`（主网格 + 安慰剂 + 邻域，240 行）、`output/research_tokenized_gold_supply_gate_4h_new8.csv`；官方日表 `output/tokenized_gold_supply_official_daily.csv`（均不入库）。
- 脚本 `scratch/tgold4h/{fetch,run,new8}.py`、`PRE_REGISTER.json(.sha256)`（不推送）。
