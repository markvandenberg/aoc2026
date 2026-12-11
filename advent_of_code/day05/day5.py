#!/usr/bin/env python3
"""
Advent of Code 2026 - Day 5: Rhythmic Factory
"""
import re

EXAMPLE_BUTTONS = ['[9]', '[*9]', '[/2]', '[1->9]', '[oct]', '[bksp]']


def read_input(filename='input.txt'):
    with open(filename, 'r') as f:
        return f.read().strip()


def parse_buttons(data):
    return re.findall(r'\[[^\]]*\]', data)


def apply_button(value, button):
    if button == '[oct]':
        return int(oct(value)[2:]) if value > 0 else 0
    if button == '[bksp]':
        s = str(value)
        return int(s[:-1]) if len(s) > 1 else 0
    m = re.fullmatch(r'\[(\d+)\]', button)
    if m:
        a = m.group(1)
        if value == 0:
            return int(a)
        return int(str(value) + a)
    m = re.fullmatch(r'\[\*(\d+)\]', button)
    if m:
        return value * int(m.group(1))
    m = re.fullmatch(r'\[/(\d+)\]', button)
    if m:
        return value // int(m.group(1))
    m = re.fullmatch(r'\[(\d)->(\d)\]', button)
    if m:
        return int(str(value).replace(m.group(1), m.group(2)))
    raise ValueError(f'unknown button: {button}')


def apply_button_capped(value, button, max_digits=4):
    new_value = apply_button(value, button)
    if len(str(new_value)) > max_digits:
        return value
    return new_value


def reachable_sum(buttons, max_presses=3):
    seen = {0}
    frontier = {0}
    for _ in range(max_presses):
        nxt = set()
        for value in frontier:
            for button in buttons:
                nxt.add(apply_button(value, button))
        frontier = nxt - seen
        seen |= frontier
    return sum(seen)


def part1(data):
    return reachable_sum(parse_buttons(data))


def part2(data):
    buttons = parse_buttons(data)
    seen = {0}
    frontier = {0}
    while frontier:
        nxt = set()
        for value in frontier:
            for button in buttons:
                nxt.add(apply_button_capped(value, button))
        frontier = nxt - seen
        seen |= frontier
    return sum(seen)


def main():
    data = read_input()
    print(f"Part 1: {part1(data)}")
    print(f"Part 2: {part2(data)}")


if __name__ == "__main__":
    assert reachable_sum(EXAMPLE_BUTTONS) == 4268
    assert part2(' '.join(EXAMPLE_BUTTONS)) == 35332647
    main()
