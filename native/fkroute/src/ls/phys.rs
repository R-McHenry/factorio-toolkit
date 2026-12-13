//! The lane physics as the search reads it (lanesearch's module helpers on ``lanephys``): every
//! answer is a lookup of the table ``physics`` took (moves, drop and mine lanes) and of the
//! entry table (``physics_entry``); what is composed here is ``fed``'s walk over the feeds.
use super::model::{Kind, Lane, Ln, EMPTY};
use super::val::Val;
use crate::physics::{self, Physics};

/// The table, or an error the caller turns into a Python one.
pub fn table() -> Result<&'static Physics, String> {
    physics::table().ok_or_else(|| "fkroute.physics has not taken the table".to_string())
}

pub fn via_index(name: &str) -> usize {
    table().ok().and_then(|p| p.via(name)).unwrap_or(usize::MAX)
}

/// ``lanephys.entry(kind, hn * 4, src * 4, [(h * 4,) for h in feed_headings])`` -> via index.
pub fn entry(kind: Kind, hn: u8, src: u8, feeds: &[u8]) -> Result<Option<usize>, String> {
    let mut counts = [0u8; 4];
    for &h in feeds {
        let c = &mut counts[(h & 3) as usize];
        *c = (*c + 1).min(2);
    }
    physics::entry_code(kind as usize, hn, src, counts)
        .ok_or_else(|| "fkroute.physics_entry has not taken the entry table".to_string())
}

/// A lane's contents as a set (ids, tokens, a mark).
pub trait LSet: Clone + Default + PartialEq {
    fn union_with(&mut self, o: &Self);
}

/// A small set of ids.
#[derive(Clone, Default, Debug)]
pub struct Ids(pub Vec<i32>);

impl Ids {
    pub fn one(v: i32) -> Ids {
        Ids(vec![v])
    }

    pub fn add(&mut self, v: i32) {
        if !self.0.contains(&v) {
            self.0.push(v);
        }
    }

    pub fn contains(&self, v: i32) -> bool {
        self.0.contains(&v)
    }
}

impl PartialEq for Ids {
    fn eq(&self, o: &Ids) -> bool {
        self.0.len() == o.0.len() && self.0.iter().all(|x| o.0.contains(x))
    }
}

impl LSet for Ids {
    fn union_with(&mut self, o: &Ids) {
        for &v in &o.0 {
            self.add(v);
        }
    }
}

/// A small set of driver tokens (``tokens``), in the order they came.
#[derive(Clone, Default, Debug)]
pub struct Toks(pub Vec<Val>);

impl Toks {
    pub fn add(&mut self, v: &Val) {
        if !self.0.contains(v) {
            self.0.push(v.clone());
        }
    }

    pub fn contains(&self, v: &Val) -> bool {
        self.0.contains(v)
    }
}

impl PartialEq for Toks {
    fn eq(&self, o: &Toks) -> bool {
        self.0.len() == o.0.len() && self.0.iter().all(|x| o.0.contains(x))
    }
}

impl LSet for Toks {
    fn union_with(&mut self, o: &Toks) {
        for v in &o.0 {
            self.add(v);
        }
    }
}

impl LSet for bool {
    fn union_with(&mut self, o: &bool) {
        *self = *self || *o;
    }
}

/// ``lanephys.fed(kind, d * 4, feeds)`` for feeds [(heading 0-3, [L set, R set])]: what each
/// lane holds (an absent lane: empty) and what the feeds lose.
pub fn fed<S: LSet>(kind: Kind, d: u8, feeds: &[(u8, [S; 2])]) -> Result<([S; 2], S), String> {
    let p = table()?;
    let heads: Vec<u8> = feeds.iter().map(|f| f.0).collect();
    let mut out: [S; 2] = [S::default(), S::default()];
    let mut lost = S::default();
    let ug_out = kind != Kind::UgIn;
    for (src, held) in feeds {
        match entry(kind, d, *src, &heads)? {
            None => {
                lost.union_with(&held[0]);
                lost.union_with(&held[1]);
            }
            Some(via) => {
                let mv = p.moves(via, *src, d, ug_out).ok_or("no such move")?;
                for &(a, b, _r) in &mv.edges {
                    let h = held[a as usize].clone();
                    out[b as usize].union_with(&h);
                }
                if let Some(bl) = mv.blocked {
                    lost.union_with(&held[bl as usize]);
                }
            }
        }
    }
    Ok((out, lost))
}

