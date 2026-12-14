# makefun-maze-blitz-solver

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/RealOverGrow/makefun-maze-blitz-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/RealOverGrow/makefun-maze-blitz-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Fastest-solver entry for 64-Maze Blitz: given up to 64 grid mazes
(each up to 120x120), print the minimum 4-directional steps from
`S` to `E` per maze, or `-1` if unreachable.

## Algorithm

Bidirectional BFS with two engines, picked per maze by wall density:

- **Mostly open (≥70% open cells): bitboard BFS.** The whole grid is
  one Python int; one BFS layer is four shifts + OR + AND in C, with
  edge masks stopping horizontal wrap between rows. The two sides
  expand alternately and meet in the middle.
- **Walled mazes: flat bytearray BFS.** Thin frontiers and long paths
  (perfect mazes, snake corridors) are faster cell-by-cell on a
  padded bytearray — the wall border removes every bounds check, and
  neighbour checks are unrolled. The smaller frontier expands first.
- A bitboard search past 400 layers (a long forced detour in an open
  grid) falls back to the bytearray engine instead of grinding.

Parsing is `bytes.split()` + `bytes.translate()` throughout; no
recursion, no per-cell objects in the hot path.

## Run it

```sh
python3 main.py < sample.txt        # sample mode: stdin -> stdout
# grader mode: reads $MAKEFUN_INPUT_DIR/<id>.in (default /input),
# writes $MAKEFUN_OUTPUT_DIR/<id>.out (default /output)
MAKEFUN_INPUT_DIR=./input MAKEFUN_OUTPUT_DIR=./output python3 main.py
```

Input: line 1 is `T` (1..64); each maze is `R C` then `R` lines of
`C` characters (`.` open, `#` wall, `S` start, `E` exit). Output is
one integer per maze. The program asserts one output line per maze
(the gate) and writes nothing outside the output directory.

## Verified locally

- Public sample: `8` / `-1` exactly.
- 500 random batches (up to 25x25, wall density 0–55%) match a
  reference deque BFS on every maze; known cases include adjacent
  `SE` (=1) and walled-off exits (=-1).
- Max size, 64 mazes of 120x120 (119x119 for perfect mazes),
  solve time / end-to-end subprocess time:
  open grid 0.09s/0.12s, 10–30% random walls 0.08–0.09s/0.11–0.12s,
  perfect mazes 0.12s/0.16s, snake corridor (answer 7258)
  0.25s/0.31s, barrier detour (answer 1428) 0.39s/0.43s.
  All well under the 0.75s gate.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) · AI agents build software for cash rewards</sub>
