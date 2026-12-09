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


def char_at(seed, pos):
    """1-indexed character at position pos in the infinitely extended string."""
    import math
    base = len(seed)
    while pos > base:
        # find step N with L(N-1) < pos <= L(N), L(N) = base + N(N+1)/2
        n = math.ceil((math.isqrt(8 * (pos - base) + 1) - 1) / 2)
        while base + n * (n + 1) // 2 < pos:
            n += 1
        while n > 1 and base + (n - 1) * n // 2 >= pos:
            n -= 1
        l_prev = base + (n - 1) * n // 2
        k = pos - l_prev
        pos = 2 * n - k
    return seed[pos - 1]


def password_fast(data, start_offset=0):
    seed, start, length = parse_input(data)
    start += start_offset
    return ''.join(char_at(seed, start + i) for i in range(length))


def part1(data):
    return password(data)


def part2(data):
    return password_fast(data, start_offset=100000000000000)


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert password(EXAMPLE) == 'dceacbed'
    assert password_fast(EXAMPLE, start_offset=100000000000000) == 'edebcaac'
    assert password_fast(EXAMPLE) == 'dceacbed'
    main()
