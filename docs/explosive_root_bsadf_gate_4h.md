# 长线新族：逐币 PSY 右尾爆炸根（BSADF）泡沫体制 → 默认 #1 4h 入场闸门 / 持仓离场（2026-11-29 ~06:05–06:25 PST，研究，否决）

- 想法：Phillips–Shi–Yu（PSY）右尾「backward sup ADF」检验识别价格的爆炸性（泡沫 / 崩盘加速）体制。逐币在日线 log 收盘上检测，用来 (a) 不追泡沫末端的新开仓，(b) 泡沫体制里平掉同向持仓，或 (c) 不逆爆炸方向开仓。只改信号层（拦新开仓 / 强制空仓），执行、止损、仓位、费用与默认 #1 同一套。
- 查重：`ADF / SADF / BSADF / explosive / 爆炸 / unit root / 单位根 / LPPL / bubble / 泡沫 / super-exponential` 在 docs/STRATEGY_FORMULAS.md、docs/*.md、约 1,594 个 output/research_*.csv、ROTATION_LOCK 里没有机制命中（「单位根」只在 us_freight_activity 文档作为无关词出现）。已测且不同：`btc_price_valuation_gate_4h`（BTC 幂律 / 200 周均线**价位**，不是逐币统计检验）、`price_acceleration_gate`（收益二阶差分）、Hurst R/S、variance_ratio_regime、fractal dimension、efficiency ratio、Parabolic SAR、MAE / ES / 半波动止损类离场。
- 数据（仅官方）：OKX / Gate 官方 USDT 永续 4h K 线（`scratch/cnmargin4h/deep`，到 2026-11-23 04:00 UTC 开盘的 bar）+ 官方资金费；默认 #1 双均线信号用同一份现货 / 永续 K 线（与生产一致）；new8 未调参币（LINK LTC DOT TRX BCH ATOM NEAR UNI）用 `qtw.market.cache` 官方 4h K 线 + 官方资金费。无 mock、无合成、无现货替代永续。
- 公式（因果）：
  - 日收盘 = 当日 UTC 最后一根 4h 永续收盘（只用 6 根齐全的完整日），y = ln(收盘)。
  - ADF（滞后 0）：Δy_t = a + b·y_{t−1} + ε，取 b 的 t 值；BSADF_e = max_{s ∈ [e−W, e−r0]} t_b([s..e])（累积和闭式 OLS）。
  - E_e = BSADF_e > cv；方向 dir_e = sign(y_e − y_{e−r0})。第 D 日的值从 D+1 00:00 UTC 开盘的 4h bar 起 ffill 使用（该 bar 收盘信号 → 下一根开盘成交，额外 4h 余量）；NaN 放行。
  - 动作：exh_block = E 且 新信号 == dir → 拦新开仓 / 翻向；exh_exit = 另外把同向持仓在 E 期间强制空仓（E 消失且信号仍在时可再入场）；conf_block = E 且 新信号 == −dir → 拦新开仓。
- 预注册：3 动作 × r0{20, 40} × W{120, 250} × cv{1.0, 1.5, 2.0} = **36 格**，PRE_REGISTER sha256 `1939ab4c…36f1`，2026-11-29 06:06:47 PST 在任何 PnL 前锁定；先验 `exh_block_r20_W250_cv1.5`，回退 `conf_block_r20_W250_cv1.5`。另加 passall 健全格（= 基线，已逐位一致）。
- 切片：OKX d8（2023-02-01 起）/ Gate d8（2022-07-01 起）/ OKX d7_noBNB（2022-04-01 起）× 深未见（< 2024-10-21）/ 调参段（→ 2026-03-05）/ post（→ 2026-11-23）日度 Sharpe = 9 槽；post 逐月对基线；费率：永续 taker 5.1 bps（默认市价成交，maker 2 bps 不适用）+ 官方资金费，压力档现货 20 / 永续 15.1 bps。
- 基线（同脚本）：OKX d8 深 +35.14% / 0.71、调参 +85.08% / 1.47、post +72.98% / 2.49；Gate d8 深 −4.32% / 0.08、post +73.41% / 2.51；OKX d7 深 +54.92% / 0.75、post +60.96% / 2.34。

## 结果（output/research_explosive_root_bsadf_gate_4h.csv，183 行：main / plc / nbhd / stress / new8_untuned）
- **先验 exh_block_r20_W250_cv1.5：1/9，几乎不起作用**（三本书只拦 18–22 根 bar，post 与基线完全相同，月 0/0；深未见略差：OKX +34.01 vs +35.14、Gate −5.79 vs −4.32）。原因：双均线在爆炸体制被检出之前就已入场，爆炸期间几乎没有同向新开仓可拦。
- **回退 conf_block_r20_W250_cv1.5：0/9，完全不触发**（0 根被拦，与基线逐位相同）。所有 exh_block / conf_block 格均 ≤ 4/9 且 post 与基线相同。
- 唯一有效动作是 exh_exit（持仓中平掉泡沫同向仓）：最好 `exh_exit_r40_W250_cv1.5` / `_W120_cv1.5` 7/9，但 **post 收益三本书全部更低**（OKX d8 +69.29 vs +72.98、Gate +72.53 vs +73.41、d7 +59.02 vs +60.96），Sharpe 小升只是降低敞口；post 月份 3/4、3/4、3/4（< 6/9 门槛）；调参段 Gate Sharpe 更差。
- `exh_exit_r20_W250_cv2.0` 6/9：Gate / d7 post +3.6 / +5.6 pp，但 OKX d8 post −0.9 pp、深未见 OKX / Gate 更差，月份 3/4、4/3、3/4，压力档仅 4/9。
- 安慰剂：最好格的**换币安慰剂（用下一个币的爆炸旗标）得 8/9，高于真实 7/9**；±180 天平移 6/9 / 1/9 → 信号没有逐币特异性信息。
- 邻域：r0 15 / 30 掉到 6/9 / 5/9 且 post −17 / −14 pp；cv 1.25 4/9（post −23 pp）；W180 / cv1.75 8/9 但 post 收益仍更低、月份 3/4 → 只有「少持仓 → Sharpe 小升」的共同效应。
- new8 未调参：exh_exit_r40_W250_cv1.5 post OKX +4.45% / 0.35 vs 基线 +11.63% / 0.78、Gate +18.92% / 1.11 vs +25.69% / 1.39，月份 2/6、2/6；先验 / 回退在 new8 同样惰性（拦 9 / 0 根）。

## 结论
**否决**。不改默认、不加可选策略、不进观察名单、不加影子子账本、纸面 8788 / 8789 / 8792 / 8809 不变，无代码改动。逐币右尾爆炸根检验对默认 4h 双均线：入场闸门几乎不触发（爆炸被检出时早已持仓）；持仓离场只是降低敞口，post 收益与 new8 都更差，且换币安慰剂比真实信号更好。

## 勿重测（never retest by…）
不要以改 r0 / W / cv / ADF 滞后阶数（含 BIC 选滞后）/ 侧别 / 动作（拦同向、拦反向、强制离场、减仓、再入场规则），或改用 SADF / GSADF / 前向 sup ADF / 固定窗口 ADF / Chow 型爆炸检验、4h 或周线采样、现货 / 指数 / 标记价格、BTC 或篮子单一爆炸旗标、LPPL / 对数周期幂律拟合、超指数增长拟合等「价格爆炸 / 泡沫统计检验」来重测本族，也不要把同一旗标改成 1h 事件或止损宽度 / 仓位缩放重测。

## 文件
`scratch/bsadf4h/{mkpre,feat,run,new8,board}.py`、`PRE_REGISTER.json(.sha256)`、`part_*.csv`、`*.log`（研究脚本未推送）。

## 下一轮（短线）
未测 1h 事件族，先查重。
