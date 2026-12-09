# Source and artifact manifest

Last inspected: 2026-12-10

## Original handoff files

| Artifact | SHA-256 | State |
|---|---|---|
| `实验五_电子琴_SW3紧凑串行版_GPT交接.zip` | `89a3e3ba724cef783238fb4820d7ebe03fced4858c95fe262148393e47d5354c` | Extracted and inspected in the maintenance workspace; not yet committed as a raw archive. |
| `实验五_电子琴_SW3八灯版_最终候选.zip` | `6e1d1fe51cec9beb7b9d427b834c52b58b337fcb5a7f03ee6fc7364712b620ab` | Same hash as the preserved rollback archive embedded in the handoff package. |
| `SW3_非均匀量化研究包.zip` | Supplied separately in the conversation | Research report, oracle and related material; key readable files are already committed under `research/`. |

## Key source hashes from the handoff's SOURCE_SHA256.txt

| Path in handoff | SHA-256 |
|---|---|
| `rtl/rhythm_fit.vhd` | `d7e0da005b0519caf47dfe38f3fea603d98335aa6fbd68b8eb78455d381c7c5f` |
| `sim/tb_rhythm_fit.vhd` | `22514b56d8eacd6a3e0d934360f912cd30660e62d4c7e5d5097f30f9d2454fc7` |
| `build/lab5.ldf` | `2baa6b0597c18f94579f7d78e2cc0dc1bb6fc7e803837e6c9d16bda9771abb2a` |
| `evidence/diamond/rom-case/rhythm_fit.vhd` | `ed5b304cc2c291fe4e7ddd62dd445e8a670994a724c49507024b1c813fda068a` |
| `baseline/lab5_sw3_8led_verified.zip` | `6e1d1fe51cec9beb7b9d427b834c52b58b337fcb5a7f03ee6fc7364712b620ab` |

The first three hashes were checked against the extracted files. The embedded baseline archive hash was also checked.

## Working-copy packaging checksums

These are deterministic packaging outputs created during this maintenance session. They are recorded for traceability but are not GitHub artifacts yet.

| Artifact | SHA-256 | Notes |
|---|---|---|
| `lab5-sw3-serial-source.tar.xz` | `9dd4b2116791c79cea235fbd8ff35af1d4ea9b774b18cbdcca63282710bd8789` | Source project snapshot without the nested baseline ZIP. |
| `lab5-sw3-serial-evidence.zip` | `a62deeb2fb2aa12dce0fe780f935be0b27dd1c0d71e23e6c028afa94b587c5c3` | Evidence scripts, logs, comparison RTL and research copies. |

## Upload integrity rule

A binary upload is not complete merely because the GitHub write API returns a commit SHA. Verify:
1. the path exists on `main`;
2. GitHub reports the expected blob size;
3. the fetched bytes decode successfully;
4. the reconstructed archive lists and extracts;
5. the extracted key-file hashes match the manifest.

An incomplete archive object was detected and removed on 2026-12-09. The repository currently contains no such corrupt binary.


## New reproducible research artifact

| Path | SHA-256 | State |
|---|---|---|
| `research/width_reduction_experiment.py` | `39ee6085505cacaacf4a2c170af07f901fab888f768bcf3c97d858bdfc6380f6` | Committed to `main`; verifies the exact quotient/remainder identity and 10,000 complete-stream equivalence cases. |
| `research/q_precision_sweep.py` | SHA-256 `0da58b59eaefcbf4609bff4bf89f7b84ae8e10d58ce3482bf799f6b73ad37992` | Reproduces the Q14/Q15/Q16 fixed-seed comparison using the compressed NOBP reference and floating oracle. |
| `research/max_gap_candidate_audit.py` | `22ad56b7a0d68f5bdb950fa1309843520a9f2a6e78bd7c47e627a9709e1c4401` | Q16 audit of conservative-gap candidate generation, exact DP-SSE equality, and tie behavior. |


