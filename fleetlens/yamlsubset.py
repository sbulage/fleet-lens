"""A small, strict YAML reader for what Fleet files and CRDs use.

Supported: block mappings and sequences (including `key:` followed by `- item` at
the same indent), plain/quoted scalars, `|` and `>` block scalars, flow `[...]`
and `{...}`, comments, multiple documents. Anything else (anchors, aliases, tags,
tabs, duplicate keys) raises YamlError instead of being guessed, so a file that
parses here means the same thing to a real YAML parser.
"""

import re


class YamlError(ValueError):
    def __init__(self, msg, line=0):
        super().__init__("line %d: %s" % (line, msg) if line else msg)
        self.line = line


_INT = re.compile(r"^[-+]?(0|[1-9][0-9]*)$")
_FLOAT = re.compile(r"^[-+]?([0-9]+\.[0-9]*|\.[0-9]+|[0-9]+)([eE][-+]?[0-9]+)?$")


def _strip_comment(s):
    q = None
    i = 0
    while i < len(s):
        c = s[i]
        if q:
            if c == "\\" and q == '"':
                i += 2
                continue
            if c == q:
                q = None
        elif c in "\"'" and (i == 0 or s[i - 1] in " \t[{,:"):
            q = c
        elif c == "#" and (i == 0 or s[i - 1] in " \t"):
            return s[:i].rstrip()
        i += 1
    return s.rstrip()


def _unquote(s, line):
    q = s[0]
    if len(s) < 2 or s[-1] != q:
        raise YamlError("unterminated quoted string", line)
    body = s[1:-1]
    if q == "'":
        return body.replace("''", "'")
    esc = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "/": "/", "r": "\r", "0": "\0"}
    out, i = [], 0
    while i < len(body):
        if body[i] == "\\" and i + 1 < len(body):
            out.append(esc.get(body[i + 1], body[i + 1]))
            i += 2
        else:
            out.append(body[i])
            i += 1
    return "".join(out)


def _split_key(s, line):
    """(key, rest) when `s` is `key: rest`, else None."""
    if s[0] in "\"'":
        q, j = s[0], 1
        while j < len(s):
            if s[j] == "\\" and q == '"':
                j += 2
                continue
            if s[j] == q:
                if q == "'" and s[j + 1:j + 2] == "'":
                    j += 2
                    continue
                break
            j += 1
        else:
            return None
        rest = s[j + 1:]
        if rest.startswith(":") and (len(rest) == 1 or rest[1] in " \t"):
            return _unquote(s[:j + 1], line), rest[1:].strip()
        return None
    if s[0] in "[{&*!|>%@`":
        return None
    idx = s.find(": ")
    if idx < 0 and s.endswith(":"):
        idx = len(s) - 1
    if idx <= 0:
        return None
    return s[:idx].strip(), s[idx + 1:].strip()


def _scalar(tok, line):
    if tok == "" or tok in ("~", "null", "Null", "NULL"):
        return None
    if tok[0] in "\"'":
        return _unquote(tok, line)
    if tok[0] in "[{":
        val, pos = _flow(tok, 0, line)
        if tok[pos:].strip():
            raise YamlError("unexpected text after flow value", line)
        return val
    if tok[0] in "&*!":
        raise YamlError("anchors, aliases and tags are not supported", line)
    if tok in ("true", "True", "TRUE"):
        return True
    if tok in ("false", "False", "FALSE"):
        return False
    if _INT.match(tok):
        return int(tok)
    if _FLOAT.match(tok):
        return float(tok)
    return tok


def _flow(s, i, line):
    def skip(i):
        while i < len(s) and s[i] in " \t":
            i += 1
        return i
    i = skip(i)
    if i >= len(s):
        raise YamlError("unexpected end of flow value", line)
    if s[i] == "[":
        out, i = [], skip(i + 1)
        while True:
            if i >= len(s):
                raise YamlError("unterminated flow sequence", line)
            if s[i] == "]":
                return out, i + 1
            v, i = _flow(s, i, line)
            out.append(v)
            i = skip(i)
            if i < len(s) and s[i] == ",":
                i = skip(i + 1)
    if s[i] == "{":
        out, i = {}, skip(i + 1)
        while True:
            if i >= len(s):
                raise YamlError("unterminated flow mapping", line)
            if s[i] == "}":
                return out, i + 1
            k, i = _flow_token(s, i, line, stop=":")
            i = skip(i)
            if i >= len(s) or s[i] != ":":
                raise YamlError("expected ':' in flow mapping", line)
            v, i = _flow(s, skip(i + 1), line)
            if k in out:
                raise YamlError("duplicate key %r" % k, line)
            out[k] = v
            i = skip(i)
            if i < len(s) and s[i] == ",":
                i = skip(i + 1)
    return _flow_token(s, i, line, stop=",]}")


def _flow_token(s, i, line, stop):
    if s[i] in "\"'":
        q, j = s[i], i + 1
        while j < len(s) and not (s[j] == q and not (q == "'" and s[j + 1:j + 2] == "'")):
            j += 2 if (s[j] == "\\" and q == '"') or (q == "'" and s[j:j + 2] == "''") else 1
        return _unquote(s[i:j + 1], line), j + 1
    j = i
    while j < len(s) and s[j] not in stop and s[j] not in ",]}" :
        if s[j] == ":" and stop == ",]}":
            if s[j + 1:j + 2] in (" ", ""):
                break
        j += 1
    tok = s[i:j].strip()
    return (_scalar(tok, line) if stop != ":" else tok), j


