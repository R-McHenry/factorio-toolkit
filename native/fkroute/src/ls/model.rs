//! The lane search's objects (fkcore.lanesearch): states, moves, roots, the tree, the goals,
//! hosts, standing routes and the job. Everything the tree's methods read is typed; what the
//! search only carries along (report dicts, machine keys, a hand's arm) is a ``Val``.
use std::sync::Arc;

use pyo3::prelude::*;
use rustc_hash::FxHashSet;

use super::ordmap::OrdMap;
use super::val::Val;
use crate::grid::NativeGrid;

pub type Tile = (i64, i64);
/// A belt's two lanes as ids: (L, R). EMPTY 0, a net 1..k, FOREIGN 255; a goal's need also
/// ANY -1 and PENDING -2.
pub type Ln = (i32, i32);
/// A lane: 0 L, 1 R.
pub type Lane = u8;

pub const EMPTY: i32 = 0;
pub const FOREIGN: i32 = 255;
pub const ANY: i32 = -1;
pub const PENDING: i32 = -2;
pub const EE: Ln = (EMPTY, EMPTY);

/// steiner's belt state (x, y, the heading it arrived with 0-3, exited an underground 0/1).
/// Ordered as Python orders the 4-tuple.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct St {
    pub x: i64,
    pub y: i64,
    pub h: u8,
    pub ex: u8,
}

impl St {
    pub fn new(x: i64, y: i64, h: u8, ex: u8) -> St {
        St { x, y, h, ex }
    }

    pub fn tile(&self) -> Tile {
        (self.x, self.y)
    }
}

/// The carriers (lanephys.CARRIERS order).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Kind {
    Belt = 0,
    UgIn = 1,
    UgOut = 2,
    Splitter = 3,
}

impl Kind {
    pub fn name(self) -> &'static str {
        match self {
            Kind::Belt => "belt",
            Kind::UgIn => "ug_in",
            Kind::UgOut => "ug_out",
            Kind::Splitter => "splitter",
        }
    }

    pub fn of(s: &str) -> Option<Kind> {
        Some(match s {
            "belt" => Kind::Belt,
            "ug_in" => Kind::UgIn,
            "ug_out" => Kind::UgOut,
            "splitter" => Kind::Splitter,
            _ => return None,
        })
    }
}

/// A state's outgoing move (``LaneTree.succ`` values).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Mv {
    Step(St),
    Jump(St),
    Side(St),
    Enter(St),
    Ride(St),
    /// a ride whose chain forks (a splitter of the host): both children
    Ride2(St, St),
    /// ("split", side 1 right | 3 left, the half ahead's child, the other half's): a standing
    /// splitter may have an output nothing takes (None)
    Split(u8, Option<St>, Option<St>),
}

impl Mv {
    pub fn tag(&self) -> &'static str {
        match self {
            Mv::Step(_) => "step",
            Mv::Jump(_) => "jump",
            Mv::Side(_) => "side",
            Mv::Enter(_) => "enter",
            Mv::Ride(_) => "ride",
            Mv::Ride2(..) => "ride2",
            Mv::Split(..) => "split",
        }
    }

    /// ``mv[1]`` of a one-child move (and of ride2: its first child)
    pub fn child(&self) -> Option<St> {
        match self {
            Mv::Step(c) | Mv::Jump(c) | Mv::Side(c) | Mv::Enter(c) | Mv::Ride(c) | Mv::Ride2(c, _) => Some(*c),
            Mv::Split(..) => None,
        }
    }

    /// ``_children(mv)``: a split's outputs (not None), a two-way ride's two, else the one.
    pub fn children(&self) -> Vec<St> {
        match self {
            Mv::Split(_, a, b) => a.iter().chain(b.iter()).copied().collect(),
            Mv::Ride2(a, b) => vec![*a, *b],
            Mv::Step(c) | Mv::Jump(c) | Mv::Side(c) | Mv::Enter(c) | Mv::Ride(c) => vec![*c],
        }
    }
}

