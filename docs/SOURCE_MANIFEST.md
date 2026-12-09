# Source and artifact manifest

Last inspected: 2026-12-09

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
| `research/max_gap_candidate_audit.py` | `22ad56b7a0d68f5bdb950fa1309843520a9f2a6e78bd7c47e627a9709e1c4401` | Q16 audit of conservative-gap candidate generation, exact DP-SSE equality, and tie behavior. |


| Candidate artifact | SHA-256 / Git object | Status |
|---|---|---|
| `hardware/candidates/rhythm_fit_nobp.vhd.xz` | compressed SHA-256 `b20493d90471f5928522399aaedc6898ed527984b8522bc5668ee6aafa45413b`; decompressed VHDL SHA-256 `18e0184cf1f4d7599eea835edb353a7848ccec8ecaba6eaa555e9920a4b6637b`; Git blob `8c173e62669a28df564da1d097b853fbcefa319b` | Backpointer-free candidate VHDL, 981 instruction case ROM, 768-word scratch array. |
| `hardware/candidates/assemble_fitter_nobp.py.xz` | compressed SHA-256 `2a0f0d5942c2ebea259e35c676018ec3c5f61d8be4fd78973cfb5062dd83591c`; decompressed Python SHA-256 `9e3eb46a41cfa0addd277d2efd4620405eaf0b2307a0714a65ecd332308e7ee0`; Git blob `27af28dac4ac67b0c24d094088c820bec05780fa` | Reproducible assembler for the candidate program and scratch allocation. |
