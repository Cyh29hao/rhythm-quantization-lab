# Rhythm Quantization Lab

A research and engineering project on turning recorded piano performances into cleaner rhythmic playback on a small FPGA.

## Immediate result: a board-ready SW3 build

**For the physical-board demo, use the eight-LED stable baseline.** It is the only version in the recovered handoff with a prebuilt JEDEC, successful Diamond timing/build evidence, and a recorded board FLASH Erase/Program/Verify pass.

- Target: LCMXO2-4000HC-4MG132C at 12 MHz.
- Algorithm: search 41 common grid periods (100–500 ms, 10 ms step), choose the period minimizing total squared adjacent-onset interval error.
- Resource use: 2,270 LUT4, 879 registers, 1,138 SLICE, 4 EBR.
- Timing: 0 setup / 0 hold errors; tool-estimated maximum frequency 18.112 MHz.
- Recorded regression: six GHDL testbench groups and 62 independent SSE oracle cases PASS.
- JEDEC SHA-256: 367fbc1ce5e75924f7534f09bbcf94b040989ff71dbac3472198238093319050.

Deployment and same-take listening instructions: [Board-ready result](docs/BOARD_READY_2026-12-09.md).

## Research candidate: non-uniform Hold/Rest DP

The research direction is more general: independently cluster positive Hold and Rest durations in the log domain, select K using an elbow score and conservative natural-gap test, preserve zero Rest, and pass data through unchanged when no reliable partition is supported.

The mathematical oracle, fixed-point experiments, and compact-serial RTL work are preserved in the repository. The first compact-serial mapping attempt failed with a 6,022 LUT4 result, above the 4,320 limit. A later banked-EBR/QR50 candidate has passed its current GHDL gates, but **has not yet had a fresh Diamond map**. No deployable JEDEC exists for the non-uniform DP candidate, and it must not be programmed. The DP research result must not be confused with the common-grid baseline currently suitable for the board.

## Repository map

- research/ — algorithm report, floating-point oracle, fixed-point experiments, resource audits.
- docs/BOARD_READY_2026-12-09.md — immediate deployment decision and listening procedure.
- docs/PROJECT_STATUS.md — evidence-based status of each research and engineering layer.
- docs/VALIDATION.md — validation record and limitations.
- hardware/candidates/ — preserved backpointer-free research candidate sources.

## Engineering rule

Keep the known-good image separate from experimental RTL. Distinguish mathematical/software validation, RTL simulation, synthesis/mapping, timing closure, JEDEC export, and physical-board acceptance. Never claim a simulation pass proves the design fits or works on the board.


## 2026-12-09 update: backpointer-free candidate

A new non-uniform Q16 candidate has now been generated. It keeps the exact DP minimum-SSE calculation, removes the 4 x 64 backpointer table, uses the K-1 largest conservative gap lower bounds as candidate boundaries, and accepts only when candidate SSE exactly equals the DP minimum and the natural-gap test passes. Equal-SSE partitions use the existential policy recorded in D-014.

- Generated microcode: 981 instructions x 18 bits.
- Scratch allocation: 741 / 768 words, planned for three EBRs.
- Planned EBR budget: 3 scratch + 2 program ROM + 1 lookup + 2 timing + 2 take-memory = 10 EBR.
- Q16/float reference: 1,000 seeded cases, exact K agreement, maximum output delta 1 ms.
- Instruction-level VM: directed, equal-SSE tie, 64-note/30-second, short-capture and 120 random cases passed with zero Hold/Rest mismatches.
- Banked-EBR candidate core GHDL and 70/70 seeded RTL/oracle recordings passed. [Run 48340151526](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48340151526). The exact tested RTL SHA-256 is 562bcae48eff048abc64da8c730efdaf316e096c7df40aeca2b2b5acd817ded7. Diamond mapping and board acceptance remain pending.

**Not yet accepted for hardware:** the new candidate still needs the full six-bench Windows GHDL integration run, successful Diamond mapping/P&R with LUT4 <= 4,320 and EBR <= 10, zero timing errors, a fresh JEDEC, and physical-board programming/listening. Until then, the eight-LED baseline remains the only board-verified image.


## 2026-12-10 update: QR50 exact-arithmetic candidate

The latest hardware experiment changes only how the Q16 interval term floor(S*S/n) is calculated. With S=q*n+r, it uses the exact identity:

[
leftlfloor S^2/nightfloor=q(S+r)+leftlfloor r^2/nightfloor.
]

This preserves the Q16 objective bit-for-bit while narrowing the shared datapath to 50 bits, the serial multiplier operand to 20 bits, and the restoring-divider windows to 26 and 12 cycles.

CI run [48355934805](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48355934805) passed:
- 1,000,000 exact identity checks and 1,000,000 bit-serial arithmetic-model checks;
- Q16 reference comparison: 1,000/1,000 K matches, maximum output delta 1 ms;
- generated 975 microcode words and 735/768 scratch words;
- core GHDL testbench;
- 70/70 seeded GHDL/floating-oracle recordings.

The maximum observed random-recording latency was 6,209,238 clocks (about 0.5174 s at 12 MHz). This is a simulation result, not a Diamond timing report.

Exact tested QR50 RTL SHA-256: 25ddac8044d7baee7db443bcef219965dd561a490446e3985fc592de4810f3d2. Download the exact source from [Actions artifact 16312227288](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48355934805/artifacts/16312227288). The next gate is the local Windows/Diamond run described in [QR50 Windows handoff](tools/QR50_WINDOWS_HANDOFF.md). Until LUT4/EBR fit, 12 MHz timing, and a fresh JEDEC are verified, this remains an experimental candidate and the eight-LED baseline remains the only board-verified image.
