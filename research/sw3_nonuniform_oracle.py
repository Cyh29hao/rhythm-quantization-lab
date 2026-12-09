#!/usr/bin/env python3
"""Reference oracle for SW3 non-uniform Hold/Rest quantization.

Pure Python standard library only. This is the mathematical reference model,
not synthesizable VHDL. It uses exact floating-point log2/exp2; the hardware
implementation can use the Q16/LUT approximation validated in the report.
"""
from __future__ import annotations

import math
from typing import Any

K_MAX = 6  # K=6 is the elbow-curve endpoint; selectable K is 2..5
R_THRESHOLD = 2.0
TICK_ERROR_MS = 1.0  # take_memory records integer-millisecond timestamps

# Existing seven-event test vector from sim/tb_rhythm_fit.vhd.
C_PHRASE_HOLD = [155, 180, 372, 165, 174, 388, 160]
C_PHRASE_REST = [0, 34, 184, 38, 31, 219, 0]

# Deterministic simulated timing arrays for the user's 49-note Bee melody.
# These are synthetic, not captured from the physical FPGA board.
BEE49_NOTES = "5334221234555533422135533333234444434553342213551"
BEE49_HOLD = [142,187,365,142,178,361,163,154,154,356,169,161,348,167,155,371,152,161,322,164,161,400,184,158,378,139,166,389,153,150,387,165,155,356,155,164,448,166,161,398,159,163,365,159,153,399,158,159,373]
BEE49_REST = [0,30,184,37,32,220,0,0,37,37,38,32,176,38,31,33,39,0,178,39,37,35,0,41,211,30,37,0,34,34,214,32,0,37,37,36,168,0,38,32,34,36,182,34,36,34,35,0,0]

# Deterministic simulated timing arrays for the user's 25-note Jingle Bells phrase.
# The pitch sequence is exact; the timing template is a plausible synthetic
# short/long articulation pattern with 7% multiplicative jitter.
JINGLE25_NOTES = "3333333512344444333355421"
JINGLE25_HOLD = [148,181,336,173,161,337,162,162,194,168,354,156,138,176,166,310,150,157,171,328,170,160,164,187,453]
JINGLE25_REST = [31,33,145,30,30,171,29,35,32,32,152,32,30,31,32,167,30,28,25,176,31,30,33,29,0]


def _round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def _interval_cost(prefix: list[float], prefix2: list[float], left: int, right: int) -> float:
    """Log-domain SSE for inclusive sorted interval [left, right]."""
    count = right - left + 1
    s = prefix[right + 1] - prefix[left]
    s2 = prefix2[right + 1] - prefix2[left]
    return max(0.0, s2 - s * s / count)


def _segments_from_prev(prev: list[list[int]], k: int, n: int) -> list[tuple[int, int]]:
    segments: list[tuple[int, int]] = []
    right = n
    for kk in range(k, 0, -1):
        left = prev[kk][right]
        if left < 0:
            raise RuntimeError("invalid DP backpointer")
        segments.append((left, right - 1))
        right = left
    segments.reverse()
    return segments


def _natural_gap_ratio(
    sorted_values: list[int], segments: list[tuple[int, int]], tick_error_ms: float = TICK_ERROR_MS
) -> float | None:
    """Conservative natural-gap ratio R_K, accounting for 1 ms quantization.

    For each adjacent pair x_i < x_(i+1):
      g_i = log2(x_(i+1)/x_i)
      u_i = half-log uncertainty of both measured durations, assuming each
            duration can be off by up to +/- 1 ms.
      g_i* = max(0, g_i-u_i)

    Every cluster boundary must be at least twice both the largest adjusted
    within-cluster gap and its own measurement-resolution uncertainty.
    Singleton clusters are allowed; only the whole partition needs at least
    one within-cluster adjacent pair so that R_K is defined.
    """
    n = len(sorted_values)
    boundaries = {right for _, right in segments[:-1]}
    boundary_gaps: list[tuple[float, float]] = []
    within_gaps: list[float] = []

    for i in range(n - 1):
        x1, x2 = sorted_values[i], sorted_values[i + 1]
        if x1 <= tick_error_ms or x2 <= tick_error_ms:
            # A 1 ms or smaller sample cannot support a reliable relative gap.
            g_eff, uncertainty = 0.0, float("inf")
        else:
            gap = math.log2(x2 / x1)
            uncertainty = 0.5 * math.log2((x1 + tick_error_ms) / (x1 - tick_error_ms))
            uncertainty += 0.5 * math.log2((x2 + tick_error_ms) / (x2 - tick_error_ms))
            g_eff = max(0.0, gap - uncertainty)

        if i in boundaries:
            boundary_gaps.append((g_eff, uncertainty))
        else:
            within_gaps.append(g_eff)

    if not boundary_gaps or not within_gaps:
        return None

    max_within = max(within_gaps)
    ratios: list[float] = []
    for boundary_gap, uncertainty in boundary_gaps:
        denominator = max(max_within, uncertainty)
        if not math.isfinite(denominator) or denominator <= 0:
            ratios.append(0.0)
        else:
            ratios.append(boundary_gap / denominator)
    return min(ratios)


