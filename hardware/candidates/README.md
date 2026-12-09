# SW3 backpointer-free candidate artifacts

This directory contains compressed source artifacts for the isolated 2026-12-09 candidate. Decompress each `.xz` file with 7-Zip or `xz -d`.

## Candidate implementation

| Artifact | Contents | Decompressed SHA-256 |
|---|---|---|
| `rhythm_fit_nobp.vhd.xz` | Candidate RTL: 981-instruction synchronous EBR case ROM and 768-word scratch RAM | `18e0184cf1f4d7599eea835edb353a7848ccec8ecaba6eaa555e9920a4b6637b` |
| `assemble_fitter_nobp.py.xz` | Candidate microcode assembler; emits the case ROM and scratch allocation | `9e3eb46a41cfa0addd277d2efd4620405eaf0b2307a0714a65ecd332308e7ee0` |

## Software and GHDL validation inputs

- `fixed_point_reference.py.xz` and `sw3_nonuniform_oracle.py.xz`: Q16 and floating-point references using the existential equal-SSE tie policy.
- `bytecode_vm.py.xz` and `test_nobp_microcode.py.xz`: instruction-level VM and directed/random scratch/output regression.
- `check_rtl.py.xz`: seeded GHDL/floating-oracle comparison runner.
- `tb_rhythm_fit.vhd.xz`: core VHDL testbench covering directed data, limits and cancel/restart.
- `verify_and_build.ps1`: Windows one-command validation and Diamond build script for the full project bundle.

A GitHub Actions workflow, `.github/workflows/sw3-nobp-validate.yml`, automatically materializes these files and runs the Q16/VM checks, the core GHDL regression and 70 seeded RTL/oracle recordings on pushes to this candidate directory.

Apply the overlay only to a separate copy of the source project. Do not overwrite the known-good eight-LED baseline.

The candidate has passed local software reference and instruction-level VM tests. The new GHDL workflow is the next independent hardware-logic gate; Diamond mapping/P&R, JEDEC export and physical-board listening remain pending. See [the hardware candidate status](../../docs/HARDWARE_CANDIDATE_NOBP.md).
