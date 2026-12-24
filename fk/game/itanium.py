"""Where the Linux build of the game keeps the members of its classes (X23), worked out on Windows.

    python -m fk.game.itanium                          # what the table would be, beside Windows'
    python -m fk.game.itanium --build ID [--build ID]  # writes it, for the Linux builds ID

The Linux executable says nothing of its classes. ``factorio.pdb``, beside the Windows one, says it
all: each class's bases, and its members with their types, in order. Both are built from the same
source, so for the same version of the game a class has the same members in both, and only the
compiler's rules and its library's types differ. This works a class out anew, member by member, by
the rules of the Linux compiler (the Itanium C++ ABI, as clang and gcc have it on x86-64):

- a base takes the room its members take, not its size: what follows may stand in the rest of it.
  A base of plain data (no base, virtual method or constructor) keeps its size;
- a base with nothing in it takes no room;
- the types of ``std`` have the sizes libstdc++ gives them (``_STD``).

The table goes into ``memory_linux.json`` under the game's version. Its builds are the ids of the
Linux executables it is for (``readelf -n factorio``, or ``fk.game.elf``), headless or not. The id
alone lets a game be read, so hold the table against one first: ``tests/test_game_memory.py`` on
Linux with ``FK_LIVE=1``.

What the symbols do not settle is in ``unsure``, and with any of it nothing is written: a virtual
base, a pointer to a member function (16 bytes on Linux, 8 on Windows), ``long``, bit-fields that
do not fill their type, a member further on than its type asks for, a type of ``std`` with no known
size. A member that only one of the two builds has would not be seen here at all; the live
comparison shows it.
"""
from __future__ import annotations

import ctypes
import json
import os
import re
import sys

from . import memory_map
from .pdb import (DATAKIND, EXE, TI_GET_BASETYPE, TI_GET_BITPOSITION, TI_GET_COUNT,
                  TI_GET_DATAKIND, TI_GET_LENGTH, TI_GET_OFFSET, TI_GET_TYPEID,
                  TI_GET_UDTKIND, TI_GET_VIRTUALBASECLASS, Pdb)

__all__ = ["Layouts"]

#: types of libstdc++ on x86-64: how their names begin -> (size, alignment)
_STD = [(re.compile("std::" + k), v) for k, v in (
    (r"basic_string<", (32, 8)), (r"basic_string_view<", (16, 8)), (r"span<", (16, 8)),
    (r"vector<bool,", (40, 8)), (r"vector<", (24, 8)), (r"(multi)?(map|set)<", (48, 8)),
    (r"unordered_(multi)?(map|set)<", (56, 8)), (r"(move_only_)?function<", (32, 8)),
    (r"list<", (24, 8)), (r"(deque|queue|stack)<", (80, 8)), (r"(shared|weak)_ptr<", (16, 8)),
    (r"(recursive_)?(timed_)?mutex$", (40, 8)), (r"shared_mutex$", (56, 8)),
    (r"condition_variable$", (48, 8)), (r"thread$", (8, 8)), (r"jthread$", (16, 8)),
    (r"exception_ptr$", (8, 8)), (r"any$", (16, 8)), (r"filesystem::path$", (40, 8)),
    (r"atomic_flag$", (1, 1)), (r"(shared_)?(future|promise)<", (16, 8)))]
#: types of ``std`` that are worked out from their members like any other
_OPEN = re.compile(r"std::(pair|array|tuple|optional|variant|chrono::|complex|_|less|allocator|"
                   r"default_delete|char_traits|integral_constant|initializer_list|monostate|ratio|"
                   r"reference_wrapper)")
_BASIC, _POINTER, _ARRAY, _ENUM, _UDT, _TYPEDEF = 16, 14, 15, 12, 11, 17
_METHOD, _DATA, _BASE, _VTABLE = 5, 7, 18, 25
_LONG = (13, 14)
_UNION = 2


