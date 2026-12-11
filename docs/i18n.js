/* Languages of the site and the app. English is the text written in the pages; the other languages replace it.
   The choice is kept in the address (?lang=fr) and in the browser. */
'use strict';
const I18N = (() => {
  const LANGUES = { en: 'English', fr: 'Français', it: 'Italiano', ru: 'Русский', zh: '中文', ja: '日本語', ko: '한국어' };
  const TXT = { en: {}, fr: {}, it: {}, ru: {}, zh: {}, ja: {}, ko: {} };
  let langue = 'en'; const origine = new Map(), ecoutes = [];
  const Q = new URLSearchParams(location.search);
  function choisit() {
    const v = Q.get('lang') || (() => { try { return localStorage.getItem('cordeau-langue'); } catch (e) { return null; } })() || (navigator.language || 'en').slice(0, 2).toLowerCase();
    return LANGUES[v] ? v : 'en';
  }
  function t(cle, vars) {
    let s = (TXT[langue] && TXT[langue][cle]) || TXT.en[cle] || cle;
    if (vars) for (const k in vars) s = s.replace('{' + k + '}', vars[k]);
    return s;
  }
  function applique() {
    document.documentElement.lang = langue;
    document.querySelectorAll('[data-i]').forEach(e => { if (!origine.has(e)) origine.set(e, e.innerHTML);
      const s = TXT[langue] && TXT[langue][e.dataset.i]; e.innerHTML = s || TXT.en[e.dataset.i] || origine.get(e); });
    document.querySelectorAll('a[data-lien]').forEach(a => { const u = new URL(a.getAttribute('href'), location.href); u.searchParams.set('lang', langue); a.href = u.href; });
    ecoutes.forEach(f => f(langue));
  }
  function fixe(v) { langue = LANGUES[v] ? v : 'en'; try { localStorage.setItem('cordeau-langue', langue); } catch (e) {}
    const u = new URL(location.href); u.searchParams.set('lang', langue); history.replaceState(null, '', u); applique(); majMenu(); }
  /* flags, drawn here so that they look the same on every system */
  const etoile = (cx, cy, r, rot) => { const p = []; for (let k = 0; k < 10; k++) { const a = Math.PI / 5 * k - Math.PI / 2 + (rot || 0), q = k % 2 ? r * .382 : r; p.push((cx + q * Math.cos(a)).toFixed(2) + ',' + (cy + q * Math.sin(a)).toFixed(2)); } return '<polygon fill="#FFDE00" points="' + p.join(' ') + '"/>'; };
  const barres = (cx, cy, angle, motif) => '<g fill="#111" transform="rotate(' + angle + ' ' + cx + ' ' + cy + ')">' + motif.map((plein, k) => { const y = cy - 2.1 + k * 1.6;
    return plein ? '<rect x="' + (cx - 2.6) + '" y="' + y + '" width="5.2" height="1"/>' : '<rect x="' + (cx - 2.6) + '" y="' + y + '" width="2.3" height="1"/><rect x="' + (cx + .3) + '" y="' + y + '" width="2.3" height="1"/>'; }).join('') + '</g>';
  const cadre = d => '<svg class="drapeau" viewBox="0 0 30 20" aria-hidden="true">' + d + '<rect x=".4" y=".4" width="29.2" height="19.2" fill="none" stroke="rgba(120,130,140,.6)" stroke-width=".8"/></svg>';
  const bandes = (c, horizontal) => c.map((v, k) => horizontal ? '<rect y="' + (k * 20 / 3) + '" width="30" height="' + (20 / 3 + .1) + '" fill="' + v + '"/>' : '<rect x="' + (k * 10) + '" width="10.1" height="20" fill="' + v + '"/>').join('');
  const DRAPEAUX = {
    en: cadre('<rect width="30" height="20" fill="#012169"/><path d="M0,0 30,20M30,0 0,20" stroke="#fff" stroke-width="4"/><path d="M0,0 30,20M30,0 0,20" stroke="#C8102E" stroke-width="1.5"/><path d="M15,0V20M0,10H30" stroke="#fff" stroke-width="6.6"/><path d="M15,0V20M0,10H30" stroke="#C8102E" stroke-width="4"/>'),
    fr: cadre(bandes(['#0055A4', '#fff', '#EF4135'])), it: cadre(bandes(['#009246', '#fff', '#CE2B37'])), ru: cadre(bandes(['#fff', '#0039A6', '#D52B1E'], true)),
    zh: cadre('<rect width="30" height="20" fill="#DE2910"/>' + etoile(5, 5, 3) + etoile(10, 2, 1, .4) + etoile(12, 4, 1, .9) + etoile(12, 7, 1, .2) + etoile(10, 9, 1, .6)),
    ja: cadre('<rect width="30" height="20" fill="#fff"/><circle cx="15" cy="10" r="6" fill="#BC002D"/>'),
    ko: cadre('<rect width="30" height="20" fill="#fff"/><g transform="rotate(33.7 15 10)"><path d="M10,10a5,5 0 0 1 10,0a2.5,2.5 0 0 0-5,0a2.5,2.5 0 0 1-5,0z" fill="#CD2E3A"/><path d="M10,10a5,5 0 0 0 10,0a2.5,2.5 0 0 0-5,0a2.5,2.5 0 0 1-5,0z" fill="#0047A0"/></g>'
      + barres(6.6, 4.6, -56.3, [1, 1, 1]) + barres(23.4, 4.6, 56.3, [0, 1, 0]) + barres(6.6, 15.4, 56.3, [1, 0, 1]) + barres(23.4, 15.4, -56.3, [0, 0, 0])) };
  let boite = null;
  function majMenu() { if (!boite) return; boite.querySelector('.choix').innerHTML = DRAPEAUX[langue] + '<span>' + LANGUES[langue] + '</span><span class="fleche">▾</span>';
    boite.querySelectorAll('.menu button').forEach(b => b.classList.toggle('ici', b.dataset.l === langue)); }
  function demarre(el) {
    langue = choisit();
    if (el) { boite = el; el.classList.add('langues');
      el.innerHTML = '<button class="choix" aria-haspopup="true"></button><div class="menu">' + Object.entries(LANGUES).map(([k, n]) => '<button data-l="' + k + '">' + DRAPEAUX[k] + '<span>' + n + '</span></button>').join('') + '</div>';
      el.querySelector('.choix').onclick = e => { e.stopPropagation(); el.classList.toggle('ouvert'); };
      el.querySelectorAll('.menu button').forEach(b => b.onclick = () => { el.classList.remove('ouvert'); fixe(b.dataset.l); });
      document.addEventListener('click', () => el.classList.remove('ouvert')); }
    applique(); majMenu();
  }
  /* theme: dark by default, the choice is kept */
  function theme(bouton, apres) {
    const r = document.documentElement, lit = () => { try { return localStorage.getItem('cordeau-theme'); } catch (e) { return null; } };
    r.dataset.theme = Q.get('theme') || lit() || 'dark';
    if (bouton) bouton.onclick = () => { r.dataset.theme = r.dataset.theme === 'dark' ? 'light' : 'dark'; try { localStorage.setItem('cordeau-theme', r.dataset.theme); } catch (e) {} if (apres) apres(); };
  }
  return { TXT, LANGUES, DRAPEAUX, t, demarre, fixe, theme, quand: f => ecoutes.push(f), langue: () => langue };
})();

/* ---------- texts drawn by scripts (English included) ---------- */
Object.assign(I18N.TXT.en, { 'x.e': 'residual energy', 'x.de': 'energy loss', 'x.u': 'straightened coordinate', 'x.label': 'your label',
  'x.s0': 'A map as measured: one curved line per element.', 'x.s1': 'The same events, unbent by the one curve all lines share.', 'x.s2': 'Straight bands. Which is which?',
  'x.s3': 'One label, then the others are counted from it.', 'x.s4': 'The names go back onto the map.' });

/* ---------- Français ---------- */
Object.assign(I18N.TXT.fr, {
  'n.how': 'Comment ça marche', 'n.num': 'À quoi s\'attendre', 'n.app': 'L\'application', 'n.install': 'Installer', 'n.tested': 'Comment c\'est éprouvé', 'n.data': 'Appel à données', 'n.cite': 'Citer',
  'by': 'lecteur de cartes ΔE–E · par Antonin Valente',
  'h.h1': 'Une carte en entrée.<br>Des lignes droites et nommées en sortie.',
  'h.chapo': 'Aucune grille à tracer à la main. Aucun gain à connaître. Cordeau trouve les lignes d\'une carte ΔE–E et les redresse. Donnez-lui une ou deux lignes que vous reconnaissez : il compte les autres à partir de là et dit quels noms il garantit.',
  'h.open': 'Ouvrir l\'application', 'h.src': 'Code source',
  'h.note': 'Code ouvert sous licence MIT. Éprouvé sur des données publiques seulement. Chaque chiffre de cette page dit s\'il vient de cartes réelles publiées ou de cartes simulées.',
  's.schema': 'schéma', 's.real': 'figures réelles', 's.sim': 'cartes simulées',
  'w.h2': 'Trois étapes, une idée',
  'w.chapo': 'Dans une carte ΔE–E, chaque élément dessine une ligne. Toutes les lignes d\'une carte sont des copies d\'une même courbe, étirée d\'un facteur qui grandit avec la charge. Cordeau mesure cette courbe unique, et l\'étirement fait le reste.',
  'w.1t': 'Trouver les lignes', 'w.1p': 'Cordeau suit les crêtes de la carte. Il n\'a besoin ni d\'un point de départ ni d\'une grille tracée.',
  'w.2t': 'Les redresser', 'w.2p': 'Il ajuste la courbe commune à toutes les lignes, puis déplie toute la carte. Chaque ligne devient une bande horizontale, et chaque événement reçoit une coordonnée qui dit sur quelle bande il se trouve.',
  'w.3t': 'Les nommer', 'w.3p': '<b>Avec la carte seule</b>, il propose un premier nom, juste à quelques unités près. <b>Avec une ou deux étiquettes</b> (une tache de faisceau, une ligne connue), il compte les lignes depuis l\'étiquette et marque chaque nom comme garanti ou non.',
  'w.lt': 'Ce qu\'une carte ne peut pas dire seule',
  'w.lp': 'L\'article démontre une limite : l\'espacement des lignes ne fixe les charges qu\'à un décalage près, tant que les gains sont inconnus. C\'est pourquoi la carte seule donne un nom à ±4, et pourquoi une seule étiquette suffit à lever le doute. Cordeau ne cache pas cette limite : il l\'annonce.',
  'u.h2': 'Les chiffres, sans fard',
  'u.chapo': 'La méthode a été mise au point sur des cartes vues, puis jugée sur des cartes jamais vues : des séries simulées écrites d\'avance, et quatre tests à l\'aveugle sur des figures publiées. Les figures réelles sont peu nombreuses : leurs chiffres ont de larges barres d\'erreur.',
  'u.c1n': '5<small>sur 12</small>', 'u.c1': '<b>Premier nom à ±4, avec la carte seule.</b> Douze figures publiées jamais vues. Intervalle à 95 % : 19 à 68 %.',
  'u.c2n': '0<small>faux sur 17</small>', 'u.c2': '<b>Noms garantis, avec étiquettes.</b> Dix-sept noms distincts sur cinq figures, aucun faux. Avec si peu de cas, un taux d\'erreur allant jusqu\'à 45 % ne peut pas être exclu.',
  'u.c3n': '0<small>sur 1003</small>', 'u.c3': '<b>Cartes avec un nom garanti faux, deux étiquettes.</b> Avec une étiquette : 10 sur 1017. En comptant aussi les pics mélangés : 1 sur 1006 et 43 sur 1020.',
  'u.tq': 'Question', 'u.tr': 'Figures réelles publiées',
  'u.r1q': 'Le premier nom est-il à ±4, sans étiquette ?', 'u.r1s': 'Environ 97 % (96,8 % et 97,7 % sur deux séries fixées d\'avance)', 'u.r1r': '<span class="bof">5 sur 12</span>',
  'u.r2q': 'Le premier nom est-il exact, sans étiquette ?', 'u.r2s': 'Environ 30 % (66 % à ±1, 87 % à ±2)', 'u.r2r': 'Ce n\'est pas la promesse : posez une étiquette',
  'u.r3q': 'Un nom garanti est-il faux, avec deux étiquettes ?', 'u.r3s': '<span class="ok">0 carte sur 1003</span>', 'u.r3r': '<span class="ok">0 nom sur 17</span> (une ou deux étiquettes), petit échantillon',
  'u.r4q': 'Un nom garanti est-il faux, avec une étiquette ?', 'u.r4s': '<span class="bof">10 cartes sur 1017</span>', 'u.r4r': 'Compté avec la ligne du dessus',
  'u.ft': 'Où il échoue aujourd\'hui', 'u.fp': 'Quand la carte sépare les isotopes, Cordeau peut compter des lignes d\'isotopes comme des éléments. Quand un élément forme une bande très dense, la bande peut se scinder en plusieurs lignes. Dans les deux cas, le compte va trop vite. Une étiquette posée haut dans la carte révèle le problème : deux étiquettes en désaccord avec le compte sont signalées comme incompatibles.',
  'u.at': 'Ce qu\'il suppose', 'u.ap': 'Une étiquette est tenue pour vraie. Le type de télescope et les épaisseurs nominales sont donnés par l\'utilisateur. Les garanties ne portent que sur les noms d\'éléments. Les masses suivent une règle : dans chaque charge, le pic le plus intense est l\'isotope le plus stable, et un élément à une seule ligne est placé sur son isotope le plus stable. Elles sont attribuées, non garanties.',
  't.h2': 'Essayez-le sur une carte publiée',
  't.p1': 'L\'application propose cinq cartes test : une carte Si–Si reconstruite depuis une figure du multidétecteur ChAKRA (Kundu <i>et al.</i>, <a href="https://arxiv.org/abs/1904.06406">arXiv:1904.06406</a>) et quatre cartes simulées, dont une à isotopes séparés. Lisez-en une, passez à la vue redressée, puis cliquez sur une ligne et dites de quel élément il s\'agit. Des tracés de contrôle montrent la largeur de chaque ligne, les ajustements gaussiens et la séparation entre voisines. Plusieurs cartes peuvent être lues en lot.',
  't.p2': '<b>Dans le navigateur.</b> Rien à installer. Le moteur tourne dans la page : la carte ne quitte jamais votre ordinateur. La première lecture prend une à deux minutes.',
  't.p3': '<b>Sur votre machine.</b> La même page, servie par un petit programme local : une lecture prend environ 20 secondes.',
  'i.h2': 'Quatre lignes pour le lancer', 'i.note': 'Essayé avec Python 3.12 et 3.13. Rien à compiler, aucune autre dépendance.',
  'i.cli': 'En ligne de commande', 'i.clinote': 'Une étiquette s\'écrit <code>x,y,Z</code> : un point de la carte et la charge de la ligne où il se trouve.',
  'i.py': 'Depuis Python', 'i.check': 'Vérifier l\'installation', 'i.checknote': 'Rejoue la carte publique du quatrième test à l\'aveugle et compare 42 sorties à celles gelées pour l\'article.',
  'e.h2': 'Gelé d\'abord, jugé ensuite',
  'e.1t': 'Moteur gelé', 'e.1p': 'Avant chaque épreuve, le code a été archivé et son empreinte SHA-256 écrite au journal. Le moteur de ce dépôt est, octet pour octet, le code de ces archives : <code>moteur/EMPREINTES.sha256</code> permet de le vérifier.',
  'e.2t': 'Critères écrits d\'avance', 'e.2p': 'Chaque épreuve avait ses règles de succès et d\'échec écrites avant l\'exécution. Les changements qui ont échoué à leurs propres règles n\'ont pas été adoptés, et l\'article les liste.',
  'e.3t': 'Tests à l\'aveugle sur figures réelles', 'e.3p': 'Quatre fois, le code gelé a lu des figures publiées qu\'il n\'avait jamais vues, en une seule exécution. Les échecs sont rapportés avec les succès : ce sont les 7 sur 12 ci-dessus.',
  'd.h2': 'Les cartes de votre détecteur peuvent l\'améliorer',
  'd.chapo': 'Cordeau a été jugé sur peu de cartes réelles : douze figures publiées. Nous cherchons des cartes ΔE–E réelles, de n\'importe quel télescope, pour l\'éprouver là où il ne l\'a jamais été.',
  'd.1t': 'Ce que nous cherchons', 'd.1p': 'Des cartes ΔE–E de télescopes Si–Si, Si–CsI ou autres, en listes d\'événements ou en histogrammes. Les cartes où il devrait échouer sont aussi utiles que celles où il devrait réussir : isotopes séparés, ions lourds, premiers étages minces.',
  'd.2t': 'Conditions', 'd.2p': 'Les données doivent être <b>ouvertes</b> et partageables sous <b>licence MIT</b>, comme le code. Restez léger : <b>moins de 500 Mo</b> au total. Indiquez le télescope (type, épaisseurs nominales) et, si vous les connaissez, le nom de quelques lignes.',
  'd.3t': 'Ce que vous y gagnez', 'd.3p': 'Nous faisons passer le lecteur gelé sur vos cartes et nous vous disons ce qu\'il a trouvé. Les améliorations que vos données apportent sont intégrées au projet, et votre contribution est créditée.',
  'd.how': 'Proposer des données : ouvrir un ticket sur le dépôt',
  'c.h2': 'Article et référence',
  'c.p1': 'A. Valente, <i>Cordeau: straightening ΔE–E maps without a grid, counting their charges from one or two labels, and naming their isotopes by stated rules</i>. Prépublication en préparation. Logiciel : Cordeau 0.3.0, Zenodo, <a href="https://doi.org/10.5281/zenodo.25100770">doi:10.5281/zenodo.25100770</a>.',
  'c.p2': 'Le fichier <code>CITATION.cff</code>, à la racine du dépôt, donne la référence sous une forme que GitHub et Zenodo savent lire.',
  'c.auth': '<b>Auteur.</b> Antonin Valente, Academia Valente (France).', 'c.lic': '<b>Licence.</b> MIT pour le code. La carte d\'exemple est reconstruite depuis une figure publiée, citée plus haut.',
  'x.e': 'énergie résiduelle', 'x.de': 'perte d\'énergie', 'x.u': 'coordonnée redressée', 'x.label': 'votre étiquette',
  'x.s0': 'Une carte telle que mesurée : une ligne courbe par élément.', 'x.s1': 'Les mêmes événements, dépliés par la courbe que toutes les lignes partagent.', 'x.s2': 'Des bandes droites. Laquelle est laquelle ?',
  'x.s3': 'Une étiquette, puis les autres sont comptées à partir d\'elle.', 'x.s4': 'Les noms retournent sur la carte.' });