/// A root's kind (``roots`` values' second item).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum How {
    /// ("start", h): a driver belt end
    Start(i64),
    /// ("drop", q): a hand's drop onto a new belt
    Drop(Tile),
    /// ("carry", q): a carry hand's drop
    Carry(Tile),
    /// ("mine", key): a machine that drops onto its belt itself
    Mine(Val),
    /// ("mine_host", key): a ride that begins under a drill
    MineHost(Val),
    /// ("drop_host", q): a ride that begins with a drop
    DropHost(Tile),
    /// ("stub",)
    Stub,
    /// ("joint",): a pruned stub's belt (``_prune_stubs``)
    Joint,
    /// any other tuple, as it was
    Other(Val),
}

impl How {
    pub fn tag(&self) -> &str {
        match self {
            How::Start(_) => "start",
            How::Drop(_) => "drop",
            How::Carry(_) => "carry",
            How::Mine(_) => "mine",
            How::MineHost(_) => "mine_host",
            How::DropHost(_) => "drop_host",
            How::Stub => "stub",
            How::Joint => "joint",
            How::Other(v) => v.at(0).and_then(|x| x.as_str()).unwrap_or(""),
        }
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct Root {
    pub init: Ln,
    pub how: How,
}

/// ``drops`` rows: (q, name, facing 0-3, source key | ("carry", tile picked from), tile).
#[derive(Clone, Debug, PartialEq)]
pub struct DropRow {
    pub q: Tile,
    pub name: Arc<str>,
    pub g: i64,
    pub key: Val,
    pub tile: Tile,
}

impl DropRow {
    /// ``isinstance(key, tuple)``: a carry hand
    pub fn is_carry(&self) -> bool {
        self.key.is_tuple()
    }

    /// a carry's picked tile (``key[1]``)
    pub fn carry_tile(&self) -> Option<Tile> {
        self.key.at(1).and_then(|v| v.as_tile())
    }
}

/// ``taps`` rows: (q, name, direction, goal name, arm).
#[derive(Clone, Debug, PartialEq)]
pub struct TapRow {
    pub q: Tile,
    pub name: Arc<str>,
    pub direction: Val,
    pub sink: Val,
    pub arm: Val,
}

/// ``links`` rows: (q, name, facing 0-3, arm, driver key, consumer key).
#[derive(Clone, Debug, PartialEq)]
pub struct LinkRow {
    pub q: Tile,
    pub name: Arc<str>,
    pub g: Val,
    pub arm: Val,
    pub sk: Val,
    pub tk: Val,
}

/// ``mines`` rows: (source key, tile, heading 0-3 from the machine to the tile).
#[derive(Clone, Debug, PartialEq)]
pub struct MineRow {
    pub key: Val,
    pub tile: Tile,
    pub m: i64,
}

/// ``ride_edges`` values: (via, src, dst, ug, the host's (L, R)).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct RideEdge {
    pub via: u8,
    pub src: u8,
    pub dst: u8,
    pub ug: u8,
    pub host: Ln,
}

/// What stands on a tile of the tree (``tiles()`` values): an own state, ("splitter", state),
/// ("ins", q).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Owner {
    S(St),
    Split(St),
    Ins(Tile),
}

/// ``_prop_plan`` rows.
#[derive(Clone, Debug, PartialEq)]
pub enum Row {
    /// (state, True, the ride edge, its feeder)
    Ride { s: St, edge: RideEdge, p: St },
    /// (state, False, kind, heading * 4, pins [(feed heading * 4, feeder, is a tunnel)],
    /// fixed ((heading * 4, (L, R)), ...), drs [(carry's belt state or None, lane)], mine
    /// lanes, also [(lane, id)])
    Own {
        s: St,
        kind: Kind,
        hd4: u8,
        pins: Vec<(u8, St, bool)>,
        fixed: Vec<(u8, Ln)>,
        drs: Vec<(Option<St>, Lane)>,
        mls: Vec<Lane>,
        also: Vec<(Lane, i32)>,
    },
}

/// ``_prop_plan``: (every state, its place, the earliest place a reader of each holds, the
/// rows, a hand drops or picks off no belt of the tree).
#[derive(Clone, Debug, PartialEq)]
pub struct Plan {
    pub every: Vec<St>,
    pub pos: OrdMap<St, usize>,
    pub early: OrdMap<St, usize>,
    pub rows: Vec<Row>,
    pub orphan: bool,
}

