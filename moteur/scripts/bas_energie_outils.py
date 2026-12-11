"""Outils de l'étape 14 (bas des lignes, x → 0) : chargement des cartes de référence déjà traitées, suivi des lignes
dans le plan redressé, fonction étendue (changement de variable de type Horn) et « modèle direct » du test d'épaisseur."""
import os
import re
import sys
import json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'references'))
from fonction import courbe, redresse
from physique import energie, perte, existe
from outils_cartes import charge, RACINE, A_EAL

FICHIERS = {'carboni2012_sisi': 'carboni2012_fig2.csv', 'carboni2012_sicsi': 'carboni2012_fig5.csv',
            'gruyer2016_fig4a': 'gruyer2016_fig4a.csv', 'euclides_agata': 'euclides_agata.csv', 'indra_sicsi': 'indra_sicsi.csv'}
# réglages de la recherche de crêtes, repris de scripts/references/onze_etapes.py
CRETES = {'carboni2012_sisi': dict(DX=4.13, DY=8.41, larg=1, prom=5, decalages=False),
          'carboni2012_sicsi': dict(DX=6.26, DY=5.67, larg=1, prom=4, decalages=False),
          'gruyer2016_fig4a': dict(DX=15.33, DY=16.65, larg=3, prom=0.8, decalages=True),
          'euclides_agata': dict(DX=6.67, DY=5.43, larg=2, prom=1.0, decalages=True),
          'indra_sicsi': dict(DX=14.29, DY=3.41, larg=3, prom=0.8, decalages=True)}


def carte(nom, etape6=False):
    """Carte numérisée + résultats des 11 étapes : (x, y, poids, paramètres de la fonction, lignes identifiées, résultats).
    etape6 = True : fonction de l'étape 6 (avant l'ajustement « bas compris » de l'étape 6b), pour reproduire l'étape 14."""
    x, y, w = charge(FICHIERS[nom], xmax=4500 if nom == 'carboni2012_sicsi' else np.inf)
    dos = os.path.join(RACINE, 'resultats', 'references', nom)
    ligne = re.findall(r'Paramètres finaux : (.*)', open(os.path.join(dos, 'JOURNAL.md')).read())[0 if etape6 else -1]
    TH = np.array([float(v) for v in re.findall(r'= (-?[\d.e+-]+)', ligne)])
    L = np.genfromtxt(os.path.join(dos, 'lignes_identifiees.csv'), delimiter=',', names=True, dtype=None, encoding='utf8')
    R = json.load(open(os.path.join(dos, 'resultats.json')))
    return x, y, w, TH, L, R


def A_vallee(Z):
    A = int(round(A_EAL(Z)))
    while not existe(Z, A):
        A += 1
    return A


def suit_lignes(x, u, w, mus, xfins, xbords, frac_dep=0.5, fen=0.45, lisse=0.5, nmin=3):
    """Suit chaque ligne dans le plan (x, u), de frac_dep·x_fin vers x → 0 : barycentre pondéré des cases dans une fenêtre
    de ±fen·espacement autour de la position courante. Renvoie, par ligne, un tableau (x, u, poids)."""
    sp = np.gradient(mus) if len(mus) > 1 else np.array([0.1 * mus[0]])
    xc = 0.5 * (xbords[1:] + xbords[:-1])
    out = []
    for k, (mu, xf) in enumerate(zip(mus, xfins)):
        cur, res = mu, []
        for i in [i for i in np.argsort(-xc) if xc[i] <= frac_dep * xf]:
            m = (x >= xbords[i]) & (x < xbords[i + 1]) & (np.abs(u - cur) < fen * sp[k])
            if w[m].sum() < nmin:
                continue
            b = np.average(u[m], weights=w[m])
            cur = cur + lisse * (b - cur) if res else b
            res.append((xc[i], b, w[m].sum()))
        out.append(np.array(res) if res else np.zeros((0, 3)))
    return out


