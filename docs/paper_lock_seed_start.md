# Paper/watch book start: lock-seeded cold start (4h) — cold vs lock-seed vs warm

Research only (2026-11-29 PST). **No engine/paper change, no default change, no running book reset.**
Follow-up to `docs/paper_start_policy.md` (commit 4def5015). CSV: `output/research_paper_lock_seed_start_4h.csv`
(paired diffs per strategy × universe × fees × venue × horizon × split × comparison) and
`output/research_paper_lock_seed_start_4h_new8_diag.csv` (new8 post per-symbol attribution).

## Idea
~75 % of #1/#10 cold starts (27 % M21_C) re-enter a symbol the continuous backtest had blocked after an ATR/break-even stop
(re-entry lock: no new same-side entry until the signal changes). Test the narrow fix: start flat (cold), but seed ONLY
the re-entry locks that the continuous backtest has in force at the start bar t0 — no positions, no vol-target history.

## Policies (same script, same engine copy = qtw/backtest.py + start/seed hooks; pre-registered before any PnL look)
* A_cold — current paper behaviour (open every non-zero signal at t0 with fresh 2×ATR stop).
* E_lock (prior) — A_cold + `blocked{}` from the continuous backtest at t0 (only locks still live, i.e. signal == locked side).
* E_d3 / E_d7 / E_d14 — neighbourhood: only locks whose last exit was ≤ 18 / 42 / 84 bars before t0.
* B_hot — full warm start (positions + locks + curve), as in the previous study. F_pos — warm positions/curve, no locks.
* P_rand — placebo: same number of locks put on random OTHER symbols with a non-zero signal at t0 (rng seed = start index).
Forward return R(h)=equity(t0+h)/1000−1, h = 7/30/90 d. Paired diff per start; month-block stats (months better = start-month
mean diff > 0; months with zero diff count as not better).

