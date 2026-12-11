"""Essai pré-spécifié des isotopes — note des cartes réelles (critère secondaire).

Chaque carte a une fiche de vérité écrite AVANT toute lecture par Cordeau (reel/<carte>.json) : réglages du télescope, les
deux étiquettes de charge, et les isotopes que l'article source nomme, chacun avec un point posé sur sa crête.
Une lecture avec les deux étiquettes ; chaque isotope de la fiche est rapproché du noyau nommé le plus proche dans la même
charge (position de son pic ajusté) ; juste si (Z, A) concordent et si ce noyau est à moins d'un demi-écart isotopique.
Usage : python note_reel.py <dossier des cartes réelles>  →  JSON sur la sortie standard (une ligne par carte)"""
import os, sys, json, glob
import numpy as np
D = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, D)
from dee_id import moteur as M

dossier = sys.argv[1]; W = os.path.join(dossier, 'travail')
for fj in sorted(glob.glob(os.path.join(dossier, '*.json'))):
    F = json.load(open(fj)); nom = os.path.splitext(os.path.basename(fj))[0]; x, y, n = M.charge_csv(open(os.path.join(dossier, nom + '.csv')).read())
    pas = F.get('pas_pixel'); eti = [(e['x'], e['y'], e['Z']) for e in F['etiquettes']]
    r = M.identifie(x, y, n, F['annonce'], eti, travail=W, nom=nom, px=pas[0] if pas else None, py=pas[1] if pas else None)
    if r['etat'] != 'ok' or not r.get('isotopes'):
        print(json.dumps(dict(carte=nom, etat='arrêt', justes=0, isotopes=len(F['isotopes']))), flush=True); continue
    cc, c2 = M.redresse(W, nom); L = [l for l in r['isotopes']['lignes'] if not l.get('double')]; t = dict(carte=nom, etat='ok', justes=0, isotopes=0, detail=[])
    for q in F['isotopes']:
        u = M.position(c2, c2.u, q['x'], q['y']); t['isotopes'] += 1
        mem = sorted((l for l in L if l['Z'] == q['Z']), key=lambda l: l.get('up', l['u']))
        if u is None or not np.isfinite(u) or not mem:
            t['detail'].append([q['Z'], q['A'], None, None]); continue
        l = min(mem, key=lambda l: abs(l.get('up', l['u']) - u)); ps = [m.get('up', m['u']) for m in mem]
        esp = float(np.median(np.diff(ps))) if len(ps) > 1 else float('inf'); ok = l['A'] == q['A'] and abs(l.get('up', l['u']) - u) <= 0.5 * esp
        t['justes'] += ok; t['detail'].append([q['Z'], q['A'], l['Z'], l['A']])
    print(json.dumps(t), flush=True)
