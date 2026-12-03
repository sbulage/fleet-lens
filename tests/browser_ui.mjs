// UI behaviour: header layout at several widths, collapsed fields, comment modes, YAML themes, glossary, locked type.
// Server must be running. Usage: node tests/browser_ui.mjs [base-url] [enhancement-issue]
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const base = process.argv[2] || 'http://127.0.0.1:8765';
const ref = process.argv[3] || process.env.FLEETLENS_TEST_ISSUE;
if (!ref) { console.error('Set FLEETLENS_TEST_ISSUE=<number of an enhancement-labelled Fleet issue> (or run: node tests/<file>.mjs <base-url> <number>).'); process.exit(2); }
const chrome = spawn('google-chrome', ['--headless=new', '--no-sandbox', '--disable-gpu', '--remote-debugging-port=9338',
  '--user-data-dir=' + mkdtempSync(join(tmpdir(), 'fl-chrome-')), '--window-size=1400,1000', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (n, ok, x = '') => { results.push(ok); console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); };
let tabs;
for (let i = 0; i < 50 && !tabs; i++) { try { tabs = await (await fetch('http://127.0.0.1:9338/json')).json(); } catch { await sleep(200); } }
const ws = new WebSocket(tabs.find((t) => t.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let id = 0; const pend = new Map(); const errors = [];
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id); }
  if (d.method === 'Runtime.exceptionThrown') errors.push(JSON.stringify(d.params.exceptionDetails.exception?.description)); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const js = async (e) => (await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })).result?.result?.value;
const go = async (p) => { await send('Page.navigate', { url: base + p }); await sleep(2200); };
await send('Runtime.enable'); await send('Page.enable');

await go('/issue?ref=' + ref);
// 1. header: nothing overlaps at any width (direct children of .bar and .tools, pairwise)
const overlap = `(function(){var out=[];['.bar','.tools','.brand'].forEach(function(sel){var kids=[].slice.call(document.querySelector(sel).children).filter(function(k){return k.getClientRects().length;});
 for(var i=0;i<kids.length;i++)for(var j=i+1;j<kids.length;j++){var a=kids[i].getBoundingClientRect(),b=kids[j].getBoundingClientRect();
  if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)out.push(sel+':'+kids[i].className+'/'+kids[j].className);}});
 var ls=document.querySelector('form.search button').getBoundingClientRect();if(ls.height>50)out.push('look-up-wrapped');return JSON.stringify(out);})()`;
for (const w of [1600, 1400, 1200, 1000, 800, 600]) {
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: 900, deviceScaleFactor: 1, mobile: false }); await sleep(250);
  const o = await js(overlap);
  check(`header has no overlapping items at ${w}px`, o === '[]', o);
}
await send('Emulation.clearDeviceMetricsOverride');
check('project name is large', parseFloat(await js(`getComputedStyle(document.querySelector('.logo')).fontSize`)) >= 26);

// 2. locked type for a labelled issue
check('labelled issue: type is not clickable', (await js(`document.querySelectorAll('.seg a[href*="type="]').length`)) === 0
  && /Enhancement/.test(await js(`document.querySelector('.typefix').textContent`)), await js(`document.querySelector('.typefix').textContent`));
check('Create with AI is offered for the enhancement', (await js(`!!document.getElementById('ai-btn')`)));
await go('/issue?ref=' + ref + '&type=bug');
check('explicit override still works', (await js(`document.querySelectorAll('.seg a[href*="type="]').length`)) === 2 && !(await js(`!!document.getElementById('ai-btn')`)));
await go('/issue?ref=' + ref);

// 3. fields list collapsed, relevance hover
check('"Fields named in the issue" is collapsed', (await js(`[...document.querySelectorAll('details.fields')].every(d=>!d.open)`)) && (await js(`document.querySelectorAll('details.fields').length`)) >= 1);
check('relevance badge has an explanation', /Each keyword hit in the title counts 3/.test(await js(`document.querySelector('.score').title`)));

// 4. comment modes on the YAML tab
await js(`document.querySelector('[role=tab][data-tab="fleet.yaml"]').click()`);
const rows = `(function(){var p=document.querySelector('[data-panel="fleet.yaml"] pre.yaml');var r=[].slice.call(p.querySelectorAll('span.l'));
 var vis=function(e){return getComputedStyle(e).display!=='none';};
 return JSON.stringify({mode:p.dataset.cm,total:r.length,comments:r.filter(function(x){return x.classList.contains('cmr');}).length,
  shown:r.filter(function(x){return x.classList.contains('cmr')&&vis(x);}).length,more:r.filter(function(x){return x.classList.contains('cmh');}).length});})()`;
const setm = (v) => js(`(function(){var s=document.querySelector('[data-panel="fleet.yaml"] select.cmmode');s.value='${v}';s.dispatchEvent(new Event('change',{bubbles:true}));})()`);
let c = JSON.parse(await js(rows));
check('default is compact: far fewer comment lines shown', c.mode === 'compact' && c.shown < c.comments / 2 && c.more > 0, JSON.stringify(c));
await setm('full'); c = JSON.parse(await js(rows));
check('full shows every comment line', c.mode === 'full' && c.shown === c.comments, JSON.stringify(c));
await setm('none'); c = JSON.parse(await js(rows));
check('none hides all comment lines', c.mode === 'none' && c.shown === 0, JSON.stringify(c));
check('highlighted lines still visible with comments hidden', (await js(`[...document.querySelectorAll('[data-panel="fleet.yaml"] span.l.rel')].filter(e=>getComputedStyle(e).display!=='none').length`)) >= 1);
await send('Page.reload'); await sleep(1800);
await js(`document.querySelector('[role=tab][data-tab="fleet.yaml"]').click()`);
check('comment mode survives a reload', (await js(`document.querySelector('[data-panel="fleet.yaml"] pre.yaml').dataset.cm`)) === 'none');
await setm('compact');

