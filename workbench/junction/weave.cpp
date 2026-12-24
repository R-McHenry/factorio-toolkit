// See weave.py. Routes are chains of steps; every place (piece, x, y) knows which routes lie over it.
// A raised train of rails must be held up: every rail within 11 tiles of a support or 9 of a ramp's top, either way along
// the track. Counted in units of about 2.3 tiles (4 for a support, 3 for a ramp); weave.py checks the exact rule.
#include <bits/stdc++.h>
using namespace std;
const int PH = 11, UP = 10;       // PH: 0 on the common start, 1-4 just left it, 5 on its own, 6-9 about to join, 10 on the common end
                                  // UP: 0 on the ground, 1-5 raised, 0-4 units from what holds it, 6-9 raised, 1-4 units not held yet
int N, O;
struct Move { int s, k, px, py, gx, gy, gh, gu; float len; };
struct Over { int k, x, y; };
int K, K0; vector<Move> mv[2][16]; vector<vector<Over>> ov; int rotk[4][64];   // kinds from K0 on are supports
int H; vector<uint16_t> occ, own, pil, rmp; vector<float> hist;  // routes lying over a place; laid exactly there; whose supports do; whose ramps do
inline int at(int k, int x, int y) { return (k * N + x + O) * N + y + O; }
struct Step { int s, k, x, y; };                          // s: 0 S, 1 L, 2 R, 3 a ramp, 4 a support on this joint
typedef vector<Step> Path;
int EX[4][3], LX[4][3];                                   // N E S W: ways in, ways out
uint16_t sameIn[16], sameOut[16], foe[16];
mt19937 rng; float bendy = 1, share = 0.85f, high = 0.3f; bool level = false;
int cnt(uint16_t m) { return __builtin_popcount(m); }
void put(int r, const Path& p) {
  for (auto& s : p) { own[at(s.k, s.x, s.y)] |= 1 << r; auto& z = s.s == 4 ? pil : occ;
    for (auto& o : ov[s.k]) { int x = s.x + o.x, y = s.y + o.y; if (abs(x) < O - 1 && abs(y) < O - 1) z[at(o.k, x, y)] |= 1 << r; if (s.s == 3) rmp[at(o.k, x, y)] |= 1 << r; } } }
void clearAll() { fill(occ.begin(), occ.end(), 0); fill(own.begin(), own.end(), 0); fill(pil.begin(), pil.end(), 0); fill(rmp.begin(), rmp.end(), 0); }
Path turned(const Path& p, int k) { Path q = p; for (auto& s : q) { int x = s.x - 1, y = s.y - 1; for (int i = 0; i < k; i++) { int t = -y; y = x; x = t; } s.x = x + 1; s.y = y + 1; s.k = rotk[k][s.k]; } return q; }
vector<float> D; vector<int> from; vector<int8_t> via; vector<int> mark, seen; int now = 0;
inline int node(int x, int y, int h, int u, int f) { return ((((x + O) * N + y + O) * 16 + h) * UP + u) * PH + f; }
int unitsOf(const Move& m) { return m.len < 3 ? 1 : 2; }
int bad(int r, int i, int s) {                            // how many routes a step (4 a support, 3 a ramp) would be in the way of
  uint16_t me = ~(1 << r); if (s == 4) return cnt((occ[i] | pil[i]) & me);
  return cnt(((s == 3 ? occ[i] : (occ[i] & foe[r]) | rmp[i]) & me & ~own[i]) | (occ[i] & foe[r])) + cnt(pil[i] & me); }
