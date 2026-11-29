# 长线新族：美国 CFPB 官方消费者投诉库「Virtual currency」诈骗投诉量体制 → 默认 #1 4h 入场闸门（2026-11-28 ~23:00–23:30 PST；先验否决，先验族内 vcf28_trend_n90_both 强观察 → 可选闸门 + 8808 纸面前向检验，不改默认）

本文件是 docs/STRATEGY_FORMULAS.md 轮换日志同名一节的独立副本（STRATEGY_FORMULAS.md 超过 GitHub 连接器写入上限，只在本地追加）。

## 查重
`docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`（274 个）、`output/research_*.csv`（1,559 个）、`scratch/ROTATION_LOCK.txt` 检索 cfpb / complaint / 投诉 / consumer sentinel：**0 条**。不同于已测的 FTC / IC3 / 链上诈骗（Tornado）、Google / Wikipedia 关注度、交易所用户数（Blockchain.com 钱包）、FINRA 美股融资、各类宏观闸门——这是「美国散户在加密产品上受骗 / 服务失灵」的官方投诉量。

## 数据（全部官方，不编造、不插值、不回补）
- CFPB Consumer Complaint Database 官方全量文件 `files.consumerfinance.gov/ccdb/complaints.csv.zip`（last-modified 2026-11-28 10:17:55 GMT，sha256 `3198e6ae…61cbe`，存 `scratch/cfpbcrypto4h/SOURCE_SHA256.txt`），共 1,951 万条投诉；只取 `Sub-product == "Virtual currency"`（2017-04-24 起，共 22,993 条，其中 Issue = "Fraud or scam" 7,833 条），按 `Date received`（UTC 日）计数，无投诉日记 0。
- 官方 API CSV 导出（`search/api/v1/?format=csv&product=Money transfer, virtual currency, or money service•Virtual currency`）最近 400 天与全量文件**逐日完全一致**（0 天不同），实盘用 API。
- 可用时点：`date_received + 31 天 00:00 UTC`（CFPB 在企业回复或 15 天后公布；没有逐日公布时点 / vintage 库，故保守滞后一倍；残余的「晚公布」偏差在文档中注明）。
- 官方日表 `output/cfpb_crypto_complaints_daily.csv`（不入库）。最新已知日 2026-10-29：28 日诈骗投诉 128 条 > 90 日均值 119.9 → flag 1（拦新开多）。
- 价格：官方 OKX / Gate 4h 现货 + USDT 永续深缓存，官方资金费；实费 perp maker 2 / taker 5.1 bps（现货 10），压力 perp 15.1 / spot 20 bps。同脚本基线 = 默认 #1（MA 50/150 4h）。

## 公式与预注册
序列：`vc28` = 28 日 VC 投诉和；`vcf28` = 28 日 VC「Fraud or scam」投诉和；`fshare28 = vcf28 / vc28`。
flag = 1：`trend_n{90,180}` x > 其 n 日均值；`chg_n{30,90}` x − x(n 天前) > 0；`z365gt1` 365 日 z > 1。
3 序列 × 5 形式 × 5 侧（long_off / short_off / both / contra_both / cap_short_off；只拦新开 / 反手，已有同向仓不动）= **75 格**，任何 PnL 前 23:02 PST 锁定 `scratch/cfpbcrypto4h/PRE_REGISTER.json`，sha256 `185f951caf70967aa382594f396804fef504a9c82fce867c697b553ef895d19a`。
经济先验：投诉潮 = 散户受骗 / 交易所服务失灵，历史上滞后于散户狂热顶部 → risk-off → `long_off` / `both`（先验族 = vc28 / vcf28 × long_off / both）；指定先验格 `vc28_trend_n90_long_off`，回退 `vcf28_trend_n90_long_off`。安慰剂 = 时间平移 ±30 / ±90 / +180 / −120 / +365 / −119 天。判定：9 片 Sharpe（深未见 <2024-10-21 / tune → 2026-03-05 / post → 2026-11-14 × OKX d8 2023-02→、Gate d8 2022-07→、OKX d7 无 BNB 2022-04→）+ 未调参 new8 + post 月份 ≥6/9 两所更好才改默认。

