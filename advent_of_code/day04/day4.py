#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 4: Perilous Pier
"""

EXAMPLE = """rgbrgbrgbr
?rv
o??v???y
??bg?v??
??b?????
???"""


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def min_instructions(barcode):
    n = len(barcode)
    for k in range(1, n + 1):
        classes = [set() for _ in range(k)]
        for i, ch in enumerate(barcode):
            if ch != '?':
                classes[i % k].add(ch)
        if all(len(cls) <= 1 for cls in classes):
            return k
    return n


def part1(data):
    return sum(min_instructions(line) for line in data.split('\n') if line.strip())


def part2(data):
    barcode = ''.join(line.strip() for line in data.split('\n') if line.strip())
    return min_instructions(barcode)


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert min_instructions('rgbrgbrgbr') == 3
    assert min_instructions('?rv') == 2
    assert min_instructions('o??v???y') == 5
    assert min_instructions('??bg?v??') == 4
    assert min_instructions('??b?????') == 1
    assert min_instructions('???') == 1
    assert part1(EXAMPLE) == 16
    EXAMPLE2 = """rro??
?g
?g???
??r?????
??g?
??
yy?v?o
???v
b?g??
?y??v?or
????r?o
??
?????
?r??v?r"""
    assert part2(EXAMPLE2) == 16
    main()
