# 长线：VPIN 订单流毒性（bulk volume classification，官方 4h 永续 K 线）→ 默认 #1 4h 入场闸门（2026-11-28 ~06:25 PST；否决 / 弱观察，仅文档）

## 查重
`docs/STRATEGY_FORMULAS.md`（全部轮换记录）、全部 `docs/*.md`、约 1,690 个 `output/research_*.csv` 文件名、`/workspace/scratch/*` 目录名、`scratch/ROTATION_LOCK.txt` 中 `VPIN / bulk volume / BVC / toxicity / 毒性 / 知情交易` 0 命中。区别于已测：`taker_flow_imbalance_gate`（OKX **实际**主动买卖量的**有符号**失衡，方向确认 / 拥挤）、`kyle_lambda_liquidity` / Amihud / `roll_effective_spread` / `corwin_schultz_spread`（价格冲击与价差类流动性）、`efficiency_ratio` / `fractal_dimension` / `hurst_rs_regime`（只看价格路径，不含成交量）、`volume_entry` / `obv_vwap` / `cmf_mfi` / `vwma_sma_deviation_sizing`（成交量水平 / 有符号资金流）、`dollar_volume_bars_dual_ma_signal`（用成交量时钟重做均线信号本身）。本轮另排除（查重命中或被勿重测覆盖）：ECB CISS（金融压力族「不再重测」）、H.4.1 流通中货币（联储资产负债表族「不再重测」）、H.8 C&I 贷款（`mmf_h8` 勿重测「换 H.8 其他科目（贷款）」）、全球央行加 / 降息广度、金银比、月相、会话分解趋势（`session_decomposed_trend_gate` 已有）、多空比（`long_short_ratio_sentiment` 已有）、THORChain（盒子 TLS 被拦，无法取官方 Midgard 数据）。

## 想法
Easley–López de Prado–O'Hara 的 VPIN（Volume-Synchronized Probability of Informed Trading）衡量订单流「毒性」：成交量里有多大比例是单边（知情）流。先验：均线交叉发生在**低毒性**（买卖平衡、无知情流）时更像噪声交叉 → 容易来回打脸，拦新开仓；反向假设 hi_off：毒性极端时拦（做市商撤单 → 反转）。

## 公式（因果，只用 bar 收盘时已知信息，与 #1 信号同一时刻，下一根开盘成交）
- `r_t = ln(C_t / C_{t−1})`（官方永续 4h 收盘），`σ_t` = 前 120 根 r 的标准差（不含当根），`z_t = r_t / σ_t`。
- 批量成交量分类：买量份额 `Φ(z_t)`（`Φ` = 标准正态 CDF，`math.erf` 实现），单根失衡 `|V_B − V_S| = V_t · |2Φ(z_t) − 1|`。
- `VPIN_n(t) = Σ_{近 n 根} |V_B − V_S| / Σ_{近 n 根} V`，n ∈ {6, 18, 42}（1 / 3 / 7 天）。
- 百分位 `p_t` = 前 540 根（90 天）VPIN_n 中严格小于当前值的比例。
- 作用域：`coin`（每币自身永续 VPIN）、`btc`（BTCUSDT 永续 VPIN = 全市场毒性，作用于所有币）。
- 闸门（只拦新开仓 / 反手，两侧都拦；已有同向持仓保留；止损 / 离场 / 仓位不变）：`lo_off`：p ≤ q 拦（q 0.1 / 0.2 / 0.3）；`hi_off`：p ≥ q 拦（q 0.7 / 0.8 / 0.9）。
- 预注册 36 格（`scratch/vpin4h/PRE_REGISTER.json`，sha256 `1a6865bbcc63afa5bd99c0c6c9a56a53d7324c03a449b8876116a48504ad0048`，看任何 PnL 前锁定；锁定前只看了拦截占比）：先验 `vp_coin_n18_lo_off_q0.2`，回退 `vp_coin_n42_lo_off_q0.2`。
- 拦截占比与 q 一致（如 q0.2 ≈ 0.19–0.21，三段稳定）；Gate 前 ~2 个月（2022-07 → 2022-08）百分位未就绪 → 放行（nan 约 6%）。

