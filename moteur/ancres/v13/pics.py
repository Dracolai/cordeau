"""v13 « balise » — repérage des lignes sur la projection de la coordonnée redressée, avec un lissage adapté partout.

La chaîne gelée lisse la projection sur u avec une seule largeur et exige une proéminence fixe (0,25 en ln) : en haut de carte,
où les lignes voisines ne sont séparées que de 2,5 à 3 largeurs, elle n'en voit qu'une sur deux.
Ici : (1) on passe en t = u^0,63, coordonnée où les lignes sont à peu près équidistantes (u ∝ E(d ; Z) ∝ Z^1,59) ;
(2) l'espacement typique est le 20e centile des écarts d'un premier repérage grossier (insensible aux lignes sautées) ;
(3) lissage de 0,13 espacement — assez large pour fondre les isotopes d'un élément (écartés de 0,13 à 0,16 espacement),
assez fin pour séparer deux éléments ; (4) proéminence exigée = max(0,08 ; 3 écarts-types de Poisson du creux voisin).
La vérité n'est jamais lue ici."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

EXPOSANT = 0.63
LISSAGE = 0.13       # en espacements de ligne
PROEMINENCE = 0.08   # en ln, plancher
N_SIGMA = 3.0


def pics_adaptatifs(u, w, diag=False):
    ok = np.isfinite(u) & (u > 0) & (w > 0)
    t, ww = u[ok] ** EXPOSANT, w[ok]
    tmax = float(np.max(t[ww >= np.median(ww)])) * 1.02
    # 1) repérage grossier
    e = np.linspace(0, tmax, 2001); h, _ = np.histogram(t, bins=e, weights=ww); c = 0.5 * (e[1:] + e[:-1])
    pk, _ = find_peaks(gaussian_filter1d(np.log1p(h), 6.0), prominence=0.25, distance=6)
    if len(pk) < 4:
        return np.sort(c[pk] ** (1 / EXPOSANT)) if not diag else (np.sort(c[pk] ** (1 / EXPOSANT)), dict(espacement_t=None))
    esp = float(np.percentile(np.diff(c[pk]), 20))
    # 2) repérage fin : cases de 1/12 d'espacement, lissage de LISSAGE espacement
    db = esp / 12; e = np.arange(0, tmax + db, db); h, _ = np.histogram(t, bins=e, weights=ww); c = 0.5 * (e[1:] + e[:-1])
    sg = LISSAGE * esp / db; hs = gaussian_filter1d(h.astype(float), sg); L = np.log(hs + 0.5)
    pk, pr = find_peaks(L, prominence=PROEMINENCE, distance=max(2, int(0.45 * esp / db)))
    # seuil de Poisson : coups effectifs dans la fenêtre de lissage, au creux qui borde le pic (bases de la proéminence)
    garde = []
    for i, p, lb, rb in zip(pk, pr['prominences'], pr['left_bases'], pr['right_bases']):
        creux = max(hs[lb], hs[rb]); n_eff = max(creux * 2.5 * sg, 1.0)
        if p >= max(PROEMINENCE, N_SIGMA / np.sqrt(n_eff)):
            garde.append(i)
    mus = np.sort(c[np.array(garde, int)] ** (1 / EXPOSANT)) if garde else np.array([])
    return (mus, dict(espacement_t=esp, cases=len(c), sigma_cases=sg, bruts=len(pk))) if diag else mus
