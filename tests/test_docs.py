import os
import tempfile
import unittest

from fleetlens import docs

SAMPLE = """# GitRepo Resource

The GitRepo resource describes git repositories.
Second line of intro.

```yaml
kind: GitRepo
apiVersion: fleet.cattle.io/v1alpha1
metadata:
  name: my-repo
spec:
  repo: https://github.com/rancher/fleet-examples

  # Enforce all resources go to this target namespace.
  # targetNamespace: app1

  helm:
    # Chart name
    chart: foo
```

## Other

Text.
"""


class DocsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.makedirs(os.path.join(self.tmp.name, "docs"))
        with open(os.path.join(self.tmp.name, "docs", "ref-gitrepo.md"), "w") as fh:
            fh.write(SAMPLE)

    def tearDown(self):
        self.tmp.cleanup()

    def test_sections_and_intro(self):
        sections, blocks = docs.parse_markdown(SAMPLE.splitlines())
        self.assertEqual([s["title"] for s in sections], ["GitRepo Resource", "Other"])
        self.assertTrue(sections[0]["intro"].startswith("The GitRepo resource"))
        self.assertEqual(len(blocks), 1)

    def test_yaml_fields_lines_and_docs(self):
        idx = docs.build_index(self.tmp.name, ("ref-gitrepo.md",))
        block = idx["files"]["ref-gitrepo.md"]["yaml"][0]
        self.assertEqual(block["kind"], "GitRepo")
        by = {f["path"]: f for f in block["fields"]}
        self.assertEqual(by["spec.repo"]["line"], 12)
        self.assertFalse(by["spec.repo"]["commented"])
        tn = by["spec.targetNamespace"]
        self.assertTrue(tn["commented"])
        self.assertEqual(tn["doc"], "Enforce all resources go to this target namespace.")
        self.assertIn("spec.helm.chart", by)

    def test_line_numbers_point_at_the_key(self):
        lines = SAMPLE.splitlines()
        idx = docs.build_index(self.tmp.name, ("ref-gitrepo.md",))
        for f in idx["files"]["ref-gitrepo.md"]["yaml"][0]["fields"]:
            self.assertIn(f["path"].split(".")[-1], lines[f["line"] - 1])

    def test_missing_files_skipped_and_roundtrip(self):
        idx = docs.build_index(self.tmp.name, ("ref-gitrepo.md", "nope.md"))
        self.assertEqual(list(idx["files"]), ["ref-gitrepo.md"])
        path = os.path.join(self.tmp.name, "i.json")
        docs.save_index(idx, path)
        self.assertEqual(docs.load_index(path), idx)


if __name__ == "__main__":
    unittest.main()
