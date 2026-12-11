"""v13 « balise » — redressement de TOUTE la carte : nouvelle coordonnée u2 par case, plate le long de chaque ligne.

Principe (aucune lecture de la vérité : ni zvrai, ni purete, ni meta['verite']) :

  0. Coordonnée de départ sans dégénérescence. La fonction gelée ne couvre pas y ≤ y0 : u y est constante, l'information est
     perdue (jusqu'à 47 % des coups sur les cartes E789). Si y0 coupe les données, on repart de la p-hyperbole de la chaîne
     (mêmes λ, m, x0 ; sans le terme ξ ; y0 repoussé juste sous les données : « famille prolongée »), et les courbes de la
     chaîne servent d'a priori là où elles sont valables (raccord lisse au-dessus de la coupure). Sinon on repart de c.u,
     rendue croissante en y dans chaque colonne.
  1. Tout se formule comme une FAMILLE DE COURBES dans le plan (x, v) : v = c + D(x, c), où v est la coordonnée de départ en
     unités d'espacement de ligne, c l'étiquette de la courbe (la nouvelle coordonnée) et D une spline cubique tensorielle
     pénalisée. Les résidus sont mesurés dans la coordonnée de départ (pas d'effondrement possible), la jauge est D = 0 au
     milieu des lignes (x = x_fin/2 : l'étiquette d'une ligne reste sa valeur de départ au milieu), et l'inversion se fait
     colonne par colonne sur une table croissante en c (pente minimale imposée : le plan ne peut pas se replier).
  2. Étape A — pistes de crêtes. Crêtes dans des tranches verticales de 1 à 256 colonnes, co-additionnées le long des
     courbes de niveau de la coordonnée courante, sur un axe dont le pas est la case native ; reliées en pistes ; chaque
     piste garde sa constante libre. Capture les grandes déformations sans connaître l'identité des lignes.
  3. Étape B — lignes. Pics de la projection de la coordonnée courante, suivis par médianes pondérées dans une bande
     (tranche par tranche, de proche en proche) ; une constante par ligne ; correction composée avec celle de l'étape A.
  4. Validation sans vérité : lissage choisi par validation croisée sur des bandes de lignes (A) ou des lignes entières (B)
     laissées de côté ; chaque passe n'est gardée que si la NETTETÉ de la projection (contraste local, cases étalées sur
     leur empreinte) augmente ; sinon on garde l'état précédent (au pire : c.u inchangé).

    from redressement import redresse_complet
    r = redresse_complet(banc.charge(nom)) ; r['u'], r['diag']
"""
import os
import sys
import time
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.interpolate import BSpline
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc                                            # noqa: E402  (met la fonction gelée dans le chemin)
from fonction import courbe, redresse                  # noqa: E402

# ----------------------------------------------------------------------------------------------------------------------
# Réglages GLOBAUX (les mêmes pour toutes les cartes)
ECHELLES = (1, 2, 4, 8, 16, 32, 64, 128, 256)         # largeurs des tranches (colonnes) de l'étape A
K_PROM = 1.0                                           # crête gardée si proéminence > 1 + K_PROM·√hauteur
TOL_SUIVI = 2.0                                        # tolérance du suivi, en cases natives
N_MIN_PISTE = 5                                        # points par piste
LAMS = (0.01, 0.1, 1.0, 10.0, 100.0)                   # poids de la pénalité de courbure essayés (validation croisée)
N_S = 20                                               # nœuds de la spline en x
LIGNES_PAR_NOEUD = 1.5                                 # un nœud en c pour 1,5 espacement de ligne (6 à 40 nœuds)
PASSES_A, PASSES_B = 2, 2
PENTE_MIN = 0.1                                        # ∂v/∂c minimal de la table d'inversion (pas de repli)
MONO_MIN = 0.2                                         # une famille n'est admise que si ∂v/∂c ≥ 0,2 partout (critère de l'étape 6c de la chaîne)
BANDE = 0.4                                            # demi-bande du suivi des lignes, en écart au voisin
N_MIN_TRANCHE = 30.0                                   # coups par tranche du suivi des lignes
GAIN_MIN = 1.005                                       # une passe doit augmenter la netteté d'au moins 0,5 %

rob = lambda v: float(1.4826 * np.median(np.abs(v - np.median(v)))) if len(v) else float('nan')
rms1 = lambda e: float(np.sqrt(np.mean(np.clip(e, -1, 1) ** 2))) if len(e) else float('nan')
lisse = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
pas_ = lambda v: float(np.median(np.diff(np.unique(np.round(v, 6)))))


def mediane_p(v, w):
    o = np.argsort(v); c = np.cumsum(w[o])
    return float(v[o][min(np.searchsorted(c, 0.5 * c[-1]), len(v) - 1)])


# ----------------------------------------------------------------------------------------------------------------------
# Grille des cases
class Grille:
    """Cases rangées par colonne ; w = poids utilisés pour l'estimation (bords de l'image masqués)."""
    def __init__(self, x, y, w):
        self.DX, self.DY = pas_(x), pas_(y); self.x0 = float(x.min())
        self.ix = np.round((x - x.min()) / self.DX).astype(int); self.iy = np.round((y - y.min()) / self.DY).astype(int)
        self.nx, self.ny = int(self.ix.max()) + 1, int(self.iy.max()) + 1
        self.x, self.y = x, y
        # rangée saturée, cadre : les cases du bord de l'image ne servent pas à l'estimation
        bord = (self.iy == self.ny - 1) | (self.iy == 0) | (self.ix == 0) | (self.ix == self.nx - 1)
        self.w = np.where(bord, 0.0, w)
        self.ordre = np.lexsort((y, self.ix)); self.debut = np.searchsorted(self.ix[self.ordre], np.arange(self.nx + 1))


