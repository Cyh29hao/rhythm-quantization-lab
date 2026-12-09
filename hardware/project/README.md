# Reconstructed Lab 5 project source

This directory preserves the board-level Lab 5 project inputs extracted from the 2026-12-09 SW3 compact-serial handoff package.

## Archive reconstruction

The archive is stored as ordered Base64 text parts because the repository write interface does not accept a local binary upload directly.

On Linux/macOS:

```bash
cat sw3-nobp-project.tar.xz.b64.part* | base64 -d > sw3-nobp-project.tar.xz
sha256sum -c SHA256SUMS
tar -xJf sw3-nobp-project.tar.xz
```

On Windows PowerShell:

```powershell
$parts = Get-ChildItem .\sw3-nobp-project.tar.xz.b64.part* | Sort-Object Name
$b64 = ($parts | ForEach-Object { Get-Content -Raw $_.FullName }) -join ''
[IO.File]::WriteAllBytes('sw3-nobp-project.tar.xz', [Convert]::FromBase64String($b64))
Get-FileHash .\sw3-nobp-project.tar.xz -Algorithm SHA256
tar -xf .\sw3-nobp-project.tar.xz
```

Expected archive SHA-256: `e8d910bcd696dd14bc96613a4cb4d3798766901b19c5f5b014308316a997e6e2`.

## What is inside

- Seven board-level RTL support modules under `rtl/` (debounce, top-level, matrix scan, piano control, display decode, take memory and tone generation).
- Five system-level GHDL benches plus the existing Windows simulation runner under `sim/`.
- The Diamond project file and strategy under `build/`.
- The MachXO2 pin constraints under `constraints/`.
- Original handoff notes and source hash manifests.

## Deliberately materialized separately

The project archive intentionally omits `rtl/rhythm_fit.vhd` and `sim/tb_rhythm_fit.vhd`. Their canonical source snapshots are already preserved as compressed, independently hashed files in `hardware/candidates/`:

- `rhythm_fit_nobp.vhd.xz`
- `tb_rhythm_fit.vhd.xz`
- `assemble_fitter_nobp.py.xz`

The build pipeline must materialize those files, apply the committed banked-EBR and QR50 exact-arithmetic generators, and place the resulting candidate RTL into the extracted project before GHDL or Diamond runs. The latest QR50 generation and core/70-seed validation passed in Actions run [48355934805](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48355934805); its exact generated RTL SHA-256 is `25ddac8044d7baee7db443bcef219965dd561a490446e3985fc592de4810f3d2`.

## Status boundary

This is a reproducible source snapshot, **not a board-ready release**. The QR50 candidate has passed its core GHDL bench and 70 seeded RTL/oracle recordings, but the six-bench integration regression, Diamond mapping/place-and-route, timing closure, JEDEC export and physical board acceptance are still separate gates. Never treat this archive alone as proof of a flashable build.


## Reviewed integration patch

The reproducible build applies `patches/patch_display_mode_subtype.py` to the extracted `rtl/lab5_top.vhd` before GHDL and Diamond. It adds a 0–15 display-only signal between the 0–3 mode output and the generic 0–15 seven-segment decoder input. The original narrow control signal and all behavior remain unchanged. Exact input/output hashes and rationale are documented in `patches/README.md`.
