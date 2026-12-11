"""v13 « balise » — banc commun de mise au point : chargement des cartes et notation contre la vérité.

Les cartes sont des archives .npz préparées par prepare_dev.py sur le disque externe (une par carte) :
    x, y, w     cases de la carte (centres, pseudo-coups : une case typique vaut 1)
    u           coordonnée redressée par la chaîne v7a gelée (fonction paramétrique + corrections 6b et 6c du bas des lignes)
    mus, sig    positions en u des lignes repérées par la chaîne (pics de la projection globale) et leur largeur
    xfin        fin en x de chaque ligne ; th : les 7 paramètres de la fonction de redressement (fonction.courbe / redresse)
    zvrai, purete   VÉRITÉ par case (cartes simulées seulement ; 0 ailleurs) : élément majoritaire et sa part des coups
    meta        fiche JSON : groupe, type (SiSi / SiCsI), épaisseurs annoncées d1, d2, faisceau annoncé, vérité de la carte
RÈGLE : une méthode ne lit jamais zvrai, purete ni meta['verite'] ; ils ne servent qu'aux fonctions de notation ci-dessous.

    from banc import liste, charge, verite_lignes, note_grille, platitude
"""
import os
import sys
import json
import numpy as np

P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
X = '/Volumes/Data_Valente/playground_detector_externe/v13'
DEV = os.path.join(X, 'dev')
# physique et fonction de redressement de la chaîne gelée v7a (extraites de l'archive, jamais modifiées)
for _d in (os.path.join(X, 'scripts', 'references'), os.path.join(X, 'scripts')):
    if _d not in sys.path:
        sys.path.insert(0, _d)


class Carte:
    """Une carte du banc. Attributs : nom, x, y, w, u, mus, sig, xfin, th, zvrai, purete, meta (dict), simulee (bool)."""
    def __init__(self, nom, dossier=None):
        d = np.load(os.path.join(dossier or DEV, nom.replace('/', '__') + '.npz'), allow_pickle=False)
        self.nom = nom
        for k in ('x', 'y', 'w', 'u', 'mus', 'sig', 'xfin', 'th', 'zvrai', 'purete'):
            setattr(self, k, d[k])
        self.meta = json.loads(str(d['meta']))
        self.simulee = self.meta['groupe'] == 'simu'
        self.type = self.meta.get('type')


def liste(groupe=None, fichier='echantillon_dev.json'):
    """Fiches des cartes de l'échantillon (resultats/v13/<fichier>), éventuellement d'un seul groupe :
    'simu', 'e789', 'e818', 'lns', 'ref', 'interne', 'vect'."""
    F = json.load(open(os.path.join(P, 'resultats', 'v13', fichier)))
    return [f for f in F if groupe is None or f['groupe'] == groupe or (isinstance(groupe, (list, tuple, set)) and f['groupe'] in groupe)]


def charge(nom, dossier=None):
    """Carte du banc ; dossier : autre répertoire d'archives que celui de la mise au point (série d'essai)."""
    return Carte(nom, dossier)


def mediane_ponderee(v, w):
    o = np.argsort(v); c = np.cumsum(w[o])
    return float(v[o][np.searchsorted(c, 0.5 * c[-1])])


def verite_lignes(c, u=None, nmin=30, purete=0.6):
    """Cartes simulées : pour chaque élément vrai présent, position vraie de sa ligne dans la coordonnée u donnée
    (médiane de u pondérée par les coups, sur les cases pures de cet élément). Renvoie {Z: dict(u, n, esp)} ;
    esp = espacement local (moyenne des écarts aux lignes vraies voisines), utilisé comme unité par les notes."""
    u = c.u if u is None else u
    ok = np.isfinite(u) & (c.zvrai > 0) & (c.purete >= purete)
    out = {}
    for Z in np.unique(c.zvrai[ok]):
        m = ok & (c.zvrai == Z)
        if c.w[m].sum() >= nmin and m.sum() >= 5:
            out[int(Z)] = dict(u=mediane_ponderee(u[m], c.w[m]), n=float(c.w[m].sum()))
    Zs = sorted(out)
    for i, Z in enumerate(Zs):
        v = []
        if i > 0:
            v.append((out[Z]['u'] - out[Zs[i - 1]]['u']) / (Z - Zs[i - 1]))
        if i < len(Zs) - 1:
            v.append((out[Zs[i + 1]]['u'] - out[Z]['u']) / (Zs[i + 1] - Z))
        out[Z]['esp'] = float(np.mean(v)) if v else float('nan')
    return out


