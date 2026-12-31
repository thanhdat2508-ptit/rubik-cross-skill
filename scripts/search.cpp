#include <algorithm>
#include <array>
#include <cassert>
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
// Each oriented cubie has 24 states. For a corner the third face is
// the cross product of its first two sticker normals.
using namespace std;
const string names = "URFDLB", colors = "WRGYOB";
enum Face { U, R, F, D, L, B };

int cr(int a, int b) {
  assert(a % 3 != b % 3);
  int third = 3 - a % 3 - b % 3;
  if (((a % 3 + 1) % 3 == b % 3) ^ (a >= 3) ^ (b >= 3))
    third += 3;
  return third;
}
int cw(int f, int v) { return f % 3 == v % 3 ? v : cr(v, f); }
int id[6][6], f1[24], f2[24];
using Byte = unsigned char;
int em[24][18], cm[24][18];
using Rot = array<int, 6>;
Rot ori(string rotation) {
  Rot r = {U, R, F, D, L, B};
  for (char c : rotation)
    if (c != '-')
      for (int &f : r)
        f = cw(c == 'x' ? R : c == 'y' ? U : F, f);
  return r;
}
Rot orient[6];
const string initials[] = {"xx", "z", "xxx", "", "zzz", "x"};

const int side[] = {F, R, B, L};
constexpr int moves = 18;
const int N = 24 * 24 * 24 * 24;
int ec[4], pe[4], pc[4];
int (*crossmove)[18] = new int[N][18];
int quad(int a, int b, int c, int d) {
  return ((a * 24 + b) * 24 + c) * 24 + d;
}
// Exact projected distances for four cross edges, two cross edges plus
// one F2L slot, or two slots. Each is an admissible lower bound.
struct Table {
  vector<Byte> distance = vector<Byte>(N, 255);
  void build(int root, bool pairs = false, bool allEdge = false) {
    vector<int> q;
    q.reserve(N);
    distance[root] = 0;
    q.push_back(root);
    for (int i = 0; i < (int)q.size(); ++i) {
      int x = q[i], a = x / 13824, b = x / 576 % 24, c = x / 24 % 24,
          d = x % 24;
      for (int j = 0; j < moves; j++) {
        int k = allEdge ? crossmove[x][j]
                        : quad(em[a][j], (pairs ? cm : em)[b][j], em[c][j],
                               cm[d][j]);
        if (distance[k] == 255) {
          distance[k] = distance[x] + 1;
          q.push_back(k);
        }
      }
    }
  }
  Byte operator[](int k) const { return distance[k]; }
} crossT, slotT[4], doubleT[4][4];
void initialize() {
  int t = 0;
  for (int i = 0; i < 6; i++)
    for (int j = 0; j < 6; j++)
      if (i % 3 != j % 3) {
        id[i][j] = t;
        f1[t] = i;
        f2[t++] = j;
      }
  for (int i = 0; i < 24; i++) {
    int a = f1[i], b = f2[i], c = cr(a, b);
    for (int f = 0; f < 6; f++) {
      int x = a, y = b;
      for (int k = 0; k < 3; k++) {
        x = cw(f, x);
        y = cw(f, y);
        em[i][f * 3 + k] = (a == f || b == f) ? id[x][y] : i;
        cm[i][f * 3 + k] = (a == f || b == f || c == f) ? id[x][y] : i;
      }
    }
  }
  for (int i = 0; i < 4; i++) {
    int a = side[i], b = side[(i + 1) % 4];
    ec[i] = id[D][a];
    pe[i] = id[a][b];
    pc[i] = id[D][b];
    assert(cr(D, b) == a);
  }
  for (int k = 0; k < N; k++) {
    int a = k / 13824, b = k / 576 % 24, c = k / 24 % 24, d = k % 24;
    for (int j = 0; j < moves; j++)
      crossmove[k][j] = quad(em[a][j], em[b][j], em[c][j], em[d][j]);
  }
  crossT.build(quad(ec[0], ec[1], ec[2], ec[3]), false, true);
  for (int i = 0; i < 4; i++) {
    slotT[i].build(quad(ec[i], ec[(i + 1) % 4], pe[i], pc[i]));
    for (int j = i + 1; j < 4; j++)
      doubleT[i][j].build(quad(pe[i], pc[i], pe[j], pc[j]), true);
  }
  for (int i = 0; i < 6; i++) {
    orient[i] = ori(initials[i]);
    assert(orient[i][i] == D);
  }
}
struct State {
  int cross, edge[4], corner[4], xc[4];
  State move(int m) const {
    State t;
    t.cross = crossmove[cross][m];
    for (int i = 0; i < 4; i++) {
      t.edge[i] = em[edge[i]][m];
      t.corner[i] = cm[corner[i]][m];
      t.xc[i] = em[xc[i]][m];
    }
    return t;
  }
  int pairs() const {
    int x = 0;
    for (int i = 0; i < 4; i++)
      if (edge[i] == pe[i] && corner[i] == pc[i])
        x |= 1 << i;
    return x;
  }
};
State scrambled(int d, string scr) {
  State t;
  for (int i = 0; i < 4; i++) {
    t.xc[i] = ec[i];
    t.edge[i] = pe[i];
    t.corner[i] = pc[i];
  }
  t.cross = quad(ec[0], ec[1], ec[2], ec[3]);
  istringstream ss(scr);
  string v;
  while (ss >> v)
    t = t.move(3 * orient[d][names.find(v[0])] + (v.size() == 1 ? 0
                                                  : v[1] == '2' ? 1
                                                                : 2));
  return t;
}

