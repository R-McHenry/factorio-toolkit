//! The lane search (fkcore.lanesearch) in Rust, milestone M1: the data model, the converters,
//! and LaneTree's core methods, each as its Python original (FK_NATIVE=check compares them).
//!
//! - `ordmap`: an insertion-ordered map with Python dict semantics;
//! - `val`: a plain Python value held natively (what the search only carries along);
//! - `model`: states, moves, roots, the tree, goals, hosts, standing routes, the job;
//! - `phys`: the lane physics as the search reads it (lookups of `physics`' tables);
//! - `tree`: LaneTree's methods;
//! - `conv`: Python <-> model; `py`: `fkroute.NativeTree` and the free functions.
pub mod conv;
pub mod model;
pub mod ordmap;
pub mod phys;
pub mod py;
pub mod tree;
pub mod val;

use pyo3::prelude::*;

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<py::NativeTree>()?;
    m.add_function(wrap_pyfunction!(py::ls_entry, m)?)?;
    m.add_function(wrap_pyfunction!(py::ls_merge, m)?)?;
    m.add_function(wrap_pyfunction!(py::ls_fed, m)?)?;
    m.add_function(wrap_pyfunction!(py::ls_roundtrip, m)?)?;
    Ok(())
}
