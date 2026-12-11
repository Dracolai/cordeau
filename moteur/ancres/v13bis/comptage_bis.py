"""v13 bis (mise au point ; copie de v13/comptage.py gelé, réglages en plus : accroche, germe_force) — v13 « balise » — comptage ancré des lignes par suivi local, à partir d'une balise (un pic dont on connaît le Z).

Ce qui est stable sur une carte n'est pas le rapport absolu de deux lignes aux tables (piédestal, seuil de lumière du CsI,
masse supposée le déforment, surtout en bas), mais sa variation lente : si ε = (écart observé)/(écart des tables) − 1 est
l'étirement d'un pas, ε change peu d'un pas au suivant (±0,03 à 0,06 mesuré sur les lignes vraies du banc).
On part donc de la balise et l'on avance pic après pic, en gardant plusieurs hypothèses (faisceau de recherche) :
  - le pic suivant est l'élément Z + 1, ou Z + k si k − 1 lignes manquent (coût par ligne manquante) ;
  - un pic peut être écarté (parasite), ou reconnu comme isotope séparé d'un élément léger (Z ≤ 4) ;
  - chaque pas coûte ((ε − ε_local)/σ)², ε_local = médiane des trois derniers pas de l'hypothèse ;
  - la marge d'une ligne est l'écart de coût à la meilleure hypothèse qui lui donne un autre Z.
Aucun gain n'intervient. La vérité n'est jamais lue ici.
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc                                                   # met la physique de la chaîne gelée dans le chemin
from physique import energie
from outils_cartes import A_EAL
from fonction import courbe

A_PRINCIPAL = {1: 1, 2: 4, 3: 7, 4: 9, 5: 11, 6: 12, 7: 14, 8: 16}
SATELLITES = {1: [2, 3], 2: [3, 6], 3: [6, 8], 4: [7, 10]}   # isotopes qui peuvent faire un pic à part en lecture « éléments »
ZMAX = 59
PAR = dict(lam_pic=10.0, lam_dent=2.5, lam_sat=1.0, lam_dbl=1.0, plafond=36.0, k_pics=3, k_dents=8, sig_haut=0.05, sig_bas=0.12, derive_bas=-0.04,
           z_bas=9, fenetre=45.0, par_etat=2, lam_fin=3.0, accroche=0.15, germe_force=False, marge_non_nomme=False, marge_balise_germe=False)


def masse(Z):
    return A_PRINCIPAL.get(Z, int(round(A_EAL(Z))))


def ln_table(Z, A, d):
    return float(np.log(energie(Z, A, d)))


_TABLES = {}


def tables(d):
    """ln E(d ; Z) pour Z = 1 … 60 et décalages ln des isotopes satellites des éléments légers.
    Jusqu'à Z = 8 : isotope principal. Au-delà : masse moyenne A_EAL(Z) non arrondie, puis LISSAGE en Z (polynôme de degré 5
    en ln Z, ajusté sans les points aberrants) : les positions des lignes varient régulièrement avec Z, alors que les tables
    gelées ont un accident au xénon (Z = 54 : +0,6 pas à 300 µm, +1,5 pas à 150 µm ; étape 111) et de petites marches."""
    d = float(d)
    if d not in _TABLES:
        Zs = np.arange(1, ZMAX + 2); brut = np.array([ln_table(int(Z), float(masse(Z)) if Z <= 8 else float(A_EAL(Z)), d) for Z in Zs])
        k = Zs >= 6; ok = k.copy()
        for _ in range(3):                                       # ajustement robuste : on écarte les points à plus de 0,4 %
            co = np.polyfit(np.log(Zs[ok]), brut[ok], 5); res = brut - np.polyval(co, np.log(Zs))
            ok = k & (np.abs(res) < 0.004)
        lz = np.full(ZMAX + 2, np.nan); lz[1:] = np.where(Zs >= 9, np.polyval(co, np.log(Zs)), brut)
        sat = {Z: [ln_table(Z, A, d) - lz[Z] for A in As] for Z, As in SATELLITES.items()}
        _TABLES[d] = (lz, sat)
    return _TABLES[d]


def _reference(hist, Z, P):
    """Gain local attendu (en ln) et son écart-type, d'après les pas déjà faits. Mesuré sur les lignes vraies du banc (étape 111) :
    au-dessus de Z ≈ 9, le gain local est stable (médiane des trois derniers pas, σ = 0,05 à 0,08) ; en dessous il dérive
    d'un pas au suivant (seuil de lumière du CsI, bas des lignes) : on part du dernier pas, avec une dérive moyenne et un σ plus large."""
    if Z >= P['z_bas']:
        return float(np.median(hist[-3:])), P['sig_haut']
    return hist[-1] + P['derive_bas'], P['sig_bas']


