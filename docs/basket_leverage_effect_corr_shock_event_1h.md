# 短线新族：8 币篮子「杠杆效应」相关（收益 → 未来波动）1h 冲击 → 8 币永续篮子（2026-11-29 ~06:25–06:40 PST，研究，不改默认；否决）

- **查重更正（重复测试，事后发现）**：选题时只用英文关键词（leverage effect / spot-vol / return-vol）检索，漏掉了中文「杠杆效应 / 波动反馈」。实际上 2026-11-28 ~08:40 PST 已测过同一「收益 → 后续波动」不对称机制：`docs/volatility_feedback_gate_4h.md`（逐币 corr(前一天收益, 随后一天绝对收益) → 默认 #1 4h 闸门，非先验 lf_coin_W90_q0.2_align 弱观察，纸面 8804 paper-volfb）。该文档的勿重测条款明确禁止「换 1h / 1d 周期、换 scope（单币 ↔ 篮子）、把 |r| 换成 r² 等」重测同一机制。因此本轮属于**勿重测范围内的重复测试**，不算新族；结果只作记录，不影响 8804 前向观察，也不据此改任何东西。下列「与已测族的区别」只对 skew / 自相关 / 波动期限 / Hawkes 成立：
  - `basket_realized_skew_shock_event_1h`（同期三阶矩 / 上下半方差）——本族是滞后交叉矩 corr(r_{t−1}, |r_t|)；
  - `autocorr_regime_shock_event_1h`（收益自相关给 1h 冲击选向）——本族是收益对绝对收益 / 已实现方差的相关；
  - `vol_term_structure_inversion`、`hawkes_jump_intensity`、`tail_thickening_kurtosis`——只看波动 / 跳跃强度。
- 预注册（任何 PnL 前锁定）：`scratch/levfx1h/PRE_REGISTER.json`，2026-11-29 06:25:30 PST，sha256 `38b13c4e…61972`，64 格。
- 公式：
  - `r_t` = 8 币（同交易所 / 同币池）已收盘 1h 对数收益横截面均值（≥6 币有值）。
  - `lev1_W` = 最近 W 对 (r_{j−1}, |r_j|) 的 Pearson 相关（<0 = 经典杠杆效应：下跌后波动放大；>0 = 反向 / FOMO：上涨后波动放大）。
  - `lev6_W` = 最近 W 对 (r_{j−6}, ln Σ_{i=j−5..j} r_i²) 的相关（收益对其后 6h 已实现方差；只用已收盘数据）。
  - `z = (x_t − mean_{t−720..t−1}) / std`（最少 360）；**只在穿越时触发**：high `z_t ≥ k 且 z_{t−1} < k`，low `z_t ≤ −k 且 z_{t−1} > −k`。
  - contra = −sign(z)，follow = +sign(z)；第 t 根收盘触发，下一根 1h 开盘吃单入场，持有 H 小时后开盘离场，不重叠，8 币等权，持仓期间按官方资金费逐次结算。
  - 网格：{lev1, lev6} × W {72, 168} × k {2, 3} × {high, low} × {contra, follow} × H {24, 48}。
  - 唯一先验 `lev1_W168_k2_high_contra_H48`（7 天反向杠杆效应骤升 = 上涨推高波动的 FOMO → 做空 48h）；回退 `lev1_W168_k2_low_contra_H48`（经典杠杆效应骤强 = 抛售推高波动的恐慌 → 做多 48h）。
