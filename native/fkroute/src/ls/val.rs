//! ``Val``: a plain Python value held natively (None, bool, int, float, str, tuple, list, dict,
//! set, frozenset), with anything else kept as an opaque handle. For the fields the search only
//! carries along (keys of machines, a hand's arm, the report's dicts) and for tokens. Equality and
//! hashing follow Python's for the values the search meets (an int and a float that are equal
//! compare equal; a set equals a set with the same members in any order); ``cmp`` is Python's
//! ``<`` for ``sorted`` (numbers, strings, tuples, lists); ``repr`` is Python's ``repr``.
use pyo3::prelude::*;
use pyo3::types::{PyBool, PyDict, PyFloat, PyFrozenSet, PyInt, PyList, PySet, PyString, PyTuple};
use std::cmp::Ordering;
use std::hash::{Hash, Hasher};
use std::sync::Arc;

#[derive(Clone, Debug)]
pub enum Val {
    None,
    Bool(bool),
    Int(i64),
    Float(f64),
    Str(Arc<str>),
    Tuple(Arc<[Val]>),
    List(Arc<[Val]>),
    Dict(Arc<[(Val, Val)]>),
    Set(Arc<[Val]>),
    FrozenSet(Arc<[Val]>),
    /// anything else: the Python object itself
    Obj(Arc<Py<PyAny>>),
}

impl Val {
    pub fn str(s: &str) -> Val {
        Val::Str(Arc::from(s))
    }

    pub fn tuple(v: Vec<Val>) -> Val {
        Val::Tuple(Arc::from(v))
    }

    pub fn tile(t: (i64, i64)) -> Val {
        Val::tuple(vec![Val::Int(t.0), Val::Int(t.1)])
    }

    pub fn is_none(&self) -> bool {
        matches!(self, Val::None)
    }

    pub fn is_tuple(&self) -> bool {
        matches!(self, Val::Tuple(_))
    }

    pub fn as_str(&self) -> Option<&str> {
        match self {
            Val::Str(s) => Some(s),
            _ => None,
        }
    }

    pub fn as_int(&self) -> Option<i64> {
        match self {
            Val::Int(i) => Some(*i),
            Val::Bool(b) => Some(*b as i64),
            _ => None,
        }
    }

    /// A number as a float (int, bool or float).
    pub fn as_f64(&self) -> Option<f64> {
        match self {
            Val::Int(i) => Some(*i as f64),
            Val::Bool(b) => Some(*b as i64 as f64),
            Val::Float(f) => Some(*f),
            _ => None,
        }
    }

    pub fn items(&self) -> Option<&[Val]> {
        match self {
            Val::Tuple(v) | Val::List(v) | Val::Set(v) | Val::FrozenSet(v) => Some(v),
            _ => None,
        }
    }

    /// Item ``i`` of a tuple or a list.
    pub fn at(&self, i: usize) -> Option<&Val> {
        match self {
            Val::Tuple(v) | Val::List(v) => v.get(i),
            _ => None,
        }
    }

    /// A tile: a tuple or list of two ints.
    pub fn as_tile(&self) -> Option<(i64, i64)> {
        match self {
            Val::Tuple(v) | Val::List(v) if v.len() == 2 => Some((v[0].as_int()?, v[1].as_int()?)),
            _ => None,
        }
    }

    /// Python truth.
    pub fn truthy(&self) -> bool {
        match self {
            Val::None => false,
            Val::Bool(b) => *b,
            Val::Int(i) => *i != 0,
            Val::Float(f) => *f != 0.0,
            Val::Str(s) => !s.is_empty(),
            Val::Tuple(v) | Val::List(v) | Val::Set(v) | Val::FrozenSet(v) => !v.is_empty(),
            Val::Dict(v) => !v.is_empty(),
            Val::Obj(_) => true,
        }
    }

