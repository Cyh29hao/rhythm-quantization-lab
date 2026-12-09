# Roadmap

Last reviewed: 2026-12-09

The order is intentionally conservative. The next goal is to make the current implementation reproducible and understand FPGA fit, not to add more features.

## P0 — Preserve and index the exact source snapshot

**Status: in progress**

- [x] Preserve the compact serial handoff archive in the current conversation working environment.
- [x] Extract the source tree and inspect the handoff note, source manifest, RTL, testbenches, scripts, and evidence filenames.
- [x] Verify the manifest hashes for the key RTL/testbench/project files against the extracted source.
- [ ] Commit the exact source snapshot to GitHub in a form that can be reconstructed without this chat.
- [ ] Commit raw GHDL, fixed-point, and Diamond evidence logs, retaining failed/timeout logs with clear labels.
- [ ] Preserve the old eight-LED baseline separately and identify it as the last known-good board build.

Completion condition: a fresh clone can reconstruct the source tree and trace every validation claim to a checked-in log.

## P1 — Reproduce software and RTL verification

**Status: partially evidenced**

- [x] Re-run the floating-point oracle from the extracted source package.
- [x] Re-run the fixed-point reference comparison; recorded 1,000/1,000 K agreement and at-most-1 ms representative-value delta reproduce.
- [x] Confirm the latest handoff's captured six-bench GHDL log and additional oracle/boundary logs are present in the source package.
- [ ] Run GHDL on the exact committed source tree without editing the source or test expectations.
- [ ] Record tool versions, exact commands, exit codes, and hashes of the tested files.

Important: GHDL is unavailable in the current maintenance execution environment. The next run must use a machine with GHDL installed; until then, RTL verification is based on captured logs, not a fresh run.

## P2 — Resolve the FPGA resource bottleneck

**Status: blocked by missing successful synthesis**

- [x] Audit the maximum-gap candidate shortcut: raw gaps are unsafe; conservative lower-bound gaps plus exact DP-SSE equality passed the software audit.
- [x] Adopt existential acceptance across equal-SSE global optima; document tie behavior in D-014.
- [x] Generate a backpointer-free Q16 microcode candidate with 741/768 scratch words and a 981-word EBR-targeted program ROM; pass instruction-level VM directed/random checks.
- [ ] Run all six GHDL benches and seeded RTL/oracle comparison on the new candidate.
- [ ] Run Diamond mapping/P&R; confirm LUT4 <= 4,320, EBR <= 10, zero timing errors, and export a fresh JEDEC.
- [ ] Program the candidate, Verify, and compare SW2 raw vs SW3 processed playback on the physical board.
- [ ] Prototype the exact quotient/remainder rewrite from [the width investigation](research/hardware-resource-investigation.md) in a separate RTL snapshot; preserve Q16 and all existing interfaces.
- [ ] Re-run Diamond synthesis on the exact compact serial RTL snapshot and the width-reduced experiment.
- [ ] Obtain an actual mapped resource report (LUT4, registers, EBR, distributed RAM if reported).
- [ ] Determine whether the current failure is logic capacity, memory inference, timing, or project/build configuration.
- [ ] Re-evaluate scratch-memory allocation (current assembler snapshot: 987/1024 words allocated) after narrowing 46-bit DP values to three 16-bit words where safe.
- [ ] Compare the compact serial RTL with the ROM-case experiment without silently replacing exact DP with greedy splitting.
- [ ] If it still does not fit, create a separate experiment branch in the research record: prove an optimization or approximation before changing the implementation.
- [ ] Only after mapping fits, run place-and-route and inspect 12 MHz setup/hold.

Completion condition: either a successful JEDEC and timing report, or a documented, reproducible explanation of why the architecture cannot fit and a justified next design choice.

## P3 — Physical-board acceptance

**Status: not started for the compact serial candidate**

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
- [ ] Obtain a fresh Diamond MRP and timing report for the banked candidate. Only continue to JEDEC if LUT4 <= 4,320, EBR <= 10, and timing closes.
