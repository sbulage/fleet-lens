"""CLI: python -m fleetlens serve | issue <ref> [--json] | refresh | index"""

import json
import sys

from . import docs, gh
from .core import build_result


def _load_index():
    try:
        return docs.load_index()
    except FileNotFoundError:
        return docs.build_index()


def run_issue(ref, as_json=False, issue_data=None):
    index = _load_index()
    if issue_data is None:
        repo, number = gh.parse_ref(ref)
        issue_data = gh.fetch_issue(repo, number)
    result = build_result(index, issue_data)
    kind, current, comps, tabs = result["type"], result["preselected"], result["components"], result["tabs"]
    if as_json:
        print(json.dumps(result, indent=2))
        return result
    i = result["issue"]
    print("%s#%s  %s\n  type: %s (%s)\n" % (i["repo"], i["number"], i["title"], kind, result["type_reason"]))
    print("Components")
    for c in comps:
        print("  - %s (score %d, terms: %s)\n      %s [%s]" % (
            c["name"], c["score"], ", ".join(c["terms"]), c["description"], c["cite"] or "no cite"))
    for t in tabs:
        marked = [f for f in t["fields"] if f["relevant"]]
        print("\n%s YAML  [%s]%s" % (t["kind"], t["cite"], "  <- opens first" if t["kind"] == current else ""))
        for f in marked:
            print("  * %s  (%s)  %s" % (f["path"], f["cite"], f["doc"][:90]))
        if not marked:
            print("  (no field names from the issue found in this block)")
    return result


def main(argv):
    if len(argv) >= 2 and argv[0] == "issue":
        try:
            run_issue(argv[1], as_json="--json" in argv)
        except ValueError as exc:
            print("error:", exc, file=sys.stderr)
            return 2
    elif argv[:1] == ["serve"]:
        from . import server
        server.serve(*argv[1:2])
    elif argv[:1] == ["refresh"]:
        idx = docs.refresh()
        print("docs refreshed: %d files indexed" % len(idx["files"]))
    elif argv[:1] == ["index"]:
        docs.save_index(docs.build_index())
        print("index rebuilt")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
