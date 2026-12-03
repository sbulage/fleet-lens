"""Loopback-only HTTP server. Security guards are documented in SECURITY.md."""

import secrets
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote_plus, urlsplit

import datetime
import hashlib
import json
import os
import shlex
import sys
import threading

from . import ai, assets, theme, builder, config, crd, docs, gh, history, static_ai, static_builder, views, yamlgen
from .core import build_result
from .core import build_result

CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
CACHE_TTL = 300
MAX_BODY = config.MAX_VALIDATE_BYTES + 4096

def _ago(iso):
    try:
        then = datetime.datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    secs = int((datetime.datetime.now(datetime.timezone.utc) - then).total_seconds())
    if secs < 90:
        return "just now"
    mins = secs // 60
    if mins < 90:
        return "%d min ago" % mins
    hours = mins // 60
    return "%d h %d min ago" % (hours, mins % 60) if hours < 48 else "%d days ago" % (hours // 24)


def _refresh_title(index, crds):
    m = (index or {}).get("meta") or {}
    when = m.get("refreshed_at")
    parts = []
    if when:
        parts.append("Last refresh: %s (%s UTC), took %.1fs, docs %s." % (
            _ago(when), when[:16].replace("T", " "), m.get("seconds", 0),
            "updated" if m.get("changed") else "already up to date"))
    else:
        parts.append("Docs were never refreshed here: using the local clone indexed %s." % (_ago(m.get("indexed_at")) or "earlier"))
    c = (crds or {}).get("meta")
    if m.get("commit"):
        parts.append("Docs commit %s from %s." % (m["commit"], m.get("commit_date", "")))
    parts.append("%s fetched %s (%s UTC)." % (crd.label(crds), _ago(c["fetched_at"]), c["fetched_at"][:16].replace("T", " "))
                 if c else "Fleet CRDs not fetched yet.")
    parts.append("Click to pull the docs and the CRDs again.")
    return " ".join(parts)


STATE = {"csrf": secrets.token_urlsafe(32), "issues": {}, "fetch": gh.fetch_issue, "port": config.PORT, "on_restart": None, "consents": ai.Consents(), "ai_lock": threading.Lock(), "crds": None, "crds_mtime": None}


def _index():
    try:
        return docs.load_index()
    except FileNotFoundError:
        idx = docs.build_index()
        docs.save_index(idx)
        return idx


def _crds():
    try:
        mtime = os.path.getmtime(config.CRD_FILE)
    except OSError:
        return None
    if STATE["crds_mtime"] != mtime:
        STATE["crds"], STATE["crds_mtime"] = crd.load(), mtime
    return STATE["crds"]


def _ctx():
    crds = _crds()
    try:
        index = _index()
        line = docs.status_line(index)
    except Exception:  # missing docs clone: tell the user how to fix it
        index, line = None, "Docs: not found (click Refresh docs & CRDs)"
    meta = (crds or {}).get("meta")
    if meta:
        line += " · CRD %s@%s" % (meta["ref"], meta["sha"][:7])
    stamps = [x for x in ((((index or {}).get("meta") or {}).get("refreshed_at")), (meta or {}).get("fetched_at")) if x]
    latest = max(stamps) if stamps else ""
    return {"csrf": STATE["csrf"], "docs": line, "recent": history.load(),
            "sync_ts": latest, "sync_text": ("synced " + _ago(latest)) if latest else "not synced yet: click Refresh",
            "refresh_title": _refresh_title(index, crds), "presets": ai.presets()}


def _docs_info():
    try:
        n = len(_index()["files"])
        return "%d Fleet doc files indexed." % n
    except Exception:  # missing docs clone: tell the user how to fix it
        return "Docs not found: click Refresh docs."


class Handler(BaseHTTPRequestHandler):
    server_version = "FleetLens"
    sys_version = ""

    def log_message(self, fmt, *args):  # no request logging: refs and queries stay out of logs
        pass

    # -- helpers ------------------------------------------------------
    def _send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _host_ok(self):
        # DNS-rebinding guard: only accept our own loopback names
        host = (self.headers.get("Host") or "").lower()
        port = str(STATE["port"])
        return host in ("127.0.0.1:" + port, "localhost:" + port)

    def _origin_ok(self):
        origin = self.headers.get("Origin")
        if origin is None:
            return True
        port = str(STATE["port"])
        return origin in ("http://127.0.0.1:" + port, "http://localhost:" + port)

    # -- routes -------------------------------------------------------
    def do_GET(self):
        if not self._host_ok():
            return self._send(403, "forbidden host", "text/plain")
        url = urlsplit(self.path)
        q = parse_qs(url.query)
        ctx = _ctx()
        if url.path == "/":
            return self._send(200, views.home(ctx, _docs_info(), (q.get("msg") or [""])[0][:200]))
        if url.path == "/static/app.css":
            return self._send(200, assets.CSS, "text/css; charset=utf-8")
        if url.path == "/static/app.js":
            return self._send(200, assets.JS, "text/javascript; charset=utf-8")
        if url.path == "/glossary":
            try:
                terms = _index()["files"]["concepts.md"]["terms"]
            except (KeyError, FileNotFoundError):
                terms = {}
            return self._send(200, views.glossary(ctx, terms))
        if url.path == "/static/theme.js":
            return self._send(200, theme.THEME_JS, "text/javascript; charset=utf-8")
        if url.path == "/static/ai.js":
            return self._send(200, static_ai.AI_JS, "text/javascript; charset=utf-8")
        if url.path == "/static/builder.js":
            return self._send(200, static_builder.BUILDER_JS, "text/javascript; charset=utf-8")
        if url.path == "/builder":
            return self._builder(ctx, q)
        if url.path == "/issue":
            ref = (q.get("ref") or [""])[0][:200]
            qtype = (q.get("type") or [""])[0]
            try:
                repo, number = gh.parse_ref(ref)
            except ValueError as exc:
                return self._send(400, views.error(ctx, str(exc), ref))
            key = (repo, number)
            hit = STATE["issues"].get(key)
            if hit and time.time() - hit[0] < CACHE_TTL:
                data = hit[1]
            else:
                try:
                    data = STATE["fetch"](repo, number)
                except Exception:
                    return self._send(502, views.error(ctx, "Could not fetch the issue with gh (is it logged in? does it exist?)", ref))
                STATE["issues"][key] = (time.time(), data)
                if len(STATE["issues"]) > 20:
                    STATE["issues"].pop(min(STATE["issues"], key=lambda k: STATE["issues"][k][0]))
            try:
                result = build_result(_index(), data)
            except FileNotFoundError:
                return self._send(500, views.error(ctx, "Docs not found: click Refresh docs.", ref))
            history.add(repo, number, data.get("title", ""), result["type"])
            ctx["recent"] = history.load()
            return self._send(200, views.issue_page(ctx, result, ref, qtype))
        return self._send(404, "not found", "text/plain")

    def _issue(self, repo, number):
        key = (repo, number)
        hit = STATE["issues"].get(key)
        if hit and time.time() - hit[0] < CACHE_TTL:
            return hit[1]
        data = STATE["fetch"](repo, number)
        STATE["issues"][key] = (time.time(), data)
        if len(STATE["issues"]) > 20:
            STATE["issues"].pop(min(STATE["issues"], key=lambda k: STATE["issues"][k][0]))
        return data

    def _builder(self, ctx, q):
        key = (q.get("kind") or ["gitrepo"])[0]
        ref = (q.get("from") or [""])[0][:200]
        data = builder.get(_index(), key, _crds())
        if data is None:
            return self._send(404, views.error(ctx, "Unknown builder or docs missing: " + key[:40]))
        if ref:
            try:
                repo, number = gh.parse_ref(ref)
                issue = self._issue(repo, number)
                label, _kind, file = next((l, k, f) for (l, k, f, _o) in __import__("fleetlens.profile", fromlist=["x"]).YAML_TABS
                                          if l == data["label"])
                tab = yamlgen.skeleton(_index(), label, _kind, file, issue, marks=True)
                rel = [f["path"] for f in tab["fields"] if f["relevant"]] if tab else []
                data["prefill"] = builder.prefill(data, rel)
            except ValueError as exc:
                return self._send(400, views.error(ctx, str(exc), ref))
            except Exception:
                return self._send(502, views.error(ctx, "Could not fetch the issue with gh", ref))
        return self._send(200, views.builder_page(ctx, data, ref))

    def _json(self, code, obj):
        return self._send(code, json.dumps(obj), "application/json")

    def _ai_prepare(self, form):
        get = lambda k: (form.get(k) or [""])[0]
        try:
            repo, number = gh.parse_ref(get("ref"))
            folder, why = ai.validate_folder(get("folder"))
            if why:
                return self._json(400, {"error": why})
            mode = get("mode")
            if mode not in ("ro", "rw"):
                return self._json(400, {"error": "choose read-only or read-write"})
            model = get("model")
            argv = ai.build_argv(mode == "rw", model)
            issue = self._issue(repo, number)
            index, crds = _index(), _crds()
            prompt = ai.build_prompt(issue, build_result(index, issue), crds, docs.status_line(index, True))
        except ValueError as exc:
            return self._json(400, {"error": str(exc)})
        except Exception:
            return self._json(502, {"error": "Could not fetch the issue with gh"})
        cid = STATE["consents"].create(ref="%s#%d" % (repo, number), folder=folder, rw=mode == "rw", model=model,
                                       argv=argv, prompt=prompt)
        return self._json(200, {"consent": cid, "folder": folder, "mode": mode, "model": model or "default",
                                "command": shlex.join(argv), "prompt": prompt, "chars": len(prompt),
                                "timeout": config.AI_TIMEOUT, "budget": config.AI_BUDGET_USD})

    def _ai_run(self, form):
        item = STATE["consents"].take((form.get("consent") or [""])[0])
        if not item:
            return self._json(400, {"error": "This review expired or was already used. Review again."})
        if not STATE["ai_lock"].acquire(blocking=False):
            return self._json(409, {"error": "Another AI run is in progress. Wait for it to finish."})
        try:
            result = ai.run(item["argv"], item["folder"], item["prompt"])
            ai.audit(item["ref"], item["folder"], item["rw"], item["model"], result, ai.prompt_hash(item["prompt"]))
        finally:
            STATE["ai_lock"].release()
        return self._json(200, result)

    def do_POST(self):
        if not (self._host_ok() and self._origin_ok()):
            return self._send(403, "forbidden", "text/plain")
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_BODY:
            return self._send(413, "bad body size", "text/plain")
        form = parse_qs(self.rfile.read(length).decode("utf-8", "replace"))
        token = (form.get("csrf") or [""])[0]
        if not secrets.compare_digest(token, STATE["csrf"]):
            return self._send(403, "bad csrf token", "text/plain")
        url = urlsplit(self.path)
        if url.path == "/server/restart":
            hook = STATE["on_restart"] or _schedule_restart
            hook()
            return self._send(200, views.restarting(_ctx()))
        if url.path == "/ai/prepare":
            return self._ai_prepare(form)
        if url.path == "/ai/run":
            return self._ai_run(form)
        if url.path == "/validate":
            kind = (form.get("kind") or [""])[0]
            text = (form.get("yaml") or [""])[0]
            if kind not in ("gitrepo", "helmop", "bundle", "fleetyaml"):
                return self._send(400, json.dumps({"error": "unknown kind"}), "application/json")
            result = crd.validate(kind, text, _crds(), builder.fleetyaml_keys(_index()))
            return self._send(200, json.dumps(result), "application/json")
        if url.path == "/docs/refresh":
            msgs = []
            try:
                msgs.append(docs.refresh_message(docs.refresh()))
            except Exception:
                msgs.append("Docs refresh failed (network or git problem).")
            try:
                c = crd.refresh()
                msgs.append("CRDs refreshed in %.1fs from %s@%s (%s)." % (
                    c["meta"]["seconds"], c["meta"]["repo"], c["meta"]["ref"], c["meta"]["sha"][:7]))
            except Exception:
                msgs.append("CRD refresh failed (is gh logged in?).")
            msg = " ".join(msgs)
            return self._send(303, "", "text/plain", {"Location": "/?msg=" + quote_plus(msg)})
        return self._send(404, "not found", "text/plain")


def _schedule_restart():
    """Stop serving, then re-exec this same command so all code is reloaded."""
    STATE["restart"] = True
    threading.Timer(0.4, STATE["httpd"].shutdown).start()


def serve(port=config.PORT):
    port = int(port)
    STATE["port"] = port
    httpd = ThreadingHTTPServer((config.HOST, port), Handler)
    STATE["httpd"] = httpd
    print("Fleet Lens on http://%s:%d  (Ctrl+C to stop)" % (config.HOST, port))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    if STATE.get("restart"):
        print("Restarting Fleet Lens...")
        os.execv(sys.executable, [sys.executable, "-m", "fleetlens", "serve", str(port)])
