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


## 7. Backpointer-free candidate partition: audited conditions

### 7.1 Raw maximum gaps are not an exact substitute

For fixed K, selecting the K-1 largest *raw* adjacent log gaps does not in general produce the globally minimum-SSE partition.

Two reproducible examples are recorded by `research/max_gap_candidate_audit.py`:

- `[100, 110, 150, 200, 250]`, K=2: raw-gap split after 110 has SSE 0.282459, while DP splits after 150 with SSE 0.238922.
- `[2, 3, 1000, 1300, 1400, 1500, 1600]`, K=3: the raw-gap candidate cuts are (1,2), but the DP optimum is (2,3). The DP partition passes the current natural-gap test; the raw candidate does not. This is a synthetic timing-resolution stress case, not a board recording.

Thus raw-gap ranking alone must not replace exact DP.

### 7.2 Exact candidate theorem using conservative lower bounds

For each adjacent pair, let:
- (L_i) be the conservative Q16 lower bound on its log gap;
- (U_i) be the conservative Q16 upper bound;
- (u_i) be the upper bound on that pair's measurement uncertainty.

The current natural-gap test accepts a partition only if every boundary (b) satisfies:

[
L_b ge 2maxleft(max_{win W}U_w, u_bight).
]

For every within-cluster gap (w), this implies (L_b > L_w): the boundary lower bound is at least twice the within upper bound, and the boundary's own uncertainty bound is positive for a valid boundary. Therefore, with K clusters, the K-1 boundaries of any accepted partition are exactly the K-1 largest conservative lower-bound gaps.

This gives a guarded candidate procedure:

1. Rank the adjacent pairs by (L_i), descending, and take the K-1 largest as candidate boundaries.
2. Compute the candidate's integer Q16 SSE using exactly the same interval-cost function as DP.
3. Compare it with the global DP minimum (D_K), computed using the same integer objective.
4. Accept only if candidate SSE equals (D_K) exactly and the candidate passes the existing natural-gap test.

If any globally optimal partition passes natural-gap, its boundary set must be the candidate set above. The exact SSE equality then certifies that the candidate is globally optimal. Conversely, if the candidate does not equal the DP minimum or fails natural-gap, no DP-optimal partition can pass the current test.

This is an equivalence to **existence of a DP-optimal partition that passes natural-gap**. It is not automatically equivalent to an arbitrary deterministic DP backpointer tie-break; see Section 7.3.

### 7.3 Equal-SSE tie behavior must be specified

For `[2, 4, 16, 32]`, K=3, two partitions have the same minimum SSE (0.5):
- the current deterministic DP backpointer path chooses cuts (1,2), which fails natural-gap;
- the conservative-gap candidate chooses cuts (2,3), which has the same SSE and passes natural-gap.

The candidate path therefore implements the existential interpretation: accept if at least one global optimum passes. The current reference's strict first-minimum backpointer rule can reject this case. Decide whether to adopt the existential rule before changing the Python oracle or RTL.

### 7.4 Reproducible software evidence

Run:

```bash
python research/max_gap_candidate_audit.py
```

The script uses the existing Q16 helpers in `width_reduction_experiment.py` and reports:
- 12,430 exhaustive small-grid (values, K) cases matched enumeration of all DP-optimal partitions under the existential natural-gap rule;
- 1,449 candidate acceptances and 16 cases where the candidate recovers a passing equal-SSE optimum not chosen by the deterministic DP path;
- 2,000 seeded random streams (N=3..64) with no false negatives against accepted deterministic DP paths and no accepted non-optimal candidates;
- raw-gap candidates above the DP minimum in 1,085/2,000 random cases.

### 7.5 Hardware implications and limits

The DP minimum (D_K) is still required, so this method does **not** reduce the O(KN²) DP transition count. Its potential benefit is removing the DP split/backpointer table and the backtracking phase; the candidate stores only K-1 boundaries. This may matter because the handoff assembler snapshot reports 987/1024 scratch words allocated.

The actual saving is unknown until the exact source snapshot is committed and the RTL/microcode is changed in an isolated experiment. No RTL, GHDL, Diamond, timing, JEDEC, or board claim is made here.


## 8. Backpointer-free EBR candidate generated — 2026-12-09

The software theorem is now implemented in a separate microcode candidate. The candidate still computes the complete DP minimum SSE for each K. It removes the 4 x 64 split/backpointer array and instead:
1. selects the K-1 largest conservative Q16 gap lower bounds;
2. marks those split positions;
3. recomputes the candidate partition SSE with the same 52-bit multiply/divide interval-cost operation used by DP;
4. accepts only on exact SSE equality and the existing natural-gap test.

The tie policy is resolved by D-014: accept if any global minimum-SSE partition passes natural-gap. The explicit equal-SSE test `[2,4,16,32]`, K=3, is accepted under this policy.

Generated resources: 981 x 18-bit program words = 17,658 bits, targeted at two 512 x 18-bit EBRs; 741 allocated scratch words, fitting a 768-word / three-EBR scratch array. Planned total is 10 EBR: scratch3 + program ROM2 + lookup1 + timing2 + take-memory2. The synchronous program case ROM carries `syn_romstyle = "EBR"`.

The updated Q16 reference matched the float oracle on 1,000 seeded recordings (K exact, maximum output delta 1 ms). The generated bytecode VM passed 16 directed vectors, one tie, two exact 64-note/30-second boundary cases, short captures and 120 random recordings with zero Hold/Rest mismatches. This validates the assembler algorithm and scratch-address use, not VHDL execution.

**Hardware status remains open:** the new candidate has not run GHDL or Diamond. The 10-EBR budget is a design target; actual LUT4 must be <=4,320, EBR <=10, timing errors zero, and a fresh JEDEC must be generated before board programming.
