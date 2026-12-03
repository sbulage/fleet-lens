// Builder smoke test over the DevTools protocol. Usage: node tests/browser_builder.mjs [base-url]
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const base = process.argv[2] || 'http://127.0.0.1:8765';
const ref = process.argv[3] || process.env.FLEETLENS_TEST_ISSUE;
if (!ref) { console.error('Set FLEETLENS_TEST_ISSUE=<number of an enhancement-labelled Fleet issue> (or run: node tests/<file>.mjs <base-url> <number>).'); process.exit(2); }
const chrome = spawn('google-chrome', ['--headless=new', '--no-sandbox', '--disable-gpu', '--remote-debugging-port=9334',
  '--user-data-dir=' + mkdtempSync(join(tmpdir(), 'fl-chrome-')), '--window-size=1400,1000', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (n, ok, x = '') => { results.push(ok); console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); };
let tabs;
for (let i = 0; i < 50 && !tabs; i++) { try { tabs = await (await fetch('http://127.0.0.1:9334/json')).json(); } catch { await sleep(200); } }
const ws = new WebSocket(tabs.find((t) => t.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let id = 0; const pend = new Map();
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const js = async (e) => (await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })).result?.result?.value;
const go = async (path) => { await send('Page.navigate', { url: base + path }); await sleep(2200); };
const errors = [];
let dialogs = 0;
await send('Runtime.enable'); await send('Page.enable'); await send('Emulation.setFocusEmulationEnabled', { enabled: true });
ws.addEventListener('message', (m) => { const d = JSON.parse(m.data);
  if (d.method === 'Page.javascriptDialogOpening') { dialogs++; send('Page.handleJavaScriptDialog', { accept: true }); } if (d.method === 'Runtime.exceptionThrown') errors.push(JSON.stringify(d.params.exceptionDetails.exception?.description)); });
await send('Browser.grantPermissions', { permissions: ['clipboardReadWrite', 'clipboardSanitizedWrite'], origin: base });

await go('/builder?kind=gitrepo');
const off = () => js(`['out-copy','out-dl','out-file'].every(function(i){return document.getElementById(i).disabled;})`);
const on = () => js(`['out-copy','out-dl','out-file'].every(function(i){return !document.getElementById(i).disabled;})`);
check('before Generate: Copy, Download and file name are disabled', (await off()) && (await js(`getComputedStyle(document.getElementById('out')).display`)) !== 'none');
check('before Generate: the panel says nothing is generated', /Generate a file to check/.test(await js(`document.getElementById('vstate').textContent`))
  && (await js(`getComputedStyle(document.getElementById('out-text'),':before').content`)).includes('Nothing generated yet'));
const items = () => js(`[...document.querySelectorAll('#canvas .item')].map(i=>i.dataset.path).join(',')`);
check('gitrepo starts with name, namespace, repo', (await items()) === 'metadata.name,metadata.namespace,spec.repo', await items());

// drop a palette field (list block) onto the canvas the way a user drag would
await js(`(function(){var dt=new DataTransfer();dt.setData('text/plain','spec.paths');
 document.getElementById('dropzone').dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}));})()`);
check('drop adds spec.paths', (await items()).includes('spec.paths'), await items());
check('dropped field leaves the palette', (await js(`!document.querySelector('#palette [data-path="spec.paths"]')`)));
// the + button path (keyboard users)
await js(`document.querySelector('#palette [data-path="spec.targetNamespace"] button').click()`);
check('+ button adds spec.targetNamespace', (await items()).includes('spec.targetNamespace'));

const setv = (p, v) => js(`(function(){var e=document.querySelector('#canvas .item[data-path="${p}"] input,#canvas .item[data-path="${p}"] textarea');
 e.value=${JSON.stringify(v)};e.dispatchEvent(new Event('input',{bubbles:true}));})()`);
await setv('metadata.name', 'demo');
await setv('spec.repo', 'https://github.com/rancher/fleet-examples');
await setv('spec.targetNamespace', 'app1');
await js(`document.getElementById('generate').click()`);
const out = await js(`document.getElementById('out-text').dataset.raw`);
console.log(out.split('\n').map((l) => '     | ' + l).join('\n'));
const want = ['apiVersion: fleet.cattle.io/v1alpha1', 'kind: GitRepo', 'metadata:', '  name: demo', '  namespace: fleet-local', 'spec:',
  '  repo: https://github.com/rancher/fleet-examples', '  targetNamespace: app1', '  paths:', '  - simple'];
check('after Generate: buttons are enabled', await on());
check('generated GitRepo has the right shape', want.every((l, i) => out.split('\n')[i] === l), 'lines=' + out.split('\n').length);
await sleep(800);
const vtxt = await js(`document.getElementById('vstate').textContent`);
const tip = await js(`document.getElementById('vstate').title`);
check('CRD result sits beside the file name', await js(`(function(){var a=document.getElementById('out-file').getBoundingClientRect(),b=document.getElementById('vstate').getBoundingClientRect();return b.left>=a.right-1&&Math.abs((b.top+b.height/2)-(a.top+a.height/2))<14;})()`));
check('valid GitRepo passes the CRD check', vtxt.includes('Valid against the Fleet CRD') && vtxt.includes('\u2713'), vtxt.slice(0, 60));
check('CRD details are in the check mark hover, not on the page', /CRD rancher\/fleet@\w+/.test(tip) && /checked: all fields of GitRepo/.test(tip) && !/rancher\/fleet@/.test(vtxt), tip.slice(0, 120));
const hl = await js(`JSON.stringify({keys:document.querySelectorAll('#out-text .t-key').length,nums:document.querySelectorAll('#out-text span.l').length,
  first:document.querySelector('#out-text span.l').dataset.n,raw:document.getElementById('out-text').dataset.raw.split('\\n').length-1})`);
const h = JSON.parse(hl);
check('generated YAML is syntax-highlighted with line numbers', h.keys >= 8 && h.first === '1' && h.nums === h.raw, hl);
check('no warnings for a complete GitRepo', (await js(`document.querySelectorAll('#warns li').length`)) === 0);

// wrong type + typo'd value: the CRD check must flag it
await js(`document.querySelector('#palette [data-path="spec.pollingInterval"] button').click()`);
await setv('spec.pollingInterval', '15');
await js(`document.getElementById('generate').click()`); await sleep(800);
const bad = await js(`document.getElementById('vstate').textContent+' '+document.getElementById('validation').textContent`);
check('wrong type is flagged against the CRD', bad.includes('Does not match the Fleet CRD') && bad.includes('\u2717') && /spec\.pollingInterval.*must be string, got integer/.test(bad), bad.slice(0, 140));
await setv('spec.pollingInterval', '15s');
await js(`document.getElementById('generate').click()`); await sleep(800);
check('fixed value passes again', (await js(`document.getElementById('vstate').textContent`)).includes('Valid against'));
// targets: bracketed meaning from the docs instead of an empty box
await js(`document.querySelector('#palette [data-path="spec.targets"] button').click()`);
const hint = await js(`document.querySelector('#canvas .item[data-path="spec.targets"] .hintb').textContent`);
check('targets shows a bracketed meaning', /^\(Target clusters to deploy to/.test(hint), hint);
await js(`document.querySelector('#canvas .item[data-path="spec.targets"] button').click()`);
const setc = (v) => js(`(function(){var s=document.getElementById('opt-comments');s.value='${v}';})()`);
check('file name is editable for GitRepo, defaults to gitrepo.yaml', (await js(`document.getElementById('out-file').value`)) === 'gitrepo.yaml' && (await js(`!document.getElementById('out-file').readOnly`)));
await setc('compact'); await js(`document.getElementById('generate').click()`);
const cmp = await js(`document.getElementById('out-text').dataset.raw`);
check('compact comments: one short line per field, no source line', /# /.test(cmp) && !/# source:/.test(cmp), String(cmp.split('\n').filter((l) => l.includes('#')).length) + ' comment lines');
await setc('none'); await js(`document.getElementById('generate').click()`);
check('comments none: YAML only', !/#/.test(await js(`document.getElementById('out-text').dataset.raw`)));
await setc('full'); await js(`document.getElementById('generate').click()`);
check('full comments: docs text + source cite', /# source: ref-gitrepo\.md:\d+/.test(await js(`document.getElementById('out-text').dataset.raw`)));
await js(`document.getElementById('out-copy').click()`); await sleep(300);
check('copy puts YAML on the clipboard', (await js(`navigator.clipboard.readText().then(t=>t.includes('kind: GitRepo'))`)) === true);

await setv('metadata.name', 'Bad_Name'); await js(`document.getElementById('generate').click()`);
check('invalid name warns', (await js(`document.getElementById('warns').textContent`)).includes('lowercase DNS name'));

await js(`document.getElementById('clear').click()`);
check('Clear empties the output and disables the buttons', (await off()) && (await js(`document.getElementById('out-text').textContent`)) === '');
await js(`document.getElementById('generate').click()`);
check('empty canvas: nothing generated, buttons disabled again', (await off()) && (await js(`document.getElementById('out-text').dataset.raw`)) === '');
check('empty canvas warns about required fields', (await js(`document.querySelectorAll('#warns li').length`)) === 2);

await go('/builder?kind=fleetyaml&from=' + ref);
await js(`document.getElementById('generate').click()`);
check('fleet.yaml keeps its name (read-only)', (await js(`document.getElementById('out-file').value`)) === 'fleet.yaml' && (await js(`document.getElementById('out-file').readOnly`)));
const fy = await items();
check('fleet.yaml is prefilled from the test issue', fy.split(',').filter(Boolean).length >= 1, fy);
await js(`document.getElementById('generate').click()`);
console.log((await js(`document.getElementById('out-text').dataset.raw`)).split('\n').map((l) => '     | ' + l).join('\n'));

// header: refresh hover, red restart + confirm + real restart
await go('/');
const rt = await js(`document.getElementById('refresh-btn').title`);
check('refresh button hover shows last refresh', /Last refresh|never refreshed/.test(rt) && /CRD/.test(rt), rt.slice(0, 160));
const red = await js(`getComputedStyle(document.getElementById('restart-btn')).backgroundColor`);
check('restart button is red', red === 'rgb(217, 45, 32)', red);
const tok1 = await js(`document.querySelector('meta[name=csrf]').content`);
await js(`document.getElementById('restart-btn').click()`);
await sleep(6000);
const tok2 = await js(`document.querySelector('meta[name=csrf]').content`);
check('restart confirmed and server came back (new process)', dialogs === 1 && tok1 && tok2 && tok1 !== tok2, `dialogs=${dialogs} href=${await js('location.href')} text=${(await js('document.body.innerText')||'').slice(0,60)} t1=${(tok1||'').slice(0,6)} t2=${(tok2||'').slice(0,6)}`);
// dropping or adding a field must not collapse the group you are working in, nor jump the list
await go('/builder?kind=fleetyaml');
await js(`document.querySelector('#palette details[data-group="helm"]').open=true`); await sleep(150);
const before = await js(`(function(){var p=document.getElementById('palette');p.scrollTop=40;return JSON.stringify({open:[...document.querySelectorAll('#palette details')].filter(d=>d.open).map(d=>d.dataset.group),top:p.scrollTop,n:document.querySelectorAll('#palette details[data-group="helm"] .chipf').length});})()`);
await sleep(100);
await js(`document.querySelector('#palette details[data-group="helm"] .chipf button').click()`); await sleep(200);   // the + path
await js(`(function(){var chips=document.querySelectorAll('#palette details[data-group="helm"] .chipf');var dt=new DataTransfer();dt.setData('text/plain',chips[0].dataset.path);
  document.getElementById('dropzone').dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}));})()`); await sleep(200); // the drag path
const after = await js(`(function(){var p=document.getElementById('palette');return JSON.stringify({open:[...document.querySelectorAll('#palette details')].filter(d=>d.open).map(d=>d.dataset.group),top:p.scrollTop,n:document.querySelectorAll('#palette details[data-group="helm"] .chipf').length});})()`);
const b = JSON.parse(before), a = JSON.parse(after);
check('group stays open after + and after a drop', a.open.includes('helm') && a.n === b.n - 2, `before ${before} after ${after}`);
check('palette keeps its scroll position', a.top === b.top || b.top === 0, `${b.top} -> ${a.top}`);
check('no JS exceptions', errors.length === 0, errors.join(' | '));
ws.close(); chrome.kill();
process.exit(results.every(Boolean) ? 0 : 1);
