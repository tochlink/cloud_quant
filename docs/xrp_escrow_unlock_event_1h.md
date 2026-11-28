# Ripple 每月 1B XRP 托管解锁 → #17 规则的样本外检验（短线 1h 事件，否决）

## 2026-11-28 ~06:05 PST，研究，不改默认 / 代码 / 纸面

- 想法：影子 #17 `token_unlock_short_1h`（解锁前 72h 做空该币永续 + 等额做多 BTC 对冲，T0 平仓）是 7 个新代币上挑出的非先验弱观察。`docs/token_unlock_event_1h.md` 明确允许「新的独立预注册，把同一规则扩到官方文档写明日期的新代币」。XRP 是最长、最干净的官方排期解锁：Ripple 2017-12-08 官方公告（ripple.com/insights/ripple-escrows-55-billion-xrp-for-supply-predictability）55 个 10 亿 XRP 托管合约，每月 1 日到期一个，重锁部分回到轮换，所以每月 1 日 00:00 UTC 都有 10 亿 XRP 可释放。
- 查重：docs/*.md、STRATEGY_FORMULAS、`output/research_*.csv`、scratch 中 Ripple / XRP escrow 0 条（STRATEGY_FORMULAS 的 escrow 命中只是 Arbitrum 桥托管 wei）。
- 预注册（看 PnL 前锁定，`scratch/xrpescrow1h/PRE_REGISTER.json` sha256 4548ab4c…，事件表 9a3f4a90…）：唯一先验 = #17 原规则 short a=−72 b=0 BTC 对冲；通过线 = OKX 与 Gate 的 deep / test / post 全为正、post t≥1、在 post 与全样本都胜过日历对照（ETH/BNB/ADA/DOGE 同一时点同一规则）、全样本胜过全部平移安慰剂（−15d/−7d/+7d/+15d）。通过则把 XRP 每月 1 日加入 #17 日历；60 格网格只作信息，不挑选。
- 数据（只用官方，不编造、不回补）：OKX v5 history-candles 1H 全历史（XRP 2019-12-31 → 2026-11-28 12:00 UTC，60,589 根；ETH/BNB/ADA/DOGE/BTC 同）+ 资金费（OKX 约 3 个月，更早用 Gate 同币官方资金费）；Gate download.gatedata.org 月度 1h + funding_applies，2026-11 用 v4 REST（XRP 59,754 根）。事件 2018-01 → 2026-11，有价格的 82–83 个（deep 57 / test 17 / post 8）。费用 taker 5.1 bps（压力 15.1）每边每腿 + 官方资金费。
- 结果（先验 short a=−72→T0，BTC 对冲，净 bps，taker）：

| | deep（n=57） | test（n=17） | post（n=8） | 全样本 |
|---|---|---|---|---|
| OKX XRP | −205.2 | −54.3 | +7.6（t 0.2） | −153.2（t −1.2） |
| Gate XRP | −205.1 | −52.7 | +7.0（t 0.1） | −152.8 |
| OKX 日历对照（4 币） | −121.6 | +126.8 | −57.4 | −54.9 |
| Gate 日历对照 | −72.3 | +127.9 | −56.3 | −26.4 |
| OKX 平移安慰剂全样本 | −15d −108 · −7d +1 · +7d −61 · +15d −136 | | | |

  - deep、test 两所都亏，post 接近 0（t 0.2），全样本 −153 bps，比 4 个平移安慰剂中 3 个还差 → 未通过。
  - 信息网格：XRP 60 格里 0 格在两所 × 四段都为正。
- 解读：XRP 每月释放是 7 年完全公开、机械化的小额供给（近 12 个月净出托管约 3 亿 XRP / 月，不到流通量 0.5%），且约 70% 当月重锁；#17 在 7 个新代币上看到的「解锁前对冲抛压」在这种被充分预期的小额释放上不存在。#17 只能算对「新上线、解锁占流通比大」的代币有效的窄假设，样本外推广失败，可信度下调。
- 结论：**否决**（XRP 不加入 #17 日历）。默认、代码、纸面不变；#17 继续在 8788 只做前向纸面验证（上线以来 0 笔，下一次 JTO 入场 2026-12-04 00:00 UTC）。
- 勿重测：不要通过改 a / b / 方向 / 对冲、换重锁后净释放量、用 EscrowFinish 实际上链时间或重锁时间代替 1 日 00:00、或换其他长期机械托管（如 Stellar / 交易所平台币销毁日程）来重测本族。
- 文件：`output/research_xrp_escrow_unlock_event_1h.csv`（13,440 行，不入库）；脚本 `scratch/xrpescrow1h/{fetch,run}.py`。
