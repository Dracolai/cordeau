/* Cordeau, the app — display and interaction. The computation is done by the frozen engine, either on this machine
   (python -m dee_id app) or in the browser (Pyodide, worker.js). One map or a batch of maps. */
'use strict';
const $ = s => document.querySelector(s), t = I18N.t;
const EL = 'n H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr'.split(' ');
const Q = new URLSearchParams(location.search), T0 = performance.now();
const S = { cartes: [], i: -1, vue: 0, cible: 0, local: false, occupe: false, clic: null, graphe: 4, attente: null, essais: [], suivant: 1, survol: -1 };
const cur = () => S.cartes[S.i] || null;

/* ---------- theme, language ---------- */
I18N.theme($('#theme'), () => { dessine(); dessineGraphe(); });
const sombre = () => document.documentElement.dataset.theme === 'dark';
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const police = () => getComputedStyle(document.body).fontFamily;
const nb = (v, d) => v === null || v === undefined || !isFinite(v) ? '–' : (+v).toLocaleString(I18N.langue(), { minimumFractionDigits: d, maximumFractionDigits: d });

/* ---------- backend: this machine if the local service answers, otherwise the browser ---------- */
let ouvrier = null, attentes = {}, numero = 0;
async function detecte() {
  try { const r = await fetch('/api/etat', { cache: 'no-store' }); S.local = r.ok && (await r.json()).local === true; } catch (e) { S.local = false; }
  if (S.local) setInterval(async () => { try { const j = await (await fetch('/api/etat', { cache: 'no-store' })).json(); if (j.version && VERSION !== '0' && j.version !== VERSION) $('#perime').hidden = false; } catch (e) {} }, 15000);      /* a newer build has been made: say so instead of silently showing the old one */
  $('#ou').textContent = t(S.local ? 'ou.local' : 'ou.nav') + (versionLisible() ? ' · version ' + versionLisible() : '');
}
function ouvre() {
  if (ouvrier) return;
  ouvrier = new Worker('worker.js');
  ouvrier.onmessage = e => { const m = e.data;
    if (m.type === 'etat') attente(m.code);
    else if (attentes[m.id]) { attentes[m.id](m); delete attentes[m.id]; } };
}
async function calcule(q) {
  if (S.local) { const r = await fetch(q.diagnostic ? '/api/diagnostic' : '/api/identifie', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(q) }); return r.json(); }
  ouvre();
  return new Promise((ok, ko) => { const id = ++numero; attentes[id] = m => m.erreur ? ko(new Error(m.erreur)) : ok(JSON.parse(m.json)); ouvrier.postMessage({ id, ...q }); });
}

/* ---------- maps ---------- */
function ajoute(texte, nom, meta) {
  meta = meta || {}; const a = meta.annonce || annonceSaisie();
  const m = { id: S.suivant++, nom, csv: texte, pas: meta.pas_pixel || null, publiees: meta.etiquettes || [], verite: meta.verite || null, annonce: { type: a.type, d1: a.d1, d2: a.d2 || 500 }, etiquettes: [], res: null, donnees: null,
    apercu: apercu(texte), etat: 'neuf', message: '', version: 0, titre: meta.titre || nom };
  S.cartes.push(m); return S.cartes.length - 1;
}
function choisit(i) { S.i = i; S.vue = S.cible = 0; S.zkx = S.zky = 1; S.zx = S.zy = 0; S.vuesAvant = []; S.finale = false; $('#vue-finale').classList.remove('choisi'); document.querySelector('.vues .leg').hidden = false; const m = cur(); fermeBulle();
  if (m) { $('#type').value = m.annonce.type; $('#d1').value = m.annonce.d1; $('#d2').value = m.annonce.d2; majType(); }
  $('#vue-brute').classList.add('choisi'); $('#vue-droite').classList.remove('choisi'); majTout(); }
const annonceSaisie = () => ({ type: $('#type').value, d1: +$('#d1').value, d2: +$('#d2').value });
const annonceDe = m => ({ type: m.annonce.type, d1: m.annonce.d1, d2: m.annonce.type === 'SiSi' ? m.annonce.d2 : null, faisceau: null });
const EXP = '⁰¹²³⁴⁵⁶⁷⁸⁹', noyau = (A, Z) => String(A).split('').map(d => EXP[+d]).join('') + (EL[Z] || '?');
function majType() { $('#l-d2').style.visibility = $('#type').value === 'SiSi' ? 'visible' : 'hidden'; }
['type', 'd1', 'd2'].forEach(i => $('#' + i).addEventListener('change', () => { majType(); const m = cur(); if (!m) return;
  m.annonce = annonceSaisie(); m.version++; m.res = null; m.donnees = null; m.etiquettes = []; m.etat = 'neuf'; majTout(); }));
$('#pour-toutes').onclick = () => { const a = annonceSaisie(); S.cartes.forEach(m => { if (m === cur()) return; m.annonce = { ...a }; m.version++; m.res = null; m.donnees = null; m.etiquettes = []; m.etat = 'neuf'; }); majTout(); };
async function fichiers(liste) { let premier = -1; for (const f of liste) { const k = ajoute(await f.text(), f.name); if (premier < 0) premier = k; } if (premier >= 0) choisit(premier); }
$('#ajoute').onclick = () => $('#fichier').click();
$('#fichier').onchange = e => { fichiers([...e.target.files]); e.target.value = ''; };
const zone = $('#zone');
zone.addEventListener('dragover', e => { e.preventDefault(); $('#accueil').classList.add('survol'); });
zone.addEventListener('dragleave', () => $('#accueil').classList.remove('survol'));
zone.addEventListener('drop', e => { e.preventDefault(); $('#accueil').classList.remove('survol'); fichiers([...e.dataTransfer.files]); });

/* test maps */
const base = () => S.local ? '/exemples/' : '../exemples/';
const titreEssai = e => e.titre ? e.titre : e.reel ? e.nom : e.nom === 'carte_principe' ? t('ex.principe') : t('ex.sim') + ' ' + ({ simu_sisi_a: 'A', simu_sisi_b: 'B', simu_sicsi: 'C', simu_isotopes: 'D' }[e.nom] || '');
function majEssais() { $('#essais').innerHTML = S.essais.map(e => '<button class="essai" data-n="' + e.nom + '"><b>' + titreEssai(e) + '</b>' + (e.statut === 'echec' ? '<span class="tampon t-echec">' + t('ech.tag') + '</span>' : '') + '<span>' + (e.description || t('exd.' + e.nom)) + '</span></button>').join('');
  $('#essais').querySelectorAll('button').forEach(b => b.onclick = async () => { const k = await chargeEssai(b.dataset.n); choisit(k); lit(k); }); }
/* the user's review of a temporary map: is the digitisation relevant, did the reading converge as wanted, and the labels placed */
const marqueAvis = nom => { const a = (S.avis || {})[nom]; if (!a) return ''; return '<em class="avis-marque">' + (a.pertinente === false ? '✗ ' + t('av.non') : a.pertinente === true ? '✓ ' + t('av.oui') : '') + (a.verdict === 'oui' ? ' · ✓ ' + t('av.conv') : a.verdict === 'non' ? ' · ✗ ' + t('av.nconv') : '') + (a.etiquettes && a.etiquettes.length ? ' · ' + a.etiquettes.length + ' ' + t('av.eti') : '') + '</em>'; };
function majAvis() { const m = cur(), P = $('#avis'); if (!m || !m.temporaire) { P.hidden = true; return; } P.hidden = false; const a = (S.avis || {})[m.source] || {};
  if (P.dataset.nom !== m.source) { P.dataset.nom = m.source; P.dataset.pert = a.pertinente === true ? 'oui' : a.pertinente === false ? 'non' : ''; P.dataset.verdict = a.verdict || ''; $('#avis-com').value = a.commentaire || ''; $('#avis-etat').textContent = a.date ? t('av.garde') + ' ' + a.date : ''; }
  P.querySelectorAll('button[data-p]').forEach(b => b.classList.toggle('choisi', b.dataset.p === P.dataset.pert)); P.querySelectorAll('button[data-v]').forEach(b => b.classList.toggle('choisi', b.dataset.v === P.dataset.verdict));
  $('#avis-statut').textContent = m.statut || ''; $('#avis-com').placeholder = t('av.com'); }
async function gardeAvis() { const m = cur(), P = $('#avis'); if (!m || !m.temporaire) return; const I = m.res && m.res.isotopes, d = new Date();
  const avis = { nom: m.source, pertinente: P.dataset.pert === 'oui' ? true : P.dataset.pert === 'non' ? false : null, verdict: P.dataset.verdict || null, commentaire: $('#avis-com').value.trim(),
    etiquettes: m.etiquettes.map(e => ({ etiquette: EL[e.Z] || String(e.Z), Z: e.Z, x: e.x, y: e.y, ...(e.A ? { A: e.A } : {}) })), avance: [...(m.avance || [])], masses: (m.masses || []).map(q => ({ Z: q.Z, A: q.A, u: q.u })), annonce: m.annonce,
    resultat: m.res ? { lignes: m.res.chaine && m.res.chaine.lignes ? m.res.chaine.lignes.length : null, noyaux: I ? I.lignes.filter(l => !l.double).map(l => l.A + '-' + l.Z) : [], absentes: I && I.coherence ? I.coherence.absentes : null } : null,
    date: d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0') + ' ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0') };
  try { const r = await fetch('/api/avis', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(avis) }); if (!r.ok) throw 0; S.avis[m.source] = avis; m.publiees = avis.etiquettes; $('#avis-etat').textContent = t('av.garde') + ' ' + avis.date; majTemp(); }
  catch (e) { $('#avis-etat').textContent = t('av.echec'); } }
/* temporary maps: not redistributable, served by the local app only, shown in red, to be removed before going online */
function majTemp() { const T = S.temp || []; $('#temporaires').hidden = !T.length; if (!T.length) return;
  $('#temp-liste').innerHTML = T.map(e => '<button class="essai-temp' + (e.prive ? ' prive' : '') + '" data-n="' + e.nom + '" title="' + (e.description || '').replace(/"/g, '&quot;') + ' — ' + (e.statut || '').replace(/"/g, '&quot;') + '"><b>' + e.titre + '</b><span>' + (e.type === 'SiSi' ? 'Si–Si' : 'Si–CsI') + (e.prive ? ' · ' + t('tmp.prive') : e.court ? ' · ' + e.court : '') + '</span>' + marqueAvis(e.nom) + '</button>').join('');
  $('#temp-liste').querySelectorAll('button').forEach(b => b.onclick = async () => { const k = await chargeEssai(b.dataset.n); choisit(k); lit(k); }); }
async function chargeEssai(nom) {
  const deja = S.cartes.findIndex(m => m.source === nom); if (deja >= 0) return deja;
  attente('ex');
  const e = S.essais.concat(S.temp || []).find(v => v.nom === nom) || { nom, reel: false }, b0 = e.temporaire ? '/temporaires/' : base();
  const [texte, j] = await Promise.all([fetch(b0 + nom + '.csv?v=' + VERSION, { cache: 'no-store' }).then(r => r.text()), fetch(b0 + nom + '.json?v=' + VERSION, { cache: 'no-store' }).then(r => r.json())]);
  const k = ajoute(texte, nom, { ...j, titre: titreEssai(e) }); S.cartes[k].source = nom; S.cartes[k].temporaire = !!e.temporaire; S.cartes[k].statut = e.statut || '';
  { const a = e.temporaire && (S.avis || {})[nom]; if (a && a.etiquettes && a.etiquettes.length) { S.cartes[k].etiquettes = a.etiquettes.map(q => ({ x: q.x, y: q.y, Z: q.Z, ...(q.A ? { A: q.A } : {}) })); S.cartes[k].avance = new Set(a.avance || []); S.cartes[k].masses = (a.masses || []).map(q => ({ Z: q.Z, A: q.A, u: q.u })); } }      /* the labels saved with the review are placed again */
  attente(null); return k;
}
$('#tests').onclick = async () => { let premier = -1; for (const e of S.essais) { const k = await chargeEssai(e.nom); if (premier < 0) premier = k; } choisit(premier); litTout(); };

