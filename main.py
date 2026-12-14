#!/usr/bin/env python3
"""64-Maze Blitz solver: hybrid bidirectional BFS.

Reads a batch of mazes and writes, per maze, the minimum number of
4-directional steps from 'S' to 'E', or -1 if unreachable.

Input format: line 1 is T (1..64); each maze is 'R C' (2..120 each)
followed by R lines of C characters ('.' open, '#' wall, 'S', 'E').

Modes:
  * Grader: every <id>.in in $MAKEFUN_INPUT_DIR (default /input, or
    $INPUT_DIR) is solved into <id>.out in $MAKEFUN_OUTPUT_DIR
    (default /output, or $OUTPUT_DIR). Nothing else is written.
  * Sample/local: with no .in files present, read stdin, write stdout
    (python3 main.py < sample.txt).

Algorithm: bidirectional BFS, two engines picked by wall density.
Mostly-open grids use a bitboard (the whole grid as one Python int;
one BFS layer is four shifts + OR + AND in C). Walled mazes, where
the path is long and the frontier thin, use a flat padded bytearray
with unrolled neighbour checks. A bitboard search that runs past
400 layers (a long forced detour) falls back to the bytearray engine.
"""
import os
import sys

# '#' -> '0'; '.', 'S', 'E' -> '1'; anything else -> '0'.
_BIT_TABLE = bytes(49 if b in (46, 83, 69) else 48 for b in range(256))
# '#' -> 3 (blocked); everything else -> 0 (unseen). 1/2 mark the
# two BFS sides in the bytearray engine.
_WALL_TABLE = bytes(3 if b == 35 else 0 for b in range(256))


def solve_batch(data):
    """Solve one batch (bytes) -> list of int answers, one per maze."""
    tokens = data.split()
    if not tokens:
        return []
    t = int(tokens[0])
    answers = []
    pos = 1
    for _ in range(t):
        r = int(tokens[pos])
        c = int(tokens[pos + 1])
        pos += 2
        rows = tokens[pos:pos + r]
        pos += r
        joined = b"".join(rows)
        s_pos = joined.find(83)  # 'S'
        e_pos = joined.find(69)  # 'E'
        if s_pos < 0 or e_pos < 0:
            answers.append(-1)
            continue
        if s_pos == e_pos:
            answers.append(0)
            continue
        open_count = r * c - joined.count(35)  # '#'
        if open_count * 10 >= r * c * 7:
            ans = _solve_bitboard(joined, r, c, s_pos, e_pos)
            if ans is None:  # long detour: bytearray engine is faster
                ans = _solve_cells(rows, r, c, s_pos, e_pos)
        else:
            ans = _solve_cells(rows, r, c, s_pos, e_pos)
        answers.append(ans)
    assert len(answers) == t, "gate: one output line per maze"
    return answers


def _solve_bitboard(joined, r, c, s_pos, e_pos):
    """Bidirectional bitboard BFS. None if it exceeds 400 layers."""
    mask = int(joined.translate(_BIT_TABLE), 2)
    n = r * c
    s_bit = 1 << (n - 1 - s_pos)
    e_bit = 1 << (n - 1 - e_pos)
    # Edge masks stop <<1 / >>1 wrapping between rows: bit order is
    # row-major, first cell highest, so column 0 cells must not shift
    # left and column c-1 cells must not shift right.
    left = int((b"1" + b"0" * (c - 1)) * r, 2)
    right = int((b"0" * (c - 1) + b"1") * r, 2)
    full = (1 << n) - 1
    not_left = full ^ left
    not_right = full ^ right
    frontier_a = s_bit
    frontier_b = e_bit
    # Open cells not yet reached from each side. A new layer meets
    # the other side exactly when it hits ~rest_other (new cells are
    # open, so walls in ~rest_other cannot be among them).
    rest_a = mask ^ s_bit
    rest_b = mask ^ e_bit
    dist_a = 0
    dist_b = 0
    steps = 0
    while frontier_a and frontier_b:
        steps += 1
        if steps > 400:
            return None
        if steps & 1:
            f = frontier_a
            new = (((f & not_left) << 1) | ((f & not_right) >> 1)
                   | (f << c) | (f >> c)) & rest_a
            dist_a += 1
            if new & ~rest_b:
                return dist_a + dist_b
            rest_a ^= new
            frontier_a = new
        else:
            f = frontier_b
            new = (((f & not_left) << 1) | ((f & not_right) >> 1)
                   | (f << c) | (f >> c)) & rest_b
            dist_b += 1
            if new & ~rest_a:
                return dist_a + dist_b
            rest_b ^= new
            frontier_b = new
    return -1


