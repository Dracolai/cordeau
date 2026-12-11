# Test maps

`index.json` lists the test maps offered by the app; `LICENCES.md` gives the source and licence of each one.

- **Simulated** — `simu_sisi_a`, `simu_sisi_b` (Si–Si), `simu_sicsi` (Si–CsI) and `simu_isotopes` (Si–Si, resolved isotopes) were
  drawn with the frozen generator of the project (families F1, F2 and F3). Their `.json` files give the announced thicknesses, a few
  labels taken from the truth of the simulation, and that truth. On `simu_sisi_b` the map alone names the first line two units too
  low: a label corrects it. `simu_sisi_a` is the map of the regression test (`tests/attendu_simu_sisi_a.json`).
- **Map of principle** — `carte_principe`, H to Ne, every isotope populated around the valley of stability, built by
  `outils/carte_de_principe.py`; its truth is in its `.json` file.
- **Real** — FAZIA ¹²C+¹²C (`guo2026_fig2a`) and MUGAST (`mugast2023_fig6`), digitised from vector figures published under
  CC BY 4.0; CSHINE Si–Si and Si–CsI (`cshine_sisi`, `cshine_sicsi`) and EUCLIDES (`euclides87`), from open data of the Science
  Data Bank under CC BY 4.0. The labels in their `.json` files were placed and checked by the author.

Columns of every `.csv`: `x` (residual energy, axis units of the source), `y` (energy loss), `n` (counts, or weights read from a
colour scale, as stated in `LICENCES.md`).
