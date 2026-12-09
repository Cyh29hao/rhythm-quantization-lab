# Research log

This file is the chronological record of decisions and evidence. The current technical definition lives in [DECISIONS.md](DECISIONS.md); the next actions live in [ROADMAP.md](ROADMAP.md). Avoid copying long derivations here when the research report already contains them.

## 2026-12-07 — Project scope established

The piano project was extended to a 16-key range and SW1–SW3 operation. The current research task is deliberately narrower than the whole piano: improve only the SW3 timing quantizer while preserving recording, pitch order, SW1 master enable, SW2 raw replay, LEDs, memory layout, and playback control.

The original SW1–SW3 Codex scope is preserved in [docs/original-project-scope.md](docs/original-project-scope.md).

## 2026-12-08 — Mathematical problem reframed

The earlier common-grid method was judged too restrictive. The research target became a more general quantization problem: take a finite set of noisy continuous duration measurements and explain them using a small number of natural duration levels.

Key decisions:
- Hold (key-down duration) and Rest (release-to-next-onset duration) are separate data streams.
- No requirement that levels be integer multiples of a single smallest beat.
- Use log durations so relative variation is treated consistently across scales.
- For fixed K, use exact one-dimensional contiguous-cluster DP rather than greedy splitting.
- Choose K with an elbow score, then require natural-gap evidence.
- Use the known 1 ms timer resolution to account conservatively for measurement uncertainty.
- Permit a singleton cluster when it is clearly separated; do not impose a two-samples-per-class rule.
- If the stream does not support a reliable partition, pass it through unchanged.
- Rest=0 remains exactly zero.

The complete derivation and limitations are in [research/algorithm-report.md](research/algorithm-report.md).

## 2026-12-08 — Synthetic evaluation and counterexamples

The research report records:
- deterministic timing fixtures for the 49-note Bee melody and 25-note Jingle Bells phrase;
- continuous-distribution false-quantization tests at several sample sizes;
- recovery tests for 2–3 timing levels under multiplicative noise;
- singleton-class tests;
- close-cluster and 1 ms resolution counterexamples.

Important interpretation: the Bee/Jingle pitch sequences were supplied as target melodies, but their Hold/Rest durations are synthetic fixtures, not recordings from the physical board. Monte Carlo rates apply only to the stated synthetic distributions and must not be described as real-user error guarantees.

## 2026-12-09 — Fixed-point reference checked

The captured fixed-point log reports Q16 log-domain arithmetic with a 256-segment lookup/interpolation reference:
- maximum log-domain error: 0.986638 Q16 units;
- 1,000 seeded cases (seed 20261209) matched the floating-point oracle's K decision;
- representative duration outputs differed by at most 1 ms.

In this ChatGPT maintenance session, both the floating-point oracle and fixed-point reference scripts were re-run from the extracted handoff package and reproduced their recorded outputs. GHDL was not installed in this execution environment, so no new RTL simulation claim is made here.

## 2026-12-09 — Compact serial RTL handoff

The latest handoff archive describes a compact serial implementation:
- shared arithmetic datapath;
- on-chip program ROM for the DP instruction sequence;
- exact one-dimensional DP retained; the greedy-split alternative was not merged.

The captured latest regression log records six GHDL benches passing in an isolated copy, with separate oracle and long-duration boundary tests. Some legacy SW3 assertions are adapted in the temporary regression copy; this detail must remain visible when describing the evidence.

## 2026-12-09 — FPGA fit remains unresolved

The captured Diamond evidence is not a successful build:
- two earlier implementations are recorded at 6,254 and 6,022 LUT4;
- the target LCMXO2-4000HC has 4,320 LUT4;
- the compact serial candidate has incomplete synthesis evidence and no successful map, place-and-route, timing closure, or JEDEC export;
- the preserved eight-LED common-grid version remains the last known-good programmed and Verify-passed baseline.

Therefore simulation success must not be conflated with device fit or board acceptance.

## 2026-12-09 — Repository bootstrap and context recovery

The first repository snapshot was created on `main` with:
- project README;
- mathematical report and floating-point oracle;
- implementation specification;
- original project scope;
- project status and validation summary.

The source handoff package was extracted and inspected locally. The exact source manifest identifies the compact serial `rtl/rhythm_fit.vhd`, its testbench, project file, and comparison RTL by SHA-256. A source-only tar archive and an evidence archive were prepared in the working environment, but the archive upload attempt to GitHub was incomplete and the corrupt repository object was removed. Do not treat those archives as committed artifacts until a later upload is verified by fetching and checking the repository object.

The current repository is the durable source of project memory. Each subsequent session should read this log, the decisions, roadmap, status, and recent commits before doing more work.


## 2026-12-09 — Exact arithmetic-width reduction discovered

The DP variance term contains \\(\lfloor S^2/n\rfloor\\). Directly forming \\(S^2\\) requires 52 bits at the current Q16 scale. Using \\(S=qn+r\\), with \\(q=\lfloor S/n\rfloor\\), gives the exact identity:

\\[
\\left\\lfloor\\frac{S^2}{n}\\right\\rfloor
=q(S+r)+\\left\\lfloor\\frac{r^2}{n}\\right\\rfloor.
\\]

For N≤64 and durations ≤30,000ms, the large product is bounded by 46 bits, while the elbow score is bounded by 49 bits. This keeps the existing Q16 arithmetic and changes only how the same integer quotient is computed.

Evidence:
- 1,000,000 seeded quotient/remainder identity checks passed.
- All 16 named fixtures produced identical K and output arrays.
- 10,000 seeded complete streams produced exactly identical K and output arrays between the original Q16 reference and the reduced formula.
- The experiment is reproducible with `python research/width_reduction_experiment.py`.

