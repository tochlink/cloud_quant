# Paper/watch book start policy (4h): cold vs wait-for-fresh vs warm start

Research only (2026-11-29 PST). **No paper-engine change, no default change, no running book reset.**
CSV: `output/research_paper_start_policy_4h.csv` (one row per strategy × universe × fees × venue × horizon × split × policy).

## Why
Watch books 8798/8803–8809 were opened mid-trend (2026-11-23..29). They entered the in-force signal at the
then-current mark with fresh 2×ATR(now) stops ~3–6 % away (plus an ETH short), whereas the same-code official
OKX 4h backtest holds 7 shorts opened 2026-10-10..14 UTC with stops 39–66 % away and is **flat ETH**.
8809 (M21_C xlstack) realised −33.81 U (−3.38 %) on 2026-11-29 vs backtest −0.69 % over the same bars.

## Policies (each simulated book starts flat with 1000 U at start bar t0)
* **a_cold** (current paper behaviour): at t0 open every symbol whose signal (bar t0−1) is non-zero, at the
  next-bar open (taker), with a fresh 2×ATR stop and standard risk sizing. No stop/TP re-entry memory.
* **b_wait** (wait-for-fresh-signal): take no position in a symbol until its signal changes value after t0
  (flip / cross); then normal rules.
* **c_warm** (warm start): reconstruct the continuous backtest's state at t0 — open positions with their original
  entry-derived stop / trailing / break-even / pyramiding state, the stop-out re-entry blocks, and the vol-target
  equity history — scaled to 1000 U and opened at the t0 mark (one taker leg per position is charged).
* extra controls also in the CSV: x_widestop (cold entry but sized to/using the backtest's stop), x_half (cold at ½ size).

Forward return R(h) = equity(t0+h)/1000 − 1 for h = 7, 30, 90 days (4h bars: 42/180/540).
Paired comparisons per start; month-block stats: start-month means of (policy − reference),
`months_better` = months with mean > 0, `t_month` = mean / (sd/√n) of month means.

## Data / costs
Official OKX and Gate USDT-perp + spot 4h candles (scratch/deep official REST history + data/qtw.sqlite official
REST cache), official same-venue funding; no synthetic data, no spot-as-perp. Fees: base perp taker 0.051 %
per leg (backtest fills at next-bar open = taker; maker 0.02 % unused); stress perp 15.1 bps / spot 20 bps.
Engine: copy of current `qtw/backtest.py` with start_at / seed / fresh_only hooks only (diff = hooks).
Start grid: every 6 bars (#1 d8/new8 30/90 d), 7 bars (7 d, and #10 30 d), 18 bars (M21_C 30/90 d), stress every 12.
Splits: all; pre/post 2026-03-05; deep unseen = starts before 2024-10-21. Untuned new8 (LINK LTC DOT TRX BCH
ATOM NEAR UNI) from 2024-11-01 (30/90 d only).

## Key results (mean forward return %, paired diff vs a_cold, months better)
Default #1, d8, base fees:

| venue | h | split | a_cold | b_wait | c_warm | warm−cold (months) |
|---|---|---|---|---|---|---|
| OKX | 7d | post | 0.97 | 0.29 | 1.52 | +0.55 (7/9, t 2.5) |
| Gate | 7d | post | 1.14 | 0.30 | 1.53 | +0.38 (7/9, t 1.2) |
| OKX | 30d | post | 5.45 | 3.70 | 6.46 | +1.01 (7/8, t 3.5) |
| Gate | 30d | post | 4.85 | 3.83 | 6.15 | +1.30 (7/8, t 3.6) |
| OKX | 90d | post | 19.34 | 18.44 | 20.36 | +1.02 (5/6, t 2.7) |
| Gate | 90d | post | 19.12 | 18.33 | 20.24 | +1.12 (5/6, t 2.1) |
| OKX | 30d | unseen | 2.76 | 1.36 | 3.40 | +0.64 (13/16) |
| Gate | 30d | unseen | 0.86 | 0.77 | 1.61 | +0.75 (17/24) |
| OKX | 90d | unseen | 11.34 | 9.62 | 11.39 | +0.05 (11/16) |
| Gate | 90d | unseen | 5.80 | 5.50 | 6.26 | +0.47 (16/24) |

Stress fees keep the sign (30d post warm−cold OKX +0.94 7/8, Gate +1.40 7/8).
#10 and M21_C (both venues, d8): warm−cold positive in every split/horizon. #10 post: OKX 7d +0.53 (7/9), 30d +0.96 (6/8);
Gate 7d +0.36 (7/9), 30d +0.73 (5/8). M21_C post month counts are thin: 7d +0.74 / +0.65 (7/9 both), 30d +0.32 / +0.38
(4/8 both), 90d +0.80 / +0.96 (3/6 both) for OKX / Gate.
**Untuned new8 fails post-2026-03**: warm−cold 30d OKX −1.94 (2/8), Gate −1.26 (3/8); 90d OKX −1.68, Gate −0.84
(pre-2026-03 new8 warm was better: +1.48 / +1.34, 13/16).
b_wait vs a_cold: worse on mean in every d8 base-fee cell and in every post-2026-03 cell (−0.4 … −2 pp; only lower variance);
it is better only on new8 pre-2026-03 (+1.0 … +1.3) and marginally in 3 stress-Gate pre/unseen cells (≤ +0.17).

First-3-day stop-outs (30d grid, #1 d8): a_cold 2.6–2.8 stops per start (≥1 stop in 73–76 % of starts),
c_warm 0.66–0.68 (35–38 %), b_wait 0.20. Cold opens 5.3 positions on average vs 4.1–4.2 held by warm.

## ETH extra-short explanation (not a bug)
Backtest path (official OKX 4h, #1 and M21_C): ETH short opened 2026-10-10 12:00 UTC, **ATR-stopped
2026-10-12 00:00 UTC**; `blocked['ETHUSDT'] = -1` then forbids a new short until the ETH signal changes
(qtw/backtest.py stop-block logic; paper engine mirrors it with `paper_blocks`). ETH's signal has stayed short
since, so the backtest is flat ETH. A brand-new paper book starts with empty `paper_blocks`, so it takes the
in-force ETH short. Same mechanism: across cold starts 75–76 % (#1/#10) and 27 % (M21_C) re-enter at least one
symbol the continuous backtest had blocked. Code paths are consistent; the divergence is missing history, which
c_warm restores.

## Verdict
* b_wait: rejected (worse mean in all d8 base cells and all post-2026-03 cells).
* c_warm: better than cold on d8 for both venues post-2026-03 (7/9 months at 7d, 7/8 at 30d), base+stress,
  holds on deep unseen, ~4× fewer first-3-day stop-outs — **but reverses on untuned new8 post-2026-03 on both
  venues**, and M21_C month counts are thin. Bar for a default change not met; per decision rule no engine option
  implemented this fire. Status: strong watch. Current cold-start default unchanged; running books untouched.
* Next: test a narrower "cold + seeded stop-blocks" variant (only restore re-entry blocks, the ETH mechanism)
  and a new8 diagnosis before any opt-in warm-start option.
