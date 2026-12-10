# Eight-LED common-grid fallback — 2026-12-09

**Historical fallback.** For the newer, checksum-verified non-uniform model, use [QR50 acceptance](QR50_ACCEPTANCE_2026-12-10.md). QR50 still awaits physical listening.

## Original decision (2026-12-09)

For the immediate physical-board demo, use the **SW3 eight-LED stable baseline**. Do not program the compact-serial non-uniform DP experiment.

This is the only snapshot in the recovered handoff that has all three of:
1. a JEDEC file;
2. successful target-device build/timing evidence;
3. a recorded physical-board FLASH Erase/Program/Verify pass.

The more general log-domain DP remains a research candidate. Its mathematical and captured simulation evidence are useful, but its Diamond mapping failed with “Design doesn't fit into device specified”; it has no fresh JEDEC. A simulation pass cannot override that failure.

## What the deployable algorithm does

The stable version searches 41 common grid periods from 100 ms through 500 ms in 10 ms increments. For each candidate period it applies the actual replay rule to every recorded note and sums squared errors between the original and reconstructed adjacent-onset intervals. The candidate with the smallest total squared error wins; exact ties prefer the coarser period.

During application:
- longer Hold durations are rounded to the nearest positive grid multiple;
- short lifts below half a grid are retained as rests within the current rhythmic slot;
- longer Rest durations are rounded on the same grid;
- zero Rest remains zero;
- a single-note take is played at its original duration because there is no onset interval to score.

This is a deliberately constrained musical model: Hold and Rest share one grid. It is not the independent Hold/Rest log-domain clustering model described in the research report. The trade-off is worthwhile for tonight's goal: the method is small, deterministic, explainable, fast enough for a post-recording analysis phase, and already fits the target FPGA.

## Recorded engineering evidence

Target: LCMXO2-4000HC-4MG132C, 12 MHz.

| Item | Recorded result |
|---|---:|
| LUT4 | 2,270 |
| Registers | 879 |
| SLICE | 1,138 |
| EBR | 4 |
| Timing errors | 0 setup / 0 hold |
| Tool-estimated maximum frequency | 18.112 MHz |
| Independent SSE oracle cases | 62 PASS |
| GHDL testbench groups | 6 PASS |
| JEDEC SHA-256 | 367fbc1ce5e75924f7534f09bbcf94b040989ff71dbac3472198238093319050 |
| Stable project archive SHA-256 | 6e1d1fe51cec9beb7b9d427b834c52b58b337fcb5a7f03ee6fc7364712b620ab |

The included Programmer log records a prior FLASH Erase/Program/Verify operation ending in “Operation: successful.” This is historical evidence; it does not claim the user's current board has already been programmed tonight.

## Immediate use

The conversation artifact named “今晚可上板试听_SW3八灯稳定版_2026-12-09.zip” contains the full stable project, the prebuilt JEDEC, the Programmer template, source, and this quick-start note.

1. Extract the ZIP into an English-only path, e.g. C:\VHDL\Lab5_SW3_8LED.
2. Run prepare.cmd to generate programmer\lab5_flash.xcf.
3. Open that XCF in Diamond Programmer.
4. Verify the selected device is LCMXO2-4000HC, the cable is the detected FTDI/FTUSB device, the JEDEC path points into this extracted project, and the operation is FLASH Erase, Program, Verify.
5. Program and wait for the tool to report success.

No new synthesis is needed for this stable image. Do not replace its RTL with the experimental DP source before programming.

For a quick listening check: set SW1 ON; record 5–8 notes with KEY2; use KEY3 with SW2 ON/SW3 OFF for raw playback; then use SW2 ON/SW3 ON and KEY3 again for the processed playback of the same take. LD1–LD3 show Hold direction, LD4–LD6 show Rest direction, LD7 indicates SW3 playback, and LD8 indicates that the take changed.

## Research follow-up

The next algorithm iteration should be a new resource-bounded design based on this stable baseline. The non-uniform DP candidate should remain preserved as a research artifact, but it must not be described as the deployable version until it passes GHDL on the exact source, Diamond mapping, timing, JEDEC export, and physical listening.