/* quick preview of the raw file before the reading (binned on a grid, display only) */
function apercu(texte) {
  const L = texte.split(/\r?\n/); const X = [], Y = [], W = [];
  for (let i = 0; i < L.length; i++) { const p = L[i].split(/[,;\s]+/).filter(Boolean); const x = +p[0], y = +p[1]; if (p.length < 2 || !isFinite(x) || !isFinite(y) || x <= 0 || y <= 0) continue;
    X.push(x); Y.push(y); W.push(p.length > 2 && isFinite(+p[2]) ? +p[2] : 1); }
  if (!X.length) return null;
  const q = (v, f) => { const s = Float64Array.from(v).sort(); return s[Math.min(s.length - 1, Math.floor(f * s.length))]; };
  const xm = q(X, .999), ym = q(Y, .999), n = 384, H = new Map();
  for (let i = 0; i < X.length; i++) { if (X[i] > xm || Y[i] > ym) continue; const k = Math.floor(X[i] / xm * n) * 1000 + Math.floor(Y[i] / ym * n); H.set(k, (H.get(k) || 0) + W[i]); }
  const x = [], y = [], w = []; H.forEach((v, k) => { x.push((Math.floor(k / 1000) + .5) * xm / n); y.push((k % 1000 + .5) * ym / n); w.push(v); });
  return prepare({ x, y, w, u2: null });
}

/* ---------- run: one map, or all of them one after the other ---------- */
function attente(code) { S.attente = code; $('#attente').classList.toggle('actif', !!code); if (!code) return;
  $('#attente-titre').textContent = t('w.' + code); $('#attente-detail').textContent = t('w.' + code + '.d'); }
async function lit(i) {
  const m = S.cartes[i]; if (!m || S.occupe) return;
  S.occupe = true; fermeBulle(); const suite = !!m.res; m.etat = 'lit'; m.message = ''; majTout();
  if (i === S.i) attente(suite ? 'count' : (S.local ? 'readl' : 'readn'));
  try {
    const r = await calcule({ csv: m.csv, annonce: annonceDe(m), etiquettes: m.etiquettes, avance: [...(m.avance || [])], masses: (m.masses || []).map(q => ({ Z: q.Z, A: q.A, u: q.u })), pas: m.pas, suite, cle: 'm' + m.id + 'v' + m.version });
    if (r.etat !== 'ok') { m.res = null; m.donnees = null; m.etat = r.etat === 'arrêt' ? 'stop' : 'err'; m.message = r.message || ''; }
    else { m.res = r; m.donnees = prepare(r.carte); m.etat = 'ok'; if (!suite && i === S.i && !Q.has('fige') && !S.lot) setTimeout(() => vue(1), 900), setTimeout(() => vue(0), 4200); }
  } catch (e) { m.etat = 'err'; m.message = e.message; }
  attente(null); S.occupe = false; majTout(); document.body.dataset.pret = '1';
}
async function litTout() { S.lot = true; for (let k = 0; k < S.cartes.length; k++) { if (S.cartes[k].etat === 'ok') continue; choisit(k); await lit(k); } S.lot = false; majTout(); document.body.dataset.lot = '1'; }
$('#lance').onclick = () => { const m = cur(); if (m) { m.res = null; m.etiquettes = []; lit(S.i); } };
$('#lit-tout').onclick = litTout;

/* ---------- the map ---------- */
const toile = $('#toile'), c = toile.getContext('2d');
const M = { g: 58, d: 64, h: 16, b: 44 };
function prepare(k) {
  const n = k.x.length, fin = v => v !== null && isFinite(v); let wm = 0;
  const ys = Float64Array.from(k.y).sort(), xs = Float64Array.from(k.x).sort(), xm = xs[Math.floor(.9995 * (n - 1))], ym = ys[Math.floor(.9995 * (n - 1))];
  let ua = Infinity, ub = -Infinity;
  if (k.u2) for (let i = 0; i < n; i++) if (fin(k.u2[i]) && k.x[i] <= xm) { if (k.u2[i] < ua) ua = k.u2[i]; if (k.u2[i] > ub) ub = k.u2[i]; }
  for (let i = 0; i < n; i++) if (k.w[i] > wm) wm = k.w[i];
  const NB = 14, seaux = Array.from({ length: NB }, () => []);
  for (let i = 0; i < n; i++) { if (k.x[i] > xm) continue; const b = Math.min(NB - 1, Math.floor(Math.log1p(k.w[i]) / Math.log1p(wm) * NB)); seaux[b].push(i); }
  return { ...k, n, xm, ym, ua: ua - (ub - ua) * .03, ub: ub + (ub - ua) * .03, seaux, dx: pasMedian(xs), dy: pasMedian(ys) };
}
function pasMedian(s) { const d = []; for (let i = 1; i < s.length; i++) if (s[i] > s[i - 1]) d.push(s[i] - s[i - 1]); d.sort((a, b) => a - b); return d.length ? d[Math.floor(d.length / 2)] : 1; }
function rampe(i, n) { const f = i / (n - 1);
  if (sombre()) { const a = [18, 58, 76], b = [160, 240, 222]; return `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * Math.pow(f, .8))).join(',')})`; }
  const a = [196, 212, 222], b = [16, 44, 72]; return `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * Math.pow(f, .75))).join(',')})`; }
function taille(el, ctx) { const r = el.getBoundingClientRect(), p = devicePixelRatio || 1; if (el.width !== Math.round(r.width * p) || el.height !== Math.round(r.height * p)) { el.width = Math.round(r.width * p); el.height = Math.round(r.height * p); }
  ctx.setTransform(p, 0, 0, p, 0, 0); return { W: r.width, H: r.height }; }
function couleurLigne(l, avec) { if (!avec) return css('--bleu'); if (l.Z === null) return css('--encre-2'); if (l.balise) return css('--or'); return l.sur ? css('--vert') : css('--orange'); }
const nul = v => v === null || v === undefined;
const lignesAffichees = m => { const K = m.res.comptage, avec = !!K.procede; return { avec, L: avec ? K.lignes : m.res.chaine.lignes }; };
/* name of a line: its isotope when its element group resolves isotopes, else its element */
const nomDe = l => nul(l.Z) ? '' : !nul(l.A) ? noyau(l.A, l.Z) : (l.element || EL[l.Z] || '');
/* ---------- view of the map: box zoom, pan, wheel. Everything drawn goes through the same transform, so lines, names, labels and clicks follow. ---------- */
S.zkx = 1; S.zky = 1; S.zx = 0; S.zy = 0; S.vuesAvant = []; S.outil = 'pointeur';      /* pointer: a click places or edits a label, a drag does nothing */
const KMAX = 400;
function borneVue(W, H) { const Wp = W - M.g - M.d, Hp = H - M.h - M.b; S.zkx = Math.max(1, Math.min(KMAX, S.zkx)); S.zky = Math.max(1, Math.min(KMAX, S.zky));
  S.zx = Math.max(0, Math.min(Wp * (1 - 1 / S.zkx), S.zx)); S.zy = Math.max(0, Math.min(Hp * (1 - 1 / S.zky), S.zy)); return { kx: S.zkx, ky: S.zky, ox: S.zx, oy: S.zy }; }
const gardeVue = () => { S.vuesAvant.push([S.zkx, S.zky, S.zx, S.zy]); if (S.vuesAvant.length > 40) S.vuesAvant.shift(); };
function zoome(f, mx, my) { if (!GEO) return; const kx0 = S.zkx, ky0 = S.zky, kx1 = Math.max(1, Math.min(KMAX, kx0 * f)), ky1 = Math.max(1, Math.min(KMAX, ky0 * f)); if (mx === undefined) { mx = (M.g + GEO.W - M.d) / 2; my = (M.h + GEO.H - M.b) / 2; }
  S.zx += (mx - M.g) / kx0 - (mx - M.g) / kx1; S.zy += (my - M.h) / ky0 - (my - M.h) / ky1; S.zkx = kx1; S.zky = ky1; fermeBulle(); dessine(); }      /* the point under the cursor stays where it is */
function zoomeBoite(x0, y0, x1, y1) { if (!GEO) return; const Wp = GEO.W - M.g - M.d, Hp = GEO.H - M.h - M.b, cl = (v, a, b) => Math.max(a, Math.min(b, v));       /* the selected rectangle becomes the whole view */
  x0 = cl(x0, M.g, GEO.W - M.d); x1 = cl(x1, M.g, GEO.W - M.d); y0 = cl(y0, M.h, GEO.H - M.b); y1 = cl(y1, M.h, GEO.H - M.b); const lx = Math.abs(x1 - x0), ly = Math.abs(y1 - y0); if (lx < 8 && ly < 8) return;
  gardeVue();
  if (lx >= 8) { const a = (Math.min(x0, x1) - M.g) / S.zkx + S.zx, b = (Math.max(x0, x1) - M.g) / S.zkx + S.zx; S.zkx = Math.min(KMAX, Wp / Math.max(b - a, 1e-6)); S.zx = a; }       /* a thin box zooms one axis only */
  if (ly >= 8) { const a = (Math.min(y0, y1) - M.h) / S.zky + S.zy, b = (Math.max(y0, y1) - M.h) / S.zky + S.zy; S.zky = Math.min(KMAX, Hp / Math.max(b - a, 1e-6)); S.zy = a; }
  fermeBulle(); dessine(); }
