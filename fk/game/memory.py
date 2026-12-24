"""The game's own data, read where the game keeps it (X23).

A read through Lua has the game list what it holds, write it out as text and wait for the text to
be parsed. For a game that runs on this machine and stands still, the same data is there to be
copied: ``Memory`` opens the game's process for reading, follows ``fk.game.memory_map``'s table to
the map, and answers from the entities, statistics, networks and technologies themselves.
It cannot write: the process is opened with no right to.

    m = memory.of(game)             # None where it can't be read; memory.why_not(game) says why
    with m.look():                  # one moment of a paused game
        m.made_used("nauvis", "player")
        m.built_cells("nauvis", "player", {((3, 4), "inserter")})

What is read here is what a play asks at every look (K7); an area's entities, what they hold and
its ground are read by ``fk.game.memory_area``. It is the same data as Lua gives, by the same names;
what is not read here (most alerts, what is owed, power, how many of a thing there are) stays with
``fk.planner.record``.

``look()`` holds the copy to one tick: where the game moved meanwhile, or something is not where
the table says, it raises ``Unreadable`` and the caller reads through Lua.
"""
from __future__ import annotations

import contextlib
import os
import struct
import sys

from ..geom import boundary
from . import link, memory_map
from .memory_map import Unmapped
from .reading import GHOST, ORDERED_OUT, STANDING

__all__ = ["Memory", "Unreadable", "Moved", "of", "why_not", "drop", "failed"]

_PAGE = 4096
#: the most neighbouring pages one copy takes
_RUN = 256
_VM_READ, _QUERY = 0x0010, 0x0400
_U64 = struct.Struct("<Q")
_I64 = struct.Struct("<q")
_U32 = struct.Struct("<I")
_I32 = struct.Struct("<i")
_U16 = struct.Struct("<H")
_CHUNK = struct.Struct("<256Q")
#: more of anything than a game holds: a chain that has lost its way stops here
_MOST = 20_000_000


class Unreadable(RuntimeError):
    """The game's memory did not give an answer that can be used."""


class Moved(Unreadable):
    """The game ran while it was read: what was read is of no one tick. The next look may do."""

    def __init__(self, before: int, after: int):
        super().__init__(f"the game ran from tick {before} to {after} while it was read")


