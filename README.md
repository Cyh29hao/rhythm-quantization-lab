# Rhythm Quantization Lab

A research and engineering project on turning recorded piano performances into cleaner rhythmic playback on a small FPGA.

## Current acceptance image: QR50

The non-uniform Hold/Rest QR50 image passed core and system GHDL tests, 70 seeded RTL/oracle comparisons, and Lattice Diamond at 12 MHz (3736/4320 LUT4, 10/10 EBR, zero setup/hold errors). The exported JEDEC is checksum-verified. **Physical playback is not yet verified.**

Start with [QR50 acceptance and same-take listening](docs/QR50_ACCEPTANCE_2026-12-10.md). The [eight-LED common-grid build](docs/BOARD_READY_2026-12-09.md) remains the historical board-verified fallback, not the non-uniform version.

## Repository map

- research/ — algorithm report, floating-point oracle, fixed-point experiments, resource audits.
- docs/BOARD_READY_2026-12-09.md — historical eight-LED fallback and listening procedure.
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

`floor(S²/n) = q(S+r) + floor(r²/n)`.

This preserves the Q16 objective bit-for-bit while narrowing the shared datapath to 50 bits, the serial multiplier operand to 20 bits, and the restoring-divider windows to 26 and 12 cycles.

CI run [48355934805](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48355934805) passed:
- 1,000,000 exact identity checks and 1,000,000 bit-serial arithmetic-model checks;
- Q16 reference comparison: 1,000/1,000 K matches, maximum output delta 1 ms;
- generated 975 microcode words and 735/768 scratch words;
- core GHDL testbench;
- 70/70 seeded GHDL/floating-oracle recordings.

The maximum observed random-recording latency was 6,209,238 clocks (about 0.5174 s at 12 MHz). This is a simulation result, not a Diamond timing report.

Exact tested QR50 RTL SHA-256: 25ddac8044d7baee7db443bcef219965dd561a490446e3985fc592de4810f3d2. Download the exact source from [Actions artifact 16312227288](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48355934805/artifacts/16312227288). The completed Diamond result and physical acceptance steps are indexed in [QR50 acceptance](docs/QR50_ACCEPTANCE_2026-12-10.md).
