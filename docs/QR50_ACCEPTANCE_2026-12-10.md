# QR50 non-uniform rhythm quantization: board acceptance

**Historical QR50 build record.** Simulation and target-device build passed; no physical-board acceptance is recorded for this specific image. [SW3-M5](SW3_M5.md) is the later board-accepted baseline. The [eight-LED common-grid image](BOARD_READY_2026-12-09.md) is an older board-verified baseline.

## What QR50 does

QR50 fits positive note-hold durations and rests separately in the log domain. For each series it uses exact Q16 minimum-SSE dynamic programming, an elbow score, and a conservative gap check. A proposed partition is accepted only if it matches the exact minimum cost and passes the gap check. Zero rests stay zero; weak or insufficient evidence can leave durations unchanged. The algorithm changes timing, not note count or pitch order.

## Evidence and image identity

| Gate | Verified result |
|---|---|
| Core GHDL and floating-oracle comparison | [Public run 48355934805](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48355934805): core PASS, 70/70 seeded recordings |
| System simulation | Five system-level benches passed with the display-port subtype bridge; the fitter itself was unchanged |
| Diamond target | LCMXO2-4000HC-4MG132C at 12 MHz |
| Device fit and timing | LUT4 3736/4320, EBR 10/10, zero setup and hold errors |
| JEDEC | Exported and independently checksum-verified |
| Physical board | Programming/Verify and playback comparison not yet observed for QR50 |

Fitter SHA-256: `25ddac8044d7baee7db443bcef219965dd561a490446e3985fc592de4810f3d2`  
Display-adapted top SHA-256: `ff83ff3a802dc7d536b7c965ecdcc0e280f0153e814df53600bea2313c722a74`  
Delivered JEDEC SHA-256: `09b9f2761130ceb3d1041f0ca744c6a21b3df7c2742afbb5b19f69990151e7e8`

The binary and detailed build evidence are kept with the owner's acceptance package and are not distributed by this public repository. Use the JEDEC matching the hash above. A separate build with a failed upload is not the source of this package.

## QR50 procedure retained for historical reference

1. Extract the delivered package and open `READ_FIRST.zh.txt`. If this exact image is already on the target board, skip programming. Otherwise run the included `prepare.cmd` and perform one FLASH Erase/Program/Verify operation in Diamond Programmer. No rebuild is needed.
2. With SW1 ON, record a 5–8-note take with KEY2, including repeated short and long durations and some rests; press KEY2 again to finish.
3. With SW2 ON, press KEY3 once with SW3 OFF (raw), then again with SW3 ON (quantized), using the same recording.
4. Check that note count and pitch order stay the same, similar durations become more even, and short/long notes and rests remain distinct. Capture the program/verify result and the listening observation separately.