def _ecartes(u, js, i0, Z0, i1, Z1, T, sat, g, P):
    """Coût des pics js laissés entre deux principaux (i0, Z0) et (i1, Z1) : parasite, ou isotope satellite d'un élément léger
    (écart au principal = écart des tables × gain local g)."""
    c = 0.0
    for j in js:
        best = P['lam_pic']
        for i, Z in ((i0, Z0), (i1, Z1)):
            if i is None or g is None:
                continue
            # doublon : un pic à moins de 0,3 espacement d'une ligne nommée appartient à cette ligne
            if abs(u[j] - u[i]) < 0.3 * g * abs(T[min(Z + 1, ZMAX + 1)] - T[Z]):
                best = min(best, P['lam_dbl'])
            if Z not in sat:
                continue
            pas = g * abs(T[min(Z + 1, ZMAX + 1)] - T[Z])
            for dT in sat[Z]:
                e = (u[j] - u[i] - g * dT) / pas
                best = min(best, P['lam_sat'] + (e / 0.08) ** 2)
        c += best
    return c


def suit(u, T, sat, ia, Za, sens, hist0=(), P=PAR, impose=None):
    """Faisceau de recherche depuis le pic ia (élément Za) dans le sens +1 (vers le haut) ou −1 (vers le bas).
    u : positions des pics (linéaires) ; T : énergies des tables par élément. Le gain local d'un pas est g = Δu/ΔT : il ne
    dépend ni du gain d'ensemble ni d'un piédestal. Le coût d'un pas est ((ln g − ln g_local)/σ)², g_local = médiane des
    trois derniers pas de l'hypothèse (voir _reference). Le tout premier pas, sans passé, n'est pas contraint.
    impose = (pic, Z) : seules les hypothèses qui donnent ce Z à ce pic sont gardées (la balise, quand on part d'ailleurs).
    Renvoie la liste des hypothèses complètes [(coût, {pic: Z})], triée par coût."""
    n = len(u); ic, Zc = impose if impose is not None else (None, None)
    etats = {ia: [(0.0, Za, tuple(hist0), {ia: Za})]}
    finales = []
    ordre = range(ia, n) if sens > 0 else range(ia, -1, -1)
    for i0 in ordre:
        hyps = etats.pop(i0, [])
        if not hyps:
            continue
        # élagage : au plus par_etat hypothèses par Z, dans une fenêtre de coût au-dessus de la meilleure
        hyps.sort(key=lambda h: h[0]); cmin = hyps[0][0]; vus = {}; garde = []
        for h in hyps:
            if h[0] > cmin + P['fenetre']:
                break
            if vus.get(h[1], 0) < P['par_etat']:
                vus[h[1]] = vus.get(h[1], 0) + 1; garde.append(h)
        for cout, Z0, hist, noms in garde:
            g_ref = float(np.exp(np.median(hist[-3:]))) if hist else (u[i0] / T[Z0] if u[i0] > 0 else None)
            restants = list(range(i0 + 1, n)) if sens > 0 else list(range(i0 - 1, -1, -1))
            # fin : chaque pic restant est laissé sans nom (coût fixe, supérieur à celui d'un pas régulier)
            if ic is None or ic not in restants:
                finales.append((cout + P['lam_fin'] * len(restants), noms))
            for k, i1 in enumerate(restants[:P['k_pics'] + 1]):
                entre = restants[:k]
                if ic is not None and ic in entre:           # on ne passe pas par-dessus la balise sans la nommer
                    break
                for dz in range(1, P['k_dents'] + 1):
                    Z1 = Z0 + sens * dz
                    if Z1 < 1 or Z1 > ZMAX:
                        break
                    if i1 == ic and Z1 != Zc:
                        continue
                    lg = float(np.log(max((u[i1] - u[i0]) / (T[Z1] - T[Z0]), 1e-9)))
                    if hist:
                        ref, sg = _reference(hist, min(Z0, Z1), P); c = min(((lg - ref) / sg) ** 2, P['plafond'])
                    else:
                        c = 0.0                                  # premier pas : rien ne le contraint ; le pas suivant tranchera
                    c += P['lam_dent'] * (dz - 1) + _ecartes(u, entre, i0, Z0, i1, Z1, T, sat, g_ref, P)
                    nn = dict(noms); nn[i1] = Z1
                    etats.setdefault(i1, []).append((cout + c, Z1, hist + (lg,), nn))
    finales.sort(key=lambda h: h[0])
    return finales


