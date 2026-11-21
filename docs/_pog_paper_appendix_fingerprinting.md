<!-- Draft appendix for the pyramids paper (Colesanti Senni and Johnson, in prep.). The leading underscore keeps the devstack
site from rendering it. Written 2026-11-19. The appendix letter, the cross-references to the paper's sections and the
reference list's format are to be set when it is pasted in. Section X.6 describes a proposal that hazelbean does not
implement yet, and X.7 lists determinism requirements that have not been audited against the code: both are marked. The
references were written from memory and need checking before submission. -->

# Appendix X. Floating-point fingerprints: what bit-identical values prove, and what they do not

## X.1 Motivation

A POG is meant to be rebuilt: from the same source, by the same procedure, by another person on another machine, years
later. The natural check that a rebuild succeeded is that it produced the same raster. Floating-point arithmetic makes
that check unusually sharp. Every operation rounds its result to the nearest representable value, so the last digits of a
computed number depend on which operations were performed and in what order. Two computations that agree in every bit of
every cell of a large raster have, with overwhelming likelihood, performed the same operations in the same order on the
same inputs. The trailing digits, which carry no information about the world, carry information about the computation.

This appendix states what that agreement does and does not establish, shows how the choice between 32-bit and 64-bit
storage changes it, and proposes a value fingerprint for POGs that turns it into a recorded property of a file. It also
separates the idea from a superficially similar one, the randomized proof that two formulas are the same formula, which
floating-point agreement does not provide.

## X.2 Equal bits identify a procedure, not a formula

Floating-point addition and multiplication are commutative but neither associative nor distributive: `(a + b) + c` and
`a + (b + c)` may differ in the last bit, and so may `a(b + c)` and `ab + ac`. The two sides of each pair are the same
real-number formula and different floating-point procedures.

To see how often the difference shows, we drew one million triples `(a, b, c)` uniformly from `[0, 1)` and evaluated
`a(b + c)` and `ab + ac` in IEEE 754 binary64. The two results differed in at least one bit for 31.0 percent of the
triples. We then rounded each result to binary32, as storing it in a Float32 raster would: none of the million pairs
differed any longer.

```python
import random, struct
to_float32 = lambda x: struct.unpack("f", struct.pack("f", x))[0]
random.seed(1)
differ_64 = differ_32 = 0
for _ in range(10**6):
    a, b, c = random.random(), random.random(), random.random()
    x, y = a * (b + c), a * b + a * c
    differ_64 += x != y
    differ_32 += to_float32(x) != to_float32(y)
print(differ_64 / 1e6, differ_32 / 1e6)   # 0.310245 0.0
```

Three consequences follow, and they run in one direction only.

1. **Agreement is strong evidence of an identical procedure.** If a single cell computed two ways agrees with probability
   about 0.69, as here, a raster of a million independent cells agrees everywhere by chance with probability near
   `0.69` to the millionth power, which is zero for every practical purpose. In practice cells are not independent and
   the per-cell rate depends on the operations, so no exact probability is claimed; the qualitative conclusion, that
   wholesale agreement does not happen by accident, is robust.
2. **Disagreement is not evidence of a different formula.** The two expressions above are algebraically identical and
   disagree a third of the time. A rebuild that reorders a sum, uses a different block size, runs on more threads, or is
   compiled with fused multiply-add will disagree with the original in its last bits while computing the same quantity.
3. **Agreement can hide a difference.** Rounding absorbs small discrepancies. Stored as Float32, the two expressions
   were indistinguishable in a million trials. Some rewritings are absorbed exactly at any precision: `x + x` and `2x`
   always agree.

A fingerprint match therefore says "the same computation was carried out", which is the statement a reproducibility claim
needs. It does not say "the same mathematics", and a mismatch does not say "different mathematics".

## X.3 The polynomial identity disclaimer

There is a classical method for establishing, with a quantified probability, that two formulas are the same formula:
polynomial identity testing. By the Schwartz-Zippel lemma, a polynomial of total degree `d` over a field that is not
identically zero vanishes at a point drawn uniformly from a finite set `S` of field elements with probability at most
`d / |S|`. To test whether two polynomial expressions are identical one evaluates their difference at random points of a
large finite field, in exact arithmetic; agreement at a few points proves identity up to a probability that can be made as
small as desired. Under that test `a(b + c)` and `ab + ac` are, correctly, the same.