def X_de_x(xp, K, it=50):
    """Inverse de x' = X − K·ln(1 + X/K) (changement de variable de type Horn), par dichotomie."""
    xp = np.maximum(xp, 0.0)
    K = np.broadcast_to(np.maximum(K, 1e-9), np.shape(xp))
    lo = np.array(xp, float)
    hi = xp + np.sqrt(2 * K * xp) + 2 * K * np.log1p(xp / K + 1) + 1e-9
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        f = mid - K * np.log1p(mid / K) - xp
        hi = np.where(f > 0, mid, hi)
        lo = np.where(f > 0, lo, mid)
    return 0.5 * (lo + hi)


def courbe_horn(x, c, th):
    """th = (λ, m, x0, y0, ξ, s, ν, κ, γ) : la fonction à 7 paramètres appliquée après le changement de variable
    x − x0 = X − K·ln(1 + X/K), avec K = 1000·κ·(c/1000)^γ. Pour κ → 0 on retrouve la fonction à 7 paramètres."""
    lam, m, x0, y0, xi, s, nu, kap, gam = th
    K = 1000 * abs(kap) * (np.maximum(c, 1e-6) / 1000) ** gam
    return courbe(X_de_x(x - x0, K), c, [lam, m, 0.0, y0, xi, s, nu])


def redresse_gen(f, x, y, th, cmin, cmax, it=60):
    """u(x, y) pour une famille de courbes f(x, c, th) croissante en c."""
    lo = np.full(np.shape(x), cmin)
    hi = np.full(np.shape(x), cmax)
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        trop = f(x, mid, th) > y
        hi = np.where(trop, mid, hi)
        lo = np.where(trop, lo, mid)
    return 0.5 * (lo + hi)


def rapport_classique(Z, A, d1, d2):
    """Test sans gain « classique » : ΔE(E → 0) / ΔE(punch-through) prédit par CATIMA."""
    return energie(Z, A, d1) / (energie(Z, A, d1 + d2) - energie(Z, A, d2))


def rapport_modele_direct(Z, A, d1, d2, gE, gD, TH, cmax, champ=None):
    """Ce que la chaîne de mesure donnerait pour une ligne CATIMA parfaite : la ligne passe par la fonction de redressement,
    son u est la médiane le long de la ligne, son « ordonnée à l'origine » est l'extrapolation de la fonction en x = 0."""
    Ept = energie(Z, A, d2)
    xs = np.linspace(0.02, 1, 200) * Ept
    uu = redresse(xs / gE, perte(Z, A, xs, d1) / gD, TH, cmax=cmax)
    if champ is not None:                          # même chaîne que les données, correction stricte comprise
        uu = uu - champ.delta(xs / gE, uu)
    mu = np.median(uu)
    from outils_cartes import courbe_c
    return courbe_c(np.array([0.0]), mu, TH, champ)[0] / courbe_c(np.array([Ept / gE]), mu, TH, champ)[0]


def correction_bas_des_lignes(x, u, TH, gE, gD, d1, d2, lignes, w=None, quantile=0.10, cmax=4000, ngrille=160):
    """Corrige u au bas des lignes (étape 14). Au-dessus d'un x de référence, la fonction a été ajustée sur les données et
    les redresse déjà : on n'y touche pas. En dessous (bas de la ligne, peu de coups, ions lents), chaque ligne (Z, A) suit
    la dérive prédite par CATIMA à travers la fonction : u_l(x) = μ_l + δ_l(x), avec δ_l(x) = u_CATIMA(x) − u_CATIMA(x_ref)
    pour x < x_ref et 0 au-delà. x_ref = quantile (10 %) des abscisses des coups de la ligne.
    Chaque case est rattachée à la trajectoire la plus proche et reçoit u_corrigé = u − δ_l(x). Renvoie (u_corrigé, δ)."""
    w = np.ones(len(x)) if w is None else w
    sp = np.gradient(np.array([l['mu'] for l in lignes])) if len(lignes) > 1 else np.array([1.0])
    meilleur = np.full(len(x), np.inf)
    delta = np.zeros(len(x))
    for k, l in enumerate(lignes):
        Z, A = int(l['Z']), int(l['A'])
        Ept = energie(Z, A, d2)
        bande = np.abs(u - l['mu']) < 0.5 * abs(sp[k])
        if w[bande].sum() <= 0:
            continue
        o = np.argsort(x[bande]); cw = np.cumsum(w[bande][o])
        x_ref = x[bande][o][np.searchsorted(cw, quantile * cw[-1])]
        xg = np.geomspace(max(TH[2] + 1.0, 0.5), max(x_ref, TH[2] + 1.5), ngrille)
        ug = redresse(xg, perte(Z, A, xg * gE, d1) / gD, TH, cmax=cmax)
        d_l = np.where(x < x_ref, np.interp(x, xg, ug - ug[-1]), 0.0)
        ecart = np.abs(u - (l['mu'] + d_l))
        m = ecart < meilleur
        meilleur[m] = ecart[m]
        delta[m] = d_l[m]
    return u - delta, delta


