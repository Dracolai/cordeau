"""Les 11 étapes de l'analyse de data.csv, appliquées à une carte de référence numérisée.

  1  données brutes                       7  décomposition gaussienne par famille
  2  crêtes et segments                   8  identification (Z, A) et calibration
  3  quelle famille de fonctions ?        9  identification et énergie de chaque case
  4  fonction affinée                    10  comparaison avec la littérature
  5  données redressées                  11  autres particules et structures
  6  affinage final équilibré

Usage : python onze_etapes.py <carte>     (cartes : voir CARTES)
Sorties : figures/references/<carte>/etapeNN_*.png, resultats/references/<carte>/JOURNAL.md et identification_par_case.csv."""
import os
import sys
import json
import warnings
from itertools import combinations
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from scipy.optimize import least_squares, minimize, brentq
from outils_cartes import charge, cretes, suivi, plancher, robuste, lignes, identifie_Z, A_EAL, RACINE, courbe_c
from fonction import courbe, redresse, NOMS
from physique import energie, perte, parcours, existe, ELEMENTS
from bas_energie_outils import rapport_modele_direct, cretes_deux_sens, ecarts_bas, ajuste_lignes, correction_stricte, correction_par_lignes
from nommage_sicsi import nomme as nomme_sicsi, garde_origine, SIG_DELTA
warnings.filterwarnings('ignore')
VERSION = ('v7a (28 octobre 2026) : v4 + ancre faisceau non décisive (indice seulement)')
T_POST = 2.0          # v3 : température de la postérieure sur Z0 ; étalonnée sur le banc (étape 32) : 36 essais sans ancre sur 38 couverts à 95 %
SIG0_POST = 0.005     # v3 : plancher de l'écart rms des ordonnées (0,5 %)
DCHI2_ISO = 6.0       # v3 : noms isotopiques ambigus si la 2e solution est à moins de Δχ² = 6 (rapport de vraisemblance 20)
DISP_PT = 0.03        # v3 : dispersion maximale (en ln) des fins de lignes autour des énergies de punch-through des tables

CARTES = {
    'carboni2012_sisi': dict(
        fichier='carboni2012_fig2.csv', type='SiSi', mode='Z', decalages=False, DX=4.13, DY=8.41, ymin=150, umax=4200, pas_u=2.0, larg=1, prom=5,
        d1=308.0, d2=306.0, gains_axes=(1.0, 1.0), Zmin=3, Zmax=60,
        faisceau=54, titre='Carboni et al., NIM A 664 (2012), Fig. 2 — Si–Si FAZIA (télescope D), ¹²⁹Xe 35 MeV/u',
        xlab='E Si2 (MeV)', ylab='ΔE Si1 (MeV)', image='references/extraits/carboni_p4-000.jpg',
        litterature=[('épaisseur Si1 (µm)', '308 ± 1 (Tableau 2)', 'd1'), ('épaisseur Si2 (µm)', '306 ± 1 (Tableau 2)', 'd2_auto'),
                     ('échelle de l\'axe ΔE', 'MeV', 'gain_identification'), ('Z le plus lourd identifié', '≈ 58 (texte, Fig. 2)', 'Zmax_ident'),
                     ('rapport d₂/d₁ (test sans gain)', '0,994', 'rapport_d2d1')]),
    'carboni2012_sicsi': dict(
        fichier='carboni2012_fig5.csv', type='SiCsI', mode='Z', decalages=False, DX=6.26, DY=5.67, xmax=4500, ymin=60, umax=3200, pas_u=1.5, larg=1, prom=4,
        d_si=614.0, Zmin=2, Zmax=45,
        faisceau=54, titre='Carboni et al., NIM A 664 (2012), Fig. 5 — Si(308+306 µm)–CsI(Tl), ¹²⁹Xe 35 MeV/u',
        xlab='lumière CsI (u.a.)', ylab='ΔE Si1+Si2 (MeV)', image='references/extraits/carboni_p7-000.jpg',
        litterature=[('épaisseur Si1+Si2 (µm)', '614 (308 + 306)', 'd_si'), ('échelle de l\'axe ΔE', 'MeV', 'gain_identification'),
                     ('Z identifiés', 'jusqu\'à Z ≈ 26 avec isotopes (texte)', 'Zmax_ident'), ('lumière CsI', 'unités arbitraires', 'horn')]),
    'gruyer2016_fig4a': dict(
        fichier='gruyer2016_fig4a.csv', type='SiSi', mode='Z', DX=15.33, DY=16.65, ymin=150, umax=7500, pas_u=4.0, larg=3, prom=0.8,
        d1=300.0, d2=500.0, gains_axes=None, Zmin=2, Zmax=45,
        faisceau=36, titre='Gruyer et al., arXiv:1607.08529, Fig. 4(a) — Si–Si FAZIA, Kr+Sn 35 MeV/u (LNS)',
        xlab='E Si2 (u.a.)', ylab='ΔE Si1 (u.a.)', image='references/Gruyer2016_fig4a_SiSi_FAZIA_KrSn35.png',
        litterature=[('épaisseurs (µm)', '300 / 500 (FAZIA standard, à confirmer pour ce run)', 'd2_auto'),
                     ('Z identifiés (PID, Fig. 4b)', 'jusqu\'à Z ≈ 34', 'Zmax_ident'), ('unités', 'arbitraires', 'gains_nominaux')]),
    'euclides_agata': dict(
        fichier='euclides_agata.csv', type='SiSi', mode='isotopes', DX=6.67, DY=5.43, ymin=40, umax=2300, pas_u=2.0, larg=2, prom=1.0,
        d1=150.0, d2=1000.0, gains_axes=None, candidats=[(1, 1), (1, 2), (1, 3), (2, 3), (2, 4), (2, 6), (3, 6), (3, 7)],
        titre='EUCLIDES (transparent AGATA Week 24, LNL) — Si ~150 µm / Si ~1 mm',
        xlab='E Si2 (u.a.)', ylab='ΔE Si1 (u.a.)', image='references/extraits/euclides_agata.png',
        litterature=[('épaisseur ΔE (µm)', '~150 (transparent)', 'd1'), ('épaisseur E (µm)', '~1 000 (transparent)', 'd2_auto'),
                     ('particules', 'légères (p, d, t, He…)', 'isotopes'), ('unités', 'arbitraires', 'gains_nominaux')]),
    'indra_sicsi': dict(
        fichier='indra_sicsi.csv', type='SiCsI', mode='Z', DX=14.29, DY=3.41, ymin=60, umax=3000, pas_u=1.5, larg=3, prom=0.8,
        d_si=300.0, Zmin=2, Zmax=50,
        titre='INDRA Si–CsI (thèse A. Valente, Fig. 1.3.4 bas, d\'après sa réf. [57])',
        xlab='lumière CsI (u.a.)', ylab='ΔE Si (u.a.)', image='references/extraits/indra-002.png',
        litterature=[('épaisseur Si (µm)', '300 (INDRA, couronnes avant ; à confirmer pour cette carte)', 'd_si'),
                     ('contenu', 'p, d, t, α… et fragments plus lourds (légende)', 'Zmax_ident'),
                     ('échelle de l\'axe ΔE', 'unités arbitraires', 'gain_identification'), ('lumière CsI', 'unités arbitraires', 'horn')]),
    # --- nouvelles cartes (dossier data/) ---
    'fazia_sisi_these_alex': dict(
        fichier='fazia_sisi_these_alex.csv', type='SiSi', mode='Z', DX=4.918, DY=5.464, ymin=30, umax=3000, pas_u=2.0, larg=2, prom=1.0,
        d1=300.0, d2=500.0, gains_axes=None, Zmin=2, Zmax=45,
        titre='FAZIA Si–Si (thèse A. Rebillard-Soulié, Fig. 2.21 a, d\'après sa réf. [96]) — réaction non précisée',
        xlab='E Si2 (u.a.)', ylab='ΔE Si1 (u.a.)', image='references/extraits/nouvelles/alex_p23-000.png',
        litterature=[('épaisseurs (µm)', '300 / 500 (FAZIA nominal)', 'd2_auto'), ('unités', 'arbitraires', 'gains_nominaux')]),
    'fazia_sicsi_these_alex': dict(
        fichier='fazia_sicsi_these_alex.csv', type='SiCsI', mode='Z', DX=4.918, DY=10.93, ymin=60, umax=6000, pas_u=3.0, larg=2, prom=1.0,
        d_si=500.0, Zmin=2, Zmax=45,
        titre='FAZIA Si–CsI (thèse A. Rebillard-Soulié, Fig. 2.21 b, d\'après sa réf. [96]) — ΔE supposé = Si2 (500 µm)',
        xlab='lumière CsI (u.a.)', ylab='ΔE Si (u.a.)', image='references/extraits/nouvelles/alex_p23-002.png',
        litterature=[('épaisseur Si (µm)', '500 (Si2 FAZIA, hypothèse)', 'd_si'), ('lumière CsI', 'unités arbitraires', 'horn')]),
    'indra_chiosi_tazn': dict(
        fichier='indra_chiosi_tazn.csv', type='SiSi', mode='Z', DX=2.950, DY=2.457, ymin=10, umax=1600, pas_u=1.0, larg=2, prom=1.0,
        d1=8.0, d2=300.0, gains_axes=None, Zmin=2, Zmax=45,
        maths_seulement='Le ΔE est une chambre d\'ionisation (5 cm de C₃F₈) : les tables de parcours du silicium ne s\'y appliquent pas '
                        '(en « équivalent silicium », l\'identification s\'écarte de 20 % rms). Il faut des tables pour le gaz : prochaine étape.',
        titre='INDRA ChIo–Si, ¹⁸¹Ta + ⁶⁶Zn à 39 MeV/u (thèse A. Rebillard-Soulié, Fig. 2.5 a) — ChIo en équivalent silicium',
        xlab='E Si (u.a.)', ylab='ΔE ChIo (u.a.)', image='references/extraits/nouvelles/alex_p9-000.png',
        litterature=[('ChIo (µm d\'équivalent Si)', '~5 à 10 (5 cm de C₃F₈ à 30–50 mbar, hypothèse)', 'd1'),
                     ('épaisseur Si (µm)', '300 (INDRA)', 'd2_auto'), ('unités', 'arbitraires', 'gains_nominaux')]),
    'indra_sicsi_tazn': dict(
        fichier='indra_sicsi_tazn.csv', type='SiCsI', mode='Z', DX=20.62, DY=4.914, ymin=30, umax=3000, pas_u=1.5, larg=2, prom=1.0,
        d_si=300.0, Zmin=2, Zmax=55,
        titre='INDRA Si–CsI, ¹⁸¹Ta + ⁶⁶Zn à 39 MeV/u (thèse A. Rebillard-Soulié, Fig. 2.5 b)',
        xlab='lumière CsI (u.a.)', ylab='ΔE Si (u.a.)', image='references/extraits/nouvelles/alex_p9-002.png',
        litterature=[('épaisseur Si (µm)', '300 (INDRA)', 'd_si'), ('lumière CsI', 'unités arbitraires', 'horn')]),
    'indra_sicsi_krsn': dict(
        fichier='indra_sicsi_krsn.csv', type='SiCsI', mode='Z', DX=71.17, DY=33.25, ymin=300, umax=22000, pas_u=12.0, larg=2, prom=1.0,
        d_si=300.0, Zmin=2, Zmax=55,
        maths_seulement='Résolution de la figure trop faible (un pixel vaut 71 × 33 canaux) : 8 lignes seulement et identification '
                        'incohérente (écart de 30 % rms aux tables). Les Z ne peuvent pas être numérotés de façon sûre.',
        faisceau=36, titre='INDRA Si–CsI, module 2 couronne 6, ⁸⁴Kr + ¹²⁴Sn (E818 ; thèse A. Rebillard-Soulié, Fig. 2.23 a)',
        xlab='E CsI (canaux)', ylab='ΔE Si (canaux)', image='references/extraits/nouvelles/alex_p25-000.png',
        litterature=[('épaisseur Si (µm)', '300 (INDRA)', 'd_si'), ('lumière CsI', 'canaux', 'horn')]),
    'indra_sicsi_krsn_zoom': dict(
        fichier='indra_sicsi_krsn_zoom.csv', type='SiCsI', mode='Z', DX=20.12, DY=6.757, ymin=40, umax=5000, pas_u=2.5, larg=2, prom=1.0,
        d_si=300.0, Zmin=2, Zmax=30,
        maths_seulement='Le zoom coupe les lignes lourdes en haut du cadre et le bas est saturé (H, He) : seules 5 lignes ressortent '
                        'de la projection, trop peu pour numéroter les Z.',
        faisceau=36, titre='INDRA Si–CsI, module 2 couronne 6, ⁸⁴Kr + ¹²⁴Sn, zoom sur le bas (thèse A. Rebillard-Soulié, Fig. 2.23 b)',
        xlab='E CsI (canaux)', ylab='ΔE Si (canaux)', image='references/extraits/nouvelles/alex_p25-001.png',
        litterature=[('épaisseur Si (µm)', '300 (INDRA)', 'd_si'), ('lumière CsI', 'canaux', 'horn')]),
    'fazia_sicsi_these_alex_si12': dict(
        fichier='fazia_sicsi_these_alex.csv', type='SiCsI', mode='Z', DX=4.918, DY=10.93, ymin=60, umax=6000, pas_u=3.0, larg=2, prom=1.0,
        d_si=800.0, Zmin=2, Zmax=45,
        titre='FAZIA Si–CsI (thèse A. Rebillard-Soulié, Fig. 2.21 b) — variante : ΔE = Si1 + Si2 (800 µm)',
        xlab='lumière CsI (u.a.)', ylab='ΔE Si (u.a.)', image='references/extraits/nouvelles/alex_p23-002.png',
        litterature=[('épaisseur Si (µm)', '800 (Si1 + Si2, hypothèse)', 'd_si'), ('lumière CsI', 'unités arbitraires', 'horn')]),
    # --- cartes lues directement dans le vectoriel des PDF (numerise_vectoriel.py) : les lignes tracées n'y sont pas ---
    'spider_fig2_indra_sicsi': dict(
        fichier='spider_fig2_indra_sicsi.csv', type='SiCsI', mode='Z', DX=21.0, DY=4.012, ymin=30, umax=6000, pas_u=1.5, larg=2, prom=1.0,
        d_si=300.0, Zmin=2, Zmax=55,
        titre='INDRA Si–CsI, θ ≈ 17°, Ta + Zn à 39 MeV/u (Gruyer et al. 2017, Fig. 2 ; lue dans le vectoriel, sans la grille)',
        xlab='lumière CsI (canaux)', ylab='ΔE Si (canaux)', image='references/extraits/nouvelles/gruyer17_hd-08.png',
        litterature=[('épaisseur Si (µm)', '300 (INDRA)', 'd_si'), ('lumière CsI', 'canaux', 'horn')]),
    'spider_fig3_indra_chiosi': dict(
        fichier='spider_fig3_indra_chiosi.csv', type='SiSi', mode='Z', DX=2.008, DY=2.007, ymin=10, umax=1600, pas_u=1.0, larg=2, prom=1.0,
        d1=8.0, d2=300.0, gains_axes=None, Zmin=2, Zmax=45,
        maths_seulement='ΔE gazeux (chambre d\'ionisation C₃F₈) : il faut des tables pour le gaz avant d\'identifier.',
        titre='INDRA ChIo–Si, θ ≈ 17°, Ta + Zn à 39 MeV/u (Gruyer et al. 2017, Fig. 3 ; lue dans le vectoriel)',
        xlab='E Si (canaux)', ylab='ΔE ChIo (canaux)', image='references/extraits/nouvelles/gruyer17_hd-09.png', litterature=[]),
    # ymin : seuil des crêtes qui servent à ajuster la fonction ; umin : seuil de recherche des lignes (identification),
    # plus bas pour que la carte soit identifiée dès He sans que la région dense de l'origine ne tire la fonction
    'spider_fig4_fazia_sisi_krsn': dict(
        fichier='spider_fig4_fazia_sisi_krsn.csv', type='SiSi', mode='Z', DX=9.968, DY=7.455, ymin=150, umin=30, umax=8000, pas_u=3.0, larg=2, prom=1.0,
        d1=300.0, d2=500.0, gains_axes=None, Zmin=2, Zmax=45,
        faisceau=36, titre='FAZIA Si–Si, θ ≈ 7°, Kr + Sn à 35 MeV/u, LNS (Gruyer et al. 2017, Fig. 4 ; lue dans le vectoriel, sans la grille)',
        xlab='E Si2 (canaux)', ylab='ΔE Si1 (canaux)', image='references/extraits/nouvelles/gruyer17_hd-10.png',
        litterature=[('épaisseurs (µm)', '300 / 500 (FAZIA nominal)', 'd2_auto'), ('unités', 'canaux', 'gains_nominaux')]),
    'spider_fig8_fazia_sisi_arsn': dict(
        fichier='spider_fig8_fazia_sisi_arsn.csv', type='SiSi', mode='Z', DX=3.578, DY=3.030, ymin=30, umax=3500, pas_u=1.0, larg=2, prom=1.0,
        lissage_u=10,
        d1=300.0, d2=500.0, gains_axes=None, Zmin=2, Zmax=30,
        faisceau=18, titre='FAZIA Si–Si, θ ≈ 7°, Ar + Sn à 25 MeV/u (Gruyer et al. 2017, Fig. 8 ; lue dans le vectoriel, sans la grille isotopique)',
        xlab='E Si2 (canaux)', ylab='ΔE Si1 (canaux)', image='references/extraits/nouvelles/gruyer17_hd-14.png',
        litterature=[('épaisseurs (µm)', '300 / 500 (FAZIA nominal)', 'd2_auto'), ('unités', 'canaux', 'gains_nominaux')]),
    'alex_fig325_fazia33_sicsi': dict(
        fichier='alex_fig325_fazia33_sicsi.csv', type='SiCsI', mode='Z', DX=4.089, DY=0.4830, ymin=5, umax=1200, pas_u=0.25, larg=2, prom=1.0,
        lissage_u=24,
        d_si=800.0, Zmin=1, Zmax=30, gain_DeltaE=1.0,
        titre='FAZIA télescope 33, (E1 + E2) en MeV en fonction de la lumière Q3, E818 (thèse A. Rebillard-Soulié, Fig. 3.25 a ; vectoriel)',
        xlab='lumière CsI Q3 (canaux)', ylab='E1 + E2 (MeV)', image='references/extraits/nouvelles/alex_hd-44.png',
        litterature=[('épaisseur Si1 + Si2 (µm)', '800 (300 + 500 nominaux, gardés par la thèse)', 'd_si'),
                     ('échelle de l\'axe ΔE', 'MeV (calibré : source α et pic élastique du ¹²C)', 'gain_identification'),
                     ('lumière CsI', 'canaux', 'horn')]),
    # --- cartes publiques avec de vrais comptages (Science Data Bank, CC BY 4.0 ; donnees_scidb.py) ---
    # CSHINE : ⁸⁶Kr + ¹²⁴Sn à 25 MeV/u (Lanzhou), télescopes Si à pistes 65 µm (SSSSD) + 1500 µm (DSSSD) + CsI(Tl) 50 mm ;
    # axes publiés en MeV. Les isotopes y sont résolus : identification par appariement ordonné aux noyaux liés.
    'cshine_sisi': dict(
        fichier='cshine_sisi.csv', type='SiSi', mode='isotopes', decalages=False, DX=0.1, DY=0.1, ymin=0.3, umax=60, pas_u=0.05, larg=2, prom=1.0,
        d1=65.0, d2=1500.0, gains_axes=None, gains_auteurs=(1.0, 1.0), Zmax_iso=5,
        titre='CSHINE Si–Si (SSDT2), ⁸⁶Kr + ¹²⁴Sn à 25 MeV/u, Lanzhou (ScienceDB j00186.00708, Fig. 7 ; vrais comptages)',
        xlab='ΔE2, DSSSD 1500 µm (MeV)', ylab='ΔE1, SSSSD 65 µm (MeV)', image='references/extraits/scidb/cshine_fig7.png',
        litterature=[('épaisseurs (µm)', '65 / 1500 (nominales, BB7 Micron)', 'd2_auto'), ('échelle des axes', 'MeV', 'gain_identification'),
                     ('isotopes (lignes des auteurs)', 'p, d, t, ³He, ⁴He, ⁶He, ⁶⁻⁹Li, ⁷,⁹,¹⁰Be', 'isotopes')]),
    'cshine_sicsi': dict(
        fichier='cshine_sicsi.csv', type='SiCsI', mode='isotopes', decalages=False, DX=1.0, DY=0.1, ymin=1.0, umax=200, pas_u=0.2, larg=2, prom=1.0,
        d_si=1500.0, Zmin=1, Zmax=6, Zmax_iso=4, lissage_u=2, gain_DeltaE_auteurs=1.0,
        titre='CSHINE Si–CsI (SSDT1), ⁸⁶Kr + ¹²⁴Sn à 25 MeV/u (ScienceDB j00186.00708, Fig. 5 ; vrais comptages)',
        xlab='lumière CsI (canal)', ylab='ΔE, DSSSD 1500 µm (MeV)', image='references/extraits/scidb/cshine_fig5.png',
        litterature=[('épaisseur Si (µm)', '1500 (DSSSD, nominale)', 'd_si'), ('échelle de l\'axe ΔE', 'MeV', 'gain_identification'),
                     ('isotopes (lignes des auteurs)', 'p, d, t, ³He, ⁴He, ⁶He, ⁶,⁷Li', 'isotopes'), ('lumière CsI', 'canaux', 'horn')]),
    # EUCLIDES (LNL), télescope 87 : Si 130 µm + 1000 µm, ⁶Li + ²⁰⁹Bi ; carte en canaux, calibration des auteurs connue
    'euclides87': dict(
        fichier='euclides87_canaux.csv', type='SiSi', mode='isotopes', DX=4.0, DY=3.0, ymin=40, umax=2300, pas_u=2.0, larg=2, prom=2.0,
        d1=130.0, d2=1000.0, gains_axes=None, gains_auteurs=(0.0127641, 0.0140504), Zmax_iso=3,
        titre='EUCLIDES télescope 87 (Si 130 + 1000 µm), ⁶Li + ²⁰⁹Bi, LNL (ScienceDB j00186.00545 ; canaux)',
        xlab='E, Si 1000 µm (canal)', ylab='ΔE, Si 130 µm (canal)', image='references/extraits/scidb/euclides87.png',
        litterature=[('épaisseurs (µm)', '130 / 1000 (dépôt)', 'd2_auto'), ('gain ΔE (MeV/canal)', '0,01405 (cali_EUCLIDES.dat)', 'gain_identification'),
                     ('gains (MeV/canal)', 'K_E = 0,01276, K_DE = 0,01405', 'gains_nominaux')]),
    # --- cartes raster recouvertes de tracés, dépolluées (numerise_image.py, option depollue) ---
    'lopez_fazia_sisi_kr_lns09': dict(
        fichier='lopez_fazia_sisi_kr_lns09.csv', type='SiSi', mode='Z', DX=7.99, DY=3.39, ymin=20, umax=2500, pas_u=1.0, larg=3, prom=3.0,
        lissage_u=10,
        d1=300.0, d2=500.0, gains_axes=None, Zmin=2, Zmax=45,
        maths_seulement='Dépollution faite (27 % du cadre couvert par les tracés, masqué), mais il reste trop peu de points : '
                        'la recherche de crêtes ne donne que 6 segments. Les Z et l\'épaisseur ne peuvent pas être tirés de cette figure.',
        faisceau=36, titre='FAZIA Si–Si, « Telescope A » (300/500 µm, Carboni 2012 Tableau 1), ⁸⁴Kr à 35 MeV/u, LNS 2009 (HDR O. Lopez, Fig. 11.15 ; dépolluée)',
        xlab='Si2 (charge, u.a.)', ylab='Si1 (charge, u.a.)', image='references/extraits/nouvelles/lopez_p8-000.png',
        litterature=[('épaisseurs (µm)', '300 / 500 (Carboni 2012, Tableau 1 : télescope A)', 'd2_auto'), ('unités', 'arbitraires', 'gains_nominaux')]),
    'lopez_fazia_sicsi': dict(
        fichier='lopez_fazia_sicsi.csv', type='SiCsI', mode='Z', DX=19.33, DY=5.0, ymin=30, umax=4000, pas_u=1.5, larg=2, prom=1.0,
        lissage_u=15,
        d_si=500.0, Zmin=2, Zmax=45,
        titre='FAZIA Si–CsI (« Silicon-Light », HDR O. Lopez, Fig. 11.9 ; dépolluée) — ΔE supposé = Si2 (500 µm)',
        xlab='lumière CsI (u.a.)', ylab='Si (u.a.)', image='references/extraits/nouvelles/lopez_p5-000.png',
        litterature=[('épaisseur Si (µm)', '500 (Si2, hypothèse)', 'd_si'), ('lumière CsI', 'unités arbitraires', 'horn')]),
    'sct_lns2009': dict(
        fichier='sct_lns2009.csv', type='SiCsI', mode='Z', DX=1.497, DY=3.247, ymin=15, umax=1500, pas_u=1.0, larg=2, prom=0.5,
        d_si=300.0, Zmin=2, Zmax=40,
        maths_seulement='Carte numérisée trop clairsemée : seules 8 lignes ressortent, éléments et isotopes mêlés '
                        '(ordonnées 48, 88, 310, 376, 620, 844, 932, 1 268). Les Z ne peuvent pas être numérotés de façon sûre.',
        titre='FAZIA « single chip telescope » Si–CsI, LNS juillet 2009 — épaisseur Si supposée 300 µm',
        xlab='lumière CsI (u.a.)', ylab='ΔE Si (u.a.)', image='references/extraits/nouvelles/lns2009_sct.png',
        litterature=[('épaisseur Si (µm)', '300 (hypothèse)', 'd_si'), ('lumière CsI', 'unités arbitraires', 'horn')]),
}
# noyaux liés (stables vis-à-vis de l'émission de particules) des éléments légers : candidats de l'identification isotopique
NOYAUX_LIES = {1: [1, 2, 3], 2: [3, 4, 6, 8], 3: [6, 7, 8, 9, 11], 4: [7, 9, 10, 11, 12, 14], 5: [8, 10, 11, 12, 13, 14, 15, 17],
               6: [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22]}


