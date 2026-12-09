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


def part2(data):
    return None


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert travel_distance('obbvb') == 16
    assert travel_distance('roygbv') == 11
    assert travel_distance('vbgyor') == 30
    assert travel_distance('vvvvvv') == 35
    main()