def cretes_deux_sens(x, y, w, TH, mus, xfins, DX, DY, larg, prom, cmax, tol=0.3):
    """Crêtes en tranches verticales ET horizontales (près de x = 0 les lignes sont raides : les tranches verticales les ratent),
    rattachées à la ligne suivie la plus proche dans le plan redressé (à moins de tol espacement).
    Renvoie X, Y, K (indice de ligne) et x/x_fin."""
    from outils_cartes import cretes
    mus = np.asarray(mus); xfins = np.asarray(xfins)
    sp = np.abs(np.gradient(mus)) if len(mus) > 1 else np.array([0.1 * mus[0]])
    u = redresse(x, y, TH, cmax=cmax)
    xb = np.unique(np.r_[x.min() - 1e-6, np.sort(np.unique(x))[1:] - 1e-6, x.max() + 1])[::2]
    tr = suit_lignes(x, u, w, mus, xfins, xb, nmin=0.5 * np.median(w[w > 0]), frac_dep=0.6)
    pv = cretes(x, y, w, DX, DY, ymin=-1, larg=larg, prom=prom)
    ph = cretes(y, x, w, DY, DX, ymin=-1, larg=larg, prom=prom)[:, ::-1]
    pts = np.r_[pv, ph]
    up = redresse(pts[:, 0], pts[:, 1], TH, cmax=cmax)
    K = np.full(len(pts), -1); dmin = np.full(len(pts), np.inf)
    for k, t in enumerate(tr):
        if len(t) < 3:
            continue
        o = np.argsort(t[:, 0])
        uk = np.interp(pts[:, 0], t[o, 0], t[o, 1], right=mus[k])
        d = np.abs(up - uk) / sp[k]
        ok = (d < tol) & (d < dmin) & (pts[:, 0] <= xfins[k])
        K[ok] = k; dmin[ok] = d[ok]
    m = K >= 0
    return pts[m, 0], pts[m, 1], K[m], pts[m, 0] / xfins[K[m]]


def ecarts_bas(f, th, X, Y, K, c, sp, xrel, cmax):
    """Écarts (u − c_ligne)/espacement : milieu des lignes, bas (x < 0,1·x_fin), dérive médiane par ligne au bas (rms robustes)."""
    d = (redresse_gen(f, X, Y, th, 1e-3, cmax) - c[K]) / sp[K]
    bas, mil = xrel < 0.1, (xrel > 0.2) & (xrel < 0.9)
    dk = np.array([np.median(d[(K == k) & bas]) for k in np.unique(K[bas]) if ((K == k) & bas).sum() >= 3])
    rob = lambda v: float(1.4826 * np.median(np.abs(v))) if len(v) else np.nan
    return dict(milieu=rob(d[mil]), bas=rob(d[bas]), derive=float(np.sqrt(np.mean(dk ** 2))) if len(dk) else np.nan, d=d)


def ajuste_lignes(f, th0, libres, X, Y, K, c0, lo, hi, f_scale):
    """Ajuste une famille de courbes f(x, c, th) sur des points rattachés à des lignes : paramètres de forme communs
    (libres seulement) et une constante c par ligne."""
    from scipy.optimize import least_squares
    th0 = np.array(th0, float); libres = np.array(libres, bool); nl = libres.sum()
    lo_ = np.r_[np.array(lo, float)[libres], np.full(len(c0), -np.inf)]
    hi_ = np.r_[np.array(hi, float)[libres], np.full(len(c0), np.inf)]

    def r(p):
        th = th0.copy(); th[libres] = p[:nl]
        rr = f(X, p[nl:][K], th) - Y
        return np.where(np.isfinite(rr), rr, 1e3 * f_scale)
    s = least_squares(r, np.clip(np.r_[th0[libres], c0], lo_ + 1e-9, hi_ - 1e-9), bounds=(lo_, hi_), x_scale='jac',
                      loss='soft_l1', f_scale=f_scale, max_nfev=3000)
    th = th0.copy(); th[libres] = s.x[:nl]
    return th, s.x[nl:]


