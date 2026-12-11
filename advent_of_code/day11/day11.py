#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 11: Sprawling Warehouse
"""

import re

EXAMPLE = """acc = acc + 48 if acc < 460
acc = 1538 - acc
acc = 2109 - acc if acc > 1055
acc = acc + 513
acc = acc + -8 if acc > 1554
acc = 3937 - acc
acc = 4773 - acc if acc > 2385
acc = acc + 1 if acc > 2380
acc = 4765 - acc if acc < 2382
acc = acc + -1 if acc < 2384
acc = 4769 - acc if acc < 2385
acc = acc + -359"""


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def parse(data):
    prog = []
    for line in data.strip().split('\n'):
        line = line.strip()
        if not line:
            continue
        m = re.match(r'acc = (acc \+ (-?\d+)|(-?\d+) - acc)(?: if acc (<|>) (-?\d+))?$', line)
        assert m, line
        if m.group(2) is not None:
            op, x = 'add', int(m.group(2))
        else:
            op, x = 'sub', int(m.group(3))
        cond = (m.group(4), int(m.group(5))) if m.group(4) else None
        prog.append((op, x, cond))
    return prog


def run(prog, start):
    acc = start
    for op, x, cond in prog:
        if cond is not None:
            c, y = cond
            if c == '<' and not (acc < y):
                continue
            if c == '>' and not (acc > y):
                continue
        acc = acc + x if op == 'add' else x - acc
    return acc


def part1(data):
    return run(parse(data), 2026)


def part2(data):
    """Count all integer location IDs whose run produces item 2026.

    The program is straight-line and piecewise linear (slope +-1), so the
    preimage of the target is propagated backward as integer intervals.
    """
    prog = parse(data)
    intervals = [[2026, 2026]]
    for op, x, cond in reversed(prog):
        out = []
        for lo, hi in intervals:
            if cond is not None:
                c, y = cond
                flo, fhi = (y, hi) if c == '<' else (lo, y)
                flo, fhi = max(flo, lo), min(fhi, hi)
                if flo <= fhi:
                    out.append([flo, fhi])
            if op == 'add':
                plo, phi = lo - x, hi - x
            else:
                plo, phi = x - hi, x - lo
            if cond is not None:
                c, y = cond
                if c == '<':
                    phi = min(phi, y - 1)
                else:
                    plo = max(plo, y + 1)
            if plo <= phi:
                out.append([plo, phi])
        out.sort()
        merged = []
        for iv in out:
            if merged and iv[0] <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], iv[1])
            else:
                merged.append(iv)
        intervals = merged
    return sum(hi - lo + 1 for lo, hi in intervals)


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert part1(EXAMPLE) == 3545
    assert part2(EXAMPLE) == 40
    main()
