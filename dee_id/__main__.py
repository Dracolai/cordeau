"""Ligne de commande.

    cordeau lit carte.csv   (ou : python -m dee_id lit …)
    python -m dee_id lit carte.csv --type SiSi --d1 300 --d2 500 [--etiquette x,y,Z ...] [--sortie dossier]
    python -m dee_id lot cartes/*.csv --type SiSi --d1 300 --d2 500 [--sortie dossier]
    python -m dee_id app [--port 8765]

« lit » fait passer la chaîne sur une carte et écrit les lignes nommées ; « app » ouvre l'application dans le navigateur,
le calcul étant fait sur cette machine (rien n'est envoyé ailleurs)."""
import os, sys, io, json, argparse, hashlib, tempfile, zipfile, threading, webbrowser
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from . import moteur as M

DEPOT = os.path.dirname(M.ICI)
SITE, EXEMPLES = M.SITE, M.EXEMPLES


def archive_moteur():
    """Le moteur et la couche d'appel en une archive, pour le calcul dans le navigateur (même contenu que le dépôt)."""
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        for base, nom in ((M.MOTEUR, 'moteur'), (M.ICI, 'dee_id')):
            for d, _, fs in os.walk(base):
                rel = os.path.relpath(d, base)
                if '__pycache__' in d or rel.split(os.sep)[0] in ('_moteur', '_site', '_exemples'):
                    continue
                for f in sorted(fs):
                    if f.endswith(('.py', '.npz', '.sha256', '.md')):
                        p = os.path.join(d, f); z.write(p, os.path.join(nom, os.path.relpath(p, base)))
    return b.getvalue()


def commande_lit(a):
    texte = open(a.carte, encoding='utf-8', errors='replace').read()
    annonce = dict(type=a.type, d1=a.d1, d2=a.d2 if a.type == 'SiSi' else None, faisceau=None)
    E = [dict(zip('xyZ', (float(v) for v in e.split(',')))) for e in a.etiquette]
    sortie = os.path.abspath(a.sortie or os.path.splitext(a.carte)[0] + '_dee_id'); os.makedirs(sortie, exist_ok=True)
    r = json.loads(M.identifie_json(texte, annonce, E, travail=os.path.join(sortie, 'travail'), nom='carte',
                                    pas=[a.px, a.py] if a.px and a.py else None))
    if r['etat'] != 'ok':
        print('La chaîne s\'est arrêtée :', r.get('message')); return 1
    c = r['chaine']; print(f"Carte seule : première ligne Z = {c['Z0']} ± {c['largeur']} ; {len(c['lignes'])} lignes lues.")
    if not E:
        print("  (estimation de la carte seule : souvent fausse de quelques unités sur les cartes réelles, surtout quand des lignes\n"
              "   d'isotopes sont comptées comme éléments ; posez une ou deux étiquettes avec --etiquette x,y,Z)")
    k = r['comptage']
    if k['procede']:
        print(f"Avec {k['procede']}" + ('' if k.get('compatible') is not False else ' — ÉTIQUETTES INCOMPATIBLES, aucun nom sûr') + ' :')
        for l in k['lignes']:
            if l['Z'] is not None:
                print(f"  u = {l['u']:9.2f}   Z = {l['Z']:2d} {l['element'] or '':2s}   {'sûr' if l['sur'] else 'étiquette' if l['balise'] else 'non garanti'}")
    I = r.get('isotopes')
    if I and I.get('lignes'):                                # deux étiquettes : chaque noyau, avec sa masse
        EXP = '⁰¹²³⁴⁵⁶⁷⁸⁹'; nuc = lambda A, el: ''.join(EXP[int(d)] for d in str(A)) + (el or '')
        print(f"Noyaux nommés (procédé à règles, sans garantie) : {sum(1 for l in I['lignes'] if not l.get('double'))}")
        for Z in sorted({l['Z'] for l in I['lignes']}):
            L = [l for l in I['lignes'] if l['Z'] == Z and not l.get('double')]
            print(f"  Z = {Z:2d}  " + '  '.join(nuc(l['A'], l.get('element')) + (' (main)' if l.get('main') else '') for l in sorted(L, key=lambda l: l['A'])))
    r.pop('carte'); json.dump(r, open(os.path.join(sortie, 'lignes.json'), 'w'), indent=1, ensure_ascii=False)
    print('Sorties :', sortie); return 0


