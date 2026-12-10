# Historical validation record: compact-serial and banked-EBR candidates

> 本文是 M5 之前的实验日志，不是当前验收状态。当前算法、仿真、构建与实板结果见 [SW3-M5 技术说明](SW3_M5.md)。

Maintenance rerun on 2026-12-09: the extracted floating-point oracle and fixed-point reference were executed again and reproduced the outputs below. GHDL is not installed in this maintenance environment, so the RTL regression has not been freshly rerun here; the GHDL claims below refer to captured logs from the handoff package.

This page summarizes the evidence included in the 2026-12-09 compact-serial handoff archive. The logs themselves should be retained alongside the source snapshot when the hardware directory is populated.

## 1. Floating-point oracle

The recorded oracle output is:

- C_PHRASE Hold: `[167, 167, 380, 167, 167, 380, 167]`
- C_PHRASE Rest: `[0, 34, 201, 34, 34, 201, 0]`
- C_PHRASE selected classes: `K_H=2, K_R=2`
- Bee49 selected classes: `K_H=2, K_R=2`; centers Hold `[160, 375]`, Rest `[35, 191]`
- Jingle25 selected classes: `K_H=3, K_R=2`; centers Hold `[165, 333, 453]`, Rest `[31, 162]`
- `[100] * 10 + [101]`: rejected
- `[100] * 10 + [110]`: K=2
- all-singleton stream `[100,200,400,800,1600,3200]`: rejected

The Bee49 and Jingle25 Hold/Rest durations are deterministic synthetic fixtures, not measurements captured from the physical board. Their pitch sequences were supplied as target melodies; the timing arrays were constructed for algorithm regression.

## 2. Fixed-point numerical comparison

The captured `fixed-point-reference.log` reports:
- Q16 log-domain maximum error: 0.986638 Q16 units;
- all named fixtures chose the same K in floating-point and fixed-point references;
- seed `20261209`: 1,000/1,000 cases matched K;
- representative outputs differed by at most 1 ms.

This validates the software fixed-point reference against the software floating-point oracle. It does not prove that the RTL ROM/LUT arithmetic is equivalent, nor that the design fits the FPGA.

## 3. GHDL

### Baseline

`ghdl-baseline.log` records the original six-bench baseline before the non-uniform RTL change. The old SW3 expectations pass, including the previous 190 ms best-grid fixture.

### Latest compact-serial regression

`ghdl-new.log` records all six original benches passing in an isolated copy. The script states that only obsolete SW3 timing/LED expectations and their descriptions are adapted in that copy.

Recorded coverage includes:
- 16 pitches and display digits;
- score playback and control;
- live recording, repeated notes, overlapping keys, stop/restart;
- both 49-note melodies;
- 64-note capacity and note order;
- SW1 disable/re-enable and KEY4 clear behavior;
- debounce and 8 ms recordings;
- original Hold/Rest replay;
- independent Hold/Rest quantization;
- per-event output, fallback, limits, cancel/restart;
- adjustment indicator and per-note Hold/Rest direction behavior.

The earlier `ghdl-host-timeout.log` is a failed/timeout run. It is retained as evidence of an earlier test-runner timeout; it must not be reported as the final regression result.

### Additional oracle and boundary tests

- `ghdl-oracle-bram.log`: eight seeded recordings matched the oracle timing and fit decisions.
- `ghdl-oracle-bram-latency.log`: five actual RTL inputs matched the oracle; the log also records completion clocks for those inputs.
- `ghdl-long-centers.log`: four fixtures near the 30-second timing boundary passed.
- `ghdl-latency.log`: recorded completion latency for the seven-event phrase, Jingle25, Bee49, and full 64-note case. Full64 completed in 1,559,234 clocks in that isolated test.

A separate older `ghdl-oracle.log` records 70 seeded RTL inputs passing, but the handoff note identifies this as an earlier version. Do not combine it with the latest eight-case result without noting the source-version difference.

## 4. Diamond

The latest handoff note is explicit: there is no successful mapping report, no place-and-route timing report, and no new JEDEC for the compact serial candidate.

Two early versions are recorded at 6,254 and 6,022 LUT4, above the target device's 4,320 LUT4 capacity. The compact serial candidate and ROM-case experiment have incomplete synthesis logs. The captured `diamond-build.log` ends in a map failure:

`ERROR - map: Design doesn't fit into device specified`

The `diamond-summary.log` records JEDEC export failure. These are not passing build results.

## 5. Physical board

The old eight-LED baseline is recorded as programmed and Verify-passed. The compact serial non-uniform candidate has not been recorded as successfully programmed or listened to on the physical board. Final acceptance still requires comparing SW2 raw replay and SW3 processed replay using the same recorded performance.


## 6. Exact width-reduction experiment

Command: `python research/width_reduction_experiment.py`

