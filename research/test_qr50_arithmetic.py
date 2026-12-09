#!/usr/bin/env python3
"""Cycle-level integer model for the QR50 exact Q16 variance operation."""
import random

WORD_BITS = 50
MASK = (1 << WORD_BITS) - 1
L_MAX_Q16 = 974_696


def restoring_div_shifted(numerator: int, divisor: int, bits: int, shift: int):
    qreg = (numerator << shift) & MASK
    remainder = 0
    for _ in range(bits):
        remainder_bit = (remainder << 1) | ((qreg >> 49) & 1)
        qreg = (qreg << 1) & MASK
        if remainder_bit >= divisor:
            remainder = remainder_bit - divisor
            qreg |= 1
        else:
            remainder = remainder_bit
    return qreg, remainder


def serial_mul(a: int, b: int) -> int:
    acc = 0
    multiplicand = a
    multiplier = b
    while multiplier:
        if multiplier & 1:
            acc = (acc + multiplicand) & MASK
        multiplicand = (multiplicand << 1) & MASK
        multiplier >>= 1
    return acc


def qr50_variance(total: int, count: int) -> int:
    quotient_reg, remainder = restoring_div_shifted(total, count, 26, 24)
    quotient = quotient_reg & ((1 << 20) - 1)
    main_product = serial_mul(total + remainder, quotient)
    remainder_square = serial_mul(remainder, remainder)
    residual_reg, _ = restoring_div_shifted(remainder_square, count, 12, 38)
    residual = residual_reg & ((1 << 12) - 1)
    return (main_product + residual) & MASK


def main():
    rng = random.Random(20261210)
    trials = 1_000_000
    for index in range(trials):
        count = rng.randint(1, 64)
        total = rng.randint(0, count * L_MAX_Q16)
        actual = qr50_variance(total, count)
        expected = total * total // count
        if actual != expected:
            raise AssertionError((index, total, count, actual, expected))

    max_total = 64 * L_MAX_Q16
    max_main_product = L_MAX_Q16 * (max_total + 63)
    max_elbow_magnitude = 5 * 64 * L_MAX_Q16 * L_MAX_Q16
    assert max_total < (1 << 26)
    assert L_MAX_Q16 < (1 << 20)
    assert 63 < (1 << 6)
    assert max_main_product < (1 << 46)
    assert max_elbow_magnitude < (1 << 49)

    print(f"PASS: {trials:,}/{trials:,} QR50 cycle-model results equal total**2//count")
    print("PASS: S<2^26, q<2^20, r<2^6, q*(S+r)<2^46, elbow<2^49")
    print("PASS: shifted 26-cycle and 12-cycle restoring-divider windows")


if __name__ == "__main__":
    main()
