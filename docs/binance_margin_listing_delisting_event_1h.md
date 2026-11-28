# 短线族：币安官方 Margin（杠杆）代币下架 / 交易对移除 / 新增交易对公告 → 被点名币 Gate / OKX USDT 永续（1h，2026-11-28 ~03:15–03:45 PST；先验否决，非先验 m_add_short_H24 弱观察 → 纸面影子 #21）

- 族名：`binance_margin_listing_delisting_event_1h`；预注册 `scratch/bnbmargin1h/PRE_REGISTER.json`（任何 PnL 前锁定，48 格，sha256 `a23be40d826f11f5ac416c0e75edaa3ed0f5b69c865e985d572cd8fbf2d39116`；事件表 `events_parsed.csv` sha256 `dbb002aeb059db0d…`）。脚本 `scratch/bnbmargin1h/{fetch_ann,fetch_detail,body,parse,fetch_px,fetch_fund,run}.py`（不推送）。
- 结果 CSV（不入库）：`output/research_binance_margin_listing_delisting_event_1h.csv`（2,304 行：48 格 × Gate / OKX × 实费 / 压力费 / 晚 1h 入场 / ±168h（Gate 另 ±720h）时移安慰剂 × all / deep / test / post）。

## 查重
docs / output（1,419 个 research CSV）/ scratch / 记忆检索 margin will add / margin delist / isolated margin / cross margin / 杠杆上币 / 杠杆下架 / 逐仓 / 全仓：0 条（逐仓只出现在本系统杠杆风控里）。相近但不同：#15 现货下架（本族排除 30 天内已有现货下架公告的币）、#19 监控标签、#20 永续档位收紧（永续风控参数，不是现货杠杆借币资格）、上币 / Launchpool / HODLer、Upbit 警告。信号是**币安现货杠杆借币资格的增减**（能不能借币做空 / 加杠杆做多）。

## 数据（只用官方，不编造、不回补）
- 信号：币安官方 CMS 列表接口 catalog 48 / 49 / 161（7,281 篇），标题含 margin 且含 delist / removal / add / enable 的 290 篇逐篇取官方正文（cms/article/detail/query）。2022-01-01 起，排除 30 天内已有现货下架公告的币和 LUNA 崩盘窗口（2022-05-07..05-31，预注册）：
  - `m_delist` 代币级杠杆下架（借币 / 抵押资格整体取消）62 币次 / 23 篇（2022-09..2023-04 与 2026-02..10；2024-10..2026-03 几乎没有）；
  - `pair_rm` 只移除个别交易对（代币仍可在其他对上杠杆）377 币次 / 63 篇——机制安慰剂；
  - `m_add` 新增杠杆交易对（正文里所有「基础币/计价币」对的基础币）545 币次 / 132 篇（2022–2024 为主，2025–2026 共 19 币次）。
- 交易：同币 Gate 官方 1h USDT 永续（bulk 存档含已下架合约 + API）与 OKX 官方 1h（现存合约）；入场 = release+60s 后首根 1h 开盘，持 H 根后开盘离场；公告前 ≥24h 须已有 K 线；同币未到期不重开。taker 5.1 bps / 边，压力 15.1；资金费只计近 180 天官方可得部分。
- 推断：同一公告内各币等权为一笔，t 按公告数（聚类）。deep < 2024-10-21（深历史未见）、test → 2026-03-05、post 2026-03-05 →（月份 2026-03..11）。

## 公式（48 格）
event ∈ {m_delist, pair_rm, m_add} × side {short, long} × H ∈ {4, 12, 24, 48} × hedge {none, btc（反向 BTC 永续同额）}。
先验 `m_delist_short_H24_none`；回退 `m_delist_short_H48_none`。观察线（预注册）：Gate deep / post 实费为正、OKX n≥5 同号、post t ≥ 1.5 或活跃月一半以上为正、压力 post > 0、晚 1h 同号、胜过 ±168h 安慰剂、H 邻域同号。

