# 长线：主流币成交额主导度（BTC / BTC+ETH 占 7 币官方永续成交额）→ 默认 #1 4h 入场闸门（2026-11-28 ~07:05 PST；先验否决，镜像格弱观察 → 纸面前向 8803）

## 查重
`docs/STRATEGY_FORMULAS.md`（全部轮换记录）、全部 `docs/*.md`、约 1,440 个 `output/research_*.csv` 文件名、`/workspace/scratch/*`、`scratch/ROTATION_LOCK.txt` 检索 altseason / 山寨季 / volume dominance / BTC 成交占比 / longtail_share / herfindahl / concentration / 成交占比：没有「跨币成交额主导度」测试。区别于已测：`cross_venue_volume_share`（OKX vs Gate **场所**占比）、`spot_perp_volume_share`（现货 vs 永续）、`inverse_perp_volume_share`（币本位 vs U 本位）、`coinbase_us_volume_share` / `korea_retail_volume_share`（地区 / 场所占比）、`market_breadth_dispersion` / `cs_dispersion_herding`（截面**收益**离散度）、`symbol_pool_rotation`（选币池）、`liquidity_risk_budget`（单币成交额定仓）、`perp_listing_pace`（上新数量）、alt/BTC **价格**比趋势（勿重测）。

## 想法
成交额在主流币（BTC / ETH）与山寨币之间的轮动。先验：BTC 成交占比高 = 资金避险挤回 BTC（risk-off）→ 拦新开多；占比低 = 投机资金涌入山寨（risk-on）→ 拦新开空。镜像假设（contra_both）：山寨成交过热（主流占比低）= 投机顶部 → 拦新开多；主流占比高 = 主流币去杠杆 / 投降放量 → 拦新开空。

## 公式（因果，只用 bar 收盘时已知信息，与 #1 信号同一时刻，下一根开盘成交）
- 固定 7 币池 U7 = BTC ETH SOL XRP DOGE ADA AVAX（默认 8 币去 BNB，两所全历史都有）。
- `QV_s,t = 张数 × 官方面值 × 收盘`（OKX `public/instruments` ctVal：BTC 0.01 / ETH 0.1 / SOL 1 / XRP 100 / DOGE 1000 / ADA 100 / AVAX 1；Gate `futures/usdt/contracts` quanto_multiplier：0.0001 / 0.01 / 1 / 10 / 10 / 10 / 1），各所用自己的数据。
- `S_n(t) = Σ_{近 n 根} QV_num / Σ_{近 n 根} Σ_U7 QV`，`btcsh`：num = BTC；`majsh`：num = BTC + ETH。n ∈ {6, 42, 180}（1 / 7 / 30 天）。
- `p_t` = 前 1080 根（180 天）S_n 中严格小于当前值的比例。
- 闸门（只拦被禁侧的新开仓 / 反手；已有同向持仓保留；止损 / 离场 / 仓位不变；NaN 放行）：`long_off`：p ≥ q 拦多；`short_off`：p ≤ 1−q 拦空；`both`：两者；`contra_both`：p ≤ 1−q 拦多、p ≥ q 拦空。q ∈ {0.8, 0.9}。
- 预注册 48 格（`scratch/btcvoldom4h/PRE_REGISTER.json`，sha256 `661f5aba0ed17c9c7d9b60530714c35bcae114fe1b17d8ec8251bf84a6d6602c`，看任何 PnL 前锁定；锁定前只看了拦截占比）：先验 `btcsh_n42_both_q0.8`，回退 `btcsh_n180_long_off_q0.8`。

## 数据
官方 OKX / Gate USDT 永续 4h K 线（OKX 2021-02-22 起 12,600 根，Gate 2022-05-03 起 9,990 根，到 2026-11-23 04:00 UTC，日历缺口 0；`scratch/cnmargin4h/deep/*.pkl`），现货 K 线只用于 #1 原有信号合成；官方资金费。未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI）两所官方最近 4500 根（2024-11-08 → 2026-11-28 08:00 UTC），闸门用同所 7 币主导度。不编造、不回补、不用现货替代永续。

## 验证
同脚本基线（默认 #1 MA 50/150，4h，`qtw.backtest.run_backtest`），实费（现货 10 / 永续 taker 5.1 bps，maker 2）+ 资金费，压力费（20 / 15.1）。切片：deep unseen（< 2024-10-21）、tune_pre（→ 2026-03-05）、post（≥ 2026-03-05）；OKX d8（2023-02→）、Gate d8（2022-07→）、OKX d7 去 BNB（2022-04→）= 9 片日 Sharpe 计分。