def _up(n: int, to: int) -> int:
    return -(-n // to) * to


class _Type:
    """A type as Linux has it: its size and alignment, ``end`` where its own members end (what
    follows a base may begin there), and where its members and its bases are."""

    def __init__(self, size, align, end=None, *, dynamic=False, empty=False, plain=False,
                 at=None, bases=()):
        self.size, self.align, self.end = size, align, size if end is None else end
        self.dynamic, self.empty, self.plain = dynamic, empty, plain
        self.at, self.bases = at or {}, bases


def _own(name: str) -> str:
    """A class's name without what it stands in: ``Node`` of ``Set<A::B>::Node``."""
    depth, at = 0, 0
    for i, c in enumerate(name):
        depth += (c == "<") - (c == ">")
        if c == ":" and not depth:
            at = i + 1
    return name[at:]


class Layouts:
    """The layouts of a ``Pdb``'s classes on Linux."""

    def __init__(self, pdb: Pdb):
        self.pdb = pdb
        self._types: dict = {}
        #: {a type: why its layout is not certain}, of the types asked for and those they hold
        self.unsure: dict = {}

    def offset(self, cls: str, name: str) -> int:
        """Where member ``name`` of class ``cls`` is, its bases' members included; ``@Base``:
        where that base class begins."""
        def look(idx):
            t = self.of(idx)
            if name in t.at:
                return t.at[name]
            for at, base in t.bases:
                if name == "@" + self.pdb.type_name(base):
                    return at
                got = look(base)
                if got is not None:
                    return at + got
            return None
        got = look(self.pdb.type_index(cls))
        if got is None:
            raise KeyError(f"{cls}.{name}")
        return got

    def size(self, cls: str) -> int:
        return self.of(self.pdb.type_index(cls)).size

    # -- types ---------------------------------------------------------------------------------

    def _doubt(self, idx, why: str):
        self.unsure.setdefault(self.pdb.type_name(idx), why)

    def of(self, idx: int) -> _Type:
        if idx not in self._types:
            self._types[idx] = self._work_out(idx)
        return self._types[idx]

    def _work_out(self, idx) -> _Type:
        p = self.pdb
        tag, size = p.tag(idx), p.size(idx) or 0
        if tag == _UDT:
            return self._std(idx, p.type_name(idx), size) or self._class(idx, size)
        if tag == _TYPEDEF:
            return self.of(p._ti(idx, TI_GET_TYPEID))
        if tag == _ARRAY:
            one = self.of(p._ti(idx, TI_GET_TYPEID))
            return _Type(one.size * p._ti(idx, TI_GET_COUNT), one.align)
        if tag == _POINTER and size == 8 or tag == _ENUM and size:
            return _Type(size, size)
        if tag == _BASIC and size and p._ti(idx, TI_GET_BASETYPE) not in _LONG:
            return _Type(size, size)
        self._doubt(idx, f"what it is on Linux is not known (tag {tag}, {size} bytes)")
        return _Type(size or 1, min(size, 8) or 1)

    def _std(self, idx, name, size):
        """A type of the library, None for one that is as its members make it."""
        if not name.startswith("std::"):
            return None
        for pattern, known in _STD:
            if pattern.match(name):
                return _Type(*known)
        if name.startswith("std::unique_ptr<") and size == 8 or name.startswith("std::atomic<"):
            return _Type(size, size)
        bits = re.match(r"std::bitset<(\d+)>", name)
        if bits:
            return _Type(8 * max(1, _up(int(bits[1]), 64) // 64), 8)
        if name.startswith("std::optional<"):
            held = self._held(idx)
            if held is not None:
                return _Type(_up(held.size + 1, held.align), held.align)
        if not _OPEN.match(name):
            self._doubt(idx, "a type of the library with no known size on Linux")
        return None

    def _held(self, idx):
        """The type an optional holds."""
        p = self.pdb
        for c in p.children(idx):
            if p.tag(c) == _DATA and p._name(c) == "_Value":
                return self.of(p._ti(c, TI_GET_TYPEID))
            got = self._held(p._ti(c, TI_GET_TYPEID)) if p.tag(c) == _BASE else None
            if got is not None:
                return got
        return None

    def _parts(self, idx) -> tuple:
        """A class's ``[(where, type)]`` of its bases, ``[(where, bit, bits, type, name)]`` of its
        members, both as on Windows, and whether it has a virtual table of its own."""
        p = self.pdb
        bases, members, virtual = [], [], False
        for c in p.children(idx):
            tag = p.tag(c)
            if tag == _BASE:
                if p._ti(c, TI_GET_VIRTUALBASECLASS):
                    self._doubt(idx, "it has a virtual base")
                bases.append((p._ti(c, TI_GET_OFFSET) or 0, p._ti(c, TI_GET_TYPEID)))
            elif tag == _DATA and DATAKIND.get(p._ti(c, TI_GET_DATAKIND)) == "member":
                bit = p._ti(c, TI_GET_BITPOSITION)
                members.append((p._ti(c, TI_GET_OFFSET), bit, bit is not None and p._ti(
                    c, TI_GET_LENGTH, ctypes.c_uint64), p._ti(c, TI_GET_TYPEID), p._name(c)))
            elif tag == _VTABLE:
                virtual = True
        members.sort(key=lambda m: (m[0], m[1] or 0))
        return bases, members, virtual

    def _built(self, idx) -> bool:
        """Whether the class has a constructor, its own or one the compiler had to write."""
        own = _own(self.pdb.type_name(idx))
        return any(self.pdb.tag(c) == _METHOD and self.pdb._name(c) == own
                   for c in self.pdb.children(idx))

    def _class(self, idx, size: int) -> _Type:
        p = self.pdb
        bases, members, virtual = self._parts(idx)
        groups = _groups(members, p.size)
        union = p._ti(idx, TI_GET_UDTKIND) == _UNION

        def natural(t):
            return self.of(t).align
        align_of = self._as_windows(idx, size, bases, groups, virtual, union, natural)
        if union:
            align = max([align_of(m[3]) for m in members] or [1])
            return _Type(_up(max([self.of(m[3]).size for m in members] or [1]), align), align,
                         at={m[4]: 0 for m in members})

        # the bases: first the one whose virtual table is the class's too, then in order
        held = [(b, self.of(b)) for _at, b in bases]
        first = next((x for x in held if x[1].dynamic), None)
        end, align, placed = 0, 1, []
        if first:
            held.remove(first)
            held.insert(0, first)
        elif virtual:
            end = align = 8
        for b, t in held:
            at = 0 if t.empty else _up(end, t.align)
            placed.append((at, b))
            align = max(align, t.align)
            if not t.empty:
                end = at + (t.size if t.plain else t.end)
        if len({b for b, t in held if t.empty}) != sum(t.empty for _b, t in held):
            self._doubt(idx, "it has one empty base twice")

        for g in groups:
            if g[0][1] is not None:
                if max(m[1] + m[2] for m in g) != 8 * self.of(g[0][3]).size:
                    self._doubt(idx, "its bit-fields do not fill their type")
            elif any(m[0] != g[0][0] for m in g) and any(
                    self.of(m[3]).size != p.size(m[3]) for m in g):
                self._doubt(idx, "it has a union of structures with types of another size")
        at_of, end, wide = _put(groups, end, lambda t: self.of(t).size, align_of)
        align = max(align, wide)
        dynamic = virtual or bool(first)
        if not members and not dynamic and all(t.empty for _b, t in held):
            return _Type(1, align, 0, empty=True, bases=placed)
        return _Type(_up(end, align), align, end, dynamic=dynamic, at=at_of, bases=placed,
                     plain=not bases and not virtual and not self._built(idx))

    def _as_windows(self, idx, size, bases, groups, virtual, union, natural):
        """How the members are aligned: as their types ask, or, packed, not at all. It is so when
        the class laid out by the same rules with Windows' sizes is the one Windows has."""
        p = self.pdb
        first = max([at + (0 if self.of(b).empty else p.size(b) or 0) for at, b in bases]
                    or [8 if virtual else 0])
        least = max([self.of(b).align for _at, b in bases] or [8 if virtual else 1])
        members = [m for g in groups for m in g]
        why = ""
        for align_of in (natural, lambda _t: 1):
            if union:
                wide = max([align_of(m[3]) for m in members] or [1])
                end, at_of = max([p.size(m[3]) or 0 for m in members] or [1]), {}
            else:
                at_of, end, wide = _put(groups, first, p.size, align_of)
            wrong = next((m for m in members if at_of.get(m[4], m[0]) != m[0]), None)
            whole = _up(end, max(least, wide)) if members else size
            if wrong is None and whole == size:
                return align_of
            why = why or (f"{wrong[4]} is at {wrong[0]:#x} on Windows and not at "
                          f"{at_of[wrong[4]]:#x}" if wrong else
                          f"it has {size} bytes on Windows and not {whole}")
        self._doubt(idx, why)
        return natural


def _groups(members, size_of) -> list:
    """The members of a class in the lots that share their room: a lot is one member, the
    bit-fields in one unit of their type, or the members of a union with no name."""
    out: list = []
    over = -1
    for m in members:
        start, bit, _bits, t, _name = m
        last = out[-1][0] if out else None
        if last and (start < over if bit is None or last[1] is None else start == last[0]):
            out[-1].append(m)
        else:
            out.append([m])
        over = max(over, start + (size_of(t) or 0))
    return out


def _put(groups, end: int, size_of, align_of) -> tuple:
    """Lots of members one after another from ``end`` on: ``({name: where}, where they end, the
    widest alignment)``."""
    at_of, wide = {}, 1
    for g in groups:
        start = g[0][0]
        step = max(align_of(m[3]) for m in g)
        at = _up(end, step)
        for m in g:
            at_of[m[4]] = at + m[0] - start
        end = at + _up(max(m[0] - start + (size_of(m[3]) or 0) for m in g), step)
        wide = max(wide, step)
    return at_of, end, wide


def _version(exe: str) -> str:
    """The version of the game an executable belongs to."""
    with open(os.path.join(os.path.dirname(exe), "..", "..", "data", "base", "info.json"),
              encoding="utf-8") as f:
        return json.load(f)["version"]


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m fk.game.itanium", description=__doc__.split(
        "\n")[0])
    ap.add_argument("exe", nargs="?", default=EXE, help="factorio.exe, with its symbols beside it")
    ap.add_argument("--build", action="append", default=[], metavar="ID",
                    help="the id of a Linux build of the same version: write its table")
    opts = ap.parse_args(argv)
    pdb = Pdb(opts.exe)
    linux = Layouts(pdb)
    table = memory_map.laid_out(linux.offset, linux.size, pdb)
    windows = memory_map.laid_out(pdb.offset, lambda c: pdb.size(pdb.type_index(c)), pdb)
    for name, n in table.items():
        print(f"{name}: {n:#x}" + ("" if n == windows[name] else f"   ({windows[name]:#x} on "
                                                                 "Windows)"))
    for name, why in linux.unsure.items():
        print(f"not certain: {name}: {why}", file=sys.stderr)
    if linux.unsure:
        return 1
    if opts.build:
        version = _version(opts.exe)
        try:
            with open(memory_map.LINUX, encoding="utf-8") as f:
                known = json.load(f)
        except OSError:
            known = {}
        had = known.get(version, {}).get("builds", [])
        known[version] = {"builds": sorted({*had, *opts.build}), "table": table}
        with open(memory_map.LINUX, "w", encoding="utf-8", newline="\n") as f:
            json.dump(known, f, indent=1)
            f.write("\n")
        print(f"{memory_map.LINUX}: {version}, builds {', '.join(known[version]['builds'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