def appariement_ordonne(y0, cand, dref, penalite=0.15, pas=0.002, lE=None):
    """Lignes (ordonnées à l'origine croissantes) ↔ noyaux candidats (E(dref) croissante) : appariement ordonné par
    programmation dynamique, qui minimise Σ [ln(g·y0) − ln E]² pour chaque gain g d'une grille fine. Une ligne peut rester
    sans noyau (coût penalite²), un noyau sans ligne ne coûte rien. Le gain n'est pas connu : seuls les rapports comptent.
    Renvoie la meilleure solution et la meilleure solution d'appariement différent (marge d'identifiabilité)."""
    lE = np.log([energie(Z, A, dref) for Z, A in cand]) if lE is None else np.asarray(lE, float)
    ly = np.log(np.asarray(y0, float)); n, m = len(ly), len(lE); P = penalite ** 2
    sol = {}
    for lg in np.arange(lE.min() - ly.max() - 0.3, lE.max() - ly.min() + 0.3, pas):
        Cc = (ly[:, None] + lg - lE[None, :]) ** 2
        D = np.full((n + 1, m + 1), np.inf); D[0, :] = 0.0; B = np.zeros((n + 1, m + 1), int)
        for i in range(1, n + 1):
            D[i, 0] = D[i - 1, 0] + P; B[i, 0] = 2
            for j in range(1, m + 1):
                opts = (D[i, j - 1], D[i - 1, j - 1] + Cc[i - 1, j - 1], D[i - 1, j] + P)
                k = int(np.argmin(opts)); D[i, j] = opts[k]; B[i, j] = k
        i, j, att = n, m, [None] * n
        while i > 0:
            k = B[i, j]
            if k == 0:
                j -= 1
            elif k == 1:
                att[i - 1] = j - 1; i -= 1; j -= 1
            else:
                i -= 1
        cle = tuple(att)
        if cle not in sol or D[n, m] < sol[cle][0]:
            sol[cle] = (D[n, m], lg)
    classe = sorted(sol.items(), key=lambda t: t[1][0])
    def detail(t):
        att, (cout, lg) = t; k = [i for i, a in enumerate(att) if a is not None]
        r = np.array([ly[i] + lg - lE[att[i]] for i in k])
        lg = lg - np.mean(r); r = r - np.mean(r)               # gain réajusté sur les lignes appariées
        return dict(attribution=[None if a is None else cand[a] for a in att], gain=float(np.exp(lg)), rms=float(np.sqrt(np.mean(r ** 2))),
                    cout=float(cout), lignes_sans_noyau=int(sum(a is None for a in att)))
    return detail(classe[0]), (detail(classe[1]) if len(classe) > 1 else None)


NOMS_ISO = {(1, 1): 'p', (1, 2): 'd', (1, 3): 't', (2, 3): '³He', (2, 4): '⁴He', (2, 6): '⁶He', (3, 6): '⁶Li', (3, 7): '⁷Li'}

# variantes d'une carte calibrée, pour les tests à l'aveugle (étape 20 de RESULTATS.md) : nom = <carte>__<variante>.
# La calibration publiée est cachée ; une injection peut en plus déformer les axes (x' = a·x·(1 + q·x/x_max) + b).
CACHEE = dict(gains_axes=None, gain_DeltaE=None, decalages=True)
VARIANTES = {
    'aveugle': dict(CACHEE),                                                   # gains cachés, épaisseurs publiées
    'aveugle_nominal': dict(CACHEE, d1=300.0, d2=300.0),                       # gains cachés, épaisseurs nominales FAZIA
    'canaux': dict(CACHEE, injection=dict(ax=3.84, bx=15.0, ay=2.5, by=10.0)), # axes en « canaux », avec piédestaux
    'non_lineaire': dict(CACHEE, injection=dict(qx=0.02, qy=0.02)),           # non-linéarité de 2 % en bout d'échelle
    'manuel': dict(lecture='manuel'),                                          # v2 : réglages de lecture choisis à la main (v1)
}
nom = sys.argv[1] if len(sys.argv) > 1 else 'euclides_agata'
base_, _, var_ = nom.partition('__')
if var_ == 'gains_auteurs':                            # gains publiés par les auteurs imposés : le modèle direct mesure alors d₂
    C = dict(CARTES[base_], gains_axes=CARTES[base_]['gains_auteurs'])
elif var_ == 'gain_auteurs':                           # v4 : gain ΔE publié (axe en MeV) imposé, Si–CsI
    C = dict(CARTES[base_], gain_DeltaE=CARTES[base_]['gain_DeltaE_auteurs'])
else:
    C = dict(CARTES[base_], **VARIANTES[var_]) if var_ else CARTES[nom]
FIG = os.path.join(RACINE, 'figures', 'references', nom)
RES = os.path.join(RACINE, 'resultats', 'references', nom)
os.makedirs(FIG, exist_ok=True); os.makedirs(RES, exist_ok=True)
J = [f'# {C["titre"]} — les 11 étapes\n', 'Même chaîne que pour `data.csv` (voir `resultats/RESULTATS.md`), appliquée à une carte '
     'numérisée (`resultats/REFERENCES.md`). Code : `scripts/references/onze_etapes.py ' + nom + '`.\n',
     '**Limite commune** : une carte numérisée donne des pixels dont la couleur traduit une intensité, pas des coups. Les '
     'tests statistiques (χ²) y sont indicatifs.\n']
RESULTAT = {'variante': var_} if var_ else {}
def section(titre, lignes_):
    J.append(f'\n## {titre}\n'); J.extend([l_ + '\n' for l_ in lignes_])
def sauve(fig, nom_fig):
    fig.savefig(os.path.join(FIG, nom_fig), dpi=60); plt.close(fig)
    return f'figures/references/{nom}/{nom_fig}'
