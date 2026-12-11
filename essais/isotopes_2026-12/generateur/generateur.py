"""Générateur de l'essai pré-spécifié des isotopes (décembre 2026) : identique au générateur gelé v2 du banc simulé, sauf que la
vérité par case note (Z, A) aussi en mode Z, et que les sorties vont dans <CORDEAU_ESSAI_CARTES>/simulation et /verite.
Banc simulé — générateur de cartes ΔE–E (PREENREGISTREMENT_banc_simule_2026-10-24.md).

N'importe aucun module de la chaîne. Chaque carte est tirée d'une graine ; sa vérité (épaisseurs, gains, lignes présentes,
premier Z, projectile…) est écrite à part, dans un fichier que la chaîne ne lit pas.
  F1 : Si–Si, mode Z        F2 : Si–CsI, mode Z        F3 : Si–Si, isotopes (Z ≤ 5)        F4 : Si–CsI, isotopes (Z ≤ 4)
Usage : python generateur.py <famille> <graine> [<graine> …]   →   donnees/simulation/<carte>.csv, verite/<carte>.json"""
import os
import sys
import json
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from arret import Ion

DOSSIER = os.environ.get('CORDEAU_ESSAI_CARTES', os.path.join(os.path.dirname(ICI), 'cartes'))   # essai pré-spécifié : cartes et vérité hors du dépôt par défaut
SORTIE = os.path.join(DOSSIER, 'simulation')
VERITE = os.path.join(DOSSIER, 'verite')
os.makedirs(SORTIE, exist_ok=True); os.makedirs(VERITE, exist_ok=True)

# rendements isotopiques relatifs des noyaux légers (ordres de grandeur des réactions aux énergies de Fermi), perturbés
# carte par carte ; au-delà de Z = 5, masse centrée sur la vallée de stabilité, un peu côté riche en neutrons
LEGERS = {1: {1: 1.0, 2: 0.4, 3: 0.2}, 2: {3: 0.15, 4: 1.0, 6: 0.04, 8: 0.003}, 3: {6: 0.5, 7: 1.0, 8: 0.2, 9: 0.05},
          4: {7: 0.4, 9: 1.0, 10: 0.6, 11: 0.05}, 5: {8: 0.05, 10: 0.6, 11: 1.0, 12: 0.2, 13: 0.05}}
PROJECTILES = {18: 40, 26: 56, 36: 84, 40: 90, 48: 112, 54: 129}
_IONS = {}


def ion(Z, A):
    if (Z, A) not in _IONS:
        _IONS[(Z, A)] = Ion(Z, A)
    return _IONS[(Z, A)]


def a_stable(Z):
    """Masse de la vallée de stabilité β : Z = A / (1,98 + 0,0155 A^(2/3)) (formule semi-empirique), résolue en A."""
    A = 2.0 * Z
    for _ in range(50):
        A = Z * (1.98 + 0.0155 * A ** (2 / 3))
    return A


