# 长线组合：三个弱观察市场结构闸门（levtok 8802 / voldom 8803 / volfb 8804）叠加 / 2-of-3 投票 / 闸门改持仓过滤 → 默认 #1 4h（2026-11-28 ~08:57–09:10 PST，研究 + 代码；先验 MAJ2_entry 弱观察 → 新纸面 8805 paper-gatevote，不改默认）

## 查重
`docs/STRATEGY_FORMULAS.md`（含轮换记录）、`docs/*.md`（220 篇）、`output/research_*.csv` 文件名、`scratch/` 目录、`scratch/ROTATION_LOCK.txt`、`output/paper_candidates_log.csv` 检索 stack / 叠加 / combination / vote / 投票 / gate-as-exit / 闸门离场：已有组合 `strong_watch_stack_10_12_13`、`strong_watch_stack_eth_regime_crowd_es`、`watchlist_stack_elder_liquidity`、`watchlist_stack_ls_parity`、`sizing_stack_crowd_es` 全是别的分量；voldom（8803）与 volfb（8804）都是 2026-11-28 当天新建，从未与彼此或 levtok（8802）组合；「入场闸门改成持仓过滤（被拦方向直接平仓）」只对 BTC SMA 体制线测过（`btc_regime_exit`）。

## 公式
三个已在生产代码里的默认关闭闸门（回测 / 引擎同一 `block_mask`），每根信号 K 线给 (拦多, 拦空)：
- **V** `voldom_gate`：7 币池官方永续 4h 成交额中 BTC+ETH 的 180 根占比，在前 1080 根里的分位 p；p ≤ 0.2 拦多、p ≥ 0.8 拦空（contra_both）。
- **F** `volfb_gate`：每币 rho = corr(前一天收益, 随后一天绝对收益路径)，W = 90，540 根分位 p；p ≤ 0.2 拦多、p ≥ 0.8 拦空（align）。
- **L** `levtok_gate`：Gate 官方 BTC3L / BTC3S 日 K 成交额 x = ln(Σ7 3L / Σ7 3S)，flag = x > 90 日均值（日 + 28h 已知）；flag 1 拦空、flag 0 拦多。
- 组合：V、F、L、VF、VL、FL、VFL = 并集（任一拦即拦）；**MAJ2** = 同方向 ≥ 2 个闸门拦才拦（2-of-3 投票）。
- 模式：`entry` = 只拦新开 / 反手（生产语义）；`exit` = 持仓过滤（被拦方向的 #1 信号直接视为空仓 → 下一根开盘平仓，解除后若信号仍在再开）。

## 预注册（看 PnL 前锁定）
`scratch/wwstack4h/PRE_REGISTER.json` sha256 `f5872c24e7266da9d7787f81d7275d8768e1baf23d3e045e6cb709c372e609ec`（2026-11-28 08:58 PST）。16 格 = 8 组合 × 2 模式。先验 `MAJ2_entry`（独立弱信号投票更稳），回退 `VF_entry`。
**选择偏差声明**：V / F / L 三个分量各自是在包含 2026-03 后窗口（且包含深未见段）的网格里事后挑出来的，所以本组合的 post 不是干净样本外；深未见与未调参 new8 只是「较诚实」的检查。

## 数据
官方 OKX（2021-02-22 起）/ Gate（2022-05-03 起）USDT 永续 + 现货 4h K 线至 2026-11-23 04:00 UTC（`scratch/cnmargin4h/deep`）与官方资金费；Gate 官方现货日 K BTC3L_USDT / BTC3S_USDT 2020-02-27 → 2026-11-27（零成交日不用）。同一脚本基线（沿用 btc_volume_dominance / volatility_feedback harness）。真实费率（现货 taker 10、永续 taker 5.1 / maker 2 bps）+ 压力费率（20 / 15.1）。9 段 = OKX d8（2023-02-01 起）、Gate d8（2022-07-01 起）、OKX d7 去 BNB（2022-04-01 起）× 深未见（< 2024-10-21）/ 调参（→ 2026-03-05）/ post（≥ 2026-03-05）。
生产路径一致性：`gate_vote_k=2` + 三闸门开启的原生回测与研究信号路径 MAJ2_entry 在 OKX d8 / Gate d8 上**逐项完全一致**（412 / 479 笔，post +76.05 / +79.94）；VF 并集原生 vs 研究 post 一致、深未见差 0.55 pp（重入细节）。

## 结果（收益% / Sharpe；月 = post 逐月 好/差）
基线：OKX d8 深 +35.14/0.71 · 调参 +85.08/1.47 · post +72.37/2.47；Gate d8 −4.32/0.08 · +84.25/1.46 · +72.80/2.49；OKX d7 +54.92/0.75 · +92.93/1.56 · +60.37/2.32。

