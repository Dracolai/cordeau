"""dee_id.diagnostic — mode diagnostic (expert) : pourquoi une carte se redresse mal.

Rien ici ne change un nom ni une sortie de la chaîne : le module relit ce que la chaîne gelée a écrit (resultats.json,
JOURNAL.md, figures, cache du redressement) et rappelle les fonctions gelées de lecture des crêtes
(``outils_cartes.cretes``, ``outils_cartes.suivi``, ``bas_energie_outils.cretes_deux_sens``, ``ecarts_bas``) avec les
réglages de la règle mécanique de la chaîne, pour montrer :

  1. où les crêtes ont été trouvées (tranches verticales, étape 2), c'est-à-dire ce que la fonction a vu ;
  2. l'écart de chaque point de crête (tranches verticales et horizontales) à sa ligne, en espacements de ligne, le long
     de la carte (x / x_fin) : si l'hypothèse d'homothétie tient, tous les points restent près de zéro ;
  3. la courbe maîtresse : les crêtes ramenées à l'échelle de leur ligne, (x − x0)/(c − y0) et (y − y0)/(c − y0), doivent se
     superposer sur une seule courbe, celle de la fonction retenue ;
  4. les indicateurs que la chaîne a calculés elle-même (plancher de bruit, fonction retenue, corrections du bas des
     lignes et leurs garde-fous, premier nom), et ses figures étape par étape.
"""
import os
import re
import json
import base64
import numpy as np

from . import moteur as M

ETAPES = ('etape02_cretes', 'etape03_familles_de_fonctions', 'etape04_fonction_affinee', 'etape05_donnees_redressees',
          'etape06b_bas_des_lignes', 'etape06c_correction_stricte', 'etape07_gaussiennes_par_famille')
MAX_POINTS = 3500                                            # points envoyés à l'affichage, par nuage


def _r(v, n=4):
    return [None if not np.isfinite(a) else round(float(a), n) for a in np.asarray(v, float)]


def _sous(n, k, graine=0):
    """Indices d'un sous-échantillon fixe de taille ≤ k (affichage seulement)."""
    if n <= k:
        return np.arange(n)
    return np.sort(np.random.default_rng(graine).choice(n, k, replace=False))


def _journal(texte):
    """Ce que le journal de la chaîne dit de la forme des lignes (étapes 2 à 4), lu dans son texte (le texte est gelé)."""
    J = {}
    m = re.search(r'(\d+) maxima locaux dans des tranches verticales, (\d+) segments', texte)
    if m:
        J['maxima'], J['segments'] = int(m.group(1)), int(m.group(2))
    m = re.search(r'Plancher de bruit[^:]*: rms = (\d+(?:\.\d+)?)', texte)
    if m:
        J['plancher'] = float(m.group(1))
    m = re.search(r'## Étape 3.*?\n(.*?)\n## ', texte, re.S)
    if m:
        J['familles'] = [dict(nom=a.strip(), rms=float(b)) for a, b in re.findall(r'^\| ([^|]+?) \| ([\d.]+) \|$', m.group(1), re.M)]
    m = re.search(r'## Étape 4.*?\n(.*?)\n## ', texte, re.S)
    if m:
        J['fonctions'] = [dict(nom=a.strip(), rms=float(b)) for a, b in re.findall(r'^\| ([^|]+?) \| ([\d.]+) \|$', m.group(1), re.M)]
        r = re.search(r'Retenue : \*\*(.+?)\*\*', m.group(1))
        J['retenue'] = r.group(1) if r else None
    m = re.search(r'(\d+) lignes repérées sur la projection', texte)
    if m:
        J['lignes_projection'] = int(m.group(1))
    m = re.search(r'Fonction à 7 paramètres ajustée bas compris.*?(paramètre en butée)', texte)
    J['butee_6b'] = bool(m)
    m = re.search(r'Écartée malgré tout : elle fait perdre des lignes \((\d+) → (\d+)\)', texte)
    J['perte_6b'] = [int(m.group(1)), int(m.group(2))] if m else None
    return J


def _reglages(x, y, R):
    """Réglages de lecture de la règle mécanique (étape 28), tels que la chaîne les a notés, ou recalculés."""
    L = (R or {}).get('lecture') or {}
    pas_ = lambda v: float(np.median(np.diff(np.unique(np.round(v, 6)))))
    return dict(DX=L.get('DX') or pas_(x), DY=L.get('DY') or pas_(y), ymin=L.get('ymin') or 0.01 * float(y.max() - y.min()),
                umax=L.get('umax') or 2 * float(y.max()), larg=L.get('larg') or 2, prom=L.get('prom') or 1.0)


