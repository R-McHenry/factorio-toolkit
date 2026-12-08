//! fkroute: native kernels for fkcore's router.
//!
//! `grid`: the ground (NativeGrid) and `walk`; `lane`: `lane_astar`, one leg of the lane search
//! (fkcore.lanesearch._leg_py step for step); `physics`: the lane physics as data; `place` and
//! `territory`: the layout's kernels. The heap orders entries as Python's tuple `(f, -g, state)`
//! does, and costs are summed in the same order, so every kernel pops the same states and
//! returns the same path as the Python search it mirrors.
//!
//! 0.5.8 (router 5.0, the finish's W16): `astar`, `grow`, `hubs` and `hub_search` (the
//! tile-state tree and hub, fkcore.steiner and route._hub_search) are gone with their Python
//! originals.
use pyo3::prelude::*;

mod grid;
mod lane;
mod ls;
mod physics;
mod place;
mod territory;

pub(crate) type T = (i64, i64);

pub(crate) const DX: [i64; 4] = [0, 1, 0, -1];
pub(crate) const DY: [i64; 4] = [-1, 0, 1, 0];

#[pymodule]
fn fkroute(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<grid::NativeGrid>()?;
    m.add_function(wrap_pyfunction!(grid::walk, m)?)?;
    m.add_function(wrap_pyfunction!(lane::lane_astar, m)?)?;
    m.add_function(wrap_pyfunction!(lane::lane_stats, m)?)?;
    m.add_function(wrap_pyfunction!(physics::physics, m)?)?;
    m.add_function(wrap_pyfunction!(physics::physics_ready, m)?)?;
    m.add_function(wrap_pyfunction!(physics::physics_lookup, m)?)?;
    m.add_function(wrap_pyfunction!(physics::physics_entry, m)?)?;
    ls::register(m)?;
    m.add_function(wrap_pyfunction!(place::field, m)?)?;
    m.add_function(wrap_pyfunction!(place::place, m)?)?;
    m.add_function(wrap_pyfunction!(territory::voronoi, m)?)?;
    m.add_function(wrap_pyfunction!(place::place_seeds, m)?)?;
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}
