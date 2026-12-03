// Unit tests for the pure generator: node tests/builder_gen.test.mjs  (extracts the JS from static_builder.py)
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const eq = (a, b) => assert.equal(JSON.stringify(a), JSON.stringify(b));

const src = readFileSync(new URL('../fleetlens/static_builder.py', import.meta.url), 'utf8');
const js = src.split('BUILDER_JS = r"""')[1].split('"""')[0];
const ctx = {}; vm.createContext(ctx); vm.runInContext(js.replace("(typeof window!=='undefined'?window:globalThis)", '(globalThis)'), ctx);
const { generate, validate } = ctx.FleetBuilder;

const sel = [
  { path: 'spec.repo', value: 'https://github.com/rancher/fleet-examples', type: 'scalar', doc: '', cite: 'a.md:25', line: 25 },
  { path: 'metadata.name', value: 'my-repo', type: 'scalar', doc: 'Any name', cite: 'a.md:13', line: 13 },
  { path: 'spec.paths', value: 'paths:\n- simple\n- other/*', type: 'block', doc: '', cite: 'a.md:86', line: 86 },
  { path: 'metadata.namespace', value: 'fleet-local', type: 'scalar', doc: '', cite: 'a.md:16', line: 16 },
  { path: 'spec.helmSecretName', value: '', type: 'scalar', doc: '', cite: 'a.md:60', line: 60 },
];
const g = generate(sel, { header: ['apiVersion: fleet.cattle.io/v1alpha1', 'kind: GitRepo'], comments: false });
assert.equal(g.text, [
  'apiVersion: fleet.cattle.io/v1alpha1', 'kind: GitRepo', 'metadata:', '  name: my-repo', '  namespace: fleet-local',
  'spec:', '  repo: https://github.com/rancher/fleet-examples', '  paths:', '  - simple', '  - other/*', ''].join('\n'));
eq(g.warnings, ['spec.helmSecretName has no value and was skipped']);

const c = generate([sel[1]], { header: [], comments: true });
assert.match(c.text, /metadata:\n {2}# Any name\n {2}# source: a\.md:13\n {2}name: my-repo\n/);

eq(generate([], { header: [] }).text, '');
eq(validate('gitrepo', []), ['metadata.name is required', 'spec.repo is required (the docs call it the only required field)']);
eq(validate('gitrepo', [{ path: 'metadata.name', value: 'Bad_Name' }, { path: 'spec.repo', value: 'x' }]),
  ['metadata.name must be a lowercase DNS name']);
eq(validate('fleetyaml', []), []);
console.log('builder generator: all assertions passed');