/// One net's carriers (``LaneTree``): every field of its ``__init__``, plus the caches and the
/// attributes the search sets later (``ordered``, ``last_plan``, the rest in ``extra``).
#[derive(Clone)]
pub struct Tree {
    /// the Python grid, as it was (handed back by ``to_py``)
    pub grid_py: Val,
    /// its kernel copy (``steiner._native_grid``): ``blocked``, ``soft``
    pub grid: Option<Arc<Py<NativeGrid>>>,
    pub me: i32,
    pub costs: OrdMap<Arc<str>, Val>,
    pub succ: OrdMap<St, Mv>,
    pub roots: OrdMap<St, Root>,
    pub rides: FxHashSet<St>,
    pub lent: FxHashSet<Tile>,
    pub ride_edges: OrdMap<St, RideEdge>,
    pub lanes: OrdMap<St, Ln>,
    pub sink_at: OrdMap<St, i64>,
    pub also: OrdMap<i64, St>,
    pub joined: Val,
    pub terminal: OrdMap<St, bool>,
    pub edir_at: OrdMap<St, u8>,
    pub taps: Vec<TapRow>,
    pub drops: Vec<DropRow>,
    pub mines: Vec<MineRow>,
    pub links: Vec<LinkRow>,
    pub ridden: Val,
    pub linked: FxHashSet<i64>,
    pub partial: Val,
    pub reserved: FxHashSet<Tile>,
    pub blocked_extra: FxHashSet<Tile>,
    pub feeds_in: OrdMap<St, Vec<(u8, Ln)>>,
    pub loads: Val,
    pub thru_at: Val,
    pub src_loads: Val,
    pub short: Val,
    pub starved: Val,
    pub lost: bool,
    pub pending: bool,
    pub legs: Val,
    pub under: FxHashSet<St>,
    pub also_on: OrdMap<St, Ln>,
    /// the ``tiles()`` cache, as Python holds it (``touch`` drops it; a stale cache is read as
    /// stale, as Python reads it)
    pub tiles_cache: Option<OrdMap<Tile, Vec<Owner>>>,
    /// the instance's own ``ordered`` (None: the class's False)
    pub ordered: Option<bool>,
    pub last_plan: Option<Arc<Plan>>,
    /// any other instance attribute (``leads`` and ``apart``, which ``copy`` leaves out;
    /// ``how_in``, ...), as it was
    pub extra: Vec<(String, Val)>,
}

// -- goals ------------------------------------------------------------------------------------
/// handopts.Option: a set of hands ((type, count), ...), what they carry, the price.
#[derive(Clone, Debug, PartialEq)]
pub struct HandOpt {
    pub hands: Vec<(Arc<str>, i64)>,
    pub rate: f64,
    pub price: f64,
}

#[derive(Clone, Debug)]
pub struct Fixed {
    pub name: Val,
    pub tile: Tile,
    pub edir: i64,
    pub need: Ln,
    pub nets: Option<Vec<i32>>,
}

#[derive(Clone, Debug)]
pub struct Way {
    pub name: Val,
    pub tile: Tile,
    pub need: Ln,
    pub nets: Option<Vec<i32>>,
    pub edir: i64,
}

#[derive(Clone, Debug)]
pub struct Tap {
    pub name: Val,
    pub rect: (i64, i64, i64, i64),
    pub nets: Vec<i32>,
    pub k: i64,
    pub inserters: Vec<Arc<str>>,
    pub reject: Vec<i32>,
    pub need: Option<Ln>,
    pub options: Option<Vec<HandOpt>>,
    pub prices: Val,
    pub rates: Val,
    pub flow: Val,
    pub rings: Val,
    pub far_now: Val,
    pub lent: Val,
    pub no_pick: Val,
    pub over: Val,
    /// any other instance attribute (``_geo``, ...)
    pub extra: Vec<(String, Val)>,
}

#[derive(Clone, Debug)]
pub enum Goal {
    Fixed(Fixed),
    Way(Way),
    Tap(Tap),
}

