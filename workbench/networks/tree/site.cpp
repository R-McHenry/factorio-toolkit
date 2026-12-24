// The annealing of siteplan.py with the same score, much faster.
// in: n lines fat seed steps hot W0 W1 W2 X0 xmin xmax / ys... / sites: x y kind weight line side(0 N,1 S) branchx / nlakes / lakes: x0 y0 x1 y1
// out: "none", or best cost, X0, ys, then line side x for each site
#include <cstdio>
#include <cmath>
#include <vector>
#include <random>
#include <algorithm>
#include <cstdlib>
using namespace std;
const int NEAR = 26, ZONE = 50; struct St { int x, y, kind; double wt; }; struct At { int l, s, x; }; struct Lake { int a, b, c, d; };
int n, L, fat; vector<St> st; vector<Lake> lk; double W[2], w0, w1, w2; struct Pl { vector<At> at; vector<int> ys; int X0; };
static int fl(int a) { return a >= 0 ? a / 2 : -((-a + 1) / 2); } static int cei(int a) { return -fl(-a); }                   // halves, down and up
static int need(const Pl& P, int i) { const St& s = st[i]; const At& a = P.at[i]; int yc = P.ys[a.l] + 1;
  if (a.s == 0) { if (abs(a.x + 2 - s.x) > 48) return -1; int m = max(12, cei(yc - 14 - s.y - 48)); return abs(yc - 14 - 2 * m - s.y) <= 48 ? m : -1; }
  if (abs(a.x - 2 - s.x) > 48) return -1; int m = max(12, cei(s.y - 48 - yc - 14)); return abs(yc + 14 + 2 * m - s.y) <= 48 ? m : -1; }
static double wet(int x0, int y0, int x1, int y1) { double w = 0; for (auto& q : lk) if (x0 < q.c && q.a < x1 && y0 < q.d && q.b < y1) w += max(0, min(x1, q.c) - max(x0, q.a)) + max(0, min(y1, q.d) - max(y0, q.b)); return w; }
struct T { int u, s, i; }; static void clash(const T& p, const T& q, bool last, int& on, int& bk) {
  int d = q.u - p.u; on = bk = 0; if (p.s == q.s) { on = max(0, NEAR - d); return; } if (last && d == 0) return;
  if (st[p.i].kind == st[q.i].kind) { if ((d >= 4 && d <= 8) || d >= 16) return; if (d < 4) { on = 4 - d; bk = d + 4; } else { on = 16 - d; bk = d - 8; } return; }
  if (d < NEAR) { on = NEAR - d; bk = last ? d : 0; } }
static double ride(double d) { const double top = 1.38, up = .0042, dn = .0050, m = top * top / 2 * (1 / up + 1 / dn); return d > m ? (d / top + top / 2 * (1 / up + 1 / dn)) / 60 : sqrt(2 * d * (1 / up + 1 / dn)) / 60; }
static double score(const Pl& P, double& bad) {
  struct Bay { int x, y0, y1, l; }; static vector<Bay> by; static vector<T> row[4], part; by.clear(); for (int l = 0; l < L; l++) row[l].clear(); bad = 0; double sh = 0, track = 0, way = 80; bool lakes = !lk.empty();
  int lo[4], hi[4]; for (int l = 0; l < L; l++) lo[l] = 1 << 28, hi[l] = -(1 << 28);
  for (int i = 0; i < n; i++) { const At& a = P.at[i]; int m = need(P, i); if (m < 0) { bad += 20 + max(0, abs(a.x - st[i].x) - 46) + max(0, abs(P.ys[a.l] - st[i].y) - 40) / 4.; m = 12; }
    int yc = P.ys[a.l] + 1, y0 = a.s == 0 ? yc - 18 - 2 * m : yc, y1 = a.s == 0 ? yc : yc + 18 + 2 * m; row[a.l].push_back({a.x, a.s, i}); by.push_back({a.x, y0, y1, a.l}); track += 2 * m + 77; lo[a.l] = min(lo[a.l], a.x); hi[a.l] = max(hi[a.l], a.x);
    if (lakes) { double w = wet(a.x - 5, y0, a.x + 5, y1) + wet(a.x - 10, yc - 14, a.x + 10, yc + 14); if (w) bad += 10 + w; } }
  for (int l = 0; l < L; l++) if (lo[l] > hi[l]) lo[l] = hi[l] = P.X0;
  for (auto& b : by) for (int l = 0; l < L; l++) if (l != b.l && b.y0 < P.ys[l] + 9 && b.y1 > P.ys[l] - 7 && min(lo[l], P.X0) - 14 < b.x && b.x < max(hi[l], P.X0) + 14) bad += 20 + min(b.y1 - P.ys[l], P.ys[l] - b.y0);
  sort(by.begin(), by.end(), [](const Bay& a, const Bay& b) { return a.x < b.x; });
  for (int i = 0; i < n; i++) for (int m = i + 1; m < n && by[m].x - by[i].x < 6; m++) if (by[m].l != by[i].l && by[m].y0 < by[i].y1 + 2 && by[i].y0 < by[m].y1 + 2) bad += 10 + 6 - by[m].x + by[i].x;
  int mid = P.X0 + 1, first = L == 1 ? 0 : fat ? 33 : 29; double sum[2] = {0, 0}; auto cut = [&](double* q) { return (q[0] * (W[1] - q[1]) + q[1] * (W[0] - q[0])) / (W[0] * W[1]); };
  for (int l = 0; l < L; l++) { auto& r = row[l]; auto lt = [](const T& a, const T& b) { return a.u != b.u ? a.u < b.u : a.s != b.s ? a.s < b.s : a.i < b.i; }; sort(r.begin(), r.end(), lt); int f = L < 3 || l == 0 || l == L - 1 ? first : 37, e0 = mid, e1 = mid;
    for (int a = 0; a < (L > 1 ? 2 : 1); a++) { part.clear(); if (L == 1) part = r; else if (a == 0) { for (int i = (int)r.size() - 1; i >= 0; i--) if (r[i].u < mid) part.push_back({mid - r[i].u, r[i].s, r[i].i}); } else for (auto& t : r) if (t.u >= mid) part.push_back({t.u - mid, t.s, t.i});
      int m = part.size(); for (int i = 0; i < m; i++) for (int j = i + 1; j < min(m, i + 4); j++) { int on, bk; clash(part[i], part[j], j == i + 1 && (j == m - 1 || (L == 1 && i == 0)), on, bk); if (on) bad += 2 + min(on, bk ? bk : on); }
      if (!m) continue; if (L > 1 && part[0].u < f) bad += 5 + f - part[0].u; double q[2] = {0, 0};
      for (int i = m - 1; i >= 0; i--) { int u = part[i].u; q[st[part[i].i].kind] += st[part[i].i].wt; int d = i ? u - part[i - 1].u : L > 1 ? u : 0; double c = cut(q); way += d * c; int room = d - (i ? 0 : f - 26); if ((i && d >= NEAR - 10 && d < ZONE) || (!i && L > 1 && room < ZONE)) sh += c; }
      sum[0] += q[0]; sum[1] += q[1]; int far = part[m - 1].u; track += 2 * (far - (L == 1 ? part[0].u : 0)); if (L == 1) e0 = part[0].u, e1 = far; else if (a) e1 = mid + far; else e0 = mid - far; }
    int yc = P.ys[l] + 1; if (lakes) { double w = wet(e0 - 4, yc - 4, e1 + 4, yc + 4); if (w) bad += 10 + w; } if (r.empty()) bad += 200;
    if (l + 1 < L) { double d = P.ys[l + 1] - P.ys[l]; way += d * cut(sum); track += (fat ? 4 : 2) * d; if (d < 90) bad += 90 - d; if (lakes) { double w = wet(mid - 9, P.ys[l], mid + 9, P.ys[l + 1]); if (w) bad += 10 + w; } } }
  return w0 * log(10 + ride(way)) + w1 * track / n / 100 + w2 * sh; }
