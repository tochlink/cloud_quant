# 长线新族：DefiLlama 协议手续费（用户实际付费）趋势体制 → 4h 默认书入场闸门（2026-11-29 ~22:45 PST，研究，不改默认；否决）

## 查重
- 中英文 grep：STRATEGY_FORMULAS 轮换日志 + docs/*.md（308 份）+ output/research_*.csv（1,623 个）。DefiLlama 此前只用过稳定币流通量、TVL、DEX 成交额 / 换手（均否决，"DefiLlama TVL / DEX 族不再重测"）；协议手续费（overview/fees）从未测过（btc_fee_share 是比特币矿工费占比，不同机制）。邻近风险：同属「链上需求趋势闸门」大类，已在结论中按此对待。
- 记忆工具（recallMemory）本轮不可用，仅靠仓库 grep 查重。
- 另评估并放弃：mempool.space 闪电网络容量（公开历史有 2018-03→2026-11 但合并后 781 个日历缺口，含 2026-01-09→05-27 连续 138 天空洞，post 期不可测，不回填）。

## 数据
- DefiLlama `api.llama.fi/overview/fees`（全协议日手续费）、`/overview/fees/Ethereum`、`/overview/fees/Solana`，日度 UTC，去掉未完成最后一天；存 `output/llamafees_daily.csv`（不入库）。全协议 3,171 天 2018-03-26→2026-11-29；Ethereum 有 2018 年少量缺日（不回填，滚动窗口缺 → 无信号）；Solana 2022-02-14→。当日数据 +2 天 00:00 UTC 才使用。局限：DefiLlama 随新协议收录回补历史，存在轻度后视偏差。
- 交易：官方 OKX d8（2023-02→）、Gate d8（2022-07→）、OKX d7 去 BNB（2022-04→）4h 默认书（50/150 等当前默认），真实费率 + 官方资金费，同脚本基线（scratch/deep/*.pkl，止于 2026-11-14）。分段：deep_unseen（→2024-10-21）/ tune_pre（→2026-03-05）/ post（→2026-11-14）。

## 公式（PRE_REGISTER.json sha256 16da9e4ee98a025a5c09598c94df74c994f033906f639100d3162facfc163cd9，PnL 前锁定）
- x = 7 日均 { ln 全协议手续费（FEEALL）/ ln 以太坊链手续费（FEEETH）/ ln Solana 链手续费（FEESOL）/ ln FeeETH − ln FeeAll（ETHSH，以太坊占比）}；cap = x < 其 n 日均线（n = 30 / 90 / 180）。long_off：cap 时不开多；short_off：非 cap 时不开空；both；contra_both 反向。已持仓同向不受影响。共 48 格 + 6 个安慰剂格（FEEALL n90 整体平移 +180 / −120 天）。通过规则：3 组 deep 全部更好 + 两所 post ≥6/9 月更好 + n30/90/180 同号 + 优于安慰剂。

## 结果（脚本 scratch/llamafees/run.py，CSV `output/research_defillama_fees_gate_4h.csv`）
基线（收益 %）：

| 组 | deep_unseen | tune_pre | post | post Sharpe |
|---|---|---|---|---|
| OKX d8 | +35.1 | +85.1 | +59.9 | 2.23 |
| Gate d8 | −3.6 | +84.3 | +60.3 | 2.25 |
| OKX d7 | +54.9 | +92.9 | +50.8 | 2.10 |

- 3 组 × 3 切片 = 9 个切片，真实格没有 9/9、7/9、8/9；最高 6/9（ETHSH_n180_both / ETHSH_n180_short_off / FEEALL_n30_both / FEEALL_n30_long_off / FEEALL_n180_both）。
- 几乎所有 long_off / both 变体 deep 更好（+15~+58 pp）但 tune_pre 掉 10~60 pp、post 掉 10~40 pp；FEEALL_n30_both post +12.8 / +11.2 / +12.5 pp、月份 6/4/5，但 tune_pre −40 ~ −46 pp，n90 邻居 post −28 pp，邻域不稳；FEEALL long_off 的 n90/n180 post 差值恰为 0（入场几乎不触发拦截，无信息）。short_off 的 tune_pre 抬升（ETHSH n180 +56~+78 pp）同样出现在已否决的「少开空」类里，且 deep 为负。
- 安慰剂：最高 3/9（FEEALL n90 short_off +180d、long_off −120d），真实格不优于安慰剂。

## 结论
**否决**：不改默认、不实现可选策略、不进纸面 / 观察名单。DefiLlama 协议手续费（全协议 / 以太坊 / Solana / 以太坊占比）长线闸门不再重测。

## 不要再通过这些方式重测
- 改 n、侧别（long_off / short_off / both / contra）、7 日平滑、或把 Ethereum / Solana 换成其他链或单个协议手续费；
- 用协议收入（revenue / holders revenue）代替手续费、或手续费 ÷ TVL / ÷ DEX 成交额；
- 闪电网络容量 / 节点数（历史缺口不可测）。

## 下一个想法
长线：需继续先中英文查重。仓库内 4h/1d 趋势族与链上 / 宏观闸门已高度饱和（本轮 ~12 类关键词均有先例）；建议转到「默认书自身交易结构」的未测切面，如逐币「同方向持仓聚类的退出同步（多币同一根 4h 同时触发离场时分批错峰平仓的冲击成本）」先查重，或回到与 kean 要求一致的纸面实盘数据验证已有弱观察而非继续堆新闸门。
