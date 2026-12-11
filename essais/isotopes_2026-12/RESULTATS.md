# Results of the pre-specified trial of the isotope procedure

Protocol: `PROTOCOLE.md`, frozen and pushed with the tag `essai-isotopes-2026-12` before the trial ran. Procedure, scorers
and generator unchanged since (hashes in `EMPREINTES.sha256`). No name corrected by hand.

## Primary criterion — 40 simulated maps never seen (F3, seeds 8101–8140)

Run on 11 December 2026. Raw results, one line per map: `resultats_principal.jsonl`.

| quantity | result | 95 % Wilson interval |
|---|---|---|
| **masses right, true isotope peaks Z ≤ 5** | **642 of 683 (94.0 %)** | **92.0–95.5 %** |
| charges right | 1015 of 1020 (99.5 %) | |
| masses right, Z = 6 to 8 (no threshold) | 113 of 337 (33.5 %) | |
| maps with every mass up to boron right | 19 of 40 | |
| maps where the chain stopped | 0 of 40 | |

**Criterion met**: 94.0 % ≥ 85 % and lower bound 92.0 % ≥ 80 %.

Most frequent errors up to boron: ⁸He named ⁶He (11), ³H named ²H (4), ²H named ³H (3), ²H named ¹H (3), ¹H named ²H (2),
⁸B named ¹⁰B (2), ⁶He named ⁴He (2). For C, N, O, masses are mostly wrong (33.5 %): there the generator draws the most
abundant isotope on the neutron-rich side of the stable one, against the naming rule — the limit of the rule, not of the
segmentation.

These maps come from the author's own generator: this result tests the procedure under its assumptions. The secondary
criterion, on real published maps, tests them.

## Secondary criterion — real published maps never seen

Truth files written blind and committed (`reel/`, commit 054c562) before the run; FARCOS dropped before reading (no
isotope named, digitisation not faithful). Three maps kept: the minimum for a conclusive criterion. Run on 11 December
2026; raw results: `resultats_secondaire.jsonl`.

| map | isotopes right | details (true → named) |
|---|---|---|
| HiRA10, Fig. 3 | 3 of 4 | ¹H, ²H, ³H right; ⁴He → ⁸He |
| CHIMERA, Fig. 3 | 1 of 5 | ⁴He → ³He; ⁷Li named ⁷Li but farther than half a spacing from the authors' point; ⁷Be right; ¹¹B → ¹²B; ¹³C → ¹²C |
| GARFIELD + RCo, Fig. 14 | 0 of 2 | ⁷Be → ⁹Be, ⁹Be → ¹⁰Be |
| **pooled** | **4 of 11 (36 %)** | **95 % Wilson interval 15–65 %** |

**Criterion not met** (threshold 75 %).

What the failures show: the charges were right on all three maps; the masses were shifted. On GARFIELD the ⁷Be/⁹Be pair
was named one isotope too high, the same error as Dudouet 2013 Fig. 4 before the population criterion; on HiRA10 the ⁴He
line, alone in its charge on this panel, was named ⁸He; on CHIMERA, a low-resolution figure, masses moved in both
directions. On real figures, the rule that names isotopes from the most intense peak and the valley of stability does not
yet carry over: the isotope step remains an aid whose names must be checked, and corrected by hand where needed.

## Conclusion

On the author's simulated maps, the procedure names the isotopes up to boron right 94 % of the time (criterion met). On
three real published figures never seen, 4 of 11 named isotopes were right (criterion not met). The procedure is not
changed to pass the trial; this result is published as it is.
