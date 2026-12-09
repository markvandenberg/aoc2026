#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 1: Dusty Shed
"""
from collections import Counter

EXAMPLE = """57
57
55
57
76
78
57
45
43
78
43
76
43
78
57
45
57
76
43
43
76"""


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def parse_input(data):
    return [int(line) for line in data.split('\n') if line.strip()]


def part1(data):
    ids = parse_input(data)
    top3 = [count_id for count_id, _ in Counter(ids).most_common(3)]
    result = 1
    for value in top3:
        result *= value
    return result


def part2(data):
    ids = parse_input(data)
    least3 = sorted(Counter(ids).items(), key=lambda kv: kv[1])[:3]
    result = 1
    for value, _ in least3:
        result *= value
    return result


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert part1(EXAMPLE) == 186276
    assert part2(EXAMPLE) == 193050
    main()
