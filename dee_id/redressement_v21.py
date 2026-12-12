"""dee_id.redressement_v21 — correction v21 de la coordonnée de comptage des cartes Si–CsI (adoptée le 13/12/2026).

Copie à l'identique de scripts/v19/v21.py du projet, gelé dans l'archive v21_2026-12-13.tar.gz (SHA-256 c65171c3…, fichier
cff06d5c…) avant l'essai pré-spécifié PREENREGISTREMENT_v21_2026-12-13.md : K1–K6 réussis sur deux séries neuves (F6-E3 :
cartes Si–CsI cassées ramenées sous 0,3 espacement 28/44, médiane 0,82 → 0,16 ; S5 : aucun nom sûr faux de plus).
Hors du moteur gelé : elle corrige, après coup, la coordonnée rendue par redressement.redresse_complet.

En-tête d'origine :
"""
# Version candidate v21 (étape 249, mise au point sur la moitié D) : correction de la coordonnée gelée par suivi des lignes
# DANS la coordonnée gelée, transport de la dérive, garde et auto-contrôle sans vérité.
# 
# Interface (celle de la v20) : coordonnee(type_carte, x, y, w_brut, u, th, mus, xfin, repli) -> (u, état) ; état['etat']
# vaut 'v19' quand la correction s'applique ; sinon la coordonnée gelée (repli()) est rendue telle quelle.
# 
# Différence de principe avec v19/v20 : on ne suit plus les lignes en (ln x, ln y) pour réinterpoler une coordonnée neuve à
# partir de la fonction paramétrique (ce qui jetait les corrections de redresse_complet et déraillait sur les faux pics de
# la partie raide) ; on mesure directement la DÉRIVE de la coordonnée gelée ug le long de chaque ligne, et l'on corrige ug
# par une application monotone colonne par colonne. Là où la dérive est nulle, ug est rendu à l'identique.
# 
# Méthode (règles mécaniques, aucun réglage propre à une carte, aucune vérité) :
#  1. Lignes = lignes de la chaîne (mus, xfin), triées. Référence de la ligne k : médiane pondérée (coups bruts) de ug sur
#     les cases 0,5 < x/x_fin,k < 0,9 à moins de 0,4 espacement de mus_k (au moins 3 n_ms coups, sinon ligne ignorée).
#  2. Tranches de ln x : colonnes (valeurs de x) regroupées de droite à gauche jusqu'à une largeur da_min = 0,08 (une colonne
#     seule si elle est plus large, au début des lignes).
#  3. Suivi conjoint, de la partie plate (0,5 x_fin,k, où δ = 0) vers la gauche, tranche par tranche. Pour chaque ligne :
#     - prédiction : dernière position acceptée + pente (droite sur les n_pente = 5 dernières positions acceptées, bornée à
#       pente_max = 3 espacements par unité de ln x) ;
#     - décalage de moyenne : médiane pondérée des cases à moins de hw = 0,45 espacement, itérée 4 fois ;
#     - acceptation : au moins n_ms = 3 coups dans la fenêtre ; poids du cœur (±hw/2) ≥ contraste = 1,2 × poids des
#       flancs (de hw à 1,5 hw) ; déplacement depuis la prédiction < hw ;
#     - ordre : deux voisines acceptées doivent rester séparées d'au moins ordre_ms = 0,6 × l'écart de leurs références,
#       sinon les deux sont refusées dans cette tranche (une fausse crête ne peut pas emmener une ligne chez sa voisine) ;
#     - arrêt d'une ligne après rate_max = 5 tranches ratées de suite.
#     δ_k(a) = position − référence, lissé (régression locale tricube, h = 0,15 en ln x) sur le domaine réellement suivi.
#  4. Hors du domaine suivi (à gauche du dernier point accepté), δ_k est TRANSPORTÉ : son incrément d'une tranche à la
#     suivante est celui des lignes encore suivies, interpolé linéairement en référence (d'un seul côté : celui de la plus
#     proche, ramené à son espacement) ; sans aucune ligne suivie, δ_k est tenu constant. À droite de 0,5 x_fin, δ_k = 0.
#  5. Application : dans chaque colonne, u = H(ug), H interpolation monotone de Fritsch–Carlson par les nœuds
#     (ref_k + δ_k, ref_k) (nœuds rendus strictement croissants, écart ≥ 0,2 × écart des références) ; hors des lignes
#     extrêmes, décalage de la ligne extrême raccordé linéairement à ug sur max(2 espacements, 2|δ|). Aucune ligne ne peut en
#     croiser une autre ; partout où δ = 0, u = ug.
#  6. Garde (sur les lignes suivies elles-mêmes) : bas_est = médiane sur les lignes de la rms de δ_k/espacement au début des
#     lignes (x < 0,1 x_fin,k), c.-à-d. la correction prédite là où se mesure la cassure. Si bas_est < seuil_garde = 0,05
#     espacement, rien à corriger : ug est rendu (état 'garde').
#  7. Auto-contrôle (validation croisée, lignes laissées de côté) : sur chaque point suivi au début des lignes
#     (x < 0,3 x_fin,k), δ_k mesurée est comparée à δ prédite par interpolation entre ses voisines suivies dans la même
#     tranche (sans elle) ; erreur rms cv, en espacements, comparée à la dérive rms du gelé sur les mêmes points (derive_cv).
#     Si au moins cv_min_pts = 10 points et cv > max(cv_abs = 0,2 ; cv_max = 1,1 × derive_cv), le champ de dérive n'est pas
#     cohérent d'une ligne à l'autre (suivi douteux) : ug est rendu (état 'controle').
#  8. Repli : exception, moins de 2 lignes suivies, ou plus de 1 % des cases hors de [q0,5 − étendue, q99,5 + étendue] de ug.
#  9. Si–Si : coordonnée gelée (comme la v20 ; non étudié ici).
# 
# Mise au point : moitié D seulement (F6 90000/90003/90009 et 96000–96149, C3F2 T 62000–62299), banc dev_v21_banc.py ;
# variantes et notes dans resultats/v19/v21_dev/RAPPORT.md ; validation unique sur la moitié V.
import numpy as np

