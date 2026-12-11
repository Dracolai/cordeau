"""v4 — noms isotopiques en Si–CsI : toute la carte d'un coup, avec une mesure d'ambiguïté (étape 40).

En Si–CsI, l'ordonnée à l'origine u d'une ligne (lumière nulle) est biaisée par le seuil de lumière du CsI, d'une quantité
qui dépend de l'élément. La v3 nommait groupe par groupe (Z croissants, gain proche de celui du groupe précédent) et ne
calculait jamais de deuxième solution : ses erreurs étaient silencieuses (banc isotopique, étape 39). Ici :
    ln u_i = ln E(Z_i, A_i ; d_Si) + c_k(i) + e_i,      e_i ~ N(0, σ_r²)        k : groupe de lignes d'un même élément
    c_(k+1) − c_k ~ N(0, (Z_(k+1) − Z_k) σ_Δ²)                                  c_1 libre (il porte le gain)
σ_Δ = 0,20 est mesuré hors de CSHINE, sur les sept cartes Si–CsI en Z dont l'identification est validée (écart-type du
biais d'un élément au suivant, pas entre éléments Z ≤ 4 ; étape 40). σ_r est estimé sur la meilleure solution, sans
descendre sous la reproductibilité de l'ordonnée à l'origine entre deux lectures (3 %, mesurée sur les mêmes cartes).
On énumère tous les découpages des lignes en groupes contigus, tous les Z croissants et, dans chaque groupe, tous les
appariements ordonnés aux noyaux liés ; un groupe d'une seule ligne reçoit l'isotope le plus lié (A non mesuré).
Chaque solution est notée par −2 ln L, les c_k étant intégrés (c_1 sous un a priori plat, le même pour toutes). Le nom
d'une ligne est ambigu si une solution à moins de Δχ² = 6 de la meilleure lui en donne un autre."""
from itertools import combinations, product
import numpy as np

SIG_DELTA = 0.20      # biais de lumière, d'un élément au suivant (en ln) ; mesuré sur les cartes Si–CsI en Z (étape 40)
SIG_R_MIN = 0.03      # plancher de σ_r : reproductibilité de l'ordonnée à l'origine entre deux lectures d'une même carte
                      # (Z ≤ 6, sept cartes Si–CsI hors CSHINE : 0,046/√2 ; étape 40). Avec 1 %, une solution fausse qui
                      # s'ajuste trop bien faisait rejeter la bonne (essai sans p du banc isotopique)
ECHELLE_ABS = 0.08    # écart d'échelle absolue entre tables d'arrêt et calibration publiée (mode Z, étape 20)
TOL_ORIGINE = 0.10    # garde : ordonnée à l'origine au moins à 90 % du ΔE le plus haut observé sur la ligne


def garde_origine(y, w, u, mus, y0, tol=TOL_ORIGINE):
    """En Si–CsI, ΔE est maximal à lumière nulle : l'ordonnée à l'origine d'une ligne ne peut pas tomber nettement sous
    le ΔE le plus haut observé sur la ligne (quantile à 99 %, pondéré par les coups, des cases à moins d'un quart
    d'espacement). Sinon l'extrapolation de la fonction en x = 0 a échoué et la ligne n'est pas nommée.
    Renvoie, pour chaque ligne, (valide, ΔE à 99 %)."""
    mus = np.asarray(mus, float); dmu = np.median(np.diff(mus)) if len(mus) > 2 else 0.05 * mus[0]
    out = []
    for mu, y0_ in zip(mus, y0):
        m = (np.abs(u - mu) < 0.25 * dmu) & (w > 0)
        if not m.any():
            out.append((True, float('nan'))); continue
        o = np.argsort(y[m]); c = np.cumsum(w[m][o]); q99 = float(y[m][o][np.searchsorted(c, 0.99 * c[-1])])
        out.append((bool(y0_ >= (1 - tol) * q99), q99))
    return out