## 结果（实费，每笔净 bps，括号 = 公告数）
| 格 | Gate deep | Gate test | Gate post (t, 正月) | OKX deep | OKX test | OKX post (t) |
|---|---|---|---|---|---|---|
| 先验 m_delist_short_H24_none | −151 (7) | — (0) | −60 (4, t −0.22) | +269 (1) | — | +606 (1) |
| 回退 m_delist_short_H48_none | +57 (7) | — (0) | +337 (4, t 2.54) | +19 (1) | — | +475 (1) |
| m_add_short_H12_none | +51 (104) | +235 (8) | +177 (7, t 1.13) | −15 (52) | +103 (6) | +213 (6, t 1.12) |
| **m_add_short_H24_none** | **+48 (104)** | **+284 (8)** | **+242 (7, t 2.24, 4 个月正 / 5 个活跃月)** | **+116 (52)** | **+74 (6)** | **+294 (6, t 2.05)** |
| m_add_short_H48_none | +139 (104) | +327 (8) | +486 (7, t 2.25) | +126 (52) | +145 (6) | +445 (6, t 1.80) |
| 镜像 m_add_long_H24_none | −68 | −304 | −262 (t −2.43) | −137 | −94 | −315 |
| 安慰剂 pair_rm_short_H24_none | −133 (15) | −124 (28) | +56 (17, t 0.83) | −155 | −234 | +102 (14) |
- 先验：Gate deep −151、post −60，失败；回退 H48 Gate post +337 但只有 4 篇、OKX 只 1 篇，test 段 0 篇，样本不足 → **m_delist 否决**。
- 48 格里两所 deep / test / post 实费全正的只有 4 格，全是 m_add_short（H24 / H48 × none / btc）；同一网格 +168h 平移后 **0 格**六段全正，−168h 只有 m_add_long / pair_rm_short（公告前一周这些币在涨）。
- m_add_short_H24_none：压力费 Gate post +222 / OKX +274，晚 1h 入场 Gate +42 / +132 / +271、OKX +67 / −47 / +281；安慰剂 +168h Gate −17 / −86 / −197、OKX +96 / −215 / −216，−168h 全负，±720h（Gate）−5 / −38 deep。H12 / H24 / H48 同号，H4 不稳。
- 不是已否决的长尾拉升回落：按公告前 7 天涨幅分组，edge 集中在**没有拉升**的币（Gate pre7<0 +216 bps、n 170；pre7 > 中位 +11 bps；OKX +275 vs +23）（事后诊断，不改格）。
- 弱点：deep t 只有 0.48（Gate）/ 0.80（OKX），deep 均值小；post 只有 7 篇 9 币次（NEAR、TRUMP、CHIP、XAUT、TON、XLM、RE、XPL、ENA），2025 年起新增节奏约每月 1 篇；非先验格。

## 结论
- 先验 m_delist_short_H24_none **否决**（deep / post 为负，test 段无事件）；回退样本不足。
- 非先验 **m_add_short_H24_none：弱观察**（不进默认）。每笔毛利约 2–3%、事件稀少、taker 压力费仍正，镜像为负、时移安慰剂不复现、pair_rm 机制安慰剂不复现。按 kean 要求加入纸面前向检验：**影子子账本 #21 `binance_margin_add_short_1h`**（`qtw/marginadd_shadow.py`，8788 以 `QTW_SHADOW_MARGINADD=1` 打开；轮询 catalog 48，标题匹配后取官方正文解析交易对基础币；每篇 0.2×权益在可交易币之间等权，OKX 优先否则 Gate（上线 ≥24h），持 24h，taker 5.1 bps，资金费不计；状态 `/api/shadow/marginadd`；测试 `tests/test_marginadd_shadow.py`，含与研究 parse.py 在 132 篇官方正文上的一致性检查）。默认书与其他纸面实例不变。
- 升级条件：前向 ≥10 篇且均值 > +100 bps 才考虑扩大。

## 勿重测（never-retest）
- 不要改 H / 侧 / BTC 对冲 / 入场延迟重测本族；不要在 m_delist / pair_rm / m_add 之间换定义，不要只取「全新可借币」或只取「新计价对」子集，不要把信号换成杠杆生效时间、借币暂停时间、自动结算时间、VIP Loan / Earn / Convert 上新、或其他交易所（OKX / Bybit / Gate）的杠杆上下架公告再测同一机制；结果只由影子 #21 前向检验决定。
