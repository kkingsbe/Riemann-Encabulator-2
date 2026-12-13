# Study 6B · Can the editor choose more informative experiences?

Designed after seeing Study 6A. The editor trained on its highest predictions failed to demonstrate an advantage over random collection. The new intervention asks whether gathering evidence on different kinds of edits can improve the next editor. This follow-up is separate from the original seven contrasts.

Repeat the [locked protocol](protocol.md) with independent training and test seeds. Same task bank, disjoint source orbits within runs, 192 runs, eight generations, 12 fresh groups per generation, selectors, score, features, reward, ridge penalty, mathematical budget, and exact checks. All five arms start with the first eight edits at generation one. Subsequently take the first two uniformly random edits and choose the other six as follows.

* Passive always takes the next six random edits.
* Exploit takes the six highest predicted by the learned weights, as in 6A.
* Static maximizes feature diversity within this batch only. It resets the design matrix to the ridge prior before choosing each batch. It still fits the editor on all collected rewards.
* Coverage maximizes diversity relative to the cumulative design matrix at the start of that generation. It needs past features but does not consult past edit rewards to choose examples. Its *deployed* predictions use the full reward history, as in every arm.
* Focused applies the coverage calculation among the 31 highest predicted remaining edits. It uses past outcomes and feature coverage to collect further evidence.

The diversity calculation greedily maximizes the log determinant gain for centered ridge regression. With n chosen feature vectors of mean m, the next vector x updates the centered scatter by n/(n+1) times the outer product of x−m with itself. Maximize the squared length of x−m under the inverse regularized scatter, updating the inverse after each pick. This is a model-based measure of information. It is not a guarantee of useful learning. All training choices for one generation precede its model update. Arithmetic costs differ. The mathematical evaluation budget remains matched.

Assess frozen editors from G1, G2, G4 and G8. Every assessment uses the top eight predicted edits. Only G8 tests are confirmatory within this follow-up. Compare focused to passive, coverage, static and exploit. Compare coverage to passive and static. Each of six comparisons requires a positive paired difference on both widths and a positive lower endpoint of a two-sided 99.1667% interval from 20,000 whole-run bootstrap resamples. Credit the outcome-guided collection policy only if all four focused comparisons pass. Credit accumulation of feature coverage only if both coverage comparisons pass. No pooled analysis with 6A, no joint correction across studies. Scores against the other methods and the graph test are descriptive.
