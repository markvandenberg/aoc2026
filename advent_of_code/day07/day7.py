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
    """Solve the location constraints as a sparse linear system.

    x and y coordinates are independent; each instruction contributes one
    linear equation per coordinate.
    """
    absolute, relative, between = parse_input(data)
    eqs = []
    for name, (x, y) in absolute.items():
        eqs.append(('abs', name, (float(x), float(y))))
    for name, dx, dy, src in relative:
        eqs.append(('rel', name, src, (float(dx), float(dy))))
    for name, a, b in between:
        eqs.append(('bet', name, a, b))

    # build per-coordinate systems
    def build(ci):
        rows = []
        for eq in eqs:
            if eq[0] == 'abs':
                _, name, const = eq
                rows.append(({name: 1.0}, const[ci]))
            elif eq[0] == 'rel':
                _, name, src, d = eq
                rows.append(({name: 1.0, src: -1.0}, d[ci]))
            else:
                _, name, a, b = eq
                rows.append(({name: -2.0, a: 1.0, b: 1.0}, 0.0))
        return rows

    varlist = sorted({v for rows in (build(0),) for d, _ in rows for v in d} |
                     {v for d, _ in build(1) for v in d})
    idx = {v: i for i, v in enumerate(varlist)}
    n = len(varlist)

    def solve_coord(ci):
        rows = build(ci)
        A = [[0.0] * (n + 1) for _ in rows]
        for i, (d, c) in enumerate(rows):
            for v, coef in d.items():
                A[i][idx[v]] = coef
            A[i][n] = c
        m = len(rows)
        r = 0
        piv = []
        for col in range(n):
            sel = next((k for k in range(r, m) if abs(A[k][col]) > 1e-9), None)
            if sel is None:
                continue
            A[r], A[sel] = A[sel], A[r]
            f = A[r][col]
            for c in range(col, n + 1):
                A[r][c] /= f
            for k in range(m):
                if k != r and abs(A[k][col]) > 1e-9:
                    f = A[k][col]
                    for c in range(col, n + 1):
                        A[k][c] -= f * A[r][c]
            piv.append(col)
            r += 1
            if r == m:
                break
        sol = [0.0] * n
        for i, col in enumerate(piv):
            sol[col] = A[i][n]
        return {varlist[i]: sol[i] for i in range(n)}

    sx = solve_coord(0)
    sy = solve_coord(1)
    return {name: (round(sx[name]), round(sy[name])) for name in varlist
           if name in sx and name in sy}


def part1(data):
    x, y = resolve(data)['SHOVEL']
    return f"{x},{y}"


def part2(data):
    x, y = resolve(data)['X']
    return f"{x},{y}"


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert part1(EXAMPLE) == "10185,13797"
    main()
