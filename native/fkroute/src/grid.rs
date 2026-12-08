//! The ground: a steiner.Grid as the kernel sees it, route._walk and route._hubs.
use pyo3::prelude::*;
use rustc_hash::{FxHashMap, FxHashSet};
use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::sync::OnceLock;

use crate::{DX, DY, T};

/// A steiner.Grid: blocked tiles (occ, plus fronts for a plain Grid), the hidden spans of the
/// foreign undergrounds per axis, and for a bounded grid the box outside which all is blocked.
/// Built once per Grid and cached on it.
#[pyclass(frozen, module = "fkroute")]
pub struct NativeGrid {
    pub(crate) occ: FxHashSet<T>,
    pub(crate) spans: [FxHashSet<T>; 2],
    pub(crate) bbox: Option<(i64, i64, i64, i64)>,
    dense: OnceLock<Vec<bool>>, // a bounded grid's blocked tiles as a bitmap over its box
    soft_dense: OnceLock<Vec<f64>>, // 0.5.13: a bounded grid's ``soft`` over its box (0.0 elsewhere in it)
    pub(crate) soft: FxHashMap<T, f64>,    // negotiated: the extra cost of a step onto a tile another net holds
    // 0.5.7 (the finish, W12): per axis, what a tunnel of that axis pays for each tile it covers
    // that another net's tunnel of the same axis covers this round (unitroute.Soft.spans)
    pub(crate) soft_spans: [FxHashMap<T, f64>; 2],
    // 4.0.17 route --cost: an underground may jump over open ground too, not only over a blocked
    // tile (steiner.COSTS["ug_open"], on when the prices make a pair cheaper than its belts)
    pub(crate) ug_open: bool,
}

#[pymethods]
impl NativeGrid {
    #[new]
    #[pyo3(signature = (blocked, span0, span1, bbox=None, soft=None, ug_open=false,
                        soft_span0=None, soft_span1=None))]
    #[allow(clippy::too_many_arguments)]
    fn new(blocked: Vec<T>, span0: Vec<T>, span1: Vec<T>, bbox: Option<(i64, i64, i64, i64)>,
           soft: Option<Vec<(T, f64)>>, ug_open: bool,
           soft_span0: Option<Vec<(T, f64)>>, soft_span1: Option<Vec<(T, f64)>>) -> Self {
        NativeGrid {
            occ: blocked.into_iter().collect(),
            spans: [span0.into_iter().collect(), span1.into_iter().collect()],
            bbox,
            dense: OnceLock::new(),
            soft_dense: OnceLock::new(),
            soft: soft.unwrap_or_default().into_iter().collect(),
            soft_spans: [soft_span0.unwrap_or_default().into_iter().collect(),
                         soft_span1.unwrap_or_default().into_iter().collect()],
            ug_open,
        }
    }
}

impl NativeGrid {
    #[inline]
    pub(crate) fn blocked(&self, t: T) -> bool {
        if let Some((x0, y0, x1, y1)) = self.bbox {
            if !(x0 <= t.0 && t.0 < x1 && y0 <= t.1 && t.1 < y1) {
                return true;
            }
            // 0.5.13: the box's bitmap (the same tiles as ``occ`` inside the box)
            return self.dense()[((t.1 - y0) * (x1 - x0) + (t.0 - x0)) as usize];
        }
        self.occ.contains(&t)
    }

    /// 0.5.13: the extra cost of a step onto ``t`` (``soft``), read from the box's array
    #[inline]
    pub(crate) fn soft_at(&self, t: T) -> f64 {
        if let Some((x0, y0, x1, y1)) = self.bbox {
            if x0 <= t.0 && t.0 < x1 && y0 <= t.1 && t.1 < y1 {
                let w = x1 - x0;
                let d = self.soft_dense.get_or_init(|| {
                    let h = (y1 - y0).max(0);
                    let mut out = vec![0.0f64; (w.max(0) * h) as usize];
                    for (&(x, y), &v) in &self.soft {
                        if x0 <= x && x < x1 && y0 <= y && y < y1 {
                            out[((y - y0) * w + (x - x0)) as usize] = v;
                        }
                    }
                    out
                });
                return d[((t.1 - y0) * w + (t.0 - x0)) as usize];
            }
        }
        self.soft.get(&t).copied().unwrap_or(0.0)
    }

