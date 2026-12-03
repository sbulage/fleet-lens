"""Documentation index: headings and documented YAML fields, each with file:line.

The Fleet docs (rancher/fleet-docs, markdown) are the only source of truth. This
module reads them offline and builds a small index so later steps can cite
`file:line` for every statement and every YAML field. The only network use is
`refresh()`, which runs `git clone/pull` with a fixed argument list.
"""

import datetime
import json
import os
import re
import subprocess
import time

from . import config

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([A-Za-z0-9_-]*)")
# A key line, real or commented-out: "  key: value" / "  # key: value"
_KEY_RE = re.compile(r"^(\s*)(#\s*)?(- )?([A-Za-z_][A-Za-z0-9_.\-/]*):(?:\s+(.*))?$")
_TERM_RE = re.compile(r"^\s*[*-]\s+\*\*([^*]+)\*\*:?\s*(.*)$")
# Words that open a prose comment (`# default: 100%`), never a commented-out field
_PROSE_KEYS = {"default", "defaults", "example", "examples", "note", "format", "shortened", "see",
               "warning", "danger", "e.g"}
_KIND_RE = re.compile(r"^kind:\s*([A-Za-z]+)\s*$")


def _read_lines(path):
    if os.path.getsize(path) > config.MAX_DOC_BYTES:
        return []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read().splitlines()