def etiquette(Z, A):
    if C['mode'] == 'isotopes':
        return NOMS_ISO.get((Z, A), f'{A}{ELEMENTS[Z]}')
    return ELEMENTS[Z] if Z < len(ELEMENTS) else str(Z)

# =====================================================================================================================
# 1) données brutes
x, y, w = charge(C['fichier'], xmax=C.get('xmax', np.inf))
INJ = C.get('injection')
if INJ:
    # déformation connue des axes ; les réglages exprimés en unités d'axe suivent (pas des cases : pente maximale, pour
    # qu'aucune case ne reste vide entre deux pixels)
    ax_, bx_, qx_, ay_, by_, qy_ = (INJ.get(k_, d_) for k_, d_ in (('ax', 1), ('bx', 0), ('qx', 0), ('ay', 1), ('by', 0), ('qy', 0)))
    xs0_, ys0_ = float(x.max()), float(y.max())
    x = ax_ * x * (1 + qx_ * x / xs0_) + bx_; y = ay_ * y * (1 + qy_ * y / ys0_) + by_
    C = dict(C, DX=C['DX'] * ax_ * (1 + 2 * qx_), DY=C['DY'] * ay_ * (1 + 2 * qy_), ymin=ay_ * C['ymin'] + by_,
             umax=C['umax'] * ay_ * (1 + qy_) + by_, pas_u=C['pas_u'] * ay_)
    RESULTAT['injection'] = dict(INJ, xs0=xs0_, ys0=ys0_)
if C.get('lecture', 'regle') == 'regle':
    # v2 — réglages de lecture fixés par une règle mécanique, à partir des seules données (étape 28 de RESULTATS.md) :
    # pas natif des cases ; seuil des crêtes à 1 % de la plage en y ; u jusqu'à 2 × le maximum de y ; lissage de la
    # projection sur u choisi automatiquement (outils_cartes.lissage_auto). Les réglages manuels de la v1 restent dans
    # CARTES, pour la variante <carte>__manuel.
    pas_ = lambda v: float(np.median(np.diff(np.unique(np.round(v, 6)))))
    # la plage des Z cherchés n'est plus réglée carte par carte : de H à la fin des tables (Z = 60). Sur la carte Ar+Sn, une
    # plage commençant à He faisait nommer « He » la ligne de l'hydrogène, avec l'accord des quatre estimateurs (bord de plage).
    # variantes pour les systématiques de lecture : regle_ymin (fraction de la plage en y), regle_lissage (facteur sur σ)
    f_y, f_l = C.get('regle_ymin', 0.01), C.get('regle_lissage', 1.0)
    C = dict(C, DX=pas_(x), DY=pas_(y), ymin=f_y * float(y.max() - y.min()), umax=2 * float(y.max()), larg=2, prom=1.0,
             lissage_u='auto' if f_l == 1.0 else f'auto×{f_l}', Zmin=1, Zmax=60)
    C['pas_u'] = C['umax'] / 3000
    C.pop('umin', None)
    RESULTAT['lecture'] = dict(regle=True, **{k_: C[k_] for k_ in ('DX', 'DY', 'ymin', 'umax', 'larg', 'prom')})
DX, DY = C['DX'], C['DY']
w_brut = w.copy()                                     # intensités brutes : servent à la recherche de crêtes (seuils réglés dessus)
w = w / np.median(w[w > 0])                           # pseudo-coups : un pixel typique vaut 1
NORM = LogNorm(vmin=0.3, vmax=max(w.max(), 3))
fig, ax = plt.subplots(1, 2, figsize=(22, 9))
from PIL import Image
ax[0].imshow(Image.open(os.path.join(RACINE, C['image']))); ax[0].axis('off'); ax[0].set_title('image d\'origine (extraite du document)')
ax[1].scatter(x, y, c=w, s=1.5, marker='s', norm=NORM, cmap='viridis', lw=0)
ax[1].set_xlabel(C['xlab']); ax[1].set_ylabel(C['ylab']); ax[1].set_title('carte numérisée (intensité relative, échelle log)')
f1 = sauve(fig, 'etape01_donnees_brutes.png')
section('Étape 1 — Données brutes', [f'- {len(x)} pixels de données ; pixel = {DX} × {DY} (unités des axes).',
        f'- {C["xlab"]} de {x.min():.0f} à {x.max():.0f} ; {C["ylab"]} de {y.min():.0f} à {y.max():.0f}.', f'- Figure : `{f1}`.'])

# =====================================================================================================================
# 2) crêtes et segments
pts = cretes(x, y, w_brut, DX, DY, ymin=C['ymin'], larg=C['larg'], prom=C['prom'])
segs = suivi(pts, tol_y=2.5 * DY, saut_x=10 * DX, nmin=12)
FL = plancher(segs)
fig, ax = plt.subplots(1, 2, figsize=(22, 9))
ax[0].scatter(x, y, c=w, s=1.2, marker='s', norm=NORM, cmap='Greys', lw=0); ax[0].plot(pts[:, 0], pts[:, 1], 'r.', ms=1.5)
ax[0].set_title(f'{len(pts)} maxima locaux'); ax[0].set_xlabel(C['xlab']); ax[0].set_ylabel(C['ylab'])
rng = np.random.default_rng(0)
for t in segs:
    ax[1].plot(t[:, 0], t[:, 1], '.-', ms=1.5, lw=0.7, color=rng.random(3) * 0.8)
ax[1].set_title(f'{len(segs)} segments après suivi'); ax[1].set_xlabel(C['xlab'])
f2 = sauve(fig, 'etape02_cretes.png')
section('Étape 2 — Crêtes et segments', [f'- {len(pts)} maxima locaux dans des tranches verticales, {len(segs)} segments après suivi.',
        f'- Plancher de bruit (polynôme libre par segment) : rms = {FL:.2f}.', f'- Figure : `{f2}`.'])

# =====================================================================================================================
# 3) quelle famille de fonctions ?
X = np.concatenate([t[:, 0] for t in segs]); Y = np.concatenate([t[:, 1] for t in segs])
K = np.concatenate([np.full(len(t), i) for i, t in enumerate(segs)])
XS, YS = np.percentile(X, 95), np.percentile(Y, 95)
# décalages de zéro (x0, y0) : permis en unités arbitraires (piédestaux possibles), interdits si les axes sont déjà physiques
DXY = 0.05 if C.get('decalages', True) else 1e-6
BORNES7 = ([0.005, 1.05, -DXY * XS, -DXY * YS, -1e4, -5, 0.01], [500, 3.5, DXY * XS, DXY * YS, 1e4, 8, 3])
c_init = np.array([np.median(t[:, 1] + 0.5 * t[:, 0] * np.median(Y) / np.median(X)) for t in segs])
th7 = lambda th: list(th[:2]) + (list(th[2:4]) if len(th) >= 4 else [0, 0]) + (list(th[4:7]) if len(th) >= 7 else [0, 1, 1])
FAM = {
    'translation  y = c + P₄(x)': (lambda x_, c, th: c + np.polyval(np.r_[th, 0], x_ / XS) * YS, [0, 0, 0, -0.5]),
    'séparable  y = c·(1+x/a)^(−q)': (lambda x_, c, th: c * np.abs(1 + x_ / th[0]) ** (-th[1]), [XS, 1.0]),
    'homothétique  y = c·exp(−x/(a·c))': (lambda x_, c, th: c * np.exp(-x_ / (th[0] * c)), [XS / YS]),
    'homothétique  y = c·(1+x/(a·c))^(−q)': (lambda x_, c, th: c * np.abs(1 + x_ / (th[0] * c)) ** (-th[1]), [XS / YS, 1.0]),
    'homothétique  (x+λy)^p − x^p = (λc)^p': (lambda x_, c, th: courbe(x_, c, th7(th)), [1.0, 1.75]),
    'idem + décalage (x₀, y₀)': (lambda x_, c, th: courbe(x_, c, th7(th)), [1.0, 1.75, 0.0, 0.0]),
}
BORNES_FAM = {'homothétique  (x+λy)^p − x^p = (λc)^p': ([0.005, 1.05], [500, 3.5]),
              'idem + décalage (x₀, y₀)': (BORNES7[0][:4], BORNES7[1][:4])}
def ajuste_modele(f, th0, poids=None, bornes=None):
    nt = len(th0)
    pw = np.ones_like(X) if poids is None else poids
    if bornes is None:
        bnd = (-np.inf, np.inf)
    else:
        lo_, hi_ = [np.r_[b_[:nt], np.full(len(c_init), v_)] for b_, v_ in ((bornes[0], -np.inf), (bornes[1], np.inf))]
        x0_ = np.clip(np.r_[th0, c_init], lo_ + 1e-9, hi_ - 1e-9)
    def r_(p):
        rr = (f(X, p[nt:][K], p[:nt]) - Y) * pw
        return np.where(np.isfinite(rr), rr, 1e3 * DY)       # pénalité si la fonction n'est pas définie
    sol = least_squares(r_, np.r_[th0, c_init] if bornes is None else x0_, x_scale='jac',
                        loss='soft_l1', f_scale=2 * DY, max_nfev=4000, bounds=bnd if bornes is None else (lo_, hi_))
    return sol.x[:nt], sol.x[nt:], f(X, sol.x[nt:][K], sol.x[:nt]) - Y
res3 = {}
for k_, (f, th0) in FAM.items():
    try:
        res3[k_] = ajuste_modele(f, th0, bornes=BORNES_FAM.get(k_))
    except Exception:
        res3[k_] = (np.array(th0), c_init, np.full_like(Y, np.nan))
fig, ax = plt.subplots(1, 2, figsize=(22, 8))
noms3 = list(res3)
ax[0].barh(noms3, [robuste(res3[k_][2]) for k_ in noms3], color=['grey', 'grey', 'C0', 'C0', 'C1', 'C1'])
ax[0].axvline(FL, color='k', ls='--', label=f'plancher de bruit ({FL:.1f})'); ax[0].legend(); ax[0].set_xlabel('rms robuste (unités de y)')
thp, cp, _ = res3['homothétique  (x+λy)^p − x^p = (λc)^p']
for t, ck in zip(segs, cp):
    ax[1].plot(t[:, 0] / ck, t[:, 1] / ck, '.', ms=1.5, color=plt.cm.jet(min(ck / YS, 1)))
s_ = np.linspace(0, np.percentile(X / cp[K], 99.5), 200); ax[1].plot(s_, courbe(s_, 1.0, th7(thp)), 'k-', lw=1.3, label='courbe maîtresse unique')
ax[1].set_xlabel('x / c'); ax[1].set_ylabel('y / c'); ax[1].legend(); ax[1].set_title('test d\'auto-similarité')
f3 = sauve(fig, 'etape03_familles_de_fonctions.png')
section('Étape 3 — Quelle famille de fonctions ?', ['| famille | rms robuste |', '|---|---|'] +
        [f'| {k_} | {robuste(res3[k_][2]):.2f} |' for k_ in noms3] +
        [f'\nPlancher de bruit : {FL:.2f}. Paramètres de la p-hyperbole : λ = {thp[0]:.3f}, p = {thp[1]:.3f}.', f'- Figure : `{f3}`.'])

# =====================================================================================================================
# 4) fonction affinée : p-hyperbole, avec décalage, ou à 7 paramètres (on ne garde la plus riche que si elle gagne ≥ 10 %)
th_pn, _, r_pn = res3['homothétique  (x+λy)^p − x^p = (λc)^p']
th_po, _, r_po = res3['idem + décalage (x₀, y₀)']
try:
    th_7, c_7, r_7 = ajuste_modele(lambda x_, c, th: courbe(x_, c, th), th7(th_po)[:4] + [1.0, 1.0, 1.0], bornes=BORNES7)
except Exception:
    th_7, c_7, r_7 = np.array(th7(th_po)), None, np.full_like(Y, np.nan)
def redresse_ok(th):                                   # garde-fou : la fonction doit redresser les données dans une plage raisonnable
    uu = redresse(x[::50], y[::50], np.array(th, float), cmax=3 * C['umax'])
    return np.percentile(uu, 5) > -0.05 * YS and np.percentile(uu, 95) < 2.9 * C['umax']
cands = [('p-hyperbole homothétique (2 paramètres)', th7(th_pn), r_pn), ('p-hyperbole + décalage (4 paramètres)', th7(th_po), r_po),
         ('fonction à 7 paramètres', list(th_7), r_7)]
choix = cands[0]
for cnd in cands[1:]:
    if (np.isfinite(robuste(cnd[2])) and robuste(cnd[2]) < 0.9 * robuste(choix[2]) and robuste(choix[2]) > 1.3 * FL
            and redresse_ok(cnd[1])):
        choix = cnd
TH = np.array(choix[1], float)
_, c_TH, r_TH = ajuste_modele(lambda x_, c, th: courbe(x_, c, th), list(TH))
fig, ax = plt.subplots(1, 3, figsize=(27, 8))
ax[0].scatter(X, r_TH, c=c_TH[K], s=2, cmap='jet'); ax[0].set_ylim(-6 * DY, 6 * DY); ax[0].set_xlabel(C['xlab']); ax[0].set_ylabel('résidu')
ax[0].set_title(f'résidus — {choix[0]} (rms robuste {robuste(r_TH):.2f})')
ax[1].scatter(X / c_TH[K], r_TH, c=c_TH[K], s=2, cmap='jet'); ax[1].set_ylim(-6 * DY, 6 * DY); ax[1].set_xlabel('x / c')
ax[2].scatter(x, y, c=w, s=1.2, marker='s', norm=NORM, cmap='Greys', lw=0)
for ck in np.unique(np.round(c_TH, -1)):
    xs_ = np.linspace(0, X[np.abs(c_TH[K] - ck) < 0.02 * ck].max() if np.any(np.abs(c_TH[K] - ck) < 0.02 * ck) else 0, 100)
    ax[2].plot(xs_, courbe(xs_, ck, TH), 'r-', lw=0.6)
ax[2].set_title('courbes de la fonction retenue sur les données'); ax[2].set_xlabel(C['xlab'])
f4 = sauve(fig, 'etape04_fonction_affinee.png')
section('Étape 4 — Fonction affinée', [f'| fonction | rms robuste |', '|---|---|'] + [f'| {n_} | {robuste(r_):.2f} |' for n_, _, r_ in cands] +
        [f'\nRetenue : **{choix[0]}** (une fonction plus riche n\'est prise que si elle gagne au moins 10 % et si la plus simple '
         f'est nettement au-dessus du plancher de bruit, > 1,3 × {FL:.2f} : sinon on ajusterait le bruit).',
         '- Paramètres : ' + ', '.join(f'{n_} = {v:.4g}' for n_, v in zip(NOMS, TH)), f'- Figure : `{f4}`.'])

# =====================================================================================================================
# 5) données redressées
u, LIG = lignes(x, y, w, TH, umax=C['umax'], pas_u=C['pas_u'], DX=DX, umin=C.get('umin', C['ymin']), cmax=3 * C['umax'], lissage=C.get('lissage_u', 3), mode=C['mode'])
if str(C.get('lissage_u')).startswith('auto'):
    from outils_cartes import LISSAGE_CHOISI
    C['pas_u'] = LISSAGE_CHOISI['sigma_u'] / 3                 # trois cases par σ, comme les réglages manuels de la v1
    RESULTAT.setdefault('lecture', {})['lissage_auto'] = dict(LISSAGE_CHOISI)
fig = plt.figure(figsize=(24, 15)); gs = fig.add_gridspec(2, 1, height_ratios=[1.4, 1])
a_ = fig.add_subplot(gs[0]); a_.scatter(x, u, c=w, s=1.2, marker='s', norm=NORM, cmap='viridis', lw=0)
a_.set_ylim(0, 1.05 * max(l_['mu'] for l_ in LIG)); a_.set_xlabel(C['xlab']); a_.set_ylabel('u (coordonnée redressée)')
a_.set_title('données redressées : chaque courbe devient une droite horizontale')
a_ = fig.add_subplot(gs[1]); e_ = np.arange(0, C['umax'], C['pas_u']); h_, _ = np.histogram(u, bins=e_, weights=w)
a_.semilogy(0.5 * (e_[1:] + e_[:-1]), h_ + 0.5, lw=0.7)
for l_ in LIG:
    a_.axvline(l_['mu'], color='r', lw=0.4)
