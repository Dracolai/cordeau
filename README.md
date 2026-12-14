<p align="center">
  <img src="docs/img/cordeau.svg" width="112" alt="Cordeau: curved ΔE–E lines straightened, one held taut between two stakes">
</p>

<h1 align="center">Cordeau</h1>

<p align="center">
  <b>One ΔE–E map in. Straight lines, counted charges, and every isotope named on an N–Z chart.</b><br>
  No hand-drawn grid. No known gain. Two labels.
</p>

<p align="center">
  <a href="https://dracolai.github.io/cordeau/app/"><img alt="Open the app" src="https://img.shields.io/badge/open%20the%20app-in%20your%20browser-e5b84b?style=for-the-badge"></a>
  <a href="https://dracolai.github.io/cordeau/"><img alt="Site" src="https://img.shields.io/badge/site-7%20languages-1f4e79?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="https://github.com/Dracolai/cordeau/actions/workflows/tests.yml"><img alt="Regression test" src="https://github.com/Dracolai/cordeau/actions/workflows/tests.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="Licence: MIT" src="https://img.shields.io/badge/licence-MIT-2e7d4f"></a>
  <img alt="Python ≥ 3.10" src="https://img.shields.io/badge/python-%E2%89%A5%203.10-21918c">
  <a href="https://doi.org/10.5281/zenodo.25100769"><img alt="DOI" src="https://zenodo.org/badge/DOI/10.5281/zenodo.25100769.svg"></a>
</p>

<p align="center">
  <a href="https://dracolai.github.io/cordeau/app/"><img src="docs/img/app.png" width="100%" alt="The Cordeau app reading a CSHINE Si–Si map: straightened map with named nuclei, toolbar, N–Z chart"></a>
</p>

---

In a ΔE–E telescope every element draws one curved line, and every isotope a thinner line inside it. Reading such a
map usually means drawing an identification grid by hand, telescope by telescope. **Cordeau reads the map itself.**

| | |
|---|---|
| 📐 **Straightens** | It follows the ridges, fits the single curve shared by all the lines, and unbends the whole map. Every line becomes a flat band. No grid, no gain, no calibration needed. |
| 🔢 **Counts the charges** | Click one or two lines you know. From there it counts the others, and marks a name *sure* only when its margin is large enough; otherwise it abstains on that line. |
| ⚛️ **Names the isotopes** | Inside each charge it fits the isotope peaks, names them from the most intense and the valley of stability, and lays every nucleus out on an N–Z chart. |
| ✏️ **You keep the last word** | Any name can be corrected by hand, isotope by isotope. A small toolbar zooms on a selection and moves the map, so that a label lands on the right line. |

<table>
<tr>
<td width="50%"><img src="docs/img/carte_finale.png" alt="Final map: each cell of the map in the colour of its nucleus"><br><sub><b>Final map</b> — every cell in the colour of its nucleus (synthetic map of principle, H to Ne).</sub></td>
<td width="50%"><img src="docs/img/carte_nz.png" alt="N–Z chart of the nuclei named on the map of principle"><br><sub><b>N–Z chart</b> — anchors ringed, nuclei expected from their neighbours dashed.</sub></td>
</tr>
</table>

<p align="center"><img src="docs/img/pics.png" width="100%" alt="Isotope peaks fitted inside each charge of the CSHINE Si–Si map"><br>
<sub><b>Peaks in each charge</b> — the projection of each charge, its fitted peaks and their names (CSHINE Si–Si, ⁸⁶Kr+¹²⁴Sn, open data).</sub></p>

## Get started

