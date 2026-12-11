#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 10: Icy Expanse
"""

import heapq
from collections import deque

DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # U D L R

EXAMPLE = """###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################

#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################"""


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def parse_regions(data):
    return [block.split('\n') for block in data.strip().split('\n\n') if block.strip()]


def region_facts(lines):
    R, C = len(lines), len(lines[0])
    walls = {(r, c) for r in range(R) for c in range(C) if lines[r][c] == '#'}
    robots = [(r, c) for r in range(R) for c in range(C) if lines[r][c] == '@']
    shelters = [(r, c) for r in range(R) for c in range(C) if lines[r][c] == 'S']
    return walls, robots, shelters


def bfs_dist(src, open_tiles):
    dist = {src: 0}
    dq = deque([src])
    while dq:
        p = dq.popleft()
        r, c = p
        for dr, dc in DIRS:
            q = (r + dr, c + dc)
            if q in open_tiles and q not in dist:
                dist[q] = dist[p] + 1
                dq.append(q)
    return dist


def part1_region(lines):
    """Min total instructions (individual moves) to put every robot on its own
    shelter: min-cost flow on the time-expanded graph (vertex capacity 1)."""
    walls, robots, shelters = region_facts(lines)
    open_tiles = {(r, c) for r in range(len(lines)) for c in range(len(lines[0]))} - walls
    n = len(robots)
    dists = [bfs_dist(rb, open_tiles) for rb in robots]
    nearest = [min(d.get(s, 10**9) for s in shelters) for d in dists]
    T = sum(nearest) + n + 5
    tiles = sorted(open_tiles)
    tidx = {p: i for i, p in enumerate(tiles)}
    NT = len(tiles)
    SRC = T * NT
    SH0 = T * NT + 1
    SNK = SH0 + len(shelters)
    N = SNK + 1

    def node(p, t):
        return t * NT + tidx[p]

    graph = [[] for _ in range(N)]

    def add_edge(u, v, cap, cost):
        graph[u].append([v, cap, cost, len(graph[v])])
        graph[v].append([u, 0, -cost, len(graph[u]) - 1])

    for t in range(T):
        for p in tiles:
            u = node(p, t)
            if t + 1 < T:
                add_edge(u, node(p, t + 1), 1, 0)
            r, c = p
            for dr, dc in DIRS:
                q = (r + dr, c + dc)
                if q in tidx and t + 1 < T:
                    add_edge(u, node(q, t + 1), 1, 1)
    for rb in robots:
        add_edge(SRC, node(rb, 0), 1, 0)
    for si, s in enumerate(shelters):
        add_edge(SH0 + si, SNK, 1, 0)
        for t in range(T):
            add_edge(node(s, t), SH0 + si, 1, 0)

    INF = float('inf')
    pot = [0] * N
    total = 0
    for _ in range(n):
        dist = [INF] * N
        dist[SRC] = 0
        prevv = [-1] * N
        preve = [-1] * N
        pq = [(0, SRC)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for i, e in enumerate(graph[u]):
                v, cap, cost, _ = e
                if cap > 0 and dist[v] > d + cost + pot[u] - pot[v]:
                    dist[v] = d + cost + pot[u] - pot[v]
                    prevv[v] = u
                    preve[v] = i
                    heapq.heappush(pq, (dist[v], v))
        if dist[SNK] == INF:
            raise RuntimeError('infeasible region')
        for v in range(N):
            if dist[v] < INF:
                pot[v] += dist[v]
        v = SNK
        while v != SRC:
            u = prevv[v]
            e = graph[u][preve[v]]
            e[1] -= 1
            graph[v][e[3]][1] += 1
            v = u
        total += pot[SNK]
    return total


def part1(data):
    prod = 1
    for reg in parse_regions(data):
        prod *= part1_region(reg)
    return prod


def part2_region(lines):
    """Min broadcast instructions until every robot is simultaneously on a
    shelter: A* over joint configurations (bitmask states)."""
    walls, robots, shelters = region_facts(lines)
    open_tiles = {(r, c) for r in range(len(lines)) for c in range(len(lines[0]))} - walls
    tiles = sorted(open_tiles)
    tidx = {p: i for i, p in enumerate(tiles)}
    NT = len(tiles)
    shelter_mask = 0
    for s in shelters:
        shelter_mask |= 1 << tidx[s]
    move_to = [[-1] * 4 for _ in range(NT)]
    for p in tiles:
        i = tidx[p]
        for d, (dr, dc) in enumerate(DIRS):
            q = (p[0] + dr, p[1] + dc)
            move_to[i][d] = tidx[q] if q in tidx else -1
    dist_sh = [-1] * NT
    dq = deque()
    for s in shelters:
        dist_sh[tidx[s]] = 0
        dq.append(tidx[s])
    while dq:
        i = dq.popleft()
        r, c = tiles[i]
        for dr, dc in DIRS:
            q = (r + dr, c + dc)
            if q in tidx and dist_sh[tidx[q]] == -1:
                dist_sh[tidx[q]] = dist_sh[i] + 1
                dq.append(tidx[q])

    def step_mask(state, d):
        new = 0
        m = state
        while m:
            b = m & -m
            i = b.bit_length() - 1
            m ^= b
            t = move_to[i][d]
            if t >= 0 and not (state >> t) & 1:
                new |= 1 << t
            else:
                new |= b
        return new

    def h(state):
        best = 0
        m = state
        while m:
            b = m & -m
            i = b.bit_length() - 1
            m ^= b
            if dist_sh[i] > best:
                best = dist_sh[i]
        return best

    start = 0
    for rb in robots:
        start |= 1 << tidx[rb]
    heap = [(h(start), 0, start)]
    visited = {start: 0}
    while heap:
        f, g, state = heapq.heappop(heap)
        if visited.get(state, 10**9) < g:
            continue
        if state & ~shelter_mask == 0:
            return g
        for d in range(4):
            ns = step_mask(state, d)
            ng = g + 1
            if visited.get(ns, 10**9) <= ng:
                continue
            visited[ns] = ng
            heapq.heappush(heap, (ng + h(ns), ng, ns))
    raise RuntimeError('no solution')


def part2(data):
    prod = 1
    for reg in parse_regions(data):
        prod *= part2_region(reg)
    return prod


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert part1(EXAMPLE) == 48384
    assert part2(EXAMPLE) == 11424
    main()
