# 长线：Snapshot.org 全站 DAO 治理参与度 4h 入场闸门（2026-11-29 ~03:55 PST，研究，否决）

- 想法：Snapshot 官方 hub（hub.snapshot.org/graphql，所有 space）的链下治理活跃度（当日结束的提案累计投票数、当日新建提案数）作为链上社区参与 / 注意力体制，闸门默认 #1 4h ma_trend 的新开仓（只拦新开仓与翻向，已持仓、止损、离场、仓位不变）。
- 查重：已测 `dao_governance_proposal_event_1h`（短线，仅以太坊主网 8 个 Compound/Uniswap/Aave/ENS 链上 Governor 合约的 1h 事件，明确不用 Snapshot）、github/npm/pypi 开发活跃度、Wikipedia 浏览量、ENS/Safe/Gitcoin；没有「Snapshot 全站投票 / 提案日序列」做 4h 闸门的记录。
- 数据：官方 Snapshot hub，411,478 个提案（created 2020-07-18 → 2026-11-29），按 UTC 日聚合：`votes = log1p(Σ 该日结束提案的最终投票数)`，`nprop = log1p(该日新建提案数)`；D+1 01:00 UTC 起可用，ffill 到 4h 开盘，NaN 时放行。OKX / Gate 官方永续 4h K 线与资金费，默认 #1 同脚本基线，真实费率（现货 taker 10 / 永续 5.1 bps；压力档本轮因无候选达标而跳过）。
- 公式：flag = trend_nN（x > 近 N 日均值，N = 30/90/180）/ chg_nN（x − x[N 日前] > 0，N = 7/30）/ z180gt1；侧别 long_off / short_off / both / contra_both / cap_short_off；2 序列 × 6 形式 × 5 侧 = 60 格，PRE_REGISTER sha256 c8f5d0a2…eb5a 于 03:33 PST 在任何 PnL 前锁定；先验 votes_trend_n90_cap_short_off，备选 nprop_z180gt1_long_off。
- 切片：深度未见（<2024-10-21）/ 调参段（→2026-03-05）/ 后段（→2026-11-23）× OKX d8 / Gate d8 / OKX d7_noBNB = 9 个 Sharpe 切片，对比同脚本基线。
- 结果（output/research_snapshot_dao_governance_gate_4h.csv，219 行）：
  - 最高仅 6/9（votes_chg_n7_cap_short_off、votes_trend_n30_cap_short_off、nprop_z180gt1_cap_short_off），且后段收益不占优：前两者后段收益比基线低 21.4 / 8.1 个百分点（三切片合计），后段月度更好 / 更差约 3/6、4/5、3/5、4/4；第三个与基线几乎相同（事件极少）。三者在 Gate 深度未见段均落后基线（−22.6% / −6.2% / −1.8% vs 基线 −4.3%）。
  - 先验 votes_trend_n90_cap_short_off：约 4/9，深度未见三切片 Sharpe 全部低于基线（OKX 0.66 vs 0.71，Gate 0.04 vs 0.08，d7 0.61 vs 0.75），后段 OKX +69.64% / 2.48 vs 基线 +72.98% / 2.49；备选 nprop_z180gt1_long_off 约 3/9，深度未见全落后（OKX +18.2% vs +35.1%）。
  - 时间平移安慰剂（±30/90/120/180/365 日）最高 2/9，与先验同量级。
  - 无达到「≥6/9 且后段收益不劣」门槛的格，邻域与压力档按预注册规则跳过。
- 结论：否决。不改默认、不新增纸盘策略 / 影子子账本（paper 8788/8789/8792 不变）。
- 不再重测：不得改 N / z / 侧别，不得换用 votes / nprop / 原始计数 / 单一热门 space（如 Uniswap、Aave）/ Tally / 链上 Governor 日聚合 / 投票人数。
