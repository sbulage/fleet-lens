"""HTML rendering. Every dynamic value goes through esc(); nothing is concatenated raw."""

from html import escape as esc
from urllib.parse import quote

from . import profile
from .theme import CODE_THEMES, THEMES


def _sidebar(recent):
    if recent:
        rows = "".join(
            '<li><a href="/issue?ref=%s"><span class="dot %s" title="%s"></span><span class="rt">%s</span>'
            '<span class="rn">%s#%s</span></a></li>' % (
                quote("%s#%d" % (r["repo"], r["number"])), esc(r["type"]), esc(r["type"]), esc(r["title"] or "(no title)"),
                esc(r["repo"].split("/")[-1]), esc(str(r["number"]))) for r in recent)
        body = '<ul class="recent">%s</ul>' % rows
    else:
        body = '<p class="hint">No issues yet. Look one up and it shows here.</p>'
    return """<aside id="sidebar" aria-label="Recent issues"><div class="sbhead"><strong>Recent</strong>
<button type="button" id="sb-toggle" aria-expanded="true" aria-controls="sbbody" title="Collapse sidebar">&laquo;</button></div>
<div id="sbbody">%s</div></aside>""" % body


def _code_theme_select():
    opts = '<option value="follow">YAML theme: match page</option>' + "".join(
        '<option value="%s">%s</option>' % (n, esc(l)) for n, l, _d in CODE_THEMES)
    return '<select class="mini codetheme" aria-label="YAML colour theme" title="Colours for YAML code blocks (independent of the page theme)">%s</select>' % opts


def _layout(title, body, ctx, ref="", scripts=()):
    full = "Fleet Lens" if title == "Fleet Lens" else "%s \u00b7 Fleet Lens" % title
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="same-origin"><meta name="csrf" content="%s"><title>%s</title>
<script src="/static/theme.js"></script><link rel="stylesheet" href="/static/app.css"></head><body>
<header><div class="bar"><div class="brand"><a class="logo" href="/">Fleet Lens</a><nav class="top"><a href="/builder">Builder</a><a href="/glossary">Glossary</a></nav></div>
<form class="search" method="get" action="/issue" role="search">
<input type="text" name="ref" value="%s" placeholder="Issue: 6093, rancher/fleet#6093 or URL" aria-label="Issue reference" maxlength="200" autofocus>
<button class="primary" type="submit">Look up</button></form>
<div class="tools"><span class="docs" title="%s"><span id="docs-status">%s</span><br><span id="sync-ago" data-ts="%s">%s</span></span>
<form method="post" action="/docs/refresh"><input type="hidden" name="csrf" value="%s">
<button type="submit" id="refresh-btn" title="%s">Refresh docs &amp; CRDs</button></form>
<form method="post" action="/server/restart" data-confirm="Restart the whole Fleet Lens app? The page reloads when it is back. Docs, CRDs and history are kept."><input type="hidden" name="csrf" value="%s">
<button type="submit" id="restart-btn" class="danger" title="Restarts the whole Fleet Lens server process (reloads the code, clears the issue cache). Docs, CRDs and recent issues are kept.">Restart server</button></form>
<label class="themesel"><span class="sr">Page theme</span><select id="theme-select" aria-label="Page theme">%s</select></label></div></div></header>
<div class="shell">%s<main>%s</main></div>%s<script src="/static/app.js"></script></body></html>""" % (
        esc(ctx["csrf"]), esc(full), esc(ref), esc(ctx.get("refresh_title", "")), esc(ctx["docs"]),
        esc(ctx.get("sync_ts", "")), esc(ctx.get("sync_text", "")), esc(ctx["csrf"]), esc(ctx.get("refresh_title", "")),
        esc(ctx["csrf"]), "".join('<option value="%s">%s</option>' % (v, esc(n)) for v, n in THEMES),
        _sidebar(ctx.get("recent", [])), body,
        "".join('<script src="%s"></script>' % esc(x) for x in scripts))


def home(ctx, docs_info, message=""):
    note = '<p class="hint">%s</p>' % esc(message) if message else ""
    return _layout("Fleet Lens", """<section class="hero"><svg class="hero-art" viewBox="0 0 220 130" role="img" aria-label="A magnifying glass inspecting a YAML file and finding a misplaced space">
