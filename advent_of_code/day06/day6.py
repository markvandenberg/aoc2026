#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 6: Obscured Airfield
"""
from collections import deque

EXAMPLE = """7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3"""


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def parse_input(data):
    adj = {}
    for line in data.split('\n'):
        if not line.strip():
            continue
        left, right = line.split('-')
        a = int(left)
        for b in right.split(','):
            b = int(b)
            adj.setdefault(a, set()).add(b)
            adj.setdefault(b, set()).add(a)
    return adj


def eccentricities(adj):
    ecc = {}
    for start in adj:
        dist = {start: 0}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            for nb in adj[node]:
                if nb not in dist:
                    dist[nb] = dist[node] + 1
                    queue.append(nb)
        ecc[start] = max(dist.values())
    return ecc


def part1(data):
    adj = parse_input(data)
    ecc = eccentricities(adj)
    min_ecc = min(ecc.values())
    candidates = [node for node, e in ecc.items() if e == min_ecc]
    assert len(candidates) == 1, candidates
    return candidates[0]


def embed(adj, start=1):
    from itertools import permutations
    dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    nbs = sorted(adj[start])
    for perm in permutations(dirs, len(nbs)):
        try:
            return _embed(adj, start, nbs, perm)
        except AssertionError:
            continue
    raise ValueError('could not embed grid')


def _embed(adj, start, nbs, perm):
    coord = {start: (0, 0)}
    for nb, d in zip(nbs, perm):
        coord[nb] = (d[0], d[1])
    used = set(coord.values())
    queue = deque([start] + nbs)
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v in coord:
                continue
            cands = []
            for d in [(1, 0), (0, 1), (-1, 0), (0, -1)]:
                c = (coord[u][0] + d[0], coord[u][1] + d[1])
                if c in used:
                    continue
                if all(w not in coord or w == u or
                       abs(c[0] - coord[w][0]) + abs(c[1] - coord[w][1]) == 1
                       for w in adj[v]):
                    cands.append(c)
            assert len(cands) == 1, (u, v, cands)
            coord[v] = cands[0]
            used.add(cands[0])
            queue.append(v)
    return coord


def transforms():
    out = []
    for sx in (1, -1):
        for sy in (1, -1):
            for swap in (False, True):
                if swap:
                    out.append(lambda x, y, sx=sx, sy=sy: (sy * y, sx * x))
                else:
                    out.append(lambda x, y, sx=sx, sy=sy: (sx * x, sy * y))
    return out


def orient(coord, targets):
    t1, t2, t3 = targets
    for T in transforms():
        p1 = T(*coord[1])
        t = (t1[0] - p1[0], t1[1] - p1[1])
        p2 = T(*coord[2])
        if (p2[0] + t[0], p2[1] + t[1]) != t2:
            continue
        p3 = T(*coord[3])
        if (p3[0] + t[0], p3[1] + t[1]) != t3:
            continue
        return lambda x, y: (T(x, y)[0] + t[0], T(x, y)[1] + t[1])
    raise ValueError('no orientation matches')


def part2(data):
    adj = parse_input(data)
    coord = embed(adj)
    targets = [(47, 30), (29, 59), (56, 35)]
    f = orient(coord, targets)
    x, y = f(*coord[2026])
    return f"{x},{y}"


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert part1(EXAMPLE) == 6
    adj = parse_input(EXAMPLE)
    coord = embed(adj)
    f = orient(coord, [(11, 20), (10, 22), (12, 20)])
    assert f(*coord[7]) == (12, 22)
    main()
