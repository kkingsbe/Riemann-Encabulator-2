# How an instruction changes the next discovery

Take the first linear-map run, `30874584` in the [research journal](results/linear/training.jsonl.gz). Its [transfer certificate](example.json) contains the final 18 definitions, six new graphs, a 4,096-symbol request, the executable proof, its price and all 25 answers. All indices below start at zero.

## Three discoveries

The starting machine knows symbols 0 through 5. A program is an ordered list of two through five calls. Once the calls are checked against its expanded word, the engine can execute the program as a single instruction. The proof also authorizes the investigator to treat the word as a single unit when scanning a new research problem.

| Stage | One learned call | Expansion in primitive letters | Practice products before → after | Products on the same hidden request |
| --- | --- | ---: | ---: | ---: |
| Start | Six primitives | 1 each | — | 4,095 |
| A | 11 calls 0, 0, 1, 3 | 4 | 767 → 234 | 1,188 |
| B | 16 calls 7, 11, 11 | 11 | 310 → 121 | 365 |
| C | 18 calls 16, 15, 13 | 40 | 164 → 93 | 145 |

The costs describe whole libraries. In the second round 7 already means (2, 5, 2), so the three-token hypothesis for 16 stands for eleven letters. In the third, 15 stands for thirteen letters and 13 for sixteen. The hypothesis for 18 fits in three slots because of earlier discoveries. Simply repeating the original local scan could not see a forty-letter pattern in a window of five letters. The wide control could assemble such a pattern from the library without first rewriting the input.

The first search produced the same method in the recursive and memory branches. Before B we separately removed A and disabled its role in the investigator's input. Both counterfactuals used 1,188 products at B, against 365 normally. At C the corresponding interventions on B used 365 against 145. Rediscovery was allowed. A greedy optimizer given the same parents achieved 365 and 170. This example ties the optimizer at B and beats it at C. The [population comparison](README.md) uses all 320 histories.

## Why the operation is valid

Let P be an associative product and let M assign an element to each primitive letter. For a nonempty word w write F(w) for the ordered product of its images. Associativity gives F(uv) = P(F(u), F(v)). Induction over the library proves each instruction computes F of the word in its certificate. Induction over a solver tape then proves its value is F of the concatenated word. The checker requires that concatenation to agree letter for letter with the request. Equal word lengths would not suffice, since order matters.

For the first interpretation P is matrix multiplication over integers modulo 101. For the second, a symbol gives the cost of each available directed edge. The (i,j) entry of P(U,V) is the minimum over intermediate vertices k of U(i,k) + V(k,j). Every permitted route through the concatenated labels splits at exactly one such vertex. Minimizing over both parts and the meeting vertex proves the rule. Associativity follows by minimizing over both intermediate vertices for a product of three parts. Costs are nonnegative and the longest finite cost is at most 4,096 × 12, so saturation at 100 million represents unreachable pairs exactly.

## A cold transfer

The same C library ran on new graphs with a different ordering of the underlying subtrees. Instruction 18 appears eleven times directly in that tape. Reconstruction costs 45 products. The remaining 114 symbols need 113 more. The result uses 158 products and gives a minimum cost from vertex 0 to vertex 4 of **8,090**. Run the following command from the repository root to check it.

```sh
python -m research.recursive.persistent.integrated.run verify research/recursive/persistent/integrated/example.json
```

The [solver](solve.py) folds from the left. The [checker](examiner.py) expands the word and evaluates the proof from the right. The [external audit](audit.py) reduces the raw product as a balanced binary tree without using any learned operation.

## When feedback hurts

Run `c21ae4ba` in the [linear scores](results/linear/scores.jsonl.gz) cost 245,856 units on the largest cold request against 191,004 for greedy. The transfer also lost, 245,483 against 190,605. Across all four requests including discovery, that same run still cost less, 1,035,374 against 1,190,749. For independent letters the extra library work lost on aggregate in both families. This procedure depends on exploitable recurrence.
