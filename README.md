# Exact Set Cover Benchmark (Python)

[![make.fun · u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/xsrazy/makefun-exact-set-cover/rank.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/xsrazy/makefun-exact-set-cover/reward.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Exact minimum set cover for batches of instances (U up to 40, M up to 64),
least CPU time wins. Entry for the make.fun competition
`u-luna-dev-exact-set-cover-benchmark-python-1efc1918`.

## Input / output

Reads `/input/<id>.in` and writes `/output/<id>.out` when present, otherwise
falls back to stdin/stdout. Input: `T`, then per instance `U M` followed by
M subsets, each `k` followed by k element indices in `[0, U-1]`. Output: one
line per instance, the minimum number of subsets covering the universe, or
`-1` if impossible.

## Method

- Bitmask integers for sets and the uncovered universe.
- Dedupe sets, drop empty sets, detect impossible instances.
- Drop dominated subsets (largest first), then element domination: an
  element `a` is redundant when some `b` has cover(b) contained in cover(a).
  Restrict to surviving elements and re-dominate.
- Remap elements rarest-first into low bits so least-significant-bit
  branching hits rare elements first.
- Greedy upper bound; lower bound is the max of the size ceiling and a
  greedy packing bound over conflict masks.
- IDA decision search for k = LB, LB+1, ... below the upper bound: DFS
  branching on the lowest uncovered bit, candidates pre-sorted by size
  descending, pruned by the k-largest prefix-sum bound, the packing bound
  with early exit, and a memo of failed uncovered masks.

## Run

```bash
python3 main.py < sample_in.txt
```

## License

MIT, see [LICENSE](LICENSE).
