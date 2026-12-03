"""Check Fleet YAML against the real Fleet CRDs (openAPIV3Schema from rancher/fleet).

The CRD is fetched on an explicit refresh and cached as JSON. `validate` parses the
YAML with the strict subset reader and walks the schema: types, unknown fields
(with a "did you mean"), required fields, enums, int-or-string. What it cannot
check is reported, never silently passed. Not covered: `pattern`/`format`, CEL
rules, and server-side defaulting.
"""

import datetime
import difflib
import json
import os
import time

from . import config, gh, profile, yamlsubset

_META_KEYS = ("name", "generateName", "namespace", "labels", "annotations", "finalizers", "ownerReferences")


def _trim(sc):
    """Keep only what validation needs; descriptions are cut short."""
    out = {}
    for k, v in sc.items():
        if k == "description":
            out[k] = (v[:180] + "…") if len(v) > 180 else v
        elif k == "properties":
            out[k] = {pk: _trim(pv) for pk, pv in v.items()}
        elif k in ("items", "additionalProperties") and isinstance(v, dict):
            out[k] = _trim(v)
        elif k in ("type", "required", "enum", "nullable", "minItems", "x-kubernetes-int-or-string",
                   "x-kubernetes-preserve-unknown-fields", "additionalProperties"):
            out[k] = v
    return out


def extract(crd_docs):
    kinds = {}
    for doc in crd_docs:
        if not isinstance(doc, dict) or doc.get("kind") != "CustomResourceDefinition":
            continue
        names = doc["spec"]["names"]
        for key, kind in profile.CRD_KINDS.items():
            if names["kind"] != kind:
                continue
            ver = next(v for v in doc["spec"]["versions"] if v.get("served") and v.get("storage"))
            kinds[key] = {"kind": kind, "group": doc["spec"]["group"], "version": ver["name"],
                          "schema": _trim(ver["schema"]["openAPIV3Schema"])}
    return kinds


def build(text, ref, sha, seconds=0.0):
    kinds = extract(yamlsubset.loads_all(text))
    missing = [k for k in profile.CRD_KINDS if k not in kinds]
    if missing:
        raise ValueError("CRDs not found in file: " + ", ".join(missing))
    return {"meta": {"repo": profile.CRD_REPO, "ref": ref, "sha": sha, "seconds": round(seconds, 1),
                     "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")},
            "kinds": kinds}


def refresh(ref=None, path=None):
    ref = ref or profile.CRD_DEFAULT_REF
    started = time.monotonic()
    text = gh.file_raw(profile.CRD_REPO, profile.CRD_PATH, ref)
    sha = gh.commit_sha(profile.CRD_REPO, ref)
    data = build(text, ref, sha, time.monotonic() - started)
    path = path or config.CRD_FILE
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    os.replace(tmp, path)
    return data