/* ---------- Italiano ---------- */
Object.assign(I18N.TXT.it, {
  'n.how': 'Come funziona', 'n.num': 'Che cosa aspettarsi', 'n.app': 'L\'applicazione', 'n.install': 'Installare', 'n.tested': 'Come è stato messo alla prova', 'n.data': 'Cerchiamo dati', 'n.cite': 'Citare',
  'by': 'lettore di mappe ΔE–E · di Antonin Valente',
  'h.h1': 'Entra una mappa.<br>Escono linee dritte, con un nome.',
  'h.chapo': 'Nessuna griglia da tracciare a mano. Nessun guadagno da conoscere. Cordeau trova le linee di una mappa ΔE–E e le raddrizza. Dategli una o due linee che riconoscete: conta le altre a partire da lì e dice quali nomi garantisce.',
  'h.open': 'Aprire l\'applicazione', 'h.src': 'Codice sorgente',
  'h.note': 'Codice aperto con licenza MIT. Provato solo su dati pubblici. Ogni cifra di questa pagina dice se viene da mappe reali pubblicate o da mappe simulate.',
  's.schema': 'schema', 's.real': 'figure reali', 's.sim': 'mappe simulate',
  'w.h2': 'Tre passi, un\'idea',
  'w.chapo': 'In una mappa ΔE–E ogni elemento disegna una linea. Tutte le linee di una mappa sono copie di un\'unica curva, allungata di un fattore che cresce con la carica. Cordeau misura quell\'unica curva, e l\'allungamento fa il resto.',
  'w.1t': 'Trovare le linee', 'w.1p': 'Cordeau segue le creste della mappa. Non gli servono né un punto di partenza né una griglia tracciata.',
  'w.2t': 'Raddrizzarle', 'w.2p': 'Adatta la curva comune a tutte le linee, poi distende l\'intera mappa. Ogni linea diventa una banda orizzontale, e ogni evento riceve una coordinata che dice su quale banda si trova.',
  'w.3t': 'Dare loro un nome', 'w.3p': '<b>Con la sola mappa</b> propone un primo nome, giusto a meno di poche unità. <b>Con una o due etichette</b> (una macchia del fascio, una linea nota) conta le linee a partire dall\'etichetta e segna ogni nome come garantito oppure no.',
  'w.lt': 'Che cosa una mappa non può dire da sola',
  'w.lp': 'L\'articolo dimostra un limite: la spaziatura delle linee fissa le cariche solo a meno di uno spostamento, finché i guadagni non sono noti. Per questo la sola mappa dà un nome entro ±4, e per questo basta una sola etichetta a togliere il dubbio. Cordeau non nasconde questo limite: lo dichiara.',
  'u.h2': 'I numeri, senza abbellimenti',
  'u.chapo': 'Il metodo è stato messo a punto su mappe già viste, poi giudicato su mappe mai viste: serie simulate scritte in anticipo e quattro test alla cieca su figure pubblicate. Le figure reali sono poche: i loro numeri hanno barre d\'errore larghe.',
  'u.c1n': '5<small>su 12</small>', 'u.c1': '<b>Primo nome entro ±4, con la sola mappa.</b> Dodici figure pubblicate mai viste prima. Intervallo al 95 %: da 19 a 68 %.',
  'u.c2n': '0<small>sbagliati su 17</small>', 'u.c2': '<b>Nomi garantiti, con etichette.</b> Diciassette nomi distinti su cinque figure, nessuno sbagliato. Con così pochi casi non si può escludere un tasso d\'errore fino al 45 %.',
  'u.c3n': '0<small>su 1003</small>', 'u.c3': '<b>Mappe con un nome garantito sbagliato, due etichette.</b> Con una etichetta: 10 su 1017. Contando anche i picchi mescolati: 1 su 1006 e 43 su 1020.',
  'u.tq': 'Domanda', 'u.tr': 'Figure reali pubblicate',
  'u.r1q': 'Il primo nome è entro ±4, senza etichetta?', 'u.r1s': 'Circa 97 % (96,8 % e 97,7 % su due serie fissate in anticipo)', 'u.r1r': '<span class="bof">5 su 12</span>',
  'u.r2q': 'Il primo nome è esatto, senza etichetta?', 'u.r2s': 'Circa 30 % (66 % entro ±1, 87 % entro ±2)', 'u.r2r': 'Non è la promessa: mettete un\'etichetta',
  'u.r3q': 'Un nome garantito è sbagliato, con due etichette?', 'u.r3s': '<span class="ok">0 mappe su 1003</span>', 'u.r3r': '<span class="ok">0 nomi su 17</span> (una o due etichette), campione piccolo',
  'u.r4q': 'Un nome garantito è sbagliato, con una etichetta?', 'u.r4s': '<span class="bof">10 mappe su 1017</span>', 'u.r4r': 'Contato con la riga qui sopra',
  'u.ft': 'Dove oggi fallisce', 'u.fp': 'Quando la mappa separa gli isotopi, Cordeau può contare linee di isotopi come elementi. Quando un elemento forma una banda molto densa, la banda può dividersi in più linee. In entrambi i casi il conteggio corre troppo. Un\'etichetta messa in alto nella mappa rivela il problema: due etichette in disaccordo con il conteggio sono segnalate come incompatibili.',
  'u.at': 'Che cosa presuppone', 'u.ap': 'Un\'etichetta è considerata vera. Il tipo di telescopio e gli spessori nominali sono dati dall\'utente. Le garanzie riguardano solo i nomi degli elementi. Le masse seguono una regola: in ogni carica il picco più intenso è l\'isotopo più stabile, e un elemento con una sola linea è posto sul suo isotopo più stabile. Sono assegnate, non garantite.',
  't.h2': 'Provatelo su una mappa pubblicata',
  't.p1': 'L\'applicazione propone cinque mappe di prova: una mappa Si–Si ricostruita da una figura del rivelatore ChAKRA (Kundu <i>et al.</i>, <a href="https://arxiv.org/abs/1904.06406">arXiv:1904.06406</a>) e quattro mappe simulate, una delle quali con isotopi separati. Leggetene una, passate alla vista raddrizzata, poi cliccate su una linea e dite di quale elemento si tratta. I grafici di controllo mostrano la larghezza di ogni linea, gli adattamenti gaussiani e la separazione tra linee vicine. Più mappe possono essere lette in serie.',
  't.p2': '<b>Nel browser.</b> Niente da installare. Il motore gira dentro la pagina: la mappa non lascia mai il vostro computer. La prima lettura richiede uno o due minuti.',
  't.p3': '<b>Sulla vostra macchina.</b> La stessa pagina, servita da un piccolo programma locale: una lettura richiede circa 20 secondi.',
  'i.h2': 'Quattro righe per farlo partire', 'i.note': 'Provato con Python 3.12 e 3.13. Niente da compilare, nessun\'altra dipendenza.',
  'i.cli': 'Dalla riga di comando', 'i.clinote': 'Un\'etichetta si scrive <code>x,y,Z</code>: un punto della mappa e la carica della linea su cui si trova.',
  'i.py': 'Da Python', 'i.check': 'Verificare l\'installazione', 'i.checknote': 'Ripete la mappa pubblica del quarto test alla cieca e confronta 42 risultati con quelli congelati per l\'articolo.',
  'e.h2': 'Prima congelato, poi giudicato',
  'e.1t': 'Motore congelato', 'e.1p': 'Prima di ogni prova il codice è stato archiviato e la sua impronta SHA-256 scritta nel registro. Il motore di questo deposito è, byte per byte, il codice di quegli archivi: <code>moteur/EMPREINTES.sha256</code> permette di verificarlo.',
  'e.2t': 'Criteri scritti in anticipo', 'e.2p': 'Ogni prova aveva le sue regole di successo e di fallimento scritte prima dell\'esecuzione. Le modifiche che non hanno superato le proprie regole non sono state adottate, e l\'articolo le elenca.',
  'e.3t': 'Test alla cieca su figure reali', 'e.3p': 'Quattro volte il codice congelato ha letto figure pubblicate mai viste prima, in una sola esecuzione. I fallimenti sono riportati insieme ai successi: sono i 7 su 12 qui sopra.',
  'd.h2': 'Le mappe del vostro rivelatore possono migliorarlo',
  'd.chapo': 'Cordeau è stato giudicato su poche mappe reali: dodici figure pubblicate. Cerchiamo mappe ΔE–E reali, di qualsiasi telescopio, per metterlo alla prova dove non lo è mai stato.',
  'd.1t': 'Che cosa cerchiamo', 'd.1p': 'Mappe ΔE–E di telescopi Si–Si, Si–CsI o altri, come liste di eventi o come istogrammi. Le mappe su cui dovrebbe fallire sono utili quanto quelle su cui dovrebbe riuscire: isotopi separati, ioni pesanti, primi stadi sottili.',
  'd.2t': 'Condizioni', 'd.2p': 'I dati devono essere <b>aperti</b> e condivisibili con <b>licenza MIT</b>, come il codice. Restate leggeri: <b>meno di 500 MB</b> in totale. Indicate il telescopio (tipo, spessori nominali) e, se li conoscete, il nome di alcune linee.',
  'd.3t': 'Che cosa ne ricavate', 'd.3p': 'Facciamo passare il lettore congelato sulle vostre mappe e vi diciamo che cosa ha trovato. I miglioramenti che i vostri dati portano sono integrati nel progetto, e il vostro contributo è riconosciuto.',
  'd.how': 'Proporre dati: aprire una segnalazione sul deposito',
  'c.h2': 'Articolo e riferimento',
  'c.p1': 'A. Valente, <i>Cordeau: straightening ΔE–E maps without a grid, counting their charges from one or two labels, and naming their isotopes by stated rules</i>. Preprint in preparazione. Software: Cordeau 0.3.0, Zenodo, <a href="https://doi.org/10.5281/zenodo.25100770">doi:10.5281/zenodo.25100770</a>.',
  'c.p2': 'Il file <code>CITATION.cff</code>, nella radice del deposito, dà il riferimento in una forma che GitHub e Zenodo sanno leggere.',
  'c.auth': '<b>Autore.</b> Antonin Valente, Academia Valente (Francia).', 'c.lic': '<b>Licenza.</b> MIT per il codice. La mappa d\'esempio è ricostruita da una figura pubblicata, citata sopra.',
  'x.e': 'energia residua', 'x.de': 'perdita di energia', 'x.u': 'coordinata raddrizzata', 'x.label': 'la vostra etichetta',
  'x.s0': 'Una mappa così come è misurata: una linea curva per elemento.', 'x.s1': 'Gli stessi eventi, distesi dalla curva che tutte le linee condividono.', 'x.s2': 'Bande dritte. Qual è quale?',
  'x.s3': 'Un\'etichetta, poi le altre sono contate a partire da essa.', 'x.s4': 'I nomi tornano sulla mappa.' });

