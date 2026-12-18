"""Write ``docs/API.md`` from ``fk.api.__all__`` (B18: the list of what a script may call is
generated from the code).

    python tools/api_doc.py            # writes docs/API.md
    python tools/api_doc.py --check    # exits 1 when docs/API.md is not what the code says

Each name gets its signature (``inspect``) and the first paragraph of its docstring, under the
group ``fk/api.py`` puts it in: the ``# -- title --`` comments of that file name the groups of
the calls it assigns; what it imports as it is goes under "Data shapes" (classes), "Functions
imported as they are" and "Constants".
"""
from __future__ import annotations

import ast
import dataclasses
import inspect
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import fk.api as api                                         # noqa: E402

OUT = os.path.join(ROOT, "docs", "API.md")
SECTION = re.compile(r"^#\s*--\s*(.*?)\s*-+\s*$")


def _sections(source: str) -> list:
    """[(line, title)] for each ``# -- title ---`` comment of api.py."""
    out = []
    for n, line in enumerate(source.splitlines(), 1):
        m = SECTION.match(line.strip())
        if m:
            out.append((n, m.group(1)))
    return out


def _first_paragraph(obj) -> str:
    doc = inspect.getdoc(obj) or ""
    para = doc.strip().split("\n\n")[0]
    return " ".join(line.strip() for line in para.splitlines()).strip()


def _plain(v) -> str:
    """A default as a script would write it: no memory addresses."""
    if callable(v) and hasattr(v, "__qualname__") and not inspect.isclass(v):
        return v.__qualname__
    text = repr(v)
    return re.sub(r" at 0x[0-9A-Fa-f]+", "", text)


def _signature(name: str, obj) -> str:
    """``name(params) -> return`` with annotations as written (no quotes round them)."""
    try:
        sig = inspect.signature(obj)
    except (TypeError, ValueError):
        return f"{name}(...)"
    parts, star = [], False
    for p in sig.parameters.values():
        if p.kind is p.KEYWORD_ONLY and not star:
            parts.append("*")
            star = True
        if p.kind is p.VAR_POSITIONAL:
            star = True
        text = {p.VAR_POSITIONAL: "*", p.VAR_KEYWORD: "**"}.get(p.kind, "") + p.name
        if p.annotation is not p.empty:
            text += f": {p.annotation if isinstance(p.annotation, str) else p.annotation.__name__}"
        if p.default is not p.empty:
            text += (" = " if p.annotation is not p.empty else "=") + _plain(p.default)
        parts.append(text)
    ret = ""
    if sig.return_annotation is not sig.empty:
        r = sig.return_annotation
        ret = f" -> {r if isinstance(r, str) else getattr(r, '__name__', r)}"
    return f"{name}({', '.join(parts)}){ret}"


def _fields(cls) -> list:
    out = []
    for f in dataclasses.fields(cls):
        t = f.type if isinstance(f.type, str) else getattr(f.type, "__name__", str(f.type))
        if f.default is not dataclasses.MISSING:
            default = _plain(f.default)
        elif f.default_factory is not dataclasses.MISSING:         # type: ignore[misc]
            default = f"{getattr(f.default_factory, '__name__', 'factory')}()"
        else:
            default = ""
        out.append((f.name, t, default))
    return out


def _entry(name: str, obj) -> list:
    lines = []
    if inspect.isclass(obj):
        lines.append(f"### `{name}`")
        lines.append("")
        para = _first_paragraph(obj)
        if para:
            lines += [para, ""]
        if dataclasses.is_dataclass(obj):
            fs = _fields(obj)
            if fs:
                lines += ["| field | type | default |", "|---|---|---|"]
                lines += [f"| `{n}` | `{t}` | {('`' + d + '`') if d else ''} |" for n, t, d in fs]
                lines.append("")
        else:
            sig = _signature(name, obj)
            if not sig.endswith("()") and not sig.endswith("(...)"):
                lines += ["```python", sig, "```", ""]
    elif callable(obj):
        lines += [f"### `{name}`", "", "```python", _signature(name, obj), "```", ""]
        para = _first_paragraph(obj)
        if para:
            lines += [para, ""]
    else:
        lines += [f"### `{name}`", ""]
        para = f"A value of type `{type(obj).__name__}`: `{_short(obj)}`."
        lines += [para, ""]
    return lines


def _short(v) -> str:
    text = _plain(v)
    return text if len(text) <= 120 else text[:117] + "..."


def render() -> str:
    path = os.path.join(ROOT, "fk", "api.py")
    with open(path, encoding="utf-8") as f:
        source = f.read()
    tree = ast.parse(source)
    marks = _sections(source)
    public = set(api.__all__)

    def title_at(line: int) -> str | None:
        t = None
        for n, title in marks:
            if n < line:
                t = title
        return t

    groups: dict = {}                    # title -> [name]
    order: list = []
    seen: set = set()

    def put(title, name):
        if name in seen or name not in public:
            return
        seen.add(name)
        if title not in groups:
            groups[title] = []
            order.append(title)
        groups[title].append(name)

    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            for a in node.names:
                name = a.asname or a.name
                obj = getattr(api, name, None)
                if inspect.isclass(obj):
                    put("Data shapes", name)
                elif callable(obj):
                    put("Functions imported as they are", name)
                else:
                    put("Constants", name)
        elif isinstance(node, ast.Assign):
            title = title_at(node.lineno)
            for t in node.targets:
                if isinstance(t, ast.Name):
                    put(title or "Other", t.id)
    for name in api.__all__:             # anything the ast did not place
        put("Other", name)

    out = ["# The API of a make script", "",
           "Generated from `fk/api.py` by `tools/api_doc.py` (B18): do not edit by hand.", "",
           "```python", "from fk.api import *", "```", "",
           "Each step is a function from documented data to documented data (B8); a step never "
           "changes what it was given (B19). A design problem comes back as a `Finding` in "
           "the result, never as an exception (B16); only `Misuse` and `Broken` raise. "
           "Under `fk compile` every step is wrapped by the run context (B20); run bare, the same "
           "call returns the same value (B21).", ""]
    late = ("Data shapes", "Functions imported as they are", "Constants", "Other")
    for title in [t for t in order if t not in late] + [t for t in late if t in groups]:
        out += [f"## {title[:1].upper() + title[1:]}", ""]
        for name in groups[title]:
            out += _entry(name, getattr(api, name))
    out += ["## Everything, in one list", "",
            ", ".join(f"`{n}`" for n in sorted(public)), ""]
    return "\n".join(out).rstrip() + "\n"


def main(argv) -> int:
    text = render()
    if "--check" in argv:
        try:
            with open(OUT, encoding="utf-8") as f:
                same = f.read() == text
        except OSError:
            same = False
        if not same:
            print("docs/API.md is not what fk/api.py says: run python tools/api_doc.py")
        return 0 if same else 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"wrote {OUT}: {len(api.__all__)} names")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
