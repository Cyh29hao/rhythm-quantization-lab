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

The mathematical oracle, fixed-point experiments, and compact-serial RTL work are preserved in the repository. However, the compact-serial DP candidate **has not passed Diamond mapping**; captured logs report that the design does not fit the target device. It has no deployable JEDEC and must not be programmed. The DP research result must not be confused with the common-grid baseline currently suitable for the board.

## Repository map

- research/ — algorithm report, floating-point oracle, fixed-point experiments, resource audits.
- docs/BOARD_READY_2026-12-09.md — immediate deployment decision and listening procedure.
- docs/PROJECT_STATUS.md — evidence-based status of each research and engineering layer.
- docs/VALIDATION.md — validation record and limitations.
- hardware/candidates/ — preserved backpointer-free research candidate sources.

## Engineering rule

Keep the known-good image separate from experimental RTL. Distinguish mathematical/software validation, RTL simulation, synthesis/mapping, timing closure, JEDEC export, and physical-board acceptance. Never claim a simulation pass proves the design fits or works on the board.
