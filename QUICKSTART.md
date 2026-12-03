# Fleet Lens: quick start

## You need
- Python 3.9+ (standard library only, nothing to `pip install`)
- `git`
- `gh`, logged in (`gh auth status`): used for issues and the Fleet CRDs
- Chrome (only for the browser tests) and `claude` (only for "Create with AI")

## Start it
```bash
cd ~/git_repos/fleet-lens
python3 -m fleetlens refresh     # first time only: clones the docs and indexes them
python3 -m fleetlens serve       # leave this running
```
Open **http://127.0.0.1:8765**

Then click **Refresh docs & CRDs** once. That downloads the Fleet CRDs, which the "Generate" check needs.

## Try it
1. Type an issue number (any Fleet issue; pick one labelled `kind/enhancement` to see every feature) and press **Look up**.
2. Switch the YAML tabs (GitRepo, HelmOp, Bundle, fleet.yaml). Highlighted lines are fields named in the issue.
3. Click **Build a fleet.yaml from this issue's fields**, or open **Builder** in the header.
   Drag fields onto the canvas, edit values, press **Generate**. The result is checked against the real CRD.
4. On an enhancement, **Create with AI** opens a dialog. Pick a folder, review the prompt, then run.

## Stop, restart
- Stop: `Ctrl+C` in the terminal.
- Restart from the page: the red **Restart server** button (reloads code after you edit it).
- Another port: `python3 -m fleetlens serve 9000`

## Terminal only (no browser)
```bash
python3 -m fleetlens issue <number>
python3 -m fleetlens issue rancher/fleet#6093 --json
```

## If something looks wrong
| Symptom | Fix |
|---|---|
| "Docs not found" in the header | `python3 -m fleetlens refresh` |
| "Fleet CRDs not fetched yet" | click **Refresh docs & CRDs** |
| "Could not fetch the issue with gh" | `gh auth status`, then `gh auth login` |
| Page did not pick up a code change | click **Restart server** |
| Address already in use | another copy is running; stop it or use another port |

More: [README.md](README.md) (what it does, tests) and [SECURITY.md](SECURITY.md) (guards).
