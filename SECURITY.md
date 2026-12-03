# Security and robustness

Fleet Lens is a single-user tool for your own machine. These are the guards and why they exist.

## Network
- Binds to `127.0.0.1` only. Never change this to `0.0.0.0`.
- Requests must carry `Host: 127.0.0.1:<port>` or `localhost:<port>` (guards against DNS rebinding).
- Outbound traffic happens only on an explicit action: **Refresh docs & CRDs** (`git` to
  `rancher/fleet-docs`, `gh` to `rancher/fleet`), an issue lookup (`gh`), or **Run Claude**.
  Page loads read local files only.
- No credentials are stored or logged. Authentication is your existing `gh` and `claude` logins.

## Browser
- CSP: `default-src 'none'; script-src 'self'; style-src 'self'; form-action 'self'; frame-ancestors 'none'`.
  No inline scripts or styles, no external fonts, scripts or CDNs.
- Every POST needs the per-process CSRF token (`secrets.compare_digest`) **and** a same-origin `Origin`.
  `Referrer-Policy` is `same-origin`, not `no-referrer`: under `no-referrer` Chrome sends `Origin: null`
  on form posts, which the origin check rejects (this broke every button once, a test now pins it).
- All dynamic text is HTML-escaped; client code writes with `textContent`. Embedded JSON escapes `<`, `>`, `&`.
- Request bodies are capped. Request logging is off so issue refs do not end up in logs.

## Input
- Issue refs: strict regex, repo allowlist (`rancher/fleet`, `rancher/fleet-docs`, `rancher/rancher`), numbers only.
- Git refs for the CRD fetch: strict regex. All subprocesses use fixed argument lists, never a shell.
- YAML from the builder is parsed by a strict subset reader (`yamlsubset.py`): anchors, aliases, tags,
  tabs and duplicate keys are errors, never guessed. Input is capped at 64 KB.

## Create with AI
This is the one place an AI is called, so it has its own gate. The issue text is untrusted, so the
design assumes it may try to steer the model, and limits what the model could do if it succeeded.

1. **Folder grant.** Typed path, resolved with `realpath`, must be inside your home, never the home itself,
   and never inside any dot-folder of your home (`.ssh`, `.gnupg`, `.claude`, `.config`, `.aws`, `.kube`...).
   A symlink that resolves outside home is rejected.
2. **Tools.** Only `Read`, `Grep`, `Glob` (read-only) or plus `Write`, `Edit` (read-write). No `Bash`, no
   network tools, no MCP servers (`--strict-mcp-config`), no slash commands, no saved session.
3. **Folder-scoped rules.** The CLI runs with `cwd` = the granted folder and rules `Read(./**)`,
   `Grep(./**)`, `Glob(./**)` (and `Edit(./**)` in read-write mode), in `--permission-mode dontAsk`
   (anything not allowed is denied, never prompted). A plain `Read` allow rule is **not** enough:
   it was tested to read `/etc/hostname`. With `./**` rules, tested against the real CLI:
   reading outside the folder, reading through a symlink that points out of the folder, grepping
   outside it and writing outside it were all denied by the CLI's permission system.
4. **Reviewed consent.** `/ai/prepare` builds the prompt and command and returns a single-use,
   10-minute consent id. `/ai/run` accepts only that id and runs exactly the stored prompt and command.
   The dialog shows the full prompt and command first.
5. **Prompt.** The issue is fenced as quoted data with a fence longer than any backtick run inside it, so
   it cannot close the fence; the prompt tells the model it is untrusted and to cite docs and CRD fields only.
6. **Limits.** 300 s timeout, `--max-budget-usd` cap, 200 KB output cap, one run at a time.
   The environment passed to `claude` drops variables whose names contain TOKEN, SECRET, PASSWORD, KEY or
   CREDENTIAL (except `ANTHROPIC_*` and `CLAUDE_*`). Output is shown as text, never as HTML.
7. **Audit.** `data/ai-audit.log` records time, issue, folder, mode, model, a prompt hash, exit code and size.

Residual risk: inside the folder you grant, Claude can read every file, including secrets stored there.
Pick a project folder, not a folder with credentials. Read-write mode lets it change files in that folder.
`FLEETLENS_CLAUDE_BIN` (used by tests) replaces the `claude` command; it is read from your own environment.

## Files
`data/` (history, audit log) and `docs-cache/` (docs clone, CRD cache) are gitignored and local.
Writes are atomic (temp file then rename), so a crash never leaves a half-written index.
