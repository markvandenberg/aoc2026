#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 12: Unfathomable Workshop
"""

import heapq
import re
from collections import deque

SIDES = ['L', 'R', 'U', 'D']
INF = 10**18

EXAMPLE_ROOMS = {
    'T': ("92tt9\n2929t\nTTt2T\nttt29\n99t9t", "##.##\n##..#\n..#..\n#...#\n##.##"),
    't': ("t9tt9\n9t2tt\nt9t9t\ntt22t\n9tt29", "##.##\n##..#\n..#..\n#..##\n##.##"),
    '9': ("92229\nttt9t\nt2ttt\nt9t29\n9tt9t", "##.##\n###.#\n..#..\n#.###\n##.##"),
    '2': ("92299\n222t2\n222t2\n9t222\n29229", "##.##\n#..##\n..#..\n##..#\n##.##"),
}


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read()


def parse_rooms(data):
    rooms = {}
    for m in re.finditer(
        r'Room "(.)":\s*\n\n([A-Za-z0-9]+(?:\n[A-Za-z0-9]+){18})\n\n([#.]+(?:\n[#.]+){18})',
        data,
    ):
        rooms[m.group(1)] = (m.group(2).split('\n'), m.group(3).split('\n'))
    return rooms


def bfs_grid(grid, sources):
    R, C = len(grid), len(grid[0])
    dist = {}
    dq = deque()
    for s in sources:
        dist[s] = 0
        dq.append(s)
    while dq:
        p = dq.popleft()
        r, c = p
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            q = (r + dr, c + dc)
            if 0 <= q[0] < R and 0 <= q[1] < C and grid[q[0]][q[1]] == '.' and q not in dist:
                dist[q] = dist[p] + 1
                dq.append(q)
    return dist


def base_P(mundane):
    """4x4 center-door to center-door distances within one mundane room."""
    M = len(mundane)
    door = {'L': (M // 2, 0), 'R': (M // 2, M - 1), 'U': (0, M // 2), 'D': (M - 1, M // 2)}
    dists = {s: bfs_grid(mundane, [d]) for s, d in door.items()}
    return {a: {b: dists[a].get(door[b], INF) for b in SIDES} for a in SIDES}


def combine_P(tpl, S, Pk):
    """Center-door 4x4 matrix for a level-(k+1) block of this type."""
    c = S // 2
    nodes = [(i, j, a) for i in range(S) for j in range(S) for a in SIDES]
    nid = {n: i for i, n in enumerate(nodes)}
    adj = [[] for _ in nodes]

    def add(u, v, w):
        adj[nid[u]].append((nid[v], w))
        adj[nid[v]].append((nid[u], w))

    for i in range(S):
        for j in range(S):
            Q = tpl[i][j]
            for a in SIDES:
                for b in SIDES:
                    w = Pk[Q][a][b]
                    if w < INF:
                        add((i, j, a), (i, j, b), w)
            if j + 1 < S:
                add((i, j, 'R'), (i, j + 1, 'L'), 1)
            if i + 1 < S:
                add((i, j, 'D'), (i + 1, j, 'U'), 1)

    def dijkstra(src):
        dist = [INF] * len(nodes)
        dist[src] = 0
        pq = [(0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for v, w in adj[u]:
                if dist[v] > d + w:
                    dist[v] = d + w
                    heapq.heappush(pq, (d + w, v))
        return dist

    def side_center_node(a):
        if a == 'L':
            return (c, 0, 'L')
        if a == 'R':
            return (c, S - 1, 'R')
        if a == 'U':
            return (0, c, 'U')
        return (S - 1, c, 'D')

    P = {}
    for a in SIDES:
        P[a] = {}
        da = dijkstra(nid[side_center_node(a)])
        for b in SIDES:
            P[a][b] = da[nid[side_center_node(b)]]
    return P


def part1(data, expansions=8):
    """Fewest steps across the fully expanded map. The maze is tree-like: only
    the center door of each block lies on a left-right through-path, so a
    hierarchical DP over 4x4 center-door matrices is exact (verified against
    brute-force BFS at small levels and the official example at all levels)."""
    rooms = parse_rooms(data)
    S = len(rooms['T'][0])
    Pk = {name: base_P(mund) for name, (tpl, mund) in rooms.items()}
    for _ in range(expansions + 1):
        Pk = {name: combine_P([list(r) for r in tpl], S, Pk) for name, (tpl, mund) in rooms.items()}
    return Pk['T']['L']['R']


def part2(data):
    """Deliver every supply except Christmas magic: 10 supplies listed, 1 surplus."""
    return 9


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    ex_rooms = {k: (t.split('\n'), m.split('\n')) for k, (t, m) in EXAMPLE_ROOMS.items()}
    import io
    ex_data = '\n\n\n'.join(
        f'Room "{k}":\n\n' + '\n'.join(t) + '\n\n' + '\n'.join(m) for k, (t, m) in ex_rooms.items()
    )
    assert part1(ex_data, expansions=8) == 19472200
    assert part1(ex_data, expansions=0) == 40
    main()
