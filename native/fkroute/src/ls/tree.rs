//! ``LaneTree``'s methods, each as its Python original (fkcore.lanesearch), in the same order of
//! work: the same dict orders, the same float sums. Errors are strings; one that starts with
//! ``TypeError:`` is where Python raises a TypeError (``drop_lanes`` on a tile whose first owner
//! is no state).
use std::borrow::Cow;
use std::sync::Arc;

use rustc_hash::{FxHashMap, FxHashSet};

use super::model::*;
use super::ordmap::OrdMap;
use super::phys::{self, Ids, LSet, Toks};
use super::val::{py_round, PySum, Val};
use crate::{DX, DY};

pub type R<T> = Result<T, String>;
pub type Preds = OrdMap<St, Vec<(u8, St)>>;

/// ``_step(t, h, k)``
#[inline]
pub fn step(t: Tile, h: u8, k: i64) -> Tile {
    (t.0 + DX[(h & 3) as usize] * k, t.1 + DY[(h & 3) as usize] * k)
}

/// ``_towards(a, b)``: the heading from ``a`` to ``b`` (a's own heading, or 0 for a tile, where
/// they are one).
#[inline]
pub fn towards(a: Tile, ah: Option<u8>, b: Tile) -> u8 {
    let (dx, dy) = (b.0 - a.0, b.1 - a.1);
    if dx == 0 && dy == 0 {
        return ah.unwrap_or(0);
    }
    if dx.abs() >= dy.abs() {
        if dx > 0 { 1 } else { 3 }
    } else if dy > 0 {
        2
    } else {
        0
    }
}

#[inline]
fn towards_s(a: &St, b: &St) -> u8 {
    towards(a.tile(), Some(a.h), b.tile())
}

/// ``steiner.split_tiles(s, side)``
#[inline]
pub fn split_tiles(s: &St, side: u8) -> [Tile; 2] {
    let n = step(s.tile(), s.h, 1);
    let sh = (s.h + side) % 4;
    [n, step(n, sh, 1)]
}

fn grid_blocked(tree: &Tree, t: Tile) -> R<bool> {
    match &tree.grid {
        Some(g) => Ok(g.get().blocked(t)),
        None => Err("the tree's grid has no kernel copy (steiner._native_grid)".into()),
    }
}

impl Tree {
    // -- the walk ---------------------------------------------------------------------------
    /// ``states()`` / ``_walk()``: every state, roots first (sorted), each before its children.
    pub fn states(&self) -> Vec<St> {
        let mut stack: Vec<St> = self.roots.keys().copied().collect();
        stack.sort_unstable_by(|a, b| b.cmp(a));
        let mut out = Vec::with_capacity(self.succ.len() + 1);
        let mut seen: FxHashSet<St> = FxHashSet::default();
        while let Some(s) = stack.pop() {
            if !seen.insert(s) {
                continue;
            }
            out.push(s);
            if let Some(mv) = self.succ.get(&s) {
                let kids = mv.children();
                stack.extend(kids.into_iter().rev());
            }
        }
        out
    }

    pub fn own(&self) -> Vec<St> {
        self.states().into_iter().filter(|s| !self.rides.contains(s)).collect()
    }

