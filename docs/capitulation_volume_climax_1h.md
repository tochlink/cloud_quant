## 短线 #13 改进（仓位 / 选币侧）：投降触发时的成交量高潮（volume climax）条件仓位 / 选币（1h 永续，2026-11-28 ~09:30 PST，研究，不改默认；否决）

- 查重：#13 / #14 已测持有期、止损、权重、目标离场、16 币池、入场时机、DVOL 离场 / 仓位、体制过滤、回吐离场、maker 回踩、BTC 对冲、波动归一触发、资金费拥挤度；docs 中「投降 × 触发时成交量」0 条（旧「放量确认」只在 4h 默认书入场闸门上测过）。
- 公式：#13 触发不变（1h 收盘 i，默认 8 币 b=mean ln(C_i/C_{i−24}) ≤ −10% 且 ≥7/8 下跌，i+1 开盘吃单，持有 H，不重叠）。V24 = 逐币近 24h 官方永续成交量和 ÷ 前 30 个整日同口径均值；Vlast = 触发那根成交量 ÷ 前 720 根中位数；篮子取均值。规则：skip_low / half_low / boost_high(1.5×) / tilt4_high / tilt4_low。
- 预注册：`scratch/capvol1h/PRE_REGISTER.json`，sha256 `5f52e459…`，34 格，任何 PnL 前锁定。先验 `V24_boost_high_th2_H24`，回退 `V24_tilt4_high_H24`。
- 数据：OKX 官方 1h 永续默认 8 币 + 未调参 new8（2022-01-29→2026-11-27 19:00 UTC）、Gate 官方默认 8 币（2025-09-25→）；实费吃单 5.1 bps / 边，压力 15.1 bps。事件 OKX train 25 / test 18 / post 3，Gate 9。
- 结果（日 Sharpe，先验 vs 基线 H24）：OKX train 0.54 vs 0.60、test 1.27 vs 1.49、post 0.99 vs 1.05；Gate 0.67 vs 0.76；new8 0.81/0.87、0.96/1.03、1.34/1.37。记分 0/7；回退 2/7。全表最好只有 4/7（V24_boost_high_th2_H48、V24_tilt4_low_H24、Vlast_tilt4_high_H24），两家 post 不同时更好，且压力费下也只 4/7。事件层面触发成交量与 24h 每笔收益的 Spearman：OKX 0.04 / −0.05，new8 0.07 / −0.05（≈0），Gate −0.68 / −0.55（仅 9 笔）。skip_low 全面砍掉好事件，Sharpe 大降。
- 结论：**否决**，不实现、不进观察名单、不改 #13 / #14、无代码改动、纸面不动。不再重测：换 V24 / Vlast 定义、窗口（30 天 / 720 根）、阈值、倍数、top-k、H，或把成交量高潮用于 #14。
- CSV（不入库）：`output/research_capitulation_volume_climax_1h.csv`（grid / events / scorecard）；脚本 `scratch/capvol1h/{prereg,run2,score}.py`。
