# Cold-start portfolio-vol k seed (4h, default #1) — WATCH, flag default-off

2026-11-30 ~01:05–01:40 PST. Code: optional `strategy.port_vol_cold_seed` (default **False**; env
`QTW_PORT_VOL_COLD_SEED=1`), `qtw/engine.cold_vol_seed` / `cold_seed_tail`, tests `tests/test_port_vol_cold_seed.py`.
Results (local only): `output/research_coldstart_volk_seed_4h.csv` (score), `_months.csv`, `_rows.csv` (23,470 per-start rows).

## Problem
Default `port_vol_target = 0.30`, `port_vol_lookback = 180`: k = min(1, 0.30 / σ_ann(last 180 4h bar-close equity returns)),
k multiplies `max_risk_per_trade` and `max_weight_per_name`. With < 181 own bar-close equities k = 1. A continuously running
backtest has k ≈ 0.80 now (2026-11-30 08:00 UTC bar, OKX), so every cold-started paper book runs ≈ 1.25× the backtest's
caps for its first 30 days (found in docs/paper_warm_start_4h.md; warm-start books already seed the history).

## Formula (flag on)
own = book's bar-close equities (warm-start seed first, if any). If len(own) < L + 1 (L = 180):
curve = same-code continuous backtest bar-close equities (`warmstart.backtest_state`, 3000 bars, flag forced off inside);
seed = curve[:-len(own)][-(L + 1 − len(own)):] scaled so seed[-1] = own[0] (or current equity if own is empty);
k = port_vol_factor(seed + own). Only k changes; no orders, no DB writes; one backtest per bar per config (memory cache;
on failure k falls back to the old rule). Once the book has 181 own bars the flag has no effect.
Real-data check (copy of 8788 DB, official OKX, 01:35 PST): own 95 bars, k off 1.000, k on 0.756, backtest k 0.801.

## Study (pre-registered `scratch/coldk4h/PRE_REGISTER.json` before any PnL)
Default #1 (exact stored config of paper-default), official OKX/Gate 4h perp+spot + official funding, taker 5.1 bps
(stress 15.1/20). Cold start every 12 bars (OKX 610 starts 2023-07→, Gate 729 starts 2022-11→; untuned new8 starts
2024-12→), positions opened cold (current price, new 2×ATR stops) in every cell; 30/60/90-day windows; paired vs A_cold.
Cells: A_cold (k = 1, current), **E_kseed** (prior = flag), E_kfix 0.70/0.80/0.90 (fixed k until 181 own bars),
placebos P_shift540 / P_shift1080 (seed from 90 / 180 days earlier).

| set | split | Δret30 pp | ΔSharpe30 | ΔmaxDD30 pp (+ = shallower) | fidelity gain pp (|ret−running bt|) | post months Sharpe better |
|---|---|---|---|---|---|---|
| OKX d8 | all (595) | −0.12 | +0.130 | +1.22 | +0.64 | |
| OKX d8 | unseen <2024-10-21 (226) | +0.19 | +0.141 | +1.29 | +0.51 | |
| OKX d8 | post ≥2026-03-05 (119) | −0.37 | +0.045 | +0.64 | +0.35 | 5/8 (Mar–Apr ≈ 0: k = 1 anyway) |
| Gate d8 | all (714) | +0.07 | +0.122 | +1.07 | +0.54 | |
| Gate d8 | unseen (347) | +0.36 | +0.103 | +0.99 | +0.33 | |
| Gate d8 | post (117) | −0.13 | +0.071 | +0.61 | +0.21 | 5/8 |
| OKX new8 | post (120) | −0.34 | −0.016 | +0.29 | +0.36 | 3/8 |
| Gate new8 | post (120) | −0.27 | +0.029 | +0.56 | +0.41 | 4/8 |

Stress fees: same signs (OKX post ΔSharpe +0.047, Gate +0.075). 90-day: ΔSharpe +0.04…+0.06 on d8.
Neighbours E_kfix 0.70/0.80/0.90: shallower DD (+0.2…+2.5 pp) but ΔSharpe −0.03…−0.12 and lower return → the gain is
not plain de-leveraging. Placebo P_shift540 matches E_kseed on ΔSharpe (OKX all +0.133, Gate +0.127) but is worse on
fidelity (Gate post +0.07 vs +0.21) and 90-day return; the Sharpe gain is mostly "regime-correlated smaller size in the
first 30 days", not precise timing. Post 2026-10 starts cost −2…−3.5 pp (smaller shorts in the October down-move).

## Verdict
WATCH (fidelity / risk tool), **not** a default change: post-2026-03 Sharpe better only 5/8 months on both venues (< 6/9),
untuned new8 OKX post ΔSharpe < 0, placebo ≈ prior on Sharpe. Flag stays default-off; no paper book added (warm-start
book 8810 already runs with a seeded vol history). Turning it on for new books would make them track the backtest more
closely (lower first-month size and drawdown) at ≈ −0.1…−0.4 pp of 30-day return post-2026-03; needs kean's OK.
Never retest: changing L/target, fixed cold k, or seed source/shift for the cold-start k.