def _clip(text, limit=config.MAX_INTRO_CHARS):
    if len(text) <= limit:
        return text
    cut = text[:limit]
    space = cut.rfind(" ")
    return (cut[:space] if space > limit // 2 else cut).rstrip(" ,;:-") + "…"


def parse_markdown(lines):
    """Return (sections, blocks) for one markdown file.

    sections: [{level, title, line, end, intro}]  (1-based lines)
    blocks:   [{lang, start, end, lines}]         fenced code blocks
    """
    sections, blocks = [], []
    fence = None  # (marker, lang, start)
    body = []
    for i, line in enumerate(lines, 1):
        m = _FENCE_RE.match(line)
        if fence:
            if m and m.group(2)[0] == fence[0][0] and len(m.group(2)) >= len(fence[0]) and not m.group(3):
                blocks.append({"lang": fence[1], "start": fence[2], "end": i, "lines": body})
                fence, body = None, []
            else:
                body.append(line)
            continue
        if m:
            fence, body = (m.group(2), m.group(3).lower(), i), []
            continue
        h = _HEADING_RE.match(line)
        if h:
            if sections:
                sections[-1]["end"] = i - 1
            sections.append({"level": len(h.group(1)), "title": h.group(2), "line": i,
                             "end": len(lines), "intro": ""})
    # first paragraph after each heading (skip blanks, stop at fence/heading/blank-after-text)
    for sec in sections:
        para = []
        for j in range(sec["line"], min(sec["end"], len(lines))):
            t = lines[j].strip()
            if _FENCE_RE.match(lines[j]) or _HEADING_RE.match(lines[j]):
                break
            if not t:
                if para:
                    break
                continue
            para.append(t)
        sec["intro"] = _clip(" ".join(para))
    return sections, blocks


def parse_terms(lines):
    """Definition bullets like `* **Bundle**: text...` -> {name: {line, text}}."""
    terms = {}
    i = 0
    while i < len(lines):
        m = _TERM_RE.match(lines[i])
        if m:
            parts = [m.group(2).strip()]
            j = i + 1
            while j < len(lines) and lines[j].strip() and lines[j][:1] == " " and not _TERM_RE.match(lines[j]):
                parts.append(lines[j].strip())
                j += 1
            name = m.group(1).strip().rstrip(":")
            terms.setdefault(name, {"line": i + 1, "text": _clip(" ".join(p for p in parts if p))})
            i = j
        else:
            i += 1
    return terms


def parse_yaml_block(block):
    """Fields of one yaml block: [{path, line, commented, value, doc, width, in_list, subtree}], plus kind.

    Commented-out keys (`# targetNamespace: app`) are documented fields too, so
    they are returned with commented=True. Comment lines directly above a key
    become its `doc`. Capitalised words in comments (`# Default: x`, `# Danger:`)
    are prose, not fields. `in_list` marks keys inside a `- item`; `subtree` holds
    the field's own lines when it spans more than one.
    """
    kind = None
    fields = []
    stack = []  # (indent, key)
    pending = []  # comment lines awaiting the next key
    list_dash = None  # indent of the current list item's dash
    for offset, raw in enumerate(block["lines"]):
        line_no = block["start"] + 1 + offset
        if not raw.strip():
            pending = []
            continue
        km = _KIND_RE.match(raw)
        if km and kind is None:
            kind = km.group(1)
        m = _KEY_RE.match(raw)
        stripped = raw.strip()
        if m and m.group(2) and (not m.group(4)[0].islower() or m.group(4) in _PROSE_KEYS):
            m = None  # "# Default: default", "# default: 100%" and "# shortened:" are prose
        if stripped.startswith("#") and not m:
            pending.append(stripped.lstrip("# ").rstrip())
            continue
        if not m:
            continue
        indent, commented, dash, key, value = m.groups()
        # for a commented key the real indentation is the spacing after the '#'
        width = len(indent) + (max(0, len(commented.rstrip("\n")) - 2) if commented else 0)
        if list_dash is not None and width <= list_dash and not dash:
            list_dash = None
        in_list = list_dash is not None and (width > list_dash or bool(dash))
        if dash and list_dash is None:
            list_dash = width
            in_list = True
        while stack and stack[-1][0] >= width:
            stack.pop()
        path = ".".join([k for _, k in stack] + [key])
        fields.append({"path": path, "line": line_no, "commented": bool(commented),
                       "value": (value or "").strip(), "doc": " ".join(pending),
                       "width": width, "in_list": in_list})
        pending = []
        if not value or value.strip() in ("...",):
            stack.append((width, key))
    _add_subtrees(block, fields)
    return kind, fields


def _droppable(line, width):
    text = line.strip()
    if not text:
        return True
    if not text.startswith("#"):
        return False
    lead = len(line) - len(line.lstrip())
    inner = text[1:]
    extra = len(inner) - len(inner.lstrip())
    return lead + max(0, extra - 1) <= width


def _add_subtrees(block, fields):
    """Attach each field's own lines (up to the next field at the same or lower indent)."""
    lines = block["lines"]
    for i, f in enumerate(fields):
        start = f["line"] - block["start"] - 1
        end = len(lines)
        for g in fields[i + 1:]:
            if g["width"] <= f["width"]:
                end = g["line"] - block["start"] - 1
                break
        # trailing blank lines and comments not indented deeper than the field are the next field's doc
        while end > start + 1 and _droppable(lines[end - 1], f["width"]):
            end -= 1
        f["subtree"] = "\n".join(lines[start:end]) if end - start > 1 else ""


def _git(docs_dir, *args):
    try:
        return subprocess.run(["git", "-C", docs_dir] + list(args), capture_output=True, text=True,
                              timeout=30, check=True).stdout.strip()
    except Exception:
        return ""


def _meta(docs_dir, **extra):
    commit = _git(docs_dir, "log", "-1", "--format=%h|%cs|%s").split("|", 2)
    meta = {"indexed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "commit": commit[0] if len(commit) == 3 else "",
            "commit_date": commit[1] if len(commit) == 3 else "",
            "commit_subject": commit[2] if len(commit) == 3 else ""}
    meta.update(extra)
    return meta


def build_index(docs_dir=None, files=None):
    """Index the configured docs files. Pure function of the files on disk."""
    docs_dir = docs_dir or config.DOCS_DIR
    files = files or config.DOC_FILES
    index = {"docs_dir": docs_dir, "files": {}, "meta": _meta(docs_dir)}
    for name in files:
        path = os.path.join(docs_dir, "docs", name)
        if not os.path.isfile(path):
            continue
        lines = _read_lines(path)
        sections, blocks = parse_markdown(lines)
        yaml_blocks = []
        for b in blocks:
            if b["lang"] not in ("yaml", "yml"):
                continue
            kind, fields = parse_yaml_block(b)
            yaml_blocks.append({"kind": kind, "start": b["start"], "end": b["end"],
                                "fields": fields, "text": "\n".join(b["lines"])})
        index["files"][name] = {"sections": sections, "yaml": yaml_blocks,
                                "terms": parse_terms(lines)}
    return index


def save_index(index, path=None):
    path = path or config.INDEX_FILE
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(index, fh)
    os.replace(tmp, path)  # atomic: a crash never leaves a half-written index


def load_index(path=None):
    path = path or config.INDEX_FILE
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def refresh(docs_dir=None, url=None):
    """Clone or update the docs. Only called from an explicit user action.

    The index meta records what happened: how long it took, whether the docs
    changed, and the commit before and after.
    """
    docs_dir = docs_dir or config.DOCS_DIR
    url = url or config.DOCS_REPO_URL
    before = _git(docs_dir, "rev-parse", "--short", "HEAD") if os.path.isdir(docs_dir) else ""
    started = time.monotonic()
    if os.path.isdir(os.path.join(docs_dir, ".git")):
        cmd = ["git", "-C", docs_dir, "pull", "--ff-only", "--depth", "1"]
    else:
        os.makedirs(os.path.dirname(docs_dir), exist_ok=True)
        cmd = ["git", "clone", "--depth", "1", url, docs_dir]
    subprocess.run(cmd, check=True, timeout=config.GIT_TIMEOUT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    index = build_index(docs_dir)
    after = index["meta"]["commit"]
    index["meta"].update({"refreshed_at": index["meta"]["indexed_at"],
                          "seconds": round(time.monotonic() - started, 1),
                          "before": before, "changed": bool(before) and before != after})
    save_index(index)
    return index


def status_line(index, with_date=False):
    """One short line: which docs commit the answers come from. The header omits the date (it is in the hover)."""
    m = (index or {}).get("meta") or {}
    if not m.get("commit"):
        return "Docs: unknown version"
    return "Docs %s (%s)" % (m["commit"], m["commit_date"]) if with_date else "Docs %s" % m["commit"]


def refresh_message(index):
    m = index["meta"]
    state = ("updated %s → %s" % (m["before"], m["commit"])) if m.get("changed") else "already up to date"
    return "Docs refreshed in %.1fs: %s (%s, %s), %d files indexed." % (
        m["seconds"], state, m["commit"], m["commit_date"], len(index["files"]))


def cite(file, line):
    return f"{file}:{line}"
