"""Banc simulé — fait passer la chaîne v4 gelée sur une carte simulée, comme execute_chaine.py le fait pour le banc :
le code de onze_etapes.py est exécuté tel quel, la seule différence étant l'entrée ajoutée au dictionnaire CARTES.

La configuration est bâtie à partir de la seule fiche « annoncée » de la carte (<carte>.annonce.json : type, mode,
épaisseurs nominales, projectile si sa tache est visible) ; la vérité n'est pas lue. Les autres réglages viennent d'une
carte réelle de même type, purgée de tout ce qui lui est propre ; la lecture est la règle mécanique de la chaîne.
Usage : python lance_chaine.py <carte>   →   resultats/references/simulation/<carte>/"""
import os
import sys
import json

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
CODE = os.path.join(RACINE, 'scripts', 'references', 'onze_etapes.py')
MODELES = {('SiSi', 'Z'): 'spider_fig4_fazia_sisi_krsn', ('SiSi', 'isotopes'): 'cshine_sisi',
           ('SiCsI', 'Z'): 'spider_fig2_indra_sicsi', ('SiCsI', 'isotopes'): 'cshine_sicsi'}
PROPRES = ('faisceau', 'gains_auteurs', 'gain_DeltaE', 'gain_DeltaE_auteurs', 'ancre_bas', 'maths_seulement', 'candidats',
           'umin', 'lissage_u', 'xmax', 'injection', 'litterature', 'image', 'titre', 'xlab', 'ylab', 'Zmax_iso', 'd1', 'd2', 'd_si')

if __name__ == '__main__':
    carte = sys.argv[1]
    a = json.load(open(os.path.join(RACINE, 'donnees', 'simulation', carte + '.annonce.json')))
    src = open(CODE).read(); coupe = src.index("nom = sys.argv[1] if len(sys.argv) > 1")
    nom = 'simulation/' + carte
    os.makedirs(os.path.join(RACINE, 'scripts', 'cache', 'references', 'simulation'), exist_ok=True)
    sys.argv = [CODE, nom]; sys.path.insert(0, os.path.dirname(CODE)); sys.path.insert(0, os.path.dirname(os.path.dirname(CODE)))
    os.chdir(os.path.dirname(CODE))
    g = {'__name__': '__main__', '__file__': CODE}
    exec(compile(src[:coupe], CODE, 'exec'), g)
    conf = {k: v for k, v in g['CARTES'][MODELES[(a['type'], a['mode'])]].items() if k not in PROPRES}
    conf.update(fichier=f"../simulation/{carte}.csv", type=a['type'], mode=a['mode'], gains_axes=None, decalages=True,
                titre=f'Carte simulée {carte}', xlab='E (canal)' if a['type'] == 'SiSi' else 'lumière (canal)', ylab='ΔE (canal)',
                image=f'donnees/simulation/{carte}.png',
                litterature=[('épaisseurs annoncées (µm)', f"{a['d1']:.0f} / {a['d2']:.0f}" if a['d2'] else f"{a['d1']:.0f}",
                              'd2_auto' if a['type'] == 'SiSi' else 'd_si')])     # tableau d'affichage de l'étape 10 : rien de la vérité
    if a['type'] == 'SiSi':
        conf.update(d1=a['d1'], d2=a['d2'])
    else:
        conf.update(d_si=a['d1'])
    if a['faisceau']:
        conf['faisceau'] = a['faisceau']
    if a['mode'] == 'isotopes':
        conf['Zmax_iso'] = a['Zmax_iso']
    g['CARTES'][nom] = conf
    exec(compile(src[coupe:], CODE, 'exec'), g)
