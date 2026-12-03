import os
import tempfile
import unittest

from fleetlens import docs, history


class HistoryTest(unittest.TestCase):
    def test_order_dedupe_cap_and_bad_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "h.json")
            self.assertEqual(history.load(path), [])
            for n in range(1, 30):
                history.add("rancher/fleet", n, "t%d" % n, "bug", path)
            history.add("rancher/fleet", 5, "again", "enhancement", path)
            items = history.load(path)
            self.assertEqual(len(items), 20)
            self.assertEqual((items[0]["number"], items[0]["type"]), (5, "enhancement"))
            self.assertEqual(sum(1 for i in items if i["number"] == 5), 1)
            with open(path, "w") as fh:
                fh.write("{not json")
            self.assertEqual(history.load(path), [])


class DocsStatusTest(unittest.TestCase):
    def test_messages(self):
        idx = {"files": {"a": 1}, "meta": {"commit": "abc1234", "commit_date": "2026-03-24", "before": "9999999",
                                            "changed": True, "seconds": 3.24, "refreshed_at": "2026-12-02T19:00:00+00:00"}}
        self.assertIn("updated 9999999 → abc1234", docs.refresh_message(idx))
        self.assertIn("3.2s", docs.refresh_message(idx))
        idx["meta"]["changed"] = False
        self.assertIn("already up to date", docs.refresh_message(idx))
        self.assertEqual(docs.status_line(idx), "Docs abc1234")  # no date on the bar
        self.assertEqual(docs.status_line(idx, True), "Docs abc1234 (2026-03-24)")
        self.assertEqual(docs.status_line({}), "Docs: unknown version")


if __name__ == "__main__":
    unittest.main()
