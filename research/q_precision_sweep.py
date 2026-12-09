#!/usr/bin/env python3
"""Reproduce Q14/Q15/Q16 precision sensitivity against the float oracle.

The exact NOBP fixed-point reference is loaded from the repository's compressed
handoff source, then its Q format and LUT segmentation are parameterized. This
is a software numerical experiment only; it does not measure RTL or FPGA area.
"""
from __future__ import annotations
import argparse
import lzma
import math
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load_reference():
    source_path = ROOT / "hardware/candidates/fixed_point_reference.py.xz"
    source = lzma.decompress(source_path.read_bytes()).decode("utf-8")
    module = types.ModuleType("precision_reference")
    module.__file__ = str(source_path)
    exec(compile(source, str(source_path), "exec"), module.__dict__)
    return module


def configure(module, q: int, segments: int):
    index_bits = int(math.log2(segments))
    if 1 << index_bits != segments or q <= index_bits:
        raise ValueError("segments must be a power of two and Q must exceed index bits")
    module.FRACTION_BITS = q
    module.SCALE = 1 << q
    module.LUT_BITS = index_bits
    module.LUT_SEGMENTS = segments
    module.LOG_LUT = tuple(round(math.log2(1 + i / segments) * module.SCALE)
                           for i in range(segments + 1))
    module.EXP_LUT = tuple(round(2 ** (i / segments) * module.SCALE)
                           for i in range(segments + 1))
    max_error = max(abs(module.log_q16(x) - module.SCALE * math.log2(x))
                    for x in range(1, module.MAX_MS + 2))
    module.LOG_ERROR = math.ceil(max_error + 1e-12)
    module.LOG_PAIR_ERROR = 2 * module.LOG_ERROR
    return max_error


def compare(module, values):
    floating = module.oracle.fit_positive_stream(values)
    expected_k = floating.get("K") if floating.get("accepted") else None
    expected = floating.get("output") if floating.get("accepted") else values.copy()
    actual_k, actual = module.fit_fixed(values)
    delta = max((abs(a - b) for a, b in zip(expected, actual)), default=0)
    return expected_k, actual_k, delta


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=20261210)
    parser.add_argument("--configs", nargs="+",
                        default=["14:256", "15:256", "15:512", "16:256"])
    args = parser.parse_args()

    for config in args.configs:
        q_text, segments_text = config.split(":", 1)
        q, segments = int(q_text), int(segments_text)
        reference = load_reference()
        max_error = configure(reference, q, segments)

        fixture_mismatches = 0
        fixture_delta = 0
        for _name, values in reference.reference_cases():
            expected_k, actual_k, delta = compare(reference, values)
            fixture_mismatches += expected_k != actual_k or delta > 1
            fixture_delta = max(fixture_delta, delta)

        k_mismatches = 0
        outputs_over_1ms = 0
        max_delta = 0
        accepted = 0
        examples = []
        for case, values in enumerate(reference.random_cases(args.trials, args.seed)):
            expected_k, actual_k, delta = compare(reference, values)
            accepted += actual_k is not None
            k_mismatches += expected_k != actual_k
            outputs_over_1ms += delta > 1
            max_delta = max(max_delta, delta)
            if expected_k != actual_k and len(examples) < 2:
                examples.append((case, expected_k, actual_k, delta, values))

        print(
            f"Q{q}/{segments}: max_log_error={max_error:.4f} Q-units; "
            f"conservative_E={reference.LOG_ERROR}; fixtures_mismatched={fixture_mismatches}; "
            f"random={args.trials}; K_mismatches={k_mismatches}; "
            f"outputs_over_1ms={outputs_over_1ms}; max_output_delta={max_delta} ms; "
            f"accepted={accepted}; fixture_max_delta={fixture_delta} ms"
        )
        for example in examples:
            print("  K-mismatch example:", example)


if __name__ == "__main__":
    main()
