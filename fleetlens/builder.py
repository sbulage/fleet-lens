"""Data for the drag-and-drop builder: the documented fields of one resource, from the docs index.

Nothing here is invented: field names, example values, doc comments, list/block
examples and the apiVersion/kind header all come from the indexed docs.
"""

import re

from . import crd as crdmod
from . import profile

_UNCOMMENT = re.compile(r"^(\s*)# ?")


def _dedent(lines):
    body = [ln for ln in lines if ln.strip()]
    if not body:
        return []
    cut = min(len(ln) - len(ln.lstrip()) for ln in body)
    return [ln[cut:] if ln.strip() else "" for ln in lines]


def _block_text(f):
    lines = f["subtree"].split("\n") if f["subtree"] else []
    if f["commented"]:
        lines = [_UNCOMMENT.sub(r"\1", ln, count=1) for ln in lines]
    return "\n".join(_dedent(lines))


def _hint(doc):
    """A short plain-language meaning in brackets, from the docs comment (first sentence + any 'If empty' one)."""
    sentences = [x.strip() for x in re.split(r"(?<=[.!?])\s+", doc or "") if x.strip()]
    if not sentences:
        return ""
    picked = [sentences[0]] + [x for x in sentences[1:] if x.lower().startswith(("if empty", "if not", "default"))][:1]
    text = " ".join(picked)
    return "(%s)" % (text if len(text) <= 220 else text[:217].rstrip() + "…")


def fleetyaml_keys(index):
    blocks = [b for b in index["files"].get("ref-fleet-yaml.md", {}).get("yaml", [])]
    return {f["path"].split(".")[0] for b in blocks for f in b["fields"]}


def get(index, key, crds=None):
    """Palette data for builder `key` ('gitrepo' | 'fleetyaml'), or None when the docs lack it."""
    for k, label, file, kind, start in profile.BUILDERS:
        if k == key:
            break
    else:
        return None
    blocks = [b for b in index["files"].get(file, {}).get("yaml", []) if b["kind"] == kind]
    if not blocks:
        return None
    block = max(blocks, key=lambda b: len(b["fields"]))
    raw = block["fields"]

    by_value = {f["path"]: f["value"] for f in raw if not f["commented"]}
    header = []
    if kind:
        header = ["apiVersion: %s" % by_value.get("apiVersion", ""), "kind: %s" % kind]

    # one entry per path; the real (uncommented) field beats a commented example of it
    chosen = {}
    for f in raw:
        cur = chosen.get(f["path"])
        if cur is None or (cur["commented"] and not f["commented"]):
            chosen[f["path"]] = f
    fields = []
    known = fleetyaml_keys(index)
    placeholder_kids = set()
    for f in chosen.values():
        if f["path"].split(".")[-1] == "key" and "." in f["path"]:
            placeholder_kids.add(f["path"].rsplit(".", 1)[0])
    for f in chosen.values():
        if f["path"].rsplit(".", 1)[0] in placeholder_kids and f["path"].endswith(".key"):
            continue  # the `key: value` child is folded into its parent's block
        if f["in_list"] or f["path"].split(".")[0] in profile.BUILDER_HEADER_FIELDS and f["path"] not in (
                "metadata.name", "metadata.namespace"):
            continue
        children = [g for g in raw if g["path"].startswith(f["path"] + ".")]
        plain = [g for g in children if not g["in_list"]]
        # a map the docs show as `key: value` placeholders (labels, annotations...) is one editable block
        placeholder = bool(plain) and all(g["path"].split(".")[-1] == "key" for g in plain)
        if plain and not placeholder:
            continue  # a group header: its own children are the selectable fields
        value = f["value"] if f["value"] != "..." else ""
        is_block = placeholder or bool(children) or f["value"] == "..." or bool(re.search(r"^\s*-\s", f["subtree"] or "", re.M))
        text = _block_text(f) if is_block and f["subtree"] else ""
        fields.append({"path": f["path"], "line": f["line"], "cite": "%s:%d" % (file, f["line"]),
                       "doc": f["doc"], "optional": f["commented"],
                       "crd": crdmod.field_exists(key, f["path"], crds, known) if crds else None,
                       "hint": _hint(f["doc"]) if (is_block and not (f["subtree"] or "").strip()) else "",
                       "type": "block" if is_block else "scalar",
                       "value": text if is_block else value})
    fields = _fold_list_groups(fields, file)
    fields.sort(key=lambda x: x["line"])
    # commented example lines of a field that also exists for real sort by the real line
    return {"key": key, "label": label, "file": file, "header": header, "crd": crdmod.label(crds),
            "start": [p for p in start if any(x["path"] == p for x in fields)],
            "fields": fields}


def _fold_list_groups(fields, file):
    """Replace the scalar children of a list-typed group by one block field holding a YAML list."""
    for group in profile.BUILDER_LIST_GROUPS:
        kids = [f for f in fields if f["path"].startswith(group + ".")]
        if not kids:
            continue
        first = kids[0]
        lines = [group.rsplit(".", 1)[1] + ":"]
        for i, k in enumerate(kids):
            leaf = k["path"][len(group) + 1:]
            val = re.sub(r"\s*\((optional)\)\s*$", "", k["value"])
            lines.append("%s%s: %s" % ("- " if i == 0 else "  ", leaf, val))
        fields = [f for f in fields if f not in kids]
        fields.append({"path": group, "line": first["line"], "cite": first["cite"], "doc": first["doc"],
                       "optional": first["optional"], "crd": first["crd"], "hint": "", "type": "block",
                       "value": "\n".join(lines)})
    return fields


def prefill(data, relevant_paths):
    """Palette paths to preselect for an issue: exact matches, or the block that contains the path."""
    picked = []
    for rp in relevant_paths:
        for f in data["fields"]:
            if rp == f["path"] or rp.startswith(f["path"] + "."):
                if f["path"] not in picked:
                    picked.append(f["path"])
    return picked