def fit_positive_stream(values: list[int]) -> dict[str, Any]:
    """Fit one positive-valued stream (Hold or positive Rest samples).

    Returns accepted=False when the data do not justify discretization. In
    that case the caller must pass the original values through unchanged.
    """
    indexed = [(int(v), i) for i, v in enumerate(values) if int(v) > 0]
    n = len(indexed)
    k_curve_max = min(K_MAX, n)
    if k_curve_max < 3:
        return {"accepted": False, "reason": "too_few_positive_samples", "n": n}

    indexed.sort(key=lambda pair: (pair[0], pair[1]))
    sorted_values = [v for v, _ in indexed]
    y = [math.log2(v) for v in sorted_values]

    prefix = [0.0]
    prefix2 = [0.0]
    for value in y:
        prefix.append(prefix[-1] + value)
        prefix2.append(prefix2[-1] + value * value)

    inf = float("inf")
    dp = [[inf] * (n + 1) for _ in range(k_curve_max + 1)]
    prev = [[-1] * (n + 1) for _ in range(k_curve_max + 1)]
    dp[0][0] = 0.0

    # Exact 1-D K-means DP: every optimal cluster is a contiguous interval
    # after sorting. K is deliberately small (at most six).
    for k in range(1, k_curve_max + 1):
        for right_exclusive in range(k, n + 1):
            best_cost = inf
            best_left = -1
            for left in range(k - 1, right_exclusive):
                candidate = dp[k - 1][left] + _interval_cost(
                    prefix, prefix2, left, right_exclusive - 1
                )
                if candidate < best_cost - 1e-12:
                    best_cost = candidate
                    best_left = left
            dp[k][right_exclusive] = best_cost
            prev[k][right_exclusive] = best_left

    D = [dp[k][n] for k in range(1, k_curve_max + 1)]
    d1, d_end = D[0], D[-1]
    if d1 - d_end <= 1e-14:
        return {"accepted": False, "reason": "no_variance_or_no_elbow", "n": n, "D": D}

    models: dict[int, dict[str, Any]] = {}
    candidates: list[int] = []
    for k in range(1, k_curve_max + 1):
        segments = _segments_from_prev(prev, k, n)
        centers = []
        for left, right in segments:
            mean_log = sum(y[left : right + 1]) / (right - left + 1)
            centers.append(_round_half_up(2.0 ** mean_log))
        models[k] = {"D": D[k - 1], "segments": segments, "centers": centers}

    # K_curve_max is the right endpoint of the elbow curve, not a selectable
    # model. Thus every tested K has at least one within-cluster gap; this does
    # NOT impose a minimum size on every individual cluster.
    for k in range(2, k_curve_max):
        score = (k_curve_max - 1) * (d1 - D[k - 1]) - (k - 1) * (d1 - d_end)
        R = _natural_gap_ratio(sorted_values, models[k]["segments"])
        models[k]["elbow_score"] = score
        models[k]["R"] = R
        if score > 0 and R is not None and R >= R_THRESHOLD:
            candidates.append(k)

    if not candidates:
        return {
            "accepted": False,
            "reason": "no_candidate_passed_elbow_and_natural_gap",
            "n": n,
            "D": D,
            "models": models,
        }

    # Largest elbow score wins; exact ties prefer fewer categories.
    chosen = max(candidates, key=lambda k: (models[k]["elbow_score"], -k))
    model = models[chosen]
    denominator = (k_curve_max - 1) * (d1 - d_end) * math.sqrt(2.0)
    elbow_distance = model["elbow_score"] / denominator if denominator > 0 else 0.0

    # Map sorted cluster members back to their original event indices.
    output = list(values)
    for (left, right), center in zip(model["segments"], model["centers"]):
        for sorted_index in range(left, right + 1):
            original_index = indexed[sorted_index][1]
            output[original_index] = center

    return {
        "accepted": True,
        "n": n,
        "K": chosen,
        "centers": model["centers"],
        "R": model["R"],
        "elbow_distance": elbow_distance,
        "elbow_score": model["elbow_score"],
        "D": D,
        "models": models,
        "output": output,
    }


def quantize_recording(holds: list[int], rests: list[int]) -> dict[str, Any]:
    """Quantize Hold and Rest independently; all zero rests stay exactly zero."""
    hold_fit = fit_positive_stream(holds)
    rest_fit = fit_positive_stream(rests)
    hold_out = hold_fit["output"] if hold_fit["accepted"] else list(holds)
    rest_out = rest_fit["output"] if rest_fit["accepted"] else list(rests)
    return {
        "hold_fit": hold_fit,
        "rest_fit": rest_fit,
        "hold_output": hold_out,
        "rest_output": rest_out,
        "timing_changed": hold_out != holds or rest_out != rests,
    }


def demo() -> None:
    result = quantize_recording(C_PHRASE_HOLD, C_PHRASE_REST)
    print("C_PHRASE Hold:", result["hold_output"])
    print("C_PHRASE Rest:", result["rest_output"])
    print("C_PHRASE K_H/K_R:", result["hold_fit"].get("K"), result["rest_fit"].get("K"))

    bee = quantize_recording(BEE49_HOLD, BEE49_REST)
    print("Bee49 notes:", BEE49_NOTES)
    print("Bee49 K_H/K_R:", bee["hold_fit"].get("K"), bee["rest_fit"].get("K"))
    print("Bee49 centers H/R:", bee["hold_fit"].get("centers"), bee["rest_fit"].get("centers"))

    jingle = quantize_recording(JINGLE25_HOLD, JINGLE25_REST)
    print("Jingle25 notes:", JINGLE25_NOTES)
    print("Jingle25 K_H/K_R:", jingle["hold_fit"].get("K"), jingle["rest_fit"].get("K"))
    print("Jingle25 centers H/R:", jingle["hold_fit"].get("centers"), jingle["rest_fit"].get("centers"))

    print("One-tick outlier accepted?", fit_positive_stream([100] * 10 + [101])["accepted"])
    print("10% outlier K:", fit_positive_stream([100] * 10 + [110]).get("K"))
    print("All-singleton stream accepted?", fit_positive_stream([100,200,400,800,1600,3200])["accepted"])


if __name__ == "__main__":
    demo()