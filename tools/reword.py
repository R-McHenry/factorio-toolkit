"""reword: rename a vocabulary across a git tree, from a rules file.

    python tools/reword.py RULES                 # dry run: what would change, what is undecided
    python tools/reword.py RULES --write         # apply it (file moves through ``git mv``)
    python tools/reword.py RULES --check         # exit 1 while anything is left to change or decide
    python tools/reword.py RULES --root DIR      # another tree (default: the current folder)
    python tools/reword.py RULES --show kept     # list occurrences: changed, kept, all, or a sense
    python tools/reword.py RULES --only 'fk/**'  # the report for these files only

A rename is a rules file (``tools/reword/NAME.toml``; JSON of the same shape is read too). Run on
a checkout of the commit a rename started from, ``--write`` gives the renamed tree, so nothing of
a rename is a hand edit: a sentence that needs other words is an ``[[edit]]`` in the rules file.
Run on the renamed tree it changes nothing, and ``--check`` says so; a later change that brings
an old word back, or a new use the rules do not decide, makes ``--check`` fail.

It reads the git-tracked files of the root that are UTF-8 text, and keeps each file's line
endings and BOM. Never read: ``docs/API.md``, ``docs/TEST-MAP.md`` (generated), ``NOTES.md``,
``story/out/``, ``corpus/``, ``tools/reword/`` and what the rules file's ``exclude`` adds.


Writing a rules file
--------------------

Paths are written as they are BEFORE the rename (a moved file is known by its old path). A path
pattern is a glob: ``*`` within a folder, ``**`` across folders, matched against the whole path.

``title = "..."``, ``exclude = ["glob", ...]``.

``[tree]``: ``NAME = "path"``. The root is tree NAME when that path is in it. Any table below may
carry ``tree = "NAME"`` and then counts only on that tree, so one rules file serves several trees.

``[[scope]]``: ``name``, ``files = [globs]``. A file's scope is the first that matches.

``[[family]]``: one word in its forms, and what each sense of it becomes.

- ``name``; ``stem = "regex"`` (optional): every word that holds the stem is of the family and
  has to be decided. Without a stem the family is the words its senses list.
- ``[family.sense]``: ``SENSE = "keep"``, or ``SENSE = {old = "new", ...}`` giving each form. A
  word is found whole, or as a part of an identifier (``default_old``, ``OldThing``); its case
  is carried (``Old`` -> ``New``, ``OLD`` -> ``NEW``). The words chosen for a rename live here
  and nowhere else: another choice is an edit of this table and a second run.
- ``[family.scope]``: ``SCOPE = "SENSE"``: the sense of an occurrence no rule decides, by the
  file's scope (``"*"`` for any). With none it is undecided and listed.
- ``code = "SENSE"``, ``code_words = [forms]``: the sense of an occurrence in prose that is
  written as code (``old.x``, ``f(old, ...)``, ``old = ...``, in backticks) when no rule
  decides it.

``[rename]``: ``old_name = "new_name"``: an identifier renamed everywhere, in code and in prose,
whatever the scope; also inside a longer identifier (``test_old_name_x``).

``[[move]]``: ``from``, ``to``: a file move; each ``*`` or ``**`` of ``from`` fills the same one
of ``to``. The first move that matches a file is its move.

``[[rule]]``: says which sense an occurrence has. For each occurrence the first rule that fits
decides, so the particular ones come first. A rule fits when all it states holds:

- ``files = [globs]``, ``scope = [names]``;
- ``kind = [...]``: where the word stands: ``code`` (an identifier of Python, the code of a
  Lua, .fk, .plan, .rs or .js line), ``comment``, ``string``, ``text`` (any other file),
  ``path`` (the file's own path);
- ``token = [identifiers]`` (the whole identifier, as written), ``word = [forms]`` (lower case);
- ``match = "regex"``: the occurrence stands inside a match;
- ``line = "regex"``: the occurrence stands on a line the pattern is found in (a pin).

In both patterns a space is any run of blanks, a line break (with the comment mark of the next
line) or the ``_`` of an identifier, so ``the old thing`` also finds ``the_old_thing`` and a
phrase broken over two lines; ``\b`` is a word's edge, ``_`` counting as no letter. Both ignore
case unless ``case = true``. Then ``sense = "SENSE"`` (``"ask"`` leaves it
undecided), ``family = "NAME"`` where the file has several, and ``why = "..."`` for the reader.

``[[edit]]``: ``file`` (or ``files = [globs]``), ``old``, ``new``: literal text replaced, before
anything else; ``count`` (default 1) is how often ``old`` must be found in the file (0: any).
What an edit wrote is left alone by the rules. For what no rule can say.

``[[ban]]``: ``match``, ``files``, ``why``: text that must not be there after the rename.
"""
from __future__ import annotations