/* ---------- Русский ---------- */
Object.assign(I18N.TXT.ru, {
  'n.how': 'Как это работает', 'n.num': 'Чего ожидать', 'n.app': 'Приложение', 'n.install': 'Установка', 'n.tested': 'Как это проверялось', 'n.data': 'Ищем данные', 'n.cite': 'Цитирование',
  'by': 'чтение карт ΔE–E · автор: Antonin Valente',
  'h.h1': 'На входе — карта.<br>На выходе — прямые линии с именами.',
  'h.chapo': 'Не нужно рисовать сетку вручную. Не нужно знать коэффициенты усиления. Cordeau находит линии карты ΔE–E и выпрямляет их. Укажите одну или две линии, которые вы узнаёте: остальные он отсчитает от них и скажет, какие имена гарантирует.',
  'h.open': 'Открыть приложение', 'h.src': 'Исходный код',
  'h.note': 'Открытый код под лицензией MIT. Проверено только на открытых данных. Для каждого числа на этой странице указано, получено ли оно на реальных опубликованных картах или на смоделированных.',
  's.schema': 'схема', 's.real': 'реальные рисунки', 's.sim': 'смоделированные карты',
  'w.h2': 'Три шага, одна идея',
  'w.chapo': 'На карте ΔE–E каждый элемент рисует одну линию. Все линии карты — копии одной кривой, растянутой с коэффициентом, который растёт с зарядом. Cordeau измеряет эту единственную кривую, а растяжение делает остальное.',
  'w.1t': 'Найти линии', 'w.1p': 'Cordeau идёт по гребням карты. Ему не нужны ни начальная точка, ни нарисованная сетка.',
  'w.2t': 'Выпрямить их', 'w.2p': 'Он подгоняет кривую, общую для всех линий, и затем разворачивает всю карту. Каждая линия становится горизонтальной полосой, а каждое событие получает координату, которая говорит, на какой полосе оно лежит.',
  'w.3t': 'Назвать их', 'w.3p': '<b>По одной лишь карте</b> он предлагает первое имя с точностью до нескольких единиц. <b>С одной или двумя метками</b> (пятно пучка, известная линия) он отсчитывает линии от метки и помечает каждое имя как гарантированное или нет.',
  'w.lt': 'Чего карта не может сказать сама',
  'w.lp': 'В статье доказано ограничение: пока коэффициенты усиления неизвестны, расстояния между линиями задают заряды лишь с точностью до сдвига. Поэтому одна карта даёт имя в пределах ±4, и поэтому одной метки достаточно, чтобы снять сомнение. Cordeau не скрывает это ограничение, а сообщает о нём.',
  'u.h2': 'Честные числа',
  'u.chapo': 'Метод настраивался на уже виденных картах, а оценивался на невиденных: на смоделированных сериях, описанных заранее, и в четырёх слепых тестах на опубликованных рисунках. Реальных рисунков мало, поэтому у их чисел широкие погрешности.',
  'u.c1n': '5<small>из 12</small>', 'u.c1': '<b>Первое имя в пределах ±4, по одной карте.</b> Двенадцать опубликованных рисунков, не виденных ранее. Интервал 95 %: от 19 до 68 %.',
  'u.c2n': '0<small>ошибок из 17</small>', 'u.c2': '<b>Гарантированные имена, с метками.</b> Семнадцать разных имён на пяти рисунках, ни одной ошибки. При таком малом числе нельзя исключить долю ошибок до 45 %.',
  'u.c3n': '0<small>из 1003</small>', 'u.c3': '<b>Карты с ошибочным гарантированным именем, две метки.</b> С одной меткой: 10 из 1017. С учётом смешанных пиков: 1 из 1006 и 43 из 1020.',
  'u.tq': 'Вопрос', 'u.tr': 'Реальные опубликованные рисунки',
  'u.r1q': 'Лежит ли первое имя в пределах ±4 без метки?', 'u.r1s': 'Около 97 % (96,8 % и 97,7 % на двух заранее заданных сериях)', 'u.r1r': '<span class="bof">5 из 12</span>',
  'u.r2q': 'Точно ли первое имя без метки?', 'u.r2s': 'Около 30 % (66 % в пределах ±1, 87 % в пределах ±2)', 'u.r2r': 'Этого не обещаем: поставьте метку',
  'u.r3q': 'Ошибочно ли гарантированное имя при двух метках?', 'u.r3s': '<span class="ok">0 карт из 1003</span>', 'u.r3r': '<span class="ok">0 имён из 17</span> (одна или две метки), малая выборка',
  'u.r4q': 'Ошибочно ли гарантированное имя при одной метке?', 'u.r4s': '<span class="bof">10 карт из 1017</span>', 'u.r4r': 'Учтено в строке выше',
  'u.ft': 'Где он сегодня ошибается', 'u.fp': 'Когда карта разделяет изотопы, Cordeau может посчитать линии изотопов за элементы. Когда один элемент даёт очень плотную полосу, она может распасться на несколько линий. В обоих случаях счёт идёт слишком быстро. Метка, поставленная высоко на карте, выявляет проблему: две метки, не согласующиеся со счётом, объявляются несовместимыми.',
  'u.at': 'Что он предполагает', 'u.ap': 'Метка считается верной. Тип телескопа и номинальные толщины задаёт пользователь. Гарантии относятся только к названиям элементов. Массы следуют правилу: в каждом заряде самый интенсивный пик — самый стабильный изотоп, а элемент с одной линией помещается на свой самый стабильный изотоп. Они присвоены, а не гарантированы.',
  't.h2': 'Попробуйте на опубликованной карте',
  't.p1': 'В приложении есть пять тестовых карт: карта Si–Si, восстановленная по рисунку установки ChAKRA (Kundu <i>et al.</i>, <a href="https://arxiv.org/abs/1904.06406">arXiv:1904.06406</a>), и четыре смоделированные карты, одна из них с разделёнными изотопами. Прочитайте одну из них, переключитесь на выпрямленный вид, затем щёлкните по линии и укажите элемент. Контрольные графики показывают ширину каждой линии, гауссовы подгонки и разделение соседних линий. Несколько карт можно прочитать пакетом.',
  't.p2': '<b>В браузере.</b> Ничего не нужно устанавливать. Расчёт идёт внутри страницы, карта не покидает ваш компьютер. Первое чтение занимает одну-две минуты.',
  't.p3': '<b>На вашем компьютере.</b> Та же страница, которую отдаёт небольшая локальная программа: чтение занимает около 20 секунд.',
  'i.h2': 'Четыре строки для запуска', 'i.note': 'Проверено с Python 3.12 и 3.13. Ничего не нужно компилировать, других зависимостей нет.',
  'i.cli': 'Из командной строки', 'i.clinote': 'Метка записывается как <code>x,y,Z</code>: точка карты и заряд линии, на которой она лежит.',
  'i.py': 'Из Python', 'i.check': 'Проверить установку', 'i.checknote': 'Повторяет открытую карту четвёртого слепого теста и сравнивает 42 результата с зафиксированными для статьи.',
  'e.h2': 'Сначала зафиксировано, потом оценено',
  'e.1t': 'Зафиксированный код', 'e.1p': 'Перед каждым испытанием код архивировался, а его хеш SHA-256 записывался в журнал. Код в этом репозитории байт в байт совпадает с кодом этих архивов: это можно проверить по файлу <code>moteur/EMPREINTES.sha256</code>.',
  'e.2t': 'Критерии, записанные заранее', 'e.2p': 'Для каждого испытания правила успеха и неудачи были записаны до запуска. Изменения, не прошедшие собственные правила, не были приняты, и в статье они перечислены.',
  'e.3t': 'Слепые тесты на реальных рисунках', 'e.3p': 'Четыре раза зафиксированный код за один запуск читал опубликованные рисунки, которых раньше не видел. Неудачи приведены вместе с успехами: это те самые 7 из 12 выше.',
  'd.h2': 'Карты вашего детектора могут сделать его лучше',
  'd.chapo': 'Cordeau оценивался на малом числе реальных карт: на двенадцати опубликованных рисунках. Мы ищем реальные карты ΔE–E с любых телескопов, чтобы проверить его там, где он ещё не проверялся.',
  'd.1t': 'Что мы ищем', 'd.1p': 'Карты ΔE–E с телескопов Si–Si, Si–CsI и других, в виде списков событий или гистограмм. Карты, на которых он должен ошибиться, так же полезны, как и те, на которых он должен справиться: разделённые изотопы, тяжёлые ионы, тонкие первые слои.',
  'd.2t': 'Условия', 'd.2p': 'Данные должны быть <b>открытыми</b> и распространяться по <b>лицензии MIT</b>, как и код. Объём небольшой: <b>менее 500 МБ</b> в сумме. Укажите телескоп (тип, номинальные толщины) и, если знаете, названия нескольких линий.',
  'd.3t': 'Что вы получаете', 'd.3p': 'Мы запускаем зафиксированный код на ваших картах и сообщаем вам результат. Улучшения, к которым приведут ваши данные, войдут в проект, а ваш вклад будет указан.',
  'd.how': 'Предложить данные: создать обращение (issue) в репозитории',
  'c.h2': 'Статья и ссылка',
  'c.p1': 'A. Valente, <i>Cordeau: straightening ΔE–E maps without a grid, counting their charges from one or two labels, and naming their isotopes by stated rules</i>. Препринт готовится. Программа: Cordeau 0.3.0, Zenodo, <a href="https://doi.org/10.5281/zenodo.25100770">doi:10.5281/zenodo.25100770</a>.',
  'c.p2': 'Файл <code>CITATION.cff</code> в корне репозитория содержит ссылку в виде, понятном GitHub и Zenodo.',
  'c.auth': '<b>Автор.</b> Antonin Valente, Academia Valente (Франция).', 'c.lic': '<b>Лицензия.</b> MIT для кода. Карта-пример восстановлена по опубликованному рисунку, указанному выше.',
  'x.e': 'остаточная энергия', 'x.de': 'потери энергии', 'x.u': 'выпрямленная координата', 'x.label': 'ваша метка',
  'x.s0': 'Карта как она измерена: одна изогнутая линия на элемент.', 'x.s1': 'Те же события, развёрнутые общей для всех линий кривой.', 'x.s2': 'Прямые полосы. Какая из них какая?',
  'x.s3': 'Одна метка, и остальные отсчитываются от неё.', 'x.s4': 'Имена возвращаются на карту.' });

/* ---------- 中文 ---------- */
Object.assign(I18N.TXT.zh, {
  'n.how': '工作原理', 'n.num': '可以期待什么', 'n.app': '应用程序', 'n.install': '安装', 'n.tested': '如何检验', 'n.data': '征集数据', 'n.cite': '引用',
  'by': 'ΔE–E 图读取器 · 作者 Antonin Valente',
  'h.h1': '输入一张图。<br>输出拉直并命名的线。',
  'h.chapo': '不需要手工画网格，也不需要知道增益。Cordeau 找出 ΔE–E 图中的线并把它们拉直。告诉它一两条你认得的线，它就从那里数出其余的线，并说明哪些名称有保证。',
  'h.open': '打开应用程序', 'h.src': '源代码',
  'h.note': '代码以 MIT 许可证开放。只在公开数据上检验。本页每个数字都注明来自已发表的真实图还是模拟图。',
  's.schema': '示意图', 's.real': '真实图', 's.sim': '模拟图',
  'w.h2': '三个步骤，一个想法',
  'w.chapo': '在 ΔE–E 图中，每种元素画出一条线。同一张图的所有线都是同一条曲线的副本，只是按一个随电荷增大的因子拉伸。Cordeau 测量这一条曲线，其余的由拉伸完成。',
  'w.1t': '找出线', 'w.1p': 'Cordeau 沿着图的脊线走。它不需要起点，也不需要画好的网格。',
  'w.2t': '把线拉直', 'w.2p': '它拟合所有线共有的那条曲线，然后把整张图展开。每条线变成一条水平带，每个事件得到一个坐标，说明它落在哪条带上。',
  'w.3t': '给线命名', 'w.3p': '<b>只用图本身</b>，它给出第一个名称，误差在几个单位以内。<b>有一两个标签时</b>（束斑、一条已知的线），它从标签开始数线，并把每个名称标为有保证或无保证。',
  'w.lt': '图本身说不出的事',
  'w.lp': '论文证明了一个限制：在增益未知时，线的间距只能把电荷确定到相差一个整体平移。因此只用图时名称的误差在 ±4 以内，而一个标签就足以消除疑问。Cordeau 不隐瞒这个限制，而是把它报告出来。',
  'u.h2': '如实的数字',
  'u.chapo': '方法在见过的图上调试，然后在没见过的图上评判：事先写明的模拟系列，以及对已发表图的四次盲测。真实图很少，所以它们的数字误差范围很宽。',
  'u.c1n': '5<small>/ 12</small>', 'u.c1': '<b>只用图时，第一个名称在 ±4 以内。</b>十二张从未见过的已发表图。95 % 区间：19 % 到 68 %。',
  'u.c2n': '0<small>错 / 17</small>', 'u.c2': '<b>有标签时的有保证名称。</b>五张图上十七个不同的名称，没有一个错。样本这么少，不能排除高达 45 % 的错误率。',
  'u.c3n': '0<small>/ 1003</small>', 'u.c3': '<b>两个标签时，出现错误的有保证名称的图。</b>一个标签时：1017 张中有 10 张。把混合峰也算上：1006 张中 1 张，1020 张中 43 张。',
  'u.tq': '问题', 'u.tr': '已发表的真实图',
  'u.r1q': '没有标签时，第一个名称在 ±4 以内吗？', 'u.r1s': '约 97 %（两个事先确定的系列：96.8 % 和 97.7 %）', 'u.r1r': '<span class="bof">12 张中 5 张</span>',
  'u.r2q': '没有标签时，第一个名称完全正确吗？', 'u.r2s': '约 30 %（±1 以内 66 %，±2 以内 87 %）', 'u.r2r': '这不是承诺的内容：请加一个标签',
  'u.r3q': '两个标签时，有保证的名称会错吗？', 'u.r3s': '<span class="ok">1003 张图中 0 张</span>', 'u.r3r': '<span class="ok">17 个名称中 0 个</span>（一个或两个标签），样本小',
  'u.r4q': '一个标签时，有保证的名称会错吗？', 'u.r4s': '<span class="bof">1017 张图中 10 张</span>', 'u.r4r': '已计入上一行',
  'u.ft': '目前在哪里会失败', 'u.fp': '当图能分开同位素时，Cordeau 可能把同位素的线当作元素来数。当一种元素形成很密的带时，这条带可能被分成几条线。两种情况下都会数得太快。在图的高处放一个标签可以暴露问题：与计数不符的两个标签会被报告为不相容。',
  'u.at': '它的假设', 'u.ap': '标签被认为是正确的。探测器望远镜的类型和标称厚度由用户给出。保证只针对元素名称。质量数遵循一条规则：每个电荷中最强的峰是最稳定的同位素，只有一条线的元素放在它最稳定的同位素上。它们是指定的，没有保证。',
  't.h2': '在一张已发表的图上试一试',
  't.p1': '应用程序提供五张测试图：一张由 ChAKRA 阵列的图重建的 Si–Si 图（Kundu <i>et al.</i>，<a href="https://arxiv.org/abs/1904.06406">arXiv:1904.06406</a>）和四张模拟图（其中一张能分开同位素）。读取其中一张，切换到拉直视图，然后点击一条线并说明它是哪种元素。检验图显示每条线的宽度、高斯拟合以及相邻线之间的分离度。多张图可以成批读取。',
  't.p2': '<b>在浏览器中。</b>无需安装。计算在页面内进行，图不会离开你的电脑。第一次读取需要一两分钟。',
  't.p3': '<b>在你的机器上。</b>同一个页面，由一个本地小程序提供：一次读取约 20 秒。',
  'i.h2': '四行命令即可运行', 'i.note': '已在 Python 3.12 和 3.13 上测试。无需编译，没有其他依赖。',
  'i.cli': '命令行', 'i.clinote': '标签写作 <code>x,y,Z</code>：图上的一个点和它所在线的电荷数。',
  'i.py': '在 Python 中', 'i.check': '检查安装', 'i.checknote': '重新运行第四次盲测的公开图，并把 42 项输出与为论文冻结的输出比较。',
  'e.h2': '先冻结，后评判',
  'e.1t': '冻结的代码', 'e.1p': '每次试验之前，代码都被存档，其 SHA-256 哈希写入日志。本仓库中的引擎与这些存档中的代码逐字节相同：可用 <code>moteur/EMPREINTES.sha256</code> 核对。',
  'e.2t': '事先写好的判据', 'e.2p': '每次试验的通过与失败规则都在运行之前写好。未通过自身规则的改动没有被采用，论文中列出了它们。',
  'e.3t': '对真实图的盲测', 'e.3p': '冻结的代码四次读取它从未见过的已发表图，每次只运行一遍。失败与成功一并报告：就是上面 12 张中的 7 张。',
  'd.h2': '你的探测器的图可以让它更好',
  'd.chapo': 'Cordeau 只在很少的真实图上评判过：十二张已发表的图。我们在征集任何探测器望远镜的真实 ΔE–E 图，以便在它从未检验过的地方检验它。',
  'd.1t': '我们需要什么', 'd.1p': 'Si–Si、Si–CsI 或其他望远镜的 ΔE–E 图，事件列表或直方图均可。它应当失败的图与它应当成功的图同样有用：同位素分开的图、重离子、薄的第一层。',
  'd.2t': '条件', 'd.2p': '数据必须是<b>开放</b>的，并能以 <b>MIT 许可证</b>共享，与代码相同。请保持轻量：总共<b>不超过 500 MB</b>。请说明望远镜（类型、标称厚度），如果知道，也请给出几条线的名称。',
  'd.3t': '你能得到什么', 'd.3p': '我们用冻结的读取器处理你的图，并告诉你结果。你的数据带来的改进会并入本项目，你的贡献会被注明。',
  'd.how': '提供数据：在仓库中提交 issue',
  'c.h2': '论文与引用',
  'c.p1': 'A. Valente, <i>Cordeau: straightening ΔE–E maps without a grid, counting their charges from one or two labels, and naming their isotopes by stated rules</i>。预印本正在准备中。软件：Cordeau 0.3.0，Zenodo，<a href="https://doi.org/10.5281/zenodo.25100770">doi:10.5281/zenodo.25100770</a>。',
  'c.p2': '仓库根目录下的 <code>CITATION.cff</code> 文件以 GitHub 和 Zenodo 可读取的形式给出引用信息。',
  'c.auth': '<b>作者。</b>Antonin Valente，Academia Valente（法国）。', 'c.lic': '<b>许可证。</b>代码采用 MIT 许可证。示例图由上文引用的已发表图重建。',
  'x.e': '剩余能量', 'x.de': '能量损失', 'x.u': '拉直后的坐标', 'x.label': '你的标签',
  'x.s0': '测量得到的图：每种元素一条弯曲的线。', 'x.s1': '同样的事件，被所有线共有的那条曲线展开。', 'x.s2': '笔直的带。哪条是哪种元素？',
  'x.s3': '一个标签，其余的线从它开始数。', 'x.s4': '名称回到图上。' });