def hauteur_case(g, u):
    """Hauteur d'une case native en unités de la coordonnée u (∂u/∂y·DY), par différences entre voisines d'une colonne."""
    o = g.ordre; us, ys, js = u[o], g.y[o], g.ix[o]
    d = (us[2:] - us[:-2]) / np.maximum(ys[2:] - ys[:-2], 1e-9) * g.DY
    ok = (js[2:] == js[:-2]) & (ys[2:] - ys[:-2] < 4.5 * g.DY)
    hh = np.full(len(u), np.nan); hh[1:-1] = np.where(ok, d, np.nan)
    h = np.full(len(u), np.nan); h[o] = hh
    return h


# ----------------------------------------------------------------------------------------------------------------------
# Étape A : crêtes multi-échelles et pistes
def cretes_tranches(g, u, h, L):
    """Crêtes dans des tranches de L colonnes (pas L/2), co-additionnées le long des courbes de niveau de u.
    Le profil est construit sur un axe p dont le pas vaut une case native (p = ∫ du / hauteur de case) : aucune échelle
    d'espacement n'est supposée. Renvoie un tableau (tranche, x moyen, u, hauteur, proéminence, hauteur de case)."""
    pts = []; pas = max(1, L // 2); o = g.ordre
    for j0 in range(0, max(1, g.nx - (L + 1) // 2 + 1), pas):
        a, b = g.debut[j0], g.debut[min(j0 + L, g.nx)]
        if b - a < 8:
            continue
        idx = o[a:b]; uu, ww, xx, hh = u[idx], g.w[idx], g.x[idx], h[idx]
        s = np.argsort(uu); uu, ww, xx, hh = uu[s], ww[s], xx[s], hh[s]
        ok = np.isfinite(hh) & (hh > 0)
        if ok.sum() < 5 or ww.sum() <= 0:
            continue
        nb = int(np.clip(ok.sum() // 12, 2, 48)); q = np.array_split(np.flatnonzero(ok), nb)
        un = np.array([np.median(uu[i]) for i in q]); bn = np.array([np.median(hh[i]) for i in q])
        un, k = np.unique(un, return_index=True); bn = bn[k]
        if len(un) < 2:
            continue
        gr = np.r_[uu[0] - 1e-9, un, uu[-1] + 1e-9]; bg = np.r_[bn[0], bn, bn[-1]]
        pg = np.r_[0, np.cumsum(np.diff(gr) * 0.5 * (1 / bg[1:] + 1 / bg[:-1]))]
        p = np.interp(uu, gr, pg); n = int(np.ceil(pg[-1])) + 3
        if n < 6 or n > 200000:
            continue
        i0 = np.floor(p).astype(int); f = p - i0                          # chaque case partagée entre deux cases de l'axe p
        H = np.bincount(i0 + 1, ww * (1 - f), minlength=n + 2) + np.bincount(i0 + 2, ww * f, minlength=n + 2)
        Hs = gaussian_filter1d(H, 1.0, mode='constant')
        pk, pr = find_peaks(Hs, prominence=1e-9)
        garde = pr['prominences'] > 1.0 + K_PROM * np.sqrt(np.maximum(Hs[pk], 0))
        for q_, prm in zip(pk[garde], pr['prominences'][garde]):
            y0, y1, y2 = Hs[q_ - 1], Hs[q_], Hs[q_ + 1]; den = y0 - 2 * y1 + y2
            pp = q_ - 1 + (np.clip(0.5 * (y0 - y2) / den, -0.5, 0.5) if den < 0 else 0.0)   # sommet de la parabole
            m = np.abs(p - pp) < 1.0
            xb = np.average(xx[m], weights=ww[m]) if ww[m].sum() > 0 else float(np.mean(xx))
            up = np.interp(pp, pg, gr)
            pts.append((j0 // pas, xb, up, Hs[q_], prm, np.interp(up, gr, bg)))
    return np.array(pts).reshape(-1, 6)


def suivi_pistes(P):
    """Relie les crêtes de tranche en tranche (prédiction par la pente des derniers points, tolérance en cases natives)."""
    pistes, actives = [], []
    for t in np.unique(P[:, 0]):
        I = np.flatnonzero(P[:, 0] == t); pris_pt = np.zeros(len(I), bool); cand = []
        for ai, tr in enumerate(actives):
            T = P[pistes[tr][-5:]]
            up = T[-1, 2] + ((T[-1, 2] - T[0, 2]) / (T[-1, 0] - T[0, 0]) * (t - T[-1, 0]) if len(T) >= 3 else 0.0)
            d = np.abs(P[I, 2] - up) / P[I, 5]
            cand += [(d[k], ai, k) for k in np.flatnonzero(d < TOL_SUIVI)]
        pris = set()
        for _, ai, k in sorted(cand):
            if ai in pris or pris_pt[k]:
                continue
            pris.add(ai); pris_pt[k] = True; pistes[actives[ai]].append(I[k])
        actives = [tr for ai, tr in enumerate(actives) if ai in pris or t - P[pistes[tr][-1], 0] <= 2]
        for k in np.flatnonzero(~pris_pt):
            pistes.append([I[k]]); actives.append(len(pistes) - 1)
    return [np.array(t) for t in pistes if len(t) >= N_MIN_PISTE]


def detecte_pistes(g, u):
    """Crêtes multi-échelles et pistes dans la coordonnée u : X, U, indice de piste, échelle."""
    h = hauteur_case(g, u); X, U, K, E = [], [], [], []; nk = 0
    for L in ECHELLES:
        if L > max(1, g.nx // 4):
            break
        P = cretes_tranches(g, u, h, L)
        if len(P) == 0:
            continue
        for t in suivi_pistes(P):
            X.append(P[t, 1]); U.append(P[t, 2]); K.append(np.full(len(t), nk)); E.append(np.full(len(t), L)); nk += 1
    if not X:
        return np.zeros(0), np.zeros(0), np.zeros(0, int), np.zeros(0, int)
    return np.concatenate(X), np.concatenate(U), np.concatenate(K), np.concatenate(E)


# ----------------------------------------------------------------------------------------------------------------------
# Échelle d'espacement
class Echelle:
    """Coordonnée v(u) dans laquelle l'espacement des lignes vaut à peu près 1 : espacement = loi de puissance de u, ajustée
    de façon robuste (pentes médianes) sur les écarts entre lignes de la chaîne ; constante hors de la plage des lignes."""
    def __init__(self, mus, ulo, uhi):
        mus = np.sort(np.asarray(mus, float)); gr = np.linspace(ulo, uhi, 4000)
        if len(mus) >= 4:
            ec = np.diff(mus); m = 0.5 * (mus[1:] + mus[:-1])
            gm = np.array([np.median(ec[max(0, i - 2):i + 3]) for i in range(len(ec))]); ok = (m > 0) & (gm > 0)
            if ok.sum() >= 3 and np.ptp(np.log(m[ok])) > 0.3:
                lm, lg = np.log(m[ok]), np.log(gm[ok]); i, j = np.triu_indices(len(lm), 1); d = lm[j] - lm[i]; k = np.abs(d) > 1e-6
                q = float(np.clip(np.median((lg[j] - lg[i])[k] / d[k]), -0.5, 1.5)); a = float(np.median(lg - q * lm))
                e = np.exp(a + q * np.log(np.clip(gr, max(mus[0], 1e-6), mus[-1])))
            else:
                e = np.full(len(gr), np.median(ec))
        elif len(mus) >= 2:
            e = np.full(len(gr), np.median(np.diff(mus)))
        else:
            e = np.full(len(gr), 0.1 * (uhi - ulo))
        if len(mus) >= 2:                                    # espacement borné par les écarts observés (pas d'échelle qui diverge)
            ec = np.diff(mus); ec = ec[ec > 0]
            if len(ec):
                e = np.clip(e, 0.5 * np.percentile(ec, 10), 2.0 * np.percentile(ec, 90))
        e = np.maximum(e, 1e-6 * max(uhi - ulo, 1e-9))
        self.gr, self.e = gr, e
        self.vg = np.r_[0, np.cumsum(np.diff(gr) * 0.5 * (1 / e[1:] + 1 / e[:-1]))]

    def v(self, u):                                        # prolongement linéaire hors de la table
        u = np.asarray(u, float)
        return np.interp(u, self.gr, self.vg) + np.minimum(u - self.gr[0], 0) / self.e[0] + np.maximum(u - self.gr[-1], 0) / self.e[-1]

    def u(self, v):
        v = np.asarray(v, float)
        return np.interp(v, self.vg, self.gr) + np.minimum(v - self.vg[0], 0) * self.e[0] + np.maximum(v - self.vg[-1], 0) * self.e[-1]

    def esp(self, u):
        return np.interp(u, self.gr, self.e)


# ----------------------------------------------------------------------------------------------------------------------
# Famille de courbes v = c + D(x, c)
def kron_lignes(A, B):
    """Produit de Khatri–Rao par lignes de deux matrices creuses : ligne i = A[i] ⊗ B[i]."""
    A = A.tocsr(); B = B.tocsr(); n = A.shape[0]
    na = np.diff(A.indptr); nb = np.diff(B.indptr); lig_a = np.repeat(np.arange(n), na); cnt = nb[lig_a]
    ia = np.repeat(np.arange(A.nnz), cnt)
    ib = np.repeat(B.indptr[lig_a], cnt) + np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    return sp.csr_matrix((A.data[ia] * B.data[ib], (np.repeat(lig_a, cnt), A.indices[ia] * B.shape[1] + B.indices[ib])),
                         shape=(n, A.shape[1] * B.shape[1]))


class Famille:
    """D(x, c) = a priori (tabulé, facultatif) + spline cubique tensorielle en (s(x), c).
    s(x) = ln(1 + (x − x_min)/ε) + (x − x_min)/L : resserrée près de x = 0, où les lignes changent vite."""
    def __init__(self, xlim, clim, eps, n_c, a_priori=None):
        self.x0, self.eps, self.Lx = xlim[0], eps, (xlim[1] - xlim[0]) / 4
        self.slim = (0.0, float(self.s(np.array([xlim[1]]))[0])); self.clim = clim
        nd = lambda a, b, n: np.r_[[a] * 3, np.linspace(a, b, n + 1), [b] * 3]
        self.ts, self.tc = nd(*self.slim, N_S), nd(*self.clim, n_c)
        self.ns, self.nc = len(self.ts) - 4, len(self.tc) - 4
        self.coef = np.zeros(self.ns * self.nc); self.ap = a_priori       # a_priori = (nœuds s, nœuds c, tableau)

    def s(self, x):
        d = np.maximum(np.asarray(x, float) - self.x0, 0)
        return np.log1p(d / self.eps) + d / self.Lx

    def Bs(self, x):
        return BSpline.design_matrix(np.clip(self.s(x), *self.slim), self.ts, 3).tocsr()

    def Bc(self, c):
        return BSpline.design_matrix(np.clip(np.asarray(c, float), *self.clim), self.tc, 3).tocsr()

    def base(self, x, c):
        return kron_lignes(self.Bs(x), self.Bc(c))

    def priori(self, x, c):
        if self.ap is None:
            return np.zeros(len(x))
        sg, cg, T = self.ap; s = np.clip(self.s(x), sg[0], sg[-1]); cc = np.clip(c, cg[0], cg[-1])
        i = np.clip(np.searchsorted(sg, s) - 1, 0, len(sg) - 2); j = np.clip(np.searchsorted(cg, cc) - 1, 0, len(cg) - 2)
        fs = (s - sg[i]) / (sg[i + 1] - sg[i]); fc = (cc - cg[j]) / (cg[j + 1] - cg[j])
        return (T[i, j] * (1 - fs) * (1 - fc) + T[i + 1, j] * fs * (1 - fc) + T[i, j + 1] * (1 - fs) * fc + T[i + 1, j + 1] * fs * fc)

    def D(self, x, c):
        return self.priori(x, c) + self.base(x, c) @ self.coef

    def penalite(self):
        Df = lambda n, k: sp.csr_matrix(np.diff(np.eye(n), k, axis=0)); Is, Ic = sp.identity(self.ns), sp.identity(self.nc)
        return (sp.kron(Df(self.ns, 2).T @ Df(self.ns, 2), Ic) + sp.kron(Is, Df(self.nc, 2).T @ Df(self.nc, 2))).tocsr()

    def table(self, xcol, cg):
        """c + D(x, c) sur le produit (colonnes × grille de c)."""
        T = np.asarray((self.Bs(xcol) @ self.coef.reshape(self.ns, self.nc)) @ self.Bc(cg).toarray().T)
        if self.ap is not None:
            sg, cap, A = self.ap; s = np.clip(self.s(xcol), sg[0], sg[-1])
            Ac = np.array([np.interp(cg, cap, a) for a in A])                                   # (nœuds s, grille c)
            i = np.clip(np.searchsorted(sg, s) - 1, 0, len(sg) - 2); f = ((s - sg[i]) / (sg[i + 1] - sg[i]))[:, None]
            T = T + Ac[i] * (1 - f) + Ac[i + 1] * f
        return cg[None, :] + T

    def redresse(self, g, v, n_grille=1500):
        """Étiquette c de chaque case : inversion de v = c + D(x, c) colonne par colonne. La table est rendue croissante
        en c (pente ≥ PENTE_MIN) : aucun repli possible. Renvoie (c, pente minimale avant réparation)."""
        xcol = g.x0 + g.DX * np.arange(g.nx); cg = np.linspace(self.clim[0], self.clim[1], n_grille); dc = cg[1] - cg[0]
        T = self.table(xcol, cg); dT = np.diff(T, axis=1) / dc; mono = float(dT.min())
        if mono < PENTE_MIN:
            dT = np.maximum(dT, PENTE_MIN); mid = n_grille // 2; T2 = np.empty_like(T); T2[:, mid] = T[:, mid]
            T2[:, mid + 1:] = T[:, [mid]] + np.cumsum(dT[:, mid:], axis=1) * dc
            T2[:, :mid] = T[:, [mid]] - np.cumsum(dT[:, :mid][:, ::-1], axis=1)[:, ::-1] * dc
            T = T2
        out = np.empty(len(v)); o = g.ordre
        for j in range(g.nx):
            a, b = g.debut[j], g.debut[j + 1]
            if b > a:
                i = o[a:b]; vi = v[i]; r = np.interp(vi, T[j], cg)
                r = np.where(vi < T[j, 0], vi - (T[j, 0] - cg[0]), r); r = np.where(vi > T[j, -1], vi - (T[j, -1] - cg[-1]), r)
                out[i] = r                                                   # hors de la table : même décalage que le bord
        return out, mono


def constantes(fam, X, V, K, nt, tours=6):
    """Constante de chaque piste pour une famille donnée : point fixe c = médiane(V − D(x, c))."""
    o = np.argsort(K, kind='stable'); deb = np.searchsorted(K[o], np.arange(nt + 1))
    med = lambda r: np.array([np.median(r[o[deb[k]:deb[k + 1]]]) if deb[k + 1] > deb[k] else 0.0 for k in range(nt)])
    c = med(V)
    for _ in range(tours):
        c = med(V - fam.D(X, c[K]))
    return c


def ajuste(fam, X, V, K, lam, jauge, poids=None, rappel=1e-3, tours=5):
    """v_i ≈ c_piste + D(x_i, c_piste) : spline et constantes ajustées ensemble (moindres carrés pénalisés, poids de Huber ;
    la base est réévaluée aux constantes à chaque tour). jauge = (x, c) où la spline est tenue à zéro."""
    nt = int(K.max()) + 1; n = len(X); m = fam.ns * fam.nc
    c = np.array([np.median(V[K == k]) for k in range(nt)])
    C = sp.csr_matrix((np.ones(n), (np.arange(n), K)), shape=(n, nt)); P2 = fam.penalite(); G = fam.base(*jauge)
    w0 = np.ones(n) if poids is None else poids; w = w0.copy()
    for _ in range(tours):
        B = fam.base(X, c[K]); A = sp.hstack([B, C]).tocsr(); cible = V - fam.priori(X, c[K])
        ech = (B.multiply(B)).sum() / max(P2.diagonal().sum(), 1e-12)
        Pen = sp.block_diag([ech * (lam * P2 + rappel * sp.identity(m)) + (1e3 * n / G.shape[0]) * (G.T @ G), 1e-9 * sp.identity(nt)])
        sol = spsolve((A.T @ sp.diags(w) @ A + Pen).tocsc(), A.T @ (w * cible))
        fam.coef = sol[:m]; c = sol[m:]
        r = cible - A @ sol; sg = rob(r) + 1e-9
        w = w0 * np.minimum(1.0, 1.5 * sg / np.maximum(np.abs(r), 1e-12))
    return fam, c


def choisit(mk, X, V, K, groupe, jauge, g, v_base, poids=None):
    """Lissage par validation croisée, sous contrainte : la première famille (par score croissant) qui ne replie pas le plan.
    Renvoie (famille, coordonnée redressée des cases, monotonie, λ, score) ou None si aucune n'est admissible."""
    sc = {lam: rms1(ecarts_cv(mk, X, V, K, groupe, lam, jauge, poids=poids)) for lam in LAMS}
    for lam in sorted(sc, key=sc.get):
        fam, _ = ajuste(mk(), X, V, K, lam, jauge, poids=poids); vn, mono = fam.redresse(g, v_base)
        if mono >= MONO_MIN:
            return fam, vn, mono, lam, sc[lam]
    return None


def ecarts_cv(mk, X, V, K, groupe, lam, jauge, poids=None, plis=3):
    """Résidus (coordonnée de départ, unités d'espacement) des pistes laissées de côté ; groupe = entier par piste
    (bande d'un espacement pour l'étape A, ligne pour l'étape B) : un groupe sur trois est écarté à chaque pli."""
    nt = int(K.max()) + 1; c0 = np.array([np.median(V[K == k]) if (K == k).any() else 0.0 for k in range(nt)])
    pli = (groupe % plis)[K]; e = V - c0[K]
    for f in range(plis):
        app = pli != f
        if app.sum() < 30 or (~app).sum() == 0 or len(np.unique(K[app])) < 3:
            continue
        _, Ka = np.unique(K[app], return_inverse=True)
        fam, _ = ajuste(mk(), X[app], V[app], Ka, lam, jauge, poids=None if poids is None else poids[app], tours=4)
        kt, Kt = np.unique(K[~app], return_inverse=True); ct = constantes(fam, X[~app], V[~app], Kt, len(kt), tours=4)
        e[~app] = V[~app] - ct[Kt] - fam.D(X[~app], ct[Kt])
    return e


# ----------------------------------------------------------------------------------------------------------------------
# Étape B : lignes de la projection, suivies par médianes de bande
def projection(cc, w, h, lo, hi, pas):
    """Histogramme de la coordonnée ; chaque case est étalée uniformément sur son empreinte [cc − h/2, cc + h/2]
    (sans cela, la grille des cases crée de faux pics : moiré)."""
    nb = int(np.ceil((hi - lo) / pas)); R = np.zeros(nb + 2); S = np.zeros(nb + 3)
    for sgn, pos in ((1.0, cc - 0.5 * h), (-1.0, cc + 0.5 * h)):
        p = np.clip((pos - lo) / pas, 0, nb + 0.999); i = np.floor(p).astype(int); f = p - i; a = sgn * w / h * pas
        R += np.bincount(i, a * (1 - f), minlength=nb + 2)[:nb + 2]; S += np.bincount(i + 1, a, minlength=nb + 3)[:nb + 3]
    return np.maximum((R + np.cumsum(S)[:nb + 2])[:nb], 0)


def nettete(cc, w, h, pas=0.04, large=0.75, w0=200.0):
    """NOTE SANS VÉRITÉ : contraste local de la projection sur la coordonnée cc (en unités d'espacement).
    Par bande d'un espacement : Σ H·ln(H / H̄) / Σ H, où H̄ est la projection lissée à l'échelle de l'espacement ; moyenne
    des bandes pondérée par W/(W + w0) : chaque ligne peuplée compte autant. Des lignes plates donnent une projection
    piquée (note haute) ; une compression locale lisse de la coordonnée ne la change presque pas."""
    ok = np.isfinite(cc) & (w > 0)
    if ok.sum() < 10:
        return 0.0
    cc, w, h = cc[ok], w[ok], h[ok]; lo = np.floor(np.percentile(cc, 0.05) - 1); hi = np.ceil(np.percentile(cc, 99.95) + 1)
    H = projection(np.clip(cc, lo, hi), w, h, lo, hi, pas); Hb = gaussian_filter1d(H, large / pas, mode='nearest')
    t = np.where(H > 0, H * np.log(np.maximum(H, 1e-300) / np.maximum(Hb, 1e-300)), 0.0)
    par = int(round(1 / pas)); n = len(H) // par
    T = t[:n * par].reshape(n, par).sum(1); W = H[:n * par].reshape(n, par).sum(1); p = W / (W + w0)
    return float((np.where(W > 0, T / np.maximum(W, 1e-300), 0.0) * p).sum() / max(p.sum(), 1e-12))


def lignes_projection(cc, w, h, pas=0.02, sigma=0.1, prom=0.25):
    """Lignes = pics de la projection (log) sur la coordonnée courante (unités d'espacement), comme dans la chaîne."""
    lo, hi = float(np.percentile(cc, 0.05)) - 1, float(np.percentile(cc, 99.95)) + 1
    H = projection(np.clip(cc, lo, hi), w, h, lo, hi, pas); hs = gaussian_filter1d(np.log1p(H), sigma / pas)
    pk, _ = find_peaks(hs, prominence=prom, distance=max(2, int(sigma / pas)))
    return lo + pas * (pk + 0.5)


def marche_lignes(s_de_x, x, cc, w, mus, n_tr=60, pas_max=0.3):
    """Suit chaque ligne dans le plan (x, coordonnée courante) : médiane pondérée dans une bande de ±BANDE·écart au voisin,
    tranche par tranche à partir de la tranche la plus peuplée ; la bande suit la ligne (pas limité à pas_max·écart).
    Renvoie X, C (coordonnée courante), N (coups), K (ligne)."""
    mus = np.sort(mus); nl = len(mus); X, C, N, K = [], [], [], []
    if nl < 2:
        return np.zeros(0), np.zeros(0), np.zeros(0), np.zeros(0, int)
    ec = np.diff(mus); gb = np.r_[ec[0], ec]; gh = np.r_[ec, ec[-1]]
    s = s_de_x(x); sb = np.linspace(s.min(), s.max() + 1e-9, n_tr + 1); ib = np.clip(np.searchsorted(sb, s, side='right') - 1, 0, n_tr - 1)
    o = np.argsort(cc); cs = cc[o]
    for k in range(nl):
        a, b = np.searchsorted(cs, [mus[k] - gb[k], mus[k] + gh[k]]); i = o[a:b]
        if len(i) < 5:
            continue
        xi, ci, wi, bi = x[i], cc[i], w[i], ib[i]
        dans = (ci > mus[k] - BANDE * gb[k]) & (ci < mus[k] + BANDE * gh[k]); nb = np.bincount(bi[dans], wi[dans], minlength=n_tr)
        if nb.sum() < N_MIN_TRANCHE:
            continue
        gr, cur, acc = [], [], 0.0                                           # tranches voisines regroupées jusqu'à N_MIN_TRANCHE coups
        for j in range(n_tr):
            if nb[j] <= 0 and not cur:
                continue
            cur.append(j); acc += nb[j]
            if acc >= N_MIN_TRANCHE:
                gr.append(cur); cur, acc = [], 0.0
        if cur and gr:
            gr[-1] += cur
        if not gr:
            continue
        tr = np.full(n_tr, -1)
        for q, js in enumerate(gr):
            tr[js] = q
        ti = tr[bi]; ordre = np.argsort(ti, kind='stable'); deb = np.searchsorted(ti[ordre], np.arange(len(gr) + 1))
        dep = int(np.argmax([nb[js].sum() / len(js) for js in gr])); res = {}
        for sens in (1, -1):
            centre = mus[k]; q = dep if sens == 1 else dep - 1
            while 0 <= q < len(gr):
                j = ordre[deb[q]:deb[q + 1]]; cj, wj, xj = ci[j], wi[j], xi[j]; c_ = centre; ok = True
                for _ in range(3):
                    m = (cj > c_ - BANDE * gb[k]) & (cj < c_ + BANDE * gh[k])
                    if wj[m].sum() < 0.3 * N_MIN_TRANCHE:
                        ok = False; break
                    c_ = mediane_p(cj[m], wj[m])
                if ok:
                    c_ = centre + np.clip(c_ - centre, -pas_max * gb[k], pas_max * gh[k])
                    m = (cj > c_ - BANDE * gb[k]) & (cj < c_ + BANDE * gh[k])
                    if wj[m].sum() >= 0.3 * N_MIN_TRANCHE:
                        res[q] = (np.average(xj[m], weights=wj[m]), c_, wj[m].sum()); centre = c_
                q += sens
        for q in sorted(res):
            X.append(res[q][0]); C.append(res[q][1]); N.append(res[q][2]); K.append(k)
    return np.array(X), np.array(C), np.array(N), np.array(K, int)


# ----------------------------------------------------------------------------------------------------------------------
# Coordonnée de départ
def empreinte(x, lab, th, g, esp):
    """Largeur d'une case dans la coordonnée (unités d'espacement) : (DY + |pente de la courbe|·DX)·|∂étiquette/∂y| / espacement."""
    lab = np.maximum(lab, th[3] + 1e-3); e = 1e-3 * max(float(np.ptp(lab)), 1.0)
    with np.errstate(all='ignore'):
        dc = (courbe(x, lab + e, th) - courbe(x, lab - e, th)) / (2 * e)
        dx = (courbe(x + 0.5 * g.DX, lab, th) - courbe(x - 0.5 * g.DX, lab, th)) / g.DX
        h = (g.DY + np.abs(dx) * g.DX) / np.abs(dc) / esp
    bon = np.isfinite(h) & (h > 0)
    return np.clip(np.where(bon, h, np.median(h[bon]) if bon.any() else 0.1), 1e-3, 5.0)


def depart(c, g):
    """Coordonnée de départ strictement croissante en y, et courbes de la chaîne exprimées dans cette coordonnée.
    Renvoie un dict : b (étiquette de départ par case), th_b, degeneree, mus_b, xref (fonction de l'étiquette), et, si la
    fonction gelée coupe les données, de quoi tabuler l'a priori (courbes de la chaîne dans la famille prolongée)."""
    th = np.array(c.th, float); cmax = 6.0 * float(c.y.max()); xmin, ymin = float(c.x.min()), float(c.y.min())
    o = np.argsort(c.mus); musF, xrF = np.asarray(c.mus, float)[o], 0.5 * np.asarray(c.xfin, float)[o]
    coupe_x, coupe_y = th[2] > xmin, th[3] > ymin - 0.5 * g.DY
    if not coupe_y:                                        # x < x0 : u = y, croissante en y — rien n'est perdu, on garde c.u
        b = c.u.astype(float).copy(); o = g.ordre
        for j in range(g.nx):
            i = o[g.debut[j]:g.debut[j + 1]]
            if len(i) > 1:
                b[i] = np.maximum.accumulate(b[i])
        return dict(b=b, th_b=th, degeneree=False, mus_b=musF, xref=lambda lab: np.interp(lab, musF, xrF), cmax=cmax)
    thb = th.copy(); thb[4:7] = (0.0, 1.0, 1.0)             # p-hyperbole décalée : toujours croissante en c
    thb[3] = ymin - g.DY
    with np.errstate(all='ignore'):
        b = redresse(c.x, c.y, thb, cmax=cmax)
        # correspondance étiquette de la chaîne ↔ étiquette prolongée, au milieu des lignes
        cF = th[3] + np.geomspace(1e-4, 1.0, 500) * (cmax - th[3]); xr = np.interp(cF, musF, xrF)
        gS = np.maximum.accumulate(redresse(xr, courbe(xr, cF, th), thb, cmax=cmax)) + 1e-9 * np.arange(len(cF))
    musb = np.interp(musF, cF, gS)
    return dict(b=b, th_b=thb, degeneree=True, mus_b=musb, xref=lambda lab: np.interp(np.interp(lab, gS, cF), musF, xrF), cmax=cmax,
                cF=cF, gS=gS, coupe=(coupe_x, coupe_y), dx0=max(th[2] - xmin, g.DX), dy0=max(th[3] - ymin, g.DY))


def a_priori_chaine(c, dep, ech, fam, cg):
    """Courbes de la chaîne dans la famille prolongée : D0(x, c) en unités d'espacement, ramené à zéro (raccord lisse) là où
    la fonction gelée dégénère (étiquettes à moins de 2 à 6 fois la coupure au-dessus de y0) ou se replie (terme ξ)."""
    th, thb = np.array(c.th, float), dep['th_b']; sg = np.linspace(*fam.slim, 160)
    # abscisses des nœuds : inversion de s(x) par table
    xt = np.linspace(fam.x0, fam.x0 + 4 * fam.Lx, 4000); xs = np.interp(sg, fam.s(xt), xt)
    lab = ech.u(cg); cF = np.interp(lab, dep['gS'], dep['cF'])
    with np.errstate(all='ignore'):
        Y = courbe(xs[:, None], cF[None, :], th); bS = redresse(np.broadcast_to(xs[:, None], Y.shape), Y, thb, cmax=dep['cmax'])
    D0 = ech.v(bS) - cg[None, :]
    tc = lisse((cF - th[3] - 2 * dep['dy0']) / (4 * dep['dy0'])) if dep['coupe'][1] else np.ones(len(cg))
    # les courbes de la chaîne ne valent que là où elles sont croissantes en c à tout x (le terme ξ peut les replier en bas)
    Yf = np.where(np.isfinite(Y), Y, np.inf); bon = np.all(np.diff(Yf, axis=1) > 0, axis=0); mauvais = np.flatnonzero(~bon)
    if len(mauvais):
        tc = tc * lisse((cg - cg[min(mauvais.max() + 1, len(cg) - 1)]) / 3.0)
    D0 = np.where(np.isfinite(D0), D0, 0.0) * tc[None, :]
    return sg, cg, D0


# ----------------------------------------------------------------------------------------------------------------------
def redresse_complet(c, etapes='AB', suivi=None):
    """Redresse toute la carte. c : Carte du banc. Renvoie un dict :
        u     nouvelle coordonnée redressée par case (même taille que c.x). Unité : celle de c.u si la fonction gelée ne
              coupe pas les données ; sinon l'étiquette de la famille prolongée (diag['th_depart']), qui reste régulière
              sous y0 et à gauche de x0 ;
        diag  diagnostic : mode ('inchangé', 'A', 'A+B', 'B'), points de crête, pistes, lignes corrigées,
              monotonie minimale, netteté (note sans vérité) avant et après, validation croisée, durée.
    suivi : fonction facultative appelée avec (nom de l'état, coordonnée candidate) à chaque passe (mise au point seulement)."""
    t0 = time.time(); x = c.x.astype(float); y = c.y.astype(float); g = Grille(x, y, c.w.astype(float)); w = g.w
    diag = dict(passes=[], cases=int(len(x)))
    # --- netteté de la coordonnée de la chaîne (référence)
    uF = c.u.astype(float); lo, hi = np.percentile(uF, [0.05, 99.95]); echF = Echelle(c.mus, lo - 0.02 * (hi - lo), hi + 0.02 * (hi - lo))
    hF = empreinte(x, uF, np.array(c.th, float), g, echF.esp(uF)); J0 = nettete(echF.v(uF), w, hF)
    nl0 = int(len(lignes_projection(echF.v(uF), w, hF)))
    # --- coordonnée de départ
    dep = depart(c, g); b = dep['b']; lo, hi = np.percentile(b, [0.05, 99.95])
    ech = Echelle(dep['mus_b'], lo - 0.02 * (hi - lo), hi + 0.02 * (hi - lo)); v0 = ech.v(b)
    h = empreinte(x, b, dep['th_b'], g, ech.esp(b))
    clim = (float(np.percentile(v0, 0.05)) - 2.0, float(np.percentile(v0, 99.95)) + 2.0)
    n_c = int(np.clip(round((clim[1] - clim[0] - 4) / LIGNES_PAR_NOEUD), 6, 40)); xlim = (float(x.min()), float(x.max()))
    cgj = np.linspace(*clim, 4 * n_c); jauge = (dep['xref'](ech.u(cgj)), cgj)
    ap = None
    if dep['degeneree']:
        ap = a_priori_chaine(c, dep, ech, Famille(xlim, clim, 3 * g.DX, n_c), np.linspace(*clim, 300))
    mkA = lambda: Famille(xlim, clim, 3 * g.DX, n_c, a_priori=ap)
    mkB = lambda: Famille(xlim, clim, 3 * g.DX, n_c)
    diag.update(degeneree=bool(dep['degeneree']), th_depart=[float(t) for t in dep['th_b']], noeuds=(N_S, n_c), nettete_chaine=J0)
    # --- état initial : la famille de départ (avec l'a priori de la chaîne si la fonction gelée coupait les données)
    famA = mkA(); mono_min = 1.0
    if ap is not None:
        vA, mono = famA.redresse(g, v0)
        if mono < MONO_MIN:                                # les courbes de la chaîne se croisent dans la famille prolongée : on s'en passe
            ap = None; famA = mkA(); vA = v0.copy(); diag['a_priori'] = 'écarté (non monotone)'
        else:
            mono_min = min(mono_min, mono); diag['a_priori'] = 'courbes de la chaîne'
    else:
        vA = v0.copy(); diag['a_priori'] = 'aucun' if dep['degeneree'] else 'sans objet'
    JA = nettete(vA, w, h); diag['nettete_depart'] = JA
    if suivi:
        suivi('départ', ech.u(vA))
    mode = []
    # --- étape A : pistes de crêtes multi-échelles, une constante libre par piste
    if 'A' in etapes:
        for p in range(PASSES_A):
            X, U, K, E = detecte_pistes(g, ech.u(vA))
            if len(X) < 50 or K.max() < 5:
                break
            Cp = ech.v(U); V = Cp + famA.D(X, Cp)                               # retour à la coordonnée de départ
            nt = int(K.max()) + 1; c0 = np.array([np.median(V[K == k]) for k in range(nt)]); av = V - c0[K]
            grp = np.floor(np.array([np.median(Cp[K == k]) for k in range(nt)])).astype(int)
            ch = choisit(mkA, X, V, K, grp, jauge, g, v0)
            if ch is None:
                diag['passes'].append(dict(etape='A', passe=p, points=int(len(X)), pistes=nt, gardee=False, motif='aucune famille monotone')); break
            fam, vn, mono, lam, sc_ = ch; Jn = nettete(vn, w, h)
            garde = Jn > GAIN_MIN * JA
            diag['passes'].append(dict(etape='A', passe=p, points=int(len(X)), pistes=nt, ecart_avant=rms1(av), ecart_cv=sc_, lam=lam,
                                       monotonie=mono, nettete=(JA, Jn), gardee=bool(garde), t=round(time.time() - t0, 2)))
            if suivi:
                suivi(f'A{p}', ech.u(vn))
            if not garde:
                break
            famA, vA, JA = fam, vn, Jn; mono_min = min(mono_min, mono); mode = ['A']
    # --- étape B : lignes de la projection suivies par médianes de bande ; correction composée avec l'étape A
    vB, JB, famB, nlB = vA, JA, None, 0
    if 'B' in etapes:
        for p in range(PASSES_B):
            mus = lignes_projection(vB, w, h)
            if len(mus) < 3:
                break
            X, C, N, K = marche_lignes(mkB().s, x, vB, w, mus)
            if len(X) < 30 or len(np.unique(K)) < 3:
                break
            V = C if famB is None else C + famB.D(X, C)                          # coordonnée de l'étape A
            _, K = np.unique(K, return_inverse=True); nt = int(K.max()) + 1
            c0 = np.array([np.median(V[K == k]) for k in range(nt)]); av = V - c0[K]; pw = N / (N + N_MIN_TRANCHE)
            ch = choisit(mkB, X, V, K, np.arange(nt), jauge, g, vA, poids=pw)
            if ch is None:
                diag['passes'].append(dict(etape='B', passe=p, lignes=int(len(mus)), points=int(len(X)), gardee=False, motif='aucune famille monotone')); break
            fam, vn, mono, lam, sc_ = ch; Jn = nettete(vn, w, h)
            garde = Jn > GAIN_MIN * JB
            diag['passes'].append(dict(etape='B', passe=p, lignes=int(len(mus)), lignes_suivies=nt, points=int(len(X)), ecart_avant=rms1(av),
                                       ecart_cv=sc_, lam=lam, monotonie=mono, nettete=(JB, Jn), gardee=bool(garde), t=round(time.time() - t0, 2)))
            if suivi:
                suivi(f'B{p}', ech.u(vn))
            if not garde:
                break
            famB, vB, JB, nlB = fam, vn, Jn, nt; mono_min = min(mono_min, mono)
            if 'B' not in mode:
                mode.append('B')
    # --- décision finale : au pire, la coordonnée de la chaîne est rendue telle quelle
    if not mode or JB <= GAIN_MIN * J0:
        u2, nom_mode, Jf, nlf = uF, 'inchangé', J0, nl0
    else:
        u2, nom_mode, Jf, nlf = ech.u(vB), '+'.join(mode), JB, int(len(lignes_projection(vB, w, h)))
    # contrôle direct du repli : u2 doit croître avec y dans chaque colonne
    o = g.ordre; meme = np.diff(g.ix[o]) == 0; du = np.diff(u2[o])[meme]
    diag.update(mode=nom_mode, points_crete=int(max([p['points'] for p in diag['passes'] if p['etape'] == 'A' and p['gardee']], default=0)),
                pistes=int(max([p['pistes'] for p in diag['passes'] if p['etape'] == 'A' and p['gardee']], default=0)), lignes_corrigees=int(nlB),
                monotonie_min=float(mono_min), inversions_colonne=float(np.mean(du < 0)) if len(du) else 0.0,
                paliers_colonne=float(np.mean(du == 0)) if len(du) else 0.0,
                nettete_apres=float(Jf), lignes_projection=(nl0, nlf),
                score_validation=dict(nettete_avant=float(J0), nettete_apres=float(Jf), lignes_avant=nl0, lignes_apres=nlf),
                duree=round(time.time() - t0, 2))
    return dict(u=u2, diag=diag)


if __name__ == '__main__':
    cle = ('rms', 'bas', 'milieu', 'bout', 'max', 'lignes_plates', 'largeur_mediane')
    for nom in sys.argv[1:]:
        c = banc.charge(nom); etats = []
        r = redresse_complet(c, suivi=(lambda n, u: etats.append((n, {k: banc.platitude(c, u)[k] for k in cle}))) if c.simulee else None)
        d = r['diag']; print(nom, c.type, '| mode', d['mode'], '| dégénérée', d['degeneree'], '| durée', d['duree'], 's | netteté', round(d['nettete_chaine'], 4), '→', round(d['nettete_apres'], 4),
                             '| monotonie', round(d['monotonie_min'], 3), '| inversions', d['inversions_colonne'])
        for p in d['passes']:
            print('    ', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()})
        if c.simulee:
            print('     avant ', {k: banc.platitude(c)[k] for k in cle})
            for n, e in etats:
                print(f'     {n:6s}', e)
            print('     après ', {k: banc.platitude(c, r['u'])[k] for k in cle})
