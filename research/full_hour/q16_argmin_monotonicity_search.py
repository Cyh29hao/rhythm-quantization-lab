#!/usr/bin/env python3
"""Search for non-monotone DP row argmins under the repository's exact Q16 cost.

This is an empirical falsification search, not a proof of monotonicity. It uses
only the Python standard library and mirrors the 256-segment Q16 log2 LUT
interpolation and interval objective used by the fixed-point reference.
"""
from __future__ import annotations

import argparse
import json
import math
import random

Q = 16
SCALE = 1 << Q
SEGMENTS = 256
MAX_MS = 30_000
LOG_LUT = tuple(
    round(math.log2(1 + i / SEGMENTS) * SCALE)
    for i in range(SEGMENTS + 1)
)


def divide_rounded(numerator: int, denominator: int) -> int:
    return (numerator + denominator // 2) // denominator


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


def dp_leftmost_argmins(values: list[int], max_clusters: int = 8):
    """Exact O(K*N^2) DP; ties retain the leftmost split."""
    n = len(values)
    prefix = [0]
    prefix2 = [0]
    for value in values:
        prefix.append(prefix[-1] + value)
        prefix2.append(prefix2[-1] + value * value)

    cost = [[0] * (n + 1) for _ in range(n + 1)]
    for left in range(n):
        for right in range(left + 1, n + 1):
            count = right - left
            total = prefix[right] - prefix[left]
            square_total = prefix2[right] - prefix2[left]
            cost[left][right] = square_total - (total * total) // count

    inf = 1 << 200
    previous = [inf] * (n + 1)
    previous[0] = 0
    rows = {}
    for clusters in range(1, min(max_clusters, n) + 1):
        current = [inf] * (n + 1)
        args = []
        for end in range(clusters, n + 1):
            best = inf
            best_split = -1
            for split in range(clusters - 1, end):
                candidate = previous[split] + cost[split][end]
                if candidate < best:
                    best = candidate
                    best_split = split
            current[end] = best
            args.append(best_split)
        rows[clusters] = args
        previous = current
    return rows


def make_durations(rng: random.Random, n: int, mode: int) -> list[int]:
    if mode == 0:
        return sorted(rng.randint(1, MAX_MS) for _ in range(n))
    if mode == 1:
        base = rng.randint(1, MAX_MS)
        return sorted(max(1, min(MAX_MS, base + rng.randint(-100, 100)))
                      for _ in range(n))
    if mode == 2:
        centers = sorted(rng.randint(1, MAX_MS)
                         for _ in range(rng.randint(2, 5)))
        return sorted(max(1, min(MAX_MS, rng.choice(centers) + rng.randint(-20, 20)))
                      for _ in range(n))
    if mode == 3:
        return sorted(round(2 ** rng.uniform(0, math.log2(MAX_MS)))
                      for _ in range(n))
    centers = sorted(rng.sample(range(1, MAX_MS + 1), rng.randint(2, 6)))
    return sorted(rng.choices(centers, k=n))


def run_search(trials: int, seed: int) -> dict:
    rng = random.Random(seed)
    family_counts = [0] * 5
    rows_checked = 0
    first_violation = None
    checked_trials = 0

    for trial in range(trials):
        n = rng.randint(6, 24)
        mode = rng.randrange(5)
        family_counts[mode] += 1
        durations = make_durations(rng, n, mode)
        values = [log_q16(value) for value in durations]
        rows = dp_leftmost_argmins(values, max_clusters=8)
        checked_trials += 1

        for clusters, args in rows.items():
            rows_checked += 1
            for index, (left_arg, right_arg) in enumerate(zip(args, args[1:])):
                if left_arg > right_arg:
                    first_violation = {
                        "trial": trial,
                        "mode": mode,
                        "durations_ms": durations,
                        "log2_q16": values,
                        "clusters": clusters,
                        "argmins": args,
                        "first_drop": {
                            "end_index": clusters + index + 1,
                            "left_argmin": left_arg,
                            "right_argmin": right_arg,
                        },
                    }
                    break
            if first_violation:
                break
        if first_violation:
            break

    return {
        "experiment": "Empirical DP row-argmin monotonicity search under exact Q16 interval cost",
        "q_format": "Q16",
        "log_lut_segments": SEGMENTS,
        "seed": seed,
        "requested_trials": trials,
        "checked_trials": checked_trials,
        "dp_rows_checked": rows_checked,
        "duration_range_ms": [1, MAX_MS],
        "n_range": [6, 24],
        "max_clusters": 8,
        "input_families": {
            "0": "sorted uniform integer durations",
            "1": "tight uniform jitter around one random base",
            "2": "mixture of 2-5 random centers with +/-20ms jitter",
            "3": "log-uniform durations rounded to integer ms",
            "4": "discrete mixtures of 2-6 sampled integer centers",
        },
        "family_counts": family_counts,
        "result": "counterexample_found" if first_violation else "no_counterexample_in_random_search",
        "counterexample": first_violation,
        "interpretation": (
            "Empirical evidence only. No counterexample does not prove monotone DP "
            "argmins and does not justify exact divide-and-conquer optimization. "
            "The separately recorded Q16 Monge-minor violation still prevents use "
            "of the standard Monge theorem as an exactness certificate."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=50_000)
    parser.add_argument("--seed", type=int, default=20_261_210)
    args = parser.parse_args()
    if args.trials <= 0:
        raise SystemExit("--trials must be positive")
    print(json.dumps(run_search(args.trials, args.seed), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