## 结果（收益 % / 夏普；基线 OKX d8 深 +35.14 / 0.71、tune +85.08 / 1.47、post +59.90 / 2.23；Gate d8 深 −3.63 / 0.09、tune +84.25 / 1.46、post +60.32 / 2.25；OKX d7 深 +54.92 / 0.75、tune +92.93 / 1.56、post +50.76 / 2.10）
- 指定先验 `vc28_trend_n90_long_off`：**4/9**，tune 三片大幅变差（OKX +54.04 / 1.17）→ **否决**。回退 `vcf28_trend_n90_long_off` 6/9，深未见大幅更好（OKX +81.47 / 1.31、Gate +39.25 / 0.64、d7 +107.13 / 1.19），但 post 与基线逐值相同（post 段默认几乎全是空单，不拦）→ 不单独采纳。
- **先验族内最好 `vcf28_trend_n90_both`（诈骗投诉 28 日和 > 90 日均值拦新开多，否则拦新开空）：9/9**
  - OKX d8：深 **+67.24 / 1.32**（回撤 −27.4 vs −28.7）、tune +82.74 / **1.69**、post **+69.39 / 2.51**（月份 3/3）
  - Gate d8：深 **+30.38 / 0.61**（回撤 −27.3 vs −36.5）、tune +74.10 / **1.59**、post **+69.87 / 2.53**（月份 3/3）
  - OKX d7：深 +54.91 / **0.91**（回撤 −23.7 vs −26.9）、tune +97.96 / 1.89、post +59.42 / 2.40（月份 2/4）
  - 压力费：OKX 深 +57.64 / 1.19 vs +24.67 / 0.56、post +66.34 vs +55.94；Gate 深 +20.74 vs −13.77、post +66.84 vs +56.78；d7 post +56.99 vs +47.59。
  - 未调参 new8（2024-12 起，两所）：OKX pre +20.04 / 0.68 vs +18.94 / 0.59、post +6.46 / 0.51 vs +3.26 / 0.28（4/2）；Gate pre +20.68 / 0.70 vs +16.89 / 0.56、post +19.32 / 1.19 vs +16.36 / 1.00（4/2）；压力费同向。
  - 安慰剂（8 个时间平移）：全部 ≤2/9，post 全部大幅变差（+43.2 → −5.5）；真实对齐唯一 9/9。
  - 邻域：n75 9/9（OKX 深 +91.77 / 1.54），n105 8/9，n120 6/9，n60 5/9；**n150 4/9、n240 3/9、n365 深未见崩**；换序列 vc28_trend_n90_both 7/9（post +71.8 / +72.6，月份 7/1，深未见更差），fshare28 3/9。
  - 弱点：tune 段收益略低（OKX +82.74 vs +85.08、Gate +74.10 vs +84.25，只是夏普更高）；post 逐月只有 3/3（未达 ≥6/9 默认门槛）；邻域 n≥150 深未见崩。
  - 引擎同函数回测（`qtw/cfpb_gate.block_mask` 注入官方日数）：tune / post 与研究逐值相同；深未见 OKX +69.75 / 1.36、Gate +32.33 / 0.64（研究 +67.24 / +30.38，差异来自研究 hook「同向持仓延续」与引擎逐根拦截的细微口径差，方向一致）。
- CSV（不入库）：`output/research_cfpb_crypto_complaints_gate_4h.csv`（主表 75 格 + 先验安慰剂 + 邻域 + 压力费）、`_new8.csv`、`_placebo.csv`（vcf28_trend_n90_both 时移安慰剂 + n75 / n105）。

## 结论
指定先验 **否决**；先验族内 `vcf28_trend_n90_both` **强观察**（9/9、压力费、未调参 new8 两所、8 个时移安慰剂全输、窄邻域稳），但 post 逐月 3/3、宽邻域崩 → **不改默认**。
代码：新增可选闸门 `qtw/cfpb_gate.py`（默认关；回测 `run_backtest(cfpb_data=…)` 与引擎同一函数；设置 `cfpb_gate_enabled / cfpb_gate_window=28 / cfpb_gate_trend_n=90 / cfpb_gate_stale_days=10`；环境变量 `QTW_CFPB_GATE=1` 强制开启；取不到 / 过旧时失败开放），测试 `tests/test_cfpb_gate.py`，全量 632 测试通过。
纸面：新开 **8808 `data/paper-cfpb`**（1000U，默认 #1 + `QTW_CFPB_GATE=1`，live 强制关）；2026-11-28 23:19 PST 启动按默认信号开 8 个永续空单（BTC / ETH / BNB / SOL / XRP / ADA / DOGE / AVAX，与 8788 同向；当前 flag 1 只拦多）。8788 / 8789 / 8792 未动。
**勿重测**：改 window（28）/ n / z 阈值 / 侧 / 滞后，在 vc / fraud / share / 其他 Issue（Other transaction problem、Money not available）之间换或合成，改按公司（Coinbase / Block 等）或州拆分，换 FTC Consumer Sentinel / IC3 / 其他投诉源，或做 1h 投诉突发事件来重开「CFPB 加密投诉量体制」族。只能用 8808 的前向纸面数据（2026-11-28 起）复核 `vcf28_trend_n90_both`。