function vueEntiere() { if (S.zkx > 1 || S.zky > 1) gardeVue(); S.zkx = S.zky = 1; S.zx = S.zy = 0; fermeBulle(); dessine(); }
function vuePrecedente() { const v = S.vuesAvant.pop(); if (!v) return; [S.zkx, S.zky, S.zx, S.zy] = v; fermeBulle(); dessine(); }
function choisitOutil(o) { S.outil = o; document.querySelectorAll('#outils-carte button[data-o]').forEach(b => b.classList.toggle('choisi', b.dataset.o === o)); toile.style.cursor = o === 'main' ? 'grab' : 'crosshair'; }
let GEO = null;
function dessine() {
  const { W, H } = taille(toile, c); c.clearRect(0, 0, W, H); GEO = null;
  const m = cur(); if (!m) return; const D = m.res ? m.donnees : m.apercu; if (!D) return;
  const f = m.res && D.u2 ? S.vue : 0, e = f * f * (3 - 2 * f);
  const Z = borneVue(W, H), zx = v => M.g + (v - M.g - Z.ox) * Z.kx, zy = v => M.h + (v - M.h - Z.oy) * Z.ky;                 /* the view: zoom and pan, applied to everything drawn on the map */
  const X = x => zx(M.g + x / D.xm * (W - M.g - M.d)), Yb = y => zy(H - M.b - y / D.ym * (H - M.h - M.b)), Yu = u => zy(H - M.b - (u - D.ua) / (D.ub - D.ua) * (H - M.h - M.b));
  const Y = (y, u) => u === null || u === undefined || !isFinite(u) ? Yb(y) : Yb(y) + (Yu(u) - Yb(y)) * e;
  GEO = { X, Y, D, e, W, H };
  const cadre = () => { c.save(); c.beginPath(); c.rect(M.g, M.h, W - M.g - M.d, H - M.h - M.b); c.clip(); }, dedans = (x, y) => x >= M.g - 1 && x <= W - M.d + 1 && y >= M.h - 1 && y <= H - M.b + 1;
  const lx = Math.max(1.3, D.dx / D.xm * (W - M.g - M.d) * Z.kx + .4), ly = Math.max(1.3, D.dy / D.ym * (H - M.h - M.b) * Z.ky + .4);
  { const f = k => k < 10 ? k.toFixed(1) : Math.round(k), zoome_ = Z.kx > 1.001 || Z.ky > 1.001; $('#outils-carte').hidden = !m.res; $('#zoom-niveau').textContent = zoome_ ? (Math.abs(Z.kx - Z.ky) < .05 ? '×' + f(Z.kx) : 'x ×' + f(Z.kx) + ' · y ×' + f(Z.ky)) : '';
    $('#o-tout').disabled = !zoome_; $('#o-retour').disabled = !S.vuesAvant.length; }
  const Iso = m.res && m.res.isotopes, parIso = Iso && Iso.lignes.length && D.A && $('#par-iso').checked;
  const finale = !!(S.finale && Iso && Iso.lignes.length && D.A);
  if ((parIso || finale) && !D.cl) {                                /* isotope clusters: one colour for each nucleus */
    D.noy = Iso.lignes.filter(l => !l.double).map(l => [l.Z, l.A]).sort((a, b) => a[0] - b[0] || a[1] - b[1]); const rang = {}; D.noy.forEach((q, k) => { rang[q[0] + '-' + q[1]] = k + 1; });
    D.cl = Int16Array.from(D.A, (A, i) => A ? (rang[D.Z[i] + '-' + A] || 0) : 0); }
  const teinte = k => 'oklch(' + (sombre() ? [.78, .68, .86] : [.55, .45, .64])[k % 3] + ' .16 ' + ((k * 137.508 + 25) % 360).toFixed(1) + ')';      /* neighbours on the chart get well-separated hues */
  const colorie = parIso || finale, tons = colorie ? [css('--encre-2')].concat(D.noy.map((q, k) => teinte(k))) : null;
  { const lg = $('#leg-iso'), cle = colorie ? S.i + ':' + D.noy.map(q => q[1] + '-' + q[0]).join(',') + (sombre() ? 's' : 'c') : ''; if (lg.dataset.cle !== cle) { lg.dataset.cle = cle; lg.hidden = !colorie;
      lg.innerHTML = colorie ? D.noy.map((q, k) => (k && D.noy[k - 1][0] !== q[0] ? '<span class="sep"></span>' : '') + '<span class="puce-iso"><i style="background:' + tons[k + 1] + '"></i>' + noyau(q[1], q[0]) + '</span>').join('') : ''; } }
  D.seaux.forEach((s, b) => { if (!colorie) c.fillStyle = rampe(b, D.seaux.length); const a0 = .3 + .7 * b / (D.seaux.length - 1);
    for (const i of s) { const u = D.u2 ? D.u2[i] : null, perdu = e > 0 && (u === null || !isFinite(u)); let al = perdu ? 1 - e : 1;
      if (colorie) { const cl = D.cl[i]; c.fillStyle = tons[cl]; al *= cl ? (finale ? .45 + .55 * a0 : a0) : a0 * (finale ? .3 : .55); }
      const y = Y(D.y[i], u); if (y < M.h - 2 || y > H - M.b + 2) continue; const x = X(D.x[i]); if (x < M.g - 2 || x > W - M.d + 2) continue; c.globalAlpha = al; c.fillRect(x - lx / 2, y - ly / 2, lx, ly); } });
  c.globalAlpha = 1;
  c.strokeStyle = css('--encre-2'); c.lineWidth = 1; c.beginPath(); c.moveTo(M.g, M.h); c.lineTo(M.g, H - M.b); c.lineTo(W - M.d, H - M.b); c.stroke();
  c.fillStyle = css('--encre-2'); c.font = '500 12.5px ' + police(); c.textAlign = 'center';
  c.fillText(t('ax.x'), (M.g + W - M.d) / 2, H - 12);
  c.save(); c.translate(16, (M.h + H - M.b) / 2); c.rotate(-Math.PI / 2); c.fillText(t(e > .5 ? 'ax.u' : 'ax.y'), 0, 0); c.restore();
  if (!m.res) return;
  const { avec, L } = lignesAffichees(m), I = m.res.isotopes;
  if (I && I.elements && e > .99 && !finale) I.elements.forEach((g, k) => {              /* data grouped around each identified element */
    const y1 = Math.max(Yu(g.haut), M.h), y2 = Math.min(Yu(g.bas), H - M.b); if (y2 <= y1) return; c.fillStyle = css('--violet'); c.globalAlpha = k % 2 ? .05 : .10; c.fillRect(M.g + 1, y1, W - M.g - M.d - 1, y2 - y1); c.globalAlpha = 1; });
  c.font = '600 16px "Barlow Condensed", ' + police(); c.textAlign = 'left';
  const occupes = [], bout = (l, u) => { for (let k = l.trace.length - 1; k >= 0; k--) { const x = X(l.trace[k][0]), y = Y(l.trace[k][1], u); if (dedans(x, y)) return [x, y]; } return null; };      /* last visible point of a line: where its name goes */
  L.forEach((l, j) => {
    const u = avec ? l.u : l.u2; if (!l.trace || !l.trace.length) return;
    const libre = l.attribue && !l.balise && !l.sur, coul = avec && (l.isotope || libre) ? css('--violet') : couleurLigne(l, avec); let tirets = [], ep = 2, nom = '';
    if (avec) { if (l.Z === null) { ep = 1; tirets = [2, 6]; } else if (l.balise || l.sur) { ep = 2.6; nom = nomDe(l); } else if (libre) { ep = l.ancre ? 2.2 : 1.3; nom = l.double ? '' : nomDe(l); } else if (l.isotope) { ep = 1.6; nom = nomDe(l); } else { tirets = [6, 5]; nom = nomDe(l) + '?'; } }
    else { tirets = [3, 5]; ep = 1.6; nom = (l.element || EL[l.Z] || '') + (j === 0 ? ' ±4' : ''); }
    if (j === S.survol) ep += 2;
    if (finale) { if (l.double || l.A === undefined || l.A === null) return; const k = D.noy.findIndex(q => q[0] === l.Z && q[1] === l.A); if (k < 0) return; const p = bout(l, u); if (!p) return; let x = p[0] + 6, y = p[1] + 4; if (y < M.h + 8) y = M.h + 8;
      while (occupes.some(o => Math.abs(o[1] - y) < 13 && Math.abs(o[0] - x) < 34)) x += 30; occupes.push([x, y]); x = Math.min(x, W - 30); c.lineWidth = 4; c.strokeStyle = css('--carte'); c.lineJoin = 'round'; c.strokeText(nomDe(l), x, y); c.fillStyle = tons[k + 1]; c.fillText(nomDe(l), x, y); return; }
    cadre(); c.strokeStyle = coul; c.lineWidth = ep; c.setLineDash(tirets); c.beginPath();
    l.trace.forEach((p, k) => { const x = X(p[0]), y = Y(p[1], u); k ? c.lineTo(x, y) : c.moveTo(x, y); }); c.stroke(); c.setLineDash([]); c.restore();
    if (nom) { const p = bout(l, u); if (!p) return; let x = p[0] + 6, y = p[1] + 4; if (y < M.h + 8) y = M.h + 8;
      while (occupes.some(o => Math.abs(o[1] - y) < 13 && Math.abs(o[0] - x) < 34)) x += 30;
      occupes.push([x, y]); x = Math.min(x, W - 30); c.lineWidth = 4; c.strokeStyle = css('--carte'); c.lineJoin = 'round'; c.strokeText(nom, x, y); c.fillStyle = coul; c.fillText(nom, x, y); }
  });
  if (!finale) m.etiquettes.forEach(q => { const u = q.u2 === undefined ? null : q.u2, x = X(q.x), y = Y(q.y, u); if (!dedans(x, y)) return;
    c.fillStyle = css('--or'); c.strokeStyle = css('--carte'); c.lineWidth = 2; c.beginPath(); c.arc(x, y, 7, 0, 7); c.fill(); c.stroke();
    c.fillStyle = '#10181d'; c.font = '700 10px ' + police(); c.textAlign = 'center'; c.fillText(EL[q.Z] || q.Z, x, y + 3.5); c.textAlign = 'left'; c.font = '600 16px "Barlow Condensed", ' + police(); });
}
let anim = null;
function vue(cible, finale) { S.cible = cible; S.finale = !!finale; $('#vue-brute').classList.toggle('choisi', cible === 0 && !finale); $('#vue-droite').classList.toggle('choisi', cible === 1); $('#vue-finale').classList.toggle('choisi', !!finale); document.querySelector('.vues .leg').hidden = !!finale; fermeBulle();
  if (Q.has('fige')) { S.vue = cible; dessine(); return; }
  cancelAnimationFrame(anim); const pas = () => { S.vue += Math.sign(S.cible - S.vue) * .035; if (Math.abs(S.cible - S.vue) < .04) S.vue = S.cible; dessine(); if (S.vue !== S.cible) anim = requestAnimationFrame(pas); }; pas(); }
$('#vue-brute').onclick = () => vue(0); $('#vue-droite').onclick = () => vue(1); $('#vue-finale').onclick = () => vue(0, true);
addEventListener('resize', () => { dessine(); dessineGraphe(); });

/* hovering a line says what it is */
let attenteSurvol = false;
toile.addEventListener('mousemove', ev => { if (attenteSurvol) return; attenteSurvol = true; requestAnimationFrame(() => { attenteSurvol = false; const m = cur(), info = $('#survol');
  if (!m || !m.res || !GEO || S.occupe) { info.style.display = 'none'; return; }
  const r = toile.getBoundingClientRect(), mx = ev.clientX - r.left, my = ev.clientY - r.top, { avec, L } = lignesAffichees(m); let b = -1, bd = 14 * 14;
  L.forEach((l, j) => { const u = avec ? l.u : l.u2; (l.trace || []).forEach(p => { const d = (GEO.X(p[0]) - mx) ** 2 + (GEO.Y(p[1], u) - my) ** 2; if (d < bd) { bd = d; b = j; } }); });
  if (b !== S.survol) { S.survol = b; dessine(); }
  if (b < 0) { info.style.display = 'none'; return; } const l = L[b], Z = l.Z;
  info.innerHTML = nul(Z) ? t('tip.none') : '<b>' + (avec ? nomDe(l) : EL[Z] || '') + '</b> · Z = ' + Z + (avec && !nul(l.A) ? ', A = ' + l.A : '') + ' · ' + statut(l, avec)[1];
  info.style.display = 'block'; info.style.left = Math.min(mx + 14, r.width - info.offsetWidth - 6) + 'px'; info.style.top = Math.max(my - 34, 4) + 'px'; }); });
toile.addEventListener('mouseleave', () => { $('#survol').style.display = 'none'; if (S.survol >= 0) { S.survol = -1; dessine(); } });

