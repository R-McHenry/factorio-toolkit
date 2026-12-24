// The annealing of blockplan.py, the same rules and the same score, some hundred times as fast.
// in:  n lines fat seed steps hot  w0 w1 w2 w3 / per block: kind(0,1) w h weight (block n is a bay's ground, unused)
// out: score, then for each line, arm, side: count and (block near) pairs
#include <cstdio>
#include <cmath>
#include <vector>
#include <random>
#include <algorithm>
#include <cstdlib>
using namespace std;
const int NORTH = 10, SOUTH = 12, LANE = 6, NEAR = 26, BAYH = 34, ZONE = 50;
struct B { int kind, w, h; double wt; }; struct E { int b, near; }; struct Tap { int u, s, i, b; };
int n, L, fat, arms; vector<B> bl; double W[2], g, w0, w1, w2, w3; typedef vector<vector<E>> Rows;                 // rows[(l * arms + a) * 2 + s]
struct R { int s, x, w, h; }; static int unsettled;
static void clash(const Tap& p, const Tap& q, bool last, int& on, int& bk) {
  int d = q.u - p.u; on = bk = 0; if (p.s == q.s) { on = max(0, NEAR - d); return; } if (last && d == 0) return;
  if (bl[p.b].kind == bl[q.b].kind) { if ((d >= 4 && d <= 8) || d >= 16) return; if (d < 4) { on = 4 - d; bk = d + 4; } else { on = 16 - d; bk = d - 8; } return; }
  if (d < NEAR) { on = NEAR - d; bk = last ? d : 0; } }
static int arm(const vector<E>* r, const int F[3], bool both, vector<Tap>& t, vector<int>& at) {
  static vector<int> pad[2]; for (int s = 0; s < 2; s++) pad[s].assign(r[s].size(), 0); int end = 0;
  for (int it = 0; ; it++) { t.clear(); end = 0; if (it == 60) unsettled++;
    for (int s = 0; s < 2; s++) { int u = F[s]; for (int i = 0; i < (int)r[s].size(); i++) { u += pad[s][i]; int b = r[s][i].b;
      if (r[s][i].near) { t.push_back({u + 3, s, i, b}); at[b] = u + LANE; u += LANE + bl[b].w; } else { at[b] = u; t.push_back({u + bl[b].w + 3, s, i, b}); u += bl[b].w + LANE; } end = max(end, u); } }
    sort(t.begin(), t.end(), [](const Tap& a, const Tap& b) { return a.u != b.u ? a.u < b.u : a.s != b.s ? a.s < b.s : a.i < b.i; });
    if (!t.empty() && t[0].u < F[2]) { pad[t[0].s][t[0].i] += F[2] - t[0].u; continue; }
    int m = t.size(); bool hit = false;
    for (int i = 0; i < m - 1 && !hit; i++) for (int j = i + 1; j < min(m, i + 3); j++) { int on, bk; clash(t[i], t[j], j == i + 1 && (j == m - 1 || (both && i == 0)), on, bk);
      if (on) { if (bk && bk < on) pad[t[i].s][t[i].i] += bk; else pad[t[j].s][t[j].i] += on; hit = true; break; } }
    if (!hit || it > 60) break; }
  return end; }
