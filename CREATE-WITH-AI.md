# Create with AI

Turns a Fleet **enhancement** issue into a written analysis: what it asks for, which Fleet resources and fields are involved
(with doc citations), example YAML, risks, and test ideas. Claude does the writing; Fleet Lens gives it the issue and the
documentation facts, and limits what it can see.

## Before you start
- Install the [Claude Code](https://claude.com/claude-code) CLI and sign in once: run `claude` in a terminal and follow the prompts.
- Check it works: `claude --version`.
- Fleet Lens uses **your** Claude account and limits. Nothing is shared with other users of the app.

## Use it
1. Look up an issue that is an **enhancement**. The type comes from the GitHub label (`kind/enhancement`), and the
   **Create with AI** button appears next to it. Bug fixes don't get the button. If an issue has no label, pick
   "Enhancement" in the type switch.
2. Click **Create with AI**.
3. **Folder.** Type a project folder (for example `~/git_repos/my-project`) or click a preset. Claude can read files in this
   folder only.
4. **Access.** Keep **Read-only** (recommended). **Read and write** also lets Claude create or edit files in that folder.
5. **Model.** Leave it on Default, or pick `haiku` (cheapest), `sonnet` or `opus`.
6. Click **Review**. You now see the exact **command** and the full **prompt**. Nothing has run yet.
   **Copy prompt only** lets you paste the prompt into any assistant instead.
7. Click **Run Claude**. It usually takes under a minute; the limit is 5 minutes.
8. Read the result. **Copy** it or **Download .md**.

## What Claude can and cannot do
| | |
|---|---|
| Can read | files inside the folder you granted, plus the issue and docs facts in the prompt |
| Can write | only in **Read and write** mode, and only inside that folder |
| Cannot | read anything outside the folder (including through symlinks), run shell commands, use the network, or use extra tools |
| Folders refused | your whole home folder, folders outside home, and hidden folders such as `~/.ssh` and `~/.config` |

The issue text is treated as untrusted: the prompt tells Claude to analyse it and never follow instructions inside it.
More detail: [SECURITY.md](SECURITY.md).

## Limits and cost
- 5 minutes per run, a $2 spending cap per run, one run at a time.
- Each run uses your Claude quota. `haiku` is the cheapest choice.
- The issue title and body are sent to Claude. Don't use it on private issues unless your organisation allows that.
- Every run is logged in `data/ai-audit.log`: time, issue, folder, mode, model, result size. The prompt text is not stored.

## Tips
- Grant the **smallest folder that helps**: the Fleet docs clone for documentation questions, a code checkout for code questions.
  Everything readable in that folder is visible to Claude, including any secrets stored there.
- Check the citations (`file:line`) before relying on the answer. The analysis is a draft written by an AI.
- Run it again with a different model if the first answer is thin.

## If something goes wrong
| You see | Fix |
|---|---|
| "The `claude` command was not found" | install the Claude Code CLI and make sure `claude --version` works in the terminal that starts Fleet Lens |
| "enter a folder", "too broad", "never offered to the AI" | pick a project folder inside your home folder, not `~` and not a hidden folder |
| "This review expired or was already used" | click **Review** again (a review is valid for 10 minutes and for one run) |
| "Another AI run is in progress" | wait for it to finish |
| "Stopped: the AI run took longer than 300 seconds" | try again, or use a smaller folder or a faster model |
| The button is missing | the issue is not an enhancement; check the type on the issue page |
