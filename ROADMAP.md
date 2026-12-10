# Roadmap

Last reviewed: 2026-12-10

QR50 fits the target and the JEDEC is verified. The immediate remaining gate is [physical-board acceptance](docs/QR50_ACCEPTANCE_2026-12-10.md), not more RTL optimization.

## P0 — Preserve and index the exact source snapshot

**Status: in progress**

- [x] Preserve the compact serial handoff archive in the current conversation working environment.
- [x] Extract the source tree and inspect the handoff note, source manifest, RTL, testbenches, scripts, and evidence filenames.
- [x] Verify the manifest hashes for the key RTL/testbench/project files against the extracted source.
- [x] Commit a reconstructible project source snapshot to GitHub under `hardware/project/`; the current fitter and core bench are materialized from the canonical compressed candidate sources and QR50 generator.
- [ ] Commit raw GHDL, fixed-point, and Diamond evidence logs, retaining failed/timeout logs with clear labels.
- [ ] Preserve the old eight-LED baseline separately and identify it as the last known-good board build.

Completion condition: a fresh clone can reconstruct the source tree and trace every validation claim to a checked-in log.

## P1 — Reproduce software and RTL verification

**Status: GHDL core and five system benches passed with the display adapter**

- [x] Re-run the floating-point oracle from the extracted source package.
- [x] Re-run the fixed-point reference comparison; recorded 1,000/1,000 K agreement and at-most-1 ms representative-value delta reproduce.
- [x] Confirm the latest handoff's captured six-bench GHDL log and additional oracle/boundary logs are present in the source package.
- [x] Run the exact generated QR50 RTL through the core GHDL testbench in Actions run 48355934805.
- [x] Run 70 seeded QR50 RTL/floating-oracle recordings: 70/70 passed.
- [x] Record exact QR50 RTL SHA-256 and microcode/scratch sizes.
- [x] Confirm the exact QR50 core and five adapter-equipped system benches in GHDL.

GHDL and the Windows Diamond build are separate verification stages.

## P2 — Resolve the FPGA resource bottleneck

**Status: QR50 mapped and met timing; prior candidates remain research history**

- [x] Audit the maximum-gap candidate shortcut: raw gaps are unsafe; conservative lower-bound gaps plus exact DP-SSE equality passed the software audit.
- [x] Adopt existential acceptance across equal-SSE global optima; document tie behavior in D-014.
- [x] Generate a backpointer-free Q16 microcode candidate with 741/768 scratch words and a 981-word EBR-targeted program ROM; pass instruction-level VM directed/random checks.
- [x] Run core GHDL regression and 70 seeded RTL/oracle comparisons on QR50 (Actions 48355934805; 70/70).
- [x] Confirm the core plus five system benches with the verified display adapter.
- [x] Run QR50 Diamond mapping/P&R and export JEDEC: 3736/4320 LUT4, 10/10 EBR, zero timing errors.
- [ ] Program the candidate, Verify, and compare SW2 raw vs SW3 processed playback on the physical board.
- [x] Prototype the exact quotient/remainder rewrite in a separate QR50 RTL snapshot; preserve Q16 and all existing interfaces.
- [x] Inspect the final QR50 MRP and 12 MHz timing reports.
- Research other architecture changes only if a new measured issue warrants it.

Completion condition: either a successful JEDEC and timing report, or a documented, reproducible explanation of why the architecture cannot fit and a justified next design choice.

## P3 — Physical-board acceptance

**Status: pending for QR50; eight-LED version remains the rollback**

- [ ] Keep the old eight-LED image as rollback.
- [ ] Program only after the new build has passed simulation, mapping, and timing checks.
- [ ] Record the programmed JEDEC hash and Programmer Verify result.
- [ ] Record same-take comparisons: SW2 raw replay vs SW3 processed replay.
- [ ] Test both user-provided melodies: Bee and Jingle Bells.
- [ ] Record whether the sound improvement is audible and whether the LED timing-direction indicators agree with the actual changes.

Completion condition: both melodies have reproducible board observations, not just simulation fixtures.

## P4 — Research extensions (deferred)

- Do not implement SW4, harmony optimization, machine learning, or melody continuation as part of the current task.
- Revisit broader rhythmic inference only after SW3 is stable and board-verified.
- Any new research question must have its own hypothesis, test data, failure cases, and resource budget.

## Definition of done

SW3 is complete only when all four layers are separately evidenced:
1. mathematical algorithm and synthetic behavior;
2. reproducible floating-point/fixed-point reference;
3. RTL regression plus successful target-device build and timing;
4. physical-board acceptance on the same recorded takes.

- [x] Validate banked-EBR candidate functionality: core GHDL and 70/70 seeded RTL/oracle recordings passed.
- Superseded by the verified QR50 build; the older banked candidate remains research history.


## Current best research candidate — QR50 (2026-12-10)

The exact quotient/remainder transformation has been generated and passed its current CI gates:

- 1,000,000 exact arithmetic identity checks and 1,000,000 bit-serial model checks passed.
- 1,000/1,000 Q16 reference comparisons matched K; maximum output difference among equal-K cases was 1 ms.
- Generated microcode: 975 words; scratch allocation: 735/768 words.
- Core GHDL testbench passed.
- Seeded RTL/oracle comparison: 70/70 passed.
- Maximum observed seeded simulation latency: 6,209,238 clocks (~0.5174 s at 12 MHz).
- Exact QR50 RTL SHA-256: 25ddac8044d7baee7db443bcef219965dd561a490446e3985fc592de4810f3d2.

The exact tested RTL is available from [Actions artifact 16312227288](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48355934805/artifacts/16312227288). Use [the Windows/Diamond acceptance script](tools/verify_qr50_on_windows.ps1) against a fresh copy of the NOBP candidate project. The script does not run the old assembler and does not program the board.

The observed build and exact JEDEC are documented in [QR50 acceptance](docs/QR50_ACCEPTANCE_2026-12-10.md). The remaining decision point is physical-board playback.