/// ``lanephys.carry("tunnel", held)``.
pub fn tunnel<S: LSet>(held: &[S; 2]) -> Result<[S; 2], String> {
    let p = table()?;
    let mv = p.moves(via_index("tunnel"), 0, 0, false).ok_or("no tunnel move")?;
    let mut out: [S; 2] = [S::default(), S::default()];
    for &(a, b, _r) in &mv.edges {
        let h = held[a as usize].clone();
        out[b as usize].union_with(&h);
    }
    Ok(out)
}

/// ``_lane_sets(lanes)``
pub fn lane_sets(ln: Ln) -> [Ids; 2] {
    let one = |v: i32| if v == EMPTY { Ids::default() } else { Ids::one(v) };
    [one(ln.0), one(ln.1)]
}

/// ``_ids(sets)``: (L, R), or None where a lane holds two.
pub fn ids(sets: &[Ids; 2]) -> Option<Ln> {
    let mut out = [EMPTY; 2];
    for i in 0..2 {
        match sets[i].0.len() {
            0 => {}
            1 => out[i] = sets[i].0[0],
            _ => return None,
        }
    }
    Some((out[0], out[1]))
}

/// ``_merge(moves, via, src, dst, ug, lanes, content, me)``
pub fn merge(via: usize, src: u8, dst: u8, ug: u8, lanes: Ln, content: Ln, me: i32) -> Result<Option<Ln>, String> {
    let p = table()?;
    let mv = p.moves(via, src, dst, ug == 1).ok_or("no such move")?;
    let la = [lanes.0, lanes.1];
    if let Some(b) = mv.blocked {
        if la[b as usize] != EMPTY {
            return Ok(None);
        }
    }
    let mut out = [content.0, content.1];
    let mut mine = false;
    for &(a, b, _r) in &mv.edges {
        let v = la[a as usize];
        if v == EMPTY {
            continue;
        }
        if out[b as usize] != EMPTY && out[b as usize] != v {
            return Ok(None);
        }
        out[b as usize] = v;
        if v == me {
            mine = true;
        }
    }
    Ok(if mine { Some((out[0], out[1])) } else { None })
}

/// The edges (src lane, dst lane) of ``moves[(via, src, dst, ug)]`` and its blocked lane.
pub fn move_edges(via: u8, src: u8, dst: u8, ug: u8) -> Result<(Vec<(Lane, Lane)>, Option<Lane>), String> {
    let p = table()?;
    let mv = p.moves(via as usize, src, dst, ug == 1).ok_or("no such move")?;
    Ok((mv.edges.iter().map(|&(a, b, _)| (a, b)).collect(), mv.blocked))
}

pub fn drop_lane(drop: u8, belt: u8) -> Result<Lane, String> {
    Ok(table()?.drop_lane(drop & 3, belt & 3))
}

pub fn turn_drop_lane(come: u8, go: u8, side: u8) -> Result<Lane, String> {
    Ok(table()?.turn_drop_lane(come & 3, go & 3, side & 3))
}

pub fn mine_lane(drill: u8, belt: u8) -> Result<Lane, String> {
    Ok(table()?.mine_lane(drill & 3, belt & 3))
}

/// ``lanes_ok(need, L, R, me)``
pub fn lanes_ok(need: Ln, l: i32, r: i32, me: i32) -> bool {
    use super::model::{ANY, PENDING};
    for (n, have) in [(need.0, l), (need.1, r)] {
        if n == ANY {
            continue;
        }
        if n == EMPTY {
            if have != EMPTY {
                return false;
            }
        } else if n == me {
            if have != me {
                return false;
            }
        } else if n == PENDING {
            if have != EMPTY && have != me {
                return false;
            }
        } else if have != EMPTY && have != n {
            return false;
        }
    }
    true
}

/// ``_pending(need, me)``
pub fn pending(need: Ln, me: i32) -> Ln {
    use super::model::PENDING;
    let f = |n: i32| if n == me { PENDING } else { n };
    (f(need.0), f(need.1))
}
