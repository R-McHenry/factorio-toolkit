//! ``fkroute.NativeTree``: a LaneTree held natively, with its methods under their Python names
//! (for the parity harness and FK_NATIVE=check), and the round trips of the other objects.
use std::sync::Arc;

use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList, PyTuple};
use rustc_hash::{FxHashMap, FxHashSet};

use super::conv::{self, err, lane_name, ln, ln_py, st, st_py, tile, tile_py};
use super::model::*;
use super::phys;
use super::tree::Preds;
use super::val::Val;

#[pyclass(module = "fkroute")]
pub struct NativeTree {
    pub tree: Tree,
}

fn st_set_py(py: Python<'_>, s: &FxHashSet<St>) -> PyResult<PyObject> {
    let v: PyResult<Vec<_>> = s.iter().map(|x| st_py(py, x)).collect();
    Ok(pyo3::types::PySet::new(py, v?)?.into_any().unbind())
}

fn tile_set_py(py: Python<'_>, s: &FxHashSet<Tile>) -> PyResult<PyObject> {
    let v: PyResult<Vec<_>> = s.iter().map(|x| tile_py(py, *x)).collect();
    Ok(pyo3::types::PySet::new(py, v?)?.into_any().unbind())
}

fn opt_preds(p: Option<&Bound<'_, PyAny>>) -> PyResult<Option<Preds>> {
    match p {
        Some(p) if !p.is_none() => Ok(Some(conv::preds(p)?)),
        _ => Ok(None),
    }
}

#[pymethods]
impl NativeTree {
    /// ``NativeTree.from_py(tree)``
    #[staticmethod]
    fn from_py(py: Python<'_>, tree: &Bound<'_, PyAny>) -> PyResult<NativeTree> {
        Ok(NativeTree { tree: conv::tree(py, tree)? })
    }

    /// The tree as a ``LaneTree`` again.
    fn to_py(&self, py: Python<'_>) -> PyResult<PyObject> {
        conv::tree_py(py, &self.tree)
    }

    #[getter]
    fn lanes(&self, py: Python<'_>) -> PyResult<PyObject> {
        let d = PyDict::new(py);
        for (k, v) in self.tree.lanes.iter() {
            d.set_item(st_py(py, k)?, ln_py(py, *v)?)?;
        }
        Ok(d.into_any().unbind())
    }

    #[getter]
    fn lost(&self) -> bool {
        self.tree.lost
    }

    #[getter]
    fn last_plan(&self, py: Python<'_>) -> PyResult<PyObject> {
        match &self.tree.last_plan {
            Some(p) => conv::plan_py(py, p),
            None => Ok(py.None()),
        }
    }

    fn states(&self, py: Python<'_>) -> PyResult<PyObject> {
        let v: PyResult<Vec<_>> = self.tree.states().iter().map(|s| st_py(py, s)).collect();
        Ok(PyList::new(py, v?)?.into_any().unbind())
    }

    fn _walk(&self, py: Python<'_>) -> PyResult<PyObject> {
        self.states(py)
    }

    fn own(&self, py: Python<'_>) -> PyResult<PyObject> {
        let v: PyResult<Vec<_>> = self.tree.own().iter().map(|s| st_py(py, s)).collect();
        Ok(PyList::new(py, v?)?.into_any().unbind())
    }

    fn tiles(&mut self, py: Python<'_>) -> PyResult<PyObject> {
        if self.tree.tiles_cache.is_none() {
            self.tree.tiles_cache = Some(self.tree.make_tiles());
        }
        conv::tiles_py(py, self.tree.tiles_cache.as_ref().unwrap())
    }

    fn touch(&mut self) {
        self.tree.touch();
    }

    fn overlaps(&self, py: Python<'_>) -> PyResult<PyObject> {
        let v: PyResult<Vec<_>> = self.tree.overlaps().iter().map(|t| tile_py(py, *t)).collect();
        Ok(PyList::new(py, v?)?.into_any().unbind())
    }

    fn free(&self, t: &Bound<'_, PyAny>) -> PyResult<bool> {
        self.tree.free(tile(t)?).map_err(err)
    }

    #[pyo3(signature = (*tiles))]
    fn soft_at(&self, tiles: &Bound<'_, PyTuple>) -> PyResult<f64> {
        let ts: PyResult<Vec<Tile>> = tiles.iter().map(|t| tile(&t)).collect();
        Ok(self.tree.soft_at(&ts?))
    }

