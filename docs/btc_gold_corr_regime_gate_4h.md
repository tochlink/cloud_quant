# 长线新族：BTC × 黄金（OKX 官方 XAUT-USDT）日收益滚动相关体制 → 默认 #1 4h 入场闸门（2026-11-28 ~20:05–20:30 PST；先验否决，非先验弱观察 → 可选闸门 + 8807 纸面前向检验）

## 查重 / 换题
- 原定候选「OKX 已上市永续数 90 日增速」= **重复**：`perp_listing_pace_gate_4h`（2026-11-21，两套独立预注册均否决，勿重测清单含改窗口 / 形式 / 侧 / 换所 / 含已下架 OKX 数据）；且 OKX `public/instruments` 只有现存合约、没有已下架历史，到不了 2024-10-21 之前的深未见段 → 不跑。
- 检索 `docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`（262 篇）、1,537 个 `output/research_*.csv`、`scratch/ROTATION_LOCK.txt`：黄金 / XAU / XAUT + 相关 / correlation / 耦合 0 条测试。已测且不同：黄金 / BTC **相对强弱**闸门（2026-11-12，否决）、XAUT 1h 价格冲击、黄金永续第 9 品种、GLD 持仓、代币化黄金供给、外管局黄金储备、铜金比、BTC–纳指相关（勿重测只覆盖美股指数 / 窗口）、股债相关。本族看的是 BTC 与黄金**联动程度**的体制，不是谁更强。

## 数据（只用官方，不编造、不插值、不回补）
- OKX 官方 `/api/v5/market/history-candles` `bar=1Dutc`，只取 `confirm=1`：XAUT-USDT 现货 2022-07-19 → 2026-11-28（1,594 天，0 缺日；零收益日 0.5%，日成交中位约 17.9 万 USDT），BTC-USDT 现货。
- `rho_W` = 最近 W 日 BTC 与 XAUT 日对数收益的 Pearson 相关；日 d 值 d+1 00:00 UTC（日 K 收盘）起使用，前推到 4h 信号 K 线开盘时间。表：`output/btc_gold_corr_official_daily.csv`。
- 相关分布：深段 rho60 均值 0.14，post（2026-03-05 →）均值 0.48、全程 > 0（水平类形式在 post 几乎恒为 1，不平稳）。

## 公式（75 格，PnL 前锁定，`scratch/btcgoldcorr4h/PRE_REGISTER.json` sha256 `ad6fb123…c313`，文件时间 20:10:46 PST；JSON 内 locked_at 误写为 20:40，未改动以保持哈希）
- 序列 rho30 / rho60 / rho90；形式 `gt0`、`gt0.25`（rho > k）、`trend_n90` / `trend_n180`（rho > 自身 n 日均值）、`z365gt1`；侧 long_off / short_off / both / contra_both / cap_short_off（只拦新开仓，持仓 / 止损 / 离场不变）。
- 经济先验：联动升高 = 「数字黄金 / 货币贬值对冲」叙事 → 不做空。**先验 `rho60_trend_n180_cap_short_off`**，回退 `rho90_gt0.25_cap_short_off`。
- 框架：同脚本默认 #1（MA 50/150 4h）基线，OKX d8（2023-02→）、Gate d8（2022-07→）、OKX d7_noBNB；deep_unseen < 2024-10-21、tune → 2026-03-05、post → 2026-11-14；官方资金费；永续吃单 5.1 / 挂单 2 bps，压力 20 / 15.1 bps；9 格 Sharpe 计分；8 个平移安慰剂；邻域；未调参 new8。

## 结果（真实费；收益 % / Sharpe；月份 = post 更好 / 更差）
| 格 | 场所 | deep_unseen | tune_pre | post | 月份 | 9 格 |
|---|---|---|---|---|---|---|
| 基线 | OKX d8 | +35.14 / 0.71 | +85.08 / 1.47 | +59.90 / 2.23 | — | — |
| 基线 | Gate d8 | −3.63 / 0.09 | +84.25 / 1.46 | +60.32 / 2.25 | — | — |
| 基线 | OKX d7 | +54.92 / 0.75 | +92.93 / 1.56 | +50.76 / 2.10 | — | — |
| **先验** rho60_trend_n180_cap_short_off | OKX d8 | +32.33 / 0.71 | +95.73 / 1.69 | **+6.18 / 0.49** | 3 / 6 | 1/9 |
| 先验 | Gate d8 | −3.40 / 0.08 | +101.71 / 1.73 | **+6.75 / 0.53** | 3 / 6 | |
| 回退 rho90_gt0.25_cap_short_off | OKX / Gate d8 | 0.85 / 0.12 | 1.51 / 1.50 | +18.77 / +19.08 | 4 / 5 | 6/9 |
| 9/9 rho60_trend_n90_cap_short_off | OKX / Gate d8 | +53.0 / +4.1 | +94.2 / +99.8 | +60.84 / +61.97 | 2 / 7 | 9/9（post 边际 +1 pp，月份 2/7） |
| **非先验 rho90_trend_n90_cap_short_off** | OKX d8 | +41.83 / 0.85 | +80.56 / 1.51 | **+78.05 / 2.85** | **6 / 3** | 7/9 |
| 同上 | Gate d8 | −0.71 / 0.12 | +86.30 / 1.56 | **+78.52 / 2.86** | **6 / 3** | |
| 同上 | OKX d7 | +50.73 / 0.74 | +80.35 / 1.54 | +68.27 / 2.75 | 6 / 3 | |

