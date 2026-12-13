//! Converters: fkcore.lanesearch's objects (LaneTree, Fixed, Way, Tap, Put, Host, Hosts,
//! _HostMap, Standing, LaneJob, a propagation plan) into the model and back into Python values
//! equal to the originals (dict orders kept, ``_Counted`` with its count).
use std::sync::Arc;

use pyo3::exceptions::{PyIndexError, PyKeyError, PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyFrozenSet, PyList, PySet, PyString, PyTuple};
use rustc_hash::FxHashSet;

use super::model::*;
use super::ordmap::OrdMap;
use super::val::Val;
use crate::grid::NativeGrid;

/// An error of the model as Python's: TypeError, KeyError, IndexError by its prefix, else
/// ValueError.
pub fn err(e: String) -> PyErr {
    if let Some(m) = e.strip_prefix("TypeError: ") {
        PyTypeError::new_err(m.to_string())
    } else if let Some(m) = e.strip_prefix("KeyError: ") {
        PyKeyError::new_err(m.to_string())
    } else if let Some(m) = e.strip_prefix("IndexError: ") {
        PyIndexError::new_err(m.to_string())
    } else {
        PyValueError::new_err(e)
    }
}

fn bad(what: &str, o: &Bound<'_, PyAny>) -> PyErr {
    PyValueError::new_err(format!("lanenative: {what}: {}", o.repr().map(|r| r.to_string()).unwrap_or_default()))
}

// -- small values -------------------------------------------------------------------------------
pub fn st(o: &Bound<'_, PyAny>) -> PyResult<St> {
    let (x, y, h, ex): (i64, i64, i64, i64) = o.extract().map_err(|_| bad("not a state", o))?;
    if !(0..4).contains(&h) || !(0..2).contains(&ex) {
        return Err(bad("a state out of range", o));
    }
    Ok(St::new(x, y, h as u8, ex as u8))
}

pub fn st_py<'py>(py: Python<'py>, s: &St) -> PyResult<Bound<'py, PyTuple>> {
    PyTuple::new(py, [s.x, s.y, s.h as i64, s.ex as i64])
}

pub fn opt_st(o: &Bound<'_, PyAny>) -> PyResult<Option<St>> {
    if o.is_none() { Ok(None) } else { Ok(Some(st(o)?)) }
}

pub fn opt_st_py(py: Python<'_>, s: &Option<St>) -> PyResult<PyObject> {
    Ok(match s {
        Some(s) => st_py(py, s)?.into_any().unbind(),
        None => py.None(),
    })
}

pub fn tile(o: &Bound<'_, PyAny>) -> PyResult<Tile> {
    o.extract::<(i64, i64)>().map_err(|_| bad("not a tile", o))
}

pub fn tile_py<'py>(py: Python<'py>, t: Tile) -> PyResult<Bound<'py, PyTuple>> {
    PyTuple::new(py, [t.0, t.1])
}

pub fn ln(o: &Bound<'_, PyAny>) -> PyResult<Ln> {
    o.extract::<(i32, i32)>().map_err(|_| bad("not lanes (L, R)", o))
}

pub fn ln_py<'py>(py: Python<'py>, l: Ln) -> PyResult<Bound<'py, PyTuple>> {
    PyTuple::new(py, [l.0, l.1])
}

pub fn lane_name(l: Lane) -> &'static str {
    if l == 0 { "L" } else { "R" }
}

fn lane_of(o: &Bound<'_, PyAny>) -> PyResult<Lane> {
    match o.extract::<String>()?.as_str() {
        "L" => Ok(0),
        "R" => Ok(1),
        _ => Err(bad("not a lane", o)),
    }
}

fn h4(o: &Bound<'_, PyAny>) -> PyResult<u8> {
    let v: i64 = o.extract()?;
    if v % 4 != 0 || !(0..16).contains(&v) {
        return Err(bad("not a heading * 4", o));
    }
    Ok((v / 4) as u8)
}

fn val(o: &Bound<'_, PyAny>) -> PyResult<Val> {
    Val::from_py(o)
}

fn arc(s: &str) -> Arc<str> {
    Arc::from(s)
}

fn items<'py>(o: &Bound<'py, PyAny>) -> PyResult<Vec<(Bound<'py, PyAny>, Bound<'py, PyAny>)>> {
    let d = o.downcast::<PyDict>().map_err(|_| bad("not a dict", o))?;
    Ok(d.iter().collect())
}

fn iter_of<'py>(o: &Bound<'py, PyAny>) -> PyResult<Vec<Bound<'py, PyAny>>> {
    o.try_iter()?.collect()
}

fn set_py<'py, T, F>(py: Python<'py>, it: impl Iterator<Item = T>, f: F, frozen: bool) -> PyResult<PyObject>
where F: Fn(Python<'py>, T) -> PyResult<PyObject> {
    let v: PyResult<Vec<PyObject>> = it.map(|x| f(py, x)).collect();
    Ok(if frozen {
        PyFrozenSet::new(py, v?)?.into_any().unbind()
    } else {
        PySet::new(py, v?)?.into_any().unbind()
    })
}

fn counted<'py>(py: Python<'py>, d: Bound<'py, PyDict>, n: u64) -> PyResult<PyObject> {
    let ls = py.import("fk.router.carried.lanesearch")?;
    let c = ls.getattr("_Counted")?.call1((d,))?;
    c.setattr("n", n)?;
    Ok(c.unbind())
}

fn new_of<'py>(py: Python<'py>, module: &str, cls: &str) -> PyResult<Bound<'py, PyAny>> {
    let c = py.import(module)?.getattr(cls)?;
    c.call_method1("__new__", (c.clone(),))
}

fn dict_of<'py>(o: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyDict>> {
    Ok(o.getattr("__dict__")?.downcast_into::<PyDict>()?)
}

// -- moves and roots ------------------------------------------------------------------------------
pub fn mv(o: &Bound<'_, PyAny>) -> PyResult<Mv> {
    let t = o.downcast::<PyTuple>().map_err(|_| bad("a move that is no tuple", o))?;
    let tag: String = t.get_item(0)?.extract()?;
    let one = || -> PyResult<St> { st(&t.get_item(1)?) };
    Ok(match (tag.as_str(), t.len()) {
        ("step", 2) => Mv::Step(one()?),
        ("jump", 2) => Mv::Jump(one()?),
        ("side", 2) => Mv::Side(one()?),
        ("enter", 2) => Mv::Enter(one()?),
        ("ride", 2) => Mv::Ride(one()?),
        ("ride2", 3) => Mv::Ride2(one()?, st(&t.get_item(2)?)?),
        ("split", 4) => {
            let side: i64 = t.get_item(1)?.extract()?;
            Mv::Split(side as u8, opt_st(&t.get_item(2)?)?, opt_st(&t.get_item(3)?)?)
        }
        _ => return Err(bad("an unknown move", o)),
    })
}

