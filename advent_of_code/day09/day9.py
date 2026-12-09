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


TILE_DIRS_I = {'|': frozenset({0, 1}), '-': frozenset({2, 3}), 'F': frozenset({1, 3}),
               '7': frozenset({1, 2}), 'L': frozenset({0, 3}), 'J': frozenset({0, 2})}
TILE_OF_DIRS_I = {v: k for k, v in TILE_DIRS_I.items()}
DR = [-1, 1, 0, 0]
DC = [0, 0, -1, 1]
OPP_ARR = [1, 0, 3, 2]


class LoopSolver:
    """Deduce every damaged trace so all traces form a single closed loop."""

    def __init__(self, grid):
        self.rows = len(grid)
        self.cols = len(grid[0])
        R, C = self.rows, self.cols
        self.C = C
        self.trace = [False] * (R * C)
        self.dirs = [None] * (R * C)
        self.must = [None] * (R * C)
        self.must_not = [None] * (R * C)
        for r in range(R):
            for c in range(C):
                t = grid[r][c]
                i = r * C + c
                if t == '#':
                    continue
                self.trace[i] = True
                self.must[i] = set()
                self.must_not[i] = set()
                if t in TILE_DIRS:
                    self.dirs[i] = TILE_DIRS_I[t]
        self.total = sum(self.trace)
        self.parent = list(range(R * C))
        self.size = [1] * (R * C)
        self.uf_hist = []
        self.nodes = 0

    def find(self, x):
        p = self.parent
        r = x
        while p[r] != r:
            r = p[r]
        while p[x] != x:
            p[x], x = r, p[x]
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

    def nb(self, i, d):
        r = i // self.C
        c = i % self.C
        nr = r + DR[d]
        nc = c + DC[d]
        if 0 <= nr < self.rows and 0 <= nc < self.cols:
            return nr * self.C + nc
        return -1

    def allowed(self, i):
        mn = self.must_not[i]
        out = []
        for d in range(4):
            if d in mn:
                continue
            n = self.nb(i, d)
            if n >= 0 and self.trace[n]:
                out.append(d)
        return out

    def valid_options(self, i):
        allowed = self.allowed(i)
        m = self.must[i]
        opts = []
        for a in range(len(allowed)):
            for b in range(a + 1, len(allowed)):
                s = frozenset({allowed[a], allowed[b]})
                if not m <= s:
                    continue
                roots = []
                bad = False
                for d in s:
                    n = self.nb(i, d)
                    if self.dirs[n] is not None:
                        if OPP_ARR[d] not in self.dirs[n]:
                            bad = True
                            break
                        roots.append(self.find(n))
                if bad:
                    continue
                if len(roots) == 2 and roots[0] == roots[1] and self.size[roots[0]] < self.total:
                    continue
                opts.append(s)
        return opts

    def do_assign(self, i, dset):
        mark = len(self.uf_hist)
        for d in dset:
            n = self.nb(i, d)
            if self.dirs[n] is not None and not self.union(i, n):
                self.uf_undo(mark)
                return False
        self.dirs[i] = frozenset(dset)
        self.must[i] = None
        self.must_not[i] = None
        for d in dset:
            n = self.nb(i, d)
            if self.dirs[n] is None:
                self.must[n].add(OPP_ARR[d])
        return True

    def propagate(self):
        queue = [i for i in range(len(self.trace)) if self.trace[i]]
        inq = set(queue)
        while queue:
            i = queue.pop()
            inq.discard(i)
            if self.dirs[i] is not None:
                dset = self.dirs[i]
                for d in range(4):
                    n = self.nb(i, d)
                    if n < 0 or not self.trace[n]:
                        if d in dset:
                            return False
                        continue
                    if self.dirs[n] is not None:
                        if (d in dset) != (OPP_ARR[d] in self.dirs[n]):
                            return False
                    else:
                        if d in dset:
                            if OPP_ARR[d] in self.must_not[n]:
                                return False
                            self.must[n].add(OPP_ARR[d])
                        else:
                            if OPP_ARR[d] in self.must[n]:
                                return False
                            self.must_not[n].add(OPP_ARR[d])
                        if n not in inq:
                            queue.append(n)
                            inq.add(n)
            else:
                m = self.must[i]
                if len(m) > 2:
                    return False
                opts = self.valid_options(i)
                if not opts:
                    return False
                if len(opts) == 1:
                    if not self.do_assign(i, opts[0]):
                        return False
                    for d in opts[0]:
                        n = self.nb(i, d)
                        if n >= 0 and n not in inq:
                            queue.append(n)
                            inq.add(n)
        return True

    def snapshot(self):
        return (self.dirs[:],
                [set(m) if m is not None else None for m in self.must],
                [set(m) if m is not None else None for m in self.must_not],
                len(self.uf_hist), self.parent[:], self.size[:])

    def restore(self, snap):
        self.dirs, self.must, self.must_not, mark, self.parent, self.size = snap
        del self.uf_hist[mark:]

    def search(self):
        self.nodes += 1
        if not self.propagate():
            return False
        decided = sum(1 for d in self.dirs if d is not None)
        if decided == self.total:
            return len({self.find(i) for i in range(len(self.dirs)) if self.dirs[i] is not None}) == 1
        best = -1
        best_opts = None
        for i in range(len(self.dirs)):
            if self.dirs[i] is not None or self.must[i] is None or not self.trace[i]:
                continue
            opts = self.valid_options(i)
            if not opts:
                return False
            if best_opts is None or len(opts) < len(best_opts):
                best, best_opts = i, opts
                if len(opts) == 1:
                    break
        for opt in best_opts:
            snap = self.snapshot()
            if self.do_assign(best, opt) and self.search():
                return True
            self.restore(snap)
        return False

    def total_time(self):
        total = 0
        for i, dset in enumerate(self.dirs):
            if dset is None:
                continue
            r = i // self.C
            c = i % self.C
            total += PRINT_TIME[TILE_OF_DIRS_I[frozenset(dset)]] * (1 + r + 1000 * c)
        return total


def part2(data):
    grid = parse_input(data)
    solver = LoopSolver(grid)
    if not solver.search():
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
