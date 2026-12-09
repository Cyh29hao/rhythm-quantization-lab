# QR50 exact Q16 variance-operation candidate

**Date:** 2026-12-10 (Asia/Shanghai)  
**Lane:** half-hour / exact-arithmetic hardware optimization  
**Status:** candidate generated; core GHDL regression passed in CI; seeded RTL/oracle run in progress. Diamond mapping, timing, JEDEC and board acceptance are not established.

## 1. Objective

The existing Q16 DP interval objective is

\[
C(i,j)=Q-\left\lfloor\frac{S^2}{n}\right\rfloor,
\]

where \(S\) is the sum of Q16 log values, \(Q\) is the sum of their squares, and \(n\) is the interval length.

This candidate changes only the exact integer implementation of the quotient term. It does not lower Q precision, change the interval objective, alter the elbow score, or change the natural-gap test.

## 2. Exact quotient/remainder identity

Write

\[
S=qn+r,\qquad q=\lfloor S/n\rfloor,\quad 0\le r<n.
\]

Then

\[
S^2/n=q^2n+2qr+r^2/n
\]

and

\[
q(S+r)=q^2n+2qr.
\]

Therefore

\[
\boxed{\left\lfloor S^2/n\right\rfloor
=q(S+r)+\left\lfloor r^2/n\right\rfloor.}
\]

This is an exact integer identity. It preserves every Q16 interval cost bit-for-bit.

## 3. Width bounds

For the supported domain \(N\le64\), \(1\le t\le30{,}000\) ms, and the repository's Q16/256-segment log lookup:

- maximum Q16 log value: 974,696;
- \(S\le64\times974{,}696=62{,}380{,}544<2^{26}\);
- \(q\le974{,}696<2^{20}\);
- \(r\le63<2^6\);
- \(r^2\le3{,}969<2^{12}\);
- \(q(S+r)<2^{46}\);
- the elbow-score conservative bound is below \(2^{49}\).

The candidate therefore uses a 50-bit shared arithmetic word, a 20-bit serial multiplier operand, a 26-step restoring division for \(S/n\), and a 12-step restoring division for \(r^2/n\). The 50-bit word leaves a sign/guard bit above the 49-bit elbow-score bound.

These are mathematical width bounds, not a claim that Diamond maps the design within the device's LUT4 limit.

## 4. RTL and microcode transformation

The generator starts from the repository's preserved NOBP source and first applies the banked-EBR structural transform. It then:

1. Adds a dedicated variance micro-operation for the three DP interval-variance calculations.
2. Replaces the former wide square-then-divide sequence with the exact quotient/remainder sequence.
3. Narrows the shared datapath and DP-cost scratch cells according to the bounds above; the 49-bit elbow-score path retains its wider storage.
4. Uses serial shift/add multiplication and restoring division. No approximate arithmetic is introduced.

The generated VHDL and assembler are produced in CI from committed source inputs. The generator fails closed if expected source patterns, ROM coverage, or scratch/ROM capacity assumptions do not match.

## 5. Reproduction and current evidence

Run the committed workflow:

[SW3 QR50 exact variance candidate validation](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/workflows/sw3-qr50-validate.yml)

Relevant source commits:

- Generator: [dcf0ed7](https://github.com/Cyh29hao/rhythm-quantization-lab/commit/dcf0ed7beff4328f715c647a6532619cea9a8d70)
- Million-case arithmetic model: [060d1e2](https://github.com/Cyh29hao/rhythm-quantization-lab/commit/060d1e2c2d8e9015c922aa06cc11be896a09fc4e)
- CI workflow: [c8a43fa](https://github.com/Cyh29hao/rhythm-quantization-lab/commit/c8a43fa340918363fa35eb046cbe5c54cf550b42)

The CI run [48355934805](https://github.com/Cyh29hao/rhythm-quantization-lab/actions/runs/48355934805) has recorded these completed steps:

- exact Q16 arithmetic identity and fixed-point reference checks: PASS;
- banked-EBR parent candidate generation: PASS;
- QR50 RTL and regenerated microcode generation: PASS;
- core GHDL testbench on generated QR50 RTL: PASS.

The 70 seeded GHDL/floating-oracle recordings were still running when this note was written. Their result must be checked before describing the candidate as seeded-regression-passed. The exact generated RTL artifact and its SHA-256 should be retained from the workflow artifact after successful completion.

## 6. Open hardware gates

No result is yet claimed for:

- the full six-bench Windows integration suite;
- Diamond LSE/map/P&R;
- actual LUT4, register, distributed-RAM and EBR usage;
- 12 MHz setup/hold timing;
- JEDEC export and its SHA-256;
- programming, Verify, or listening on the physical board.

The known-good eight-LED/common-grid build remains the only board-verified fallback. Do not program an un-mapped QR50 candidate.

## 7. Interpretation

QR50 is an exact arithmetic-width/latency optimization candidate, not a new clustering algorithm. It targets the cost of the \(S^2/n\) operation while retaining the Q16 objective. Its hardware value is determined only by the target Diamond reports. In particular, narrowing arithmetic and shortening serial operations do not automatically imply sufficient LUT4 savings to fit the MachXO2-4000HC.
