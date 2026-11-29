# 短线新族：Hawkes 自激跳跃强度条件化的逐币 1h 跳跃事件（孤立跳 vs 聚集跳，顺势 / 逆势）

2026-11-28 ~19:40–19:55 PST，研究，不改默认；**否决**（仅文档，无代码 / 纸面变更）。

## 查重
`docs/*.md`、`docs/STRATEGY_FORMULAS.md` 轮换日志、`output/research_*.csv`（1,528 个）检索 hawkes / self-excit / 自激 / jump intensity / jump cluster / 跳跃聚集 / 跳跃强度 / first jump / 首次跳 均 0 条。
相邻但不同的已否决族：1h 挤压突破（布林带宽）、厚尾 / 峰度（tail_thickening）、放量 / 稀薄冲击（thin/thick volume impulse）、自相关选向冲击（autocorr_regime_shock）、冲击路径离散度、波动聚集 4h 闸门、日内跳跃占比 4h 闸门。
本族的条件变量是**此前跳跃的指数衰减自激强度 λ**（Hawkes 式），用来区分"外生孤立跳"与"内生级联跳"，以前从未用过。

## 公式（因果，逐币；PRE_REGISTER.json sha256 `a170d96cbd56aa732e67dbcbf7160df3444f5dfce34e193e980e7894a999c1f4`，看任何 PnL 前锁定 48 格）
- `r_t = ln(C_t / C_{t-1})`（官方 1h 永续收盘）；`σ_t = 1.4826 × median(|r|)`，取 t−720..t−1（≥500 个有效值）；`z_t = r_t / σ_t`。
- 跳跃：`J_t = 1{|z_t| ≥ k}`，k ∈ {4, 6}。
- 自激强度（只用 t 之前的跳）：`L_t = e^{−1/τ} · (L_{t−1} + J_{t−1})`，τ ∈ {24, 72} 小时。
- 状态：iso（孤立）= J_t=1 且 L_t < 0.05（约 3τ 小时内无跳）；clus（聚集）= J_t=1 且 L_t ≥ 0.5；中间不交易。基线 all = 所有 J_t=1，不看 λ。
- 交易：follow = sign(r_t)，contra = 反向；跳跃 K 线收盘后**下一根开盘**吃单入场，持有 H ∈ {6, 24, 48} 根后开盘平；同币不重叠；每事件等名义。
- 费用：吃单 5.1 bps/边（压力 15.1）；资金费按官方结算逐次计入（OKX 深历史、Gate 官方）。
- 先验 `k4_tau24_clus_contra_H24`（内生级联超调回吐）；回退 `k6_tau72_iso_follow_H48`（外生消息跳后漂移）。
- 评分 8 槽：OKX d8 deep（<2024-10-21）/ test（→2026-03-05）/ post，OKX new8（未调参 LINK LTC DOT TRX BCH ATOM NEAR UNI）三段，Gate d8 全窗 / post；可用 = 8/8 净均值 > 0 且 OKX d8 每段 n ≥ 30；强 / 弱观察门槛同 daily_wide_range_bar_event_1h。

## 数据（全部官方，不模拟、不插值、不用现货冒充永续）
- OKX USDT 永续 1h（`scratch/deep1h`）d8 与 new8：2022-01-30 → 2026-11-27 19:00 UTC，42,308 根，时间轴 0 缺口（BNB 2022-12 起，前段为空不计）。
- Gate USDT 永续 1h（`scratch/st2/gate1h`）d8：2025-09-25 → 2026-11-27 19:00 UTC，10,292 根，0 缺口。
- 跳跃数（每币）：OKX d8 k4 863–1,421、k6 247–494；Gate d8 k4 199–337、k6 53–125。

## 结果（真实费，每事件净 bps；`output/research_hawkes_jump_intensity_event_1h{,_scorecard,_placebo}.csv`，不入库）
- 48 格 **0 格 8/8**（7/8 三格、6/8 四格），无可用格。
- **先验 k4_tau24_clus_contra_H24：4/8**。OKX d8 +10.0 / +32.1 / **−17.8**（n 1,270 / 592 / 351，post t −0.9）；new8 +17.9 / +63.9 / −14.9；Gate 全窗 −6.4、post −10.6；压力费 post −37.8 / −30.6；post 与"all"基线几乎相同（−17.9 / −16.7）→ λ 条件没有增量；λ 标签打乱安慰剂 post p = 0.32、随机方向 post p = 0.61。否决。
- **回退 k6_tau72_iso_follow_H48：5/8**。OKX d8 +121.7 / −2.2 / +170.7（n 221 / 127 / 51，post t 1.43）；Gate post +128.3（n 50）；但 new8 test −11.1、post **−114.0**（n 64）。否决。
- 7/8 格：
  - `k6_tau72_iso_follow_H24`：OKX d8 +42.6 / +42.9 / +95.5（post n 51，t 1.3），Gate +48.2 / +70.5，base post −23.1 / −32.9；λ 打乱安慰剂 OKX post p 0.00、Gate post p 0.02，随机方向 p ≈ 0.09；但 **new8 post −87.3**（n 64，t −1.49），+168h 平移 post 仍 +54 / +37；**τ 邻域塌陷**：`k6_tau24_iso_follow_H24` 0/8（post −41.6 / −42.1），H6 版 new8 post t −2.39。
  - `k6_tau24_iso_contra_H24`：test −14.2，post +21.2（t 0.67），压力费 post +1.2 / +1.7，月 5/9。
  - `k6_tau24_iso_contra_H48`：deep −50.6，post +27.3 < 基线 +44.8 / +48.9。
- 结构观察：孤立的 6σ 跳在 τ=72 时顺势、τ=24 时逆势稍好，两者方向相反，说明 λ 阈值只是把样本切成不同子集，不是稳定机制。

## 结论
**否决**，不实现、不进观察、不加纸面。先验（聚集跳逆势）与无条件跳跃基线无差、post 两所为负；回退与唯一有亮点的孤立 6σ 顺势在未调参 new8 post 显著为负，且 τ 邻域翻号。

## 勿重测
不要以改 k / τ / λ 阈值 / H / 侧、换尺度（MAD → 标准差 / ATR）、换成带符号或同向强度、加 BTC 对冲、换 15m / 4h 频率，或把 λ 当作 4h 默认书闸门的方式重测本族。

## 文件
- `output/research_hawkes_jump_intensity_event_1h.csv`（主网格 + 基线 + 安慰剂原始行，7,584 行）、`_scorecard.csv`、`_placebo.csv`（均不入库）。
- 脚本 `scratch/hawkes1h/{prereg,run,analyze,supp}.py`、`PRE_REGISTER.json(.sha256)`（研究脚本不推送）。
