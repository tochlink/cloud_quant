# 短线族：币安官方「单币交易赛 / 交易锦标赛」公告 → 被点名币 Gate / OKX USDT 永续（1h，2026-11-28 ~03:50–04:25 PST；先验否决，非先验 spot_long_H12_none 仅 post 成立 → 弱观察，不进纸面，只起前向记录器）

- 族名：`binance_trading_competition_event_1h`；预注册 `scratch/bnbcomp1h/PRE_REGISTER.json`（任何 PnL 前锁定，48 格，sha256 `c21b5d93bc0fb6f8856ef78e67f671baf8cb9b94f8191caab3d298ce048766e7`；事件表 `events_parsed.csv`）。脚本 `scratch/bnbcomp1h/{fetch_ann,parse,fetch_px,build_fund,run,summ,record}.py`（不推送）。
- 结果 CSV（不入库）：`output/research_binance_trading_competition_event_1h.csv`（2,336 行：48 格 × Gate / OKX × 实费 / 压力费 / 晚 1h 入场 / ±168h（Gate 另 ±720h）时移安慰剂 × all / deep / test / post，另先验 / 回退格的永续上线年龄诊断）。

## 查重
docs/STRATEGY_FORMULAS.md（含轮换日志）、docs/*.md、1,423 个 output/research_*.csv、/workspace/scratch 目录名、记忆检索 competition / tournament / trading challenge / 交易赛 / 竞赛 / Binance Alpha：0 条测试。相近但不同：#15 现货下架、上币 / 合约上线 / 上市后漂移、#19 监控标签、#20 档位收紧、#21 杠杆新增、Launchpool / HODLer（BNB 需求）、Upbit 警告 / 充提暂停、资金费间隔缩短。信号是**币安自己出钱给某个币做交易量激励**（奖池以该币或 USDC / BNB 代金券发放）。

## 数据（只用官方，不编造、不回补）
- 信号：币安官方 CMS 列表接口 catalog 93（Latest Activities，3,270 篇）+ 48 + 49（合计 10,104 篇），2021-01-01 起标题含 Trading Competition / Tournament / Challenge / Trade to Share 等，剔除结束 / 获奖 / 地区专享 / 首笔交易 / Earn / Points / 钱包 / 代币化股票等；标题解析被点名币（括号代码、「Trade A, B and C」列表、「X Trading Tournament」、「N X Token Vouchers」），排除 BNB / BTC / ETH / 稳定币 / 法币。得到 342 币次 / 291 篇：alpha（Binance Alpha 与 BNB Smart Chain 交易赛）125、spot 207、fut 10；2021 31 / 2022 4 / 2023 6 / 2024 5 / 2025 118 / 2026 178。无币名的「Spot Trading Tournament Season N」合集未纳入。
- 交易：同币 Gate 官方 1h USDT 永续（gatedata 批量存档含已下架合约 + API）与 OKX 官方 1h（现存合约，幸存者偏差）；入场 = release+60s 后首根 1h 开盘，持 H 根后开盘离场；公告前 ≥24h 须已有永续 K 线；同币未到期不重开；数据末端未走完的交易剔除。taker 5.1 bps / 边，压力 15.1；资金费：Gate 用官方批量 funding_applies 全历史 + API，OKX 只有官方近 3 个月。
- 可交易公告数（Gate / OKX）：deep（< 2024-10-21，未见）19 / 7，test（→ 2026-03-05）64 / 18，post 134 / 86。默认 8 币 / new8 都不在被点名币里，new8 检验不适用。

## 公式（48 格）
event ∈ {all, alpha, spot} × side {short, long} × H ∈ {4, 12, 24, 48} × hedge {none, btc（反向 BTC 永续同额）}；同一公告内各币等权为一笔，t 按公告数。先验 `all_short_H24_none`（奖励发放 / 刷量结束后抛压），回退 `spot_short_H48_none`。观察线与强观察线见 PRE_REGISTER.json。

## 结果（实费，每笔净 bps，括号 = 公告数）
| 格 | Gate deep | Gate test | Gate post (t, 正月/9) | OKX deep | OKX test | OKX post (t, 正月/9) |
|---|---|---|---|---|---|---|
| 先验 all_short_H24_none | +470 (19) | −136 (64) | −90 (133, t −1.00, 2) | +70 (7) | −271 (18) | −148 (85, t −1.14, 3) |
| 回退 spot_short_H48_none | +494 (13) | +49 (48) | −301 (85, t −1.83, 3) | +402 (5) | −689 (14) | −368 (52, t −1.84, 4) |
| 非先验 spot_long_H12_none | −541 (13) | +27 (48) | +285 (85, t 2.83, 7) | −320 (5) | +164 (14) | +290 (52, t 2.28, 8) |
| 非先验 spot_long_H24_none | −655 (13) | +82 (48) | +201 (85, t 2.11, 7) | −62 (5) | +404 (14) | +299 (52, t 2.48, 8) |
| all_long_H12_none | −401 (19) | +23 (64) | +198 (134, t 2.86, 8) | −262 (7) | +63 (18) | +205 (86, t 2.38, 8) |
| alpha_long_H12_none | — | +12 (16) | +49 (49, t 0.69) | — | −291 (4) | +75 (34, t 0.79) |
- 先验：未见 deep 为正，但 test / post 两所全负（压力费 post Gate −110 / OKX −168；晚 1h −86 / −163），**否决**；回退 post 两所 −301 / −368，**否决**。
- 2021 年的交易赛（老币、老格式）之后做空赚钱，2025–2026 年（新币 + Alpha / 现货奖池）方向反过来：公告后 12–24h 做多为正。spot_long_H12_none：压力费 post +265 / +270，晚 1h +291 / +313，post 中位 +68 / +86、胜率 62% / 63%，去掉最好 3 笔仍 +168 / +116，5% 截尾 +159 / +174；±168h / ±720h 平移 post 只有 −30…+134（真实 +285 / +290 更高）。但未见 deep 两所大负（−541 / −320，n 13 / 5），test Gate 只 +27（中位 −90）；alpha 子集 post 不显著。
- 诊断（非预注册结论）：先验格按永续上线年龄分，Gate post <30 天 −121（62）、≥30 天 −64（71），两组都负。

## 结论
- 先验 all_short_H24_none、回退 spot_short_H48_none：**否决**。
- 非先验 spot_long_H12_none：**弱观察（仅 post 段成立）**——是先验的镜像、未见 deep 大负、test 近 0，达不到「未见历史成立」的标准，不进默认、**不加纸面影子**。只起官方前向记录器（不下单）：`scratch/bnbcomp1h/record.py`，每 5 分钟轮询 catalog 93 / 48 / 49，新交易赛公告按同一解析记下被点名币，到期后用 Gate / OKX 官方 1h 开盘价记录 spot_long_H12_none 与先验 all_short_H24_none 的假想净 bps 到 `scratch/bnbcomp1h/live/binance_competition_live.csv`。升级条件：前向 ≥15 篇 spot 公告且 long_H12 均值 > +100 bps（两所同号）才考虑做影子子账本。
- 默认 / 纸面 / 代码不变。

## 勿重测（never-retest）
- 不要改 H / 侧 / BTC 对冲 / 入场延迟重测本族；不要在 all / alpha / spot / fut 之间换子集或按奖池金额、奖励币种（本币 / USDC / BNB 代金券）、永续上线年龄、公告前涨幅分组重选；不要把信号换成交易赛开始 / 结束时间、获奖公告、「Spot Trading Tournament Season N」合集正文、Binance Wallet / Alpha 积分活动、或 OKX / Bybit / Gate 等其他交易所的交易赛公告再测同一机制；结果只由前向记录器决定。
