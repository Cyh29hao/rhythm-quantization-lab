# Display subtype bridge

## Why this patch exists

The source project declares the control output `mode_value` as `natural range 0 to 3`, while the shared `seg7_decode.value` input is declared as `natural range 0 to 15`. Diamond 3.14 accepts the association, but GHDL 4.1.0 rejects the narrower actual subtype at the decoder instance during strict VHDL analysis.

## Exact change

- Keep `mode_value : natural range 0 to 3` unchanged, preserving the `piano_control` interface.
- Add `display_mode : natural range 0 to 15`.
- Add the concurrent wire assignment `display_mode <= mode_value`.
- Connect `seg7_decode.value` to `display_mode`.

This is a type-compatible wire bridge only. It does not change the value range (0–3), display encoding, note logic, rhythm algorithm, or timing behavior.

## Reproducibility lock

- Expected input SHA-256: `a5e1c4c9b606b03d226444439d996aebd35f6897115a3c46ff718de4b2bd3dbf`
- Expected patched SHA-256: `b2deaff79768ca017e964da6edc984c6a07d2f42add84b1a9c71769575ea449d`
- Apply with `python3 patch_display_mode_subtype.py <project>/rtl/lab5_top.vhd`.

The script refuses an unknown input or unexpected output hash. The build must still pass the complete six-bench GHDL regression and a fresh Diamond resource/timing/JEDEC build after applying this patch.
