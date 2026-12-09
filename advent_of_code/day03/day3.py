#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 3: Foggy Forest
"""

EXAMPLES = [
    ("#...#\n.....\n.....\n.....\n#...#", 1),
    (".#..#\n.....\n.....\n.#..#\n.....", 1),
    (".....\n.....\n.##..\n.##..\n.....", 1),
    ("#.###\n.##.#\n##.##\n.#.#.\n.##.#", 1),
    ("#..#\n.##.\n.##.\n#..#", 2),
    ("#...#\n.....\n..#.#\n.....\n#.#.#", 2),
    ("#...#..\n.......\n..#...#\n.......\n#...#..\n.......\n..#...#", 2),
    (".##..\n.##.#\n.....\n#.##.\n..##.", 2),
    ("#.#.#\n.....\n#.#.#\n.....\n#.#.#", 5),
    ("#####\n#####\n#####\n#####\n#####", 30),
]


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def parse_input(data):
    return [list(line) for line in data.split('\n') if line]


def count_squares(grid):
    rows = len(grid)
    cols = len(grid[0])
    trees = {(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == '#'}
    count = 0
    for r1 in range(rows):
        for c1 in range(cols):
            if (r1, c1) not in trees:
                continue
            for r2 in range(r1 + 1, rows):
                side = r2 - r1
                c2 = c1 + side
                if c2 >= cols:
                    break
                if ((r1, c2) in trees and (r2, c1) in trees and (r2, c2) in trees):
                    count += 1
    return count


def part1(data):
    return count_squares(parse_input(data))


def count_squares_rotated(grid):
    rows = len(grid)
    cols = len(grid[0])
    trees = {(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == '#'}
    count = 0
    points = sorted(trees)
    for i, a in enumerate(points):
        for b in points[i + 1:]:
            dx = b[0] - a[0]
            dy = b[1] - a[1]
            c1 = (a[0] - dy, a[1] + dx)
            d1 = (b[0] - dy, b[1] + dx)
            if c1 in trees and d1 in trees:
                count += 1
            c2 = (a[0] + dy, a[1] - dx)
            d2 = (b[0] + dy, b[1] - dx)
            if c2 in trees and d2 in trees:
                count += 1
    return count // 4


def part2(data):
    return count_squares_rotated(parse_input(data))


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    for example, expected in EXAMPLES:
        assert count_squares(parse_input(example)) == expected, example
    ROT_EXAMPLES = [
        ("#...#\n.....\n.....\n.....\n#...#", 1),
        (".#...\n....#\n.....\n#....\n...#.", 1),
        ("..#..\n.....\n#...#\n.....\n..#..", 1),
        ("....#..\n.......\n#......\n.......\n......#\n.......\n..#....", 1),
        ("#..#..#\n.......\n.......\n#..#..#\n.......\n.......\n#..#..#", 6),
        ("..#....\n....#..\n.#....#\n...#...\n#....#.\n..#....\n....#..", 6),
        ("#.###\n.##.#\n##.##\n.#.#.\n.##.#", 5),
        ("#######\n#######\n#######\n#######\n#######\n#######\n#######", 196),
    ]
    for example, expected in ROT_EXAMPLES:
        assert count_squares_rotated(parse_input(example)) == expected, example
    main()
