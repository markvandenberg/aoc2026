#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 7: Lava Flows
"""
import re
from fractions import Fraction

EXAMPLE = """A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B"""


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def parse_input(data):
    absolute = {}
    relative = []
    between = []
    for line in data.split('\n'):
        line = line.strip()
        if not line:
            continue
        m = re.fullmatch(r'(\w+) is at (-?\d+),(-?\d+)', line)
        if m:
            absolute[m.group(1)] = (Fraction(m.group(2)), Fraction(m.group(3)))
            continue
        m = re.fullmatch(r'(\w+) is ([+-]?\d+),([+-]?\d+) from (\w+)', line)
        if m:
            relative.append((m.group(1), Fraction(m.group(2)), Fraction(m.group(3)), m.group(4)))
            continue
        m = re.fullmatch(r'(\w+) is between (\w+) and (\w+)', line)
        if m:
            between.append((m.group(1), m.group(2), m.group(3)))
            continue
        raise ValueError(f'unparsed line: {line}')
    return absolute, relative, between


def resolve(data):
    absolute, relative, between = parse_input(data)
    pending_rel = list(relative)
    pending_between = list(between)
    changed = True
    while changed:
        changed = False
        for item in list(pending_rel):
            name, dx, dy, src = item
            if name not in absolute and src in absolute:
                x, y = absolute[src]
                absolute[name] = (x + dx, y + dy)
                pending_rel.remove(item)
                changed = True
        for item in list(pending_between):
            name, a, b = item
            if name not in absolute and a in absolute and b in absolute:
                x1, y1 = absolute[a]
                x2, y2 = absolute[b]
                if (x1 + x2) % 2 == 0 and (y1 + y2) % 2 == 0:
                    absolute[name] = ((x1 + x2) / 2, (y1 + y2) / 2)
                    pending_between.remove(item)
                    changed = True
    return absolute


def part1(data):
    pos = resolve(data)['SHOVEL']
    assert pos[0].denominator == 1 and pos[1].denominator == 1
    return f"{int(pos[0])},{int(pos[1])}"


def part2(data):
    return None


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert part1(EXAMPLE) == "10185,13797"
    main()
