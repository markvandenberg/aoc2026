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


def part2(data):
    return None


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert part1(EXAMPLE) == 6
    main()
