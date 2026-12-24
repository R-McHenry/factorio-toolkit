// Every state that several trains can reach together, each train given as a table of its own states (flight.py).
// in:  trains bits_words nstates start... / per state: moving goal held[words] ntrans { next goal need[words] }; goal: the stop set out for, -1 none, -2 a change of way, not a move
//      then the number of stops and each stop's limit, then the cap on states
// out: counts, and every dead state in which no train is on the move, one a line
#include <cstdio>
#include <cstdint>
#include <vector>
#include <algorithm>
#include <array>
using namespace std; typedef uint64_t u64; typedef array<u64, 4> Mask;
struct Tr { int next, goal; Mask need; }; struct St { int moving, goal; Mask held; vector<Tr> tr; bool rest; };
vector<St> S; vector<int> lim; int T, bits; vector<u64> order; vector<uint32_t> tab; u64 M;       // tab: 1 + the place in order
static inline u64 mix(u64 x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; return x ^ (x >> 33); }
static long find(u64 k) { u64 i = mix(k + 1) & M; while (tab[i]) { if (order[tab[i] - 1] == k) return tab[i] - 1; i = (i + 1) & M; } return -1; }
static bool add(u64 k) { u64 i = mix(k + 1) & M; while (tab[i]) { if (order[tab[i] - 1] == k) return false; i = (i + 1) & M; } order.push_back(k); tab[i] = order.size(); return true; }
static u64 pack(vector<int> v) { sort(v.begin(), v.end()); u64 k = 0; for (int x : v) k = k << bits | x; return k; }
static void open(u64 k, vector<int>& v) { for (int i = T - 1; i >= 0; i--) { v[i] = k & ((1ULL << bits) - 1); k >>= bits; } }
template <class F> static void events(const vector<int>& v, F f) {
  vector<int> owe(lim.size(), 0); for (int x : v) owe[S[x].goal]++;
  for (int i = 0; i < T; i++) { Mask o = {0, 0, 0, 0}; for (int j = 0; j < T; j++) if (j != i) for (int w = 0; w < 4; w++) o[w] |= S[v[j]].held[w];
    for (const Tr& t : S[v[i]].tr) { if (t.goal >= 0 && owe[t.goal] >= lim[t.goal]) continue;
      if ((t.need[0] & o[0]) | (t.need[1] & o[1]) | (t.need[2] & o[2]) | (t.need[3] & o[3])) continue;
      vector<int> n = v; n[i] = t.next; f(i, pack(n), t); } } }
int main() {
  int n, W; long cap; if (scanf("%d %d %d", &T, &W, &n) != 3) return 1; vector<int> st(T); for (int& x : st) scanf("%d", &x); S.resize(n);
  for (St& s : S) { int k; s.held = {0, 0, 0, 0}; scanf("%d %d", &s.moving, &s.goal); for (int w = 0; w < W; w++) scanf("%lu", &s.held[w]); scanf("%d", &k); s.tr.resize(k); s.rest = true;
    for (Tr& t : s.tr) { t.need = {0, 0, 0, 0}; scanf("%d %d", &t.next, &t.goal); for (int w = 0; w < W; w++) scanf("%lu", &t.need[w]); if (t.goal == -1 && !(t.need[0] | t.need[1] | t.need[2] | t.need[3])) s.rest = false; } }
  int q; scanf("%d", &q); lim.resize(q); for (int& x : lim) scanf("%d", &x); scanf("%ld", &cap);
  bits = 1; while ((1 << bits) < n) bits++; if (bits * T > 63) { puts("TOOBIG"); return 0; }
  u64 z = 1024; while (z < (u64)cap * 5 / 4) z <<= 1; M = z - 1; tab.assign(z, 0); order.reserve(cap + 100000); vector<int> v(T);
  add(pack(st)); bool full = true; u64 most = 0; vector<char> seen(n, 0);
  for (size_t i = 0; i < order.size() && full; i++) { open(order[i], v); u64 mv = 0; for (int x : v) { seen[x] = 1; mv += S[x].moving && !S[x].rest; } most = max(most, mv);
    events(v, [&](int, u64 k, const Tr&) { add(k); }); if ((long)order.size() > cap) full = false; }
  printf("states %zu full %d mostmoving %lu\n", order.size(), (int)full, most); printf("used"); for (int i = 0; i < n; i++) if (seen[i]) printf(" %d", i); puts(""); if (!full) return 0;
  vector<uint8_t> can(order.size(), 0); bool more = true; vector<int> w(T); int sweeps = 0;       // can[s] bit i: the i-th train of s can still move, at some time
  while (more) { more = false; sweeps++;
    for (long i = (long)order.size() - 1; i >= 0; i--) { uint8_t c = can[i]; if (c == (1 << T) - 1) continue; open(order[i], v);
      events(v, [&](int m, u64 k, const Tr& t) { if (t.goal != -2) c |= 1 << m; long j = find(k); uint8_t d = can[j]; if (!d) return; open(k, w); if (t.goal == -2) for (int b = 0; b < T; b++) if (w[b] == t.next && (d >> b & 1)) c |= 1 << m; for (int a = 0; a < T; a++) if (a != m && !(c >> a & 1)) for (int b = 0; b < T; b++) if (w[b] == v[a] && (d >> b & 1)) c |= 1 << a; });
      if (c != can[i]) { can[i] = c; more = true; } } }
  size_t dead = 0, still = 0; vector<u64> out;
  for (size_t i = 0; i < order.size(); i++) { open(order[i], v); bool d = false, r = true; for (int a = 0; a < T; a++) { if (S[v[a]].moving && !(can[i] >> a & 1)) d = true; if (!S[v[a]].rest) r = false; } dead += d; if (d && r) { still++; out.push_back(order[i]); } }
  printf("dead %zu still %zu sweeps %d\n", dead, still, sweeps); for (u64 k : out) { open(k, v); for (int x : v) printf("%d ", x); puts(""); }
}
