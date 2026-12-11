"""Essai pré-spécifié des isotopes — note des cartes simulées (critère principal).

Pour chaque carte : lecture sans étiquette ; deux étiquettes posées comme le ferait un utilisateur (l'hélium, à défaut
l'élément le plus léger, et l'élément le plus lourd qui a une ligne ; sur chacun, la ligne la plus peuplée dont ≥ 80 % des
coups sont de cet élément d'après la vérité, cliquée sur sa case la plus peuplée qui retombe sur cette ligne) ; lecture
avec ces deux étiquettes ; chaque ligne affichée est comparée au noyau majoritaire de ses cases (vérité par case).
Sont comptées : les lignes portant un noyau vrai net (≥ 60 % des coups de ses cases) et la plus peuplée de ce noyau.
Usage : python note_simule.py <dossier des cartes> <graine> [<graine> …]  →  JSON sur la sortie standard (une ligne par carte)"""
import os, sys, json
import numpy as np
D = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, D)
from dee_id import moteur as M

dossier = sys.argv[1]; graines = [int(v) for v in sys.argv[2:]]; W = os.path.join(dossier, 'travail')


def votes(r, cle):
    K = r['carte']; cx, cy, w, u2 = (np.array([np.nan if v is None else v for v in K[k]], float) for k in ('x', 'y', 'w', 'u2'))
    L = r['comptage']['lignes']; mus = np.array([l['u'] for l in L]); V = []
    for i in range(len(L)):
        v = [abs(mus[k] - mus[i]) for k in (i - 1, i + 1) if 0 <= k < len(mus)]; s = np.isfinite(u2) & (np.abs(u2 - mus[i]) <= 0.3 * min(v)); vo = {}; cps = 0.0
        for xx, yy, ww in zip(cx[s], cy[s], w[s]):
            q = cle.get((round(xx, 3), round(yy, 3))); cps += ww
            if q and q[2] >= 0.6:
                vo[q[:2]] = vo.get(q[:2], 0) + ww
        V.append((max(vo, key=vo.get) if vo else None, cps, vo, s))
    return L, V, (cx, cy, w, u2)


for g in graines:
    src = 'simu_F3_%d' % g; a = json.load(open(os.path.join(dossier, 'simulation', src + '.annonce.json')))
    x, y, n = M.charge_csv(open(os.path.join(dossier, 'simulation', src + '.csv')).read()); ann = dict(type=a['type'], d1=a['d1'], d2=a['d2'], faisceau=None)
    c = np.loadtxt(os.path.join(dossier, 'verite', src + '_cases.csv'), delimiter=',', skiprows=1); cle = {(round(q[0], 3), round(q[1], 3)): (int(q[2]), int(q[3]), q[4]) for q in c}
    r0 = M.identifie(x, y, n, ann, [], travail=W, nom=src)
    if r0['etat'] != 'ok':
        print(json.dumps(dict(carte=src, etat='arrêt sans étiquette')), flush=True); continue
    L0, V0, (cx, cy, w, u2) = votes(r0, cle); mus0 = np.array([l['u'] for l in L0]); cc, c2 = M.redresse(W, src)

    def etiquette(Z):
        cand = [(cps, i) for i, (v, cps, vo, s) in enumerate(V0) if v and v[0] == Z and sum(q for k, q in vo.items() if k[0] == Z) >= 0.8 * sum(vo.values())]
        if not cand:
            return None
        i = max(cand)[1]; s = V0[i][3]; esp = min(abs(mus0[k] - mus0[i]) for k in (i - 1, i + 1) if 0 <= k < len(mus0))
        for j in np.flatnonzero(s)[np.argsort(-w[s])][:60]:
            if abs(M.position(c2, c2.u, cx[j], cy[j]) - mus0[i]) <= 0.15 * esp:
                return (float(cx[j]), float(cy[j]), int(Z))
        return None

    Zl = sorted({v[0] for v, cps, vo, s in V0 if v})
    bas = next((e for e in ([etiquette(2)] if 2 in Zl else []) + [etiquette(Z) for Z in Zl] if e), None)
    haut = next((e for e in (etiquette(Z) for Z in reversed(Zl)) if e and bas and e[2] != bas[2]), None)
    if not (bas and haut):
        print(json.dumps(dict(carte=src, etat='pas deux étiquettes')), flush=True); continue
    r = M.identifie(x, y, n, ann, [bas, haut], travail=W, nom=src)
    if r['etat'] != 'ok':
        print(json.dumps(dict(carte=src, etat='arrêt avec étiquettes')), flush=True); continue
    L, V, _ = votes(r, cle); fort = {}
    for (v, cps, _, _) in V:
        if v:
            fort[v] = max(fort.get(v, 0), cps)
    t = dict(carte=src, etat='ok', etiquettes=[bas[2], haut[2]], charges_justes=0, charges=0, masses_justes_Z5=0, pics_vrais_Z5=0, masses_justes_Z68=0, pics_vrais_Z68=0, detail=[])
    for l, (v, cps, _, _) in zip(L, V):
        if v is None or cps < fort[v]:
            continue
        t['charges'] += 1; t['charges_justes'] += l['Z'] == v[0]
        k = '_Z5' if v[0] <= 5 else '_Z68' if v[0] <= 8 else None
        if k:
            t['pics_vrais' + k] += 1; ok = l.get('A') is not None and (l['Z'], l['A']) == v; t['masses_justes' + k] += ok
        t['detail'].append([int(v[0]), int(v[1]), l['Z'], l.get('A')])
    print(json.dumps(t), flush=True)