def _solve_cells(rows, r, c, s_pos, e_pos):
    """Bidirectional BFS on a flat padded bytearray.

    Cell values: 0 unseen, 1 reached from S, 2 reached from E,
    3 wall/border. The wall border removes all bounds checks.
    """
    w = c + 2
    seen = bytearray(b"\x03" * w)
    for row in rows:
        seen += b"\x03" + row.translate(_WALL_TABLE) + b"\x03"
    seen += b"\x03" * w
    start = (s_pos // c + 1) * w + s_pos % c + 1
    exit_ = (e_pos // c + 1) * w + e_pos % c + 1
    seen[start] = 1
    seen[exit_] = 2
    frontier_a = [start]
    frontier_b = [exit_]
    dist_a = 0
    dist_b = 0
    while frontier_a and frontier_b:
        if len(frontier_a) <= len(frontier_b):
            dist_a += 1
            new = []
            append = new.append
            for p in frontier_a:
                q = p - 1
                v = seen[q]
                if v == 0:
                    seen[q] = 1
                    append(q)
                elif v == 2:
                    return dist_a + dist_b
                q = p + 1
                v = seen[q]
                if v == 0:
                    seen[q] = 1
                    append(q)
                elif v == 2:
                    return dist_a + dist_b
                q = p - w
                v = seen[q]
                if v == 0:
                    seen[q] = 1
                    append(q)
                elif v == 2:
                    return dist_a + dist_b
                q = p + w
                v = seen[q]
                if v == 0:
                    seen[q] = 1
                    append(q)
                elif v == 2:
                    return dist_a + dist_b
            frontier_a = new
        else:
            dist_b += 1
            new = []
            append = new.append
            for p in frontier_b:
                q = p - 1
                v = seen[q]
                if v == 0:
                    seen[q] = 2
                    append(q)
                elif v == 1:
                    return dist_a + dist_b
                q = p + 1
                v = seen[q]
                if v == 0:
                    seen[q] = 2
                    append(q)
                elif v == 1:
                    return dist_a + dist_b
                q = p - w
                v = seen[q]
                if v == 0:
                    seen[q] = 2
                    append(q)
                elif v == 1:
                    return dist_a + dist_b
                q = p + w
                v = seen[q]
                if v == 0:
                    seen[q] = 2
                    append(q)
                elif v == 1:
                    return dist_a + dist_b
            frontier_b = new
    return -1


def main():
    in_dir = (os.environ.get("MAKEFUN_INPUT_DIR")
              or os.environ.get("INPUT_DIR") or "/input")
    out_dir = (os.environ.get("MAKEFUN_OUTPUT_DIR")
               or os.environ.get("OUTPUT_DIR") or "/output")
    names = []
    if os.path.isdir(in_dir):
        names = sorted(n for n in os.listdir(in_dir)
                       if n.endswith(".in"))
    if names:
        os.makedirs(out_dir, exist_ok=True)
        for name in names:
            with open(os.path.join(in_dir, name), "rb") as fh:
                answers = solve_batch(fh.read())
            with open(os.path.join(out_dir, name[:-3] + ".out"),
                      "w") as fh:
                fh.write("".join("%d\n" % a for a in answers))
        return
    data = sys.stdin.buffer.read()
    if data.strip():
        answers = solve_batch(data)
        sys.stdout.write("".join("%d\n" % a for a in answers))


if __name__ == "__main__":
    main()
