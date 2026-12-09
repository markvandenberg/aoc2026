#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 9: Peaceful Parlor
"""

DIRS = {'up': (-1, 0), 'down': (1, 0), 'left': (0, -1), 'right': (0, 1)}
OPP = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}
ALL_DIRS = ['up', 'down', 'left', 'right']
TILE_DIRS = {
    '|': {'up', 'down'},
    '-': {'left', 'right'},
    'F': {'down', 'right'},
    '7': {'down', 'left'},
    'L': {'up', 'right'},
    'J': {'up', 'left'},
}
PRINT_TIME = {'|': 2, '-': 3, 'F': 5, '7': 7, 'L': 11, 'J': 13}

EXAMPLES = [
    ("...#..\n......\nF...F.\nL..7..\n......\n...#..", 290521),
    ("F-7\n|#|\nL-J", 50104),
    (
        "..........\n"
        ".|.F..|...\n"
        "..|....-..\n"
        "...L.F-..J\n"
        "L...#...-.\n"
        ".....-...|\n"
        "..7#L..|..\n"
        "|.........\n"
        "..||..-.-.\n"
        "..........",
        1853455,
    ),
]


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def parse_input(data):
    return [list(line) for line in data.split('\n') if line]


def total_print_time(grid):
    rows = len(grid)
    cols = len(grid[0])
    state = {}
    must = {}
    must_not = {}
    for r in range(rows):
        for c in range(cols):
            tile = grid[r][c]
            if tile == '#':
                continue
            if tile in TILE_DIRS:
                state[(r, c)] = set(TILE_DIRS[tile])
            else:
                must[(r, c)] = set()
                must_not[(r, c)] = set()

    def neighbor(pos, d):
        r, c = pos
        dr, dc = DIRS[d]
        return (r + dr, c + dc)

    def in_board(pos):
        r, c = pos
        return 0 <= r < rows and 0 <= c < cols

    changed = True
    while changed:
        changed = False
        for pos, dirs in list(state.items()):
            for d in ALL_DIRS:
                q = neighbor(pos, d)
                if not in_board(q) or grid[q[0]][q[1]] == '#':
                    continue
                if d in dirs:
                    if q in must and OPP[d] not in must[q]:
                        must[q].add(OPP[d])
                        changed = True
                else:
                    if q in must_not and OPP[d] not in must_not[q]:
                        must_not[q].add(OPP[d])
                        changed = True
        for pos in list(must.keys()):
            if pos in state:
                continue
            allowed = set()
            for d in ALL_DIRS:
                q = neighbor(pos, d)
                if not in_board(q) or grid[q[0]][q[1]] == '#':
                    continue
                if d not in must_not[pos]:
                    allowed.add(d)
            if len(must[pos]) >= 2:
                dirs = set(must[pos])
            elif len(allowed) == 2:
                dirs = allowed
            else:
                continue
            if len(dirs) != 2:
                continue
            state[pos] = dirs
            del must[pos]
            must_not.pop(pos, None)
            changed = True

    total = 0
    for (r, c), dirs in state.items():
        tile = next(t for t, ds in TILE_DIRS.items() if ds == dirs)
        factor = 1 + r + 1000 * c
        total += PRINT_TIME[tile] * factor
    return total


def part1(data):
    return total_print_time(parse_input(data))


TILE_DIRS_I = {'|': 3, '-': 12, 'F': 10, '7': 6, 'L': 9, 'J': 5}
TILE_OF_DIRS_I = {v: k for k, v in TILE_DIRS_I.items()}
DR = [-1, 1, 0, 0]
DC = [0, 0, -1, 1]
OPP_ARR = [1, 0, 3, 2]


class LoopSolver:
    """Deduce every damaged trace so all traces form a single closed loop.

    DFS over undecided cells with constraint propagation, union-find cycle
    pruning, a component-count prune, and merge-preferring value ordering.
    """

    UNDEC = -1
    PAIRS = [3, 5, 6, 9, 10, 12]

    def __init__(self, grid, seed=0):
        import random
        self.rng = random.Random(seed)
        self.rows = len(grid)
        self.cols = len(grid[0])
        R, C = self.rows, self.cols
        self.C = C
        N = R * C
        self.trace = [False] * N
        self.dirs = [self.UNDEC] * N
        self.must = [0] * N
        self.must_not = [0] * N
        self.nb4 = [None] * N
        for r in range(R):
            for c in range(C):
                t = grid[r][c]
                i = r * C + c
                if t == '#':
                    self.dirs[i] = -2
                    continue
                self.trace[i] = True
                self.nb4[i] = [
                    (r - 1) * C + c if r > 0 else -1,
                    (r + 1) * C + c if r < R - 1 else -1,
                    r * C + (c - 1) if c > 0 else -1,
                    r * C + (c + 1) if c < C - 1 else -1,
                ]
                if t in TILE_DIRS_I:
                    self.dirs[i] = TILE_DIRS_I[t]
        self.total = sum(self.trace)
        self.undecided = {i for i in range(N) if self.trace[i] and self.dirs[i] == self.UNDEC}
        self.parent = list(range(N))
        self.size = [1] * N
        self.uf_hist = []
        self.trail = []
        self.nodes = 0
        for i in range(N):
            if self.dirs[i] >= 0:
                for d in range(4):
                    if self.dirs[i] & (1 << d):
                        n = self.nb4[i][d]
                        if n >= 0 and self.dirs[n] >= 0:
                            self.union(i, n)

    def find(self, x):
        p = self.parent
        r = x
        while p[r] != r:
            r = p[r]
        return r

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return self.size[ra] == self.total
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.uf_hist.append((ra, rb))
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        return True

    def uf_undo(self, mark):
        while len(self.uf_hist) > mark:
            ra, rb = self.uf_hist.pop()
            self.parent[rb] = rb
            self.size[ra] -= self.size[rb]

    def undo(self, mark):
        trail = self.trail
        while len(trail) > mark:
            kind, i, old = trail.pop()
            if kind == 0:
                self.dirs[i] = old
            elif kind == 1:
                self.must[i] = old
            elif kind == 2:
                self.must_not[i] = old
            else:
                self.undecided.add(i)

    def add_must(self, i, d):
        bit = 1 << d
        if not (self.must[i] & bit):
            self.trail.append((1, i, self.must[i]))
            self.must[i] |= bit

    def add_must_not(self, i, d):
        bit = 1 << d
        if not (self.must_not[i] & bit):
            self.trail.append((2, i, self.must_not[i]))
            self.must_not[i] |= bit

    def valid_options(self, i):
        mn = self.must_not[i]
        m = self.must[i]
        dirs = self.dirs
        out = []
        for p in self.PAIRS:
            if m & ~p:
                continue
            ok = True
            roots = []
            for d in range(4):
                if not (p & (1 << d)):
                    continue
                if mn & (1 << d):
                    ok = False
                    break
                n = self.nb4[i][d]
                if n < 0 or not self.trace[n]:
                    ok = False
                    break
                dn = dirs[n]
                if dn >= 0:
                    if not (dn & (1 << OPP_ARR[d])):
                        ok = False
                        break
                    roots.append(self.find(n))
            if not ok:
                continue
            if len(roots) == 2 and roots[0] == roots[1] and self.size[roots[0]] + 1 < self.total:
                continue
            out.append((p, roots))
        return out

    def do_assign(self, i, p):
        mark_uf = len(self.uf_hist)
        for d in range(4):
            if p & (1 << d):
                n = self.nb4[i][d]
                if self.dirs[n] >= 0 and not self.union(i, n):
                    self.uf_undo(mark_uf)
                    return False
        self.trail.append((0, i, self.dirs[i]))
        self.dirs[i] = p
        self.undecided.discard(i)
        self.trail.append((3, i, 0))
        seeds = [i]
        for d in range(4):
            if p & (1 << d):
                n = self.nb4[i][d]
                if self.dirs[n] == self.UNDEC:
                    self.add_must(n, OPP_ARR[d])
                    seeds.append(n)
        return seeds

    def propagate(self, seeds):
        queue = list(seeds)
        inq = set(queue)
        while queue:
            i = queue.pop()
            inq.discard(i)
            di = self.dirs[i]
            if di >= 0:
                for d in range(4):
                    n = self.nb4[i][d]
                    if n < 0 or not self.trace[n]:
                        if di & (1 << d):
                            return False
                        continue
                    dn = self.dirs[n]
                    if dn >= 0:
                        if bool(di & (1 << d)) != bool(dn & (1 << OPP_ARR[d])):
                            return False
                    else:
                        bit = 1 << OPP_ARR[d]
                        if di & (1 << d):
                            if self.must_not[n] & bit:
                                return False
                            self.add_must(n, OPP_ARR[d])
                        else:
                            if self.must[n] & bit:
                                return False
                            self.add_must_not(n, OPP_ARR[d])
                        if n not in inq:
                            queue.append(n)
                            inq.add(n)
            else:
                if bin(self.must[i]).count('1') > 2:
                    return False
                opts = self.valid_options(i)
                if not opts:
                    return False
                if len(opts) == 1:
                    seeds = self.do_assign(i, opts[0][0])
                    if seeds is False:
                        return False
                    for n in seeds:
                        if n not in inq:
                            queue.append(n)
                            inq.add(n)
                else:
                    inter = opts[0][0]
                    uni = opts[0][0]
                    for p, _ in opts[1:]:
                        inter &= p
                        uni |= p
                    for d in range(4):
                        if inter & (1 << d):
                            self.add_must(i, d)
                        if not (uni & (1 << d)):
                            self.add_must_not(i, d)
                    if bin(self.must[i]).count('1') > 2:
                        return False
                    if bin(self.must[i]).count('1') == 2:
                        p = self.must[i]
                        ok = True
                        for d in range(4):
                            if not (p & (1 << d)):
                                continue
                            if self.must_not[i] & (1 << d):
                                ok = False
                                break
                            n = self.nb4[i][d]
                            if n < 0 or not self.trace[n]:
                                ok = False
                                break
                            if self.dirs[n] >= 0 and not (self.dirs[n] & (1 << OPP_ARR[d])):
                                ok = False
                                break
                        if not ok:
                            return False
                        roots = []
                        for d in range(4):
                            if p & (1 << d):
                                n = self.nb4[i][d]
                                if self.dirs[n] >= 0:
                                    roots.append(self.find(n))
                        if len(roots) == 2 and roots[0] == roots[1] and self.size[roots[0]] + 1 < self.total:
                            return False
                        seeds = self.do_assign(i, p)
                        if seeds is False:
                            return False
                        for n in seeds:
                            if n not in inq:
                                queue.append(n)
                                inq.add(n)
        return True

    def search(self, seeds, depth=0):
        self.nodes += 1
        if not self.propagate(seeds):
            return False
        if not self.undecided:
            return len({self.find(i) for i in range(len(self.dirs)) if self.dirs[i] >= 0}) == 1
        roots = {self.find(i) for i in range(len(self.dirs)) if self.dirs[i] >= 0}
        if len(roots) > len(self.undecided) + 1:
            return False
        best = None
        best_opts = None
        best_key = None
        for i in self.undecided:
            opts = self.valid_options(i)
            if not opts:
                return False
            key = (len(opts), -bin(self.must[i]).count('1'))
            if best_key is None or key < best_key:
                best, best_opts, best_key = i, opts, key
                if len(opts) == 1:
                    break
        def opt_key(o):
            rts = o[1]
            distinct = len(set(rts)) if rts else 0
            return (-distinct, self.rng.random())
        best_opts = sorted(best_opts, key=opt_key)
        for p, _ in best_opts:
            mark_t = len(self.trail)
            mark_uf = len(self.uf_hist)
            seeds = self.do_assign(best, p)
            if seeds is not False and self.search(seeds, depth + 1):
                return True
            self.undo(mark_t)
            self.uf_undo(mark_uf)
        return False

    def total_time(self):
        total = 0
        for i, dset in enumerate(self.dirs):
            if dset < 0:
                continue
            r = i // self.C
            c = i % self.C
            total += PRINT_TIME[TILE_OF_DIRS_I[dset]] * (1 + r + 1000 * c)
        return total


def part2(data):
    grid = parse_input(data)
    solver = LoopSolver(grid)
    if not solver.search([i for i in range(len(solver.trace)) if solver.trace[i]]):
        raise ValueError('no solution')
    return solver.total_time()


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    for example, expected in EXAMPLES:
        assert part1(example) == expected, (example, part1(example), expected)
    EX1 = "...#..\n......\nF...F.\nL..7..\n......\n...#.."
    EX3 = ("..........\n.|.F..|...\n..|....-..\n...L.F-..J\nL...#...-.\n.....-...|\n"
           "..7#L..|..\n|.........\n..||..-.-.\n..........")
    assert part2(EX1) == 662985
    assert part2(EX3) == 2663193
    main()
