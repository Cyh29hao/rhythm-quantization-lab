# Research and engineering decisions

Last reviewed: 2026-12-09

This file records decisions that should not be silently reopened or changed. New evidence may supersede a decision, but the reason and date must be recorded.

## D-001 — Research only the SW3 timing transform

**Decision:** The active algorithm task is limited to SW3 Hold/Rest duration quantization.

**Preserve:** pitch values and note order, recording format, SW1 master enable, SW2 raw replay, LED behavior, take capacity, 30-second limit, playback state machine, and synchronous RAM interface.

**Out of scope:** SW4, harmony optimization, ML-based melody rewriting, melody continuation, cumulative onset-error optimization, and unrelated refactoring.

**Reason:** The user explicitly chose a narrow, high-completion implementation and wants the rest of the stable project left untouched.

## D-002 — Hold and Rest are independent streams

**Decision:** Fit positive Hold durations and positive Rest durations independently. They may select different K values and different representative durations. Rest=0 is excluded from clustering and preserved exactly.

**Reason:** Key-down duration and release gap are different physical actions and need not share one timing scale.

## D-003 — Use log-domain representatives

**Decision:** Transform positive durations by (y_i=\log_2 x_i). Cluster means are calculated in log space and mapped back with the geometric mean.

**Reason:** Relative timing deviations are more meaningful than equal absolute millisecond differences across different duration scales.

## D-004 — Exact contiguous 1-D DP for fixed K

**Decision:** For each candidate K, use the globally optimal contiguous partition of the sorted log-duration samples, minimizing within-cluster squared error. Do not replace this with greedy splitting while claiming exact DP.

**Reason:** Greedy local gap selection can miss the global minimum for a fixed K; DP gives a clear, reproducible optimum.

## D-005 — K candidates and elbow score

**Decision:** Scan K=1..6. K=6 is only the right endpoint used to calculate elbow scores. Eligible K are 2..5. Use the integer-scaled elbow score:

[
S_K=(K_{max}-1)(D_1-D_K)-(K-1)(D_1-D_{K_{max}})
]

Only (S_K>0) is eligible. Among candidates that also pass the natural-gap test, choose maximum (S_K); ties choose the smaller K. Do not introduce a tunable lambda penalty.

**Reason:** This makes the number of levels data-driven without an arbitrary complexity coefficient and prevents the all-singleton solution from becoming the selected model.

## D-006 — Natural-gap criterion R ≥ 2 with timer uncertainty

**Decision:** Use the conservative log-gap criterion documented in the research report. Account for the known 1 ms integer timing resolution with the uncertainty term. Every boundary must have a conservative gap at least twice the largest within-cluster gap / boundary uncertainty reference.

**Reason:** The algorithm should only introduce a new timing level when the boundary is materially clearer than ordinary within-level jitter and the timer's quantization uncertainty.

## D-007 — Singleton clusters are allowed

**Decision:** Do not require every class to contain at least two samples. A clearly isolated single observation may form its own class. A partition consisting entirely of singleton classes has no within-class gap reference and is rejected.

**Reason:** A fixed minimum class population would incorrectly discard a legitimate rare but well-separated duration. The global natural-gap test is the evidence threshold.

## D-008 — Conservative pass-through on weak evidence

**Decision:** If no K satisfies both positive elbow score and (R_K\ge2), pass that entire data stream through unchanged. Hold and Rest can independently succeed or fall back.

**Reason:** A false rhythmic structure is worse than preserving the original performance.

## D-009 — Fixed-point reference is not RTL proof

**Decision:** Q16/LUT numerical agreement against the Python oracle is software-level evidence only. It does not prove synthesizability, timing closure, device fit, or physical-board behavior.

**Reason:** Keep algorithm correctness, RTL behavior, FPGA implementation, and board acceptance as separate claims.

## D-010 — Preserve the old eight-LED build as rollback

**Decision:** The common-grid eight-LED build remains the known-good rollback baseline. The compact serial non-uniform candidate is experimental until it passes Diamond and board acceptance.

**Reason:** The latest handoff records the old version as programmed and Verify-passed, while the compact serial candidate has no successful JEDEC.

## D-011 — No claim without traceable evidence

**Decision:** Every validation statement must name its source version, tool/log, and test layer. Synthetic durations must never be described as board recordings. Failed/timeout logs remain available and are labelled as failures.

**Reason:** Prevent regression evidence, synthetic examples, and physical acceptance from being conflated.


## D-012 — Preserve Q16; use exact quotient/remainder decomposition as the next RTL candidate

**Decision:** Do not lower the fixed-point precision to reduce hardware width. For the DP term \\(\\lfloor S^2/n\\rfloor\\), use the exact identity \\(q(S+r)+\\lfloor r^2/n\\rfloor\\), where \\(S=qn+r\\). This is mathematically identical to the current integer calculation.

**Evidence:** One million identity checks, all named fixtures, and 10,000 complete seeded streams matched the baseline Q16 implementation exactly.

**Status:** Approved as the next implementation candidate, not yet implemented in VHDL. The RTL must still be simulated and synthesized before any claim of resource savings.