class ChampCorrection:
    """Correction stricte, purement mathématique, de la coordonnée redressée.

    Problème : trouver une fonction lisse δ(x, u) telle que u' = u − δ(x, u) soit constante le long de chaque crête,
    y compris près de x = 0 où la famille paramétrique ne suffit plus. δ est une spline cubique tensorielle en
    (s = ln(x + ε), u), ajustée aux moindres carrés robustes sur les points de crête (cible : u − c_ligne), avec une
    pénalité de courbure dans les deux directions (P-splines) et un léger rappel vers 0 là où il n'y a pas de données.
    Le poids de la pénalité est choisi par validation croisée sur des lignes entières laissées de côté : la correction doit
    valoir aussi entre les lignes, pas seulement sur celles qui ont servi à l'ajuster."""

    def __init__(self, x_min, x_max, u_min, u_max, eps, n_s=12, n_u=10, raccord=None):
        """raccord = (μ des lignes, x_fin des lignes, a, b) : δ est multiplié par τ(x/x_fin(u)), égal à 1 sous a·x_fin et à 0
        au-delà de b·x_fin. La correction ne touche alors que le bas des lignes ; le milieu reste celui de la fonction."""
        from scipy.interpolate import BSpline
        self.BSpline, self.eps, self.raccord = BSpline, eps, raccord
        self.s_lim = (np.log(max(x_min, 0) + eps), np.log(x_max + eps))
        self.u_lim = (u_min, u_max)
        nœuds = lambda a, b, n: np.r_[[a] * 4, np.linspace(a, b, n + 1)[1:-1], [b] * 4]
        self.ts, self.tu = nœuds(*self.s_lim, n_s), nœuds(*self.u_lim, n_u)
        self.ns, self.nu = len(self.ts) - 4, len(self.tu) - 4
        self.coef = np.zeros(self.ns * self.nu)

    def tau(self, x, u):
        if self.raccord is None:
            return np.ones(len(x))
        mus, xfins, a, b = self.raccord[:4]
        o = np.argsort(mus)
        xr = np.maximum(x, 0) / np.interp(u, np.asarray(mus)[o], np.asarray(xfins)[o])
        lisse = lambda t: t * t * (3 - 2 * t)                          # raccord lisse (smoothstep)
        tau = 1 - lisse(np.clip((xr - a) / (b - a), 0, 1))
        if len(self.raccord) > 4:                                      # domaine en u où des crêtes existent au bas des lignes
            u_lo, u_hi, du = self.raccord[4:]
            tau = tau * lisse(np.clip((u - (u_lo - du)) / du, 0, 1)) * lisse(np.clip(((u_hi + du) - u) / du, 0, 1))
        return tau

    def _base(self, x, u):
        s = np.clip(np.log(np.maximum(x, 0) + self.eps), *self.s_lim)
        v = np.clip(u, *self.u_lim)
        Bs = self.BSpline.design_matrix(s, self.ts, 3).toarray()
        Bu = self.BSpline.design_matrix(v, self.tu, 3).toarray()
        return (Bs[:, :, None] * Bu[:, None, :]).reshape(len(s), -1) * self.tau(x, u)[:, None]

    def _penalite(self):
        D2 = lambda n: np.diff(np.eye(n), 2, axis=0)
        Ps = np.kron(D2(self.ns).T @ D2(self.ns), np.eye(self.nu))
        Pu = np.kron(np.eye(self.ns), D2(self.nu).T @ D2(self.nu))
        return Ps + Pu

    def ajuste(self, x, u, cible, lam, rappel=1e-3, iterations=6):
        B = self._base(x, u); P = self._penalite()
        echelle = np.trace(B.T @ B) / max(np.trace(P), 1e-12)
        w = np.ones(len(x))
        for _ in range(iterations):
            A = B.T @ (B * w[:, None]) + echelle * (lam * P + rappel * np.eye(B.shape[1]))
            try:
                self.coef = np.linalg.solve(A, B.T @ (w * cible))
            except np.linalg.LinAlgError:                                       # v2 : système singulier (très peu de lignes)
                self.coef = np.linalg.lstsq(A, B.T @ (w * cible), rcond=None)[0]
            r = cible - B @ self.coef
            sig = 1.4826 * np.median(np.abs(r)) + 1e-12
            w = np.minimum(1.0, 1.5 * sig / np.maximum(np.abs(r), 1e-12))      # poids de Huber
        return self

    def delta(self, x, u, paquet=20000):
        out = np.empty(len(x))
        for i in range(0, len(x), paquet):
            out[i:i + paquet] = self._base(x[i:i + paquet], u[i:i + paquet]) @ self.coef
        return out

    def monotonie(self, x_grille, u_grille):
        """min de ∂u'/∂u = 1 − ∂δ/∂u sur une grille : doit rester > 0 pour que la correction ne replie pas le plan."""
        X_, U_ = np.meshgrid(x_grille, u_grille)
        h = 1e-3 * (self.u_lim[1] - self.u_lim[0])
        d = (self.delta(X_.ravel(), U_.ravel() + h) - self.delta(X_.ravel(), U_.ravel() - h)) / (2 * h)
        return float(np.min(1 - d))


