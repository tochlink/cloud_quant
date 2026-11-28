# 短线新族：1h 双顶 / 双底（M 头 / W 底）颈线突破反转事件（2026-11-28 ~11:55 PST，研究，不改默认；否决）

## 查重
docs/STRATEGY_FORMULAS.md、docs/*.md（232 个）、output/research_*.csv（1,472 个）、scratch/*/PRE_REGISTER.json、bot 存储笔记：`double top|double bottom|双顶|双底|M头|W底|head and shoulders|头肩|triangle|三角|wedge|measured move` 0 命中。最近的已测价格结构族：turtle soup（创 N 根新高 / 新低后失败回收）、篮子旗形破位（延续形态）、斐波回撤 / FVG / 枢轴（价位回踩）、日线反转 K 线、K 线形态闸门（吞没 / 长影线 / 内包线）、1h squeeze 突破、前日 / 周 / 月高低点突破。双顶 / 双底要求两个**等高（±tol·ATR）**的确认摆动极值、二次测试不创新高，再以颈线（两极值间的最低 / 最高点）收盘突破触发，测距目标 = 形态高度，止损在形态极值——事件定义、出场结构都不同，不是重复。

## 公式（因果，收盘可知）
- 每币 1h：ATR = 48 根真实波幅均值。摆动高点 s：H[s] = max H[s−P..s+P]（第 s+P 根收盘才确认）；摆动低点对称。
- 双顶：确认摆动高点 b 时取前一个确认摆动高点 a，要求 2P < b−a ≤ 240、(a,b) 之间无高于 top = max(H_a,H_b) 的高点、|H_b − H_a| ≤ tol·ATR_b；颈线 N = min L[a..b]，高度 = top − N ≥ d·ATR_b。触发：b+P 起第一根收盘 < N 的 K 线 i（期间任一收盘 > top 则作废，且 i − b ≤ min(2(b−a),120)），第 i+1 根开盘做空。双底对称做多。
- rev = 按形态方向交易；cont = 反向（对照）。bracket：止损 = top（taker，跳空用开盘价），目标 = N − 高度（限价 maker 2 bps），同根两者都碰按止损先；否则 e+H 根开盘 taker 平。cont bracket 镜像（止损 = rev 目标，目标 = rev 止损）。time：只在 e+H 开盘平。每币不重叠。费用 taker 5.1 / maker 2 bps（压力全部 15.1 bps），持仓期官方资金费。指标：每笔净 bps。
- 预注册 64 格（scratch/dbltop1h/PRE_REGISTER.json，sha256 `b606c76fe1047ba48564efad19089c9f8d6864001fcdf62757a81e7a3abe7d8d`，先于任何 PnL）：P {3,6} × tol {0.5,1.0} × d {3,6} × H {24,48} × {rev,cont} × {bracket,time}。先验 P6_tol0.5_d3_H48_rev_bracket，回退 P3_tol0.5_d3_H24_rev_bracket。同脚本基线 swing_break = 同规则去掉等高条件。

## 数据
OKX 官方 1h USDT 永续默认 8 币（2022-01-29 07:00 → 2026-11-27 19:00 UTC）、OKX 未调参 new8（LINK LTC DOT TRX BCH ATOM NEAR UNI，2022-01-29 18:00 →）、Gate 官方 1h d8（2025-09-24 08:00 → 2026-11-27 19:00 UTC）；资金费 OKX 官方深历史 / Gate 官方。分段 train（深度未见 < 2024-10-21）/ test / post（2026-03-05 起）/ Gate 窗口。无模拟、无回填。8 格可用标准（8/8）同既往 1h 事件脚本。

## 结果（净 bps / 笔，真实费）
- 先验 P6_tol0.5_d3_H48_rev_bracket：OKX d8 train **−19.8** / test +30.7 / post +1.1（n 463 / 262 / 148，t_post 0.05，中位 +61 但均值被止损拖平）；new8 −4.0 / −9.0 / +50.7；Gate post +0.6、窗口 +18.0；压力费 post −20.4；post 月 3/9（OKX）/ 4/9（Gate）。随机时点安慰剂分位（同币同向同相对止损 / 目标）test 96 / post 61。**5/8**。
- 回退 P3_tol0.5_d3_H24_rev_bracket：−15.2 / −11.8 / +11.2；new8 −35.0 / −11.1 / −16.3；Gate post +27.8；post 月 4/6；安慰剂 test 45 / post 89。**3/8**。
- 64 格无一 8/8，最高 6/8（3 格：P3_tol1.0_d3_H48_rev_time、P3_tol0.5_d3_H48_rev_time、P3_tol1.0_d3_H48_rev_bracket），均为深度未见 train 为负或 ≈0、t_post ≤ 1.2，new8 test 为负，压力费 test 为负或 ≈0。d6 格 post 只有 3–26 笔，不可用。rev 32 格中位 train −4.3 / test +20.5 / post −10.5、Gate post −11.7；cont 中位 −14.4 / −39.7 / −8.9。
- 邻域（先验改单参数）：P3 → 2/8（post −2.8）、tol1.0 → 5/8（post −7.1、Gate −18.0）、H24 → 5/8、time 出场 → 4/8（post −13.6）、d6 → n 太少；不稳定。
- 同脚本基线 swing_break（不要求等高）：P6_d3_H48_rev_bracket OKX d8 train +18.7 / test +27.2 / post −5.0、Gate post +1.1；与先验同量级甚至 train 更好——等高（双顶）条件没有带来增量。
- 平移安慰剂：+24h / ±168h 接近 0 或为负；−24h 平移高达 +187 bps，但这是前视（提前 24h 入场正好吃到触发前形成颈线突破的那段走势），不是有效零假设，不作为证据。

## 结论
**否决**。先验 5/8、回退 3/8，不满足预注册（深度未见段为负、post t≈0、post 月 3–4/9）；6/8 格是非先验、深度未见失败、邻域不稳；去掉等高条件的基线同样好，说明没有形态特有的信息。不进纸面、不加影子子账本、不改默认、无代码改动。

勿重测（never retest by…）：换 P / tol / d / H / 方向 / 出场（bracket / time / 测距倍数 / 止损位置）、换摆动点定义（ZigZag / 分形 / 百分比）、换 ATR 窗口、加成交量 / 趋势 / BTC 体制 / 资金费过滤、改 15m / 4h / 日线、改篮子级 / BTC 单币、maker 回踩颈线入场，或用三重顶 / 三重底、头肩顶 / 头肩底等同类「多次测试极值后颈线突破反转」形态重测（三角形 / 楔形 / 箱体整理突破未测，属不同机制）。

CSV：`output/research_double_top_bottom_neckline_event_1h.csv`（不入库）；脚本 scratch/dbltop1h/{prereg,run,analyze}.py。
