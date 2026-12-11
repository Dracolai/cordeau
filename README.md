# Cordeau — ΔE–E map reader

*by Antonin Valente (Academia Valente)*

Cordeau straightens the lines of a ΔE–E particle-identification map **with no grid and no known gain**, and names them.
From the map alone it proposes a first name, right to within a few units. Give it **one or two labels** (a beam spot,
a line you recognise) and it counts the other lines from there, flagging each name as *guaranteed* or not.
(*Cordeau* is the chalk line that masons snap to draw a straight line.)

This repository holds the frozen engine of the paper, a small calling layer, a command line, an app, and the site.
The site and the app are available in English, French, Italian, Russian, Chinese, Japanese and Korean.

> A. Valente, *Straightening ΔE–E maps with no grid and no known gain: what one map fixes of its charges, and what one
> or two labels add.* Preprint in preparation.

## Try it

```
pip install -r requirements.txt
python -m dee_id app
```

The app opens in your browser; the computation runs on your machine. Pick one of the ten test maps: five real ones rebuilt from published figures or open data (FAZIA ¹²C+¹²C;
MUGAST; CSHINE Si–Si and Si–CsI; EUCLIDES — sources and licences in `exemples/LICENCES.md`), four simulated ones and a synthetic map of principle. Read it, switch to the straightened view, then click a
line and say which element it is. With two labels every nucleus is named and laid out on an N–Z chart. Drop several files at once
to read them as a batch and download a summary table.

The same app also runs with nothing installed, on the project site: there the engine runs inside the page (Pyodide),
so the map never leaves your computer. A reading takes about 20 seconds locally and about a minute in the browser.
The two readings can differ. The browser's arithmetic differs from the local one in its last digits, and the frozen reader
settles some exact ties by them. The local install is the reference: it reproduces the frozen outputs.

## Command line and Python

```
python -m dee_id lit exemples/cshine_sisi.csv --type SiSi --d1 65 --d2 1500 \
    --etiquette 5.3,1.85,1 --etiquette 24.3,3.45,2
```

Several maps in one go, with a summary table (`resume.csv`):

```
python -m dee_id lot maps/*.csv --type SiSi --d1 300 --d2 500 --sortie results
```

A map is a text file with columns `x, y, counts` (residual energy, energy loss; any units). A label is `x,y,Z`:
a point of the map and the charge of the line it sits on.

```python
from dee_id import moteur
r = moteur.identifie(x, y, counts, annonce=dict(type='SiSi', d1=300, d2=500), etiquettes=[(x1, y1, 6)])
r['chaine']['Z0']          # first name from the map alone (declared width: ±4)
r['comptage']['lignes']    # counted names; 'sur' is the "guaranteed" flag
r['controle']['resume']    # control values: line width, separation, straightness
```

## Control plots

Once a map is straightened, the app shows four control plots and their values: the projection of the straightened
coordinate with a Gaussian fit on each line, the width σ of each line in charge units, the separation of neighbouring
lines (figure of merit, FoM), and the straightness of each line along the map. The fits describe the core of each peak;
tails are not modelled.

## Call for data

Cordeau was judged on few real maps. We are looking for real ΔE–E maps from any telescope. Conditions: the data are
open and shareable under the MIT licence, and weigh less than 500 MB. Open an issue to propose data; the improvements
they lead to are integrated into the project, and the contribution is credited.

## What to expect

| question | simulated maps | real published figures |
|---|---|---|
| first name within ±4, no label | about 97 % (two series fixed in advance) | 5 of 12 (95 % interval 19–68 %) |
| first name exactly right, no label | about 30 % | not the claim: use a label |
| a guaranteed name is wrong, two labels | 0 of 1003 maps | 0 of 17 names (one or two labels), small sample |
| a guaranteed name is wrong, one label | 10 of 1017 maps | counted with the line above |

It fails today when a map resolves isotopes (isotope lines can be counted as elements) and when one element makes a very
dense band (the band can split). A label is assumed to be true. Guarantees concern element names only. With two labels, the app applies
a two-step procedure. Charges first: they are counted in succession from the labels, with no charge missing in between, and every peak of the
projection is attached to its charge. Isotopes next: in each charge, the projection is fitted with one peak per isotope (Gaussians, or Gaussians
with a tail when the fit error is lower); the most intense peak is the most stable isotope, and the others are placed from it on the nuclei that
exist. At equal spacing, the reading whose counts lie closest to the valley (N = Z up to neon) is preferred, and a nucleus whose
neighbours on the chart are populated is searched again. Every line gets a name, shown on an N–Z chart. On 40 simulated maps already
seen, 1065 of 1085 lines got the right charge and 361 of 396 nuclei up to boron the right mass. The masses are assigned by these rules;
the procedure carries no guarantee.

You keep the last word: every name can be corrected by hand, isotope by isotope (click a nucleus on the N–Z chart, a peak of a charge,
or a line of the map, and give its mass); "search further" tries every existing nucleus in a charge where a peak was missed; a small
toolbar on the map zooms on a selection and moves the map.

## Why you can check it

- `moteur/` is byte-for-byte the code of archives that were frozen and hashed before each trial
  ([`moteur/PROVENANCE.md`](moteur/PROVENANCE.md), `moteur/EMPREINTES.sha256`).
- `python tests/test_regression.py` replays a public simulated map and compares 61 outputs of the frozen engine with the
  recorded ones. The 42 outputs frozen for the paper's fourth blind test are on a map rebuilt from a published figure that is
  not redistributed; they are checked when that map is available (`CORDEAU_CARTES_INTERNES`).

## Layout

| folder | content |
|---|---|
| `moteur/` | the frozen engine (comments in French, as frozen) |
| `dee_id/` | calling layer, command line, local app server |
| `docs/` | the site and the app (GitHub Pages) |
| `exemples/` | the ten test maps, with their labels, sources and licences (`LICENCES.md`) |
| `tests/` | the regression test and its expected values |

## Licence and citation

Code under the MIT licence (see `LICENSE`). Please cite with `CITATION.cff`. The real test maps keep their own licence
(CC BY 4.0) and must be cited as given in `exemples/LICENCES.md`.
