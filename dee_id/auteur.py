"""Procédé de l'auteur (10 décembre 2026), appliqué à la lettre : les charges d'abord, les isotopes ensuite.

    1. La carte est redressée et projetée sur son ordonnée : un spectre à pics (fait par le moteur).
    2. CHARGES. Les étiquettes donnent des charges connues. Entre deux étiquettes, les charges se suivent sans trou
       (H, He, Li, …) : les lignes y sont comptées (comptage à deux étiquettes du moteur, quand il est cohérent), puis tous
       les autres pics sont rattachés à leur charge, chaque écart entre pics valant un nombre entier de charges (0 entre
       deux isotopes, 1 entre deux charges voisines, 2 par exception quand une charge manque). Au-delà des étiquettes, on
       continue de proche en proche. On vérifie la cohérence : aucune charge absente entre les étiquettes.
    3. ISOTOPES. Dans chaque groupe de charge, la projection des données est ajustée par une somme de pics : des gaussiennes,
       ou des gaussiennes à queue si l'erreur d'ajustement est meilleure. Chaque pic est un isotope ; son intensité est
       l'aire du pic.
    4. NOMS. Le pic le plus intense d'un groupe est l'isotope le plus stable de l'élément (vallée de stabilité). Les autres
       sont placés à partir de lui, sur les noyaux qui existent (pas de ⁵He, ⁵Li, ⁸Be, ⁹B…). Si cette lecture est impossible
       (plus de pics d'un côté qu'il n'existe de noyaux), l'ancre est décalée du moins possible.
    5. Tout le monde reçoit une étiquette : chaque pic, chaque ligne, chaque groupe ; un groupe à un seul pic porte la masse
       de l'isotope le plus stable. Le tout va dans la carte N–Z.

Aucun seuil ne laisse un pic sans nom. Ce module ne lit pas la vérité et ne garantit rien : il applique le procédé."""
import itertools
import numpy as np

# isotope le plus stable (le plus abondant dans la nature) de chaque élément
STABLE = {1: 1, 2: 4, 3: 7, 4: 9, 5: 11, 6: 12, 7: 14, 8: 16, 9: 19, 10: 20, 11: 23, 12: 24, 13: 27, 14: 28, 15: 31, 16: 32, 17: 35, 18: 40, 19: 39, 20: 40,
          21: 45, 22: 48, 23: 51, 24: 52, 25: 55, 26: 56, 27: 59, 28: 58, 29: 63, 30: 64, 31: 69, 32: 74, 33: 75, 34: 80, 35: 79, 36: 84, 37: 85, 38: 88, 39: 89,
          40: 90, 41: 93, 42: 98, 43: 98, 44: 102, 45: 103, 46: 106, 47: 107, 48: 114, 49: 115, 50: 120, 51: 121, 52: 130, 53: 127, 54: 132, 55: 133, 56: 138,
          57: 139, 58: 140, 59: 141, 60: 142}
# noyaux qui existent (liés), pris dans une fenêtre autour de la stabilité ; les absents font les « trous » : ⁵He, ⁵Li, ⁸Be, ⁹B, ¹⁶F, ¹⁹Na…
EXISTENT = {1: (1, 2, 3), 2: (3, 4, 6, 8), 3: (6, 7, 8, 9, 11), 4: (7, 9, 10, 11, 12, 14), 5: (8, 10, 11, 12, 13, 14, 15), 6: tuple(range(9, 19)),
            7: tuple(range(12, 22)), 8: tuple(range(13, 23)), 9: tuple(range(17, 25)), 10: tuple(range(17, 26)), 11: tuple(range(20, 29)), 12: tuple(range(20, 30)),
            13: tuple(range(23, 33)), 14: tuple(range(24, 34)), 15: tuple(range(27, 37)), 16: tuple(range(28, 38)), 17: tuple(range(31, 41)), 18: tuple(range(32, 46)),
            19: tuple(range(35, 51)), 20: tuple(range(36, 53))}       # K jusqu'à ⁵⁰K, Ca jusqu'à ⁵²Ca : ⁴⁶Ca et ⁴⁸Ca (stables) compris
ZMAX = 60
VALLEE = 1.0                                                  # poids du critère de peuplement dans le choix des noms d'un groupe (0 : règle du pic le plus intense seule)
LOCAL = True                                                  # redressement local de chaque charge avant sa projection
COLONNES = True                                               # écarte des projections une colonne anormalement chargée au bord gauche de la carte
LARGEUR_VOISINES = True                                       # reprise d'une charge dont le pic est bien plus large que ceux des charges voisines
ECHELLES = (1.0, 1.1, 0.9, 1.2, 1.3, 1.4, 1.5, 1.6)           # écartement des isotopes rapporté à celui des tables : 1 d'abord


A_EAL = lambda Z: 2.072 * Z + 2.32e-3 * Z ** 2               # masse moyenne le long de la vallée de stabilité (Charity 1998), comme le moteur gelé


def noyaux(Z):
    """Masses possibles pour un élément : les noyaux qui existent (éléments légers), sinon une fenêtre qui couvre l'isotope le
    plus abondant et la masse EAL (au-delà de Z = 20 elles s'écartent : Kr, Z ≥ 45)."""
    if Z in EXISTENT:
        return EXISTENT[Z]
    a = STABLE.get(Z, 2 * Z); e = int(round(A_EAL(Z))); return tuple(range(min(a, e) - 4, max(a, e) + 7))


def densite(t, c):
    """Forme normalisée (aire 1) d'un pic : gaussienne, ou gaussienne à queue exponentielle (c['tau'] ≠ 0, signe = côté de la queue)."""
    from scipy.special import erfcx
    t = np.asarray(t, float); sg = c['sigma']; tau = c.get('tau') or 0.0; mu = c.get('mu', c['u'])
    if not tau:
        return np.exp(-0.5 * ((t - mu) / sg) ** 2) / (sg * np.sqrt(2 * np.pi))
    s = 1.0 if tau > 0 else -1.0; ta = abs(tau); x = s * (t - mu) / sg; a = sg / ta; z = (a - x) / np.sqrt(2)
    loin = z < -20                                           # très loin dans la queue : forme limite, sans débordement
    y = np.empty_like(x); y[~loin] = np.exp(-0.5 * x[~loin] ** 2) * erfcx(z[~loin]) / (2 * ta); y[loin] = np.exp(0.5 * a * a - a * x[loin]) / ta
    return y