// Search relative to centers. r is L plus a pitch of the reference frame.
// Each bit represents one of four yaws and four pitches. Start with all
// allowed grips and finish with the cross on the bottom (pitch zero).
constexpr unsigned DOWN = 0x1111;
unsigned outer[6], wide[6], pitchMove[3][65536];
int faceMap[16][6];
bool allowWide;
int path[32], dep, require, face, answer, limit;
long long nodes;
constexpr long long NODE_LIMIT = 90000000;
int count(int x) { return __builtin_popcount(x); }
void mapTurns() {
  for (int h = 0; h < 16; h++) {
    auto map = ori(string(h / 4, 'y') + string(h % 4, 'x'));
    for (int f = 0; f < 6; f++) {
      faceMap[h][f] = map[f];
      if (map[f] != B)
        outer[f] |= 1u << h;
      if (map[f] == L && allowWide)
        wide[f] |= 1u << h;
    }
  }
  for (int t = 0; t < 3; t++)
    for (int m = 1; m < 65536; m++) {
      int h = __builtin_ctz(m);
      pitchMove[t][m] =
          pitchMove[t][m & (m - 1)] | (1u << ((h & ~3) | ((h + t + 1) & 3)));
    }
}
// Recover actual hand turns only for paths that solve the required pieces.
const string physical = "URFDLr";
int executed[32];
void recover(int i, int start, int h) {
  if (answer >= limit)
    return;
  if (i == dep) {
    if (h % 4)
      return;
    answer++;
    cout << colors[face] << " " << require << " " << dep << " " << start / 4
         << " " << start % 4;
    for (int k = 0; k < dep; k++)
      cout << " " << physical[executed[k] / 3]
           << array<string, 3>{"", "2", "'"}[executed[k] % 3];
    cout << "\n";
    return;
  }
  int f = path[i] / 3, t = path[i] % 3, k = faceMap[h][f];
  if (k == B)
    return;
  bool second = i && path[i - 1] / 3 == f;
  bool first = i + 1 < dep && path[i + 1] / 3 == f;
  if (!second && (!first || k == L)) {
    executed[i] = 3 * k + t;
    recover(i + 1, start, h);
  }
  if (k == L && allowWide && !first) {
    executed[i] = 15 + t;
    recover(i + 1, start, (h & ~3) | ((h + t + 1) & 3));
  }
}
// If the direct triple search reaches its node cap, extend a small set of
// double-cross paths. Such candidates are always marked as unproven.
struct Prefix {
  State state;
  vector<int> turns;
  unsigned frames;
};
vector<Prefix> prefixes;
bool collect = false;
void search(const State &s, int left, int last, int possible, unsigned frames,
            unsigned repeat) {
  if (answer >= limit || nodes >= NODE_LIMIT)
    return;
  nodes++;
  if (!left) {
    if (!(frames & DOWN) || count(s.pairs()) < require)
      return;
    if (collect) {
      prefixes.push_back({s, vector<int>(path, path + dep), frames & DOWN});
      ++answer;
      return;
    }
    for (int p = 0; p < (allowWide ? 4 : 1); p++)
      for (int y = 0; y < 4; y++)
        if (frames & (1u << (4 * y)))
          recover(0, 4 * y + p, 4 * y + p);
    return;
  }
  if (require) {
    for (int i = 0; i < 4; i++)
      if ((possible >> i) & 1)
        if (slotT[i][quad(s.xc[i], s.xc[(i + 1) % 4], s.edge[i], s.corner[i])] >
            left)
          possible ^= 1 << i;
    if (count(possible) < require)
      return;
    if (require >= 2) {
      // A surviving slot must have enough compatible partners.
      int links[4] = {};
      for (int i = 0; i < 3; i++)
        if (possible >> i & 1)
          for (int j = i + 1; j < 4; j++)
            if (possible >> j & 1) {
              if (doubleT[i][j][quad(s.edge[i], s.corner[i], s.edge[j],
                                     s.corner[j])] <= left) {
                links[i] |= 1 << j;
                links[j] |= 1 << i;
              }
            }
      for (int i = 0; i < 4; i++)
        if (count(links[i]) < require - 1)
          possible &= ~(1 << i);
      if (count(possible) < require)
        return;
    }
  }

  // Opposite faces commute. When two turns map to the same relative
  // face, only an L followed by r can require both. Keep that case.
  for (int f = 0; f < 6; f++) {
    if (last == f + 3)
      continue;
    unsigned keep = last == f ? 0 : frames & outer[f];
    unsigned change = last == f ? repeat : frames & wide[f];
    if (!(keep | change))
      continue;
    for (int t = 0; t < 3; t++) {
      int m = 3 * f + t;
      if (crossT[crossmove[s.cross][m]] >= left)
        continue;
      unsigned next = keep | pitchMove[t][change];
      if (left == 1 && !(next & DOWN))
        continue;
      path[dep - left] = m;
      search(s.move(m), left - 1, f, possible, next, last == f ? 0 : change);
    }
  }
}

