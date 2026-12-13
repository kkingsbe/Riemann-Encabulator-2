# Which intermediate words certify failure?

The general claims below apply to binary sliding-block maps. The counts and the six-symbol bound concern the [Study 8E](README.md) catalogue only. We obtained the minimum and the extended bound after assessment. The fitted methods used at most two of the original tests.

## The setting

Take a map A of width p from rule R to S and a map B of width q from S to T. Each applies its truth table to every consecutive input window of the appropriate width. Let C be B after A. Its declared width is p+q−1. The equations A R = S A and B S = T B imply C R = T C by substitution. Zero normalization also passes to C. We still need both extreme inputs to matter and every output triple to occur.

### Output test

Consider all binary words of length q+2 on which B produces a given triple t. Fix a mask on d positions and keep only the coordinates selected by that mask. Form the set of all projections of d consecutive outputs of A, using all input words of length p+d−1.

If each preimage of t has some length-d substring whose projection is absent from this set, then C cannot emit t. Indeed, any actual occurrence of t passes through one of those preimages, every substring of which came from A. This proves the rejection rule for any mask, including masks with gaps. The [8D test](../structural/OBSTRUCTION.md) takes all four consecutive positions.

When d equals q+2 and no coordinate is dropped the test is also necessary for a missing triple. A surviving full word is itself produced by A, giving a witness for t. Shorter tests need not be conclusive because adjoining substrings may require incompatible source words.

### Endpoint test

Read words starting at the endpoint being tested. For a span d at most q, construct two sets.

1. Take the first d outputs of A on inputs of length p+d−1 for which flipping the extreme input changes the extreme output. Keep the selected coordinates.
2. Take all q-bit inputs of B for which flipping the extreme bit changes B. Keep the same selected coordinates in the first d positions.

**If the sets are disjoint then the composite ignores this endpoint.** Flipping that input can only affect the extreme one of the q overlapping A windows. A change in C would need that window to change and B to respond. The projected word from such a witness would belong to both sets.

**For d = q and all coordinates retained, the converse holds.** A shared word has an input witness under A. Flipping its extreme input toggles the extreme intermediate bit, leaves all remaining bits unchanged and changes B by the second set's definition. Thus the full-width test decides endpoint dependence exactly.

For an example from the catalogue, map 1295 sends rule 2 to 42 and map 243 sends 42 to 34. Testing the left endpoint at span four gives {0010, 0011, 1010, 1011} for A and {0100, 1100} for B. The sets do not intersect. The composite realizes all eight triples and still fails the left endpoint requirement. The [certificate](results/proof.json) records this example and the [unit test](test_constraints.py) checks the sets.

## A finite minimum

We independently enumerated all 4,278 compatible joins of the 863 distinct shorter tables at widths summing to nine, retaining the rule and symmetry conditions of the protocol. There are 1,574 valid and 2,704 invalid joins. Of the invalid ones, 1,324 lack a triple and 2,336 lack endpoint dependence, with 956 failing both.

For each of the 32 tests, [compute](proof.py) its rejection set and verify each asserted defect by reconstructing the composite. The union rejects 2,700 joins and no valid ones. The [finite search](limits.py) represents each set as a bit vector, takes unions of all subsets of sizes zero through three and compares them with the full union. There is no match below size three. Exactly one triple matches it.

| Instruction index | Condition | Span |
| ---: | --- | ---: |
| 15 | All consecutive output positions | 5 |
| 23 | Both endpoints, all positions | 4 |
| 31 | Both endpoints, all positions | 5 |

These tests also suffice by containment. For output coverage, q+2 is at least six. Any shorter substring can be extended inside the intermediate word to a five-symbol substring. A failed shorter projection therefore implies failure of the full five-symbol test. For endpoints, q is either four or five, so one of the two full-width endpoint tests decides the condition. Enumeration proves minimality within this dictionary.

## Closing the four remaining cases

| Source and target | Shorter map indices | Missing triple |
| --- | --- | --- |
| 10 → 34 | 449, 920 | 101 |
| 80 → 48 | 271, 820 | 101 |
| 175 → 187 | 375, 1060 | 010 |
| 245 → 243 | 250, 1049 | 010 |

The [saved bounds](results/limits.json) show that a consecutive six-symbol test rejects each of these. By the same extension argument, length six retains all earlier output rejections. Together with the endpoint test at q this classifies **all 4,278 joins exactly**. The exhaustive test in [test_constraints.py](test_constraints.py) checks this prediction against all local words of each full composite.

This does not establish that six symbols always suffice for larger catalogues or that computing the intermediate sets costs less than direct verification. The [next experiment](../ROADMAP.md) needs to test both the source of the rule and the cost of using it.