a_.set_xlabel('u'); a_.set_title(f'projection sur u : {len(LIG)} lignes (traits rouges)')
f5 = sauve(fig, 'etape05_donnees_redressees.png')
section('Étape 5 — Données redressées', [f'- {len(LIG)} lignes repérées sur la projection (échelle log).', f'- Figure : `{f5}`.'])

# =====================================================================================================================
# 6) affinage final : chaque ligne pèse le même poids (sinon les lignes longues dominent)
mus = np.array([l_['mu'] for l_ in LIG])
lig_seg = np.array([np.argmin(np.abs(mus - np.median(redresse(t[:, 0], t[:, 1], TH, cmax=3 * C['umax'])))) for t in segs])
n_par_ligne = np.bincount(lig_seg[K], minlength=len(mus))
poids_eq = 1 / np.sqrt(np.maximum(n_par_ligne[lig_seg[K]], 1) / np.mean(n_par_ligne[lig_seg[K]]))
n_lib = {'p-hyperbole homothétique (2 paramètres)': 2, 'p-hyperbole + décalage (4 paramètres)': 4}.get(choix[0], 7)
TH_fixe = np.array(TH, float)
def f_lib(x_, c, th):                                  # seuls les paramètres libres de la fonction retenue bougent
    t_ = TH_fixe.copy(); t_[:n_lib] = th; return courbe(x_, c, t_)
th6, c6, r6 = ajuste_modele(f_lib, list(TH[:n_lib]), poids=poids_eq, bornes=(BORNES7[0][:n_lib], BORNES7[1][:n_lib]))
TH6 = TH_fixe.copy(); TH6[:n_lib] = th6
r6 = r6  # résidus non pondérés
def bilan_lignes(r_, cc):
    out = []
    for k_ in range(len(mus)):
        m_ = lig_seg[K] == k_
        if m_.sum() > 5:
            out.append((mus[k_], np.mean(r_[m_]) / DY, np.polyfit(X[m_] / cc[K][m_], r_[m_] / DY, 1)[0]))
    return np.array(out)
b_av, b_ap = bilan_lignes(r_TH, c_TH), bilan_lignes(r6, c6)
garde6 = (np.mean(np.abs(b_ap[:, 2])) <= np.mean(np.abs(b_av[:, 2])) * 1.05 and robuste(r6) <= 1.1 * robuste(r_TH)
          and redresse_ok(np.r_[th6, TH_fixe[n_lib:]]))
if garde6:
    TH = np.array(TH6)
    u, LIG = lignes(x, y, w, TH, umax=C['umax'], pas_u=C['pas_u'], DX=DX, umin=C.get('umin', C['ymin']), cmax=3 * C['umax'], lissage=C.get('lissage_u', 3), mode=C['mode'])
fig, ax = plt.subplots(1, 2, figsize=(22, 8))
ax[0].plot(b_av[:, 0], b_av[:, 1], 'o-', label='avant'); ax[0].plot(b_ap[:, 0], b_ap[:, 1], 's-', label='après (lignes équilibrées)')
ax[0].axhline(0, color='k', lw=0.5); ax[0].set_xlabel('u de la ligne'); ax[0].set_ylabel('biais moyen (pixels)'); ax[0].legend()
ax[1].plot(b_av[:, 0], b_av[:, 2], 'o-', label='avant'); ax[1].plot(b_ap[:, 0], b_ap[:, 2], 's-', label='après')
ax[1].axhline(0, color='k', lw=0.5); ax[1].set_xlabel('u de la ligne'); ax[1].set_ylabel('pente résiduelle (pixels par unité de x/c)'); ax[1].legend()
f6 = sauve(fig, 'etape06_affinage_final.png')
section('Étape 6 — Affinage final équilibré', [f'- Chaque ligne pèse le même poids total ({len(mus)} lignes).',
        f'- rms robuste : {robuste(r_TH):.2f} → {robuste(r6):.2f} ; pente résiduelle moyenne |p| : {np.mean(np.abs(b_av[:, 2])):.2f} → '
        f'{np.mean(np.abs(b_ap[:, 2])):.2f} pixel ; version équilibrée {"retenue" if garde6 else "non retenue (pas meilleure)"}.',
        '- Paramètres finaux : ' + ', '.join(f'{n_} = {v:.4g}' for n_, v in zip(NOMS, TH)), f'- Figure : `{f6}`.'])

# =====================================================================================================================
# 6b) bas des lignes (étape 14 de RESULTATS.md). Près de x = 0 les lignes sont raides et l'homothétie casse (ions lents) :
# on cherche les crêtes aussi en tranches horizontales, on les rattache aux lignes, et on réajuste la fonction à 7 paramètres
# bas compris. Elle n'est retenue que si elle réduit nettement l'écart au bas des lignes sans dégrader le milieu.
mus_b = np.array([l_['mu'] for l_ in LIG]); xf_b = np.array([l_['x_fin'] for l_ in LIG]); sp_b = np.abs(np.gradient(mus_b))
Xb, Yb, Kb, xr_b = cretes_deux_sens(x, y, w_brut, TH, mus_b, xf_b, DX, DY, C['larg'], C['prom'], 3 * C['umax'])
avant_b = ecarts_bas(courbe, TH, Xb, Yb, Kb, mus_b, sp_b, xr_b, 3 * C['umax'])
lib_b = np.array([1, 1, DXY > 1e-5, DXY > 1e-5, 1, 1, 1], bool)
th0_b = np.array(TH, float)
if th0_b[4] == 0:
    th0_b[4:7] = [1.0, 1.0, 1.0]
try:
    th_b, c_b = ajuste_lignes(courbe, th0_b, lib_b, Xb, Yb, Kb, mus_b, BORNES7[0], BORNES7[1], 2 * DY)
    apres_b = ecarts_bas(courbe, th_b, Xb, Yb, Kb, c_b, sp_b, xr_b, 3 * C['umax'])
except Exception:
    th_b, apres_b = None, None
en_butee_b = th_b is not None and any(
    min(abs(th_b[i_] - BORNES7[0][i_]), abs(th_b[i_] - BORNES7[1][i_])) < 1e-3 * (BORNES7[1][i_] - BORNES7[0][i_]) for i_ in np.flatnonzero(lib_b))
garde_b = (apres_b is not None and apres_b['bas'] < 0.7 * avant_b['bas'] and apres_b['milieu'] <= 1.1 * avant_b['milieu']
           and redresse_ok(th_b) and not en_butee_b)
RESULTAT['bas_des_lignes'] = dict(avant={k_: v for k_, v in avant_b.items() if k_ != 'd'},
                                  apres=None if apres_b is None else {k_: v for k_, v in apres_b.items() if k_ != 'd'}, retenue=bool(garde_b))
fig, ax = plt.subplots(1, 2, figsize=(22, 7))
for a_, r_, t_ in ((ax[0], avant_b, 'fonction de l\'étape 6'), (ax[1], apres_b, 'fonction à 7 paramètres ajustée bas compris')):
    if r_ is not None:
        a_.semilogx(xr_b, r_['d'], '.', ms=2, alpha=0.5, color='C3' if a_ is ax[0] else 'C2')
        a_.set_title(f'{t_} : milieu {r_["milieu"]:.3f}, bas {r_["bas"]:.3f}, dérive par ligne {r_["derive"]:.3f} (espacements)')
    a_.axhline(0, color='k', lw=0.5); a_.set_ylim(-0.6, 0.6); a_.set_xlabel('x / x_fin'); a_.set_ylabel('(u − u_ligne) / espacement')
f6b = sauve(fig, 'etape06b_bas_des_lignes.png')
if garde_b:
    # garde-fou : la nouvelle fonction ne doit pas faire perdre de lignes
    u_b, LIG_b = lignes(x, y, w, th_b, umax=C['umax'], pas_u=C['pas_u'], DX=DX, umin=C.get('umin', C['ymin']), cmax=3 * C['umax'], lissage=C.get('lissage_u', 3), mode=C['mode'])
    perte_lignes = len(LIG_b) < len(LIG) - max(1, int(0.1 * len(LIG)))
    garde_b = not perte_lignes
    RESULTAT['bas_des_lignes']['retenue'] = bool(garde_b)
lig6b = [f'- {len(Xb)} points de crête (tranches verticales et horizontales) rattachés à {len(np.unique(Kb))} lignes.',
         f'- Fonction de l\'étape 6 : écart au milieu {avant_b["milieu"]:.3f}, au bas (x < 0,1·x_fin) {avant_b["bas"]:.3f}, '
         f'dérive moyenne par ligne au bas {avant_b["derive"]:.3f} (en espacements de ligne).']
if apres_b is not None:
    lig6b.append(f'- Fonction à 7 paramètres ajustée bas compris : milieu {apres_b["milieu"]:.3f}, bas {apres_b["bas"]:.3f}, '
                 f'dérive {apres_b["derive"]:.3f} → **{"retenue" if garde_b else "non retenue"}** '
                 '(critère : bas réduit d\'au moins 30 %, milieu dégradé de moins de 10 %, aucun paramètre en butée)'
                 + (' ; paramètre en butée : ajustement dégénéré.' if en_butee_b else '.'))
if apres_b is not None and not garde_b and 'perte_lignes' in dir() and perte_lignes:
    lig6b.append(f'- Écartée malgré tout : elle fait perdre des lignes ({len(LIG)} → {len(LIG_b)}).')
if garde_b:
    TH = np.array(th_b, float); u, LIG = u_b, LIG_b
    lig6b.append('- Paramètres finaux : ' + ', '.join(f'{n_} = {v:.4g}' for n_, v in zip(NOMS, TH)))
section('Étape 6b — Bas des lignes', lig6b + [f'- Figure : `{f6b}`.']); print('\n'.join(lig6b), '| lignes :', len(LIG))

# =====================================================================================================================
# 6c) correction stricte, purement mathématique : on cherche un champ lisse δ(x, u) tel que u − δ(x, u) soit constant le
# long de chaque crête, bas des lignes compris (spline tensorielle pénalisée, λ par validation croisée sur des lignes
# entières laissées de côté). Elle n'est appliquée que si elle améliore les lignes laissées de côté.
CHAMP = None; perdues_c = []
mus_c = np.array([l_['mu'] for l_ in LIG]); xf_c = np.array([l_['x_fin'] for l_ in LIG]); sp_c = np.abs(np.gradient(mus_c))
Xc, Yc, Kc, xr_c = cretes_deux_sens(x, y, w_brut, TH, mus_c, xf_c, DX, DY, C['larg'], C['prom'], 3 * C['umax'])
# en Si–CsI, la première ligne (He, saturée) a des crêtes peu fiables : elle reste hors du domaine de la correction
ch_c, c_c, bil_c = correction_stricte(Xc, Yc, Kc, xr_c, TH, sp_c, 3 * C['umax'], x.max(), eps=DX, mus=mus_c, xfins=xf_c,
                                      u_min=(0.5 * (mus_c[0] + mus_c[1]) if C['type'] == 'SiCsI' and len(mus_c) > 1 else None))
garde_c = (bil_c['apres_bas'] < 0.7 * bil_c['avant_bas'] and bil_c['apres_milieu'] <= 1.05 * bil_c['avant_milieu'] and bil_c['monotonie'] > 0.2)
mode_c = 'champ lisse'
if not garde_c:
    # repli : formulation la plus stricte, chaque crête observée rendue horizontale (δ_k lissé ligne par ligne, interpolation
    # linéaire entre lignes voisines), validée sur des points laissés de côté le long des lignes ; les lignes ne doivent pas se croiser
    ch_l, c_l, bil_l = correction_par_lignes(Xc, Yc, Kc, xr_c, TH, sp_c, 3 * C['umax'], DX, xf_c)
    RESULTAT['correction_par_lignes'] = {k_: v for k_, v in bil_l.items() if k_ != 'score_cv'}
    if bil_l['apres_bas_cv'] < 0.85 * bil_l['avant_bas_035'] and bil_l['monotonie'] > 0.1:
        ch_c, c_c, garde_c, mode_c = ch_l, c_l, True, 'ligne par ligne'
# la correction ne touche que le bas des lignes (δ = 0 au-delà de 0,35·x_fin) : les lignes, repérées au milieu, ne changent pas ;
# on ne les re-détecte donc pas, on corrige seulement la coordonnée u de chaque case
RESULTAT['correction_stricte'] = {k_: v for k_, v in bil_c.items() if k_ != 'score_cv'} | dict(retenue=bool(garde_c), mode=mode_c if garde_c else None)
u_av_c = u.copy()
if garde_c:
    CHAMP = ch_c; u = u - ch_c.delta(x, u)
fig, ax = plt.subplots(2, 2, figsize=(24, 15))
u0c = redresse(Xc, Yc, TH, cmax=3 * C['umax']); ok_c = np.isfinite(c_c[Kc])
ax[0, 0].scatter(xr_c[ok_c], ((u0c - c_c[Kc]) / sp_c[Kc])[ok_c], c=Kc[ok_c], s=3, cmap='jet')
ax[0, 1].scatter(xr_c[ok_c], ((u0c - ch_c.delta(Xc, u0c) - c_c[Kc]) / sp_c[Kc])[ok_c], c=Kc[ok_c], s=3, cmap='jet')
for a_, t_ in ((ax[0, 0], 'avant'), (ax[0, 1], 'après la correction stricte')):
    a_.set_xscale('log'); a_.set_ylim(-0.8, 0.8); a_.axhline(0, color='k', lw=0.5); a_.set_xlabel('x / x_fin')
    a_.set_ylabel('(u − u_ligne) / espacement, aux crêtes'); a_.set_title(t_)
zoom = x < 0.25 * np.percentile(x, 99.5)
for a_, uu_, t_ in ((ax[1, 0], u_av_c, 'carte redressée avant (zoom sur le bas des lignes)'),
                    (ax[1, 1], u_av_c - ch_c.delta(x, u_av_c), 'carte redressée après la correction stricte')):
    a_.scatter(x[zoom], uu_[zoom], c=w[zoom], s=3, marker='s', norm=NORM, cmap='viridis', lw=0)
    a_.set_ylim(0, 1.05 * mus_c.max()); a_.set_xlabel(C['xlab']); a_.set_ylabel('u'); a_.set_title(t_)
f6c = sauve(fig, 'etape06c_correction_stricte.png')
section('Étape 6c — Correction stricte du bas des lignes (problème de maths)', [
    '- On cherche un champ lisse δ(x, u) tel que u − δ(x, u) soit constant le long de chaque crête (crêtes dans les deux sens). '
    'δ est une spline cubique tensorielle en (ln x, u), ajustée aux moindres carrés robustes avec une pénalité de courbure, '
    'et raccordée à zéro entre 0,15 et 0,35·x_fin : elle ne touche que le bas des lignes. '
    f'Le poids de la pénalité est choisi par validation croisée sur des lignes entières laissées de côté : λ = {bil_c["lam"]}.',
    f'- Sur les lignes laissées de côté (en espacements de ligne) : bas des lignes {bil_c["avant_bas"]:.3f} → {bil_c["apres_bas"]:.3f}, '
    f'milieu {bil_c["avant_milieu"]:.3f} → {bil_c["apres_milieu"]:.3f}, ensemble {bil_c["avant_tout"]:.3f} → {bil_c["apres_tout"]:.3f}. '
    f'Monotonie (∂u\'/∂u minimal) : {bil_c["monotonie"]:.2f}.',
    (f'- Champ lisse insuffisant ; formulation ligne par ligne (chaque crête rendue horizontale, interpolation linéaire entre lignes '
     f'voisines, λ = {bil_l["lam"]}) : bas des lignes (x < 0,35·x_fin, points laissés de côté) {bil_l["avant_bas_035"]:.3f} → '
     f'{bil_l["apres_bas_cv"]:.3f}, {bil_l["lignes_corrigees"]} lignes corrigées, monotonie {bil_l["monotonie"]:.2f}.'
     if 'correction_par_lignes' in RESULTAT else '- Champ lisse retenu.') if True else '',
    f'- Correction **{(mode_c + " appliquée") if garde_c else "non appliquée"}** (critères — champ lisse : bas des lignes laissées de '
    'côté réduit d\'au moins 30 %, milieu dégradé de moins de 5 %, pas de repli du plan ; ligne par ligne : bas amélioré de 15 % sur des points laissés de côté, '
    'lignes qui ne se croisent pas)' + (f' ; lignes perdues : u = {", ".join(f"{m_:.0f}" for m_ in perdues_c)}.'
                                                  if 'perdues_c' in dir() and perdues_c else '.'), f'- Figure : `{f6c}`.'])