    pub(crate) fn dense(&self) -> &Vec<bool> {
        self.dense.get_or_init(|| {
            let (x0, y0, x1, y1) = self.bbox.unwrap();
            let (w, h) = ((x1 - x0).max(0), (y1 - y0).max(0));
            let mut out = vec![false; (w * h) as usize];
            for &(x, y) in &self.occ {
                if x0 <= x && x < x1 && y0 <= y && y < y1 {
                    out[((y - y0) * w + (x - x0)) as usize] = true;
                }
            }
            out
        })
    }
}

// -- the walk: route._walk ----------------------------------------------------------------------
/// Belt distances from a set of seeds over a bounded grid: dense over the box, plus the seeds
/// outside it; ``order`` is the order tiles were first reached (the Python dict's order).
struct Walk {
    x0: i64,
    y0: i64,
    x1: i64,
    y1: i64,
    dist: Vec<i64>,
    side: FxHashMap<T, i64>,
    order: Vec<T>,
}

impl Walk {
    #[inline]
    fn idx(&self, t: T) -> Option<usize> {
        if self.x0 <= t.0 && t.0 < self.x1 && self.y0 <= t.1 && t.1 < self.y1 {
            Some(((t.1 - self.y0) * (self.x1 - self.x0) + (t.0 - self.x0)) as usize)
        } else {
            None
        }
    }
    #[inline]
    fn get(&self, t: T) -> Option<i64> {
        match self.idx(t) {
            Some(i) => {
                let v = self.dist[i];
                if v >= 0 { Some(v) } else { None }
            }
            None => self.side.get(&t).copied(),
        }
    }
    #[inline]
    fn set(&mut self, t: T, v: i64) {
        match self.idx(t) {
            Some(i) => self.dist[i] = v,
            None => {
                self.side.insert(t, v);
            }
        }
    }
}

/// route._walk step for step: Dijkstra over (d, (x, y)) as Python's heap orders it; a step goes to
/// the first free tile within ``reach`` along a heading (a tunnel under what blocks), never out of
/// the box.
fn run_walk(grid: &NativeGrid, seeds: &[T], reach: i64) -> Walk {
    let (x0, y0, x1, y1) = grid.bbox.unwrap();
    let dense = grid.dense();
    let n = ((x1 - x0).max(0) * (y1 - y0).max(0)) as usize;
    let mut w = Walk { x0, y0, x1, y1, dist: vec![-1; n], side: FxHashMap::default(), order: Vec::new() };
    for &s in seeds {
        if w.get(s).is_none() {
            w.set(s, 0);
            w.order.push(s);
        }
    }
    let mut start = w.order.clone();
    start.sort();
    let mut heap: BinaryHeap<Reverse<(i64, i64, i64)>> = start.iter().map(|&(x, y)| Reverse((0, x, y))).collect();
    while let Some(Reverse((d, x, y))) = heap.pop() {
        if d > w.get((x, y)).unwrap_or(i64::MAX) {
            continue;
        }
        for h in 0..4usize {
            for j in 1..=reach {
                let u = (x + DX[h] * j, y + DY[h] * j);
                let i = w.idx(u);
                let free = match i {
                    Some(i) => !dense[i],
                    None => false,
                };
                if free {
                    let nd = d + j;
                    let cur = w.get(u);
                    if cur.map_or(true, |c| nd < c) {
                        if cur.is_none() {
                            w.order.push(u);
                        }
                        w.set(u, nd);
                        heap.push(Reverse((nd, u.0, u.1)));
                    }
                    break;
                }
                if i.is_none() {
                    break;
                }
            }
        }
    }
    w
}

fn need_box(grid: &NativeGrid) -> PyResult<()> {
    if grid.bbox.is_none() {
        return Err(pyo3::exceptions::PyValueError::new_err("walk needs a bounded grid"));
    }
    Ok(())
}

/// route._walk: [(tile, distance)] in the order the Python dict has them.
#[pyfunction]
#[pyo3(signature = (grid, seeds, reach=5))]
pub(crate) fn walk(grid: &Bound<'_, NativeGrid>, seeds: Vec<T>, reach: i64) -> PyResult<Vec<(T, i64)>> {
    let grid = grid.get();
    need_box(grid)?;
    let w = run_walk(grid, &seeds, reach);
    Ok(w.order.iter().map(|&t| (t, w.get(t).unwrap())).collect())
}
