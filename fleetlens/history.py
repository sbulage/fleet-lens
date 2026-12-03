"""Recently viewed issues, kept in a small local JSON file (data/history.json)."""

import json
import os
import time

from . import config


def load(path=None):
    path = path or config.HISTORY_FILE
    try:
        with open(path, "r", encoding="utf-8") as fh:
            items = json.load(fh)
    except (OSError, ValueError):
        return []
    if not isinstance(items, list):
        return []
    out = []
    for it in items:
        if isinstance(it, dict) and isinstance(it.get("repo"), str) and isinstance(it.get("number"), int):
            out.append({"repo": it["repo"], "number": it["number"], "title": str(it.get("title", ""))[:200],
                        "type": it.get("type") if it.get("type") in ("bug", "enhancement", "unknown") else "unknown",
                        "ts": int(it.get("ts", 0))})
    return out[: config.MAX_HISTORY]


def add(repo, number, title, kind, path=None):
    """Put the issue first, drop an older entry for the same issue, keep the newest MAX_HISTORY."""
    path = path or config.HISTORY_FILE
    items = [i for i in load(path) if (i["repo"], i["number"]) != (repo, number)]
    items.insert(0, {"repo": repo, "number": number, "title": (title or "")[:200], "type": kind, "ts": int(time.time())})
    items = items[: config.MAX_HISTORY]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(items, fh)
    os.replace(tmp, path)
    return items
