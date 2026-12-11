"""Carte de principe : une carte ΔE–E synthétique et propre, pour éprouver le procédé de bout en bout.

De l'hydrogène au néon, les isotopes sont peuplés sans trou autour de la vallée de stabilité (le plus stable est le plus
abondant ; les noyaux qui n'existent pas, ⁵He, ⁵Li, ⁸Be, ⁹B, ¹⁶F…, sont absents). Les pertes d'énergie viennent des tables de
parcours du moteur (silicium, premier étage de 300 µm), avec une résolution de détecteur modeste. Ce n'est pas une mesure :
c'est le cas d'école. La vérité (liste des noyaux, étiquettes) est écrite à côté.
Usage : python outils/carte_de_principe.py   →   exemples/carte_principe.csv, exemples/carte_principe.json"""
import os
import sys
import json
import numpy as np

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ICI, 'moteur', 'scripts')); sys.path.insert(0, ICI)
import physique as P
from dee_id.auteur import STABLE, EXISTENT

D1, GRAINE, NCASES = 300.0, 20261210, 512
rng = np.random.default_rng(GRAINE); X, Y, noyaux = [], [], []
for Z in range(1, 11):
    st = STABLE[Z]
    for A in EXISTENT[Z]:
        poids = np.exp(-0.5 * ((A - st) / 1.1) ** 2)            # peuplement : centré sur le plus stable, décroissant de part et d'autre
        n = int(60000 * poids / Z ** 0.7)
        if n < 60 or not P.existe(Z, A):
            continue
        emax = 30.0 * A                                         # énergie résiduelle jusqu'à 30 MeV par nucléon
        er = rng.uniform(0.02 * emax, emax, n); de = np.array([P.perte(Z, A, float(e), D1) for e in np.linspace(0.02 * emax, emax, 400)])
        de = np.interp(er, np.linspace(0.02 * emax, emax, 400), de)
        X.append(er * (1 + 0.004 * rng.normal(size=n))); Y.append(de * (1 + 0.006 * rng.normal(size=n)) + 0.05 * rng.normal(size=n)); noyaux.append((Z, A, n))
x = np.concatenate(X); y = np.concatenate(Y); ok = (x > 0) & (y > 0); x, y = x[ok], y[ok]
gx = 4000.0 / np.quantile(x, 0.9995); gy = 4000.0 / np.quantile(y, 0.9995)                # canaux : la carte tient dans 4096 × 4096
H, ex, ey = np.histogram2d(x * gx, y * gy, bins=NCASES, range=[[0, 4096], [0, 4096]]); ix, iy = np.nonzero(H)
cx = 0.5 * (ex[1:] + ex[:-1]); cy = 0.5 * (ey[1:] + ey[:-1])
np.savetxt(os.path.join(ICI, 'exemples', 'carte_principe.csv'), np.c_[cx[ix], cy[iy], H[ix, iy]], delimiter=',', header='x,y,n', comments='', fmt='%.6g')
etiquettes = []
for Z in (2, 3, 4, 5, 6, 8, 10):                                # une étiquette par élément, au milieu de la ligne de son isotope le plus stable
    A = STABLE[Z]; er = 12.0 * A; k = (int(np.argmin(np.abs(cx - er * gx))), int(np.argmin(np.abs(cy - P.perte(Z, A, er, D1) * gy))))
    etiquettes.append(dict(etiquette=['', 'H', 'He', 'Li', 'Be', 'B', 'C', 'N', 'O', 'F', 'Ne'][Z], Z=Z, x=float(cx[k[0]]), y=float(cy[k[1]])))
json.dump(dict(nom='carte_principe', source='Synthetic map of principle (outils/carte_de_principe.py, seed %d): H to Ne, isotopes populated without holes around the valley of '
               'stability, energy losses from the range tables of the engine, 300 µm silicon first stage. The labels and the isotopes listed under "verite" are the truth of the map.' % GRAINE,
               annonce=dict(type='SiSi', d1=D1, d2=5000.0, faisceau=None), pas_pixel=None, etiquettes=etiquettes,
               verite=dict(Z0=1, isotopes=['%d-%d' % (A, Z) for Z, A, n in noyaux], evenements=int(len(x)))), open(os.path.join(ICI, 'exemples', 'carte_principe.json'), 'w'), indent=1, ensure_ascii=False)
print('carte de principe : %d événements, %d noyaux, %d cases' % (len(x), len(noyaux), len(ix)))
print(' '.join('%d-%d(%d)' % (A, Z, n) for Z, A, n in noyaux))