/* gestures on the map. Drag: zoom on the selected box, or move the map, according to the tool chosen; wheel: zoom at the cursor; pinch: zoom; double click: whole map. A plain click still places a label. */
const GESTE = { pts: new Map(), glisse: false, d0: 0, x0: 0, y0: 0 }, boite = $('#boite-zoom');
const dansToile = ev => { const r = toile.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
toile.addEventListener('wheel', ev => { if (!GEO || !cur() || !cur().res || S.outil === 'pointeur') return; ev.preventDefault();      /* pointer tool: the wheel scrolls the page as usual, the map does not zoom */ const [mx, my] = dansToile(ev); zoome(Math.exp(-ev.deltaY * (ev.ctrlKey ? .01 : .0018)), mx, my); }, { passive: false });
toile.addEventListener('pointerdown', ev => { if (ev.button > 0) return; GESTE.pts.set(ev.pointerId, [ev.clientX, ev.clientY]); GESTE.glisse = false; [GESTE.x0, GESTE.y0] = dansToile(ev);
  if (GESTE.pts.size === 2) { const [a, b] = [...GESTE.pts.values()]; GESTE.d0 = Math.hypot(a[0] - b[0], a[1] - b[1]); boite.hidden = true; } });
toile.addEventListener('pointermove', ev => { if (!GESTE.pts.has(ev.pointerId) || !GEO || !cur() || !cur().res) return; const avant = GESTE.pts.get(ev.pointerId); GESTE.pts.set(ev.pointerId, [ev.clientX, ev.clientY]); const [mx, my] = dansToile(ev);
  if (GESTE.pts.size === 2) { const [a, b] = [...GESTE.pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), r = toile.getBoundingClientRect(); if (GESTE.d0 > 0 && d > 0) { GESTE.glisse = true; zoome(d / GESTE.d0, (a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top); GESTE.d0 = d; } return; }
  if (S.outil === 'pointeur') return;                               /* pointer tool: the map never moves under the hand, the click that follows still places a label */
  if (!GESTE.glisse && Math.hypot(mx - GESTE.x0, my - GESTE.y0) < 5) return;
  if (!GESTE.glisse) { GESTE.glisse = true; try { toile.setPointerCapture(ev.pointerId); } catch (e) {} fermeBulle(); $('#survol').style.display = 'none'; if (S.outil === 'main') { toile.style.cursor = 'grabbing'; gardeVue(); } }
  if (S.outil === 'main') { S.zx -= (ev.clientX - avant[0]) / S.zkx; S.zy -= (ev.clientY - avant[1]) / S.zky; dessine(); return; }
  const cl = (v, a, b) => Math.max(a, Math.min(b, v)), x0 = cl(GESTE.x0, M.g, GEO.W - M.d), x1 = cl(mx, M.g, GEO.W - M.d), y0 = cl(GESTE.y0, M.h, GEO.H - M.b), y1 = cl(my, M.h, GEO.H - M.b);       /* the box being drawn */
  const fx = Math.abs(x1 - x0) < 8 && Math.abs(y1 - y0) >= 8, fy = Math.abs(y1 - y0) < 8 && Math.abs(x1 - x0) >= 8;
  boite.hidden = false; boite.style.left = (fx ? M.g : Math.min(x0, x1)) + 'px'; boite.style.width = (fx ? GEO.W - M.g - M.d : Math.abs(x1 - x0)) + 'px'; boite.style.top = (fy ? M.h : Math.min(y0, y1)) + 'px'; boite.style.height = (fy ? GEO.H - M.h - M.b : Math.abs(y1 - y0)) + 'px'; });
const finGeste = ev => { const avait = GESTE.pts.has(ev.pointerId); GESTE.pts.delete(ev.pointerId); toile.style.cursor = S.outil === 'main' ? 'grab' : 'crosshair';
  if (avait && GESTE.glisse && S.outil === 'boite' && !boite.hidden && ev.type === 'pointerup') { const [mx, my] = dansToile(ev); zoomeBoite(GESTE.x0, GESTE.y0, mx, my); }
  boite.hidden = true; if (GESTE.glisse) setTimeout(() => { GESTE.glisse = false; }, 0); };
toile.addEventListener('pointerup', finGeste); toile.addEventListener('pointercancel', finGeste);
toile.addEventListener('dblclick', ev => { ev.preventDefault(); vueEntiere(); });
document.querySelectorAll('#outils-carte button[data-o]').forEach(b => b.onclick = () => choisitOutil(b.dataset.o));
$('#o-plus').onclick = () => { gardeVue(); zoome(1.6); }; $('#o-moins').onclick = () => { gardeVue(); zoome(1 / 1.6); }; $('#o-tout').onclick = vueEntiere; $('#o-retour').onclick = vuePrecedente;
const titresOutils = () => document.querySelectorAll('#outils-carte button[data-t]').forEach(b => { b.title = t(b.dataset.t); b.setAttribute('aria-label', t(b.dataset.t)); }); titresOutils(); I18N.quand(titresOutils);

/* ---------- labels ---------- */
function fermeBulle() { $('#bulle').classList.remove('actif'); S.clic = null; }
toile.addEventListener('click', ev => {
  if (GESTE.glisse) return;                                         /* the end of a drag is not a label */
  const m = cur(); if (!m || !m.res || S.occupe || !GEO) return;
  const r = toile.getBoundingClientRect(), mx = ev.clientX - r.left, my = ev.clientY - r.top, D = GEO.D; let best = -1, bd = 1e9;
  for (let i = 0; i < D.n; i++) { const u = D.u2[i]; if (GEO.e > .5 && (u === null || !isFinite(u))) continue; const dx = GEO.X(D.x[i]) - mx, dy = GEO.Y(D.y[i], u) - my, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = i; } }
  if (best < 0 || bd > 30 * 30 || mx < M.g || mx > GEO.W - M.d || my < M.h || my > GEO.H - M.b) return fermeBulle();
  S.clic = { x: D.x[best], y: D.y[best], u2: D.u2[best] }; $('#survol').style.display = 'none';
  const b = $('#bulle'); b.classList.add('actif'); b.style.left = Math.min(mx + 14, r.width - 258) + 'px'; b.style.top = Math.min(Math.max(my - 30, 8), r.height - 160) + 'px';
  const proche = devine(m, S.clic.u2); if (proche) { $('#bulle-z').value = proche; majBulle(); } { const la = ligneIso(m, S.clic.u2); $('#bulle-a').value = la ? la.A : ''; $('#bulle-a').dataset.pre = la ? la.A + '-' + la.Z : ''; }      /* the mass read on this line, to correct if wrong */ $('#bulle-z').focus(); $('#bulle-z').select();
});
/* isotope names given by hand: one per peak, as many as wanted inside a charge */
const ligneIso = (m, u, Z) => { const I = m.res && m.res.isotopes; if (!I || u === null || u === undefined) return null; let b = null, d = 1e99; I.lignes.forEach(l => { if (l.double || (Z && l.Z !== Z)) return; const e = Math.abs((l.up ?? l.u) - u); if (e < d) { d = e; b = l; } }); return b; };
function nommeMasse(Z, A, u) { const m = cur(), cible = ligneIso(m, u, Z); m.masses = (m.masses || []).filter(q => !(q.Z === Z && ligneIso(m, q.u, Z) === cible)); m.masses.push({ Z, A, u }); fermeBulle(); lit(S.i); }
function oteMasse(Z, u) { const m = cur(), cible = ligneIso(m, u, Z); m.masses = (m.masses || []).filter(q => !(q.Z === Z && ligneIso(m, q.u, Z) === cible)); lit(S.i); }
function devine(m, u) { if (u === null) return null; const L = m.res.comptage.procede ? m.res.comptage.lignes : m.res.chaine.lignes.map(l => ({ u: l.u2, Z: l.Z })); let z = null, d = 1e99;
  L.forEach(l => { if (!nul(l.Z) && l.u !== null && Math.abs(l.u - u) < d) { d = Math.abs(l.u - u); z = l.Z; } }); return z; }
function majBulle() { $('#bulle-el').textContent = EL[+$('#bulle-z').value] || '?'; }
$('#bulle-z').addEventListener('input', majBulle);
$('#bulle-z').addEventListener('keydown', e => { if (e.key === 'Enter') $('#bulle-ok').click(); if (e.key === 'Escape') fermeBulle(); });
$('#bulle-ok').onclick = () => { const Z = Math.round(+$('#bulle-z').value), A = Math.round(+$('#bulle-a').value); if (!S.clic || !(Z >= 1 && Z <= 59)) return; const q = { x: S.clic.x, y: S.clic.y, Z, u2: S.clic.u2 }, m = cur(), la = ligneIso(m, S.clic.u2), change = A >= Z && A <= 3 * Z + 4 && $('#bulle-a').dataset.pre !== A + '-' + Z;
  if (change && la && la.Z === Z) return nommeMasse(Z, A, S.clic.u2);          /* same charge, another mass: only this isotope is renamed */
  if (change) { m.masses = (m.masses || []).filter(v => !(v.Z === Z && Math.abs(v.u - S.clic.u2) < 1e-9)); m.masses.push({ Z, A, u: S.clic.u2 }); }
  pose(q); };
$('#bulle-a').addEventListener('keydown', e => { if (e.key === 'Enter') $('#bulle-ok').click(); if (e.key === 'Escape') fermeBulle(); });
function pose(q) { const m = cur(); m.etiquettes = m.etiquettes.filter(e => e.Z !== q.Z); m.etiquettes.push(q); fermeBulle(); lit(S.i); }
function retire(Z) { const m = cur(); m.etiquettes = m.etiquettes.filter(e => e.Z !== Z); lit(S.i); }

/* ---------- panels ---------- */
function statut(l, avec) { return !avec ? ['etat-chaine', t('st.map')] : l.attribue && !l.balise && !l.sur ? ['etat-iso', t('st.attr')] : l.conflit ? ['etat-non', t('st.conflit')] : l.isotope ? ['etat-iso', t('st.iso')] : l.balise ? ['etat-eti', t('st.eti')] : l.sur ? ['etat-sur', t('st.sur')] : ['etat-non', t('st.non')]; }
function bilan(m) {                                               /* one line of summary per map (list and CSV) */
  if (!m.res) return null; const C = m.res.chaine, K = m.res.comptage, G = m.res.controle, avec = !!K.procede;
  return { Z0: C.Z0, largeur: C.largeur, lignes: K.lignes.length, etiquettes: m.etiquettes.length, sures: avec ? K.lignes.filter(l => l.sur).length : 0, compatible: K.compatible, isotopes: m.res.isotopes ? m.res.isotopes.lignes.length : 0,
    sigma: G ? G.resume.sigma_Z_mediane : null, fom: G ? G.resume.fom_min : null, derive: G ? G.resume.rectitude_max : null };
}
const enEchec = m => !!(m && m.source && (S.essais.find(e => e.nom === m.source) || {}).statut === 'echec');     /* a test map on which Cordeau is known to fail */
function majListe() {
  $('#liste').innerHTML = S.cartes.length ? S.cartes.map((m, k) => { const b = bilan(m), cl = m.etat === 'ok' ? 'ok' : m.etat === 'lit' ? 'lit' : m.etat === 'neuf' ? '' : 'stop';
    const sous = b ? (EL[b.Z0] || '?') + ' ±' + b.largeur + ' · ' + b.lignes + ' ' + t('l.found') + (b.etiquettes ? ' · ' + b.sures + ' ' + t('l.sure') : '') + (b.isotopes ? ' · ' + b.isotopes + ' ' + t('r.noyaux') : '') : t('e.' + m.etat);
    return '<button class="fiche' + (k === S.i ? ' ici' : '') + (m.temporaire ? ' temp' : '') + '" data-k="' + k + '"><div class="nom"><i class="point ' + cl + '"></i><span>' + m.titre + '</span></div><div class="sous">' + (enEchec(m) ? '<span class="t-echec-court">' + t('ech.tag') + '</span><br>' : '') + (m.annonce.type === 'SiSi' ? 'Si–Si' : 'Si–CsI') + ' · ' + sous + '</div></button>'; }).join('')
    : '<p class="leg" style="margin:0">' + t('m.empty') + '</p>';
  $('#liste').querySelectorAll('.fiche').forEach(b => b.onclick = () => choisit(+b.dataset.k));
  $('#lit-tout').disabled = S.occupe || !S.cartes.some(m => m.etat !== 'ok'); $('#resume-csv').disabled = !S.cartes.some(m => m.res); $('#pour-toutes').hidden = S.cartes.length < 2;
}
function majEtapes() {
  const m = cur(), e = !m ? 1 : !m.res ? 2 : 3;
  [1, 2, 3].forEach(k => { $('#pas' + k).classList.toggle('ici', k === e); $('#pas' + k).classList.toggle('fait', k < e); });
  $('#conseil').textContent = t(e === 1 ? 'hint.1' : e === 2 ? (m.etat === 'stop' || m.etat === 'err' ? 'hint.2b' : 'hint.2') : m.etiquettes.length === 0 ? 'hint.3a' : m.etiquettes.length === 1 ? 'hint.3b' : 'hint.3c');
}
function majTout() { majListe(); majEtapes(); majPanneaux(); dessine(); if (typeof majDiag === 'function') majDiag(); }
function majPanneaux() {
  const m = cur(), r = m && m.res; $('#accueil').style.display = S.cartes.length ? 'none' : 'flex'; $('#lance').disabled = !m || S.occupe;
  $('#r-echec').hidden = !enEchec(m);
  $('#resume-vide').hidden = !!r; $('#resume-plein').hidden = !r; $('#etiquettes').hidden = !r; $('#tab').hidden = !r; $('#controle').hidden = !(r && r.controle);
  if (!r) { $('#resume-vide').innerHTML = m && (m.etat === 'stop' || m.etat === 'err') ? '<span class="ko">' + (t(m.etat === 'stop' ? 'a.stop' : 'a.err') + ' ' + m.message).replace(/</g, '&lt;') + '</span>' : m ? t('vide1', { nom: '<b>' + m.titre + '</b>' }) : t('vide0'); return; }
  const C = r.chaine, K = r.comptage, avec = !!K.procede, G = r.controle;
  $('#r-z0').innerHTML = (EL[C.Z0] || '?') + '<small>Z = ' + C.Z0 + ' ± ' + C.largeur + '</small>';
  const sures = avec ? K.lignes.filter(l => l.sur).length : 0, nommees = avec ? K.lignes.filter(l => l.Z !== null).length : C.lignes.length, sans = avec ? K.lignes.filter(l => l.Z === null).length : 0;
  $('#r-n').innerHTML = avec ? sures + '<small>' + t('of') + ' ' + nommees + '</small>' : C.lignes.length; $('#r-n-leg').textContent = t(avec ? 'l.sure' : 'l.found');
  let p; const I = r.isotopes, nIso = I ? I.lignes.length : 0; $('#iso-nav').hidden = S.local; $('#l-par-iso').hidden = !nIso; document.querySelectorAll('.hors-auteur').forEach(e => { e.hidden = !!(I && I.procede === 'auteur'); }); $('#export-id').hidden = !r.carte.Z;
  if (nIso && !m.nzVu) { m.nzVu = true; if (S.graphe !== 4 && S.graphe !== 5) { S.graphe = 4; document.querySelectorAll('.onglets button').forEach(v => v.classList.toggle('choisi', +v.dataset.g === 4)); $('#l-log').style.visibility = 'hidden'; } }   /* isotopes just found: show them on the N–Z chart */
  if (!avec) p = t('p.none');
  else if (K.compatible === false) p = '<span class="ko">' + t('p.incompat') + '</span> ' + t('p.incompat2');
  else p = t(m.etiquettes.length === 1 ? 'p.one' : 'p.two') + ' ' + t(sures ? 'p.green' : 'p.nogreen') + (m.etiquettes.length === 1 ? ' ' + t('p.second') + ' ' + t('iso.deux') : '') + (sans ? ' ' + t('p.unnamed', { n: sans }) : '');
  if (I && nIso) p += ' ' + t('p.isoz', { n: nIso, k: I.elements.filter(g => g.resolu).length }) + (I.contredits.length ? ' <span class="bof">' + t('iso.contre', { el: I.contredits.map(Z => EL[Z]).join(', ') }) + '</span>' : '');
  { const ks = I && nIso ? I.elements.filter(g => g.resolu && g.echelle && g.echelle !== 1) : []; if (ks.length) p += ' ' + t('iso.echelle', { k: ks.map(g => (EL[g.Z] || '') + ' ×' + nb(g.echelle, 1)).join(', ') }); }
  if (I && nIso && I.ambigus && I.ambigus.length) p += ' <span class="bof">' + t('iso.ambigu', { el: I.ambigus.map(Z => EL[Z]).join(', ') }) + '</span>';
  if (I && I.conflits) p += ' <span class="bof">' + t('iso.conflit', { n: I.conflits }) + '</span>';
  if (I && I.procede === 'auteur') {                               /* the author's procedure: charges in succession from the labels, then isotopes in each charge */
    const E = I.elements, l0 = K.lignes.find(l => !nul(l.Z));
    p = I.echec ? '<span class="ko">' + t('p.ordre') + '</span>' : t('p.auteur', { k: E.length, a: EL[E[0].Z] || '', b: EL[E[E.length - 1].Z] || '', n: nIso })
      + (I.coherence.absentes.length ? ' <span class="bof">' + t('p.absentes', { el: I.coherence.absentes.map(Z => EL[Z]).join(', ') }) + '</span>' : ' ' + t('p.coherent'));
    if (l0) $('#r-z0').innerHTML = nomDe(l0) + '<small>Z = ' + l0.Z + ', A = ' + l0.A + '</small>';
    $('#r-n').innerHTML = nIso; $('#r-n-leg').textContent = t('r.noyaux'); }
  $('#r-z0-leg').textContent = t(I && I.procede === 'auteur' ? 'r.premier' : 'a.z0');
  $('#r-phrase').innerHTML = p;
  const ctrl = {}; (K.etiquettes || []).forEach(e => ctrl[e.Z] = e);
  $('#eti-liste').innerHTML = m.etiquettes.map(e => { const k = ctrl[e.Z], sup = k && !k.utilisee ? (k.nom_lu === e.Z ? ' <span class="ok">' + t('agrees') + '</span>' : ' <span class="ko">' + t('readas') + ' ' + (k.nom_lu === null ? '—' : EL[k.nom_lu]) + '</span>') : '';
    return '<span class="puce posee" data-z="' + e.Z + '"><b>' + (e.A ? noyau(e.A, e.Z) : EL[e.Z]) + '</b> Z = ' + e.Z + (e.A ? ', A = ' + e.A : '') + sup + ' ✕</span>'; }).join('');
  $('#eti-liste').querySelectorAll('.puce').forEach(q => q.onclick = () => retire(+q.dataset.z));
  (m.masses || []).forEach((q, k) => { const p = document.createElement('span'); p.className = 'puce posee'; p.innerHTML = '<b>' + noyau(q.A, q.Z) + '</b> ' + t('t.main') + ' ✕'; p.onclick = () => { m.masses.splice(k, 1); lit(S.i); }; $('#eti-liste').appendChild(p); });
  $('#eti-publiees').hidden = !m.publiees.length;
  $('#eti-puces').innerHTML = m.publiees.filter(e => !m.etiquettes.some(q => q.Z === e.Z)).map(e => '<span class="puce" data-z="' + e.Z + '"><b>' + e.etiquette + '</b></span>').join('');
  $('#eti-puces').querySelectorAll('.puce').forEach(q => q.onclick = () => { const e = m.publiees.find(v => v.Z === +q.dataset.z); pose({ x: e.x, y: e.y, Z: e.Z }); });
  (K.etiquettes || []).forEach(k => { const e = m.etiquettes.find(q => q.Z === k.Z); if (e) e.u2 = k.u; });
  /* table: one row per line of the full straightening, with its control values */
  const rang = K.lignes.map((l, i) => { const nomC = !avec ? C.lignes.reduce((a, v) => v.u2 !== null && (a === null || Math.abs(v.u2 - l.u) < Math.abs(a.u2 - l.u)) ? v : a, null) : null;
    const Z = avec ? l.Z : (nomC ? nomC.Z : null), g = G ? G.lignes[i] : null, f = G && G.paires[i] ? G.paires[i].fom : null;
    return { Z, el: Z === null ? '' : avec ? nomDe(l) : EL[Z], st: Z === null ? ['', '—'] : statut(l, avec), u: l.u, s: g ? g.sigma_Z : null, f }; });
  $('#lignes tbody').innerHTML = rang.slice().reverse().map(l => '<tr><td class="n">' + (l.Z === null ? '' : l.Z) + '</td><td>' + l.el + '</td><td class="' + l.st[0] + '">' + l.st[1] + '</td><td class="n">' + nb(l.u, 1) + '</td><td class="n">' + nb(l.s, 3) + '</td><td class="n">' + nb(l.f, 2) + '</td></tr>').join('');
  tableNoyaux(r); majAvis(); fermeEdition(); $('#aide-edite').hidden = !(r.isotopes && r.isotopes.lignes.length); gr.classList.toggle('editable', !!(r.isotopes && r.isotopes.lignes.length));
  m.table = rang;
  if (G) { $('#k-sigma').textContent = nb(G.resume.sigma_Z_mediane, 3); $('#k-fom').textContent = nb(G.resume.fom_min, 2); $('#k-droit').textContent = nb(G.resume.rectitude_max, 2); $('#k-ajust').innerHTML = G.resume.ajustees + '<small>' + t('of') + ' ' + G.resume.lignes + '</small>'; }
  dessineGraphe();
}
function telecharge(nom, texte) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([texte], { type: 'text/csv' })); a.download = nom; a.click(); }
$('#par-iso').onchange = () => dessine();
$('#avis').querySelectorAll('button[data-p]').forEach(b => b.onclick = () => { const P = $('#avis'); P.dataset.pert = P.dataset.pert === b.dataset.p ? '' : b.dataset.p; majAvis(); });
$('#avis').querySelectorAll('button[data-v]').forEach(b => b.onclick = () => { const P = $('#avis'); P.dataset.verdict = P.dataset.verdict === b.dataset.v ? '' : b.dataset.v; majAvis(); });
$('#avis-garde').onclick = gardeAvis;
$('#export-id').onclick = () => { const m = cur(), K = m.res.carte;     /* one row per map cell: its element and isotope cluster */
  telecharge(m.nom.replace(/\.[^.]+$/, '') + '_identification.csv', 'x,y,counts,Z,element,A\n' + K.x.map((x, i) => [x, K.y[i], K.w[i], K.Z[i] || '', K.Z[i] ? EL[K.Z[i]] || '' : '', K.A[i] || ''].join(',')).join('\n') + '\n'); };