print('6c :', RESULTAT['correction_stricte'])

# =====================================================================================================================
# 7) familles et gaussiennes : chaque famille = intervalle de u entre deux vallées de la projection
mus = np.array([l_['mu'] for l_ in LIG]); dmu = np.median(np.diff(mus))
eu = np.arange(0, C['umax'], C['pas_u']); hu, _ = np.histogram(u, bins=eu, weights=w); cu = 0.5 * (eu[1:] + eu[:-1])
vall = [cu[(cu > a0) & (cu < a1)][np.argmin(gaussian_filter1d(hu, 1.5)[(cu > a0) & (cu < a1)])] for a0, a1 in zip(mus[:-1], mus[1:])]
bornes = np.r_[max(0, mus[0] - 0.6 * dmu), vall, mus[-1] + 0.6 * dmu]
def modele_g(c, fond, aires, mu, sig, db):
    out = np.exp(fond[0] + fond[1] * (c - c.mean()) / (c[-1] - c[0] + 1e-9))
    for a_, m_, s_ in zip(aires, mu, sig):
        out = out + a_ * db * np.exp(-0.5 * ((c - m_) / s_) ** 2) / (s_ * np.sqrt(2 * np.pi))
    return np.maximum(out, 1e-9)
def famille_gauss(a0, a1, s0, kmax=4, sep=2.5):
    db = max(s0 / 4, C['pas_u'] / 2); e_ = np.arange(a0, a1 + db, db); m_ = (u >= a0) & (u < a1)
    h_, _ = np.histogram(u[m_], bins=e_, weights=w[m_]); c_ = 0.5 * (e_[1:] + e_[:-1])
    if h_.sum() <= 0 or len(c_) < 6:
        return None
    sat = np.sum(np.where(h_ > 0, h_ * np.log(np.maximum(h_, 1e-300)) - h_, 0)); best = None
    mus_ = np.array([c_[np.argmax(gaussian_filter1d(h_, 1.5))]])
    for k_ in range(1, kmax + 1):
        p0 = np.r_[np.log(max(np.percentile(h_, 10), 0.05)), 0.0, np.log(np.maximum([h_[np.argmin(abs(c_ - m))] for m in mus_], 1) * s0 * 2.5 / db), mus_, np.log(s0)]
        bnd = [(None, None)] * 2 + [(None, None)] * k_ + [(max(m - 2 * s0, c_[0]), min(m + 2 * s0, c_[-1])) for m in mus_] + [(np.log(0.4 * s0), np.log(2.5 * s0))]
        def nll(p):
            mm = modele_g(c_, p[:2], np.exp(p[2:2 + k_]), p[2 + k_:2 + 2 * k_], np.full(k_, np.exp(p[-1])), db)
            return np.sum(mm - h_ * np.log(mm))
        r_ = minimize(nll, p0, method='L-BFGS-B', bounds=bnd)
        mu_ = r_.x[2 + k_:2 + 2 * k_]; sg = np.exp(r_.x[-1]); o = np.argsort(mu_)
        valide = k_ == 1 or np.min(np.diff(mu_[o])) >= sep * sg
        aic = 2 * (r_.fun + sat) + 2 * len(r_.x)
        if valide and (best is None or aic < best['aic']):
            best = dict(aic=aic, k=k_, fond=r_.x[:2], aire=np.exp(r_.x[2:2 + k_])[o], mu=mu_[o], sigma=sg, c=c_, h=h_, db=db, a=a0, b=a1)
        mm = modele_g(c_, r_.x[:2], np.exp(r_.x[2:2 + k_]), mu_, np.full(k_, sg), db)
        ex = gaussian_filter1d(h_ - mm, 1.5) / np.sqrt(gaussian_filter1d(mm, 1.5) + 1)
        ex[np.min(np.abs(c_[:, None] - mu_[None, :]), axis=1) < sep * sg] = -np.inf
        if not np.isfinite(ex.max()):
            break
        mus_ = np.sort(np.r_[mu_, c_[np.argmax(ex)]])
    return best
s0_est = 0.12 * dmu
FAMS = [f_ for f_ in (famille_gauss(a0, a1, s0_est) for a0, a1 in zip(bornes[:-1], bornes[1:])) if f_ is not None]
nf = len(FAMS); ncol = 6; nl_ = int(np.ceil(nf / ncol))
fig, axes = plt.subplots(nl_, ncol, figsize=(5 * ncol, 3.2 * nl_), squeeze=False)
for f_, a_ in zip(FAMS, axes.flat):
    a_.step(f_['c'], f_['h'], where='mid', color='0.4', lw=0.8)
    fond = modele_g(f_['c'], f_['fond'], [], [], [], f_['db'])
    for j_, (ar, m_) in enumerate(zip(f_['aire'], f_['mu'])):
        g_ = ar * f_['db'] * np.exp(-0.5 * ((f_['c'] - m_) / f_['sigma']) ** 2) / (f_['sigma'] * np.sqrt(2 * np.pi))
        a_.fill_between(f_['c'], fond, fond + g_, alpha=0.45, color=plt.cm.tab10(j_))
    a_.plot(f_['c'], modele_g(f_['c'], f_['fond'], f_['aire'], f_['mu'], np.full(f_['k'], f_['sigma']), f_['db']), 'k-', lw=1)
    a_.set_title(f"u ∈ [{f_['a']:.0f}, {f_['b']:.0f}]  k = {f_['k']}  σ = {f_['sigma']:.1f}", fontsize=8); a_.tick_params(labelsize=7)
for a_ in axes.flat[nf:]:
    a_.axis('off')
plt.tight_layout(); f7 = sauve(fig, 'etape07_gaussiennes_par_famille.png')
ks = [f_['k'] for f_ in FAMS]
section('Étape 7 — Décomposition gaussienne par famille', [f'- {nf} familles (intervalles de u entre vallées de la projection).',
        '- Composantes par famille (AIC, σ commun, séparation ≥ 2,5σ) : ' + ', '.join(f'{int(k_)} composante(s) : {int(n_)} famille(s)'
        for k_, n_ in zip(*np.unique(ks, return_counts=True))) + '.',
        '- Sur une figure numérisée, la résolution (pixels) ne permet en général pas de séparer les isotopes des éléments lourds : '
        'la plupart des familles n\'ont qu\'une composante.', f'- Figure : `{f7}`.'])

# carte redressée finale (u après 6b et 6c) et lignes, pour la linéarisation (linearisation.py), même sans identification
os.makedirs(os.path.join(RACINE, 'scripts', 'cache', 'references'), exist_ok=True)
np.savez_compressed(os.path.join(RACINE, 'scripts', 'cache', 'references', f'{nom}_redressement.npz'), x=x, y=y, w=w, u=u, mus=mus,
                    sig=np.array([next((f_['sigma'] for f_ in FAMS if f_['a'] <= m_ < f_['b']), s0_est) for m_ in mus]),
                    xfin=np.array([l_['x_fin'] for l_ in LIG]), th=np.array(TH, float))

# carte trop clairsemée pour numéroter les Z : on s'arrête à la partie mathématique (étapes 1 à 7, 6b, 6c)
if C.get('maths_seulement'):
    section('Étapes 8 à 11 — non traitées', ['- ' + C['maths_seulement']])
    open(os.path.join(RES, 'JOURNAL.md'), 'w').write(''.join(J))
    json.dump({k_: (v if not isinstance(v, (np.floating, np.integer)) else float(v)) for k_, v in RESULTAT.items()},
              open(os.path.join(RES, 'resultats.json'), 'w'), indent=1, default=str)
    print(f'{nom} : étapes 1 à 7 terminées (partie mathématique seulement) → {FIG}')
    sys.exit(0)