The floating-point fingerprint is not that test and inherits none of its guarantees, for two reasons. The lemma requires a
field, and floating-point numbers under rounded addition and multiplication are not one: the failure of associativity and
distributivity is exactly what the fingerprint detects. And the lemma bounds the probability that different formulas agree,
whereas the fingerprint's useful property is that different procedures disagree; it deliberately separates expressions the
lemma identifies. The two methods answer different questions:

| Question | Method | `a(b + c)` against `ab + ac` |
|---|---|---|
| Are these the same formula? | Polynomial identity testing, exact arithmetic over a finite field | the same |
| Was this the same computation? | Bitwise comparison of floating-point results | different (31 percent of cells in binary64) |
| Do these agree as measurements? | Comparison within a stated tolerance | the same |

Where the claim to be supported is that two pipelines implement the same mathematics, the right instruments are the
first and the third. The fingerprint supports only the second.

## X.4 Storage precision is the sensitivity of the witness

A binary64 value has a 53-bit significand and a binary32 value a 24-bit one. Rounding a double-precision result to
Float32 discards 29 bits, and with them most discrepancies smaller than about `2^-24`, 6 parts in 100 million, of the
value. The experiment of X.2 shows the effect at its extreme: every difference that binary64 exposed, binary32 erased.

Storage precision thus sets how fine a difference between two procedures a stored raster can witness. Float64 storage
is the more sensitive witness; Float32 is the more forgiving, and treats as identical two procedures that differ only by
benign reordering. Neither is correct in general. A regression test that should fail on any change of arithmetic wants
the first; a comparison across platforms that should pass when the science is unchanged wants the second, or a tolerance.

Precision as a witness should not be confused with precision as accuracy, which is rarely the binding constraint. For a
global raster of maize crop area at 0.05 degrees (CROPGRIDS v1.08, 25.9 million cells, total 191,679,425.586 ha), we
measured:

| Storage and summation | Error in the global total | Relative |
|---|---:|---:|
| Hectares in Float32, summed in double precision | 0 ha | exact |
| Proportions in Float64, times cell area, summed in double precision | 0 ha | exact |
| Proportions in Float32, times cell area, summed in double precision | 0.0085 ha | 4 × 10⁻¹¹ |
| Hectares in Float32, summed in single precision, pairwise | 1.6 ha | 8 × 10⁻⁹ |
| Hectares in Float32, summed in single precision, cell by cell | 328,114 ha | 1.7 × 10⁻³ |

Float64 storage roughly doubled the compressed size of the proportion raster (14.8 MB against 7.05 MB) and recovered
0.0085 ha. The order and precision of summation moved the total by five orders of magnitude more than the storage type
did. The specification therefore keeps Float32 as the default storage type, keeps Float64 where a source provides it,
and requires totals to be accumulated in double precision (the data type rule of the specification; cross-reference to be set).

## X.5 A fingerprint need not live in the pixels

If the purpose of extra precision is to witness the computation, it does not have to be stored in every cell. A
cryptographic hash of the values, taken at the precision of the computation, is as sensitive a witness as the values
themselves and occupies 32 bytes. This separates two decisions that are otherwise entangled: the storage type can be
chosen for size and accuracy (Float32 in most cases), and the witness for sensitivity (a hash of the double-precision
values before they are rounded for storage).

## X.6 Proposal: a value fingerprint for POGs *(proposed; not implemented in the reference implementation)*

We propose that a POG record, in its header, a fingerprint of its cell values:

- **What is hashed.** The base-level cells, in row-major order from the north-west corner, as IEEE 754 values in
  little-endian byte order. Overviews are excluded: they are determined by the base and the declared variable class.
- **Canonical form.** Negative zero is written as positive zero, and any NaN as one canonical quiet NaN, since these
  compare equal or are indistinguishable to a reader yet differ in bits. (Extensive, intensive and categorical POGs hold
  neither a nodata value nor, by construction, a NaN; the rule matters for covariates.)
- **Two digests.** `POG_VALUES_SHA256`, of the values as stored, which any reader can recompute from the file; and,
  optionally, `POG_SOURCE_VALUES_SHA256`, of the values at the precision at which they were computed, before rounding
  to the storage type, which only the producer can compute and which restores the sensitivity that Float32 storage
  gives up.
