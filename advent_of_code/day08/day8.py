#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 8: Word Pass
"""
import re

EXAMPLE = """Seed: abcde
Password start: 60
Password length: 8"""


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def parse_input(data):
    m = re.search(r'Seed: (\w+)', data)
    seed = m.group(1)
    start = int(re.search(r'Password start: (\d+)', data).group(1))
    length = int(re.search(r'Password length: (\d+)', data).group(1))
    return seed, start, length


def password(data):
    seed, start, length = parse_input(data)
    s = seed
    step = 1
    needed = start + length - 1
    while len(s) < needed:
        chunk = s[step - 1:step - 1 + step]
        s += chunk[::-1]
        step += 1
    return s[start - 1:start - 1 + length]


def part1(data):
    return password(data)


def part2(data):
    return None


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert password(EXAMPLE) == 'dceacbed'
    main()
