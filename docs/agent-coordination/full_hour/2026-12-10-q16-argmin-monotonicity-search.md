# Q16 DP argmin monotonicity search

Date: 2026-12-10 (Asia/Shanghai)

## Why this experiment exists

The adjacent-interval Q16 cost minor in `q16_monge_audit.py` violates the
standard Monge quadrangle inequality. That blocks the usual Monge-based proof
for divide-and-conquer DP optimization, but it does **not** establish that the
actual DP row argmins are non-monotone.

This experiment directly searched the actual fixed-point recurrence for
leftmost-tie argmin reversals. It is an empirical falsification search only;
a clean run is not a proof and is not authorization to deploy divide-and-conquer
optimization.

## Reproduction

```bash
python research/full_hour/q16_argmin_monotonicity_search.py
```

Defaults: 50,000 trials, seed 20261210. The script uses only the Python
standard library and mirrors the 256-segment Q16 `log2` LUT interpolation and
the integer interval cost

`C(i,j) = sum(x*x) - floor(sum(x)**2 / (j-i))`.

The DP uses exact Python integers and leftmost tie-breaking. It checks every
row for K=1..8 on sorted duration streams of length 6..24, with durations
from 1 to 30,000 ms. Five deterministic input families are mixed equally:
uniform, tight jitter, clustered jitter, log-uniform, and discrete mixtures.

## Result

- Trials checked: 50,000
- DP rows checked: 392,104
- Duration range: 1..30,000 ms
- Sequence length: 6..24
- Maximum K: 8
- Result: `no_counterexample_in_random_search`
- Family counts: `[9938, 9918, 10096, 10009, 10039]`

No row-argmin reversal was found in this random search. This does **not**
establish monotonicity for all legal inputs. The prior Q16 Monge-minor
counterexample remains valid, so an exact divide-and-conquer optimization
still requires a separate proof or exhaustive bounded-domain certificate.

## Evidence integrity

The script was run twice with the same arguments and the emitted JSON matched
byte-for-byte. The second run is a deterministic reproduction, not an
independent randomized seed.

- Python: 3.13.5
- Script SHA-256: `bb70bb444abc887312edbd4b9e4c1490284c762c38a3cb442e61c6a4bebb1624`
- Result JSON SHA-256: `a982699832584d5314efe966b354c08104aba36794df8521c208a9f3b4a5b202`

The QR50 arithmetic validation workflow on main was already in progress during
this experiment; this work did not rerun or modify that candidate. No RTL,
GHDL, Diamond, JEDEC, or physical-board claim is made here.
