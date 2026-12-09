# SW3 backpointer-free candidate artifacts

This directory contains compressed source artifacts for the isolated 2026-12-09 candidate. Decompress each `.xz` file with 7-Zip or `xz -d`.

| Artifact | Contents | Decompressed SHA-256 |
|---|---|---|
| `rhythm_fit_nobp.vhd.xz` | Candidate RTL: 981-instruction synchronous EBR case ROM and 768-word scratch RAM | `18e0184cf1f4d7599eea835edb353a7848ccec8ecaba6eaa555e9920a4b6637b` |
| `assemble_fitter_nobp.py.xz` | Candidate microcode assembler; emits the case ROM and scratch allocation | `9e3eb46a41cfa0addd277d2efd4620405eaf0b2307a0714a65ecd332308e7ee0` |

The full candidate project bundle contains the updated Q16 reference, floating oracle, instruction-level VM, regression scripts, original testbenches, and the one-command Windows validation/build script. Apply the overlay only to a separate copy of the source project. Do not overwrite the known-good eight-LED baseline.

The candidate has passed software reference and instruction-level VM tests. It has **not** yet passed GHDL, Diamond mapping/P&R, JEDEC export or physical-board listening. See [the hardware candidate status](../../docs/HARDWARE_CANDIDATE_NOBP.md).
