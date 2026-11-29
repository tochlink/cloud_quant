# 长线新族：美国 BLS 官方非农就业（CES PAYEMS，ALFRED 首发版本）动能体制 → 默认 #1 4h 入场闸门（2026-11-28 ~22:40–22:58 PST，研究，不改默认；否决）

本文件是 docs/STRATEGY_FORMULAS.md 轮换日志同名一节的独立副本（STRATEGY_FORMULAS.md 超过 GitHub 连接器写入上限，只在本地追加）。

## 查重
`docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`（271 个）、`output/research_*.csv`（1,559 个）、`scratch/ROTATION_LOCK.txt` 检索 payroll / nonfarm / PAYEMS / 非农：只有 **1h 公布时点事件**（`CPI / 非农 / PPI 08:30 ET 公布窗口`，2026-11-14，已否决）以及「区别于」说明；**从未把非农就业人数的趋势 / 动能 / 修订做成长线 4h 入场闸门**。也不同于已否决的 JOLTS（JTSJOR / JTSQUR / JTSJOL）、时薪（CES0500000003 / AHETPI）、初请失业金体制（ICSA）、联储政策 + 失业率 / 萨姆（DFF / UNRATE）——这些勿重测条款都没有列 PAYEMS。机制层候选（时间止损、持仓老化、权益曲线 / 连亏熔断、ER / ADX / R² 趋势质量、金字塔、分批止盈、自适应均线、再入场冷却等）查重全部已测过（连亏熔断属已整族关闭的权益曲线类过滤），Kraken Futures 官方资金费只有 1 年历史、阿根廷 BCRA 汇率属已否决 EM 汇率族换币种，故选本族。

## 数据（全部官方，不编造、不插值、不回补）
- ALFRED（圣路易斯联储官方实时库）`PAYEMS`（BLS CES 非农就业总数，季调，千人）全部 78 个 vintage（2020-06-05 → 2026-11-06），`alfredgraph.csv` 按 vintage 批量下载；原始文件 sha256 存 `scratch/nfp4h/SOURCE_SHA256.txt`。
- **只用首发**：每个首次公布新月份 M 的 vintage，只用该 vintage 自身的序列计算特征（无修订前视）；共 77 个首发（2020-05 → 2026-10 月），官方缺 2025-10 月单独数据（政府停摆，原样不补）。
- 可用时点：公布日（08:30 ET）**+1 天 00:00 UTC** 起用（保守）。
- 特征：`chg3 = (v[M] − v[M−3]) / 3`（3 个月平均新增，千人）；`yoy = v[M]/v[M−12] − 1`（%）；`rev6 = 最近 3 次「前两个月净修订」之和`（千人；每次 = 本 vintage 的 M−1、M−2 值 − 上一首发 vintage 的同两个月值）。官方表 `output/bls_payems_firstrelease_monthly.csv`（不入库）。最新首发：2026-10 月 +165k，chg3 +137k，yoy +0.56%，rev6 +112k。
- 价格：官方 OKX / Gate 4h 现货 + USDT 永续深缓存，官方资金费；实费 perp maker 2 / taker 5.1 bps，压力 perp 15.1 / spot 20 bps。同脚本基线 = 默认 #1（MA 50/150 4h）。

## 公式与预注册
flag = 1：`trend_n{6,12}` x > 近 n 次首发均值；`chg_n{3,12}` x − x(n 次首发前) > 0；`z24gt1` 24 次首发 z > 1。3 序列 × 5 形式 × 5 侧（long_off / short_off / both / contra_both / cap_short_off；只拦新开 / 反手，已有同向仓不动）= **75 格**，任何 PnL 前 22:42 PST 锁定 `scratch/nfp4h/PRE_REGISTER.json`，sha256 `3b2d3d8eb2fe531aa95ac091c97fba6f51c6f2715b759755fdd2d6567f9a981e`（文件内 locked_at 字段按盒子 UTC+8 时钟写成 "2026-11-29 14:42"，即 2026-11-28 22:42 PST）。
经济先验：首发非农动能加速 = 美国增长 / 风险偏好 → 不新开空：`chg3_trend_n12_cap_short_off`；回退 `yoy_trend_n12_cap_short_off`。安慰剂 = 先验平移 ±30 / ±90 / +180 / −120 / +365 / −119 天。判定：9 片 Sharpe（深未见 <2024-10-21 / tune → 2026-03-05 / post → 2026-11-14 × OKX d8 2023-02→、Gate d8 2022-07→、OKX d7 无 BNB 2022-04→）+ 未调参 new8 + post 月份 ≥6/9 两所更好才改默认。