def correction_stricte(X, Y, K, xrel, TH, sp, cmax, x_max, eps, f=None, th=None, lams=(0.01, 0.1, 1.0, 10.0), plis=3,
                       mus=None, xfins=None, raccord=(0.15, 0.35), rappels=(1e-3, 1e-2, 1e-1), n_bas_min=5, u_min=None):
    """Ajuste le champ δ sur les crêtes (X, Y, ligne K). Cible : u − c_ligne, où c_ligne est la médiane de u au milieu de la
    ligne (0,2 < x/x_fin < 0,9). λ par validation croisée sur des lignes entières. Renvoie (champ, c_lignes, bilan)."""
    f = f or courbe; th = TH if th is None else th
    u0 = redresse_gen(f, X, Y, th, 1e-3, cmax)
    nl = int(K.max()) + 1
    c = np.array([np.median(u0[(K == k) & (xrel > 0.2) & (xrel < 0.9)]) if ((K == k) & (xrel > 0.2) & (xrel < 0.9)).sum() >= 3
                  else (np.median(u0[K == k]) if (K == k).any() else np.nan) for k in range(nl)])
    ok = np.isfinite(c[K]); X, u0, K, xrel = X[ok], u0[ok], K[ok], xrel[ok]
    cible = u0 - c[K]
    lims = (min(X.min(), 0), x_max, u0.min() - 0.05 * np.ptp(u0), u0.max() + 0.05 * np.ptp(u0))
    rac = None
    if mus is not None and raccord is not None:
        # le problème n'est posé que là où il a des données : lignes ayant au moins n_bas_min crêtes au bas
        nb = np.array([((K == k) & (xrel < raccord[1])).sum() for k in range(nl)])
        ks = np.flatnonzero((nb >= n_bas_min) & (c >= (u_min if u_min is not None else -np.inf)))
        u_lo, u_hi = (c[ks].min(), c[ks].max()) if len(ks) else (np.inf, -np.inf)
        rac = (np.asarray(mus), np.asarray(xfins), *raccord, u_lo, u_hi, 0.5 * float(np.median(sp)))
    rob = lambda v: float(1.4826 * np.median(np.abs(v))) if len(v) else np.nan
    score = {}
    for lam in lams:
        for rap in rappels:
            e = []
            for pli in range(plis):
                app = (K % plis) != pli
                ch = ChampCorrection(*lims, eps, raccord=rac).ajuste(X[app], u0[app], cible[app], lam, rappel=rap)
                e.append((cible[~app] - ch.delta(X[~app], u0[~app])) / sp[K[~app]])
            score[(lam, rap)] = rob(np.concatenate(e))
    # contrainte : le champ retenu ne doit pas replier le plan (∂u'/∂u > 0,2 partout) ; on prend le meilleur score qui la respecte
    grille = (np.geomspace(max(lims[0], 1e-3) + eps, x_max, 60), np.linspace(lims[2], lims[3], 60))
    for lam, rap in sorted(score, key=score.get):
        ch = ChampCorrection(*lims, eps, raccord=rac).ajuste(X, u0, cible, lam, rappel=rap)
        if ch.monotonie(*grille) > 0.2:
            break
    # bilan sur lignes laissées de côté (λ retenu) et sur toutes les lignes
    e_av, e_ap, xr_ = [], [], []
    for pli in range(plis):
        app = (K % plis) != pli
        chp = ChampCorrection(*lims, eps, raccord=rac).ajuste(X[app], u0[app], cible[app], lam, rappel=rap)
        e_av.append(cible[~app] / sp[K[~app]]); e_ap.append((cible[~app] - chp.delta(X[~app], u0[~app])) / sp[K[~app]]); xr_.append(xrel[~app])
    e_av, e_ap, xr_ = map(np.concatenate, (e_av, e_ap, xr_))
    bas, mil = xr_ < 0.1, (xr_ > 0.2) & (xr_ < 0.9)
    bilan = dict(lam=lam, rappel=rap, score_cv={str(k_): v_ for k_, v_ in score.items()}, avant_bas=rob(e_av[bas]), apres_bas=rob(e_ap[bas]), avant_milieu=rob(e_av[mil]),
                 apres_milieu=rob(e_ap[mil]), avant_tout=rob(e_av), apres_tout=rob(e_ap), points=int(len(X)),
                 monotonie=ch.monotonie(*grille))
    return ch, c, bilan


