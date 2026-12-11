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

Pending: the figures are being digitised blind, and their truth files committed, before any reading.