    pub fn from_py(o: &Bound<'_, PyAny>) -> PyResult<Val> {
        if o.is_none() {
            return Ok(Val::None);
        }
        if let Ok(b) = o.downcast_exact::<PyBool>() {
            return Ok(Val::Bool(b.is_true()));
        }
        if o.is_exact_instance_of::<PyInt>() {
            if let Ok(i) = o.extract::<i64>() {
                return Ok(Val::Int(i));
            }
            return Ok(Val::Obj(Arc::new(o.clone().unbind())));
        }
        if let Ok(f) = o.downcast_exact::<PyFloat>() {
            return Ok(Val::Float(f.value()));
        }
        if let Ok(s) = o.downcast_exact::<PyString>() {
            return Ok(Val::Str(Arc::from(&*s.to_cow()?)));
        }
        if let Ok(t) = o.downcast_exact::<PyTuple>() {
            let v: PyResult<Vec<Val>> = t.iter().map(|x| Val::from_py(&x)).collect();
            return Ok(Val::Tuple(Arc::from(v?)));
        }
        if let Ok(t) = o.downcast_exact::<PyList>() {
            let v: PyResult<Vec<Val>> = t.iter().map(|x| Val::from_py(&x)).collect();
            return Ok(Val::List(Arc::from(v?)));
        }
        if let Ok(d) = o.downcast_exact::<PyDict>() {
            let mut v = Vec::with_capacity(d.len());
            for (k, x) in d.iter() {
                v.push((Val::from_py(&k)?, Val::from_py(&x)?));
            }
            return Ok(Val::Dict(Arc::from(v)));
        }
        if let Ok(s) = o.downcast_exact::<PySet>() {
            let v: PyResult<Vec<Val>> = s.iter().map(|x| Val::from_py(&x)).collect();
            return Ok(Val::Set(Arc::from(v?)));
        }
        if let Ok(s) = o.downcast_exact::<PyFrozenSet>() {
            let v: PyResult<Vec<Val>> = s.iter().map(|x| Val::from_py(&x)).collect();
            return Ok(Val::FrozenSet(Arc::from(v?)));
        }
        Ok(Val::Obj(Arc::new(o.clone().unbind())))
    }

    pub fn to_py(&self, py: Python<'_>) -> PyResult<PyObject> {
        Ok(match self {
            Val::None => py.None(),
            Val::Bool(b) => PyBool::new(py, *b).to_owned().into_any().unbind(),
            Val::Int(i) => i.into_pyobject(py)?.into_any().unbind(),
            Val::Float(f) => PyFloat::new(py, *f).into_any().unbind(),
            Val::Str(s) => PyString::new(py, s).into_any().unbind(),
            Val::Tuple(v) => {
                let items: PyResult<Vec<PyObject>> = v.iter().map(|x| x.to_py(py)).collect();
                PyTuple::new(py, items?)?.into_any().unbind()
            }
            Val::List(v) => {
                let items: PyResult<Vec<PyObject>> = v.iter().map(|x| x.to_py(py)).collect();
                PyList::new(py, items?)?.into_any().unbind()
            }
            Val::Dict(v) => {
                let d = PyDict::new(py);
                for (k, x) in v.iter() {
                    d.set_item(k.to_py(py)?, x.to_py(py)?)?;
                }
                d.into_any().unbind()
            }
            Val::Set(v) => {
                let items: PyResult<Vec<PyObject>> = v.iter().map(|x| x.to_py(py)).collect();
                PySet::new(py, items?)?.into_any().unbind()
            }
            Val::FrozenSet(v) => {
                let items: PyResult<Vec<PyObject>> = v.iter().map(|x| x.to_py(py)).collect();
                PyFrozenSet::new(py, items?)?.into_any().unbind()
            }
            Val::Obj(o) => o.clone_ref(py).into_any(),
        })
    }

    fn num(&self) -> Option<f64> {
        match self {
            Val::Bool(b) => Some(*b as i64 as f64),
            Val::Int(i) => Some(*i as f64),
            Val::Float(f) => Some(*f),
            _ => None,
        }
    }

    /// Python's ``<`` order, for ``sorted``: numbers by value, strings by code point, tuples and
    /// lists item by item. None where Python raises (unorderable types).
    pub fn py_cmp(&self, o: &Val) -> Option<Ordering> {
        match (self, o) {
            (Val::Int(a), Val::Int(b)) => Some(a.cmp(b)),
            (Val::Str(a), Val::Str(b)) => Some(a.as_bytes().cmp(b.as_bytes())),
            (Val::Tuple(a), Val::Tuple(b)) | (Val::List(a), Val::List(b)) => {
                for (x, y) in a.iter().zip(b.iter()) {
                    if x != y {
                        return x.py_cmp(y);
                    }
                }
                Some(a.len().cmp(&b.len()))
            }
            _ => match (self.num(), o.num()) {
                (Some(a), Some(b)) => a.partial_cmp(&b),
                _ => {
                    if self == o {
                        Some(Ordering::Equal)
                    } else {
                        None
                    }
                }
            },
        }
    }