import argparse
import ast
import bisect
import builtins
import collections
import json
import os
import re
import subprocess
import sys
import tokenize

DEFAULT_EXCLUDE = ("docs/API.md", "docs/TEST-MAP.md", "NOTES.md", "story/out/**", "corpus/**",
                   "tools/reword/**")
TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
#: in a Python string a word does not start on the letter of an escape (``\nold``, ``\bold``)
STRING_TOKEN = re.compile(r"(?<!\\)[A-Za-z_][A-Za-z0-9_]*")
PART = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|[0-9]+")
#: a blank in a rule's pattern: blanks, a line break with the next line's comment mark, or the
#: ``_`` between the words of an identifier
SOFT = r"(?:[ \t]+|_+|[ \t]*\r?\n[ \t]*(?:(?:#:?|--|//|\*|>)[ \t]*)?)"
#: ``\b`` in a rule's pattern: a word's edge, where ``_`` is no letter of a word
EDGE = r"(?:(?<![A-Za-z0-9])(?=[A-Za-z0-9])|(?<=[A-Za-z0-9])(?![A-Za-z0-9]))"
LINE_COMMENT = {".lua": "--", ".fk": "#", ".plan": "#", ".toml": "#", ".sh": "#", ".yml": "#",
                ".yaml": "#", ".rs": "//", ".js": "//"}
KINDS = ("code", "comment", "string", "text", "path")
PROSE = ("comment", "string", "text")


class RulesError(Exception):
    """The rules file cannot be used as written."""


# -- patterns ------------------------------------------------------------------------------------

def glob_re(pat: str, groups: bool = False):
    """A path glob as a regex: ``**/`` any folders, ``**`` anything, ``*`` within a folder."""
    out, i = [], 0
    g = (lambda s: "(" + s + ")") if groups else (lambda s: "(?:" + s + ")")
    while i < len(pat):
        if pat.startswith("**/", i):
            out.append(g("(?:.*/)?"))
            i += 3
        elif pat.startswith("**", i):
            out.append(g(".*"))
            i += 2
        elif pat[i] == "*":
            out.append(g("[^/]*"))
            i += 1
        elif pat[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pat[i]))
            i += 1
    return re.compile("".join(out) + r"\Z")


def fill(pat: str, got) -> str:
    """``pat`` with its wildcards replaced, in order, by ``got``."""
    it = iter(got)
    return re.sub(r"\*\*/|\*\*|\*", lambda _m: next(it), pat)


def soft(pat: str) -> str:
    """``pat`` with each blank outside a character class made a soft blank, and each ``\\b`` a
    word's edge that ``_`` also makes."""
    out, i, in_class = [], 0, False
    while i < len(pat):
        c = pat[i]
        if c == "\\" and i + 1 < len(pat):
            out.append(EDGE if pat[i + 1] == "b" and not in_class else pat[i:i + 2])
            i += 2
            continue
        if c == "[":
            in_class = True
        elif c == "]":
            in_class = False
        out.append(SOFT if c == " " and not in_class else c)
        i += 1
    return "".join(out)


def cased(src: str, new: str) -> str:
    if src.isupper() and len(src) > 1:
        return new.upper()
    if src[:1].isupper():
        return new[:1].upper() + new[1:]
    return new


def _list(v) -> tuple:
    return () if v is None else (v,) if isinstance(v, str) else tuple(v)


