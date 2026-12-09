#!/usr/bin/env python3
"""Reproduce a Q16 counterexample to the interval-cost Monge inequality.

This is a guard against applying standard divide-and-conquer DP optimization
to the exact integer objective without a separate proof of monotone minima.
The Q16 arithmetic mirrors research/width_reduction_experiment.py:
Q16 log2, 256-segment interpolation, and floor(sum_log**2 / count).
"""
from __future__ import annotations

from fractions import Fraction
import json
import math

Q = 16
SCALE = 1 << Q
SEGMENTS = 256
MAX_MS = 30_000
DURATIONS_MS = [
    29_528, 29_528,
    29_529, 29_529, 29_529, 29_529, 29_529, 29_529, 29_529, 29_529, 29_529,
    29_530, 29_530, 29_530, 29_530, 29_530,
]
EXPECTED_LOGS_Q16 = [
    973_196, 973_196,
    973_199, 973_199, 973_199, 973_199, 973_199, 973_199, 973_199, 973_199, 973_199,
    973_202, 973_202, 973_202, 973_202, 973_202,
]


def divide_rounded(numerator: int, denominator: int) -> int:
    return (numerator + denominator // 2) // denominator


def make_log_lut() -> tuple[int, ...]:
    return tuple(round(math.log2(1 + i / SEGMENTS) * SCALE)
                 for i in range(SEGMENTS + 1))


LOG_LUT = make_log_lut()


def interpolate(fraction: int) -> int:
    index, remainder = divmod(fraction, SCALE // SEGMENTS)
    return LOG_LUT[index] + divide_rounded(
        (LOG_LUT[index + 1] - LOG_LUT[index]) * remainder,
        SCALE // SEGMENTS,
    )


def log_q16(value: int) -> int:
    exponent = value.bit_length() - 1
    fraction = (value << (Q - exponent)) - SCALE
    return exponent * SCALE + interpolate(fraction)


def prefix_tables(values: list[int]):
    prefix = [0]
    prefix2 = [0]
    for value in values:
        prefix.append(prefix[-1] + value)
        prefix2.append(prefix2[-1] + value * value)
    return prefix, prefix2


def interval_cost(prefix, prefix2, left: int, right: int) -> int:
    """Exact repository Q16 interval cost for half-open [left, right)."""
    count = right - left
    total = prefix[right] - prefix[left]
    square_total = prefix2[right] - prefix2[left]
    return square_total - (total * total) // count


def real_interval_cost(values: list[int], left: int, right: int) -> Fraction:
    interval = values[left:right]
    count = len(interval)
    total = sum(interval)
    return Fraction(sum(value * value for value in interval), 1) - Fraction(total * total, count)


def dp_argmins(values: list[int], max_k: int = 6) -> dict[int, list[int]]:
    """Reference leftmost-tie DP argmins, for context only."""
    n = len(values)
    prefix, prefix2 = prefix_tables(values)
    inf = 1 << 200
    previous = [0] + [inf] * n
    result = {}
    for clusters in range(1, min(max_k, n) + 1):
        current = [inf] * (n + 1)
        args = []
        for end in range(clusters, n + 1):
            best = inf
            best_split = -1
            for split in range(clusters - 1, end):
                candidate = previous[split] + interval_cost(
                    prefix, prefix2, split, end
                )
                if candidate < best:
                    best = candidate
                    best_split = split
            current[end] = best
            args.append(best_split)
        result[clusters] = args
        previous = current
    return result


def main() -> None:
    if DURATIONS_MS != sorted(DURATIONS_MS):
        raise AssertionError("witness durations must be sorted")
    logs = [log_q16(value) for value in DURATIONS_MS]
    if logs != EXPECTED_LOGS_Q16:
        raise AssertionError(f"Q16 log mismatch: {logs}")

    prefix, prefix2 = prefix_tables(logs)
    i, j = 0, 10
    c_ij = interval_cost(prefix, prefix2, i, j)
    c_i1j1 = interval_cost(prefix, prefix2, i + 1, j + 1)
    c_ij1 = interval_cost(prefix, prefix2, i, j + 1)
    c_i1j = interval_cost(prefix, prefix2, i + 1, j)
    lhs = c_ij + c_i1j1
    rhs = c_ij1 + c_i1j

    real_lhs = real_interval_cost(logs, i, j) + real_interval_cost(logs, i + 1, j + 1)
    real_rhs = real_interval_cost(logs, i, j + 1) + real_interval_cost(logs, i + 1, j)

    if (c_ij, c_i1j1, c_ij1, c_i1j) != (15, 9, 15, 8):
        raise AssertionError("Q16 interval costs changed")
    if not lhs > rhs:
        raise AssertionError("expected Q16 Monge inequality violation")
    if not real_lhs <= real_rhs:
        raise AssertionError("unrounded SSE should satisfy this Monge minor")

    argmins = dp_argmins(logs)
    witness_argmins_monotone = all(
        all(row[k] <= row[k + 1] for k in range(len(row) - 1))
        for row in argmins.values()
    )

    payload = {
        "experiment": "Q16 interval-cost Monge audit",
        "q_format": "Q16",
        "log_lut_segments": SEGMENTS,
        "duration_ms_sorted": DURATIONS_MS,
        "log2_q16": logs,
        "adjacent_minor": {
            "i": i,
            "j": j,
            "intervals_half_open": {
                "C_i_j": [i, j],
                "C_i1_j1": [i + 1, j + 1],
                "C_i_j1": [i, j + 1],
                "C_i1_j": [i + 1, j],
            },
            "q16_costs": {
                "C_i_j": c_ij,
                "C_i1_j1": c_i1j1,
                "C_i_j1": c_ij1,
                "C_i1_j": c_i1j,
            },
            "q16_lhs": lhs,
            "q16_rhs": rhs,
            "q16_violation": lhs - rhs,
            "unrounded_lhs": str(real_lhs),
            "unrounded_rhs": str(real_rhs),
            "unrounded_rhs_minus_lhs": str(real_rhs - real_lhs),
        },
        "reference_dp_leftmost_argmins_monotone_on_this_witness": witness_argmins_monotone,
        "interpretation": (
            "The Q16 floor in the interval objective breaks the standard Monge "
            "quadrangle inequality on this valid sorted duration stream. This "
            "does not by itself prove that DP row argmins are non-monotone; it "
            "does mean a real-valued Monge proof cannot certify an exact "
            "divide-and-conquer optimization for the integer Q16 objective."
        ),
    }
    print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