def persistance(H):
    """Persistance topologique des maxima d'un spectre (homologie persistante de dimension 0 des sur-niveaux) : chaque maximum
    local naît à sa hauteur et meurt à la hauteur du col où sa bosse rejoint une bosse plus haute. Renvoie [(indice, naissance,
    mort)], la bosse la plus haute mourant à 0. Un vrai pic a une grande persistance ; une fluctuation, une petite."""
    n = len(H); ordre = np.argsort(-np.asarray(H, float), kind='stable'); parent = -np.ones(n, int); sommet = {}; out = []

    def racine(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i

    for i in ordre:
        i = int(i); parent[i] = i; sommet[i] = i
        for v in (i - 1, i + 1):
            if 0 <= v < n and parent[v] >= 0:
                a, b = racine(i), racine(v)
                if a == b:
                    continue
                haut_, bas_ = (a, b) if H[sommet[a]] >= H[sommet[b]] else (b, a)
                if sommet[bas_] != i:                        # la bosse la plus basse meurt au col
                    out.append((sommet[bas_], float(H[sommet[bas_]]), float(H[i])))
                parent[bas_] = haut_
    r = racine(int(ordre[0])); out.append((sommet[r], float(H[sommet[r]]), 0.0))
    return out


def projection(u, w, bas, haut, q=0.0, nb=None):
    """Projection d'un groupe sur la coordonnée redressée. Une case de la carte couvre une étendue q de cette coordonnée : son
    contenu est réparti sur cette étendue (et non posé en son centre), ce qui permet un pas plus fin que la case sans créer de
    peigne. Renvoie (H, centres, pas)."""
    from scipy.ndimage import uniform_filter1d
    if nb is None:
        pas = max(q / 8.0, (haut - bas) / 160.0); nb = int(np.clip(np.ceil((haut - bas) / pas), 16, 400))
    bords = np.linspace(bas - q, haut + q, nb + 1 + 2 * int(np.ceil(q * nb / (haut - bas)))) if q > 0 else np.linspace(bas, haut, nb + 1)
    pas = float(bords[1] - bords[0]); sel = (u >= bords[0]) & (u < bords[-1]); H, _ = np.histogram(u[sel], bins=bords, weights=w[sel]); t = 0.5 * (bords[:-1] + bords[1:])
    m = int(round(q / pas)) if q > 0 else 1
    if m >= 2:
        H = uniform_filter1d(H.astype(float), size=m, mode='constant')
    dans = (t >= bas) & (t < haut)
    return H[dans], t[dans], pas


def redresse_local(x, u, w, bas, haut, q=0.0, dmax=None):
    """Redressement local d'une charge. Quand les lignes d'un élément ne sont pas tout à fait plates (elles dérivent de quelques
    unités le long de la carte), leur projection se brouille et les isotopes se fondent en une seule bosse. La charge est coupée
    en tranches d'énergie résiduelle de même contenu ; chaque tranche est recalée sur l'ensemble des autres par corrélation ; la
    dérive retenue est une courbe lisse de x, de moyenne nulle. Gardé seulement si la projection en sort plus piquée, et si la
    dérive reste bien plus petite que l'écart entre deux isotopes (dmax) : au-delà, une tranche pourrait être recalée sur
    l'isotope voisin.
    Renvoie (x des nœuds, dérive aux nœuds), à retrancher de u, ou None."""
    from scipy.ndimage import gaussian_filter1d
    sel = (u >= bas) & (u < haut) & (w > 0)
    if haut <= bas or w[sel].sum() < 500:
        return None
    xg, ug, wg = x[sel], u[sel], w[sel]; nb = int(np.clip((haut - bas) / max(q / 4.0, (haut - bas) / 160.0), 48, 320)); bords = np.linspace(bas, haut, nb + 1); pas = float(bords[1] - bords[0])
    ns = int(np.clip(wg.sum() // 300, 4, 12)); o = np.argsort(xg, kind='stable'); cw = np.cumsum(wg[o]); parts = np.split(o, np.searchsorted(cw, np.linspace(0, cw[-1], ns + 1)[1:-1]))
    if any(len(p) < 5 for p in parts):
        return None
    lis = max(1.0, 0.5 * q / pas); hist = lambda p, d=0.0: gaussian_filter1d(np.histogram(ug[p] - d, bins=bords, weights=wg[p])[0].astype(float), lis)
    d = np.zeros(ns); poids = np.array([wg[p].sum() for p in parts]); dmax = float(dmax) if dmax else (haut - bas) / 8.0; kmax = max(2, int(np.ceil(dmax / pas))); net = lambda dd: float(np.sum(sum(hist(p, dd[k]) for k, p in enumerate(parts)) ** 2))
    n0 = net(d)
    for _ in range(4):
        hs = [hist(p, d[k]) for k, p in enumerate(parts)]; tout = sum(hs)
        for k in range(ns):
            ref = tout - hs[k]; cc = np.correlate(ref, hs[k], mode='full')[nb - 1 - kmax:nb + kmax]; j = int(np.argmax(cc)); dec = float(j - kmax)
            if 0 < j < len(cc) - 1 and cc[j - 1] + cc[j + 1] - 2 * cc[j] < 0:
                dec += 0.5 * (cc[j - 1] - cc[j + 1]) / (cc[j - 1] + cc[j + 1] - 2 * cc[j])
            d[k] -= 0.7 * dec * pas                           # la tranche est en retard de dec cases sur les autres : on la remonte d'autant
        d -= np.sum(d * poids) / poids.sum(); d = np.clip(d, -dmax, dmax)
    d = np.array([np.median(d[max(0, k - 1):k + 2]) for k in range(ns)]); d -= np.sum(d * poids) / poids.sum()
    if net(d) < 1.03 * n0 or np.abs(d).max() < 0.25 * pas or np.abs(d).max() >= 0.98 * dmax:      # pas plus piqué, dérive nulle, ou dérive au plafond (douteuse)
        return None
    return np.array([float(np.sum(xg[p] * wg[p]) / wg[p].sum()) for p in parts]), d


def segmente(u, w, bas, haut, q=0.0, kmax=8, smax=None):
    """Segmentation de la projection d'un groupe de charge en pics, par essais.
      1. Candidats : maxima de la projection lissée à trois échelles, gardés si leur persistance topologique dépasse le bruit de
         comptage (3 écarts-types) ; classés par persistance.
      2. Hypothèses : K = 1, 2, … pics (les K plus persistants), chacune avec ou sans une gaussienne large pour le bruit, en
         plus d'un fond constant ; même largeur pour tous les pics, puis largeurs libres si l'erreur le justifie.
      3. Choix : l'hypothèse de plus petit BIC (χ² de Poisson plus ln(n) par paramètre).
    q : pas des cases de la carte vu dans u (pas de projection plus fine). Renvoie dict(composantes [u, sigma, aire, bruit],
    fond, chi2, ndf, pas, essais) ou None."""
    from scipy.optimize import least_squares
    from scipy.ndimage import gaussian_filter1d
    sel = (u >= bas) & (u < haut)
    if w[sel].sum() < 30 or haut <= bas:
        return None
    H, t, pas = projection(u, w, bas, haut, q); nb = len(t); cand = {}; lis = 1.0                           # la répartition sur la case a déjà lissé la projection
    for ech in (lis, 2.0 * lis, 4.0 * lis):
        Hs = gaussian_filter1d(H, ech)
        for i, nais, mort in persistance(Hs):
            if nais >= 5 and nais - mort >= 3.0 * np.sqrt(max(nais, 1.0) / (2.0 * np.sqrt(np.pi) * np.hypot(ech, q / pas / np.sqrt(12.0)))):     # bruit de comptage de la projection, étalée sur la case puis lissée à cette échelle
                k = next((k for k in cand if abs(k - i) <= 2 * ech), None)
                if k is None:
                    cand[i] = nais - mort                    # échelle la plus fine où le pic apparaît : sa position ; plus grande persistance : son rang
                else:
                    cand[k] = max(cand[k], nais - mort)
    if not cand:
        cand = {int(np.argmax(H)): float(H.max())}
    rang = sorted(cand, key=lambda i: -cand[i]); H1 = gaussian_filter1d(H, lis); i0 = rang[0]; demi = 0.5 * H1[i0]
    g = next((k for k in range(1, nb) if i0 - k < 0 or H1[i0 - k] < demi), nb); d = next((k for k in range(1, nb) if i0 + k >= nb or H1[i0 + k] < demi), nb)
    s0 = float(np.clip(min(g, d) * pas / 1.177, max(0.35 * q, 0.8 * pas), (haut - bas) / 4.0)); err = np.sqrt(np.maximum(gaussian_filter1d(H, 1.5 * lis), 1.0)); n = len(t)
    if smax:                                                 # largeur plafonnée par la résolution des charges voisines : une bosse large est faite de plusieurs pics
        s0 = float(min(s0, smax))

    def modele(p, K, bruit, libres):
        y = np.full(n, p[0]); k0 = 1
        if bruit:
            y = y + p[1] * np.exp(-0.5 * ((t - p[2]) / p[3]) ** 2); k0 = 4
        if libres:
            for k in range(K):
                y = y + p[k0 + 3 * k] * np.exp(-0.5 * ((t - p[k0 + 3 * k + 1]) / p[k0 + 3 * k + 2]) ** 2)
        else:
            for k in range(K):
                y = y + p[k0 + 1 + 2 * k] * np.exp(-0.5 * ((t - p[k0 + 2 + 2 * k]) / p[k0]) ** 2)
        return y

    def ajuste(pos, bruit, libres, sig=None):
        K = len(pos); p0 = [max(float(np.percentile(H, 10)), 0.0)]; lo = [0.0]; hi = [max(float(H.max()), 1.0)]
        if bruit:
            sn = max(6.0 * s0, (haut - bas) / 5.0)                # le bruit est large : il ne doit pas pouvoir passer pour un épaulement
            p0 += [0.05 * float(H.max()), 0.5 * (bas + haut), 1.5 * sn]; lo += [0.0, bas, sn]; hi += [float(H.max()) + 1.0, haut, max(haut - bas, 2.0 * sn)]
        if not libres:
            p0 += [s0]; lo += [max(0.4 * s0, 0.5 * pas)]; hi += [max(min(2.5 * s0, smax), 0.6 * pas) if smax else 2.5 * s0]
        for k, m in enumerate(pos):
            a = max(float(np.interp(m, t, H1)) - p0[0], 1.0)
            if libres:
                sk = sig[k] if sig else s0; p0 += [a, m, sk]; lo += [0.0, m - 1.2 * s0, max(0.7 * sk, 0.5 * pas)]; hi += [np.inf, m + 1.2 * s0, max(min(1.4 * sk, 1.1 * smax) if smax else 1.4 * sk, 0.8 * pas, 0.71 * sk)]
            else:
                p0 += [a, m]; lo += [0.0, m - 1.2 * s0]; hi += [np.inf, m + 1.2 * s0]
        p0 = np.minimum(np.maximum(p0, np.array(lo) + 1e-9), np.where(np.isfinite(hi), np.array(hi) - 1e-9, np.inf))
        sol = least_squares(lambda p: (modele(p, K, bruit, libres) - H) / err, p0, bounds=(lo, hi), max_nfev=300)
        chi = float(np.sum(sol.fun ** 2)); return chi + len(p0) * np.log(n), chi, sol.x

    essais = []
    try:
        for K in range(1, min(len(rang), kmax) + 1):
            pos = sorted(float(t[i]) for i in rang[:K])
            for bruit in (False, True):
                bic, chi, p = ajuste(pos, bruit, False); essais.append((bic, chi, K, bruit, False, p))
        bic, chi, K, bruit, _, p = min(essais, key=lambda e: e[0]); k0 = 4 if bruit else 1
        pos = [float(p[k0 + 2 + 2 * k]) for k in range(K)]; r2 = ajuste(pos, bruit, True, sig=[float(p[k0])] * K)       # largeurs libres : gardées si le BIC baisse
        libres = r2[0] < bic
        if libres:
            bic, chi, p = r2
        for _ in range(3):                                   # épaulements : un pic sans maximum propre ; on teste un pic de plus là où le résidu est le plus net
            k0 = 4 if bruit else 1; pos = [float(p[k0 + 3 * k + 1]) if libres else float(p[k0 + 2 + 2 * k]) for k in range(K)]
            sg = [float(p[k0 + 3 * k + 2]) if libres else float(p[k0]) for k in range(K)]; R = gaussian_filter1d((H - modele(p, K, bruit, libres)) / err, max(1.0, 0.7 * float(np.median(sg)) / pas))
            R[np.min(np.abs(t[:, None] - np.array(pos)[None, :]), axis=1) < 1.5 * float(np.median(sg))] = -np.inf
            j = int(np.argmax(R))
            if not np.isfinite(R[j]) or R[j] < 1.5:
                break
            r3 = ajuste(sorted(pos + [float(t[j])]), bruit, libres, sig=sorted(sg + [float(np.median(sg))]) if libres else None)
            if r3[0] >= bic:
                break
            bic, chi, p = r3; K += 1; essais.append((bic, chi, K, bruit, libres, p))
    except Exception:
        return None
    comp = []; k0 = 4 if bruit else 1
    for k in range(K):
        a, m, sg = (p[k0 + 3 * k], p[k0 + 3 * k + 1], p[k0 + 3 * k + 2]) if libres else (p[k0 + 1 + 2 * k], p[k0 + 2 + 2 * k], p[k0])
        comp.append(dict(u=float(m), sigma=float(sg), aire=float(a * sg * np.sqrt(2 * np.pi) / pas)))
    comp = sorted((c for c in comp if c['aire'] >= 10.0), key=lambda c: c['u'])
    if not comp:
        return None
    if bruit and p[1] > 0:
        comp.append(dict(u=float(p[2]), sigma=float(p[3]), aire=float(p[1] * p[3] * np.sqrt(2 * np.pi) / pas), bruit=True))
    return dict(composantes=comp, fond=float(p[0] / pas), chi2=float(chi), ndf=int(n - len(p)), pas=pas, forme='gaussienne',
                essais=dict(candidats=len(rang), pics=int(K), bruit=bool(bruit), largeurs_libres=bool(libres), hypotheses=len(essais) + 1))


def avec_queue(u, w, bas, haut, fit, q=0.0):
    """Même projection, mêmes pics, mais chaque pic est une gaussienne à queue exponentielle (une queue commune au groupe, d'un
    côté ou de l'autre). Gardée si l'erreur d'ajustement est meilleure (critère BIC : un paramètre de plus). Renvoie l'ajustement retenu (forme = 'gaussienne' ou 'queue')."""
    from scipy.optimize import least_squares
    from scipy.ndimage import gaussian_filter1d
    C = fit['composantes']; brs = [bool(c.get('bruit')) for c in C]; H, t, pas = projection(u, w, bas, haut, q)
    s0 = float(np.median([c['sigma'] for c in C if not c.get('bruit')] or [c['sigma'] for c in C])); err = np.sqrt(np.maximum(gaussian_filter1d(H, max(1.0, 0.5 * s0 / pas)), 1.0))
    chi_g = float(np.sum(((fit['fond'] * pas + sum(c['aire'] * pas * densite(t, c) for c in C) - H) / err) ** 2))
    fit = dict(fit, forme='gaussienne', chi2=chi_g, ndf=int(len(t) - 1 - 3 * len(C)))
    smin = max(0.4 * s0, 0.3 * q)

    def modele(p, K, signe):
        y = np.full(len(t), p[0])
        for k in range(K):
            y = y + p[2 + 3 * k] * pas * densite(t, dict(mu=p[3 + 3 * k], u=p[3 + 3 * k], sigma=p[4 + 3 * k], tau=0.0 if brs[k] else signe * p[1]))
        return y

    def ajuste(comps, signe):
        p0 = [fit['fond'] * pas, 0.5 * s0]; lo = [0.0, 0.15 * s0]; hi = [max(float(H.max()), 1.0), 2.0 * s0]
        for c in comps:
            if c.get('bruit'):
                p0 += [max(c['aire'], 1.0), c['u'], c['sigma']]; lo += [0.0, bas, 0.7 * c['sigma']]; hi += [np.inf, haut, 1.5 * c['sigma']]; continue
            p0 += [max(c['aire'], 1.0), c['u'] - signe * 0.3 * s0, max(0.8 * c['sigma'], smin * 1.01)]; lo += [0.0, c['u'] - 1.5 * max(c['sigma'], s0), min(smin, 0.99 * c['sigma'])]; hi += [np.inf, c['u'] + 1.5 * max(c['sigma'], s0), 1.3 * c['sigma']]      # la queue s'ajoute au pic : elle ne l'élargit pas
        p0 = np.minimum(np.maximum(p0, np.array(lo) + 1e-9), np.where(np.isfinite(hi), np.array(hi) - 1e-9, np.inf))
        sol = least_squares(lambda p: (modele(p, len(comps), signe) - H) / err, p0, bounds=(lo, hi), max_nfev=500)
        return sol.x, float(np.sum(sol.fun ** 2))

    def composantes(p, signe):
        out = []
        for k in range((len(p) - 2) // 3):
            c = dict(mu=float(p[3 + 3 * k]), sigma=float(p[4 + 3 * k]), tau=0.0 if brs[k] else float(signe * p[1]), aire=float(p[2 + 3 * k]))
            if brs[k]:
                c.update(u=c['mu'], bruit=True); out.append(c); continue
            g = np.linspace(c['mu'] - 4 * c['sigma'] - 3 * abs(c['tau']), c['mu'] + 4 * c['sigma'] + 3 * abs(c['tau']), 801)
            c['u'] = float(g[int(np.argmax(densite(g, dict(c, u=c['mu']))))]); out.append(c)                 # u : sommet du pic
        return out

    try:
        essais = []
        for signe in (1.0, -1.0):
            p, chi = ajuste(C, signe); essais.append((chi, signe, p))
        chi, signe, p = min(essais, key=lambda e: e[0])
        if chi + np.log(len(t)) >= chi_g:
            return fit
        comps = composantes(p, signe); fond = p[0] / pas
        return dict(composantes=comps, fond=float(fond), chi2=float(chi), ndf=int(len(t) - 2 - 3 * len(comps)), pas=pas, forme='queue', chi2_gaussiennes=chi_g, essais=fit.get('essais'))
    except Exception:
        return fit


def pic_de_plus(u, w, bas, haut, comps, fond, up, fen, sref, q=0.0, souple=False):
    """Reteste l'hypothèse d'un isotope attendu : la projection du groupe est réajustée avec un pic de plus près de la position `up`
    (à ± fen), de largeur voisine de celle des autres pics. Le pic est gardé si son aire est significative (au moins 10 coups et
    3 écarts-types au-dessus de ce qu'il recouvre) et si l'erreur d'ajustement baisse d'au moins un ln(n) par paramètre ajouté.
    Renvoie la nouvelle liste de composantes (gaussiennes), ou None."""
    from scipy.optimize import least_squares
    from scipy.ndimage import gaussian_filter1d
    H, t, pas = projection(u, w, bas, haut, q); err = np.sqrt(np.maximum(gaussian_filter1d(H, 1.5), 1.0)); n = len(t)
    g_ = lambda a, m, sg: a * pas / (sg * np.sqrt(2 * np.pi)) * np.exp(-0.5 * ((t - m) / sg) ** 2)

    def modele(p, K):
        y = np.full(n, p[0])
        for k in range(K):
            y = y + g_(p[1 + 3 * k], p[2 + 3 * k], p[3 + 3 * k])
        return y

    def ajuste(C):
        p0 = [fond * pas]; lo = [0.0]; hi = [max(float(H.max()), 1.0)]
        for c in C:
            sg = c['sigma']; f = c.get('_fen', 0.5 * sg); br = bool(c.get('bruit'))
            p0 += [max(c['aire'], 1.0), c['u'], sg]; lo += [0.0, c['u'] - f, 0.7 * sg if br else min(0.7 * sref, sg)]; hi += [np.inf, c['u'] + f, 1.4 * sg if br else max(1.4 * sref, sg)]
        p0 = np.minimum(np.maximum(p0, np.array(lo) + 1e-9), np.where(np.isfinite(hi), np.array(hi) - 1e-9, np.inf))
        sol = least_squares(lambda p: (modele(p, len(C)) - H) / err, p0, bounds=(lo, hi), max_nfev=300); return sol.x, float(np.sum(sol.fun ** 2))

    try:
        base = [dict(c) for c in comps]; p_a, chi_a = ajuste(base)
        essai = base + [dict(u=float(up), sigma=float(sref), aire=max(float(np.interp(up, t, H)) * sref * np.sqrt(2 * np.pi) / pas * 0.5, 5.0), _fen=float(fen))]
        p_b, chi_b = ajuste(essai); K = len(essai); a, m, sg = p_b[1 + 3 * (K - 1)], p_b[2 + 3 * (K - 1)], p_b[3 + 3 * (K - 1)]
        autres = modele(np.r_[p_b[:1 + 3 * (K - 1)]], K - 1); sous = float(np.sum(autres[np.abs(t - m) <= 2 * sg]))
        if a < (5.0 if souple else 10.0) or a / np.sqrt(a + sous + 1.0) < (2.0 if souple else 3.0) or chi_a - chi_b < (1.0 if souple else 3.0) * np.log(n):      # souple : recherche avancée demandée par l'utilisateur
            return None
        out = []
        for k, c in enumerate(essai):
            d = dict(c); d.pop('_fen', None); d.pop('tau', None); d.pop('mu', None); d.update(aire=float(p_b[1 + 3 * k]), u=float(p_b[2 + 3 * k]), sigma=float(p_b[3 + 3 * k])); out.append(d)
        return [c for c in out if c['aire'] >= (5.0 if souple else 10.0) or c.get('bruit')]
    except Exception:
        return None


def charges(mus, coups, etiq, Tst):
    """Étape « charges » : rattache chaque pic à une charge.
    mus : positions des pics (croissantes) ; coups : leurs intensités ; etiq : {indice du pic: Z} (au moins deux, Z croissants avec la
    position) ; Tst(Z) : repère de l'isotope le plus stable de Z (tables de parcours).
    Renvoie (Z de chaque pic, diagnostic) ou (None, message)."""
    n = len(mus); lab = sorted(etiq.items())
    if len(lab) < 2 or any(b[1] <= a[1] for a, b in zip(lab[:-1], lab[1:])):
        return None, 'ordre'
    (iA, ZA), (iB, ZB) = lab[0], lab[-1]
    g0 = (mus[iB] - mus[iA]) / (Tst(ZB) - Tst(ZA)); a0 = mus[iA] - g0 * Tst(ZA); Zt = np.arange(1, ZMAX + 1); Tt = np.array([Tst(int(Z)) for Z in Zt])

    def esp(u):                                              # espacement attendu entre deux charges voisines, à la position u
        k = int(np.clip(np.floor(np.interp((u - a0) / g0, Tt, Zt)), 1, ZMAX - 1)); return abs(g0) * (Tt[k] - Tt[k - 1])

    ecart = lambda ua, ub: abs(ub - ua) / max(esp(0.5 * (ua + ub)), 1e-12)
    gn = np.array([ecart(mus[j], mus[j + 1]) for j in range(n - 1)]); Zp = np.zeros(n, int)
    for (i1, Z1), (i2, Z2) in zip(lab[:-1], lab[1:]):        # entre deux étiquettes : les charges se suivent ; chaque écart vaut un nombre entier de charges
        K = Z2 - Z1; js = list(range(i1, i2)); r = gn[i1:i2] * K / max(float(gn[i1:i2].sum()), 1e-12)        # écarts en charges, leur somme valant K
        pas_ = np.floor(r).astype(int)                       # 0 : deux isotopes d'une même charge ; 1 : deux charges voisines ; 2 : une charge absente entre les deux (exception)
        for j in np.argsort(-(r - pas_))[:max(0, K - int(pas_.sum()))]:
            pas_[j] += 1                                     # les unités restantes vont aux écarts les plus proches de l'entier suivant
        Zc = Z1
        for k, j in enumerate(js):
            Zp[j] = Zc; Zc += int(pas_[k])
        Zp[i2] = Z2

    def marche(sens):                                        # au-delà des étiquettes : une charge après l'autre
        Zc = ZB if sens > 0 else ZA; grp = [i for i in range(n) if Zp[i] == Zc]; ia = max(grp, key=lambda i: coups[i]); ua = mus[ia]
        v = [i for i in range(n) if Zp[i] == Zc - sens]; g = abs(g0)
        if v:
            ib = max(v, key=lambda i: coups[i]); g = abs((ua - mus[ib]) / (Tst(Zc) - Tst(Zc - sens)))
        libres = [i for i in (range(iB + 1, n) if sens > 0 else range(iA - 1, -1, -1))]
        while libres and 1 <= Zc + sens <= ZMAX:
            s = g * abs(Tst(Zc + sens) - Tst(Zc)); cible = ua + sens * s
            proches = [i for i in libres if abs(mus[i] - cible) <= 0.5 * s]; avant = [i for i in libres if sens * (mus[i] - cible) < -0.5 * s]
            if not proches:
                if avant:                                    # entre l'ancre et la place de la charge suivante : isotopes de la charge courante
                    for i in avant:
                        Zp[i] = Zc; libres.remove(i)
                else:                                        # personne à la place attendue : charge absente, on passe à la suivante
                    Zc += sens; ua = cible
                continue
            ian = max(proches, key=lambda i: coups[i]); seq = sorted([i for i in avant + proches if sens * (mus[i] - mus[ian]) <= 0], key=lambda i: sens * mus[i])
            pos = [ua] + [mus[i] for i in seq]; jc = int(np.argmax([ecart(pos[k], pos[k + 1]) for k in range(len(seq))]))
            for k, i in enumerate(seq):
                Zp[i] = Zc if k < jc else Zc + sens; libres.remove(i)
            g = abs(mus[ian] - ua) / abs(Tst(Zc + sens) - Tst(Zc)); ua = mus[ian]; Zc += sens
        for i in libres:
            Zp[i] = Zc

    marche(+1); marche(-1)
    for _ in range(8):                                       # frontière entre deux charges voisines : le plus grand écart entre leurs pics principaux
        change = False; presents = sorted(set(int(z) for z in Zp))
        for Z in presents:
            if Z + 1 not in presents:
                continue
            ia = max((i for i in range(n) if Zp[i] == Z), key=lambda i: coups[i]); ib = max((i for i in range(n) if Zp[i] == Z + 1), key=lambda i: coups[i])
            if ib <= ia:
                continue
            jc = ia + int(np.argmax(gn[ia:ib])); neuf = [Z if i <= jc else Z + 1 for i in range(ia, ib + 1)]
            if any(i in etiq and etiq[i] != z for i, z in zip(range(ia, ib + 1), neuf)):
                continue                                     # une étiquette garde sa charge
            if any(Zp[i] != z for i, z in zip(range(ia, ib + 1), neuf)):
                Zp[ia:ib + 1] = neuf; change = True
        if not change:
            break
    presents = sorted(set(int(z) for z in Zp)); absentes = [Z for Z in range(presents[0], presents[-1] + 1) if Z not in presents]
    return Zp, dict(absentes=absentes, coherent=not any(ZA < Z < ZB for Z in absentes), echelle0=float(g0))


def place(Z, comp, A0, g_bas, g_haut, T, pas_masse, echelles=ECHELLES, cout_trou=0.5):
    """Place les pics d'un groupe sur les noyaux qui existent, le pic le plus intense étant sur la masse A0 : masses croissantes avec
    la position, au plus près de la distance de chaque pic à l'ancre (échelle locale g, écartement des isotopes essayé parmi
    `echelles`). comp : pics triés par position. Renvoie (masses, écarts en pas de masse, échelle, coût) ou None si un côté de
    l'ancre a plus de pics qu'il n'existe de noyaux."""
    As = sorted(noyaux(Z)); nc = len(comp); k0 = int(np.argmax([c['aire'] for c in comp])); bas, haut = [A for A in As if A < A0], [A for A in As if A > A0]
    if k0 > len(bas) or nc - 1 - k0 > len(haut):
        return None
    mieux = None
    for kq in echelles:
        noms = [None] * nc; ecarts = [0.0] * nc; noms[k0] = int(A0); cout = 0.0
        for cote, ks, cands in ((-1, list(range(k0)), bas), (+1, list(range(k0 + 1, nc)), haut)):
            if not ks:
                continue
            g = (g_haut or g_bas) if cote > 0 else (g_bas or g_haut); choix = None
            for combi in itertools.combinations(cands, len(ks)):           # masses croissantes avec la position
                if g:
                    e = [((comp[k]['u'] - comp[k0]['u']) - kq * g * (T(Z, A) - T(Z, A0))) / (kq * g * pas_masse(Z, A)) for k, A in zip(ks, combi)]
                else:                                        # pas d'échelle : les noyaux les plus proches de l'ancre
                    e = [abs(A - A0) - abs(k - k0) for k, A in zip(ks, combi)]
                c_ = float(np.sum(np.square(e))) + cout_trou * (sum(1 for A in cands if (A >= min(combi) if cote < 0 else A <= max(combi))) - len(combi))     # noyaux sautés
                if choix is None or c_ < choix[0] - 1e-12:
                    choix = (c_, combi, e)
            cout += choix[0]
            for k, A, e in zip(ks, choix[1], choix[2]):
                noms[k] = int(A); ecarts[k] = float(e)
        if mieux is None or cout < mieux[3] - 1e-9:
            mieux = (noms, ecarts, float(kq), cout)
    return mieux


def centre_vallee(Z, st):
    """Masse autour de laquelle les isotopes d'un élément sont peuplés : la ligne N = Z pour les noyaux légers (jusqu'au néon),
    l'isotope stable le plus abondant au-delà. L'hydrogène est centré entre le proton et le deuton."""
    return 1.5 if Z == 1 else float(2 * Z) if Z <= 10 else float(st)


def nomme(Z, comp, g_bas, g_haut, T, pas_masse, cout_fusion=5.0, cout_regle=1.0, impose=None):
    """Étape « noms » d'un groupe. Le pic le plus intense est l'isotope le plus stable ; les autres sont placés sur les noyaux qui
    existent (place). S'il y a d'un côté plus de pics que de noyaux, deux lectures sont comparées : le pic le plus faible de ce
    côté n'est pas un isotope et rejoint son voisin (coût : cout_fusion × son aire rapportée à celle de l'ancre), ou bien l'ancre
    n'est pas l'isotope le plus stable (coût : cout_regle par masse de décalage). La lecture de moindre coût est gardée. De même,
    un pic faible et mal placé rejoint son voisin quand cela coûte moins que son écart à la place d'un noyau.
    impose = (position, A) : l'utilisateur a nommé à la main le pic le plus proche de cette position ; ce nom prime sur la règle du
    pic le plus intense, et les autres pics sont placés à partir de lui.
    Renvoie (pics gardés, masses, écarts, échelle, règle tenue, coût)."""
    As = sorted(noyaux(Z)); st = STABLE.get(Z, As[len(As) // 2]); mieux = None; tenu = None
    for A0 in sorted(As, key=lambda A: (abs(A - st), A)):
        C = [dict(c) for c in comp]; cf = 0.0
        while True:
            k0 = int(np.argmax([c['aire'] for c in C])); nb, nh = sum(1 for A in As if A < A0), sum(1 for A in As if A > A0)
            trop = [k for k in range(k0)] if k0 > nb else [k for k in range(k0 + 1, len(C))] if len(C) - 1 - k0 > nh else None
            if trop is None:
                break
            k = min(trop, key=lambda q: C[q]['aire']); v = [q for q in (k - 1, k + 1) if 0 <= q < len(C)]; q = min(v, key=lambda q: abs(C[q]['u'] - C[k]['u']))
            cf += cout_fusion * C[k]['aire'] / max(C[k0]['aire'], 1e-9); gros = dict(C[q] if C[q]['aire'] >= C[k]['aire'] else C[k]); gros['aire'] = float(C[q]['aire'] + C[k]['aire'])
            C[min(k, q):max(k, q) + 1] = [gros]
        r = place(Z, C, A0, g_bas, g_haut, T, pas_masse)
        if r is None:
            continue
        while len(C) > 1:                                    # un pic faible et mal placé n'est pas un isotope : il rejoint son voisin si cela coûte moins que son écart
            k0 = int(np.argmax([c['aire'] for c in C])); pire = max((k for k in range(len(C)) if k != k0), key=lambda k: r[1][k] ** 2 - cout_fusion * C[k]['aire'] / max(C[k0]['aire'], 1e-9))
            if r[1][pire] ** 2 <= cout_fusion * C[pire]['aire'] / max(C[k0]['aire'], 1e-9):
                break
            v = [q for q in (pire - 1, pire + 1) if 0 <= q < len(C)]; q = min(v, key=lambda q: abs(C[q]['u'] - C[pire]['u'])); C2 = [dict(c) for c in C]
            gros = dict(C2[q] if C2[q]['aire'] >= C2[pire]['aire'] else C2[pire]); gros['aire'] = float(C2[q]['aire'] + C2[pire]['aire']); cf2 = cf + cout_fusion * C[pire]['aire'] / max(C[k0]['aire'], 1e-9)
            C2[min(pire, q):max(pire, q) + 1] = [gros]; r2 = place(Z, C2, A0, g_bas, g_haut, T, pas_masse)
            if r2 is None or r2[3] + cf2 >= r[3] + cf:
                break
            C, r, cf = C2, r2, cf2
        tot = r[3] + cf + cout_regle * abs(A0 - st)
        if VALLEE and len(C) > 1:                            # peuplement : à écarts égaux, la lecture dont les coups sont les plus proches de la vallée (N = Z pour les légers) est la plus plausible
            ai = np.array([c['aire'] for c in C], float); cz = centre_vallee(Z, st)
            tot += VALLEE * float(np.sum(ai * (np.array(r[0], float) - cz) ** 2) / max(ai.sum(), 1e-9))
        if mieux is None or tot < mieux[0] - 1e-9:
            mieux = (tot, C, r[0], r[1], r[2], bool(A0 == st))
        if impose is not None:                               # lecture où le pic nommé à la main porte bien ce nom (sans le coût de la règle)
            kq = int(np.argmin([abs(c['u'] - impose[0]) for c in C]))
            if int(r[0][kq]) == int(impose[1]) and (tenu is None or r[3] + cf < tenu[0] - 1e-9):
                tenu = (r[3] + cf, C, r[0], r[1], r[2], bool(A0 == st))
    if impose is not None:
        if tenu is not None:
            mieux = tenu
        elif mieux is not None:                              # aucune lecture ne lui donne ce nom : tous les noms du groupe sont décalés d'autant
            kq = int(np.argmin([abs(c['u'] - impose[0]) for c in mieux[1]])); d = int(impose[1]) - int(mieux[2][kq])
            mieux = (mieux[0], mieux[1], [int(A) + d for A in mieux[2]], mieux[3], mieux[4], False)
    return mieux[1:] + (float(mieux[0]),)


def charges_alignees(mus, coups, etiq, T, Tst, pas_masse, absente=3.0, lmax=14):
    """Étape « charges », recherche globale : la suite des pics est découpée en charges successives de façon optimale.
    Quand tous les isotopes sont peuplés, les bandes de deux éléments se touchent et les trous (⁸Be, ⁹B) font des écarts aussi
    grands que ceux qui séparent deux éléments : le plus grand écart ne suffit plus. Chaque groupe possible (une charge Z, des
    pics consécutifs) est donc noté : son pic le plus intense doit être près de la place attendue de l'isotope le plus stable
    (repère des tables calé sur les étiquettes) et ses autres pics près de noyaux qui existent, sans en sauter. La programmation
    dynamique choisit le découpage de moindre coût ; les pics étiquetés gardent leur charge ; une charge sans pic est une
    exception qui coûte `absente`. Renvoie le Z de chaque pic, ou None."""
    n = len(mus); lab = sorted(etiq.items())
    if len(lab) < 2 or any(b[1] <= a[1] for a, b in zip(lab[:-1], lab[1:])):
        return None
    (iA, ZA), (iB, ZB) = lab[0], lab[-1]; g0 = (mus[iB] - mus[iA]) / (Tst(ZB) - Tst(ZA)); a0 = mus[iA] - g0 * Tst(ZA)
    zfin = int(min(ZMAX, ZB + (n - 1 - iB) + 1)); lw = np.log1p(np.asarray(coups, float)); memo = {}
    ancres = [(mus[i], Tst(Z)) for i, Z in lab]

    def attendu(Z):                                          # place attendue du pic principal de Z : repère des tables, linéaire par morceaux entre les étiquettes
        t = Tst(Z); us = [a[0] for a in ancres]; ts = [a[1] for a in ancres]
        if t <= ts[0] or len(ts) == 1:
            return us[0] + g0 * (t - ts[0]) if len(ts) == 1 else us[0] + (us[1] - us[0]) / (ts[1] - ts[0]) * (t - ts[0])
        if t >= ts[-1]:
            return us[-1] + (us[-1] - us[-2]) / (ts[-1] - ts[-2]) * (t - ts[-1])
        return float(np.interp(t, ts, us))

    def cout(Z, i, j):
        if (Z, i, j) in memo:
            return memo[(Z, i, j)]
        if any(i <= il < j and Zl != Z for il, Zl in lab) or any(Zl == Z and not (i <= il < j) for il, Zl in lab):
            memo[(Z, i, j)] = np.inf; return np.inf
        idx = list(range(i, j)); k0 = max(idx, key=lambda k: coups[k]); A0 = STABLE.get(Z, 2 * Z); As = [A for A in noyaux(Z) if A != A0]
        gl = abs(attendu(Z + 1) - attendu(max(Z - 1, 1))) / max(abs(Tst(Z + 1) - Tst(max(Z - 1, 1))), 1e-12)      # échelle locale du repère
        esp = 0.5 * abs(attendu(Z + 1) - attendu(max(Z - 1, 1))) if Z > 1 else abs(attendu(2) - attendu(1)); pos = 0.5 * ((mus[k0] - attendu(Z)) / max(0.5 * esp, 1e-9)) ** 2
        mieux = np.inf
        if len(idx) == 1:
            mieux = 0.0
        else:
            dT = np.array([T(Z, A) - T(Z, A0) for A in As]); pm = np.array([pas_masse(Z, A) for A in As])
            for kq in (1.0, 1.2, 1.4, 1.6):
                c = 0.0; pris = []
                for k in idx:
                    if k == k0:
                        continue
                    d = mus[k] - mus[k0]; cote = (dT > 0) == (d > 0); poids = min(1.0, lw[k] / max(lw[k0], 1e-9))
                    if not cote.any():
                        c += 2.0 * poids; continue
                    e = np.abs(d - kq * gl * dT) / (kq * gl * pm); e[~cote] = np.inf; q = int(np.argmin(e))
                    c += min(float(e[q]) ** 2, 2.0) * poids + (0.5 if As[q] in pris else 0.0); pris.append(As[q])
                if pris:
                    lo_, hi_ = min(pris + [A0]), max(pris + [A0]); c += 0.5 * sum(1 for A in As if lo_ < A < hi_ and A not in pris)
                mieux = min(mieux, c)
        memo[(Z, i, j)] = float(mieux + pos); return memo[(Z, i, j)]

    INF = np.inf; B = np.full((zfin + 1, n + 1), INF); D = np.zeros((zfin + 1, n + 1), int)
    B[:ZA, 0] = 0.0                                          # la première charge de la carte est libre, jusqu'à celle de la première étiquette
    for Z in range(1, zfin + 1):
        for j in range(0, n + 1):
            m, d = (B[Z - 1][j] + (absente if j > 0 else 0.0), j) if Z - 1 >= 0 and np.isfinite(B[Z - 1][j]) else (INF, j)     # charge Z sans pic
            if Z <= ZA and j == 0:
                m, d = min(m, 0.0), 0
            for i in range(max(0, j - lmax), j):
                if np.isfinite(B[Z - 1][i]):
                    c = B[Z - 1][i] + cout(Z, i, j)
                    if c < m:
                        m, d = c, i
            B[Z][j] = m; D[Z][j] = d
    Zf = int(np.argmin(B[:, n])); 
    if not np.isfinite(B[Zf][n]):
        return None
    Zp = np.zeros(n, int); j = n; Z = Zf
    while j > 0 and Z >= 1:
        i = int(D[Z][j])
        if i < j:
            Zp[i:j] = Z
        j = i; Z -= 1
    return Zp if (Zp > 0).all() else None


def procede(travail, nom, N, d1, masses=(), avance=()):
    """Applique le procédé de l'auteur à une carte déjà lue et comptée (N = sortie de moteur.nomme, avec au moins deux étiquettes
    de charges différentes). Réécrit les lignes de N (une par pic isotopique, chacune avec Z et A) et renvoie le bilan pour
    l'affichage : lignes (carte N–Z), elements (groupes de charge et leur ajustement), cohérence, cases (Z et A de chaque case)."""
    from . import moteur as M
    cc, c2 = M.redresse(travail, nom); mus = np.sort(np.asarray(c2.mus, float)); n = len(mus)
    ok = np.isfinite(c2.u) & (c2.w > 0); uu, ww = c2.u[ok], c2.w[ok]
    vide = dict(lignes=[], elements=[], echec=True, procede='auteur', coherence=dict(absentes=[], coherent=False), contredits=[], conflits=0, ambigus=[], echelle_masses={},
                cases=dict(Z=[0] * len(c2.u), A=[0] * len(c2.u)))
    if n < 2:
        return vide
    coups = np.array([float(ww[np.abs(uu - m) <= 0.5 * min(abs(mus[k] - m) for k in (i - 1, i + 1) if 0 <= k < n)].sum()) for i, m in enumerate(mus)])
    M._chemins(travail)
    import comptage_bis as CB
    dd = float(d1 or 300.0); _T = {}

    def T(Z, A):
        if (Z, A) not in _T:
            _T[(Z, A)] = float(np.exp(CB.ln_table(int(Z), int(A), dd)))
        return _T[(Z, A)]

    Tst = lambda Z: T(Z, STABLE.get(Z, 2 * Z)); pas_masse = lambda Z, A: 0.5 * (T(Z, A + 1) - T(Z, A - 1)) if A > 1 else T(Z, 2) - T(Z, 1)
    etiq = {}
    for e in sorted(N['etiquettes'], key=lambda e: e['u']):  # une étiquette désigne le pic le plus proche
        i = int(np.argmin(np.abs(mus - e['u'])))
        if i not in etiq and 1 <= int(e['Z']) <= ZMAX:
            etiq[i] = int(e['Z'])
    graines = dict(etiq)                                     # charges déjà comptées entre les étiquettes par le comptage à deux étiquettes (v14), s'il est cohérent
    if N.get('compatible'):
        for l in N['lignes']:
            if l.get('Z') is not None and 1 <= int(l['Z']) <= ZMAX:
                i = int(np.argmin(np.abs(mus - l['u'])))
                if abs(mus[i] - l['u']) < 1e-6:
                    graines.setdefault(i, int(l['Z']))
        g_ = sorted(graines.items())
        if any(b[1] <= a[1] for a, b in zip(g_[:-1], g_[1:])):
            graines = dict(etiq)
    Zp, diag = charges(mus, coups, graines, Tst)
    if Zp is None and graines != etiq:
        Zp, diag = charges(mus, coups, etiq, Tst)
    if Zp is None:
        return dict(vide, message=diag)
    Za = charges_alignees(mus, coups, graines, T, Tst, pas_masse)    # repères : les étiquettes, et les charges du comptage à deux étiquettes quand il est cohérent
    if Za is not None:
        Zp = Za; pres_ = sorted(set(int(z) for z in Zp)); diag = dict(diag, absentes=[Z for Z in range(pres_[0], pres_[-1] + 1) if Z not in pres_])
        diag['coherent'] = not any(min(etiq.values()) < Z < max(etiq.values()) for Z in diag['absentes'])
    presents = sorted(set(int(z) for z in Zp)); G = {Z: [i for i in range(n) if Zp[i] == Z] for Z in presents}
    ancre = {Z: max(G[Z], key=lambda i: coups[i]) for Z in presents}
    bornes = {}                                              # bornes des groupes : à mi-chemin entre deux charges voisines
    for a, b in zip(presents[:-1], presents[1:]):
        m = 0.5 * (mus[G[a][-1]] + mus[G[b][0]]); bornes.setdefault(a, [None, None])[1] = m; bornes.setdefault(b, [None, None])[0] = m
    for Z in presents:
        b = bornes.setdefault(Z, [None, None]); lo, hi = mus[G[Z][0]], mus[G[Z][-1]]
        if b[0] is None:
            b[0] = lo - (0.5 * (b[1] - hi) if b[1] is not None else 0.5 * (hi - lo) + 1.0)
        if b[1] is None:
            b[1] = hi + 0.5 * (lo - b[0])
    gain = {}                                                # échelle locale entre deux charges voisines (pics principaux)
    for a, b in zip(presents[:-1], presents[1:]):
        gain[(a, b)] = abs(mus[ancre[b]] - mus[ancre[a]]) / abs(Tst(b) - Tst(a))
    py = float(np.median(np.diff(np.unique(c2.y)))) if len(np.unique(c2.y)) > 1 else 0.0

    def pas_cases(bas, haut):
        k = ok & (c2.u >= bas) & (c2.u < haut) & (c2.w >= 5); dico = {(round(float(a), 3), round(float(b), 3)): float(c) for a, b, c in zip(c2.x[k], c2.y[k], c2.u[k])}
        v = [abs(dico[(a, round(b + py, 3))] - c) for (a, b), c in dico.items() if (a, round(b + py, 3)) in dico]
        return float(np.median(v)) if len(v) >= 5 else 0.0

    anciennes = {round(float(l['u']), 6): l for l in N['lignes']}; L, lignes, elements = [], [], []
    IMP = {}; avance = {int(z) for z in (avance or ())}        # masses nommées à la main : {Z: (position du point cliqué, A)} ; charges où l'utilisateur demande une recherche plus poussée
    for q in (masses or ()):                                 # (x, y, Z, A) : point cliqué sur la carte ; ou dict(Z, A, u) : pic désigné dans le tableau
        if isinstance(q, dict):
            zm, am = q.get('Z'), q.get('A'); um = q.get('u') if q.get('u') is not None else M.position(c2, c2.u, float(q['x']), float(q['y']))
        else:
            xm, ym, zm, am = q; um = M.position(c2, c2.u, float(xm), float(ym))
        if um is not None and np.isfinite(um) and am and zm:
            IMP.setdefault(int(zm), []).append((float(um), int(am)))

    def nomme_m(Z, comp, gb, gh):
        """Noms d'un groupe, avec les noms posés à la main : le premier sert de repère au placement des autres pics, puis chaque
        pic nommé à la main porte exactement son nom (isotope par isotope)."""
        P_ = IMP.get(Z) or []
        c, noms, ec, kq, rg, ct = nomme(Z, comp, gb, gh, T, pas_masse, impose=P_[0] if P_ else None); noms = [int(a) for a in noms]
        for um, am in P_:
            noms[int(np.argmin([abs(v['u'] - um) for v in c]))] = int(am)
        return c, noms, ec, kq, rg, ct
    # A. chaque charge : redressement local, segmentation de sa projection en pics, puis noms
    Gr = {}; xx = c2.x[ok]; wp = ww
    if COLONNES:                                             # colonne de cases anormalement chargée au bord gauche de la carte (trait d'axe, saturation, bas des lignes confondu) : hors des projections
        xu, inv = np.unique(np.round(xx, 6), return_inverse=True); cu = np.bincount(inv, weights=ww); bord = xu <= xu.min() + 0.03 * (xu.max() - xu.min())
        if len(xu) > 30:
            mauvaises = bord & (cu > 6.0 * np.median(cu[~bord])); qt = lambda v, p_, w_: float(np.interp(p_, np.cumsum(w_[np.argsort(v)]) / w_.sum(), np.sort(v)))
            etend = qt(uu, 0.95, ww) - qt(uu, 0.05, ww)
            for j in np.nonzero(mauvaises)[0]:               # une vraie bande verticale traverse la plupart des charges ; une ligne dense au bord (He) n'en couvre qu'une
                kc = inv == j
                if qt(uu[kc], 0.95, ww[kc]) - qt(uu[kc], 0.05, ww[kc]) < 0.5 * etend:
                    mauvaises[j] = False
            if mauvaises.any():
                wp = np.where(mauvaises[inv], 0.0, ww)

    def traite(Z, ug, bas, haut, q, g_bas, g_haut, smax=None):
        fit = segmente(ug, wp, bas, haut, q=q, smax=smax)
        if fit:
            fit = avec_queue(ug, wp, bas, haut, fit, q=q)
            for c in fit['composantes']:                     # un pic ajusté hors des bornes de la charge est la queue de la charge voisine : du fond, pas un isotope
                if not c.get('bruit') and not (bas <= c['u'] < haut):
                    c['bruit'] = True
            comp = sorted((c for c in fit['composantes'] if not c.get('bruit')), key=lambda c: c['u']); larges = [c for c in fit['composantes'] if c.get('bruit')]
            if not comp:
                fit = None
        if not fit:                                          # trop peu de coups pour un ajustement : un pic par pic repéré
            comp = [dict(u=float(mus[i]), sigma=None, aire=float(coups[i])) for i in G[Z]]; larges = []
        g_loc = g_bas or g_haut
        if g_loc and len(comp) > 1:                          # deux pics plus proches qu'un demi-pas de masse sont une seule ligne
            dmin = 0.45 * min(ECHELLES) * g_loc * pas_masse(Z, STABLE.get(Z, 2 * Z))
            while len(comp) > 1:
                d = np.diff([c['u'] for c in comp]); k = int(np.argmin(d))
                if d[k] >= dmin:
                    break
                a, b = comp[k], comp[k + 1]; gros = dict(a if a['aire'] >= b['aire'] else b); gros['aire'] = float(a['aire'] + b['aire']); comp[k:k + 2] = [gros]
        comp, noms, ecarts, kq, regle, _ = nomme_m(Z, comp, g_bas, g_haut)
        return dict(fit=fit, comp=comp, larges=larges, noms=noms, ecarts=ecarts, kq=kq, regle=regle)

    for iz, Z in enumerate(presents):
        bas, haut = bornes[Z]; g_bas = gain.get((presents[iz - 1], Z)) if iz else None; g_haut = gain.get((Z, presents[iz + 1])) if iz + 1 < len(presents) else None
        q = pas_cases(bas, haut); gl_ = g_bas or g_haut; loc = redresse_local(xx, uu, wp, bas, haut, q, dmax=0.35 * min(ECHELLES) * gl_ * pas_masse(Z, STABLE.get(Z, 2 * Z)) if gl_ else None) if LOCAL else None; ug = uu
        if loc is not None:
            dm = np.interp(xx, loc[0], loc[1]); m_ = float(np.abs(loc[1]).max()); zone = (uu >= bas - m_) & (uu < haut + m_); ug = uu.copy(); ug[zone] -= dm[zone]
        Gr[Z] = dict(bas=bas, haut=haut, g_bas=g_bas, g_haut=g_haut, q=q, ug=ug, loc=loc, retrouves=[], attendus=[], avances=[], repris=False, **traite(Z, ug, bas, haut, q, g_bas, g_haut))
    for Z in presents:                                       # second passage : une charge dont le pic est bien plus large que ceux des charges voisines est reprise à cette largeur
        g = Gr[Z]
        if not g['fit'] or not LARGEUR_VOISINES:
            continue
        refs = [c['sigma'] for z2 in (Z - 1, Z + 1) if z2 in Gr and Gr[z2]['fit'] and len(Gr[z2]['comp']) >= 2 for c in Gr[z2]['comp'] if c.get('sigma')]
        if not refs:
            continue
        sv = float(np.median(refs)); gros = max(g['comp'], key=lambda c: c['aire']); avale = sum(c['aire'] for c in g['larges']) > sum(c['aire'] for c in g['comp'])
        if (gros.get('sigma') and gros['sigma'] > 1.6 * sv) or avale:
            r2 = traite(Z, g['ug'], g['bas'], g['haut'], g['q'], g['g_bas'], g['g_haut'], smax=1.3 * sv)
            if r2['fit'] and len(r2['comp']) > len(g['comp']):
                g.update(r2); g['repris'] = True
    # B. règles de peuplement : un noyau qui existe et dont deux voisins de la carte N–Z sont peuplés est attendu ; s'il manque, on reteste
    #    l'hypothèse en ajustant un pic de plus à sa place ; il est gardé s'il est significatif
    for _ in range(2):
        peuples = {(Z, A) for Z, g in Gr.items() for A in g['noms']}; trouve = False
        for Z, g in Gr.items():
            if not g['fit'] or g['fit'].get('forme') == 'pics' or not (g['g_bas'] or g['g_haut']):
                continue
            k0 = int(np.argmax([c['aire'] for c in g['comp']])); A0 = g['noms'][k0]; sref = g.setdefault('sref', float(np.median([c['sigma'] for c in g['comp']])))
            for A in sorted(noyaux(Z), key=lambda A: abs(A - A0)):
                attendu = sum(v in peuples for v in ((Z, A - 1), (Z, A + 1), (Z - 1, A - 1), (Z + 1, A + 1))) >= 2
                if (Z, A) in peuples or not (attendu or Z in avance):      # recherche avancée : tous les noyaux qui existent sont essayés, avec des seuils assouplis
                    continue
                gl = (g['g_haut'] or g['g_bas']) if A > A0 else (g['g_bas'] or g['g_haut']); pasu = g['kq'] * gl * pas_masse(Z, A); up = g['comp'][k0]['u'] + g['kq'] * gl * (T(Z, A) - T(Z, A0))
                if not (g['bas'] < up < g['haut']):
                    if attendu:
                        g['attendus'].append(int(A))
                    continue
                neuf = pic_de_plus(g['ug'], wp, g['bas'], g['haut'], g['comp'] + g['larges'], g['fit']['fond'], up, 0.3 * pasu, sref, g['q'], souple=Z in avance)
                if neuf is None:
                    if attendu and A not in g['attendus']:
                        g['attendus'].append(int(A))
                    continue
                comp2 = sorted([c for c in neuf if not c.get('bruit')], key=lambda c: c['u']); g['larges'] = [c for c in neuf if c.get('bruit')]
                g['comp'], g['noms'], g['ecarts'], g['kq'], g['regle'], _ = nomme_m(Z, comp2, g['g_bas'], g['g_haut'])
                g['retrouves' if attendu else 'avances'].append(int(A)); g['attendus'] = [B for B in g['attendus'] if B != A]; peuples = {(z, a) for z, h in Gr.items() for a in h['noms']}; trouve = True
                k0 = int(np.argmax([c['aire'] for c in g['comp']])); A0 = g['noms'][k0]
        if not trouve:
            break
    # C. lignes et bilan
    for iz, Z in enumerate(presents):
        g = Gr[Z]; bas, haut, g_bas, g_haut, fit, comp, larges, noms, ecarts, kq, regle = (g[k] for k in ('bas', 'haut', 'g_bas', 'g_haut', 'fit', 'comp', 'larges', 'noms', 'ecarts', 'kq', 'regle'))
        k0 = int(np.argmax([c['aire'] for c in comp])); el = M.ELEMENTS[Z] if Z < len(M.ELEMENTS) else None; seul = len(comp) == 1
        libres = list(G[Z])
        for k, (c, A, e) in enumerate(zip(comp, noms, ecarts)):       # chaque pic ajusté : la ligne déjà repérée la plus proche, sinon une ligne de plus
            c['A'] = int(A); i = min(libres, key=lambda j: abs(mus[j] - c['u']), default=None)
            gl = (g_haut or g_bas) if k > k0 else (g_bas or g_haut); portee = max(1.5 * (c['sigma'] or 0.0), 0.5 * kq * gl * pas_masse(Z, A) if gl else 0.0)
            if i is not None and (abs(mus[i] - c['u']) <= portee or c['sigma'] is None):
                libres.remove(i); vieille = anciennes.get(round(float(mus[i]), 6), {}); u_l = float(mus[i])
            else:
                vieille = {}; u_l = float(c['u'])
            sur = bool(vieille.get('sur')) and vieille.get('Z') == Z; peup = bool(A in g['retrouves']); av = bool(A in g['avances']); main = bool(any(int(A) == am and abs(c['u'] - um) <= min(abs(v['u'] - um) for v in comp) + 1e-9 for um, am in IMP.get(Z, [])))
            l = dict(u=u_l, Z=int(Z), A=int(A), N=int(A - Z), sur=sur, balise=bool(vieille.get('balise')) and vieille.get('Z') == Z, marge=vieille.get('marge') if sur else None, marge_z=None,
                     coups=float(c['aire']), ancre=bool(k == k0), resolu=not seul, suppose=bool(seul), ecart=float(e), regle=bool(regle), attribue=True, ajoutee=not vieille, peuplement=peup, avance=av, main=main, up=float(c['u']))
            L.append(l); lignes.append(dict(Z=int(Z), A=int(A), N=int(A - Z), element=el, u=u_l, coups=float(c['aire']), ancre=bool(k == k0), suppose=bool(seul), ecart=float(e), regle=bool(regle), peuplement=peup, avance=av, main=main, up=float(c['u'])))      # up : position du pic ajusté (u : celle de la ligne suivie)
        for i in libres:                                     # pic repéré que l'ajustement a fondu dans un voisin : il porte le nom de ce voisin
            k = int(np.argmin([abs(c['u'] - mus[i]) for c in comp])); vieille = anciennes.get(round(float(mus[i]), 6), {})
            L.append(dict(u=float(mus[i]), Z=int(Z), A=int(noms[k]), N=int(noms[k] - Z), sur=False, balise=bool(vieille.get('balise')) and vieille.get('Z') == Z, marge=None, marge_z=None,
                          coups=float(coups[i]), ancre=False, resolu=not seul, suppose=bool(seul), ecart=None, regle=bool(regle), attribue=True, double=True))
        e_ = dict(Z=int(Z), element=el, bas=float(bas), haut=float(haut), u_min=float(mus[G[Z][0]]), u_max=float(mus[G[Z][-1]]), pics=len(G[Z]), coups=float(sum(c['aire'] for c in comp)),
                  resolu=not seul, regle=bool(regle), echelle=float(kq), A_stable=int(STABLE.get(Z, 2 * Z)), methode=(fit or {}).get('forme', 'pics'),
                  retrouves=sorted(g['retrouves']), attendus=sorted(A for A in g['attendus'] if A not in noms))
        if fit:
            for c in larges:
                c['A'] = None                                # gaussienne de bruit : dans l'ajustement, pas dans les noms
            e_['ajustement'] = dict(composantes=sorted(comp + larges, key=lambda c: c['u']), fond=fit['fond'], chi2=fit['chi2'], ndf=fit['ndf'], forme=fit.get('forme', 'gaussienne'), essais=fit.get('essais'))
        elements.append(e_)
    N['lignes'][:] = sorted(L, key=lambda l: l['u']); lignes.sort(key=lambda l: l['u'])
    Zc = np.zeros(len(c2.u), int); Ac = np.zeros(len(c2.u), int)       # chaque case : sa charge (groupe) et son isotope (pic qui y pèse le plus)
    for e in elements:
        k = ok & (c2.u >= e['bas']) & (c2.u < e['haut']); Zc[k] = e['Z']; aj = e.get('ajustement')
        if not k.any():
            continue
        if aj:
            C = aj['composantes']; loc_ = Gr[e['Z']].get('loc'); uk = c2.u[k] - (np.interp(c2.x[k], loc_[0], loc_[1]) if loc_ is not None else 0.0); dens = np.array([c['aire'] * densite(uk, c) for c in C])
            j = dens.argmax(0); part = dens.max(0) / np.maximum(dens.sum(0) + aj['fond'], 1e-300); Ac[k] = np.where(part >= 0.5, np.array([c['A'] or 0 for c in C])[j], 0)
        else:
            Ls = [l for l in lignes if l['Z'] == e['Z']]; Ac[k] = np.array([l['A'] for l in Ls])[np.argmin(np.abs(c2.u[k][:, None] - np.array([l['u'] for l in Ls])[None, :]), axis=1)]
    for l in lignes:
        l['amas'] = float(c2.w[(Zc == l['Z']) & (Ac == l['A'])].sum())
    return dict(lignes=lignes, elements=elements, echec=False, procede='auteur', regle='pic le plus intense = isotope le plus stable',
                coherence=dict(absentes=[int(z) for z in diag['absentes']], coherent=bool(diag['coherent']), etiquettes=sorted(int(z) for z in etiq.values())),
                contredits=[e['Z'] for e in elements if not e['regle']], conflits=0, ambigus=[], imposes=len(etiq),
                peuplement=dict(retrouves=[[e['Z'], A] for e in elements for A in e['retrouves']], attendus=[[e['Z'], A] for e in elements for A in e['attendus']]),
                echelle_masses={int(e['Z']): e['echelle'] for e in elements if e['resolu']}, cases=dict(Z=Zc.tolist(), A=Ac.tolist()))
