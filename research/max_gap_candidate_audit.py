#!/usr/bin/env python3
"""Audit a backpointer-free candidate path for the SW3 one-dimensional DP.

The candidate partition is formed from the K-1 largest *conservative lower
bounds* on adjacent log gaps, not from raw gaps. It is accepted only when its
integer Q16 SSE exactly equals the global DP minimum and it passes the same
conservative natural-gap test as the reference algorithm.

This script uses the Q16 primitives from width_reduction_experiment.py. It
does not modify RTL and does not claim a hardware resource result.
"""
from __future__ import annotations

from itertools import combinations
import math
import random

import width_reduction_experiment as fixed

SCALE = fixed.SCALE
GRID = (2, 3, 4, 5, 7, 10, 12, 16, 20, 25, 32, 40)


def make_prefix(logs: list[int]) -> tuple[list[int], list[int]]:
    prefix = [0]
    prefix2 = [0]
    for value in logs:
        prefix.append(prefix[-1] + value)
        prefix2.append(prefix2[-1] + value * value)
    return prefix, prefix2


def interval_cost(prefix: list[int], prefix2: list[int], left: int, right: int) -> int:
    """Exact Q16 integer SSE for half-open interval [left, right)."""
    count = right - left
    total = prefix[right] - prefix[left]
    square_total = prefix2[right] - prefix2[left]
    return square_total - fixed.square_divide_reduced(total, count)


def partition_cost(
    prefix: list[int], prefix2: list[int], cuts: tuple[int, ...], n: int
) -> int:
    edges = (0,) + cuts + (n,)
    return sum(interval_cost(prefix, prefix2, a, b)
               for a, b in zip(edges, edges[1:]))


def exact_dp(
    logs: list[int], k: int
) -> tuple[int, tuple[int, ...], list[int], list[int]]:
    """Return global minimum SSE and the reference DP's deterministic path."""
    n = len(logs)
    prefix, prefix2 = make_prefix(logs)
    infinity = 1 << 100
    dp = [[infinity] * (n + 1) for _ in range(k + 1)]
    previous = [[-1] * (n + 1) for _ in range(k + 1)]
    dp[0][0] = 0

    for clusters in range(1, k + 1):
        for end in range(clusters, n + 1):
            best = infinity
            for split in range(clusters - 1, end):
                candidate = (
                    dp[clusters - 1][split]
                    + interval_cost(prefix, prefix2, split, end)
                )
                if candidate < best:
                    best = candidate
                    previous[clusters][end] = split
            dp[clusters][end] = best

    cuts = []
    end = n
    for clusters in range(k, 1, -1):
        split = previous[clusters][end]
        if split < 0:
            raise RuntimeError("invalid DP backpointer")
        cuts.append(split)
        end = split

    return dp[k][n], tuple(sorted(cuts)), prefix, prefix2


def gap_bounds(values: list[int], logs: list[int]) -> list[tuple[int, int, int | None]]:
    return [
        fixed.gap_bounds(values[i], values[i + 1], logs[i + 1] - logs[i])
        for i in range(len(values) - 1)
    ]


def natural_gap_passes(
    gaps: list[tuple[int, int, int | None]], cuts: tuple[int, ...]
) -> bool:
    """Same conservative lower-bound / upper-bound test as fit_fixed()."""
    boundaries = {cut - 1 for cut in cuts}
    if not boundaries:
        return False

    within_upper = [
        gaps[i][1] for i in range(len(gaps)) if i not in boundaries
    ]
    if not within_upper:
        return False

    largest_within_upper = max(within_upper)
    for index in boundaries:
        lower, _upper, uncertainty_high = gaps[index]
        if uncertainty_high is None:
            return False
        if lower < 2 * max(largest_within_upper, uncertainty_high):
            return False
    return True