- 75 格胜场分布：9/9 1 格、7/9 1 格、6/9 14 格（多数是 post 崩掉的 long_off / 水平类），其余 ≤ 5/9。
- 压力费：rho90_trend_n90 post OKX +75.79 / 2.79 vs 基线 +55.94 / 2.12，Gate +76.32 / 2.81 vs +56.78 / 2.15，月份 6/3；深未见压力下 OKX 0.71 vs 0.56、Gate −0.02 vs −0.07。
- 先验邻域（预注册，锚 9/9 格 rho60_trend_n90）：n60 post +5.73、n120 +4.87 → 崩。
- 补充（事后、已标注，`_supp.csv`）rho90_trend_n90 邻域：n45 +72.7 / n60 +68.8 / n75 +78.1 / n120 +78.1 / n150 +76.7（OKX post；Gate 同号，月份 6/2–7/2），n180 掉到 +41.0；8 个平移安慰剂 post 全部低于真实（最高 −120d +60.7、−119d +60.3，±30d +25.7 / +28.3，+90d +7.1，+180d +5.4）。
- 未调参 new8（各所最近 4,500 根，pre = 首根 → 2026-03-05）：OKX pre 0.62 vs 0.59、post +14.91 / 1.23 vs +3.26 / 0.28（月份 5/3）；Gate pre 0.61 vs 0.56、post +28.97 / 1.84 vs +16.36 / 1.00（4/3）；压力费同向；先验在 new8 post 两所为负；−120d 安慰剂更差。

## 结论
- **先验否决**（1/9，post 两所 −54 pp）；回退 post −41 pp 否决。
- `rho90_trend_n90_cap_short_off` 是 75 格中事后挑出的非先验格：post 两所 +18 pp、逐月 6/3（达到 ≥6/9）、压力费保持、rho90 内 n45–150 稳定、安慰剂全更差、new8 不变差；但（1）深未见边际很薄（Sharpe +0.14 / +0.03，d7 −0.01）；（2）**换 W=60 同形式就崩**（rho60_trend_n60/n120 post +5%），W 邻域不稳；（3）预注册先验同侧同族却大幅失败。→ **弱观察，不改默认**。
- 代码（commit https://github.com/tochlink/cloud_quant/commit/2b3265f513e829a84a10c156693e1ae39b3e2628）：新增可选闸门 `qtw/btcgold_gate.py`（`btcgold_gate_enabled` 默认关，`btcgold_gate_corr_w` 90 / `btcgold_gate_trend_n` 90 / `btcgold_gate_stale_days` 3），回测（`run_backtest(..., btcgold_data=)`，并入 DBS）与引擎同一函数，失败开放；与研究脚本三套逐笔一致（OKX d8 333 笔 post +78.05 / 2.85，Gate d8 418 笔 +78.52 / 2.86，d7 430 笔 +68.27 / 2.75）。测试 `tests/test_btcgold_gate.py`（8 个），全套 619 passed。
- 纸面：新开 8807 `data/paper-btcgold`（1000U，默认 #1 + `QTW_BTCGOLD_GATE=1`，live 强制关）。当前 rho90 0.4985 < 90 日均值 0.5534 → flag 0，不拦；启动时按默认信号开 8 个空单（与 8788 同向）。8788 / 8789 / 8792 未动。

## 勿重测（never retest by…）
不要用改 W（30 / 60 / 90 / 120）/ 均线 n / 阈值 k / z 窗 / 侧 / 滞后的方式重测本族；不要把黄金换成 PAXG、Gate XAUT、XAU 永续、COMEX / LBMA 金价、白银 / 铂金，也不要换成 BTC 对其他避险资产（美债、日元、瑞郎）的相关，或改用下行相关 / 尾部相关 / beta / 协整代替 Pearson 相关；不要把它做成 1h「相关突变」事件。只能用 8807 的前向纸面数据（2026-11-28 起）复核 rho90_trend_n90_cap_short_off。

## 文件
- `output/btc_gold_corr_official_daily.csv`、`output/research_btc_gold_corr_regime_gate_4h.csv`、`_supp.csv`、`_new8.csv`（均不入库）。
- 脚本：`scratch/btcgoldcorr4h/{fetch,build,run,supp,new8,parity}.py`、`PRE_REGISTER.json(.sha256)`、`run.log` / `supp.log` / `new8.log` / `pytest_full.log`（不推送）。
- 下一轮（短线）：见 STRATEGY_FORMULAS 轮换记录。