pub fn mv_py<'py>(py: Python<'py>, m: &Mv) -> PyResult<Bound<'py, PyTuple>> {
    let tag = PyString::new(py, m.tag()).into_any().unbind();
    let items: Vec<PyObject> = match m {
        Mv::Step(c) | Mv::Jump(c) | Mv::Side(c) | Mv::Enter(c) | Mv::Ride(c) => {
            vec![tag, st_py(py, c)?.into_any().unbind()]
        }
        Mv::Ride2(a, b) => vec![tag, st_py(py, a)?.into_any().unbind(), st_py(py, b)?.into_any().unbind()],
        Mv::Split(side, a, b) => vec![tag, (*side as i64).into_pyobject(py)?.into_any().unbind(),
                                      opt_st_py(py, a)?, opt_st_py(py, b)?],
    };
    PyTuple::new(py, items)
}

pub fn how(o: &Bound<'_, PyAny>) -> PyResult<How> {
    let whole = val(o)?;
    let Val::Tuple(t) = &whole else { return Ok(How::Other(whole)) };
    let tag = t.first().and_then(|v| v.as_str()).unwrap_or("");
    let tl = |i: usize| t.get(i).and_then(|v| v.as_tile());
    Ok(match (tag, t.len()) {
        ("start", 2) if t[1].as_int().is_some() && !matches!(t[1], Val::Bool(_)) => How::Start(t[1].as_int().unwrap()),
        ("drop", 2) if tl(1).is_some() && matches!(t[1], Val::Tuple(_)) => How::Drop(tl(1).unwrap()),
        ("carry", 2) if tl(1).is_some() && matches!(t[1], Val::Tuple(_)) => How::Carry(tl(1).unwrap()),
        ("drop_host", 2) if tl(1).is_some() && matches!(t[1], Val::Tuple(_)) => How::DropHost(tl(1).unwrap()),
        ("mine", 2) => How::Mine(t[1].clone()),
        ("mine_host", 2) => How::MineHost(t[1].clone()),
        ("stub", 1) => How::Stub,
        ("joint", 1) => How::Joint,
        _ => How::Other(whole.clone()),
    })
}

pub fn how_val(h: &How) -> Val {
    let tag = Val::str(h.tag());
    match h {
        How::Start(x) => Val::tuple(vec![tag, Val::Int(*x)]),
        How::Drop(q) | How::Carry(q) | How::DropHost(q) => Val::tuple(vec![tag, Val::tile(*q)]),
        How::Mine(k) | How::MineHost(k) => Val::tuple(vec![tag, k.clone()]),
        How::Stub | How::Joint => Val::tuple(vec![tag]),
        How::Other(v) => v.clone(),
    }
}

pub fn root_py<'py>(py: Python<'py>, r: &Root) -> PyResult<Bound<'py, PyTuple>> {
    PyTuple::new(py, [ln_py(py, r.init)?.into_any().unbind(), how_val(&r.how).to_py(py)?])
}

pub fn owner_py(py: Python<'_>, o: &Owner) -> PyResult<PyObject> {
    Ok(match o {
        Owner::S(s) => st_py(py, s)?.into_any().unbind(),
        Owner::Split(s) => PyTuple::new(py, [PyString::new(py, "splitter").into_any().unbind(),
                                             st_py(py, s)?.into_any().unbind()])?.into_any().unbind(),
        Owner::Ins(q) => PyTuple::new(py, [PyString::new(py, "ins").into_any().unbind(),
                                           tile_py(py, *q)?.into_any().unbind()])?.into_any().unbind(),
    })
}

fn owner(o: &Bound<'_, PyAny>) -> PyResult<Owner> {
    let t = o.downcast::<PyTuple>().map_err(|_| bad("an owner that is no tuple", o))?;
    if t.len() == 4 {
        return Ok(Owner::S(st(o)?));
    }
    let tag: String = t.get_item(0)?.extract()?;
    match tag.as_str() {
        "splitter" => Ok(Owner::Split(st(&t.get_item(1)?)?)),
        "ins" => Ok(Owner::Ins(tile(&t.get_item(1)?)?)),
        _ => Err(bad("an unknown owner", o)),
    }
}

fn ride_edge(o: &Bound<'_, PyAny>) -> PyResult<RideEdge> {
    let (via, src, dst, ug, host): (u8, u8, u8, u8, (i32, i32)) = o.extract().map_err(|_| bad("a ride edge", o))?;
    Ok(RideEdge { via, src, dst, ug, host })
}

fn ride_edge_py(py: Python<'_>, e: &RideEdge) -> PyResult<PyObject> {
    Ok((e.via as i64, e.src as i64, e.dst as i64, e.ug as i64, ln_py(py, e.host)?).into_pyobject(py)?.into_any().unbind())
}

// -- rows -----------------------------------------------------------------------------------------
fn tuple_of<'py>(o: &Bound<'py, PyAny>, n: usize, what: &str) -> PyResult<Bound<'py, PyTuple>> {
    let t = o.downcast::<PyTuple>().map_err(|_| bad(what, o))?;
    if t.len() != n {
        return Err(bad(what, o));
    }
    Ok(t.clone())
}

pub fn drop_row(o: &Bound<'_, PyAny>) -> PyResult<DropRow> {
    let t = tuple_of(o, 5, "a drop row")?;
    Ok(DropRow { q: tile(&t.get_item(0)?)?, name: arc(&t.get_item(1)?.extract::<String>()?),
                 g: t.get_item(2)?.extract()?, key: val(&t.get_item(3)?)?, tile: tile(&t.get_item(4)?)? })
}

pub fn drop_val(d: &DropRow) -> Val {
    Val::tuple(vec![Val::tile(d.q), Val::Str(d.name.clone()), Val::Int(d.g), d.key.clone(), Val::tile(d.tile)])
}

pub fn tap_row(o: &Bound<'_, PyAny>) -> PyResult<TapRow> {
    let t = tuple_of(o, 5, "a tap row")?;
    Ok(TapRow { q: tile(&t.get_item(0)?)?, name: arc(&t.get_item(1)?.extract::<String>()?),
                direction: val(&t.get_item(2)?)?, sink: val(&t.get_item(3)?)?, arm: val(&t.get_item(4)?)? })
}

pub fn tap_val(r: &TapRow) -> Val {
    Val::tuple(vec![Val::tile(r.q), Val::Str(r.name.clone()), r.direction.clone(), r.sink.clone(), r.arm.clone()])
}

pub fn link_row(o: &Bound<'_, PyAny>) -> PyResult<LinkRow> {
    let t = tuple_of(o, 6, "a link row")?;
    Ok(LinkRow { q: tile(&t.get_item(0)?)?, name: arc(&t.get_item(1)?.extract::<String>()?),
                 g: val(&t.get_item(2)?)?, arm: val(&t.get_item(3)?)?, sk: val(&t.get_item(4)?)?,
                 tk: val(&t.get_item(5)?)? })
}

pub fn link_val(r: &LinkRow) -> Val {
    Val::tuple(vec![Val::tile(r.q), Val::Str(r.name.clone()), r.g.clone(), r.arm.clone(), r.sk.clone(), r.tk.clone()])
}

pub fn mine_row(o: &Bound<'_, PyAny>) -> PyResult<MineRow> {
    let t = tuple_of(o, 3, "a mine row")?;
    Ok(MineRow { key: val(&t.get_item(0)?)?, tile: tile(&t.get_item(1)?)?, m: t.get_item(2)?.extract()? })
}

pub fn mine_val(r: &MineRow) -> Val {
    Val::tuple(vec![r.key.clone(), Val::tile(r.tile), Val::Int(r.m)])
}