def _note(ly, lE, groupes, Zt, As, sig_r, sig_d, ancre=None):
    K = len(groupes); s = np.empty(K); ss = np.empty(K); nk = np.empty(K)
    for k, (g, Z, A_) in enumerate(zip(groupes, Zt, As)):
        r = ly[g[0]:g[-1] + 1] - np.array([lE[(Z, a)] for a in A_])
        s[k], ss[k], nk[k] = r.sum(), (r ** 2).sum(), len(r)
    M = np.diag(nk / sig_r ** 2); lnprior = 0.0
    for k in range(K - 1):
        v = (Zt[k + 1] - Zt[k]) * sig_d ** 2; w = 1.0 / v
        M[k, k] += w; M[k + 1, k + 1] += w; M[k, k + 1] -= w; M[k + 1, k] -= w; lnprior += np.log(v)
    b = s / sig_r ** 2; q0 = ss.sum() / sig_r ** 2
    if ancre is not None:                              # gain connu : c_1 ~ N(−ln g, σ²)
        M[0, 0] += 1 / ancre[1] ** 2; b[0] += ancre[0] / ancre[1] ** 2; q0 += ancre[0] ** 2 / ancre[1] ** 2
    c = np.linalg.solve(M, b)
    q = q0 - b @ c
    intra = float((ss - s ** 2 / nk).sum())
    return float(q + np.linalg.slogdet(M)[1] + lnprior), intra, c


def nomme(y0, iso, lE, A_seul, sig_d=SIG_DELTA, seuil=6.0, sig_min=SIG_R_MIN, iterations=10, gain=None):
    """y0 : ordonnées à l'origine des lignes, croissantes ; iso : {Z: [A liés, par énergie croissante]} ;
    lE : {(Z, A): ln E(d_Si)} ; A_seul : {Z: A} pour un groupe d'une seule ligne ; gain : gain ΔE connu (MeV par unité
    d'axe), qui fixe c_1 = −ln g à ECHELLE_ABS et σ_Δ près (biais du premier élément).
    Renvoie la meilleure solution, son Δχ² à la meilleure solution de noms différents, et, pour chaque ligne, les noms
    des solutions à moins de `seuil`."""
    ly = np.log(np.asarray(y0, float)); n = len(ly); Zs = sorted(iso)
    cles = []
    for K in range(1, min(n, len(Zs)) + 1):
        for coupes in combinations(range(1, n), K - 1):
            bornes = (0,) + coupes + (n,)
            groupes = [tuple(range(a, b)) for a, b in zip(bornes[:-1], bornes[1:])]
            for Zt in combinations(Zs, K):
                if any(len(g) > len(iso[Z]) for g, Z in zip(groupes, Zt)):
                    continue
                choix = [[(A_seul[Z],)] if len(g) == 1 else list(combinations(iso[Z], len(g))) for g, Z in zip(groupes, Zt)]
                cles += [(tuple(groupes), Zt, As) for As in product(*choix)]
    ancre = None if gain is None else (-np.log(gain), float(np.hypot(ECHELLE_ABS, sig_d)))
    sig_r, meil = 0.03, None
    for _ in range(iterations):
        notes = [_note(ly, lE, g, Zt, As, sig_r, sig_d, ancre) for g, Zt, As in cles]
        i0 = int(np.argmin([t[0] for t in notes])); K0 = len(cles[i0][0])
        sig_new = max(np.sqrt(notes[i0][1] / max(n - K0, 1)), sig_min)
        if i0 == meil and abs(sig_new / sig_r - 1) < 1e-3:
            break
        meil, sig_r = i0, sig_new
    m2 = np.array([t[0] for t in notes]); d = m2 - m2[meil]

    def noms(cle):
        g, Zt, As = cle; out = [None] * n
        for gr, Z, A_ in zip(g, Zt, As):
            for i, a in zip(gr, A_):
                out[i] = (Z, a)
        return tuple(out)

    def seul(cle):
        out = [False] * n
        for gr in cle[0]:
            if len(gr) == 1:
                out[gr[0]] = True
        return out
    N0 = noms(cles[meil]); S0 = seul(cles[meil])
    autres = [d[j] for j in range(len(cles)) if noms(cles[j]) != N0]
    dchi2 = float(min(autres)) if autres else float('inf')
    plaus = [set() for _ in range(n)]
    proches = np.argsort(d)
    for j in proches:
        if d[j] >= seuil:
            break
        for i, za in enumerate(noms(cles[j])):
            plaus[i].add(za)
    lignes = [dict(nom=N0[i], A_mesure=not S0[i], plausibles=sorted(plaus[i]), ferme=(len(plaus[i]) == 1 and not S0[i]))
              for i in range(n)]
    g, Zt, As = cles[meil]
    return dict(attribution=list(N0), dchi2=dchi2, sig_r=float(sig_r), solutions=len(cles), lignes=lignes,
                groupes=[dict(Z=int(Z), lignes=list(gr), c=float(c_)) for gr, Z, c_ in zip(g, Zt, _note(ly, lE, g, Zt, As, sig_r, sig_d, ancre)[2])],
                classement=[dict(noms=[f'{a}-{z}' for z, a in noms(cles[j])], dchi2=round(float(d[j]), 2)) for j in proches[:5]])