def tire_carte(famille, graine):
    rng = np.random.default_rng(graine)
    c = dict(famille=famille, graine=int(graine))
    sicsi = famille in ('F2', 'F4'); iso = famille in ('F3', 'F4')
    c['type'] = 'SiCsI' if sicsi else 'SiSi'; c['mode'] = 'isotopes' if iso else 'Z'
    # épaisseurs vraies et annoncées (nominales, arrondies à 50 µm)
    c['d1'] = float(rng.uniform(100, 500)); c['d2'] = float(rng.uniform(300, 1500))
    if sicsi:                                                      # Si devant le CsI : INDRA/FAZIA (Z) ; jusqu'à CSHINE (isotopes)
        c['d1'] = float(rng.uniform(300, 500) if not iso else rng.uniform(300, 1500)); c['d2'] = None
    nominal = lambda d: float(50 * round(d / 50 + rng.normal(0, 0.15)))   # l'épaisseur annoncée peut être fausse de ~1 classe
    c['d1_annonce'] = nominal(c['d1']); c['d2_annonce'] = nominal(c['d2']) if c['d2'] else None
    c['non_uniformite'] = float(rng.uniform(0.01, 0.02)); c['couche_morte'] = float(rng.uniform(0.3, 1.0))
    # réaction
    c['Zp'] = int(rng.choice([18, 26, 36, 40, 48, 54])) if not iso else int(rng.choice([18, 26, 36]))
    c['Ap'] = PROJECTILES[c['Zp']]; c['E_u'] = float(rng.uniform(15, 50))
    c['tache'] = bool(rng.random() < 0.5) and not iso
    c['Zmax_iso'] = 5 if famille == 'F3' else 4 if famille == 'F4' else None
    c['Zmax'] = 8 if iso else c['Zp'] + 1                       # cartes isotopiques : des lignes plus lourdes au-dessus
    c['Z_coupure'] = int(rng.integers(1, 21)) if not iso else 1 # premier Z visible, réglé par un seuil en ΔE
    c['seuil_q'] = float(rng.uniform(0.3, 0.7))
    c['bosse_decalage'] = float(rng.uniform(0.5, 3.0))         # le quasi-projectile culmine sous Z_p
    c['tau'] = float(rng.uniform(1.5, 3.0)); c['pair_impair'] = float(rng.uniform(0.10, 0.20))
    c['nz_fragments'] = float(rng.uniform(-0.02, 0.08))       # écart relatif de A à la vallée de stabilité
    c['evenements'] = int(10 ** rng.uniform(4, 7))                 # événements dans la carte
    # détecteur et électronique
    c['phd_xe'] = float(rng.uniform(0.0, 0.05)); c['bruit_MeV'] = float(rng.uniform(0.02, 0.10))
    c['non_lineaire'] = float(rng.uniform(0.005, 0.02)); c['piedestal'] = float(rng.uniform(-0.02, 0.02))
    c['palette'] = bool(rng.random() < 0.2)
    if sicsi:
        c['horn_a2'] = float(rng.uniform(0.2, 0.8))           # quenching (MeV), loi de Birks intégrée
        c['resolution_lumiere'] = float(rng.uniform(0.01, 0.03))
    else:
        c['veto_3e_etage'] = float(rng.uniform(0.95, 1.0))      # les ions qui traversent Si2 partent dans la carte suivante
    return c, rng


def rendements(c, rng):
    """Liste des (Z, A, poids) émis."""
    out = []
    for Z in range(1, c['Zmax'] + 1):
        y = Z ** (-c['tau']) * (1 + c['pair_impair'] * (1 if Z % 2 == 0 else -1))
        if c['mode'] == 'Z' and Z >= 0.6 * c['Zp']:                # bosse du quasi-projectile, sous Z_p
            y *= 1 + 8 * np.exp(-0.5 * ((Z - (c['Zp'] - c['bosse_decalage'])) / 2.5) ** 2)
        if Z <= 5:
            As = list(LEGERS[Z]); poids = np.array([LEGERS[Z][a] for a in As]) * np.exp(rng.normal(0, 0.3, len(As)))
        else:
            a0 = a_stable(Z) * (1 + c['nz_fragments']); As = list(range(int(a0) - 3, int(a0) + 5))
            poids = np.exp(-0.5 * ((np.array(As) - a0) / (0.8 + 0.02 * Z)) ** 2)
        poids = poids / poids.sum()
        out += [(Z, int(A), float(y * p)) for A, p in zip(As, poids) if p > 1e-3]
    return out


def lumiere(E, Z, A, a2):
    """Lumière du CsI(Tl), loi de Birks intégrée (Horn) : L = E − a2·A·Z²·ln(1 + E/(a2·A·Z²))."""
    k = a2 * A * Z ** 2
    return E - k * np.log1p(E / k)