- 数据（仅官方）：OKX USDT 永续 1h d8（2022-01-29 → 2026-11-29 13:00 UTC；本轮用官方 v5 公共接口把 2026-11-27 19:00 之后补齐）、未调参 OKX new8（LINK LTC DOT TRX BCH ATOM NEAR UNI，相关用 new8 自己的篮子）、Gate USDT 永续 1h d8（2025-09-24 →）；OKX 官方深历史资金费、Gate 官方资金费（补到 2026-11-29 08:00 UTC）。无现货替代、无合成、无补值。
- 验证：OKX d8 train（2022-02-15 → 2024-10-21，深未见）/ test（→ 2026-03-05）/ post（→ 末），new8 三段，Gate post 与 gate_window（2025-09-28 →），共 8 槽；真实吃单 5.1 bps/边，压力 15.1；同脚本基线（每 H 小时无条件做多 / 做空篮子）；全格 ±720h 平移；先验 / 回退 / 最佳追加 ±168 / ±336 / ±2160h 平移、200 次随机时点安慰剂、邻域（k±0.5、z 窗 336 / 1440、W 120 / 240、H 18 / 36）。
- 结果（`output/research_basket_leverage_effect_corr_shock_event_1h.csv` 4,012 行），每笔净收益 bps（真实费）：

| 格 | OKX 深未见 | OKX test | OKX post | Gate post | new8 train/test/post | 8 槽为正 |
|---|---|---|---|---|---|---|
| 先验 lev1 W168 k2 high contra H48 | −105.8 (n40, t−1.59) | +30.1 | −103.4 (n10) | −54.3 | −153.3 / +183.8 / −241.8 | 2/8 |
| 回退 lev1 W168 k2 low contra H48 | +6.7 (n38) | −208.1 (t−1.92) | +210.3 (n6, t0.85) | +50.6 | +46.7 / +110.3 / −87.8 | 5/8 |
| 最佳 lev6 W168 k3 high follow H48 | +25.1 (n14) | +262.3 (n8) | +449.2 (**n2**) | +453.5 (**n2**) | +36.5 / +110.0 / +1297.6 (n1) | 8/8，不可用 |

  - 64 格 8 槽为正分布：0:3、1:5、2:10、3:11、4:12、5:9、6:11、7:1、8:2；**可用 8/8（train/test n≥5、post/Gate n≥3）0 格**。两个 8/8 都是 lev6_W168_k3_high_follow（H24 / H48），post 只有 2 笔、Gate 2–3 笔，+720h 平移 post +587.6（t5.7）**高于真实**，邻域 k3.5 / W1440 / N120 / N240 post 只剩 1 笔、W336 test −120.7。
  - 先验：深未见、post、new8 post、Gate 全负，随机时点分位 OKX post 0.14，邻域 8 个变体 post 全负 → 否决。
  - 回退：OKX test −208.1（t−1.92）、gate_window −147.7 / Gate −160.9，new8 post −87.8（t−2.06），邻域 W1440 post −218.5 → 否决。
  - 同脚本基线（H48）：无条件做多 post OKX −29.1 / Gate −28.8；做空 +8.7 / +8.4。
- 结论：**否决（且为重复测试）**，不实现、不进观察名单、不加模拟盘、不改默认，无代码改动。篮子收益对未来波动的耦合方向（杠杆效应 / 反向杠杆效应）骤变对未来 24–48h 篮子方向没有稳定信息；仅有的高分格是 2–3 笔样本、被平移安慰剂超过。
- 勿重测：本机制已由 `docs/volatility_feedback_gate_4h.md` 覆盖，1h 篮子事件版本也已否决。不要以同一机制换 W / k / z 窗 / H / 方向 / 高低侧 / 穿越或持续触发再测；不要换相关定义（滞后阶数、|r| / r² / 已实现方差 / Parkinson 波动、Spearman / Kendall、回归斜率代替相关）、换单币或 BTC / ETH 单币、换 15m / 4h 周期、换币池（new8 / 16 币）或改成 4h 默认书闸门再测。
- 文件：`scratch/levfx1h/{prereg,refresh,run,analyze}.py`、`PRE_REGISTER.json(.sha256)`、`score.csv`、`analyze.log`（研究脚本未推送）。
- 下一轮（长线）：选一个未测过、官方历史足够的 4h 默认书闸门族，先查重。