## 结果（收益 % / 夏普；基线 OKX d8 深 +35.14 / 0.71、tune +85.08 / 1.47、post +59.90 / 2.23；Gate d8 深 −3.63 / 0.09、post +60.32 / 2.25；OKX d7 深 +54.92 / 0.75、post +50.76 / 2.10）
- 先验 `chg3_trend_n12_cap_short_off`：**3/9**（三所只赢 post，深未见与 tune 全输）。OKX d8 深 **+3.49 / 0.21**、tune +84.08 / 1.46、post +66.88 / 2.44（月份 3/2）；Gate 深 **−24.07 / −0.29**、post +67.64 / 2.47；OKX d7 深 +32.33 vs +54.92。深未见三片全输；+365 天平移安慰剂 9/9（post +59.84 / +60.33 ≈ 基线）反而更好。new8 未调参：OKX pre +13.95 vs +18.94、post +0.51 vs +3.26；Gate pre +11.47 vs +16.89、post +12.76 vs +16.36（压力费同向）。→ **否决**。
- 回退 `yoy_trend_n12_cap_short_off`：deep / tune / post 与基线逐值相同（yoy 2022–2025 一路下行，flag 几乎从不为 1），**0/9**；new8 post 略差（−0.43 vs +3.26）。→ **否决**。
- 非先验最好两格都只有 6/9：
  - `chg3_chg_n3_cap_short_off`：深未见三片都更好（OKX +47.25 / 0.91、Gate +3.13 / 0.18、d7 +87.18 / 0.99），tune 三片都更差（1.41 / 1.38 / 1.47），post +68.27 / +69.02（月份 5/2、6/2，d7 3/4）；压力费 post +64.93 / +65.62 vs +55.94 / +56.78。但 **new8 未调参更差**（OKX pre +1.65 vs +18.94、post −0.92 vs +3.26；Gate pre −1.22 vs +16.89、post +11.09 vs +16.36），**邻域崩**：chg n2 post +0.63 / +1.22、n4 +32.4 / +33.1、n1 深未见 Gate −22.7；+365 天平移安慰剂 3/9 但 post ≈ 基线。→ 不列观察。
  - `rev6_trend_n12_short_off`（修订向上时才允许开空的反向用法）：post +67.00 / +67.35（2.50 / 2.51），但 post 只有 3–5 个月有差异（2/1、3/2），深未见三片都更差（OKX +14.80 vs +35.14、d7 +16.56 vs +54.92），邻域 n3 / n4 / n9 / n18 / n24 深未见全差；new8 post 更好（+7.97 / +22.21）但 pre 更差。→ 不列观察。
- CSV（不入库）：`output/research_bls_nonfarm_payroll_trend_gate_4h.csv`（主表 75 格 + 先验安慰剂 + 邻域 + 压力费）、`_new8.csv`、`_placebo_nbhd.csv`（非先验 chg3_chg_n3 事后时移 + 邻域）。

## 结论
**否决**。先验 / 回退都输深未见或与基线相同，非先验 6/9 格不过 new8 / 邻域 / 深未见。不改默认、不加代码、不动模拟盘。
**勿重测**：改 n / z 窗口 / 阈值 / 侧或方向，在 chg1 / chg3 / chg6 / yoy / 水平 / 修订（rev2 / rev6 / 基准修订）之间换或合成，改用私营非农（USPRIV）/ 分行业就业 / ADP / 家庭调查就业 / 劳动参与率，用修订后最新值代替首发 vintage，改发布滞后，或做 1h 公布事件 / 1d 版本、换交易所 / 换币池来重开这个「美国非农就业动能闸门」族。