# =====================================================================================================================
# 8) identification et calibration
y0 = np.array([l_['y0'] for l_ in LIG])
if C['mode'] == 'Z':
    # lignes consécutives en Z ; un écart ≈ n × l'espacement local signale n − 1 lignes manquantes (Z sautés).
    # On coupe en haut de carte quand l'espacement devient erratique (rapport à l'espacement local loin d'un entier).
    ec = np.diff(y0); pas_l = []
    for i_, g_ in enumerate(ec):
        ref_ = np.median(ec[max(0, i_ - 3):i_ + 4])           # espacement local (la ligne et ses voisines des deux côtés)
        q_ = g_ / ref_
        pas_l.append(1 if 0.55 < q_ < 1.45 else 2 if 1.6 < q_ < 2.4 else 3 if 2.6 < q_ < 3.4 else 0)
    # on garde la plus longue suite régulière de lignes (des lignes parasites en bas ou un saut en haut ne la coupent pas)
    coupes = [0] + [i_ + 1 for i_, p_ in enumerate(pas_l) if p_ == 0] + [len(y0)]
    debut, fin = max(zip(coupes[:-1], coupes[1:]), key=lambda t: t[1] - t[0])
    kidx = np.r_[0, np.cumsum(pas_l[debut:fin - 1])].astype(int)
    print('ordonnées à l\'origine des lignes :', np.round(y0, 1).tolist(), f'→ suite régulière gardée : lignes {debut} à {fin - 1}')
    LIG = LIG[debut:fin]; y0 = y0[debut:fin]
    dref = C['d_si'] if C['type'] == 'SiCsI' else C['d1']
    # --- Z0, entier : étape 20 de RESULTATS.md ---
    # La suite des ordonnées à l'origine y0_k ∝ E(d ; Z0 + k) ne fixe Z0 que si la signature d'un décalage d'une unité dépasse
    # les biais lisses en Z (A supposé, tables d'arrêt, extrapolation en x = 0). Une fois le gain absorbé, cette signature
    # tombe sous ~1,5 % dès que la carte commence vers Z ≈ 7 (0,5 % vers Z ≈ 13) : il faut alors une ancre entière.
    g_connu = C['gains_axes'][1] if C.get('gains_axes') else C.get('gain_DeltaE')
    plage = [Z0_ for Z0_ in range(C['Zmin'], C['Zmax'] - int(kidx[-1]))]
    def ecarts_suite(Z0_, deg=0, g_=None):
        """ln y0 − ln E(d ; Z0 + k) : gain imposé g_, ou gain libre et tendance polynomiale de degré deg en ln Z."""
        Zs_ = Z0_ + kidx
        r_ = np.log(y0) - np.log([energie(int(Z), int(round(A_EAL(Z))), dref) for Z in Zs_])
        if g_ is not None:
            return r_ + np.log(g_)
        B_ = np.vander(np.log(Zs_), deg + 1)
        return r_ - B_ @ np.linalg.lstsq(B_, r_, rcond=None)[0]
    rms_s = lambda r_: float(np.sqrt(np.mean(r_ ** 2)))
    Z0_suite = {deg: min(plage, key=lambda Z0_: rms_s(ecarts_suite(Z0_, deg))) for deg in (0, 1, 2)}
    cands = {'suite des lignes, gain libre': Z0_suite[0], '+ tendance en ln Z': Z0_suite[1], '+ tendance quadratique en ln Z': Z0_suite[2]}
    # gain connu : il ne tranche que si les voisins Z0 ± 1 s'écartent de plus que l'écart d'échelle absolue entre tables
    # d'arrêt et calibration publiée (8 %, mesuré sur Carboni à l'étape 20)
    ECHELLE_ABS = 0.08
    decisif_g = False
    if g_connu:
        Z0_g = min(plage, key=lambda Z0_: rms_s(ecarts_suite(Z0_, g_=g_connu)))
        voisins = [rms_s(ecarts_suite(Z0_, g_=g_connu)) for Z0_ in (Z0_g - 1, Z0_g + 1) if Z0_ in plage]
        decisif_g = bool(voisins) and min(voisins) - rms_s(ecarts_suite(Z0_g, g_=g_connu)) > ECHELLE_ABS
        cands['gain connu'] = Z0_g
    # ancre faisceau : la ligne de loin la plus intense (quasi-élastique) porte le Z du projectile, connu de l'expérience
    mus_l = np.array([l_['mu'] for l_ in LIG]); demi_l = 0.35 * np.gradient(mus_l)
    I_l = np.array([w[np.abs(u - m_) < d_].sum() for m_, d_ in zip(mus_l, demi_l)])
    kk_ = np.arange(len(I_l)); ok_ = I_l > 0; deg_t = int(min(3, ok_.sum() - 2))
    tend_ = np.exp(np.polyval(np.polyfit(kk_[ok_], np.log(I_l[ok_]), deg_t), kk_))
    i_f = int(np.argmax(I_l / tend_)); ok_[i_f] = False         # tendance refaite sans la ligne candidate
    tend_ = np.exp(np.polyval(np.polyfit(kk_[ok_], np.log(I_l[ok_]), deg_t), kk_)); exces_f = float(I_l[i_f] / tend_[i_f])
    Z0_f = int(C['faisceau'] - kidx[i_f]) if C.get('faisceau') and exces_f >= 3 and (C['faisceau'] - kidx[i_f]) in plage else None
    if C['type'] == 'SiSi':
        # modèle direct (étape 14) : lignes CATIMA passées par la même chaîne ; gains estimés au Z0 de la suite, gain libre
        Zc_ = Z0_suite[0] + kidx
        pente0 = np.array([l_['y_fin'] / l_['x_fin'] for l_ in LIG]); p0_ = np.median(pente0[:max(4, len(pente0) // 3)])
        fin0 = [i_ for i_, p_ in enumerate(pente0) if abs(p_ / p0_ - 1) < 0.08]
        # v3 : garde du punch-through — au moins 3 lignes, dont les fins suivent E(d₂ ; Z, A) des tables à 3 % près (rms en ln,
        # indépendant du gain). Sinon le modèle direct, qui suppose ces fins au punch-through, n'est pas un estimateur valable.
        rr0_ = (np.log([LIG[i_]['x_fin'] for i_ in fin0]) - np.log([energie(int(Zc_[i_]), int(round(A_EAL(Zc_[i_]))), C['d2']) for i_ in fin0])
                if fin0 else np.array([]))
        garde0 = len(fin0) >= 3 and float(np.std(rr0_)) < DISP_PT
        g_suite = float(np.exp(-np.median(ecarts_suite(Z0_suite[0], g_=1.0))))
        gx_e, gy_e = C['gains_axes'] if C['gains_axes'] else (
            float(np.median([energie(int(Zc_[i_]), int(round(A_EAL(Zc_[i_]))), C['d2']) / LIG[i_]['x_fin'] for i_ in fin0])), g_suite)
        def y0_direct(Zv):
            A_ = int(round(A_EAL(Zv))); Ept = energie(Zv, A_, C['d2']); xs_ = np.linspace(0.02, 1, 120) * Ept
            uu_ = redresse(xs_ / gx_e, perte(Zv, A_, xs_, C['d1']) / gy_e, TH, cmax=3 * C['umax'])
            return gy_e * courbe(np.array([0.0]), np.median(uu_), TH)[0]
        best2 = None; rms_direct = {}
        for Z0_ in ([z_ for z_ in range(Z0_suite[0] - 3, Z0_suite[0] + 4) if z_ in plage] if garde0 or C['gains_axes'] else []):
            E_ = np.array([y0_direct(int(Z0_ + k_)) for k_ in kidx])
            g_ = g_connu if g_connu else np.exp(np.median(np.log(E_) - np.log(y0)))
            r_ = np.sqrt(np.mean((np.log(g_ * y0) - np.log(E_)) ** 2)); rms_direct[Z0_] = float(r_)
            if best2 is None or r_ < best2[0]:
                best2 = (r_, Z0_, g_)
        RESULTAT['Z0_classique'] = int(Z0_suite[0])
        if best2 is not None:
            cands['modèle direct'] = int(best2[1]); RESULTAT['Z0_modele_direct'] = int(best2[1])
        RESULTAT['garde_punch_through_Z0'] = dict(lignes=len(fin0), dispersion=round(float(np.std(rr0_)), 4) if len(fin0) else None,
                                                  valide=bool(garde0))
    consensus = len(set(cands.values())) == 1
    # v3 : postérieure sur Z0. Chaque estimateur donne une vraisemblance profilée L(Z0) ∝ (rms² + σ0²)^(−n/(2T)) ; leurs
    # postérieures normalisées sont moyennées (poids égaux) ; la largeur d'ambiguïté déclarée est celle de l'ensemble à 95 %.
    tables_ = {f'deg{dg_}': np.array([rms_s(ecarts_suite(z_, dg_)) for z_ in plage]) for dg_ in (0, 1, 2)}
    if g_connu:
        tables_['gain'] = np.array([rms_s(ecarts_suite(z_, g_=g_connu)) for z_ in plage])
    if C['type'] == 'SiSi' and rms_direct:
        tables_['direct'] = np.array([rms_direct.get(z_, np.nan) for z_ in plage])
    def posterieure(T_):
        P_ = np.zeros(len(plage))
        for r_ in tables_.values():
            lg_ = np.where(np.isfinite(r_), -(len(y0) / (2 * T_)) * np.log(r_ ** 2 + SIG0_POST ** 2), -np.inf)
            p_ = np.exp(lg_ - np.max(lg_)); P_ += p_ / p_.sum()
        return P_ / P_.sum()
    P_z = posterieure(T_POST); o_z = np.argsort(-P_z)
    ens95 = [int(plage[i_]) for i_ in o_z[:int(np.searchsorted(np.cumsum(P_z[o_z]), 0.95)) + 1]]
    # v2 : une ancre faisceau qui contredit l'accord de tous les estimateurs de plus d'une unité est écartée (banc d'essais :
    # sans projectile, la ligne He de la carte Ar+Sn, la plus intense, était prise pour l'Ar)
    ancre_rejetee = None
    if Z0_f is not None and consensus and abs(Z0_f - Z0_suite[0]) > 1:
        ancre_rejetee, Z0_f = int(Z0_f), None
    # v7a : l'ancre faisceau n'est plus décisive. Banc simulé (étape 50) : la ligne la plus intense porte rarement le Z du
    # projectile (le quasi-projectile culmine sous Z_p), d'où 30 erreurs silencieuses sur 44 essais ancrés. Son Z est
    # gardé comme indice ; Z0 vient de la postérieure.
    indice_faisceau = None if Z0_f is None else int(Z0_f)
    Z0_f = None
    if Z0_f is not None:
        Z0, methode = Z0_f, f'ancre faisceau (Z = {C["faisceau"]} sur la ligne la plus intense, {exces_f:.1f} fois la tendance)'
    elif C.get('ancre_bas'):
        Z0, methode = int(C['ancre_bas']), f'ancre de comptage (la ligne la plus basse est Z = {C["ancre_bas"]})'
    elif g_connu and decisif_g:
        Z0, methode = cands['gain connu'], 'gain connu, décisif'
    else:
        # v3 : sans ancre, Z0 vient de la suite des lignes (gain connu s'il existe) ; la largeur déclarée est celle de
        # l'ensemble à 95 % de la postérieure, au moins ±1 en Si–CsI (seuil de lumière)
        Z0 = cands['gain connu'] if g_connu else Z0_suite[0]
        amb_k = int(max(abs(z_ - Z0) for z_ in ens95 + [Z0]))
        if C['type'] == 'SiCsI':
            amb_k = max(amb_k, 1)
        methode = (f'suite des lignes — **Z0 ambigu à ±{amb_k}** (ensemble à 95 % de la postérieure'
                   + (', Si–CsI sans ancre' if C['type'] == 'SiCsI' else '') + ')' if amb_k else
                   'suite des lignes (postérieure à 95 % sur un seul Z0)') + (
            f' ; ancre faisceau écartée (elle donnait Z0 = {ancre_rejetee})' if ancre_rejetee is not None else '') + (
            f' ; indice faisceau (non décisif) : Z0 = {indice_faisceau}' if indice_faisceau is not None else '')
    g_id = g_connu if g_connu else float(np.exp(-np.median(ecarts_suite(Z0, g_=1.0))))
    rms_id = rms_s(ecarts_suite(Z0, g_=g_id))
    amb_k = amb_k if 'ambigu' in methode else 0
    RESULTAT['identification'] = dict(Z0=int(Z0), methode=methode, consensus=consensus, ambiguite=amb_k, candidats={k_: int(v_) for k_, v_ in cands.items()},
                                      indice_faisceau=indice_faisceau,
                                      ligne_la_plus_intense=int(Z0 + kidx[i_f]), exces_ligne_la_plus_intense=round(exces_f, 2),
                                      gain_connu_decisif=decisif_g if g_connu else None, ensemble95=ens95,
                                      posterieure=dict(plage=[int(z_) for z_ in plage], n=int(len(y0)),
                                                       tables={k_: [None if not np.isfinite(v_) else round(float(v_), 6) for v_ in r_] for k_, r_ in tables_.items()}))
    lig_id = [f'- **Premier Z = {Z0}**, par {methode}.',
              '- Estimateurs de Z0 : ' + ' ; '.join(f'{k_} → {v_}' for k_, v_ in cands.items()) + (' (accord).' if consensus else ' (**désaccord**).'),
              f'- Ligne la plus intense : Z = {Z0 + kidx[i_f]} ({exces_f:.1f} fois la tendance des intensités)'
              + (f' ; projectile : Z = {C["faisceau"]}.' if C.get('faisceau') else '.')]
    for l_, k_ in zip(LIG, kidx):
        l_['Z'] = Z0 + int(k_); l_['A'] = int(round(A_EAL(l_['Z'])))
else:
    for l_ in LIG:
        l_['n'] = int((np.abs(u - l_['mu']) < 0.15 * dmu).sum())
    nmax = max(l_['n'] for l_ in LIG); mu_max = max(LIG, key=lambda l_: l_['n'])['mu']
    # lignes faibles : sous la ligne la plus peuplée, ce sont des structures de l'origine, écartées sous 2 % ; au-dessus,
    # ce sont des isotopes rares (v2 : gardés dès 20 cases ; la v1 les écartait aussi, dont le Li de CSHINE Si–CsI)
    LIG = sorted([l_ for l_ in LIG if l_['n'] >= 0.02 * nmax or (l_['mu'] > mu_max and l_['n'] >= 20)], key=lambda l_: l_['mu'])
    y0 = np.array([l_['y0'] for l_ in LIG])
    # candidats : liste imposée (anciennes cartes) ou tous les noyaux liés jusqu'à Zmax_iso, sans rien supposer de la réaction
    dref = C['d_si'] if C['type'] == 'SiCsI' else C['d1']
    cand = C.get('candidats') or [(Z, A) for Z in range(1, C.get('Zmax_iso', 4) + 1) for A in NOYAUX_LIES[Z]]
    cand = sorted([za for za in cand if existe(*za)], key=lambda za: energie(za[0], za[1], dref))
    if C['type'] == 'SiCsI':
        # en Si–CsI, l'ordonnée à l'origine (lumière nulle) est biaisée par le seuil de lumière du CsI, différemment pour
        # chaque élément (−12 % pour He sur CSHINE). v4 (étape 40) : la v3 nommait groupe par groupe sans deuxième solution,
        # et se trompait sans le dire (banc isotopique). On nomme maintenant toute la carte d'un coup (nommage_sicsi.py) :
        # un biais par élément, qui varie d'un élément au suivant selon un a priori mesuré sur les autres cartes Si–CsI ;
        # gain ΔE connu s'il existe ; chaque ligne a ses noms plausibles (solutions à moins de Δχ² = 6). Garde : une ligne
        # dont l'ordonnée à l'origine tombe sous 90 % du ΔE le plus haut observé sur elle n'est pas nommée.
        g_connu = C['gains_axes'][1] if C.get('gains_axes') else C.get('gain_DeltaE')
        garde_y0 = garde_origine(y, w, u, [l_['mu'] for l_ in LIG], y0)
        ok_y0 = np.array([g_[0] for g_ in garde_y0])
        assert np.all(np.diff(y0[ok_y0]) > 0), 'ordonnées à l\'origine non croissantes'
        iso_ = {Z: [a for z, a in cand if z == Z] for Z in sorted({z for z, _ in cand})}
        V4 = nomme_sicsi(y0[ok_y0], iso_, {za: np.log(energie(*za, dref)) for za in cand},
                         {Z: min(iso_[Z], key=lambda a: abs(a - A_EAL(Z))) for Z in iso_}, seuil=DCHI2_ISO, gain=g_connu)
        it_ = iter(V4['attribution'])
        att = [next(it_) if o_ else None for o_ in ok_y0]
        meilleure = dict(attribution=att, gain=float(np.median([energie(*za, dref) / v for za, v in zip(att, y0) if za])), rms=float('nan'),
                         cout=float('nan'), lignes_sans_noyau=int(sum(a is None for a in att)))
        seconde = None
        RESULTAT['identification_v4'] = dict(
            gain_connu=g_connu, sig_r=round(V4['sig_r'], 4), sig_delta=SIG_DELTA, solutions=V4['solutions'], classement=V4['classement'],
            lignes=[dict(y0=round(float(v_), 2), dE_max_observe=round(q_, 2), origine_valide=o_) for v_, (o_, q_) in zip(y0, garde_y0)])
        it_ = iter(V4['lignes'])
        for d_, (o_, _) in zip(RESULTAT['identification_v4']['lignes'], garde_y0):
            if o_:
                l4_ = next(it_)
                d_.update(nom=[int(l4_['nom'][0]), int(l4_['nom'][1])], ferme=bool(l4_['ferme']), A_mesure=bool(l4_['A_mesure']),
                          plausibles=[[int(z_), int(a_)] for z_, a_ in l4_['plausibles']])
        print('v4 Si–CsI :', V4['classement'][:2], 'σ_r', round(V4['sig_r'], 4), '; origines rejetées :', int((~ok_y0).sum()))
    else:
        meilleure, seconde = appariement_ordonne(y0, cand, dref)
    passe1 = [None if z is None else f'{z[1]}{ELEMENTS[z[0]]}' for z in meilleure['attribution']]; g_passe1 = meilleure['gain']
    if C['type'] == 'SiSi':
        # passe 2, modèle direct : l'ordonnée à l'origine extrapolée en x = 0 porte un biais qui dépend de la ligne (étape 14).
        # On compare donc des positions u : chaque noyau candidat est une ligne CATIMA passée par la même fonction. Les
        # gains (g_E, g_Δ) sont d'abord ajustés sur les lignes H et He de la passe 1 (motifs p/d/t et ³He/⁴He/⁶He, sans
        # ambiguïté) ; l'échelle commune reste libre dans l'appariement.
        mus_l = np.array([l_['mu'] for l_ in LIG])
        def u_pred(Z, A, gx, gy):
            Ept = energie(Z, A, C['d2']); xs = np.linspace(0.15, 0.85, 30) * Ept
            return float(np.median(redresse(xs / gx, perte(Z, A, xs, C['d1']) / gy, TH, cmax=3 * C['umax'])))
        legers = [(i_, z) for i_, z in enumerate(meilleure['attribution']) if z and z[0] <= 2]
        g0 = C['gains_axes'] if C.get('gains_axes') else (meilleure['gain'], meilleure['gain'])
        # gains bornés à un facteur 3 autour de la première passe : avec quatre lignes légères, le rapport g_E/g_Δ est mal contraint
        sg = least_squares(lambda p: [np.log(mus_l[i_]) - np.log(u_pred(z[0], z[1], np.exp(p[0]), np.exp(p[1]))) for i_, z in legers],
                           np.log(g0), diff_step=1e-3, bounds=(np.log(g0) - np.log(3), np.log(g0) + np.log(3)))
        gx_m, gy_m = np.exp(sg.x)
        lU = np.log([u_pred(Z, A, gx_m, gy_m) for Z, A in cand]); o_ = np.argsort(lU)
        cand_u = [cand[k_] for k_ in o_]
        meilleure, seconde = appariement_ordonne(mus_l, cand_u, dref, lE=lU[o_])
        # le « gain » de cette passe est l'échelle commune entre u observé et u prédit, pas un gain en MeV par canal (les gains
        # du modèle direct, ajustés sur quelques lignes légères, sont dégénérés) : on garde le gain ΔE de la passe 1
        for sol_ in (meilleure, seconde):
            if sol_ is not None:
                sol_['echelle_u'] = sol_['gain']; sol_['gain'] = g_passe1
        RESULTAT['identification_passe1'] = passe1
        RESULTAT['gains_modele_direct_legers'] = [float(gx_m), float(gy_m)]
        print(f'modèle direct : gains ajustés sur H et He g_E = {gx_m:.4g}, g_Δ = {gy_m:.4g}')
    rms_id, g_id = meilleure['rms'], meilleure['gain']
    for l_, za in zip(LIG, meilleure['attribution']):
        l_['Z'], l_['A'] = za if za else (0, 0)
    # v2 : noms déclarés ambigus quand la deuxième solution d'appariement coûte moins de deux fois la meilleure (banc d'essais :
    # les appariements faux avaient un rapport de 1,0 à 1,7 ; les justes, de 1,6 à 200)
    marge_iso = (seconde['cout'] / max(meilleure['cout'], 1e-12)) if seconde is not None else float('inf')
    # v3 : Δχ² = n (coût₂/coût₁ − 1), la variance des écarts étant estimée par la meilleure solution ; ambigu si Δχ² < 6
    dchi2_iso = len(LIG) * (marge_iso - 1) if np.isfinite(marge_iso) else float('inf')
    meth_iso = 'appariement ordonné aux noyaux liés (gain libre)' + (
        f' — **noms ambigus** (deuxième solution à Δχ² = {dchi2_iso:.1f})' if dchi2_iso < DCHI2_ISO else '')
    if C['type'] == 'SiCsI':
        dchi2_iso = V4['dchi2']; l4_ = RESULTAT['identification_v4']['lignes']
        n_amb = sum(1 for d_ in l4_ if d_['origine_valide'] and not d_['ferme']); n_rej = sum(1 for d_ in l4_ if not d_['origine_valide'])
        meth_iso = ('nommage global v4 (biais de lumière par élément, ' + ('gain ΔE connu' if g_connu else 'gain libre') + ')'
                    + (f' — **noms ambigus** (deuxième solution à Δχ² = {dchi2_iso:.1f} ; {n_amb} ligne(s) sur '
                       f'{len(l4_) - n_rej} sans nom unique)' if dchi2_iso < DCHI2_ISO else '')
                    + (f' — {n_rej} ligne(s) non nommée(s) : ordonnée à l\'origine sous le ΔE observé' if n_rej else ''))
    RESULTAT['identification'] = dict(methode=meth_iso, marge=round(float(min(marge_iso, 1e6)), 3), dchi2=round(float(min(dchi2_iso, 1e6)), 2), candidats=len(cand), rms=round(rms_id, 4),
                                      lignes_sans_noyau=meilleure['lignes_sans_noyau'],
                                      seconde=None if seconde is None else dict(rms=round(seconde['rms'], 4), cout=round(seconde['cout'], 4),
                                                                                 attribution=[None if z is None else f'{z[1]}{ELEMENTS[z[0]]}' for z in seconde['attribution']]),
                                      cout=round(meilleure['cout'], 4))
    print('appariement ordonné : ', [None if z is None else f'{z[1]}{ELEMENTS[z[0]]}' for z in meilleure['attribution']],
          f'rms {rms_id:.4f}, coût {meilleure["cout"]:.4f} ; seconde : coût {seconde["cout"] if seconde else float("nan"):.4f}')
    LIG = [l_ for l_ in LIG if l_['Z'] > 0]
RESULTAT['gain_identification'] = g_id; RESULTAT['Zmax_ident'] = max(l_['Z'] for l_ in LIG)
lig8 = [f'- Identification sans gain (rapports des ordonnées à l\'origine comparés à CATIMA) : rms {rms_id * 100:.1f} %, '
        f'gain de l\'axe ΔE trouvé = {g_id:.4g} MeV par unité d\'axe.',
        '- Lignes : ' + ', '.join(etiquette(l_['Z'], l_['A']) for l_ in LIG) + '.'] + (lig_id if C['mode'] == 'Z' else [])
fig, ax = plt.subplots(1, 2, figsize=(22, 8))
if C['type'] == 'SiSi':
    D1, D2 = C['d1'], C['d2']
    pente = np.array([l_['y_fin'] / l_['x_fin'] for l_ in LIG])
    if C['mode'] == 'isotopes':
        p_ref = np.median(pente[[l_['Z'] == 1 for l_ in LIG]])
    else:
        # les fins au punch-through sont alignées sur une droite issue de l'origine : on prend le plus grand groupe de lignes
        # de rapport y_fin/x_fin cohérent (à 8 %). Les lignes qui s'arrêtent avant (spectre épuisé) ou les plus légères
        # (branches de retour) n'en font pas partie.
        groupe = [np.abs(pente / p_ - 1) < 0.08 for p_ in pente]
        p_ref = np.median(pente[max(groupe, key=lambda g_: g_.sum())])
    for l_, p_ in zip(LIG, pente):
        l_['punch'] = abs(p_ / p_ref - 1) < (0.15 if C['mode'] == 'isotopes' else 0.08)
    R = [l_ for l_ in LIG if l_['punch']]
    print('pentes y_fin/x_fin des lignes :', np.round(pente / p_ref, 2).tolist(), '→', len(R), 'lignes au punch-through')
    # v3 : garde du punch-through (voir DISP_PT) : sans elle, sur les cartes d'ions légers, des fins cinématiques étaient prises
    # pour des punch-through (étape 31)
    rr_pt = np.log([l_['x_fin'] for l_ in R]) - np.log([energie(l_['Z'], l_['A'], D2) for l_ in R]) if R else np.array([])
    garde_pt = len(R) >= 3 and float(np.std(rr_pt)) < DISP_PT
    RESULTAT['garde_punch_through'] = dict(lignes=len(R), dispersion=round(float(np.std(rr_pt)), 4) if len(R) else None, valide=bool(garde_pt))
    rap = np.array([l_['y0'] / l_['y_fin'] for l_ in R])
    d2s = sorted({0.8 * D1, D1, 1.33 * D1, D2, 2 * D1})
    pred = {d2: np.array([energie(l_['Z'], l_['A'], D1) / (energie(l_['Z'], l_['A'], D1 + d2) - energie(l_['Z'], l_['A'], d2)) for l_ in R]) for d2 in d2s}
    if not R:
        RESULTAT['calibration_sans_punch_through'] = True      # v2 : aucune fin de ligne exploitable, la chaîne continue
    def resid(p):
        gx, gy, d2 = p; out = []
        if not R:
            return np.zeros(3)
        for l_ in R:
            Z, A = l_['Z'], l_['A']; dEp = energie(Z, A, D1 + d2) - energie(Z, A, d2)
            out += [(gy * l_['y0'] - energie(Z, A, D1)) / energie(Z, A, D1), (gx * l_['x_fin'] - energie(Z, A, d2)) / energie(Z, A, d2), (gy * l_['y_fin'] - dEp) / dEp]
        return np.array(out)
    sa = least_squares(resid, [g_id, g_id, D2], bounds=([1e-6, 1e-6, 0.2 * min(D1, D2)], [100, 100, 10 * max(D1, D2)]))
    cov = np.linalg.pinv(sa.jac.T @ sa.jac) * np.mean(sa.fun ** 2)
    def resid_nom(p):
        if not R:
            return np.zeros(2)
        return np.concatenate([[(p[1] * l_['y0'] - energie(l_['Z'], l_['A'], D1)) / energie(l_['Z'], l_['A'], D1),
                                (p[0] * l_['x_fin'] - energie(l_['Z'], l_['A'], D2)) / energie(l_['Z'], l_['A'], D2)] for l_ in R])
    sn = least_squares(resid_nom, [g_id, g_id])
    GX, GY = C['gains_axes'] if C['gains_axes'] else tuple(sn.x)
    # test d'épaisseur par modèle direct (étape 14) : même chaîne de mesure appliquée à des lignes CATIMA parfaites
    # gains : imposés si les axes sont en MeV, sinon ceux de l'auto-calibration (le modèle direct dépend du rapport g_E/g_Δ :
    # 5 % sur ce rapport donnent ~6 % sur d₂ ; on l'affiche)
    GXd, GYd = C['gains_axes'] if C['gains_axes'] else (sa.x[0], sa.x[1])
    def d2_direct(gx_, gy_):
        out_ = []
        for l_, r_obs in zip(R, rap):
            try:
                out_.append(brentq(lambda d: np.log(r_obs / rapport_modele_direct(l_['Z'], l_['A'], D1, d, gx_, gy_, TH, 3 * C['umax'])), 0.2 * min(D1, D2), 15 * max(D1, D2)))
            except ValueError:
                pass
        return np.array(out_)
    # épaisseur ligne par ligne (pour les figures) : test naïf (rapport observé contre CATIMA) et modèle direct
    def d2_ligne(f_):
        try:
            return float(brentq(f_, 0.2 * min(D1, D2), 15 * max(D1, D2)))
        except ValueError:
            return float('nan')
    RESULTAT['epaisseur_par_ligne'] = [dict(Z=int(l_['Z']), A=int(l_['A']),
        classique=d2_ligne(lambda d: np.log(r_obs * (energie(l_['Z'], l_['A'], D1 + d) - energie(l_['Z'], l_['A'], d)) / energie(l_['Z'], l_['A'], D1))),
        modele_direct=d2_ligne(lambda d: np.log(r_obs / rapport_modele_direct(l_['Z'], l_['A'], D1, d, GXd, GYd, TH, 3 * C['umax']))))
        for l_, r_obs in zip(R, rap)]
    d2_dir = d2_direct(GXd, GYd); d2m = d2_dir.mean(); d2e = d2_dir.std() / np.sqrt(max(len(d2_dir) - 1, 1)) if len(d2_dir) > 1 else np.nan
    d2_sens = [float(d2_direct(GXd * f_, GYd).mean()) for f_ in (0.95, 1.05)]
    RESULTAT.update(d2_classique=f'{sa.x[2]:.0f} ± {np.sqrt(cov[2, 2]):.0f}', d2_sensibilite_gE_pm5pct=[round(v_) if np.isfinite(v_) else None for v_ in d2_sens])
    RESULTAT.update(d1=D1, d2_auto=f'{d2m:.0f} ± {d2e:.0f}' if garde_pt else 'non mesurable', rapport_d2d1=f'{d2m / D1:.3f}' if garde_pt else 'non mesurable',
                    d2_sans_garde=f'{d2m:.0f} ± {d2e:.0f}',
                    gains_nominaux=f'g_E = {sn.x[0]:.4g}, g_Δ = {sn.x[1]:.4g} MeV/u.a.', isotopes=', '.join(etiquette(l_['Z'], l_['A']) for l_ in LIG))
    lig8 += [f'- {len(R)} lignes finissent au punch-through : ' + ', '.join(etiquette(l_['Z'], l_['A']) for l_ in R) + '.',
             f'- Garde du punch-through (v3) : {"valide" if garde_pt else "**non valide** — épaisseur non mesurable"} '
             f'({len(R)} lignes, dispersion des fins autour de E(d₂) {np.std(rr_pt) * 100 if len(R) else float("nan"):.1f} %).',
             '- Test sans gain (rapport ΔE(0)/ΔE(punch-through) observé / prédit) : ' + ' ; '.join(f'{D1:.0f}/{d2:.0f} µm → {np.mean(rap / p_):.3f}' for d2, p_ in pred.items()) + '.',
             f'- Auto-calibration classique (d₁ = {D1:.0f} µm imposé, ordonnées extrapolées en x = 0) : g_E = {sa.x[0]:.4g}, g_Δ = {sa.x[1]:.4g}, d₂ = {sa.x[2]:.0f} ± {np.sqrt(cov[2, 2]):.0f} µm.',
             f'- **Test par modèle direct (étape 14) : d₂ = {d2m:.0f} ± {d2e:.0f} µm** sur {len(d2_dir)} lignes (référence {D2:.0f} µm), '
             f'avec les gains {"connus (axes en MeV)" if C["gains_axes"] else "de l\'auto-calibration"} g_E = {GXd:.4g}, g_Δ = {GYd:.4g}. '
             f'Il dépend du rapport des gains : g_E × 0,95 → {d2_sens[0]:.0f} µm, × 1,05 → {d2_sens[1]:.0f} µm'
             + ('.' if C['gains_axes'] else ' ; en unités arbitraires, ce rapport n\'est pas connu indépendamment, d\'où une incertitude de ~±15 %.'),
             f'- Calibration avec les épaisseurs de référence ({D1:.0f}/{D2:.0f} µm) : g_E = {sn.x[0]:.4g}, g_Δ = {sn.x[1]:.4g} (résidus {np.sqrt(np.mean(sn.fun ** 2)) * 100:.1f} %).',
             f'- Gains utilisés pour les énergies de l\'étape 9 : g_E = {GX:.4g}, g_Δ = {GY:.4g}' + (' (axes déjà en MeV).' if C['gains_axes'] else '.')]
    ax[0].plot(range(len(R)), rap, 'ko', label='observé')
    for d2, col in zip(pred, plt.cm.tab10(range(len(pred)))):
        ax[0].plot(range(len(R)), pred[d2], 'o-', ms=3, lw=0.8, color=col, label=f'prédit {D1:.0f}/{d2:.0f} µm')
    ax[0].set_xticks(range(len(R))); ax[0].set_xticklabels([etiquette(l_['Z'], l_['A']) for l_ in R], fontsize=7)
    ax[0].plot(range(len(R)), [rapport_modele_direct(l_['Z'], l_['A'], D1, d2m, GXd, GYd, TH, 3 * C['umax']) for l_ in R], 'k^', mfc='none', ms=8,
               label=f'modèle direct, d₂ = {d2m:.0f} µm')
    ax[0].set_ylabel('ΔE(0) / ΔE(punch-through)'); ax[0].legend(fontsize=7)
    ax[0].set_title(f'test d\'épaisseur sans gain : classique {sa.x[2]:.0f} µm, modèle direct {d2m:.0f} ± {d2e:.0f} µm')
    ax[1].scatter(GX * x, GY * y, c=w, s=1.2, marker='s', norm=NORM, cmap='Greys', lw=0)
    for l_ in LIG:
        Es = np.linspace(0.01, 1, 150) * energie(l_['Z'], l_['A'], D2); ax[1].plot(Es, perte(l_['Z'], l_['A'], Es, D1), 'r-', lw=0.5)
    ax[1].set_xlim(0, 1.02 * GX * x.max()); ax[1].set_ylim(0, 1.02 * GY * y.max()); ax[1].set_xlabel('E Si2 (MeV)'); ax[1].set_ylabel('ΔE Si1 (MeV)')
    ax[1].set_title('carte calibrée et lignes CATIMA')
else:
    DSI = C['d_si']; Eg = np.geomspace(0.5, 6000, 2500)
    # --- modèles de réponse lumineuse du CsI(Tl) ---
    # Horn : L = a1·[E − k·ln(1 + E/k)] + L0, k = a2·A·Z² (extinction de Birks intégrée)
    # Pârlog (type INDRA) : au-delà de E > A·eδ, une fraction a4 de l'énergie part en électrons δ peu éteints :
    #   L = a1·{E − k·ln(1 + E/k) + a4·k·ln[(E + k)/(A·eδ + k)]} + L0
    def lum(E, Z, A, p, modele):
        a1, a2 = p[0], max(p[1], 1e-9); k_ = a2 * A * Z ** 2; L0 = p[-1]
        out = E - k_ * np.log1p(E / k_)
        if modele == 'parlog':
            a4, ed = p[2], p[3]
            out = out + np.where(E > A * ed, a4 * k_ * np.log((E + k_) / (A * ed + k_)), 0.0)
        return a1 * out + L0
    def E_de_L(Lv, Z, A, p, modele):
        Lg = np.maximum.accumulate(lum(Eg, Z, A, p, modele))
        return np.interp(Lv, Lg, Eg)
    # points des lignes (L, ΔE) et points empiriques (E déduite de ΔE par CATIMA, L)
    PL = []
    for l_ in LIG[1:]:
        xs_ = np.linspace(0.05, 0.97, 30) * l_['x_fin']
        PL += [(l_['Z'], l_['A'], xv, dv) for xv, dv in zip(xs_, courbe_c(xs_, l_['mu'], TH, CHAMP) * g_id)]
    PL = np.array(PL)
    cb_cache = {}
    def E_emp(Z, A, dE):
        if (Z, A) not in cb_cache:
            cb_cache[(Z, A)] = perte(Z, A, Eg, DSI)
        cb = cb_cache[(Z, A)]; return np.interp(dE, cb[::-1], Eg[::-1])
    # étape 14 : la lumière est aussi ajustée directement sur les crêtes (tranches dans les deux sens), bas des lignes compris ;
    # tous les ajustements sont jugés sur ces crêtes, qui sont les données
    mus8 = np.array([l_['mu'] for l_ in LIG]); xf8 = np.array([l_['x_fin'] for l_ in LIG])
    X8, Y8, K8, xr8 = cretes_deux_sens(x, y, w_brut, TH, mus8, xf8, DX, DY, C['larg'], C['prom'], 3 * C['umax'])
    m8 = K8 >= 1
    PL_cr = np.c_[[LIG[k]['Z'] for k in K8[m8]], [LIG[k]['A'] for k in K8[m8]], X8[m8], Y8[m8] * g_id]
    bas8 = xr8[m8] < 0.15
    o8 = np.argsort(PL_cr[:, 0], kind='stable'); PL_cr, bas8 = PL_cr[o8], bas8[o8]     # rangés par Z, comme les points de la fonction
    PL_fn = PL
    def esp_(PLx):
        return sorted(set(zip(PLx[:, 0].astype(int), PLx[:, 1].astype(int))))
    def res_A(p, modele, PLx):                  # approche A : écart en lumière sur les points empiriques
        return np.concatenate([lum(E_emp(Z, A, PLx[(PLx[:, 0] == Z) & (PLx[:, 1] == A), 3]), Z, A, p, modele) - PLx[(PLx[:, 0] == Z) & (PLx[:, 1] == A), 2]
                               for Z, A in esp_(PLx)])
    def res_B(p, modele, PLx):                  # approche B : écart en ΔE le long des lignes (en pixels)
        out = []
        for Z, A in esp_(PLx):
            m_ = (PLx[:, 0] == Z) & (PLx[:, 1] == A)
            E_ = E_de_L(PLx[m_, 2], Z, A, p, modele)
            out.append((perte(Z, A, np.maximum(E_, 1e-3), DSI) - PLx[m_, 3]) / DY)
        return np.concatenate(out)
    MOD = {'horn': ([5.0, 0.05, 0.0], [0.01, 1e-4, -2000], [200, 50, 2000]),
           'parlog': ([5.0, 0.05, 0.3, 2.5, 0.0], [0.01, 1e-4, 0.0, 0.3, -2000], [200, 50, 3.0, 20.0, 2000])}
    fits = {}; ECHECS_LUMIERE = []
    for source, PLx in (('fonction', PL_fn), ('crêtes', PL_cr)):
        for modele, (p0, lo, hi) in MOD.items():
            for approche, fres in (('A', res_A), ('B', res_B)):
                best_ = None
                for a2_ in (0.01, 0.05, 0.3):
                    q0 = list(p0); q0[1] = a2_
                    try:
                        s_ = least_squares(lambda p: fres(p, modele, PLx), q0, bounds=(lo, hi), x_scale='jac', max_nfev=150)
                    except Exception as err_:
                        ECHECS_LUMIERE.append(f'{source}/{modele}/{approche} : {type(err_).__name__} {err_}'[:160])
                        continue
                    if best_ is None or s_.cost < best_.cost:
                        best_ = s_
                if best_ is not None:
                    fits[(source, modele, approche)] = best_.x
    rms_ = lambda v: float(np.sqrt(np.mean(v ** 2)))
    qual = {k_: rms_(res_B(v, k_[1], PL_cr)) for k_, v in fits.items()}               # tout le monde jugé sur les crêtes
    qual_bas = {k_: rms_(res_B(v, k_[1], PL_cr[bas8])) if bas8.sum() > 5 else np.nan for k_, v in fits.items()}
    if not qual:
        raise RuntimeError('aucun ajustement de la lumière n\'a abouti : ' + ' | '.join(ECHECS_LUMIERE[:4]))
    meilleur = min(qual, key=qual.get); PLUM = fits[meilleur]; MODL = meilleur[1]
    PL = PL_cr if meilleur[0] == 'crêtes' else PL_fn
    especes = esp_(PL)
    RESULTAT.update(d_si=DSI, horn=f'{MODL} ({"points empiriques" if meilleur[2] == "A" else "ajustement direct des lignes"}, sur {"les crêtes" if meilleur[0] == "crêtes" else "la fonction"}) : '
                    + ', '.join(f'{n_} = {v:.3g}' for n_, v in zip(['a1', 'a2'] + (['a4', 'eδ (MeV/u)'] if MODL == 'parlog' else []) + ['L0'], PLUM))
                    + f' ; écart en ΔE sur les crêtes {qual[meilleur] * DY:.1f} MeV, au bas des lignes {qual_bas[meilleur] * DY:.1f} MeV')
    RESULTAT['lumiere_qualite'] = {' / '.join(k_): dict(crêtes_MeV=v * DY, bas_MeV=qual_bas[k_] * DY) for k_, v in qual.items()}
    lig8 += ['- Calibration de l\'axe ΔE : il est déjà en MeV ; le gain trouvé par l\'identification le confirme.',
             f'- Réponse lumineuse du CsI(Tl) — deux modèles × deux approches, ajustés soit sur les points de la fonction de redressement, '
             f'soit directement sur les crêtes ({len(PL_cr)} points, tranches dans les deux sens, bas des lignes compris). '
             'Tous sont jugés sur l\'écart en ΔE aux crêtes :',
             '  | ajusté sur | modèle | approche | écart rms en ΔE, toutes les crêtes (MeV) | au bas des lignes, x < 0,15·x_fin (MeV) |',
             '  |---|---|---|---|---|'] + \
            [f'  | {k_[0]} | {k_[1]} | {"A : points E déduits de ΔE" if k_[2] == "A" else "B : ajustement direct des lignes"} | {v * DY:.1f} | {qual_bas[k_] * DY:.1f} |'
             for k_, v in qual.items()] + \
            [f'- Retenu : **{RESULTAT["horn"]}**.']
    msk_ = [(PL[:, 0] == Z) & (PL[:, 1] == A) for Z, A in especes]          # une espèce = (Z, A) : plusieurs isotopes par Z en mode isotopes
    emp = np.c_[np.concatenate([PL[m_, 0] for m_ in msk_]), np.concatenate([PL[m_, 1] for m_ in msk_]),
                np.concatenate([E_emp(Z, A, PL[m_, 3]) for (Z, A), m_ in zip(especes, msk_)]), np.concatenate([PL[m_, 2] for m_ in msk_])]
    for Z in [5, 8, 12, 16, 20, 25, 30]:
        m_ = emp[:, 0] == Z
        if m_.any():
            col = plt.cm.viridis(Z / 32); A = int(emp[m_, 1][0]); E_ = np.linspace(0, emp[m_, 2].max(), 200)
            ax[0].plot(emp[m_, 2], emp[m_, 3], 'o', ms=3, color=col); ax[0].plot(E_, lum(E_, Z, A, PLUM, MODL), '-', color=col, label=f'Z = {Z}')
    ax[0].set_xlabel('énergie arrivée dans le CsI (MeV)'); ax[0].set_ylabel('lumière (u.a.)'); ax[0].legend(fontsize=7)
    ax[0].set_title(f'CsI : points empiriques (ΔE + CATIMA) et modèle retenu ({MODL}, approche {meilleur[1]})')
    for l_ in LIG[1::2]:
        Lx = np.linspace(0, l_['x_fin'], 100); E_ = E_de_L(Lx, l_['Z'], l_['A'], PLUM, MODL)
        ax[1].plot(Lx, courbe_c(Lx, l_['mu'], TH, CHAMP) * g_id, 'k-', lw=1); ax[1].plot(Lx, perte(l_['Z'], l_['A'], np.maximum(E_, 1e-3), DSI), 'r--', lw=1)
    ax[1].set_xlabel('lumière CsI (u.a.)'); ax[1].set_ylabel('ΔE Si1+Si2 (MeV)'); ax[1].set_title('lignes mesurées (noir) et calculées avec le modèle (rouge)')
f8 = sauve(fig, 'etape08_identification_calibration.png')
with open(os.path.join(RES, 'lignes_identifiees.csv'), 'w') as fh:
    fh.write('Z,element,A,u_ligne,DeltaE_origine,x_fin,y_fin\n')
    for l_ in LIG:
        fh.write(f"{l_['Z']},{ELEMENTS[l_['Z']]},{l_['A']},{l_['mu']:.1f},{l_['y0']:.1f},{l_['x_fin']:.1f},{l_['y_fin']:.1f}\n")
section('Étape 8 — Identification et calibration', lig8 + [f'- Tableau : `resultats/references/{nom}/lignes_identifiees.csv`.', f'- Figure : `{f8}`.'])

# =====================================================================================================================
# 9) identification et énergie de chaque pixel
mus = np.array([l_['mu'] for l_ in LIG])
sig_l = np.array([next((f_['sigma'] for f_ in FAMS if f_['a'] <= m_ < f_['b']), 0.12 * dmu) for m_ in mus])
dens = np.exp(-0.5 * ((u[:, None] - mus[None, :]) / sig_l[None, :]) ** 2) / sig_l[None, :]
kk = np.argmax(dens, 1); proba = dens[np.arange(len(u)), kk] / np.maximum(dens.sum(1), 1e-300)
proche = np.abs(u - mus[kk]) < 2.5 * sig_l[kk]
Zc = np.where(proche, np.array([l_['Z'] for l_ in LIG])[kk], 0); Ac = np.where(proche, np.array([l_['A'] for l_ in LIG])[kk], 0)
if C['type'] == 'SiSi':
    E2, dE1 = GX * x, GY * y; Etot = E2 + dE1
    colonnes = 'E_Si2_MeV,DeltaE_Si1_MeV'
else:
    dE1 = y * g_id; E2 = np.zeros_like(x)
    for Z in np.unique(Zc[Zc > 0]):
        m_ = Zc == Z; A = int(round(A_EAL(Z))) if C['mode'] == 'Z' else int(Ac[m_][0]); cb = perte(Z, A, Eg, DSI)
        E2[m_] = np.interp(dE1[m_], cb[::-1], Eg[::-1])
    Etot = E2 + dE1; colonnes = 'E_CsI_MeV,DeltaE_Si_MeV'
EA = np.where(Ac > 0, Etot / np.maximum(Ac, 1), np.nan)
with open(os.path.join(RES, 'identification_par_case.csv'), 'w') as fh:
    fh.write(f'x,y,poids,u,Z,element,A,probabilite,{colonnes},E_totale_MeV,E_par_nucleon_MeV_u\n')
    for i in range(len(x)):
        fh.write(f"{x[i]:.1f},{y[i]:.1f},{w[i]:.3g},{u[i]:.1f},{Zc[i]},{ELEMENTS[Zc[i]] if 0 < Zc[i] < len(ELEMENTS) else ''},{Ac[i]},{proba[i]:.3f},"
                 f"{E2[i]:.2f},{dE1[i]:.2f},{Etot[i]:.2f},{'' if Ac[i] == 0 else f'{EA[i]:.2f}'}\n")
frac = w[Zc > 0].sum() / w.sum()
fig, ax = plt.subplots(1, 3, figsize=(30, 9))
ax[0].scatter(E2[Zc > 0], dE1[Zc > 0], c=[plt.cm.tab20(z % 20) for z in Zc[Zc > 0]], s=1.2, marker='s', lw=0)
ax[0].set_xlabel(colonnes.split(',')[0].replace('_MeV', ' (MeV)')); ax[0].set_ylabel(colonnes.split(',')[1].replace('_MeV', ' (MeV)'))
ax[0].set_title('chaque pixel coloré par son Z identifié')
ax[1].scatter(x[Zc > 0], u[Zc > 0], c=[plt.cm.tab20(z % 20) for z in Zc[Zc > 0]], s=1.2, marker='s', lw=0)
ax[1].scatter(x[Zc == 0], u[Zc == 0], c='0.8', s=1, marker='s', lw=0)
for l_ in LIG:
    ax[1].text(1.01 * x.max(), l_['mu'], etiquette(l_['Z'], l_['A']), fontsize=7, va='center')
ax[1].set_xlim(0, 1.06 * x.max()); ax[1].set_ylim(0, 1.05 * mus.max()); ax[1].set_xlabel(C['xlab']); ax[1].set_ylabel('u')
ax[1].set_title('lignes droites finales (gris : non attribué)')
for Z in sorted(set(Zc[Zc > 0]))[::max(1, len(set(Zc[Zc > 0])) // 6)]:
    m_ = Zc == Z
    ax[2].hist(EA[m_][np.isfinite(EA[m_])], bins=60, weights=w[m_][np.isfinite(EA[m_])], histtype='step', label=etiquette(Z, int(np.median(Ac[m_]))))
ax[2].set_xlabel('E / A (MeV/nucléon)'); ax[2].set_ylabel('poids'); ax[2].legend(fontsize=8); ax[2].set_title('spectres en énergie par nucléon')
f9 = sauve(fig, 'etape09_identification_energies.png')
section('Étape 9 — Identification et énergie de chaque pixel', [f'- {frac * 100:.1f} % de l\'intensité est attribuée à une ligne identifiée (à moins de 2,5σ).',
        f'- Énergies : ' + ('E_Si2 = g_E·x, ΔE = g_Δ·y (gains de l\'étape 8).' if C['type'] == 'SiSi' else 'ΔE sur l\'axe (MeV), E_CsI déduite de ΔE par CATIMA pour le Z identifié.'),
        f'- Fichier : `resultats/references/{nom}/identification_par_case.csv` (une ligne par pixel).', f'- Figure : `{f9}`.'])
RESULTAT['fraction_attribuee'] = frac

# =====================================================================================================================
# 10) comparaison avec la littérature
lit = [(q, pub, str(RESULTAT.get(k_, '—')) if not isinstance(RESULTAT.get(k_), float) else f'{RESULTAT[k_]:.4g}') for q, pub, k_ in C['litterature']]
fig, a_ = plt.subplots(figsize=(18, 1.2 + 0.6 * len(lit))); a_.axis('off')
tb = a_.table(cellText=[[q, p_, m_] for q, p_, m_ in lit], colLabels=['grandeur', 'publié / annoncé', 'trouvé par la méthode'], loc='center', cellLoc='left')
tb.auto_set_font_size(False); tb.set_fontsize(11); tb.scale(1, 2)
a_.set_title(C['titre'], fontsize=11)
f10 = sauve(fig, 'etape10_comparaison_litterature.png')
section('Étape 10 — Comparaison avec la littérature', ['| grandeur | publié / annoncé | trouvé par la méthode |', '|---|---|---|'] +
        [f'| {q} | {p_} | {m_} |' for q, p_, m_ in lit] + [f'- Figure : `{f10}`.'])

# =====================================================================================================================
# 11) autres particules et structures
non = Zc == 0
lig11 = [f'- Intensité non attribuée : {(1 - frac) * 100:.1f} %.']
fig, ax = plt.subplots(1, 2, figsize=(24, 9))
for a_, sel, tt in [(ax[0], np.ones_like(non), 'toutes les données'), (ax[1], non, 'pixels non attribués à une ligne')]:
    a_.scatter(E2[sel], dE1[sel], c=w[sel], s=1.5 if tt.startswith('tout') else 3, marker='s', norm=NORM, cmap='Greys', lw=0)
    a_.set_title(tt)
if C['type'] == 'SiSi':
    D1, D2 = C['d1'], C['d2']
    def traversant(Z, A, fmax=8.0):
        E0 = np.linspace(1.0, fmax, 200) * energie(Z, A, D1 + D2); R0 = parcours(Z, A, E0)
        E1_ = energie(Z, A, R0 - D1); E2_ = energie(Z, A, np.maximum(R0 - D1 - D2, 1e-6)); return E1_ - E2_, E0 - E1_
    def arret(Z, A):
        E_ = np.linspace(1e-3, 1, 200) ** 2 * energie(Z, A, D2); return E_, perte(Z, A, E_, D1)
    lourds = sorted({(l_['Z'], l_['A']) for l_ in LIG})[:4]
    especes = [(za, etiquette(*za)) for za in lourds] + [((1, 'pi'), 'π±'), ((1, 'mu'), 'μ±')]
    E2n, dEn = E2[non], dE1[non]
    for (za, et), col in zip(especes, plt.cm.tab10(range(len(especes)))):
        for a_ in ax:
            if isinstance(za[1], int):
                lx, ly = traversant(*za); a_.plot(lx, ly, '--', color=col, lw=1.2, label=f'{et} traversant Si2')
            lx, ly = arret(*za); a_.plot(lx, ly, '-', color=col, lw=1.0, label=f'{et} arrêté dans Si2' if not isinstance(za[1], int) else None)
        lx, ly = traversant(*za) if isinstance(za[1], int) else arret(*za)
        d_ = np.min(((E2n[:, None] - lx[None, :]) / (GX * DX)) ** 2 + ((dEn[:, None] - ly[None, :]) / (GY * DY)) ** 2, axis=1) if len(E2n) else np.array([])
        lig11.append(f'- {et} ({"branche de retour, ion traversant Si2" if isinstance(za[1], int) else "ion arrêté dans Si2"}) : '
                     f'{w[non][d_ <= 1].sum() / max(w[non].sum(), 1e-9) * 100:.1f} % de l\'intensité non attribuée le long du lieu.')
    ax[1].legend(fontsize=7, ncol=2)
else:
    lig11.append('- Si–CsI : 10 cm de CsI arrêtent tous ces ions (pas de branche de retour). Le non attribué correspond aux zones '
                 'entre les lignes et aux bords masqués par les médaillons.')
for a_ in ax:
    a_.set_xlim(0, np.percentile(E2, 99.9) * 1.02); a_.set_ylim(0, np.percentile(dE1, 99.9) * 1.02)
    a_.set_xlabel(colonnes.split(',')[0].replace('_MeV', ' (MeV)')); a_.set_ylabel(colonnes.split(',')[1].replace('_MeV', ' (MeV)'))
f11 = sauve(fig, 'etape11_autres_particules.png')
lig11.append('- Les électrons (~0,1 MeV dans le ΔE) et les γ (neutres) ne laissent pas de trace dans une telle carte ; les π et K sont '
             'hors d\'atteinte ou indiscernables à ces énergies (voir l\'étape 11 de data.csv).')
section('Étape 11 — Autres particules et structures', lig11 + [f'- Figure : `{f11}`.'])

open(os.path.join(RES, 'JOURNAL.md'), 'w').write(''.join(J))
json.dump({k_: (v if not isinstance(v, (np.floating, np.integer)) else float(v)) for k_, v in RESULTAT.items()},
          open(os.path.join(RES, 'resultats.json'), 'w'), indent=1, default=str)
print(f'{nom} : 11 étapes terminées → {FIG}')