// -- the plan -------------------------------------------------------------------------------------
pub fn plan(o: &Bound<'_, PyAny>) -> PyResult<Plan> {
    let t = tuple_of(o, 5, "a propagation plan")?;
    let every: Vec<St> = iter_of(&t.get_item(0)?)?.iter().map(st).collect::<PyResult<_>>()?;
    let idx = |o: Bound<'_, PyAny>| -> PyResult<OrdMap<St, usize>> {
        let mut m = OrdMap::new();
        for (k, v) in items(&o)? {
            m.insert(st(&k)?, v.extract()?);
        }
        m.n = 0;
        Ok(m)
    };
    let pos = idx(t.get_item(1)?)?;
    let early = idx(t.get_item(2)?)?;
    let mut rows = Vec::new();
    for r in iter_of(&t.get_item(3)?)? {
        let r = r.downcast::<PyTuple>()?.clone();
        let s = st(&r.get_item(0)?)?;
        if r.get_item(1)?.extract::<bool>()? {
            rows.push(Row::Ride { s, edge: ride_edge(&r.get_item(2)?)?, p: st(&r.get_item(3)?)? });
            continue;
        }
        let kind = Kind::of(&r.get_item(2)?.extract::<String>()?).ok_or_else(|| bad("a carrier", &r))?;
        let hd = h4(&r.get_item(3)?)?;
        let mut pins = Vec::new();
        for p in iter_of(&r.get_item(4)?)? {
            let p = p.downcast::<PyTuple>()?.clone();
            pins.push((h4(&p.get_item(0)?)?, st(&p.get_item(1)?)?, p.get_item(2)?.extract::<bool>()?));
        }
        let mut fixed = Vec::new();
        for f in iter_of(&r.get_item(5)?)? {
            let f = f.downcast::<PyTuple>()?.clone();
            fixed.push((h4(&f.get_item(0)?)?, ln(&f.get_item(1)?)?));
        }
        let mut drs = Vec::new();
        for d in iter_of(&r.get_item(6)?)? {
            let d = d.downcast::<PyTuple>()?.clone();
            drs.push((opt_st(&d.get_item(0)?)?, lane_of(&d.get_item(1)?)?));
        }
        let mls = iter_of(&r.get_item(7)?)?.iter().map(lane_of).collect::<PyResult<_>>()?;
        let mut also = Vec::new();
        for a in iter_of(&r.get_item(8)?)? {
            let a = a.downcast::<PyTuple>()?.clone();
            also.push((lane_of(&a.get_item(0)?)?, a.get_item(1)?.extract::<i32>()?));
        }
        rows.push(Row::Own { s, kind, hd4: hd, pins, fixed, drs, mls, also });
    }
    Ok(Plan { every, pos, early, rows, orphan: t.get_item(4)?.extract()? })
}

pub fn plan_py(py: Python<'_>, p: &Plan) -> PyResult<PyObject> {
    let every: PyResult<Vec<_>> = p.every.iter().map(|s| st_py(py, s)).collect();
    let idx = |m: &OrdMap<St, usize>| -> PyResult<Bound<'_, PyDict>> {
        let d = PyDict::new(py);
        for (k, v) in m.iter() {
            d.set_item(st_py(py, k)?, *v)?;
        }
        Ok(d)
    };
    let mut rows: Vec<PyObject> = Vec::new();
    for r in &p.rows {
        rows.push(match r {
            Row::Ride { s, edge, p } => (st_py(py, s)?, true, ride_edge_py(py, edge)?, st_py(py, p)?)
                .into_pyobject(py)?.into_any().unbind(),
            Row::Own { s, kind, hd4, pins, fixed, drs, mls, also } => {
                let pins: PyResult<Vec<PyObject>> = pins.iter().map(|(h, p, j)| {
                    Ok(((*h as i64) * 4, st_py(py, p)?, *j).into_pyobject(py)?.into_any().unbind())
                }).collect();
                let fixed: PyResult<Vec<PyObject>> = fixed.iter().map(|(h, l)| {
                    Ok(((*h as i64) * 4, ln_py(py, *l)?).into_pyobject(py)?.into_any().unbind())
                }).collect();
                let drs: PyResult<Vec<PyObject>> = drs.iter().map(|(p, l)| {
                    Ok((opt_st_py(py, p)?, lane_name(*l)).into_pyobject(py)?.into_any().unbind())
                }).collect();
                let mls: Vec<&str> = mls.iter().map(|l| lane_name(*l)).collect();
                let also: PyResult<Vec<PyObject>> = also.iter().map(|(l, v)| {
                    Ok((lane_name(*l), *v).into_pyobject(py)?.into_any().unbind())
                }).collect();
                PyTuple::new(py, [
                    st_py(py, s)?.into_any().unbind(),
                    false.into_pyobject(py)?.to_owned().into_any().unbind(),
                    PyString::new(py, kind.name()).into_any().unbind(),
                    ((*hd4 as i64) * 4).into_pyobject(py)?.into_any().unbind(),
                    PyList::new(py, pins?)?.into_any().unbind(),
                    PyTuple::new(py, fixed?)?.into_any().unbind(),
                    PyList::new(py, drs?)?.into_any().unbind(),
                    PyList::new(py, mls)?.into_any().unbind(),
                    PyList::new(py, also?)?.into_any().unbind(),
                ])?.into_any().unbind()
            }
        });
    }
    Ok((PyList::new(py, every?)?, idx(&p.pos)?, idx(&p.early)?, PyList::new(py, rows)?, p.orphan)
        .into_pyobject(py)?.into_any().unbind())
}

pub fn preds(o: &Bound<'_, PyAny>) -> PyResult<OrdMap<St, Vec<(u8, St)>>> {
    let mut out = OrdMap::new();
    for (k, v) in items(o)? {
        let mut row = Vec::new();
        for p in iter_of(&v)? {
            let (h, s): (i64, Bound<'_, PyAny>) = p.extract()?;
            row.push((h as u8, st(&s)?));
        }
        out.insert(st(&k)?, row);
    }
    out.n = 0;
    Ok(out)
}

pub fn preds_py(py: Python<'_>, p: &OrdMap<St, Vec<(u8, St)>>) -> PyResult<PyObject> {
    let d = PyDict::new(py);
    for (k, v) in p.iter() {
        let row: PyResult<Vec<PyObject>> = v.iter()
            .map(|(h, s)| Ok((*h as i64, st_py(py, s)?).into_pyobject(py)?.into_any().unbind())).collect();
        d.set_item(st_py(py, k)?, PyList::new(py, row?)?)?;
    }
    Ok(d.into_any().unbind())
}

// -- the tree -------------------------------------------------------------------------------------
fn native_grid(py: Python<'_>, grid: &Bound<'_, PyAny>) -> PyResult<Option<Arc<Py<NativeGrid>>>> {
    let ng = py.import("fk.router.carried.steiner")?.getattr("_native_grid")?.call1((grid,))?;
    if ng.is_none() {
        return Ok(None);
    }
    Ok(Some(Arc::new(ng.downcast_into::<NativeGrid>()?.unbind())))
}

fn st_set(o: &Bound<'_, PyAny>) -> PyResult<FxHashSet<St>> {
    iter_of(o)?.iter().map(st).collect()
}

fn tile_set(o: &Bound<'_, PyAny>) -> PyResult<FxHashSet<Tile>> {
    iter_of(o)?.iter().map(tile).collect()
}

fn st_map<V>(o: &Bound<'_, PyAny>, f: impl Fn(&Bound<'_, PyAny>) -> PyResult<V>) -> PyResult<OrdMap<St, V>> {
    let mut m = OrdMap::new();
    for (k, v) in items(o)? {
        m.insert(st(&k)?, f(&v)?);
    }
    m.n = o.getattr("n").and_then(|n| n.extract()).unwrap_or(0);
    Ok(m)
}