$('#export').onclick = () => { const m = cur(); telecharge(m.nom.replace(/\.[^.]+$/, '') + '_lines.csv', 'Z,element,status,straightened_position,sigma_charge_units,FoM_with_next_line\n' +
  m.table.map(l => [l.Z === null ? '' : l.Z, l.el, l.st[1], l.u, l.s === null ? '' : l.s, l.f === null ? '' : l.f].join(',')).join('\n')); };
$('#resume-csv').onclick = () => telecharge('cordeau_summary.csv', 'map,telescope,d1_um,d2_um,state,first_Z_map_alone,width,lines,labels,guaranteed_names,labels_compatible,median_sigma_charge_units,min_FoM,max_drift_charge_units\n' +
  S.cartes.map(m => { const b = bilan(m) || {}; const v = x => x === null || x === undefined ? '' : x;
    return ['"' + m.nom + '"', m.annonce.type, m.annonce.d1, m.annonce.type === 'SiSi' ? m.annonce.d2 : '', m.etat, v(b.Z0), v(b.largeur), v(b.lignes), v(b.etiquettes), v(b.sures), v(b.compatible), v(b.sigma), v(b.fom), v(b.derive)].join(','); }).join('\n'));

/* ---------- control plots ---------- */
const gr = $('#graphe'), g = gr.getContext('2d'); let CIBLES = [], CASES_NZ = [];
const VERSION = (document.querySelector('meta[name="cordeau-version"]') || {}).content || '0', versionLisible = () => VERSION.length === 14 ? VERSION.slice(6, 8) + '/' + VERSION.slice(4, 6) + ' ' + VERSION.slice(8, 10) + ':' + VERSION.slice(10, 12) : '';
$('#perime-ok').onclick = () => location.reload();
document.querySelectorAll('.onglets button').forEach(b => b.onclick = () => { S.graphe = +b.dataset.g; document.querySelectorAll('.onglets button').forEach(v => v.classList.toggle('choisi', v === b)); $('#l-log').style.visibility = S.graphe === 0 || S.graphe === 5 ? 'visible' : 'hidden'; dessineGraphe(); });
$('#log').onchange = () => dessineGraphe();
function nomLigne(i) { const m = cur(), l = m && m.table && m.table[i]; return l && l.Z !== null ? l.el : '·'; }
function dessineGraphe() {
  const m = cur(); if (!m || !m.res || !m.res.controle || $('#controle').hidden) return;
  { const Iq = m.res.isotopes, Zq = Iq && Iq.lignes.length ? Iq.lignes.map(l => l.Z) : [1], rg = Math.max(...Zq) - Math.min(...Zq) + 1;        /* room for every element */
    gr.style.height = S.graphe === 4 ? Math.min(1400, Math.max(600, rg * 54 + 200)) + 'px' : S.graphe === 5 ? Math.max(1, Math.ceil(chargesAjustees(m).length / 5)) * 260 + 20 + 'px' : ''; }
  const { W, H } = taille(gr, g), G = m.res.controle, K = m.res.comptage, avec = !!K.procede, mg = { g: 64, d: 22, h: 22, b: 46 };
  g.clearRect(0, 0, W, H); CIBLES = []; const encre = css('--encre'), gris = css('--encre-2'), trait = css('--trait');
  const coul = i => avec ? couleurLigne(K.lignes[i], true) : css('--bleu');
  const axes = (xl, yl) => { g.strokeStyle = gris; g.lineWidth = 1; g.beginPath(); g.moveTo(mg.g, mg.h); g.lineTo(mg.g, H - mg.b); g.lineTo(W - mg.d, H - mg.b); g.stroke();
    g.fillStyle = gris; g.font = '500 12.5px ' + police(); g.textAlign = 'center'; g.fillText(xl, (mg.g + W - mg.d) / 2, H - 8); g.save(); g.translate(15, (mg.h + H - mg.b) / 2); g.rotate(-Math.PI / 2); g.fillText(yl, 0, 0); g.restore(); };
  const graduations = (ymin, ymax, Y, fmt, valeurs) => { g.font = '500 11.5px ' + police(); g.textAlign = 'right'; g.fillStyle = gris;
    (valeurs || [0, .25, .5, .75, 1].map(f => ymin + f * (ymax - ymin))).forEach(v => { const y = Y(v); if (y < mg.h - 1 || y > H - mg.b + 1) return; g.strokeStyle = trait; g.lineWidth = 1; g.setLineDash([2, 4]); g.beginPath(); g.moveTo(mg.g, y); g.lineTo(W - mg.d, y); g.stroke(); g.setLineDash([]); g.fillText(fmt(v), mg.g - 6, y + 4); }); };
  if (S.graphe === 4) return carteNZ(m, W, H);
  if (S.graphe === 5) return ajustementsIso(m, W, H);
  const serre = G.lignes.length > 22, tn = serre ? 11 : 15, saute = i => serre && i % 2 === 1;      /* many lines: one name out of two */
  if (S.graphe === 0) {                                            /* projection of the straightened coordinate, Gaussian fits */
    const h = G.histogramme, n = h.centres.length, lg = $('#log').checked, vmax = Math.max(...h.valeurs), plancher = lg ? Math.max(.5, vmax / 5e3) : 0;
    const X = u => mg.g + (u - h.centres[0]) / (h.centres[n - 1] - h.centres[0]) * (W - mg.g - mg.d), Y = v => lg ? H - mg.b - Math.log(Math.max(v, plancher) / plancher) / Math.log(vmax * 1.6 / plancher) * (H - mg.h - mg.b) : H - mg.b - v / (vmax * 1.12) * (H - mg.h - mg.b);
    graduations(0, vmax, Y, v => nb(v, 0), lg ? [1, 10, 100, 1e3, 1e4, 1e5, 1e6].filter(v => v >= plancher && v <= vmax * 1.6) : null);
    g.fillStyle = sombre() ? 'rgba(150,232,215,.30)' : 'rgba(22,56,90,.22)'; g.beginPath(); g.moveTo(X(h.centres[0]), H - mg.b);
    for (let i = 0; i < n; i++) { const x0 = X(h.centres[i] - h.pas / 2), x1 = X(h.centres[i] + h.pas / 2), y = Y(h.valeurs[i]); g.lineTo(x0, y); g.lineTo(x1, y); } g.lineTo(X(h.centres[n - 1]), H - mg.b); g.closePath(); g.fill();
    G.lignes.forEach((l, i) => { if (!l.sigma || !l.ajuste) return; const cl = coul(i); g.strokeStyle = cl; g.lineWidth = 2; g.beginPath(); const a = l.amplitude || 0, f = l.fond || 0;
      for (let k = -60; k <= 60; k++) { const u = l.centre + k / 60 * 3.2 * l.sigma, v = a * Math.exp(-.5 * (k / 60 * 3.2) ** 2) + f; k === -60 ? g.moveTo(X(u), Y(v)) : g.lineTo(X(u), Y(v)); } g.stroke();
      const yp = Y(a + f) - 7; if (!saute(i)) { g.fillStyle = cl; g.font = '600 ' + tn + 'px "Barlow Condensed", ' + police(); g.textAlign = 'center'; g.fillText(nomLigne(i), X(l.centre), Math.max(yp, mg.h - 4)); }
      CIBLES.push({ x: X(l.centre), y: Math.max(yp, mg.h), i }); });
    axes(t('ax.u'), t('q.counts'));
  } else if (S.graphe === 1) {                                     /* width of each line, in charge units */
    const v = G.lignes.map(l => l.sigma_Z), ok = v.filter(s => s !== null), vmax = Math.max(...ok, .05) * 1.2, n = v.length;
    const X = i => mg.g + (i + .5) / n * (W - mg.g - mg.d), Y = s => H - mg.b - s / vmax * (H - mg.h - mg.b);
    graduations(0, vmax, Y, s => nb(s, 2));
    const med = G.resume.sigma_Z_mediane; if (med !== null) { g.strokeStyle = gris; g.setLineDash([6, 4]); g.beginPath(); g.moveTo(mg.g, Y(med)); g.lineTo(W - mg.d, Y(med)); g.stroke(); g.setLineDash([]); g.fillStyle = gris; g.textAlign = 'right'; g.font = '500 12px ' + police(); g.fillText(t('q.med') + ' ' + nb(med, 3), W - mg.d - 4, Y(med) - 5); }
    v.forEach((s, i) => { if (!saute(i)) { g.fillStyle = encre; g.font = '600 ' + tn + 'px "Barlow Condensed", ' + police(); g.textAlign = 'center'; g.fillText(nomLigne(i), X(i), H - mg.b + 17); } if (s === null) return;
      g.strokeStyle = coul(i); g.lineWidth = 2; g.beginPath(); g.moveTo(X(i), Y(0)); g.lineTo(X(i), Y(s)); g.stroke(); g.fillStyle = coul(i); g.beginPath(); g.arc(X(i), Y(s), serre ? 3.5 : 5, 0, 7); g.fill(); CIBLES.push({ x: X(i), y: Y(s), i }); });
    axes('', t('q.sigma'));
  } else if (S.graphe === 2) {                                     /* separation of neighbours */
    const v = G.paires.map(p => p.fom), ok = v.filter(s => s !== null), vmax = Math.max(...ok, 1) * 1.15, n = v.length;
    const X = i => mg.g + (i + .5) / n * (W - mg.g - mg.d), Y = s => H - mg.b - s / vmax * (H - mg.h - mg.b), lb = Math.min(46, (W - mg.g - mg.d) / n * .62);
    graduations(0, vmax, Y, s => nb(s, 1));
    v.forEach((s, i) => { if (!saute(i)) { g.fillStyle = encre; g.font = '600 ' + (tn - 1) + 'px "Barlow Condensed", ' + police(); g.textAlign = 'center'; g.fillText(serre ? nomLigne(i) : nomLigne(i) + '–' + nomLigne(i + 1), X(i), H - mg.b + 17); } if (s === null) return;
      g.fillStyle = s >= .7 ? (sombre() ? 'rgba(150,232,215,.6)' : 'rgba(22,56,90,.55)') : css('--rouge'); const y = Y(s); g.beginPath(); g.roundRect(X(i) - lb / 2, y, lb, H - mg.b - y, [4, 4, 0, 0]); g.fill();
      if (!serre) { g.fillStyle = encre; g.font = '500 12px ' + police(); g.fillText(nb(s, 2), X(i), y - 5); } CIBLES.push({ x: X(i), y, i, paire: true }); });
    g.strokeStyle = css('--rouge'); g.setLineDash([6, 4]); g.lineWidth = 1.5; g.beginPath(); g.moveTo(mg.g, Y(.7)); g.lineTo(W - mg.d, Y(.7)); g.stroke(); g.setLineDash([]);
    g.fillStyle = gris; g.textAlign = 'right'; g.font = '500 12px ' + police(); g.fillText(t('q.ref'), W - mg.d - 4, Y(.7) - 5);
    axes('', t('q.fom'));
  } else {                                                         /* straightness: drift of each line along the map */
    let xa = Infinity, xb = -Infinity, dm = .05; G.lignes.forEach(l => l.rectitude.forEach(p => { xa = Math.min(xa, p[0]); xb = Math.max(xb, p[0]); dm = Math.max(dm, Math.abs(p[1])); })); dm *= 1.15;
    const X = x => mg.g + (x - xa) / (xb - xa) * (W - mg.g - mg.d - 30), Y = d => (mg.h + H - mg.b) / 2 - d / dm * (H - mg.h - mg.b) / 2;
    graduations(-dm, dm, Y, d => nb(d, 2));
    g.strokeStyle = gris; g.lineWidth = 1.2; g.beginPath(); g.moveTo(mg.g, Y(0)); g.lineTo(W - mg.d, Y(0)); g.stroke();
    G.lignes.forEach((l, i) => { if (!l.rectitude.length) return; g.strokeStyle = coul(i); g.lineWidth = serre ? 1.3 : 2; g.beginPath(); l.rectitude.forEach((p, k) => k ? g.lineTo(X(p[0]), Y(p[1])) : g.moveTo(X(p[0]), Y(p[1]))); g.stroke();
      const p = l.rectitude[l.rectitude.length - 1]; if (!serre) { g.fillStyle = coul(i); g.font = '600 14px "Barlow Condensed", ' + police(); g.textAlign = 'left'; g.fillText(nomLigne(i), X(p[0]) + 5, Y(p[1]) + 4); }
      l.rectitude.forEach(q => CIBLES.push({ x: X(q[0]), y: Y(q[1]), i, ecart: q[1] })); });
    axes(t('ax.x'), t('q.dev'));
  }
}
gr.addEventListener('mousemove', ev => { const m = cur(); if (!m || !m.res || S.graphe === 4) return; const r = gr.getBoundingClientRect(), mx = ev.clientX - r.left, my = ev.clientY - r.top, info = $('#info'); let b = null, bd = 40 * 40;
  CIBLES.forEach(q => { const d = (q.x - mx) ** 2 + (S.graphe === 0 ? 0 : (q.y - my) ** 2 * .3); if (d < bd) { bd = d; b = q; } });
  if (!b) { info.style.display = 'none'; return; } const G = m.res.controle, l = G.lignes[b.i];
  info.innerHTML = b.iso ? '<b>' + (b.iso.resolu ? noyau(b.iso.A, b.iso.Z) : EL[b.iso.Z] || '') + '</b> · ' + t('q.iso.info', { n: nb(b.iso.aire, 0), s: nb(b.iso.sigma, 2) })
    : b.paire ? '<b>' + nomLigne(b.i) + '–' + nomLigne(b.i + 1) + '</b> · FoM = ' + nb(G.paires[b.i].fom, 2)
    : b.ecart !== undefined ? '<b>' + nomLigne(b.i) + '</b> · ' + t('q.dev') + ' ' + nb(b.ecart, 3)
    : '<b>' + nomLigne(b.i) + '</b> · ' + t('q.centre') + ' ' + nb(l.centre, 1) + ' · σ = ' + nb(l.sigma, 2) + ' (' + nb(l.sigma_Z, 3) + ' ' + t('q.uz') + ') · ' + nb(l.coups, 0) + ' ' + t('q.coups');
  info.style.display = 'block'; info.style.left = Math.min(Math.max(b.x - 60, 4), r.width - info.offsetWidth - 4) + 'px'; info.style.top = Math.max(b.y - 44, 2) + 'px'; });
