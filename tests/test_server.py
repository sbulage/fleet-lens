import http.client
import os
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer

from fleetlens import config, server
from fleetlens import docs
from tests.test_builder import DOC
from tests.test_issue_flow import INDEX

ISSUE = {"number": 7, "repo": "rancher/fleet", "title": "GitRepo <script>alert(1)</script> targetNamespace",
         "body": "bundle", "labels": ["kind/enhancement"], "url": "https://github.com/rancher/fleet/issues/7"}


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        config.HISTORY_FILE = os.path.join(cls.tmp.name, "history.json")
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.port = cls.httpd.server_address[1]
        server.STATE["port"] = cls.port
        server.STATE["fetch"] = lambda repo, n: dict(ISSUE)
        os.makedirs(os.path.join(cls.tmp.name, "docs"))
        with open(os.path.join(cls.tmp.name, "docs", "ref-gitrepo.md"), "w") as fh:
            fh.write(DOC)
        built = docs.build_index(cls.tmp.name, ("ref-gitrepo.md",))
        merged = {"files": dict(INDEX["files"], **built["files"]), "meta": {}}
        server._index = lambda: merged
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def req(self, method, path, body=None, headers=None, host=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        h = {"Host": host or "127.0.0.1:%d" % self.port}
        h.update(headers or {})
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read().decode()
        c.close()
        return r, data

    def test_binds_loopback_only(self):
        self.assertEqual(self.httpd.server_address[0], "127.0.0.1")

    def test_security_headers_and_static(self):
        r, _ = self.req("GET", "/")
        self.assertEqual(r.status, 200)
        self.assertIn("default-src 'none'", r.getheader("Content-Security-Policy"))
        self.assertEqual(r.getheader("X-Frame-Options"), "DENY")
        self.assertEqual(r.getheader("X-Content-Type-Options"), "nosniff")
        # same-origin, not no-referrer: Chrome sends "Origin: null" on form POSTs under no-referrer,
        # which the origin check rightly rejects (this broke every button in a real browser)
        self.assertEqual(r.getheader("Referrer-Policy"), "same-origin")
        r, body = self.req("GET", "/static/app.css")
        self.assertEqual(r.getheader("Content-Type"), "text/css; charset=utf-8")

    def test_bad_host_rejected(self):
        r, _ = self.req("GET", "/", host="evil.example:80")
        self.assertEqual(r.status, 403)

    def test_issue_page_escapes_and_renders(self):
        r, body = self.req("GET", "/issue?ref=7")
        self.assertEqual(r.status, 200)
        self.assertNotIn("<script>alert(1)", body)
        self.assertIn("&lt;script&gt;alert(1)", body)
        self.assertIn("Create with AI", body)  # enhancement label
        r, body = self.req("GET", "/issue?ref=7&type=bug")
        self.assertNotIn("Create with AI", body)  # toggle to bug hides it

    def test_recent_sidebar_and_docs_status(self):
        self.req("GET", "/issue?ref=7")
        r, body = self.req("GET", "/")
        self.assertIn('id="sidebar"', body)
        self.assertIn("rancher/fleet#7", body.replace("%23", "#").replace("%2F", "/"))
        self.assertIn("&lt;script&gt;", body)  # history titles are escaped too
        self.assertNotIn("<script>alert", body)
        self.assertIn('id="docs-status"', body)

    def test_builder_page_and_prefill(self):
        r, body = self.req("GET", "/builder?kind=gitrepo")
        self.assertEqual(r.status, 200)
        self.assertIn('id="builder-data"', body)
        self.assertEqual(body.count("<script"), 4)  # theme.js, app.js, builder.js, the JSON data block
        self.assertIn("/static/builder.js", body)
        r, body = self.req("GET", "/builder?kind=gitrepo&from=7")
        self.assertEqual(r.status, 200)
        self.assertIn("spec.targetNamespace", body)  # issue 7 mentions targetNamespace -> prefilled
        self.assertIn('"prefill": ["spec.targetNamespace"]', body)
        r, _ = self.req("GET", "/builder?kind=nope")
        self.assertEqual(r.status, 404)
        r, _ = self.req("GET", "/builder?kind=gitrepo&from=evil/x%231")
        self.assertEqual(r.status, 400)
        r, js = self.req("GET", "/static/builder.js")
        self.assertEqual(r.getheader("Content-Type"), "text/javascript; charset=utf-8")

    def test_validate_endpoint(self):
        from tests.test_crd import CRDS
        server.STATE["crds"], server.STATE["crds_mtime"] = CRDS, "fake"
        orig = os.path.getmtime
        server.os.path.getmtime = lambda p: "fake" if p == config.CRD_FILE else orig(p)
        try:
            form = {"Content-Type": "application/x-www-form-urlencoded"}
            from urllib.parse import urlencode
            good = "apiVersion: fleet.cattle.io/v1alpha1\nkind: GitRepo\nmetadata:\n  name: a\nspec:\n  repo: x\n"
            r, body = self.req("POST", "/validate", urlencode({"csrf": server.STATE["csrf"], "kind": "gitrepo", "yaml": good}), form)
            self.assertEqual(r.status, 200)
            self.assertEqual(r.getheader("Content-Type"), "application/json")
            self.assertTrue(__import__("json").loads(body)["ok"])
            bad = good + "  retires: 1\n"
            r, body = self.req("POST", "/validate", urlencode({"csrf": server.STATE["csrf"], "kind": "gitrepo", "yaml": bad}), form)
            self.assertFalse(__import__("json").loads(body)["ok"])
            r, _ = self.req("POST", "/validate", urlencode({"csrf": server.STATE["csrf"], "kind": "x", "yaml": good}), form)
            self.assertEqual(r.status, 400)
            r, _ = self.req("POST", "/validate", urlencode({"csrf": "no", "kind": "gitrepo", "yaml": good}), form)
            self.assertEqual(r.status, 403)
        finally:
            server.os.path.getmtime = orig

    def test_restart_needs_csrf_and_calls_hook(self):
        calls = []
        server.STATE["on_restart"] = lambda: calls.append(1)
        form = {"Content-Type": "application/x-www-form-urlencoded"}
        try:
            r, _ = self.req("POST", "/server/restart", "csrf=wrong", form)
            self.assertEqual((r.status, calls), (403, []))
            r, body = self.req("POST", "/server/restart", "csrf=" + server.STATE["csrf"], form)
            self.assertEqual((r.status, calls), (200, [1]))
            self.assertIn('data-restarting="1"', body)
        finally:
            server.STATE["on_restart"] = None

    def test_header_buttons(self):
        r, body = self.req("GET", "/")
        self.assertIn('id="restart-btn" class="danger"', body)
        self.assertIn("Refresh docs &amp; CRDs", body)
        self.assertIn('name="csrf" content="', body)
        self.assertIn("Click to pull the docs and the CRDs again.", body)

    def _ai_setup(self):
        from fleetlens import ai
        home = os.path.join(self.tmp.name, "home")
        os.makedirs(os.path.join(home, "proj"), exist_ok=True)
        fake = os.path.join(self.tmp.name, "fakeclaude")
        with open(fake, "w") as fh:
            fh.write('#!/bin/sh\npwd > "%s/ai.cwd"\ncat > "%s/ai.stdin"\necho "analysis for you"\n' % (self.tmp.name, self.tmp.name))
        os.chmod(fake, 0o755)
        saved = (ai.HOME, config.CLAUDE_BIN, config.AI_AUDIT_FILE)
        ai.HOME, config.CLAUDE_BIN = os.path.realpath(home), fake
        config.AI_AUDIT_FILE = os.path.join(self.tmp.name, "audit.log")
        self.addCleanup(lambda: (setattr(ai, "HOME", saved[0]), setattr(config, "CLAUDE_BIN", saved[1]),
                                 setattr(config, "AI_AUDIT_FILE", saved[2])))
        return os.path.realpath(os.path.join(home, "proj"))

    def _post(self, path, **kw):
        from urllib.parse import urlencode
        kw.setdefault("csrf", server.STATE["csrf"])
        r, body = self.req("POST", path, urlencode(kw), {"Content-Type": "application/x-www-form-urlencoded"})
        try:
            return r.status, __import__("json").loads(body)
        except ValueError:
            return r.status, {"raw": body}

    def test_ai_prepare_and_run_flow(self):
        proj = self._ai_setup()
        self.assertEqual(self._post("/ai/prepare", csrf="bad", ref="7", folder=proj, mode="ro")[0], 403)
        st, j = self._post("/ai/prepare", ref="7", folder=os.path.dirname(proj), mode="ro")  # the home itself
        self.assertEqual(st, 400)
        self.assertIn("too broad", j["error"])
        self.assertEqual(self._post("/ai/prepare", ref="7", folder=proj, mode="sudo")[0], 400)
        self.assertEqual(self._post("/ai/prepare", ref="7", folder=proj, mode="ro", model="x; y")[0], 400)
        self.assertEqual(self._post("/ai/prepare", ref="evil/x#1", folder=proj, mode="ro")[0], 400)
        st, j = self._post("/ai/prepare", ref="7", folder=proj, mode="ro", model="haiku")
        self.assertEqual(st, 200)
        self.assertEqual(j["folder"], proj)
        self.assertIn("Read(./**)", j["command"])
        self.assertNotIn("Bash", j["command"])
        self.assertIn("UNTRUSTED", j["prompt"])
        # nothing ran yet
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "ai.cwd")))
        st, out = self._post("/ai/run", consent=j["consent"])
        self.assertEqual(st, 200)
        self.assertTrue(out["ok"])
        self.assertEqual(out["output"].strip(), "analysis for you")
        with open(os.path.join(self.tmp.name, "ai.cwd")) as fh:
            self.assertEqual(fh.read().strip(), proj)
        with open(os.path.join(self.tmp.name, "ai.stdin")) as fh:
            self.assertEqual(fh.read(), j["prompt"])      # exactly what was reviewed
        with open(config.AI_AUDIT_FILE) as fh:
            line = fh.read()
        self.assertIn("ref=rancher/fleet#7", line)
        self.assertIn("mode=read-only", line)
        self.assertEqual(self._post("/ai/run", consent=j["consent"])[0], 400)  # single use
        self.assertEqual(self._post("/ai/run", consent="made-up")[0], 400)

    def test_ai_run_is_one_at_a_time(self):
        proj = self._ai_setup()
        _st, j = self._post("/ai/prepare", ref="7", folder=proj, mode="rw")
        self.assertIn("Edit(./**)", j["command"])
        server.STATE["ai_lock"].acquire()
        try:
            self.assertEqual(self._post("/ai/run", consent=j["consent"])[0], 409)
        finally:
            server.STATE["ai_lock"].release()

    def test_issue_page_has_ai_dialog_only_for_enhancements(self):
        r, body = self.req("GET", "/issue?ref=7")
        self.assertIn('id="ai-dialog"', body)
        self.assertIn("/static/ai.js", body)
        r, body = self.req("GET", "/issue?ref=7&type=bug")
        self.assertNotIn('id="ai-dialog"', body)

    def test_no_inline_styles_anywhere(self):
        # the CSP has no 'unsafe-inline': a style="" attribute would be silently ignored by the browser
        for path in ("/", "/issue?ref=7", "/builder?kind=gitrepo", "/builder?kind=gitrepo&from=7"):
            _r, body = self.req("GET", path)
            self.assertNotIn(' style="', body, path)
        _r, js = self.req("GET", "/static/builder.js")
        _r, aijs = self.req("GET", "/static/ai.js")
        self.assertNotIn(".style.", js + aijs)

    def test_theme_picker_and_sync_string(self):
        orig = server._crds
        server._crds = lambda: None            # no CRD cache: nothing has been synced
        try:
            r, body = self.req("GET", "/")
            self.assertIn("not synced yet", body)
            from tests.test_crd import CRDS
            fresh = dict(CRDS, meta=dict(CRDS["meta"], fetched_at=__import__("datetime").datetime.now(
                __import__("datetime").timezone.utc).isoformat(timespec="seconds")))
            server._crds = lambda: fresh
            r, body2 = self.req("GET", "/")
            self.assertIn("synced just now", body2)
            import re
            bar = re.search(r'<span id="docs-status">([^<]*)</span>', body2).group(1)
            self.assertNotRegex(bar, r"\d{4}-\d{2}-\d{2}")       # no date on the bar
            self.assertRegex(body2, r'title="[^"]*\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC')  # exact time in the hover
        finally:
            server._crds = orig
        self.assertIn('<script src="/static/theme.js"></script>', body)
        self.assertEqual(body.count("<option value="), 7)
        for name in ("auto", "light", "dark", "midnight", "nord", "solarized", "contrast"):
            self.assertIn('<option value="%s">' % name, body)
        self.assertIn('id="sync-ago"', body)
        r, js = self.req("GET", "/static/theme.js")
        self.assertEqual(r.status, 200)
        self.assertIn("localStorage.getItem('theme')", js)
        r, css = self.req("GET", "/static/app.css")
        for name in ("midnight", "nord", "solarized", "contrast"):
            self.assertIn("[data-theme=%s]" % name, css)
        self.assertNotIn(":root:not([data-theme=light])", css)  # auto must not fight an explicit theme

    def test_glossary_tiles(self):
        r, body = self.req("GET", "/glossary")
        self.assertEqual(r.status, 200)
        self.assertGreaterEqual(body.count('class="tile '), 15)
        for cat in ("app", "docs", "safe"):
            self.assertIn('data-cat="%s"' % cat, body)
        self.assertIn('id="gloss-search"', body)
        self.assertIn("Relevance", body)
        self.assertNotIn(' style="', body)
        self.assertIn("<title>Glossary \u00b7 Fleet Lens</title>", body)

    def test_builder_output_buttons_start_disabled(self):
        _r, body = self.req("GET", "/builder?kind=gitrepo")
        for ident in ("out-copy", "out-dl", "out-file"):
            self.assertRegex(body, r'id="%s"[^>]*disabled|disabled[^>]*id="%s"' % (ident, ident))
        self.assertNotIn('id="out" hidden', body)

    def test_bad_ref_is_400(self):
        r, _ = self.req("GET", "/issue?ref=evil/x%231")
        self.assertEqual(r.status, 400)

    def test_post_needs_csrf_and_origin(self):
        form = {"Content-Type": "application/x-www-form-urlencoded"}
        r, _ = self.req("POST", "/docs/refresh", "csrf=wrong", form)
        self.assertEqual(r.status, 403)
        r, _ = self.req("POST", "/docs/refresh", "csrf=" + server.STATE["csrf"],
                        dict(form, Origin="http://evil.example"))
        self.assertEqual(r.status, 403)
        r, _ = self.req("POST", "/docs/refresh", "x", dict(form, **{"Content-Length": "9999999"}))
        self.assertEqual(r.status, 413)


if __name__ == "__main__":
    unittest.main()