const TREE_SKIP: [&str; 3] = ["moves", "_states", "ordered"];

pub fn tree(py: Python<'_>, o: &Bound<'_, PyAny>) -> PyResult<Tree> {
    let d = dict_of(o)?;
    let get = |k: &str| -> PyResult<Bound<'_, PyAny>> {
        d.get_item(k)?.ok_or_else(|| PyKeyError::new_err(format!("lanenative: the tree has no {k}")))
    };
    let grid_o = get("grid")?;
    let mut costs = OrdMap::new();
    for (k, v) in items(&get("costs")?)? {
        costs.insert(arc(&k.extract::<String>()?), val(&v)?);
    }
    costs.n = 0;
    let tiles_cache = match d.get_item("_tiles")? {
        Some(t) if !t.is_none() => {
            let mut m: OrdMap<Tile, Vec<Owner>> = OrdMap::new();
            for (k, v) in items(&t)? {
                m.insert(tile(&k)?, iter_of(&v)?.iter().map(owner).collect::<PyResult<_>>()?);
            }
            m.n = 0;
            Some(m)
        }
        _ => None,
    };
    let last_plan = match d.get_item("last_plan")? {
        Some(p) if !p.is_none() => Some(Arc::new(plan(&p)?)),
        _ => None,
    };
    let ordered = match d.get_item("ordered")? {
        Some(v) => Some(v.extract::<bool>()?),
        None => None,
    };
    let known = ["grid", "me", "costs", "succ", "roots", "rides", "lent", "ride_edges", "lanes",
                 "sink_at", "also", "joined", "terminal", "edir_at", "taps", "drops",
                 "mines", "links", "ridden", "linked", "partial", "reserved", "blocked_extra",
                 "feeds_in", "loads", "thru_at", "src_loads", "short", "starved", "lost", "pending",
                 "legs", "under", "also_on", "_tiles", "last_plan"];
    let mut extra = Vec::new();
    for (k, v) in d.iter() {
        let k: String = k.extract()?;
        if !known.contains(&k.as_str()) && !TREE_SKIP.contains(&k.as_str()) {
            extra.push((k, val(&v)?));
        }
    }
    Ok(Tree {
        grid: native_grid(py, &grid_o)?,
        grid_py: Val::Obj(Arc::new(grid_o.unbind())),
        me: get("me")?.extract()?,
        costs,
        succ: st_map(&get("succ")?, mv)?,
        roots: st_map(&get("roots")?, |v| {
            let t = tuple_of(v, 2, "a root")?;
            Ok(Root { init: ln(&t.get_item(0)?)?, how: how(&t.get_item(1)?)? })
        })?,
        rides: st_set(&get("rides")?)?,
        lent: tile_set(&get("lent")?)?,
        ride_edges: st_map(&get("ride_edges")?, ride_edge)?,
        lanes: st_map(&get("lanes")?, ln)?,
        sink_at: st_map(&get("sink_at")?, |v| v.extract::<i64>())?,
        also: {
            let mut m = OrdMap::new();
            for (k, v) in items(&get("also")?)? {
                m.insert(k.extract::<i64>()?, st(&v)?);
            }
            m.n = 0;
            m
        },
        joined: val(&get("joined")?)?,
        terminal: st_map(&get("terminal")?, |v| v.extract::<bool>())?,
        edir_at: st_map(&get("edir_at")?, |v| {
            let e: i64 = v.extract()?;
            if !(0..4).contains(&e) {
                return Err(bad("an edir out of range", v));
            }
            Ok(e as u8)
        })?,
        taps: iter_of(&get("taps")?)?.iter().map(tap_row).collect::<PyResult<_>>()?,
        drops: iter_of(&get("drops")?)?.iter().map(drop_row).collect::<PyResult<_>>()?,
        mines: iter_of(&get("mines")?)?.iter().map(mine_row).collect::<PyResult<_>>()?,
        links: iter_of(&get("links")?)?.iter().map(link_row).collect::<PyResult<_>>()?,
        ridden: val(&get("ridden")?)?,
        linked: iter_of(&get("linked")?)?.iter().map(|v| v.extract::<i64>()).collect::<PyResult<_>>()?,
        partial: val(&get("partial")?)?,
        reserved: tile_set(&get("reserved")?)?,
        blocked_extra: tile_set(&get("blocked_extra")?)?,
        feeds_in: st_map(&get("feeds_in")?, |v| {
            iter_of(v)?.iter().map(|f| {
                let (h, l): (i64, Bound<'_, PyAny>) = f.extract()?;
                Ok((h as u8, ln(&l)?))
            }).collect()
        })?,
        loads: val(&get("loads")?)?,
        thru_at: val(&get("thru_at")?)?,
        src_loads: val(&get("src_loads")?)?,
        short: val(&get("short")?)?,
        starved: val(&get("starved")?)?,
        lost: get("lost")?.extract()?,
        pending: get("pending")?.extract()?,
        legs: val(&get("legs")?)?,
        under: st_set(&get("under")?)?,
        also_on: st_map(&get("also_on")?, ln)?,
        tiles_cache,
        ordered,
        last_plan,
        extra,
    })
}

fn st_dict<'py, V>(py: Python<'py>, m: &OrdMap<St, V>, f: impl Fn(Python<'py>, &V) -> PyResult<PyObject>) -> PyResult<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    for (k, v) in m.iter() {
        d.set_item(st_py(py, k)?, f(py, v)?)?;
    }
    Ok(d)
}

fn vals_py<'py>(py: Python<'py>, v: &[Val]) -> PyResult<Bound<'py, PyList>> {
    let items: PyResult<Vec<PyObject>> = v.iter().map(|x| x.to_py(py)).collect();
    PyList::new(py, items?)
}

