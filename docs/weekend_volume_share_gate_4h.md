# 长线：周末成交额占比（散户参与度体制，官方 4h 永续）→ 默认 #1 4h 入场闸门（2026-11-28 ~07:40 PST；否决，仅文档）

## 查重
`docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、`output/research_*.csv` 文件名、记忆中「weekend share / weekend volume / 周末成交占比 / retail participation」0 个完成研究。区别于已测：`weekend_entry_gate`（周末时段直接拦入场，按时刻）、`weekend_friday_derisk`、`cme_weekend_gap`、`korea_retail_volume_share`（Upbit 交易所占比）、`session_decomposed_trend_gate`（按时段拆**收益**）、`intraday_session_seasonality`、`btc_volume_dominance_gate_4h`（跨币成交额占比）。

## 想法
加密市场周末几乎只有原生散户 / 加密资金，没有传统金融时段资金。周末成交额占比高 = 散户投机主导（risk-on），占比低 = 传统机构 / 宏观驱动。先验：占比高时拦新空、占比低时拦新多（harness 记为 contra_both）。

## 公式（因果，bar 收盘时已知，与 #1 信号同一时刻，下一根开盘成交）
- 官方 OKX / Gate USDT 永续 4h：成交额 QV = 张数 × 官方 ctVal / quanto_multiplier × 收盘。
- `S_n = Σ_{近 n 根} QV·1[周六/周日 UTC] / Σ_{近 n 根} QV`；wk_all = 7 币池（d8 去 BNB）合计，wk_btc = 只 BTC；n ∈ {42, 168, 504}（1 / 4 / 12 周，42 的倍数保证窗口内周末根数恒定）。
- p = 前 1080 根（180 天）S_n 中严格小于当前值的比例（本交易所自身数据）。
- 闸门：long_off（p≥q 拦新多）/ short_off（p≤1−q 拦新空）/ both / contra_both（p≤1−q 拦新多，p≥q 拦新空），q ∈ {0.8, 0.9}；只拦被禁侧新开仓 / 反手，已有同向仓保留，止损 / 出场 / 仓位不变。48 格看 PnL 前锁定（PRE_REGISTER.json sha a93960e2）。先验 wk_all_n168_contra_both_q0.8，回退 wk_all_n504_contra_both_q0.8。

## 数据
官方 OKX（2021-02→）/ Gate（2022-05→）USDT 永续 4h K 线与官方资金费；9 段 = OKX d8 / Gate d8 / OKX d7 × deep 未见（<2024-10-21）/ tune_pre / post（≥2026-03-05）；新 8 币（未调参）最近 4500 根。费率：真实（永续 taker 5.1、现货 taker 10 bps）+ 压力（15.1 / 20）。

## 结果（vs 同脚本基线：OKX d8 post +72.37%/Sh 2.47，Gate d8 +72.80%/2.49，OKX d7 +60.37%/2.32）
- 先验 wk_all_n168_contra_both_q0.8：**0/9**，post OKX −17.7 pp / Sh −0.44、Gate −19.3 pp / −0.48，月份 1/4。
- 回退 wk_all_n504_contra_both_q0.8：6/9（deep、tune 更好），但 post OKX −18.6 pp、Gate −17.8 pp，月份 3/4。
- 最佳非先验 wk_btc_n42_both_q0.9：8/9，post OKX +3.6 pp / +0.12、Gate +4.3 pp / +0.11、d7 +4.5 pp，但月份 2/4、3/3、3/2（不到 6/9），Gate deep Sh −0.04；邻域崩：n84 2/9（Gate post −36.6 pp）、n252 0/9、n336 2/9、q0.85 post ≈0、q0.95 post ≈+1 pp；先验锚 block-shuffle 安慰剂 shuf1 post +5.8 pp 与之同量级。
- 新 8 币（未调参）：先验 pre OKX +8.9% vs +25.5%（更差）、post 更好；wk_btc_n42_both_q0.9 pre / post 两所都更好（OKX pre +43.2% vs +25.5%，post +10.5% vs +9.5%；Gate +51.0% vs +23.3%，+25.9% vs +23.4%），不足以挽救主样本邻域崩塌。

## 结论
否决。默认、代码、纸面不变。CSV：`output/research_weekend_volume_share_gate_4h.csv`、`_new8.csv`（不入库）。脚本 `scratch/wkndvol4h/`（本地）。

## 勿重测（never retest via）
不要换 n / q / 方向 / 百分位窗，不要改成周末收益占比、周末波动占比、周末资金费 / OI 占比、亚洲 / 美洲时段成交占比，不要换币池或单币，不要换成现货成交额。