class CorrectionParLignes:
    """Correction stricte « ligne par ligne » : chaque crête observée devient exactement horizontale.
    Pour chaque ligne k ayant des crêtes au bas, δ_k(x) est une spline lissante en ln x de (u − c_k), raccordée à 0 entre
    a·x_fin et b·x_fin. Entre deux lignes voisines, u' est l'interpolation linéaire entre les courbes u = c_k + δ_k(x) :
    u' = c_k + (u − c_k − δ_k)·(c_{k+1} − c_k)/(c_{k+1} + δ_{k+1} − c_k − δ_k). C'est le redressement par interpolation entre
    lignes adjacentes, appliqué uniquement au bas des lignes. Interface identique à ChampCorrection (delta = u − u')."""

    def __init__(self, c, xfins, splines, eps, a=0.15, b=0.35):
        o = np.argsort(c)
        self.c, self.xf, self.sp_ = np.asarray(c)[o], np.asarray(xfins)[o], [splines[i] for i in o]
        self.eps, self.a, self.b = eps, a, b

    def _dk(self, k, x):
        if self.sp_[k] is None:
            return np.zeros(len(x))
        lisse = lambda t: t * t * (3 - 2 * t)
        tau = 1 - lisse(np.clip((np.maximum(x, 0) / self.xf[k] - self.a) / (self.b - self.a), 0, 1))
        return self.sp_[k](np.log(np.maximum(x, 0) + self.eps)) * tau

    def courbes(self, x):
        return np.array([self.c[k] + self._dk(k, x) for k in range(len(self.c))])          # (lignes, points)

    def delta(self, x, u):
        x = np.asarray(x, float); u = np.asarray(u, float)
        G = self.courbes(x)                                            # position de chaque ligne en u à l'abscisse x
        k = np.clip(np.sum(G <= u[None, :], axis=0) - 1, 0, len(self.c) - 2)
        i = np.arange(len(x))
        g0, g1 = G[k, i], G[k + 1, i]
        up = self.c[k] + (u - g0) * (self.c[k + 1] - self.c[k]) / np.maximum(g1 - g0, 1e-9)
        dessous, dessus = u < G[0], u > G[-1]                          # hors des lignes : on décale comme la ligne extrême
        up = np.where(dessous, u - (G[0] - self.c[0]), up)
        up = np.where(dessus, u - (G[-1] - self.c[-1]), up)
        return u - up

    def monotonie(self, x_grille, u_grille=None):
        """min sur x de (écart entre lignes voisines après déformation) / (écart avant) : > 0 si les lignes ne se croisent pas."""
        G = self.courbes(np.asarray(x_grille, float))
        return float(np.min(np.diff(G, axis=0) / np.diff(self.c)[:, None]))