<rect x="6" y="8" width="150" height="112" rx="10" fill="var(--panel)" stroke="var(--line)" stroke-width="2"/>
<g font-family="ui-monospace,monospace" font-size="10" fill="var(--muted)">
<text x="16" y="28">spec:</text><text x="26" y="44">repo: https://...</text>
<text x="26" y="60">branch: main</text><text x="26" y="76">paths:</text>
<text x="26" y="92">- simple</text><text x="16" y="108">targets: ???</text></g>
<circle cx="150" cy="66" r="34" fill="var(--panel)" fill-opacity=".85" stroke="var(--accent)" stroke-width="6"/>
<line x1="175" x2="208" y1="92" y2="124" stroke="var(--accent)" stroke-width="9" stroke-linecap="round"/>
<g font-family="ui-monospace,monospace" font-size="13" font-weight="700" fill="var(--text)"><text x="124" y="62">&#183;&#183;repo:</text></g>
<text x="124" y="80" font-size="9" fill="var(--bug)" font-family="ui-monospace,monospace">one space off!</text>
</svg>
<p class="hint">Spaces matter in YAML. Fleet Lens checks them so you don&#8217;t have to squint.</p><h1>From Fleet issue to documented YAML</h1>
<p>Enter an issue. You get the Fleet components involved and the YAML for GitRepo, HelmOp, Bundle and fleet.yaml,
every field cited to the official docs. %s</p>%s</section>""" % (esc(docs_info), note), ctx)


def error(ctx, message, ref=""):
    return _layout("Error", '<div class="err" role="alert"><strong>%s</strong></div>' % esc(message), ctx, ref)


def _yaml_pre(tab, pid):
    marked = {f["line"]: f for f in tab["fields"] if f["relevant"]}
    lines = []
    for i, raw in enumerate(tab["text"].split("\n")):
        no = tab["start"] + 1 + i
        cls = "l"
        title = ""
        if no in marked:
            cls += " rel"
            title = ' title="%s"' % esc(marked[no]["cite"])
        elif raw.lstrip().startswith("#"):
            cls += " cm"
        lines.append('<span class="%s"%s data-n="%d">%s</span>' % (cls, title, no, esc(raw) or " "))
    return '<pre class="yaml" id="%s" data-raw="%s" data-cm="compact" tabindex="0">%s</pre>' % (esc(pid), esc(tab["text"]), "".join(lines))


def _tab_panel(tab, idx, hidden):
    pid = "yaml-%d" % idx
    marked = [f for f in tab["fields"] if f["relevant"]]
    if marked:
        items = "".join('<li><code>%s</code> <span class="cite">%s</span>%s</li>' % (
            esc(f["path"]), esc(f["cite"]), (" &middot; " + esc(f["doc"][:160])) if f["doc"] else "") for f in marked)
        fields = '<details class="fields"><summary>Fields named in the issue (%d)</summary><ul>%s</ul></details>' % (len(marked), items)
    else:
        fields = '<p class="hint">No field names from the issue appear in this block.</p>'
    return """<div data-panel="%s" role="tabpanel"%s><div class="panel"><div class="panelhead">
