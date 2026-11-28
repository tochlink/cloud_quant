# 长线新族：美联储 G.17 工业生产与产能利用率（官方首发版本：工业生产同比 / 制造业生产同比 / 产能利用率 12 个月变化）→ 4h 默认书 #1 入场闸门（2026-11-28 ~15:20 PST，研究；否决，仅文档，不改默认、无纸面变更）

- 查重：`docs/STRATEGY_FORMULAS.md`、`docs/*.md`、`output/research_*.csv` 文件名、`scratch/ROTATION_LOCK.txt` 搜 industrial production / INDPRO / IPMAN / TCU / capacity utilization / G.17 / 工业生产 / 产能利用：没有闸门测试（只有零售 / 耐用品 / 新屋开工的 1h 发布日事件和 census_* 闸门，序列不同）。原定 (a) TARGET2：`euro_sovereign_spread_gate_4h.md` 记录为按 ECB 资产负债表族「勿换各国央行科目」规则跳过；(b) Runes / OP_RETURN：`btc_witness_bytes_burst_event_1h.md` 勿重测已覆盖；两者都是重复，改测本族。
- 数据（只用官方，不编造、不插值、不回补）：美联储理事会 G.17，经圣路易斯联储 ALFRED 实时 vintage 取 `INDPRO` / `IPMAN` / `TCU`（季调）2015-01 → 2026-11-17 共 153 个 vintage，142 个首发观测（数据月 2014-12 → 2026-10）。首发口径：只用首次公布新月份 M 的那份 vintage 自己的数据算 `yoy = v[M]/v[M−12]−1`、`TCU d12 = v[M]−v[M−12]`，不受修订污染。2025-10 因停摆未公布，不补。vintage 日 +1 天 00:00 UTC 起可用。
- 公式（PnL 前锁定 `scratch/g17ip4h/PRE_REGISTER.json`，sha256 `529ce783…`，120 格）：序列 ip_yoy / man_yoy / tcu_d12；flag = 1 表示**生产走弱**：trend（x < 最近 n 次发布均值，n 6 / 12）、chg（x − x[−n] < 0，n 3 / 12）、z（36 次发布 z < −k，k 0.5 / 1 / 1.5 / 2）；侧 long_off / short_off / both / contra_both / cap_short_off。只拦新开仓。**先验 ip_yoy_trend_n6_long_off，回退 tcu_d12_chg_n3_long_off**，安慰剂锚 = 先验。
- 回测：同脚本默认 #1（`scratch/g19cc4h/run.py` 结构），真实费 maker 2 / taker 5.1 bps，压力费 20 / 15.1 bps；OKX d8（2023-02 →）、Gate d8（2022-07 →）、OKX d7 不含 BNB；深未见 < 2024-10-21，调参窗 → 2026-03-05，post → 2026-11-14；未调参 new8（最近 4500 根，2024-12 起）。

## 结果（`output/research_fed_g17_industrial_production_gate_4h.csv` 444 行；`_new8.csv`）

| 格子 | 9 段 | OKX 深未见 / 调参 Sharpe | OKX post 收益 / Sharpe | Gate 深未见 / 调参 | Gate post | post 月胜 / 负（OKX、Gate） |
|---|---|---|---|---|---|---|
| 基线 默认 #1 | — | 0.71 / 1.47 | +59.90% / 2.23 | 0.09 / 1.46 | +60.32% / 2.25 | — |
| **先验 ip_yoy_trend_n6_long_off** | 3/9 | 1.32 / 0.72 | +40.94% / 1.79 | 0.60 / 0.68 | +41.32% / 1.80 | 0/4、1/3 |
| **回退 tcu_d12_chg_n3_long_off** | 3/9 | 1.18 / 0.41 | +49.18% / 2.17 | 0.59 / 0.38 | +49.41% / 2.18 | 1/3、1/3 |
| 最高（非先验）tcu_d12_chg_n12_cap_short_off | 7/9 | 0.46 / 1.84 | +66.33% / 2.48 | 0.07 / 1.82 | +66.72% / 2.49 | 2/3、3/4 |
| man_yoy_chg_n12_long_off | 7/9 | 0.65 / 1.59 | +62.02% / 2.36 | 0.15 / 1.55 | +62.63% / 2.38 | 1/2、1/2 |
| tcu_d12_trend_n12_contra_both | 6/9 | −0.48 / 1.55 | +78.15% / 2.93 | −0.55 / 1.59 | +78.79% / 2.94 | 6/3、6/3 |

- 先验与回退都输：产能利用率 / 工业生产同比在 2023–2025 年长期低于均值，拦多太多（调参窗 Sharpe 0.72 vs 1.47），只在深未见（本身很弱的基线 0.71 / 0.09）上偶然更高；两者 post 都低于基线 −10~−19 pp，月份 0/4、1/3 → 否决。
- 最高 7/9 tcu_d12_chg_n12_cap_short_off：post 月份 2/3、3/4（< 6/9）；Gate 深未见 0.07 vs 0.09 没赢；邻域 n2/4/6/9/18/24 的 post 在 +32.8% ~ +61.8%、n24 仅 +61.79% / 62.87%，深未见 OKX −0.99 ~ +12.7 Sharpe 全是调参窗胜、深未见平；+365d 平移安慰剂得 6/9（与真实 7/9 无法区分）；new8 post Sharpe OKX 0.61 vs 0.28、Gate 1.36 vs 1.00，但月份 3/2、3/2，平移安慰剂 post 也更高（0.38 / 1.10）→ 无时点信息，否决。
- tcu_d12_trend_n12_contra_both：post 两家 +18 pp、月份 6/3 两家，但深未见两家 Sharpe 为负（−0.48 / −0.55 vs 0.71 / 0.09），OKX d7 5/4 → 单段拟合，否决。
- 压力费同向：先验 OKX 深未见 1.19 vs 0.56 但调参 0.61 vs 1.35、post 1.68 vs 2.12。
- 结论：**否决**，不实现、不进观察名单、不改默认、无纸面变更、无代码改动。G.17 是月度慢变量、有 2025-10 缺口；闸门要么长期常开，要么只在 post 一段与价格趋势巧合。
- 勿重测（never retest via）：不要换 n / z 窗 / 阈值 / 侧 / 滞后；不要在工业生产总指数、制造业、产能利用率（总 / 制造业）、同比 / 3 个月 / 水平、首发 / 修订值之间换序列；不要改用 G.17 分行业（耐用品 / 非耐用品 / 采矿 / 公用事业）、ISM / 区域联储制造业调查（已测）、Fed Z.1、工业用电（EIA）等同类「美国工业活动」替身重测；不要把 G.17 发布日改成 1h 事件重测。
- 文件：`output/research_fed_g17_industrial_production_gate_4h.csv`、`_new8.csv`、`output/fed_g17_industrial_production_firstrelease.csv`（均不入库）；脚本 `scratch/g17ip4h/`（不推送）。
- 下一轮（短线）：以太坊官方 Beacon 链验证者进入 / 退出队列长度（beacon API 的 activation / exit queue）1h 冲击 → 8 币永续篮子 1h 事件；须先确认不被 `beacon_voluntary_exit_burst_event_1h` / `beacon_deposit_staking_demand_gate_4h` 勿重测覆盖，若判同机制就换题。
