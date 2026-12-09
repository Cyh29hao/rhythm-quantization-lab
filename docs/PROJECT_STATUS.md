# Project status — 2026-12-09 (repository maintenance update)

## Executive state

| Layer | Current state | What the evidence does and does not establish |
|---|---|---|
| Mathematical formulation | Candidate selected | Log-domain 1-D DP + elbow score + conservative natural-gap criterion. |
| Floating-point oracle | Available | Reproduces the named deterministic examples and rejection cases. |
| Fixed-point reference | Validated against float oracle | 1,000 seeded cases matched K; representative values were within 1 ms. This is a software numerical comparison, not an RTL synthesis result. |
| Compact serial RTL | Implemented in the handoff snapshot | RTL source and testbenches are present in the 2026-12-09 handoff archive. |
| GHDL regression | Recorded pass | Six benches pass in the latest captured run; separate oracle and boundary checks also pass. The regression script uses an isolated copy and adapts obsolete SW3 expectations there. |
| Diamond mapping / P&R | **Not passed / incomplete** | No successful mapping, timing closure, or JEDEC export for the compact serial candidate is recorded. |
| On-board acceptance | Not done for the new candidate | The old eight-LED baseline is the last verified programmed build. |
 
## Repository state

The documentation and research reference files are committed to `main`. The exact RTL source archive and raw evidence archive have been extracted and inspected in the maintenance workspace, but they are **not yet committed as downloadable repository artifacts**. A previous binary upload attempt was incomplete, detected by checking the Git blob size, and removed. No corrupt archive is retained on `main`.

The source manifest and checksums are recorded in [docs/SOURCE_MANIFEST.md](SOURCE_MANIFEST.md). Do not mark source preservation complete until a fresh GitHub fetch can reconstruct and checksum the archive.

## Latest source snapshot

The latest handoff archive is named:

`实验五_电子琴_SW3紧凑串行版_GPT交接.zip`

It was supplied in the conversation on 2026-12-09. Its top-level handoff note says:
- the RTL uses a compact serial architecture with shared arithmetic and on-chip program ROM to execute exact 1-D DP;
- the greedy-split alternative has not been merged;
- the compact serial RTL and testbench are the intended current experimental source;
- the research report, Python oracle, implementation scripts, and captured logs are included;
- the default project build has not produced a successful JEDEC for this candidate.

The archive's embedded `SOURCE_SHA256.txt` identifies:
- `rtl/rhythm_fit.vhd`: `d7e0da005b0519caf47dfe38f3fea603d98335aa6fbd68b8eb78455d381c7c5f`
- `sim/tb_rhythm_fit.vhd`: `22514b56d8eacd6a3e0d934360f912cd30660e62d4c7e5d5097f30f9d2454fc7`
- `build/lab5.ldf`: `2baa6b0597c18f94579f7d78e2cc0dc1bb6fc7e803837e6c9d16bda9771abb2a`
- ROM-case comparison RTL: `6e1d1fe51cec9beb7b9d427b834c52b58b337fcb5a7f03ee6fc7364712b620ab`
- preserved baseline archive: `6e1d1fe51cec9beb7b9d427b834c52b58b337fcb5a7f03ee6fc7364712b620ab`

## FPGA resource reality

The handoff note records two earlier implementation attempts at approximately 6,254 and 6,022 LUT4, exceeding the device's 4,320 LUT4 capacity. The compact serial version and a ROM-case experiment have incomplete synthesis logs only. The captured Diamond log ends with:

`ERROR - map: Design doesn't fit into device specified`

This is a failed mapping result, not a successful build. There is no evidence yet for compact-serial LUT4/FF/EBR usage after successful mapping, 12 MHz setup/hold closure, or a new JEDEC.

## Known-good rollback point

The preserved archive is:

`baseline/lab5_sw3_8led_verified.zip`

Its SHA-256 is:

`6e1d1fe51cec9beb7b9d427b834c52b58b337fcb5a7f03ee6fc7364712b620ab`

It matches the separately supplied `实验五_电子琴_SW3八灯版_最终候选.zip` byte-for-byte. This is the last version recorded as programmed and Verify-passed on the LCMXO2-4000HC. It uses the earlier common-grid SW3 method, not the non-uniform DP method.

## Next engineering milestone

Do not start another algorithm redesign until the current source is independently re-run and the resource bottleneck is understood. The next decision should be based on:
1. exact RTL and generated ROM contents;
2. GHDL regression on the unmodified source tree;
3. synthesis-only resource report for the compact serial version;
4. whether the target can fit the design before spending effort on place-and-route.

If the exact DP architecture cannot fit, evaluate a mathematically explicit approximation or a more efficient DP implementation as a new branch. Do not silently substitute a greedy method while continuing to claim exact DP.


## Exact arithmetic-width investigation — 2026-12-09

A mathematically exact replacement for the wide DP intermediate \\(S^2\\) has been found. The expression \\(\\lfloor S^2/n\\rfloor\\) can be computed as \\(q(S+r)+\\lfloor r^2/n\\rfloor\\), where \\(S=qn+r\\). The Q16 fixed-point algorithm is unchanged.

The new reference experiment passed 1,000,000 identity checks and 10,000 full-stream exact comparisons against the original Q16 implementation. Conservative bounds indicate a 46-bit large product and a 49-bit elbow-score path, compared with the original 52-bit square intermediate.

This is a promising RTL optimization candidate, **not yet an RTL change or a successful synthesis result**. See [hardware-width investigation](../research/hardware-resource-investigation.md) and [research/width_reduction_experiment.py](../research/width_reduction_experiment.py).


## Backpointer-free candidate audit — 2026-12-09