bool route(int r, float pen, Path& out, float noise) {
  int a = r / 4, b = r % 4; bool plain = level && (b - a + 4) % 4 == 2; now++; auto ahead = [&](int x, int y) { return hypotf(x - LX[b][0], y - LX[b][1]) * share; }; priority_queue<pair<float, int>, vector<pair<float, int>>, greater<pair<float, int>>> q;
  int s = node(EX[a][0], EX[a][1], EX[a][2], 0, 0); mark[s] = now; D[s] = 0; from[s] = -1; q.push({ahead(EX[a][0], EX[a][1]), s}); uniform_real_distribution<float> U(0, 1); int goal = -1;
  while (!q.empty()) {
    int n = q.top().second; if (seen[n] == now) { q.pop(); continue; } q.pop(); seen[n] = now; float d = D[n];
    int f = n % PH, u = n / PH % UP, h = n / PH / UP % 16, y = n / PH / UP / 16 % N - O, x = n / PH / UP / 16 / N - O;
    if (x == LX[b][0] && y == LX[b][1] && h == LX[b][2] && !u) { goal = n; break; }
    if (u > 1 && max(abs(x - 1), abs(y - 1)) <= H - 4) {                                            // a support here
      int i = at(K0 + h % 8, x, y); bool there = own[i] & (sameIn[r] | sameOut[r]); int c = there ? 0 : bad(r, i, 4); float e = d + (there ? 0.1f : 5.f + c * pen + hist[i] * (c ? 1 : 0.5f)); int t = node(x, y, h, 1, f);
      if (mark[t] != now || e < D[t]) { mark[t] = now; D[t] = e; from[t] = n; via[t] = 4; q.push({e + ahead(x, y), t}); } }
    for (auto& m : mv[u > 0][h]) {
      if (plain && (m.s == 1 || m.s == 2)) continue;
      int px = x + m.px, py = y + m.py, gx = x + m.gx, gy = y + m.gy; bool end = gx == LX[b][0] && gy == LX[b][1] && m.gh == LX[b][2] && !m.gu;
      if (!end && (abs(gx - 1) > H - 1 || abs(gy - 1) > H - 1)) continue;
      if (m.s == 3 && (end || from[n] < 0 || abs((h % 8 ? gy : gx) - 1) > H - 4)) continue;       // clear of the signals at the ports
      int v = 0;                                            // how it is held up after this piece
      if (u > 0 && m.s == 3) { if (u > 8) continue; }
      else if (m.s == 3) v = 2;
      else if (u > 0) { int w = unitsOf(m); if (u <= 5) v = u + w <= 5 ? u + w : 5 + w; else { v = u + w; if (v > 9) continue; } }
      int i = at(m.k, px, py); uint16_t o = occ[i], w = own[i]; uint16_t in = o & sameIn[r], ou = o & sameOut[r]; float c = m.len + (m.s == 1 || m.s == 2 ? bendy : 0) + (m.s == 3 ? 6.f : u ? m.len * high : 0);
      int foes = bad(r, i, m.s); bool wi = w & sameIn[r], wo = w & sameOut[r];
      auto tryit = [&](int g, int more, float k) {
        float e = d + c * k + (foes + more) * pen + (foes + more ? hist[i] : hist[i] * 0.5f) + noise * U(rng); int t = node(gx, gy, m.gh, v, g);
        if (mark[t] != now || e < D[t]) { mark[t] = now; D[t] = e; from[t] = n; via[t] = m.s; q.push({e + ahead(gx, gy), t}); } };
      if (f == 0 && wi) tryit(0, cnt(ou), share);
      if (f == 0 && !wi) tryit(in ? 1 : 5, cnt(ou), 1);
      if (f >= 1 && f <= 4) { if (!in) { if (ou && !wo) tryit(6, 0, 1); else if (!ou) tryit(5, 0, 1); } else if (f < 4 && !wi) tryit(f + 1, cnt(ou), 1); else tryit(5, cnt(in) + cnt(ou), 1); }
      if (f == 5) { if (wo) tryit(10, cnt(in), share); if (ou && !wo) tryit(6, cnt(in), 1); if (!ou) tryit(5, cnt(in), 1); }
      if (f >= 6 && f <= 9) { if (wo) tryit(10, cnt(in), share); else if (f < 9) tryit(f + 1, cnt(in), 1); }
      if (f == 10 && wo) tryit(10, cnt(in), share);
    }
  }
  if (goal < 0) return false;
  out.clear();
  for (int n = goal; from[n] >= 0; n = from[n]) {
    int p = from[n]; int u = p / PH % UP, h = p / PH / UP % 16, y = p / PH / UP / 16 % N - O, x = p / PH / UP / 16 / N - O;
    if (via[n] == 4) out.push_back({4, K0 + h % 8, x, y}); else for (auto& m : mv[u > 0][h]) if (m.s == via[n]) out.push_back({m.s, m.k, x + m.px, y + m.py}); }
  reverse(out.begin(), out.end()); return true;
}
Path bare(const Path& p) { Path q; for (auto& s : p) if (s.s != 4) q.push_back(s); return q; }
double worth(const vector<Path>& R, const vector<bool>& have) {      // track laid, and half the way driven
  double cost = 0; set<tuple<int, int, int>> z;
  for (int t = 0; t < 16; t++) if (have[t]) for (auto& s : R[t]) { float L = s.s == 3 ? 22 : s.s == 4 ? 0 : 4; cost += L * 0.5; if (z.insert({s.k, s.x, s.y}).second) cost += s.s == 3 ? 40 : s.s == 4 ? 10 : 4; }
  return cost; }
