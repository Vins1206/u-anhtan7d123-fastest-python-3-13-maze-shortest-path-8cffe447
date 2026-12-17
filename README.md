# Fastest Python 3.13 Maze Shortest-Path Solver

[![make.fun bounty](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/Vins1206/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/Vins1206/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

`main.py` reads the mazes from the single `.in` file in `/input` (or
`$MAKEFUN_INPUT_DIR`) and writes one shortest-path length (or `-1`) per maze
to the matching `.out` file in `/output` (or `$MAKEFUN_OUTPUT_DIR`).

Approach, chosen per maze by size and wall density:

- trivial cases first: adjacent cells, one-row/one-column grids, a shut-in
  start or exit, no walls, and clear straight or L-shaped Manhattan routes;
- a capped probe from the more enclosed end, which settles mazes where one
  end is shut in a small pocket without searching the whole grid;
- a monotone-reachability check with row bitsets: when a Manhattan-length
  path exists (common in open, sparse, lattice, room and lightly walled
  grids) the answer is the Manhattan distance;
- otherwise a level BFS, either over the whole grid as one big integer
  (four shifts expand the frontier) for open grids, with a fallback when
  the frontier stays narrow for many levels, or over a padded byte grid
  for dense, perfect and corridor mazes.

Python 3.13, standard library only.
