# Study 8H-A2. Recursion depth and saturation

## Question

How far can checked composition actually go? Can recursion reach a new directed pair of automata beyond the pairs reachable from the starting library in one step? Depth and utility are separate outcomes. There is no learning of the inference rule.

## Population

Take every one of the 512 distinct verified laws of widths two through four in the earlier [catalogue](../codes/results/fit.json.gz). These include the five leaves of the four-step pilot. Start at depth zero. This is a census of this seed set under the 8H-A rule. It does not cover all conceivable encodings or the separate library of larger maps. The previous exploratory chain, ten one-step failures on its right, and a smoke test of the first two waves (768 and 1,674 new maps) were seen before locking. This is a deterministic calculation with no sampling claims.

## Decision and stopping rule

Freeze the protocol, code and inputs locally before the full run. The fixed control tries all compatible ordered pairs of original maps, then stops. Run the recursive arm afresh. Require its first wave to reproduce the control exactly, including reasons, work and order. Subsequently use every accepted map on either side, including two derived maps. Submit a pair once, when its later parent first becomes available. Keep only the first copy of each exact width, source, target and Boolean function for future joins. Retain all successful derivations, including duplicates, for provenance. An observed map never loses eligibility when an alternative proof is found.

Stop on an empty new frontier, or just before exceeding 125,000 proposals, width 96 or the diagram limits in [symbolic.py](symbolic.py). Incomplete waves are censored. A resource stop provides lower bounds only. Claim saturation only after exhausting the frontier with no excluded proposals. Count the last empty wave. Rebuild and check all accepted maps and rejection reasons independently before accepting the calculation.

## Measurements

Record the number of attempts, invalid endpoints, missing triples, duplicate results and distinct new maps. For branching count prior frontier maps contributing to at least one new result and new maps per frontier entry. Track first discovery depth, longest possible dependency chain including later derivations, width and number of leaf occurrences in the first derivation. Profile elapsed time and count visits to substitution, shift and Boolean choice routines. Record the timing of initialization separately. No equal-time speedup hypothesis is tested. The fixed control exhausts its entire allowed space.

Count distinct width-specific problems (width, source, target), directed rule pairs ignoring width, and directed pairs of symmetry representatives. Primary usefulness requires at least one extra directed pair after the fixed control. Report separately whether any new symmetry pair appears. Also remove every original directed pair in turn, including all its leaf maps, and recompute which removed pairs can be proved at any width using the surviving leaves. Credit a recovery only through a derivation with both parents available, allowing alternative proofs. For a censored run these are recoveries through the recorded graph only.

Record a replayable deepest chain. Recheck the known width-16 pilot separately. Report any follow-up analyses as such. A longer derivation using a fixed theorem does not establish autonomous mathematical self-improvement.
