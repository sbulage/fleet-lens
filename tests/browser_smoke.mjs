// Zero-dependency browser smoke test: drives headless Chrome over the DevTools protocol (Node 22+).
// Usage: node tests/browser_smoke.mjs [http://127.0.0.1:8765] [issue-ref]
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const base = process.argv[2] || 'http://127.0.0.1:8765';
const ref = process.argv[3] || process.env.FLEETLENS_TEST_ISSUE;
if (!ref) { console.error('Set FLEETLENS_TEST_ISSUE=<number of an enhancement-labelled Fleet issue> (or run: node tests/<file>.mjs <base-url> <number>).'); process.exit(2); }
const dir = mkdtempSync(join(tmpdir(), 'fl-chrome-'));
const chrome = spawn('google-chrome', ['--headless=new', '--no-sandbox', '--disable-gpu', '--remote-debugging-port=9333',
  '--user-data-dir=' + dir, '--window-size=1400,900', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let results = [];
const check = (name, ok, extra = '') => { results.push(ok); console.log((ok ? 'PASS ' : 'FAIL ') + name + (extra ? '  ' + extra : '')); };

let tabs;
for (let i = 0; i < 50 && !tabs; i++) { try { tabs = await (await fetch('http://127.0.0.1:9333/json')).json(); } catch { await sleep(200); } }
const ws = new WebSocket(tabs.find((t) => t.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let id = 0; const pending = new Map();
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const js = async (expr) => { const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); return r.result?.result?.value; };

await send('Page.enable');
await send('Browser.grantPermissions', { permissions: ['clipboardReadWrite', 'clipboardSanitizedWrite'], origin: base });
await send('Page.navigate', { url: base + '/issue?ref=' + encodeURIComponent(ref) });
await sleep(2500);

const names = await js(`[...document.querySelectorAll('[role=tab]')].map(t=>t.dataset.tab).join(',')`);
check('four YAML tabs', names === 'GitRepo,HelmOp,Bundle,fleet.yaml', names);
const first = await js(`document.querySelector('[role=tab][aria-selected=true]').dataset.tab`);
console.log('     opens on: ' + first);

for (const t of ['GitRepo', 'HelmOp', 'Bundle', 'fleet.yaml']) {
  await js(`document.querySelector('[role=tab][data-tab="${t}"]').click()`);
  const st = await js(`JSON.stringify({sel:[...document.querySelectorAll('[role=tab]')].filter(x=>x.getAttribute('aria-selected')==='true').map(x=>x.dataset.tab),
    vis:[...document.querySelectorAll('[data-panel]')].filter(p=>!p.hidden).map(p=>p.dataset.panel)})`);
  const o = JSON.parse(st);
  check('click tab ' + t, o.sel.length === 1 && o.sel[0] === t && o.vis.length === 1 && o.vis[0] === t, st);
}
await js(`document.querySelector('[role=tab][data-tab="GitRepo"]').focus()`);
await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowRight', code: 'ArrowRight', windowsVirtualKeyCode: 39 });
check('ArrowRight moves to HelmOp', (await js(`document.querySelector('[role=tab][aria-selected=true]').dataset.tab`)) === 'HelmOp');

await js(`document.querySelector('[role=tab][data-tab="fleet.yaml"]').click()`);
await js(`document.querySelector('[data-panel="fleet.yaml"] [data-copy]').click()`);
await sleep(300);
const label = await js(`document.querySelector('[data-panel="fleet.yaml"] [data-copy]').textContent`);
const clip = await js(`navigator.clipboard.readText().then(t=>t.length)`);
check('Copy YAML button', label === 'Copied' && clip > 100, label + ', clipboard chars=' + clip);

const themes = await js(`[...document.querySelectorAll('#theme-select option')].map(o=>o.value).join(',')`);
check('theme picker lists the themes', themes === 'auto,light,dark,midnight,nord,solarized,contrast', themes);
const seen = {};
for (const t of ['light', 'dark', 'midnight', 'nord', 'solarized', 'contrast']) {
  await js(`(function(){var s=document.getElementById('theme-select');s.value='${t}';s.dispatchEvent(new Event('change',{bubbles:true}));})()`);
  seen[t] = await js(`JSON.stringify([document.documentElement.getAttribute('data-theme'),getComputedStyle(document.body).backgroundColor,
    getComputedStyle(document.querySelector('#out-text, pre.yaml')).backgroundColor,localStorage.getItem('theme')])`);
}
const bgs = new Set(Object.values(seen).map((v) => JSON.parse(v)[1]));
check('every theme applies its own colours', Object.entries(seen).every(([t, v]) => JSON.parse(v)[0] === t && JSON.parse(v)[3] === t) && bgs.size >= 5,
  [...bgs].join(' '));
await send('Page.reload'); await sleep(1500);
check('chosen theme survives a reload', (await js(`document.documentElement.getAttribute('data-theme')`)) === 'contrast'
  && (await js(`document.getElementById('theme-select').value`)) === 'contrast');
await js(`(function(){var s=document.getElementById('theme-select');s.value='auto';s.dispatchEvent(new Event('change',{bubbles:true}));})()`);
check('auto removes the override', (await js(`document.documentElement.getAttribute('data-theme')`)) === null);

const w0 = await js(`document.getElementById('sidebar').getBoundingClientRect().width`);
await js(`document.getElementById('sb-toggle').click()`);
const w1 = await js(`document.getElementById('sidebar').getBoundingClientRect().width`);
const stored = await js(`localStorage.getItem('sidebar')`);
check('sidebar collapses', w1 < w0 && stored === 'collapsed', `${Math.round(w0)}px -> ${Math.round(w1)}px`);
await send('Page.reload'); await sleep(1200);
const w2 = await js(`document.getElementById('sidebar').getBoundingClientRect().width`);
check('sidebar state survives reload', w2 < 100, Math.round(w2) + 'px');
await js(`document.getElementById('sb-toggle').click()`);
check('sidebar expands again', (await js(`document.getElementById('sidebar').getBoundingClientRect().width`)) > 200);
const recent = await js(`document.querySelectorAll('ul.recent li').length`);
check('recent list has the issue', recent >= 1, 'items=' + recent);
check('docs status shown', /^Docs /.test(await js(`document.getElementById('docs-status').textContent`)));

ws.close(); chrome.kill();
process.exit(results.every(Boolean) ? 0 : 1);