| 格 | 9 段 | OKX d8 深 / post | Gate d8 深 / post | 月 OKX / Gate / d7 |
|---|---|---|---|---|
| **先验 MAJ2_entry** | 9/9 | +41.18/0.81 · +76.05/2.61 | +9.66/0.28 · +79.94/2.74 | 4/5 · 5/4 · 3/6 |
| 回退 VF_entry | 7/9 | +33.71/0.70 · +81.69/2.91 | −9.69/−0.02 · +90.43/3.05 | 5/4 · 6/3 · 4/5 |
| VFL_entry（非先验） | 9/9 | +54.21/1.01 · +86.31/3.03 | +18.98/0.41 · +89.56/2.99 | 5/4 · 5/4 · 6/3 |
| VL_entry（非先验） | 9/9 | +59.20/1.07 · +86.31/3.03 | +20.10/0.42 · +89.56/2.99 | 5/4 · 5/4 · 6/3 |
| 单 V / F / L entry（参照） | 7 / 9 / 9 | +31.31 / +42.56 / +61.06 深 | −16.01 / +6.07 / +53.62 深 | — |
| exit 模式 | 1–8/9 | L_exit 1/9、FL_exit 1/9、VL/VFL_exit 4/9（调参段 +12…+17%）、MAJ2_exit 7/9 但 OKX 深 +2.38 | | — |

- 压力费率：MAJ2_entry OKX d8 post +72.33/2.53 vs 基线 +68.03/2.36、Gate +76.50/2.66 vs +68.94/2.39、深未见两所仍更好；VF_entry Gate 深仍更差。
- 邻域（单分量参数移动）：voldom q 0.75 / 0.85、volfb q 0.15 / 0.25、levtok 均线 60 / 120 → 8/9、8/9、9/9、9/9、8/9、8/9，post 两所 +74.3…+82.1，稳定。
- 安慰剂（全部分量掩码一起平移 / 块打乱）：±60 d 1/9、0/9；+180 d 6/9；−120 d 6/9；±365 d 1/9、3/9；5 次 180 根块打乱 2–4/9；post 全部低于真实格（Gate post 19.9…77.1）。
- 未调参 new8（最近 4500 根，2024-11-08 起；pre / post）：OKX 基线 +18.28/0.53 · +9.54/0.65 → MAJ2 +33.65/0.83 · +10.27/0.79（月 7/2）；Gate 基线 +16.39/0.50 · +23.39/1.27 → MAJ2 +34.25/0.86 · +23.41/1.39（月 6/3）；压力费率同向。VFL / VL new8 OKX post +28.25 / +27.06（月 7/2），Gate post 与基线持平。
- 持仓过滤（exit）模式整体更差：被拦方向立刻平仓把趋势中段的利润切掉、换手翻倍（MAJ2_exit 708 vs 412 笔），否决。

## 结论
先验 MAJ2_entry 9/9、深未见两所更好、new8 两所更好、邻域稳定、安慰剂最多 6/9 且 post 全差、压力费率成立；但 2026-03 后逐月 OKX 4/5、Gate 5/4（< 6/9），post 边际只有 +3.7 / +7.1 pp，且三个分量本身含事后选择 → **弱观察（接近强观察），不改默认**。exit 模式否决。
代码：新增可选 `gate_vote_k`（默认 0 = 关闭，各闸门照旧任一触发即拦；k ≥ 1 时已开启的 levtok / voldom / volfb 同方向 ≥ k 票才拦新开仓；回测 `qtw/backtest.py` 与引擎 `qtw/engine.py` 同口径，界面显示「市场结构闸门投票」等待原因；环境变量 `QTW_GATE_VOTE_K`）。新纸面实例 **8805 paper-gatevote**（`data/paper-gatevote/run.sh`：QTW_LEVTOK_GATE=1 QTW_VOLDOM_GATE=1 QTW_VOLFB_GATE=1 QTW_GATE_VOTE_K=2，纸面 only，实盘强制关闭），2026-11-28 09:08 PST 启动即开 8 个空单（三闸门对空方向 0 票；对多方向 volfb + levtok 2 票 → 多单会被拦）。
勿重测：改 k / 换分量参数 / 加权投票 / 换成持仓过滤或减仓 / 加别的弱观察闸门凑票，除非纸面前向 ≥ 6/9 月更好。

## 文件
CSV `output/research_weak_watch_gate_stack_4h.csv`（+ `_new8`）；脚本 `scratch/wwstack4h/run.py`、`new8.py`、`parity.py`；测试 `tests/test_gate_vote.py`。
