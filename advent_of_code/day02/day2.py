#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 2: Fulminating Farmland
"""

COLOR_INDEX = {'r': 0, 'o': 1, 'y': 2, 'g': 3, 'b': 4, 'v': 5}
CYCLE = 6


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def travel_distance(program):
    position = 0
    total = 0
    for color in program:
        target = COLOR_INDEX[color]
        next_pos = position + ((target - position) % CYCLE)
        if next_pos == position:
            next_pos += CYCLE
        total += next_pos - position
        position = next_pos
    return total


def part1(data):
    return travel_distance(data.strip())


def rearranged_distance(program):
    remaining = list(program.strip())
    position = 0
    total = 0
    while remaining:
        best_color = None
        best_dist = -1
        for color in set(remaining):
            dist = (COLOR_INDEX[color] - position) % CYCLE
            if dist == 0:
                dist = CYCLE
            if dist > best_dist:
                best_dist = dist
                best_color = color
        remaining.remove(best_color)
        total += best_dist
        position += best_dist
    return total


def part2(data):
    return rearranged_distance(data)


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert travel_distance('obbvb') == 16
    assert travel_distance('roygbv') == 11
    assert travel_distance('vbgyor') == 30
    assert travel_distance('vvvvvv') == 35
    assert rearranged_distance('rybryb') == 32
    assert rearranged_distance('vrvbvg') == 33
    assert rearranged_distance('groovyyoyo') == 55
    assert rearranged_distance('roygbvroygbvroygbv') == 103
    main()