# =====================================================================================================================
# v5, ESSAYÉ ET REJETÉ (étape 41) : sur le banc isotopique, une troncature avec gain (seuil 300, sans p) est nommée de
# travers sous des noms fermes (31 % des coups), ce que le critère pré-enregistré interdit. Gardé pour la trace ; la chaîne
# utilise nomme() (v4).
# v5 (PREENREGISTREMENT_v5_2026-10-24.md) : biais structuré au lieu d'une marche aléatoire par élément.
#     ln c_i − ln E(d_Si ; Z_i, A_i) = β₀ − θ·(c₁/c_i) + β₂·Z_i + e_i
# θ = δ/c₁ : décalage additif de l'ordonnée (il frappe la plus basse ligne, d'où le grand « premier pas » des cartes en Z) ;
# β₂ : tendance en Z du biais de lumière. A priori mesurés hors de CSHINE (biais_lumiere_sicsi.py, 7 cartes Si–CsI en Z,
# 8 premières lignes, masses non arrondies) : β₂ ~ N(−0,028 ; 0,028²), θ ~ N(0 ; 0,41²) ; β₀ plat, ou N(−ln g ; 0,08²) si
# le gain ΔE est connu. Les lignes sont appariées dans l'ordre à tous les noyaux liés ; −2 ln L = Q_min + ln det.
MU2_V5, SIG2_V5, SIG_THETA_V5 = -0.028, 0.028, 0.41


def nomme_v5(y0, cand, lE, seuil=6.0, sig_min=SIG_R_MIN, iterations=10, gain=None):
    """y0 : ordonnées à l'origine, croissantes ; cand : noyaux liés (Z, A) rangés par E(d_Si) croissante ; lE : {(Z, A): ln E}.
    Mêmes sorties que nomme()."""
    ly = np.log(np.asarray(y0, float)); n, m = len(ly), len(cand)
    combis = np.array(list(combinations(range(m), n)))                     # appariements ordonnés : n lignes parmi m noyaux
    lEc = np.array([lE[za] for za in cand]); Zc = np.array([za[0] for za in cand], float)
    R = ly[None, :] - lEc[combis]                                          # écarts, un appariement par ligne du tableau
    X = np.stack([np.ones_like(R), np.broadcast_to(-np.exp(ly[0] - ly), R.shape), Zc[combis]], axis=2)
    P = np.diag([0.0 if gain is None else 1 / ECHELLE_ABS ** 2, 1 / SIG_THETA_V5 ** 2, 1 / SIG2_V5 ** 2])
    mu = np.array([0.0 if gain is None else -np.log(gain), 0.0, MU2_V5])

    def notes(sig_r):
        A = np.einsum('kni,knj->kij', X, X) / sig_r ** 2 + P
        b = np.einsum('kni,kn->ki', X, R) / sig_r ** 2 + P @ mu
        beta = np.linalg.solve(A, b[..., None])[..., 0]
        q = (R ** 2).sum(1) / sig_r ** 2 + mu @ P @ mu - (b * beta).sum(1)
        res = R - np.einsum('kni,ki->kn', X, beta)
        return q + np.linalg.slogdet(A)[1], (res ** 2).sum(1)

    sig_r, meil = 0.03, None
    for _ in range(iterations):
        m2, rss = notes(sig_r); i0 = int(np.argmin(m2))
        sig_new = max(float(np.sqrt(rss[i0] / max(n - 3, 1))), sig_min)
        if i0 == meil and abs(sig_new / sig_r - 1) < 1e-3:
            break
        meil, sig_r = i0, sig_new
    m2, _ = notes(sig_r); d = m2 - m2[meil]
    noms = lambda j: tuple(cand[k] for k in combis[j])
    N0 = noms(meil)
    autres = d[np.any(combis != combis[meil], axis=1)]
    dchi2 = float(autres.min()) if len(autres) else float('inf')
    plaus = [set() for _ in range(n)]
    proches = np.argsort(d)
    for j in proches:
        if d[j] >= seuil:
            break
        for i, za in enumerate(noms(j)):
            plaus[i].add(za)
    lignes = [dict(nom=N0[i], A_mesure=len({a for z, a in plaus[i] if z == N0[i][0]}) == 1, plausibles=sorted(plaus[i]),
                   ferme=len(plaus[i]) == 1) for i in range(n)]
    return dict(attribution=list(N0), dchi2=dchi2, sig_r=float(sig_r), solutions=len(combis), lignes=lignes,
                classement=[dict(noms=[f'{a}-{z}' for z, a in noms(j)], dchi2=round(float(d[j]), 2)) for j in proches[:5]])