P = dict(
    da_min=0.08, hw=0.45, n_ms=3, contraste=1.2, ordre_ms=0.6, rate_max=5, h_ms=0.15,
    pente=True, n_pente=5, pente_max=3.0,
    seuil_garde=0.05, x_bas=0.1,
    cv_max=1.1, cv_abs=0.2, cv_min_pts=10, cv_x=0.3,
    hors_max=0.01,
)


def lisse(t, grille, h0=0.12, nvois=8):
    """Régression locale linéaire (tricube), fenêtre max(h0, distance au nvois-ième voisin) (copie de ls.lisse)."""
    A, Bv = t[:, 0], t[:, 1]
    out = np.full(len(grille), np.nan)
    for i, a in enumerate(grille):
        dd = np.abs(A - a)
        h = max(h0, np.sort(dd)[min(nvois, len(dd) - 1)] * 1.01)
        wgt = np.clip(1 - (dd / h) ** 3, 0, None) ** 3
        if (wgt > 0).sum() < 3:
            continue
        W = np.sqrt(wgt); X = np.c_[np.ones_like(A), A - a]
        out[i] = np.linalg.lstsq(X * W[:, None], Bv * W, rcond=None)[0][0]
    return out


def hermite_monotone(v, noeuds, valeurs):
    """Interpolation monotone de Fritsch–Carlson, point par point (copie de ls.hermite_monotone)."""
    N, K = noeuds.shape
    h = np.diff(noeuds, axis=1); dl = np.diff(valeurs)[None, :] / h
    m = np.empty((N, K)); m[:, 0] = dl[:, 0]; m[:, -1] = dl[:, -1]
    if K > 2:
        m[:, 1:-1] = np.where(dl[:, :-1] * dl[:, 1:] > 0, 2 / (1 / dl[:, :-1] + 1 / dl[:, 1:]), 0)
    j = np.clip(np.sum(noeuds <= v[:, None], axis=1) - 1, 0, K - 2); r = np.arange(N)
    x0, x1 = noeuds[r, j], noeuds[r, j + 1]; y0, y1 = valeurs[j], valeurs[j + 1]; m0, m1 = m[r, j], m[r, j + 1]
    hh = x1 - x0; t = (v - x0) / hh
    u = (2 * t ** 3 - 3 * t ** 2 + 1) * y0 + (t ** 3 - 2 * t ** 2 + t) * hh * m0 + (-2 * t ** 3 + 3 * t ** 2) * y1 + (t ** 3 - t ** 2) * hh * m1
    bas = v < noeuds[:, 0]; haut = v > noeuds[:, -1]
    u[bas] = valeurs[0] + dl[bas, 0] * (v[bas] - noeuds[bas, 0]); u[haut] = valeurs[-1] + dl[haut, -1] * (v[haut] - noeuds[haut, -1])
    return u


