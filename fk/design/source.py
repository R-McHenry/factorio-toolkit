"""Source files and what is in scope in each (M1, M2, M7, M29, B2).

A compile reads source files only (B2). ``load`` reads a ``.fk`` file and follows its imports;
the library (``fk.library``) is found by name with no path (M29): ``import Assembler from
"machines.fk"`` looks beside the importing file first, then in the library. Nothing in the
library is known to the core by name.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..lang import syntax

__all__ = ["Scope", "Source", "load", "library_path"]


@dataclass(frozen=True)
class Scope:
    """The names a file can use as kinds: its own modules and kinds, and what it imported."""
    file: str
    modules: object        # name -> (file path, syntax.Module)
    kinds: object          # name -> (file path, syntax.KindDef)
    interfaces: object = field(default_factory=dict)   # name -> (file path, syntax.Interface): M45


@dataclass(frozen=True)
class Source:
    """Every file a design reads, parsed, with its content hash (U2)."""
    top: str               # the path of the file whose top level is the design
    files: object          # path -> syntax.File
    scopes: object         # path -> Scope
    shas: tuple            # ((path, sha256), ...), sorted


def library_path(name: str) -> str | None:
    """The path of a library file by name, or None."""
    import os
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", name)
    return p if os.path.exists(p) else None


def load(path: str) -> Source:
    """A ``.fk`` file and everything it imports. Raises ``FkSyntaxError`` for source that cannot
    be read (J6): a refused line, an import of a file or a name that is not there, an import
    cycle, an import of a name the file defines itself."""
    # TEST: M2 import NAME from "FILE" brings in a module or a kind of another file
    # TEST: M29 a library module is imported like a player's own; a copy beside the file wins
    import hashlib
    import os
    from ..lang.parser import parse, FkSyntaxError
    files, shas, order = {}, {}, []

    def read(p, chain):
        p = os.path.abspath(p)
        if p in chain:
            raise FkSyntaxError(p, 0, "import cycle: " + " -> ".join(chain + (p,)))
        if p in files:
            return p
        with open(p, "rb") as f:
            raw = f.read()
        shas[p] = hashlib.sha256(raw).hexdigest()
        files[p] = parse(raw.decode("utf-8"), p)
        for imp in files[p].imports:
            read(resolve(p, imp), chain + (p,))
        order.append(p)
        return p

    def resolve(importer, imp):
        beside = os.path.join(os.path.dirname(importer), imp.file)
        if os.path.exists(beside):
            return os.path.abspath(beside)
        lib = library_path(imp.file)
        if lib:
            return os.path.abspath(lib)
        raise FkSyntaxError(importer, imp.line, f"import from {imp.file!r}: no such file beside "
                            "this one or in the library")

    top = read(path, ())
    scopes = {}
    for p in order:                               # imported files first
        f = files[p]
        modules = {m.name: (p, m) for m in f.modules}
        kinds = {k.name: (p, k) for k in f.kinds}
        faces = {i.name: (p, i) for i in f.interfaces}
        own = {name: v[1] for d in (modules, kinds, faces) for name, v in d.items()}
        for imp in f.imports:
            src = resolve(p, imp)
            sf = files[src]
            for name in imp.names:
                if name in own:            # M2: one name, one thing: the own one would win unseen
                    raise FkSyntaxError(p, imp.line, f"import of {name} from {imp.file!r}: this "
                                        f"file defines {name} itself (line {own[name].line}), and "
                                        "every use of the name would mean that one, its own "
                                        "included; give the file's one another name")
                mod = next((m for m in sf.modules if m.name == name), None)
                kind = next((k for k in sf.kinds if k.name == name), None)
                face = next((i for i in sf.interfaces if i.name == name), None)
                if mod is None and kind is None and face is None and sf.top is not None \
                        and name == os.path.splitext(os.path.basename(src))[0].capitalize():
                    mod = sf.top                  # a file's body is a module (M1)
                if mod is not None:
                    modules.setdefault(name, (src, mod))
                elif kind is not None:
                    kinds.setdefault(name, (src, kind))
                elif face is not None:
                    faces.setdefault(name, (src, face))
                else:
                    raise FkSyntaxError(p, imp.line, f"{imp.file} has no module, kind or "
                                        f"interface {name}")
        scopes[p] = Scope(p, modules, kinds, faces)
    return Source(top, files, scopes, tuple(sorted(shas.items())))
