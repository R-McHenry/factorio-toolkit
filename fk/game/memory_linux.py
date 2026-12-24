"""A game's memory on Linux (X23): what ``fk.game.memory`` asks of a process, answered there.

The process is read through ``/proc/<pid>/mem``, opened for reading only. The kernel allows that to
the user the game runs as; where ``kernel.yama.ptrace_scope`` is not 0, only to a parent of it.

The game is built there with another compiler (clang) and library (libstdc++), so its strings, its
maps, what it writes beside a class's virtual table and the code of a small method are not as they
are on Windows. What they have in common is in ``fk.game.memory``.
"""
from __future__ import annotations

import ctypes
import os
import re
import struct
from array import array

from . import elf
from .memory import _MOST, Unreadable, _Process

__all__ = ["Process"]

#: a method that returns nothing but a byte of its object, or 0: ``movzbl N(%rdi), %eax`` or
#: ``xor %eax, %eax``, with or without a frame round it
_TURN = re.compile(rb"(?:\x55\x48\x89\xe5)?(?:\x31\xc0|\x0f\xb6\x87(.{4})|\x0f\xb6\x47([\0-\x7f]))"
                   rb"\x5d?\xc3", re.S)


#: the places one ``process_vm_readv`` takes (the kernel's ``UIO_MAXIOV``)
_AT_ONCE = 1024


class Process(_Process):
    def __init__(self, pid: int):
        self.handle = None
        self._pid = int(pid)
        self._readv = getattr(ctypes.CDLL(None), "process_vm_readv", None)
        if self._readv is not None:
            self._readv.restype = ctypes.c_ssize_t
            self._readv.argtypes = [ctypes.c_int] + [ctypes.c_void_p, ctypes.c_ulong] * 2 \
                + [ctypes.c_ulong]
        self._pages: dict = {}
        try:
            exe = os.readlink(f"/proc/{int(pid)}/exe")
            with open(f"/proc/{int(pid)}/maps", encoding="utf-8", errors="surrogateescape") as f:
                rows = [line.rstrip("\n").split(None, 5) for line in f]
            self.handle = os.open(f"/proc/{int(pid)}/mem", os.O_RDONLY | os.O_CLOEXEC)
        except OSError as exc:
            raise Unreadable(f"process {pid} does not open for reading ({exc.strerror})") from None
        first = [int(r[0].split("-")[0], 16) for r in rows
                 if len(r) == 6 and r[5] == exe and not int(r[2], 16)]
        if not first:
            self.close()
            raise Unreadable(f"process {pid} does not say where its program is")
        self.base = min(first)

    def close(self):
        if self.handle is not None:
            os.close(self.handle)
            self.handle = None

    def copy(self, at: int, n: int) -> bytes:
        try:
            b = os.pread(self.handle, n, at)
        except (OSError, OverflowError, TypeError):
            b = b""
        if len(b) != n:
            raise Unreadable(f"nothing to read at {at:#x}")
        return b

    def gather(self, places, n: int) -> bytes:
        """The kernel copies just these bytes, a thousand places at a call. A few places, and what
        it does not give, are read by the page."""
        if self._readv is None or len(places) < 8:
            return super().gather(places, n)
        out = ctypes.create_string_buffer(n * len(places))
        for i in range(0, len(places), _AT_ONCE):
            part = places[i:i + _AT_ONCE]
            far = array("Q", [n]) * (2 * len(part))
            far[::2] = array("Q", part)
            near = array("Q", (ctypes.addressof(out) + i * n, n * len(part)))
            if self._readv(self._pid, near.buffer_info()[0], 1, far.buffer_info()[0], len(part),
                           0) != n * len(part):
                return super().gather(places, n)
        return out.raw

    def build(self) -> str:
        try:
            return elf.build_of(lambda at, n: self.copy(self.base + at, n))
        except ValueError as exc:
            raise Unreadable(f"the game that runs is {exc}") from None

    # -- the containers of the compiler's library ----------------------------------------------

    def text(self, at) -> str:
        """A ``std::string``: where its characters are, how many, and up to 15 of them itself."""
        b = self.read(at, 32)
        to, size, room = struct.unpack_from("<QQQ", b)
        if size > (15 if to == at + 16 else min(room, 1 << 16)):
            raise Unreadable(f"no text at {at:#x}")
        return (b[16:16 + size] if to == at + 16 else self.read(to, size)).decode("utf-8")

    def tree(self, at):
        """The nodes of a ``std::map``, in order: each entry's address (its key, then its
        value)."""
        node, size = self.u64(at + 16), self.u64(at + 40)       # the head's parent is the root
        if size > _MOST:
            raise Unreadable(f"no map at {at:#x}")
        out, stack = [], []
        while stack or node:
            while node:
                stack.append(node)
                if len(stack) > 200:
                    raise Unreadable(f"no map at {at:#x}")
                node = self.u64(node + 0x10)
            node = stack.pop()
            out.append(node + 0x20)
            if len(out) > size:
                raise Unreadable(f"no map at {at:#x}")
            node = self.u64(node + 0x18)
        if len(out) != size:
            raise Unreadable(f"no map at {at:#x}")
        return out

    def deque(self, at, size: int) -> list:
        """Where the members of a ``std::deque`` are, ``size`` bytes each, in order."""
        node, _first, _last, block, end, _f, _l, last = struct.unpack(
            "<QQQQQQQQ", self.read(at + 16, 64))
        room = max(1, 512 // size) * size       # what a block holds
        out: list = []
        while block < last:
            start = self.u64(block)
            out += range(node, start + room, size)
            block += 8
            if len(out) > _MOST:
                raise Unreadable(f"no queue at {at:#x}")
            node = self.u64(block)
        if not node <= end <= node + room or (end - node) % size:
            raise Unreadable(f"no queue at {at:#x}")
        return out + list(range(node, end, size))

    # -- what the compiler writes of a class ---------------------------------------------------

    def classes(self, table: int, at) -> tuple:
        one, many = (self.base + at[f"__cxxabiv1::{n}::`vftable'"]
                     for n in ("__si_class_type_info", "__vmi_class_type_info"))
        out: list = []

        def walk(info):
            if len(out) > 200:
                raise Unreadable(f"no class at {table:#x}")
            kind, name = struct.unpack("<QQ", self.read(info, 16))
            b = self.read(name, 256)
            out.append(b[:b.index(b"\0")].decode("ascii").lstrip("*0123456789"))
            if kind == one:
                walk(self.u64(info + 16))
            elif kind == many:
                for i in range(min(self.u32(info + 20), 200)):
                    walk(self.u64(info + 24 + 16 * i))
        walk(self.u64(table - 8))
        return tuple(out)

    def turn(self, code: bytes):
        got = _TURN.match(code)
        if got is None:
            return None
        far, near = got.groups()
        return int.from_bytes(far or near, "little") if far or near else -1
