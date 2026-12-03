"""Which Fleet components an issue touches, described only from the docs."""

import re

from . import profile

TITLE_WEIGHT = 3

_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]*\)")


def plain(text):
    """Docs markdown -> readable text: links to their label, no backticks/bold."""
    text = _LINK_RE.sub(r"\1", text)
    return text.replace("`", "").replace("**", "")


def _find_section(index, file, title):
    for sec in index["files"].get(file, {}).get("sections", []):
        if sec["title"].lower() == title.lower() and sec["intro"]:
            return sec
    for sec in index["files"].get(file, {}).get("sections", []):
        if title.lower() in sec["title"].lower() and sec["intro"]:
            return sec
    return None


def describe(index, comp):
    """Description + citation for one component, or None when the docs have nothing."""
    kind, file, name = comp["desc"]
    if kind == "terms":
        t = index["files"].get(file, {}).get("terms", {}).get(name)
        if t:
            return {"text": plain(t["text"]), "cite": "%s:%d" % (file, t["line"])}
    else:
        sec = _find_section(index, file, name)
        if sec:
            return {"text": plain(sec["intro"]), "cite": "%s:%d" % (file, sec["line"])}
    return None


def match(issue, index):
    """Components mentioned in the issue, best first: [{name, score, terms, description, cite}]."""
    title, body = issue.get("title", ""), issue.get("body", "") or ""
    found = []
    for comp in profile.COMPONENTS:
        rx = re.compile(comp["kw"], re.I)
        tm, bm = rx.findall(title), rx.findall(body)
        score = TITLE_WEIGHT * len(tm) + len(bm)
        if not score:
            continue
        d = describe(index, comp)
        found.append({
            "name": comp["name"], "score": score,
            "terms": sorted({t.lower() if isinstance(t, str) else t for t in tm + bm if t})[:8],
            "description": d["text"] if d else "not found in docs",
            "cite": d["cite"] if d else None,
        })
    return sorted(found, key=lambda c: -c["score"])