# -- the rules -----------------------------------------------------------------------------------

class Family:
    def __init__(self, d):
        self.name = d["name"]
        self.stem = re.compile(d["stem"], re.I) if d.get("stem") else None
        self.senses = {"ask": "ask"}
        for sense, to in (d.get("sense") or {}).items():
            if to != "keep" and not isinstance(to, dict):
                raise RulesError(f"family {self.name}: sense {sense} is \"keep\" or a table")
            self.senses[sense] = to if to == "keep" else {k.lower(): v for k, v in to.items()}
        self.words = {w for to in self.senses.values() if isinstance(to, dict) for w in to}
        self.scope = dict(d.get("scope") or {})
        self.code = d.get("code")
        self.code_words = set(_list(d.get("code_words")))
        for s in list(self.scope.values()) + ([self.code] if self.code else []):
            if s not in self.senses:
                raise RulesError(f"family {self.name}: no sense {s!r}")

    def has(self, part: str) -> bool:
        return part in self.words or bool(self.stem and self.stem.search(part))


class Rule:
    def __init__(self, n, d, families):
        self.n, self.d = n, d
        self.why = d.get("why", "")
        self.files = [glob_re(g) for g in _list(d.get("files"))]
        self.scope = set(_list(d.get("scope")))
        self.kind = set(_list(d.get("kind")))
        if self.kind - set(KINDS):
            raise RulesError(f"rule {n}: kind is of {', '.join(KINDS)}")
        self.token = set(_list(d.get("token")))
        self.word = {w.lower() for w in _list(d.get("word"))}
        flags = re.M | (0 if d.get("case") else re.I)
        try:
            self.match = re.compile(soft(d["match"]), flags) if d.get("match") else None
            self.line = re.compile(soft(d["line"]), flags) if d.get("line") else None
        except re.error as e:
            raise RulesError(f"rule {n}: {e}: {d.get('match') or d.get('line')!r}")
        fam = d.get("family") or (next(iter(families)) if len(families) == 1 else None)
        if fam not in families:
            raise RulesError(f"rule {n}: names no family of the file ({d})")
        self.family = families[fam]
        self.sense = d.get("sense")
        if self.sense not in self.family.senses:
            raise RulesError(f"rule {n}: family {fam} has no sense {self.sense!r}")
        self.hits = 0

    def label(self) -> str:
        d = self.d
        bits = [f"{k} {d[k]!r}" if isinstance(d[k], str) else f"{k} {'|'.join(d[k])}"
                for k in ("files", "scope", "kind", "token", "word", "match", "line") if d.get(k)]
        text = "; ".join(bits)
        return f"#{self.n} -> {self.sense}: " + (text if len(text) < 110 else text[:107] + "...")


