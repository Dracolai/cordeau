"""La fonction de redressement.

Famille de courbes (une courbe par valeur de c = ordonnée à l'origine) :
    X = x − x0,  C = λ·(c − y0)
    y = y0 + ( [X^m + C^m + ξ·C^s·X^ν]^(1/m) − X ) / λ
Pour ξ = 0, x0 = y0 = 0 : « p-hyperbole » (x + λy)^m − x^m = (λc)^m, famille auto-similaire par homothétie.
Le terme ξ·C^s·X^ν est une petite correction ; il s'annule sur l'axe x = x0, donc c reste l'ordonnée à l'origine.

La coordonnée redressée u(x, y) est la valeur de c dont la courbe passe par (x, y) : u est constante le long de chaque courbe.
"""
import numpy as np

NOMS = ['lambda', 'm', 'x0', 'y0', 'xi', 's', 'nu']


def courbe(x, c, th):
    lam, m, x0, y0, xi, s, nu = th
    X = np.maximum(x - x0, 0.0)
    C = lam * np.maximum(c - y0, 1e-9)
    # ξ est exprimé avec des échelles de 1000 pour garder des paramètres d'ordre 1
    corr = xi * 1e-3 * (C / 1000) ** s * 1000 ** m * (X / 1000) ** nu
    return y0 + ((X ** m + C ** m + corr) ** (1 / m) - X) / lam


def redresse(x, y, th, cmax=6000.0, iterations=60):
    """u(x, y) : inversion de courbe(x, c) = y par dichotomie (courbe est croissante en c)."""
    lo = np.full(np.shape(x), th[3] + 1e-6)
    hi = np.full(np.shape(x), cmax)
    for _ in range(iterations):
        mid = 0.5 * (lo + hi)
        trop_haut = courbe(x, mid, th) > y
        hi = np.where(trop_haut, mid, hi)
        lo = np.where(trop_haut, lo, mid)
    return 0.5 * (lo + hi)


def coefficient_xi_reel(th):
    """ξ réel dans y = y0 + ([X^m + C^m + ξ C^s X^ν]^(1/m) − X)/λ (sans les échelles internes)."""
    lam, m, x0, y0, xi, s, nu = th
    return xi * 1e-3 * 1000 ** (m - s - nu)