A software-level audit now exists for a possible DP storage optimization. Raw maximum-gap partitions are not globally optimal in general. A safer candidate uses the K-1 largest conservative Q16 gap lower bounds, then requires exact equality between candidate SSE and the global DP minimum plus the existing natural-gap test.

The mathematical argument shows that any partition passing the current natural-gap condition must use those K-1 conservative lower-bound gaps as its boundaries. The equality gate certifies global optimality under the same Q16 integer objective. Exhaustive small-grid testing covered 12,430 (values, K) cases and matched enumeration of all optimal partitions for the existential acceptance rule; 2,000 seeded random streams produced no false negatives against accepted deterministic DP paths and no accepted non-optimal candidates.

A tie-policy issue remains: the current deterministic DP backpointer can select one optimum that fails natural-gap even when another equal-SSE optimum passes. The candidate path uses the latter. This behavior must be decided before changing the reference oracle or RTL.

This path still computes the DP minimum and does not reduce its O(KN^2) arithmetic work. Its possible benefit is eliminating backpointer storage and reconstruction. No RTL was changed, and no GHDL, Diamond, timing, JEDEC, or board result follows from this software audit.


## Backpointer-free Q16 hardware candidate — 2026-12-09

A separate candidate RTL image and assembler have been generated. The DP still computes the global minimum SSE for each K; the candidate removes the 4 x 64 backpointer table and instead selects K-1 conservative lower-bound gaps, recomputes their exact Q16 partition SSE, and requires exact equality with the DP minimum plus the natural-gap test.

Generated sizes: 981 x 18-bit program instructions (17,658 bits) and 741 allocated scratch words in a 768-word array. The planned EBR budget is 3 scratch + 2 program ROM + 1 lookup + 2 timing + 2 take-memory = 10 EBR. The program ROM uses a synchronous case statement with an EBR style attribute.

Software checks: 1,000/1,000 Q16-vs-float seeded cases matched K with at most 1 ms output difference; the generated case ROM matched all 981 assembler instructions; instruction-level VM passed 16 directed vectors, one equal-SSE tie, two exact 64-note/30-second boundary recordings, short captures and 120 random recordings with zero Hold/Rest mismatches.

The instruction-level VM is not GHDL. New-candidate GHDL regression, Diamond mapping/P&R, LUT4/EBR report, timing, JEDEC and physical-board listening are all **not yet done**. The eight-LED baseline remains the last board-verified build.


## Immediate board-ready decision — 2026-12-09

The user wants a physical listening result tonight. The correct engineering action is to use the recovered eight-LED stable baseline, not to continue attempting to fit the experimental compact-serial DP image.

The separately supplied stable archive was byte-verified against the nested rollback archive. Its JEDEC is present and has SHA-256:

367fbc1ce5e75924f7534f09bbcf94b040989ff71dbac3472198238093319050

The stable image's recorded evidence is:
- six GHDL testbench groups PASS;
- 62 independent SSE oracle cases PASS;
- Diamond 3.14 build, place-and-route and JEDEC export completed;
- 2,270 LUT4, 879 registers, 1,138 SLICE and 4 EBR;
- 12 MHz constraints with zero setup/hold timing errors; estimated maximum frequency 18.112 MHz;
- historical Programmer FLASH Erase/Program/Verify log ends with Operation successful.

This is a common-grid SSE quantizer: 41 grid candidates from 100 to 500 ms at 10 ms spacing; score the reconstructed adjacent-onset intervals by total squared error; select the minimum, preferring the coarser grid on ties. Short lifts and zero rests are preserved according to the documented replay rule. Hold and Rest share the same grid.

The above makes this the current deployable/board-ready result. It is **not** the independent Hold/Rest log-domain DP research algorithm. The compact-serial DP candidate remains blocked by a Diamond map failure and has no JEDEC; it must not be programmed.

See [BOARD_READY_2026-12-09.md](BOARD_READY_2026-12-09.md) for the exact deployment and listening procedure. The prior flash log is historical evidence and does not imply that the user's current board has already been programmed in this session.


## GHDL core result — 2026-12-09

GitHub Actions run [48329502177](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48329502177) passed the new candidate's core `tb_rhythm_fit.vhd` regression, including directed cases, capacity/boundary checks, cancellation and restart. The Q16/float reference and instruction-level VM steps also passed in that run.

The 70 seeded RTL/oracle comparisons passed on the banked-EBR candidate (70/70). The full six-bench Windows integration suite, Diamond mapping/P&R, actual LUT4/EBR report, timing closure, JEDEC export and board programming/listening remain pending.


## Banked EBR candidate — 2026-12-09

A reproducible structural RTL generator and CI workflow have been added:
- hardware/candidates/v2/make_ebr_banked_candidate.py
- .github/workflows/sw3-nobp-banked-validate.yml

The transformation keeps the exact NOBP Q16 microcode and datapath. It explicitly banks the 981 x 18-bit program ROM into two synchronous EBR-attributed banks and the 768-word scratch store into three 256 x 16 block-RAM banks. The intended purpose is to trade one scratch EBR for a second dedicated program-ROM EBR, reducing ROM decode logic while keeping the planned total at 10 EBR. This is a resource hypothesis pending a Diamond report, not a synthesis claim.

The banked RTL has passed the core GHDL testbench and 70/70 seeded RTL/oracle recordings in Actions run 48340151526. The maximum observed random-recording latency was 6,905,117 clocks (about 0.576 s at 12 MHz). The exact tested RTL SHA-256 is 562bcae48eff048abc64da8c730efdaf316e096c7df40aeca2b2b5acd817ded7. The Windows full regression and Diamond build remain necessary before a board package can be approved.