// 5. YAML theme is separate from the page theme
const bg = () => js(`getComputedStyle(document.querySelector('[data-panel="fleet.yaml"] pre.yaml')).backgroundColor`);
const pageBg = () => js(`getComputedStyle(document.body).backgroundColor`);
const setcode = (v) => js(`(function(){var s=document.querySelector('[data-panel="fleet.yaml"] select.codetheme');s.value='${v}';s.dispatchEvent(new Event('change',{bubbles:true}));})()`);
const seen = {}; const page0 = await pageBg();
for (const t of ['tokyo', 'dracula', 'monokai', 'onedark', 'github', 'solardark', 'nord', 'contrast']) { await setcode(t); seen[t] = await bg(); }
check('each YAML theme has its own background', new Set(Object.values(seen)).size === 8, JSON.stringify(seen));
check('YAML theme does not change the page theme', (await pageBg()) === page0);
const keyColor = (t) => js(`getComputedStyle(document.querySelector('[data-panel="fleet.yaml"] .t-key')).color`);
await setcode('dracula'); const k1 = await keyColor(); await setcode('monokai'); const k2 = await keyColor();
check('token colours change with the YAML theme', k1 !== k2, `${k1} vs ${k2}`);
await send('Page.reload'); await sleep(1800);
check('YAML theme survives a reload', (await js(`document.documentElement.getAttribute('data-code')`)) === 'monokai');
await setcode('follow');
check('"match page" removes the override', (await js(`document.documentElement.getAttribute('data-code')`)) === null);

// 5b. regression: with a dark-mode system and page theme "auto", the YAML theme must still apply
await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'dark' }] });
await go('/issue?ref=' + ref);
await js(`document.querySelector('[role=tab][data-tab="fleet.yaml"]').click()`);
await setcode('follow'); const dk0 = await bg();
await setcode('dracula'); const dk1 = await bg(); const dkKey = await keyColor();
await setcode('github'); const dk2 = await bg();
check('YAML themes apply on a dark-mode system (page theme auto)', dk0 !== dk1 && dk1 === 'rgb(40, 42, 54)' && dk2 === 'rgb(255, 255, 255)' && dkKey === 'rgb(139, 233, 253)', `${dk0} / ${dk1} / ${dk2}`);
await setcode('follow');
await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }] });

// 6. glossary and titles
await go('/glossary');
const g = await js(`document.body.innerText`);
check('glossary is a grid of tiles', (await js(`document.querySelectorAll('.tile').length`)) >= 18 && (await js(`getComputedStyle(document.getElementById('tiles')).display`)) === 'grid');
check('tiles carry live demos (relevance badge, check mark)', (await js(`!!document.querySelector('.tile .demo .score') && !!document.querySelector('.tile .demo .vmark.okd')`)));
const shown = () => js(`[...document.querySelectorAll('.tile')].filter(t=>!t.hidden).length`);
const all = await shown();
await js(`(function(){var i=document.getElementById('gloss-search');i.value='crd';i.dispatchEvent(new Event('input',{bubbles:true}));})()`);
const crd = await shown();
check('search filters tiles instantly', crd > 0 && crd < all, `${all} -> ${crd}`);
await js(`(function(){var i=document.getElementById('gloss-search');i.value='zzzz';i.dispatchEvent(new Event('input',{bubbles:true}));})()`);
check('no match shows a message', (await shown()) === 0 && (await js(`!document.getElementById('gloss-empty').hidden`)));
await js(`(function(){var i=document.getElementById('gloss-search');i.value='';i.dispatchEvent(new Event('input',{bubbles:true}));})()`);
await js(`document.querySelector('.fchip[data-filter="fleet"]').click()`);
check('category chip shows only Fleet terms', (await js(`[...document.querySelectorAll('.tile')].filter(t=>!t.hidden).every(t=>t.dataset.cat==='fleet')`)) && (await shown()) > 3);
await js(`document.querySelector('.fchip[data-filter="all"]').click()`);
check('glossary explains relevance and the CRD check', /Relevance/.test(g) && /Valid against the Fleet CRD/.test(g) && /Fleet terms/.test(g));
check('glossary has Fleet terms with docs citations', /BundleDeployment/.test(g) && /concepts\.md:\d+/.test(g));
check('page titles are consistent', (await js(`document.title`)) === 'Glossary · Fleet Lens');
await go('/builder');
check('builder title', (await js(`document.title`)) === 'Builder · Fleet Lens');
await go('/issue?ref=' + ref);
check('issue title', (await js(`document.title`)) === 'rancher/fleet#' + ref + ' · Fleet Lens');
check('no JS exceptions', errors.length === 0, errors.join(' | '));
ws.close(); chrome.kill();
process.exit(results.every(Boolean) ? 0 : 1);