def positions(mus, th):
    p = courbe(np.zeros(len(mus)), np.asarray(mus, float), th)
    return np.where(np.isfinite(p) & (p > 0), p, np.maximum(mus, 1e-9))


def nomme(c, balise, pics=None, P=PAR):
    """Nomme les lignes d'une carte à partir d'une balise = (u, Z) : un point de la carte redressée dont on connaît l'élément
    (tache du faisceau, étiquette posée sur une ligne). pics : positions u des pics (par défaut ceux de la chaîne gelée).
    Renvoie dict(grille {Z: u}, source {Z: 'pic' | 'interpolée'}, lignes [dict(u, Z, marge)], marge_min, diag)."""
    mus = np.sort(np.asarray(c.mus if pics is None else pics, float))
    ub, Zb = float(balise[0]), int(balise[1])
    # La balise est un point de la carte : elle n'est confondue avec un pic que s'il est tout contre elle (moins de 0,15 fois
    # le plus petit écart de ce pic à ses voisins — les pics peuvent ne voir qu'une ligne sur deux, l'écart entre pics surestime
    # alors l'espacement des lignes). Sinon elle entre dans la liste comme un pic de plus ; un vrai pic de la même ligne, juste
    # à côté, sera reconnu comme doublon pendant le suivi (voir _ecartes).
    ia = int(np.argmin(np.abs(mus - ub))); insere = False
    voisins = [abs(mus[k] - mus[ia]) for k in (ia - 1, ia + 1) if 0 <= k < len(mus)]
    if not voisins or abs(mus[ia] - ub) > P['accroche'] * min(voisins):
        ia = int(np.searchsorted(mus, ub)); mus = np.insert(mus, ia, ub); insere = True
    lz, satl = tables(c.meta.get('d1') or 300.0); T = np.exp(lz); u = mus      # épaisseur annoncée du premier étage (300 µm à défaut)
    sat = {Z: [float(np.exp(lz[Z] + dl) - T[Z]) for dl in dls] for Z, dls in satl.items()}      # écarts linéaires des isotopes satellites
    n = len(mus)
    gain = lambda a, b, noms: float(np.log(max((u[b] - u[a]) / (T[noms[b]] - T[noms[a]]), 1e-9)))
    def gains_proches(noms, i_dep, sens):
        ks = [k for k in sorted(noms, reverse=sens < 0) if (k - i_dep) * sens >= 0][:4]
        return tuple(gain(min(a, b), max(a, b), noms) for a, b in zip(ks[:-1], ks[1:]))[::-1]
    # GERME : le pic au voisinage le plus régulier (les cinq rapports d'écarts consécutifs autour de lui sont les plus proches
    # de 1). On part de lui, pas de la balise : c'est là que le gain local se mesure le mieux, et c'est avec ce gain que l'on
    # traverse les zones mal résolues jusqu'à la balise. Le Z du germe est inconnu : on essaie les candidats, et seules les
    # hypothèses qui donnent son Z à la balise sont gardées.
    def irregularite(i):
        if i < 3 or i > n - 4:
            return np.inf
        d = np.diff(u[i - 3:i + 4]); return float(np.max(np.abs(np.log(d[1:] / d[:-1]))))
    scores = np.array([irregularite(i) for i in range(n)])
    ig = ia if (P['germe_force'] or not np.isfinite(scores).any() or scores[ia] <= 0.20) else int(np.argmin(scores))
    if ig == ia:
        n_haut, n_bas = n - 1 - ia, ia                       # on suit d'abord le côté le plus fourni
        if n_haut >= n_bas:
            H = suit(u, T, sat, ia, Zb, +1, P=P); B = suit(u, T, sat, ia, Zb, -1, hist0=gains_proches(H[0][1], ia, +1), P=P) if n_bas else [(0.0, {ia: Zb})]
        else:
            B = suit(u, T, sat, ia, Zb, -1, P=P); H = suit(u, T, sat, ia, Zb, +1, hist0=gains_proches(B[0][1], ia, -1), P=P) if n_haut else [(0.0, {ia: Zb})]
        cand = {Zb: (H[0][0] + B[0][0], H, B)}; Zg = Zb
    else:
        vers = +1 if ia > ig else -1; ecart = abs(ia - ig)
        zs = range(Zb - vers * ecart - 14, Zb - vers * ecart + 3) if vers > 0 else range(Zb + ecart - 2, Zb + ecart + 15)
        cand = {}
        for z in zs:
            if not 1 <= z <= ZMAX:
                continue
            A = suit(u, T, sat, ig, z, vers, P=P, impose=(ia, Zb))          # du germe vers la balise (et au-delà)
            if not A:
                continue
            O = suit(u, T, sat, ig, z, -vers, hist0=gains_proches(A[0][1], ig, vers), P=P) if (ig > 0 if vers > 0 else ig < n - 1) else [(0.0, {ig: z})]
            cand[z] = (A[0][0] + O[0][0], A, O) if vers > 0 else (A[0][0] + O[0][0], O, A)
        if not cand:                                         # aucun candidat ne passe par la balise : on repart d'elle
            H = suit(u, T, sat, ia, Zb, +1, P=P); B = suit(u, T, sat, ia, Zb, -1, P=P); cand = {Zb: (H[0][0] + B[0][0], H, B)}; ig = ia
        Zg = min(cand, key=lambda z: cand[z][0])
    _, H, B = cand[Zg]
    autres_germes = sorted(v[0] for z, v in cand.items() if z != Zg)
    marge_germe = round(autres_germes[0] - cand[Zg][0], 2) if autres_germes else float('inf')
    noms = dict(B[0][1]); noms.update(H[0][1])
    # marges : meilleure hypothèse du même côté qui donne un autre Z au pic
    marge = {}
    for sols in (H, B):
        c0, n0 = sols[0]
        for i, Z in n0.items():
            if i == ia:
                continue
            if P['marge_non_nomme']:                         # M2 : « ce pic n'est pas une ligne » est aussi une autre réponse
                autres = [cc for cc, nn in sols[1:] if nn.get(i) != Z]
            else:
                autres = [cc for cc, nn in sols[1:] if i in nn and nn[i] != Z]
            marge[i] = min(round(min(autres) - c0, 2) if autres else float('inf'), marge_germe)
    # pas le plus irrégulier entre la balise et chaque ligne, en σ (une erreur de comptage se voit comme un pas irrégulier :
    # au-delà d'un tel pas, les noms ne sont plus garantis)
    pire = {ig: 0.0}
    for sens in (+1, -1):
        ks = [k for k in sorted(noms, reverse=sens < 0) if (k - ig) * sens >= 0]; hist = []; pm = 0.0
        for a, b in zip(ks[:-1], ks[1:]):
            e = gain(min(a, b), max(a, b), noms)
            if hist:
                ref, sg = _reference(hist, min(noms[a], noms[b]), P); pm = max(pm, abs(e - ref) / sg)
            hist.append(e); pire[b] = pm
    mb = marge_germe if P['marge_balise_germe'] else float('inf')     # M3 : la ligne de la balise n'est pas plus sûre que la solution
    lignes = [dict(u=float(mus[i]), Z=noms.get(i), marge=(None if i not in noms else (mb if i == ia else marge.get(i))),
                   pire_pas=(None if i not in noms else round(pire.get(i, 0.0), 2))) for i in range(len(mus))]
    # grille : pics principaux, et interpolation linéaire en énergie des tables pour les éléments sans pic entre deux principaux
    ks = sorted(noms); grille, source = {}, {}
    for a, b in zip(ks[:-1], ks[1:]):
        Za, Zc = noms[a], noms[b]
        for Z in range(Za + 1, Zc):
            grille[Z] = float(u[a] + (T[Z] - T[Za]) / (T[Zc] - T[Za]) * (u[b] - u[a])); source[Z] = 'interpolée'
    for i in ks:
        grille[noms[i]] = float(mus[i]); source[noms[i]] = 'balise' if i == ia else 'pic'
    ms = [l['marge'] for l in lignes if l['Z'] is not None and l['marge'] is not None and np.isfinite(l['marge'])]
    return dict(grille=dict(sorted(grille.items())), source=source, lignes=lignes, marge_min=min(ms) if ms else None,
                diag=dict(pics=len(mus), nommes=len(noms), balise_inseree=insere, germe=int(ig), Z_germe=int(Zg), marge_germe=marge_germe,
                          cout=round(float(cand[Zg][0]), 2)))
