# 截面相对成交额排名多空（8 币，1h，持 24/48h）— 否决（2026-11-29）

## 公式
- 数据：OKX 官方 1h USDT 永续深历史 d8（BTC ETH BNB SOL XRP ADA DOGE AVAX，2022-01-29→2026-11-27 19:00 UTC）、未调参 new8（LINK LTC DOT TRX BCH ATOM NEAR UNI）、Gate 官方 1h 永续 d8（2025-09-24→2026-11-27）；官方资金费；成交额 = v×c。无回填、无现货替代。
- rv_i(d) = 过去 W 根（W=24/72）成交额之和 ÷ 其过去 720 根滚动中位数（shift W）；z = ln rv；决策根 d 取 d−1 及以前的信息，在 d 开盘入场、d+H 开盘离场。
- 8 币截面按 z 排名；follow：多 z 最高 k 个、空最低 k 个；fade：反向。多腿 0.5、空腿 0.5（总名义 1），taker 5.1 bps/边（压力 15.1）+ 官方资金费。UTC 决策相位 p∈{0,12}，每 H 小时一次，不重叠。
- 预注册 32 格（W{24,72}×side{follow,fade}×k{2,3}×H{24,48}×相位{0,12}），sha a1d3c27e，PnL 前锁定（scratch/xsvolrank1h/PRE_REGISTER.json）。先验 W24_fade_k3_H24_p0，回退 W24_follow_k3_H24_p0。
- 切段：train（<2024-10-21，未见，仅 OKX）/test（→2026-03-05）/post（2026-03-05→）/gate_window（2025-09-24→）。8 槽 usable：okx_d8 train/test/post、okx_new8 train/test/post、gate_d8 post/gate_window 均值 > 0。
- 安慰剂：每次决策随机置换截面排名（150 次）、相位偏移 ±1/±6h。

## 结果（真实费率）
- 32 格中 8/8 = 0 个，最高 4/8（W72_follow_k2_H48_p12，post t 0.0，月 4/3）。
- 先验 fade_k3_H24：0/8，OKX d8 test −12.9 / post −16.0 bps（post t −4.0），Gate post −10.6；回退 follow_k3_H24：1/8（仅 new8 post +2.9），OKX d8 train −11.7 / test −7.5 / post −4.4。
- 全部 fade 格 OKX d8 post 均值 −17.3 bps（最好 −11.0），follow 格均值 −3.1 bps（最好 +6.7）；follow 毛收益约 +7 bps，低于 10.2 bps 往返 taker 成本。
- 安慰剂：post 上 11/32 格的随机置换分位 ≥80（本身 follow 偏弱正，但净收益为负）。
- 结论：否决。默认 / 纸面 / 代码不变。

## 勿重测
换 W / H / k / 相位 / 方向，或用 maker 限价、换成交量代量（笔数、主动买量、OI）、非等权、改成单币事件等，均视为同族。
CSV：output/research_xs_relative_volume_rank_longshort_1h.csv