/* ---------- 日本語 ---------- */
Object.assign(I18N.TXT.ja, {
  'n.how': 'しくみ', 'n.num': '期待できること', 'n.app': 'アプリ', 'n.install': 'インストール', 'n.tested': '検証の方法', 'n.data': 'データ募集', 'n.cite': '引用',
  'by': 'ΔE–E マップリーダー · 作者 Antonin Valente',
  'h.h1': 'マップを1枚入れる。<br>まっすぐで名前の付いた線が出てくる。',
  'h.chapo': 'グリッドを手で描く必要はありません。ゲインを知る必要もありません。Cordeau は ΔE–E マップの線を見つけ、まっすぐにします。見覚えのある線を1本か2本教えると、そこから残りの線を数え、どの名前を保証するかを示します。',
  'h.open': 'アプリを開く', 'h.src': 'ソースコード',
  'h.note': 'コードは MIT ライセンスで公開しています。検証には公開データだけを使いました。このページの数値には、公表された実際のマップによるものか、シミュレーションによるものかを必ず示しています。',
  's.schema': '模式図', 's.real': '実データの図', 's.sim': 'シミュレーション',
  'w.h2': '3つの手順、1つの考え方',
  'w.chapo': 'ΔE–E マップでは、元素ごとに1本の線が現れます。1枚のマップの線はすべて、同じ1本の曲線を電荷とともに大きくなる倍率で引き伸ばしたものです。Cordeau はその1本の曲線を測り、あとは引き伸ばしが片付けます。',
  'w.1t': '線を見つける', 'w.1p': 'Cordeau はマップの尾根をたどります。出発点も、描かれたグリッドも必要ありません。',
  'w.2t': 'まっすぐにする', 'w.2p': 'すべての線に共通する曲線を当てはめ、マップ全体を伸ばします。各線は水平な帯になり、各イベントにはどの帯の上にあるかを示す座標が与えられます。',
  'w.3t': '名前を付ける', 'w.3p': '<b>マップだけ</b>の場合、数単位以内で正しい最初の名前を提案します。<b>ラベルが1つか2つある場合</b>（ビームスポット、既知の線）、ラベルから線を数え、それぞれの名前に「保証あり」か「保証なし」かを付けます。',
  'w.lt': 'マップだけでは分からないこと',
  'w.lp': '論文は1つの限界を証明しています。ゲインが分からないかぎり、線の間隔からは電荷が一定のずれを除いてしか決まりません。そのためマップだけでは名前は ±4 以内となり、ラベルが1つあれば疑いが消えます。Cordeau はこの限界を隠さず、報告します。',
  'u.h2': 'ありのままの数値',
  'u.chapo': 'この方法は既に見たマップで調整し、見たことのないマップで評価しました。あらかじめ決めておいたシミュレーションの系列と、公表された図に対する4回のブラインドテストです。実際の図は少ないため、その数値の誤差幅は広くなります。',
  'u.c1n': '5<small>/ 12</small>', 'u.c1': '<b>マップだけで、最初の名前が ±4 以内。</b>初めて読む公表済みの図12枚。95 % 区間は 19〜68 %。',
  'u.c2n': '0<small>誤り / 17</small>', 'u.c2': '<b>ラベルを使った「保証あり」の名前。</b>5枚の図で17個の異なる名前、誤りは0。これほど少数では、最大 45 % の誤り率を否定できません。',
  'u.c3n': '0<small>/ 1003</small>', 'u.c3': '<b>ラベル2つで「保証あり」の名前が誤っていたマップ。</b>ラベル1つでは 1017 枚中 10 枚。混ざったピークも数えると 1006 枚中 1 枚、1020 枚中 43 枚。',
  'u.tq': '問い', 'u.tr': '公表された実際の図',
  'u.r1q': 'ラベルなしで、最初の名前は ±4 以内か', 'u.r1s': '約 97 %（事前に決めた2系列で 96.8 % と 97.7 %）', 'u.r1r': '<span class="bof">12 枚中 5 枚</span>',
  'u.r2q': 'ラベルなしで、最初の名前は完全に正しいか', 'u.r2s': '約 30 %（±1 以内 66 %、±2 以内 87 %）', 'u.r2r': 'それは主張していません。ラベルを使ってください',
  'u.r3q': 'ラベル2つで、「保証あり」の名前は誤るか', 'u.r3s': '<span class="ok">1003 枚中 0 枚</span>', 'u.r3r': '<span class="ok">17 個中 0 個</span>（ラベル1つまたは2つ）、標本は小さい',
  'u.r4q': 'ラベル1つで、「保証あり」の名前は誤るか', 'u.r4s': '<span class="bof">1017 枚中 10 枚</span>', 'u.r4r': '上の行に含めています',
  'u.ft': '現在うまくいかない場合', 'u.fp': 'マップが同位体を分離していると、Cordeau は同位体の線を元素として数えてしまうことがあります。1つの元素が非常に濃い帯を作ると、その帯が複数の線に分かれることがあります。どちらの場合も数え方が速くなりすぎます。マップの上のほうにラベルを置くと問題が表に出ます。計数と合わない2つのラベルは「両立しない」と報告されます。',
  'u.at': '前提としていること', 'u.ap': 'ラベルは正しいものとして扱います。テレスコープの種類と公称の厚さは利用者が与えます。保証の対象は元素の名前だけです。質量数は規則に従います。各電荷で最も強いピークが最も安定な同位体で、線が 1 本だけの元素は最も安定な同位体に置きます。割り当てであり、保証ではありません。',
  't.h2': '公表されたマップで試す',
  't.p1': 'アプリには5枚のテスト用マップがあります。ChAKRA 検出器アレイの図から再構成した Si–Si マップ（Kundu <i>et al.</i>、<a href="https://arxiv.org/abs/1904.06406">arXiv:1904.06406</a>）と、4枚のシミュレーションマップ（うち1枚は同位体が分離）です。1枚を読み取り、まっすぐにした表示に切り替え、線をクリックしてどの元素かを指定してください。確認用の図には、各線の幅、ガウス関数の当てはめ、隣り合う線の分離が表示されます。複数のマップをまとめて読むこともできます。',
  't.p2': '<b>ブラウザーで。</b>インストールは不要です。計算はページの中で行われ、マップがあなたのコンピューターの外に出ることはありません。最初の読み取りには1〜2分かかります。',
  't.p3': '<b>手元のコンピューターで。</b>同じページを小さなローカルプログラムが提供します。読み取りは約 20 秒です。',
  'i.h2': '4行で動きます', 'i.note': 'Python 3.12 と 3.13 で確認しました。コンパイルは不要で、ほかの依存もありません。',
  'i.cli': 'コマンドラインから', 'i.clinote': 'ラベルは <code>x,y,Z</code> と書きます。マップ上の点と、その点がのっている線の電荷です。',
  'i.py': 'Python から', 'i.check': 'インストールの確認', 'i.checknote': '4回目のブラインドテストの公開マップを再実行し、42 個の出力を論文のために凍結した出力と比べます。',
  'e.h2': 'まず凍結、それから評価',
  'e.1t': '凍結したコード', 'e.1p': '各試験の前にコードをアーカイブし、その SHA-256 ハッシュを記録に書きました。このリポジトリのエンジンは、それらのアーカイブのコードとバイト単位で同一です。<code>moteur/EMPREINTES.sha256</code> で確認できます。',
  'e.2t': '事前に書いた基準', 'e.2p': '各試験の合格・不合格の規則は実行前に書きました。自らの規則を満たさなかった変更は採用せず、論文に列挙しています。',
  'e.3t': '実際の図でのブラインドテスト', 'e.3p': '凍結したコードが、見たことのない公表済みの図を、1回だけの実行で4度読みました。失敗も成功と並べて報告しています。上の「12 枚中 7 枚」がそれです。',
  'd.h2': 'あなたの検出器のマップが改良に役立ちます',
  'd.chapo': 'Cordeau を評価した実際のマップは多くありません。公表済みの図12枚だけです。これまで試されていない条件で検証するために、どのテレスコープのものでも実際の ΔE–E マップを探しています。',
  'd.1t': '探しているもの', 'd.1p': 'Si–Si、Si–CsI、その他のテレスコープの ΔE–E マップ。イベントのリストでもヒストグラムでもかまいません。失敗しそうなマップも、成功しそうなマップと同じくらい役に立ちます。同位体が分離したもの、重イオン、薄い1段目などです。',
  'd.2t': '条件', 'd.2p': 'データは<b>公開</b>されていて、コードと同じ <b>MIT ライセンス</b>で共有できる必要があります。軽くしてください。合計で <b>500 MB 未満</b>。テレスコープ（種類、公称の厚さ）と、分かればいくつかの線の名前を教えてください。',
  'd.3t': '得られるもの', 'd.3p': '凍結したリーダーであなたのマップを読み、結果をお伝えします。あなたのデータから得られた改良はプロジェクトに取り込み、貢献を明記します。',
  'd.how': 'データを提案する：リポジトリで issue を作成',
  'c.h2': '論文と引用',
  'c.p1': 'A. Valente, <i>Cordeau: straightening ΔE–E maps without a grid, counting their charges from one or two labels, and naming their isotopes by stated rules</i>。プレプリントを準備中です。ソフトウェア：Cordeau 0.3.0、Zenodo、<a href="https://doi.org/10.5281/zenodo.25100770">doi:10.5281/zenodo.25100770</a>。',
  'c.p2': 'リポジトリのルートにある <code>CITATION.cff</code> に、GitHub と Zenodo が読める形式で引用情報があります。',
  'c.auth': '<b>作者。</b>Antonin Valente、Academia Valente（フランス）。', 'c.lic': '<b>ライセンス。</b>コードは MIT。例のマップは、上に引用した公表済みの図から再構成したものです。',
  'x.e': '残留エネルギー', 'x.de': 'エネルギー損失', 'x.u': 'まっすぐにした座標', 'x.label': 'あなたのラベル',
  'x.s0': '測定されたままのマップ。元素ごとに曲がった線が1本。', 'x.s1': '同じイベントを、すべての線に共通の曲線で伸ばしたもの。', 'x.s2': 'まっすぐな帯。どれがどの元素でしょうか。',
  'x.s3': 'ラベルを1つ。残りはそこから数えます。', 'x.s4': '名前がマップに戻ります。' });

/* ---------- 한국어 ---------- */
Object.assign(I18N.TXT.ko, {
  'n.how': '작동 원리', 'n.num': '기대할 수 있는 것', 'n.app': '앱', 'n.install': '설치', 'n.tested': '검증 방법', 'n.data': '데이터 모집', 'n.cite': '인용',
  'by': 'ΔE–E 맵 리더 · 만든 이 Antonin Valente',
  'h.h1': '맵 한 장을 넣으면<br>곧고 이름 붙은 선이 나옵니다.',
  'h.chapo': '손으로 격자를 그릴 필요가 없습니다. 이득을 알 필요도 없습니다. Cordeau는 ΔE–E 맵의 선을 찾아 곧게 폅니다. 알아볼 수 있는 선을 하나나 둘 알려 주면 거기서부터 나머지 선을 세고, 어떤 이름을 보증하는지 알려 줍니다.',
  'h.open': '앱 열기', 'h.src': '소스 코드',
  'h.note': '코드는 MIT 라이선스로 공개합니다. 공개 데이터로만 검증했습니다. 이 페이지의 모든 수치에는 발표된 실제 맵에서 나온 것인지 시뮬레이션 맵에서 나온 것인지 표시했습니다.',
  's.schema': '모식도', 's.real': '실제 그림', 's.sim': '시뮬레이션 맵',
  'w.h2': '세 단계, 하나의 생각',
  'w.chapo': 'ΔE–E 맵에서는 원소마다 선 하나가 나타납니다. 한 맵의 모든 선은 같은 곡선 하나를 전하와 함께 커지는 배율로 늘인 것입니다. Cordeau는 그 곡선 하나를 측정하고, 나머지는 늘이기가 해결합니다.',
  'w.1t': '선 찾기', 'w.1p': 'Cordeau는 맵의 능선을 따라갑니다. 출발점도, 그려 놓은 격자도 필요 없습니다.',
  'w.2t': '곧게 펴기', 'w.2p': '모든 선에 공통인 곡선을 맞춘 다음 맵 전체를 폅니다. 각 선은 수평 띠가 되고, 각 사건은 어느 띠 위에 있는지 알려 주는 좌표를 받습니다.',
  'w.3t': '이름 붙이기', 'w.3p': '<b>맵만으로</b>는 몇 단위 이내로 맞는 첫 이름을 제안합니다. <b>라벨이 하나나 둘 있으면</b>(빔 스폿, 알고 있는 선) 라벨에서부터 선을 세고, 각 이름에 보증 여부를 표시합니다.',
  'w.lt': '맵만으로는 알 수 없는 것',
  'w.lp': '논문은 한 가지 한계를 증명합니다. 이득을 모르는 한, 선의 간격으로는 전하가 일정한 이동만큼의 차이를 남기고서만 정해집니다. 그래서 맵만으로는 이름이 ±4 이내이고, 라벨 하나면 의문이 사라집니다. Cordeau는 이 한계를 숨기지 않고 알려 줍니다.',
  'u.h2': '있는 그대로의 수치',
  'u.chapo': '이 방법은 이미 본 맵으로 조정하고, 본 적 없는 맵으로 평가했습니다. 미리 정해 둔 시뮬레이션 계열과, 발표된 그림에 대한 네 차례의 블라인드 테스트입니다. 실제 그림은 수가 적어서 그 수치의 오차 폭이 넓습니다.',
  'u.c1n': '5<small>/ 12</small>', 'u.c1': '<b>맵만으로, 첫 이름이 ±4 이내.</b> 처음 보는 발표된 그림 12장. 95 % 구간: 19~68 %.',
  'u.c2n': '0<small>오류 / 17</small>', 'u.c2': '<b>라벨을 쓴 보증된 이름.</b> 그림 다섯 장에서 서로 다른 이름 17개, 틀린 것은 없음. 이렇게 수가 적으면 최대 45 %의 오류율을 배제할 수 없습니다.',
  'u.c3n': '0<small>/ 1003</small>', 'u.c3': '<b>라벨 둘일 때, 보증된 이름이 틀린 맵.</b> 라벨 하나일 때: 1017장 중 10장. 섞인 봉우리까지 세면: 1006장 중 1장, 1020장 중 43장.',
  'u.tq': '질문', 'u.tr': '발표된 실제 그림',
  'u.r1q': '라벨 없이 첫 이름이 ±4 이내인가?', 'u.r1s': '약 97 % (미리 정한 두 계열에서 96.8 %와 97.7 %)', 'u.r1r': '<span class="bof">12장 중 5장</span>',
  'u.r2q': '라벨 없이 첫 이름이 정확한가?', 'u.r2s': '약 30 % (±1 이내 66 %, ±2 이내 87 %)', 'u.r2r': '그것은 주장하지 않습니다. 라벨을 쓰세요',
  'u.r3q': '라벨 둘일 때 보증된 이름이 틀리는가?', 'u.r3s': '<span class="ok">1003장 중 0장</span>', 'u.r3r': '<span class="ok">17개 중 0개</span> (라벨 하나 또는 둘), 작은 표본',
  'u.r4q': '라벨 하나일 때 보증된 이름이 틀리는가?', 'u.r4s': '<span class="bof">1017장 중 10장</span>', 'u.r4r': '윗줄에 함께 셌습니다',
  'u.ft': '지금 실패하는 경우', 'u.fp': '맵이 동위원소를 분리해 보이면 Cordeau가 동위원소 선을 원소로 셀 수 있습니다. 한 원소가 아주 진한 띠를 만들면 그 띠가 여러 선으로 갈라질 수 있습니다. 두 경우 모두 계수가 너무 빨리 나아갑니다. 맵의 높은 곳에 라벨을 두면 문제가 드러납니다. 계수와 맞지 않는 두 라벨은 서로 맞지 않는다고 보고됩니다.',
  'u.at': '전제하는 것', 'u.ap': '라벨은 옳다고 가정합니다. 텔레스코프의 종류와 공칭 두께는 사용자가 줍니다. 보증은 원소 이름에만 해당합니다. 질량수는 규칙을 따릅니다. 각 전하에서 가장 강한 봉우리가 가장 안정한 동위원소이고, 선이 하나뿐인 원소는 가장 안정한 동위원소에 놓습니다. 지정된 것이며 보증된 것은 아닙니다.',
  't.h2': '발표된 맵으로 시험해 보세요',
  't.p1': '앱에는 시험용 맵 다섯 장이 있습니다. ChAKRA 검출기 배열의 그림에서 재구성한 Si–Si 맵(Kundu <i>et al.</i>, <a href="https://arxiv.org/abs/1904.06406">arXiv:1904.06406</a>)과 시뮬레이션 맵 네 장(그중 한 장은 동위원소가 분리됨)입니다. 하나를 읽고, 곧게 편 보기로 바꾼 다음, 선을 클릭하고 어떤 원소인지 지정하세요. 점검용 그림은 각 선의 너비, 가우스 맞춤, 이웃한 선 사이의 분리도를 보여 줍니다. 여러 맵을 한꺼번에 읽을 수도 있습니다.',
  't.p2': '<b>브라우저에서.</b> 설치할 것이 없습니다. 엔진이 페이지 안에서 돌아가므로 맵은 여러분의 컴퓨터를 벗어나지 않습니다. 첫 읽기에는 1~2분이 걸립니다.',
  't.p3': '<b>내 컴퓨터에서.</b> 같은 페이지를 작은 로컬 프로그램이 제공합니다. 읽기 한 번에 약 20초입니다.',
  'i.h2': '네 줄이면 실행됩니다', 'i.note': 'Python 3.12와 3.13에서 확인했습니다. 컴파일할 것도, 다른 의존성도 없습니다.',
  'i.cli': '명령줄에서', 'i.clinote': '라벨은 <code>x,y,Z</code>로 씁니다. 맵 위의 한 점과 그 점이 놓인 선의 전하입니다.',
  'i.py': 'Python에서', 'i.check': '설치 확인', 'i.checknote': '네 번째 블라인드 테스트의 공개 맵을 다시 실행하여 출력 42개를 논문을 위해 동결한 출력과 비교합니다.',
  'e.h2': '먼저 동결하고, 그다음 평가',
  'e.1t': '동결된 엔진', 'e.1p': '시험마다 그 전에 코드를 보관하고 SHA-256 해시를 기록에 적었습니다. 이 저장소의 엔진은 그 보관본의 코드와 바이트 단위로 같습니다. <code>moteur/EMPREINTES.sha256</code>으로 확인할 수 있습니다.',
  'e.2t': '미리 적어 둔 기준', 'e.2p': '시험마다 통과와 실패의 규칙을 실행 전에 적어 두었습니다. 자신의 규칙을 통과하지 못한 변경은 채택하지 않았고, 논문에 그 목록이 있습니다.',
  'e.3t': '실제 그림에 대한 블라인드 테스트', 'e.3p': '동결된 코드가 본 적 없는 발표된 그림을 단 한 번의 실행으로 네 차례 읽었습니다. 실패도 성공과 함께 보고합니다. 위의 12장 중 7장이 그것입니다.',
  'd.h2': '여러분 검출기의 맵이 이것을 더 좋게 만들 수 있습니다',
  'd.chapo': 'Cordeau는 적은 수의 실제 맵으로 평가되었습니다. 발표된 그림 12장입니다. 아직 시험해 보지 못한 조건에서 시험하기 위해 어떤 텔레스코프의 것이든 실제 ΔE–E 맵을 찾고 있습니다.',
  'd.1t': '찾고 있는 것', 'd.1p': 'Si–Si, Si–CsI 또는 다른 텔레스코프의 ΔE–E 맵. 사건 목록이든 히스토그램이든 좋습니다. 실패할 만한 맵도 성공할 만한 맵만큼 쓸모가 있습니다. 동위원소가 분리된 맵, 무거운 이온, 얇은 첫째 단 등입니다.',
  'd.2t': '조건', 'd.2p': '데이터는 <b>공개</b>되어 있고 코드와 같은 <b>MIT 라이선스</b>로 공유할 수 있어야 합니다. 가볍게 유지해 주세요. 모두 합쳐 <b>500 MB 미만</b>입니다. 텔레스코프(종류, 공칭 두께)와, 알고 있다면 몇몇 선의 이름을 알려 주세요.',
  'd.3t': '얻을 수 있는 것', 'd.3p': '동결된 리더로 여러분의 맵을 읽고 결과를 알려 드립니다. 여러분의 데이터로 얻은 개선은 프로젝트에 반영하고, 기여를 명시합니다.',
  'd.how': '데이터 제안하기: 저장소에 이슈 등록',
  'c.h2': '논문과 인용',
  'c.p1': 'A. Valente, <i>Cordeau: straightening ΔE–E maps without a grid, counting their charges from one or two labels, and naming their isotopes by stated rules</i>. 프리프린트를 준비 중입니다. 소프트웨어: Cordeau 0.3.0, Zenodo, <a href="https://doi.org/10.5281/zenodo.25100770">doi:10.5281/zenodo.25100770</a>.',
  'c.p2': '저장소 최상위의 <code>CITATION.cff</code> 파일에 GitHub와 Zenodo가 읽을 수 있는 형식의 인용 정보가 있습니다.',
  'c.auth': '<b>만든 이.</b> Antonin Valente, Academia Valente (프랑스).', 'c.lic': '<b>라이선스.</b> 코드는 MIT. 예제 맵은 위에 인용한 발표된 그림에서 재구성한 것입니다.',
  'x.e': '잔여 에너지', 'x.de': '에너지 손실', 'x.u': '곧게 편 좌표', 'x.label': '내 라벨',
  'x.s0': '측정된 그대로의 맵: 원소마다 굽은 선 하나.', 'x.s1': '같은 사건들을 모든 선이 공유하는 곡선으로 편 모습.', 'x.s2': '곧은 띠들. 어느 것이 어느 원소일까요?',
  'x.s3': '라벨 하나, 그리고 나머지는 거기서부터 셉니다.', 'x.s4': '이름이 맵으로 돌아갑니다.' });