**In your browser, nothing to install** — [open the app](https://dracolai.github.io/cordeau/app/), pick one of the ten
test maps or drop your own file. The engine runs inside the page: the map never leaves your computer.

**On your machine** — a reading takes about 20 seconds instead of a minute.

```bash
pip install git+https://github.com/Dracolai/cordeau
cordeau app                      # opens the same app, computed locally
```

**From the command line**

```bash
cordeau lit map.csv --type SiSi --d1 65 --d2 1500 \
    --etiquette 5.3,1.85,1 --etiquette 24.3,3.45,2     # a label is x,y,Z
cordeau lot maps/*.csv --type SiSi --d1 300 --d2 500 --sortie results   # a batch, with a summary table
```

A map is a text file with columns `x, y, counts` (residual energy, energy loss, any units); two columns, one line per
event, also work.

**From Python**

```python
from dee_id import moteur
r = moteur.identifie(x, y, counts, annonce=dict(type='SiSi', d1=300, d2=500), etiquettes=[(x1, y1, 2), (x2, y2, 8)])
r['chaine']['Z0']           # first charge from the map alone (declared width ±4)
r['comptage']['lignes']     # counted charges; 'sur' marks a sure name
r['isotopes']['lignes']     # every nucleus: Z, A, counts, how it was named
```

From a clone of the repository, `pip install -r requirements.txt` then `python -m dee_id app` does the same with the
exact library versions of the regression test.

## How to use it: two correct labels

Cordeau does two things, which do not deserve the same trust.

- **What it aims to guarantee: the straightening.** Every line turned into a flat band, by the same rule on every map, with
  no grid and no gain. It is the core of the tool and the part we keep improving. Check it in the straightened view; the
  **Diagnostic** button of the app shows where it fails.
- **What it does not guarantee: automatic naming.** The name proposed from the map alone is a first guess (±4 for the first
  line); it fails in particular when isotope lines are taken for elements.
- **Your part: two charge labels, placed correctly.** Click two lines whose element you know for certain, well apart (for
  example He and C), and give their charge Z — only the charge, no mass. This is the step that matters: one wrong label
  shifts every name. With two correct labels the charges are counted and the isotopes are named inside each charge by
  stated rules; check them all the same, and correct any name by hand.
- **Unusual cases.** Some beams break the rules by which isotopes are named: with a ⁴⁸Ca beam, the most intense isotopes of
  the elements near the beam are neutron-rich, not the most stable ones. In those charges, fix one mass by hand.

## What to expect

| | simulated maps | real published maps |
|---|---|---|
| first charge within ±4, no label | 97.7 % of 349 maps fixed in advance | 5 of 12 unseen figures |
| a *sure* name is wrong, two labels | 0 of 1003 maps | 0 of 17 sure labels on five unseen maps (one or two labels) |
| a *sure* name is wrong, one label | 10 of 1017 maps | — |
| isotope masses right, **pre-specified trial** | **642 of 683** up to boron on 40 new maps (94 %, criterion met) | **4 of 11** on three unseen published figures (36 %, criterion not met) |

The simulated results assume exact labels and the author's own generator. The map alone often fails on real figures
when isotope lines are counted as elements: use a label. The isotope step is a rule-based procedure: its
[pre-specified trial](essais/isotopes_2026-12/RESULTATS.md) met its criterion on simulated maps and failed it on real
figures, where the charges were right but the masses often shifted. **On real data, treat the isotope names as an aid to
check** — every name stays editable by hand.

**Since 0.4.0 — Si–CsI line starts.** In CsI light the start of the lines can be steep enough for the fitted shape to
miss it, so that the straightened lines bend and cross there (the FAZIA ¹²C+¹²C map of the app was such a case). A
correction (v21, `dee_id/redressement_v21.py`) now follows every line inside the straightened map and removes its drift,
for Si–CsI maps only, and only when the lines drift and the tracking is consistent; otherwise nothing changes. It was
adopted after a pre-specified trial on two new simulated series: on 44 broken maps, 28 brought below 0.3 line spacing
(median drift 0.82 → 0.16), 149 of 150 maps not degraded, and no additional wrong *sure* name. The **Diagnostic** button
of the app says whether it was applied to your map. The first charge (±4) and Si–Si maps are unchanged.

## Ten test maps

| | |
|---|---|
| **Real, open (CC BY 4.0)** | FAZIA ¹²C+¹²C (Guo 2026) · MUGAST (Girard-Alcindor 2023) · CSHINE Si–Si and Si–CsI, ⁸⁶Kr+¹²⁴Sn · EUCLIDES, ⁶Li+²⁰⁹Bi |
| **Synthetic** | a map of principle, H to Ne, every isotope populated |
| **Simulated** | four maps from the frozen generator, one of them with resolved isotopes |

Sources, licences and the changes made: [`exemples/LICENCES.md`](exemples/LICENCES.md).

## Why you can check it

- **Frozen engine.** `moteur/` is byte-for-byte the code of archives frozen and hashed before each trial
  ([`moteur/PROVENANCE.md`](moteur/PROVENANCE.md), `moteur/EMPREINTES.sha256`).
- **Regression test.** `python tests/test_regression.py` replays a public simulated map and compares 61 outputs of the
  frozen engine with the recorded ones; it runs on every push. The outputs are recorded per platform: the engine makes
  some discrete choices on the last digits of its arithmetic, so another processor can give other counts on the same map. The 42 outputs frozen for the paper's fourth blind test
  are on a map rebuilt from a figure that is not redistributed; they are checked when that map is available.
- **Failures published.** The numbers above include the failures, and the paper states what was tuned on maps that
  cannot be published.
- **Companion deposit.** The version history, the pre-specified protocols, the bench results with their seeds and the
  public frozen archives are on Zenodo: [doi:10.5281/zenodo.25103700](https://doi.org/10.5281/zenodo.25103700).

## Call for data and collaborations

Cordeau was judged on few real maps. If you have real ΔE–E maps from any telescope, open and shareable, under 500 MB,
[open an issue](https://github.com/Dracolai/cordeau/issues/new): the improvements they lead to go into the project, and
your contribution is credited. For a presentation of this work, a seminar or a collaboration, get in touch through
[valenteanalysis.com](https://valenteanalysis.com).

## Why “Cordeau”

A *cordeau* is the mason's line, pulled taut between two stakes to draw a straight line; *tiré au cordeau* means
perfectly straight. Your two labels are the stakes. [The story of the name](https://dracolai.github.io/cordeau/histoire.html).

## Citation and licence

> A. Valente, *Cordeau: straightening ΔE–E maps without a grid, counting their charges from one or two labels, and naming their isotopes by stated rules.* Preprint in preparation.
>
> A. Valente, *Cordeau* 0.4.0 (software), Zenodo, 2026. [doi:10.5281/zenodo.25138344](https://doi.org/10.5281/zenodo.25138344)

Please cite with [`CITATION.cff`](CITATION.cff). The DOI [10.5281/zenodo.25100769](https://doi.org/10.5281/zenodo.25100769) always points to the latest version. Code under the [MIT licence](LICENSE); the real test maps keep their
CC BY 4.0 licence and must be cited as given in `exemples/LICENCES.md`.

<details>
<summary>Layout of the repository</summary>

| folder | content |
|---|---|
| `moteur/` | the frozen engine (comments in French, as frozen) |
| `dee_id/` | calling layer, isotope procedure (`auteur.py`), command line, local app server |
| `docs/` | the site and the app (GitHub Pages) |
| `exemples/` | the ten test maps, with their labels, sources and licences |
| `tests/` | the regression test and its expected values |
| `outils/` | site builder, map-of-principle generator |

</details>

<p align="center"><sub>by Antonin Valente · Academia Valente · <a href="https://dracolai.github.io/cordeau/">dracolai.github.io/cordeau</a></sub></p>