<span class="cite">%s</span><span class="tools2">
<select class="mini cmmode" aria-label="Comments in the YAML" title="Compact: first line of each comment. Full: all docs comments. None: YAML only.">
<option value="compact">Comments: compact</option><option value="full">Comments: full</option><option value="none">Comments: none</option></select>
%s<button type="button" data-copy="%s">Copy YAML</button></span></div>%s%s</div></div>""" % (
        esc(tab["kind"]), " hidden" if hidden else "", esc(tab["cite"]), _code_theme_select(), pid, _yaml_pre(tab, pid), fields)


def _desc(text, limit=200):
    if len(text) <= limit:
        return "<p>%s</p>" % esc(text)
    cut = text[:limit].rsplit(" ", 1)[0]
    return "<p>%s… </p><details><summary>Read full text</summary><p>%s</p></details>" % (esc(cut), esc(text))


def issue_page(ctx, result, ref, qtype):
    i = result["issue"]
    kind = qtype if qtype in ("bug", "enhancement") else result["type"]
    kind_shown = kind if kind != "unknown" else "unknown"
    locked = result["type_reason"].startswith("label") and qtype not in ("bug", "enhancement")
    if locked:
        toggles = '<span class="typefix" title="The type comes from the GitHub label, so it is not a guess. Nothing to change.">Type: <strong>%s</strong> (from %s)</span>' % (
            "Enhancement" if kind == "enhancement" else "Bug fix", esc(result["type_reason"]))
    else:
        toggles = '<span class="seg" aria-label="Issue type">%s</span><span class="typefix">not certain: choose the type</span>' % "".join(
            '<a href="/issue?ref=%s&amp;type=%s"%s>%s</a>' % (quote(ref), v, ' aria-current="true"' if kind == v else "", label)
            for v, label in (("bug", "Bug fix"), ("enhancement", "Enhancement")))
    cards = "".join("""<div class="card"><h3>%s <span class="score" title="Relevance: how strongly the issue points at this component. Each keyword hit in the title counts 3, each hit in the body counts 1. Higher means more related. See the Glossary.">relevance %d</span></h3>%s
<div class="cite">%s</div></div>""" % (esc(c["name"]), c["score"], _desc(c["description"]),
                                          esc(c["cite"] or "no doc citation")) for c in result["components"])
    if not cards:
        cards = '<div class="card"><p>No Fleet component keywords found in this issue.</p></div>'
    tabs, pre = result["tabs"], result["preselected"]
    tablist = "".join('<button type="button" role="tab" data-tab="%s" aria-selected="%s" tabindex="%d">%s</button>' % (
        esc(t["kind"]), "true" if t["kind"] == pre else "false", 0 if t["kind"] == pre else -1, esc(t["kind"])) for t in tabs)
    panels = "".join(_tab_panel(t, n, t["kind"] != pre) for n, t in enumerate(tabs))
    ai = ""
    if kind == "enhancement":
        ai = ('<button class="primary" type="button" id="ai-btn" data-ref="%s%s%s" title="Ask Claude to analyse this '
              'enhancement, with a folder you choose">Create with AI</button>' % (esc(i["repo"]), "#", esc(str(i["number"]))))
    build = '<p class="hint pb12">Need a file? <a href="/builder?kind=gitrepo&amp;from=%s">Build a GitRepo</a> or <a href="/builder?kind=fleetyaml&amp;from=%s">a fleet.yaml</a> from this issue\'s fields.</p>' % (quote(ref), quote(ref))
    body = """<div class="title"><h1>%s</h1><span class="chip %s">%s</span></div>
<div class="meta"><a href="%s" rel="noopener noreferrer">%s#%s</a> &middot; %s &middot; type from %s</div>
<div class="row mb16">%s<span class="spacer"></span>%s</div>
%s<div class="grid"><section aria-label="Components"><h2 class="h2m">Components</h2>%s</section>
<section aria-label="YAML"><div class="seg mb12" role="tablist">%s</div>%s</section></div>""" % (
        esc(i["title"] or ""), esc(kind_shown), esc(kind_shown), esc(i["url"] or "#"), esc(i["repo"]), esc(str(i["number"])),
        esc(", ".join(i["labels"]) or "no labels"), esc(result["type_reason"]), toggles, ai, build, cards, tablist, panels)
    scripts = ()
    if kind == "enhancement":
        body += _ai_dialog(ctx.get("presets", []))
        scripts = ("/static/ai.js",)
    return _layout("%s#%s" % (i["repo"], i["number"]), body, ctx, ref, scripts=scripts)


def builder_page(ctx, data, ref=""):
    import json
    blob = json.dumps(data).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    toggles = "".join('<a href="/builder?kind=%s%s"%s>%s</a>' % (
        k, ("&amp;from=" + quote(ref)) if ref else "", ' aria-current="true"' if k == data["key"] else "", label)
        for k, label in (("gitrepo", "GitRepo"), ("fleetyaml", "fleet.yaml")))
    note = ("Preselected from %s." % esc(ref)) if ref and data.get("prefill") else ""
    body = """<div class="title"><h1>Builder</h1><span class="seg" aria-label="File type">%s</span></div>