impl Goal {
    /// ``g.need`` (a Tap's may be None)
    pub fn need(&self) -> Option<Ln> {
        match self {
            Goal::Fixed(f) => Some(f.need),
            Goal::Way(w) => Some(w.need),
            Goal::Tap(t) => t.need,
        }
    }

    /// ``g.nets``
    pub fn nets(&self) -> Vec<i32> {
        let derived = |need: Ln, nets: &Option<Vec<i32>>| -> Vec<i32> {
            match nets {
                Some(v) => v.clone(),
                None => {
                    let mut v: Vec<i32> = [need.0, need.1].into_iter()
                        .filter(|n| ![EMPTY, ANY, FOREIGN].contains(n)).collect();
                    v.dedup();
                    v
                }
            }
        };
        match self {
            Goal::Fixed(f) => derived(f.need, &f.nets),
            Goal::Way(w) => derived(w.need, &w.nets),
            Goal::Tap(t) => t.nets.clone(),
        }
    }
}

#[derive(Clone, Debug)]
pub struct Put {
    pub options: Vec<HandOpt>,
    pub prices: Val,
    pub rates: Val,
    pub flow: Val,
    pub extra: Vec<(String, Val)>,
}

// -- hosts ------------------------------------------------------------------------------------
#[derive(Clone, Debug)]
pub struct Host {
    pub tile: Tile,
    pub heading: i64,
    pub kind: Kind,
    pub lanes: Ln,
    pub next: Vec<Tile>,
    pub feeds: Vec<(i64, Ln)>,
    pub leave: Option<Tile>,
    pub owner: Val,
    pub spare: Val,
    pub ends: bool,
    pub poison: bool,
    pub extra: Vec<(String, Val)>,
}

/// ``Hosts``: the host rows of one net and what is known of other nets' carriers.
#[derive(Clone, Debug)]
pub struct Hosts {
    pub rows: Vec<(Tile, i64, Kind, Ln)>,
    pub ends: FxHashSet<Tile>,
    pub poison: FxHashSet<Tile>,
    pub lent: Val,
    pub no_pick: Val,
    pub owner: Val,
    pub spare: Val,
    pub alias: Val,
    /// any other attribute (``key_at``, ...)
    pub extra: Vec<(String, Val)>,
}

/// ``_HostMap``: {tile: Host} and its alias.
#[derive(Clone, Debug)]
pub struct HostMap {
    pub hosts: OrdMap<Tile, Host>,
    /// its attributes (``alias``, ...)
    pub extra: Vec<(String, Val)>,
}

#[derive(Clone, Debug)]
pub struct Standing {
    pub belts: Vec<(Tile, i64, Kind)>,
    pub hands: Val,
    pub lanes: OrdMap<Tile, Ln>,
    pub must_keep: bool,
    pub partial: bool,
    pub feeds: OrdMap<Tile, Vec<i64>>,
    pub behind: Val,
    pub lent: FxHashSet<Tile>,
    pub extra: Vec<(String, Val)>,
}

/// ``LaneJob``: what one job routes.
#[derive(Clone, Debug)]
pub struct Job {
    pub nets: Vec<Val>,
    pub under: Val,
    pub flow: Val,
    /// {source key: (drop tile, heading 0-3, a hand may empty it)}
    pub mines: OrdMap<Val, (Tile, i64, bool)>,
    pub standing: OrdMap<i64, Standing>,
    pub far_last: bool,
    pub puts: OrdMap<Val, Put>,
    pub direct: bool,
    pub arms: Val,
    pub link_k: Val,
    pub shared: Val,
    pub rounds: i64,
    pub straight: bool,
    pub no_stub: bool,
    /// {id: [(tile, heading, (L, R))]}
    pub starts: OrdMap<i64, Vec<(Tile, i64, Ln)>>,
    /// {id: [(key, rect)]}
    pub sources: OrdMap<i64, Vec<(Val, (i64, i64, i64, i64))>>,
    pub goals: Vec<Goal>,
    pub hands_of: Val,
    pub rates: Val,
    pub cap: Val,
    pub hands: Vec<Arc<str>>,
    /// the class attributes a builder may set on the instance (spread, branch, legs, thru,
    /// mixed) and any other instance attribute
    pub extra: Vec<(String, Val)>,
}