def calcule(travail, nom, figures=True):
    """Diagnostic d'une carte déjà passée dans la chaîne (ou arrêtée par elle). Renvoie un dictionnaire sérialisable."""
    M._chemins(travail)
    from outils_cartes import cretes, suivi
    from fonction import courbe, redresse
    from bas_energie_outils import cretes_deux_sens, ecarts_bas
    D = os.path.join(travail, 'resultats', 'references', 'simulation', nom)
    F = os.path.join(travail, 'figures', 'references', 'simulation', nom)
    fr = os.path.join(D, 'resultats.json'); fj = os.path.join(D, 'JOURNAL.md')
    cache = os.path.join(travail, 'scripts', 'cache', 'references', 'simulation', nom + '_redressement.npz')
    R = json.load(open(fr)) if os.path.exists(fr) else None
    texte = open(fj, encoding='utf-8').read() if os.path.exists(fj) else ''
    d = np.loadtxt(os.path.join(travail, 'donnees', 'simulation', nom + '.csv'), delimiter=',', skiprows=1, ndmin=2)
    d = d[d[:, 0] >= 0]; x, y, w = d[:, 0], d[:, 1], d[:, 2]
    C = _reglages(x, y, R)
    out = dict(etat='ok' if R else 'arrêt', reglages=C, journal=_journal(texte), texte=texte, v21=M.etat_v21(travail, nom))

    # 1. crêtes de l'étape 2 (tranches verticales) et segments suivis : ce que la fonction a vu
    pts = cretes(x, y, w, C['DX'], C['DY'], ymin=C['ymin'], larg=C['larg'], prom=C['prom'])
    segs = suivi(pts, tol_y=2.5 * C['DY'], saut_x=10 * C['DX'], nmin=12) if len(pts) else []
    o = _sous(len(pts), MAX_POINTS)
    out['cretes'] = dict(x=_r(pts[o, 0]) if len(pts) else [], y=_r(pts[o, 1]) if len(pts) else [], n=int(len(pts)))
    out['segments'] = [dict(x=_r(s[::max(1, len(s) // 60), 0]), y=_r(s[::max(1, len(s) // 60), 1]), n=int(len(s))) for s in segs]
    out['carte'] = dict(xmax=float(np.quantile(x, 0.999)), ymax=float(np.quantile(y, 0.999)))
    if not (R and os.path.exists(cache)):
        return out

    # 2. la fonction retenue et les lignes
    c = np.load(cache); th = np.asarray(c['th'], float); mus = np.asarray(c['mus'], float); xfin = np.asarray(c['xfin'], float)
    cmax = 3 * C['umax']; sp = np.abs(np.gradient(mus)) if len(mus) > 1 else np.array([0.1 * mus[0]])
    out['fonction'] = dict(th=_r(th, 6), noms=['lambda', 'm', 'x0', 'y0', 'xi', 's', 'nu'], homothetique=bool(th[4] == 0))
    courbes = []
    for k, (m, xf) in enumerate(zip(mus, xfin)):
        xs = np.linspace(max(float(x.min()), th[2] + 1e-6), xf, 90); ys = courbe(xs, m, th)
        courbes.append(dict(u=float(m), x_fin=float(xf), x=_r(xs), y=_r(ys)))
    out['courbes'] = courbes

    # 3. écarts des crêtes à leur ligne (tranches dans les deux sens, comme l'étape 6b)
    try:
        Xb, Yb, Kb, xr = cretes_deux_sens(x, y, w, th, mus, xfin, C['DX'], C['DY'], C['larg'], C['prom'], cmax)
        e = ecarts_bas(courbe, th, Xb, Yb, Kb, mus, sp, xr, cmax); dv = e['d']
    except Exception as ex:                                  # carte où les lignes ne se suivent pas : on le dit
        out['ecarts_erreur'] = repr(ex)[:200]; return out
    ok = np.isfinite(dv); Xb, Yb, Kb, xr, dv = Xb[ok], Yb[ok], Kb[ok], xr[ok], dv[ok]
    o = _sous(len(dv), MAX_POINTS, 1)
    x0, y0 = th[2], th[3]
    out['ecarts'] = dict(xr=_r(xr[o]), d=_r(dv[o]), k=[int(v) for v in Kb[o]], x=_r(Xb[o]), y=_r(Yb[o]),
                         xn=_r((Xb[o] - x0) / (mus[Kb[o]] - y0)), yn=_r((Yb[o] - y0) / (mus[Kb[o]] - y0)), n=int(len(dv)),
                         milieu=e['milieu'], bas=e['bas'], derive=e['derive'])
    # courbe maîtresse de la fonction : chaque ligne ramenée à son échelle (une seule courbe si la forme est homothétique)
    out['maitresse'] = [dict(k=k, xn=_r((np.array(cb['x']) - x0) / (cb['u'] - y0)), yn=_r((np.array(cb['y'], float) - y0) / (cb['u'] - y0))) for k, cb in enumerate(courbes)]

    # 4. par ligne : jusqu'où les crêtes descendent, et l'écart au bas
    u_seg = [redresse(s[:, 0], s[:, 1], th, cmax=cmax) for s in segs]
    lignes = []
    for k in range(len(mus)):
        vu = [s[np.abs(us - mus[k]) < 0.3 * sp[k], 0] for s, us in zip(segs, u_seg)]
        vu = np.concatenate(vu) if vu else np.array([])
        s = Kb == k; bas = s & (xr < 0.1); mil = s & (xr > 0.2) & (xr < 0.9)
        lignes.append(dict(u=float(mus[k]), x_fin=float(xfin[k]), points=int(s.sum()),
                           vu_des=float(vu.min() / xfin[k]) if len(vu) else None,          # la fonction a vu la ligne à partir de x/x_fin
                           cretes_des=float(xr[s].min()) if s.any() else None,              # crêtes rattachées (deux sens) à partir de
                           ecart_bas=float(np.median(dv[bas])) if bas.sum() >= 3 else None,
                           ecart_milieu=float(np.median(dv[mil])) if mil.sum() >= 3 else None))
    out['lignes'] = lignes

    # 5. ce que la chaîne a décidé elle-même
    out['chaine'] = {k: R.get(k) for k in ('bas_des_lignes', 'correction_stricte', 'correction_par_lignes', 'fraction_attribuee')}
    I = R.get('identification') or {}
    out['chaine']['identification'] = {k: I.get(k) for k in ('Z0', 'ambiguite', 'consensus', 'candidats')}
    if figures:
        out['figures'] = []
        for f in ETAPES:
            p = os.path.join(F, f + '.png')
            if os.path.exists(p):
                out['figures'].append(dict(nom=f, png=base64.b64encode(open(p, 'rb').read()).decode('ascii')))
    return out


def verdicts(D):
    """Lecture des indicateurs en quelques verdicts (codes, l'affichage les traduit). Seuils calés sur les dix cartes test
    (le 12/12/2026) : seule la carte Guo (FAZIA, Si–CsI) dépasse 3 pour la forme et 1,5 espacement au début des lignes.
    0,5 espacement = à mi-chemin de la ligne voisine : au-delà, une crête est plus près d'une autre ligne."""
    V = []
    J = D.get('journal') or {}; E = D.get('ecarts') or {}; L = D.get('lignes') or []; Ch = D.get('chaine') or {}
    if J.get('plancher') and J.get('fonctions'):
        r = min(f['rms'] for f in J['fonctions']); q = r / J['plancher']
        V.append(dict(cle='forme', niveau='ok' if q < 1.5 else 'moyen' if q < 3 else 'non', valeur=round(q, 1)))
    if E.get('milieu') is not None and np.isfinite(E['milieu']):
        m = E['milieu']; V.append(dict(cle='milieu', niveau='ok' if m < 0.15 else 'moyen' if m < 0.3 else 'non', valeur=round(m, 2)))
    if E.get('bas') is not None and np.isfinite(E['bas']):
        b = E['bas']; V.append(dict(cle='bas', niveau='ok' if b < 0.35 else 'moyen' if b < 1.5 else 'non', valeur=round(b, 2)))
    vus = [l['vu_des'] for l in L if l.get('vu_des') is not None]
    if vus:                                                  # information : sur les cartes qui se lisent bien aussi, la forme est vue dès 0,1 à 0,5 x_fin
        V.append(dict(cle='vu', niveau='info', valeur=round(float(np.median(vus)), 2)))
    b6 = Ch.get('bas_des_lignes') or {}; c6 = Ch.get('correction_stricte') or {}
    if b6:
        applique = bool(b6.get('retenue') or c6.get('retenue'))
        inutile = not applique and E.get('bas') is not None and np.isfinite(E['bas']) and E['bas'] < 0.35   # le début des lignes tient sans elles
        V.append(dict(cle='corr', niveau='ok' if applique or inutile else 'info',
                      valeur=dict(b=bool(b6.get('retenue')), c=bool(c6.get('retenue')), butee=bool(J.get('butee_6b')),
                                  monotonie=c6.get('monotonie'), inutile=bool(inutile))))
    v21 = D.get('v21')
    if v21:                                                  # correction v21 (0.4.0) : appliquée ou non, et pourquoi
        V.append(dict(cle='v21', niveau='ok' if v21.get('appliquee') else 'info', valeur=dict(etat=v21.get('etat'))))
    return V


def calcule_json(travail, nom, figures=True):
    try:
        D = calcule(travail, nom, figures)
        D['verdicts'] = verdicts(D)
    except Exception as ex:
        D = dict(etat='erreur', message=repr(ex)[:400])

    def propre(v):
        if isinstance(v, dict):
            return {k: propre(w) for k, w in v.items()}
        if isinstance(v, (list, tuple)):
            return [propre(w) for w in v]
        if isinstance(v, (float, np.floating)):
            return float(v) if np.isfinite(v) else None
        if isinstance(v, (np.integer, np.bool_)):
            return v.item()
        return v
    return json.dumps(propre(D), ensure_ascii=False, allow_nan=False)