def correction_par_lignes(X, Y, K, xrel, TH, sp, cmax, eps, xfins, n_bas_min=5, lams=(0.1, 1.0, 10.0, 100.0), a=0.15, b=0.35):
    """Ajuste CorrectionParLignes. λ (lissage de chaque δ_k) est choisi par validation croisée sur des points laissés de côté
    le long de chaque ligne (un point sur deux, rangés par x). Renvoie (correction, c_lignes, bilan)."""
    from scipy.interpolate import BSpline
    u0 = redresse(X, Y, TH, cmax=cmax)
    nl = len(xfins)
    c = np.array([np.median(u0[(K == k) & (xrel > 0.2) & (xrel < 0.9)]) if ((K == k) & (xrel > 0.2) & (xrel < 0.9)).sum() >= 3
                  else np.nan for k in range(nl)])
    rob = lambda v: float(1.4826 * np.median(np.abs(v))) if len(v) else np.nan
    D2 = lambda n: np.diff(np.eye(n), 2, axis=0)

    def spline_ligne(s, r, lam, n=8):
        lo, hi = s.min(), s.max()
        if hi - lo < 1e-6:
            return lambda q: np.full(np.shape(q), np.median(r))
        t = np.r_[[lo] * 4, np.linspace(lo, hi, n - 2)[1:-1], [hi] * 4]
        B = BSpline.design_matrix(s, t, 3).toarray(); P = D2(B.shape[1]).T @ D2(B.shape[1])
        w = np.ones(len(s))
        for _ in range(5):
            coef = np.linalg.solve(B.T @ (B * w[:, None]) + lam * np.trace(B.T @ B) / max(np.trace(P), 1e-12) * P + 1e-9 * np.eye(B.shape[1]), B.T @ (w * r))
            res = r - B @ coef; sig = 1.4826 * np.median(np.abs(res)) + 1e-12
            w = np.minimum(1, 1.5 * sig / np.maximum(np.abs(res), 1e-12))
        return lambda q: BSpline(t, coef, 3)(np.clip(q, lo, hi))

    def construit(masque, lam):
        spl = []
        for k in range(nl):
            m = masque & (K == k) & (xrel < 0.6)
            if not np.isfinite(c[k]) or ((K == k) & (xrel < b) & masque).sum() < n_bas_min:
                spl.append(None); continue
            spl.append(spline_ligne(np.log(X[m] + eps), u0[m] - c[k], lam))
        ok = np.isfinite(c)
        return CorrectionParLignes(c[ok], np.asarray(xfins)[ok], [s_ for s_, o_ in zip(spl, ok) if o_], eps, a, b), ok

    rang = np.zeros(len(X), int)
    for k in range(nl):
        idx = np.flatnonzero(K == k); rang[idx[np.argsort(X[idx])]] = np.arange(len(idx))
    pair = rang % 2 == 0
    score = {}
    for lam in lams:
        e = []
        for app in (pair, ~pair):
            cor, ok = construit(app, lam)
            t_ = ~app & np.isfinite(c[K]) & (xrel < b)
            e.append((u0[t_] - cor.delta(X[t_], u0[t_]) - c[K[t_]]) / sp[K[t_]])
        score[lam] = rob(np.concatenate(e))
    lam = min(score, key=score.get)
    cor, ok = construit(np.ones(len(X), bool), lam)
    t_ = np.isfinite(c[K]) & (xrel < b)
    avant = rob((u0[t_] - c[K[t_]]) / sp[K[t_]])
    bas = np.isfinite(c[K]) & (xrel < 0.1)
    bilan = dict(mode='lignes', lam=lam, score_cv={str(k_): v_ for k_, v_ in score.items()}, avant_bas=rob((u0[bas] - c[K[bas]]) / sp[K[bas]]),
                 apres_bas_cv=score[lam], avant_bas_035=avant, lignes_corrigees=int(sum(s_ is not None for s_ in cor.sp_)),
                 monotonie=cor.monotonie(np.geomspace(max(X.min(), 1e-3), np.max(xfins), 200)), points=int(len(X)))
    return cor, c, bilan
