import os
import unittest

from fleetlens import yamlsubset as y

REAL = os.path.join(os.path.dirname(__file__), "..", "docs-cache", "crds", "crds-main.yaml")


class YamlTest(unittest.TestCase):
    def test_maps_lists_scalars(self):
        doc = y.loads("""
apiVersion: fleet.cattle.io/v1alpha1
kind: GitRepo
metadata:
  name: my-repo   # trailing comment
spec:
  repo: https://github.com/rancher/fleet-examples
  paths:
  - simple
  - other/*
  pollingInterval: 15s
  disablePolling: false
  retries: 3
  ratio: 1.5
  empty:
  quoted: "a: b # not a comment"
  single: 'it''s'
  targets:
    - name: prod
      clusterSelector:
        matchLabels:
          env: prod
    - clusterGroup: g1
  flow: {a: 1, b: [x, "y z"]}
  none: {}
  nolist: []
""")
        s = doc["spec"]
        self.assertEqual(doc["metadata"]["name"], "my-repo")
        self.assertEqual(s["paths"], ["simple", "other/*"])
        self.assertIs(s["disablePolling"], False)
        self.assertEqual((s["retries"], s["ratio"]), (3, 1.5))
        self.assertIsNone(s["empty"])
        self.assertEqual(s["quoted"], "a: b # not a comment")
        self.assertEqual(s["single"], "it's")
        self.assertEqual(s["targets"][0]["clusterSelector"]["matchLabels"], {"env": "prod"})
        self.assertEqual(s["targets"][1], {"clusterGroup": "g1"})
        self.assertEqual(s["flow"], {"a": 1, "b": ["x", "y z"]})
        self.assertEqual((s["none"], s["nolist"]), ({}, []))

    def test_block_scalars_and_documents(self):
        docs = y.loads_all("---\na: |-\n  line one\n  line two\nb: >-\n  folded\n  text\nc: 1\n---\nx: 2\n")
        self.assertEqual(docs[0], {"a": "line one\nline two", "b": "folded text", "c": 1})
        self.assertEqual(docs[1], {"x": 2})

    def test_errors_are_explicit(self):
        for bad, frag in (("a: 1\na: 2\n", "duplicate"), ("a: &x 1\n", "anchors"), ("a:\n\tb: 1\n", "tabs"),
                          ("a: [1, 2\n", "unterminated"), ("a: 1\n  b: 2\n", "unexpected"),
                          ("a: 'open\n", "unterminated"), ("a: *ref\n", "anchors")):
            with self.assertRaises(y.YamlError, msg=bad) as cm:
                y.loads(bad)
            self.assertIn(frag, str(cm.exception), bad)

    @unittest.skipUnless(os.path.exists(REAL), "CRD file not fetched")
    def test_parses_the_real_fleet_crds(self):
        with open(REAL) as fh:
            docs = y.loads_all(fh.read())
        names = [d["metadata"]["name"] for d in docs]
        self.assertIn("gitrepos.fleet.cattle.io", names)
        self.assertIn("helmops.fleet.cattle.io", names)
        self.assertEqual(len(names), 14)


if __name__ == "__main__":
    unittest.main()
