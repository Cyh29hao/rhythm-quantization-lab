# Rhythm Quantization Lab

> A research and engineering project on a mathematical question: **how should a recorded performance be mapped from noisy, continuously measured durations to a compact rhythmic representation, and what is the cost of implementing that decision in a small FPGA?**

This repository records both sides of the work:
1. the mathematical model and its statistical behavior;
2. the hardware architecture, verification evidence, resource constraints, and unresolved implementation trade-offs.

The project is deliberately not presented as a finished FPGA feature. Mathematical validation, RTL simulation, synthesis, timing closure, and on-board listening are separate milestones.

## Current snapshot

**Research direction:** non-uniform quantization of Hold and Rest as two independent positive-duration streams.

**Latest algorithmic candidate:** log-domain one-dimensional dynamic programming (DP), elbow-based model selection, and a conservative natural-gap test. A stream is left unchanged when no candidate partition is sufficiently supported by the data.

**Evidence currently recorded (2026-12-09):**
- The Python floating-point oracle reproduces the documented examples.
- The existential equal-SSE tie policy is explicit. A 981-instruction backpointer-free Q16 microcode candidate uses 741/768 scratch words and passes directed/random instruction-level VM checks. New-candidate GHDL, Diamond mapping, JEDEC and board acceptance are still pending.
- A Q16 fixed-point reference was compared against the floating-point oracle on 1,000 seeded random cases: all K decisions matched and representative durations differed by at most 1 ms.
- The compact serial RTL candidate has a recorded six-testbench GHDL regression pass, plus separate seeded-oracle and long-duration boundary checks.
- **The compact serial candidate has not completed a successful Diamond mapping / place-and-route / JEDEC export.** Earlier implementations exceeded the target device's LUT4 capacity. Do not treat simulation success as proof of FPGA fit.
- The previously programmed and verified eight-LED build is preserved as the rollback baseline. It is not the new non-uniform algorithm.

See [Project status](docs/PROJECT_STATUS.md) and [Validation record](docs/VALIDATION.md) before drawing conclusions.

## Repository map

- `research/` — mathematical report, floating-point oracle, implementation specification, and hardware optimization audits.
- `research/max_gap_candidate_audit.py` — reproducible Q16 audit of conservative-gap candidate partitions.
- `docs/` — project scope, status, validation record, and engineering notes.
- The exact 2026-12-09 FPGA handoff archive and preserved baseline have been inspected and checksummed, but **the source archive and raw logs are not yet committed in this initial documentation snapshot**. See [Project status](docs/PROJECT_STATUS.md) for hashes and limitations.
- `evidence/` and `hardware/` are intended locations for the source snapshots and raw evidence when those artifacts are added.

## Mathematical problem in one paragraph

For a recorded sequence, each note has a Hold duration (key-down time) and a Rest duration (time before the next onset). These streams have different semantics and distributions, so they are quantized independently. Positive durations are mapped into the log domain, sorted, and partitioned into contiguous clusters by exact one-dimensional DP for each candidate number of clusters. The number of clusters is selected using an elbow score, but a candidate is accepted only when every cluster boundary is supported by a natural gap that is sufficiently larger than both within-cluster variation and the 1 ms timing uncertainty. Zero Rest values remain zero. If the data do not support a reliable partition, the original stream is preserved.

## Reproduce the mathematical reference

Requires Python 3 and the standard library only.

```bash
python research/sw3_nonuniform_oracle.py
```

The oracle uses floating-point `log2/exp2` and is a mathematical reference, not synthesizable RTL.

## Engineering principle

Keep the last known-good hardware build separate from experimental implementations. Every claimed result must identify:
- the exact source snapshot;
- the tool and test used;
- whether the result is simulation, synthesis, timing analysis, or physical-board evidence;
- any known limitation or failed attempt.

No automatic FPGA programming is part of the workflow.
