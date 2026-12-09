# SW3 backpointer-free Q16 hardware candidate

**Date:** 2026-12-09  
**Branch:** `main`  
**Status:** software, instruction-level VM, core GHDL testbench and 70 seeded GHDL/oracle recordings passed on the banked-EBR candidate; Diamond and board acceptance pending.

## Algorithm and tie policy

The candidate retains the exact Q16 one-dimensional DP calculation of the global minimum within-cluster SSE for every candidate K. It removes the 4 x 64 DP backpointer table.

For each K, the microcode selects the K-1 largest conservative Q16 lower-bound adjacent gaps, marks those split positions, recomputes the candidate partition SSE using the same integer interval-cost arithmetic as DP, and accepts only if:
- candidate SSE equals the DP global minimum exactly;
- the conservative natural-gap test passes.

D-014 resolves equal-SSE behavior: accept if any global minimum-SSE partition passes natural-gap. This avoids making acceptance depend on an arbitrary first-minimum backpointer order. The Q16 and floating-point references were updated to use this same existential policy.

## Generated implementation

- Program: 981 instructions x 18 bits = 17,658 bits.
- Scratch: 741 allocated words in a 768-word array.
- Program ROM: synchronous case ROM with `syn_romstyle = "EBR"`.
- Scratch allocation drops from 987 words (four 256-word EBR blocks) to 741 words (three blocks).

Planned EBR budget:
- scratch: 3;
- program ROM: 2;
- log/exp lookup: 1;
- timing RAM: 2;
- take-memory RAM: 2;
- total: 10 EBR.

This is a capacity plan, not a synthesis result. The prior compact serial candidate used 6,022 LUT4 against the 4,320 LUT4 limit. The new candidate must still prove LUT4 <= 4,320, EBR <= 10, zero timing errors, successful P&R and JEDEC export.

## Software evidence

- Updated Q16 reference vs floating oracle: 1,000/1,000 seeded recordings matched K; output delta at most 1 ms.
- Generated VHDL ROM was parsed back and matched all 981 assembler instructions.
- Instruction-level VM: 16 directed vectors, one equal-SSE tie, two exact 64-note/30-second boundary recordings, short captures and 120 random recordings; zero Hold/Rest mismatches.
- Total VM work: 61,098,564 interpreted instructions; maximum 1,206,509 for one recording.

The VM checks assembler control flow, scratch addressing and output behavior; separately, the core `tb_rhythm_fit.vhd` GHDL regression has passed on [GitHub Actions run 48329502177](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48329502177), including directed, limit, cancellation and restart cases.

## Next acceptance gates

1. [x] Finish the 70 seeded GHDL/oracle recordings in GitHub Actions (70/70 passed).
2. Run the full six-bench Windows integration suite.
3. Run Diamond mapping/P&R and inspect actual LUT4/FF/EBR and timing reports.
4. Export a fresh JEDEC.
5. Program the candidate copy, run Erase/Program/Verify, then listen to SW2 raw and SW3 processed replay using the same recording.

The known-good eight-LED build remains the last board-verified version. No new JEDEC or board success is claimed.


## Banked EBR structural variant — 2026-12-09

A new isolated generator is committed at hardware/candidates/v2/make_ebr_banked_candidate.py. It transforms the existing NOBP Q16 RTL without changing the 981 microcode words, arithmetic, state transitions, or external interface:

- The 981 x 18-bit synchronous program ROM is split into two explicitly EBR-attributed banks of 512 and 469 words.
- The 768-word scratch store is split into three 256 x 16 banks, each explicitly marked syn_ramstyle = "block_ram".
- The output ROM bank select is registered on the same clock edge as both ROM outputs, preserving the original synchronous fetch timing.

The old Diamond MRP listed four 256-deep scratch EBRs and 10 EBRs total. The intended new allocation is 3 scratch + 2 program ROM + 1 lookup + 2 timing + 2 take-memory = 10 EBR. This is a mapping target, not an observed result; only the next Diamond MRP can confirm whether LSE inferred the memories as intended and whether the LUT4 count fell.

The banked candidate's core GHDL regression and all 70 seeded RTL/oracle recordings passed in [workflow run 48340151526](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48340151526). The maximum observed random-recording latency was 6,905,117 clocks (about 0.576 s at 12 MHz). The exact tested RTL SHA-256 is 562bcae48eff048abc64da8c730efdaf316e096c7df40aeca2b2b5acd817ded7. The full Windows six-bench suite, Diamond mapping/P&R, timing, JEDEC and board acceptance remain pending.
