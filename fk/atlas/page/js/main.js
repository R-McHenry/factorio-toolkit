import { openBundle } from './data.js';
import { App } from './app.js';
import { state, decode, remember, hold, emit } from './state.js';
import { buildUI } from './ui.js';
import { Server } from './server.js';
import { h } from './util.js';

const root = document.getElementById('app');
const named = new URLSearchParams(location.search).get('bundle'), address = named || 'bundle/';

async function start() {
  const server = named ? null : new Server(); if (server) await server.listen();     // before the first file is read, so that none changes unheard
  const bundle = await openBundle(address);
  const from = decode(location.hash), known = bundle.manifest.surfaces.map(s => s.name);
  const name = known.includes(from.surface) ? from.surface : known[0];
  Object.assign(state, from, { surface: name, view: from.view || state.view });
  const mapBox = h('div.map');
  const app = window.atlas = new App(bundle, mapBox, server); app.state = state;
  const ui = buildUI(app, root, mapBox);
  await app.open(name);
  app.view.resize();
  ui.ready();
  if (from.view) app.view.look(); else app.view.fit(app.s.bounds, { now: true });
  remember();
  addEventListener('hashchange', () => land(app));
}

/** Go where the address says: a pasted one, or one the back button brought. */
let landing = 0;
async function land(app) {
  const my = ++landing, { view, sel, ...rest } = decode(location.hash), known = app.bundle.manifest.surfaces.map(s => s.name), name = known.includes(rest.surface) ? rest.surface : known[0];
  hold(true);
  try {
    Object.assign(state, rest, { surface: app.s.name, sel: null, hover: null, peek: null });
    if (name !== app.s.name) await app.open(name); else app.opening = null;
    if (my !== landing) return;
    state.sel = sel;
    for (const k of ['mode', 'layers', 'area', 'since', 't', 'only', 'sel', 'tab', 'pane', 'charts']) emit(k, state[k]);
    if (view) { app.view.go(view, true); app.view.look(); } else app.view.fit(app.s.bounds, { now: true });
  } finally { if (my === landing) hold(false); }
}
start().catch(e => {
  console.error(e);
  root.replaceChildren(h('div.fail', h('h1', 'No factory opened'), h('p', `The page looked for a bundle at ${new URL(address, location.href).href} and got: ${e.message}`), h('p', 'Name one in the address, as in ', h('code', '?bundle=/bundles/spine/'), '.')));
});
