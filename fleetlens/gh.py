"""The only module that runs subprocesses for GitHub: fixed argv, no shell."""

import json
import re
import subprocess

from . import profile

_REF_RE = re.compile(
    r"^(?:https://github\.com/([\w.-]+/[\w.-]+)/(?:issues|pull)/(\d{1,7})(?:[#?/].*)?"
    r"|([\w.-]+/[\w.-]+)#(\d{1,7})|#?(\d{1,7}))$")


def parse_ref(text):
    """`1234`, `#1234`, `rancher/fleet#1234` or an issue URL -> (repo, number).

    Anything else raises ValueError; the repo must be in the profile allowlist.
    """
    m = _REF_RE.match((text or "").strip())
    if not m:
        raise ValueError("expected an issue number, owner/repo#N or a GitHub issue URL")
    repo = m.group(1) or m.group(3) or profile.DEFAULT_REPO
    number = int(m.group(2) or m.group(4) or m.group(5))
    if repo not in profile.ALLOWED_REPOS:
        raise ValueError("repo not allowed: %s (allowed: %s)" % (repo, ", ".join(profile.ALLOWED_REPOS)))
    return repo, number


def fetch_issue(repo, number):
    out = subprocess.run(
        ["gh", "issue", "view", str(int(number)), "--repo", repo,
         "--json", "number,title,body,labels,state,url"],
        check=True, capture_output=True, text=True, timeout=60).stdout
    data = json.loads(out)
    data["repo"] = repo
    data["labels"] = [lb["name"] for lb in data.get("labels", [])]
    return data


_REF_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,59}$")


def _check_ref(ref):
    if not _REF_OK.match(ref or ""):
        raise ValueError("invalid git ref")
    return ref


def file_raw(repo, path, ref):
    """Contents of one file in an allowed repo at `ref` (branch, tag or sha)."""
    if repo not in profile.ALLOWED_REPOS:
        raise ValueError("repo not allowed")
    return subprocess.run(
        ["gh", "api", "repos/%s/contents/%s?ref=%s" % (repo, path, _check_ref(ref)),
         "-H", "Accept: application/vnd.github.raw"],
        check=True, capture_output=True, text=True, timeout=120).stdout


def commit_sha(repo, ref):
    if repo not in profile.ALLOWED_REPOS:
        raise ValueError("repo not allowed")
    return subprocess.run(
        ["gh", "api", "repos/%s/commits/%s" % (repo, _check_ref(ref)), "--jq", ".sha"],
        check=True, capture_output=True, text=True, timeout=60).stdout.strip()