def commande_lot(a):
    """Plusieurs cartes l'une après l'autre, mêmes réglages de télescope ; écrit un bilan (resume.csv) et les lignes de chaque carte."""
    sortie = os.path.abspath(a.sortie); os.makedirs(sortie, exist_ok=True); travail = M.racine(os.path.join(sortie, 'travail'))
    annonce = dict(type=a.type, d1=a.d1, d2=a.d2 if a.type == 'SiSi' else None, faisceau=None)
    L = ['carte,etat,premier_Z_carte_seule,largeur,lignes,sigma_mediane_unites_de_charge,FoM_min,derive_max_unites_de_charge']
    for k, f in enumerate(a.cartes):
        nom = os.path.splitext(os.path.basename(f))[0]
        r = json.loads(M.identifie_json(open(f, encoding='utf-8', errors='replace').read(), annonce, [], travail=travail, nom='c%03d' % k))
        if r['etat'] != 'ok':
            print(f'{nom} : {r["etat"]} {r.get("message", "")}'); L.append(f'"{nom}",{r["etat"]},,,,,,'); continue
        c, g = r['chaine'], (r.get('controle') or {}).get('resume') or {}; v = lambda x: '' if x is None else '%.4g' % x
        print(f"{nom} : première ligne Z = {c['Z0']} ± {c['largeur']} ; {len(r['comptage']['lignes'])} lignes ; σ médiane {v(g.get('sigma_Z_mediane'))} ; FoM min {v(g.get('fom_min'))}")
        L.append(f'"{nom}",ok,{c["Z0"]},{c["largeur"]},{len(r["comptage"]["lignes"])},{v(g.get("sigma_Z_mediane"))},{v(g.get("fom_min"))},{v(g.get("rectitude_max"))}')
        r.pop('carte'); json.dump(r, open(os.path.join(sortie, nom + '_lignes.json'), 'w'), indent=1, ensure_ascii=False)
    open(os.path.join(sortie, 'resume.csv'), 'w').write('\n'.join(L) + '\n'); print('Bilan :', os.path.join(sortie, 'resume.csv')); return 0


