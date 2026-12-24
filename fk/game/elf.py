"""The game's executable on Linux: which build it is and where its symbols are (X23).

    from fk.game.elf import Elf
    e = Elf(exe)
    e.build                                   # the id its linker gave it
    e.symbol("EntityGhost::getDirection")     # its offset in the module

The game ships with its symbol table. Its debug information is of lines alone: it names no class
and no member, so where a member is comes from elsewhere (``fk.game.itanium``).
"""
from __future__ import annotations

import mmap
import re
import struct

__all__ = ["Elf", "build_of"]

_LOAD, _NOTE = 1, 4


def _segments(read) -> list:
    """``(type, place in the file, address, length)`` of an executable's segments."""
    head = read(0, 64)
    if head[:4] != b"\x7fELF" or head[4:6] != b"\2\1" or head[18:20] != b"\x3e\0":
        raise ValueError("not an x86-64 Linux executable")
    at, = struct.unpack_from("<Q", head, 0x20)
    size, count = struct.unpack_from("<HH", head, 0x36)
    b = read(at, size * count)
    return [(t, place, address, length) for t, _flags, place, address, _p, length in (
        struct.unpack_from("<IIQQQQ", b, i * size) for i in range(count))]


def build_of(read) -> str:
    """The build an executable is, as its linker wrote it: ``read(at, n)`` reads its file, or its
    module in memory, where the notes stand as far from the start."""
    for kind, at, _address, length in _segments(read):
        b = read(at, length) if kind == _NOTE else b""
        k = 0
        while k + 12 <= len(b):
            name, size, word = struct.unpack_from("<III", b, k)
            to = k + 12 + (name + 3 & ~3)
            if word == 3 and b[k + 12:k + 12 + name] == b"GNU\0":
                return b[to:to + size].hex()
            k = to + (size + 3 & ~3)
    raise ValueError("an executable with no build id")


class Elf:
    def __init__(self, exe: str):
        with open(exe, "rb") as f:
            self._b = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        self.build = build_of(self._raw)
        self._parts = [(address, at, length) for kind, at, address, length in _segments(self._raw)
                       if kind == _LOAD]
        #: the address its pointers are written for
        self.base = min(p[0] for p in self._parts) & ~4095
        at, = struct.unpack_from("<Q", self._b, 0x28)
        size, count = struct.unpack_from("<HH", self._b, 0x3A)
        sections = [struct.unpack_from("<IIQQQQI", self._b, at + i * size) for i in range(count)]
        table = next((s for s in sections if s[1] == 2), None)      # the symbols, and their names
        if table is None:
            raise ValueError("an executable with no symbols")
        self._names = sections[table[6]][4:6]
        self._at = {name: value for name, _i, _o, part, value, _s in struct.iter_unpack(
            "<IBBHQQ", self._raw(table[4], table[5])) if part}

    def _raw(self, at: int, n: int) -> bytes:
        return self._b[at:at + n]

    def read(self, rva: int, n: int) -> bytes:
        """The file as it is laid out in memory."""
        for address, at, length in self._parts:
            k = rva + self.base - address
            if 0 <= k and k + n <= length:
                return self._raw(at + k, n)
        raise KeyError(f"bytes at {rva:#x}")

    def symbol(self, name: str) -> int:
        """Where a symbol is in the module, by the name ``fk.game.memory_map`` has for it."""
        word, past = _spelled(name)
        at, size = self._names
        want, k = word.encode() + b"\0", at - 1
        while True:
            k = self._b.find(want, k + 1, at + size)
            if k < 0:
                raise KeyError(name)
            if k - at in self._at:                      # else the end of a longer name
                return self._at[k - at] + past - self.base


def _class(name: str) -> str:
    """A class's name as symbols spell it: ``List<Item>`` is ``4ListI4ItemE``, and one in a
    namespace has both names."""
    out = ""
    for part in name.split("::"):
        head, inner = re.fullmatch(r"(\w+)(?:<(\w+)>)?", part).groups()
        out += f"{len(head)}{head}" + (f"I{len(inner)}{inner}E" if inner else "")
    return out


def _spelled(name: str) -> tuple:
    """A name as the symbols spell it, and how far past the symbol what it names begins: a
    variable, a class's ``\\`vftable'`` (an object points past the two words before its slots), a
    static member, or a method ``get...`` that is const and takes nothing."""
    cls, _, word = name.rpartition("::")
    if not cls:
        return word, 0
    if word == "`vftable'":
        return "_ZTV" + (f"N{_class(cls)}E" if "::" in cls else _class(cls)), 16
    if word.startswith("get"):
        return f"_ZNK{_class(cls)}{len(word)}{word}Ev", 0
    return f"_ZN{_class(cls)}{len(word)}{word}E", 0