def _wmed(v, ww):
    s = np.argsort(v); cs = np.cumsum(ww[s]); return v[s][np.searchsorted(cs, 0.5 * cs[-1])]


def construit(x, ug, w, mus, xfin, p):
    """Étapes 1 à 4 : références, tranches, suivi, dérive lissée et transportée. Rend le champ par colonne."""
    o = np.argsort(mus); ms = np.asarray(mus, float)[o]; xf = np.asarray(xfin, float)[o]
    spm = np.abs(np.gradient(ms)) if len(ms) > 1 else np.array([1.0])
    ox = 0.0 if x.min() > 0 else -x.min() + 1.0
    xc, icol = np.unique(x, return_inverse=True); ac = np.log(xc + ox)
    K = len(ms); ref = np.full(K, np.nan)
    for k in range(K):
        s = (x > 0.5 * xf[k]) & (x < 0.9 * xf[k]) & (np.abs(ug - ms[k]) < 0.4 * spm[k])
        if w[s].sum() >= 3 * p['n_ms']:
            ref[k] = _wmed(ug[s], w[s])
    tr, cur = [], []                                    # tranches, de droite à gauche
    for i in range(len(ac) - 1, -1, -1):
        cur.append(i)
        if ac[cur[0]] - ac[i] >= p['da_min'] or i == 0:
            tr.append(cur); cur = []
    if cur:
        tr.append(cur)
    cen = np.array([ac[c].mean() for c in tr]); col_tr = np.empty(len(ac), int)
    for j, c in enumerate(tr):
        col_tr[c] = j
    ct = col_tr[icol]; order = np.argsort(ct, kind='stable'); bornes = np.searchsorted(ct[order], np.arange(len(tr) + 1))
    D = np.full((K, len(tr)), np.nan); act = np.isfinite(ref); pos = ref.copy(); rate = np.zeros(K, int); hist = [[] for _ in range(K)]
    a0 = np.log(0.5 * xf + ox)
    for j in range(len(tr)):
        cells = order[bornes[j]:bornes[j + 1]]
        if not len(cells):
            continue
        uj, wj = ug[cells], w[cells]; new = np.full(K, np.nan)
        for k in np.where(act)[0]:
            if cen[j] > a0[k]:
                D[k, j] = 0.0; continue
            hw = p['hw'] * spm[k]; hj = hist[k][-p['n_pente']:]
            c = pos[k]
            if p['pente'] and len(hj) >= 3 and np.ptp(cen[hj]) > 0:
                pe = np.clip(np.polyfit(cen[hj], ref[k] + D[k, hj], 1)[0], -p['pente_max'] * spm[k], p['pente_max'] * spm[k])
                c = pos[k] + pe * (cen[j] - cen[hj[-1]])
            c0 = c; okk = False
            for _ in range(4):
                s = np.abs(uj - c) < hw
                if wj[s].sum() < p['n_ms']:
                    okk = False; break
                c = _wmed(uj[s], wj[s]); okk = True
            if okk:
                dd = np.abs(uj - c)
                coeur = wj[dd < 0.5 * hw].sum(); flancs = wj[(dd >= hw) & (dd < 1.5 * hw)].sum()
                okk = wj[dd < hw].sum() >= p['n_ms'] and coeur >= p['contraste'] * flancs and abs(c - c0) < hw
            if okk:
                new[k] = c
        acc = np.where(np.isfinite(new))[0]
        for i1, i2 in zip(acc[:-1], acc[1:]):
            if new[i2] - new[i1] < p['ordre_ms'] * (ref[i2] - ref[i1]):
                new[i1] = new[i2] = np.nan
        for k in np.where(act)[0]:
            if cen[j] > a0[k]:
                continue
            if np.isfinite(new[k]):
                pos[k] = new[k]; D[k, j] = new[k] - ref[k]; rate[k] = 0; hist[k].append(j)
            else:
                rate[k] += 1
                if rate[k] >= p['rate_max']:
                    act[k] = False
    keep = np.where(np.isfinite(ref) & (np.isfinite(D).sum(1) >= 3))[0]
    if len(keep) < 2:
        raise ValueError('moins de 2 lignes suivies')
    ref, D, xf, sp = ref[keep], D[keep], xf[keep], spm[keep]
    k2 = np.where(np.r_[True, np.diff(ref) > 0])[0]; ref, D, xf, sp = ref[k2], D[k2], xf[k2], sp[k2]
    if len(ref) < 2:
        raise ValueError('moins de 2 lignes suivies ordonnées')
    Dl = np.empty_like(D); alo = np.empty(len(ref))
    for k in range(len(ref)):
        f = np.isfinite(D[k]); sm = lisse(np.c_[cen[f], D[k, f]], cen, h0=p['h_ms'], nvois=4)
        alo[k] = cen[f].min()
        sm[cen < alo[k]] = np.nan; sm[~np.isfinite(sm) & (cen >= alo[k])] = 0.0
        Dl[k] = sm
    # transport de la dérive à gauche du domaine suivi
    F = Dl.copy(); mes = cen[None, :] >= alo[:, None]
    for j in range(1, len(cen)):
        m = mes[:, j] & mes[:, j - 1]; inc = Dl[m, j] - Dl[m, j - 1]; rm = ref[m]
        for k in np.where(~mes[:, j])[0]:
            if not m.any():
                d_ = 0.0
            else:
                lo, hi = rm < ref[k], rm > ref[k]
                if lo.any() and hi.any():
                    i1 = np.where(lo)[0][-1]; i2 = np.where(hi)[0][0]
                    d_ = inc[i1] + (inc[i2] - inc[i1]) * (ref[k] - rm[i1]) / (rm[i2] - rm[i1])
                else:
                    i = np.argmin(np.abs(rm - ref[k])); d_ = inc[i] * sp[k] / sp[m][i]
            F[k, j] = F[k, j - 1] + d_
    return dict(ref=ref, sp=sp, xf=xf, ox=ox, cen=cen, Dt=D, Dl=F, Dcol=F[:, col_tr].T, icol=icol)