class Rules:
    def __init__(self, path, root):
        self.path = path
        with open(path, "rb") as f:
            raw = f.read()
        if path.endswith(".json"):
            d = json.loads(raw.decode("utf-8"))
        else:
            import tomllib
            d = tomllib.loads(raw.decode("utf-8"))
        self.title = d.get("title", os.path.basename(path))
        self.trees = {n for n, mark in (d.get("tree") or {}).items()
                      if os.path.exists(os.path.join(root, mark))}

        def mine(rows):
            return [r for r in rows or () if "tree" not in r or r["tree"] in self.trees]

        self.exclude = [glob_re(g) for g in DEFAULT_EXCLUDE + _list(d.get("exclude"))]
        self.scopes = [(s["name"], [glob_re(g) for g in _list(s.get("files"))])
                       for s in mine(d.get("scope"))]
        self.families = {}
        for fd in mine(d.get("family")):
            self.families[fd["name"]] = Family(fd)
        self.rename = dict(d.get("rename") or {})
        self.rename_re = None
        if self.rename:
            alt = "|".join(sorted(map(re.escape, self.rename), key=len, reverse=True))
            self.rename_re = re.compile(rf"(?<![A-Za-z0-9])(?:{alt})(?![A-Za-z0-9])")
        self.moves = [(m["from"], m["to"], glob_re(m["from"], True), glob_re(m["to"], True))
                      for m in mine(d.get("move"))]
        self.rules = [Rule(i + 1, r, self.families) for i, r in enumerate(d.get("rule") or ())
                      if "tree" not in r or r["tree"] in self.trees]
        self.edits = []
        for i, e in enumerate(mine(d.get("edit"))):
            if e["old"] in e["new"]:
                raise RulesError(f"edit {i + 1}: its new text holds its old text, so a second "
                                 f"run could not tell it was done: {e['old']!r}")
            globs = _list(e.get("files")) or (e["file"],)
            self.edits.append({"n": i + 1, "files": [glob_re(g) for g in globs],
                               "name": e.get("file") or "|".join(globs), "old": e["old"],
                               "new": e["new"], "count": e.get("count", 1), "hits": 0, "done": 0})
        self.bans = [(re.compile(soft(b["match"]), re.M | (0 if b.get("case") else re.I)),
                      [glob_re(g) for g in _list(b.get("files"))], b.get("why", ""), b["match"])
                     for b in mine(d.get("ban"))]

    def excluded(self, path) -> bool:
        return any(g.match(path) for g in self.exclude)

    def scope_of(self, path) -> str:
        return next((n for n, globs in self.scopes if any(g.match(path) for g in globs)), "")

    def moved(self, path):
        """Where ``path`` goes (None: it stays)."""
        for src, dst, sre, _dre in self.moves:
            m = sre.match(path)
            if m:
                return fill(dst, m.groups())
        return None

    def before(self, path) -> str:
        """The path a file had before the rename, for one that stands where a move put it."""
        if self.moved(path) is not None:
            return path
        for src, dst, sre, dre in self.moves:
            m = dre.match(path)
            if m:
                was = fill(src, m.groups())
                if self.moved(was) == path:
                    return was
        return path


# -- where the words of a file stand -------------------------------------------------------------

def py_regions(text):
    """[(start, end, kind, attr)] of a Python source: its names, comments and strings; ``attr``
    marks a name that is an attribute or stands in an import, so is no name of the file's own.
    None when it does not tokenize, or the tokens do not land on the text."""
    off0 = 1 if text.startswith("﻿") else 0
    lines = text[off0:].split("\n")
    starts, pos = [], off0
    for ln in lines:
        starts.append(pos)
        pos += len(ln) + 1
    feed = iter([ln + "\n" for ln in lines[:-1]] + ([lines[-1]] if lines[-1] else []))
    out, prev, first, importing = [], None, True, False
    middle = getattr(tokenize, "FSTRING_MIDDLE", -1)
    try:
        for t in tokenize.generate_tokens(lambda: next(feed, "")):
            if t.type == tokenize.NEWLINE:
                first, importing = True, False
            elif first and t.type not in (tokenize.NL, tokenize.COMMENT, tokenize.INDENT,
                                          tokenize.DEDENT):
                first, importing = False, t.string in ("import", "from")
            if t.type in (tokenize.NAME, tokenize.COMMENT, tokenize.STRING) or t.type == middle:
                if t.start[0] > len(starts) or t.end[0] > len(starts):
                    return None
                a, b = starts[t.start[0] - 1] + t.start[1], starts[t.end[0] - 1] + t.end[1]
                if t.type != middle and text[a:b] != t.string:
                    return None
                kind = ("code" if t.type == tokenize.NAME else
                        "comment" if t.type == tokenize.COMMENT else "string")
                out.append((a, b, kind, kind == "code" and (importing or prev == ".")))
            if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT,
                              tokenize.DEDENT):
                prev = t.string
    except (tokenize.TokenError, SyntaxError, ValueError):
        return None
    return out


