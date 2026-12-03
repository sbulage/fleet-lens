"""Issue classification: bug fix or enhancement."""

import re

from . import profile

_BUG_RE = re.compile(r"\b(bug|fix|crash|panic|regression|fails?|failing|error|broken|not working)\b", re.I)
_ENH_RE = re.compile(r"\b(feature|enhancement|support|add|allow|enable|improve|new option|request)\b", re.I)


def classify(issue):
    """Return ('bug' | 'enhancement' | 'unknown', reason). Labels win over title words."""
    labels = [lb.lower() for lb in issue.get("labels", [])]
    for lb in labels:
        if lb in profile.BUG_LABELS:
            return "bug", "label " + lb
    for lb in labels:
        if lb in profile.ENHANCEMENT_LABELS:
            return "enhancement", "label " + lb
    title = issue.get("title", "")
    bug, enh = bool(_BUG_RE.search(title)), bool(_ENH_RE.search(title))
    if bug and not enh:
        return "bug", "title wording"
    if enh and not bug:
        return "enhancement", "title wording"
    return "unknown", "no label or clear title wording"