<p class="meta">Drag documented fields onto the canvas (or press +), set the values, then Generate. Fields, examples and
comments come from %s; Generate checks the result against the real Fleet CRD (%s). %s</p>
<div class="bgrid"><section class="panel" aria-label="Fields"><div class="panelhead"><strong>Fields</strong></div>
<div class="pad10"><input type="text" id="pal-search" placeholder="Filter fields" aria-label="Filter fields"></div>
<div id="palette"></div></section>
<section aria-label="Canvas"><div id="dropzone" aria-label="Drop fields here"><p id="canvas-empty" class="hint">Drop fields here.</p><div id="canvas"></div></div>
<div class="row my14"><button class="primary" type="button" id="generate">Generate</button>
<label>Comments <select id="opt-comments" class="mini" title="None: YAML only. Compact: one short line per field. Full: the docs text and its file:line source.">
<option value="none">none</option><option value="compact">compact</option><option value="full">full (docs + source)</option></select></label><span class="spacer"></span>
<button type="button" id="clear">Clear</button></div>
<div class="panel" id="out"><div class="panelhead">
<span class="row grow"><label><span class="sr">File name</span><input type="text" class="fname" id="out-file" maxlength="60" spellcheck="false" disabled placeholder="file name"
title="File name used by Download. fleet.yaml must keep its name: Fleet only reads a file called fleet.yaml."></label>
<span class="vstate idle" id="vstate" aria-live="polite">Generate a file to check it against the Fleet CRD.</span></span>
<span class="tools2">%s<button type="button" id="out-copy" disabled>Copy</button><button type="button" id="out-dl" disabled>Download</button></span></div>
<div id="validation" class="vbox" aria-live="polite"></div>
<ul id="warns"></ul><pre class="yaml" id="out-text" tabindex="0" data-raw="" data-empty="Nothing generated yet. Add fields, then press Generate."></pre></div></section></div>
<script type="application/json" id="builder-data">%s</script>""" % (toggles, esc(data["file"]), esc(data.get("crd", "")), note, _code_theme_select(), blob)
    return _layout("Builder", body, ctx, ref, scripts=("/static/builder.js",))


def restarting(ctx):
    body = ('<section class="hero" id="restarting"><h1>Restarting…</h1><p>Fleet Lens is coming back. '
            'This page reloads by itself.</p></section>')
    return _layout("Restarting", body, ctx).replace("<body>", '<body data-restarting="1">', 1)


def _ai_dialog(presets):
    chips = "".join('<button type="button" data-preset="%s">%s</button>' % (esc(p["path"]), esc(p["label"])) for p in presets)
    return """<dialog id="ai-dialog" aria-labelledby="ai-title"><div class="aibox">