def regions(path, text):
    """[(start, end, kind, attr)] over the whole of a file's text."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".py":
        got = py_regions(text)
        if got is not None:
            return got
    mark = LINE_COMMENT.get(ext)
    if not mark:
        return [(0, len(text), "text", False)]
    out, pos = [], 0
    for ln in text.split("\n"):
        k = ln.find(mark)
        if k < 0:
            out.append((pos, pos + len(ln), "code", False))
        else:
            out.append((pos, pos + k, "code", False))
            out.append((pos + k, pos + len(ln), "comment", False))
        pos += len(ln) + 1
    return out


def codeish(text, a, b) -> bool:
    """Whether the word at ``text[a:b]`` of some prose is written as code."""
    before, after = text[:a].rstrip(" "), text[b:].lstrip(" ")
    if text[b:b + 1] == "." and text[b + 1:b + 2].isalpha():
        return True                                             # old.x
    if text[a - 1:a] == "." and text[a - 2:a - 1].isalnum():
        return True                                             # x.old
    if text[b:b + 1] == "(":
        return True                                             # old(...)
    if after[:1] == "=" and after[:2] != "==":
        return True                                             # old = ...
    if before[-1:] in ("(", ",", "=") and after[:1] in (",", ")"):
        return True                                             # f(old, ...)
    if text[a - 1:a] == "`" or text[b:b + 1] == "`":
        return True                                             # `old`
    return bool(re.match(r", \w+(, \w+)* = ", text[b:]))        # old, x, y = ...


class Occ:
    """One family word where it stands."""
    __slots__ = ("start", "end", "word", "token", "kind", "family", "sense", "by", "new",
                 "note", "attr", "tok_start")

    def __init__(self, start, end, word, token, kind, family, attr=False, tok_start=0):
        self.start, self.end, self.word, self.token = start, end, word, token
        self.kind, self.family, self.attr, self.tok_start = kind, family, attr, tok_start
        self.sense = self.by = self.new = self.note = None


class File:
    """What the rules make of one file."""

    def __init__(self, rules: Rules, path: str, text: str):
        self.path, self.was = path, rules.before(path)
        self.to = rules.moved(self.was) or self.was
        self.text = text
        self.scope = rules.scope_of(self.was)
        self.occs, self.errors, self.banned, self.clash = [], [], [], []
        self.renamed = 0
        self.new = self._run(rules)

    def _fits(self, r: Rule) -> bool:
        return (not r.files or any(g.match(self.was) for g in r.files)) and \
            (not r.scope or self.scope in r.scope)

    def _edits(self, rules, text):
        """The literal edits, applied; and the spans they wrote, which the rules leave alone."""
        crlf = "\r\n" in text
        held = []
        for e in rules.edits:
            if not any(g.match(self.was) for g in e["files"]):
                continue
            old, new = e["old"], e["new"]
            if crlf:
                old, new = (s.replace("\r\n", "\n").replace("\n", "\r\n") for s in (old, new))
            n = text.count(old)
            if n == 0:
                if new and new in text:
                    e["done"] += 1
                    held.append(new)
                else:
                    self.errors.append(f"edit {e['n']} finds neither its old text nor its new: "
                                       f"{e['old'][:70]!r}")
                continue
            if e["count"] and n != e["count"]:
                self.errors.append(f"edit {e['n']} finds its old text {n} times, not "
                                   f"{e['count']}: {e['old'][:70]!r}")
                continue
            e["hits"] += n
            text = text.replace(old, new)
            held.append(new)
        spans = []
        for new in held:
            k = text.find(new) if new else -1
            while k >= 0:
                spans.append((k, k + len(new)))
                k = text.find(new, k + len(new))
        return text, sorted(spans)

    def _run(self, rules):
        text, held = self._edits(rules, self.text)
        self.edited = text != self.text
        held_starts = [a for a, _b in held]

        def in_held(a, b):
            k = bisect.bisect_right(held_starts, a) - 1
            return k >= 0 and held[k][1] >= b

        mine = [r for r in rules.rules if self._fits(r)]
        spans = {}
        line_starts = None
        for r in mine:
            if r.match is not None:
                spans[r.n] = [(m.start(), m.end()) for m in r.match.finditer(text)]
            elif r.line is not None:
                if line_starts is None:
                    line_starts = [0] + [m.end() for m in re.finditer(r"\n", text)]
                got = []
                for k, a in enumerate(line_starts):
                    b = line_starts[k + 1] if k + 1 < len(line_starts) else len(text)
                    if r.line.search(text, a, b):
                        got.append((a, b))
                spans[r.n] = got

        def covered(r, a, b):
            got = spans.get(r.n)
            if got is None:
                return True
            k = bisect.bisect_right(got, (a, len(text) + 1)) - 1
            return k >= 0 and got[k][0] <= a and got[k][1] >= b

        def decide(o: Occ):
            for r in mine:
                if r.family is not o.family or (r.kind and o.kind not in r.kind) or \
                        (r.token and o.token not in r.token) or \
                        (r.word and o.word not in r.word):
                    continue
                if o.kind == "path":
                    if r.n in spans:
                        continue
                elif not covered(r, o.start, o.end):
                    continue
                r.hits += 1
                o.sense, o.by = r.sense, r
                break
            else:
                fam = o.family
                if fam.code and o.kind in PROSE and (not fam.code_words or o.word in fam.code_words) \
                        and codeish(text, o.start, o.end):
                    o.sense, o.by = fam.code, "code"
                else:
                    o.sense = fam.scope.get(self.scope) or fam.scope.get("*") or "ask"
                    o.by = "scope"
            to = o.family.senses[o.sense]
            if to == "ask":
                o.sense, o.note = None, "undecided"
            elif to != "keep":
                if o.word in to:
                    o.new = cased(text[o.start:o.end] if o.kind != "path" else o.token, to[o.word])
                else:
                    o.note, o.sense = f"sense {o.sense} has no form of {o.word!r}", None

        # the words, token by token
        repl, names_before, renamed_names = [], set(), {}
        for a, b, kind, attr in regions(self.was, text):
            if kind == "code" and self.was.endswith(".py"):
                names_before.add((text[a:b], attr))
            for m in (STRING_TOKEN if kind == "string" else TOKEN).finditer(text, a, b):
                tok, t0 = m.group(0), m.start()
                if in_held(t0, m.end()):
                    continue
                taken, subs = [], []
                if rules.rename_re is not None:
                    for rm in rules.rename_re.finditer(tok):
                        taken.append(rm.span())
                        subs.append((rm.start(), rm.end(), rules.rename[rm.group(0)]))
                        self.renamed += 1
                for pm in PART.finditer(tok):
                    part = pm.group(0).lower()
                    if any(s <= pm.start() and pm.end() <= e for s, e in taken):
                        continue
                    for fam in rules.families.values():
                        if fam.has(part):
                            o = Occ(t0 + pm.start(), t0 + pm.end(), part, tok, kind, fam, attr, t0)
                            decide(o)
                            self.occs.append(o)
                            if o.new is not None and o.new != pm.group(0):
                                subs.append((pm.start(), pm.end(), o.new))
                            break
                if subs:
                    new_tok, last = [], 0
                    for s, e, new in sorted(subs):
                        new_tok += [tok[last:s], new]
                        last = e
                    new_tok = "".join(new_tok) + tok[last:]
                    repl.append((t0, m.end(), new_tok))
                    if kind == "code" and self.was.endswith(".py"):
                        renamed_names[(tok, attr)] = new_tok
        out, last = [], 0
        for a, b, new in repl:
            out += [text[last:a], new]
            last = b
        new_text = "".join(out) + text[last:]

        # the path's own words (as it will stand)
        for m in TOKEN.finditer(self.to):
            for pm in PART.finditer(m.group(0)):
                part = pm.group(0).lower()
                for fam in rules.families.values():
                    if fam.has(part):
                        o = Occ(0, 0, part, m.group(0), "path", fam)
                        decide(o)
                        if o.new is not None:
                            o.note, o.sense, o.new = f"the path keeps {part!r}: add a move", None, None
                        self.occs.append(o)
                        break

        for (old, attr), new in sorted(renamed_names.items()):
            if attr:
                continue
            if (new, False) in names_before:
                self.clash.append(f"{old} -> {new} meets a {new} already there")
            elif hasattr(builtins, new):
                self.clash.append(f"{old} -> {new} is a builtin's name")
        if self.was.endswith(".py") and new_text != self.text:
            try:
                ast.parse(self.text)
            except (SyntaxError, ValueError):
                pass
            else:
                try:
                    ast.parse(new_text)
                except (SyntaxError, ValueError) as e:
                    self.errors.append(f"the result is not Python: {e}")
        for pat, globs, why, src in rules.bans:
            if globs and not any(g.match(self.was) for g in globs):
                continue
            for m in pat.finditer(new_text):
                self.banned.append((new_text.count("\n", 0, m.start()) + 1, src, why))
        self.work = text                # the text the occurrences index (after the edits)
        return new_text

    def line_of(self, o: Occ):
        """(line number, the line with the word marked) of an occurrence."""
        if o.kind == "path":
            return 0, f"(path) {self.to}"
        a = self.work.rfind("\n", 0, o.start) + 1
        b = self.work.find("\n", o.end)
        b = len(self.work) if b < 0 else b
        line = self.work[a:o.start] + "[" + self.work[o.start:o.end] + "]" + self.work[o.end:b]
        if len(line) > 200:
            k = o.start - a
            line = "..." + line[max(0, k - 90):k + 100] + "..."
        return self.work.count("\n", 0, o.start) + 1, line.strip()


# -- the run -------------------------------------------------------------------------------------

def git(root, *args):
    """Run git in ``root`` (no console window of its own on Windows)."""
    return subprocess.run(["git", "-C", root, *args], capture_output=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def tracked(root):
    out = git(root, "ls-files", "-z")
    if out.returncode:
        raise RulesError(f"{root} is no git tree: {out.stderr.decode('utf-8', 'replace').strip()}")
    return [p for p in out.stdout.decode("utf-8").split("\0") if p]


def read_text(path):
    """A file's text as it is (line endings and BOM kept), or None for one that is not text."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    if b"\0" in raw:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def run(rules_path, root=".", write=False, check=False, show=(), only=None, out=print) -> int:
    root = os.path.abspath(root)
    rules = Rules(rules_path, root)
    only_re = glob_re(only) if only else None
    files, skipped = [], 0
    for path in tracked(root):
        if rules.excluded(rules.before(path)) or rules.excluded(path):
            continue
        text = read_text(os.path.join(root, path))
        if text is None:
            skipped += 1
            continue
        files.append(File(rules, path, text))

    listed = [f for f in files if only_re is None or only_re.match(f.was)]
    changed = [f for f in listed if f.new != f.text]
    moves = [f for f in listed if f.to != f.path]
    undecided = [(f, o) for f in listed for o in f.occs if o.sense is None]
    errors = [(f, e) for f in listed for e in f.errors]
    banned = [(f, b) for f in listed for b in f.banned]
    dest = collections.Counter(f.to for f in files)
    for f in moves:
        if dest[f.to] > 1 or os.path.exists(os.path.join(root, f.to)):
            errors.append((f, f"its move lands on a file that is there: {f.to}"))
    for e in rules.edits:
        if not e["hits"] and not e["done"] and \
                not any(g.match(f.was) for f in files for g in e["files"]):
            errors.append((None, f"edit {e['n']} names no file of the tree: {e['name']}"))

    out(f"reword: {rules.title}")
    out(f"  root {root}" + (f" (tree {', '.join(sorted(rules.trees))})" if rules.trees else "")
        + f": {len(files)} text files read, {skipped} not text")
    senses = collections.Counter()
    for f in listed:
        for o in f.occs:
            to = None if o.sense is None else o.family.senses[o.sense]
            senses[(o.family.name, o.sense or "undecided", "kept" if to == "keep" else
                    "" if to is None else "-> " + "/".join(sorted(set(to.values()))[:3]))] += 1
    out("by sense:")
    for (fam, sense, what), n in sorted(senses.items()):
        out(f"  {fam}.{sense:<12} {n:5}  {what}")
    if rules.rename:
        out(f"  renamed identifiers {sum(f.renamed for f in listed):5}")
    out(f"by file: {len(changed)} to change, {len(moves)} to move")
    for f in listed:
        n = sum(1 for o in f.occs if o.new is not None) + f.renamed
        kept = sum(1 for o in f.occs if o.sense is not None and o.new is None)
        ask = sum(1 for o in f.occs if o.sense is None)
        if f.new != f.text or f.to != f.path or ask:
            out(f"  {f.path}" + (f" -> {f.to}" if f.to != f.path else "") + f": {n} changed"
                + (", edited" if f.edited else "") + f", {kept} kept"
                + (f", {ask} undecided" if ask else ""))
    out("by rule:")
    for r in rules.rules:
        out(f"  {r.hits:5}  {r.label()}")
    for e in rules.edits:
        out(f"  {e['hits']:5}  edit {e['n']} in {e['name']}"
            + (f" (done already in {e['done']})" if e["done"] else ""))
    idle = [r for r in rules.rules if not r.hits]
    if idle and only_re is None:
        out(f"rules that decided nothing: {', '.join('#' + str(r.n) for r in idle)}")
    clashes = [(f, c) for f in listed for c in f.clash]
    if clashes:
        out(f"names to look at: {len(clashes)}")
        for f, c in clashes:
            out(f"  {f.path}: {c}")
    for what in show:
        out(f"occurrences ({what}):")
        for f in listed:
            for o in f.occs:
                state = "undecided" if o.sense is None else "changed" if o.new is not None else "kept"
                if what not in ("all", state, o.sense):
                    continue
                n, line = f.line_of(o)
                by = o.by.n if isinstance(o.by, Rule) else o.by
                out(f"  {f.path}:{n}: {o.sense or '?'} (#{by}): {line}")
    out(f"undecided: {len(undecided)}")
    for f, o in undecided:
        n, line = f.line_of(o)
        out(f"  {f.path}:{n}: {line}" + ("" if o.note == "undecided" else f"   <- {o.note}"))
    if banned:
        out(f"banned text that would be left: {len(banned)}")
        for f, (n, src, why) in banned:
            out(f"  {f.to}:{n}: {src}" + (f" ({why})" if why else ""))
    if errors:
        out(f"errors: {len(errors)}")
        for f, e in errors:
            out(f"  {f.path + ': ' if f else ''}{e}")

    if check:
        left = len(changed) + len(moves) + len(undecided) + len(banned) + len(errors)
        out("check: " + ("nothing to change, nothing undecided" if not left else
                         f"{len(changed)} files to change, {len(moves)} to move, "
                         f"{len(undecided)} undecided, {len(banned)} banned, {len(errors)} errors"))
        return 1 if left else 0
    if not write:
        return 0
    if errors:
        out("nothing written: mend the errors first")
        return 2
    for f in files:
        if f.to != f.path:
            os.makedirs(os.path.dirname(os.path.join(root, f.to)) or root, exist_ok=True)
            if git(root, "mv", f.path, f.to).returncode:
                os.replace(os.path.join(root, f.path), os.path.join(root, f.to))
        if f.new != f.text:
            with open(os.path.join(root, f.to), "wb") as fh:
                fh.write(f.new.encode("utf-8"))
    out(f"written: {sum(1 for f in files if f.new != f.text)} files changed, "
        f"{sum(1 for f in files if f.to != f.path)} moved")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Rename a vocabulary across a git tree, from a "
                                 "rules file (python tools/reword.py with no words: the guide).")
    ap.add_argument("rules", nargs="?", help="the rules file (tools/reword/NAME.toml)")
    ap.add_argument("--root", default=".", help="the tree (default: the current folder)")
    ap.add_argument("--write", action="store_true", help="apply the rename")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 while anything is left to change or to decide")
    ap.add_argument("--show", action="append", default=[], metavar="WHAT",
                    help="list occurrences: changed, kept, all, or a sense's name")
    ap.add_argument("--only", metavar="GLOB", help="report these files only")
    a = ap.parse_args(argv)
    if not a.rules:
        print(__doc__)
        return 0
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    try:
        return run(a.rules, a.root, a.write, a.check, a.show, a.only)
    except RulesError as e:
        print(f"reword: {a.rules}: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