    /// Python's ``repr``.
    pub fn repr(&self) -> String {
        let mut s = String::new();
        self.repr_into(&mut s);
        s
    }

    fn repr_into(&self, out: &mut String) {
        match self {
            Val::None => out.push_str("None"),
            Val::Bool(b) => out.push_str(if *b { "True" } else { "False" }),
            Val::Int(i) => out.push_str(&i.to_string()),
            Val::Float(f) => out.push_str(&float_repr(*f)),
            Val::Str(s) => out.push_str(&str_repr(s)),
            Val::Tuple(v) => {
                out.push('(');
                for (i, x) in v.iter().enumerate() {
                    if i > 0 {
                        out.push_str(", ");
                    }
                    x.repr_into(out);
                }
                if v.len() == 1 {
                    out.push(',');
                }
                out.push(')');
            }
            Val::List(v) => {
                out.push('[');
                for (i, x) in v.iter().enumerate() {
                    if i > 0 {
                        out.push_str(", ");
                    }
                    x.repr_into(out);
                }
                out.push(']');
            }
            Val::Dict(v) => {
                out.push('{');
                for (i, (k, x)) in v.iter().enumerate() {
                    if i > 0 {
                        out.push_str(", ");
                    }
                    k.repr_into(out);
                    out.push_str(": ");
                    x.repr_into(out);
                }
                out.push('}');
            }
            Val::Set(_) | Val::FrozenSet(_) | Val::Obj(_) => {
                // (set order and objects' reprs are Python's own: asked of Python)
                let r = Python::with_gil(|py| -> PyResult<String> {
                    Ok(self.to_py(py)?.bind(py).repr()?.to_string())
                });
                out.push_str(&r.unwrap_or_else(|_| "<?>".into()));
            }
        }
    }
}

/// Python's ``repr`` of a float: the shortest string that reads back, in Python's layout.
pub fn float_repr(f: f64) -> String {
    if f.is_nan() {
        return "nan".into();
    }
    if f.is_infinite() {
        return if f > 0.0 { "inf".into() } else { "-inf".into() };
    }
    if f == 0.0 {
        return if f.is_sign_negative() { "-0.0".into() } else { "0.0".into() };
    }
    // Rust's {:e} gives the shortest digits: d.ddde±x
    let e = format!("{:e}", f);
    let (mant, exp) = e.split_once('e').unwrap();
    let exp: i32 = exp.parse().unwrap();
    let neg = mant.starts_with('-');
    let digits: String = mant.chars().filter(|c| c.is_ascii_digit()).collect();
    let mut s = String::new();
    if neg {
        s.push('-');
    }
    if (-4..16).contains(&exp) {
        if exp < 0 {
            s.push_str("0.");
            for _ in 0..(-exp - 1) {
                s.push('0');
            }
            s.push_str(&digits);
        } else {
            let k = exp as usize + 1;
            if digits.len() <= k {
                s.push_str(&digits);
                for _ in digits.len()..k {
                    s.push('0');
                }
                s.push_str(".0");
            } else {
                s.push_str(&digits[..k]);
                s.push('.');
                s.push_str(&digits[k..]);
            }
        }
    } else {
        s.push_str(&digits[..1]);
        if digits.len() > 1 {
            s.push('.');
            s.push_str(&digits[1..]);
        }
        s.push('e');
        s.push(if exp < 0 { '-' } else { '+' });
        s.push_str(&format!("{:02}", exp.abs()));
    }
    s
}