/// The tree as a ``LaneTree`` again.
pub fn tree_py(py: Python<'_>, t: &Tree) -> PyResult<PyObject> {
    let o = new_of(py, "fk.router.carried.lanesearch", "LaneTree")?;
    let d = dict_of(&o)?;
    let ls = py.import("fk.router.carried.lanesearch")?;
    d.set_item("grid", t.grid_py.to_py(py)?)?;
    d.set_item("me", t.me)?;
    let costs = PyDict::new(py);
    for (k, v) in t.costs.iter() {
        costs.set_item(&**k, v.to_py(py)?)?;
    }
    d.set_item("costs", costs)?;
    d.set_item("moves", ls.getattr("_moves_of")?.call0()?)?;
    d.set_item("succ", counted(py, st_dict(py, &t.succ, |py, m| Ok(mv_py(py, m)?.into_any().unbind()))?, t.succ.n)?)?;
    d.set_item("roots", counted(py, st_dict(py, &t.roots, |py, r| Ok(root_py(py, r)?.into_any().unbind()))?, t.roots.n)?)?;
    d.set_item("_states", py.None())?;
    d.set_item("rides", set_py(py, t.rides.iter(), |py, s| Ok(st_py(py, s)?.into_any().unbind()), false)?)?;
    d.set_item("lent", set_py(py, t.lent.iter(), |py, s| Ok(tile_py(py, *s)?.into_any().unbind()), true)?)?;
    d.set_item("ride_edges", st_dict(py, &t.ride_edges, |py, e| ride_edge_py(py, e))?)?;
    d.set_item("lanes", st_dict(py, &t.lanes, |py, l| Ok(ln_py(py, *l)?.into_any().unbind()))?)?;
    d.set_item("sink_at", st_dict(py, &t.sink_at, |py, i| Ok(i.into_pyobject(py)?.into_any().unbind()))?)?;
    let also = PyDict::new(py);
    for (i, s) in t.also.iter() {
        also.set_item(*i, st_py(py, s)?)?;
    }
    d.set_item("also", also)?;
    d.set_item("joined", t.joined.to_py(py)?)?;
    d.set_item("terminal", st_dict(py, &t.terminal, |py, b| Ok(pyo3::types::PyBool::new(py, *b).to_owned().into_any().unbind()))?)?;
    d.set_item("edir_at", st_dict(py, &t.edir_at, |py, e| Ok((*e as i64).into_pyobject(py)?.into_any().unbind()))?)?;
    d.set_item("taps", vals_py(py, &t.taps.iter().map(tap_val).collect::<Vec<_>>())?)?;
    d.set_item("drops", vals_py(py, &t.drops.iter().map(drop_val).collect::<Vec<_>>())?)?;
    d.set_item("mines", vals_py(py, &t.mines.iter().map(mine_val).collect::<Vec<_>>())?)?;
    d.set_item("links", vals_py(py, &t.links.iter().map(link_val).collect::<Vec<_>>())?)?;
    d.set_item("ridden", t.ridden.to_py(py)?)?;
    d.set_item("linked", set_py(py, t.linked.iter(), |py, i| Ok(i.into_pyobject(py)?.into_any().unbind()), false)?)?;
    d.set_item("partial", t.partial.to_py(py)?)?;
    d.set_item("reserved", set_py(py, t.reserved.iter(), |py, s| Ok(tile_py(py, *s)?.into_any().unbind()), false)?)?;
    d.set_item("blocked_extra", set_py(py, t.blocked_extra.iter(), |py, s| Ok(tile_py(py, *s)?.into_any().unbind()), false)?)?;
    d.set_item("feeds_in", st_dict(py, &t.feeds_in, |py, v| {
        let row: PyResult<Vec<PyObject>> = v.iter()
            .map(|(h, l)| Ok((*h as i64, ln_py(py, *l)?).into_pyobject(py)?.into_any().unbind())).collect();
        Ok(PyList::new(py, row?)?.into_any().unbind())
    })?)?;
    d.set_item("loads", t.loads.to_py(py)?)?;
    d.set_item("thru_at", t.thru_at.to_py(py)?)?;
    d.set_item("src_loads", t.src_loads.to_py(py)?)?;
    d.set_item("short", t.short.to_py(py)?)?;
    d.set_item("starved", t.starved.to_py(py)?)?;
    d.set_item("lost", t.lost)?;
    d.set_item("pending", t.pending)?;
    d.set_item("legs", t.legs.to_py(py)?)?;
    d.set_item("under", set_py(py, t.under.iter(), |py, s| Ok(st_py(py, s)?.into_any().unbind()), false)?)?;
    d.set_item("also_on", st_dict(py, &t.also_on, |py, l| Ok(ln_py(py, *l)?.into_any().unbind()))?)?;
    match &t.tiles_cache {
        None => d.set_item("_tiles", py.None())?,
        Some(m) => d.set_item("_tiles", tiles_py(py, m)?)?,
    }
    if let Some(p) = &t.last_plan {
        d.set_item("last_plan", plan_py(py, p)?)?;
    }
    if let Some(b) = t.ordered {
        d.set_item("ordered", b)?;
    }
    for (k, v) in &t.extra {
        d.set_item(k, v.to_py(py)?)?;
    }
    Ok(o.unbind())
}

pub fn tiles_py(py: Python<'_>, m: &OrdMap<Tile, Vec<Owner>>) -> PyResult<PyObject> {
    let d = PyDict::new(py);
    for (k, v) in m.iter() {
        let row: PyResult<Vec<PyObject>> = v.iter().map(|o| owner_py(py, o)).collect();
        d.set_item(tile_py(py, *k)?, PyList::new(py, row?)?)?;
    }
    Ok(d.into_any().unbind())
}

// -- goals ----------------------------------------------------------------------------------------
fn hand_opt(o: &Bound<'_, PyAny>) -> PyResult<HandOpt> {
    let mut hands = Vec::new();
    for h in iter_of(&o.getattr("hands")?)? {
        let (n, c): (String, i64) = h.extract()?;
        hands.push((arc(&n), c));
    }
    Ok(HandOpt { hands, rate: o.getattr("rate")?.extract()?, price: o.getattr("price")?.extract()? })
}

fn hand_opt_py(py: Python<'_>, h: &HandOpt) -> PyResult<PyObject> {
    let hands: PyResult<Vec<PyObject>> = h.hands.iter()
        .map(|(n, c)| Ok((&**n, *c).into_pyobject(py)?.into_any().unbind())).collect();
    let cls = py.import("fk.router.carried.handopts")?.getattr("Option")?;
    Ok(cls.call1((PyTuple::new(py, hands?)?, h.rate, h.price))?.unbind())
}

fn ids_of(o: &Bound<'_, PyAny>) -> PyResult<Vec<i32>> {
    iter_of(o)?.iter().map(|v| v.extract::<i32>()).collect()
}

fn ids_py(py: Python<'_>, v: &[i32]) -> PyResult<PyObject> {
    Ok(PyFrozenSet::new(py, v)?.into_any().unbind())
}

fn opt_ids(o: &Bound<'_, PyAny>) -> PyResult<Option<Vec<i32>>> {
    if o.is_none() { Ok(None) } else { Ok(Some(ids_of(o)?)) }
}

fn opt_ids_py(py: Python<'_>, v: &Option<Vec<i32>>) -> PyResult<PyObject> {
    match v {
        None => Ok(py.None()),
        Some(v) => ids_py(py, v),
    }
}

fn extras(d: &Bound<'_, PyDict>, known: &[&str]) -> PyResult<Vec<(String, Val)>> {
    let mut out = Vec::new();
    for (k, v) in d.iter() {
        let k: String = k.extract()?;
        if !known.contains(&k.as_str()) {
            out.push((k, val(&v)?));
        }
    }
    Ok(out)
}