| Candidate artifact | SHA-256 / Git object | Status |
|---|---|---|
| `hardware/candidates/rhythm_fit_nobp.vhd.xz` | compressed SHA-256 `b20493d90471f5928522399aaedc6898ed527984b8522bc5668ee6aafa45413b`; decompressed VHDL SHA-256 `18e0184cf1f4d7599eea835edb353a7848ccec8ecaba6eaa555e9920a4b6637b`; Git blob `8c173e62669a28df564da1d097b853fbcefa319b` | Backpointer-free candidate VHDL, 981 instruction case ROM, 768-word scratch array. |
| `hardware/candidates/assemble_fitter_nobp.py.xz` | compressed SHA-256 `2a0f0d5942c2ebea259e35c676018ec3c5f61d8be4fd78973cfb5062dd83591c`; decompressed Python SHA-256 `9e3eb46a41cfa0addd277d2efd4620405eaf0b2307a0714a65ecd332308e7ee0`; Git blob `27af28dac4ac67b0c24d094088c820bec05780fa` | Reproducible assembler for the candidate program and scratch allocation. |


| Candidate validation artifact | Compressed SHA-256 | Decompressed SHA-256 | Purpose |
|---|---|---|---|
| `hardware/candidates/fixed_point_reference.py.xz` | `9e467b92f84c4889793adcc1bae4da29c235cec631926b16ecc574329d309416` | `1be555505ac7308887f9fbe0e912052cc6dc0d7837aca5c460f9efa03cddf7a5` | Q16 reference and 1,000-case comparison. |
| `hardware/candidates/sw3_nonuniform_oracle.py.xz` | `c57436eafc1ad06ddd9260489902cd3f293254bdf0580f4c615728ed3e2432b2` | `2220d834dee19aedceca22eb4fedd22f42555cc0ce85e78e3d402c3041a0d447` | Floating-point oracle with existential tie policy. |
| `hardware/candidates/bytecode_vm.py.xz` | `563540e1ad4176a03d0ed5554cd4ee047a3e5c828f0b10bd4bd06a1ce2027630` | `77a2477263fb66fc025cce014f652ad7fb2506534ce1674da3d5d5440d89b5a1` | Instruction-level bytecode interpreter. |
| `hardware/candidates/test_nobp_microcode.py.xz` | `52ec6f57be673c895c1b06563a3a76c8368fa9ec56adfdee805363c69c04a612` | `1b035c6f765eac695cde8fb93c3baaeb987c5453ec24ed47738543f0b30c178b` | Directed, tie, 64-note, 30-second and random VM tests. |
| `hardware/candidates/check_rtl.py.xz` | `6f2c693bc57be5baf979e2883f4ddc7b8619f9c2e44f3ca3e9f9b05600cc67f3` | `ba0e46876e4e2eb34b337c86ac2540910ad775883ecfcb524732b12cd9b971bb` | Seeded GHDL/oracle test generator. |
| `hardware/candidates/tb_rhythm_fit.vhd.xz` | `b4be4b0038f23527ea3a0643cd7279481c9dace63e4dc9f0a85ec30bbcc4763e` | `22514b56d8eacd6a3e0d934360f912cd30660e62d4c7e5d5097f30f9d2454fc7` | Core RTL testbench including cancellation/restart. |

| `hardware/candidates/v2/make_ebr_banked_candidate.py` | GitHub main; generated RTL SHA-256 `562bcae48eff048abc64da8c730efdaf316e096c7df40aeca2b2b5acd817ded7` | Reproducible structural transformation: two synchronous EBR ROM banks and three 256x16 scratch RAM banks. Validated by GHDL workflow run 48340151526 (70/70 random recordings). |


## QR50 exact-arithmetic candidate

