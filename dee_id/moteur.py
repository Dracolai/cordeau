"""dee_id.moteur — couche d'appel publique du moteur gelé.

Le calcul est fait par les fichiers de ``moteur/``, identiques octet pour octet à ceux des archives gelées de l'article
(empreintes : ``moteur/EMPREINTES.sha256``). Ce module ne fait que les appeler dans l'ordre :

  1. mise en cases de la carte (règle de l'article : pas = quantile 99,9 % / 512) ;
  2. chaîne v7a : lecture des crêtes, redressement, premier nom Z0 (largeur déclarée ±4, « v12 ») ;
  3. si une ou deux étiquettes sont données : redressement complet, pics, comptage à une étiquette (v13 bis)
     ou à deux étiquettes (v14), avec le drapeau « sûr ».
  Depuis 0.4.0, pour une carte Si–CsI, la coordonnée du redressement complet est corrigée par la v21
  (``dee_id/redressement_v21.py``, hors du moteur gelé) quand ses lignes dérivent au début ; la chaîne et le ±4 sont inchangés.

Les fonctions ``met_en_cases``, ``position``, ``_nomme_une`` et ``_nomme_deux`` sont des transcriptions de fonctions du banc
d'essai de l'article (campagne_reel_these.ecrit, campagne_aveugle.position et procedes, campagne_v13bis.nomme_bis,
campagne_v14.nommer). Le banc lui-même n'est pas distribué ici, car il énumère des cartes non publiques ; le test
``tests/test_regression.py`` vérifie que cette couche redonne les sorties gelées du quatrième test aveugle.
"""
import os
import sys
import csv
import copy
import json
import shutil
import runpy
import subprocess
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
_DEPOT = os.path.dirname(ICI)
if os.path.isdir(os.path.join(_DEPOT, 'moteur')):           # copie du dépôt : moteur/, docs/ et exemples/ sont à côté de dee_id/
    MOTEUR, SITE, EXEMPLES = (os.path.join(_DEPOT, d) for d in ('moteur', 'docs', 'exemples'))
else:                                                         # paquet installé (pip install cordeau) : ils sont rangés dans dee_id/
    MOTEUR, SITE, EXEMPLES = (os.path.join(ICI, d) for d in ('_moteur', '_site', '_exemples'))
LARGEUR_Z0 = 4                                   # largeur déclarée autour du premier nom (v12)
SEUIL_SUR_1 = 28.0                               # v13 bis : marge minimale d'un nom « sûr »
S_LIGNE, S_Z, S_COMPAT = 8.0, 20.0, 10.0         # v14 : marge de ligne, marge en Z, surcoût de compatibilité
ELEMENTS = ('n H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr '
            'Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr').split()


# ---------------------------------------------------------------------------------------------------------------------
# 1. racine de travail et mise en cases
# ---------------------------------------------------------------------------------------------------------------------
def racine(travail):
    """Prépare un dossier de travail : copie du moteur (la chaîne écrit ses sorties à côté de son code)."""
    src, dst = os.path.join(MOTEUR, 'scripts'), os.path.join(travail, 'scripts')
    for d, _, fs in os.walk(src):
        if '__pycache__' in d:
            continue
        cible = os.path.join(dst, os.path.relpath(d, src)); os.makedirs(cible, exist_ok=True)
        for f in fs:
            if not os.path.exists(os.path.join(cible, f)):
                shutil.copy2(os.path.join(d, f), os.path.join(cible, f))
    for d in ('scripts/cache/references/simulation', 'donnees/simulation', 'donnees/references', 'figures', 'resultats', 'dev'):
        os.makedirs(os.path.join(travail, d), exist_ok=True)
    return travail


def q999(v, w):
    o = np.argsort(v); c = np.cumsum(w[o]); return v[o][np.searchsorted(c, 0.999 * c[-1])]


def pas_natif(v):
    """Pas d'origine d'un axe : écart médian entre valeurs distinctes (cartes déjà en cases)."""
    u = np.unique(v)
    return float(np.median(np.diff(u))) if len(u) > 1 else 1.0


