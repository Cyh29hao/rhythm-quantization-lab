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


## D-013 — Raw gaps are unsafe; only a conservative, DP-certified candidate is eligible

**Decision:** Do not replace exact DP with a partition made from the largest raw adjacent log gaps. If a future implementation uses a candidate partition, its K-1 boundaries must be selected by the largest conservative Q16 gap lower bounds. The candidate may be accepted only when its integer SSE exactly equals the global DP minimum computed with the same Q16 interval-cost arithmetic, and it passes the existing conservative natural-gap test.

**Reason:** Raw-gap ordering can disagree with the global DP optimum, including on inputs where the DP optimum passes the natural-gap test. The conservative lower-bound ordering has a useful property: if any DP-optimal partition passes the current natural-gap test, its boundaries must be the K-1 largest conservative lower-bound gaps. Exact SSE equality then certifies that the candidate is globally optimal.

**Tie-policy boundary:** The audit found equal-SSE cases where the current deterministic DP backpointer path fails the natural-gap test but another equal-cost partition passes. Before changing the oracle or RTL, explicitly choose between (a) accepting when any global optimum passes (the natural interpretation of the model-selection criterion), or (b) preserving the current deterministic backpointer tie-break. The audit script records this behavior.

**Implementation status:** Software research only. The DP minimum is still computed, so the arithmetic transition count is not reduced. Avoiding the split/backpointer table may save scratch memory, but no RTL change, synthesis, or resource saving is claimed.


## D-014 — Use existential acceptance across equal-SSE DP optima

**Decision:** When multiple contiguous partitions have exactly the same global minimum Q16 SSE for a candidate K, accept the candidate if at least one of those globally optimal partitions passes the conservative natural-gap test. Do not preserve the arbitrary first-minimum DP backpointer tie-break as part of the model-selection rule.

**Reason:** The natural-gap criterion is a property of a partition, while the SSE objective can have multiple global minimizers. An implementation-order tie-break should not reject a K when another partition with the same global objective satisfies the stated measurement-separation criterion. The conservative-gap theorem identifies the only possible boundary set for such an accepted partition: the K-1 largest conservative lower-bound gaps. Exact candidate-SSE equality then certifies global optimality.

**Implementation:** The new microcode candidate computes the exact DP minimum, selects those boundaries, recomputes candidate SSE with the same integer arithmetic, and requires exact equality plus the natural-gap test. The updated Q16 and floating-point references use the same existential semantics.

**Compatibility:** This can differ from the previous deterministic reference only in equal-SSE tie cases. The explicit test `[2, 4, 16, 32]`, K=3, is accepted under this policy. The change is intentional and covered by the candidate's software tests.

**Status:** Software-level and instruction-level VM validation passed. GHDL, Diamond, JEDEC and physical-board acceptance remain pending.


## D-015 — Retain Q16 precision for the current SW3 model

**Decision:** Keep Q16 / 256 LUT segments. Do not substitute Q14 or Q15 to reduce arithmetic width under the current elbow and natural-gap rules.

**Evidence:** The reproducible 5,000-stream sweep in research/q_precision_sweep.py found 5 K-selection mismatches for Q14/256 and Q15/256, and 2 for Q15/512. The largest output difference was 189 ms. Q16/256 had zero K mismatches and all outputs within 1 ms over the same 5,000 seeded streams. All named fixtures passed across the four tested configurations.

**Scope:** This rejects these tested lower-precision substitutions; it does not prove Q16 is the only possible representation. Exact arithmetic-width reduction that preserves Q16 values remains allowed.