gr.addEventListener('mouseleave', () => { $('#info').style.display = 'none'; });

/* shape of a fitted peak, area 1: a Gaussian, or a Gaussian with an exponential tail (c.tau, its sign gives the side) */
function erfcx(z) {                                                /* exp(z²)·erfc(z) */
  if (z < 0) return 2 * Math.exp(z * z) - erfcx(-z);
  if (z > 3) { const i = 1 / (z * z); return (1 - .5 * i + .75 * i * i - 1.875 * i * i * i) / (z * Math.sqrt(Math.PI)); }
  const t = 1 / (1 + .3275911 * z); return ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - .284496736) * t + .254829592) * t;
}
function formePic(u, c) {
  const mu = c.mu === undefined ? c.u : c.mu, sg = c.sigma;
  if (!c.tau) return Math.exp(-.5 * ((u - mu) / sg) ** 2) / (sg * Math.sqrt(2 * Math.PI));
  const s = c.tau > 0 ? 1 : -1, ta = Math.abs(c.tau), x = s * (u - mu) / sg, a = sg / ta, z = (a - x) / Math.SQRT2;
  return z < -20 ? Math.exp(.5 * a * a - a * x) / ta : Math.exp(-.5 * x * x) * erfcx(z) / (2 * ta);
}
/* isotopes by fitted peaks: one panel per charge, the projection of its data, one peak per isotope and their sum */
function chargesAjustees(m) { const I = m.res.isotopes; if (!I) return []; const E = I.elements.filter(e => e.ajustement && e.ajustement.composantes.length), R = E.filter(e => e.resolu); return (R.length ? R : E).slice(0, 30); }
function ajustementsIso(m, W, H) {
  const I = m.res.isotopes, gris = css('--encre-2'), encre = css('--encre'), E = chargesAjustees(m);
  if (!E.length) { g.fillStyle = gris; g.font = '500 15px ' + police(); g.textAlign = 'center'; const mots = t(!I ? 'iso.attente' : 'iso.none').split(' '); let l = '', y = H / 2 - 12;
    mots.forEach(w => { if (g.measureText(l + w).width > W * .7) { g.fillText(l, W / 2, y); y += 22; l = ''; } l += w + ' '; }); g.fillText(l, W / 2, y); return; }
  const h = m.res.controle.histogramme, lg = $('#log').checked, mg = { g: 44, d: 10, h: 34, b: 30 }, cols = Math.min(5, E.length), rangs = Math.ceil(E.length / cols), lw = (W - 8) / cols, ph = (H - 16) / rangs;
  E.forEach((e, q) => { const col = q % cols, top = Math.floor(q / cols) * ph, sol = top + ph - mg.b, x0 = 4 + col * lw + mg.g, x1 = 4 + (col + 1) * lw - mg.d, A = e.ajustement, C = A.composantes;
    const ks = h.centres.map((u, k) => k).filter(k => h.centres[k] >= e.bas && h.centres[k] < e.haut); if (!ks.length) return;
    const pic = (u, c) => c.aire * h.pas * formePic(u, c), modele = u => A.fond * h.pas + C.reduce((a, c) => a + pic(u, c), 0);
    const vmax = Math.max(...ks.map(k => h.valeurs[k]), ...C.map(c => modele(c.u)), 1), plancher = lg ? Math.max(.5, vmax / 2e3) : 0, hh = ph - mg.h - mg.b;
    const X = u => x0 + (u - e.bas) / (e.haut - e.bas) * (x1 - x0), Y = v => lg ? sol - Math.log(Math.max(v, plancher) / plancher) / Math.log(vmax * 3 / plancher) * hh : sol - v / (vmax * 1.25) * hh;
    g.fillStyle = sombre() ? 'rgba(150,232,215,.30)' : 'rgba(22,56,90,.22)'; g.beginPath(); g.moveTo(X(h.centres[ks[0]] - h.pas / 2), sol);
    ks.forEach(k => { const y = Y(h.valeurs[k]); g.lineTo(Math.max(x0, X(h.centres[k] - h.pas / 2)), y); g.lineTo(Math.min(x1, X(h.centres[k] + h.pas / 2)), y); }); g.lineTo(X(h.centres[ks[ks.length - 1]] + h.pas / 2), sol); g.closePath(); g.fill();
    C.forEach(c => { g.strokeStyle = css('--violet'); g.globalAlpha = c.A === null ? .4 : .85; g.lineWidth = 1.2; g.beginPath(); let debut = true, portee = 3 * c.sigma + 3 * Math.abs(c.tau || 0);   /* one peak per isotope */
      for (let k = -50; k <= 50; k++) { const u = c.u + k / 50 * portee; if (u < e.bas || u > e.haut) continue; const y = Y(A.fond * h.pas + pic(u, c)); debut ? g.moveTo(X(u), y) : g.lineTo(X(u), y); debut = false; } g.stroke(); g.globalAlpha = 1; });
    g.strokeStyle = css('--or'); g.lineWidth = 2; g.beginPath(); for (let k = 0; k <= 240; k++) { const u = e.bas + k / 240 * (e.haut - e.bas), y = Y(modele(u)); k ? g.lineTo(X(u), y) : g.moveTo(X(u), y); } g.stroke();   /* their sum */
    const amax = Math.max(...C.filter(c => c.A !== null).map(c => c.aire)); g.textAlign = 'center';
    C.forEach(c => { if (c.A === null) return; const y = Math.max(Y(modele(c.u)) - 8, top + mg.h - 14); g.fillStyle = encre; g.font = (c.aire === amax ? '700 ' : '600 ') + '15px "Barlow Condensed", ' + police(); g.fillText(noyau(c.A, e.Z), X(c.u), y);
      CIBLES.push({ x: X(c.u), y, iso: { Z: e.Z, A: c.A, aire: c.aire, sigma: c.sigma, u: c.u, resolu: true } }); });
    g.strokeStyle = gris; g.lineWidth = 1; g.beginPath(); g.moveTo(x0, top + mg.h - 16); g.lineTo(x0, sol); g.lineTo(x1, sol); g.stroke();
    g.fillStyle = gris; g.font = '500 11px ' + police(); g.textAlign = 'right'; g.fillText(nb(vmax, 0), x0 - 4, Y(vmax) + 4); g.textAlign = 'left'; g.fillText(nb(e.bas, 0), x0, sol + 14); g.textAlign = 'right'; g.fillText(nb(e.haut, 0), x1, sol + 14);
    g.fillStyle = encre; g.font = '700 14px "Barlow Condensed", ' + police(); g.textAlign = 'left'; g.fillText((EL[e.Z] || '') + '  Z = ' + e.Z + (A.forme === 'queue' ? '  · ' + t('q.queue') : ''), x0 + 4, top + 14); });
  g.fillStyle = gris; g.font = '500 12.5px ' + police(); g.textAlign = 'center'; g.fillText(t('ax.u'), W / 2, H - 4);
}

