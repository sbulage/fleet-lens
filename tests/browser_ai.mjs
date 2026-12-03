// Create-with-AI dialog test. Start the server with FLEETLENS_CLAUDE_BIN=$PWD/tests/fake_claude.sh first.
// Usage: node tests/browser_ai.mjs [base-url] [issue-ref-with-enhancement-label]
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const base = process.argv[2] || 'http://127.0.0.1:8765';
const ref = process.argv[3] || process.env.FLEETLENS_TEST_ISSUE;
if (!ref) { console.error('Set FLEETLENS_TEST_ISSUE=<number of an enhancement-labelled Fleet issue> (or run: node tests/<file>.mjs <base-url> <number>).'); process.exit(2); }
const chrome = spawn('google-chrome', ['--headless=new', '--no-sandbox', '--disable-gpu', '--remote-debugging-port=9335',
  '--user-data-dir=' + mkdtempSync(join(tmpdir(), 'fl-chrome-')), '--window-size=1400,1100', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (n, ok, x = '') => { results.push(ok); console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); };
let tabs;
for (let i = 0; i < 50 && !tabs; i++) { try { tabs = await (await fetch('http://127.0.0.1:9335/json')).json(); } catch { await sleep(200); } }
const ws = new WebSocket(tabs.find((t) => t.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let id = 0; const pend = new Map(); const errors = [];
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id); }
  if (d.method === 'Runtime.exceptionThrown') errors.push(JSON.stringify(d.params.exceptionDetails.exception?.description)); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const js = async (e) => (await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })).result?.result?.value;
const vis = (sel) => js(`(function(){var e=document.querySelector('${sel}');return !!e&&!e.hidden&&e.getClientRects().length>0;})()`);
await send('Runtime.enable'); await send('Page.enable'); await send('Emulation.setFocusEmulationEnabled', { enabled: true });
await send('Browser.grantPermissions', { permissions: ['clipboardReadWrite', 'clipboardSanitizedWrite'], origin: base });

await send('Page.navigate', { url: base + '/issue?ref=' + ref }); await sleep(2500);
check('Create with AI button is enabled', (await js(`!document.getElementById('ai-btn').disabled`)));
check('dialog is closed at first', (await js(`document.getElementById('ai-dialog').open`)) === false);
await js(`document.getElementById('ai-btn').click()`); await sleep(300);
check('click opens the consent dialog', (await js(`document.getElementById('ai-dialog').open`)) === true && await vis('#ai-step-grant'));
check('read-only is the default', (await js(`document.querySelector('input[name=ai-mode]:checked').value`)) === 'ro');
check('presets offered', (await js(`document.querySelectorAll('[data-preset]').length`)) >= 1);

await js(`document.getElementById('ai-review').click()`); await sleep(500);
check('empty folder is refused', /enter a folder/.test(await js(`document.getElementById('ai-error').textContent`)));
await js(`document.getElementById('ai-folder').value='~';document.getElementById('ai-review').click()`); await sleep(500);
check('home folder is refused', /too broad/.test(await js(`document.getElementById('ai-error').textContent`)));
await js(`document.getElementById('ai-folder').value='~/.ssh';document.getElementById('ai-review').click()`); await sleep(500);
check('hidden folder (~/.ssh) is refused', /never offered/.test(await js(`document.getElementById('ai-error').textContent`)));
check('nothing ran so far', !(await vis('#ai-step-out')) && !(await vis('#ai-step-run')));

await js(`document.querySelector('[data-preset]').click()`);
const folder = await js(`document.getElementById('ai-folder').value`);
await js(`document.getElementById('ai-review').click()`); await sleep(800);
check('review step shows folder, command and prompt', (await vis('#ai-step-review'))
  && (await js(`document.getElementById('ai-sum-folder').textContent`)) === folder
  && /Read\(\.\/\*\*\)/.test(await js(`document.getElementById('ai-cmd').textContent`))
  && /UNTRUSTED/.test(await js(`document.getElementById('ai-prompt').textContent`)), folder);
check('command has no Bash or write tools', !/Bash|Write|Edit/.test(await js(`document.getElementById('ai-cmd').textContent`)));
check('review says read-only', /READ-ONLY/.test(await js(`document.getElementById('ai-sum-mode').textContent`)));
await js(`document.getElementById('ai-copy-prompt').click()`); await sleep(200);
check('copy prompt only', (await js(`navigator.clipboard.readText().then(t=>t.includes('UNTRUSTED'))`)) === true);

await js(`document.getElementById('ai-run').click()`); await sleep(1500);
const out = await js(`document.getElementById('ai-out').textContent`);
check('run shows the output', (await vis('#ai-step-out')) && /FAKE ANALYSIS cwd=/.test(out), out.split('\n')[0]);
check('ran inside the granted folder only', out.includes('cwd=' + folder));
check('prompt reached stdin', /stdin bytes: [1-9]\d{3,}/.test(out));
await send('Page.captureScreenshot').then((r) => {});
await js(`document.getElementById('ai-close').click()`);
check('dialog closes', (await js(`document.getElementById('ai-dialog').open`)) === false);
// a used consent cannot be replayed
const replay = await js(`fetch('/ai/run',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({csrf:document.querySelector('meta[name=csrf]').content,consent:'reused'})}).then(r=>r.status)`);
check('unknown consent is rejected', replay === 400, String(replay));
check('no JS exceptions', errors.length === 0, errors.join(' | '));
ws.close(); chrome.kill();
process.exit(results.every(Boolean) ? 0 : 1);