def evalue(C, p):
    """Étapes 6 et 7 : correction prédite au début des lignes (garde) et validation croisée entre lignes."""
    cen, Dl, Dt, ref, sp, xf, ox = C['cen'], C['Dl'], C['Dt'], C['ref'], C['sp'], C['xf'], C['ox']
    K = len(ref); bas, cov = [], []
    for k in range(K):
        z = cen < np.log(p['x_bas'] * xf[k] + ox)
        if z.sum():
            bas.append(np.sqrt(np.mean((Dl[k, z] / sp[k]) ** 2))); cov.append(np.isfinite(Dt[k, z]).mean())
    e_cv, e_g = [], []
    for k in range(K):
        for j in np.where(np.isfinite(Dt[k]) & (cen < np.log(p['cv_x'] * xf[k] + ox)))[0]:
            r = np.r_[ref[:k], ref[k + 1:]]; dv = np.r_[Dt[:k, j], Dt[k + 1:, j]]; f = np.isfinite(dv)
            if not f.any():
                continue
            r, dv = r[f], dv[f]; lo, hi = r < ref[k], r > ref[k]
            if lo.any() and hi.any():
                i1 = np.where(lo)[0][-1]; i2 = np.where(hi)[0][0]
                pr = dv[i1] + (dv[i2] - dv[i1]) * (ref[k] - r[i1]) / (r[i2] - r[i1])
            else:
                pr = dv[np.argmin(np.abs(r - ref[k]))]
            e_cv.append((Dt[k, j] - pr) / sp[k]); e_g.append(Dt[k, j] / sp[k])
    rms = lambda e: float(np.sqrt(np.mean(np.square(e)))) if e else np.nan
    return dict(bas_est=float(np.median(bas)) if bas else np.nan, couverture=float(np.median(cov)) if cov else np.nan,
                cv=rms(e_cv), derive_cv=rms(e_g), n_cv=len(e_cv))


