"""v14 — comptage ancré EXACT par programmation dynamique min-somme (développement, étape 118).

Problème : nommer les pics u_0 < … < u_{n−1} d'une carte redressée par des Z croissants, sachant une ou plusieurs balises
(pic d'indice connu, Z connu). Une solution est une chaîne de pics nommés (a_0, Z_0) → (a_1, Z_1) → … ; les pics hors de la chaîne
sont « sans nom ». Coût d'une chaîne :
  - chaque arête (a, Za) → (b, Zb) : 0 < b − a ≤ K + 1, 0 < Zb − Za ≤ D ; coût lam_dent par élément sauté (Zb − Za − 1),
    et pour chaque pic laissé entre a et b : lam_pic (parasite), lam_dbl s'il est à moins de 0,3 pas d'un des deux bouts
    (doublon d'une ligne nommée), ou lam_sat + (e/0,08)² s'il tombe sur un isotope satellite d'un élément léger ;
  - chaque paire d'arêtes consécutives : gain local ln g = ln(Δu/ΔT) des deux arêtes, δ = ln g₂ − ln g₁,
    coût min(((δ − d(Z))/σ(Z))², plafond), Z = élément du pic commun ; d, σ étalonnés sur cartes réelles (calib_pas_reel.py) ;
  - pics avant le premier et après le dernier nommé : lam_fin chacun.
Les balises sont des contraintes dures : leur pic est dans la chaîne avec leur Z.
Programmation dynamique sur les arêtes (état = dernière arête, ce qui rend le coût de paire markovien) : aller F, retour B,
puis min-marginales exactes. La MARGE d'un pic = coût minimal parmi toutes les chaînes qui ne lui donnent pas son nom retenu
(autre Z ou sans nom) − coût minimal global. Contrairement au faisceau de recherche de la v13, aucune hypothèse n'est élaguée.
La vérité n'est jamais lue ici."""
import os
import sys
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, '..', 'v13bis')); sys.path.insert(0, os.path.join(ICI, '..', 'v13'))
import comptage_bis as CB                                     # tables lissées, satellites (inchangés)

ZMAX = CB.ZMAX
PAR = dict(K=3, D=8, lam_dent=2.5, lam_pic=10.0, lam_dbl=1.0, lam_sat=1.0, lam_fin=3.0, plafond=36.0, accroche=0.15,
           bandes=((9, 0.0, 0.15), (25, 0.01, 0.09), (99, 0.01, 0.12)),     # (Z < borne : dérive, σ du cœur) — étalonnage sur cartes réelles
           queues=((9, 0.10, 0.6), (99, 0.05, 0.5)))                        # (Z < borne : ε, σ de la queue) — robustesse (mélange)


def _bande(Z, P):
    for borne, d, s in P['bandes']:
        if Z < borne:
            return d, s
    return P['bandes'][-1][1:]


def accroche(mus, ub, P):
    """Indice du pic de la balise, en l'insérant si aucun pic n'est tout contre elle (même règle que la v13)."""
    i = int(np.argmin(np.abs(mus - ub))); vo = [abs(mus[k] - mus[i]) for k in (i - 1, i + 1) if 0 <= k < len(mus)]
    if not vo or abs(mus[i] - ub) > P['accroche'] * min(vo):
        i = int(np.searchsorted(mus, ub)); return np.insert(mus, i, ub), i, True
    return mus, i, False


