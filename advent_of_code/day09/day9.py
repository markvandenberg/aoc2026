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


def part2(data):
    return None


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    for example, expected in EXAMPLES:
        assert part1(example) == expected, (example, part1(example), expected)
    main()
