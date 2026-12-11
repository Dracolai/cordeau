# Where the engine comes from

Every file in this folder is byte-for-byte a file of an archive that was frozen, and whose SHA-256 was written in the
project log, before the trial that tested it. Nothing here was edited for this release.

| files | frozen archive | SHA-256 of the archive |
|---|---|---|
| `scripts/fonction.py`, `physique.py`, `bas_energie_outils.py`, `references/onze_etapes.py`, `references/outils_cartes.py`, `references/nommage_sicsi.py` | `chaine_v7a_2026-10-28.tar.gz` (reading, straightening, first name) | `104c828bb0ceeb7130335e04bfac0eb355841531c9730e861463a52765fd6303` |
| `scripts/simulation/lance_chaine.py` | `generateur_banc_simule_v2_2026-10-24.tar.gz` | `f951c583d16ff112479148e2230fb506887c7dbedc39558d6979ba6d45c8c0b6` |
| `ancres/v13/banc.py`, `pics.py`, `redressement.py`, `ancres/v13bis/comptage_bis.py` | `v13bis_balise_2026-11-14.tar.gz` (one-label count) | `7a459a3545d1443d796a1d80dd328da1c4ea7917b3753274a52c7ed5312f3c4b` |
| `ancres/v14/dp.py` | `v14_deux_balises_2026-11-14.tar.gz` (two-label count) | `22a913de435116a2e904b56ca06cdc65f6cf0984bf7c073c979d8801c507ef46` |
| `scripts/cache/tables_si.npz` | range tables of ions in silicon, computed once with the CATIMA library (GSI) by `scripts/tables_parcours.py` (same archive as the chain; needs `pycatima` only to rebuild the tables) | see `EMPREINTES.sha256` |

Check the files: `cd moteur && shasum -a 256 -c EMPREINTES.sha256`.

## What is not here, and why

The frozen archives also contain the development bench: scripts that list in-house maps, and scripts tied to data that are
not public. They are not needed to read a map and are not distributed. Five short functions of that bench are needed to call
the engine; they are transcribed in `dee_id/moteur.py`, each with the name of its original:

| in `dee_id/moteur.py` | original |
|---|---|
| `met_en_cases`, `ecrit` | `campagne_reel_these.ecrit` (binning rule: step = 99.9 % quantile / 512) |
| `position` | `campagne_aveugle.position` (where a label falls in the straightened coordinate) |
| `_nomme_une` | `campagne_v13bis.nomme_bis` (one label; threshold 28) |
| `_nomme_deux` | `campagne_v14.nommer` and the compatibility rule of `campagne_aveugle.procedes` (two labels; thresholds 8, 20, 10) |

`tests/test_regression.py` checks that this calling layer gives back the outputs frozen for the fourth blind test of the
paper, starting from the raw public map: the binned map, three output files of the chain (SHA-256), and the names and
"guaranteed" flags of the 8 one-label and 28 two-label runs.

The comments and messages of the engine are in French, as they were when the code was frozen. Some comments mention maps
that are not public; no such data is included or needed.