Lower-precision Q12/Q14/Q15 variants were also tested and rejected as drop-in replacements because they introduced mismatches. The exact identity is therefore the preferred hardware optimization candidate.

**Boundary:** this is a mathematical/software result only. No RTL has yet been changed, and no Diamond mapping or board result has been obtained for the optimized architecture. See [the hardware-width investigation](research/hardware-resource-investigation.md).


## 2026-12-09 — Conservative-gap candidate path audited

The raw-largest-gap shortcut is not an exact replacement for the DP partition. A five-sample K=2 counterexample has a raw-gap candidate SSE of 0.282459 versus the DP minimum 0.238922 (18.22% higher). More importantly, raw-gap ordering can select the wrong cuts even when the exact DP partition passes the existing natural-gap test.

A guarded candidate path was audited:
- rank adjacent gaps by the conservative Q16 lower bound returned by `gap_bounds`, not by raw log-gap size;
- compute the candidate partition SSE with the same integer interval-cost function as DP;
- accept only when candidate SSE is exactly equal to the global DP minimum and the candidate passes the existing natural-gap test.

The proof is based on the existing conservative natural-gap condition: every accepted boundary lower bound is at least twice every within-cluster upper bound and its own uncertainty bound. Therefore all K-1 accepted boundaries are exactly the K-1 largest conservative lower-bound gaps. Exact SSE equality then certifies that this candidate is globally optimal under the Q16 objective.

Reproducible evidence in `research/max_gap_candidate_audit.py`:
- 12,430 exhaustive small-grid (values, K) cases matched exhaustive enumeration of all DP-optimal partitions for the existential natural-gap criterion;
- 1,449 candidate partitions were accepted; 16 cases recovered a natural-gap-passing optimum that the current deterministic DP backpointer tie-break did not select;
- 2,000 seeded random streams (N=3..64) produced no false negatives against an accepted deterministic DP path and no accepted non-optimal candidate;
- raw-gap candidates exceeded the DP minimum in 1,085/2,000 random cases.

Important boundary: this does not reduce the DP arithmetic recurrence or its O(KN^2) transition count. It may remove the need to store/backtrack the DP split table, but the resource saving is unmeasured. The tie case also exposes a specification choice: should acceptance mean that *some* globally optimal partition passes the natural-gap test, or should the current deterministic DP tie-break be preserved? No oracle or RTL behavior was changed in this audit.


## 2026-12-09 — Backpointer-free Q16 microcode candidate generated

The existential equal-SSE tie policy is adopted (see D-014). The hardware candidate retains the full Q16 DP minimum-SSE calculation for every K, but removes the 4 x 64 backpointer table. For each candidate K, it selects the K-1 largest conservative gap lower bounds, marks those boundaries, recomputes the candidate partition SSE using the same 52-bit multiply/divide interval-cost arithmetic, and accepts only on exact equality with the DP minimum plus the existing natural-gap test.

Generated candidate: 981 18-bit program instructions (17,658 bits), represented as a synchronous case ROM with `syn_romstyle = "EBR"`; 741 allocated scratch words within a 768-word / three-EBR scratch array. The old scratch allocation was 987 words and required four 256-word EBR blocks.

Planned EBR budget: scratch 3 + program ROM 2 + lookup 1 + timing RAM 2 + take-memory RAM 2 = 10 EBR. This is a resource plan only; it does not establish successful EBR inference or LUT4 fit. The previous compact-serial build used 6,022 LUT4 against the device limit of 4,320.

Software evidence: Q16 reference vs floating oracle 1,000/1,000 seeded recordings matched K with output delta at most 1 ms; generated VHDL case ROM matches all 981 assembler instructions; instruction-level VM passed 16 directed vectors, one equal-SSE tie, two 64-note/30-second boundary recordings, short captures and 120 random recordings with zero Hold/Rest mismatches. Total 61,098,564 VM instructions, maximum 1,206,509 for one recording.

The VM is not GHDL. The new candidate has not yet passed GHDL, Diamond mapping/P&R, timing, JEDEC export or physical-board listening. The known-good eight-LED baseline remains untouched.


## 2026-12-09 — First GHDL result for the new candidate

GitHub Actions run [48329502177](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48329502177) successfully installed GHDL, materialized the candidate source artifacts, passed the Q16/float and bytecode VM checks, and passed the core `tb_rhythm_fit.vhd` regression. That core bench includes directed fixtures, limits, cancellation and restart.

The banked-EBR candidate completed the 70 seeded GHDL/oracle comparison: all 70 recordings matched the floating oracle's timing and fit decisions. The maximum observed random-recording latency was 6,905,117 clocks (about 0.576 s at 12 MHz). The full six-bench Windows integration regression, Diamond mapping/P&R, timing, JEDEC and physical-board listening have not yet been completed. The GHDL pass must not be described as a Diamond or board pass.


## 2026-12-09 — Q-format precision sweep

Added research/q_precision_sweep.py and research/q_precision_sweep_2026-12-09.md. With seed 20261210 and 5,000 streams per configuration, Q14/256 and Q15/256 each produced five K-selection mismatches; Q15/512 produced two. Maximum output deviation reached 189 ms. Q16/256 produced zero K mismatches and a maximum 1 ms output deviation. All named fixtures passed.

This supports retaining Q16 while pursuing exact width reduction and memory/ROM architecture optimization. Lowering Q precision is not an acceptable shortcut for the current algorithm.