def candidate_cuts(
    gaps: list[tuple[int, int, int | None]], k: int
) -> tuple[int, ...]:
    """Choose boundaries by descending conservative gap lower bound."""
    selected = sorted(
        range(len(gaps)), key=lambda i: (-gaps[i][0], i)
    )[: k - 1]
    return tuple(sorted(index + 1 for index in selected))


def raw_gap_cuts(logs: list[int], k: int) -> tuple[int, ...]:
    """The tempting but unsafe version: rank unadjusted adjacent log gaps."""
    selected = sorted(
        range(len(logs) - 1),
        key=lambda i: (-(logs[i + 1] - logs[i]), i),
    )[: k - 1]
    return tuple(sorted(index + 1 for index in selected))


def optimal_partitions(
    logs: list[int], k: int, target_cost: int,
    prefix: list[int], prefix2: list[int]
) -> list[tuple[int, ...]]:
    """Enumerate all minimum-cost partitions; used only for small exhaustive tests."""
    result = []
    for cuts in combinations(range(1, len(logs)), k - 1):
        if partition_cost(prefix, prefix2, cuts, len(logs)) == target_cost:
            result.append(cuts)
    return result


def audit_one(values: list[int], k: int) -> dict[str, object]:
    values = sorted(values)
    logs = [fixed.log_q16(value) for value in values]
    dp_cost, dp_cuts, prefix, prefix2 = exact_dp(logs, k)
    gaps = gap_bounds(values, logs)

    conservative_cuts = candidate_cuts(gaps, k)
    conservative_cost = partition_cost(prefix, prefix2, conservative_cuts, len(values))
    conservative_accepts = (
        conservative_cost == dp_cost
        and natural_gap_passes(gaps, conservative_cuts)
    )

    raw_cuts = raw_gap_cuts(logs, k)
    raw_cost = partition_cost(prefix, prefix2, raw_cuts, len(values))
    raw_accepts = raw_cost == dp_cost and natural_gap_passes(gaps, raw_cuts)

    dp_accepts = natural_gap_passes(gaps, dp_cuts)
    return {
        "values": values,
        "k": k,
        "dp_cost": dp_cost,
        "dp_cuts": dp_cuts,
        "dp_accepts": dp_accepts,
        "conservative_cuts": conservative_cuts,
        "conservative_cost": conservative_cost,
        "conservative_accepts": conservative_accepts,
        "raw_cuts": raw_cuts,
        "raw_cost": raw_cost,
        "raw_accepts": raw_accepts,
        "gaps": gaps,
        "prefix": prefix,
        "prefix2": prefix2,
        "logs": logs,
    }


def check_exhaustive() -> tuple[int, int, int]:
    """Compare the fast path with existence of any optimal natural-gap partition."""
    total = 0
    accepted = 0
    deterministic_tie_recoveries = 0
    for n in range(3, 9):
        for values in combinations(GRID, n):
            for k in range(2, min(5, n - 1) + 1):
                result = audit_one(list(values), k)
                total += 1
                if result["conservative_accepts"]:
                    accepted += 1

                optima = optimal_partitions(
                    result["logs"], k, result["dp_cost"],
                    result["prefix"], result["prefix2"]
                )
                any_optimum_passes = any(
                    natural_gap_passes(result["gaps"], cuts) for cuts in optima
                )
                if result["conservative_accepts"] != any_optimum_passes:
                    raise AssertionError(
                        f"existence mismatch: values={values}, K={k}, "
                        f"candidate={result['conservative_cuts']}, optima={optima}"
                    )

                if result["dp_accepts"] and not result["conservative_accepts"]:
                    raise AssertionError(
                        f"false negative against DP path: values={values}, K={k}"
                    )
                if result["conservative_accepts"] and not result["dp_accepts"]:
                    deterministic_tie_recoveries += 1

    return total, accepted, deterministic_tie_recoveries