/* N–Z chart: every named nucleus has its cell, coloured by the counts of its cluster; the most intense isotope of each element is ringed;
   an element with a single line sits on its most stable isotope (lighter cell) */
/* click a nucleus on the N–Z chart, or a peak in the per-charge fits, to correct its name */
function ouvreEdition(Z, A, u, x, y, main) { const E = $('#edite-iso'), r = $('#graphe-cadre').getBoundingClientRect(); E.hidden = false; E.dataset.z = Z; E.dataset.u = u; $('#edite-nom').textContent = noyau(A, Z);
  const ch = $('#edite-a'); ch.min = Z; ch.max = 3 * Z + 4; ch.value = A; $('#edite-oter').hidden = !main; E.style.left = Math.max(4, Math.min(x - 40, r.width - 330)) + 'px'; E.style.top = Math.max(4, y - 58) + 'px'; ch.focus(); ch.select(); }
const fermeEdition = () => { $('#edite-iso').hidden = true; };
$('#edite-ok').onclick = () => { const E = $('#edite-iso'), Z = +E.dataset.z, A = Math.round(+$('#edite-a').value); fermeEdition(); if (A >= Z && A <= 3 * Z + 4) nommeMasse(Z, A, +E.dataset.u); };
$('#edite-oter').onclick = () => { const E = $('#edite-iso'); fermeEdition(); oteMasse(+E.dataset.z, +E.dataset.u); }; $('#edite-ferme').onclick = fermeEdition;
$('#edite-a').addEventListener('keydown', ev => { if (ev.key === 'Enter') $('#edite-ok').click(); if (ev.key === 'Escape') fermeEdition(); });
gr.addEventListener('click', ev => { const m = cur(); if (!m || !m.res || !m.res.isotopes || S.occupe) return; const r = gr.getBoundingClientRect(), mx = ev.clientX - r.left, my = ev.clientY - r.top;
  if (S.graphe === 4) { const q = CASES_NZ.find(q => mx >= q.x && mx <= q.x + q.c && my >= q.y && my <= q.y + q.c); if (!q) return fermeEdition(); ouvreEdition(q.l.Z, q.l.A, q.l.up ?? q.l.u, q.x + q.c / 2, q.y, q.l.main); }
  else if (S.graphe === 5) { let b = null, bd = 30 * 30; CIBLES.forEach(q => { if (!q.iso) return; const d = (q.x - mx) ** 2 + (q.y - my) ** 2; if (d < bd) { bd = d; b = q; } }); if (!b) return fermeEdition(); const l = ligneIso(m, b.iso.u, b.iso.Z); ouvreEdition(b.iso.Z, b.iso.A, b.iso.u, b.x, b.y, l && l.main); } });

/* the long table: every charge and every nucleus, with the nuclei still expected and not seen */
function tableNoyaux(r) {
  const I = r.isotopes, T = $('#noyaux'), ok = !!(I && I.procede === 'auteur' && I.lignes.length); T.hidden = !ok; $('#tab-titre').hidden = !ok; $('#tab-aide').hidden = !ok; if (!ok) return;
  const att = I.peuplement && I.peuplement.attendus || [], h = [];
  I.elements.slice().sort((a, b) => a.Z - b.Z).forEach(e => { const Ls = I.lignes.filter(l => l.Z === e.Z && !l.double).sort((a, b) => a.A - b.A), cps = l => l.amas ? l.amas : l.coups, tot = Ls.reduce((a, l) => a + cps(l), 0) || 1;
    const rangs = Ls.map(l => ({ A: l.A, l })).concat(att.filter(q => q[0] === e.Z && !Ls.some(l => l.A === q[1])).map(q => ({ A: q[1], l: null }))).sort((a, b) => a.A - b.A);
    rangs.forEach((q, k) => { const l = q.l, av = (cur().avance || new Set()).has(e.Z), z = k ? '<td></td><td></td>' : '<td class="n z">' + e.Z + '</td><td class="nu">' + (EL[e.Z] || '') + ' <button class="cherche' + (av ? ' choisi' : '') + '" data-z="' + e.Z + '" title="' + t('t.cherche.t') + '">' + t(av ? 't.cherche.on' : 't.cherche') + '</button></td>';
      if (!l) { h.push('<tr class="attendu' + (k ? '' : ' tete') + '">' + z + '<td>' + noyau(q.A, e.Z) + '</td><td class="n">' + (q.A - e.Z) + '</td><td class="n">–</td><td class="n"></td><td class="n">–</td><td>' + t('t.att') + '</td></tr>'); return; }
      const p = cps(l) / tot, how = l.main ? t('t.main') : l.avance ? t('t.avance') : l.balise ? t('t.eti') : l.peuplement ? t('t.peup') : l.suppose || Ls.length === 1 ? t('t.seul') : l.ancre ? t('t.anc') : t('t.place');
      h.push('<tr' + (k ? '' : ' class="tete"') + '>' + z + '<td class="nu">' + noyau(l.A, e.Z) + ' <button class="edite" data-z="' + e.Z + '" data-a="' + l.A + '" data-u="' + (l.up ?? l.u) + '" title="' + t('t.edite') + '">✎</button>' + (l.main ? '<button class="oter" data-z="' + e.Z + '" data-u="' + (l.up ?? l.u) + '" title="' + t('t.oter') + '">✕</button>' : '') + '</td><td class="n">' + (l.A - e.Z) + '</td><td class="n">' + nb(cps(l), 0) + '</td><td class="pa"><span style="display:inline-block;width:4.2ch;text-align:right">' + nb(100 * p, 0) + ' %</span><span class="partbar" style="width:' + Math.max(2, Math.round(120 * p)) + 'px"></span></td><td class="n">' + nb(l.u, 0) + '</td><td>' + how + '</td></tr>'); }); });
  T.querySelector('tbody').innerHTML = h.join('');
  T.querySelectorAll('button.edite').forEach(b => b.onclick = () => { const Z = +b.dataset.z, u = +b.dataset.u, td = b.parentElement;        /* edit the mass of this isotope in place */
    td.innerHTML = '<span class="edite-champ">A <input type="number" min="' + Z + '" max="' + (3 * Z + 4) + '" step="1" value="' + b.dataset.a + '"> ' + (EL[Z] || '') + ' <button class="fort">OK</button></span>'; const ch = td.querySelector('input'); ch.focus(); ch.select();
    const ok = () => { const A = Math.round(+ch.value); if (A >= Z && A <= 3 * Z + 4) nommeMasse(Z, A, u); else tableNoyaux(cur().res); };
    td.querySelector('button').onclick = ok; ch.onkeydown = ev => { if (ev.key === 'Enter') ok(); if (ev.key === 'Escape') tableNoyaux(cur().res); }; });
  T.querySelectorAll('button.oter').forEach(b => b.onclick = () => oteMasse(+b.dataset.z, +b.dataset.u));
  T.querySelectorAll('button.cherche').forEach(b => b.onclick = () => { const m = cur(), Z = +b.dataset.z; m.avance = m.avance || new Set(); m.avance.has(Z) ? m.avance.delete(Z) : m.avance.add(Z); lit(S.i); });      /* advanced search asked for one charge */
}