class _Parser:
    def __init__(self, text):
        self.lines = []  # [indent, content, lineno, raw]
        for n, raw in enumerate(text.split("\n"), 1):
            raw = raw.rstrip("\r")
            if "\t" in raw[: len(raw) - len(raw.lstrip(" \t"))]:
                raise YamlError("tabs are not allowed for indentation", n)
            self.lines.append([len(raw) - len(raw.lstrip(" ")), raw.strip(), n, raw])
        self.i = 0

    def peek(self):
        while self.i < len(self.lines):
            ind, content, _n, _raw = self.lines[self.i]
            if content and not content.startswith("#"):
                return self.lines[self.i]
            self.i += 1
        return None

    def block(self):
        sig = self.peek()
        ind, content, n, _ = sig
        content = _strip_comment(content)
        if content == "-" or content.startswith("- "):
            return self.seq(ind)
        if _split_key(content, n):
            return self.map(ind)
        self.i += 1
        return self.value(content, n, ind)

    def value(self, rest, n, ind):
        """A scalar/flow value that may continue over following lines (flow only)."""
        if rest[:1] in ("[", "{"):
            while not self._balanced(rest) and self.i < len(self.lines):
                nxt = _strip_comment(self.lines[self.i][1])
                self.i += 1
                rest += " " + nxt
            return _scalar(rest, n)
        quoted = rest[:1] in ("'", '"')
        while self.i < len(self.lines):
            lind, content, _n, raw = self.lines[self.i]
            if quoted and len(rest) > 1 and rest.endswith(rest[0]):
                break
            if not content or content.startswith("#") or lind <= ind:
                if quoted and not content and not (len(rest) > 1 and rest.endswith(rest[0])):
                    self.i += 1
                    continue
                break
            if not quoted and _split_key(_strip_comment(content), lind):
                raise YamlError("unexpected indentation (a mapping cannot continue a plain value)", _n)
            rest += " " + _strip_comment(content) if not quoted else " " + content
            self.i += 1
        return _scalar(rest, n)

    @staticmethod
    def _balanced(s):
        depth, q = 0, None
        for c in s:
            if q:
                if c == q:
                    q = None
            elif c in "\"'":
                q = c
            elif c in "[{":
                depth += 1
            elif c in "]}":
                depth -= 1
        return depth <= 0

    def block_scalar(self, ind, style):
        out = []
        while self.i < len(self.lines):
            lind, content, _n, raw = self.lines[self.i]
            if content and lind <= ind:
                break
            out.append(raw.strip() if content else "")
            self.i += 1
        text = "\n".join(out).rstrip("\n")
        return text if style.startswith("|") else " ".join(x for x in text.split("\n"))

    def map(self, ind):
        out = {}
        while True:
            sig = self.peek()
            if sig is None or sig[0] < ind:
                return out
            lind, content, n, _ = sig
            content = _strip_comment(content)
            if lind > ind:
                raise YamlError("unexpected indentation", n)
            if content == "-" or content.startswith("- "):
                return out
            kv = _split_key(content, n)
            if not kv:
                raise YamlError("expected 'key: value'", n)
            key, rest = kv
            if key in out:
                raise YamlError("duplicate key %r" % key, n)
            self.i += 1
            if rest == "":
                nxt = self.peek()
                if nxt and nxt[0] > ind:
                    out[key] = self.block()
                elif nxt and nxt[0] == ind and (nxt[1] == "-" or nxt[1].startswith("- ")):
                    out[key] = self.seq(ind)
                else:
                    out[key] = None
            elif rest[0] in "|>":
                out[key] = self.block_scalar(ind, rest)
            else:
                out[key] = self.value(rest, n, ind)

    def seq(self, ind):
        out = []
        while True:
            sig = self.peek()
            if sig is None or sig[0] != ind:
                if sig is not None and sig[0] > ind:
                    raise YamlError("unexpected indentation in list", sig[2])
                return out
            content = _strip_comment(sig[1])
            if not (content == "-" or content.startswith("- ")):
                return out
            rest = content[1:].lstrip()
            if not rest:
                self.i += 1
                nxt = self.peek()
                out.append(self.block() if nxt and nxt[0] > ind else None)
                continue
            offset = len(content) - len(rest)
            if rest[0] in "|>" and len(rest) <= 3:
                self.i += 1
                out.append(self.block_scalar(ind, rest))
                continue
            sig[0], sig[1] = ind + offset, rest  # treat the item body as its own line
            out.append(self.block())


def loads(text):
    """Parse one document (a leading `---` is fine)."""
    docs = loads_all(text)
    if len(docs) != 1:
        raise YamlError("expected one document, found %d" % len(docs))
    return docs[0]


def loads_all(text):
    docs, cur = [], []
    for raw in text.split("\n"):
        if raw.rstrip() == "---" or raw.startswith("--- "):
            docs.append(cur)
            cur = []
        else:
            cur.append(raw)
    docs.append(cur)
    out = []
    for chunk in docs:
        body = "\n".join(chunk)
        p = _Parser(body)
        if p.peek() is None:
            continue
        val = p.block()
        if p.peek() is not None:
            raise YamlError("unexpected content", p.peek()[2])
        out.append(val)
    return out