def met_en_cases(x, y, n, px, py):
    """Pas = quantile 99,9 % / 512, arrondi au multiple supérieur du pas d'origine (px, py). Renvoie cx, cy, w, dx, dy."""
    dx = max(px, px * np.ceil(q999(x, n) / 512 / px)); dy = max(py, py * np.ceil(q999(y, n) / 512 / py))
    ix = np.floor(x / dx).astype(np.int64); iy = np.floor(y / dy).astype(np.int64)
    cle = ix * 1_000_000 + iy; u, inv = np.unique(cle, return_inverse=True); w = np.bincount(inv, weights=n)
    return (u // 1_000_000 + 0.5) * dx, (u % 1_000_000 + 0.5) * dy, w, float(dx), float(dy)


def ecrit(travail, nom, x, y, n, annonce, px=None, py=None, deja_en_cases=False):
    """Écrit la carte et sa fiche « annoncée » là où la chaîne les attend. annonce : type ('SiSi' | 'SiCsI'), d1, d2 (µm),
    et en option mode ('Z'), faisceau, Zmax_iso."""
    x, y, n = (np.asarray(v, float) for v in (x, y, n)); ok = (x > 0) & (y > 0) & (n > 0); x, y, n = x[ok], y[ok], n[ok]
    if deja_en_cases:
        cx, cy, w = x, y, n
    else:
        cx, cy, w, _, _ = met_en_cases(x, y, n, px or pas_natif(x), py or pas_natif(y))
    a = {**dict(type='SiSi', mode='Z', d1=300.0, d2=500.0, faisceau=None, Zmax_iso=None, comptages=False), **annonce, 'nom': nom}
    base = os.path.join(travail, 'donnees', 'simulation', nom)
    np.savetxt(base + '.csv', np.c_[cx, cy, w], delimiter=',', header='x,y,n', comments='', fmt='%.6g')
    json.dump(a, open(base + '.annonce.json', 'w'), indent=1)
    import matplotlib; matplotlib.use('Agg')                 # image d'entrée attendue par la figure 1 de la chaîne
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm
    fig, ax = plt.subplots(figsize=(5, 5)); ax.scatter(cx, cy, c=w, s=1, marker='s', norm=LogNorm(), cmap='viridis', lw=0)
    fig.savefig(base + '.png', dpi=50); plt.close(fig)
    return dict(nom=nom, cases=int(len(w)), coups=float(w.sum()))


# ---------------------------------------------------------------------------------------------------------------------
# 2. chaîne v7a
# ---------------------------------------------------------------------------------------------------------------------
def lit(travail, nom, sous_processus=True, delai=3600):
    """Fait passer la chaîne gelée sur la carte. Renvoie ('ok' | 'arrêt', message)."""
    sim = os.path.join(travail, 'scripts', 'simulation'); d = os.path.join(travail, 'resultats', 'references', 'simulation', nom)
    if sous_processus:
        r = subprocess.run([sys.executable, 'lance_chaine.py', nom], cwd=sim, capture_output=True, text=True, timeout=delai,
                           env=dict(os.environ, MPLBACKEND='Agg'))
        message = (r.stderr.strip().splitlines() or [''])[-1][:400] if r.returncode else ''
    else:                                                    # même code, dans l'interpréteur courant (navigateur)
        import io, contextlib
        ici, argv, chemin, message = os.getcwd(), list(sys.argv), list(sys.path), ''
        try:
            os.chdir(sim); sys.argv = ['lance_chaine.py', nom]
            with contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path('lance_chaine.py', run_name='__main__')
        except SystemExit:
            pass
        except Exception as ex:                              # la chaîne s'arrête par une exception quand la carte ne se lit pas
            message = repr(ex)[:400]
        finally:
            os.chdir(ici); sys.argv = argv; sys.path[:] = chemin
    if not os.path.exists(os.path.join(d, 'resultats.json')):
        return 'arrêt', message or 'la chaîne n\'a pas produit de résultat'
    return 'ok', ''


def lecture(travail, nom):
    """Sorties de la chaîne : premier nom, lignes, coordonnée redressée."""
    d = os.path.join(travail, 'resultats', 'references', 'simulation', nom)
    R = json.load(open(os.path.join(d, 'resultats.json'))); I = R.get('identification') or {}
    L = [dict(Z=int(float(r['Z'])), element=r['element'], A=int(float(r['A'])), u=float(r['u_ligne']), x_fin=float(r['x_fin']),
              y_fin=float(r['y_fin'])) for r in csv.DictReader(open(os.path.join(d, 'lignes_identifiees.csv')))]
    return dict(Z0=I.get('Z0'), largeur=LARGEUR_Z0, ambiguite=I.get('ambiguite'), methode=str(I.get('methode')), lignes=L,
                fraction_attribuee=R.get('fraction_attribuee'), d2_auto=R.get('d2_auto'), journal=os.path.join(d, 'JOURNAL.md'),
                figures=os.path.join(travail, 'figures', 'references', 'simulation', nom))


# ---------------------------------------------------------------------------------------------------------------------
# 3. comptages à étiquettes
# ---------------------------------------------------------------------------------------------------------------------
def _chemins(travail):
    """Met le moteur dans le chemin d'import. La physique de la chaîne est importée AVANT ``banc`` : celui-ci ajoute au
    chemin un dossier du disque de mise au point, qui ne doit jamais passer devant."""
    for d in (os.path.join(MOTEUR, 'ancres', 'v14'), os.path.join(MOTEUR, 'ancres', 'v13bis'), os.path.join(MOTEUR, 'ancres', 'v13'),
              os.path.join(travail, 'scripts'), os.path.join(travail, 'scripts', 'references')):
        if d in sys.path:
            sys.path.remove(d)
        sys.path.insert(0, d)
    import matplotlib; matplotlib.use('Agg')
    import fonction, physique, outils_cartes     # noqa: F401,E401
    import banc                                  # noqa: F401


def carte(travail, nom):
    """Carte au format du banc (comme campagne_aveugle.archive), sans aucune vérité."""
    _chemins(travail)
    import banc
    cache = os.path.join(travail, 'scripts', 'cache', 'references', 'simulation', nom + '_redressement.npz')
    a = json.load(open(os.path.join(travail, 'donnees', 'simulation', nom + '.annonce.json')))
    L = lecture(travail, nom); c = np.load(cache); x = c['x']
    meta = dict(nom=nom, groupe='aveugle', type=a['type'], d1=a['d1'], d2=a['d2'], faisceau=a.get('faisceau'),
                lignes_chaine=[(l['Z'], l['u']) for l in L['lignes']],
                chaine=dict(Z0=L['Z0'], methode=L['methode'], ambiguite=L['ambiguite'], fraction=L['fraction_attribuee']))
    f = os.path.join(travail, 'dev', nom + '.npz')
    np.savez_compressed(f, x=x, y=c['y'], w=c['w'], u=c['u'], mus=c['mus'], sig=c['sig'], xfin=c['xfin'], th=c['th'],
                        zvrai=np.zeros(len(x), np.int16), purete=np.zeros(len(x), np.float32),
                        meta=json.dumps(meta, ensure_ascii=False, default=str))
    return banc.charge(nom, os.path.join(travail, 'dev'))


def position(c, uu, x, y, k=15):
    """Position d'une étiquette posée en (x, y) dans la coordonnée uu : médiane pondérée de uu sur les k cases non vides les
    plus proches (distance en pas de la carte)."""
    from banc import mediane_ponderee
    ok = np.isfinite(uu) & (c.w > 0); px = np.median(np.diff(np.unique(c.x))); py = np.median(np.diff(np.unique(c.y)))
    d = np.hypot((c.x[ok] - x) / px, (c.y[ok] - y) / py); o = np.argsort(d)[:k]
    return mediane_ponderee(uu[ok][o], c.w[ok][o])


def redresse(travail, nom):
    """Redressement complet et pics (entrée commune des deux comptages). Renvoie la carte du banc dans la coordonnée u2."""
    c = carte(travail, nom)
    from pics import pics_adaptatifs
    from redressement import redresse_complet
    f = os.path.join(travail, 'dev', nom + '_u2.npy')
    if os.path.exists(f):
        u2 = np.load(f)
    else:
        u2 = np.asarray(redresse_complet(c)['u'], float); np.save(f, u2)
    if CORRECTION_V21:                                       # Si–CsI : correction v21 de la coordonnée de comptage (hors moteur gelé)
        u2 = correction_v21(travail, nom, c, u2)
    c2 = copy.copy(c); c2.u = u2; c2.mus = pics_adaptatifs(u2, c.w)
    return c, c2


CORRECTION_V21 = True                                        # adoptée le 13/12/2026 (essai PREENREGISTREMENT_v21_2026-12-13)


def correction_v21(travail, nom, c, u2):
    """Coordonnée de comptage corrigée par la v21 (dee_id/redressement_v21.py) pour une carte Si–CsI ; l'état (appliquée,
    garde, contrôle, repli, Si–Si) est gardé dans dev/<nom>_v21.json pour l'affichage et le mode diagnostic."""
    from . import redressement_v21 as V21
    base = os.path.join(travail, 'donnees', 'simulation', nom)
    a = json.load(open(base + '.annonce.json'))
    brut = np.loadtxt(base + '.csv', delimiter=',', skiprows=1, ndmin=2)[:, 2]
    wb = np.asarray(c.w, float) * float(np.median(brut[brut > 0]))     # coups bruts : la chaîne range w / médiane
    u, etat = V21.coordonnee(a['type'], c.x, c.y, wb, c.u, c.th, c.mus, c.xfin, repli=lambda: u2)
    propre = {k: (float(v) if isinstance(v, (float, np.floating)) else int(v) if isinstance(v, (np.integer,)) else v) for k, v in etat.items()}
    propre['appliquee'] = etat.get('etat') == 'v19'
    json.dump(propre, open(os.path.join(travail, 'dev', nom + '_v21.json'), 'w'), ensure_ascii=False)
    return np.asarray(u, float)


def etat_v21(travail, nom):
    f = os.path.join(travail, 'dev', nom + '_v21.json')
    return json.load(open(f)) if os.path.exists(f) else None


def _nomme_une(c2, b):
    """Une étiquette : comptage v13 bis et sûreté (accord M1, seuil 28)."""
    import comptage_bis as CB
    p = dict(CB.PAR); p.update(dict(marge_balise_germe=True)); n = CB.nomme(c2, b, pics=c2.mus, P=p); accord = None
    if n['diag']['balise_inseree']:
        q = dict(p); q['accroche'] = 1e9; a = CB.nomme(c2, b, pics=c2.mus, P=q); accord = {round(l['u'], 3): l['Z'] for l in a['lignes']}
    for l in n['lignes']:
        m = l['marge']
        l['sur'] = l['Z'] is not None and (m is None or m >= SEUIL_SUR_1) and (accord is None or accord.get(round(l['u'], 3)) == l['Z'])
    return n['lignes'], dict(compatible=None)


def _nomme_deux(c2, bs):
    """Deux étiquettes : comptage v14, sûreté (marges 8 et 20, accord M1) et compatibilité des deux étiquettes."""
    import dp
    r = dp.nomme(c2, bs, pics=c2.mus); acc = None
    if any(r['diag']['balises_inserees']):
        q = dict(dp.PAR); q['accroche'] = 1e9; a = dp.nomme(c2, bs, pics=c2.mus, P=q); acc = {round(l['u'], 3): l['Z'] for l in a['lignes']}
    for l in r['lignes']:
        l['sur'] = (l['Z'] is not None and not l['balise'] and l['marge'] is not None and l['marge'] >= S_LIGNE and l['marge_z'] is not None
                    and l['marge_z'] >= S_Z and (acc is None or acc.get(round(l['u'], 3)) == l['Z']))
    cc = r['diag']['cout']
    s1 = dp.nomme(c2, [bs[0]], pics=c2.mus)['diag']['cout']; s2 = dp.nomme(c2, [bs[1]], pics=c2.mus)['diag']['cout']
    sc = None if cc is None or s1 is None or s2 is None else float(cc - max(s1, s2)); compat = sc is not None and sc <= S_COMPAT
    if not compat:
        for l in r['lignes']:
            l['sur'] = False
    return r['lignes'], dict(compatible=bool(compat), surcout=sc)


def nomme(travail, nom, etiquettes):
    """etiquettes : liste de (x, y, Z) posées sur la carte. Une → v13 bis ; deux ou plus → v14 sur les deux plus éloignées,
    les autres servant de contrôle (elles ne changent aucun nom)."""
    c, c2 = redresse(travail, nom)
    E = [dict(x=float(x), y=float(y), Z=int(Z)) for x, y, Z in etiquettes]
    for e in E:
        e['u'] = position(c2, c2.u, e['x'], e['y'])
    if not E:
        return dict(procede=None, etiquettes=[], lignes=[dict(u=float(m), Z=None, sur=False) for m in c2.mus], u2=c2.u, pics=c2.mus,
                    redressement=etat_v21(travail, nom))
    distinctes = sorted({e['Z']: e for e in E}.values(), key=lambda e: e['u'])
    if len(distinctes) == 1:
        L, d = _nomme_une(c2, (distinctes[0]['u'], distinctes[0]['Z'])); procede = 'une étiquette (v13 bis)'; util = [distinctes[0]]
    else:
        util = [distinctes[0], distinctes[-1]]
        L, d = _nomme_deux(c2, [(e['u'], e['Z']) for e in util]); procede = 'deux étiquettes (v14)'
    lignes = [dict(u=float(l['u']), Z=None if l['Z'] is None else int(l['Z']), sur=bool(l['sur']), balise=bool(l.get('balise', False)),
                   marge=None if l.get('marge') is None else float(l['marge']),
                   marge_z=None if l.get('marge_z') is None else float(l['marge_z'])) for l in L]
    mus = np.array([l['u'] for l in lignes]); esp = np.abs(np.gradient(mus)) if len(mus) > 1 else np.array([np.inf])
    for e in E:                                              # contrôle : nom donné à la ligne où tombe chaque étiquette
        i = int(np.argmin(np.abs(mus - e['u']))); e['utilisee'] = any(e is v for v in util)
        e['nom_lu'] = lignes[i]['Z'] if abs(mus[i] - e['u']) <= 0.3 * esp[i] else None
        if e['utilisee'] and e['nom_lu'] == e['Z']:
            lignes[i]['balise'] = True                       # affichage : la ligne qui porte l'étiquette
    return dict(procede=procede, etiquettes=E, lignes=lignes, u2=c2.u, pics=c2.mus, redressement=etat_v21(travail, nom), **d)


# ---------------------------------------------------------------------------------------------------------------------
# 4. tout d'un coup
# ---------------------------------------------------------------------------------------------------------------------
def traces(x, y, w, u, mus, n_points=48, frac=0.3):
    """Pour l'affichage : une ligne brisée (x, y) par ligne, médiane pondérée de y par tranches de x sur les cases proches."""
    mus = np.asarray(mus, float); out = []; ok = np.isfinite(u) & (w > 0)
    for i, m in enumerate(mus):
        v = [abs(mus[k] - m) for k in (i - 1, i + 1) if 0 <= k < len(mus)]; tol = frac * (min(v) if v else abs(m) * 0.1 + 1e-9)
        s = ok & (np.abs(u - m) <= tol)
        if s.sum() < 6:
            out.append([]); continue
        xs, ys, ws = x[s], y[s], w[s]; bords = np.unique(np.quantile(xs, np.linspace(0, 1, n_points + 1))); pts = []
        for a, b in zip(bords[:-1], bords[1:]):
            t = (xs >= a) & (xs <= b)
            if ws[t].sum() > 0:
                o = np.argsort(ys[t]); cw = np.cumsum(ws[t][o]); pts.append([float(np.average(xs[t], weights=ws[t])), float(ys[t][o][np.searchsorted(cw, 0.5 * cw[-1])])])
        out.append(pts)
    return out


def controle(x, w, u, mus, tranches=8):
    """Tracés de contrôle sur la carte redressée (affichage et vérification ; ne change aucun nom).
    Pour chaque ligne : ajustement d'une gaussienne plus un fond constant sur la projection de la coordonnée redressée,
    largeur σ en unités de la coordonnée et en unités de charge (σ divisée par l'espacement local des lignes), rectitude
    (écart de la médiane de la ligne par tranche de x, en unités de charge). Pour chaque paire de voisines : facteur de
    mérite FoM = écart des centres / (somme des largeurs à mi-hauteur)."""
    from scipy.optimize import curve_fit
    mus = np.asarray(mus, float); ok = np.isfinite(u) & (w > 0); x, w, u = x[ok], w[ok], u[ok]
    if len(mus) < 2 or not len(u):
        return None
    esp = np.abs(np.gradient(mus)); ecart = np.diff(mus); pas = float(np.min(ecart)) / 24.0
    lo, hi = mus[0] - esp[0], mus[-1] + esp[-1]; nb = int(min(4000, max(50, np.ceil((hi - lo) / pas)))); bords = np.linspace(lo, hi, nb + 1)
    H, _ = np.histogram(u, bins=bords, weights=w); centres = 0.5 * (bords[:-1] + bords[1:])
    g = lambda t, a, m, s, f: a * np.exp(-0.5 * ((t - m) / s) ** 2) + f
    L = []
    for i, m in enumerate(mus):
        demi = 0.5 * min([abs(mus[k] - m) for k in (i - 1, i + 1) if 0 <= k < len(mus)]); f = np.abs(centres - m) <= demi
        t, h = centres[f], H[f]; d = dict(u=float(m), ajuste=False, sigma=None, sigma_Z=None, centre=None, amplitude=None, fond=None, coups=float(h.sum()))
        if f.sum() >= 6 and h.sum() > 0:
            m0 = float(np.average(t, weights=np.maximum(h, 0) + 1e-12)); s0 = float(np.sqrt(np.average((t - m0) ** 2, weights=np.maximum(h, 0) + 1e-12))) or demi / 3
            try:
                p, _ = curve_fit(g, t, h, p0=[float(h.max()), m0, max(s0 * 0.7, pas), float(max(h.min(), 0))],
                                 bounds=([0, m - demi, pas / 4, 0], [np.inf, m + demi, demi, np.inf]), maxfev=2000)
                d.update(ajuste=True, amplitude=float(p[0]), centre=float(p[1]), sigma=float(p[2]), fond=float(p[3]), sigma_Z=float(p[2] / esp[i]))
            except Exception:
                d.update(centre=m0, sigma=s0, sigma_Z=float(s0 / esp[i]))
        s = np.abs(u - m) <= demi; R = []
        if s.sum() >= 5 * tranches:                          # rectitude : la ligne redressée doit rester à la même hauteur le long de x
            q = np.unique(np.quantile(x[s], np.linspace(0, 1, tranches + 1)))
            for a, b in zip(q[:-1], q[1:]):
                k = s & (x >= a) & (x <= b)
                if w[k].sum() > 0:
                    o = np.argsort(u[k]); cw = np.cumsum(w[k][o]); R.append([float(0.5 * (a + b)), float((u[k][o][np.searchsorted(cw, 0.5 * cw[-1])] - m) / esp[i])])
        d['rectitude'] = R; d['rectitude_max'] = float(max(abs(r[1]) for r in R)) if R else None
        L.append(d)
    P = []
    for i in range(len(mus) - 1):
        a, b = L[i], L[i + 1]
        P.append(dict(fom=float((b['centre'] - a['centre']) / (2.3548 * (a['sigma'] + b['sigma']))) if a['sigma'] and b['sigma'] else None))
    fini = lambda v: [t for t in v if t is not None and np.isfinite(t)]
    med = lambda v: float(np.median(fini(v))) if fini(v) else None
    return dict(histogramme=dict(centres=centres.tolist(), valeurs=H.tolist(), pas=float(centres[1] - centres[0])), lignes=L, paires=P,
                resume=dict(sigma_Z_mediane=med([l['sigma_Z'] for l in L]), fom_mediane=med([p['fom'] for p in P]),
                            fom_min=float(min(fini([p['fom'] for p in P]))) if fini([p['fom'] for p in P]) else None,
                            rectitude_max=float(max(fini([l['rectitude_max'] for l in L]))) if fini([l['rectitude_max'] for l in L]) else None,
                            ajustees=int(sum(l['ajuste'] for l in L)), lignes=len(L)))


STABLE = {1: 1, 2: 4, 3: 7, 4: 9, 5: 11, 6: 12, 7: 14, 8: 16, 9: 19, 10: 20, 11: 23, 12: 24, 13: 27, 14: 28, 15: 31, 16: 32, 17: 35, 18: 40, 19: 39, 20: 40}
LIES = {1: (1, 2, 3), 2: (3, 4, 6, 8), 3: (6, 7, 8, 9, 11), 4: (7, 9, 10, 11, 12, 14), 5: (8, 10, 11, 12, 13, 14, 15, 17), 6: tuple(range(9, 21)),
        7: tuple(range(12, 24)), 8: tuple(range(13, 25))}


PAR_ISO = dict(tol=0.45, sig_e=0.2, sig_g=0.12, sig_g_haut=0.25, lam_par=10.0, lam_regle=6.0, lam_dent=3.0, z0_max=3, rapport_g=1.7)


def isotopes_par_paquet(travail, c2, d1, zmax_iso=5, etiquettes=(), P=None, marge=True, echelles=(1.0,)):
    """Isotopes par paquets d'élément, selon la règle fixée par l'auteur (9 décembre 2026) : les pics sont regroupés par
    élément, et dans chaque paquet le pic le plus intense est l'isotope le plus stable (table STABLE) ; les autres pics du
    paquet sont nommés par leur distance à celui-ci.
    Chaque élément a une ancre (son pic le plus intense, posé sur le noyau stable). Deux ancres voisines donnent l'échelle
    locale g = Δu / ΔT (T : tables de parcours gelées) ; les pics situés entre elles sont lus, avec cette échelle, comme
    isotopes plus lourds de l'élément du bas ou plus légers de celui du haut (noyaux liés seulement, à ± tol pas de masse),
    sinon ils restent sans nom. La suite des ancres est cherchée par programmation dynamique ; elle paie : l'écart de chaque
    isotope à sa place, chaque pic laissé sans nom (selon ses coups), la variation de l'échelle d'un élément au suivant, un
    élément sauté, et un pic de paquet plus intense que son ancre (règle contredite : le paquet est alors signalé).
    Au-delà de zmax_iso, un élément n'a qu'une ligne (isotopes non séparés, masse moyenne des tables).
    etiquettes : liste de (u, Z) imposés par l'utilisateur. echelles : valeurs essayées pour l'échelle des masses (écart observé
    entre isotopes, rapporté à celui que les tables et l'échelle entre éléments prévoient ; 1 près de la traversée du premier
    étage, ~1,4 en détecteur mince), choisie pour chaque élément et de chaque côté de son ancre.
    Renvoie (liste de dict(Z, A, N, element, u, coups, ancre, ecart, resolu, regle) dans l'ordre des pics, diagnostic)."""
    _chemins(travail)
    import comptage_bis as CB
    P = dict(PAR_ISO, **(P or {})); d = float(d1 or 300.0); lz = CB.tables(d)[0]; zfin = len(lz) - 2
    mus = np.sort(np.asarray(c2.mus, float)); ok = np.isfinite(c2.u) & (c2.w > 0); u, w = c2.u[ok], c2.w[ok]; n = len(mus)
    if n < 3:
        return [], dict(marge=None)
    coups = np.array([float(w[np.abs(u - m) <= 0.5 * min(abs(mus[k] - m) for k in (i - 1, i + 1) if 0 <= k < n)].sum()) for i, m in enumerate(mus)])
    poids = np.log1p(coups); poids = poids / max(float(poids.max()), 1e-9); _T = {}

    def T(Z, A):
        if (Z, A) not in _T:
            _T[(Z, A)] = float(np.exp(CB.ln_table(Z, A, d)))
        return _T[(Z, A)]

    resolu = lambda Z: Z <= zmax_iso and Z in LIES
    stable = lambda Z: STABLE.get(Z, CB.masse(Z))
    Tst = lambda Z: T(Z, stable(Z)) if resolu(Z) else float(np.exp(lz[Z]))
    pas = lambda Z, A: 0.5 * (T(Z, A + 1) - T(Z, A - 1)) if A > 1 else T(Z, 2) - T(Z, 1)
    impose = {int(np.argmin(np.abs(mus - ub))): int(Zb) for ub, Zb in etiquettes}
    plus_intense = lambda j, i: coups[j] - coups[i] > 2.0 * np.sqrt(coups[j] + coups[i])      # au-delà de 2 écarts-types de comptage

    def cherche(interdit=None):
        def permis(j, Z, A):
            if j in impose and impose[j] != Z:
                return False
            return interdit is None or (j, Z, A) != interdit

        def membres(Z, i, g, js, sens):
            """Pics js lus comme isotopes de Z plus lourds (sens = +1) ou plus légers (−1) que l'ancre i : {j: (Z, A, écart)}.
            L'échelle des masses est essayée parmi `echelles` (la première gagne à égalité) : on garde celle qui explique le
            mieux les pics de ce côté de l'ancre (poids des pics nommés, moins leurs écarts)."""
            if not resolu(Z) or not len(js):
                return {}
            mieux_k = None
            for kq in echelles:
                out = {}
                for A in LIES[Z]:
                    if (A - stable(Z)) * sens <= 0:
                        continue
                    up = mus[i] + kq * g * (T(Z, A) - Tst(Z)); pm = kq * g * pas(Z, A); mieux = None
                    for j in js:
                        e = (mus[j] - up) / pm
                        if abs(e) <= P['tol'] and permis(j, Z, A) and (mieux is None or abs(e) < abs(mieux[1])):
                            mieux = (j, e)
                    if mieux and (mieux[0] not in out or abs(mieux[1]) < abs(out[mieux[0]][2])):
                        out[mieux[0]] = (Z, A, mieux[1])
                gain = sum(P['lam_par'] * poids[j] - (v[2] / P['sig_e']) ** 2 for j, v in out.items())
                if mieux_k is None or gain > mieux_k[0] + 1e-9:
                    mieux_k = (gain, out)
            return mieux_k[1]

        def cout(js, M, ancres):
            c = 0.0; contre = set()
            for j in js:
                if j in M:
                    Z, A, e = M[j]; c += (e / P['sig_e']) ** 2
                    if plus_intense(j, ancres[Z]):
                        contre.add(Z)                        # règle de l'auteur contredite dans ce paquet (comptée une fois par côté)
                elif not permis(j, None, None):
                    return np.inf
                else:
                    c += P['lam_par'] * poids[j]
            return c + P['lam_regle'] * len(contre)

        etats = {}                                           # (Z, ancre précédente, ancre) → (coût, état d'où l'on vient, g, noms des pics lus)
        for Z0 in range(1, max([P['z0_max']] + list(impose.values())) + 1):   # premier élément de la carte : H, He ou Li ; plus haut seulement si une étiquette le demande
            for i0 in range(n):
                if permis(i0, Z0, stable(Z0)):
                    etats[(Z0, None, i0)] = (0.0, None, None, {})
        fin = None
        for Z in range(1, zfin):
            for (Ze, ip, i), (c, _, gp, _) in [(k, v) for k, v in etats.items() if k[0] == Z]:
                if ip is not None:                           # la suite peut s'arrêter ici : pics restants = isotopes lourds de Z, ou sans nom
                    js = range(i + 1, n); M = membres(Z, i, gp, js, +1); cf = c + cout(js, M, {Z: i})
                    if fin is None or cf < fin[0]:
                        fin = (cf, (Z, ip, i), M)
                for Z2 in (Z + 1, Z + 2):
                    if Z2 > zfin:
                        continue
                    dT = Tst(Z2) - Tst(Z)
                    for i2 in range(i + 1, n):
                        if not permis(i2, Z2, stable(Z2)):
                            continue
                        g = (mus[i2] - mus[i]) / dT; lisse = 0.0
                        if gp is not None:
                            r = abs(np.log(g / gp))
                            if r > np.log(P['rapport_g']):
                                continue
                            lisse = (r / (P['sig_g'] if resolu(Z2) else P['sig_g_haut'])) ** 2
                        js = range(i + 1, i2); M = membres(Z, i, g, js, +1)
                        for j, v in membres(Z2, i2, g, js, -1).items():
                            if j not in M or abs(v[2]) < abs(M[j][2]):
                                M[j] = v
                        ct = cout(js, M, {Z: i, Z2: i2})
                        if gp is None:                       # premier pas : les pics d'avant sont des isotopes légers du premier élément, ou sans nom
                            j0 = range(0, i); M0 = membres(Z, i, g, j0, -1); ct += cout(j0, M0, {Z: i}); M.update(M0)
                        tot = c + ct + lisse + (P['lam_dent'] if Z2 == Z + 2 else 0.0)
                        if np.isfinite(tot) and ((Z2, i, i2) not in etats or tot < etats[(Z2, i, i2)][0]):
                            etats[(Z2, i, i2)] = (tot, (Z, ip, i), g, M)
        if fin is None or not np.isfinite(fin[0]):
            return None
        noms = {j: v for j, v in fin[2].items()}; k = fin[1]; gains = {}
        while k is not None:
            Z, ip, i = k; noms[i] = (Z, stable(Z), 0.0); c, k2, g, M = etats[k]
            for j, v in M.items():
                noms.setdefault(j, v)
            if g is not None:
                gains[Z] = g
            k = k2
        return fin[0], noms, gains

    r = cherche()
    if r is None:
        return [], dict(marge=None)
    note, noms, gains = r; ancres = {v[0]: j for j, v in noms.items() if v[1] == stable(v[0]) and v[2] == 0.0}
    contredit = {Z for j, (Z, A, e) in noms.items() if plus_intense(j, ancres[Z])}
    mg = None
    if marge:                                                # meilleure suite qui nomme autrement le pic le plus intense
        jf = int(np.argmax(coups)); nf = noms.get(jf)
        alt = cherche((jf, nf[0], nf[1]) if nf else (jf, None, None))
        mg = None if alt is None else float(alt[0] - note)
    out = []
    for i in range(n):
        if i not in noms:
            out.append(dict(Z=None, A=None, N=None, element=None, u=float(mus[i]), coups=float(coups[i]), ancre=False, ecart=None, resolu=False, regle=None)); continue
        Z, A, e = noms[i]
        out.append(dict(Z=int(Z), A=int(A), N=int(A - Z), element=ELEMENTS[Z] if Z < len(ELEMENTS) else None, u=float(mus[i]), coups=float(coups[i]),
                        ancre=bool(ancres.get(Z) == i), ecart=float(e), resolu=bool(resolu(Z)), regle=bool(Z not in contredit)))
    return out, dict(note=float(note), marge=mg, contredits=sorted(int(Z) for Z in contredit), gains={int(Z): float(g) for Z, g in gains.items()})


PROCEDE = 'auteur'                                            # 'auteur' : dee_id/auteur.py (10 décembre 2026) ; autre valeur : étapes 224 à 227
AVEC_GAUSSIENNES = True                                      # isotopes par ajustement de gaussiennes (False : pics repérés, étape 224)
ZMAX_ISO = 5                                                 # isotopes cherchés jusqu'au bore (plage éprouvée ; la table LIES va jusqu'à l'oxygène)


# noyaux retenus pour nommer les isotopes d'un groupe : liés, à quatre neutrons d'excès au plus (¹¹Li, ¹⁴Be, ¹⁵B, ¹⁷B écartés)
LIES_GROUPE = {Z: tuple(A for A in As if A - 2 * Z <= 4) for Z, As in LIES.items()}
PAR_GAUSS = dict(ajouts=3, seuil_ajout=5.0, coups_ajout=20.0, signif=4.0, coups_min=10.0, tol_ajout=0.35)


def gaussiennes(u, w, bas, haut, init, q=0.0, P=PAR_GAUSS):
    """Projection des données d'un groupe (bas ≤ u < haut) sur la coordonnée redressée, ajustée par une somme de gaussiennes
    plus un fond constant. init : positions de départ (pics déjà repérés) ; s'y ajoutent les maxima nets de la projection lissée,
    puis, tant que le résidu montre un excès net (épaulement), une gaussienne de plus si elle améliore assez l'ajustement.
    Les composantes dont l'aire n'est pas significative sont retirées. q : pas des cases de la carte, vu dans la coordonnée u
    (les données sont en cases : une projection plus fine que q montre un peigne, pas des isotopes).
    Renvoie dict(composantes [dict(u, sigma, aire en coups)], fond (coups par unité de u), chi2, ndf, pas), ou None."""
    from scipy.optimize import least_squares
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import find_peaks
    sel = (u >= bas) & (u < haut); u, w = u[sel], w[sel]; init = sorted(float(m) for m in init if bas <= m < haut)
    if not init or w.sum() < 30 or haut <= bas:
        return None
    cps = [float(w[np.abs(u - m) <= 0.25 * (haut - bas) / max(len(init), 1)].sum()) for m in init]; m0 = init[int(np.argmax(cps))]
    d = 0.5 * min([abs(m - m0) for m in init if m != m0] or [0.5 * (haut - bas)]); k = np.abs(u - m0) <= d; s0 = d / 2.0
    for _ in range(2):                                       # largeur de départ : écart type autour du pic le plus peuplé
        if w[k].sum() <= 0:
            break
        c = float(np.average(u[k], weights=w[k])); s0 = float(np.sqrt(np.average((u[k] - c) ** 2, weights=w[k]))); k = np.abs(u - c) <= min(d, 2.5 * s0)
    s0 = float(max(np.clip(s0, (haut - bas) / 400.0, d / 1.5), 0.8 * q)); smin = max(s0 / 2.5, 0.6 * q)
    nb = int(np.clip(np.ceil((haut - bas) / max(s0 / 3.0, q)), 12, 900)); bords = np.linspace(bas, haut, nb + 1); H, _ = np.histogram(u, bins=bords, weights=w)
    t = 0.5 * (bords[:-1] + bords[1:]); pas = float(t[1] - t[0]); Hs = gaussian_filter1d(H, max(1.0, 0.5 * s0 / pas)); err = np.sqrt(np.maximum(Hs, 1.0))
    pk, pr = find_peaks(Hs, prominence=1e-9); mus = list(init)
    for p, q in zip(pk, pr['prominences']):
        if q > 3.0 * np.sqrt(max(Hs[p], 1.0)) and Hs[p] >= 5 and all(abs(t[p] - m) > 1.5 * s0 for m in mus):
            mus.append(float(t[p]))

    def modele(p):
        y = np.full(len(t), p[0])
        for q in range((len(p) - 1) // 3):
            y = y + p[1 + 3 * q] * np.exp(-0.5 * ((t - p[2 + 3 * q]) / p[3 + 3 * q]) ** 2)
        return y

    def ajuste(mus):
        p0 = [max(float(np.percentile(H, 10)), 0.0)]; lo = [0.0]; hi = [max(float(H.max()), 1.0)]
        for m in mus:
            p0 += [max(float(np.interp(m, t, Hs)) - p0[0], 1.0), m, s0]; lo += [0.0, max(bas, m - 1.5 * s0), smin]; hi += [np.inf, min(haut, m + 1.5 * s0), max(2.5 * s0, 2.0 * smin)]
        p0 = np.minimum(np.maximum(p0, np.array(lo) + 1e-9), np.where(np.isfinite(hi), np.array(hi) - 1e-9, np.inf))
        sol = least_squares(lambda p: (modele(p) - H) / err, p0, bounds=(lo, hi), max_nfev=600)
        return sol.x, float(np.sum(sol.fun ** 2))

    try:
        p, chi2 = ajuste(sorted(mus))
        for _ in range(int(P['ajouts'])):                    # épaulements : excès net du résidu, loin des composantes déjà posées
            sg = float(np.median(p[3::3])); R = H - modele(p); kk = max(1, int(round(sg / pas))); noyau = np.ones(2 * kk + 1)
            E = np.convolve(R, noyau, mode='same'); Mw = np.convolve(modele(p), noyau, mode='same'); z = E / np.sqrt(Mw + 1.0)
            z[np.min(np.abs(t[:, None] - p[2::3][None, :]), axis=1) < 1.2 * sg] = -np.inf
            q = int(np.argmax(z))
            if not (z[q] > P['seuil_ajout'] and E[q] >= P['coups_ajout']):
                break
            p2, chi2b = ajuste(sorted(list(p[2::3]) + [float(t[q])]))
            if chi2 - chi2b <= 3.0 * np.log(len(t)):
                break
            p, chi2 = p2, chi2b
        for _ in range(3):                                   # composantes non significatives : retirées, puis nouvel ajustement
            aires = p[1::3] * p[3::3] * np.sqrt(2 * np.pi) / pas; fond = p[0] * 4.0 * p[3::3] / pas
            garde = (aires >= P['coups_min']) & (aires / np.sqrt(aires + fond + 1.0) >= P['signif'])
            if garde.all() or not garde.any():
                break
            p, chi2 = ajuste(sorted(p[2::3][garde]))
    except Exception:
        return None
    aires = p[1::3] * p[3::3] * np.sqrt(2 * np.pi) / pas; fond = p[0] * 4.0 * p[3::3] / pas
    garde = (aires >= P['coups_min']) & (aires / np.sqrt(aires + fond + 1.0) >= P['signif'])
    comp = sorted((dict(u=float(m), sigma=float(sg), aire=float(a)) for a, m, sg, g_ in zip(aires, p[2::3], p[3::3], garde) if g_), key=lambda c: c['u'])
    if not comp:
        return None
    return dict(composantes=comp, fond=float(p[0] / pas), chi2=float(chi2), ndf=int(len(t) - len(p)), pas=pas)


ECHELLES_MASSE = (1.0, 1.1, 0.9, 1.2, 1.3, 1.4, 1.5, 1.6)     # essayées dans cet ordre : 1 gagne à égalité


def nomme_groupe(Z, comp, membres, g_bas, g_haut, T, pas_masse, kappa=1.0, bornes=None, P=PAR_GAUSS):
    """Nomme les gaussiennes d'un groupe.
    membres : pics du groupe déjà nommés par le regroupement, [(u, A, ancre)] ; l'ancre est le pic pris pour l'isotope le plus
    stable (le plus intense, sauf si le motif d'ensemble de la carte le contredit). kappa : échelle des masses de la carte.
      a. chaque pic déjà nommé donne son nom à la gaussienne la plus proche ;
      b. une gaussienne de plus (épaulement, pic faible) est « nette » si elle n'est pas plus large que 1,6 fois les autres, si
         elle est séparée d'au moins deux largeurs des gaussiennes nommées, et si elle n'est pas au bord du groupe ; elle est
         nommée, de proche en proche à partir de l'ancre, si elle tombe à moins de `tol_ajout` pas de masse d'un noyau de
         LIES_GROUPE encore libre, sans sauter de noyau lié entre elle et les noyaux déjà nommés ;
      c. la règle de l'auteur est déclarée contredite si une gaussienne nommée a une aire nettement plus grande que l'ancre.
    Renvoie (liste de A | None par composante, indice de l'ancre, règle tenue, note), ou None si l'ancre n'a pas de gaussienne.
    La note sert à choisir kappa : elle monte avec les gaussiennes nettes nommées, baisse avec celles laissées sans nom."""
    As = LIES_GROUPE.get(Z, ()); noms = [None] * len(comp)
    if not comp or not As or not membres:
        return None
    pris, k0 = {}, None
    for um, A, anc in sorted(membres, key=lambda q: not q[2]):               # l'ancre d'abord
        g = (g_haut or g_bas) if A > STABLE.get(Z, A) else (g_bas or g_haut)
        libres = [k for k in range(len(comp)) if noms[k] is None]
        if not libres or A in pris:
            continue
        k = min(libres, key=lambda q: abs(comp[q]['u'] - um)); portee = max(1.5 * comp[k]['sigma'], 0.35 * kappa * g * pas_masse(Z, A) if g else 0.0)
        if abs(comp[k]['u'] - um) <= portee:
            noms[k] = int(A); pris[A] = k
            if anc:
                k0 = k
    if k0 is None:
        return None
    A0 = noms[k0]; sref = float(np.median([comp[k]['sigma'] for k in pris.values()])); a0 = comp[k0]['aire']; note = 0.0

    def nette(k):
        c = comp[k]
        if c['sigma'] > 1.6 * sref or any(abs(c['u'] - comp[q]['u']) < 2.0 * max(c['sigma'], comp[q]['sigma']) for q in pris.values()):
            return False
        return bornes is None or (c['u'] - bornes[0] > c['sigma'] and bornes[1] - c['u'] > c['sigma'])

    def candidat(k):
        dlt = comp[k]['u'] - comp[k0]['u']; g = (g_haut or g_bas) if dlt > 0 else (g_bas or g_haut)
        if not g:
            return None
        cand = sorted((abs((dlt - kappa * g * (T(Z, A) - T(Z, A0))) / (kappa * g * pas_masse(Z, A))), A) for A in As if (A - A0) * dlt > 0 and A not in pris)
        if not cand or cand[0][0] > P['tol_ajout']:
            return None
        e, A = cand[0]; bas, haut = min(pris), max(pris)
        if any((haut < B < A) or (A < B < bas) for B in As):                 # pas de noyau lié sauté entre A et les noyaux déjà nommés
            return None
        return e, A

    while True:
        C = [(abs(c[1] - A0), c[0], k, c[1]) for k in range(len(comp)) if noms[k] is None and nette(k) for c in [candidat(k)] if c]
        if not C:
            break
        _, e, k, A = min(C); noms[k] = int(A); pris[A] = int(k)
        note += min(1.0, np.log1p(comp[k]['aire']) / max(np.log1p(a0), 1e-9)) - 0.5 * (e / 0.2) ** 2
    for k in range(len(comp)):                                               # gaussiennes nettes restées sans nom, à portée d'isotope de l'ancre
        if noms[k] is None and nette(k):
            dlt = comp[k]['u'] - comp[k0]['u']; g = (g_haut or g_bas) if dlt > 0 else (g_bas or g_haut)
            if g and abs(dlt) <= 3.5 * kappa * g * pas_masse(Z, A0):
                note -= 0.5 * min(1.0, np.log1p(comp[k]['aire']) / max(np.log1p(a0), 1e-9))
    regle = not any(comp[k]['aire'] - a0 > 2.0 * np.sqrt(comp[k]['aire'] + a0) for k in pris.values() if k != k0)
    return noms, int(k0), bool(regle), float(note)


def isotopes_dans_elements(travail, nom, N, d1, zmax_iso=ZMAX_ISO, strict=False, gauss=True, echelles=ECHELLES_MASSE):
    """Parcours fixé par l'auteur (10 décembre 2026) : une fois les Z identifiés, les données sont regroupées autour de chaque
    élément, et les pics isotopiques sont cherchés dans chaque groupe en ajustant des gaussiennes sur la projection.
      1. Z identifiés : les lignes que le comptage à deux étiquettes (v14) garantit, et celles qui portent une étiquette.
         (Avec une seule étiquette, le comptage v13 bis se trompe sur les cartes à isotopes séparés : pas d'isotopes.)
      2. Regroupement : isotopes_par_paquet, avec ces Z imposés, rattache chaque pic à un élément et donne l'échelle locale.
      3. Isotopes : la projection des données du groupe est ajustée par une somme de gaussiennes (gaussiennes), une par
         isotope ; chaque gaussienne reçoit le nom du pic qu'elle ajuste, les gaussiennes de plus (épaulements, pics faibles)
         sont nommées par leur distance à l'ancre si elles sont nettes (nomme_groupe) ; l'intensité d'un isotope est l'aire de
         sa gaussienne. Un groupe à une seule gaussienne nommée reste une ligne d'élément, sans masse. gauss=False, ou un
         ajustement qui échoue : noms du regroupement (pics repérés, coups comptés dans une fenêtre).
      4. Échelle des masses : pour nommer les gaussiennes d'un groupe, l'écart entre isotopes n'est pas supposé égal à celui des
         tables. Les valeurs de `echelles` sont essayées pour chaque groupe et l'on garde celle qui nomme le mieux ses
         gaussiennes nettes ; 1 gagne à égalité. Le regroupement lui-même reste à l'échelle des tables : laisser chaque élément
         y choisir son échelle a été essayé et dégrade les cartes simulées (étape 226).
    Le comptage des Z garde la main : un pic qu'il nomme autrement que le regroupement garde son nom et est compté en
    désaccord ; un groupe n'est retenu que s'il ne contient aucun désaccord et, soit contient une ligne nommée par le comptage,
    soit a deux pics ou plus (strict=True : la première condition seule).
    Complète les lignes de N (Z, A, N, coups, ancre, regle, resolu, isotope, conflit ; lignes ajoutées pour les gaussiennes
    sans pic repéré) et renvoie le bilan (ou None sans Z)."""
    cc, c2 = redresse(travail, nom); mus = np.sort(np.asarray(c2.mus, float))
    est_pic = lambda u: bool(len(mus)) and float(np.min(np.abs(mus - u))) < 1e-6
    imp = [(l['u'], l['Z']) for l in N['lignes'] if l['Z'] is not None and (l.get('balise') or l['sur']) and est_pic(l['u'])]
    if not imp:
        return None
    _chemins(travail)
    import comptage_bis as CB
    dd = float(d1 or 300.0); _T = {}

    def T(Z, A):
        if (Z, A) not in _T:
            _T[(Z, A)] = float(np.exp(CB.ln_table(Z, A, dd)))
        return _T[(Z, A)]

    pas_masse = lambda Z, A: 0.5 * (T(Z, A + 1) - T(Z, A - 1)) if A > 1 else T(Z, 2) - T(Z, 1)
    ok = np.isfinite(c2.u) & (c2.w > 0); uu, ww = c2.u[ok], c2.w[ok]
    py = float(np.median(np.diff(np.unique(c2.y)))) if len(np.unique(c2.y)) > 1 else 0.0; _fits = {}

    def pas_cases(bas, haut):
        """Pas d'une case de la carte vu dans la coordonnée u, dans le groupe : écart médian de u entre une case et celle du dessus."""
        k = ok & (c2.u >= bas) & (c2.u < haut) & (c2.w >= 5); dico = {(round(float(a), 3), round(float(b), 3)): float(c) for a, b, c in zip(c2.x[k], c2.y[k], c2.u[k])}
        v = [abs(dico[(a, round(b + py, 3))] - c) for (a, b), c in dico.items() if (a, round(b + py, 3)) in dico]
        return float(np.median(v)) if len(v) >= 5 else 0.0

    def ajuste(bas, haut, init):                             # un ajustement par groupe, gardé d'une échelle des masses à l'autre
        cle = (round(bas, 4), round(haut, 4), tuple(round(m, 4) for m in init))
        if cle not in _fits:
            _fits[cle] = gaussiennes(uu, ww, bas, haut, init, q=pas_cases(bas, haut))
        fit = _fits[cle]
        return None if fit is None else dict(fit, composantes=[dict(c) for c in fit['composantes']])

    def construit(kappa):
        L = [dict(l) for l in N['lignes']]
        P, dg = isotopes_par_paquet(travail, c2, d1, zmax_iso, etiquettes=imp, marge=False)     # regroupement à l'échelle des tables (celui des essais 224 et 225)
        if not P:
            return None
        par_u = {round(p['u'], 6): p for p in P}; groupes, conflits = {}, 0
        for l in L:
            p = par_u.get(round(l['u'], 6))
            if p is None or p['Z'] is None:
                continue
            if l['Z'] is None and p['Z'] in LIES_GROUPE and p['Z'] <= zmax_iso and p['A'] not in LIES_GROUPE[p['Z']]:
                continue                                     # noyau de la ligne de goutte (¹⁷B…) : le pic reste sans nom
            g = groupes.setdefault(p['Z'], dict(membres=[], conflit=False, compte=False))
            if l['Z'] is not None and l['Z'] != p['Z']:
                g['conflit'] = True; l['conflit'] = True; conflits += 1; continue
            g['membres'].append((l, p)); g['compte'] |= l['Z'] is not None
        elements = []
        for Z in sorted(groupes):
            g = groupes[Z]; K = g['membres']
            if g['conflit'] or not K or not (g['compte'] or (len(K) >= 2 and not strict)):
                continue
            us = [p['u'] for l, p in K]
            elements.append(dict(Z=int(Z), element=ELEMENTS[Z] if Z < len(ELEMENTS) else None, u_min=float(min(us)), u_max=float(max(us)), pics=len(K),
                                 coups=float(sum(p['coups'] for l, p in K)), A_stable=int(STABLE.get(Z, 2 * Z)), K=K))
        for a, b in zip(elements[:-1], elements[1:]):        # bornes des groupes : à mi-chemin entre deux éléments voisins
            m = 0.5 * (a['u_max'] + b['u_min']); a['haut'] = m; b['bas'] = m
        for e in elements:
            e.setdefault('bas', e['u_min'] - 0.5 * (e.get('haut', e['u_max']) - e['u_max'])); e.setdefault('haut', e['u_max'] + 0.5 * (e['u_min'] - e['bas']))
        gains = dg.get('gains') or {}; lignes, ajoutees, note = [], [], 0.0
        for e in elements:
            Z, K = e['Z'], e.pop('K'); g_bas = gains.get(Z); g_haut = next((gains[z] for z in sorted(gains) if z > Z), None)
            for l, p in K:
                if l['Z'] is None:
                    l['Z'] = int(Z); l['isotope'] = True     # pic rattaché à l'élément par le regroupement
                l.update(coups=p['coups'], ancre=False)
            fit = ajuste(e['bas'], e['haut'], [p['u'] for l, p in K]) if gauss and Z <= zmax_iso and Z in LIES_GROUPE else None
            nm, kg = None, kappa
            if fit:                                          # l'échelle des masses peut changer d'un élément à l'autre : celle de la carte d'abord, puis les plus proches
                for kq in [kappa] + sorted((q for q in echelles if q != kappa), key=lambda q: abs(np.log(q / kappa))):
                    r_ = nomme_groupe(Z, fit['composantes'], [(p['u'], p['A'], p['ancre']) for l, p in K], g_bas, g_haut, T, pas_masse, kappa=kq, bornes=(e['bas'], e['haut']))
                    if r_ and (nm is None or r_[3] > nm[3] + 1e-9):
                        nm, kg = r_, kq
            if nm:
                noms, k0, regle, nt = nm; regle = bool(regle and all(p['regle'] for l, p in K)); note += nt; e['echelle'] = float(kg)
                nommees = [(c, A, k == k0) for k, (c, A) in enumerate(zip(fit['composantes'], noms)) if A is not None]; res = len(nommees) >= 2
                for c, A in zip(fit['composantes'], noms):
                    c['A'] = None if A is None else int(A)
                libres = [l for l, p in K]
                for c, A, anc in sorted(nommees, key=lambda q: -q[0]['aire']):   # chaque gaussienne nommée : la ligne déjà repérée la plus proche, sinon une ligne de plus
                    g = (g_haut or g_bas) if c['u'] > fit['composantes'][k0]['u'] else (g_bas or g_haut)
                    portee = max(1.5 * c['sigma'], 0.35 * kg * g * pas_masse(Z, A) if g else 0.0); l = min(libres, key=lambda q: abs(q['u'] - c['u']), default=None)
                    if l is not None and abs(l['u'] - c['u']) <= portee:
                        libres.remove(l)
                    else:
                        l = dict(u=float(c['u']), Z=int(Z), sur=False, balise=False, marge=None, marge_z=None, isotope=True, ajoutee=True); ajoutees.append(l)
                    l.update(coups=float(c['aire']), sigma_ajustee=float(c['sigma']), resolu=bool(res), ancre=bool(anc), regle=regle if res else None)
                    if res:
                        l.update(A=int(A), N=int(A - Z))
                        lignes.append(dict(Z=int(Z), A=int(A), N=int(A - Z), element=e['element'], u=float(l['u']), coups=float(c['aire']), ancre=bool(anc), regle=regle))
                for l in libres:
                    l.update(resolu=bool(res), regle=regle if res else None)
                e.update(resolu=bool(res), regle=regle if res else None, methode='gaussiennes',
                         ajustement=dict(composantes=fit['composantes'], fond=fit['fond'], chi2=fit['chi2'], ndf=fit['ndf']))
            else:                                            # noms du regroupement
                res = len(K) >= 2 and Z <= zmax_iso
                for l, p in K:
                    l.update(resolu=bool(res), ancre=bool(p['ancre']), regle=p['regle'] if res else None)
                    if res:
                        l.update(A=p['A'], N=p['N'])
                        lignes.append(dict(Z=int(Z), A=p['A'], N=p['N'], element=p['element'], u=p['u'], coups=p['coups'], ancre=bool(p['ancre']), regle=p['regle']))
                e.update(resolu=bool(res), regle=bool(all(p['regle'] for l, p in K)) if res else None, methode='pics')
        L = sorted(L + ajoutees, key=lambda l: l['u']); lignes.sort(key=lambda l: l['u'])
        return dict(J=float(-dg['note'] + note), L=L, lignes=lignes, elements=elements, conflits=int(conflits), ajoutees=len(ajoutees), kappa=float(kappa))

    essais = [r for r in (construit(1.0),) if r]
    if not essais:
        return dict(lignes=[], elements=[], regle='pic le plus intense = isotope le plus stable', imposes=len(imp), conflits=0, contredits=[], echec=True, marge=None, Zmax=int(zmax_iso),
                    ajoutees=0, echelle_masses={}, ambigus=[], cases=dict(Z=[0] * len(c2.u), A=[0] * len(c2.u)))
    B = essais[0]
    for r in essais[1:]:                                     # la première échelle (1) gagne à égalité
        if r['J'] > B['J'] + 1e-9:
            B = r
    N['lignes'][:] = B['L']; lignes, elements = B['lignes'], B['elements']
    for e in elements:                                       # groupe « à une unité près » : décalé d'une masse, son motif tomberait encore sur des noyaux liés
        As = sorted(l['A'] for l in lignes if l['Z'] == e['Z']); lies = LIES_GROUPE.get(e['Z'], ())
        e['ambigu'] = bool(e['resolu'] and As and any(all(A + d in lies for A in As) for d in (-1, 1)))
    # amas : chaque case de la carte est attribuée à l'élément dont le groupe la contient et, dans un groupe résolu, à l'isotope
    # dont la gaussienne y pèse le plus, si elle fait au moins la moitié du total (gaussiennes et fond) ; 0 = non attribuée
    Zc = np.zeros(len(c2.u), int); Ac = np.zeros(len(c2.u), int)
    for e in elements:
        k = ok & (c2.u >= e['bas']) & (c2.u < e['haut']); Zc[k] = e['Z']; aj = e.get('ajustement')
        if aj and e['resolu'] and k.any():
            C = aj['composantes']; uk = c2.u[k]
            dens = np.array([c['aire'] / (c['sigma'] * np.sqrt(2 * np.pi)) * np.exp(-0.5 * ((uk - c['u']) / c['sigma']) ** 2) for c in C])
            j = dens.argmax(0); part = dens.max(0) / np.maximum(dens.sum(0) + aj['fond'], 1e-300); noms = np.array([c['A'] or 0 for c in C])
            Ac[k] = np.where(part >= 0.5, noms[j], 0)
    for l in lignes:
        l['amas'] = float(c2.w[(Zc == l['Z']) & (Ac == l['A'])].sum())
    return dict(lignes=lignes, elements=elements, regle='pic le plus intense = isotope le plus stable', imposes=len(imp), conflits=B['conflits'],
                contredits=[e['Z'] for e in elements if e['regle'] is False], echec=False, marge=None, Zmax=int(zmax_iso), ajoutees=B['ajoutees'],
                echelle_masses={int(e['Z']): e['echelle'] for e in elements if e.get('echelle')}, ambigus=[e['Z'] for e in elements if e.get('ambigu')], cases=dict(Z=Zc.tolist(), A=Ac.tolist()))


def identifie(x, y, n, annonce, etiquettes=(), travail=None, nom='carte', px=None, py=None, deja_en_cases=False, sous_processus=True,
              reutilise=True, masses=(), avance=()):
    """Carte (x, y, coups) + fiche annoncée (+ étiquettes) → lecture de la chaîne ; avec des étiquettes, noms des éléments
    comptés, puis isotopes cherchés dans chaque élément. Renvoie un dictionnaire sérialisable (listes), prêt pour l'affichage."""
    import tempfile
    travail = racine(travail or tempfile.mkdtemp(prefix='dee_id_'))
    res = os.path.join(travail, 'resultats', 'references', 'simulation', nom, 'resultats.json')
    if not (reutilise and os.path.exists(res)):
        ecrit(travail, nom, x, y, n, annonce, px, py, deja_en_cases)
        etat, message = lit(travail, nom, sous_processus)
        if etat != 'ok':
            return dict(etat='arrêt', message=message, travail=travail)
    L = lecture(travail, nom); N = nomme(travail, nom, etiquettes)
    if PROCEDE == 'auteur':                                  # procédé de l'auteur : charges puis isotopes, dès deux étiquettes de charges différentes
        from . import auteur
        I = auteur.procede(travail, nom, N, annonce.get('d1'), masses=masses, avance=avance) if len({e['Z'] for e in N['etiquettes']}) >= 2 else None
    else:                                                    # version des étapes 224 à 227
        I = isotopes_dans_elements(travail, nom, N, annonce.get('d1'), gauss=AVEC_GAUSSIENNES, echelles=ECHELLES_MASSE) if N.get('compatible') else None      # deux étiquettes compatibles : les Z sont fixés aux deux bouts
    c = np.load(os.path.join(travail, 'scripts', 'cache', 'references', 'simulation', nom + '_redressement.npz'))
    u2 = np.asarray(N.pop('u2'), float); pics = np.asarray(N.pop('pics'), float); cx, cy, w = c['x'], c['y'], c['w']
    T = traces(cx, cy, w, u2, [l['u'] for l in N['lignes']])
    for l, t in zip(N['lignes'], T):
        l['trace'] = t; l['element'] = None if l['Z'] is None or not 0 < l['Z'] < len(ELEMENTS) else ELEMENTS[l['Z']]
    Tc = traces(cx, cy, w, c['u'], [l['u'] for l in L['lignes']])
    um = np.array([l['u'] for l in L['lignes']], float)
    for i, (l, t) in enumerate(zip(L['lignes'], Tc)):       # position de chaque ligne de la chaîne dans la coordonnée u2 (affichage)
        v = [abs(um[k] - um[i]) for k in (i - 1, i + 1) if 0 <= k < len(um)]; s = np.isfinite(u2) & np.isfinite(c['u']) & (w > 0)
        s &= np.abs(c['u'] - um[i]) <= 0.3 * (min(v) if v else 1.0)
        o = np.argsort(u2[s]); cw = np.cumsum(w[s][o])
        l['trace'] = t; l['u2'] = float(u2[s][o][np.searchsorted(cw, 0.5 * cw[-1])]) if s.sum() else None
    fin = lambda v: [None if not np.isfinite(a) else round(float(a), 4) for a in v]
    K = controle(cx, w, u2, [l['u'] for l in N['lignes']])
    if K:
        for k, l in zip(K['lignes'], N['lignes']):
            k['Z'] = l['Z']; k['element'] = l.get('element')
    amas = I.pop('cases') if I else None                     # élément et isotope attribués à chaque case (0 = aucun)
    return dict(etat='ok', travail=travail, annonce=annonce, chaine=L, comptage=N, pics=fin(pics), controle=K, isotopes=I,
                carte=dict(x=fin(cx), y=fin(cy), w=fin(w), u=fin(c['u']), u2=fin(u2), **({'Z': amas['Z'], 'A': amas['A']} if amas and len(amas['Z']) == len(cx) else {})))


def charge_csv(texte):
    """Lit un tableau de texte : colonnes x, y et, en option, coups (séparateur virgule, point-virgule, tabulation ou espace ;
    ligne d'en-tête acceptée). Deux colonnes = une ligne par événement."""
    import io, re
    lignes = [l for l in texte.replace('\r', '').split('\n') if l.strip()]
    if lignes and re.search(r'[A-Za-zÀ-ÿ]', lignes[0].replace('e+', '').replace('e-', '').replace('E+', '').replace('E-', '')):
        lignes = lignes[1:]
    sep = ',' if ',' in lignes[0] else ';' if ';' in lignes[0] else None
    d = np.loadtxt(io.StringIO('\n'.join(lignes)), delimiter=sep, ndmin=2)
    if d.shape[1] < 2:
        raise ValueError('il faut au moins deux colonnes : x (énergie résiduelle) et y (perte d\'énergie)')
    n = d[:, 2] if d.shape[1] > 2 else np.ones(len(d))
    return d[:, 0], d[:, 1], n


def identifie_json(texte, annonce, etiquettes=(), travail=None, nom='carte', pas=None, sous_processus=True, avance=(), masses=()):
    """Même chose que identifie, depuis un texte CSV, vers une chaîne JSON (serveur local et navigateur)."""
    try:
        x, y, n = charge_csv(texte)
        r = identifie(x, y, n, annonce, [(e['x'], e['y'], e['Z']) for e in etiquettes], travail=travail, nom=nom,
                      px=pas[0] if pas else None, py=pas[1] if pas else None, sous_processus=sous_processus,
                      masses=[(e['x'], e['y'], e['Z'], e['A']) for e in etiquettes if e.get('A')] + [dict(q) for q in (masses or ())], avance=avance or ())
        r.pop('travail', None)
        if r.get('chaine'):
            r['chaine'].pop('journal', None); r['chaine'].pop('figures', None)
    except Exception as ex:
        r = dict(etat='erreur', message=repr(ex)[:400])
    def propre(v):                                           # JSON strict : ni NaN ni infini
        if isinstance(v, dict):
            return {k: propre(w) for k, w in v.items()}
        if isinstance(v, (list, tuple)):
            return [propre(w) for w in v]
        if isinstance(v, (float, np.floating)):
            return float(v) if np.isfinite(v) else None
        if isinstance(v, np.integer):
            return int(v)
        return v
    return json.dumps(propre(r), ensure_ascii=False, default=str, allow_nan=False)