## 数据
官方 OKX / Gate USDT 永续 4h K 线（OKX 2021-02-22 起，Gate 2022-05-03 起，到 2026-11-23 04:00 UTC；`scratch/cnmargin4h/deep/*.pkl`），现货 K 线只用于 #1 原有信号合成；官方资金费。未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI）两所官方最近 4500 根（2024-11-08 → 2026-11-28 08:00 UTC）。不编造、不回补、不用现货替代永续。

## 验证
同脚本基线（默认 #1 MA 50/150，4h，`qtw.backtest.run_backtest` + `signals=`），实费（现货 10 / 永续 taker 5.1 bps，maker 2）+ 资金费，压力费（20 / 15.1）。切片：deep unseen（< 2024-10-21）、tune_pre（→ 2026-03-05）、post（≥ 2026-03-05）；OKX d8（2023-02→）、Gate d8（2022-07→）、OKX d7 去 BNB（2022-04→）= 9 片日 Sharpe 计分。

### 基线（实费，收益% / Sharpe）
| 计划 | deep unseen | tune_pre | post |
|---|---|---|---|
| OKX d8 | +35.14 / 0.71 | +85.08 / 1.47 | +72.37 / 2.47 |
| Gate d8 | −4.32 / 0.08 | +84.25 / 1.46 | +72.80 / 2.49 |
| OKX d7 | +54.92 / 0.75 | +92.93 / 1.56 | +60.37 / 2.32 |

### 关键格（实费）
| 格 | 9 片胜 | OKX d8 deep · tune · post | Gate d8 deep · tune · post | OKX d7 deep · tune · post | post 月 好/坏 OKX · Gate |
|---|---|---|---|---|---|
| 先验 coin_n18_lo_off_q0.2 | 5/9 | +35.35/0.72 · +80.28/1.44 · +72.30/2.45 | +1.02/0.16 · +82.19/1.46 · +69.34/2.42 | +55.54/0.76 · +85.13/1.50 · +61.32/2.32 | 2/5 · 3/5 |
| 回退 coin_n42_lo_off_q0.2 | 1/9 | +28.84/0.63 · +77.79/1.38 · +72.33/2.46 | −6.19/0.05 · +94.79/1.59 · +69.47/2.42 | +47.30/0.69 · +76.41/1.39 · +61.13/2.31 | 3/4 · 3/5 |
| **btc_n42_lo_off_q0.3**（最佳，非先验作用域） | 8/9 | +54.68/0.97 · +88.08/1.51 · +72.25/2.51 | +20.66/0.41 · +87.45/1.50 · +73.43/2.63 | +73.00/0.92 · +84.41/1.48（输）· +62.22/2.42 | 2/6 · 5/3 |
| btc_n18_lo_off_q0.2 | 8/9 | +41.84/0.81 · +85.73/1.49 · +71.03/2.49 | +0.44/0.15 · +82.96/1.46 · +70.91/2.57 | +62.38/0.82 · +91.06/1.56 · +60.92/2.40 | 4/3 · 2/4 |
| btc_n42_lo_off_q0.2 | 7/9 | +53.35/0.95 · +92.14/1.54 · +74.26/2.53 | +8.49/0.26 · +75.12/1.37（输）· +75.32/2.55 | +69.37/0.88 · +92.79/1.56 · +63.33/2.42 | 3/5 · 7/1 |
| hi_off（反向假设）18 格 | 3–6/9 | post 普遍 −25 ~ −79 pp（如 coin_n18_hi_off_q0.7 OKX +45.44/1.83，月 0/9） | | | |

