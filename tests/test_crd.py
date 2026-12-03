import os
import unittest

from fleetlens import crd

REAL = os.path.join(os.path.dirname(__file__), "..", "docs-cache", "crds", "crds-main.yaml")

SCHEMA = {"type": "object", "properties": {"spec": {"type": "object", "required": ["repo"], "properties": {
    "repo": {"type": "string", "description": "Repo URL"},
    "retries": {"type": "integer"},
    "mode": {"type": "string", "enum": ["a", "b"]},
    "port": {"x-kubernetes-int-or-string": True},
    "paths": {"type": "array", "items": {"type": "string"}},
    "labels": {"type": "object", "additionalProperties": {"type": "string"}},
    "free": {"type": "object", "x-kubernetes-preserve-unknown-fields": True},
    "targets": {"type": "array", "items": {"type": "object", "properties": {"name": {"type": "string"}}}},
}}}}
CRDS = {"meta": {"repo": "rancher/fleet", "ref": "main", "sha": "abcdef1234"},
        "kinds": {"gitrepo": {"kind": "GitRepo", "group": "fleet.cattle.io", "version": "v1alpha1", "schema": SCHEMA},
                  "bundle": {"kind": "Bundle", "group": "fleet.cattle.io", "version": "v1alpha1", "schema": SCHEMA}}}
HEAD = "apiVersion: fleet.cattle.io/v1alpha1\nkind: GitRepo\nmetadata:\n  name: x\nspec:\n"


def run(spec, head=HEAD):
    r = crd.validate("gitrepo", head + spec, CRDS)
    return r, {(e["path"], e["message"].split(" (")[0]) for e in r["errors"]}


class CrdTest(unittest.TestCase):
    def test_valid(self):
        r, errs = run("  repo: https://x\n  retries: 2\n  mode: a\n  port: 80\n  paths:\n  - p\n  labels:\n    a: b\n  free:\n    anything: [1, 2]\n")
        self.assertTrue(r["ok"], r["errors"])
        self.assertIn("abcdef1", r["crd"])

    def test_problems(self):
        r, errs = run("  retires: 2\n  mode: z\n  retries: two\n  paths: p\n  labels:\n    a: 1\n  port: [1]\n  targets:\n  - nam: x\n")
        self.assertIn(("spec", "required field 'repo' is missing"), errs)
        self.assertIn(("spec.retires", "unknown field 'retires'"), errs)
        self.assertIn(("spec.mode", "must be one of a, b, got 'z'"), errs)
        self.assertIn(("spec.retries", "must be integer, got string"), errs)
        self.assertIn(("spec.paths", "must be a list, got string"), errs)
        self.assertIn(("spec.labels.a", "must be string, got integer"), errs)
        self.assertIn(("spec.port", "must be an integer or a string, got array"), errs)
        self.assertIn(("spec.targets[0].nam", "unknown field 'nam'"), errs)
        self.assertTrue(any("did you mean 'retries'" in e["message"] for e in r["errors"]))
        self.assertTrue(any(e.get("doc") == "Repo URL" for e in r["errors"]))

    def test_header_and_unreadable_yaml(self):
        r, errs = run("  repo: x\n", head="apiVersion: v1\nkind: Bundle\nmetadata: {}\nstatus: {}\nspec:\n")
        paths = {p for p, _ in errs}
        self.assertTrue({"apiVersion", "kind", "metadata.name", "status"} <= paths)
        r = crd.validate("gitrepo", "a: &x 1", CRDS)
        self.assertFalse(r["ok"])
        self.assertIn("cannot read this YAML", r["errors"][0]["message"])
        self.assertFalse(crd.validate("gitrepo", "x: 1", None)["ok"])

    def test_fleetyaml_alias_and_file_only_keys(self):
        r = crd.validate("fleetyaml", "name: foo\ntargets:\n- nam: x\nrepo: ok\nbogus: 1\n", CRDS, fleetyaml_known={"name"})
        paths = {e["path"] for e in r["errors"]}
        self.assertEqual(paths, {"targets[0].nam", "bogus"})
        self.assertEqual([i["path"] for i in r["info"]], ["name"])
        r = crd.validate("fleetyaml", "targetCustomizations:\n- nam: x\n", CRDS)
        self.assertEqual([e["path"] for e in r["errors"]], ["targetCustomizations[0].nam"])

    def test_field_exists(self):
        self.assertTrue(crd.field_exists("gitrepo", "spec.repo", CRDS))
        self.assertTrue(crd.field_exists("gitrepo", "spec.labels.anything", CRDS))
        self.assertTrue(crd.field_exists("gitrepo", "spec.targets.name", CRDS))
        self.assertFalse(crd.field_exists("gitrepo", "spec.nope", CRDS))
        self.assertTrue(crd.field_exists("gitrepo", "metadata.name", CRDS))
        self.assertIsNone(crd.field_exists("fleetyaml", "name", CRDS, {"name"}))
        self.assertFalse(crd.field_exists("fleetyaml", "name", CRDS, set()))

    @unittest.skipUnless(os.path.exists(REAL), "CRD file not fetched")
    def test_real_fleet_crds(self):
        with open(REAL) as fh:
            data = crd.build(fh.read(), "main", "local")
        self.assertEqual(set(data["kinds"]), {"gitrepo", "helmop", "bundle"})
        ok = "apiVersion: fleet.cattle.io/v1alpha1\nkind: GitRepo\nmetadata:\n  name: a\nspec:\n  repo: https://x\n  paths:\n  - p\n"
        self.assertTrue(crd.validate("gitrepo", ok, data)["ok"])
        bad = crd.validate("gitrepo", ok + "  pollingInterval: 5\n  targetNamspace: x\n", data)
        self.assertEqual({e["path"] for e in bad["errors"]}, {"spec.pollingInterval", "spec.targetNamspace"})
        self.assertTrue(crd.field_exists("bundle", "spec.helm.chart", data))
        self.assertFalse(crd.field_exists("gitrepo", "spec.helm.chart", data))


if __name__ == "__main__":
    unittest.main()