void extendTriple(const State &s) {
  prefixes.clear();
  collect = true;
  require = 2;
  limit = 36;
  answer = 0;
  nodes = 0;
  for (dep = crossT[s.cross]; dep <= 12 && !answer && nodes < NODE_LIMIT; dep++)
    search(s, dep, -1, 15, allowWide ? 65535 : DOWN, 0);
  collect = false;
  require = 3;
  answer = 0;
  nodes = 0;
  limit = 96;
  for (int suffix = 1; suffix <= 10 && !answer && nodes < 15000000; suffix++) {
    for (const auto &pref : prefixes) {
      copy(pref.turns.begin(), pref.turns.end(), path);
      dep = static_cast<int>(pref.turns.size()) + suffix;
      search(pref.state, suffix, -1, 15, pref.frames, 0);
      if (nodes >= 15000000 || answer >= limit)
        break;
    }
  }
}

int main(int argc, char **argv) {
  if (argc != 6)
    return 2;
  string scramble = argv[1], colorsWanted = argv[2], goals = argv[3];
  int turnCount = atoi(argv[4]);
  int extra = atoi(argv[5]);
  if ((turnCount != 5 && turnCount != 6) || extra < 0 || extra > 2)
    return 2;
  istringstream ss(scramble);
  string token;
  while (ss >> token)
    if (token.size() > 2 || names.find(token.front()) == string::npos ||
        (token.size() == 2 && token[1] != '\'' && token[1] != '2'))
      return 2;
  initialize();
  allowWide = turnCount == 6;
  mapTurns();
  for (int f : {int(U), int(D)}) {
    face = f;
    if (colorsWanted.find(colors[face]) == string::npos)
      continue;
    State s = scrambled(face, scramble);
    for (char g : goals) {
      require = g - '0';
      if (require < 0 || require > 3)
        return 2;
      int best = -1, bound = 13;
      for (dep = crossT[s.cross]; dep <= bound; dep++) {
        nodes = 0;
        answer = 0;
        limit = best < 0 ? 1200 : 400;
        search(s, dep, -1, 15, allowWide ? 65535 : DOWN, 0);
        int found = answer;
        if (found && best < 0) {
          best = dep;
          bound = best == 0
                      ? 0
                      : min(bound,
                            best + int(extra > 0 && (require != 3 ||
                                                     extra == 2 || best < 12)));
        }
        if (nodes >= NODE_LIMIT)
          break;
      }
      if (best < 0) {
        cout << "LIMIT " << colors[face] << " " << require << " "
             << min(dep, 13) << "\n";
        if (require == 3 && extra > 0)
          extendTriple(s);
      }
    }
  }
}
