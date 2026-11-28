## 短线 #13 改进（仓位 / 选币侧）：投降触发时的资金费拥挤度——正资金费减半 / 跳过、负资金费加仓、只做多资金费最低的币（1h 永续，2026-11-28 ~05:05 PST，研究，不改默认；否决）

- 查重：#13 / #14 已测持有期、单币 / 篮子止损、时移安慰剂、篮子权重（最跌 / 抗跌 / 波动平价）、收复目标离场、16 币池 / 双篮子确认、入场延迟 / 确认 / 分批、DVOL 回落离场、DVOL z 仓位、长线体制过滤、盈利回吐离场、maker 回踩入场、BTC 对冲、波动归一触发；docs 中「投降 × 资金费 / funding」0 条。从未按触发时资金费拥挤度调仓或选币。
- 想法：全市场急跌时若资金费已转负（空头拥挤），反弹 / 轧空应更强；资金费仍为正（多头未出清）则反弹弱。
- 公式：#13 触发不变（1h 收盘 i，默认 8 币 `b = mean ln(C_i/C_{i−24}) ≤ −10%` 且 ≥7/8 下跌，i+1 开盘吃单，持有 H，不重叠）。逐币资金费 `F24` = (close_i−24h, close_i] 内官方已结算资金费之和；`Flast` = close_i 前最近一次已结算费率；篮子值取均值（48h 无结算视为未知）。规则：skip_pos（篮子 F > th 不做；被跳过的事件仍占持有窗口）/ half_pos（F > th 半仓）/ boost_neg（F < 0 时 1.5×）/ coin_tilt4（只做多 F 最低 4 币，总名义 1×）/ coin_tiltrank（按 F 排名加权）。
- 预注册（`scratch/capfund1h/PRE_REGISTER.json`，sha256 `5a64ac3b…`，任何 PnL 前锁定 30 格）：{F24, Flast} × 规则 × th（F24 0 / 3 bps·日；Flast 0 / 1 bp）× H {24, 48}。先验 `F24_half_pos_th0_H24`，回退 `F24_coin_tilt4_H24`。记分：同脚本对基线，日 Sharpe 与每笔均值同时更好，7 片 = OKX d8 train(深未见 <2024-10-21) / test / post、Gate d8（2025-09-25→）、new8 未见 train / test / post（用默认 8 触发）。
- 数据：OKX 官方 1h 永续默认 8 币 + new8（2022-01-29 → 2026-11-27 19:00 UTC），Gate 官方 1h 永续默认 8 币（2025-09-24 →）；资金费 OKX 官方（早于 OKX 可得期用 Gate 同币官方），Gate 官方；new8 资金费到 2026-11-14。实费吃单 5.1 bps/边，压力 15.1 bps/边。可用事件 OKX d8 train 25 / test 18 / post 3，Gate 9。
- 结果（实费，每笔 bps / 日 Sharpe，先验 vs 基线 H24）：OKX d8 train +110 / 0.44 vs +167 / 0.60，test +164 / 1.45 vs +211 / 1.49，post 不变（3 次事件资金费均为负）；new8 train +154 / 0.64 vs +238 / 0.87，test +108 / 0.99 vs +137 / 1.03；Gate +181 / 1.07 vs +174 / 0.76。记分 1/7，压力费同向；随机减半安慰剂分位 0.17–0.57（只有 Gate 0.90）。
  - 回退 coin_tilt4_H24：3/7，test 更好（OKX +270 vs +211，new8 +185 vs +137，Gate +245 vs +174；安慰剂分位 0.95–0.98），但深未见 train 更差（OKX +127 vs +167，Sharpe 0.44 vs 0.60，分位 0.10）、post 略差。
  - 非先验 F24_boost_neg_H48 6/7：Sharpe 只差 0.00–0.07（本质是 1.5× 杠杆，post 3 次都触发加仓，Sharpe 不变），安慰剂分位 0.36–0.92，不算增量。
  - skip_pos：train 砍掉一半事件且 Sharpe 0.22 vs 0.60，全面否决。事件层面：资金费 ≤0 的触发均值 +253 bps（22 次）vs >0 +163（27 次），但集中在 2024 后，2022 熊市里负资金费触发反而有 −2594 / −1037 / −881 bps（LUNA、FTX）大亏。
- 结论：**否决**，不实现、不进观察名单、不改 #13、无代码改动。不再重测：换 F24 / Flast / 8h 均值 / 年化 / z 分数、换 th、换减半 / 跳过 / 加仓倍数、换选币个数（top-k）或排名权重、换 H、换 OKX / Gate 资金费来源，或把资金费拥挤度用于 #14。
- CSV（不入库）：`output/research_capitulation_funding_crowding_1h.csv`（grid / events / placebo / scorecard 四段）；脚本 `scratch/capfund1h/{prereg,run,score,placebo}.py`。下一轮（长线）：换新族。