def applique(C, ug):
    """Étape 5 : interpolation monotone colonne par colonne, nœuds (ref + δ) → ref."""
    ref, sp = C['ref'], C['sp']
    v = ref[None, :] + C['Dcol']; gmin = 0.2 * np.diff(ref)
    for k in range(1, v.shape[1]):
        v[:, k] = np.maximum(v[:, k], v[:, k - 1] + gmin[k - 1])
    vc = v[C['icol']]; dc = vc - ref[None, :]
    u = hermite_monotone(ug, vc, ref)
    for kk, m in ((0, ug < vc[:, 0]), (-1, ug > vc[:, -1])):
        dd = dc[m, kk]; dist = np.abs(ug[m] - vc[m, kk]); Lr = np.maximum(2 * sp[kk], 2 * np.abs(dd))
        u[m] = ug[m] - dd * np.clip(1 - dist / Lr, 0, 1)
    return u


def coordonnee(type_carte, x, y, w, u, th, mus, xfin, repli, p=None, info=None):
    """Coordonnée de comptage v21. y, u et th ne servent pas (suivi dans la coordonnée gelée rendue par repli())."""
    p = dict(P, **(p or {}))
    if type_carte != 'SiCsI':
        return repli(), dict(etat='Si–Si')
    ug = np.asarray(repli(), float)
    try:
        x = np.asarray(x, float); w = np.asarray(w, float)
        C = construit(x, ug, w, mus, xfin, p); E = evalue(C, p)
        et = dict(lignes=int(len(C['ref'])), **E)
        if info is not None:
            info['ms'] = dict(cen=C['cen'], D=C['Dt'], Dl=C['Dl'], ref=C['ref'])
        if not (np.isfinite(E['bas_est']) and E['bas_est'] >= p['seuil_garde']):
            return ug, dict(etat='garde', **et)
        if E['n_cv'] >= p['cv_min_pts'] and not (E['cv'] <= max(p['cv_abs'], p['cv_max'] * E['derive_cv'])):
            return ug, dict(etat='controle', **et)
        uu = applique(C, ug)
        lo, hi = np.percentile(ug, [0.5, 99.5]); et_ = hi - lo
        hors = ~np.isfinite(uu) | (uu < lo - et_) | (uu > hi + et_)
        if hors.mean() > p['hors_max']:
            return ug, dict(etat='repli', raison=f'{hors.mean():.1%} des cases hors échelle', **et)
        return uu, dict(etat='v19', **et)
    except Exception as e:
        return ug, dict(etat='repli', raison=f'{e.__class__.__name__} : {str(e)[:120]}')
