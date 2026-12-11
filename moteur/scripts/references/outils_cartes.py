"""Outils communs pour analyser une carte ΔE–E numérisée (x, y, poids) :
crêtes → suivi → fonction de redressement → lignes → fins de lignes → identification de Z."""
import os
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fonction import courbe, redresse
from physique import energie

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A_EAL = lambda Z: 2.072 * Z + 2.32e-3 * Z ** 2        # masse moyenne le long de la vallée de stabilité (Charity 1998)


def charge(nom, xmax=np.inf):
    d = np.loadtxt(os.path.join(RACINE, 'donnees', 'references', nom), delimiter=',', skiprows=1)
    d = d[(d[:, 0] >= 0) & (d[:, 0] <= xmax)]
    return d[:, 0], d[:, 1], d[:, 2]


def histogramme(x, y, w, DX, DY):
    ix = np.round((x - x.min()) / DX).astype(int); iy = np.round((y - y.min()) / DY).astype(int)
    H = np.zeros((iy.max() + 1, ix.max() + 1)); np.add.at(H, (iy, ix), w)
    return H, x.min() + np.arange(H.shape[1]) * DX, y.min() + np.arange(H.shape[0]) * DY


def cretes(x, y, w, DX, DY, ymin=0.0, larg=1, lissage=1.0, prom=5.0):
    """Maxima locaux en y dans des tranches verticales de (2·larg + 1) colonnes."""
    H, xc, yc = histogramme(x, y, w, DX, DY)
    pts = []
    for j in range(larg, H.shape[1] - larg, max(1, larg + 1)):
        s = gaussian_filter1d(H[:, j - larg:j + larg + 1].sum(1), lissage)
        pk, pr = find_peaks(s, prominence=1e-9)
        # seuil propre à chaque pic (fluctuation ~ racine de sa hauteur) : les lignes faibles ne sont pas écrasées
        # par les lignes très intenses de la même colonne
        garde = pr['prominences'] > prom + 0.5 * np.sqrt(np.maximum(s[pk], 0))
        pts += [(xc[j], yc[p]) for p in pk[garde] if yc[p] > ymin]
    return np.array(pts)


def suivi(pts, tol_y, saut_x, nmin=15):
    tracks, active = [], []
    for xv in np.unique(pts[:, 0]):
        P = pts[pts[:, 0] == xv, 1]; used = np.zeros(len(P), bool); cand = []
        for ai, t in enumerate(active):
            T = np.array(tracks[t])
            yp = np.polyval(np.polyfit(T[-6:, 0], T[-6:, 1], 1), xv) if len(T) >= 3 else T[-1, 1]
            cand += [(abs(v - yp), ai, pi) for pi, v in enumerate(P) if abs(v - yp) < tol_y]
        m_ = set()
        for _, ai, pi in sorted(cand):
            if ai in m_ or used[pi]:
                continue
            m_.add(ai); used[pi] = True; tracks[active[ai]].append((xv, P[pi]))
        active = [t for ai, t in enumerate(active) if ai in m_ or xv - tracks[t][-1][0] <= saut_x]
        for pi in np.where(~used)[0]:
            tracks.append([(xv, P[pi])]); active.append(len(tracks) - 1)
    return [np.array(t) for t in tracks if len(t) >= nmin]


def ajuste(segs, th0, libres, f_scale):
    """Ajuste la famille de courbes (fonction.courbe) ; chaque segment garde sa constante c_k."""
    X = np.concatenate([t[:, 0] for t in segs]); Y = np.concatenate([t[:, 1] for t in segs])
    K = np.concatenate([np.full(len(t), i) for i, t in enumerate(segs)])
    c0 = np.array([np.median(t[:, 1] + 0.5 * t[:, 0] * np.median(Y) / np.median(X)) for t in segs])
    th0 = np.array(th0, float); libres = np.array(libres, bool)

    def r(p):
        th = th0.copy(); th[libres] = p[:libres.sum()]
        return courbe(X, p[libres.sum():][K], th) - Y
    sol = least_squares(r, np.r_[th0[libres], c0], x_scale='jac', loss='soft_l1', f_scale=f_scale, max_nfev=4000)
    th = th0.copy(); th[libres] = sol.x[:libres.sum()]
    res = courbe(X, sol.x[libres.sum():][K], th) - Y
    return th, sol.x[libres.sum():], res