### 关键格（实费，收益% / Sharpe；post 月 好/坏）
| 格 | 9 片胜 | OKX d8 deep · tune · post | Gate d8 deep · tune · post | OKX d7 deep · tune · post | post 月 OKX · Gate · d7 |
|---|---|---|---|---|---|
| 基线 | — | +35.14/0.71 · +85.08/1.47 · +72.37/2.47 | −4.32/0.08 · +84.25/1.46 · +72.80/2.49 | +54.92/0.75 · +92.93/1.56 · +60.37/2.32 | — |
| 先验 btcsh_n42_both_q0.8 | 2/9 | +14.02/0.40 · +65.69/1.27 · +63.76/2.28 | −10.42/−0.01 · +86.45/1.47 · +78.65/2.65 | +27.80/0.49 · +72.01/1.36 · +55.09/2.12 | 1/3 · 3/2 · 2/2 |
| 回退 btcsh_n180_long_off_q0.8 | 2/9 | +33.55/0.72 · +70.77/1.32 · +70.38/2.41 | +17.35/0.38 · +61.53/1.22 · +72.80/2.49 | +47.47/0.71 · +78.07/1.41 · +61.89/2.28 | 1/3 · 0/0 · 2/2 |
| btcsh_n42_short_off_q0.8（唯一 9/9） | 9/9 | +35.73/0.72 · +88.52/1.54 · +75.16/2.53 | −0.43/0.14 · +88.48/1.51 · +78.65/2.65 | +55.99/0.77 · +95.28/1.62 · +64.03/2.42 | 1/2 · 3/2 · 1/2 |
| **majsh_n180_contra_both_q0.8**（镜像，最佳 post） | 7/9 | +31.35/0.66 · +95.60/1.65 · **+81.68/2.91** | −16.01/−0.13 · +95.30/1.63 · **+90.50/3.05** | +63.75/0.83 · +97.53/1.68 · **+69.05/2.76** | 4/4 · 6/3 · 5/3 |
| majsh_n180_contra_both_q0.9 | 8/9 | +35.41/0.72 · +84.71/1.51 · +73.04/2.67 | +0.14/0.14 · +90.56/1.59 · +80.61/2.73 | +64.91/0.83 · +87.98/1.56 · +61.57/2.51 | 4/3 · 4/5 · 4/2 |

- 9/9 的 `btcsh_n42_short_off_q0.8` 边际极薄（deep OKX +0.59 pp），post 只有 1–3 个月与基线不同，且 −30 天平移安慰剂同样 9/9、+365 天 7/9 → 无观察价值。
- `majsh_n180_contra_both_q0.8` 补充检验（`output/research_btc_volume_dominance_gate_4h_supp.csv`，事后检验，不是预注册）：8 个平移 + 5 个块打乱安慰剂最多 6/9，post Sharpe 边际全部低于本格（多数 −10 ~ −187 pp）；邻域 n90 8/9、n120 7/9、n240 9/9、n360 6/9、q0.75 8/9、q0.85 7/9，post 全部高于基线；btcsh 同格 1/9（只在 BTC+ETH 口径成立）。拆半：只拦空的一半 8/9（post OKX +85.94、Gate +90.50），只拦多的一半 2/9 → 增益几乎都来自「主流币成交占比高时不新开空」。
- 压力费（20 / 15.1）：OKX d8 post +79.14/2.85 vs +68.03/2.36，Gate +87.80/2.98 vs +68.94/2.39，d7 +67.16/2.70 vs +56.99/2.22；Gate deep −24.47 vs −14.40 仍更差。
- 未调参 new8（`output/research_btc_volume_dominance_gate_4h_new8.csv`）：OKX pre +43.68/1.01 vs +25.45/0.68，post +13.10/1.05 vs +9.54/0.65（月 6/3）；Gate pre +45.03/1.06 vs +23.27/0.65，post +20.69/1.41 vs +23.39/1.27（Sharpe 高、收益低，月 4/4）。
- 生产代码对账（`qtw/voldom_gate.py` 接入回测，开关打开 vs 研究脚本）：tune / post 三组逐位一致、笔数一致（378 / 456 / 441）；deep 段 OKX d8 +31.31 vs +31.35、Gate −18.10 vs −16.01（研究脚本是「把信号置 0」，生产是「拦新开仓」，反手 / 止损后队列处理略有差异）。

## 结论
- 先验 / 回退 2/9 → **否决**。默认不改。
- 镜像格 `majsh_n180_contra_both_q0.8`：2026-03 后两所都明显更好、安慰剂干净、邻域稳定、new8 pre 两所更好，但 OKX / Gate d8 深未见更差、OKX 逐月 4/4（< 6/9）→ **弱观察**：做成可选闸门 `voldom_gate_*`（默认关），纸面前向检验 8803 paper-voldom（`QTW_VOLDOM_GATE=1`，只纸面、实盘关）。

## 代码
- `qtw/voldom_gate.py`（`pct_series` / `block_mask` / `state`，回测与引擎同一函数；7 币不全、历史不足或数据过旧时失败开放）。
- `qtw/settings.py`：`voldom_gate_enabled`（默认 False）、`voldom_gate_series`（majsh）、`voldom_gate_n`（180）、`voldom_gate_q`（0.8）、`voldom_gate_window`（1080）+ 校验 + `QTW_VOLDOM_GATE=1`。
- `qtw/backtest.py`：并入 LGB / DBS（第 i 根开盘用 [i−1]）；`summary.voldom_gate` 给拦截根数。
- `qtw/engine.py`：开启时 K 线需求 ≥ n + window + 10 根；逐币 `voldom_pct` / `voldom_block_long|short` / `voldom_ok`，说明文字，API `voldom_gate`。
- `tests/test_voldom_gate.py`（6 项）：与 pandas 研究口径一致、不看未来、contra_both 掩码、失败开放、毫秒 / 时间戳查询一致、设置校验与环境变量。全量 572 项通过。

## 勿重测（never retest by…）
不要通过改 n / q / 分位窗口 / 侧 / 方向重测本族；不要在 BTC 占比、BTC+ETH 占比、ETH 单独占比、HHI / 基尼 / 前 k 集中度之间换序列；不要改币池（加 BNB / new8 / 全部永续 / 长尾）、改成现货成交额、改成交易所全市场成交额、改成 OKX vs Gate 合并、或改成 1h「主导度冲击」事件来重测；8803 的前向结果出来前不要在现有历史上再挖本族。