class _Process:
    """Another process's memory, read a page at a time and kept until ``clear``: on Windows; what
    is otherwise on Linux is in ``fk.game.memory_linux``."""

    def __init__(self, pid: int):
        import ctypes
        from ctypes import wintypes as wt
        self._ct = ctypes
        k = self._k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = wt.HANDLE
        k.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
        k.CloseHandle.argtypes = [wt.HANDLE]
        k.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                        ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        self.handle = k.OpenProcess(_VM_READ | _QUERY, False, int(pid))
        if not self.handle:
            raise Unreadable(f"process {pid} does not open for reading "
                             f"(error {ctypes.get_last_error()})")
        ps = ctypes.WinDLL("psapi", use_last_error=True)
        ps.EnumProcessModules.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD, ctypes.c_void_p]
        first, need = ctypes.c_void_p(), wt.DWORD()
        if not ps.EnumProcessModules(self.handle, ctypes.byref(first), ctypes.sizeof(first),
                                     ctypes.byref(need)):
            self.close()
            raise Unreadable(f"process {pid} does not say where its program is")
        self.base = first.value
        self._pages: dict = {}
        self._buf = ctypes.create_string_buffer(_RUN * _PAGE)

    def close(self):
        if self.handle:
            self._k.CloseHandle(self.handle)
            self.handle = None

    def build(self) -> str:
        """The build of the game that runs."""
        return memory_map.build_of(self.copy(self.base, _PAGE))

    def clear(self):
        self._pages.clear()

    def copy(self, at: int, n: int) -> bytes:
        """``n`` bytes as they are now."""
        buf = self._buf if n <= _RUN * _PAGE else self._ct.create_string_buffer(n)
        got = self._ct.c_size_t()
        if not self._k.ReadProcessMemory(self.handle, at, buf, n, self._ct.byref(got)) \
                or got.value != n:
            raise Unreadable(f"nothing to read at {at:#x}")
        return self._ct.string_at(buf, n)

    def read(self, at: int, n: int) -> bytes:
        if n > 4 * _PAGE:
            return self.copy(at, n)
        page, off = at >> 12, at & 4095
        have = self._pages.get(page)
        if have is None:
            have = self._pages[page] = self.copy(page << 12, _PAGE)
        if off + n <= _PAGE:
            return have[off:off + n]
        return have[off:] + self.read((page + 1) << 12, n - (_PAGE - off))

    def _fill(self, pages):
        """Those of ``pages`` that are not here yet, neighbours in one copy."""
        have, need = self._pages, sorted(pages - self._pages.keys())
        i = 0
        while i < len(need):
            j = i + 1
            while j < len(need) and need[j] == need[j - 1] + 1 and j - i < _RUN:
                j += 1
            try:
                b = self.copy(need[i] << 12, (j - i) << 12)
                for k in range(j - i):
                    have[need[i] + k] = b[k << 12:(k + 1) << 12]
            except Unreadable:
                if j - i == 1:
                    raise
                for k in need[i:j]:
                    have[k] = self.copy(k << 12, _PAGE)
            i = j

    def gather(self, places, n: int) -> bytes:
        """``n`` bytes from each of ``places``, end to end: what a thousand reads would give, in
        a few copies. ``n`` is at most a page."""
        need = {a >> 12 for a in places}
        need.update([a + n - 1 >> 12 for a in places])
        self._fill(need)
        pages, room = self._pages, _PAGE - n
        return b"".join([
            pages[a >> 12][a & 4095:(a & 4095) + n] if a & 4095 <= room
            else pages[a >> 12][a & 4095:] + pages[(a >> 12) + 1][:(a & 4095) - room]
            for a in places])

    def u64(self, at):
        return _U64.unpack(self.read(at, 8))[0]

    def i64(self, at):
        return _I64.unpack(self.read(at, 8))[0]

    def u32(self, at):
        return _U32.unpack(self.read(at, 4))[0]

    def i32(self, at):
        return _I32.unpack(self.read(at, 4))[0]

    def u16(self, at):
        return _U16.unpack(self.read(at, 2))[0]

    # -- the containers of the compiler's library ----------------------------------------------

    def text(self, at) -> str:
        """A ``std::string``: up to 15 characters stand in it, more where it points."""
        b = self.read(at, 32)
        size, room = struct.unpack_from("<QQ", b, 16)
        if size > 1 << 16 or size > room:
            raise Unreadable(f"no text at {at:#x}")
        return (b[:size] if room < 16 else self.read(_U64.unpack_from(b)[0], size)).decode("utf-8")

    def span(self, at) -> tuple:
        """A ``std::vector``: (its first byte's address, its length in bytes)."""
        a, b = struct.unpack("<QQ", self.read(at, 16))
        if b < a or b - a > _MOST * 8:
            raise Unreadable(f"no list at {at:#x}")
        return a, b - a

    def pointers(self, at) -> tuple:
        a, n = self.span(at)
        return struct.unpack(f"<{n // 8}Q", self.read(a, n - n % 8)) if n else ()

    def tree(self, at):
        """The nodes of a ``std::map``, in order: each entry's address (its key, then its
        value)."""
        head, size = struct.unpack("<QQ", self.read(at, 16))
        if size > _MOST:
            raise Unreadable(f"no map at {at:#x}")
        out, stack, node = [], [], self.u64(head + 8)       # the head's parent is the root
        while stack or not self.read(node + 0x19, 1)[0]:
            while not self.read(node + 0x19, 1)[0]:         # a leaf's child is the head, marked
                stack.append(node)
                node = self.u64(node)
            node = stack.pop()
            out.append(node + 0x20)
            if len(out) > size:
                raise Unreadable(f"no map at {at:#x}")
            node = self.u64(node + 0x10)
        return out

    def deque(self, at, size: int) -> list:
        """Where the members of a ``std::deque`` are, ``size`` bytes each, in order."""
        blocks, room, first, n = struct.unpack("<QQQQ", self.read(at + 8, 32))
        if n > _MOST or n and (not room or room & room - 1):
            raise Unreadable(f"no queue at {at:#x}")
        each = max(1, 16 // size)               # members in a block; the blocks go round
        return [self.u64(blocks + 8 * (i // each & room - 1)) + i % each * size
                for i in range(first, first + n)]

    # -- what the compiler writes of a class ---------------------------------------------------

    def classes(self, table: int, at) -> tuple:
        """The names of the class whose virtual table is at ``table`` and of its bases, nearest
        first."""
        base = self.base

        def name(rva):
            b = self.read(base + rva + 16, 256)
            return b[4:b.index(b"@@")].decode("ascii")          # .?AV<name>@@
        _sig, _off, _cd, _type, chain = struct.unpack("<IIIii", self.read(self.u64(table - 8), 20))
        count, bases = struct.unpack("<Ii", self.read(base + chain + 8, 8))
        if not 0 < count < 200:
            raise Unreadable(f"no class at {table:#x}")
        return tuple(name(self.i32(base + self.i32(base + bases + 4 * i))) for i in range(count))

    def turn(self, code: bytes):
        """Where the object keeps the byte that a method returns, from the method's code: -1 where
        it returns 0, None where it does something else."""
        if code.startswith(b"\xc6\x02\x00\x48\x8b\xc2\xc3"):
            return -1
        if code[:3] == b"\x0f\xb6\x81" and code[7:13] == b"\x88\x02\x48\x8b\xc2\xc3":
            return _U32.unpack_from(code, 3)[0]
        if code[:3] == b"\x0f\xb6\x41" and code[4:10] == b"\x88\x02\x48\x8b\xc2\xc3":
            return code[3]
        return None


def _open(pid: int) -> _Process:
    if os.name == "nt":
        return _Process(pid)
    from .memory_linux import Process
    return Process(pid)


#: what comes of data that is not what it was taken for
_MISREAD = (struct.error, UnicodeDecodeError, IndexError, KeyError, ZeroDivisionError)


class Memory:
    """One running game's data. Every answer is of the moment ``look()`` was entered."""

    def __init__(self, pid: int, exe: str):
        self.pid = int(pid)
        self.at = memory_map.of(exe)
        self.p = _open(pid)
        try:
            build = self.p.build()
            if build != self.at["build"]:
                raise Unreadable(f"the game that runs is build {build}, its file is build "
                                 f"{self.at['build']}")
        except BaseException:
            self.p.close()
            raise
        self._names: dict = {}          # a prototype's address -> its name; they stand for good
        self._turns: dict = {}          # a virtual table -> how its class keeps its direction
        self._lists: dict = {}
        self._cells: dict = {}
        from ..facts.catalog import Catalog
        self._catalog = Catalog.load()
        self._classes: dict = {}
        #: what is so of the game for as long as it runs: its prototypes' kinds
        self.fixed: dict = {}
        #: where things were at the last look: a guess that the next one starts from, and checks
        self.last: dict = {}
        #: what a reading of one moment keeps for the next one of the same moment
        self.kept: dict = {}
        self._inside = 0
        self.tick = 0

    def close(self):
        self.p.close()

    # -- one moment ----------------------------------------------------------------------------

    @contextlib.contextmanager
    def look(self):
        """One moment of the game: nothing read before counts, and the game's tick is the same
        when it is left as when it was entered, else what was read is not used."""
        if self._inside:
            try:
                yield self
            except _MISREAD as exc:
                raise Unreadable(f"the game's data does not read: {exc!r}") from exc
            return
        self._inside = 1
        try:
            self.p.clear()
            self.kept.clear()
            self.map = self._map()
            self._tick_at = self.map + self.at["Map.entityTick"]
            self.tick = _U64.unpack(self.p.copy(self._tick_at, 8))[0]
            self._surfaces = self._forces = None
            try:
                yield self
            except _MISREAD as exc:
                raise Unreadable(f"the game's data does not read: {exc!r}") from exc
            now = _U64.unpack(self.p.copy(self._tick_at, 8))[0]
            if now != self.tick:
                raise Moved(self.tick, now)
        finally:
            self._inside = 0

    def _map(self) -> int:
        p, at = self.p, self.at
        ctx = p.u64(p.base + at["global"])
        if ctx:
            scenario = p.u64(ctx + at["GlobalContext.scenario"])
            for m in (p.u64(scenario + at["Scenario.map"]) if scenario else 0,
                      p.u64(ctx + at["GlobalContext.map"])):
                if m:
                    return m
        raise Unreadable("the game has no map open")

    # -- names ---------------------------------------------------------------------------------

    def surface(self, name: str) -> int:
        if self._surfaces is None:
            self._surfaces = {self.p.text(s + self.at["Surface.name"]): s
                              for s in self.p.pointers(self.map + self.at["Map.surfaces"]) if s}
        if name not in self._surfaces:
            raise Unreadable(f"no surface {name}")
        return self._surfaces[name]

    def force(self, name: str) -> int:
        if self._forces is None:
            self._forces = {self.p.text(f + self.at["ForceData.name"]): f
                            for f in self.p.pointers(self.map + self.at["Map.forceManager"]
                                                     + self.at["ForceManager.allForces"]) if f}
        if name not in self._forces:
            raise Unreadable(f"no force {name}")
        return self._forces[name]

    def _name(self, prototype: int) -> str:
        got = self._names.get(prototype)
        if got is None:
            got = self._names[prototype] = self.p.text(prototype + self.at["PrototypeBase.name"])
        return got

    def class_of(self, table: int) -> tuple:
        """The class whose virtual table is at ``table`` and its bases, by name, nearest first:
        what the compiler wrote beside the table for the game's own casts."""
        got = self._classes.get(table)
        if got is None:
            got = self._classes[table] = self.p.classes(table, self.at)
        return got

    def form(self, *fields) -> tuple:
        """``(Struct, size)`` that takes ``fields``, ``("Class.member", format)`` each, out of the
        bytes of one object, in the order they stand in it."""
        text, at = "<", 0
        for name, fmt in fields:
            to = self.at.get(name, 0)
            if to < at:
                raise Unreadable(f"{name} is not where it was")
            text += f"{to - at}x{fmt}"
            at = to + struct.calcsize("<" + fmt)
        return struct.Struct(text), at

    def _of_list(self, kind: str, index: int) -> str:
        """The name of prototype ``index`` of a list the game keeps by number."""
        lst = self._lists.get(kind)
        if lst is None:
            lst = self._lists[kind] = self.p.pointers(
                self.p.base + self.at[f"PrototypeList<{kind}Prototype>::indexToPrototype"])
        return self._name(lst[index])

    def _item(self, key: int) -> str:
        """An item by its number: ``NAME``, or ``NAME:QUALITY`` above normal."""
        name, q = self._of_list("Item", key & 0xFFFF), self._of_list("Quality", key >> 16 & 0xFF)
        return name if q == "normal" else f"{name}:{q}"

    # -- what the force has --------------------------------------------------------------------

    def _counts(self, surface: str, force: str, member: str, kind: str) -> tuple:
        """The two totals of one of a force's statistics on a surface, by name: what came in and
        what went out."""
        p, at = self.p, self.at
        a, n = p.span(self.force(force) + at["ForceData.statistics"])
        k = p.u32(self.surface(surface) + at["Surface.index"]) * at["sizeof ForceStatistics"]
        flow = p.u64(a + k + at[f"ForceStatistics.{member}"]) if k < n else 0
        out: tuple = ({}, {})
        for got, part in zip(out, ("inputRunningCounts", "outputRunningCounts") if flow else ()):
            start, size = p.span(flow + at[f"{kind}Flow.{part}"])
            for key, count in struct.iter_unpack("<IxxxxQ", p.read(start, size) if size else b""):
                if count:               # each quality has its own: a name's are one here
                    name = self._of_list(kind, key & 0xFFFF)
                    got[name] = got.get(name, 0) + count
        return out

    def made_used(self, surface: str, force: str) -> tuple:
        """({item: count made}, {item: count used}) on the surface since the map began."""
        return self._counts(surface, force, "itemProductionStatistics", "Item")

    def kills_lost(self, surface: str, force: str) -> tuple:
        """({entity: how many it destroyed}, {entity: how many it lost}) there since then."""
        return self._counts(surface, force, "killCountStatistics", "Entity")

    def _on_surface(self, force: str, part: str, kind: str, surface: str) -> tuple:
        """The managers of a force that are the surface's."""
        p = self.p
        k = p.u32(self.surface(surface) + self.at["Surface.index"])
        return tuple(m for m in p.pointers(self.force(force) + self.at[f"ForceData.{part}"])
                     if m and p.u32(m + self.at[f"{kind}.surfaceIndex"]) == k)

    def networks(self, surface: str, force: str) -> tuple:
        """({item: count held}, (construction robots busy, idle), (logistic robots busy, idle))
        of the force's logistic networks on the surface."""
        p, at = self.p, self.at
        stock: dict = {}
        robots = {"Construction": [0, 0], "Logistic": [0, 0]}
        for manager in self._on_surface(force, "logisticManagers", "LogisticManager", surface):
            for net in p.pointers(manager + at["LogisticManager.networks"]):
                for entry in p.tree(net + at["LogisticNetwork.supply"]
                                    + at["LogisticSupply.itemStates"]):
                    state = p.u64(entry + 8)
                    n = sum(p.i64(state + at[f"LogisticSupplyItemState.{part}"])
                            for part in ("availableInStorages", "availableInProviders"))
                    if n:
                        name = self._item(p.u32(entry))
                        stock[name] = stock.get(name, 0) + n
                # the ones in a roboport are free; the count beside them is of the ones out
                for kind, both in robots.items():
                    both[0] += p.u32(net + at[f"LogisticNetwork.all{kind}RobotCount"])
                    both[1] += p.u32(net + at[f"LogisticNetwork.stationed{kind}Robots"])
        return stock, tuple(robots["Construction"]), tuple(robots["Logistic"])

    def research(self, force: str) -> tuple:
        """(the technology under way or "", its progress, the technologies done, by name)."""
        p, at = self.p, self.at
        f = self.force(force)
        a, n = p.span(p.u64(f + at["ForceData.technologies"]) + at["Technologies.indexToInstance"])
        done = []
        for t in range(a, a + n, at["sizeof Technology"]):
            proto = p.u64(t + at["Technology.prototype"])
            if not proto:
                continue
            # a technology of several levels counts from its first: it is done past its last
            first, last = p.u32(proto + at["TechnologyPrototype.level"]), \
                p.u32(proto + at["TechnologyPrototype.maxLevel"])
            if p.u32(t + at["Technology.researchCount"]) > last - first:
                done.append(self._name(proto))
        r = p.u64(f + at["ForceData.researchManager"])
        now = p.u64(r + at["ResearchManager.technologyInResearch"])
        if not now:
            return "", 0.0, tuple(sorted(done))
        # kept in units of research, of so many in all
        units, = struct.unpack("<d", p.read(r + at["ResearchManager.researchProgress"], 8))
        return (self._name(p.u64(now + at["Technology.prototype"])),
                units / max(1, p.u64(r + at["ResearchManager.numResearchUnits"])),
                tuple(sorted(done)))

    # -- what stands ---------------------------------------------------------------------------

    def _chunk(self, surface: int, cx: int, cy: int) -> int:
        """The chunk at (cx, cy), 0 where there is none."""
        p, at = self.p, self.at
        row = surface + at["Surface.@InfiniteRectangle<Chunk *>"]
        for k, size in ((cx, at["sizeof ChunkRow"]), (cy, 8)):
            low, high = p.i32(row + at["ChunkRow.lowIndex"]), p.i32(row + at["ChunkRow.highIndex"])
            data = p.u64(row + at["ChunkRow.data"])
            if not data or not low <= k < high:
                return 0
            row = data + (k - low) * size
        return p.u64(row)

    def _heads(self, surface: int, cx: int, cy: int) -> tuple:
        chunk = self._chunk(surface, cx, cy)
        return _CHUNK.unpack(self.p.read(chunk + self.at["Chunk.advancedTiles"], 2048)) \
            if chunk else ()

    def _on_blocks(self, surface: int, blocks) -> list:
        """The entities on blocks of 2 by 2 tiles: their chains are followed side by side, a link
        of each at a time."""
        at, chunks, nodes = self.at, {}, []
        for bx, by in blocks:
            key = (bx >> 4, by >> 4)
            if key not in chunks:
                chunks[key] = self._heads(surface, *key)
            if chunks[key] and (node := chunks[key][(bx & 15) * 16 + (by & 15)]):
                nodes.append(node)
        after, entity = at["EntityConnector.nextOnTile"], at["EntityConnector.entity"]
        low, n = min(after, entity), abs(after - entity) + 8
        u64, found = struct.Struct("<Q").unpack_from, {}
        for _ in range(_MOST):
            if not nodes:
                break
            b = self.p.gather([node + low for node in nodes], n)
            found.update((u64(b, i + entity - low)[0], None) for i in range(0, len(b), n))
            nodes = [node for i in range(0, len(b), n) if (node := u64(b, i + after - low)[0])]
        return list(found)

    def _turn(self, table: int, prototype: int):
        """How the class of a virtual table keeps its direction, from its own ``getDirection``:
        the offset it stands at, -1 where there is none, or a word for the two that work it out."""
        p, at = self.p, self.at
        turn = self._turns.get(table)
        if turn is None:
            code_at = p.u64(table + at["slot Entity::getDirection"])
            rva = code_at - p.base
            if rva == at["Turret::getDirection"]:
                turn = "turret"
            elif rva == at["CargoBay::getDirection"]:
                turn = "bay"
            else:
                turn = p.turn(p.read(code_at, 16))
                if turn is None:
                    raise Unreadable(f"{self._name(prototype)} keeps its direction in a way not "
                                     "known")
            self._turns[table] = turn
        return turn

    def _direction(self, e: int, prototype: int, turn=None) -> int:
        """An entity's direction: its class's own ``getDirection``, followed by its code."""
        p, at = self.p, self.at
        if turn is None:
            turn = self._turn(p.u64(e), prototype)
        if turn == -1:
            return 0
        if turn == "bay":
            return p.read(e + at["CargoBay.direction"], 1)[0] \
                if p.read(prototype + at["CargoBayPrototype.hasDirection"], 1)[0] else 0
        if turn == "turret":
            d = p.read(e + at["Turret.baseDirection"], 1)[0]
            if d != 16:
                return d
            # it was given none: the nearest its kind has to where it points
            o, flags = p.u32(e + at["Turret.orientation"]), p.u32(prototype
                                                                  + at["EntityPrototype.flags"])
            if flags & at["EntityPrototypeFlags.BUILDING_DIRECTION_8_WAY"]:
                return (o + 0x10000000 >> 28) & 0xE
            if flags & at["EntityPrototypeFlags.BUILDING_DIRECTION_16_WAY"]:
                return (o + 0x08000000 >> 28) & 0xF
            return (o + 0x20000000 >> 28) & 0xC
        return p.read(e + turn, 1)[0]

    def _cell(self, name: str, x: int, y: int, d: int):
        """The origin cell of an entity from its position in 256ths of a tile (G7), None for what
        a reading passes over (X1): what the catalog does not have, and rails."""
        k = (name, x, y, d)
        if k not in self._cells:
            cat, cell = self._catalog, None
            if cat.has_entity(name) and not cat.is_rail(name):
                size = cat.size(name)
                try:
                    cell = tuple(boundary.from_game(x / 256, y / 256, size,
                                                    d if size != (1, 1) else None))
                except ValueError:
                    pass
            self._cells[k] = cell
        return self._cells[k]

    def _force_id(self, force: str) -> int:
        return self.p.read(self.force(force) + self.at["ForceData.id"], 1)[0]

    def built_cells(self, surface: str, force: str, pieces) -> tuple:
        """What stands of ``pieces``, ``{(cell, name)}``: ``(the ones that are a ghost there, the
        ones that stand there, {(cell, name, direction)} of the ones that stand and are not
        ordered out)``. Only the ground under those cells is read: an entity covers its origin
        cell."""
        p, at = self.p, self.at
        s, fid = self.surface(surface), self._force_id(force)
        want = {(tuple(c[:2]), n) for c, n in pieces}
        names = {n for _c, n in want}
        ghosts, standing, facing = set(), set(), set()
        found = self._on_blocks(s, {(c[0] >> 1, c[1] >> 1) for c, _n in want})
        # what every entity has, in one copy: ore and trees need have no force at all
        proto, place, marks = at["Entity.prototype"], at["Entity.position"], at["Entity.usageBitMask"]
        n = max(proto, place, marks) + 8
        heads = p.gather(found, n) if found else b""
        u64 = struct.Struct("<Q").unpack_from
        ghost, tile = (at[k] + p.base for k in ("EntityGhost::`vftable'", "TileGhost::`vftable'"))
        kinds = [u64(heads, i)[0] for i in range(0, len(heads), n)]
        waits = [e for e, kind in zip(found, kinds) if kind == ghost]
        # a ghost holds the entity it is to be
        inner = _u64s(p, waits, at["EntityGhost.innerEntity"])
        body = dict(zip(waits, inner))
        body_is = dict(zip(inner, _u64s(p, inner, proto)))
        named, mine = {}, []
        for k, (e, kind) in enumerate(zip(found, kinds)):
            if kind == tile:
                continue
            is_ = body_is[body[e]] if kind == ghost else u64(heads, k * n + proto)[0]
            if is_ not in named:
                named[is_] = self._name(is_)
            if named[is_] in names:
                mine.append((k * n, body.get(e), body.get(e) or e, is_))
        owners = p.gather([b + at["EntityWithOwner.forceID"] for _i, _g, b, _is in mine], 1) \
            if mine else b""
        for (i, waiting, b, is_), owner in zip(mine, owners):
            if owner != fid:
                continue
            x, y = struct.unpack_from("<ii", heads, i + place)
            name, d = named[is_], self._direction(b, is_)
            cell = self._cell(name, x, y, d)
            if (cell, name) not in want:
                continue
            if waiting:
                ghosts.add((cell, name))
                continue
            standing.add((cell, name))
            if not struct.unpack_from("<H", heads, i + marks)[0] \
                    & at["EntityUsageBitMask.TO_BE_DECONSTRUCTED"]:
                facing.add((cell, name, d))
        return frozenset(ghosts), frozenset(standing), frozenset(facing)


def _u64s(p, places, more: int) -> tuple:
    """The number ``more`` bytes into each of ``places``."""
    return struct.unpack(f"<{len(places)}Q", p.gather([a + more for a in places], 8)) \
        if places else ()


# -- a game's memory -------------------------------------------------------------------------------

_OPEN: dict = {}            # pid -> its Memory, or the words why it has none

#: two of each kind of entity the force has on the surface, and of its ghosts and what is ordered
#: out: name, position, direction, state
_SOME = r"""
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
if not s or not f then rcon.print('{}') return end
local rows, had = {}, {}
for _, e in pairs(s.find_entities_filtered{force = f}) do
  local g = e.type == 'entity-ghost'
  if e.type ~= 'tile-ghost' then
    local st = g and @GHOST@ or e.to_be_deconstructed() and @OUT@ or @STANDING@
    local k = (g and e.ghost_type or e.type) .. st
    had[k] = (had[k] or 0) + 1
    if had[k] <= 2 then
      rows[#rows + 1] = {g and e.ghost_name or e.name, e.position.x, e.position.y, e.direction, st}
    end
  end
end
rcon.print(helpers.table_to_json({tick = game.tick, rows = rows}))
"""


def _differs(m: Memory, game) -> str:
    """What a few entities the game names itself are not, read from its memory; "" where all
    agree."""
    import json
    code = _SOME
    for k, v in (("SURFACE", game.surface), ("FORCE", game.force), ("GHOST", GHOST),
                 ("OUT", ORDERED_OUT), ("STANDING", STANDING)):
        code = code.replace(f"@{k}@", link.q(v))
    got = json.loads(game.lua(code).strip() or "{}")
    if not got:
        return "the game has no such surface or force"
    want = set()
    for name, x, y, d, state in got.get("rows") or ():
        cell = m._cell(name, round(x * 256), round(y * 256), int(d))
        if cell is not None:
            want.add((cell, name, int(d), state))
    with m.look():
        if m.tick != got["tick"]:
            return f"tick {m.tick}, where the game says {got['tick']}"
        ghosts, standing, facing = m.built_cells(game.surface, game.force,
                                                 {(c, n) for c, n, _d, _s in want})
    for c, n, d, state in sorted(want):
        ok = ((c, n) in ghosts if state == GHOST else (c, n, d) in facing
              if state == STANDING else (c, n) in standing)
        if not ok:
            return f"no {n} {state} at {c[0]},{c[1]} facing {d}"
    return ""


def of(game):
    """The memory of the game ``game`` is a handle on, or None where it is read through Lua: it
    runs on another machine or another system, its build has no table, ``FK_MEMORY=0`` is set,
    or it did not agree with Lua about a few entities when it was opened."""
    pid = getattr(game, "pid", None)
    if not pid or not (os.name == "nt" or sys.platform.startswith("linux")) \
            or os.environ.get("FK_MEMORY") == "0":
        return None
    got = _OPEN.get(pid)
    if got is None:
        try:
            from .server import alive, image_of
            exe = image_of(pid)
            if exe is None:
                raise Unreadable(f"process {pid} does not say what it runs")
            got = Memory(pid, exe)
            wrong = _differs(got, game)
            if wrong:
                got.close()
                got = f"it does not agree with the game: {wrong}"
        except (Unreadable, Unmapped, OSError) as exc:
            got = str(exc)
        for old in [k for k in _OPEN if not alive(k)]:
            drop(old)
        _OPEN[pid] = got
    return got if isinstance(got, Memory) else None


def opened(game) -> bool:
    """Whether this process has the game's memory open: the first ``of`` takes 0.2 to 0.3 s."""
    return isinstance(_OPEN.get(getattr(game, "pid", None)), Memory)


def why_not(game) -> str:
    """Why a game that runs here is not read from its memory; "" where it is, or was not asked."""
    got = _OPEN.get(getattr(game, "pid", None))
    return got if isinstance(got, str) else ""


def drop(pid, why: str = ""):
    """Read process ``pid`` through Lua from here on, for the reason ``why``; with none, forget
    it: the next ``of`` opens it anew."""
    got = _OPEN.pop(pid, None)
    if isinstance(got, Memory):
        got.close()
    if why:
        _OPEN[pid] = why


def failed(m: Memory, exc: Unreadable):
    """A read of ``m`` failed: the game is read through Lua from here on, unless it had only
    moved."""
    if not isinstance(exc, Moved):
        drop(m.pid, str(exc))


# TEST: X23 what memory gives is what Lua gives: made, used, stock, robots, research, and every
#       entity a reading lists
# TEST: X23 a game that runs meanwhile, or is not the build its file is, is read through Lua
