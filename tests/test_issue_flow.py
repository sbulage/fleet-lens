import unittest

from fleetlens import components, gh, issue, yamlgen

INDEX = {"files": {
    "concepts.md": {"sections": [], "yaml": [], "terms": {
        "Bundle": {"line": 34, "text": "Fundamental deployment unit."}}},
    "ref-gitrepo.md": {"sections": [{"level": 1, "title": "GitRepo Resource", "line": 1, "end": 20,
                                      "intro": "Describes git repositories."}],
                       "yaml": [{"kind": "GitRepo", "start": 5, "end": 15, "text": "kind: GitRepo",
                                 "fields": [
                                     {"path": "metadata.name", "line": 9, "commented": False, "value": "x", "doc": ""},
                                     {"path": "spec.targetNamespace", "line": 12, "commented": True, "value": "a", "doc": "doc"}]}],
                       "terms": {}},
}}


class RefTest(unittest.TestCase):
    def test_valid_refs(self):
        self.assertEqual(gh.parse_ref("1234"), ("rancher/fleet", 1234))
        self.assertEqual(gh.parse_ref("#12"), ("rancher/fleet", 12))
        self.assertEqual(gh.parse_ref("rancher/fleet#5"), ("rancher/fleet", 5))
        self.assertEqual(gh.parse_ref("https://github.com/rancher/fleet/issues/77#issuecomment-1"),
                         ("rancher/fleet", 77))

    def test_rejected_refs(self):
        for bad in ("", "abc", "evil/repo#1", "rancher/fleet#1; rm -rf /", "-1", "12345678",
                    "https://evil.com/rancher/fleet/issues/1", "$(id)"):
            with self.assertRaises(ValueError, msg=bad):
                gh.parse_ref(bad)


class ClassifyTest(unittest.TestCase):
    def test_labels_win(self):
        self.assertEqual(issue.classify({"labels": ["kind/bug"], "title": "Add support"})[0], "bug")
        self.assertEqual(issue.classify({"labels": ["kind/enhancement"], "title": "crash"})[0], "enhancement")

    def test_title_fallback_and_unknown(self):
        self.assertEqual(issue.classify({"labels": [], "title": "Controller panic on start"})[0], "bug")
        self.assertEqual(issue.classify({"labels": [], "title": "Add option to GitRepo"})[0], "enhancement")
        self.assertEqual(issue.classify({"labels": [], "title": "Caching cleanup"})[0], "unknown")


class ComponentsYamlTest(unittest.TestCase):
    ISSUE = {"title": "GitRepo targetNamespace ignored", "body": "bundle fails"}

    def test_match_cites_docs_or_says_missing(self):
        found = {c["name"]: c for c in components.match(self.ISSUE, INDEX)}
        self.assertEqual(found["GitRepo"]["cite"], "ref-gitrepo.md:1")
        self.assertEqual(found["Bundle"]["cite"], "concepts.md:34")
        self.assertIn("namespace", found["Namespaces / Restrictions"]["terms"])
        self.assertEqual(components.match({"title": "zzz", "body": ""}, INDEX), [])

    def test_missing_doc_is_not_invented(self):
        found = {c["name"]: c for c in components.match({"title": "downstream cluster", "body": ""}, INDEX)}
        self.assertEqual(found["Cluster"]["description"], "not found in docs")
        self.assertIsNone(found["Cluster"]["cite"])

    def test_yaml_relevance_skips_generic_fields(self):
        sk = yamlgen.skeleton(INDEX, "GitRepo", "GitRepo", "ref-gitrepo.md", self.ISSUE)
        rel = {f["path"] for f in sk["fields"] if f["relevant"]}
        self.assertEqual(rel, {"spec.targetNamespace"})
        self.assertEqual(sk["cite"], "ref-gitrepo.md:5-15")

    def test_marks_only_on_mentioned_components(self):
        issue = {"title": "targetNamespace is ignored", "body": ""}  # mentions no GitRepo keyword
        tabs = yamlgen.all_tabs(INDEX, issue, components.match(issue, INDEX))
        self.assertFalse(any(f["relevant"] for t in tabs for f in t["fields"]))
        tabs = yamlgen.all_tabs(INDEX, self.ISSUE, components.match(self.ISSUE, INDEX))
        self.assertTrue(any(f["relevant"] for f in tabs[0]["fields"]))

    def test_preselect(self):
        tabs = yamlgen.all_tabs(INDEX, self.ISSUE)
        comps = components.match(self.ISSUE, INDEX)
        self.assertEqual(yamlgen.preselect(tabs, comps), "GitRepo")


if __name__ == "__main__":
    unittest.main()