    fn spans(&self, py: Python<'_>) -> PyResult<PyObject> {
        let s = self.tree.spans();
        let d = PyDict::new(py);
        d.set_item(0, tile_set_py(py, &s[0])?)?;
        d.set_item(1, tile_set_py(py, &s[1])?)?;
        Ok(d.into_any().unbind())
    }

    fn out_heading(&self, s: &Bound<'_, PyAny>) -> PyResult<i64> {
        Ok(self.tree.out_heading(&st(s)?) as i64)
    }

    fn fronts(&self, py: Python<'_>) -> PyResult<PyObject> {
        let d = PyDict::new(py);
        for (k, v) in self.tree.fronts().iter() {
            d.set_item(tile_py(py, *k)?, tile_py(py, *v)?)?;
        }
        Ok(d.into_any().unbind())
    }

    fn preds(&self, py: Python<'_>) -> PyResult<PyObject> {
        conv::preds_py(py, &self.tree.preds())
    }

    fn carrier(&self, s: &Bound<'_, PyAny>) -> PyResult<&'static str> {
        Ok(self.tree.carrier(&st(s)?).name())
    }

    fn feed_headings(&self, s: &Bound<'_, PyAny>, preds: &Bound<'_, PyAny>) -> PyResult<Vec<i64>> {
        let p = conv::preds(preds)?;
        Ok(self.tree.feed_headings(&st(s)?, &p).into_iter().map(|h| h as i64).collect())
    }

    fn is_turn(&self, s: &Bound<'_, PyAny>, preds: &Bound<'_, PyAny>) -> PyResult<bool> {
        let p = conv::preds(preds)?;
        self.tree.is_turn(&st(s)?, &p).map_err(err)
    }

    fn drop_lane_at(&self, s: &Bound<'_, PyAny>, q: &Bound<'_, PyAny>, preds: &Bound<'_, PyAny>) -> PyResult<&'static str> {
        let p = conv::preds(preds)?;
        Ok(lane_name(self.tree.drop_lane_at(&st(s)?, tile(q)?, &p).map_err(err)?))
    }

    fn carried(&self, py: Python<'_>) -> PyResult<PyObject> {
        let d = PyDict::new(py);
        for (k, v) in self.tree.carried().iter() {
            let row: PyResult<Vec<_>> = v.iter().map(|s| st_py(py, s)).collect();
            d.set_item(st_py(py, k)?, PyList::new(py, row?)?)?;
        }
        Ok(d.into_any().unbind())
    }

    fn mine_lane_at(&self, s: &Bound<'_, PyAny>, m: i64) -> PyResult<&'static str> {
        Ok(lane_name(self.tree.mine_lane_at(&st(s)?, m).map_err(err)?))
    }

    fn _mined(&self, py: Python<'_>) -> PyResult<PyObject> {
        let (m, orphan) = self.tree.mined();
        let d = PyDict::new(py);
        for (k, v) in m.iter() {
            let row: PyResult<Vec<PyObject>> = v.iter()
                .map(|(m, key)| Ok((*m, key.to_py(py)?).into_pyobject(py)?.into_any().unbind())).collect();
            d.set_item(st_py(py, k)?, PyList::new(py, row?)?)?;
        }
        Ok((d, orphan).into_pyobject(py)?.into_any().unbind())
    }

    /// ``propagate(extra=(), plan=None)``: changes this tree's lanes, ``lost`` and ``last_plan``.
    #[pyo3(signature = (extra=None, plan=None))]
    fn propagate(&mut self, extra: Option<&Bound<'_, PyAny>>, plan: Option<&Bound<'_, PyAny>>) -> PyResult<bool> {
        let mut ex = Vec::new();
        if let Some(e) = extra {
            for row in e.try_iter()? {
                let (s, h, l): (Bound<'_, PyAny>, i64, Bound<'_, PyAny>) = row?.extract()?;
                ex.push((st(&s)?, h as u8, ln(&l)?));
            }
        }
        let plan = match plan {
            Some(p) if !p.is_none() => Some(Arc::new(conv::plan(p)?)),
            _ => None,
        };
        self.tree.propagate(&ex, plan).map_err(err)
    }

    fn _prop_plan(&self, py: Python<'_>) -> PyResult<PyObject> {
        conv::plan_py(py, &self.tree.prop_plan().map_err(err)?)
    }

    fn tokens(&self, py: Python<'_>) -> PyResult<PyObject> {
        let tok = self.tree.tokens().map_err(err)?;
        let d = PyDict::new(py);
        for (k, v) in tok.iter() {
            let e = PyDict::new(py);
            for i in 0..2 {
                e.set_item(lane_name(i as u8), Val::FrozenSet(Arc::from(v[i].0.clone())).to_py(py)?)?;
            }
            d.set_item(st_py(py, k)?, e)?;
        }
        Ok(d.into_any().unbind())
    }

    fn _edge_lanes(&self, a: &Bound<'_, PyAny>, c: &Bound<'_, PyAny>, ln: u8, preds: &Bound<'_, PyAny>) -> PyResult<Vec<i64>> {
        let p = conv::preds(preds)?;
        Ok(self.tree.edge_lanes(&st(a)?, &st(c)?, ln, &p).map_err(err)?.into_iter().map(|x| x as i64).collect())
    }

    fn lane_map(&self, py: Python<'_>) -> PyResult<PyObject> {
        let d = PyDict::new(py);
        for (k, v) in self.tree.lane_map().map_err(err)?.iter() {
            d.set_item(st_py(py, k)?, (v.0 as i64, v.1 as i64))?;
        }
        Ok(d.into_any().unbind())
    }

    #[pyo3(signature = (key, lmap=None, preds=None))]
    fn drop_lanes(&self, py: Python<'_>, key: &Bound<'_, PyAny>, lmap: Option<&Bound<'_, PyAny>>,
                  preds: Option<&Bound<'_, PyAny>>) -> PyResult<PyObject> {
        let lm = match lmap {
            Some(l) if !l.is_none() => {
                let mut m = super::ordmap::OrdMap::new();
                for (k, v) in l.downcast::<PyDict>()?.iter() {
                    let (a, b): (u8, u8) = v.extract()?;
                    m.insert(st(&k)?, (a, b));
                }
                Some(m)
            }
            _ => None,
        };
        let p = opt_preds(preds)?;
        match self.tree.drop_lanes(&Val::from_py(key)?, lm.as_ref(), p.as_ref()).map_err(err)? {
            None => Ok(py.None()),
            Some(v) => {
                let rows: PyResult<Vec<_>> = v.into_iter()
                    .map(|x| PyList::new(py, x.into_iter().map(|i| i as i64))).collect();
                Ok(PyList::new(py, rows?)?.into_any().unbind())
            }
        }
    }

    #[pyo3(signature = (preds=None))]
    fn lost_lanes(&self, py: Python<'_>, preds: Option<&Bound<'_, PyAny>>) -> PyResult<PyObject> {
        let p = opt_preds(preds)?;
        let d = PyDict::new(py);
        for (k, v) in self.tree.lost_lanes(p.as_ref()).map_err(err)?.iter() {
            d.set_item(st_py(py, k)?, *v as i64)?;
        }
        Ok(d.into_any().unbind())
    }

    fn end_loads(&self, rates: &Bound<'_, PyAny>) -> PyResult<Vec<f64>> {
        let mut r: FxHashMap<Val, Val> = FxHashMap::default();
        for (k, v) in rates.downcast::<PyDict>()?.iter() {
            r.insert(Val::from_py(&k)?, Val::from_py(&v)?);
        }
        Ok(self.tree.end_loads(&r).map_err(err)?.to_vec())
    }

    fn end_lanes(&self, token: &Bound<'_, PyAny>) -> PyResult<Vec<i64>> {
        Ok(self.tree.end_lanes(&Val::from_py(token)?).map_err(err)?.into_iter().map(|x| x as i64).collect())
    }

    fn meet_end(&self, s: &Bound<'_, PyAny>, need: &Bound<'_, PyAny>, preds: &Bound<'_, PyAny>) -> PyResult<bool> {
        let p = conv::preds(preds)?;
        self.tree.meet_end(&st(s)?, ln(need)?, &p).map_err(err)
    }

    fn met(&self) -> FxHashSet<i64> {
        self.tree.met()
    }

    #[pyo3(signature = (goals, strict=false))]
    fn goals_ok(&self, goals: &Bound<'_, PyAny>, strict: bool) -> PyResult<bool> {
        let gs = conv::goals(goals)?;
        self.tree.goals_ok(&gs, strict).map_err(err)
    }

    #[pyo3(signature = (skip=None))]
    fn stem(&self, py: Python<'_>, skip: Option<&Bound<'_, PyAny>>) -> PyResult<PyObject> {
        let mut sk: FxHashSet<i64> = FxHashSet::default();
        if let Some(s) = skip {
            for x in s.try_iter()? {
                sk.insert(x?.extract()?);
            }
        }
        st_set_py(py, &self.tree.stem(&sk).map_err(err)?)
    }

    fn trunk(&self, py: Python<'_>) -> PyResult<PyObject> {
        st_set_py(py, &self.tree.trunk())
    }

    fn counts(&self, py: Python<'_>) -> PyResult<PyObject> {
        let d = PyDict::new(py);
        for (k, v) in self.tree.counts() {
            d.set_item(k, v)?;
        }
        Ok(d.into_any().unbind())
    }

    fn cost(&self) -> PyResult<f64> {
        self.tree.cost().map_err(err)
    }

    fn ride_tiles(&self, py: Python<'_>) -> PyResult<PyObject> {
        tile_set_py(py, &self.tree.ride_tiles())
    }

    fn stub_targets(&self, py: Python<'_>) -> PyResult<PyObject> {
        st_set_py(py, &self.tree.stub_targets())
    }

    fn behind(&self, py: Python<'_>) -> PyResult<PyObject> {
        let d = PyDict::new(py);
        for (k, (h, l)) in self.tree.behind().iter() {
            d.set_item(tile_py(py, *k)?, (*h as i64, ln_py(py, *l)?))?;
        }
        Ok(d.into_any().unbind())
    }

    fn hosts(&self, py: Python<'_>) -> PyResult<PyObject> {
        let v: PyResult<Vec<PyObject>> = self.tree.hosts().iter().map(|(t, h, k, l)| {
            Ok((tile_py(py, *t)?, *h as i64, k.name(), ln_py(py, *l)?).into_pyobject(py)?.into_any().unbind())
        }).collect();
        Ok(PyList::new(py, v?)?.into_any().unbind())
    }

    /// ``key()``: everything that makes the tree, sorted as Python sorts it.
    fn key(&self, py: Python<'_>) -> PyResult<PyObject> {
        let t = &self.tree;
        let mut succ: Vec<(&St, &Mv)> = t.succ.iter().collect();
        succ.sort_by(|a, b| a.0.cmp(b.0));
        let succ: PyResult<Vec<PyObject>> = succ.iter()
            .map(|(s, m)| Ok((st_py(py, s)?, conv::mv_py(py, m)?).into_pyobject(py)?.into_any().unbind())).collect();
        let mut roots: Vec<(&St, &Root)> = t.roots.iter().collect();
        roots.sort_by(|a, b| a.0.cmp(b.0));
        let roots: PyResult<Vec<PyObject>> = roots.iter()
            .map(|(s, r)| Ok((st_py(py, s)?, conv::root_py(py, r)?).into_pyobject(py)?.into_any().unbind())).collect();
        let mut rides: Vec<St> = t.rides.iter().copied().collect();
        rides.sort();
        let rides: PyResult<Vec<_>> = rides.iter().map(|s| st_py(py, s)).collect();
        let mut lanes: Vec<(&St, &Ln)> = t.lanes.iter().collect();
        lanes.sort_by(|a, b| a.0.cmp(b.0));
        let lanes: PyResult<Vec<PyObject>> = lanes.iter()
            .map(|(s, l)| Ok((st_py(py, s)?, ln_py(py, **l)?).into_pyobject(py)?.into_any().unbind())).collect();
        let mut sinks: Vec<(&St, &i64)> = t.sink_at.iter().collect();
        sinks.sort_by(|a, b| a.0.cmp(b.0));
        let sinks: PyResult<Vec<PyObject>> = sinks.iter()
            .map(|(s, i)| Ok((st_py(py, s)?, **i).into_pyobject(py)?.into_any().unbind())).collect();
        let sorted_vals = |mut v: Vec<Val>| -> PyResult<PyObject> {
            let mut bad = false;
            v.sort_by(|a, b| a.py_cmp(b).unwrap_or_else(|| {
                bad = true;
                std::cmp::Ordering::Equal
            }));
            if bad {
                return Err(pyo3::exceptions::PyTypeError::new_err("'<' not supported between the rows"));
            }
            Ok(PyList::new(py, v.iter().map(|x| x.to_py(py)).collect::<PyResult<Vec<_>>>()?)?.into_any().unbind())
        };
        let taps = sorted_vals(t.taps.iter().map(conv::tap_val).collect())?;
        let mut drops: Vec<String> = t.drops.iter().map(|d| conv::drop_val(d).repr()).collect();
        drops.sort();
        let mut reserved: Vec<Tile> = t.reserved.iter().copied().collect();
        reserved.sort();
        let reserved: PyResult<Vec<_>> = reserved.iter().map(|q| tile_py(py, *q)).collect();
        let mut links: Vec<String> = t.links.iter().map(|d| conv::link_val(d).repr()).collect();
        links.sort();
        let mines = sorted_vals(t.mines.iter().map(conv::mine_val).collect())?;
        Ok(PyTuple::new(py, [
            PyList::new(py, succ?)?.into_any().unbind(),
            PyList::new(py, roots?)?.into_any().unbind(),
            PyList::new(py, rides?)?.into_any().unbind(),
            PyList::new(py, lanes?)?.into_any().unbind(),
            PyList::new(py, sinks?)?.into_any().unbind(),
            taps,
            PyList::new(py, drops)?.into_any().unbind(),
            PyList::new(py, reserved?)?.into_any().unbind(),
            PyList::new(py, links)?.into_any().unbind(),
            mines,
        ])?.into_any().unbind())
    }
}

// -- free functions: the module helpers, and the round trips ------------------------------------------
/// ``_entry(kind, hn, src, feed_headings)`` -> the via name or None.
#[pyfunction]
pub fn ls_entry(kind: &str, hn: u8, src: u8, feeds: Vec<u8>) -> PyResult<Option<String>> {
    let k = Kind::of(kind).ok_or_else(|| pyo3::exceptions::PyValueError::new_err("a carrier"))?;
    let v = phys::entry(k, hn, src, &feeds).map_err(err)?;
    Ok(v.map(|i| phys::table().unwrap().via_name(i).to_string()))
}

/// ``_merge(moves, via, src, dst, ug, lanes, content, me)``
#[pyfunction]
pub fn ls_merge(via: usize, src: u8, dst: u8, ug: u8, lanes: (i32, i32), content: (i32, i32), me: i32) -> PyResult<Option<(i32, i32)>> {
    phys::merge(via, src, dst, ug, lanes, content, me).map_err(err)
}

/// ``_fed_ids(kind, d * 4, ((h * 4, (L, R)), ...))`` with headings 0-3 -> ((L ids, R ids), lost).
#[pyfunction]
pub fn ls_fed(kind: &str, d: u8, feeds: Vec<(u8, (i32, i32))>) -> PyResult<((Vec<i32>, Vec<i32>), Vec<i32>)> {
    let k = Kind::of(kind).ok_or_else(|| pyo3::exceptions::PyValueError::new_err("a carrier"))?;
    let fs: Vec<(u8, [phys::Ids; 2])> = feeds.into_iter().map(|(h, l)| (h, phys::lane_sets(l))).collect();
    let (out, lost) = phys::fed(k, d, &fs).map_err(err)?;
    let [a, b] = out;
    Ok(((a.0, b.0), lost.0))
}

/// The round trips: an object of lanesearch into the model and back.
#[pyfunction]
pub fn ls_roundtrip(py: Python<'_>, kind: &str, o: &Bound<'_, PyAny>) -> PyResult<PyObject> {
    match kind {
        "tree" => conv::tree_py(py, &conv::tree(py, o)?),
        "goal" => conv::goal_py(py, &conv::goal(o)?),
        "put" => conv::put_py(py, &conv::put(o)?),
        "host" => conv::host_py(py, &conv::host(o)?),
        "hosts" => conv::hosts_py(py, &conv::hosts(o)?),
        "host_map" => conv::host_map_py(py, &conv::host_map(o)?),
        "standing" => conv::standing_py(py, &conv::standing(o)?),
        "job" => conv::job_py(py, &conv::job(o)?),
        "plan" => conv::plan_py(py, &conv::plan(o)?),
        _ => Err(pyo3::exceptions::PyValueError::new_err(format!("ls_roundtrip: {kind:?}"))),
    }
}
