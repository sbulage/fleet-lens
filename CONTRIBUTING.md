# Contributing to Fleet Lens

Thanks for wanting to help. Fleet Lens is a small local tool, so the process is light.

## Ground rules

- **Python 3 standard library only.** No `pip install`, no build step. Please don't add dependencies.
- **Browser tests use no npm packages** (Chrome headless over the DevTools protocol).
- **Loopback only.** The server binds `127.0.0.1`. Read [SECURITY.md](SECURITY.md) before touching `server.py`, `ai.py` or anything that handles user input, paths or subprocesses.
- **Cite the docs.** Statements shown in the UI must come from `rancher/fleet-docs` (with `file:line`) or the real CRD, not from guesses.
- Fleet-specific values (allowed repos, tabs, component keywords, CRD location) belong in `fleetlens/profile.py` as data, not scattered in logic.

## Set up

```bash
git clone <your fork>
cd fleet-lens
python3 -m fleetlens refresh     # clone and index the Fleet docs
python3 -m fleetlens serve       # http://127.0.0.1:8765
```

You need Python 3.9+, `git`, and `gh` logged in (`gh auth status`). Node and Chrome are only needed for the JS and browser tests; `claude` only for "Create with AI". See [QUICKSTART.md](QUICKSTART.md).

After editing code, use the red **Restart server** button to reload it.

## Where things live

| Area | Files |
| --- | --- |
| Fleet-specific data | `fleetlens/profile.py` |
| Docs and index | `docs.py`, `index.py`, `components.py` |
| YAML generation and reading | `yamlgen.py`, `builder.py`, `yamlsubset.py` |
| CRD fetch and validation | `crd.py` |
| Claude hand-off | `ai.py`, `static_ai.py` |
| Web server and pages | `server.py`, `views.py`, `assets.py`, `static_builder.py`, `theme.py` |

## Tests

Run these before opening a pull request:

```bash
python3 -m unittest discover -s tests -t .   # offline unit and server tests
node tests/builder_gen.test.mjs
node tests/highlight.test.mjs
```

Browser tests need the server running and one real enhancement-labelled Fleet issue:

```bash
export FLEETLENS_TEST_ISSUE=<number>
node tests/browser_smoke.mjs
node tests/browser_builder.mjs
node tests/browser_ui.mjs

# Create-with-AI dialog, using a fake claude (spends no tokens):
FLEETLENS_CLAUDE_BIN=$PWD/tests/fake_claude.sh python3 -m fleetlens serve
node tests/browser_ai.mjs
```

Add a test with every behaviour change. Offline tests go in `tests/test_*.py`; UI changes should be covered by a browser test.

## Pull requests

1. Fork, then branch from `main` (`fix-crd-enum-hint`, `add-bundle-tab`, etc.).
2. Keep a PR to one change. Small PRs get reviewed faster.
3. In the description, say what changed and why, and how you tested it. Include a screenshot for UI changes.
4. Don't commit `data/`, `docs-cache/`, `out/` or logs; they are gitignored on purpose.

## Reporting issues

Open a GitHub issue with the Fleet issue number you looked up (if any), what you expected, what happened, and your Python version. Don't paste tokens or private repo content.

**Security problems:** don't open a public issue. Follow the contact steps in [SECURITY.md](SECURITY.md).
