# 短线新族：单币 W 小时大幅位移 × 路径离散度（frog-in-the-pan 信息离散度 ID）1h 事件（2026-11-28 ~10:40 PST，研究，不改默认；否决）

## 查重
docs/STRATEGY_FORMULAS.md（含轮换日志）、docs/*.md、output/research_*.csv（约 1,466 个）检索候选：(a) Deribit 到期 = `deribit_expiry_event_1h` 已否决；(b) UTC 开盘区间 = `utc_opening_range_gate_long_history` + `calendar_level_breakout_event_1h`（日历前高低突破勿重测）已覆盖；(c) 连续同号收盘 = `1h_close_streak_run_event` 已否决；(d) OKX–Gate 价差 = `cross_venue_dislocation_shock_event_1h` 已否决。自选新机制：frog-in-the-pan 此前只做过**长线 4h 默认 #1 仓位乘子**（`frog_in_pan_sizing_4h`，其勿重测限定在「→ 默认 #1 仓位」）；从未作为**独立短线事件**、按冲击路径的连续 / 离散二分做顺 / 逆向。近亲（均已否决、机制不同）：thin_volume_impulse_fade（按成交量分位二分冲击）、15m 影线、特质冲击、效率比 / 跳跃占比 4h 闸门。

## 公式
- 每币已收盘第 i 根：r = 1h 对数收益；R = 第 i−W+1..i 根 r 之和；σ = 截至 i−W 的 720 根 1h 收益标准差；z = R/(σ√W)。
- 信息离散度（Da–Gurun–Warachka 2014）：ID = sign(R) × (负收益小时占比 − 正收益小时占比)（W 根内）。cont：ID ≤ −0.25（≥62.5% 的小时与净方向同号 = 小步连续）；disc：ID ≥ 0（净位移由少数大根完成）。
- 事件：|z| ≥ k 且路径状态成立。follow 顺位移方向，contra 逆向。下一根 1h 开盘入场，持有 H 根后开盘离场，按币计，同币重叠跳过。费用 taker 5.1 bps / 边（压力 15.1）+ 官方资金费。指标：每笔平均净 bps。
- 预注册 32 格（`scratch/frogshock1h/PRE_REGISTER.json`，sha256 `3f78d2701ac21fff69f97c46e133357ad9bda7bb8943ab3e3438d2fc3e6f4ee1`，先于任何 PnL）：W {24,72} × k {2,3} × {cont,disc} × {follow,contra} × H {24,48}。先验 `W72_k2_cont_follow_H48`（连续信息被低估 → 延续），回退 `W24_k2_cont_follow_H24`；disc_contra 为镜像。

## 数据
OKX 官方 1h USDT 永续默认 8 币（2022-01-29 → 本机最新）、OKX 未调参 new8（LINK LTC DOT TRX BCH ATOM NEAR UNI）、Gate 官方 1h d8（2025-09-24 →）、官方资金费。切片：train（深度未见 < 2024-10-21）/ test / post（2026-03-05 起）/ Gate 窗口。8 个评分切片 = OKX d8 三段 + new8 三段 + Gate post / window。

## 结果（真实费，每笔净 bps；CSV `output/research_shock_path_discreteness_event_1h.csv`，2,244 行）
- 32 格无 8/8；7/8 仅 2 格（含先验）。
- **先验 W72_k2_cont_follow_H48：7/8**。OKX d8 train +155.1（n109，t 2.00）/ test +92.4（n84，t 0.98）/ post +148.8（n42，t 1.14）；new8 +29.6 / **−97.1** / +87.4；Gate post +171.6（n41）、窗口 +67.1；Gate test 段（2024-10→2026-03，n23）−119.1。随机时点安慰剂分位 OKX train 99.9 / test 92.5 / post 98.7，Gate post 99.6；压力费 OKX test +72.4 / post +128.8，new8 test −117.1。**中位数三段全为负（−28.8 / −7.6 / −51.8），胜率 48–50%**：收益来自少数大趋势单。post 月份好 / 差 **4/9（OKX、Gate 相同）**，不达 ≥6/9。+168h 平移 post −179.6 / Gate −140.1；−24h 平移因与形成窗口重叠（前视）无效。
- 相对无条件基线（W72 k2 follow H48：train +96.3 / test −2.7 / post +65.2）cont 过滤有增量，但不稳定。
- **回退 W24_k2_cont_follow_H24：4/8**：OKX train −49.2（t −2.4）/ test −10.7 / post +34.1；new8 −48.6 / −12.0 / +8.6；压力费 train / test 显著为负。
- 邻域：cont_follow 8 格中 new8 test 全负（−12 … −271）；W72 k2 H24 6/8、W72 k3 H48 4/8、W24 k2 H48 6/8；post 月份全部 ≤5/9。
- 非先验 W24_k2_disc_contra_H24 7/8（OKX train +4.3 / test +125.0 / post +78.7，new8 train −8.7，months 6/6），但 deep train 压力费 −15.7、t 0.11，Gate test 0.0，属 32 格事后挑选，与已否决的冲击逆向族同源。

## 结论
**否决**（先验 post 月份 4/9 < 6/9、new8 test 与 Gate test 为负、中位数为负、邻域在未调参币上不稳；回退 4/8）。不实现、不进观察名单、不加影子子账本、纸面不变、不改默认、无代码改动。
勿重测：不要通过改 W / k / ID 阈值 / H / 方向 / cont↔disc，换「上涨根占比 / 符号一致度 / 效率比 / 跳跃占比 / 最大单根占比」等其它路径连续性度量，改用 15m / 4h / 日线、篮子或 BTC 代替单币，或叠加成交量分位，来重测「冲击路径离散度 → 短线顺 / 逆向」机制。

## 文件
- CSV（不入库）：`output/research_shock_path_discreteness_event_1h.csv`
- 脚本（不入库）：`scratch/frogshock1h/{prereg,run,analyze}.py`、`PRE_REGISTER.json(.sha256)`、`run.log`、`analyze.log`、`analyze_wide.csv`

## 下一轮（长线）
- 见 STRATEGY_FORMULAS 轮换日志本节「下一轮（长线）」。
