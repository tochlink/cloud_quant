# 短线新族：量能分解收益背离（高量时段收益 vs 低量时段收益）→ 逐币 1h 永续事件（2026-11-28 ~14:52–15:10 PST；否决，仅文档）

## 查重
- 在 `docs/STRATEGY_FORMULAS.md`、`docs/*.md`、`output/research_*.csv`（约 1490 个）、`scratch/ROTATION_LOCK.txt`、bot 存储笔记中检索 `volume-split|高量时段|放量时段|量加权收益|volume-weighted return|tug|量能分解`：0 命中。
- 与已测量价族的区别：CGW 低量冲击棒（单根 K 线按量能条件延续 / 反转）、OBV / CMF / MFI / VWAP、吸收（高量小振幅）、taker 主动量失衡、VPIN、成交量冲击闸门，都没有把**一个窗口内的收益按每根 K 线成交量拆成"高量时段贡献"与"低量时段贡献"**并看二者背离。
- 同脚本基线：不拆量的窗口总收益 z 事件（`BASE_tot`，follow / fade），用来检验"拆量"是否有增量信息。

## 公式（因果，只用已收盘 1h 官方 K 线）
- r_i = ln(C_i/C_{i−1})；窗口 = 最近 W 根已收盘 K 线；HV = 窗口内官方永续成交量最高的 round(W/3) 根（并列取较早），LV = 其余。
- R_hv = Σ_{HV} r，R_lv = Σ_{LV} r；σ = 前 168 根 r 的标准差（≥120）；z_hv = R_hv / (σ·√n_hv)。
- 事件：|z_hv| ≥ k，且 mode=any 不加条件 / mode=div 要求 sign(R_lv) = −sign(R_hv)（知情量与低量漂移打架）。
- 方向：hvfollow = sign(R_hv)（先验：高量时段的方向是知情的），hvfade = −sign(R_hv)。
- 执行：下一根开盘 taker 进，持有 H 根后开盘 taker 出；同币持仓期内不重叠；扣官方资金费；真实 5.1 bps / 边，压力 15.1 bps / 边。

## 预注册
- `scratch/vsplit1h/PRE_REGISTER.json`，32 格（W{24,48}×k{1.5,2.5}×mode{div,any}×{hvfollow,hvfade}×H{24,48}），sha256 `b3d5efd1091062881e90dd5bb76cbacb1c0fd36f5c8a93292bb9584d58430d5f`，写于任何 PnL 之前。
- 先验 `W24_k2.5_div_hvfollow_H24`；回退 `W48_k1.5_div_hvfollow_H48`；基线 `BASE_tot_W{24,48}_k{1.5,2.5}_{follow,fade}_H{24,48}`（16 格）。
- 评分：8 槽（OKX d8 train<2024-10-21 / test / post≥2026-03-05；OKX 未调 new8 train / test / post；Gate d8 post / 全窗）净均值 >0 记 1 分，8/8 才可用。
- 安慰剂：随机时段拆分（把 HV 换成窗口内随机 round(W/3) 根，20 次种子）+ 入场平移 ±168h。

## 数据
官方 OKX 1h USDT 永续 d8 + 未调 new8（2022-01-29 → 2026-11-27 19:00 UTC，约 42.3k 根 / 币）、官方 Gate 1h d8（2025-09-24 → 2026-11-27 19:00 UTC，约 10.3k 根 / 币）、官方 OKX / Gate 资金费；无模拟、无回填、无现货替代。

## 结果（真实费率，每笔净 bps）
- 32 格：**0 格 8/8**，最高 7/8（即回退格）。
- 先验 `W24_k2.5_div_hvfollow_H24` **1/8**：OKX d8 train −24.4 / test +13.3 / post **−50.2**（n 419，t −3.29），new8 −25.3 / −14.1 / −15.9，Gate post −33.5 / 全窗 −7.2；压力费 post −70.2 / −53.5；post 月份 2/9。
- 回退 `W48_k1.5_div_hvfollow_H48` 7/8：OKX d8 +17.9 / +1.5 / +21.1（post n 576，t 1.16），new8 +7.2 / **−53.2** / +14.4，Gate post +20.5 / 全窗 +11.8；压力费 post +1.1（OKX）/ +0.5（Gate），post 月份 4/9（两所）。安慰剂：OKX d8 全段 +13.7 bps，高于 20 次随机拆分全部（均值 −4.3），平移 −168h / +168h 为 −51.5 / −20.4。
- 邻域不稳：同格 H24 2/8（post −19.4），k2.5 3/8（post −0.9），W24 5/8（new8 test −23.8），any 版 6/8（post +9.4，t 0.56）。
- hvfade 方向全面为负（最好 4/8）。
- 同脚本基线：`BASE_tot_W24_k1.5_follow_H48` 8/8 但 post 只有 +0.3 bps（t 0.01），月份 3/9；`BASE_tot_W48_k2.5_follow` post +172 / +202 bps 但 train / test / new8 大幅为负、n≈83–109。拆量版本没有优于不拆量的普通窗口动量。

## 结论
**否决**（先验 1/8、回退 7/8 但未调 new8 test −53 bps、post t 1.16、压力费 ≈0、月份 4/9、邻域翻号）。随机拆分安慰剂显示"高量时段方向"确有一点独立信息，但每笔边际（≈+15–20 bps）在 taker 成本后不可交易。无代码 / 默认 / 纸面改动。

## 勿重测
改 W（12–72）、HV 比例（1/4–1/2）、k、H（12–72）、div / any、翻转 follow / fade，换成成交额（quote volume）或 taker 量拆分，用量加权收益 − 等权收益差、高量 / 低量收益比，或把该拆分搬到篮子 / 15m / 4h 闸门层。

- CSV（不入库）：`output/research_volume_split_return_divergence_event_1h.csv`（网格 + 安慰剂）、`..._scorecard.csv`；脚本 `scratch/vsplit1h/{prereg,run,analyze,placebo}.py`。
