/* Runs the frozen engine in the browser with Pyodide. Nothing is sent anywhere: the map stays in this tab. */
importScripts('https://cdn.jsdelivr.net/pyodide/v0.28.3/full/pyodide.js');
let py = null, pret = null;
const dit = code => postMessage({ type: 'etat', code });
async function demarre() {
  dit('py');
  py = await loadPyodide();
  dit('pk');
  await py.loadPackage(['numpy', 'scipy', 'matplotlib', 'pillow']);
  dit('eng');
  const z = await (await fetch('moteur.zip')).arrayBuffer();
  py.unpackArchive(z, 'zip', { extractDir: '/depot' });
  py.runPython(`
import os, sys
os.environ['MPLBACKEND'] = 'Agg'
sys.path.insert(0, '/depot')
from dee_id import moteur as M
M.racine('/travail')
`);
}
onmessage = async e => {
  const q = e.data;
  try {
    pret = pret || demarre(); await pret;
    py.globals.set('q_json', JSON.stringify(q));
    if (q.diagnostic) {                                    /* expert mode: what the chain wrote for this map, read again */
      const json = py.runPython(`
import json
from dee_id import diagnostic as G
G.calcule_json('/travail', json.loads(q_json)['cle'])
`);
      return postMessage({ id: q.id, json });
    }
    dit(q.suite ? 'count' : 'readn');
    const json = py.runPython(`
import json
q = json.loads(q_json)
M.identifie_json(q['csv'], q['annonce'], q.get('etiquettes') or [], travail='/travail', nom=q['cle'], pas=q.get('pas'), sous_processus=False, avance=q.get('avance') or [], masses=q.get('masses') or [])
`);
    postMessage({ id: q.id, json });
  } catch (err) { postMessage({ id: q.id, erreur: String(err).slice(-600) }); }
};