def genere(famille, graine):
    c, rng = tire_carte(famille, graine)
    # seuil de détection en ΔE : une fraction q du ΔE médian de l'élément de coupure (pré-tirage de ses énergies) ; si cet
    # élément ne traverse jamais d₁, on descend jusqu'au Z le plus lourd qui la traverse. Les éléments entièrement sous le
    # seuil (Z < Z_coupure − 2) ne sont pas simulés : la carte est la même.
    seuil_dE, zc = 0.0, c['Z_coupure']
    while zc > 1:
        ac = int(round(a_stable(zc))) if zc > 5 else max(LEGERS[zc], key=LEGERS[zc].get)
        Eu0 = c['E_u'] * rng.beta(12, 2.5, 20000); io0 = ion(zc, ac)
        Er0 = io0.residuelle(Eu0 * ac, c['d1']); de0 = Eu0 * ac - Er0
        if (Er0 > 0).mean() > 0.05:
            seuil_dE = c['seuil_q'] * float(np.median(de0[Er0 > 0])); break
        zc -= 1
    c['Z_coupure_effectif'] = int(zc); c['seuil_dE_MeV'] = seuil_dE
    lst = [t for t in rendements(c, rng) if t[0] >= zc - 2]; p = np.array([w for *_, w in lst]); p /= p.sum()
    H = np.zeros((512, 512)); ex = ey = np.linspace(0, 4096, 513); Zvus = set(); isos = set(); n_carte = 0; gains = None
    cles = sorted({(z, a) for z, a, _ in lst} | ({(c['Zp'], c['Ap'])} if c['tache'] else set()))
    # vérité case par case : comptes par noyau (mode isotopes) ou par élément (mode Z)
    etiq = cles                                                  # copie de diagnostic : vérité par (Z, A) dans tous les modes
    HV = {e: np.zeros((512, 512), np.int32) for e in etiq}
    perce = {z: [0, 0] for z in sorted({z for z, _ in cles})}       # par Z : événements, dont qui traversent d₂
    genere_tot = 0
    while n_carte < c['evenements'] and genere_tot < 30 * c['evenements'] + 2_000_000:   # par paquets, jusqu'au nombre visé dans la carte
        n = int(min(2_000_000, max(100_000, 2 * (c['evenements'] - n_carte)))); genere_tot += n
        k = rng.choice(len(lst), n, p=p)
        Zs = np.array([lst[i][0] for i in k]); As = np.array([lst[i][1] for i in k])
        # énergie : source rapide (quasi-projectile) et source lente (évaporation), E ≤ E faisceau par nucléon
        rapide = rng.random(n) < 0.7
        Eu = np.where(rapide, c['E_u'] * rng.beta(12, 2.5, n), np.minimum(rng.gamma(2.0, 2.5, n) + 0.5, c['E_u']))
        E0 = Eu * As                                               # loi bêta : pas d'accumulation à E faisceau
        if c['tache']:                                             # projectile quasi élastique
            mt = rng.random(n) < 0.03; Zs[mt] = c['Zp']; As[mt] = c['Ap']; E0[mt] = c['E_u'] * c['Ap'] * rng.normal(0.985, 0.006, mt.sum())
        dE = np.zeros(n); E2 = np.zeros(n)
        for (Z, A) in set(zip(Zs.tolist(), As.tolist())):
            m = (Zs == Z) & (As == A); io = ion(Z, A)
            Ein = io.residuelle(E0[m], c['couche_morte'])
            d1 = c['d1'] * (1 + c['non_uniformite'] * rng.normal(0, 1, m.sum()))
            Er1 = io.residuelle(Ein, d1)
            de = Ein - Er1 + rng.normal(0, 1, m.sum()) * np.sqrt(0.182 * Z ** 2 * d1 * 1e-4)   # dispersion de Bohr dans d₁
            if c['type'] == 'SiSi':
                Er2 = io.residuelle(Er1, c['d2']); e2 = Er1 - Er2
                perce[Z][0] += int((Er1 > 0).sum()); perce[Z][1] += int((Er2 > 0).sum())
                e2 = e2 * np.where(Er2 <= 0, 1 - c['phd_xe'] * (Z / 54) ** 2, 1.0)            # défaut d'amplitude des ions arrêtés
                e2 = np.where((Er2 > 0) & (rng.random(m.sum()) < c['veto_3e_etage']), 0.0, e2)  # veto du 3ᵉ étage
            else:
                e2 = lumiere(Er1, Z, A, c['horn_a2']) * (1 + c['resolution_lumiere'] * rng.normal(0, 1, m.sum()))
            e2 = np.where(Er1 > 0, e2, 0.0)
            dE[m] = de; E2[m] = e2
        ok = (dE > seuil_dE) & (E2 > 0)                           # seuil de détection en ΔE : fixe le premier Z visible
        if not ok.any():
            continue
        if gains is None:                                          # électronique : axes en canaux sur 4096, fixés au premier paquet
            gains = (3800 / np.percentile(E2[ok], 99.9), 3800 / np.percentile(dE[ok], 99.9))
        gx, gy = gains
        x = gx * (E2[ok] + rng.normal(0, c['bruit_MeV'], ok.sum())); y = gy * (dE[ok] + rng.normal(0, c['bruit_MeV'], ok.sum()))
        x = x * (1 + c['non_lineaire'] * x / 4096) + c['piedestal'] * 4096
        y = y * (1 + c['non_lineaire'] * y / 4096) - c['piedestal'] * 4096
        x = np.minimum(x, 4095.5); y = np.minimum(y, 4095.5)      # saturation de l'ADC
        m = (x > 0) & (y > 0)
        H += np.histogram2d(x[m], y[m], bins=[ex, ey])[0]
        Zo, Ao = Zs[ok][m], As[ok][m]
        for e in etiq:
            me = (Zo == e[0]) & (Ao == e[1])
            if me.any():
                HV[e] += np.histogram2d(x[m][me], y[m][me], bins=[ex, ey])[0].astype(np.int32)
        Zvus |= {int(z) for z in Zs[ok][m]}; n_carte += int(m.sum())
        if c['mode'] == 'isotopes':
            isos |= {f'{int(a)}-{int(z)}' for z, a in zip(Zs[ok][m], As[ok][m])}
    nom = f"simu_{famille}_{graine}"
    if gains is None or H.sum() == 0:                              # carte vide : comptée comme telle dans le bilan
        os.makedirs(VERITE, exist_ok=True); c.update(nom=nom, vide=True)
        json.dump(c, open(os.path.join(VERITE, nom + '.json'), 'w'), indent=1, ensure_ascii=False)
        return nom, c
    h = H; gx, gy = gains
    ix, iy = np.nonzero(h); cx = 0.5 * (ex[1:] + ex[:-1]); cy = 0.5 * (ey[1:] + ey[:-1])
    w = h[ix, iy]
    if c['palette']:                                               # comme une figure : 20 rangs logarithmiques
        w = np.ceil(20 * np.log(w) / np.log(max(w.max(), 2)) + 1e-9).clip(1, 20)
    os.makedirs(SORTIE, exist_ok=True); os.makedirs(VERITE, exist_ok=True)
    np.savetxt(os.path.join(SORTIE, nom + '.csv'), np.c_[cx[ix], cy[iy], w], delimiter=',', header='x,y,n', comments='', fmt='%.6g')
    presents = sorted(Zvus)
    c.update(nom=nom, vide=False, gains=dict(g_E=float(gx), g_Delta=float(gy)), lignes_Z=presents, Z0_vrai=presents[0] if presents else None,
             isotopes=sorted(isos) if c['mode'] == 'isotopes' else None, evenements_dans_la_carte=n_carte)
    # vérité par case : noyau majoritaire et sa part des coups de la case
    pile = np.stack([HV[e] for e in etiq]); tot = pile.sum(0); kmax = pile.argmax(0)
    vz = np.array([e[0] for e in etiq]); va = np.array([e[1] for e in etiq])
    pur = np.where(tot > 0, pile.max(0) / np.maximum(tot, 1), 0)
    np.savetxt(os.path.join(VERITE, nom + '_cases.csv'), np.c_[cx[ix], cy[iy], vz[kmax[ix, iy]], va[kmax[ix, iy]], pur[ix, iy]],
               delimiter=',', header='x,y,Z,A,purete', comments='', fmt='%.6g')
    c['punch_through_par_Z'] = {str(z): (round(v[1] / v[0], 4) if v[0] else None) for z, v in perce.items()} if c['type'] == 'SiSi' else None
    json.dump(c, open(os.path.join(VERITE, nom + '.json'), 'w'), indent=1, ensure_ascii=False)
    # ce qu'une expérience connaît, seul fichier que lit le lanceur de la chaîne
    annonce = dict(nom=nom, type=c['type'], mode=c['mode'], d1=c['d1_annonce'], d2=c['d2_annonce'],
                   faisceau=c['Zp'], Zmax_iso=c['Zmax_iso'],          # le faisceau est toujours connu de l'expérience
                   comptages=not c['palette'])
    json.dump(annonce, open(os.path.join(SORTIE, nom + '.annonce.json'), 'w'), indent=1, ensure_ascii=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(cx[ix], cy[iy], c=w, s=1, marker='s', norm=LogNorm(), cmap='viridis', lw=0); ax.set_xlim(0, 4096); ax.set_ylim(0, 4096)
    fig.savefig(os.path.join(SORTIE, nom + '.png'), dpi=50); plt.close(fig)
    return nom, c


if __name__ == '__main__':
    fam = sys.argv[1]
    for g in sys.argv[2:]:
        nom, c = genere(fam, int(g))
        print(nom, 'VIDE' if c.get('vide') else f"{c['type']} {c['mode']} d1 {c['d1']:.0f} Z {c['Z0_vrai']}→{max(c['lignes_Z'])} {c['evenements_dans_la_carte']} évts {'palette' if c['palette'] else ''}")
