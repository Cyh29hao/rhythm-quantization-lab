#!/usr/bin/env python3
"""Verify an exact narrow-width identity for the SW3 DP variance term.

The baseline and reduced-width variants differ only in how floor(S*S/n) is
computed. All Q16 log/exp, DP, elbow, natural-gap, and mapping behavior is
otherwise identical to the fixed-point reference used in the handoff.
"""

import math
import random

import sw3_nonuniform_oracle as oracle

FRACTION_BITS = 16
SCALE = 1 << FRACTION_BITS
LUT_BITS = 8
LUT_SEGMENTS = 1 << LUT_BITS
MAX_MS = 30_000
LOG_ERROR = 2
LOG_PAIR_ERROR = 2 * LOG_ERROR
LOG_LUT = tuple(round(math.log2(1 + i / LUT_SEGMENTS) * SCALE)
                for i in range(LUT_SEGMENTS + 1))
EXP_LUT = tuple(round(2 ** (i / LUT_SEGMENTS) * SCALE)
                for i in range(LUT_SEGMENTS + 1))


def divide_rounded(numerator: int, denominator: int) -> int:
    return (numerator + denominator // 2) // denominator


def interpolate(lut: tuple[int, ...], fraction: int) -> int:
    index, remainder = divmod(fraction, SCALE // LUT_SEGMENTS)
    return lut[index] + divide_rounded(
        (lut[index + 1] - lut[index]) * remainder, SCALE // LUT_SEGMENTS
    )


def log_q16(value: int) -> int:
    exponent = value.bit_length() - 1
    fraction = (value << (FRACTION_BITS - exponent)) - SCALE
    return exponent * SCALE + interpolate(LOG_LUT, fraction)


def center_ms(log_mean: int) -> int:
    exponent, fraction = divmod(log_mean, SCALE)
    mantissa = interpolate(EXP_LUT, fraction)
    return min(MAX_MS, divide_rounded(mantissa << exponent, SCALE))


def square_divide_baseline(total: int, count: int) -> int:
    return total * total // count


def square_divide_reduced(total: int, count: int) -> int:
    """Exact floor(total**2/count) using a narrower product.

    Write total = q*count + r, 0 <= r < count. Then

        floor(total**2/count) = q*(total+r) + floor(r**2/count).

    With N<=64 and total<=N*log2(30000)*2**16, q is at most 20 bits,
    total+r at most 26 bits, so the only large product is 20x26 = 46 bits.
    """
    quotient, remainder = divmod(total, count)
    return quotient * (total + remainder) + (remainder * remainder) // count


def verify_identity(trials: int = 1_000_000, seed: int = 20261209) -> None:
    rng = random.Random(seed)
    lmax = log_q16(MAX_MS)
    for _ in range(trials):
        count = rng.randint(1, 64)
        total = rng.randint(0, count * lmax)
        assert square_divide_reduced(total, count) == total * total // count
    print(f"Seed {seed}: {trials:,}/{trials:,} quotient-identity checks pass")


def uncertainty_pair(left: int, right: int) -> tuple[int, int]:
    width = (log_q16(left + 1) - log_q16(left - 1)
             + log_q16(right + 1) - log_q16(right - 1))
    uncertainty_low = max(0, (width - 2 * LOG_PAIR_ERROR) // 2)
    uncertainty_high = (width + 2 * LOG_PAIR_ERROR + 1) // 2
    return uncertainty_low, uncertainty_high


def gap_bounds(left: int, right: int, gap: int) -> tuple[int, int, int | None]:
    if left <= 1:
        return 0, 0, None
    low, high = uncertainty_pair(left, right)
    if left == right:
        return 0, 0, high
    return max(0, gap - LOG_PAIR_ERROR - high), max(0, gap + LOG_PAIR_ERROR - low), high


def fit_fixed(values: list[int], square_divide) -> tuple[int | None, list[int]]:
    indexed = sorted((value, index) for index, value in enumerate(values) if value > 0)
    count = len(indexed)
    max_classes = min(6, count)
    if max_classes < 3:
        return None, values.copy()

    logs = [log_q16(value) for value, _ in indexed]
    prefix, squares = [0], [0]
    for value in logs:
        prefix.append(prefix[-1] + value)
        squares.append(squares[-1] + value * value)

    splits = [[0] * (count + 1) for _ in range(max_classes + 1)]
    costs = [0] * (max_classes + 1)
    inf = 1 << 48
    previous = [0] + [inf] * count
    for clusters in range(1, max_classes + 1):
        current = [inf] * (count + 1)
        for end in range(clusters, count + 1):
            best = inf
            for split in range(clusters - 1, end):
                if previous[split] == inf:
                    continue
                sum_log = prefix[end] - prefix[split]
                error = (squares[end] - squares[split]
                         - square_divide(sum_log, end - split))
                candidate = previous[split] + error
                if candidate < best:
                    best = candidate
                    splits[clusters][end] = split
            current[end] = best
        costs[clusters] = current[count]
        previous = current

    gaps = [gap_bounds(indexed[i][0], indexed[i + 1][0], logs[i + 1] - logs[i])
            for i in range(count - 1)]
    chosen, score, groups = None, 0, []
    for clusters in range(2, max_classes):
        elbow = ((max_classes - 1) * (costs[1] - costs[clusters])
                 - (clusters - 1) * (costs[1] - costs[max_classes]))
        if elbow <= score:
            continue
        partition, end = [], count
        for k in range(clusters, 0, -1):
            split = splits[k][end]
            partition.append((split, end))
            end = split
        boundaries = {end - 1 for _, end in partition if end < count}
        within = max(upper for i, (_, upper, _) in enumerate(gaps) if i not in boundaries)
        if any(gaps[i][2] is None or gaps[i][0] < 2 * max(within, gaps[i][2])
               for i in boundaries):
            continue
        chosen, score, groups = clusters, elbow, partition

    adjusted = values.copy()
    for start, end in groups:
        mean = divide_rounded(prefix[end] - prefix[start], end - start)
        center = center_ms(mean)
        for _, index in indexed[start:end]:
            adjusted[index] = center
    return chosen, adjusted


def reference_cases() -> list[tuple[str, list[int]]]:
    return [
        ("C_PHRASE Hold", oracle.C_PHRASE_HOLD),
        ("C_PHRASE Rest", oracle.C_PHRASE_REST),
        ("Bee49 Hold", oracle.BEE49_HOLD),
        ("Bee49 Rest", oracle.BEE49_REST),
        ("Jingle25 Hold", oracle.JINGLE25_HOLD),
        ("Jingle25 Rest", oracle.JINGLE25_REST),
        ("three clusters", [92, 98, 103, 108, 95, 102, 185, 195, 205, 215, 198, 208,
                            370, 390, 410, 430, 395, 420]),
        ("singleton", [96, 101, 103, 98, 195, 202, 208, 800]),
        ("one-tick false edge", [100] * 10 + [101]),
        ("one clear singleton", [100] * 10 + [110]),
        ("five clusters with singletons", [100, 100, 100, 200, 400, 800, 1600]),
        ("all singletons", [100, 200, 400, 800, 1600, 3200]),
        ("one ms and maximum duration", [1, 1, 2, 10, 50, 51, 30000]),
        ("narrow continuum", [190, 195, 202, 198, 205, 192, 201, 197, 203, 199, 194, 206]),
        ("wide continuum", list(range(80, 356, 25))),
        ("not enough positive durations", [0, 200, 201, 0]),
    ]


def random_cases(count: int, seed: int):
    rng = random.Random(seed)
    for case in range(count):
        length = rng.randint(3, 64)
        kind = case % 4
        if kind == 0:
            center = rng.uniform(70, 4000)
            sigma = rng.uniform(0.03, 0.25)
            values = [center * math.exp(rng.gauss(0, sigma)) for _ in range(length)]
        elif kind == 1:
            values = [2 ** rng.uniform(2.0, math.log2(MAX_MS)) for _ in range(length)]
        elif kind == 2:
            centers = [2 ** rng.uniform(5.0, 14.0) for _ in range(rng.randint(2, 4))]
            sigma = rng.uniform(0.02, 0.12)
            values = [rng.choice(centers) * math.exp(rng.gauss(0, sigma)) for _ in range(length)]
        else:
            centers = [rng.randint(1, MAX_MS) for _ in range(rng.randint(1, 6))]
            values = [rng.choice(centers) if rng.random() >= 0.15 else 0
                      for _ in range(length)]
        yield [min(MAX_MS, max(1, int(x + 0.5))) if x > 0 else 0 for x in values]


def main() -> None:
    verify_identity()
    max_log_error = max(abs(log_q16(x) - SCALE * math.log2(x))
                        for x in range(1, MAX_MS + 2))
    assert max_log_error <= LOG_ERROR
    print(f"Q16 log maximum error: {max_log_error:.6f} Q16 units")

    for name, values in reference_cases():
        baseline = fit_fixed(values, square_divide_baseline)
        reduced = fit_fixed(values, square_divide_reduced)
        assert baseline == reduced, name
        print(f"{name}: K={baseline[0]}, exact output match")

    total, seed = 10_000, 20261210
    for values in random_cases(total, seed):
        baseline = fit_fixed(values, square_divide_baseline)
        reduced = fit_fixed(values, square_divide_reduced)
        assert baseline == reduced, values
    print(f"Seed {seed}: {total}/{total} full streams exactly match baseline Q16 K and outputs")

    lmax = log_q16(MAX_MS)
    sum_max = 64 * lmax
    square_sum_max = 64 * lmax * lmax
    score_max = 5 * square_sum_max
    direct_product_bits = (sum_max * sum_max).bit_length()
    reduced_product_bits = (lmax * (sum_max + 63)).bit_length()
    print(f"log2(30000) Q16 max: {lmax} ({lmax.bit_length()} bits)")
    print(f"sum_log upper bound: {sum_max} ({sum_max.bit_length()} bits)")
    print(f"sum_sq upper bound: {square_sum_max} ({square_sum_max.bit_length()} bits)")
    print(f"elbow score upper bound: {score_max} ({score_max.bit_length()} bits)")
    print(f"direct S*S intermediate: {direct_product_bits} bits")
    print(f"reduced q*(S+r) intermediate: at most {reduced_product_bits} bits")


if __name__ == "__main__":
    main()