pub fn goal(o: &Bound<'_, PyAny>) -> PyResult<Goal> {
    let cls: String = o.get_type().name()?.extract()?;
    let d = dict_of(o)?;
    let get = |k: &str| -> PyResult<Bound<'_, PyAny>> {
        d.get_item(k)?.ok_or_else(|| PyKeyError::new_err(format!("lanenative: the {cls} has no {k}")))
    };
    Ok(match cls.as_str() {
        "Fixed" => Goal::Fixed(Fixed { name: val(&get("name")?)?, tile: tile(&get("tile")?)?,
                                       edir: get("edir")?.extract()?, need: ln(&get("need")?)?,
                                       nets: opt_ids(&get("_nets")?)? }),
        "Way" => Goal::Way(Way { name: val(&get("name")?)?, tile: tile(&get("tile")?)?,
                                 need: ln(&get("need")?)?, nets: opt_ids(&get("_nets")?)?,
                                 edir: get("edir")?.extract()? }),
        "Tap" => {
            let need = get("need")?;
            let options = get("options")?;
            let names = |o: Bound<'_, PyAny>| -> PyResult<Vec<Arc<str>>> {
                iter_of(&o)?.iter().map(|n| Ok(arc(&n.extract::<String>()?))).collect()
            };
            Goal::Tap(Tap {
                name: val(&get("name")?)?,
                rect: get("rect")?.extract()?,
                nets: ids_of(&get("nets")?)?,
                k: get("k")?.extract()?,
                inserters: names(get("inserters")?)?,
                reject: ids_of(&get("reject")?)?,
                need: if need.is_none() { None } else { Some(ln(&need)?) },
                options: if options.is_none() { None } else {
                    Some(iter_of(&options)?.iter().map(hand_opt).collect::<PyResult<_>>()?)
                },
                prices: val(&get("prices")?)?,
                rates: val(&get("rates")?)?,
                flow: val(&get("flow")?)?,
                rings: val(&get("_rings")?)?,
                far_now: val(&get("_far_now")?)?,
                lent: val(&get("lent")?)?,
                no_pick: val(&get("no_pick")?)?,
                over: val(&get("over")?)?,
                extra: extras(&d, &["name", "rect", "nets", "k", "inserters", "reject", "need", "options",
                                    "prices", "rates", "flow", "_rings", "_far_now", "lent", "no_pick", "over"])?,
            })
        }
        _ => return Err(bad("a goal of no known kind", o)),
    })
}

pub fn goal_py(py: Python<'_>, g: &Goal) -> PyResult<PyObject> {
    match g {
        Goal::Fixed(f) => {
            let o = new_of(py, "fk.router.carried.lanesearch", "Fixed")?;
            let d = dict_of(&o)?;
            d.set_item("name", f.name.to_py(py)?)?;
            d.set_item("tile", tile_py(py, f.tile)?)?;
            d.set_item("edir", f.edir)?;
            d.set_item("need", ln_py(py, f.need)?)?;
            d.set_item("_nets", opt_ids_py(py, &f.nets)?)?;
            Ok(o.unbind())
        }
        Goal::Way(w) => {
            let o = new_of(py, "fk.router.carried.lanesearch", "Way")?;
            let d = dict_of(&o)?;
            d.set_item("name", w.name.to_py(py)?)?;
            d.set_item("tile", tile_py(py, w.tile)?)?;
            d.set_item("need", ln_py(py, w.need)?)?;
            d.set_item("_nets", opt_ids_py(py, &w.nets)?)?;
            d.set_item("edir", w.edir)?;
            Ok(o.unbind())
        }
        Goal::Tap(t) => {
            let o = new_of(py, "fk.router.carried.lanesearch", "Tap")?;
            let d = dict_of(&o)?;
            d.set_item("name", t.name.to_py(py)?)?;
            d.set_item("rect", t.rect)?;
            d.set_item("nets", ids_py(py, &t.nets)?)?;
            d.set_item("k", t.k)?;
            let ins: Vec<&str> = t.inserters.iter().map(|s| &**s).collect();
            d.set_item("inserters", PyTuple::new(py, ins)?)?;
            d.set_item("reject", ids_py(py, &t.reject)?)?;
            d.set_item("need", match t.need {
                None => py.None(),
                Some(l) => ln_py(py, l)?.into_any().unbind(),
            })?;
            d.set_item("options", match &t.options {
                None => py.None(),
                Some(v) => {
                    let items: PyResult<Vec<PyObject>> = v.iter().map(|h| hand_opt_py(py, h)).collect();
                    PyList::new(py, items?)?.into_any().unbind()
                }
            })?;
            d.set_item("prices", t.prices.to_py(py)?)?;
            d.set_item("rates", t.rates.to_py(py)?)?;
            d.set_item("flow", t.flow.to_py(py)?)?;
            d.set_item("_rings", t.rings.to_py(py)?)?;
            d.set_item("_far_now", t.far_now.to_py(py)?)?;
            d.set_item("lent", t.lent.to_py(py)?)?;
            d.set_item("no_pick", t.no_pick.to_py(py)?)?;
            d.set_item("over", t.over.to_py(py)?)?;
            for (k, v) in &t.extra {
                d.set_item(k, v.to_py(py)?)?;
            }
            Ok(o.unbind())
        }
    }
}

pub fn goals(o: &Bound<'_, PyAny>) -> PyResult<Vec<Goal>> {
    iter_of(o)?.iter().map(goal).collect()
}

pub fn put(o: &Bound<'_, PyAny>) -> PyResult<Put> {
    let d = dict_of(o)?;
    let get = |k: &str| -> PyResult<Bound<'_, PyAny>> {
        d.get_item(k)?.ok_or_else(|| PyKeyError::new_err(format!("lanenative: the Put has no {k}")))
    };
    Ok(Put {
        options: iter_of(&get("options")?)?.iter().map(hand_opt).collect::<PyResult<_>>()?,
        prices: val(&get("prices")?)?,
        rates: val(&get("rates")?)?,
        flow: val(&get("flow")?)?,
        extra: extras(&d, &["options", "prices", "rates", "flow"])?,
    })
}

pub fn put_py(py: Python<'_>, p: &Put) -> PyResult<PyObject> {
    let o = new_of(py, "fk.router.carried.lanesearch", "Put")?;
    let d = dict_of(&o)?;
    let items: PyResult<Vec<PyObject>> = p.options.iter().map(|h| hand_opt_py(py, h)).collect();
    d.set_item("options", PyList::new(py, items?)?)?;
    d.set_item("prices", p.prices.to_py(py)?)?;
    d.set_item("rates", p.rates.to_py(py)?)?;
    d.set_item("flow", p.flow.to_py(py)?)?;
    for (k, v) in &p.extra {
        d.set_item(k, v.to_py(py)?)?;
    }
    Ok(o.unbind())
}

// -- hosts ----------------------------------------------------------------------------------------
fn kind_of(o: &Bound<'_, PyAny>) -> PyResult<Kind> {
    Kind::of(&o.extract::<String>()?).ok_or_else(|| bad("a carrier", o))
}