Recorded output:
- Q16 log maximum error: 0.986638 Q16 units;
- 1,000,000/1,000,000 quotient-identity checks passed;
- all 16 named fixtures matched the baseline Q16 K and output arrays exactly;
- seed 20261210: 10,000/10,000 full streams matched the baseline Q16 K and output arrays exactly;
- direct \\(S^2\\) intermediate: 52 bits; reduced \\(q(S+r)\\) product: at most 46 bits;
- conservative elbow-score bound: 49 bits.

This confirms exact software equivalence of the arithmetic rewrite. It does not establish RTL correctness, LUT savings, FPGA fit, timing closure, or board behavior.


## 7. Conservative-gap DP candidate audit

Command: `python research/max_gap_candidate_audit.py`

The script imports the Q16 log, conservative gap-bound, and exact quotient/remainder helpers from `research/width_reduction_experiment.py`. All candidate/DP SSE comparisons use the same integer Q16 interval-cost objective.

Recorded output:
- `[100,110,150,200,250]`, K=2: raw-largest-gap SSE 0.282459; DP minimum 0.238922. The raw candidate is not DP-optimal.
- `[2,3,1000,1300,1400,1500,1600]`, K=3: the raw-gap candidate is not DP-optimal, while the conservative-lower-gap candidate exactly matches the DP minimum (SSE 0.220959) and passes the natural-gap test.
- `[2,4,16,32]`, K=3: two equal-SSE optima exist. The deterministic DP path fails natural-gap; the conservative candidate has the same minimum SSE and passes.
- 12,430 exhaustive small-grid (values, K) cases matched exhaustive enumeration of all minimum-SSE partitions for the existential natural-gap rule; 1,449 candidate acceptances and 16 deterministic tie-break recoveries.
- Seed 20261210: 2,000 random streams of length 3–64; no false negatives against accepted deterministic DP paths and no accepted non-optimal candidates. Raw-gap candidates had SSE above the DP minimum in 1,085 cases.

This is software-level evidence, not a hardware result. The candidate path still needs the DP minimum, so it does not reduce DP transition count. It may eliminate backpointer storage; that benefit has not been measured. The tie-policy difference is unresolved, and no RTL was changed.


## 8. Backpointer-free Q16 candidate — software and implementation gates

Completed software checks:
- Updated Q16 reference vs floating-point oracle: 1,000/1,000 seeded recordings matched K; output delta <= 1 ms.
- Assembler generated 981 18-bit instructions and allocated 741/768 scratch words.
- Generated VHDL case ROM was parsed back and matched all 981 assembler words exactly.
- Instruction-level VM passed 16 directed vectors, one equal-SSE tie case, two exact 64-note/30-second boundary recordings, short captures and 120 random recordings; zero Hold/Rest mismatches. It executed 61,098,564 interpreted instructions total, maximum 1,206,509 for one recording.

The planned EBR allocation is 10 total: 3 scratch, 2 program ROM, 1 lookup, 2 timing RAM, 2 take-memory RAM. This is arithmetic capacity planning, not a Diamond report.

Results on this new candidate:
- Core GHDL `tb_rhythm_fit.vhd` regression passed on GitHub Actions, including directed cases, capacity/boundary checks, cancel/restart;
- 70 seeded GHDL/oracle recordings passed on banked RTL (70/70; max observed random latency 6,905,117 clocks);
- The full six-bench Windows integration regression has not yet run;
- Diamond mapping and P&R, actual LUT4/FF/EBR use, timing closure;
- fresh JEDEC export;
- physical-board programming, Verify and listening.

Do not transfer historical GHDL passes or the old eight-LED JEDEC to this candidate.


Run: [GitHub Actions 48329502177](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48329502177). The core GHDL pass is not a Diamond synthesis or physical-board result.


## 9. Q-format precision sensitivity

Run:

```bash
python3 research/q_precision_sweep.py --trials 5000
```

Seed 20261210, same random input generator for every configuration:
- Q14/256: 5 K mismatches; 6 outputs differ by more than 1 ms; maximum delta 189 ms.
- Q15/256: 5 K mismatches; 6 outputs differ by more than 1 ms; maximum delta 189 ms.
- Q15/512: 2 K mismatches; 2 outputs differ by more than 1 ms; maximum delta 189 ms.
- Q16/256: 0 K mismatches; 0 outputs differ by more than 1 ms; maximum delta 1 ms.
- All named fixtures passed in every configuration.

The experiment is a software comparison against the floating-point oracle. It does not measure RTL area or FPGA resources. The supported engineering decision is to retain Q16 and seek exact width reductions instead of lowering precision.


## 10. Banked-EBR candidate GHDL result

Workflow: [48340151526](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48340151526). The banked candidate was generated from the exact compressed source and passed the core VHDL testbench plus 70/70 seeded RTL/oracle recordings. The log confirms all 981 instruction words are preserved and all 70 recordings match the floating oracle's timing and fit decisions. Maximum observed random-recording latency: 6,905,117 clocks (about 0.576 s at 12 MHz). The tested RTL SHA-256 is 562bcae48eff048abc64da8c730efdaf316e096c7df40aeca2b2b5acd817ded7. This is GHDL evidence only; no Diamond mapping, timing closure, JEDEC or physical-board claim follows.
