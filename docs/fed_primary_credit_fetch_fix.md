# Fed primary-credit (WLCFLPCL) gate: fetch fix (2026-11-29)

Gate: `qtw/backstop_gate.py` (H.4.1 "Loans: Primary credit", weekly Wednesday level; flag = x > 13-week mean; known Wed + 3 days 00:00 UTC; flag 1 blocks NEW longs, flag 0 blocks NEW shorts; fail-open). Used by paper 8799 (watch book) and as one vote in 8806 (macro vote) and 8809 (xlstack M21_C).

## Root cause
FRED (`fredgraph.csv?id=WLCFLPCL`, official Fed series republished) intermittently hangs for the `User-Agent: Mozilla/5.0` header we sent (read timeout at 30 s); `curl/*` and `Python-urllib/*` UAs return in about 0.5 s. A per-instance cache (`DATA_DIR/fed_primary_credit_weekly.csv`) that was never populated (8809's data dir) stayed at 0 weeks, so that instance ran the vote on 5 gates (fail-open). 8799/8806 already had 1249 weeks cached.

## Fix
- Rotate UA per attempt (curl, Python-urllib, Mozilla), 25 s timeout, 3 attempts per URL with exponential backoff, 3 official FRED URL variants.
- Empty/invalid downloads count as failure; a good cache is never overwritten by empty data; failures are logged per attempt and as fail-open. No values are invented or backfilled.
- Unit test `tests/test_backstop_fetch.py::test_download_retries_fallback_and_keeps_last_good`.

## Result
1250 weeks (2002-12-18 → 2026-11-25). Latest Wed 2026-11-25: x = 8886, 13-week mean = 8393.5, flag 1 (blocks new longs). All current signals are short, so no block decision changed.