- **反向结论很清楚**：hi_off 全部在 post 大输（高毒性时的交叉恰是 #1 最赚钱的入场），与 lo_off 小幅正面一致——毒性方向的信息是真的，但「拦低毒性」的增量很小。
- 压力费（锚 btc_n42_lo_off_q0.3）：OKX d8 deep 0.81 vs 0.56、post +68.37/2.41 vs +68.03/2.36；Gate deep 0.26 vs −0.07、post +69.42/2.52 vs +68.94/2.39；d7 tune 1.38 vs 1.45（输）。
- 邻域（btc lo_off）：n60 q0.2 **9/9**（post OKX +75.48/2.56 月 3/4，Gate +76.16/2.57 月 5/0）、n42 q0.25 **9/9**（Gate 月 6/2，OKX 3/5）、n42 q0.15 7/9，但 **n12 4/9、n30 3/9**（n18 8/9 与 n42 8/9 之间出现空洞）→ 窗口邻域不连贯。
- 安慰剂（锚 btc_n42_lo_off_q0.3，13 个）：时移 ±30 / ±60 / +180 / −120 / ±365 天 0–3/9，块洗牌（180 根块）0–3/9；真实 8/9 明显高于全部安慰剂。
- new8 未调（2024-11-08 起，实费 pre / post 收益% · Sharpe · post 月）：基线 OKX +25.45/0.68 · +9.54/0.65，Gate +23.27/0.65 · +23.39/1.27。btc_n42_lo_off_q0.3 OKX +21.22/0.61 · +9.28/0.64（4/3），Gate +17.87/0.56 · +9.32/0.64（3/3）——**双所 pre/post 全输**；btc_n42_q0.2 pre 双输、post 小胜（OKX +10.41/0.70，Gate +24.01/1.31，月 4/1）；n60 q0.2 双所全输；先验 coin_n18 双所全输；回退 coin_n42 pre 双输、post 胜（OKX +12.18/0.80，Gate +30.00/1.61，月 6/3）。压力费同向。

## 结论
**否决（列为弱观察，不实现、不改默认、不加纸面实例、无代码改动）**。预注册先验（每币 VPIN n18 lo_off）只有 5/9、post 小输；回退只有 1/9。表现最好的是非先验的**全市场（BTC）VPIN 长窗（n42–60）lo_off**：deep unseen 三套都大幅更好（OKX d8 Sharpe 0.97 vs 0.71，Gate 0.41 vs 0.08）、安慰剂全部 ≤ 3/9，但 ① post 增益很小（OKX 收益 −0.1 pp、Sharpe +0.04），post 月份 OKX 2/6、Gate 5/3，远低于「双所 ≥ 6/9 月更好」；② 窗口邻域 n12 / n30 掉到 3–4/9；③ 未调 new8 双所 pre 全输。达不到强观察，故不进纸面。附带稳健发现：**不要在高毒性时拦 #1 入场**（hi_off 全线大输）。

**勿重测**（never retest by…）：换 n / 百分位窗口 / σ 窗口 / q / 作用域（单币、BTC、ETH、篮子均值）/ 方向（lo_off、hi_off、单侧）；把 BVC 换成 tick rule、Lee–Ready、OKX / Gate 实际主动买卖量（taker flow 族已否决）或逐笔成交重建的 VPIN；改成真正的等成交量桶（volume bucket）版本、CDF 换 t 分布、z 换绝对收益 / ATR 归一；把 VPIN 当仓位乘子 / 杠杆缩放（同一信息）；换 1h / 15m / 日线周期；把 VPIN 冲击做成 1h 事件来绕过本条。

## 文件
- CSV（不入库）：`output/research_vpin_flow_toxicity_gate_4h.csv`（36 格 + 13 安慰剂 + 5 邻域 + 压力费，219 行）、`output/research_vpin_flow_toxicity_gate_4h_new8.csv`（40 行）。
- 脚本：`scratch/vpin4h/{mkpre,run,new8}.py`、`PRE_REGISTER.json(.sha256)`、`run.log`（研究脚本未推送）。
- 纸面：8788 / 8789 / 8792（及 8793–8802）未改动；本轮无新成交（最近成交 2026-11-27 16:00 PST 之后没有新 fill）。
