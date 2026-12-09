# Q-format precision sensitivity — 2026-12-09

Command:

\`\`\`bash
python3 research/q_precision_sweep.py --trials 5000
\`\`\`

All configurations used seed 20261210, the same random stream generator, N=3..64, durations clipped to 1..30,000 ms, and the floating-point SW3 oracle as the reference. The script loads the repository's compressed NOBP fixed-point reference and changes only Q precision and LUT segmentation.

| Configuration | Max log error (Q units) | Conservative E | K mismatches / 5,000 | Outputs differing by >1 ms | Max output delta |
|---|---:|---:|---:|---:|---:|
| Q14 / 256 segments | 0.9757 | 1 | 5 | 6 | 189 ms |
| Q15 / 256 segments | 1.0209 | 2 | 5 | 6 | 189 ms |
| Q15 / 512 segments | 0.9739 | 1 | 2 | 2 | 189 ms |
| Q16 / 256 segments | 0.9866 | 1 | **0** | **0** | **1 ms** |

All named reference fixtures passed for all four configurations. Random mismatches are concentrated in model-selection decisions: the lower-precision references sometimes reject a stream that the float oracle accepts. The largest resulting output difference is 189 ms, so this is not merely a harmless one-millisecond center rounding difference.

**Decision:** retain Q16 / 256 segments for the current FPGA candidate. Q14 and Q15 are not acceptable substitutes under the present K-selection and natural-gap rules. Increasing Q15 to 512 LUT segments reduces, but does not eliminate, the decision mismatches and increases table storage.

This experiment is software-level numerical evidence. It does not establish a hardware resource reduction or a Diamond result.


## CI reproduction

The fixed-seed command above was independently executed by GitHub Actions run [48345436322](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48345436322), which completed successfully on 2026-12-09. The log reproduces all four rows in the table, including Q16/256 with zero K mismatches and a maximum 1 ms output difference. This remains a software-only comparison, not a synthesis result.