pub fn host(o: &Bound<'_, PyAny>) -> PyResult<Host> {
    let d = dict_of(o)?;
    let get = |k: &str| -> PyResult<Bound<'_, PyAny>> {
        d.get_item(k)?.ok_or_else(|| PyKeyError::new_err(format!("lanenative: the Host has no {k}")))
    };
    let leave = get("leave")?;
    Ok(Host {
        tile: tile(&get("tile")?)?,
        heading: get("heading")?.extract()?,
        kind: kind_of(&get("kind")?)?,
        lanes: ln(&get("lanes")?)?,
        next: iter_of(&get("next")?)?.iter().map(tile).collect::<PyResult<_>>()?,
        feeds: iter_of(&get("feeds")?)?.iter().map(|f| {
            let (h, l): (i64, Bound<'_, PyAny>) = f.extract()?;
            Ok((h, ln(&l)?))
        }).collect::<PyResult<_>>()?,
        leave: if leave.is_none() { None } else { Some(tile(&leave)?) },
        owner: val(&get("owner")?)?,
        spare: val(&get("spare")?)?,
        ends: get("ends")?.extract()?,
        poison: get("poison")?.extract()?,
        extra: extras(&d, &["tile", "heading", "kind", "lanes", "next", "feeds", "leave", "owner",
                            "spare", "ends", "poison"])?,
    })
}

pub fn host_py(py: Python<'_>, h: &Host) -> PyResult<PyObject> {
    let o = new_of(py, "fk.router.carried.lanesearch", "Host")?;
    let d = dict_of(&o)?;
    d.set_item("tile", tile_py(py, h.tile)?)?;
    d.set_item("heading", h.heading)?;
    d.set_item("kind", h.kind.name())?;
    d.set_item("lanes", ln_py(py, h.lanes)?)?;
    let next: PyResult<Vec<_>> = h.next.iter().map(|t| tile_py(py, *t)).collect();
    d.set_item("next", PyList::new(py, next?)?)?;
    let feeds: PyResult<Vec<PyObject>> = h.feeds.iter()
        .map(|(x, l)| Ok((*x, ln_py(py, *l)?).into_pyobject(py)?.into_any().unbind())).collect();
    d.set_item("feeds", PyList::new(py, feeds?)?)?;
    d.set_item("leave", match h.leave {
        None => py.None(),
        Some(t) => tile_py(py, t)?.into_any().unbind(),
    })?;
    d.set_item("owner", h.owner.to_py(py)?)?;
    d.set_item("spare", h.spare.to_py(py)?)?;
    d.set_item("ends", h.ends)?;
    d.set_item("poison", h.poison)?;
    for (k, v) in &h.extra {
        d.set_item(k, v.to_py(py)?)?;
    }
    Ok(o.unbind())
}

pub fn hosts(o: &Bound<'_, PyAny>) -> PyResult<Hosts> {
    let mut rows = Vec::new();
    for r in iter_of(o)? {
        let (t, h, k, l): (Bound<'_, PyAny>, i64, Bound<'_, PyAny>, Bound<'_, PyAny>) = r.extract()?;
        rows.push((tile(&t)?, h, kind_of(&k)?, ln(&l)?));
    }
    Ok(Hosts {
        rows,
        ends: tile_set(&o.getattr("ends")?)?,
        poison: tile_set(&o.getattr("poison")?)?,
        lent: val(&o.getattr("lent")?)?,
        no_pick: val(&o.getattr("no_pick")?)?,
        owner: val(&o.getattr("owner")?)?,
        spare: val(&o.getattr("spare")?)?,
        alias: val(&o.getattr("alias")?)?,
        extra: extras(&dict_of(o)?, &["ends", "poison", "lent", "no_pick", "owner", "spare", "alias"])?,
    })
}

pub fn hosts_py(py: Python<'_>, h: &Hosts) -> PyResult<PyObject> {
    let rows: PyResult<Vec<PyObject>> = h.rows.iter().map(|(t, x, k, l)| {
        Ok((tile_py(py, *t)?, *x, k.name(), ln_py(py, *l)?).into_pyobject(py)?.into_any().unbind())
    }).collect();
    let o = py.import("fk.router.carried.lanesearch")?.getattr("Hosts")?.call1((PyList::new(py, rows?)?,))?;
    let d = dict_of(&o)?;
    d.set_item("ends", set_py(py, h.ends.iter(), |py, t| Ok(tile_py(py, *t)?.into_any().unbind()), true)?)?;
    d.set_item("poison", set_py(py, h.poison.iter(), |py, t| Ok(tile_py(py, *t)?.into_any().unbind()), true)?)?;
    d.set_item("lent", h.lent.to_py(py)?)?;
    d.set_item("no_pick", h.no_pick.to_py(py)?)?;
    d.set_item("owner", h.owner.to_py(py)?)?;
    d.set_item("spare", h.spare.to_py(py)?)?;
    d.set_item("alias", h.alias.to_py(py)?)?;
    for (k, v) in &h.extra {
        d.set_item(k, v.to_py(py)?)?;
    }
    Ok(o.unbind())
}

pub fn host_map(o: &Bound<'_, PyAny>) -> PyResult<HostMap> {
    let mut hosts = OrdMap::new();
    for (k, v) in items(o)? {
        hosts.insert(tile(&k)?, host(&v)?);
    }
    hosts.n = 0;
    Ok(HostMap { hosts, extra: extras(&dict_of(o)?, &[])? })
}

pub fn host_map_py(py: Python<'_>, m: &HostMap) -> PyResult<PyObject> {
    let o = py.import("fk.router.carried.lanesearch")?.getattr("_HostMap")?.call0()?;
    for (k, v) in m.hosts.iter() {
        o.set_item(tile_py(py, *k)?, host_py(py, v)?)?;
    }
    for (k, v) in &m.extra {
        o.setattr(k.as_str(), v.to_py(py)?)?;
    }
    Ok(o.unbind())
}

pub fn standing(o: &Bound<'_, PyAny>) -> PyResult<Standing> {
    let d = dict_of(o)?;
    let get = |k: &str| -> PyResult<Bound<'_, PyAny>> {
        d.get_item(k)?.ok_or_else(|| PyKeyError::new_err(format!("lanenative: the Standing has no {k}")))
    };
    let mut belts = Vec::new();
    for b in iter_of(&get("belts")?)? {
        let (t, h, k): (Bound<'_, PyAny>, i64, Bound<'_, PyAny>) = b.extract()?;
        belts.push((tile(&t)?, h, kind_of(&k)?));
    }
    let mut lanes = OrdMap::new();
    for (k, v) in items(&get("lanes")?)? {
        lanes.insert(tile(&k)?, ln(&v)?);
    }
    lanes.n = 0;
    let mut feeds = OrdMap::new();
    for (k, v) in items(&get("feeds")?)? {
        feeds.insert(tile(&k)?, iter_of(&v)?.iter().map(|h| h.extract::<i64>()).collect::<PyResult<_>>()?);
    }
    feeds.n = 0;
    Ok(Standing {
        belts,
        hands: val(&get("hands")?)?,
        lanes,
        must_keep: get("must_keep")?.extract()?,
        partial: get("partial")?.extract()?,
        feeds,
        behind: val(&get("behind")?)?,
        lent: tile_set(&get("lent")?)?,
        extra: extras(&d, &["belts", "hands", "lanes", "must_keep", "partial", "feeds", "behind", "lent"])?,
    })
}