## Data / costs
Official OKX and Gate USDT-perp + spot 4h (deep official REST history + data/qtw.sqlite official cache), official same-venue
funding. Fees: perp taker 0.051 % per leg (backtest fills next-bar open = taker; maker 0.02 % unused); stress 15.1 bps perp /
20 bps spot. Grid: #1 d8 every 6 bars (stress 12), new8 every 6 bars (from 2024-11-01), M21_C every 18, #10 every 28
(coarser than the prior study's 7 to fit the run; 262/313 starts). Splits: pre/post 2026-03-05; deep unseen = starts < 2024-10-21.
Paper configs read read-only from the books' own DBs (paper-default, paper-cand10, paper-xlstack).

## Key results (E_lock − A_cold, pp, months better)
| strategy / universe | venue | 7d post | 30d post | 90d post | 30d unseen | P_rand−cold 30d post | E_lock−P_rand 30d post |
|---|---|---|---|---|---|---|---|
| #1 d8 base | OKX | +0.25 (7/9) | +0.37 (6/8) | +0.37 (5/6) | **−0.54** (11/16) | −0.04 | +0.41 (7/8) |
| #1 d8 base | Gate | +0.25 (7/9) | +0.33 (6/8) | +0.34 (5/6) | +0.05 (19/24) | −0.14 | +0.48 (8/8) |
| #1 d8 stress | OKX | +0.29 (7/9) | +0.38 (7/8) | +0.41 (5/6) | −0.49 (11/16) | −0.03 | +0.41 |
| #1 d8 stress | Gate | +0.29 (7/9) | +0.37 (7/8) | +0.41 (6/6) | +0.22 (20/24) | −0.10 | +0.47 |
| #10 d8 | OKX | +0.27 (7/9) | +0.36 (7/8) | +0.44 (6/6) | **−0.62** (12/16) | −0.18 | +0.54 (7/8) |
| #10 d8 | Gate | +0.24 (7/9) | +0.32 (7/8) | +0.45 (6/6) | −0.07 (18/24) | −0.06 | +0.38 (7/8) |
| M21_C d8 | OKX | +0.12 (3/9) | +0.20 (4/8) | +0.21 (2/6) | +0.50 (11/16) | −0.09 | +0.29 |
| M21_C d8 | Gate | +0.10 (3/9) | +0.17 (4/8) | +0.18 (1/6) | +0.36 (16/24) | +0.05 | +0.12 |
| #1 new8 (untuned) | OKX | −0.44 (4/9) | **−1.41 (3/8)** | −0.84 (3/6) | n/a (pre +0.20) | −0.28 | −1.13 |
| #1 new8 (untuned) | Gate | −0.28 (5/9) | **−1.04 (4/8)** | −0.28 (4/6) | n/a (pre +0.20) | −0.26 | −0.78 |

Cold-start mean 30d post (base): #1 OKX 5.45 % / Gate 4.85 %; #10 5.72 / 5.63; M21_C 6.79 / 6.39; new8 2.58 / 3.55.
Share of starts with ≥1 live lock: #1/#10 d8 post 64–69 %, pre 93–94 %; M21_C post 27–34 %; new8 post 72–81 %.
Neighbourhood: E_d7 30d post #1 +0.22/+0.21 (6/8 both), unseen OKX +0.08 / Gate +0.01; E_d14 post +0.31/+0.29.
Old (stale, > 14 d) locks are what turn OKX pre/unseen negative (E_lock −0.54 vs E_d14 ±0.00).
Decomposition of warm start: B_hot − F_pos (= lock effect given positions) 30d post #1 +0.45/+0.40, #10 +0.44/+0.39, 8/8 months.

## (b) new8 post-2026-03 diagnosis (why warm/lock was worse)
Per-symbol E_lock − A_cold, 30d post, USDT per start on 1000 U (`..._new8_diag.csv`):
OKX total −14.1 U: NEAR −7.4, DOT −5.5, LTC −1.4, ATOM −1.4, others ≈ 0 / slightly +. Gate total −10.4 U: NEAR −7.4, DOT −2.8, ATOM −1.3, LTC −1.1.
Almost all of it is in locked symbols (OKX −13.7 of −14.1; Gate −10.2 of −10.4), concentrated in 2026-08..10 starts.
Driver: NEAR long ATR-stopped 2026-08-22 04:00 UTC at ~1.74; the long signal stayed on while NEAR ran to ~4.9 by 2026-10-20.
The continuous backtest stayed locked out (no re-entry until a signal change); cold starts re-entered and caught the rally
(cold NEAR PnL when a long lock was live: +22.5 U/start vs −3.2 U with the lock). DOT: short locks blocked profitable short re-entries.
So new8 post-2026-03 reverses because the re-entry lock itself was costly there (trend resumption after a stop), not because of a
paper/backtest mismatch; the position part (F_pos − A_cold 30d post −0.89 OKX / −0.50 Gate) is also negative.
Excluding NEAR, lock-seed is still negative on new8 post (≈ −0.66 pp OKX, −0.30 pp Gate).

## Verdict
* Lock-seed beats cold on #1 and #10 d8 post on both venues (7d 7/9; 30d 6/8–7/8; 90d 5/6–6/6), base+stress, and beats the
  equal-count random-lock placebo (placebo itself ≤ 0). **But deep unseen OKX 30d is negative (#1 −0.54, #10 −0.62) and
  untuned new8 post is negative on both venues (−1.41 / −1.04)** → pre-registered bar not met. M21_C post months thin (≤ 4/8).
* Status: **weak watch (弱观察)**. Not implemented; cold start stays the default; running books untouched.
* Notable: the lock is the part of warm start that helps d8 post, and only recent locks (≤ 7–14 d) are neutral-to-positive
  on unseen; stale locks hurt. Do NOT retest by tweaking the age cutoff (E_d3/d7/d14 were pre-registered and also fail new8 post).
* Never retest this family by changing the lock age window, seeding a subset of symbols, or swapping placebo seeds; revisit only
  after ≥ 3 more post months (2027-03) with the same pre-registered E_lock / E_d14 rules.

Scripts (not pushed): `scratch/lockseed4h/{PRE_REGISTER.md,run.py,agg.py,compact.py,diag.py,patch3.py}`.