def resout(u, T, sat, balises, P=PAR):
    """u : positions des pics (triées) ; T : énergies des tables (T[Z]) ; balises : {indice de pic: Z}.
    Renvoie dict(Z [Z ou None par pic], marge [par pic], cout)."""
    n = len(u); K, D = P['K'], P['D']; Bi = sorted(balises)
    # ---- arêtes
    A, ZA, Bh, ZB, LG, EC = [], [], [], [], [], []
    for a in range(n):
        for b in range(a + 1, min(n, a + K + 2)):
            if any(a < i < b for i in Bi):
                continue                                       # on ne passe pas par-dessus une balise
            du = u[b] - u[a]
            if du <= 0:
                continue
            entre = list(range(a + 1, b))
            Zas = [balises[a]] if a in balises else range(1, ZMAX)
            for Za in Zas:
                for dz in range(1, D + 1):
                    Zb = Za + dz
                    if Zb > ZMAX:
                        break
                    if b in balises and Zb != balises[b]:
                        continue
                    g = du / (T[Zb] - T[Za]); c = P['lam_dent'] * (dz - 1)
                    for j in entre:
                        best = P['lam_pic']
                        pa = g * (T[Za + 1] - T[Za]); pb = g * (T[Zb] - T[Zb - 1])
                        if u[j] - u[a] < 0.3 * pa or u[b] - u[j] < 0.3 * pb:
                            best = P['lam_dbl']
                        for i0, Z0 in ((a, Za), (b, Zb)):
                            if Z0 in sat:
                                pas = g * (T[Z0 + 1] - T[Z0])
                                for dT in sat[Z0]:
                                    e = (u[j] - u[i0] - g * dT) / pas
                                    best = min(best, P['lam_sat'] + (e / 0.08) ** 2)
                        c += best
                    A.append(a); ZA.append(Za); Bh.append(b); ZB.append(Zb); LG.append(np.log(g)); EC.append(c)
    A, ZA, Bh, ZB, LG, EC = (np.array(v) for v in (A, ZA, Bh, ZB, LG, EC)); E = len(A)
    premier, dernier = (Bi[0], Bi[-1]) if Bi else (n - 1, 0)
    ST = np.where(A <= premier, P['lam_fin'] * A, np.inf)               # départ : tous les pics avant a sans nom
    EN = np.where(Bh >= dernier, P['lam_fin'] * (n - 1 - Bh), np.inf)   # arrivée
    # ---- regroupement par nœud
    cle_t = A * (ZMAX + 1) + ZA; cle_h = Bh * (ZMAX + 1) + ZB
    sort_t = np.argsort(cle_t, kind='stable'); sort_h = np.argsort(cle_h, kind='stable')
    def groupes(cle, ordre):
        k = cle[ordre]; cut = np.flatnonzero(np.diff(k)) + 1
        return {int(k[s[0]]): s for s in np.split(ordre, cut) if len(s)} if len(k) else {}
    G_t = {k: ordre for k, ordre in ((int(cle_t[s[0]]), s) for s in np.split(sort_t, np.flatnonzero(np.diff(cle_t[sort_t])) + 1) if len(s))}
    G_h = {k: ordre for k, ordre in ((int(cle_h[s[0]]), s) for s in np.split(sort_h, np.flatnonzero(np.diff(cle_h[sort_h])) + 1) if len(s))}
    def paire(lin, lout, Z):
        # coût = −2 ln p(δ) + 2 ln p(d), p = (1 − ε) N(d, σc) + ε N(d, σq) : nul au pas attendu, quadratique près de lui,
        # puis la queue prend le relais (un pas accidentel ne coûte pas plus que ce que la queue admet)
        d, s = _bande(Z, P); e, q = next((e, q) for b, e, q in P['queues'] if Z < b)
        x = lout[None, :] - lin[:, None] - d
        p = (1 - e) * np.exp(-0.5 * (x / s) ** 2) / s + e * np.exp(-0.5 * (x / q) ** 2) / q
        return np.minimum(-2 * np.log(p) + 2 * np.log((1 - e) / s + e / q), P['plafond'])
    # ---- aller : F[e] = coût minimal d'une chaîne qui finit par l'arête e
    F = np.full(E, np.inf); argF = np.full(E, -1)
    for k in sorted(G_t, key=lambda k: k // (ZMAX + 1)):
        out = G_t[k]; Z = k % (ZMAX + 1); f = ST[out].copy(); arg = np.full(len(out), -1)
        inn = G_h.get(k)
        if inn is not None:
            M = F[inn][:, None] + paire(LG[inn], LG[out], Z); j = M.argmin(0); m = M[j, np.arange(len(out))]
            better = m < f; f[better] = m[better]; arg[better] = inn[j[better]]
        F[out] = f + EC[out]; argF[out] = arg
    # ---- retour : R[e] = coût minimal de la suite après l'arête e (sans EC[e])
    R = EN.copy(); argR = np.full(E, -1)
    for k in sorted(G_h, key=lambda k: -(k // (ZMAX + 1))):
        inn = G_h[k]; Z = k % (ZMAX + 1); out = G_t.get(k)
        if out is None:
            continue
        M = paire(LG[inn], LG[out], Z) + (EC[out] + R[out])[None, :]; j = M.argmin(1); m = M[np.arange(len(inn)), j]
        better = m < R[inn]; R[inn[better]] = m[better]; argR[inn[better]] = out[j[better]]
    tot = F + R; cout = float(tot.min()) if E else np.inf
    if not np.isfinite(cout):
        return dict(Z=[None] * n, marge=[None] * n, marge_z=[None] * n, cout=None)
    # ---- meilleure chaîne (retour sur les pointeurs)
    e0 = int(tot.argmin()); chaine = []; e = e0
    while e >= 0:
        chaine.append(e); e = int(argF[e])
    e = int(argR[e0])
    while e >= 0:
        chaine.append(e); e = int(argR[e])
    Zs = [None] * n
    for e in chaine:
        Zs[A[e]] = int(ZA[e]); Zs[Bh[e]] = int(ZB[e])
    # ---- min-marginales : par nœud (pic, Z), et « pic sans nom »
    nm = np.full((n, ZMAX + 1), np.inf)
    np.minimum.at(nm, (Bh, ZB), tot)                                    # nœud atteint par une arête
    np.minimum.at(nm, (A, ZA), ST + EC + R)                             # nœud de départ
    sans = np.full(n, np.inf)
    for i in range(n):
        m = np.inf
        k = (A < i) & (Bh > i)
        if k.any(): m = min(m, tot[k].min())                            # sauté à l'intérieur d'une arête
        k = A > i
        if k.any(): m = min(m, (ST + EC + R)[k].min())                  # avant le départ
        k = Bh < i
        if k.any(): m = min(m, (F + EN)[k].min())                       # après l'arrivée
        sans[i] = m
    marge, marge_z = [], []
    for i in range(n):
        if Zs[i] is None:
            marge.append(None); marge_z.append(None); continue
        az = float(np.min(np.delete(nm[i], Zs[i])))                     # meilleure chaîne qui donne un AUTRE Z à ce pic
        marge_z.append(az - cout); marge.append(min(az, float(sans[i])) - cout)   # … ou qui le laisse sans nom
    return dict(Z=Zs, marge=marge, marge_z=marge_z, cout=cout)


def nomme(c, balises, pics=None, P=PAR):
    """balises : liste de (u, Z) dans la coordonnée redressée. Renvoie dict(lignes [dict(u, Z, marge, balise)], diag)."""
    mus = np.sort(np.asarray(c.mus if pics is None else pics, float)); idx = []; ins = []
    for ub, Zb in balises:
        mus, i, s = accroche(mus, float(ub), P)
        idx = [j + 1 if (s and j >= i) else j for j in idx]; idx.append(i); ins.append(s)
    lz, satl = CB.tables(c.meta.get('d1') or 300.0); T = np.exp(lz)
    sat = {Z: [float(np.exp(lz[Z] + dl) - T[Z]) for dl in dls] for Z, dls in satl.items()}
    B = {i: int(Zb) for i, (_, Zb) in zip(idx, balises)}
    r = resout(mus, T, sat, B, P)
    lignes = [dict(u=float(mus[i]), Z=r['Z'][i], marge=r['marge'][i], marge_z=r['marge_z'][i], balise=i in B) for i in range(len(mus))]
    return dict(lignes=lignes, diag=dict(pics=len(mus), balises_inserees=ins, cout=r['cout']))