def load(path=None):
    try:
        with open(path or config.CRD_FILE, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def label(crds):
    m = (crds or {}).get("meta")
    return "CRD %s@%s (%s)" % (m["repo"], m["ref"], m["sha"][:7]) if m else "CRD: not fetched"


# -- validation ---------------------------------------------------------------------------


def _tname(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, int):
        return "integer"
    if isinstance(v, float):
        return "number"
    if isinstance(v, str):
        return "string"
    return "array" if isinstance(v, list) else "object"


def _add(out, level, path, msg, schema=None):
    item = {"level": level, "path": path or "(root)", "message": msg}
    if schema and schema.get("description"):
        item["doc"] = schema["description"]
    out.append(item)


def check(v, sc, path, out):
    """Validate value `v` against schema `sc`, appending problems to `out`."""
    if v is None:
        if not sc.get("nullable"):
            _add(out, "warning", path, "value is empty (null); Kubernetes drops null fields", sc)
        return
    t = _tname(v)
    if sc.get("x-kubernetes-int-or-string"):
        if t not in ("integer", "string"):
            _add(out, "error", path, "must be an integer or a string, got %s" % t, sc)
        return
    want = sc.get("type")
    if want == "object":
        if t != "object":
            return _add(out, "error", path, "must be an object (map), got %s" % t, sc)
        props = sc.get("properties") or {}
        addl = sc.get("additionalProperties")
        free = sc.get("x-kubernetes-preserve-unknown-fields") or addl is True or (not props and addl is None)
        for req in sc.get("required") or []:
            if req not in v:
                _add(out, "error", path, "required field %r is missing" % req, props.get(req))
        for k, val in v.items():
            sub = "%s.%s" % (path, k) if path else str(k)
            if k in props:
                check(val, props[k], sub, out)
            elif isinstance(addl, dict):
                check(val, addl, sub, out)
            elif not free:
                near = difflib.get_close_matches(str(k), list(props), n=1, cutoff=0.6)
                _add(out, "error", sub, "unknown field %r%s" % (k, " (did you mean %r?)" % near[0] if near else ""), sc)
        return
    if want == "array":
        if t != "array":
            return _add(out, "error", path, "must be a list, got %s" % t, sc)
        if sc.get("minItems") and len(v) < sc["minItems"]:
            _add(out, "error", path, "needs at least %d item(s)" % sc["minItems"], sc)
        for i, item in enumerate(v):
            check(item, sc.get("items") or {}, "%s[%d]" % (path, i), out)
        return
    ok = {"string": t == "string", "boolean": t == "boolean", "integer": t == "integer",
          "number": t in ("integer", "number")}.get(want, True)
    if not ok:
        return _add(out, "error", path, "must be %s, got %s" % (want, t), sc)
    if sc.get("enum") and v not in sc["enum"]:
        _add(out, "error", path, "must be one of %s, got %r" % (", ".join(map(str, sc["enum"])), v), sc)


def _parse(text):
    if len(text.encode("utf-8")) > config.MAX_VALIDATE_BYTES:
        raise yamlsubset.YamlError("input too large to validate")
    return yamlsubset.loads(text)


def _result(out, crds, covers):
    errors = [i for i in out if i["level"] == "error"]
    return {"ok": not errors, "errors": errors, "warnings": [i for i in out if i["level"] == "warning"],
            "info": [i for i in out if i["level"] == "info"], "crd": label(crds),
            "ref": (crds or {}).get("meta"), "covers": covers}


def validate(key, text, crds, fleetyaml_known=()):
    """key: gitrepo | helmop | bundle | fleetyaml. Returns a JSON-able result."""
    if not crds:
        return {"ok": False, "errors": [{"level": "error", "path": "(crd)",
                "message": "Fleet CRDs not fetched yet: click Refresh docs & CRDs"}],
                "warnings": [], "info": [], "crd": label(None), "ref": None, "covers": ""}
    out = []
    try:
        obj = _parse(text)
    except yamlsubset.YamlError as exc:
        _add(out, "error", "(yaml)", "cannot read this YAML: %s" % exc)
        return _result(out, crds, "")
    if key == "fleetyaml":
        return _result(*_fleetyaml(obj, crds, fleetyaml_known, out))
    if key not in crds["kinds"]:
        _add(out, "error", "(kind)", "unknown kind %r" % key)
        return _result(out, crds, "")
    k = crds["kinds"][key]
    if not isinstance(obj, dict):
        _add(out, "error", "(root)", "a %s must be a YAML map" % k["kind"])
        return _result(out, crds, "")
    want_api = "%s/%s" % (k["group"], k["version"])
    if obj.get("apiVersion") != want_api:
        _add(out, "error", "apiVersion", "must be %r for %s, got %r" % (want_api, k["kind"], obj.get("apiVersion")))
    if obj.get("kind") != k["kind"]:
        _add(out, "error", "kind", "must be %r, got %r" % (k["kind"], obj.get("kind")))
    meta = obj.get("metadata")
    if not isinstance(meta, dict) or not (meta.get("name") or meta.get("generateName")):
        _add(out, "error", "metadata.name", "metadata.name (or generateName) is required")
    else:
        for mk in meta:
            if mk not in _META_KEYS:
                _add(out, "warning", "metadata.%s" % mk, "not a field the generator writes; check the Kubernetes ObjectMeta docs")
    for top in obj:
        if top not in ("apiVersion", "kind", "metadata", "spec"):
            _add(out, "error", top, "unknown top-level field %r (a %s has apiVersion, kind, metadata, spec)" % (top, k["kind"]))
    spec_schema = k["schema"]["properties"]["spec"]
    if "spec" in obj:
        check(obj["spec"], spec_schema, "spec", out)
    else:
        _add(out, "warning", "spec", "no spec: the resource would do nothing")
    return _result(out, crds, "all fields of %s (%s)" % (k["kind"], want_api))


def _fleetyaml(obj, crds, known, out):
    """fleet.yaml = BundleSpec + a few file-only keys. Check what the CRD can check, say the rest."""
    spec = crds["kinds"]["bundle"]["schema"]["properties"]["spec"]
    props = spec.get("properties", {})
    if not isinstance(obj, dict):
        _add(out, "error", "(root)", "fleet.yaml must be a YAML map")
        return out, crds, ""
    skipped = []
    for k, v in obj.items():
        target = profile.FLEETYAML_ALIASES.get(k, k)
        if target in props:
            check(v, props[target], k, out)
        elif k in known:
            skipped.append(k)
            _add(out, "info", k, "documented fleet.yaml key that is not part of the Bundle CRD; its value is not type-checked")
        else:
            near = difflib.get_close_matches(k, list(props) + list(known), n=1, cutoff=0.6)
            _add(out, "error", k, "unknown fleet.yaml key %r%s" % (k, " (did you mean %r?)" % near[0] if near else ""))
    covered = "keys that are part of the Bundle CRD spec; %d file-only key(s) checked by name only" % len(skipped)
    return out, crds, covered


def field_exists(key, path, crds, fleetyaml_known=()):
    """True/False if `path` exists in the CRD for `key`, None when the CRD cannot say."""
    if not crds:
        return None
    if key == "fleetyaml":
        segs = path.split(".")
        top = profile.FLEETYAML_ALIASES.get(segs[0], segs[0])
        sc = crds["kinds"]["bundle"]["schema"]["properties"]["spec"]
        if top not in sc.get("properties", {}):
            return None if segs[0] in fleetyaml_known else False
        segs = [top] + segs[1:]
        return _walk(sc, segs)
    if key not in crds["kinds"]:
        return None
    segs = path.split(".")
    if segs[0] == "metadata":
        return len(segs) == 1 or segs[1] in _META_KEYS
    if segs[0] != "spec":
        return False
    return _walk(crds["kinds"][key]["schema"]["properties"]["spec"], segs[1:])


def _walk(sc, segs):
    for i, seg in enumerate(segs):
        while sc.get("type") == "array":
            sc = sc.get("items") or {}
        props = sc.get("properties") or {}
        if seg in props:
            sc = props[seg]
        elif isinstance(sc.get("additionalProperties"), dict):
            sc = sc["additionalProperties"]
        else:
            return bool(sc.get("x-kubernetes-preserve-unknown-fields") or sc.get("additionalProperties") is True
                        or (sc.get("type") == "object" and not props and sc.get("additionalProperties") is None))
    return True
