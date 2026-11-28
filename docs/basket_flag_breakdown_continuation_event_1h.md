# 短线新族：8 币篮子「旗形」二次破位（急跌 → 部分反弹失败 → 破前低 / 镜像）1h 事件（2026-11-28 ~10:00 PST，研究，不改默认；否决）

## 查重
docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv（1,457 个）：投降反弹（#13/#14 及其 11 个变体）只测「急跌后抄底」；周 / 日 / 月前高前低突破、turtle soup（N 日新高低刺破后收回）、布林带宽压缩后区间突破均已否决；没有「急跌后部分反弹失败、再次跌破摆动低点」的二次破位（bear flag）及其上涨镜像的篮子事件测试。

## 公式
- b_i = 8 币 1h 对数收盘均值。已收盘的第 i 根：L = min(b[i−48..i−1])（位于 j，j ≤ i−3），Hh = max(b[j−24..j−1])，跌幅 Hh−L ≥ ln(1+d)；反弹高点 Mx = max(b[j+1..i−1])，回撤比 ρ = (Mx−L)/(Hh−L) ∈ [r, 1.0)；触发：b_i < L（收盘首次破摆动低点）。上涨镜像（摆动高点、回调失败、破前高）。同一 (j, 方向) 只记一次。
- follow = 顺破位方向（下破做空 / 上破做多）；contra = 反向。下一根开盘入场，持有 H 根 1h，等权 8 币永续，重叠事件跳过。费用 taker 5.1 bps / 边（压力 15.1）+ 官方资金费。
- 预注册 36 格（sha256 `1a83f3fd6d433a524ddde7557755adbbc7a5352eed4273ff203358d5cb7c04dc`，PRE_REGISTER.json，先于任何 PnL）：d {2%, 3.5%, 5%} × r {0.3, 0.5} × {follow, contra} × H {12, 24, 48}。先验 d3.5_r0.5_follow_H24，回退 d2.0_r0.3_follow_H24。

## 数据
OKX 官方 1h USDT 永续默认 8 币（2022-01-29 → 2026-11-27）、OKX 未调参 new8、Gate 官方 1h d8（2025-09-24 →）、OKX / Gate 官方资金费。信号只用 OKX 8 币收盘。分段：train（深度未见 < 2024-10-21）/ test / post（2026-03-05 起）/ Gate 窗口。

## 结果（真实费率，bps / 事件，8 个切片：okx_d8 train/test/post、new8 train/test/post、gate post/窗口）
- 36 格中全 8 切片为正：0 格；最高 6/8（d5.0_r0.5_follow_H48：train +56.2 / test +48.6 / post −156.8，post 仅 6 笔，t −0.9；d3.5_r0.5_contra_H12 等）。
- 先验 d3.5_r0.5_follow_H24：train +40.5 / test −62.2 / post −70.6（n 113 / 72 / 21），2/8，post 月 1/9。
- 回退 d2.0_r0.3_follow_H24：+12.7 / +31.5 / −80.8（n 313 / 172 / 74，t −2.5），4/8，post 月 2/9。
- 顺势（follow）各格 post 多为负（旗形破位后常是反弹而非延续）；contra 格 post 为正但 train 为负且 post 偏牛市段，不稳定（d2.0_r0.5_contra_H24：train −46.5 / test +13.9 / post +105.9），不满足「训练 / 深度未见同向」。
## 结论
**否决**。不进纸面、不加影子子账本、不改默认、无代码改动。
勿重测：换 d / r / H / 方向 / 摆动窗口（48 / 24 根）、单币或 BTC 代替篮子、成交量确认、把它用作 4h 闸门或 #13 离场条件。

CSV：`output/research_basket_flag_breakdown_continuation_event_1h.csv`（不入库）；脚本 scratch/bearflag1h/。