class Service(SimpleHTTPRequestHandler):
    travail = None; zip_moteur = None; navigateur = False

    def log_message(self, *a):
        pass

    def translate_path(self, path):
        p = path.split('?')[0].split('#')[0]
        if p.startswith('/temporaires/'):                      # cartes non redistribuables : servies en local seulement, jamais copiées dans le site
            base, rel = os.path.join(DEPOT, 'exemples_temporaires'), p[len('/temporaires/'):]
        else:
            base, rel = (EXEMPLES, p[len('/exemples/'):]) if p.startswith('/exemples/') else (SITE, p.lstrip('/'))
        f = os.path.normpath(os.path.join(base, rel))
        return f if f.startswith(base) else base

    def end_headers(self):                                   # fichiers du site : jamais gardés en cache par le navigateur
        if not any(b'cache-control' in h.lower() for h in getattr(self, '_headers_buffer', [])):
            self.send_header('Cache-Control', 'no-store, max-age=0')
        super().end_headers()

    def _envoie(self, corps, genre='application/json; charset=utf-8', code=200):
        self.send_response(code); self.send_header('Content-Type', genre); self.send_header('Content-Length', str(len(corps)))
        self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(corps)

    def do_GET(self):
        p = self.path.split('?')[0]
        if p == '/api/etat':
            try:
                v = json.load(open(os.path.join(SITE, 'app', 'version.json')))['v']
            except Exception:
                v = None
            return self._envoie(json.dumps(dict(local=not Service.navigateur, version=v)).encode())
        if p == '/app/moteur.zip':
            Service.zip_moteur = Service.zip_moteur or archive_moteur()
            return self._envoie(Service.zip_moteur, 'application/zip')
        return super().do_GET()

    def do_POST(self):
        if self.path == '/api/rapport' and Service.navigateur:      # essai du mode navigateur : la page rend compte de son calcul
            open(os.path.join(Service.travail, 'rapport.json'), 'wb').write(self.rfile.read(int(self.headers['Content-Length'])))
            print('rapport du navigateur :', os.path.join(Service.travail, 'rapport.json'), flush=True); return self._envoie(b'{}')
        if self.path == '/api/avis':                           # avis de l'utilisateur sur une carte temporaire, gardé à côté d'elle (local seulement)
            q = json.loads(self.rfile.read(int(self.headers['Content-Length'])).decode('utf-8')); dos = os.path.join(DEPOT, 'exemples_temporaires')
            nom = os.path.basename(str(q.get('nom', ''))); fj = os.path.join(dos, nom + '.json')
            if not nom or not os.path.exists(fj):
                return self._envoie(b'{}', code=404)
            fa = os.path.join(dos, 'avis.json'); A = json.load(open(fa, encoding='utf-8')) if os.path.exists(fa) else {}
            avis = {k: q.get(k) for k in ('pertinente', 'verdict', 'commentaire', 'etiquettes', 'annonce', 'resultat', 'date')}
            A[nom] = avis; json.dump(A, open(fa, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            j = json.load(open(fj, encoding='utf-8')); j['etiquettes'] = avis.get('etiquettes') or []        # les étiquettes posées deviennent les étiquettes connues de la carte
            json.dump(j, open(fj, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            return self._envoie(json.dumps(dict(ok=True, cartes=len(A))).encode())
        if self.path not in ('/api/identifie', '/api/diagnostic'):
            return self._envoie(b'{}', code=404)
        q = json.loads(self.rfile.read(int(self.headers['Content-Length'])).decode('utf-8'))
        cle = 'c' + hashlib.sha256((q['csv'] + json.dumps(q['annonce'], sort_keys=True) + json.dumps(q.get('pas'))).encode()).hexdigest()[:16]
        if self.path == '/api/diagnostic':                     # mode diagnostic : relit ce que la chaîne a écrit pour cette carte
            from . import diagnostic as G
            return self._envoie(G.calcule_json(Service.travail, cle).encode('utf-8'))
        r = M.identifie_json(q['csv'], q['annonce'], q.get('etiquettes') or [], travail=Service.travail, nom=cle, pas=q.get('pas'), avance=q.get('avance') or [], masses=q.get('masses') or [])
        self._envoie(r.encode('utf-8'))


def commande_app(a):
    Service.travail = M.racine(tempfile.mkdtemp(prefix='dee_id_app_')); Service.navigateur = a.navigateur
    s = ThreadingHTTPServer(('127.0.0.1', a.port), Service); url = f'http://127.0.0.1:{a.port}/app/'
    print('Application :', url, '\n(Ctrl-C pour arrêter ; les calculs restent sur cette machine)')
    if not a.sans_navigateur:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


def main():
    p = argparse.ArgumentParser(prog='cordeau', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest='commande', required=True)
    l = sp.add_parser('lit'); l.add_argument('carte'); l.add_argument('--type', choices=('SiSi', 'SiCsI'), default='SiSi')
    l.add_argument('--d1', type=float, default=300.0); l.add_argument('--d2', type=float, default=500.0)
    l.add_argument('--etiquette', action='append', default=[], metavar='x,y,Z'); l.add_argument('--sortie')
    l.add_argument('--px', type=float); l.add_argument('--py', type=float); l.set_defaults(f=commande_lit)
    o = sp.add_parser('lot'); o.add_argument('cartes', nargs='+'); o.add_argument('--type', choices=('SiSi', 'SiCsI'), default='SiSi')
    o.add_argument('--d1', type=float, default=300.0); o.add_argument('--d2', type=float, default=500.0); o.add_argument('--sortie', default='cordeau_lot')
    o.set_defaults(f=commande_lot)
    s = sp.add_parser('app'); s.add_argument('--port', type=int, default=8765); s.add_argument('--sans-navigateur', action='store_true')
    s.add_argument('--navigateur', action='store_true', help='essai : le calcul se fait dans le navigateur (Pyodide), comme sur le site')
    s.set_defaults(f=commande_app)
    a = p.parse_args(); sys.exit(a.f(a))


if __name__ == '__main__':
    main()
