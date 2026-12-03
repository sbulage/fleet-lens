"""Documented YAML for GitRepo / HelmOp / Bundle, taken from the docs, not invented."""

import re

from . import profile


def _tokens(issue):
    text = "%s %s" % (issue.get("title", ""), issue.get("body", "") or "")
    return text.lower()


def skeleton(index, label, kind, file, issue=None, marks=True):
    """The fullest documented YAML block of `kind` in `file`, with relevance marks.

    A field is `relevant` when marks are enabled and its leaf name appears in the
    issue text (leaf at least 4 chars and not a generic name such as `name`).
    """
    blocks = [b for b in index["files"].get(file, {}).get("yaml", []) if b["kind"] == kind]
    if not blocks:
        return None
    block = max(blocks, key=lambda b: len(b["fields"]))
    text = _tokens(issue or {})
    fields = []
    for f in block["fields"]:
        leaf = f["path"].split(".")[-1]
        rel = (marks and len(leaf) >= 4 and leaf.lower() not in profile.GENERIC_FIELDS
               and re.search(r"(?<![a-z])%s(?![a-z])" % re.escape(leaf.lower()), text) is not None)
        fields.append(dict(f, relevant=bool(rel), cite="%s:%d" % (file, f["line"])))
    return {"kind": label, "file": file, "start": block["start"], "end": block["end"],
            "text": block["text"], "fields": fields,
            "cite": "%s:%d-%d" % (file, block["start"], block["end"])}


def all_tabs(index, issue=None, comps=None):
    """Tabs with marks only where the issue mentions the tab's component.

    `comps=None` means "unknown", so every tab is marked (used by tests/CLI).
    """
    mentioned = None if comps is None else {c["name"] for c in comps}
    tabs = []
    for label, kind, file, owner in profile.YAML_TABS:
        sk = skeleton(index, label, kind, file, issue, marks=mentioned is None or owner in mentioned)
        if sk:
            tabs.append(sk)
    return tabs


def preselect(tabs, comps):
    """First tab to open: fleet.yaml when the issue names it, else the best-scoring
    component that has a tab, else the first tab."""
    names = [t["kind"] for t in tabs]
    for c in comps:
        if c["name"] == "Bundle" and "fleet.yaml" in c["terms"] and "fleet.yaml" in names:
            return "fleet.yaml"
    for c in comps:
        if c["name"] in names:
            return c["name"]
    return names[0] if names else None