pub fn standing_py(py: Python<'_>, s: &Standing) -> PyResult<PyObject> {
    let o = new_of(py, "fk.router.carried.lanesearch", "Standing")?;
    let d = dict_of(&o)?;
    let belts: PyResult<Vec<PyObject>> = s.belts.iter()
        .map(|(t, h, k)| Ok((tile_py(py, *t)?, *h, k.name()).into_pyobject(py)?.into_any().unbind())).collect();
    d.set_item("belts", PyList::new(py, belts?)?)?;
    d.set_item("hands", s.hands.to_py(py)?)?;
    let lanes = PyDict::new(py);
    for (k, v) in s.lanes.iter() {
        lanes.set_item(tile_py(py, *k)?, ln_py(py, *v)?)?;
    }
    d.set_item("lanes", lanes)?;
    d.set_item("must_keep", s.must_keep)?;
    d.set_item("partial", s.partial)?;
    let feeds = PyDict::new(py);
    for (k, v) in s.feeds.iter() {
        feeds.set_item(tile_py(py, *k)?, PyList::new(py, v)?)?;
    }
    d.set_item("feeds", feeds)?;
    d.set_item("behind", s.behind.to_py(py)?)?;
    d.set_item("lent", set_py(py, s.lent.iter(), |py, t| Ok(tile_py(py, *t)?.into_any().unbind()), true)?)?;
    for (k, v) in &s.extra {
        d.set_item(k, v.to_py(py)?)?;
    }
    Ok(o.unbind())
}

// -- the job --------------------------------------------------------------------------------------
pub fn job(o: &Bound<'_, PyAny>) -> PyResult<Job> {
    let d = dict_of(o)?;
    let get = |k: &str| -> PyResult<Bound<'_, PyAny>> {
        d.get_item(k)?.ok_or_else(|| PyKeyError::new_err(format!("lanenative: the LaneJob has no {k}")))
    };
    let mut mines = OrdMap::new();
    for (k, v) in items(&get("mines")?)? {
        let (t, m, hand): (Bound<'_, PyAny>, i64, bool) = v.extract()?;
        mines.insert(val(&k)?, (tile(&t)?, m, hand));
    }
    mines.n = 0;
    let mut stand = OrdMap::new();
    for (k, v) in items(&get("standing")?)? {
        stand.insert(k.extract::<i64>()?, standing(&v)?);
    }
    stand.n = 0;
    let mut puts = OrdMap::new();
    for (k, v) in items(&get("puts")?)? {
        puts.insert(val(&k)?, put(&v)?);
    }
    puts.n = 0;
    let mut starts = OrdMap::new();
    for (k, v) in items(&get("starts")?)? {
        let mut rows = Vec::new();
        for r in iter_of(&v)? {
            let (t, h, l): (Bound<'_, PyAny>, i64, Bound<'_, PyAny>) = r.extract()?;
            rows.push((tile(&t)?, h, ln(&l)?));
        }
        starts.insert(k.extract::<i64>()?, rows);
    }
    starts.n = 0;
    let mut sources = OrdMap::new();
    for (k, v) in items(&get("sources")?)? {
        let mut rows = Vec::new();
        for r in iter_of(&v)? {
            let (key, rect): (Bound<'_, PyAny>, (i64, i64, i64, i64)) = r.extract()?;
            rows.push((val(&key)?, rect));
        }
        sources.insert(k.extract::<i64>()?, rows);
    }
    sources.n = 0;
    Ok(Job {
        nets: iter_of(&get("nets")?)?.iter().map(val).collect::<PyResult<_>>()?,
        under: val(&get("under")?)?,
        flow: val(&get("flow")?)?,
        mines,
        standing: stand,
        far_last: get("far_last")?.extract()?,
        puts,
        direct: get("direct")?.extract()?,
        arms: val(&get("arms")?)?,
        link_k: val(&get("link_k")?)?,
        shared: val(&get("shared")?)?,
        rounds: get("rounds")?.extract()?,
        straight: get("straight")?.extract()?,
        no_stub: get("no_stub")?.extract()?,
        starts,
        sources,
        goals: goals(&get("goals")?)?,
        hands_of: val(&get("hands_of")?)?,
        rates: val(&get("rates")?)?,
        cap: val(&get("cap")?)?,
        hands: iter_of(&get("hands")?)?.iter().map(|n| Ok(arc(&n.extract::<String>()?))).collect::<PyResult<_>>()?,
        extra: extras(&d, &["nets", "under", "flow", "mines", "standing", "far_last", "puts", "direct",
                            "arms", "link_k", "shared", "rounds", "straight", "no_stub", "starts",
                            "sources", "goals", "hands_of", "rates", "cap", "hands"])?,
    })
}

pub fn job_py(py: Python<'_>, j: &Job) -> PyResult<PyObject> {
    let o = new_of(py, "fk.router.carried.lanesearch", "LaneJob")?;
    let d = dict_of(&o)?;
    d.set_item("nets", vals_py(py, &j.nets)?)?;
    d.set_item("under", j.under.to_py(py)?)?;
    d.set_item("flow", j.flow.to_py(py)?)?;
    let mines = PyDict::new(py);
    for (k, (t, m, hand)) in j.mines.iter() {
        mines.set_item(k.to_py(py)?, (tile_py(py, *t)?, *m, *hand))?;
    }
    d.set_item("mines", mines)?;
    let stand = PyDict::new(py);
    for (k, v) in j.standing.iter() {
        stand.set_item(*k, standing_py(py, v)?)?;
    }
    d.set_item("standing", stand)?;
    d.set_item("far_last", j.far_last)?;
    let puts = PyDict::new(py);
    for (k, v) in j.puts.iter() {
        puts.set_item(k.to_py(py)?, put_py(py, v)?)?;
    }
    d.set_item("puts", puts)?;
    d.set_item("direct", j.direct)?;
    d.set_item("arms", j.arms.to_py(py)?)?;
    d.set_item("link_k", j.link_k.to_py(py)?)?;
    d.set_item("shared", j.shared.to_py(py)?)?;
    d.set_item("rounds", j.rounds)?;
    d.set_item("straight", j.straight)?;
    d.set_item("no_stub", j.no_stub)?;
    let starts = PyDict::new(py);
    for (k, rows) in j.starts.iter() {
        let r: PyResult<Vec<PyObject>> = rows.iter()
            .map(|(t, h, l)| Ok((tile_py(py, *t)?, *h, ln_py(py, *l)?).into_pyobject(py)?.into_any().unbind())).collect();
        starts.set_item(*k, PyList::new(py, r?)?)?;
    }
    d.set_item("starts", starts)?;
    let sources = PyDict::new(py);
    for (k, rows) in j.sources.iter() {
        let r: PyResult<Vec<PyObject>> = rows.iter()
            .map(|(key, rect)| Ok((key.to_py(py)?, *rect).into_pyobject(py)?.into_any().unbind())).collect();
        sources.set_item(*k, PyList::new(py, r?)?)?;
    }
    d.set_item("sources", sources)?;
    let gs: PyResult<Vec<PyObject>> = j.goals.iter().map(|g| goal_py(py, g)).collect();
    d.set_item("goals", PyList::new(py, gs?)?)?;
    d.set_item("hands_of", j.hands_of.to_py(py)?)?;
    d.set_item("rates", j.rates.to_py(py)?)?;
    d.set_item("cap", j.cap.to_py(py)?)?;
    let hands: Vec<&str> = j.hands.iter().map(|s| &**s).collect();
    d.set_item("hands", PyTuple::new(py, hands)?)?;
    for (k, v) in &j.extra {
        d.set_item(k, v.to_py(py)?)?;
    }
    Ok(o.unbind())
}