def random_stream(rng: random.Random, case: int) -> list[int]:
    n = rng.randint(3, 64)
    kind = case % 4
    if kind == 0:
        values = [rng.randint(1, 30_000) for _ in range(n)]
    elif kind == 1:
        values = [
            max(1, min(30_000, round(2 ** rng.uniform(0, math.log2(30_000)))))
            for _ in range(n)
        ]
    elif kind == 2:
        centers = [2 ** rng.uniform(5, 14) for _ in range(rng.randint(2, 4))]
        sigma = rng.uniform(0.02, 0.12)
        values = [
            max(1, min(30_000, round(rng.choice(centers) * math.exp(rng.gauss(0, sigma)))))
            for _ in range(n)
        ]
    else:
        centers = [rng.randint(1, 30_000) for _ in range(rng.randint(1, 6))]
        values = [rng.choice(centers) for _ in range(n)]
    return sorted(values)


def check_random(trials: int = 2_000, seed: int = 20261210) -> tuple[int, int]:
    rng = random.Random(seed)
    tie_recoveries = 0
    raw_nonoptimal = 0

    for case in range(trials):
        values = random_stream(rng, case)
        k = rng.randint(2, min(5, len(values) - 1))
        result = audit_one(values, k)

        # If the deterministic DP path passes, its boundaries must be exactly
        # the top K-1 conservative lower-bound gaps.
        if result["dp_accepts"]:
            if not result["conservative_accepts"]:
                raise AssertionError(
                    f"random false negative: values={values}, K={k}"
                )
            if result["dp_cuts"] != result["conservative_cuts"]:
                raise AssertionError(
                    f"accepted DP/candidate cuts differ: values={values}, K={k}"
                )

        if result["conservative_accepts"] and not result["dp_accepts"]:
            # The candidate is still a global optimum; this is a tie-break
            # difference, not a lower-SSE result.
            if result["conservative_cost"] != result["dp_cost"]:
                raise AssertionError("candidate accepted without exact DP equality")
            tie_recoveries += 1

        if result["raw_cost"] != result["dp_cost"]:
            raw_nonoptimal += 1

    return tie_recoveries, raw_nonoptimal


def describe_case(values: list[int], k: int) -> None:
    result = audit_one(values, k)
    scale2 = SCALE * SCALE
    print(f"values={result['values']} K={k}")
    print(f"  DP cuts={result['dp_cuts']} SSE={result['dp_cost'] / scale2:.9f}")
    print(
        "  raw-gap cuts="
        f"{result['raw_cuts']} SSE={result['raw_cost'] / scale2:.9f} "
        f"equal_DP={result['raw_cost'] == result['dp_cost']} "
        f"natural_pass={result['raw_accepts']}"
    )
    print(
        "  conservative-lower-gap cuts="
        f"{result['conservative_cuts']} "
        f"SSE={result['conservative_cost'] / scale2:.9f} "
        f"equal_DP={result['conservative_cost'] == result['dp_cost']} "
        f"natural_pass={result['conservative_accepts']}"
    )
    print(f"  deterministic_DP_natural_pass={result['dp_accepts']}")


def main() -> None:
    print("Raw-gap counterexample (K=2):")
    describe_case([100, 110, 150, 200, 250], 2)

    print("\nRaw-gap ordering counterexample despite a valid DP partition (K=3):")
    describe_case([2, 3, 1000, 1300, 1400, 1500, 1600], 3)

    print("\nEqual-SSE tie-break case (K=3):")
    describe_case([2, 4, 16, 32], 3)

    total, accepted, tie_recoveries = check_exhaustive()
    print(
        f"\nExhaustive grid: {total:,} (values, K) cases; "
        f"{accepted:,} conservative fast-path acceptances; "
        f"{tie_recoveries:,} deterministic tie-break recoveries; no mismatches"
    )

    random_ties, raw_nonoptimal = check_random()
    print(
        "Seed 20261210: 2,000 random streams (N=3..64); "
        "no false negatives or accepted non-optimal candidates; "
        f"{random_ties} tie-break recoveries; "
        f"{raw_nonoptimal} raw-gap candidates had SSE above DP minimum"
    )


if __name__ == "__main__":
    main()