static double ride(double d) { const double top = 1.38, up = .0042, dn = .0050, m = top * top / 2 * (1 / up + 1 / dn); return d > m ? (d / top + top / 2 * (1 / up + 1 / dn)) / 60 : sqrt(2 * d * (1 / up + 1 / dn)) / 60; }
static double score(const Rows& rows) {
  static vector<Tap> taps[8]; static vector<R> rect[4]; static vector<int> at; at.resize(n); unsettled = 0; bool one = L == 1; int X0 = 0, X1 = 0;
  for (int l = 0; l < L; l++) { rect[l].clear(); bool up = l > 0, dn = l < L - 1; int F[3] = {up ? 8 : 0, dn ? 8 : 0, one ? 3 : 29}; if (up && dn) F[0] = F[1] = 18, F[2] = 41; if (fat) F[0] = up ? 10 : 0, F[1] = dn ? 10 : 0, F[2] = 33;
    for (int a = 0; a < arms; a++) { const vector<E>* r = &rows[(l * arms + a) * 2]; vector<Tap>& t = taps[l * arms + a]; int end = arm(r, F, one, t, at); if (a == 0 && !one) X0 = min(X0, -end); else X1 = max(X1, end);
      for (int s = 0; s < 2; s++) for (auto& e : r[s]) rect[l].push_back({s, a || one ? at[e.b] : -at[e.b] - bl[e.b].w, bl[e.b].w, bl[e.b].h});
      for (auto& q : t) rect[l].push_back({q.s, a || one ? q.u - 3 : -q.u - 3, LANE, -BAYH}); } }
  int y[4] = {0, 0, 0, 0}, y0 = 1 << 30, y1 = -(1 << 30);
  for (int l = 0; l + 1 < L; l++) { int gap = 70; for (auto& p : rect[l]) if (p.s == 1) { gap = max(gap, SOUTH + abs(p.h) + 20); for (auto& q : rect[l + 1]) if (q.s == 0 && p.x < q.x + q.w && q.x < p.x + p.w) gap = max(gap, NORTH + SOUTH + abs(p.h) + abs(q.h)); }
    for (auto& q : rect[l + 1]) if (q.s == 0) gap = max(gap, NORTH + abs(q.h) + 20); y[l + 1] = y[l] + gap + (gap & 1); }
  for (int l = 0; l < L; l++) for (auto& p : rect[l]) if (p.h > 0) { if (p.s) { y0 = min(y0, y[l] + SOUTH); y1 = max(y1, y[l] + SOUTH + p.h); } else { y0 = min(y0, y[l] - NORTH - p.h); y1 = max(y1, y[l] - NORTH); } }
  double area = double(X1 - X0) * (y1 - y0), way = 80, trunk = 0, sh = 0, q[2], sum[2] = {0, 0}; auto cut = [&](double* q) { return (q[0] * (W[1] - q[1]) + q[1] * (W[0] - q[0])) / (W[0] * W[1]); };
  for (int l = 0; l < L; l++) { for (int a = 0; a < arms; a++) { auto& t = taps[l * arms + a]; q[0] = q[1] = 0; double c = 0; int u1 = -1;
      for (int i = (int)t.size() - 1; i >= 0; i--) { if (u1 >= 0 && u1 - t[i].u >= NEAR - 10 && u1 - t[i].u < ZONE) sh += c; u1 = t[i].u; q[bl[t[i].b].kind] += bl[t[i].b].wt; c = cut(q); double d = t[i].u - (i ? t[i - 1].u : 0); trunk += d; way += d * c; }
      if (!one && u1 >= 0 && u1 < 52 + 4 * fat) sh += c; sum[0] += q[0]; sum[1] += q[1]; }
    if (l + 1 < L) { double d = y[l + 1] - y[l]; trunk += d; way += d * cut(sum); } }
  return w0 * log(area / g) + w1 * log(10 + ride(way)) + w2 * trunk / n / 100 + w3 * sh + 5. * unsettled; }
int main() {
  long steps; int seed; double hot; if (scanf("%d %d %d %d %ld %lf %lf %lf %lf %lf", &n, &L, &fat, &seed, &steps, &hot, &w0, &w1, &w2, &w3) != 10) return 1; arms = L == 1 ? 1 : 2; if (L != 2) fat = 0;
  bl.resize(n); for (auto& b : bl) { scanf("%d %d %d %lf", &b.kind, &b.w, &b.h, &b.wt); W[b.kind] += b.wt; g += double(b.w) * b.h; }
  mt19937 rnd(seed); auto U = [&] { return rnd() / 4294967296.0; }; auto I = [&](int k) { return (int)(rnd() % k); }; int S = L * arms * 2; Rows rows(S); vector<int> ord(n); for (int i = 0; i < n; i++) ord[i] = i; shuffle(ord.begin(), ord.end(), rnd);
  for (int i = 0; i < n; i++) rows[i % S].push_back({ord[i], I(2)}); Rows best = rows; double now = score(rows), top = now;
  for (long k = 0; k < steps; k++) { double f = 1 - double(k) / steps, T = hot * f * f + 1e-5, m = U(); int a = I(S), b = I(S), i = 0, j = 0; if (rows[a].empty()) continue; i = I(rows[a].size()); int kind = m < .15 ? 0 : m < .45 ? 1 : m < .9 ? 2 : 3; E e = rows[a][i];
    if (kind == 0) rows[a][i].near ^= 1;
    else if (kind == 1) { rows[a].erase(rows[a].begin() + i); j = I(rows[b].size() + 1); int old = e.near; if (U() < .5) e.near ^= 1; rows[b].insert(rows[b].begin() + j, e); e.near = old; }
    else if (kind == 2) { if (rows[b].empty()) continue; j = I(rows[b].size()); swap(rows[a][i], rows[b][j]); }
    else { if (a == b) continue; swap(rows[a], rows[b]); }
    bool empty = false; for (int x = 0; x < S; x += 2) empty |= rows[x].empty() && rows[x + 1].empty(); double v = empty ? 1e9 : score(rows);
    if (v < now || U() < exp((now - v) / T)) { now = v; if (v < top - 1e-9) { top = v; best = rows; } }
    else { if (kind == 0) rows[a][i].near ^= 1; else if (kind == 1) { rows[b].erase(rows[b].begin() + j); rows[a].insert(rows[a].begin() + i, e); } else if (kind == 2) swap(rows[a][i], rows[b][j]); else swap(rows[a], rows[b]); } }
  printf("%.9f\n", top); for (auto& r : best) { printf("%zu", r.size()); for (auto& e : r) printf(" %d %d", e.b, e.near); puts(""); } }
