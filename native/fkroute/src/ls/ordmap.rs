//! An insertion-ordered map with Python dict semantics: a new key goes last, assigning to a key
//! that is there keeps its place, a deleted key that comes back goes last. ``n`` counts changes
//! as ``lanesearch._Counted`` does (``LaneTree.states`` keeps its walk while ``n`` stands).
use rustc_hash::FxHashMap;
use std::hash::Hash;

#[derive(Clone, Debug)]
pub struct OrdMap<K: Eq + Hash + Clone, V> {
    slots: Vec<Option<(K, V)>>,
    index: FxHashMap<K, usize>,
    /// changes made (``_Counted.n``)
    pub n: u64,
}

impl<K: Eq + Hash + Clone, V> Default for OrdMap<K, V> {
    fn default() -> Self {
        OrdMap { slots: Vec::new(), index: FxHashMap::default(), n: 0 }
    }
}

impl<K: Eq + Hash + Clone, V> OrdMap<K, V> {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn len(&self) -> usize {
        self.index.len()
    }

    pub fn is_empty(&self) -> bool {
        self.index.is_empty()
    }

    pub fn get(&self, k: &K) -> Option<&V> {
        self.index.get(k).and_then(|&i| self.slots[i].as_ref().map(|kv| &kv.1))
    }

    pub fn get_mut(&mut self, k: &K) -> Option<&mut V> {
        match self.index.get(k) {
            Some(&i) => self.slots[i].as_mut().map(|kv| &mut kv.1),
            None => None,
        }
    }

    pub fn contains_key(&self, k: &K) -> bool {
        self.index.contains_key(k)
    }

    /// ``d[k] = v``
    pub fn insert(&mut self, k: K, v: V) {
        self.n += 1;
        if let Some(&i) = self.index.get(&k) {
            self.slots[i].as_mut().unwrap().1 = v;
            return;
        }
        self.index.insert(k.clone(), self.slots.len());
        self.slots.push(Some((k, v)));
    }

    /// ``d.setdefault(k, v)``: the value there, or ``v`` put last.
    pub fn setdefault(&mut self, k: K, v: V) -> &mut V {
        self.n += 1;
        let i = match self.index.get(&k) {
            Some(&i) => i,
            None => {
                self.index.insert(k.clone(), self.slots.len());
                self.slots.push(Some((k, v)));
                self.slots.len() - 1
            }
        };
        &mut self.slots[i].as_mut().unwrap().1
    }

    /// ``d.pop(k, None)``
    pub fn remove(&mut self, k: &K) -> Option<V> {
        self.n += 1;
        let i = self.index.remove(k)?;
        let kv = self.slots[i].take();
        if self.slots.len() > 32 && self.index.len() * 2 < self.slots.len() {
            self.compact();
        }
        kv.map(|kv| kv.1)
    }

    fn compact(&mut self) {
        let slots = std::mem::take(&mut self.slots);
        self.index.clear();
        for kv in slots.into_iter().flatten() {
            self.index.insert(kv.0.clone(), self.slots.len());
            self.slots.push(Some(kv));
        }
    }

    pub fn clear(&mut self) {
        self.n += 1;
        self.slots.clear();
        self.index.clear();
    }

    pub fn iter(&self) -> impl Iterator<Item = (&K, &V)> + '_ {
        self.slots.iter().filter_map(|s| s.as_ref().map(|kv| (&kv.0, &kv.1)))
    }

    pub fn keys(&self) -> impl Iterator<Item = &K> + '_ {
        self.iter().map(|kv| kv.0)
    }

    pub fn values(&self) -> impl Iterator<Item = &V> + '_ {
        self.iter().map(|kv| kv.1)
    }
}

impl<K: Eq + Hash + Clone, V: PartialEq> PartialEq for OrdMap<K, V> {
    /// Python's dict equality: the same keys with equal values, order aside.
    fn eq(&self, o: &Self) -> bool {
        self.len() == o.len() && self.iter().all(|(k, v)| o.get(k) == Some(v))
    }
}

impl<K: Eq + Hash + Clone, V> FromIterator<(K, V)> for OrdMap<K, V> {
    fn from_iter<I: IntoIterator<Item = (K, V)>>(it: I) -> Self {
        let mut m = OrdMap::new();
        for (k, v) in it {
            m.insert(k, v);
        }
        m.n = 0;
        m
    }
}
