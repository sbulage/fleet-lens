# Fleet Lens

A small local web app. Give it a Fleet GitHub issue; it shows the Fleet components involved,
the documented YAML for GitRepo, HelmOp, Bundle and `fleet.yaml`, and lets you build and check a
file by dragging documented fields. Every statement cites the official docs (`file:line`), and
generated YAML is checked against the real Fleet CRD.

- Python 3 standard library only. No dependencies, no build step.
- Needs `git`, an authenticated `gh` (for issues and the CRD), and optionally `claude` (for "Create with AI").
- Loopback only (`127.0.0.1:8765`). See [SECURITY.md](SECURITY.md).

> New here? Read [QUICKSTART.md](QUICKSTART.md).

## Run

```bash
python3 -m fleetlens refresh      # first time: clone rancher/fleet-docs and index it
python3 -m fleetlens serve        # then open http://127.0.0.1:8765
```

Click **Refresh docs & CRDs** in the header to pull the latest docs and the CRDs from `rancher/fleet`.
The button's hover text shows when that last happened. **Restart server** (red) restarts the whole app.

## What it does

| Feature | Source of truth |
| --- | --- |
| Component cards and descriptions | `rancher/fleet-docs` (`concepts.md`, reference pages), cited as `file:line` |
| YAML tabs: GitRepo, HelmOp, Bundle, fleet.yaml | the YAML examples in the docs; fields named in the issue are highlighted |
| Builder (`/builder`) | documented fields, example values and comments; apiVersion/kind from the docs |
| "Generate" check | the real CRD: `rancher/fleet` `charts/fleet-crd/templates/crds.yaml` |
| Create with AI (enhancements) | Claude Code CLI, one folder you grant, reviewed before it runs |
| Themes | page themes (Auto, Light, Dark, Midnight, Nord, Solarized light, High contrast) and a separate YAML code theme (Tokyo Night, Dracula, Monokai, One Dark, GitHub light, Solarized dark, Nord, High contrast), both remembered |
| Glossary (`/glossary`) | tiles for every term in the app, plus Fleet terms quoted from `concepts.md`; search and filter |
| Recent issues sidebar | `data/history.json` (local, gitignored) |

The CRD check reports unknown fields (with "did you mean"), wrong types, enum values, missing
required fields, and a wrong `apiVersion`/`kind`. `fleet.yaml` is not a CRD: its keys are checked
against the Bundle spec, and the few file-only keys (`name`, `labels`, `overrideTargets`) are
checked by name only, which the result says. Not checked: `pattern`/`format`, CEL rules, defaulting.

## Create with AI

Shown for issues classified as enhancements (you can toggle Bug fix / Enhancement). The button opens a
dialog: pick a folder (type it or use a preset), read-only or read-write, optional model. **Review**
shows the exact command, the folder and the full prompt. Nothing runs until you press **Run Claude**,
and it runs exactly what you reviewed. The result can be copied or saved as `.md`.
Each run is logged to `data/ai-audit.log`. See [CREATE-WITH-AI.md](CREATE-WITH-AI.md)

## Commands

```bash
python3 -m fleetlens serve [port]       # the web app
python3 -m fleetlens issue <number>  # the same analysis in the terminal (--json for machines)
python3 -m fleetlens refresh            # pull docs, rebuild the index
python3 -m fleetlens index              # rebuild the index from the local clone only
```

## Tests

```bash
python3 -m unittest discover -s tests -t .      # offline unit and server tests
node tests/builder_gen.test.mjs                 # the YAML generator, no browser
node tests/highlight.test.mjs                   # the YAML syntax highlighter, no browser
# browser tests (Chrome headless over the DevTools protocol, no npm packages). Server must be running.
# They need one real enhancement-labelled Fleet issue: export FLEETLENS_TEST_ISSUE=<number>
node tests/browser_smoke.mjs                    # tabs, copy, theme, sidebar
node tests/browser_builder.mjs                  # builder, CRD check, restart
node tests/browser_ui.mjs                       # header layout at 6 widths, comments, YAML themes, glossary
FLEETLENS_CLAUDE_BIN=$PWD/tests/fake_claude.sh python3 -m fleetlens serve   # then:
node tests/browser_ai.mjs                       # consent dialog with a fake claude (no tokens)
```

## Layout

- `fleetlens/profile.py` holds everything Fleet-specific (allowed repos, tabs, component keywords,
CRD location) as data.
- Logic lives in `docs.py`, `index.py`, `components.py`, `yamlgen.py`, `builder.py`, `yamlsubset.py` (strict YAML reader).
- `crd.py` (CRD fetch and validation), `ai.py` (Claude hand-off), `server.py`, `views.py`.