int main() {
  int seed, xa, xb; long steps; double hot; Pl P; if (scanf("%d %d %d %d %ld %lf %lf %lf %lf %d %d %d", &n, &L, &fat, &seed, &steps, &hot, &w0, &w1, &w2, &P.X0, &xa, &xb) != 12) return 1;
  P.ys.resize(L); for (int& y : P.ys) scanf("%d", &y); st.resize(n); P.at.resize(n); for (int i = 0; i < n; i++) { scanf("%d %d %d %lf %d %d %d", &st[i].x, &st[i].y, &st[i].kind, &st[i].wt, &P.at[i].l, &P.at[i].s, &P.at[i].x); W[st[i].kind] += st[i].wt; }
  int k; scanf("%d", &k); lk.resize(k); for (auto& q : lk) scanf("%d %d %d %d", &q.a, &q.b, &q.c, &q.d);
  mt19937 rnd(seed); auto U = [&] { return rnd() / 4294967296.0; }; auto I = [&](int m) { return (int)(rnd() % m); }; const int S1[] = {1, 1, 2, 3, 5, 8, 13, 20}, S2[] = {1, 2, 4, 8, 16, 32}, S3[] = {-26, -8, -6, -4, 0, 4, 6, 8, 26};
  double bad, c = score(P, bad), now = c + bad * .02; Pl best; double top = 1e18, bb = bad, cc = c;
  for (long t = 0; t < steps; t++) { double f = 1 - double(t) / steps, Te = hot * f * f + 1e-5, m = U(), heavy = .003 + .05 * t / steps; static Pl old; old = P;
    if (m < .85) { int i = I(n); At& a = P.at[i]; if (m < .5) a.x += 2 * (I(2) ? 1 : -1) * S1[I(8)]; else if (m < .6) a.s ^= 1; else if (m < .68) { a.l = I(L); a.s = I(2); } else { const At& b = old.at[I(n)]; a = {b.l, b.s ^ 1, b.x + S3[I(9)]}; } }
    else if (m < .93) P.ys[I(L)] += 2 * (I(2) ? 1 : -1) * S2[I(5)]; else if (m < .97) P.X0 += 2 * (I(2) ? 1 : -1) * S2[I(6)];
    else { int l = I(L), d = 2 * (I(2) ? 1 : -1) * S2[I(4)]; double x = xa + U() * (xb - xa); bool right = I(2); for (auto& a : P.at) if (a.l == l && (a.x > x) == right) a.x += d; }
    if (!is_sorted(P.ys.begin(), P.ys.end())) { P = old; continue; }
    c = score(P, bad); double v = c + bad * heavy; now = cc + bb * heavy;                  // what stands, weighed as the new one is
    if (v < now || U() < exp((now - v) / Te)) { bb = bad; cc = c; if (bad == 0 && c < top) { top = c; best = P; } } else P = old; }
  if (top > 1e17) { puts("none"); return 0; } printf("%.9f %d", top, best.X0); for (int y : best.ys) printf(" %d", y); puts(""); for (auto& a : best.at) printf("%d %d %d\n", a.l, a.s, a.x); }