/* ---------- contact: talks and collaborations ---------- */
Object.assign(I18N.TXT.fr, {"n.contact": "Contact", "k.h2": "Une présentation, une collaboration ? Écrivez-moi", "k.chapo": "Si vous souhaitez une présentation de ce travail pour votre équipe, un séminaire, ou travailler ensemble sur des données de détecteurs, n'hésitez pas à me contacter.", "k.1t": "Présentations", "k.1p": "Un séminaire ou un exposé pour votre équipe sur la méthode et ses tests.", "k.2t": "Collaborations", "k.2p": "Essayer le lecteur sur vos télescopes, l'adapter à un autre détecteur, ou tout projet d'identification de particules et de données de détecteurs.", "k.b1": "M'écrire par valenteanalysis.com", "k.b2": "Ou ouvrir un ticket sur le dépôt"});
Object.assign(I18N.TXT.it, {"n.contact": "Contatto", "k.h2": "Una presentazione, una collaborazione? Scrivetemi", "k.chapo": "Se desiderate una presentazione di questo lavoro per il vostro gruppo, un seminario, o lavorare insieme su dati di rivelatori, non esitate a contattarmi.", "k.1t": "Presentazioni", "k.1p": "Un seminario o un intervento per il vostro gruppo sul metodo e sulle sue prove.", "k.2t": "Collaborazioni", "k.2p": "Provare il lettore sui vostri telescopi, adattarlo a un altro rivelatore, o qualsiasi progetto di identificazione di particelle e di dati di rivelatori.", "k.b1": "Scrivermi tramite valenteanalysis.com", "k.b2": "Oppure aprire una segnalazione sul deposito"});
Object.assign(I18N.TXT.ru, {"n.contact": "Контакты", "k.h2": "Доклад или сотрудничество? Напишите мне", "k.chapo": "Если вам нужен доклад об этой работе для вашей группы, семинар или вы хотите вместе работать с данными детекторов — обращайтесь, не стесняйтесь.", "k.1t": "Доклады", "k.1p": "Семинар или выступление для вашей группы о методе и его проверках.", "k.2t": "Сотрудничество", "k.2p": "Опробовать программу на ваших телескопах, приспособить её к другому детектору или любой проект по идентификации частиц и данным детекторов.", "k.b1": "Написать мне через valenteanalysis.com", "k.b2": "Или создать обращение (issue) в репозитории"});
Object.assign(I18N.TXT.zh, {"n.contact": "联系", "k.h2": "想要报告或合作？请联系我", "k.chapo": "如果你希望我为你的团队介绍这项工作、做一次学术报告，或者一起处理探测器数据，欢迎随时联系我。", "k.1t": "报告", "k.1p": "为你的团队做一次关于方法及其检验的学术报告。", "k.2t": "合作", "k.2p": "在你的望远镜上试用这个读取器，把它改用于另一种探测器，或任何有关粒子鉴别和探测器数据的项目。", "k.b1": "通过 valenteanalysis.com 给我留言", "k.b2": "或在仓库中提交 issue"});
Object.assign(I18N.TXT.ja, {"n.contact": "連絡先", "k.h2": "講演や共同研究のご相談はお気軽に", "k.chapo": "この研究についてグループ向けの発表やセミナーをご希望の場合、あるいは検出器データで一緒に取り組みたい場合は、遠慮なくご連絡ください。", "k.1t": "講演", "k.1p": "手法とその検証について、グループ向けのセミナーや発表を行います。", "k.2t": "共同研究", "k.2p": "お手元のテレスコープでリーダーを試す、別の検出器に合わせる、そのほか粒子識別や検出器データに関する計画など。", "k.b1": "valenteanalysis.com から連絡する", "k.b2": "またはリポジトリで issue を作成"});
Object.assign(I18N.TXT.ko, {"n.contact": "연락", "k.h2": "발표나 공동 연구를 원하시면 연락 주세요", "k.chapo": "이 연구에 대한 그룹 발표나 세미나를 원하시거나, 검출기 데이터로 함께 일하고 싶으시면 주저하지 말고 연락 주세요.", "k.1t": "발표", "k.1p": "방법과 그 검증에 대해 그룹을 위한 세미나나 발표를 합니다.", "k.2t": "공동 연구", "k.2p": "여러분의 텔레스코프에 리더를 시험하거나, 다른 검출기에 맞추거나, 입자 식별과 검출기 데이터에 관한 어떤 프로젝트든.", "k.b1": "valenteanalysis.com 으로 연락하기", "k.b2": "또는 저장소에 이슈 등록"});
/* ---------- how it works: isotopes after the elements ---------- */
Object.assign(I18N.TXT.fr, {"w.it": "Puis les isotopes", "w.ip": "Une fois les éléments fixés par deux étiquettes, les données sont regroupées autour de chaque élément, et les pics isotopiques sont cherchés dans chaque groupe. Dans un groupe, le pic le plus intense est pris pour l'isotope le plus stable ; les autres sont nommés par leur distance à lui. Le résultat est montré sur une carte N–Z. Cette étape n'a été éprouvée que sur des cartes simulées."});
Object.assign(I18N.TXT.it, {"w.it": "Poi gli isotopi", "w.ip": "Una volta fissati gli elementi con due etichette, i dati sono raggruppati attorno a ogni elemento, e i picchi isotopici sono cercati in ogni gruppo. In un gruppo, il picco più intenso è preso per l'isotopo più stabile; gli altri sono nominati in base alla loro distanza da esso. Il risultato è mostrato su una carta N–Z. Questo passo è stato provato solo su mappe simulate."});
Object.assign(I18N.TXT.ru, {"w.it": "Затем изотопы", "w.ip": "Когда две метки закрепили элементы, данные собираются вокруг каждого элемента, и в каждой группе ищутся изотопные пики. В группе самый интенсивный пик принимается за самый стабильный изотоп; остальные названы по расстоянию до него. Результат показан на карте N–Z. Этот шаг проверен только на смоделированных картах."});
Object.assign(I18N.TXT.zh, {"w.it": "然后是同位素", "w.ip": "两个标签确定元素之后，数据按元素归组，并在每组中寻找同位素峰。每组中最强的峰被当作最稳定的同位素；其余的峰按它们到该峰的距离命名。结果显示在 N–Z 图上。这一步只在模拟图上检验过。"});
Object.assign(I18N.TXT.ja, {"w.it": "次に同位体", "w.ip": "2 つのラベルで元素が決まると、データを各元素のまわりにまとめ、各グループの中で同位体のピークを探します。グループの中で最も強いピークを最も安定な同位体とみなし、ほかのピークはそこからの距離で名前を付けます。結果は N–Z 図に示します。この手順の検証はシミュレーションのマップだけで行っています。"});
Object.assign(I18N.TXT.ko, {"w.it": "그다음 동위원소", "w.ip": "라벨 두 개로 원소가 정해지면, 데이터를 각 원소 주위로 묶고 각 묶음 안에서 동위원소 봉우리를 찾습니다. 묶음 안에서 가장 강한 봉우리를 가장 안정한 동위원소로 보고, 나머지는 그 봉우리까지의 거리로 이름을 붙입니다. 결과는 N–Z 도표에 보여 줍니다. 이 단계는 시뮬레이션 맵에서만 검증했습니다."});
Object.assign(I18N.TXT.fr, {"w.ip": "Une fois les éléments fixés par deux étiquettes, les données sont regroupées autour de chaque élément, et des gaussiennes sont ajustées sur la projection de chaque groupe, une par isotope : l'aire d'une gaussienne est l'intensité de son isotope. Dans un groupe, le pic le plus intense est pris pour l'isotope le plus stable ; les autres sont nommés par leur distance à lui. Le résultat est montré sur une carte N–Z. Cette étape n'a été éprouvée que sur des cartes simulées."});
Object.assign(I18N.TXT.it, {"w.ip": "Una volta fissati gli elementi con due etichette, i dati sono raggruppati attorno a ogni elemento, e sulla proiezione di ogni gruppo vengono adattate delle gaussiane, una per isotopo: l'area di una gaussiana è l'intensità del suo isotopo. In un gruppo, il picco più intenso è preso per l'isotopo più stabile; gli altri sono nominati in base alla loro distanza da esso. Il risultato è mostrato su una carta N–Z. Questo passo è stato provato solo su mappe simulate."});
Object.assign(I18N.TXT.ru, {"w.ip": "Когда две метки закрепили элементы, данные собираются вокруг каждого элемента, и проекция каждой группы подгоняется гауссианами, по одной на изотоп: площадь гауссианы — это интенсивность её изотопа. В группе самый интенсивный пик принимается за самый стабильный изотоп; остальные названы по расстоянию до него. Результат показан на карте N–Z. Этот шаг проверен только на смоделированных картах."});
Object.assign(I18N.TXT.zh, {"w.ip": "两个标签确定元素之后，数据按元素归组，并对每组的投影拟合高斯峰，每个同位素一个：高斯峰的面积就是该同位素的强度。每组中最强的峰被当作最稳定的同位素；其余的峰按它们到该峰的距离命名。结果显示在 N–Z 图上。这一步只在模拟图上检验过。"});
Object.assign(I18N.TXT.ja, {"w.ip": "2 つのラベルで元素が決まると、データを各元素のまわりにまとめ、各グループの射影にガウス関数を同位体 1 つにつき 1 つフィットします。ガウス関数の面積がその同位体の強度です。グループの中で最も強いピークを最も安定な同位体とみなし、ほかのピークはそこからの距離で名前を付けます。結果は N–Z 図に示します。この手順の検証はシミュレーションのマップだけで行っています。"});
Object.assign(I18N.TXT.ko, {"w.ip": "라벨 두 개로 원소가 정해지면, 데이터를 각 원소 주위로 묶고 각 묶음의 투영에 동위원소마다 하나씩 가우스 함수를 맞춥니다. 가우스 함수의 넓이가 그 동위원소의 세기입니다. 묶음 안에서 가장 강한 봉우리를 가장 안정한 동위원소로 보고, 나머지는 그 봉우리까지의 거리로 이름을 붙입니다. 결과는 N–Z 도표에 보여 줍니다. 이 단계는 시뮬레이션 맵에서만 검증했습니다."});
Object.assign(I18N.TXT.fr, {"w.ip": "Une fois les éléments fixés par deux étiquettes, les données sont regroupées autour de chaque élément, et des gaussiennes sont ajustées sur la projection de chaque groupe, une par isotope : l'aire d'une gaussienne est l'intensité de son isotope. Dans un groupe, le pic le plus intense est pris pour l'isotope le plus stable ; les autres sont nommés par leur distance à lui. Le résultat est montré sur une carte N–Z. Cette étape n'a été éprouvée que sur des cartes simulées."});
Object.assign(I18N.TXT.it, {"w.ip": "Una volta fissati gli elementi con due etichette, i dati sono raggruppati attorno a ogni elemento, e sulla proiezione di ogni gruppo vengono adattate delle gaussiane, una per isotopo: l'area di una gaussiana è l'intensità del suo isotopo. In un gruppo, il picco più intenso è preso per l'isotopo più stabile; gli altri sono nominati in base alla loro distanza da esso. Il risultato è mostrato su una carta N–Z. Questo passo è stato provato solo su mappe simulate."});
Object.assign(I18N.TXT.ru, {"w.ip": "Когда две метки закрепили элементы, данные собираются вокруг каждого элемента, и проекция каждой группы подгоняется гауссианами, по одной на изотоп: площадь гауссианы — это интенсивность её изотопа. В группе самый интенсивный пик принимается за самый стабильный изотоп; остальные названы по расстоянию до него. Результат показан на карте N–Z. Этот шаг проверен только на смоделированных картах."});
Object.assign(I18N.TXT.zh, {"w.ip": "两个标签确定元素之后，数据按元素归组，并对每组的投影拟合高斯峰，每个同位素一个：高斯峰的面积就是该同位素的强度。每组中最强的峰被当作最稳定的同位素；其余的峰按它们到该峰的距离命名。结果显示在 N–Z 图上。这一步只在模拟图上检验过。"});
Object.assign(I18N.TXT.ja, {"w.ip": "2 つのラベルで元素が決まると、データを各元素のまわりにまとめ、各グループの射影にガウス関数を同位体 1 つにつき 1 つフィットします。ガウス関数の面積がその同位体の強度です。グループの中で最も強いピークを最も安定な同位体とみなし、ほかのピークはそこからの距離で名前を付けます。結果は N–Z 図に示します。この手順の検証はシミュレーションのマップだけで行っています。"});
Object.assign(I18N.TXT.ko, {"w.ip": "라벨 두 개로 원소가 정해지면, 데이터를 각 원소 주위로 묶고 각 묶음의 투영에 동위원소마다 하나씩 가우스 함수를 맞춥니다. 가우스 함수의 넓이가 그 동위원소의 세기입니다. 묶음 안에서 가장 강한 봉우리를 가장 안정한 동위원소로 보고, 나머지는 그 봉우리까지의 거리로 이름을 붙입니다. 결과는 N–Z 도표에 보여 줍니다. 이 단계는 시뮬레이션 맵에서만 검증했습니다."});
Object.assign(I18N.TXT.fr, {"w.ip": "Deux étiquettes donnent des charges connues. Les charges sont comptées en ordre successif entre elles et au-delà, et chaque pic de la projection est rattaché à sa charge. Dans chaque charge, la projection est ajustée par un pic par isotope : le plus intense est l'isotope le plus stable, et les autres sont placés à partir de lui sur les noyaux qui existent. Chaque ligne reçoit un nom, et tout va sur une carte N–Z.", "w.it": "Les charges, puis les isotopes"});
Object.assign(I18N.TXT.it, {"w.ip": "Due etichette danno cariche note. Le cariche sono contate in ordine successivo tra di esse e oltre, e ogni picco della proiezione è assegnato alla sua carica. In ogni carica, la proiezione è adattata con un picco per isotopo: il più intenso è l'isotopo più stabile, e gli altri sono posti a partire da esso sui nuclei che esistono. Ogni linea riceve un nome, e tutto va su una carta N–Z.", "w.it": "Le cariche, poi gli isotopi"});
Object.assign(I18N.TXT.ru, {"w.ip": "Две метки дают известные заряды. Заряды считаются подряд между ними и дальше, и каждый пик проекции относится к своему заряду. В каждом заряде проекция подгоняется одним пиком на изотоп: самый интенсивный — самый стабильный изотоп, остальные размещаются от него по существующим ядрам. Каждая линия получает название, и всё попадает на карту N–Z.", "w.it": "Сначала заряды, затем изотопы"});
Object.assign(I18N.TXT.zh, {"w.ip": "两个标签给出已知的电荷。电荷在它们之间及之外依次数出，投影上的每个峰都归到它的电荷。在每个电荷中，对投影做拟合，每个同位素一个峰：最强的是最稳定的同位素，其余的从它出发放在存在的原子核上。每条线都得到名称，全部放到 N–Z 图上。", "w.it": "先电荷，后同位素"});
Object.assign(I18N.TXT.ja, {"w.ip": "2 つのラベルで既知の電荷が決まります。電荷をその間と外側で順に数え、射影の各ピークをその電荷に割り当てます。各電荷の中で、射影を同位体 1 つにつきピーク 1 つでフィットします。最も強いピークが最も安定な同位体で、ほかはそこから、存在する原子核の上に置きます。すべての線に名前が付き、全体が N–Z 図に載ります。", "w.it": "まず電荷、次に同位体"});
Object.assign(I18N.TXT.ko, {"w.ip": "라벨 두 개가 알려진 전하를 줍니다. 전하를 그 사이와 바깥에서 차례로 세고, 투영의 각 봉우리를 그 전하에 붙입니다. 각 전하 안에서 투영을 동위원소마다 봉우리 하나로 맞춥니다. 가장 강한 것이 가장 안정한 동위원소이고, 나머지는 거기서부터 존재하는 원자핵 위에 놓습니다. 모든 선이 이름을 받고, 전부 N–Z 도표에 놓입니다.", "w.it": "먼저 전하, 그다음 동위원소"});
/* ---------- step 231: hero scene in five steps, why the name ---------- */
Object.assign(I18N.TXT.en, {"h.chapo": "No grid to draw by hand. No gain to know. Cordeau straightens the lines of a ΔE–E map. Give it two lines you recognise: it counts the charges between them and beyond, fits the isotope peaks inside each charge, and lays every nucleus out on an N–Z chart.", "h.nom": "<b>Why “Cordeau”?</b> A cordeau is the taut string a mason or a gardener stretches to draw a straight line; in French, “tiré au cordeau” means perfectly straight. The tool does the same to the curved lines of a ΔE–E map before it counts them.", "x.b0": "Measured", "x.b1": "Straightened", "x.b2": "Charges", "x.b3": "Isotopes", "x.b4": "N–Z chart", "x.n": "neutrons N", "x.z": "protons Z", "x.s0": "A map as measured: curved lines, several isotopes in each element.", "x.s1": "The same events, straightened: every line is now flat.", "x.s2": "Two labels (gold): the charges are counted in succession between them and beyond.", "x.s3": "Inside each charge the peaks are fitted; the most intense is the most stable isotope.", "x.s4": "Every nucleus on the N–Z chart, the anchors ringed."});
Object.assign(I18N.TXT.fr, {"h.chapo": "Aucune grille à tracer à la main. Aucun gain à connaître. Cordeau redresse les lignes d'une carte ΔE–E. Donnez-lui deux lignes que vous reconnaissez : il compte les charges entre elles et au-delà, ajuste les pics isotopiques dans chaque charge et range tous les noyaux sur une carte N–Z.", "h.nom": "<b>Pourquoi « Cordeau » ?</b> Le cordeau est la ficelle que le maçon ou le jardinier tend pour tracer une ligne droite ; « tiré au cordeau » veut dire parfaitement droit. L'outil fait la même chose aux lignes courbes d'une carte ΔE–E avant de les compter.", "x.b0": "Mesurée", "x.b1": "Redressée", "x.b2": "Charges", "x.b3": "Isotopes", "x.b4": "Carte N–Z", "x.n": "neutrons N", "x.z": "protons Z", "x.s0": "Une carte telle que mesurée : des lignes courbes, plusieurs isotopes dans chaque élément.", "x.s1": "Les mêmes événements, redressés : chaque ligne est maintenant droite.", "x.s2": "Deux étiquettes (or) : les charges sont comptées en ordre successif entre elles et au-delà.", "x.s3": "Dans chaque charge, les pics sont ajustés ; le plus intense est l'isotope le plus stable.", "x.s4": "Tous les noyaux sur la carte N–Z, les ancres entourées."});
Object.assign(I18N.TXT.it, {"h.chapo": "Nessuna griglia da tracciare a mano. Nessun guadagno da conoscere. Cordeau raddrizza le linee di una mappa ΔE–E. Dategli due linee che riconoscete: conta le cariche tra di esse e oltre, adatta i picchi isotopici in ogni carica e dispone tutti i nuclei su una carta N–Z.", "h.nom": "<b>Perché «Cordeau»?</b> Il cordeau è il filo che il muratore o il giardiniere tende per tracciare una linea diritta; in francese «tiré au cordeau» significa perfettamente diritto. Lo strumento fa lo stesso con le linee curve di una mappa ΔE–E prima di contarle.", "x.b0": "Misurata", "x.b1": "Raddrizzata", "x.b2": "Cariche", "x.b3": "Isotopi", "x.b4": "Carta N–Z", "x.n": "neutroni N", "x.z": "protoni Z", "x.s0": "Una mappa così come è misurata: linee curve, più isotopi in ogni elemento.", "x.s1": "Gli stessi eventi, raddrizzati: ogni linea ora è diritta.", "x.s2": "Due etichette (oro): le cariche sono contate in successione tra di esse e oltre.", "x.s3": "In ogni carica si adattano i picchi; il più intenso è l'isotopo più stabile.", "x.s4": "Tutti i nuclei sulla carta N–Z, le ancore cerchiate."});
Object.assign(I18N.TXT.ru, {"h.chapo": "Не нужно рисовать сетку вручную. Не нужно знать усиление. Cordeau выпрямляет линии карты ΔE–E. Укажите две линии, которые вы узнаёте: он считает заряды между ними и дальше, подгоняет изотопные пики в каждом заряде и размещает все ядра на карте N–Z.", "h.nom": "<b>Почему «Cordeau»?</b> Cordeau — это натянутый шнур, которым каменщик или садовник отбивает прямую линию; по-французски «tiré au cordeau» значит «идеально прямо». Инструмент делает то же самое с изогнутыми линиями карты ΔE–E, прежде чем их считать.", "x.b0": "Измеренная", "x.b1": "Выпрямленная", "x.b2": "Заряды", "x.b3": "Изотопы", "x.b4": "Карта N–Z", "x.n": "нейтроны N", "x.z": "протоны Z", "x.s0": "Карта как она измерена: изогнутые линии, несколько изотопов в каждом элементе.", "x.s1": "Те же события после выпрямления: каждая линия теперь прямая.", "x.s2": "Две метки (золотые): заряды считаются подряд между ними и дальше.", "x.s3": "Внутри каждого заряда подгоняются пики; самый интенсивный — самый стабильный изотоп.", "x.s4": "Все ядра на карте N–Z, якоря обведены."});
Object.assign(I18N.TXT.zh, {"h.chapo": "无需手工画网格，无需知道增益。Cordeau 把 ΔE–E 图上的线拉直。给它两条你认得的线：它依次数出两者之间及之外的电荷，在每个电荷内拟合同位素峰，并把所有原子核排到 N–Z 图上。", "h.nom": "<b>为什么叫“Cordeau”？</b>cordeau 是泥瓦匠或园丁拉紧用来画直线的墨线；法语“tiré au cordeau”意为笔直。这个工具在计数之前，对 ΔE–E 图上弯曲的线做的正是同样的事。", "x.b0": "测量图", "x.b1": "拉直后", "x.b2": "电荷", "x.b3": "同位素", "x.b4": "N–Z 图", "x.n": "中子数 N", "x.z": "质子数 Z", "x.s0": "测量得到的图：弯曲的线，每种元素里有几个同位素。", "x.s1": "同样的事件，拉直之后：每条线都成了直线。", "x.s2": "两个标签（金色）：电荷在两者之间及之外依次计数。", "x.s3": "在每个电荷内拟合各个峰；最强的是最稳定的同位素。", "x.s4": "所有原子核都在 N–Z 图上，锚点加了框。"});
Object.assign(I18N.TXT.ja, {"h.chapo": "手で格子を描く必要も、ゲインを知る必要もありません。Cordeau は ΔE–E マップの線をまっすぐにします。見分けられる線を 2 本教えると、その間と外側の電荷を順に数え、各電荷の中で同位体のピークを当てはめ、すべての原子核を N–Z 図に並べます。", "h.nom": "<b>なぜ「Cordeau」？</b>cordeau は、石工や庭師がまっすぐな線を引くためにぴんと張る糸のことです。フランス語の「tiré au cordeau」は「完全にまっすぐ」という意味です。このツールは、数える前に ΔE–E マップの曲がった線に同じことをします。", "x.b0": "測定", "x.b1": "直線化", "x.b2": "電荷", "x.b3": "同位体", "x.b4": "N–Z 図", "x.n": "中性子数 N", "x.z": "陽子数 Z", "x.s0": "測定されたままのマップ：曲がった線、各元素にいくつかの同位体。", "x.s1": "同じイベントを直線化：どの線もまっすぐになりました。", "x.s2": "2 つのラベル（金色）：電荷をその間と外側で順に数えます。", "x.s3": "各電荷の中でピークを当てはめます。最も強いものが最も安定な同位体です。", "x.s4": "すべての原子核を N–Z 図に。アンカーは枠付きです。"});
Object.assign(I18N.TXT.ko, {"h.chapo": "손으로 격자를 그릴 필요도, 이득을 알 필요도 없습니다. Cordeau는 ΔE–E 맵의 선을 곧게 폅니다. 알아볼 수 있는 선 두 개를 알려 주면, 그 사이와 바깥의 전하를 차례로 세고, 각 전하 안에서 동위원소 봉우리를 맞추고, 모든 원자핵을 N–Z 도표에 놓습니다.", "h.nom": "<b>왜 “Cordeau”인가?</b> cordeau는 석공이나 정원사가 곧은 선을 긋기 위해 팽팽하게 당기는 줄입니다. 프랑스어 “tiré au cordeau”는 “완전히 곧다”는 뜻입니다. 이 도구는 세기 전에 ΔE–E 맵의 굽은 선에 같은 일을 합니다.", "x.b0": "측정", "x.b1": "곧게 폄", "x.b2": "전하", "x.b3": "동위원소", "x.b4": "N–Z 도표", "x.n": "중성자 수 N", "x.z": "양성자 수 Z", "x.s0": "측정된 그대로의 맵: 굽은 선, 원소마다 여러 동위원소.", "x.s1": "같은 사건들을 곧게 편 모습: 이제 모든 선이 곧습니다.", "x.s2": "라벨 두 개(금색): 전하를 그 사이와 바깥에서 차례로 셉니다.", "x.s3": "각 전하 안에서 봉우리를 맞춥니다. 가장 강한 것이 가장 안정한 동위원소입니다.", "x.s4": "모든 원자핵을 N–Z 도표에. 닻은 테두리로 표시합니다."});
/* ---------- hero scene with isotope lines and a continuous passage to the N–Z chart: captions of steps 4 and 5 ---------- */
Object.assign(I18N.TXT.en, {"x.s3": "In each charge, one line per fitted peak; the most intense (thick line) is the most stable isotope.", "x.s4": "Each line slides to its neutron number: this is the N–Z chart. The most intense ones are ringed."});
Object.assign(I18N.TXT.fr, {"x.s3": "Dans chaque charge, une ligne par pic ajusté ; la plus intense (trait épais) est l'isotope le plus stable.", "x.s4": "Chaque ligne glisse jusqu'à son nombre de neutrons : c'est la carte N–Z. Les plus intenses sont entourées."});
Object.assign(I18N.TXT.it, {"x.s3": "In ogni carica, una linea per picco adattato; la più intensa (tratto spesso) è l'isotopo più stabile.", "x.s4": "Ogni linea scorre fino al suo numero di neutroni: è la carta N–Z. Le più intense sono cerchiate."});
Object.assign(I18N.TXT.ru, {"x.s3": "В каждом заряде — по линии на каждый подогнанный пик; самая интенсивная (толстая) — самый стабильный изотоп.", "x.s4": "Каждая линия сдвигается к своему числу нейтронов: получается карта N–Z. Самые интенсивные обведены."});
Object.assign(I18N.TXT.zh, {"x.s3": "每个电荷内，每个拟合的峰对应一条线；最强的（粗线）是最稳定的同位素。", "x.s4": "每条线滑到它的中子数处：这就是 N–Z 图。最强的加了框。"});
Object.assign(I18N.TXT.ja, {"x.s3": "各電荷の中で、フィットしたピークごとに線を 1 本。最も強いもの（太線）が最も安定な同位体です。", "x.s4": "各線が自分の中性子数の位置へ移動し、N–Z 図になります。最も強いものは枠付きです。"});
Object.assign(I18N.TXT.ko, {"x.s3": "각 전하 안에서 맞춘 봉우리마다 선 하나. 가장 강한 것(굵은 선)이 가장 안정한 동위원소입니다.", "x.s4": "각 선이 자기 중성자 수 자리로 옮겨 가 N–Z 도표가 됩니다. 가장 강한 것은 테두리로 표시합니다."});
Object.assign(I18N.TXT.en, {"n.hist": "The story", "h.nom.lien": "The name, the commitments, the reason for the project →"});
Object.assign(I18N.TXT.fr, {"n.hist": "L'histoire", "h.nom.lien": "Le nom, les engagements, la raison du projet →"});
Object.assign(I18N.TXT.it, {"n.hist": "La storia", "h.nom.lien": "Il nome, gli impegni, la ragione del progetto →"});
Object.assign(I18N.TXT.ru, {"n.hist": "История", "h.nom.lien": "Название, обязательства, смысл проекта →"});
Object.assign(I18N.TXT.zh, {"n.hist": "缘起", "h.nom.lien": "名字、承诺与项目的理由 →"});
Object.assign(I18N.TXT.ja, {"n.hist": "由来", "h.nom.lien": "名前、約束、プロジェクトの理由 →"});
Object.assign(I18N.TXT.ko, {"n.hist": "이야기", "h.nom.lien": "이름, 약속, 프로젝트의 이유 →"});
/* ---------- section “Why Cordeau”: the tool, the faith, the tradition ---------- */
Object.assign(I18N.TXT.en, {"nm.kicker": "The name", "nm.h2": "Why “Cordeau”: the tool, the faith, the tradition", "nm.1t": "The mason’s line", "nm.1p": "A <i>cordeau</i> is the string pulled taut between two stakes to draw a straight line; “tiré au cordeau” means perfectly straight. Cordeau pulls the curved lines of a map straight. Your two labels are the two stakes.", "nm.2t": "Why Catholic", "nm.2p": "The name was chosen within the author’s Catholic tradition. In Scripture the measuring line is the builder’s tool: the Book of Job asks who stretched the line over the earth (Job 38:5); Ezekiel and Zechariah see a man holding a measuring line (Ezekiel 40:3; Zechariah 2:5). Measure first, and measure honestly, before building.", "nm.3t": "Why tradition", "nm.3p": "Tradition means handing on. This work stands in a long line of scientists of Catholic tradition, among them Fermat, Pascal, Cauchy, Mendel and Lemaître. What is received is checked, then handed on to the next: that is why the code is open and the numbers are given as they are.", "nm.lien": "The whole story, and what the author commits to →"});
Object.assign(I18N.TXT.fr, {"nm.kicker": "Le nom", "nm.h2": "Pourquoi « Cordeau » : l'outil, la foi, la tradition", "nm.1t": "Le cordeau du maçon", "nm.1p": "Le <i>cordeau</i> est la ficelle tendue entre deux piquets pour tracer une ligne droite ; « tiré au cordeau » veut dire parfaitement droit. Cordeau tire droit les lignes courbes d'une carte. Vos deux étiquettes sont les deux piquets.", "nm.2t": "Pourquoi catholique", "nm.2p": "Le nom a été choisi dans la tradition catholique de l'auteur. Dans l'Écriture, le cordeau à mesurer est l'outil du bâtisseur : le Livre de Job demande qui a tendu le cordeau sur la terre (Jb 38, 5) ; Ézéchiel et Zacharie voient un homme qui tient un cordeau à mesurer (Ez 40, 3 ; Za 2, 5). Mesurer d'abord, et mesurer honnêtement, avant de bâtir.", "nm.3t": "Pourquoi tradition", "nm.3p": "Tradition veut dire transmettre. Ce travail s'inscrit dans une longue lignée de savants de tradition catholique, parmi lesquels Fermat, Pascal, Cauchy, Mendel et Lemaître. Ce qui est reçu est vérifié, puis transmis au suivant : c'est pourquoi le code est ouvert et les chiffres donnés tels qu'ils sont.", "nm.lien": "Toute l'histoire, et ce à quoi l'auteur s'engage →"});
Object.assign(I18N.TXT.it, {"nm.kicker": "Il nome", "nm.h2": "Perché «Cordeau»: lo strumento, la fede, la tradizione", "nm.1t": "Il filo del muratore", "nm.1p": "Il <i>cordeau</i> è il filo teso tra due picchetti per tracciare una linea diritta; «tiré au cordeau» significa perfettamente diritto. Cordeau tira diritte le linee curve di una mappa. Le vostre due etichette sono i due picchetti.", "nm.2t": "Perché cattolico", "nm.2p": "Il nome è stato scelto nella tradizione cattolica dell'autore. Nella Scrittura la corda per misurare è lo strumento del costruttore: il Libro di Giobbe chiede chi ha teso la corda sulla terra (Gb 38,5); Ezechiele e Zaccaria vedono un uomo con una corda per misurare (Ez 40,3; Zc 2,5). Prima misurare, e misurare onestamente, poi costruire.", "nm.3t": "Perché tradizione", "nm.3p": "Tradizione significa trasmettere. Questo lavoro si colloca in una lunga linea di scienziati di tradizione cattolica, tra cui Fermat, Pascal, Cauchy, Mendel e Lemaître. Ciò che si riceve viene verificato e poi trasmesso: per questo il codice è aperto e i numeri sono dati così come sono.", "nm.lien": "Tutta la storia, e gli impegni dell'autore →"});
Object.assign(I18N.TXT.ru, {"nm.kicker": "Название", "nm.h2": "Почему «Cordeau»: инструмент, вера, традиция", "nm.1t": "Шнур каменщика", "nm.1p": "<i>Cordeau</i> — шнур, натянутый между двумя колышками, чтобы провести прямую линию; «tiré au cordeau» значит «идеально прямо». Cordeau выпрямляет изогнутые линии карты. Две ваши метки — это два колышка.", "nm.2t": "Почему католическое", "nm.2p": "Название выбрано в католической традиции автора. В Писании мерная вервь — орудие строителя: Книга Иова спрашивает, кто протянул вервь по земле (Иов 38:5); Иезекииль и Захария видят мужа с мерной вервью в руке (Иез 40:3; Зах 2:1). Сначала измерить, и измерить честно, а потом строить.", "nm.3t": "Почему традиция", "nm.3p": "Традиция значит передачу. Эта работа продолжает длинный ряд учёных католической традиции, среди которых Ферма, Паскаль, Коши, Мендель и Леметр. Полученное проверяется и передаётся дальше: поэтому код открыт, а числа даны такими, какие они есть.", "nm.lien": "Вся история и обязательства автора →"});
Object.assign(I18N.TXT.zh, {"nm.kicker": "名字", "nm.h2": "为什么叫“Cordeau”：工具、信仰、传统", "nm.1t": "泥瓦匠的线", "nm.1p": "<i>cordeau</i> 是在两根木桩之间拉紧、用来画直线的线绳；“tiré au cordeau”意为笔直。Cordeau 把图上弯曲的线拉直。你的两个标签就是两根木桩。", "nm.2t": "为什么是天主教的", "nm.2p": "这个名字出自作者的天主教传统。在《圣经》里，准绳是建造者的工具：《约伯记》问是谁把准绳拉在大地之上（伯 38:5）；以西结和撒迦利亚都看见一人手拿准绳（结 40:3；亚 2:1）。先测量，而且诚实地测量，然后才建造。", "nm.3t": "为什么是传统", "nm.3p": "传统的意思是传递。这项工作延续了一长列天主教传统中的学者，其中有费马、帕斯卡、柯西、孟德尔和勒梅特。所领受的要经过检验，再传给后来的人：这就是代码开放、数字如实给出的原因。", "nm.lien": "完整的缘起，以及作者的承诺 →"});
Object.assign(I18N.TXT.ja, {"nm.kicker": "名前", "nm.h2": "なぜ「Cordeau」か：道具、信仰、伝統", "nm.1t": "石工の糸", "nm.1p": "<i>cordeau</i> は、まっすぐな線を引くために 2 本の杭の間に張る糸です。「tiré au cordeau」は「完全にまっすぐ」という意味です。Cordeau はマップの曲がった線をまっすぐに引きます。あなたの 2 つのラベルが 2 本の杭です。", "nm.2t": "なぜカトリックか", "nm.2p": "この名前は作者のカトリックの伝統の中で選ばれました。聖書では測り縄は建てる者の道具です。ヨブ記は誰が地の上に測り縄を張ったのかと問い（ヨブ 38:5）、エゼキエルとゼカリヤは測り縄を手にした人を見ます（エゼキエル 40:3、ゼカリヤ 2:5）。まず測ること、それも正直に測ること、それから建てること。", "nm.3t": "なぜ伝統か", "nm.3p": "伝統とは受け渡すことです。この仕事は、フェルマー、パスカル、コーシー、メンデル、ルメートルらカトリックの伝統に立つ学者たちの長い列に連なります。受け取ったものを確かめ、次へ渡す。だからコードは公開され、数字はありのまま示されます。", "nm.lien": "由来のすべてと、作者の約束 →"});
Object.assign(I18N.TXT.ko, {"nm.kicker": "이름", "nm.h2": "왜 “Cordeau”인가: 도구, 신앙, 전통", "nm.1t": "석공의 줄", "nm.1p": "<i>cordeau</i>는 곧은 선을 긋기 위해 두 말뚝 사이에 팽팽하게 당기는 줄입니다. “tiré au cordeau”는 “완전히 곧다”는 뜻입니다. Cordeau는 맵의 굽은 선을 곧게 당깁니다. 두 라벨이 두 말뚝입니다.", "nm.2t": "왜 가톨릭인가", "nm.2p": "이 이름은 저자의 가톨릭 전통 안에서 골랐습니다. 성경에서 측량줄은 짓는 이의 도구입니다. 욥기는 누가 땅 위에 측량줄을 쳤느냐고 묻고(욥 38,5), 에제키엘과 즈카르야는 손에 측량줄을 든 사람을 봅니다(에제 40,3; 즈카 2,5). 먼저 재고, 정직하게 잰 다음에 짓습니다.", "nm.3t": "왜 전통인가", "nm.3p": "전통은 전해 준다는 뜻입니다. 이 일은 페르마, 파스칼, 코시, 멘델, 르메트르를 비롯한 가톨릭 전통의 학자들로 이어지는 긴 줄에 서 있습니다. 받은 것을 검증하고 다음 사람에게 전합니다. 그래서 코드는 열려 있고 숫자는 있는 그대로 내놓습니다.", "nm.lien": "전체 이야기와 저자의 약속 →"});
/* ---------- what the animation shows; names editable by hand ---------- */
Object.assign(I18N.TXT.en, {"w.mt": "You keep the last word", "w.mp": "Every name can be corrected by hand, isotope by isotope: click a nucleus on the N–Z chart, a peak of a charge, or a line of the map, and give its mass. The other peaks of that charge are placed again from your name. In a charge where a peak was missed, <b>search further</b> tries every nucleus that exists. A small toolbar on the map zooms on a selection and moves the map, so that a label lands on the right line.", "x.note": "The animation is a schematic of the five steps the app runs on a real map: measured map, straightened map, charges counted from two labels, one line per isotope, N–Z chart. In the app every name on the chart stays editable by hand."});
Object.assign(I18N.TXT.fr, {"w.mt": "Vous gardez le dernier mot", "w.mp": "Chaque nom se corrige à la main, isotope par isotope : cliquez un noyau sur la carte N–Z, un pic d'une charge ou une ligne de la carte, et donnez sa masse. Les autres pics de cette charge sont replacés à partir de votre nom. Dans une charge où un pic a été manqué, <b>chercher plus loin</b> essaie tous les noyaux qui existent. Une petite barre d'outils sur la carte zoome sur une sélection et déplace la carte, pour qu'une étiquette tombe sur la bonne ligne.", "x.note": "L'animation est un schéma des cinq étapes que l'application déroule sur une vraie carte : carte mesurée, carte redressée, charges comptées à partir de deux étiquettes, une ligne par isotope, carte N–Z. Dans l'application, chaque nom de la carte reste modifiable à la main."});
Object.assign(I18N.TXT.it, {"w.mt": "L'ultima parola resta a voi", "w.mp": "Ogni nome si corregge a mano, isotopo per isotopo: cliccate un nucleo sulla carta N–Z, un picco di una carica o una linea della mappa, e date la sua massa. Gli altri picchi di quella carica sono ricollocati a partire dal vostro nome. In una carica dove un picco è sfuggito, <b>cercare oltre</b> prova tutti i nuclei esistenti. Una piccola barra di strumenti sulla mappa ingrandisce una selezione e sposta la mappa, perché un'etichetta cada sulla linea giusta.", "x.note": "L'animazione è uno schema dei cinque passi che l'applicazione esegue su una mappa reale: mappa misurata, mappa raddrizzata, cariche contate da due etichette, una linea per isotopo, carta N–Z. Nell'applicazione ogni nome della carta resta modificabile a mano."});
Object.assign(I18N.TXT.ru, {"w.mt": "Последнее слово за вами", "w.mp": "Любое имя можно исправить вручную, изотоп за изотопом: щёлкните по ядру на карте N–Z, по пику заряда или по линии карты и укажите массу. Остальные пики этого заряда размещаются заново от вашего имени. В заряде, где пик пропущен, <b>искать дальше</b> пробует все существующие ядра. Небольшая панель инструментов на карте увеличивает выделенную область и сдвигает карту, чтобы метка попала на нужную линию.", "x.note": "Анимация — схема пяти шагов, которые приложение выполняет на настоящей карте: измеренная карта, выпрямленная карта, заряды, отсчитанные от двух меток, по линии на изотоп, карта N–Z. В приложении каждое имя на карте можно изменить вручную."});
Object.assign(I18N.TXT.zh, {"w.mt": "最后由你决定", "w.mp": "每个名称都可以手动更正，逐个同位素进行：点击 N–Z 图上的原子核、某个电荷的峰或图上的一条线，并给出它的质量数。该电荷的其余峰会根据你给的名称重新定位。在漏掉峰的电荷里，<b>进一步搜索</b>会尝试所有存在的原子核。图上的小工具栏可以框选放大和移动图，让标签落在正确的线上。", "x.note": "动画是应用在真实图上执行的五个步骤的示意：测量图、拉直后的图、由两个标签数出的电荷、每个同位素一条线、N–Z 图。在应用里，图上的每个名称都可以手动修改。"});
Object.assign(I18N.TXT.ja, {"w.mt": "最後に決めるのはあなた", "w.mp": "どの名前も、同位体ごとに手で直せます。N–Z 図の核、電荷のピーク、またはマップの線をクリックして質量数を入力します。その電荷のほかのピークは、あなたの付けた名前から配置し直されます。ピークを取りこぼした電荷では、<b>さらに探す</b>が存在するすべての核を試します。マップ上の小さなツールバーで選択範囲の拡大と移動ができ、ラベルを正しい線に置けます。", "x.note": "このアニメーションは、アプリが実際のマップで行う 5 つの手順の模式図です：測定マップ、直線化したマップ、2 つのラベルから数えた電荷、同位体ごとの線、N–Z 図。アプリでは、図のどの名前も手で変更できます。"});
Object.assign(I18N.TXT.ko, {"w.mt": "마지막 결정은 여러분이", "w.mp": "모든 이름은 동위원소 하나하나 직접 고칠 수 있습니다. N–Z 도표의 원자핵, 전하의 봉우리, 또는 맵의 선을 클릭하고 질량수를 입력하세요. 그 전하의 나머지 봉우리는 여러분이 붙인 이름에서부터 다시 놓입니다. 봉우리를 놓친 전하에서는 <b>더 찾기</b>가 존재하는 모든 핵을 시도합니다. 맵 위의 작은 도구 막대로 선택 영역을 확대하고 맵을 옮길 수 있어, 라벨을 올바른 선에 놓을 수 있습니다.", "x.note": "이 애니메이션은 앱이 실제 맵에서 수행하는 다섯 단계의 도식입니다: 측정된 맵, 곧게 편 맵, 두 라벨에서 센 전하, 동위원소마다 선 하나, N–Z 도표. 앱에서는 도표의 모든 이름을 직접 고칠 수 있습니다."});
/* ---------- the name: one text, the mason’s line (12 December wording) ---------- */
Object.assign(I18N.TXT.en, {"nm.h2": "Why “Cordeau”", "nm.t": "The mason’s line", "nm.p1": "A <i>cordeau</i> is the string a mason pulls taut between two stakes to draw a straight line; “tiré au cordeau” means perfectly straight. The tool does the same to the curved lines of a ΔE–E map, and your two labels are the two stakes. But a mason’s line is first of all a tool for judging. It is stretched, and the wall is judged by it, not the other way round: it flatters nothing and does not adapt to the work. One judges by what is, not by the idea one has of it. Scripture makes it the very image of true measure: the Book of Job asks who stretched the line over the earth (Job 38:5), and the Book of Wisdom says that all things were ordered <i>in mensura, et numero, et pondere</i>, in measure, number and weight (Wisdom 11:21).", "nm.p2": "This is the spirit in which I work, that of the Catholic tradition of all times. The world is a creation: it has an order we do not invent but discover. Truth is the agreement of the mind with what is — <i>adaequatio rei et intellectus</i>, in the words of Saint Thomas Aquinas. To do research is to submit to the real, with rigour, with the demand for proof, and with wonder at the beauty of what is found. It is also an open work, made for collaboration: Pascal, Fermat and Cauchy often worked alone, outside the great institutions or at their margin, and it was by sharing their results, letter after letter, that they moved everyone forward. The code is open for the same reason.", "nm.devise": "Ad maiorem Dei gloriam."});
Object.assign(I18N.TXT.fr, {"nm.h2": "Pourquoi « Cordeau »", "nm.t": "Le cordeau du maçon", "nm.p1": "Le <i>cordeau</i> est la ficelle que le maçon tend entre deux piquets pour tracer une ligne droite ; « tiré au cordeau » veut dire parfaitement droit. L'outil fait la même chose aux lignes courbes d'une carte ΔE–E, et vos deux étiquettes sont les deux piquets. Mais le cordeau est d'abord un outil avec lequel on juge. On le tend, et c'est le mur qui est jugé par lui, non l'inverse : il ne flatte rien et ne s'adapte pas à l'ouvrage. On juge par ce qui est, non par l'idée qu'on s'en fait. L'Écriture en fait l'image même de la mesure juste : le Livre de Job demande qui a tendu le cordeau sur la terre (Jb 38, 5), et le Livre de la Sagesse dit que toutes choses ont été disposées <i>in mensura, et numero, et pondere</i>, avec mesure, nombre et poids (Sg 11, 21).", "nm.p2": "C'est dans cet esprit que je travaille, celui de la tradition catholique de toujours. Le monde est une création : il a un ordre que nous n'inventons pas, que nous découvrons. La vérité est l'accord de l'intelligence avec ce qui est — <i>adaequatio rei et intellectus</i>, selon le mot de saint Thomas d'Aquin. Chercher, c'est se soumettre au réel, avec rigueur, avec l'exigence de la démonstration, et avec l'émerveillement devant la beauté de ce qu'on découvre. C'est aussi une œuvre ouverte, faite pour la collaboration : Pascal, Fermat, Cauchy ont souvent travaillé seuls, hors des grandes institutions ou à leur marge, et c'est en partageant leurs résultats, lettre après lettre, qu'ils ont fait avancer tout le monde. Le code est ouvert pour la même raison.", "nm.devise": "Ad maiorem Dei gloriam."});
Object.assign(I18N.TXT.it, {"nm.h2": "Perché «Cordeau»", "nm.t": "Il filo del muratore", "nm.p1": "Il <i>cordeau</i> è il filo che il muratore tende tra due picchetti per tracciare una linea diritta; «tiré au cordeau» significa perfettamente diritto. Lo strumento fa lo stesso con le linee curve di una mappa ΔE–E, e le vostre due etichette sono i due picchetti. Ma il filo del muratore è anzitutto uno strumento per giudicare. Lo si tende, ed è il muro a essere giudicato da esso, non il contrario: non lusinga nulla e non si adatta all'opera. Si giudica da ciò che è, non dall'idea che ce ne si fa. La Scrittura ne fa l'immagine stessa della giusta misura: il Libro di Giobbe chiede chi ha teso la corda sulla terra (Gb 38,5), e il Libro della Sapienza dice che tutte le cose sono state disposte <i>in mensura, et numero, et pondere</i>, con misura, numero e peso (Sap 11,21).", "nm.p2": "È con questo spirito che lavoro, quello della tradizione cattolica di sempre. Il mondo è una creazione: ha un ordine che non inventiamo ma scopriamo. La verità è l'accordo dell'intelletto con ciò che è — <i>adaequatio rei et intellectus</i>, secondo le parole di san Tommaso d'Aquino. Fare ricerca è sottomettersi al reale, con rigore, con l'esigenza della dimostrazione e con meraviglia per la bellezza di ciò che si scopre. È anche un'opera aperta, fatta per la collaborazione: Pascal, Fermat e Cauchy hanno spesso lavorato da soli, fuori dalle grandi istituzioni o ai loro margini, ed è condividendo i loro risultati, lettera dopo lettera, che hanno fatto avanzare tutti. Il codice è aperto per la stessa ragione.", "nm.devise": "Ad maiorem Dei gloriam."});
Object.assign(I18N.TXT.ru, {"nm.h2": "Почему «Cordeau»", "nm.t": "Шнур каменщика", "nm.p1": "<i>Cordeau</i> — это шнур, который каменщик натягивает между двумя колышками, чтобы провести прямую линию; «tiré au cordeau» значит «идеально прямо». Инструмент делает то же с изогнутыми линиями карты ΔE–E, а две ваши метки — это два колышка. Но шнур каменщика — прежде всего орудие суждения. Его натягивают, и стена судится по нему, а не наоборот: он ничему не льстит и не подстраивается под работу. Судят по тому, что есть, а не по представлению о нём. Писание делает его самим образом верной меры: Книга Иова спрашивает, кто протянул вервь по земле (Иов 38:5), а Книга Премудрости говорит, что всё расположено <i>in mensura, et numero, et pondere</i> — мерою, числом и весом (Прем 11:21).", "nm.p2": "В этом духе я и работаю — в духе католической традиции всех времён. Мир есть творение: в нём есть порядок, который мы не выдумываем, а открываем. Истина есть согласие ума с тем, что есть, — <i>adaequatio rei et intellectus</i>, по слову святого Фомы Аквинского. Исследовать значит подчиняться реальности: со строгостью, с требованием доказательства и с изумлением перед красотой открытого. Это и открытый труд, созданный для сотрудничества: Паскаль, Ферма и Коши часто работали в одиночку, вне больших учреждений или на их окраине, и именно делясь результатами, письмо за письмом, они двигали вперёд всех. По той же причине открыт и код.", "nm.devise": "Ad maiorem Dei gloriam."});
Object.assign(I18N.TXT.zh, {"nm.h2": "为什么叫“Cordeau”", "nm.t": "泥瓦匠的线", "nm.p1": "<i>cordeau</i> 是泥瓦匠在两根木桩之间拉紧、用来画直线的线绳；“tiré au cordeau”意为笔直。这个工具对 ΔE–E 图上弯曲的线做同样的事，你的两个标签就是两根木桩。但泥瓦匠的线首先是用来判断的工具。把它拉紧，受判断的是墙，而不是线：它不奉承什么，也不迁就所做的工。判断的依据是实际如何，而不是我们对它的想法。《圣经》把它当作公正度量的形象：《约伯记》问是谁把准绳拉在大地之上（伯 38:5），《智慧篇》说万物都按 <i>in mensura, et numero, et pondere</i>——尺度、数目和重量——安排妥当（智 11:21）。", "nm.p2": "我正是以这种精神工作，即历代天主教传统的精神。世界是受造之物：它有一种秩序，不是我们发明的，而是我们发现的。真理是理智与实在的相符——用圣多玛斯·阿奎那的话说，<i>adaequatio rei et intellectus</i>。做研究就是服从实在：要严谨，要有证明的要求，也要对所发现之美心怀惊叹。它也是一项开放的工作，为合作而做：帕斯卡、费马和柯西常常独自工作，身处大机构之外或其边缘，正是靠一封封书信分享成果，他们推动了所有人前进。代码开放也是出于同样的理由。", "nm.devise": "Ad maiorem Dei gloriam."});
Object.assign(I18N.TXT.ja, {"nm.h2": "なぜ「Cordeau」か", "nm.t": "石工の糸", "nm.p1": "<i>cordeau</i> は、石工がまっすぐな線を引くために 2 本の杭の間にぴんと張る糸です。「tiré au cordeau」は「完全にまっすぐ」という意味です。このツールは ΔE–E マップの曲がった線に同じことをし、あなたの 2 つのラベルが 2 本の杭になります。しかし石工の糸は、何よりもまず判断のための道具です。糸を張ると、糸によって裁かれるのは壁であって、その逆ではありません。糸は何にもへつらわず、仕事に合わせて曲がりもしません。判断は、あるがままのものによってなされ、それについての考えによってではありません。聖書はこれを正しい尺度の姿そのものとしています。ヨブ記は誰が地の上に測り縄を張ったのかと問い（ヨブ 38:5）、知恵の書は万物が <i>in mensura, et numero, et pondere</i>、すなわち尺度と数と重さによって整えられたと語ります（知恵 11:21）。", "nm.p2": "私はこの精神のうちに、すなわち昔から変わらぬカトリックの伝統の精神のうちに仕事をしています。世界は被造物であり、そこには私たちが発明するのではなく発見する秩序があります。真理とは知性と実在との一致です。聖トマス・アクィナスの言葉でいえば <i>adaequatio rei et intellectus</i> です。研究するとは実在に従うことです。厳密さをもって、証明への要求をもって、そして見いだされたものの美しさへの驚きをもって。これはまた、協力のために作られた開かれた仕事でもあります。パスカル、フェルマー、コーシーはしばしば、大きな機関の外やその周縁でひとりで仕事をし、手紙を重ねて成果を分かち合うことで皆を前に進めました。コードが公開されているのも同じ理由からです。", "nm.devise": "Ad maiorem Dei gloriam."});
Object.assign(I18N.TXT.ko, {"nm.h2": "왜 “Cordeau”인가", "nm.t": "석공의 줄", "nm.p1": "<i>cordeau</i>는 석공이 곧은 선을 긋기 위해 두 말뚝 사이에 팽팽하게 당기는 줄입니다. “tiré au cordeau”는 “완전히 곧다”는 뜻입니다. 이 도구는 ΔE–E 맵의 굽은 선에 같은 일을 하고, 두 라벨이 두 말뚝이 됩니다. 그러나 석공의 줄은 무엇보다 판단하는 도구입니다. 줄을 당기면, 줄에 의해 판단받는 것은 벽이지 그 반대가 아닙니다. 줄은 아무것도 치켜세우지 않고, 일에 맞추어 휘지도 않습니다. 판단은 있는 그대로의 것에 따라 하는 것이지, 그것에 대한 생각에 따라 하는 것이 아닙니다. 성경은 이것을 올바른 척도의 모습 자체로 삼습니다. 욥기는 누가 땅 위에 측량줄을 쳤느냐고 묻고(욥 38,5), 지혜서는 만물이 <i>in mensura, et numero, et pondere</i>, 곧 척도와 수와 무게로 정돈되었다고 말합니다(지혜 11,21).", "nm.p2": "저는 이 정신, 곧 변함없는 가톨릭 전통의 정신 안에서 일합니다. 세상은 창조물입니다. 거기에는 우리가 지어내는 것이 아니라 발견하는 질서가 있습니다. 진리는 지성과 실재의 일치입니다. 성 토마스 아퀴나스의 말로는 <i>adaequatio rei et intellectus</i>입니다. 연구한다는 것은 실재에 순종하는 것입니다. 엄밀함으로, 증명에 대한 요구로, 그리고 발견한 것의 아름다움 앞의 경탄으로. 이것은 또한 협력을 위해 만든 열린 작업입니다. 파스칼, 페르마, 코시는 큰 기관 밖이나 그 가장자리에서 자주 홀로 일했고, 편지를 거듭하며 결과를 나눔으로써 모두를 앞으로 나아가게 했습니다. 코드가 열려 있는 것도 같은 이유입니다.", "nm.devise": "Ad maiorem Dei gloriam."});
/* ---------- eleven test maps ---------- */
Object.assign(I18N.TXT.en, {"t.p1": "The app offers eleven test maps: six real ones, rebuilt from published figures or open data (ChAKRA, FAZIA, MUGAST, CSHINE, EUCLIDES), four simulated ones and a map of principle. Read one, switch to the straightened view, click a line and say which element it is. With two labels the charges are counted, the isotopes are fitted, and every nucleus is laid out on the N–Z chart; each name stays editable by hand."});
Object.assign(I18N.TXT.fr, {"t.p1": "L'application propose onze cartes test : six réelles, reconstruites à partir de figures publiées ou de données ouvertes (ChAKRA, FAZIA, MUGAST, CSHINE, EUCLIDES), quatre simulées et une carte de principe. Lisez-en une, passez à la vue redressée, cliquez une ligne et dites quel élément c'est. Avec deux étiquettes, les charges sont comptées, les isotopes ajustés, et chaque noyau est rangé sur la carte N–Z ; chaque nom reste modifiable à la main."});
Object.assign(I18N.TXT.it, {"t.p1": "L'applicazione propone undici mappe di prova: sei reali, ricostruite da figure pubblicate o da dati aperti (ChAKRA, FAZIA, MUGAST, CSHINE, EUCLIDES), quattro simulate e una mappa di principio. Leggetene una, passate alla vista raddrizzata, cliccate una linea e dite di quale elemento si tratta. Con due etichette si contano le cariche, si adattano gli isotopi e ogni nucleo è disposto sulla carta N–Z; ogni nome resta modificabile a mano."});
Object.assign(I18N.TXT.ru, {"t.p1": "Приложение предлагает одиннадцать пробных карт: шесть настоящих, восстановленных по опубликованным рисункам или открытым данным (ChAKRA, FAZIA, MUGAST, CSHINE, EUCLIDES), четыре смоделированных и принципиальную карту. Прочитайте одну, перейдите к выпрямленному виду, щёлкните по линии и скажите, какой это элемент. С двумя метками заряды считаются, изотопы подгоняются, и каждое ядро размещается на карте N–Z; любое имя можно исправить вручную."});
Object.assign(I18N.TXT.zh, {"t.p1": "应用提供十一张测试图：六张真实图，由已发表的图或开放数据重建（ChAKRA、FAZIA、MUGAST、CSHINE、EUCLIDES），四张模拟图和一张原理图。读取其中一张，切换到拉直视图，点击一条线并说出它是哪种元素。有了两个标签，就会数出电荷、拟合同位素，并把每个原子核排到 N–Z 图上；每个名称都可以手动修改。"});
Object.assign(I18N.TXT.ja, {"t.p1": "アプリには 11 枚のテストマップがあります。公表された図や公開データから再構成した実データが 6 枚（ChAKRA、FAZIA、MUGAST、CSHINE、EUCLIDES）、シミュレーションが 4 枚、原理マップが 1 枚です。1 枚を読み込み、直線化表示に切り替え、線をクリックしてその元素を指定してください。ラベルが 2 つあれば、電荷を数え、同位体を当てはめ、すべての原子核を N–Z 図に並べます。どの名前も手で変更できます。"});
Object.assign(I18N.TXT.ko, {"t.p1": "앱에는 시험용 맵이 11장 있습니다. 발표된 그림이나 공개 데이터에서 재구성한 실제 맵 6장(ChAKRA, FAZIA, MUGAST, CSHINE, EUCLIDES), 시뮬레이션 맵 4장, 원리 맵 1장입니다. 하나를 읽고, 곧게 편 보기로 바꾼 다음, 선을 클릭해 어떤 원소인지 알려 주세요. 라벨이 두 개 있으면 전하를 세고, 동위원소를 맞추고, 모든 원자핵을 N–Z 도표에 놓습니다. 모든 이름은 직접 고칠 수 있습니다."});
/* ---------- ten test maps (ChAKRA not redistributed) ---------- */
Object.assign(I18N.TXT.en, {"t.p1": "The app offers ten test maps: five real ones, rebuilt from published figures or open data under CC BY (FAZIA, MUGAST, CSHINE, EUCLIDES), four simulated ones and a map of principle. Read one, switch to the straightened view, click a line and say which element it is. With two labels the charges are counted, the isotopes are fitted, and every nucleus is laid out on the N–Z chart; each name stays editable by hand."});
Object.assign(I18N.TXT.fr, {"t.p1": "L'application propose dix cartes test : cinq réelles, reconstruites à partir de figures publiées ou de données ouvertes sous CC BY (FAZIA, MUGAST, CSHINE, EUCLIDES), quatre simulées et une carte de principe. Lisez-en une, passez à la vue redressée, cliquez une ligne et dites quel élément c'est. Avec deux étiquettes, les charges sont comptées, les isotopes ajustés, et chaque noyau est rangé sur la carte N–Z ; chaque nom reste modifiable à la main."});
Object.assign(I18N.TXT.it, {"t.p1": "L'applicazione propone dieci mappe di prova: cinque reali, ricostruite da figure pubblicate o da dati aperti sotto CC BY (FAZIA, MUGAST, CSHINE, EUCLIDES), quattro simulate e una mappa di principio. Leggetene una, passate alla vista raddrizzata, cliccate una linea e dite di quale elemento si tratta. Con due etichette si contano le cariche, si adattano gli isotopi e ogni nucleo è disposto sulla carta N–Z; ogni nome resta modificabile a mano."});
Object.assign(I18N.TXT.ru, {"t.p1": "Приложение предлагает десять пробных карт: пять настоящих, восстановленных по опубликованным рисункам или открытым данным под CC BY (FAZIA, MUGAST, CSHINE, EUCLIDES), четыре смоделированных и принципиальную карту. Прочитайте одну, перейдите к выпрямленному виду, щёлкните по линии и скажите, какой это элемент. С двумя метками заряды считаются, изотопы подгоняются, и каждое ядро размещается на карте N–Z; любое имя можно исправить вручную."});
Object.assign(I18N.TXT.zh, {"t.p1": "应用提供十张测试图：五张真实图，由以 CC BY 发布的图或开放数据重建（FAZIA、MUGAST、CSHINE、EUCLIDES），四张模拟图和一张原理图。读取其中一张，切换到拉直视图，点击一条线并说出它是哪种元素。有了两个标签，就会数出电荷、拟合同位素，并把每个原子核排到 N–Z 图上；每个名称都可以手动修改。"});
Object.assign(I18N.TXT.ja, {"t.p1": "アプリには 10 枚のテストマップがあります。CC BY で公開された図や公開データから再構成した実データが 5 枚（FAZIA、MUGAST、CSHINE、EUCLIDES）、シミュレーションが 4 枚、原理マップが 1 枚です。1 枚を読み込み、直線化表示に切り替え、線をクリックしてその元素を指定してください。ラベルが 2 つあれば、電荷を数え、同位体を当てはめ、すべての原子核を N–Z 図に並べます。どの名前も手で変更できます。"});
Object.assign(I18N.TXT.ko, {"t.p1": "앱에는 시험용 맵이 10장 있습니다. CC BY로 공개된 그림이나 공개 데이터에서 재구성한 실제 맵 5장(FAZIA, MUGAST, CSHINE, EUCLIDES), 시뮬레이션 맵 4장, 원리 맵 1장입니다. 하나를 읽고, 곧게 편 보기로 바꾼 다음, 선을 클릭해 어떤 원소인지 알려 주세요. 라벨이 두 개 있으면 전하를 세고, 동위원소를 맞추고, 모든 원자핵을 N–Z 도표에 놓습니다. 모든 이름은 직접 고칠 수 있습니다."});