function carteNZ(m, W, H) {
  CASES_NZ = [];
  const I = m.res.isotopes, gris = css('--encre-2'), encre = css('--encre'), R = I ? I.lignes : [];
  if (!R.length) { g.fillStyle = gris; g.font = '500 15px ' + police(); g.textAlign = 'center'; const mots = t(!I ? 'iso.attente' : I.echec ? 'p.ordre' : 'iso.none').split(' '); let l = '', y = H / 2 - 12;
    mots.forEach(w => { if (g.measureText(l + w).width > W * .7) { g.fillText(l, W / 2, y); y += 22; l = ''; } l += w + ' '; }); g.fillText(l, W / 2, y); return; }
  const auteur = I.procede === 'auteur', zres = Math.max(...R.map(l => l.Z)), seuls = auteur ? [] : I.elements.filter(e => !e.resolu && e.Z <= zres + 2).map(e => ({ Z: e.Z, N: e.A_stable - e.Z, coups: e.coups }));
  const vrais = new Set(((m.verite && m.verite.isotopes) || []).map(String)), aVerite = vrais.size > 0, resolus = new Set(I.elements.filter(e => e.resolu).map(e => e.Z));
  const Zs = R.map(l => l.Z).concat(seuls.map(l => l.Z)), Ns = R.map(l => l.N).concat(seuls.map(l => l.N)); vrais.forEach(v => { const [A, Z] = v.split('-').map(Number); if (resolus.has(Z)) { Zs.push(Z); Ns.push(A - Z); } });
  const n0 = Math.max(0, Math.min(...Ns)), n1 = Math.max(...Ns), z0 = Math.max(1, Math.min(...Zs)), z1 = Math.max(...Zs), mg = { g: 70, d: 20, h: 22, b: 44 + 112 };      /* the legend sits under the chart, never on it */
  const cote = Math.min((W - mg.g - mg.d) / (n1 - n0 + 1), (H - mg.h - mg.b) / (z1 - z0 + 1), 56), X = N => mg.g + (N - n0) * cote, Y = Z => H - mg.b - (Z - z0 + 1) * cote;
  const cps = l => l.amas ? l.amas : l.coups, cmax = Math.max(...R.map(cps), 1), nommes = new Set(R.map(l => l.A + '-' + l.Z)), boite = (x, y) => { g.beginPath(); g.roundRect(x + 1.5, y + 1.5, cote - 3, cote - 3, Math.min(4, cote / 5)); };
  const noms = cote >= 17, nombres = cote >= 26;
  if (aVerite) vrais.forEach(v => { const [A, Z] = v.split('-').map(Number); if (!resolus.has(Z) || nommes.has(v)) return; g.strokeStyle = gris; g.setLineDash([3, 3]); g.lineWidth = 1; g.strokeRect(X(A - Z) + 2, Y(Z) + 2, cote - 4, cote - 4); g.setLineDash([]);
    if (noms) { g.fillStyle = gris; g.font = '500 ' + Math.max(9, cote * .26) + 'px ' + police(); g.textAlign = 'center'; g.fillText(noyau(A, Z), X(A - Z) + cote / 2, Y(Z) + cote / 2 + 4); } });
  let faux = false, supposes = false, retrouves = false; const attendus = (I.peuplement && I.peuplement.attendus || []).filter(q => q[0] >= z0 && q[0] <= z1 && q[1] - q[0] >= n0 && q[1] - q[0] <= n1 && !nommes.has(q[1] + '-' + q[0]));
  attendus.forEach(([Z, A]) => { g.strokeStyle = css('--orange'); g.setLineDash([2, 3]); g.lineWidth = 1.2; boite(X(A - Z), Y(Z)); g.stroke(); g.setLineDash([]); if (noms) { g.fillStyle = css('--orange'); g.globalAlpha = .75; g.font = '500 ' + Math.max(9, cote * .24) + 'px ' + police(); g.textAlign = 'center'; g.fillText(noyau(A, Z), X(A - Z) + cote / 2, Y(Z) + cote / 2 + 3); g.globalAlpha = 1; } });
  seuls.forEach(l => { const x = X(l.N), y = Y(l.Z); g.textAlign = 'center'; boite(x, y); g.strokeStyle = gris; g.lineWidth = 1.5; g.stroke(); if (noms) { g.fillStyle = encre; g.font = '700 ' + Math.max(10, cote * .3) + 'px ' + police(); g.fillText(EL[l.Z] || '', x + cote / 2, y + cote / 2); } });
  R.forEach(l => { const f = Math.log1p(cps(l)) / Math.log1p(cmax), x = X(l.N), y = Y(l.Z), absent = aVerite && !l.suppose && resolus.has(l.Z) && !vrais.has(l.A + '-' + l.Z); g.textAlign = 'center';
    const al = (.18 + .72 * f) * (l.suppose ? .55 : 1); g.fillStyle = sombre() ? `rgba(69,203,191,${al})` : `rgba(31,78,121,${al})`; boite(x, y); g.fill();
    if (absent) { faux = true; g.strokeStyle = css('--rouge'); g.lineWidth = 2.5; g.stroke(); }
    else if (l.suppose) { supposes = true; g.strokeStyle = gris; g.lineWidth = 1; g.setLineDash([3, 2]); g.stroke(); g.setLineDash([]); }
    else if (l.ancre) { g.strokeStyle = encre; g.lineWidth = Math.min(2.5, cote / 8); g.stroke(); }
    CASES_NZ.push({ x, y, c: cote, l });
    if (l.peuplement) { retrouves = true; g.fillStyle = css('--orange'); g.beginPath(); g.arc(x + cote - 6, y + 6, Math.max(2, cote / 14), 0, 7); g.fill(); }
    if (noms) { g.fillStyle = sombre() ? (al > .5 ? '#08161b' : encre) : (al > .5 ? '#fff' : encre); g.font = '700 ' + Math.max(9, cote * .3) + 'px ' + police(); g.fillText(noyau(l.A, l.Z), x + cote / 2, y + cote / 2 + (nombres ? 0 : 3));
      if (nombres) { g.font = '500 ' + Math.max(9, cote * .2) + 'px ' + police(); g.fillText(nb(cps(l), 0), x + cote / 2, y + cote / 2 + cote * .28); } } });
  g.fillStyle = gris; g.font = '500 12px ' + police(); g.textAlign = 'left'; g.fillText(t('iso.leg.amas'), mg.g, 12); g.textAlign = 'center';
  const pasN = cote >= 16 ? 1 : cote >= 8 ? 2 : 5; for (let N = n0; N <= n1; N++) if (N % pasN === 0) g.fillText(N, X(N) + cote / 2, H - mg.b + 16);
  for (let Z = z0; Z <= z1; Z++) { if (cote < 13 && Z % 2) continue; g.textAlign = 'right'; g.fillText(Z + ' ' + (EL[Z] || ''), mg.g - 8, Y(Z) + cote / 2 + 4); }
  g.textAlign = 'center'; g.fillText(t('iso.n'), X(n0) + (n1 - n0 + 1) * cote / 2, H - mg.b + 36); g.save(); g.translate(14, Y(z1) + (z1 - z0 + 1) * cote / 2); g.rotate(-Math.PI / 2); g.fillText(t('iso.z'), 0, 0); g.restore();
  /* legend: only the marks that are on the chart, on the right when there is room, else at the top right */
  const cles = [[encre, 2.5, [], t('iso.leg.anc')]]; if (supposes) cles.push([gris, 1, [3, 2], t('iso.leg.suppose')]); if (retrouves) cles.push([css('--orange'), 3, [], t('iso.leg.retrouve')]); if (attendus.length) cles.push([css('--orange'), 1.2, [2, 3], t('iso.leg.attendu')]); if (seuls.length) cles.push([gris, 1.5, [], t('iso.leg.nonres')]);
  if (aVerite) { if (faux) cles.push([css('--rouge'), 2.5, [], t('iso.absent')]); cles.push([gris, 1, [3, 3], t('iso.manque')]); }
  g.textAlign = 'left'; g.font = '500 12px ' + police(); const lmax = Math.max(...cles.map(k => g.measureText(k[3]).width)), col = Math.max(1, Math.min(3, Math.floor((W - mg.g - 10) / (lmax + 44)))), yl = H - mg.b + 58;
  cles.forEach((k, i) => { const x = mg.g + (i % col) * (lmax + 44), y = yl + Math.floor(i / col) * 22; g.strokeStyle = k[0]; g.lineWidth = k[1]; g.setLineDash(k[2]); g.strokeRect(x, y, 13, 13); g.setLineDash([]); g.fillStyle = gris; g.fillText(k[3], x + 20, y + 11); });
}

/* ---------- start ---------- */
majType(); I18N.demarre($('#langue'));
I18N.quand(() => { $('#ou').textContent = t(S.local ? 'ou.local' : 'ou.nav') + (versionLisible() ? ' · version ' + versionLisible() : ''); if (S.attente) attente(S.attente); S.cartes.forEach(m => { if (m.source) m.titre = titreEssai(S.essais.find(e => e.nom === m.source) || { nom: m.source }); }); majEssais(); majTout(); });
majTout();
const attendre = cle => document.body.dataset[cle] ? Promise.resolve() : new Promise(r => setTimeout(() => attendre(cle).then(r), 300));
detecte().then(async () => {
  try { S.essais = await fetch(base() + 'index.json?v=' + VERSION, { cache: 'no-store' }).then(r => r.json()); } catch (e) { S.essais = []; } majEssais();      /* never an old list of maps */
  S.temp = []; S.avis = {}; if (S.local) { try { const r = await fetch('/temporaires/index.json', { cache: 'no-store' }); if (r.ok) S.temp = await r.json(); const a = await fetch('/temporaires/avis.json', { cache: 'no-store' }); if (a.ok) S.avis = await a.json(); } catch (e) {} } majTemp();
  if (!Q.has('auto')) return;                                       /* automatic runs, for tests and captures */
  if (Q.get('auto') === 'tout') { $('#tests').click(); await attendre('lot'); if (Q.get('carte')) choisit(+Q.get('carte')); }
  else { const k = await chargeEssai(Q.get('auto') || 'cshine_sisi'); choisit(k); await lit(k); }
  for (const Z of (Q.get('eti') || '').split(',').filter(Boolean).map(Number)) { const m = cur(), e = m.publiees.find(q => q.Z === Z); if (e) { delete document.body.dataset.pret; pose({ x: e.x, y: e.y, Z }); await attendre('pret'); } }
  if (Q.get('vue') === '1') vue(1); if (Q.get('vue') === '2') vue(0, true); if (Q.get('g')) document.querySelector('.onglets button[data-g="' + Q.get('g') + '"]').click(); document.title = 'PRET ' + document.title;
  if (Q.has('rapport')) fetch('/api/rapport', { method: 'POST', body: JSON.stringify({ duree_s: Math.round((performance.now() - T0) / 1000), cartes: S.cartes.map(m => ({ nom: m.nom, etat: m.etat, bilan: bilan(m), noms: m.res && m.res.comptage.lignes.map(l => [l.Z, l.sur]) })) }) });
});