int main(int c, char** v) {
  ifstream f(v[1]); map<string, double> A; for (int i = 2; i < c; i++) { string w = v[i]; auto e = w.find('='); A[w.substr(0, e)] = atof(w.c_str() + e + 1); }
  auto arg = [&](const char* n, double d) { return A.count(n) ? A[n] : d; };
  H = arg("half", 45); int sym = arg("sym", 2), seed = arg("seed", 1), seeds = arg("seeds", 1), rounds = arg("rounds", 50); bendy = arg("bendy", 1); share = arg("share", 0.85); high = arg("high", 0.3); level = arg("level", 1);
  N = 2 * H + 20; O = N / 2 - 1; int M, V; f >> K >> K0 >> M >> V; for (int i = 0; i < M; i++) { int u, h; Move m; f >> u >> h >> m.s >> m.k >> m.px >> m.py >> m.gx >> m.gy >> m.gh >> m.gu >> m.len; mv[u][h].push_back(m); }
  ov.resize(K); for (int i = 0; i < V; i++) { int k; Over o; f >> k >> o.k >> o.x >> o.y; ov[k].push_back(o); }
  for (int k = 0; k < 4; k++) for (int i = 0; i < K; i++) f >> rotk[k][i];
  int e[4][3] = {{-1, 1 - H, 8}, {1 + H, -1, 12}, {3, 1 + H, 0}, {1 - H, 3, 4}}, l[4][3] = {{3, 1 - H, 0}, {1 + H, 3, 4}, {-1, 1 + H, 8}, {1 - H, -1, 12}};
  memcpy(EX, e, sizeof e); memcpy(LX, l, sizeof l);
  for (int r = 0; r < 16; r++) { sameIn[r] = sameOut[r] = foe[r] = 0; for (int t = 0; t < 16; t++) if (t != r && t / 4 != t % 4) (t / 4 == r / 4 ? sameIn[r] : t % 4 == r % 4 ? sameOut[r] : foe[r]) |= 1 << t; }
  int tie = arg("tie", 0);                                  // 1: neighbouring left turns may lie over each other; 2: left turns over anything
  for (int r = 0; r < 16; r++) for (int t = 0; t < 16; t++) { int a = (r % 4 - r / 4 + 4) % 4, b = (t % 4 - t / 4 + 4) % 4; if (tie && a == 1 && b == 1 || tie > 1 && (a == 1 || b == 1) && a && b) foe[r] &= ~(1 << t); }
  size_t P = (size_t)K * N * N; occ.resize(P); own.resize(P); pil.resize(P); rmp.resize(P); hist.resize(P); size_t S = (size_t)N * N * 16 * UP * PH; D.resize(S); from.resize(S); via.resize(S); mark.assign(S, 0); seen.assign(S, 0);
  const char* nm = "NESW"; int turnBy = 4 / sym;           // copies are a quarter (sym 4) or a half turn (sym 2) apart
  vector<int> base; for (int a = 0; a < 4; a++) if ((a + 4 - 2) % 4 < turnBy) for (int t = 1; t < 4; t++) base.push_back(a * 4 + (a + t) % 4);
  for (int sd = seed; sd < seed + seeds; sd++) {
    rng.seed(sd); fill(hist.begin(), hist.end(), 0); vector<Path> R(16), Best; vector<bool> have(16, false); float pen = 6; bool ok = false; int it, left = 0, best = 999, stop = 1 << 30; double low = 1e18;
    for (it = 0; it < rounds + 12 && it < stop; it++) {
      bool polish = stop < 1 << 30; if (it == rounds && !polish) break;
      shuffle(base.begin(), base.end(), rng);
      if (it == 0) stable_sort(base.begin(), base.end(), [](int a, int b) { return ((a % 4 - a / 4 + 4) % 4 == 2) > ((b % 4 - b / 4 + 4) % 4 == 2); });
      for (int r : base) {
        vector<int> mine; for (int k = 0; k < sym; k++) { int t = k * turnBy; mine.push_back((r / 4 + t) % 4 * 4 + (r % 4 + t) % 4); }
        clearAll(); for (int t = 0; t < 16; t++) if (have[t] && find(mine.begin(), mine.end(), t) == mine.end()) put(t, R[t]);
        Path p; if (!route(r, polish ? 400.f : pen, p, polish ? 0.02f : it < rounds * 3 / 4 ? 0.3f : 0.05f)) { printf("no way for %c%c\n", nm[r / 4], nm[r % 4]); return 0; }
        for (int k = 0; k < sym; k++) { R[mine[k]] = turned(p, k * turnBy); have[mine[k]] = true; }
      }
      // what is wanted twice costs more from now on
      clearAll(); for (int t = 0; t < 16; t++) if (have[t]) put(t, R[t]); left = 0;
      for (int t = 0; t < 16; t++) if (have[t]) {
        for (auto& s : R[t]) { int i = at(s.k, s.x, s.y); int b = s.s == 4 && (own[i] & (sameIn[t] | sameOut[t])) ? 0 : bad(t, i, s.s); if (b) { left += b; hist[i] += 2.0f * b; } }
        Path p = bare(R[t]);                              // a route that meets one it shares a port with again after they split
        for (int o = 0; o < 16; o++) if (o != t && have[o] && (o / 4 == t / 4 || o % 4 == t % 4)) {
          auto a = p, b = bare(R[o]); if (o / 4 != t / 4) { reverse(a.begin(), a.end()); reverse(b.begin(), b.end()); }
          size_t n = 0; while (n < a.size() && n < b.size() && a[n].k == b[n].k && a[n].x == b[n].x && a[n].y == b[n].y) n++;
          set<tuple<int, int, int>> z; for (size_t i = n + 5; i < b.size(); i++) for (auto& w : ov[b[i].k]) z.insert({w.k, b[i].x + w.x, b[i].y + w.y});
          for (size_t i = n; i < a.size(); i++) if (z.count({a[i].k, a[i].x, a[i].y})) { left++; hist[at(a[i].k, a[i].x, a[i].y)] += 2; }
        }
      }
      best = min(best, left);
      if (!left) {                                         // clean: from here on only shorter ways, with nothing remembered
        double cost = worth(R, have); if (cost < low) low = cost, Best = R;
        if (!ok) { ok = true; stop = it + 12; fill(hist.begin(), hist.end(), 0); }
      }
      pen = min(pen * 1.15f, 400.f);
    }
    if (ok) { for (int t = 0; t < 16; t++) if (have[t]) { printf("R %c%c ", nm[t / 4], nm[t % 4]); for (auto& s : Best[t]) putchar("SLRUP"[s.s]); puts(""); } printf("OK %d %g round %d\n", sd, low, it); fflush(stdout); }
    else printf("no seed %d: %d left, best %d\n", sd, left, best), fflush(stdout);
  }
}
