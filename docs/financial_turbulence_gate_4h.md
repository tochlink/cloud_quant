# 金融动荡指数（Kritzman-Li 马氏距离）→ 默认 #1 4h 入场闸门（2026-11-28 08:30 PST，研究，否决，不改默认）

## 查重
`docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、1,449 个 `output/research_*.csv` 文件名、`/workspace/scratch` 目录名、`scratch/ROTATION_LOCK.txt` 检索 `turbulence / mahalanobis / Kritzman / Kinlaw / correlation surprise / 动荡 / 马氏 / 湍流`：唯一命中是已关闭的吸收比率（Absorption Ratio，Kritzman 2011，PCA 第一因子占比），没有动荡指数测试。区别于：吸收比率（集中度）、成对相关骤升（平均相关水平）、尾部相依（极端分位联合发生）、截面离散度（1h）、单币波动闸门 / 波动目标（只有对角线幅度）、高阶矩（单变量）。本轮另筛掉：峰度（高阶矩族已测）、二阶加速度（已测）、金银比（勿重测覆盖）、新高新低广度（breadth 族）。

## 公式（因果，收盘可知，与均线信号同一时刻，下根开盘执行）
- r_t = 本书币池（d8 或 d7_noBNB；new8 用 new8 自身）官方永续 4h 对数收益向量（k 币）。
- μ、Σ = 前 W 根（不含 t）的均值与协方差，Σ += 1e-6·tr(Σ)/k·I；d_t = (r_t−μ)ᵀ Σ⁻¹ (r_t−μ) / k。
- T_t = 近 S 根 d 的均值；p_t = 前 540 根（90 天）T 中严格小于 T_t 的比例。任一币缺历史 → NaN → 不拦。
- hi_off：p ≥ q 时拦新开 / 反手（both 两侧，long 只拦新开多）；lo_off：p ≤ q 时拦（平静期防来回打脸）。已有同向持仓、止损、离场、仓位不变。

## 预注册（看 PnL 前锁定）
`scratch/turb4h/PRE_REGISTER.json` sha256 `2033596a2ac6354f953047b43a853a26f74a700d6e635ab5bd49ac0df6566569`。36 格：W {180, 540} × S {1, 6, 18} × {hi_off q 0.8/0.9 × both/long, lo_off q 0.2/0.3}。先验 `tb_W540_S6_hi_off_q0.9_both`，回退 `tb_W540_S18_hi_off_q0.8_long`。

## 数据
官方 OKX / Gate USDT 永续 + 现货 4h K 线（`scratch/cnmargin4h/deep`，至 2026-11-23 04:00 UTC，默认 #1 用现货+永续合成信号）与官方资金费；new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI）用 qtw 官方缓存最近 4500 根（2024-11-08 → 2026-11-28 12:00 UTC）。OKX d8 八币全齐自 2022-12-23，W540 的动荡分位自 2023-06-22 起有效（深未见段前约 4.5 个月不拦，与基线相同）。费用：真实（永续 taker 5.1 / maker 2 bps，现货 10）+ 压力（永续 15.1 / 现货 20）。

## 结果（同脚本基线；深未见 <2024-10-21 / 调参段 / 2026-03-05 后）
基线：OKX d8 +35.14%/0.71 · +85.08%/1.47 · +72.37%/2.47；Gate d8 −4.32%/0.08 · +84.25%/1.46 · +72.80%/2.49；OKX d7 +54.92%/0.75 · +92.93%/1.56 · +60.37%/2.32。
- 先验 W540 S6 hi_off q0.9 both：**1/9**。OKX post +57.58%/2.14（月 1/6），Gate +59.41%/2.19（1/5），深未见 OKX +22.89%/0.54、Gate −19.21%/−0.16，全面更差。
- 回退 W540 S18 hi_off q0.8 long：**0/9**。post OKX +55.54% / Gate +56.47%（月 1/3），深未见 +7.90% / −22.18%。
- 最好的非先验 W540 S18 lo_off q0.2 both：7/9（深未见与调参段两所更好），但 post OKX +51.75%/1.99、Gate +57.44%/2.11，月 3/6 · 3/6，比基线少 15–21 个点；邻域 W90/360/720、q0.15/0.25 只有 0–2/3 胜、post 全部 −12…−38 点。
- 安慰剂（锚 W540 S1 hi_off q0.8 long，6/9、post 两所月 1/3）：时移 +60d 达 7/9，−120d / shuf2 6/9，13 个安慰剂 1–7/9，真实格不突出。
- 压力费：先验 post OKX +53.85%/2.03 vs +68.03%/2.36，Gate +55.62%/2.09 vs +68.94%/2.39；lo_off 最佳格 post 同样更差。
- new8 未调参：先验 OKX post +18.17%/1.11 vs +9.54%/0.65（月 6/1），Gate +25.81%/1.40 vs +23.39%/1.27（5/3）；但主币池 9 段 1/9、深未见两所变差，单一 new8 样本（valid 仅约 2025-06 起）不足以支持。
- 拦截占比与分位定义一致（q0.8 ≈20%、q0.9 ≈10% 的 bar），三段稳定，不是触发过少。

## 结论
**否决**。不改默认、不加可选参数、不加模拟盘、无代码改动。动荡期（高马氏距离）拦开仓恰好拦掉了趋势起点（大的多元异常移动往往就是新趋势的第一根），post 两所全线变差；平静期拦截（lo_off）只在 2026-03 之前有效，post 失效且邻域塌。

## 勿重测（never retest via）
不要通过改 W / S / q / 分位窗 / 两侧或单侧 / 方向来重测本族；不要换「correlation surprise」（动荡 ÷ 对角幅度）、只用对角线的幅度动荡、收缩协方差（Ledoit-Wolf）/ EWMA 协方差 / 稳健协方差（MCD）、主成分残差动荡、加入 BTC 或 new8 / 16 币扩池、换 1d / 1h / 15m 周期、换成仓位缩放（按 T 降杠杆）或离场触发（动荡超阈平仓）重测同一「多元收益异常度 → 趋势可靠性」机制；也不要把动荡指数改成 1h 冲击事件（cs_dispersion 勿重测已覆盖）。

## 文件
- CSV：`output/research_financial_turbulence_gate_4h.csv`（36 格 + 13 安慰剂 + 5 邻域 + 压力费行）、`output/research_financial_turbulence_gate_4h_new8.csv`。
- 脚本：`scratch/turb4h/{mkpre.py, run.py, stress.py, new8.py}`（未推送）。
- 下一轮（长线）：候选需另行查重——如官方 OKX 期权成交 / 持仓的 put-call 偏斜（先查 Deribit / cboe putcall 勿重测范围），或默认 #1 的「信号翻转频率（单位时间均线交叉次数）」入场闸门（先查 chop / whipsaw / efficiency_ratio 勿重测）。