def note_grille(c, grille, u=None, nmin=30):
    """Note une grille de lignes nommées {Z: u_Z} contre la vérité (cartes simulées).
    Pour chaque élément vrai : écart e = (u_grille(Z) − u_vrai(Z)) / espacement ; la ligne est JUSTE si |e| < 0,5
    (la ligne de grille nommée Z est alors plus proche de l'élément Z que de tout autre), FAUSSE sinon, MANQUANTE si Z
    n'est pas dans la grille. Donne aussi la part des coups mal nommés (case attribuée à la ligne de grille la plus proche).
    Une carte est « sans erreur » si fausses == 0."""
    u = c.u if u is None else u
    V = verite_lignes(c, u, nmin=nmin); G = {int(z): float(v) for z, v in grille.items()}
    det = {}
    for Z, t in V.items():
        if Z in G:
            e = (G[Z] - t['u']) / t['esp'] if np.isfinite(t['esp']) and t['esp'] > 0 else 0.0
            det[Z] = dict(ecart=round(float(e), 3), etat='juste' if abs(e) < 0.5 else 'fausse', n=t['n'])
        else:
            det[Z] = dict(ecart=None, etat='manquante', n=t['n'])
    justes = [Z for Z, d in det.items() if d['etat'] == 'juste']; fausses = [Z for Z, d in det.items() if d['etat'] == 'fausse']
    manq = [Z for Z, d in det.items() if d['etat'] == 'manquante']
    # coups mal nommés : chaque case vraie est attribuée à la ligne de grille la plus proche
    mal = tot = 0.0
    if G:
        gz = np.array(sorted(G)); gu = np.array([G[z] for z in gz]); o = np.argsort(gu); gz, gu = gz[o], gu[o]
        ok = np.isfinite(u) & (c.zvrai > 0) & (c.purete >= 0.6) & (u > gu[0] - 0.5 * (gu[1] - gu[0] if len(gu) > 1 else 1)) & (
            u < gu[-1] + 0.5 * (gu[-1] - gu[-2] if len(gu) > 1 else 1))
        if ok.any():
            i = np.clip(np.searchsorted(gu, u[ok]), 1, len(gu) - 1) if len(gu) > 1 else np.zeros(ok.sum(), int)
            if len(gu) > 1:
                i = np.where(np.abs(u[ok] - gu[i - 1]) <= np.abs(u[ok] - gu[i]), i - 1, i)
            tot = float(c.w[ok].sum()); mal = float(c.w[ok][gz[i] != c.zvrai[ok]].sum())
    return dict(vraies=len(V), nommees=len(G), justes=len(justes), fausses=len(fausses), manquantes=len(manq),
                Z_faux=sorted(fausses), Z_manquants=sorted(manq), sans_erreur=len(fausses) == 0, complet=len(manq) == 0,
                part_coups_mal_nommes=round(mal / tot, 4) if tot else None, detail=det)


def platitude(c, u=None, nmin=200, tranches=8, purete=0.6):
    """Cartes simulées : la coordonnée u redresse-t-elle chaque ligne sur TOUTE sa longueur ?
    Pour chaque élément vrai (≥ nmin coups) : ses cases sont rangées par x et coupées en tranches d'effectifs égaux ;
    l'écart de la médiane de u de chaque tranche à la médiane de la ligne est exprimé en espacements de ligne.
    Renvoie : rms et max de ces écarts (toutes tranches), séparément le bas (première tranche), le milieu et le bout
    (dernière tranche) ; largeur = écart-type robuste de u dans la ligne, en espacements (résolution) ;
    par_Z : détail. Une ligne parfaitement redressée a tous ses écarts ≈ 0.
    Limites (relevées par l'agent de redressement, étape 112) : les lignes inversées ou empilées (espacement ≤ 0) sortent de la
    note — elles sont comptées dans lignes_sautees ; l'unité est l'espacement mesuré dans la coordonnée testée, si bien que
    les écarts divergent quand deux lignes vraies se rapprochent (médianes fiables, moyennes non) ; les queues de rebroussement
    comptent dans leur ligne."""
    u = c.u if u is None else u
    V = verite_lignes(c, u, nmin=nmin, purete=purete); ok = np.isfinite(u) & (c.purete >= purete)
    par, bas, mil, bout, larg = {}, [], [], [], []; sautees = 0
    for Z, t in V.items():
        if not (np.isfinite(t['esp']) and t['esp'] > 0):
            sautees += 1                                 # ligne inversée ou empilée sur sa voisine : hors de la note, mais comptée
            continue
        m = ok & (c.zvrai == Z); o = np.argsort(c.x[m]); xs, us, ws = c.x[m][o], u[m][o], c.w[m][o]
        cum = np.cumsum(ws); k = int(min(tranches, max(2, cum[-1] // 25)))
        b = np.searchsorted(cum, np.linspace(0, cum[-1], k + 1)[1:-1]); idx = np.split(np.arange(len(xs)), b)
        ec = [(mediane_ponderee(us[i], ws[i]) - t['u']) / t['esp'] for i in idx if len(i) >= 3 and ws[i].sum() > 0]
        if len(ec) < 2:
            continue
        q = np.interp([0.16, 0.84], np.cumsum(ws[np.argsort(us)]) / ws.sum(), np.sort(us)); s = 0.5 * (q[1] - q[0]) / t['esp']
        par[Z] = dict(ecarts=[round(float(e), 3) for e in ec], largeur=round(float(s), 3), n=t['n'])
        bas.append(ec[0]); bout.append(ec[-1]); mil += ec[1:-1]; larg.append(s)
    tous = np.array(bas + mil + bout, float)
    r = lambda v: round(float(np.sqrt(np.mean(np.square(v)))), 4) if len(v) else None
    return dict(lignes=len(par), lignes_sautees=sautees, rms=r(tous), max=round(float(np.max(np.abs(tous))), 3) if len(tous) else None, bas=r(bas), milieu=r(mil), bout=r(bout),
                largeur_mediane=round(float(np.median(larg)), 3) if larg else None,
                lignes_plates=round(float(np.mean([max(abs(e) for e in p['ecarts']) < 0.15 for p in par.values()])), 3) if par else None,
                par_Z=par)


if __name__ == '__main__':
    import collections
    F = liste(); print(len(F), 'cartes', dict(collections.Counter(f['groupe'] for f in F)))
    c = charge(next(f['nom'] for f in F if f['groupe'] == 'simu'))
    print(c.nom, c.type, len(c.x), 'cases ; lignes chaîne', len(c.mus), '; vérité', sorted(verite_lignes(c)))
    g = {z: v for z, v in c.meta['lignes_chaine']}
    n = note_grille(c, g); print({k: v for k, v in n.items() if k != 'detail'})
    pl = platitude(c); print({k: v for k, v in pl.items() if k != 'par_Z'})
