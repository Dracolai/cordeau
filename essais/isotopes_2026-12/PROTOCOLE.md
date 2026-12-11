# Pre-specified trial of the isotope procedure (December 2026)

Written and frozen **before** any of the maps below is read by Cordeau. The frozen files are listed with their SHA-256 in
`EMPREINTES.sha256`; this file, those hashes and the git tag `essai-isotopes-2026-12` are pushed to the public repository
before the trial runs, which dates them. Every result is published, whatever it is.

## Question

Does the isotope procedure of `dee_id/auteur.py` (charges counted from two labels, isotope peaks fitted in each charge,
names given from the most intense peak and the valley of stability, population rules) name the isotopes right on maps it
has never seen?

## Frozen procedure

`dee_id/auteur.py`, `dee_id/moteur.py` and the frozen engine `moteur/` at the tagged commit. No parameter is changed during
the trial. No name is corrected by hand.

## Primary criterion — simulated maps never seen

- **Maps.** 40 maps of family F3 (Si–Si, resolved isotopes up to Z = 5), seeds **8101 to 8140**, drawn with
  `generateur/generateur.py` (the frozen generator v2 of the simulated bench, which also records the true (Z, A) of every
  cell). These seeds were never drawn before.
- **Labels.** Two, placed as a user would (rule written in `note_simule.py`): helium (or the lightest element) and the
  heaviest element that has a line.
- **Score.** `note_simule.py`: every displayed line that carries a clear true nucleus (≥ 60 % of the counts of its cells),
  the most populated line of that nucleus only. Primary quantity: masses right among the true isotope peaks with Z ≤ 5,
  pooled over the 40 maps. A map where the chain stops counts its true peaks as wrong.
- **Success** if the pooled proportion is **≥ 85 %** and its 95 % Wilson lower bound is **≥ 80 %**.
  (For reference only: 321 of 340, 94 %, on 20 F3 maps already seen during development.)
- Reported as well, without threshold: charges right; masses for Z = 6 to 8.

The simulated maps are drawn by the author's generator, whose isotope yields put the most abundant isotope near the
stable one: this criterion tests the procedure, not that assumption. The secondary criterion does.

## Secondary criterion — real published maps never seen

- **Maps.** Figures of published articles that show ΔE–E maps with isotopes the authors name, and that Cordeau has never
  read: HiRA10 (Dell'Aquila *et al.*, arXiv:1902.07210, Fig. 3); CHIMERA (Le Neindre *et al.*, arXiv:nucl-ex/0112010,
  Fig. 3); GARFIELD + RCo (Bruno *et al.*, arXiv:1309.5464, Fig. 14); FARCOS (Pagano *et al.*, EPJ Web Conf. 88, 00013,
  Fig. 2).
- **Truth, written before reading.** For each figure, a person or program that does not run Cordeau digitises the map,
  compares the digitised map with the figure, and writes `reel/<map>.json`: telescope settings, two charge labels (the
  lowest and the highest charge whose element the article names), and every isotope the article names, each with a point
  on its ridge. These files and their hashes are committed before the trial runs. A figure whose digitisation does not
  match the original is dropped at that stage, before any reading, and reported as dropped; it is not replaced.
- **Score.** `note_reel.py`: an isotope is right when the nucleus named nearest to its point in the same charge has the
  same (Z, A) and lies within half an isotope spacing.
- **Success** if, pooled over the maps kept, **≥ 75 %** of the isotopes are right. With fewer than 3 maps kept, the
  secondary criterion is declared not conclusive.

## What is reported

The pooled proportions with their 95 % Wilson intervals, the result map by map, the failures, and whether each criterion
is met. Results go to `RESULTATS.md` in this folder, committed after the run. A failure is published as a failure; the
procedure is not changed to pass the trial.
