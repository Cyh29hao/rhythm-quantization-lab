# Q16 interval-cost Monge audit

**Date:** 2026-12-10 (Asia/Shanghai)  
**Research lane:** full_hour  
**Starting main HEAD:** 2731e6ce965b478bc4dafc4561328f155965521b  
**Scope:** Evaluate whether standard Monge/divide-and-conquer DP optimization can safely replace the exact O(KN²) transition scan without changing the Q16 objective.

## Why this was tested

The fixed-K recurrence is

    DP[k][j] = min(i < j) { DP[k-1][i] + C(i,j) },

with the integer Q16 interval cost

    C(i,j) = sum(y[t]^2, t=i..j-1) - floor(sum(y[t], t=i..j-1)^2 / (j-i)).

For real-valued one-dimensional squared-error segmentation, the interval cost has the Monge/quadrangle property. That property is commonly used to justify divide-and-conquer optimization of DP row minima. The hardware implementation, however, must preserve the exact integer floor in the Q16 reference.

## Reproducible witness

Run:

    python3 research/full_hour/q16_monge_audit.py

The script mirrors the repository's Q16 log2 path (Q16, 256-segment LUT interpolation) and computes interval costs from prefix sums. It prints a JSON payload; q16_monge_audit.json is the captured output from that exact deterministic run.

Sorted input durations (ms):

    29528, 29528,
    29529, 29529, 29529, 29529, 29529, 29529, 29529, 29529, 29529,
    29530, 29530, 29530, 29530, 29530

The exact Q16 log values are:

    973196, 973196,
    973199, 973199, 973199, 973199, 973199, 973199, 973199, 973199, 973199,
    973202, 973202, 973202, 973202, 973202

For the adjacent Monge minor with i=0, j=10 (half-open intervals):

| Term | Interval | Exact Q16 cost |
|---|---|---:|
| C(i,j) | [0, 10) | 15 |
| C(i+1,j+1) | [1, 11) | 9 |
| C(i,j+1) | [0, 11) | 15 |
| C(i+1,j) | [1, 10) | 8 |

Thus:

    C(i,j) + C(i+1,j+1) = 15 + 9 = 24

but

    C(i,j+1) + C(i+1,j) = 15 + 8 = 23.

The standard Monge inequality is violated by one Q16 objective unit.

For the same intervals before the Q16 floor is applied, exact rational arithmetic gives:
- left side: 45/2 = 22.5;
- right side: 250/11 ≈ 22.72727.

The real-valued inequality holds. The integer floor is exactly what reverses this adjacent minor.

## Interpretation and engineering decision

1. Do not apply a standard real-valued Monge proof to the integer Q16 cost. This witness disproves the required quadrangle inequality for the actual objective.
2. This witness does not itself prove that DP row argmins become non-monotone. The script records that the reference leftmost-tie row argmins happen to be monotone on this particular witness.
3. Therefore this is a rejection of an unproven optimization shortcut, not a proof that every divide-and-conquer implementation must fail. Before implementing one, a separate proof of monotone minima for the exact floored Q16 recurrence (or an exact fallback that checks every skipped transition) is required.
4. No RTL, microcode, stable baseline, or other thread's candidate was modified. No FPGA resource or timing claim is made.

## Reproduction hashes

| Artifact | SHA-256 |
|---|---|
| q16_monge_audit.py | 93804c2e592df6eef65a9f313ded9590eddc6ce7136aa8543699499ba45b9fad |
| q16_monge_audit.json | 58439cc41f6f3fd235604ef87a71d86eb83d81602cf8613ac47150cc085eb8eb |

The script and JSON are independent, deterministic research artifacts. The next useful task is to investigate whether the integer Q16 DP row minima have a stronger monotonicity property despite the failed Monge minor, or to switch to a different exact architecture idea rather than assume it.
