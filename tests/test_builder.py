import unittest

from fleetlens import builder, docs

DOC = """# GitRepo Resource

```yaml
kind: GitRepo
apiVersion: fleet.cattle.io/v1alpha1
metadata:
  name: my-repo
spec:
  repo: https://github.com/rancher/fleet-examples

  # Default: prose, not a field
  # Example:
  # paths:
  # - single
  paths:
  - simple

  # Enforce namespace.
  # targetNamespace: app1

  helm:
    chart: foo

  # Labels
  labels:
    key: value

  # Target clusters
  # targets:
  #   - name: prod
  #     clusterSelector: {}

  # Where to deploy. It can be several clusters. If empty, the default group is used.
  #
  # where: ...
```
"""


class BuilderTest(unittest.TestCase):
    def setUp(self):
        import os, tempfile
        self.tmp = tempfile.TemporaryDirectory()
        os.makedirs(os.path.join(self.tmp.name, "docs"))
        with open(os.path.join(self.tmp.name, "docs", "ref-gitrepo.md"), "w") as fh:
            fh.write(DOC)
        self.index = docs.build_index(self.tmp.name, ("ref-gitrepo.md",))
        self.data = builder.get(self.index, "gitrepo")
        self.by = {f["path"]: f for f in self.data["fields"]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_header_comes_from_docs(self):
        self.assertEqual(self.data["header"], ["apiVersion: fleet.cattle.io/v1alpha1", "kind: GitRepo"])

    def test_no_prose_fields_and_no_header_fields(self):
        paths = set(self.by)
        self.assertFalse(any(p.split(".")[-1][0].isupper() for p in paths))
        self.assertNotIn("kind", paths)
        self.assertNotIn("apiVersion", paths)
        self.assertNotIn("metadata", paths)

    def test_scalar_block_and_dedupe(self):
        self.assertEqual(self.by["spec.repo"]["type"], "scalar")
        self.assertEqual(self.by["spec.targetNamespace"]["value"], "app1")
        self.assertTrue(self.by["spec.targetNamespace"]["optional"])
        self.assertEqual(self.by["spec.paths"]["type"], "block")
        self.assertEqual(self.by["spec.paths"]["value"], "paths:\n- simple")
        self.assertEqual(sum(1 for f in self.data["fields"] if f["path"] == "spec.paths"), 1)
        self.assertNotIn("spec.helm", self.by)       # group header
        self.assertIn("spec.helm.chart", self.by)

    def test_commented_list_block_is_uncommented(self):
        self.assertEqual(self.by["spec.targets"]["type"], "block")
        self.assertEqual(self.by["spec.targets"]["value"], "targets:\n  - name: prod\n    clusterSelector: {}")
        self.assertNotIn("spec.targets.name", self.by)  # list item keys never become fields

    def test_placeholder_map_is_one_block(self):
        self.assertEqual(self.by["spec.labels"]["type"], "block")
        self.assertEqual(self.by["spec.labels"]["value"], "labels:\n  key: value")
        self.assertNotIn("spec.labels.key", self.by)

    def test_crd_flag_and_hint(self):
        from tests.test_crd import CRDS
        data = builder.get(self.index, "gitrepo", CRDS)
        by = {f["path"]: f for f in data["fields"]}
        self.assertIs(by["spec.repo"]["crd"], True)
        self.assertIs(by["spec.targets"]["crd"], True)
        self.assertEqual(by["spec.targets"]["hint"], "")  # it has a full example, no hint needed
        self.assertEqual(by["spec.where"]["hint"], "(Where to deploy. If empty, the default group is used.)")
        self.assertEqual(by["spec.repo"]["hint"], "")
        self.assertIn("abcdef1", data["crd"])
        self.assertIsNone(builder.get(self.index, "gitrepo")["fields"][0]["crd"])

    def test_prefill_maps_into_blocks(self):
        self.assertEqual(builder.prefill(self.data, ["spec.targets.name", "spec.repo", "nope"]),
                         ["spec.targets", "spec.repo"])


if __name__ == "__main__":
    unittest.main()


class BundlesListTest(unittest.TestCase):
    def test_bundles_is_one_list_block_not_a_map(self):
        fields = builder._fold_list_groups([
            {"path": "spec.bundles.base", "line": 5, "cite": "x:5", "doc": "d", "optional": True, "crd": None, "hint": "", "type": "scalar", "value": "a/b"},
            {"path": "spec.bundles.options", "line": 6, "cite": "x:6", "doc": "", "optional": True, "crd": None, "hint": "", "type": "scalar", "value": "a/fleet.yaml (optional)"},
        ], "x")
        self.assertEqual([(f["path"], f["type"], f["value"]) for f in fields],
                         [("spec.bundles", "block", "bundles:\n- base: a/b\n  options: a/fleet.yaml")])
