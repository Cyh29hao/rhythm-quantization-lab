# Exact width reduction for the SW3 DP variance term

**Status:** mathematically exact identity proved; software equivalence tested; **not yet implemented in RTL and not yet synthesized**.

This investigation targets a concrete resource bottleneck in the compact serial fitter. It does not change the clustering objective, Q16 precision, elbow rule, natural-gap rule, selected K, or representative durations.

## 1. Where the wide operation occurs

The handoff assembler currently computes the DP interval cost as:

[
Cost = Q - \left\lfloor\frac{S^2}{n}\right\rfloor
]

where (S) is the sum of Q16 log values in the interval, (Q) is the sum of their squares, and (n) is the interval sample count.

The current RTL uses:
- a 52-bit common arithmetic word;
- a 52-bit serial multiplier result;
- a 52-bit quotient register and a divider counter that runs for 52 iterations;
- a microcode sequence that multiplies (S\times S) and then divides by (n).

For N≤64 and durations up to 30,000 ms, the full (S^2) intermediate needs 52 bits. But the final quotient does not.

## 2. Exact identity: avoid forming the 52-bit square

Let:

[
S=qn+r,qquad q=\left\lfloor S/n\right\rfloor,qquad 0\le r<n
]

Then:

[
\begin{aligned}
\frac{S^2}{n}
&=\frac{(qn+r)^2}{n}\\
&=q^2n+2qr+\frac{r^2}{n}\\
&=q(S+r)+\frac{r^2}{n}
\end{aligned}
]

The first term is an integer, so:

[
\boxed{
\left\lfloor\frac{S^2}{n}\right\rfloor
=q(S+r)+\left\lfloor\frac{r^2}{n}\right\rfloor
}
]

This is an exact integer identity, not an approximation. It preserves the original Q16 DP cost bit-for-bit.

The new implementation would:
1. divide the 26-bit (S) by (n), obtaining (q) and (r);
2. multiply (q(S+r));
3. calculate the small residual (\lfloor r^2/n\rfloor);
4. add the two terms and subtract from (Q).

The residual is small: (r\le63), so (r^2\le3969), which fits in 12 bits; the quotient is less than 64.

## 3. Proven width bounds

The Q16 lookup implementation returns:

[
L_{max}=\log_2(30000)\text{ in Q16}=974696
]

For at most 64 positive durations:

| Quantity | Conservative upper bound | Required bits |
|---|---:|---:|
| One log value | 974,696 | 20 |
| (S=\sum y_i) | 62,380,544 | 26 |
| (Q=\sum y_i^2) | 60,802,066,714,624 | 46 |
| DP cost / (D_K) | no greater than (Q) | 46 |
| Elbow score magnitude | no greater than (5Q) = 304,010,333,573,120 | 49 |
| Direct (S^2) | 3,891,332,269,735,936 | 52 |
| Reduced (q(S+r)) | less than (2^{46}) | 46 |

Why these bounds hold:
- (S\le64L_{max}), so (S) needs 26 bits.
- Each interval variance is no greater than its sum of squares; summing disjoint clusters cannot exceed the full (Q), so every DP cost and (D_K) fits in 46 bits.
- The elbow expression multiplies a difference of (D_K) values by at most 5, so 49 bits are sufficient.
- (q\le L_{max}) and (S+r\le64L_{max}+63), so the reduced product is less than (2^{46}).

This suggests a 49-bit top-level arithmetic word, a 46-bit DP-cost path, and a 26-bit first divider input, instead of using 52 bits for all of them. The score path still needs 49 bits; not every register can be reduced to 46.

## 4. Reproducible software evidence

Run from the repository root:

```bash
python research/width_reduction_experiment.py
```

The experiment:
- verifies the quotient/remainder identity on 1,000,000 seeded random ((S,n)) pairs;
- compares the baseline (S^2//n) and reduced expression on all named fixtures;
- compares complete baseline and reduced Q16 streams on 10,000 seeded recordings of length 3–64;
- prints the arithmetic width bounds.

Recorded result:
- 1,000,000/1,000,000 quotient identity checks passed;
- all 16 named fixtures produced exactly equal K and output arrays;
- 10,000/10,000 full streams produced exactly equal K and output arrays between the original Q16 formula and the reduced formula.

The 10,000-stream result is equality between the two fixed-point implementations. It does not claim that the Q16 reference agrees with floating point on every possible input; the baseline Q16 implementation itself has a small number of near-boundary differences from the floating-point oracle in larger random samples, and this rewrite preserves those same decisions exactly.

## 5. Why not simply lower Q precision?

Lowering the fractional precision is not a safe drop-in solution:
- Q12: 872/1,000 seeded streams matched the float reference within the original K/output tolerance; maximum representative-value delta was 6 ms.
- Q14: 998/1,000 matched; two K mismatches.
- Q15: 999/1,000 matched; one K mismatch.
- A hybrid Q15-DP/Q16-gap experiment still had 4 mismatches in 10,000 streams.

The exact quotient/remainder rewrite is preferable because it retains Q16 and the original fixed-point outputs without introducing a new approximation.

## 6. Hardware implications and limits

The current handoff assembler reports 716 microcode instructions and 987/1024 allocated scratch words, leaving 37 words. The rewrite will need temporary storage for (q) and (r), but some 46-bit arrays currently allocated as four 16-bit words may be reduced to three words (48 bits). This should be evaluated together rather than assuming the extra temporaries fit automatically.

The captured older Diamond map reports show 6,254/4,320 and 6,022/4,320 LUT4, with 10/10 block RAMs used. These are earlier implementation attempts, **not a successful map of the latest compact serial candidate**. The latest candidate still has no successful mapping, timing closure, or JEDEC evidence.

Potential benefits:
- replace a 52-bit square/divide with a 26-bit (S/n) division, a 20×26-bit product, and a 12-bit residual calculation;
- reduce the maximum product width from 52 to 46 bits;
- reduce the first divider's required input width from 52 to 26 bits;
- potentially reduce scratch-memory words for 46-bit DP values.

Potential costs:
- the microcode sequence becomes longer;
- the remainder must be made available to the microcode;
- (r^2/n) requires a small additional division or equivalent exact logic;
- the memory layout and all 49/46/26-bit bounds must be reflected consistently in RTL.

No RTL was changed during this investigation. The next engineering step is a separate experimental RTL snapshot, followed by oracle comparison, GHDL regression, and Diamond mapping. Only a successful build can establish whether the width reduction solves enough of the device-fit problem.