def plancher(segs, deg=3):
    return np.sqrt(np.mean(np.concatenate([t[:, 1] - np.polyval(np.polyfit(t[:, 0], t[:, 1], deg), t[:, 0]) for t in segs]) ** 2))


def robuste(r):
    return 1.4826 * np.median(np.abs(r))


def courbe_c(x, c, th, champ=None):
    """Courbe de la famille, avec le champ de correction stricte éventuel (étape 6c) : la ligne de coordonnée corrigée c
    passe par u = v avec v − δ(x, v) = c (point fixe, δ petit et lisse)."""
    if champ is None:
        return courbe(x, c, th)
    x = np.atleast_1d(np.asarray(x, float)); v = np.full(x.shape, c, float) if np.ndim(c) == 0 else np.array(c, float)
    for _ in range(5):
        v = c + champ.delta(x, v)
    return courbe(x, v, th)


NB_U = 3000                     # v2 : nombre de cases de la projection sur u quand le lissage est automatique
LISSAGE_CHOISI = {}             # v2 : dernier lissage automatique (en cases) et son diagnostic, pour le journal


def suite_reguliere(m):
    """Longueur (en lignes) et nombre de sauts de la plus longue suite de pics régulièrement espacés (même règle que
    l'identification : rapport à l'espacement local dans 0,55–1,45, 1,6–2,4 ou 2,6–3,4)."""
    if len(m) < 3:
        return 0, 0
    ec = np.diff(m); pas = []
    for i_, g_ in enumerate(ec):
        q_ = g_ / np.median(ec[max(0, i_ - 3):i_ + 4])
        pas.append(1 if 0.55 < q_ < 1.45 else 2 if 1.6 < q_ < 2.4 else 3 if 2.6 < q_ < 3.4 else 0)
    coupes = [0] + [i_ + 1 for i_, p_ in enumerate(pas) if p_ == 0] + [len(m)]
    a_, b_ = max(zip(coupes[:-1], coupes[1:]), key=lambda t: t[1] - t[0])
    return b_ - a_, sum(p_ > 1 for p_ in pas[a_:b_ - 1])


def lissage_auto(u, w, umax, umin, mode='Z', prom=0.25, rmin=0.04, rmax=0.15):
    """v2 — lissage de la projection sur u choisi par les données (règle étalonnée sur le banc d'essais, étape 28).
    On balaie σ de 0,0007 à 0,007 × umax (25 valeurs). Un σ n'est admis que s'il vaut 4 à 15 % de l'espacement médian des
    pics qu'il produit (les isotopes d'un élément fusionnent, deux éléments voisins restent séparés).
      mode Z        : le σ dont la plus longue suite régulière de pics est la plus longue (moins deux par saut) ;
                      à égalité, le plus fort.
      mode isotopes : les plateaux d'au moins trois σ consécutifs au même nombre de pics ; le plus riche en pics, au milieu.
    Renvoie σ en cases (NB_U cases sur [0, umax])."""
    e = np.linspace(0, umax, NB_U + 1); h, _ = np.histogram(u, bins=e, weights=w); cu = 0.5 * (e[1:] + e[:-1]); lh = np.log1p(h)
    sig = np.geomspace(2.1, 21, 25); N, R, S = [], [], []
    for sg in sig:
        pk, _ = find_peaks(gaussian_filter1d(lh, sg), prominence=prom, distance=max(2, int(sg)))
        m = cu[pk][cu[pk] > umin]; sp = np.median(np.diff(m)) if len(m) > 2 else np.inf
        N.append(len(m)); R.append(sg * umax / NB_U / sp); n_, k_ = suite_reguliere(m); S.append(n_ - 2 * k_)
    N, R, S = np.array(N), np.array(R), np.array(S); ok = (R >= rmin) & (R <= rmax) & (N >= 3)
    if mode == 'Z':
        sc = np.where(ok, S, -1); k = int(np.max(np.where(sc == sc.max())[0]))
    else:
        best, i = None, 0
        while i < len(sig):
            j = i
            while j + 1 < len(sig) and ok[j + 1] == ok[i] and N[j + 1] == N[i]:
                j += 1
            if ok[i] and j - i >= 2 and (best is None or N[i] > N[best[0]]):
                best = (i, j)
            i = j + 1
        k = (best[0] + best[1]) // 2 if best else int(np.argmin(np.abs(np.log(np.where(np.isfinite(R) & (R > 0), R, 1e9) / 0.07))))
    LISSAGE_CHOISI.clear()
    LISSAGE_CHOISI.update(sigma_cases=float(sig[k]), sigma_u=float(sig[k] * umax / NB_U), pics=int(N[k]), rapport_espacement=float(R[k]),
                          admis=int(ok.sum()), mode=mode)
    return float(sig[k])