- **Why not the file hash.** A hash of the file's bytes, which the data store's catalogue records for every published
  file, changes with the compression library, its level and its threading, none of which alter a single cell. It
  identifies a file; the value fingerprint identifies a result.

A validator would recompute the first digest; a rebuild would compare both.

## X.7 What bit-identical rebuilds require *(requirements stated; the reference implementation has not been audited against them)*

A fingerprint is only as stable as the computation behind it. For the same inputs and the same software version to
yield the same values, the following must be fixed, and a specification that promises reproducibility must say so:

- **The order of every reduction.** A sum over a block depends on the order of its terms. Block and chunk sizes, the
  traversal of overview levels, and any partition of work across threads that changes the order in which values are
  combined all change the last bits. Order-independent (reproducible) summation algorithms exist and remove this
  dependence at some cost.
- **Contraction and vector width.** A compiler that fuses a multiplication and an addition into one rounded operation, or
  that vectorizes a reduction, changes results. These differ between architectures (x86-64 and arm64) and between
  builds.
- **Elementary functions.** IEEE 754 requires correctly rounded results for the basic operations and the square root but
  only recommends them for the trigonometric, exponential and logarithmic functions, and mathematical libraries differ in
  their last bits. Cell areas on the ellipsoid are computed with such functions, so the area rasters, and everything
  weighted by them, are the most exposed.
- **The versions of the libraries that resample and aggregate.**

For these reasons the achievable guarantee is conditional: identical values for identical inputs, software versions and
platform. Agreement across platforms should be asserted within a tolerance, not bit for bit.

## X.8 Reading a comparison

| Outcome | What it establishes |
|---|---|
| Value fingerprints match | The same procedure was carried out on the same inputs. The strongest available evidence of a faithful rebuild. |
| Fingerprints differ, values agree within tolerance | The same quantity was computed by a procedure that differs in order, precision or platform. Expected across platforms and library versions; not an error. |
| Values differ beyond tolerance | The computations differ in substance. This, not a fingerprint mismatch, is the finding that needs explaining. |

A mismatch is a reason to look, and a match is a reason to stop looking; neither is a statement about the mathematics.

## X.9 Related work

Bit-for-bit comparison has long been the acceptance test for ports and refactorings of climate and weather models, and
its brittleness across compilers and machines motivated statistical consistency tests as a replacement (Baker et al.,
2015). Reproducible floating-point summation, which yields the same result for any ordering of the terms, was developed
by Demmel and Nguyen (2015) and Ahrens, Demmel and Nguyen (2020), and the 2019 revision of IEEE 754 added operations to
support it. The non-associativity of floating-point arithmetic and its consequences are treated by Goldberg (1991) and
Higham (2002). Polynomial identity testing rests on Schwartz (1980) and Zippel (1979). The practice of requiring that
identical sources produce byte-identical artefacts is established in software distribution as reproducible builds; the
value fingerprint applies the same requirement to the cells of a raster while exempting its encoding.

## References *(from memory; verify before submission)*

- Ahrens, P., Demmel, J. and Nguyen, H.D. (2020). Algorithms for efficient reproducible floating point summation. *ACM Transactions on Mathematical Software* 46(3).
- Baker, A.H. et al. (2015). A new ensemble-based consistency test for the Community Earth System Model (pyCECT v1.0). *Geoscientific Model Development* 8, 2829-2840.
- Demmel, J. and Nguyen, H.D. (2015). Parallel reproducible summation. *IEEE Transactions on Computers* 64(7), 2060-2070.
- Goldberg, D. (1991). What every computer scientist should know about floating-point arithmetic. *ACM Computing Surveys* 23(1), 5-48.
- Higham, N.J. (2002). *Accuracy and Stability of Numerical Algorithms*, 2nd edition. SIAM.
- IEEE (2019). *IEEE Standard for Floating-Point Arithmetic*, IEEE Std 754-2019.
- Schwartz, J.T. (1980). Fast probabilistic algorithms for verification of polynomial identities. *Journal of the ACM* 27(4), 701-717.
- Tang, F.H.M. et al. (2024). CROPGRIDS: a global geo-referenced dataset of 173 crops. *Scientific Data* 11, 413.
- Zippel, R. (1979). Probabilistic algorithms for sparse polynomials. In *Symbolic and Algebraic Computation (EUROSAM '79)*, Lecture Notes in Computer Science 72, 216-226.
