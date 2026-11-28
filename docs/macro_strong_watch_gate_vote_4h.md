# 长线组合：宏观强观察闸门分方向投票 → 默认 #1 4h 新开仓闸门（2026-11-28 ~15:30–15:50 PST，强观察 → 纸面 8806，不改默认）

## 想法
已有 7 个宏观 4h 入场闸门各自单独做过研究并在纸面跑（lending 8793、custody 8794、cryptoeq 8795、usd、mof 8798、cp 8800、backstop），
代码里同时开启时是「任一触发即拦」（并集），会拦掉太多。本族把它们改成**分方向投票**：每根信号 K 线上数一数有几个宏观闸门拦新开多、
几个拦新开空，票数 ≥ k 才拦。只改新开 / 反手的入场许可，出场、仓位、止损全不变。
- 查重：`macro vote / 宏观闸门投票 / gate stack` 只命中 `weak_watch_gate_stack_4h`（levtok / voldom / volfb 三个市场结构弱观察闸门）
  和 `eth_demand_shortblock_vote_4h`（链上 ETH 需求只拦空）——成员完全不同；宏观闸门之间的组合从未测过。

## 公式 / 参数（PRE_REGISTER.json sha256 2cd26edd…，看 PnL 前锁定，27 格）
- 拦多票源：lending（OKX USDT 借贷 z>1）、custody（H.4.1 托管 4 周 z<−1）、cryptoeq（ln(MSTR/BTC) 20 日变化 ≤0）、cp（CP 利差 5 观测均值 > 60 均线）、
  mof（13 周和 ≤ 26 周均值）、backstop（一级信贷 > 13 周均线）；拦空票源：usd（DTWEXBGS ≤ 20 观测均值）、mof（反向）、backstop（反向）。
  每个闸门用生产默认参数、调用同一个 `qtw.<gate>.block_mask`，第 i 根开盘入场用第 i−1 根信号 K 线的票（与引擎同口径，失败开放）。
- 拦新多：多票 ≥ kL；拦新空：空票 ≥ kS（off = 不拦）。集合 ALL7 / ALL6（去掉 lending，其文档写明 2026-03 后失效）/ STRONG4（custody、cryptoeq、mof、cp）× kL 1/2/3 × kS 1/2/off。
- **先验 ALL6_kL2_kS2**，**回退 STRONG4_kL1_kS1**（四个强观察纸面闸门的简单并集）。

## 数据
官方 OKX / Gate USDT 永续 + BTC 现货 4h 深历史（`scratch/cnmargin4h/deep`），官方资金费（同脚本 `funding_for`）；闸门序列来自纸面实例的官方缓存
（FRED WMTSECL1 / DTWEXBGS / DCPF3M−DTB3 / WLCFLPCL、财务省 week.csv、Nasdaq MSTR 日线、OKX USDT 借贷 1h），无合成 / 无现货替代永续。
费用：永续 maker 2 / taker 5.1 bps，压力现货 20 / 永续 15.1 bps。分段：深未见（OKX 2023-02 / Gate 2022-07 / OKX d7 2022-04 → 2024-10-21）、调参窗（→ 2026-03-05）、
post（→ 2026-11-14）；9 槽 = 3 本 × 3 段 Sharpe；未调参 new8 两所 4500 根。

## 一致性
- 研究注入路径与原生单闸门回测逐笔一致（custody / mof / cp / backstop / cryptoeq，OKX d8 与 Gate d8 全部 True，`_parity.csv`）。
- 新增生产参数 `macro_vote_enabled / macro_vote_kl / macro_vote_ks` 的原生回测与研究格逐笔一致：ALL6 kL2 kS2 OKX 278 笔 post +67.20%、Gate 334 笔 +68.06%；
  kL2 kS1 OKX 218 笔 +74.72%、Gate 248 笔 +75.20%。

## 结果（同脚本基线 post OKX +59.90% / 2.23，Gate +60.32% / 2.25；深未见 OKX +35.14% / 0.71，Gate −4.32% / 0.08）
| 格 | 9 槽 | OKX 深未见 | Gate 深未见 | OKX post | Gate post | post 月好/差（OKX、Gate） | 压力费 |
|---|---|---|---|---|---|---|---|
| **先验 ALL6_kL2_kS2** | 9/9 | +133.95% / 1.85 | +77.76% / 1.03 | +67.20% / 2.46 | +68.06% / 2.48 | 3/2、3/2 | 9/9（post +63.9 / +64.9 vs 55.9 / 56.8） |
| 回退 STRONG4_kL1_kS1 | 9/9 | +42.82% / 1.00 | +13.25% / 0.34 | +71.52% / 2.58 | +71.78% / 2.59 | 4/3、5/2 | 9/9 |
| 非先验 ALL6_kL2_kS1 | 9/9 | +64.03% / 1.23 | +36.30% / 0.68 | +74.72% / 2.77 | +75.20% / 2.78 | **6/3、7/2** | 9/9（月 6/3、6/3） |
- 邻域：27 格里 11 格 9/9（所有 kL2–3 × kS1–2 组合，三个集合都成立）；kL1（并集拦多）在 ALL6 / ALL7 上掉到 2–5/9；kS off 全部 6/9（post 无改善）——
  post 的增益主要来自「≥k 个宏观闸门同时看多时不开新空」，深历史的增益主要来自拦多。
- 安慰剂（投票掩码整体平移 ±180 天 / +365 天）：先验 0–1/9、回退 0–2/9、kS1 0–2/9，post 全部明显差于基线 → 真实时序信息。
- 未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI）两所：先验 pre +76.6% vs +22.6%（OKX）、+74.8% vs +20.5%（Gate），post +8.7 vs +3.3、+22.4 vs +16.4，月 5/1；
  kS1 post +21.0 vs +3.3、+26.7 vs +16.4，月 8/1、7/2；压力费同号。
- d7_noBNB：先验 post +58.13 vs +50.76（月 3/2）；kS1 +65.25（月 4/5）。

## 结论
- **强观察，不改默认。** 先验 9/9、深未见两所大幅更好、压力费与 new8 都成立、安慰剂远差；但先验 post 只 3/2 个月不同（< 6/9）。
  非先验 kL2 kS1 满足两所 ≥6/9 月，但是看结果后挑的；且所有成员闸门本身都是在同一深 / 调参窗里挑出来的（深未见对成员并非完全未见）→ 不能据此改默认。
- 代码：新增可选 `macro_vote_enabled`（默认 False）、`macro_vote_kl` / `macro_vote_ks`（默认 2 / 2，0 = 该方向不拦），回测 `qtw/backtest.py` 与引擎 `qtw/engine.py` 同口径；
  环境变量 `QTW_MACRO_VOTE="kl,ks"` 强制开启；测试 `tests/test_macro_vote.py`（全套 592 通过）。默认关闭，对现有账本零影响。
- 纸面：新开 8806 `paper-macrovote`（1000U、仅纸面、实盘强制关），开启 custody / cryptoeq / usd / mof / cp / backstop + `QTW_MACRO_VOTE=2,2`（先验）。
- 勿重测：不要用换 k、换成员集合、换某个成员的参数、改加权票、改成「拦多 / 拦空分开调」的方式重测本族；升级只看 8806 前向。
- CSV（不入库）：`output/research_macro_strong_watch_gate_vote_4h.csv`（+ `_parity` / `_supp` / `_stress` / `_new8`）；脚本 `scratch/mgvote4h/{gates,run,new8,parity_native}.py`。
