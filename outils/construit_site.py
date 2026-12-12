"""Écrit docs/app/moteur.zip : le moteur et la couche d'appel, pour le calcul dans le navigateur (GitHub Pages).
Le serveur local (python -m dee_id app) fabrique la même archive à la volée. Usage : python outils/construit_site.py"""
import os, sys, shutil
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, D)
from dee_id.__main__ import archive_moteur
z = archive_moteur(); open(os.path.join(D, 'docs', 'app', 'moteur.zip'), 'wb').write(z)
os.makedirs(os.path.join(D, 'docs', 'exemples'), exist_ok=True)
for f in os.listdir(os.path.join(D, 'exemples')):
    if f.endswith(('.csv', '.json')):
        shutil.copy2(os.path.join(D, 'exemples', f), os.path.join(D, 'docs', 'exemples', f))
import re, time
VERSION_SITE = time.strftime('%Y%m%d%H%M%S')                 # change à chaque construction : le navigateur recharge les fichiers au lieu de garder les anciens
json_v = os.path.join(D, 'docs', 'app', 'version.json'); open(json_v, 'w').write('{"v": "%s"}\n' % VERSION_SITE)      # lu par le serveur local : l'app sait si elle est périmée
for page in ('docs/index.html', 'docs/histoire.html', 'docs/app/index.html'):
    f = os.path.join(D, page)
    if os.path.exists(f):
        h = open(f, encoding='utf-8').read()
        h2 = re.sub(r'((?:src|href)="(?:\.\./)?(?:app\.js|diagnostic\.js|i18n-app\.js|i18n\.js|i18n-histoire\.js|style\.css))(?:\?v=\d+)?"', r'\1?v=' + VERSION_SITE + '"', h)
        h2 = re.sub(r'<meta name="cordeau-version" content="[^"]*">', '<meta name="cordeau-version" content="' + VERSION_SITE + '">', h2)
        if h2 != h:
            open(f, 'w', encoding='utf-8').write(h2)
print('docs/app/moteur.zip : %.1f Mo ; exemples copiés dans docs/exemples' % (len(z) / 1e6))