/// Python's ``repr`` of a str (printable ASCII and common escapes).
pub fn str_repr(s: &str) -> String {
    let q = if s.contains('\'') && !s.contains('"') { '"' } else { '\'' };
    let mut out = String::new();
    out.push(q);
    for c in s.chars() {
        match c {
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if c == q => {
                out.push('\\');
                out.push(c);
            }
            c if (c as u32) < 0x20 || c as u32 == 0x7f => out.push_str(&format!("\\x{:02x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push(q);
    out
}

/// CPython 3.12's built-in ``sum(items)`` (start 0) over ints and floats, step for step: ints
/// are summed exactly until the first float; from there floats are added by Neumaier's
/// compensated sum, a later int plainly, and the compensation is added at the end where it is
/// finite and not zero (``bltinmodule.c``, ``builtin_sum_impl``).
#[derive(Clone, Copy, Debug)]
pub enum PySum {
    Int(i128),
    Float { f: f64, c: f64 },
}

impl Default for PySum {
    fn default() -> Self {
        PySum::Int(0)
    }
}

impl PySum {
    pub fn add_float(&mut self, x: f64) {
        *self = match *self {
            PySum::Int(i) => PySum::Float { f: i as f64 + x, c: 0.0 },
            PySum::Float { f, c } => {
                let t = f + x;
                let c = if f.abs() >= x.abs() { c + ((f - t) + x) } else { c + ((x - t) + f) };
                PySum::Float { f: t, c }
            }
        };
    }

    pub fn add_int(&mut self, v: i64) {
        *self = match *self {
            PySum::Int(i) => PySum::Int(i + v as i128),
            PySum::Float { f, c } => PySum::Float { f: f + v as f64, c },
        };
    }

    /// Add a number as Python would (an int or a bool as an int, a float as a float).
    pub fn add(&mut self, v: &Val) -> Result<(), String> {
        match v {
            Val::Int(i) => self.add_int(*i),
            Val::Bool(b) => self.add_int(*b as i64),
            Val::Float(f) => self.add_float(*f),
            _ => return Err(format!("TypeError: unsupported operand type(s) for +: {}", v.repr())),
        }
        Ok(())
    }

    pub fn value(&self) -> f64 {
        match *self {
            PySum::Int(i) => i as f64,
            PySum::Float { f, c } => {
                if c != 0.0 && c.is_finite() { f + c } else { f }
            }
        }
    }
}

/// Python's ``round(x, nd)`` of a float: the correctly rounded decimal (half to even on the
/// exact binary value), read back.
pub fn py_round(x: f64, nd: usize) -> f64 {
    if !x.is_finite() {
        return x;
    }
    let s = format!("{:.*}", nd, x);
    let r: f64 = s.parse().unwrap_or(x);
    if r == 0.0 && x.is_sign_negative() { -0.0 } else { r }
}

impl PartialEq for Val {
    fn eq(&self, o: &Val) -> bool {
        match (self, o) {
            (Val::None, Val::None) => true,
            (Val::Str(a), Val::Str(b)) => a == b,
            (Val::Tuple(a), Val::Tuple(b)) | (Val::List(a), Val::List(b)) => a[..] == b[..],
            (Val::Dict(a), Val::Dict(b)) => {
                a.len() == b.len() && a.iter().all(|(k, v)| b.iter().any(|(k2, v2)| k == k2 && v == v2))
            }
            (Val::Set(a) | Val::FrozenSet(a), Val::Set(b) | Val::FrozenSet(b)) => {
                a.len() == b.len() && a.iter().all(|x| b.contains(x))
            }
            (Val::Obj(a), Val::Obj(b)) => a.as_ptr() == b.as_ptr(),
            _ => match (self.num(), o.num()) {
                (Some(a), Some(b)) => a == b,
                _ => false,
            },
        }
    }
}

impl Eq for Val {}

impl Hash for Val {
    fn hash<H: Hasher>(&self, h: &mut H) {
        match self {
            Val::None => 0u8.hash(h),
            Val::Bool(_) | Val::Int(_) | Val::Float(_) => {
                let f = self.num().unwrap();
                if f.fract() == 0.0 && f.abs() < 9.0e18 {
                    1u8.hash(h);
                    (f as i64).hash(h);
                } else {
                    2u8.hash(h);
                    f.to_bits().hash(h);
                }
            }
            Val::Str(s) => {
                3u8.hash(h);
                s.hash(h);
            }
            Val::Tuple(v) => {
                4u8.hash(h);
                v.hash(h);
            }
            Val::List(v) => {
                5u8.hash(h);
                v.hash(h);
            }
            Val::Dict(v) => {
                6u8.hash(h);
                v.len().hash(h);
            }
            Val::Set(v) | Val::FrozenSet(v) => {
                7u8.hash(h);
                v.len().hash(h);
            }
            Val::Obj(o) => {
                8u8.hash(h);
                (o.as_ptr() as usize).hash(h);
            }
        }
    }
}