def lignes(x, y, w, th, umax, pas_u, DX, prom=0.25, umin=0.0, cmax=None, champ=None, lissage=3, mode='Z'):
    """Lignes = pics de la projection (log) sur u ; fin de ligne = densité tombée à 50 % de son plateau.
    champ : correction stricte δ(x, u) (étape 6c), retirée de u si elle est fournie.
    v2 : lissage='auto' choisit le lissage (lissage_auto) sur NB_U cases ; pas_u est alors ignoré."""
    u = redresse(x, y, th, cmax=cmax or 3 * umax)
    if champ is not None:
        u = u - champ.delta(x, u)
    dist = 5
    if isinstance(lissage, str) and lissage.startswith('auto'):         # 'auto' ou 'auto×f' (variante de lissage, systématiques)
        f_ = float(lissage.split('×')[1]) if '×' in lissage else 1.0
        pas_u = umax / NB_U; lissage = f_ * lissage_auto(u, w, umax, umin, mode=mode, prom=prom); dist = max(2, int(lissage))
        LISSAGE_CHOISI.update(facteur=f_, sigma_cases_applique=float(lissage), sigma_u=float(lissage * umax / NB_U))
    e = np.arange(0, umax, pas_u); h, _ = np.histogram(u, bins=e, weights=w); cu = 0.5 * (e[1:] + e[:-1])
    hs = gaussian_filter1d(np.log1p(h), lissage)       # lissage plus large : les isotopes d'un élément fusionnent en une ligne
    pk, _ = find_peaks(hs, prominence=prom, distance=dist)
    mus = cu[pk][cu[pk] > umin]
    out = []
    for mu in mus:
        dmu = np.median(np.diff(mus)) if len(mus) > 2 else 0.05 * mu
        m = np.abs(u - mu) < 0.25 * dmu
        xs, ws = x[m], w[m]
        if ws.sum() <= 0 or len(xs) < 20:
            continue
        x99 = np.percentile(xs, 99.5)
        eb = np.arange(0, 1.1 * x99 + 2 * DX, 2 * DX); hb = gaussian_filter1d(np.histogram(xs, bins=eb, weights=ws)[0], 1.5)
        cb = 0.5 * (eb[1:] + eb[:-1]); pl = np.median(hb[(cb > 0.6 * x99) & (cb < 0.9 * x99)])
        if not np.isfinite(pl) or pl <= 0:
            continue
        xe = cb[np.where(hb >= 0.5 * pl)[0].max()]
        # ordonnée à l'origine et ΔE de fin de ligne : toujours par la fonction paramétrique. Avec la correction stricte, μ est la
        # valeur au milieu de la ligne, là où δ ≈ 0 ; l'identification et le test d'épaisseur restent ceux du modèle direct.
        out.append(dict(mu=mu, x_fin=xe, y_fin=courbe(np.array([xe]), mu, th)[0], y0=courbe(np.array([0.0]), mu, th)[0]))
    return u, out


def identifie_Z(y0, d1, Zmin=1, Zmax=60, gain_connu=None):
    """Lignes consécutives : on cherche Z0 (et le gain si inconnu) tels que y0_k · gain = E(R = d1 ; Z0 + k, A_EAL).
    Le rapport entre ordonnées à l'origine voisines ne dépend que de Z : l'attribution ne demande pas le gain."""
    y0 = np.asarray(y0); best = None
    for Z0 in range(Zmin, Zmax - len(y0) + 2):
        Zs = Z0 + np.arange(len(y0))
        E = np.array([energie(int(Z), int(round(A_EAL(Z))), d1) for Z in Zs])
        lg = np.log(E) - np.log(y0)
        g = np.exp(np.median(lg)) if gain_connu is None else gain_connu
        rms = np.sqrt(np.mean((np.log(y0 * g) - np.log(E)) ** 2))
        if best is None or rms < best[0]:
            best = (rms, Z0, g)
    return best
