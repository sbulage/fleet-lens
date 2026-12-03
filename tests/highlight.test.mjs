// Unit test for the YAML highlighter tokenizer: node tests/highlight.test.mjs
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const src = readFileSync(new URL('../fleetlens/assets.py', import.meta.url), 'utf8');
const js = src.split('JS = r"""')[1];
const block = js.slice(js.indexOf('var FleetHL='), js.indexOf("if(typeof window!=='undefined')"));
const ctx = {}; vm.createContext(ctx); vm.runInContext(block + '; this.hl = FleetHL;', ctx);
const t = (line) => JSON.stringify(ctx.hl.tokens(line));
const eq = (line, want) => assert.equal(t(line), JSON.stringify(want), line);

eq('kind: GitRepo', [['key', 'kind'], ['p', ':'], ['p', ' '], ['val', 'GitRepo']]);
eq('  name: "my repo"', [['p', '  '], ['key', 'name'], ['p', ':'], ['p', ' '], ['str', '"my repo"']]);
eq('  retries: 3', [['p', '  '], ['key', 'retries'], ['p', ':'], ['p', ' '], ['num', '3']]);
eq('  disablePolling: false', [['p', '  '], ['key', 'disablePolling'], ['p', ':'], ['p', ' '], ['kw', 'false']]);
eq('spec:', [['key', 'spec'], ['p', ':']]);
eq('  # a comment: with colon', [['p', '  '], ['cm', '# a comment: with colon']]);
eq('  - simple', [['p', '  '], ['dash', '-'], ['p', ' '], ['val', 'simple']]);
eq('  - name: prod', [['p', '  '], ['dash', '-'], ['p', ' '], ['key', 'name'], ['p', ':'], ['p', ' '], ['val', 'prod']]);
eq('url: https://x.io/a#b # tail', [['key', 'url'], ['p', ':'], ['p', ' '], ['val', 'https://x.io/a#b'], ['p', ' '], ['cm', '# tail']]);
eq('s: "has # inside" # real', [['key', 's'], ['p', ':'], ['p', ' '], ['str', '"has # inside"'], ['p', ' '], ['cm', '# real']]);
eq('sel: {}', [['key', 'sel'], ['p', ':'], ['p', ' '], ['p', '{}']]);
eq('text: |', [['key', 'text'], ['p', ':'], ['p', ' '], ['kw', '|']]);
// every token list must rebuild the exact line, so nothing is lost or invented
for (const line of ['kind: GitRepo', '  - a: "b" # c', '#', '', '    key:   value  ', '- - x', 'a:b: c']) {
  assert.equal(ctx.hl.tokens(line).map((x) => x[1]).join(''), line, JSON.stringify(line));
}
console.log('highlighter: all assertions passed');
