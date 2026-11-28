# 长线新族：资金费拥挤度条件化初始止损宽度 → 默认 #1 4h（2026-11-28 ~14:50–15:05 PST；否决，仅文档）

## 查重
`docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、`output/research_*.csv` 文件名、`scratch/ROTATION_LOCK.txt`、`scratch/ltdedupe_20261128/DEDUPE.md` 检索
「资金费 / funding / 拥挤 / crowd / carry」×「止损 / stop」：0 条。已测且不同：资金费成本仓位、资金费成本感知离场（平仓 / 减半）、资金费动量入场闸门、
资金费 carry 策略、同侧拥挤上限（#10）；止损宽度族已测的条件变量为波动分位、效率比、BTC 体制、MAE 自校准、逐币滚动选倍数、持仓时间、多空分开倍数——
从未用持仓方向上的资金费拥挤度决定止损宽度。（记忆 recall 工具本轮不可用，未检索记忆库。）本轮另查到并放弃的候选：Arms TRIN（与 1h 量价相关闸门同机制）、
均线带排列（= 均线周期集成「全体一致」）、锚定 VWAP（11-23 已测）。

## 公式（因果；PRE_REGISTER.json sha256 `e7889f04…c842`，24 格，看任何 PnL 前锁定）
- 入场信号、离场、调仓、BTC 体制闸门全部不变；只改**新开仓的初始 ATR 止损倍数** m（默认 2.0）。
- carry_D = Σ{本所官方已结算资金费率，结算时刻 ∈ [t − D 天, t)} / D（bps/日），t = 入场 K 线开盘；x = carry_D − 3（0.01%/8h 利息基准）；crowd = d·x（d = +1 多 / −1 空，>0 = 该方向在付费）。
- crowd ≥ θ → 拥挤；crowd ≤ −θ → 逆拥挤。tight：拥挤 m = 2(1−a)；wide：逆拥挤 m = 2(1+a)；both：两者；mirror：反向（拥挤放宽、逆拥挤收紧）。a = 0.25。
- 单笔风险口径不变（引擎原生：名义 = 权益 × 风险 / 止损距离，受单币权重上限约束）。
- 网格 D{3, 7, 14} × θ{3, 6} × 模式{tight, wide, both, mirror}；先验 `fs_D7_th3.0_both`，回退 `fs_D14_th6.0_tight`。

## 数据
官方 OKX / Gate USDT 永续（+ 现货 BTC 体制线）4h 深历史（OKX d8 2023-02 起、Gate d8 2022-07 起、OKX d7_noBNB 2022-04 起，至 2026-11-23）；
信号用本所官方资金费（OKX `okx_funding_history_official_deep.csv` 2022-01 起，Gate `gate_funding_history_long.csv`）；记账资金费与同脚本基线相同。
未调参 new8（OKX / Gate 各 4500 根）。真实费率 + 压力费（现货 20 / 永续 15.1 bps）。分段 deep_unseen → 2024-10-21、tune_pre → 2026-03-05、post 之后。

## 结果（`output/research_funding_crowding_stop_width_4h.csv`；`_supp.csv` 安慰剂 / 邻域；`_new8.csv`）
- 同脚本基线 post：OKX d8 +72.37% / Sharpe 2.47，Gate d8 +72.80% / 2.49，OKX d7 +60.37% / 2.32（与前几轮基线逐位一致）。
- 先验 fs_D7_th3.0_both **2/9**：tune_pre 三套 −17.7 / −21.4 / −25.8 pp，deep 三套全负；post OKX +72.56（+0.19，月 4/3），Gate +67.86（−4.94，月 3/3）。
- 回退 fs_D14_th6.0_tight **1/9**：只改 43 笔，post 与基线相同。
- 全 24 格最高 3/9（D14_th3 tight / both、D3_th6 tight / both 等），均为 post ±0.5 pp 内、tune 大亏；mirror 全面伤 deep。收紧拥挤方止损 = 更大名义 + 更早被扫，调参窗显著变差。
- 安慰剂：carry 平移 +365 天 5/9、跨币轮换 3/9 ≥ 真实先验 2/9；邻域 a0.15/0.35、θ1.5/4.5、D5/10 最多 4/9，tune 全部 −41 ~ −96 pp。
- new8（事后参考）：先验 post 两所更好（OKX +13.45 vs +9.54，Gate +27.77 vs +23.39，月 9/0），但 pre 更差（OKX +14.33 vs +22.63），压力费同向；不足以抵消默认 8 币的失败。

## 结论
否决。不改默认、不加参数、无代码 / 纸面改动。

## 勿重测
改 D / θ / a / 模式 / 基准 3 bps，换成资金费 z 分数或分位、OI 或多空比拥挤度、只对多或只对空、用持仓中动态重设止损、换 MAE / 追踪止损宽度，或把拥挤度条件化到止盈 / 保本。
脚本 `scratch/fundstop4h/{mkpre,run,new8}.py`。
