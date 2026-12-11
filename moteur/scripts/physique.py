"""Perte d'énergie dans le silicium à partir des tables de parcours (cache/tables_si.npz, voir tables_parcours.py)."""
import os
import numpy as np

ELEMENTS = ['n', 'H', 'He', 'Li', 'Be', 'B', 'C', 'N', 'O', 'F', 'Ne', 'Na', 'Mg', 'Al', 'Si', 'P', 'S', 'Cl', 'Ar', 'K', 'Ca',
            'Sc', 'Ti', 'V', 'Cr', 'Mn', 'Fe', 'Co', 'Ni', 'Cu', 'Zn', 'Ga', 'Ge', 'As', 'Se', 'Br', 'Kr', 'Rb', 'Sr', 'Y', 'Zr',
            'Nb', 'Mo', 'Tc', 'Ru', 'Rh', 'Pd', 'Ag', 'Cd', 'In', 'Sn', 'Sb', 'Te', 'I', 'Xe', 'Cs', 'Ba', 'La', 'Ce', 'Pr', 'Nd']

_T = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache', 'tables_si.npz'))
_LOG = {k: (np.log(v[:, 0]), np.log(v[:, 1])) for k, v in _T.items()}
_ISOTOPES = {}
for _k in _LOG:
    if not all(p_.isdigit() for p_ in _k.split('_')):
        continue
    _ISOTOPES.setdefault(int(_k.split('_')[0]), []).append(int(_k.split('_')[1]))


def _table(Z, A):
    """Table de l'isotope (Z, A), ou, pour une masse non entière A (masse moyenne d'une ligne où les isotopes se
    confondent, v5), celle de l'isotope voisin A₀ et le facteur f = A/A₀ : à vitesse égale, le parcours d'ions de même Z
    est proportionnel à leur masse, d'où E_A(R) = f·E_A₀(R/f) et R_A(E) = f·R_A₀(E/f)."""
    if isinstance(A, str):                                  # autres particules (π, μ, K : étape 11)
        return _LOG[f'{Z}_{A}'], 1.0
    if float(A) == int(A) and f'{Z}_{int(A)}' in _LOG:
        return _LOG[f'{Z}_{int(A)}'], 1.0
    A0 = min(_ISOTOPES[int(Z)], key=lambda a: abs(a - A))
    return _LOG[f'{Z}_{A0}'], float(A) / A0


def parcours(Z, A, E):
    """Parcours (µm) d'un ion (Z, A) d'énergie E (MeV) dans le silicium."""
    (lE, lR), f = _table(Z, A)
    return f * np.exp(np.interp(np.log(np.maximum(np.asarray(E) / f, 1e-6)), lE, lR))


def energie(Z, A, R):
    """Énergie (MeV) d'un ion (Z, A) de parcours R (µm) dans le silicium."""
    (lE, lR), f = _table(Z, A)
    return f * np.exp(np.interp(np.log(np.maximum(np.asarray(R) / f, 1e-6)), lR, lE))


def perte(Z, A, E_res, d1):
    """ΔE (MeV) déposée dans d1 µm de Si par un ion qui en ressort avec l'énergie E_res (MeV)."""
    return energie(Z, A, parcours(Z, A, E_res) + d1) - E_res


def existe(Z, A):
    return f'{Z}_{A}' in _LOG
