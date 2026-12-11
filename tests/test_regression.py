"""Non-régression de la couche d'appel et du moteur gelé.

Pour chaque carte de référence, la couche d'appel doit redonner les sorties enregistrées : empreinte de la mise en cases,
empreintes des fichiers de la chaîne gelée, nombre de pics du redressement, et noms donnés avec une étiquette, puis avec
chaque paire d'étiquettes.
- tests/attendu_simu_sisi_a.json : carte simulée publique (exemples/simu_sisi_a), sorties enregistrées le 11/12/2026 avec le
  moteur gelé ; toujours vérifiée.
- tests/attendu_chakra.json : sorties gelées du quatrième test aveugle de l'article, sur la carte reconstruite à partir de la
  figure 19 de ChAKRA (arXiv:1904.06406). Cette carte n'est pas redistribuée (licence de la figure) : la vérification n'a lieu
  que si le dossier qui la contient est donné par la variable CORDEAU_CARTES_INTERNES.
Usage : python tests/test_regression.py            (python tests/test_regression.py --enregistre simu_sisi_a : réécrit l'attendu)"""
import os, sys, json, itertools, hashlib, tempfile
import numpy as np
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, D)
from dee_id import moteur as M

CARTES = [('simu_sisi_a', os.path.join(D, 'exemples'), 'attendu_simu_sisi_a.json'),
          ('chakra2019_fig19', os.environ.get('CORDEAU_CARTES_INTERNES', ''), 'attendu_chakra.json')]
echecs = []; sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()


def verifie(quoi, obtenu, attendu):
    ok = obtenu == attendu; print(('ok   ' if ok else 'ÉCHEC'), quoi, '' if ok else f'→ {obtenu} ≠ {attendu}')
    if not ok:
        echecs.append(quoi)


def sorties(carte, dossier, nom):
    """Toutes les sorties contrôlées d'une carte, dans le format des fichiers attendus."""
    F = json.load(open(os.path.join(dossier, carte + '.json'))); d = np.loadtxt(os.path.join(dossier, carte + '.csv'), delimiter=',', skiprows=1)
    T = M.racine(tempfile.mkdtemp(prefix='dee_id_test_')); pas = F.get('pas_pixel') or (None, None)
    M.ecrit(T, nom, d[:, 0], d[:, 1], d[:, 2], F['annonce'], *pas)
    o = dict(sha_cases=sha(os.path.join(T, 'donnees', 'simulation', nom + '.csv')), etat=M.lit(T, nom)[0])
    r = os.path.join(T, 'resultats', 'references', 'simulation', nom)
    o['sha_chaine'] = {f: sha(os.path.join(r, f)) for f in ('lignes_identifiees.csv', 'resultats.json', 'identification_par_case.csv')}
    c, c2 = M.redresse(T, nom); E = F['etiquettes']; pos = [M.position(c2, c2.u, e['x'], e['y']) for e in E]; o['pics'] = len(c2.mus)

    def note(L, i):
        mus = np.array([l['u'] for l in L if l['Z'] is not None]); Z = [l for l in L if l['Z'] is not None]
        if len(mus) < 2:                                     # moins de deux lignes nommées : rien à noter
            return [None, False]
        k_ = np.argsort(mus); mus = mus[k_]; Z = [Z[k] for k in k_]; esp = np.abs(np.gradient(mus)); k = int(np.argmin(np.abs(mus - pos[i])))
        return [None, False] if abs(mus[k] - pos[i]) > 0.3 * esp[k] else [int(Z[k]['Z']), bool(Z[k]['sur'])]

    o['une'] = {}; o['deux'] = {}
    for i, e in enumerate(E):
        L, _ = M._nomme_une(c2, (pos[i], e['Z']))
        o['une'][e['etiquette']] = dict(nommees=sum(l['Z'] is not None for l in L), sures=sum(bool(l['sur']) for l in L), notees=[note(L, j) for j in range(len(E)) if j != i])
    for i, j in itertools.combinations(range(len(E)), 2):
        L, dg = M._nomme_deux(c2, [(pos[i], E[i]['Z']), (pos[j], E[j]['Z'])])
        o['deux'][E[i]['etiquette'] + '+' + E[j]['etiquette']] = dict(compatible=dg['compatible'], nommees=sum(l['Z'] is not None for l in L), sures=sum(bool(l['sur']) for l in L),
                                                                      notees=[note([l for l in L if not l.get('balise')], k) for k in range(len(E)) if k not in (i, j)])
    return o


if sys.argv[1:2] == ['--enregistre']:
    carte = sys.argv[2]; dossier, fichier = next((d_, f_) for c_, d_, f_ in CARTES if c_ == carte)
    o = sorties(carte, dossier, 'test_' + carte); o.pop('etat'); o['source'] = f'{carte} (exemples/), enregistré avec le moteur gelé'
    json.dump(o, open(os.path.join(D, 'tests', fichier), 'w'), indent=1, ensure_ascii=False); print('écrit', fichier); sys.exit(0)

for carte, dossier, fichier in CARTES:
    if not dossier or not os.path.exists(os.path.join(dossier, carte + '.csv')):
        print(f'-- {carte} : carte absente (non redistribuée), vérification sautée'); continue
    print(f'-- {carte}'); A = json.load(open(os.path.join(D, 'tests', fichier)))
    nom = 'e5_chakra2019_fig19_sisi' if carte == 'chakra2019_fig19' else 'test_' + carte; o = sorties(carte, dossier, nom)
    verifie('mise en cases', o['sha_cases'], A['sha_cases']); verifie('chaîne : état', o['etat'], 'ok')
    for f in o['sha_chaine']:
        verifie('chaîne : ' + f, o['sha_chaine'][f], A['sha_chaine'][f])
    verifie('pics du redressement complet', o['pics'], A['pics'])
    for k in A['une']:
        verifie(f'une étiquette ({k})', o['une'].get(k), A['une'][k])
    for k in A['deux']:
        verifie(f'deux étiquettes ({k})', o['deux'].get(k), A['deux'][k])
print('\n%d échec(s)' % len(echecs)); sys.exit(1 if echecs else 0)
