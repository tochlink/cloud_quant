# 短线候选：OKX 官方 BTC/ETH 期权大宗交易 / 期权成交量 1h 冲击 → 8 币永续篮子 —— 查重判重 + 官方历史可行性 + 实时记录器（2026-11-29 ~21:38–21:58 PST，研究，不回测、不改默认；NOTHING_NEW）

- 查重（中英文同时检索 `docs/STRATEGY_FORMULAS.md`、`docs/*.md`、1,619 个 `output/research_*.csv`、scratch 目录名、记忆：期权 大宗 / 期权成交量 / 认沽认购比 / options block trade / option volume / options flow / put call ratio / DVOL / implied vol / Deribit / gamma / GEX / max pain / risk reversal / OKX option / rubik option）：
  - 同一机制已否决：`docs/deribit_block_trade_shock_event_1h.md`（Deribit 官方期权大宗腿名义 / 净买 / 认购减认沽净买 1h z 冲击，432 格，2026-11-21 否决；勿重测条款包括换窗口 / 阈值 / 持有 / 方向 / 单币 / 期权↔期货大宗 / 名义↔笔数口径）；`output/research_deribit_options_flow_event_1h*.csv`（全部期权成交、认沽认购量、主动买认沽、OTM IV 偏度 1h 事件，2026-11-14 否决）；`docs/cboe_putcall_ratio_gate_4h.md`（PCR）；DVOL 1h 事件 / 4h 闸门、`vol_term_structure_inversion_event_1h`、Deribit / Gate / CME / IBIT 到期、期权 VRP、25d skew 4h 闸门均已否决。
  - OKX 期权「大宗 / 成交量 / PCR 冲击」与 Deribit 族只差交易所（换场所），机制相同 → **判重，不回测、不锁预注册、不看 PnL**。
- 官方历史可行性（实测，只用官方端点）：
  - `GET https://www.okx.com/api/v5/rfq/public-trades`（公开大宗成交，`endId` 倒序翻页）：**深历史可用**——892 页，89,118 笔大宗 / 135,003 条腿，2022-06-10 02:16 UTC → 2026-11-30 04:35 UTC；腿类型 OPTION 90,521、SWAP 19,278、FUTURES 18,075、SPOT 7,129；标的 BTC 76,122、ETH 54,401；39,219 个 UTC 小时中 18,939 个有 ≥1 笔大宗；2026-03-05 前 70,048 笔。注：此前（2026-11-15 Gate 期权到期节）只核对了 `public/option-trades`（约 100 笔）与 rubik，未发现该端点可深翻页。
  - `rubik/stat/option/open-interest-volume`、`open-interest-volume-ratio`（PCR）：每 ccy / 周期仅 72 个点（1D 自 2026-09-05）；`rubik/stat/option/taker-block-volume`：只返回最新一行；`public/option-trades`：最近约 100 笔；`public/opt-summary`：只有快照。均 <1 年，不能回测。
- 实时记录器（前向验证用，只存官方原始字段，不插值）：
  - 新 `scratch/okxoptblk1h/record.py`：先全量回补 rfq public-trades，再每 300 s 拉一次；每小时快照 rubik 三个期权统计端点（BTC / ETH × 8H / 1D，原始 JSON 行）。输出 `scratch/okxoptblk1h/okx_block_trades_official.csv`（每腿一行：blockTdId, cTime, strategy, groupId, inverse, leg_idx, instId, side, sz, px, tradeId, recv_unix）、`okx_rubik_option_stats_official.csv`。
  - 重启 `scratch/okxopt1h/record.py`（OKX / Gate 期权 IV 快照 + 期权逐笔，2026-11-20 16:44 UTC 起停摆，2026-11-29 21:42 PST 恢复；停摆期间不回补）。
- 结果表：`output/research_okx_options_block_trade_feasibility_1h.csv`（各端点首末时间、行数、是否 ≥1 年、是否用于回测，不入库）。
- 结论：**NOTHING_NEW（判重）**。不回测、不实现、不进观察、不改默认 / 纸面，无策略代码改动。
- 勿重测：不要以换交易所（OKX / Gate / Bybit / Binance 期权大宗 vs Deribit）、换 RFQ 大宗↔普通期权成交、换名义↔笔数↔腿数、换 PCR / 认购减认沽 / 主动买卖口径、换窗口 L / 阈值 k / 持有 H / 方向重测「期权大宗 / 期权成交流 1h 冲击 → 8 币永续篮子」机制。OKX RFQ 永续 / 交割 / 现货大宗腿（深历史已在记录器 CSV 中）若要测，须先证明与已否决的 Deribit 期货大宗腿、主动买卖失衡、大单 / 巨鲸成交（avg_trade_size_whale）机制不同。
- 下一轮（长线）：未测 4h / 1d 族，先中英文查重（候选：FDIC 官方 BankFind 倒闭银行 / 问题机构事件作为银行业压力体制，须先确认与已否决的 fed_backstop_lending / financial_stress_credit 机制不同且有足够事件）。