<h2 id="ai-title">Create with AI</h2><p id="ai-error" class="err" role="alert" hidden></p>
<div id="ai-step-grant"><p>Claude will analyse this issue using the docs facts below. It can only look at the folder you
grant, nothing else on this computer. You review the exact prompt and command before anything runs.</p>
<label>Folder to grant<input type="text" id="ai-folder" placeholder="~/git_repos/fleet-e2e" maxlength="300"></label>
<div class="row my8">%s</div>
<fieldset><legend>Access</legend>
<label><input type="radio" name="ai-mode" value="ro" checked> Read-only (recommended)</label>
<label><input type="radio" name="ai-mode" value="rw"> Read and write (it may create or edit files in that folder)</label></fieldset>
<label>Model <select id="ai-model"><option value="">Default (your Claude Code setting)</option><option value="haiku">haiku (cheapest)</option>
<option value="sonnet">sonnet</option><option value="opus">opus</option></select></label>
<div class="row mt14"><button class="primary" type="button" id="ai-review">Review</button>
<button type="button" id="ai-cancel">Cancel</button></div></div>
<div id="ai-step-review" hidden><h3>Review before it runs</h3>
<ul><li>Folder Claude can read: <code id="ai-sum-folder"></code></li><li>Access: <strong id="ai-sum-mode"></strong></li>
<li>Limits: <span id="ai-sum-limits"></span></li></ul>
<p class="hint p0">Everything under that folder is readable by Claude, including any secrets stored there.</p>
<h4>Command</h4><pre class="yaml mh120" id="ai-cmd" tabindex="0"></pre>
<h4>Prompt <small id="ai-chars"></small></h4><pre class="yaml mh260" id="ai-prompt" tabindex="0"></pre>
<div class="row mt14"><button class="primary" type="button" id="ai-run">Run Claude</button>
<button type="button" id="ai-copy-prompt">Copy prompt only</button><button type="button" id="ai-back">Back</button></div></div>
<div id="ai-step-run" hidden><h3>Claude is working&hellip; <span id="ai-elapsed">0 s</span></h3>
<p class="hint p0">This can take a few minutes. Keep this window open.</p></div>
<div id="ai-step-out" hidden><h3>Result <small id="ai-out-meta"></small></h3>
<pre class="yaml mh55w" id="ai-out" tabindex="0"></pre>
<div class="row mt14"><button class="primary" type="button" id="ai-out-copy">Copy</button>
<button type="button" id="ai-out-dl">Download .md</button><button type="button" id="ai-close">Close</button></div></div>
</div></dialog>""" % chips


# Glossary tiles: (category, title, definition, demo). The demo is static, trusted markup built from the app's own classes.
_SW = '<span class="sw sw-key"></span><span class="sw sw-str"></span><span class="sw sw-num"></span><span class="sw sw-kw"></span><span class="sw sw-cm"></span>'
APP_TERMS = (
    ("app", "Relevance", "How strongly the issue points at a component. Each keyword hit in the title counts 3, each hit in the body counts 1; cards are sorted by the total. A hint for where to look first, not a verdict.",
     '<span class="score">relevance 9</span><span class="eq">title x3 + body x1</span>'),
    ("app", "Component", "A Fleet resource or idea found in the issue by keywords. Its description is quoted from the Fleet docs, with a file:line citation.",
     '<span class="chip">GitRepo</span><span class="chip">Bundle</span><span class="chip">Cluster</span>'),
    ("app", "Highlighted lines", "YAML fields whose names also appear in the issue text. Shown only on tabs for components the issue mentions; the full list sits under \"Fields named in the issue\".",
     '<span class="mini-line rel">namespaceLabels:</span>'),
    ("app", "Bug fix / Enhancement", "The kind of issue. It comes from the GitHub label (kind/bug, kind/enhancement). Without a label you choose. Only enhancements get Create with AI.",
     '<span class="chip bug">bug fix</span><span class="chip enhancement">enhancement</span>'),
    ("app", "Comments: compact, full, none", "Controls the docs comments inside YAML. Compact keeps the first line of each comment block, full keeps all of it, none shows only YAML.",
     '<span class="pill">compact</span><span class="pill">full</span><span class="pill">none</span>'),
    ("app", "YAML theme", "The colours of YAML code blocks. Separate from the page theme, and remembered.", _SW),
    ("app", "Synced N min ago", "How long ago Refresh docs & CRDs last pulled the docs and the CRDs. Hover the bar for the exact times, the docs commit and its date.",
     '<strong>synced 12 min ago</strong>'),
    ("docs", "file:line", "Where a statement or field comes from in the Fleet docs, for example ref-fleet-yaml.md:35. In the YAML tabs the gutter numbers are those docs line numbers.",
     '<code>ref-fleet-yaml.md:35</code>'),
    ("docs", "CRD", "CustomResourceDefinition: the schema Kubernetes uses to accept or reject a GitRepo, HelmOp or Bundle. Fleet Lens downloads it from rancher/fleet and checks your YAML against it.",
     '<code>rancher/fleet@main</code>'),
    ("docs", "Valid against the Fleet CRD", "Every field in the generated file exists in the CRD with the right type. Hover the check mark for the CRD version and what was checked. A red mark lists what to fix.",
     '<span class="vmark okd">&#10003;</span><span class="vmark badd">&#10007;</span>'),
    ("docs", "not in CRD", "A field the docs show but the CRD does not have. Fleet would reject it.", '<span class="crdbad">not in CRD</span>'),
    ("docs", "fleet.yaml-only key", "fleet.yaml is not a Kubernetes resource, so it has no CRD of its own. Its keys are checked against the Bundle spec; the few that exist only in fleet.yaml are checked by name only.",
     '<code>name</code><code>labels</code><code>overrideTargets</code>'),
    ("safe", "Create with AI", "Sends the issue and the facts above to Claude, which can read only the one folder you grant. You review the exact prompt and command before anything runs.",
     '<span class="fakebtn">Create with AI</span>'),
    ("safe", "Read-only / Read and write", "Read-only lets Claude look at files in the granted folder. Read and write also lets it create or edit files there. Never outside that folder.",
     '<span class="pill ok">read-only</span><span class="pill warn">read + write</span>'),
    ("safe", "Reviewed consent", "Nothing runs until you press Run. It runs exactly the prompt and command you reviewed, once, within ten minutes.",
     '<span class="pill">review</span><span class="arrow">&rarr;</span><span class="pill ok">run</span>'),
)
_CATS = (("all", "Everything"), ("app", "In this app"), ("docs", "Docs and CRD"), ("safe", "Safety and AI"), ("fleet", "Fleet terms"))
_TAGS = {k: v for k, v in _CATS}


def _tile(cat, title, text, demo="", cite=""):
    hay = (title + " " + text).lower()
    return ('<article class="tile gt-%s" data-cat="%s" data-hay="%s"><span class="tile-tag">%s</span><h3>%s</h3>%s<p>%s</p>%s</article>' % (
        cat, cat, esc(hay), esc(_TAGS[cat]), esc(title), '<div class="demo">%s</div>' % demo if demo else "", esc(text),
        '<span class="cite">%s</span>' % esc(cite) if cite else ""))


def glossary(ctx, fleet_terms):
    tiles = [_tile(*t) for t in APP_TERMS]
    tiles += [_tile("fleet", n, v["text"], "", "concepts.md:%d" % v["line"]) for n, v in fleet_terms.items()]
    chips = "".join('<button type="button" class="fchip%s" data-filter="%s">%s</button>' % (" on" if k == "all" else "", k, esc(l)) for k, l in _CATS)
    body = ("""<h1>Glossary</h1><p class="meta">Every word you may wonder about, in tiles. Fleet terms are quoted from the official docs.</p>
<div class="gbar"><input type="text" id="gloss-search" placeholder="Search terms: relevance, CRD, compact..." aria-label="Search the glossary" maxlength="60">
<span class="chips">%s</span><span class="meta" id="gloss-count"></span></div>
<div class="tiles" id="tiles">%s</div><p class="hint" id="gloss-empty" hidden>No term matches. Try another word.</p>""" % (chips, "".join(tiles)))
    return _layout("Glossary", body, ctx)