| Artifact | Git blob SHA-1 | Purpose / status |
|---|---|---|
| `hardware/candidates/v3/make_qr50_candidate.py` | `86349c4fc6845360c9ba9891c9803c8c445c71f4` | Generates the exact Q16 quotient/remainder variance-operation candidate from the preserved NOBP source and banked-EBR transform. |
| `research/test_qr50_arithmetic.py` | `199f1d6d8925907cb1f52e3b0d5015cf2e2f7dae` | One-million-case seeded integer model check of the 50-bit QR50 arithmetic sequence. |
| `.github/workflows/sw3-qr50-validate.yml` | `f4d0f3cb3602cc825f7a6af88a65360bb687b06f` | Reconstructs the candidate, runs GHDL and seeded RTL/oracle tests, then packages the exact tested RTL. |
| `docs/QR50_CANDIDATE.md` | `9eb4e9732339880baf6e742ac79f31ab5d061233` | Records the identity, width proof, implementation outline and open acceptance gates. |

These are Git blob SHA-1 object identifiers, not file SHA-256 checksums. The generated RTL SHA-256 must be recorded from the CI artifact after the workflow finishes successfully.

| `tools/verify_qr50_on_windows.ps1` | Git blob SHA-1 `9b50c23033b371ae9a9e54bab1cf4b665d0fcdef` | Safe overlay, six-bench GHDL, seeded RTL/oracle and local Diamond acceptance script for a fresh copy of the NOBP candidate project. |
| `tools/QR50_WINDOWS_HANDOFF.md` | Git blob SHA-1 `a8e0504d5da304abbed201f2c7b4c9d0f975f3fc` | Local Windows/Diamond instructions; no automatic board programming. |

| Generated QR50 RTL | SHA-256 `25ddac8044d7baee7db443bcef219965dd561a490446e3985fc592de4810f3d2` | Exact tested RTL from Actions run 48355934805; 975 microcode words, 735/768 scratch words; core GHDL and 70/70 seeded oracle tests passed. |
| Generated QR50 assembler | SHA-256 `d75fc43bfc0435f24ff922e8d30e7b4c365529d50fc11d671866ade1f7f9d3ac` | Exact assembler used to produce the 975-word QR50 ROM. |
| QR50 Actions artifact | Artifact ID `16312227288`; ZIP SHA-256 `f5b647729974f0e01543da05f627db30849aa9e7b64b7aec0ba9bf4c30de8796` | Run 48355934805; artifact name `sw3-qr50-exact-tested-rtl`; expires 2027-01-08. |


## Reconstructed Lab 5 project snapshot — 2026-12-10

| Artifact | SHA-256 | State |
|---|---|---|
| `hardware/project/sw3-nobp-project.tar.xz` | `e8d910bcd696dd14bc96613a4cb4d3798766901b19c5f5b014308316a997e6e2` | Preserved on `main` as eight ordered Base64 parts plus reconstruction instructions in `hardware/project/README.md`. Reconstructed locally before commit; 23,908 bytes. |
| `hardware/project/README.md` | Git blob `c5fc28f6c9fb8f58f73b53109d1aabaf30614b4b` | Reconstruction instructions and exact inclusion/exclusion boundary. |

The archive contains the seven board-level support RTL modules, five system-level GHDL benches, the original Windows simulation runner, Diamond `.ldf` and strategy, and the MachXO2 pin constraints. It intentionally omits `rtl/rhythm_fit.vhd` and `sim/tb_rhythm_fit.vhd`: their canonical base snapshots remain independently compressed under `hardware/candidates/`, and the QR50 generator creates the current candidate. This keeps the exact generated fitter reproducible rather than silently pinning a stale copy.

The eight Base64 part files were each committed as Git blobs and are ordered lexicographically. Their concatenated length is 31,880 Base64 characters. The archive SHA-256 above was verified against the local reconstruction before upload. A fresh CI job must repeat the reconstruction, checksum, and extraction checks before using it.

Latest generated QR50 RTL: SHA-256 `25ddac8044d7baee7db443bcef219965dd561a490446e3985fc592de4810f3d2`; assembler SHA-256 `d75fc43bfc0435f24ff922e8d30e7b4c365529d50fc11d671866ade1f7f9d3ac`. Exact tested artifact: Actions run `48355934805`, artifact ID `16312227288`. Core GHDL and 70/70 seeded RTL/oracle checks passed; this is not Diamond or board evidence.