    /// ``tiles()``: the cache where Python holds one, else worked out.
    pub fn tiles(&self) -> Cow<'_, OrdMap<Tile, Vec<Owner>>> {
        if let Some(t) = &self.tiles_cache {
            return Cow::Borrowed(t);
        }
        Cow::Owned(self.make_tiles())
    }

    pub fn make_tiles(&self) -> OrdMap<Tile, Vec<Owner>> {
        let mut own: OrdMap<Tile, Vec<Owner>> = OrdMap::new();
        for s in self.own() {
            own.setdefault(s.tile(), Vec::new()).push(Owner::S(s));
            if let Some(Mv::Split(side, ..)) = self.succ.get(&s) {
                for t in split_tiles(&s, *side) {
                    own.setdefault(t, Vec::new()).push(Owner::Split(s));
                }
            }
        }
        for q in self.taps.iter().map(|r| r.q).chain(self.drops.iter().map(|r| r.q))
            .chain(self.links.iter().map(|r| r.q)) {
            own.setdefault(q, Vec::new()).push(Owner::Ins(q));
        }
        own.n = 0;
        own
    }

    /// ``touch()``
    pub fn touch(&mut self) {
        self.tiles_cache = None;
    }

    pub fn overlaps(&self) -> Vec<Tile> {
        let tiles = self.tiles();
        let mut out: Vec<Tile> = tiles.iter().filter(|(_t, owners)| {
            let mut seen: Vec<Owner> = Vec::new();
            for o in owners.iter() {
                if let Owner::S(s) = o {
                    if self.under.contains(s) {
                        continue;
                    }
                }
                if !seen.contains(o) {
                    seen.push(*o);
                }
            }
            seen.len() > 1
        }).map(|(t, _)| *t).collect();
        out.sort();
        out
    }

    pub fn free(&self, t: Tile) -> R<bool> {
        Ok(!grid_blocked(self, t)? && !self.tiles().contains_key(&t) && !self.reserved.contains(&t)
            && !self.blocked_extra.contains(&t))
    }

    pub fn soft_at(&self, tiles: &[Tile]) -> f64 {
        let Some(g) = &self.grid else { return 0.0 };
        let soft = &g.get().soft;
        if soft.is_empty() {
            return 0.0;
        }
        let mut s = PySum::default();
        for t in tiles {
            s.add_float(soft.get(t).copied().unwrap_or(0.0));
        }
        s.value()
    }

    pub fn spans(&self) -> [FxHashSet<Tile>; 2] {
        let mut out = [FxHashSet::default(), FxHashSet::default()];
        for s in self.own() {
            if let Some(Mv::Jump(c)) = self.succ.get(&s) {
                let k = (c.x - s.x).abs() + (c.y - s.y).abs();
                for j in 0..=k {
                    out[(c.h % 2) as usize].insert((s.x + DX[c.h as usize] * j, s.y + DY[c.h as usize] * j));
                }
            }
        }
        out
    }

    // -- headings and feeds -------------------------------------------------------------------
    pub fn out_heading(&self, s: &St) -> u8 {
        match self.succ.get(s) {
            None => self.edir_at.get(s).copied().unwrap_or(s.h),
            Some(Mv::Step(c)) | Some(Mv::Side(c)) | Some(Mv::Enter(c)) => towards_s(s, c),
            Some(_) => s.h,
        }
    }

    pub fn fronts(&self) -> OrdMap<Tile, Tile> {
        let mut out: OrdMap<Tile, Tile> = OrdMap::new();
        let add = |out: &mut OrdMap<Tile, Tile>, f: Tile, t: Tile| {
            let v = match out.get(&f) {
                Some(x) if *x != t => f,
                _ => t,
            };
            out.insert(f, v);
        };
        for s in self.own() {
            if self.under.contains(&s) {
                continue;
            }
            match self.succ.get(&s) {
                None => {
                    if !self.terminal.get(&s).copied().unwrap_or(false) {
                        add(&mut out, step(s.tile(), self.out_heading(&s), 1), s.tile());
                    }
                }
                Some(Mv::Split(side, a, b)) if a.is_none() || b.is_none() => {
                    let kids = [a, b];
                    for (idx, o) in split_tiles(&s, *side).into_iter().enumerate() {
                        if kids[idx].is_none() {
                            add(&mut out, step(o, s.h, 1), o);
                        }
                    }
                }
                _ => {}
            }
        }
        out.n = 0;
        out
    }

    pub fn preds(&self) -> Preds {
        let mut out: Preds = OrdMap::new();
        for (s, mv) in self.succ.iter() {
            match mv {
                Mv::Split(..) | Mv::Ride2(..) => {
                    for c in mv.children() {
                        out.setdefault(c, Vec::new()).push((s.h, *s));
                    }
                }
                Mv::Jump(c) | Mv::Ride(c) => out.setdefault(*c, Vec::new()).push((s.h, *s)),
                Mv::Step(c) | Mv::Side(c) | Mv::Enter(c) => {
                    out.setdefault(*c, Vec::new()).push((towards_s(s, c), *s))
                }
            }
        }
        out.n = 0;
        out
    }

    pub fn carrier(&self, s: &St) -> Kind {
        if s.ex != 0 {
            return Kind::UgOut;
        }
        match self.succ.get(s) {
            Some(Mv::Jump(_)) => Kind::UgIn,
            _ => Kind::Belt,
        }
    }

    fn is_jump(&self, s: &St) -> bool {
        matches!(self.succ.get(s), Some(Mv::Jump(_)))
    }

    fn is_start(&self, s: &St) -> bool {
        matches!(self.roots.get(s), Some(Root { how: How::Start(_), .. }))
    }

    pub fn feed_headings(&self, s: &St, preds: &Preds) -> Vec<u8> {
        let mut out: Vec<u8> = preds.get(s).map(|v| v.iter().map(|p| p.0).collect()).unwrap_or_default();
        if self.is_start(s) {
            out.push(s.h);
        }
        if let Some(fs) = self.feeds_in.get(s) {
            out.extend(fs.iter().map(|f| f.0));
        }
        out
    }

    pub fn is_turn(&self, s: &St, preds: &Preds) -> R<bool> {
        let hd = self.out_heading(s);
        let fs = self.feed_headings(s, preds);
        Ok(self.carrier(s) == Kind::Belt && fs.len() == 1 && fs[0] != hd
            && phys::entry(Kind::Belt, hd, fs[0], &fs)? == Some(phys::via_index("turn")))
    }

    fn hd_of(&self, s: &St, kind: Kind) -> u8 {
        if kind == Kind::Belt { self.out_heading(s) } else { s.h }
    }

    pub fn drop_lane_at(&self, s: &St, q: Tile, preds: &Preds) -> R<Lane> {
        let ddir = towards(q, None, s.tile());
        let hd = self.hd_of(s, self.carrier(s));
        if self.is_turn(s, preds)? {
            let come = self.feed_headings(s, preds)[0];
            return phys::turn_drop_lane(come, hd, (ddir + 2) % 4);
        }
        phys::drop_lane(ddir, hd)
    }

    pub fn carried(&self) -> OrdMap<St, Vec<St>> {
        let mut out: OrdMap<St, Vec<St>> = OrdMap::new();
        if !self.drops.iter().any(|d| d.is_carry()) {
            return out;
        }
        let mut at: FxHashMap<Tile, St> = FxHashMap::default();
        for st in self.own() {
            at.entry(st.tile()).or_insert(st);
        }
        for d in self.drops.iter().filter(|d| d.is_carry()) {
            let src = d.carry_tile().and_then(|t| at.get(&t).copied());
            let root = self.roots.iter().find(|(r, root)| root.how == How::Carry(d.q) && r.tile() == d.tile)
                .map(|(r, _)| *r);
            if let (Some(src), Some(root)) = (src, root) {
                out.setdefault(src, Vec::new()).push(root);
            }
        }
        out.n = 0;
        out
    }

    pub fn mine_lane_at(&self, s: &St, m: i64) -> R<Lane> {
        let hd = self.hd_of(s, self.carrier(s));
        phys::mine_lane((m & 3) as u8, hd)
    }

    pub fn mined(&self) -> (OrdMap<St, Vec<(i64, Val)>>, bool) {
        let mut out: OrdMap<St, Vec<(i64, Val)>> = OrdMap::new();
        let mut orphan = false;
        if self.mines.is_empty() {
            return (out, orphan);
        }
        let mut at: OrdMap<Tile, Vec<St>> = OrdMap::new();
        for s in self.states() {
            at.setdefault(s.tile(), Vec::new()).push(s);
        }
        for mr in &self.mines {
            let held = at.get(&mr.tile).cloned().unwrap_or_default();
            for s in &held {
                out.setdefault(*s, Vec::new()).push((mr.m, mr.key.clone()));
            }
            orphan = orphan || held.is_empty();
        }
        out.n = 0;
        (out, orphan)
    }

    // -- lanes --------------------------------------------------------------------------------
    pub fn prop_plan(&self) -> R<Plan> {
        let preds = self.preds();
        let tiles = self.tiles();
        let mut drops: FxHashMap<St, Vec<Tile>> = FxHashMap::default();
        let ride_tiles: FxHashSet<Tile> = self.rides.iter().map(|s| s.tile()).collect();
        let mut orphan = false;
        let mut picked: FxHashMap<Tile, St> = FxHashMap::default();
        for d in &self.drops {
            let held: &[Owner] = tiles.get(&d.tile).map(|v| &v[..]).unwrap_or(&[]);
            for o in held {
                if let Owner::S(s) = o {
                    drops.entry(*s).or_default().push(d.q);
                }
            }
            if !ride_tiles.contains(&d.tile) && !held.iter().any(|o| !matches!(o, Owner::Ins(_))) {
                orphan = true;
            }
            if d.is_carry() {
                let src: Option<St> = d.carry_tile().and_then(|t| tiles.get(&t)).and_then(|v| {
                    v.iter().find_map(|o| if let Owner::S(s) = o { Some(*s) } else { None })
                });
                match src {
                    None => orphan = true,
                    Some(s) => {
                        picked.insert(d.q, s);
                    }
                }
            }
        }
        let (mined, lone) = self.mined();
        orphan = orphan || lone;
        let every = self.states();
        let n = every.len();
        let mut pos: OrdMap<St, usize> = OrdMap::new();
        for (k, s) in every.iter().enumerate() {
            pos.insert(*s, k);
        }
        let mut early: OrdMap<St, usize> = OrdMap::new();
        for s in &every {
            let ps: &[(u8, St)] = preds.get(s).map(|v| &v[..]).unwrap_or(&[]);
            let deps: Vec<St> = if self.rides.contains(s) {
                if self.ride_edges.contains_key(s) && ps.len() == 1 { vec![ps[0].1] } else { vec![] }
            } else {
                let mut d: Vec<St> = ps.iter().map(|p| p.1).collect();
                if let Some(qs) = drops.get(s) {
                    d.extend(qs.iter().filter_map(|q| picked.get(q).copied()));
                }
                d
            };
            let ps_ = *pos.get(s).unwrap();
            for p in deps {
                if ps_ < early.get(&p).copied().unwrap_or(n) {
                    early.insert(p, ps_);
                }
            }
        }
        let mut rows = Vec::with_capacity(n);
        for s in &every {
            let ps: &[(u8, St)] = preds.get(s).map(|v| &v[..]).unwrap_or(&[]);
            if self.rides.contains(s) {
                if let Some(edge) = self.ride_edges.get(s) {
                    if ps.len() == 1 {
                        rows.push(Row::Ride { s: *s, edge: *edge, p: ps[0].1 });
                    }
                }
                continue;
            }
            let kind = self.carrier(s);
            let hd = self.hd_of(s, kind);
            let pins: Vec<(u8, St, bool)> = ps.iter().map(|&(h, p)| (h, p, self.is_jump(&p))).collect();
            let mut fixed: Vec<(u8, Ln)> = Vec::new();
            if let Some(Root { init, how: How::Start(_) }) = self.roots.get(s) {
                fixed.push((s.h, *init));
            }
            if let Some(fs) = self.feeds_in.get(s) {
                fixed.extend(fs.iter().copied());
            }
            let mut drs = Vec::new();
            if let Some(qs) = drops.get(s) {
                for q in qs {
                    let p = if !self.pending { picked.get(q).copied() } else { None };
                    drs.push((p, self.drop_lane_at(s, *q, &preds)?));
                }
            }
            let mut mls = Vec::new();
            if let Some(ms) = mined.get(s) {
                for (m, _k) in ms {
                    mls.push(self.mine_lane_at(s, *m)?);
                }
            }
            let mut also = Vec::new();
            if let Some(ln) = self.also_on.get(s) {
                for (i, v) in [ln.0, ln.1].into_iter().enumerate() {
                    if v != EMPTY {
                        also.push((i as u8, v));
                    }
                }
            }
            rows.push(Row::Own { s: *s, kind, hd4: hd, pins, fixed, drs, mls, also });
        }
        pos.n = 0;
        early.n = 0;
        Ok(Plan { every, pos, early, rows, orphan })
    }

    /// ``propagate(extra, plan)``: extra [(state, heading 0-3, (L, R))].
    pub fn propagate(&mut self, extra: &[(St, u8, Ln)], plan: Option<Arc<Plan>>) -> R<bool> {
        let me = self.me;
        let plan = match plan {
            Some(p) => p,
            None => Arc::new(self.prop_plan()?),
        };
        self.last_plan = Some(plan.clone());
        let n = plan.every.len();
        let (pos, early_at) = (&plan.pos, &plan.early);
        let mut content: FxHashMap<St, Ln> = FxHashMap::default();
        for s in &self.rides {
            if let Some(l) = self.lanes.get(s) {
                content.insert(*s, *l);
            }
        }
        let mut extra_at: FxHashMap<St, Vec<(u8, Ln)>> = FxHashMap::default();
        for (st, h, ln) in extra {
            extra_at.entry(*st).or_default().push((*h, *ln));
        }
        let mut ok = true;
        let lanes = &self.lanes;
        let seen = |content: &FxHashMap<St, Ln>, s: &St| -> Ln {
            content.get(s).copied().unwrap_or_else(|| lanes.get(s).copied().unwrap_or(EE))
        };
        for _round in 0..(n + 3) {
            let mut changed = false;
            ok = true;
            let mut stale = false;
            for row in &plan.rows {
                match row {
                    Row::Ride { s, edge, p } => {
                        let held = seen(&content, p);
                        let got = match phys::merge(edge.via as usize, edge.src, edge.dst, edge.ug, held, edge.host, me)? {
                            Some(g) => g,
                            None => {
                                ok = false;
                                seen(&content, s)
                            }
                        };
                        if content.get(s) != Some(&got) {
                            let early = early_at.get(s).copied().unwrap_or(n);
                            stale = stale || (early <= *pos.get(s).unwrap() && got != seen(&content, s));
                            content.insert(*s, got);
                            changed = true;
                        }
                    }
                    Row::Own { s, kind, hd4, pins, fixed, drs, mls, also } => {
                        let mut feeds: Vec<(u8, [Ids; 2])> = Vec::with_capacity(pins.len() + fixed.len());
                        let mut tunnel: Vec<Ln> = Vec::new();
                        for (h, p, jump) in pins {
                            let held = seen(&content, p);
                            if *jump {
                                tunnel.push(held);
                            } else {
                                feeds.push((*h, phys::lane_sets(held)));
                            }
                        }
                        for (h, ln) in fixed {
                            feeds.push((*h, phys::lane_sets(*ln)));
                        }
                        if let Some(ex) = extra_at.get(s) {
                            for (h, ln) in ex {
                                feeds.push((*h, phys::lane_sets(*ln)));
                            }
                        }
                        let (mut sets, lost) = phys::fed(*kind, *hd4, &feeds)?;
                        for held in tunnel {
                            let t = phys::tunnel(&phys::lane_sets(held))?;
                            sets[0].union_with(&t[0]);
                            sets[1].union_with(&t[1]);
                        }
                        if lost.contains(me) {
                            ok = false;
                        }
                        for (p, lane) in drs {
                            if let Some(p) = p {
                                let l = seen(&content, p);
                                if l.0 != me && l.1 != me {
                                    continue;
                                }
                            }
                            sets[*lane as usize].add(me);
                        }
                        for lane in mls {
                            sets[*lane as usize].add(me);
                        }
                        for (ln, v) in also {
                            sets[*ln as usize].add(*v);
                        }
                        let ids = match phys::ids(&sets) {
                            Some(x) => x,
                            None => {
                                ok = false;
                                EE
                            }
                        };
                        if content.get(s) != Some(&ids) {
                            let early = early_at.get(s).copied().unwrap_or(n);
                            stale = stale || (early <= *pos.get(s).unwrap() && ids != seen(&content, s));
                            content.insert(*s, ids);
                            changed = true;
                        }
                    }
                }
            }
            if !changed || !stale {
                break;
            }
        }
        for s in &plan.every {
            let v = content.get(s).copied().unwrap_or_else(|| self.lanes.get(s).copied().unwrap_or(EE));
            self.lanes.insert(*s, v);
        }
        let ok = ok && !plan.orphan;
        self.lost = !ok;
        Ok(ok)
    }

    /// ``tokens()``: {state: [L tokens, R tokens]}
    pub fn tokens(&self) -> R<OrdMap<St, [Toks; 2]>> {
        let preds = self.preds();
        let tiles = self.tiles();
        let mut drops: FxHashMap<St, Vec<(Tile, &Val)>> = FxHashMap::default();
        for d in &self.drops {
            if let Some(os) = tiles.get(&d.tile) {
                for o in os {
                    if let Owner::S(s) = o {
                        drops.entry(*s).or_default().push((d.q, &d.key));
                    }
                }
            }
        }
        let (mined, _lone) = self.mined();
        let mut at: FxHashMap<Tile, St> = FxHashMap::default();
        for s in self.own() {
            at.entry(s.tile()).or_insert(s);
        }
        let none: [Toks; 2] = [Toks::default(), Toks::default()];
        let of = |content: &OrdMap<St, [Toks; 2]>, key: &Val| -> Toks {
            if !key.is_tuple() {
                return Toks(vec![key.clone()]);
            }
            let held = key.at(1).and_then(|v| v.as_tile()).and_then(|t| at.get(&t))
                .and_then(|s| content.get(s)).unwrap_or(&none);
            let mut u = held[0].clone();
            u.union_with(&held[1]);
            u
        };
        let mut content: OrdMap<St, [Toks; 2]> = OrdMap::new();
        let every = self.states();
        for _round in 0..(every.len() + 3) {
            let mut changed = false;
            for s in &every {
                let ps: &[(u8, St)] = preds.get(s).map(|v| &v[..]).unwrap_or(&[]);
                let mut got: [Toks; 2] = [Toks::default(), Toks::default()];
                if self.rides.contains(s) {
                    if let Some(edge) = self.ride_edges.get(s) {
                        if ps.len() == 1 {
                            let held = content.get(&ps[0].1).unwrap_or(&none).clone();
                            let (edges, _b) = phys::move_edges(edge.via, edge.src, edge.dst, edge.ug)?;
                            for (a, b) in edges {
                                got[b as usize].union_with(&held[a as usize]);
                            }
                        }
                    }
                    if let Some(ds) = drops.get(s) {
                        for (q, key) in ds {
                            let ln = self.drop_lane_at(s, *q, &preds)?;
                            let o = of(&content, key);
                            got[ln as usize].union_with(&o);
                        }
                    }
                    if let Some(ms) = mined.get(s) {
                        for (m, key) in ms {
                            got[phys::mine_lane((*m & 3) as u8, s.h)? as usize].add(key);
                        }
                    }
                } else {
                    let kind = self.carrier(s);
                    let hd = self.hd_of(s, kind);
                    let mut feeds: Vec<(u8, [Toks; 2])> = Vec::new();
                    let mut tunnel: Vec<[Toks; 2]> = Vec::new();
                    for (h, p) in ps {
                        let held = content.get(p).unwrap_or(&none).clone();
                        if self.is_jump(p) {
                            tunnel.push(held);
                        } else {
                            feeds.push((*h, held));
                        }
                    }
                    if let Some(Root { init, how: How::Start(_) }) = self.roots.get(s) {
                        let tok = Toks(vec![Val::tile(s.tile())]);
                        let lane = |v: i32| if v == self.me { tok.clone() } else { Toks::default() };
                        feeds.push((s.h, [lane(init.0), lane(init.1)]));
                    }
                    let (out, _lost) = phys::fed(kind, hd, &feeds)?;
                    got = out;
                    for held in tunnel {
                        let t = phys::tunnel(&held)?;
                        got[0].union_with(&t[0]);
                        got[1].union_with(&t[1]);
                    }
                    if let Some(ds) = drops.get(s) {
                        for (q, key) in ds {
                            let ln = self.drop_lane_at(s, *q, &preds)?;
                            let o = of(&content, key);
                            got[ln as usize].union_with(&o);
                        }
                    }
                    if let Some(ms) = mined.get(s) {
                        for (m, key) in ms {
                            got[self.mine_lane_at(s, *m)? as usize].add(key);
                        }
                    }
                }
                if content.get(s) != Some(&got) {
                    content.insert(*s, got);
                    changed = true;
                }
            }
            if !changed {
                break;
            }
        }
        content.n = 0;
        Ok(content)
    }

    /// ``_edge_lanes(a, c, ln, preds)``
    pub fn edge_lanes(&self, a: &St, c: &St, ln: Lane, preds: &Preds) -> R<Vec<Lane>> {
        if self.rides.contains(c) {
            let Some(edge) = self.ride_edges.get(c) else { return Ok(vec![]) };
            let (edges, _b) = phys::move_edges(edge.via, edge.src, edge.dst, edge.ug)?;
            let mut out: Vec<Lane> = edges.iter().filter(|e| e.0 == ln).map(|e| e.1).collect();
            out.sort_unstable();
            out.dedup();
            return Ok(out);
        }
        let held = [ln == 0, ln == 1];
        if self.is_jump(a) {
            let got = phys::tunnel(&held)?;
            return Ok((0..2u8).filter(|&i| got[i as usize]).collect());
        }
        let none = [false, false];
        let mut feeds: Vec<(u8, [bool; 2])> = Vec::new();
        if let Some(ps) = preds.get(c) {
            for (h, p) in ps {
                if self.is_jump(p) {
                    continue;
                }
                feeds.push((*h, if p == a { held } else { none }));
            }
        }
        if self.is_start(c) {
            feeds.push((c.h, none));
        }
        if let Some(fs) = self.feeds_in.get(c) {
            for (h, _ln) in fs {
                feeds.push((*h, none));
            }
        }
        let kind = self.carrier(c);
        let hd = self.hd_of(c, kind);
        let (out, _lost) = phys::fed(kind, hd, &feeds)?;
        Ok((0..2u8).filter(|&i| out[i as usize]).collect())
    }

    /// The post-order walk ``lane_map`` and ``lost_lanes`` share: ``f(s, kids, out)`` -> s's value.
    fn post_order<V: Clone + Default>(&self, mut f: impl FnMut(&St, &[St], &OrdMap<St, V>) -> R<V>) -> R<OrdMap<St, V>> {
        let mut out: OrdMap<St, V> = OrdMap::new();
        for root in self.states() {
            let mut stack: Vec<(St, bool)> = vec![(root, false)];
            while let Some((s, done)) = stack.pop() {
                if out.contains_key(&s) {
                    continue;
                }
                let kids: Vec<St> = self.succ.get(&s).map(|m| m.children()).unwrap_or_default();
                if !done {
                    stack.push((s, true));
                    stack.extend(kids.iter().filter(|c| !out.contains_key(c)).map(|c| (*c, false)));
                    continue;
                }
                let v = f(&s, &kids, &out)?;
                out.insert(s, v);
            }
        }
        out.n = 0;
        Ok(out)
    }

    /// ``lane_map()``: {state: (L bits, R bits)}
    pub fn lane_map(&self) -> R<OrdMap<St, (u8, u8)>> {
        let preds = self.preds();
        self.post_order(|s, kids, out| {
            let mut m = if self.sink_at.contains_key(s) { [1u8, 2u8] } else { [0, 0] };
            for c in kids {
                let mc = out.get(c).copied().unwrap_or((0, 0));
                let mc = [mc.0, mc.1];
                for ln in 0..2u8 {
                    for l2 in self.edge_lanes(s, c, ln, &preds)? {
                        m[ln as usize] |= mc[l2 as usize];
                    }
                }
            }
            Ok((m[0], m[1]))
        })
    }

    /// ``drop_lanes(key, lmap, preds)``: None where a drop stands on no state of the tree.
    pub fn drop_lanes(&self, key: &Val, lmap: Option<&OrdMap<St, (u8, u8)>>, preds: Option<&Preds>) -> R<Option<Vec<Vec<u8>>>> {
        let own_lmap;
        let lmap = match lmap {
            Some(l) => l,
            None => {
                own_lmap = self.lane_map()?;
                &own_lmap
            }
        };
        let own_preds;
        let preds = match preds {
            Some(p) => p,
            None => {
                own_preds = self.preds();
                &own_preds
            }
        };
        let tiles = self.tiles();
        let mut out = Vec::new();
        for d in &self.drops {
            if d.key != *key {
                continue;
            }
            let s = match tiles.get(&d.tile).and_then(|v| v.first()) {
                None => return Ok(None),
                Some(Owner::S(s)) => *s,
                Some(_) => return Err("TypeError: unsupported operand type(s) for -: 'str' and 'int'".into()),
            };
            let ln = self.drop_lane_at(&s, d.q, preds)?;
            let bits = lmap.get(&s).copied().unwrap_or((0, 0));
            let bits = if ln == 0 { bits.0 } else { bits.1 };
            let v: Vec<u8> = (0..2u8).filter(|i| bits >> i & 1 == 1).collect();
            out.push(if v.is_empty() { vec![ln] } else { v });
        }
        Ok(Some(out))
    }

    /// ``lost_lanes(preds)``: {state: bits}
    pub fn lost_lanes(&self, preds: Option<&Preds>) -> R<OrdMap<St, u8>> {
        let own_preds;
        let preds = match preds {
            Some(p) => p,
            None => {
                own_preds = self.preds();
                &own_preds
            }
        };
        self.post_order(|s, kids, out| {
            let mut bits = 0u8;
            for c in kids {
                for ln in 0..2u8 {
                    let to = self.edge_lanes(s, c, ln, preds)?;
                    let oc = out.get(c).copied().unwrap_or(0);
                    if to.is_empty() || to.iter().any(|&l2| oc >> l2 & 1 == 1) {
                        bits |= 1 << ln;
                    }
                }
            }
            Ok(bits)
        })
    }

    /// ``end_loads(rates)``: [L, R] items/s. Each lane's tokens are summed L's first, then R's
    /// not on L (Python sums them in its set's order: the same sum for up to two of them).
    pub fn end_loads(&self, rates: &FxHashMap<Val, Val>) -> R<[f64; 2]> {
        let tok = self.tokens()?;
        let mut loads = [0.0f64, 0.0];
        for s in self.sink_at.keys() {
            let Some(sets) = tok.get(s) else { continue };
            let mut here = [0.0f64, 0.0];
            let mut all = sets[0].clone();
            all.union_with(&sets[1]);
            for t in &all.0 {
                let on: Vec<usize> = (0..2).filter(|&i| sets[i].contains(t)).collect();
                let r = match rates.get(t) {
                    Some(v) if v.truthy() => v.as_f64().ok_or("TypeError: a rate that is no number")?,
                    _ => 0.0,
                };
                for &i in &on {
                    here[i] += r / on.len() as f64;
                }
            }
            for i in 0..2 {
                if here[i] > loads[i] {
                    loads[i] = here[i];
                }
            }
        }
        Ok(loads)
    }

    /// ``end_lanes(token)``
    pub fn end_lanes(&self, token: &Val) -> R<Vec<u8>> {
        let tok = self.tokens()?;
        let mut got = [false, false];
        for s in self.sink_at.keys() {
            if let Some(sets) = tok.get(s) {
                for i in 0..2 {
                    if sets[i].contains(token) {
                        got[i] = true;
                    }
                }
            }
        }
        Ok((0..2u8).filter(|&i| got[i as usize]).collect())
    }

    pub fn meet_end(&self, s: &St, need: Ln, preds: &Preds) -> R<bool> {
        let me = self.me;
        if self.lanes.get(s) != Some(&(me, me)) || !self.is_turn(s, preds)? {
            return Ok(false);
        }
        if ![need.0, need.1].iter().any(|n| ![me, EMPTY, ANY, PENDING, FOREIGN].contains(n)) {
            return Ok(false);
        }
        let come = self.feed_headings(s, preds)[0];
        let got = phys::merge(phys::via_index("side"), come, self.out_heading(s), 1, (me, me), EE, me)?;
        match got {
            Some(g) if phys::lanes_ok(need, g.0, g.1, me) => self.free(step(s.tile(), come, 1)),
            _ => Ok(false),
        }
    }

    pub fn met(&self) -> FxHashSet<i64> {
        let mut out: FxHashSet<i64> = self.sink_at.values().copied().collect();
        out.extend(self.also.keys().copied());
        out.extend(self.linked.iter().copied());
        out
    }

    pub fn goals_ok(&self, goals: &[Goal], strict: bool) -> R<bool> {
        let me = self.me;
        let mut preds: Option<Preds> = None;
        let rows: Vec<(St, i64)> = self.sink_at.iter().map(|(s, i)| (*s, *i))
            .chain(self.also.iter().map(|(i, s)| (*s, *i))).collect();
        for (s, i) in rows {
            let g = goals.get(i as usize).ok_or("IndexError: list index out of range")?;
            let (l, r) = self.lanes.get(&s).copied().unwrap_or(EE);
            let reject: &[i32] = match g {
                Goal::Tap(t) => &t.reject,
                _ => &[],
            };
            let rejected = reject.contains(&l) || reject.contains(&r);
            let gneed = g.need();
            if matches!(g, Goal::Fixed(_) | Goal::Way(_)) || gneed.is_some() {
                let gneed = gneed.unwrap();
                let need = if self.pending && !strict { phys::pending(gneed, me) } else { gneed };
                if !phys::lanes_ok(need, l, r, me) {
                    if !matches!(g, Goal::Fixed(_)) || self.rides.contains(&s) {
                        return Ok(false);
                    }
                    if preds.is_none() {
                        preds = Some(self.preds());
                    }
                    if !self.meet_end(&s, need, preds.as_ref().unwrap())? {
                        return Ok(false);
                    }
                }
                if matches!(g, Goal::Tap(_)) && rejected {
                    return Ok(false);
                }
            } else if (l != me && r != me && !(self.pending && !strict)) || rejected {
                return Ok(false);
            }
        }
        Ok(true)
    }

    /// Everything reachable from ``r`` by moves and carries (``trunk``'s walk).
    fn reach(&self, r: St, carried: &OrdMap<St, Vec<St>>) -> FxHashSet<St> {
        let mut got: FxHashSet<St> = FxHashSet::default();
        let mut todo = vec![r];
        while let Some(s) = todo.pop() {
            if !got.insert(s) {
                continue;
            }
            if let Some(mv) = self.succ.get(&s) {
                todo.extend(mv.children());
            }
            if let Some(c) = carried.get(&s) {
                todo.extend(c.iter().copied());
            }
        }
        got
    }

    /// ``stem(skip)``: the own states upstream of every goal met (less ``skip``).
    pub fn stem(&self, skip: &FxHashSet<i64>) -> R<FxHashSet<St>> {
        let mut ends: Vec<St> = Vec::new();
        for (s, i) in self.sink_at.iter() {
            if !skip.contains(i) && !ends.contains(s) {
                ends.push(*s);
            }
        }
        for (i, s) in self.also.iter() {
            if !skip.contains(i) && !ends.contains(s) {
                ends.push(*s);
            }
        }
        let own = self.own();
        if ends.is_empty() {
            return Ok(own.into_iter().collect());
        }
        let carried = self.carried();
        let words = ends.len().div_ceil(64);
        let end_ix: FxHashMap<St, usize> = ends.iter().enumerate().map(|(i, s)| (*s, i)).collect();
        // below(s) as the set of ends it holds, worked out after its children (Python's
        // recursion, without its depth)
        let mut memo: FxHashMap<St, Vec<u64>> = FxHashMap::default();
        let mut busy: FxHashSet<St> = FxHashSet::default();
        let kids_of = |s: &St| -> Vec<St> {
            let mut k: Vec<St> = self.succ.get(s).map(|m| m.children()).unwrap_or_default();
            if let Some(c) = carried.get(s) {
                k.extend(c.iter().copied());
            }
            k
        };
        for start in &own {
            if memo.contains_key(start) {
                continue;
            }
            let mut stack: Vec<(St, bool)> = vec![(*start, false)];
            while let Some((s, done)) = stack.pop() {
                if memo.contains_key(&s) {
                    continue;
                }
                let kids = kids_of(&s);
                if !done {
                    if !busy.insert(s) {
                        return Err("RecursionError: a loop in the tree".into());
                    }
                    stack.push((s, true));
                    for c in kids {
                        if !memo.contains_key(&c) {
                            stack.push((c, false));
                        }
                    }
                    continue;
                }
                let mut bits = vec![0u64; words];
                if let Some(&i) = end_ix.get(&s) {
                    bits[i / 64] |= 1 << (i % 64);
                }
                for c in kids {
                    if let Some(cb) = memo.get(&c) {
                        for (w, x) in bits.iter_mut().zip(cb) {
                            *w |= x;
                        }
                    }
                }
                busy.remove(&s);
                memo.insert(s, bits);
            }
        }
        let full: Vec<u64> = (0..words).map(|w| {
            let n = ends.len() - w * 64;
            if n >= 64 { u64::MAX } else { (1u64 << n) - 1 }
        }).collect();
        Ok(own.into_iter().filter(|s| memo.get(s).is_some_and(|b| *b == full)).collect())
    }

    /// ``trunk()``
    pub fn trunk(&self) -> FxHashSet<St> {
        let tiles = self.tiles();
        let mut srcs: Vec<St> = Vec::new();
        let mut seen: FxHashSet<St> = FxHashSet::default();
        for (s, root) in self.roots.iter() {
            if matches!(root.how, How::Start(_) | How::Drop(_) | How::Mine(_)) && seen.insert(*s) {
                srcs.push(*s);
            }
        }
        for tile in self.drops.iter().map(|d| d.tile).chain(self.mines.iter().map(|m| m.tile)) {
            if let Some(os) = tiles.get(&tile) {
                for o in os {
                    if let Owner::S(s) = o {
                        if seen.insert(*s) {
                            srcs.push(*s);
                        }
                    }
                }
            }
        }
        let carried = self.carried();
        let mut out: Option<FxHashSet<St>> = None;
        for r in srcs {
            let got = self.reach(r, &carried);
            out = Some(match out {
                None => got,
                Some(o) => o.intersection(&got).copied().collect(),
            });
        }
        let own: FxHashSet<St> = self.own().into_iter().collect();
        match out {
            None => own,
            Some(o) => o.intersection(&own).copied().collect(),
        }
    }

    // -- views --------------------------------------------------------------------------------
    /// ``counts()`` in its key order: belts, turns, undergrounds, splitters, taps, drops,
    /// rides, links, carries.
    pub fn counts(&self) -> [(&'static str, i64); 9] {
        let (mut belts, mut turns, mut ugs, mut splits) = (0i64, 0i64, 0i64, 0i64);
        for s in self.own() {
            if self.under.contains(&s) {
                continue;
            }
            let mv = self.succ.get(&s);
            if s.ex != 0 {
                ugs += 1;
            }
            if let Some(Mv::Jump(_)) = mv {
                ugs += 1;
                continue;
            }
            if s.ex == 0 {
                belts += 1;
            }
            match mv {
                Some(Mv::Split(..)) => splits += 1,
                Some(Mv::Step(c)) if c.h != s.h && !self.roots.contains_key(&s) => turns += 1,
                _ => {}
            }
        }
        [("belts", belts), ("turns", turns), ("undergrounds", ugs), ("splitters", splits),
         ("taps", self.taps.len() as i64), ("drops", self.drops.len() as i64),
         ("rides", self.rides.len() as i64), ("links", self.links.len() as i64),
         ("carries", self.drops.iter().filter(|d| d.is_carry()).count() as i64)]
    }

    fn cost_val(&self, k: &str) -> R<&Val> {
        let key: Arc<str> = Arc::from(k);
        self.costs.get(&key).ok_or_else(|| format!("KeyError: '{k}'"))
    }

    fn cost_of(&self, k: &str) -> R<f64> {
        let v = self.cost_val(k)?;
        v.as_f64().ok_or_else(|| format!("TypeError: cost {k} is {}", v.repr()))
    }

    pub fn cost(&self) -> R<f64> {
        let c = self.counts();
        let n = |i: usize| c[i].1 as f64;
        let long = |name: &str| name == "long-handed-inserter";
        let mut total = n(0) * self.cost_of("belt")? + n(1) * self.cost_of("turn")?
            + n(2) / 2.0 * self.cost_of("ug")? + n(3) * self.cost_of("split")? + n(6) * self.cost_of("ride")?;
        // the three ``sum(...)``s are Python's built-in sum (compensated over floats)
        let mut taps = PySum::default();
        for t in &self.taps {
            taps.add(self.cost_val(if long(&t.name) { "long_tap" } else { "tap" })?)?;
        }
        total += taps.value();
        let mut drops = PySum::default();
        for d in &self.drops {
            drops.add(self.cost_val(if d.is_carry() {
                "carry"
            } else if long(&d.name) {
                "long_tap"
            } else {
                "hand"
            })?)?;
        }
        total += drops.value();
        let mut links = PySum::default();
        for l in &self.links {
            links.add(self.cost_val(if long(&l.name) { "long_tap" } else { "tap" })?)?;
        }
        total += links.value();
        Ok(py_round(total, 3))
    }

    pub fn ride_tiles(&self) -> FxHashSet<Tile> {
        self.rides.iter().map(|s| s.tile()).collect()
    }

    pub fn stub_targets(&self) -> FxHashSet<St> {
        self.succ.iter().filter_map(|(s, mv)| match mv {
            Mv::Step(c) if matches!(self.roots.get(s), Some(Root { how: How::Stub, .. })) => Some(*c),
            _ => None,
        }).collect()
    }

    pub fn behind(&self) -> OrdMap<Tile, (u8, Ln)> {
        let mut out = OrdMap::new();
        for (s, root) in self.roots.iter() {
            if let How::Start(_) = root.how {
                out.insert(s.tile(), (s.h, root.init));
            }
        }
        out.n = 0;
        out
    }

    pub fn hosts(&self) -> Vec<(Tile, u8, Kind, Ln)> {
        let mut out = Vec::new();
        for s in self.own() {
            let ln = self.lanes.get(&s).copied().unwrap_or(EE);
            if let Some(Mv::Split(side, ..)) = self.succ.get(&s) {
                for t in split_tiles(&s, *side) {
                    out.push((t, s.h, Kind::Splitter, ln));
                }
            }
            if self.under.contains(&s) {
                continue;
            }
            let kind = self.carrier(&s);
            out.push((s.tile(), self.hd_of(&s, kind), kind, ln));
        }
        out
    }
}

