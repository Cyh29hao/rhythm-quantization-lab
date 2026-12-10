# 项目状态与研究沿革

## 当前基线：SW3-M5（2026-12-10）

M5 使用相邻起音间隔的共享档位，已通过核心／回放仿真、目标器件构建及维护者的实板验收。详见 [M5 技术说明](SW3_M5.md)。公开仓库以下代码与记录主要用于回看研究过程；完整 M5 工程与 JEDEC 由私有交付档案维护。

| 阶段 | 解了什么问题 | 留下了什么 |
| --- | --- | --- |
| 八灯 / 共同网格 | 先把录音、回放和量化跑上板 | 历史实板基线；固定网格不适合所有手弹节奏 |
| 紧凑串行、分银行 EBR | 在小 FPGA 上压存储和运算 | 定点验证、资源审计和早期超面积记录 |
| QR50 | 分别拟合按住／空档，压窄算术通路使算法能布线 | 通过仿真和 Diamond；谨慎取档时可能不改整段 |
| H1 | 让更多手弹节奏得到修正 | 局部平滑，但不保证相同拍子落到同一档 |
| M5 | 直接对听感更相关的起音间隔取共享档位 | 通过实板验收；混合时值重叠时仍可能误分 |

以下为 QR50 及更早阶段的历史工况，过去的“仍待上板”不指 M5。

## QR50 阶段状态（历史）

| Layer | Current state | What the evidence does and does not establish |
|---|---|---|
| Mathematical formulation | Candidate selected | Log-domain 1-D DP + elbow score + conservative natural-gap criterion. |
| Floating-point oracle | Available | Reproduces the named deterministic examples and rejection cases. |
| Fixed-point reference | Validated against float oracle | QR50 CI reproduced 1,000/1,000 K matches; maximum representative-value difference among equal-K cases was 1 ms. This is a software numerical comparison, not a synthesis result. |
| Compact serial RTL | QR50 exact-arithmetic candidate generated | 975 microcode words, 735/768 scratch words; exact Q16 quotient/remainder identity. Generated RTL SHA-256 is recorded below. |
| GHDL regression | Passed | Core and 70/70 seeded comparisons passed; five system benches passed with the display subtype bridge. |
| Diamond mapping / P&R | **QR50 passed** | 3736/4320 LUT4, 10/10 EBR, no 12 MHz setup/hold errors; matching JEDEC exported and verified. |
| On-board acceptance | Not done for the new candidate | The old eight-LED baseline is the last verified programmed build. |
 
See [QR50 acceptance](QR50_ACCEPTANCE_2026-12-10.md) for the exact JEDEC hash and board procedure. Dated investigation entries below record evidence available at the time, not the current QR50 gate status.

## 公开仓库的历史研究材料

The research scripts, compressed candidate RTL/reference sources, QR50 generator, CI workflow, and local Windows/Diamond acceptance script are committed to `main`. The full 80-file NOBP candidate project ZIP is preserved in the user's Library and was inspected for the local handoff; it is not yet mirrored as a complete GitHub project archive. The exact generated QR50 RTL is retained as a 30-day GitHub Actions artifact (run 48355934805), while its generator and hashes are committed.

The source manifest and checksums are recorded in [docs/SOURCE_MANIFEST.md](SOURCE_MANIFEST.md). Do not mark source preservation complete until a fresh GitHub fetch can reconstruct and checksum the archive.

## 紧凑串行版交接快照（历史）

The original research handoff archive was named:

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

## Historical FPGA mapping attempts (pre-QR50)

The handoff note records two earlier implementation attempts at approximately 6,254 and 6,022 LUT4, exceeding the device's 4,320 LUT4 capacity. The compact serial version and a ROM-case experiment have incomplete synthesis logs only. The captured Diamond log ends with:

`ERROR - map: Design doesn't fit into device specified`

This is a failed mapping result, not a successful build. There is no evidence yet for compact-serial LUT4/FF/EBR usage after successful mapping, 12 MHz setup/hold closure, or a new JEDEC.

## 八灯共同网格旧基线（历史）

The preserved archive is:

`baseline/lab5_sw3_8led_verified.zip`

Its SHA-256 is:

`6e1d1fe51cec9beb7b9d427b834c52b58b337fcb5a7f03ee6fc7364712b620ab`

It matches the separately supplied `实验五_电子琴_SW3八灯版_最终候选.zip` byte-for-byte. At that stage, this was the version recorded as programmed and Verify-passed on the LCMXO2-4000HC. It uses the earlier common-grid SW3 method, not the non-uniform DP method.

## QR50 当时的下一步（历史）

当时的计划是对 QR50 做实体板 A/B；不应将后续 M5 的实板验收用于证明 QR50 已上板验证。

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


## Historical board-ready decision — 2026-12-09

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

This was the deployable image at that checkpoint. It is **not** the independent Hold/Rest log-domain DP research algorithm. The compact-serial DP candidate remains blocked by a Diamond map failure and has no JEDEC; it must not be programmed.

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


## QR50 exact-arithmetic candidate — 2026-12-10

A new candidate replaces each wide Q16 term floor(S*S/n) with the exact identity floor(S*S/n) = q*(S+r) + floor(r*r/n), where S=q*n+r. Q16 values, DP objective, elbow score and natural-gap semantics are preserved.

CI run [48355934805](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48355934805) completed successfully:
- 1,000,000/1,000,000 quotient identity checks passed.
- 1,000,000/1,000,000 bit-serial arithmetic model checks passed.
- Q16 reference: 1,000/1,000 K matches against floating oracle; maximum output delta among equal-K cases 1 ms.
- Generated program: 975 x 18-bit words; scratch allocation 735/768 words.
- Core GHDL testbench: PASS.
- Seeded GHDL/floating-oracle recordings: 70/70 PASS.
- Maximum observed seeded simulation latency: 6,209,238 clocks (~0.5174 s at 12 MHz); this is simulation latency, not a Diamond timing measurement.

Exact tested QR50 RTL SHA-256: 25ddac8044d7baee7db443bcef219965dd561a490446e3985fc592de4810f3d2.

The exact source artifact is [sw3-qr50-exact-tested-rtl, run 48355934805](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48355934805/artifacts/16312227288). The local Windows/Diamond procedure is documented in [QR50_WINDOWS_HANDOFF.md](../tools/QR50_WINDOWS_HANDOFF.md).

**Later result:** QR50 passed mapping, timing and JEDEC export. Physical-board listening remains pending.


## Reconstructed project source preservation — 2026-12-10

The board-level Lab 5 project inputs are now preserved on `main` under `hardware/project/`. The compressed archive is stored as eight ordered Base64 parts with reconstruction and SHA-256 instructions. Its 23,908-byte reconstruction matches SHA-256 `e8d910bcd696dd14bc96613a4cb4d3798766901b19c5f5b014308316a997e6e2`. The archive contains the support RTL, five system-level benches, project/strategy, and pin constraints. The current fitter and core bench are deliberately materialized from their independently hashed candidate sources and regenerated through the QR50 pipeline.

This entry records source preservation. For the subsequent integration, Diamond and JEDEC evidence, see the executive state above.
