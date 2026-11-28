# 短线新族：已实现波动率期限结构倒挂（短窗 RV / 长窗 RV）→ 逐币 1h 永续事件（2026-11-28 ~14:30–15:00 PST；否决，仅文档）

## 查重
- 在 `docs/STRATEGY_FORMULAS.md`、`docs/*.md`、`output/research_*.csv`（约 1480 个）、`scratch/ROTATION_LOCK.txt` 中检索：已有"单根 1h σ 冲击"（idiosyncratic shock、thin/thick hour shock、tail kurtosis、篮子 flash crash、15m 影线、微结构 1h 事件）、4h 级 vol-of-vol / VR / 波动聚集闸门，但没有"多根短窗 RV 与前 7 天 RV 之比（期限结构倒挂）× 路径效率"的 1h 事件研究。
- 与已测的区别：触发量是 RV_Ls/RV_168 的比值（多根聚合），并用路径效率（|ΣR|/Σ|r|≥0.5，方向性推进 vs 来回扫）区分"单边冲刺"与"震荡放量"；同脚本基线用单根 σ168 冲击（k=3/4）。
- 诚实说明：与单根 σ 冲击机制相近（都在赌冲击后的反转），所以同脚本基线必须对比。

## 公式（因果，只用已收盘 1h 官方 K 线）
- r_i = ln(C_i/C_{i−1})；RVs = sqrt(mean r² 于 i−Ls+1..i)；RVl = sqrt(mean r² 于 i−Ls−167..i−Ls)；ratio = RVs/RVl。
- R_Ls = Σr（短窗），eff = |R_Ls|/Σ|r|。事件：ratio ≥ k 且（eff 不限 "all" | eff ≥ 0.5 "dir"）。
- 方向：fade = −sign(R_Ls)，follow = +sign(R_Ls)；下一根开盘 taker 进，持有 H 根后开盘 taker 出；同币持仓期内不重叠；扣官方资金费。

## 预注册
- `scratch/voltermsinv1h/PRE_REGISTER.json`，32 格（Ls{6,12}×k{2,3}×eff{all,dir}×{fade,follow}×H{24,48}），sha256 `a200f4925038a107cf1b84442d9cdd360c23fffaebf378f3a58be2ae5331a411`，在任何 PnL 之前写入。
- 先验 `ls6_k3.0_dir_fade_H24`；回退 `ls12_k2.0_dir_fade_H48`；基线 BASE_sig168_k{3,4}_{fade,follow}_H{24,48}。
- 评分：8 个槽（OKX d8 train<2024-10-21 / test / post≥2026-03-05；OKX 未调 new8 train / test / post；Gate d8 post / 全窗）净均值 bps >0 为 1 分，满 8/8 才算可用。

## 数据
官方 OKX 1h USDT 永续 d8 + 未调 new8 深历史（2022-01 → 2026-11-27）、官方 Gate 1h d8（2025-09-24 →）、官方 OKX / Gate 资金费；真实费率 taker 5.1 bps / 边，压力 15.1 bps / 边；无模拟、无回填、无现货替代。

## 结果
- 32 格 + 8 个基线格：**0 格 8/8**，最高 7/8。
- 先验 `ls6_k3.0_dir_fade_H24` 6/8：OKX d8 train +4.9 / test **−37.1** / post +11.1 bps（post t 0.17），Gate post +34.2 但全窗 **−44.5**；new8 +58 / +94 / +88。压力费下 OKX post −8.9。
- 回退 `ls12_k2.0_dir_fade_H48` 3/8：d8 train −73.9、post −8.2。
- 最好 7/8 为非先验 `ls6_k3.0_all_fade_H24`：OKX d8 train +28.4 / test +16.6 / post +2.4（t≈0.05），Gate post +10.9 但全窗 −50.0；压力费 post −17.6 / −9.1 → 不可用。
- 基线：σ168 单根冲击最好 k4 fade H48 6/8（post +40.0 bps、t 1.21），不优于新触发；follow 方向全面为负。
- 现象：未调 new8 上 fade 方向较一致为正，但 d8 与 Gate 全窗不成立，且 n 很小（k3 post n≈78–97），邻域（k2、Ls12、H48）符号翻转，没有可用格，因此未做安慰剂，也不进观察清单。

## 结论
**否决**（先验 6/8、回退 3/8、无 8/8、压力费 post 为负）。无代码 / 默认 / 纸面改动。

## 勿重测
改 Ls（6/12/24）、k（2–4）、效率阈值、长窗 168、H（24/48/72），翻转 fade/follow，用 RV 比值、Parkinson / Garman–Klass 版比值、波动率期限斜率或 vol-of-vol 作 1h 触发，或把该触发搬到篮子 / 15m 层。

- CSV（不入库）：`output/research_vol_term_structure_inversion_event_1h.csv`、`..._scorecard.csv`；脚本 `scratch/voltermsinv1h/{prereg,run,analyze}.py`。
- 下一轮（长线）：见报告。
