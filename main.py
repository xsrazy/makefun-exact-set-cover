import os
import sys

sys.setrecursionlimit(10000)
_pc = int.bit_count


def _dominate(masks):
    """Drop subsets dominated by another kept set (input deduped, no empties)."""
    masks.sort(key=_pc, reverse=True)
    kept = []
    for s in masks:
        for t in kept:
            if s | t == t:
                break
        else:
            kept.append(s)
    return kept


def solve_one(U, masks):
    if U == 0:
        return 0
    full = (1 << U) - 1
    # Dedupe, drop empty sets.
    masks = list({m for m in masks if m})
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1
    # Dominated subsets (largest first).
    masks = _dominate(masks)

    # Element domination: a is redundant if some b != a has
    # cover(b) subset of cover(a) (covering b then covers a for free).
    # cover[e] = bitmask over set indices containing e.
    cover = [0] * U
    for i, m in enumerate(masks):
        bit = 1 << i
        x = m
        while x:
            lsb = x & -x
            cover[lsb.bit_length() - 1] |= bit
            x ^= lsb
    keep_elem = []
    for a in range(U):
        ca = cover[a]
        redundant = False
        for b in range(U):
            if b == a:
                continue
            cb = cover[b]
            if cb | ca == ca and (cb != ca or b < a):
                redundant = True
                break
        if not redundant:
            keep_elem.append(a)
    if not keep_elem:
        return 1 if masks else 0
    keep_mask = 0
    for e in keep_elem:
        keep_mask |= 1 << e
    # Restrict to surviving elements and re-dominate.
    masks = _dominate(list({m & keep_mask for m in masks if m & keep_mask}))

    # Remap rarest-first: rarest element gets the lowest bit, so the
    # least-significant-bit branching below hits rare elements first.
    freq = {e: 0 for e in keep_elem}
    for m in masks:
        x = m
        while x:
            lsb = x & -x
            freq[lsb.bit_length() - 1] += 1
            x ^= lsb
    order = sorted(keep_elem, key=lambda e: freq[e])
    n = len(order)
    remap = [0] * U
    for new_bit, e in enumerate(order):
        remap[e] = 1 << new_bit
    new_masks = []
    for m in masks:
        nm = 0
        x = m
        while x:
            lsb = x & -x
            nm |= remap[lsb.bit_length() - 1]
            x ^= lsb
        new_masks.append(nm)
    masks = _dominate(list(set(new_masks)))
    full = (1 << n) - 1

    sizes = sorted((_pc(m) for m in masks), reverse=True)
    max_size = sizes[0]
    # prefix[k] = total elements the k largest sets could cover.
    prefix = [0] * (len(sizes) + 1)
    for i, s in enumerate(sizes):
        prefix[i + 1] = prefix[i] + s

    # Greedy upper bound.
    uncovered = full
    ub = 0
    while uncovered:
        best_gain = -1
        best = 0
        for m in masks:
            gain = _pc(m & uncovered)
            if gain > best_gain:
                best_gain = gain
                best = m
        uncovered &= ~best
        ub += 1

    # conflict[e] = union of all sets containing e. A packing picks
    # elements pairwise sharing no set; its size lower-bounds the answer.
    conflict = [0] * n
    for m in masks:
        x = m
        while x:
            lsb = x & -x
            conflict[lsb.bit_length() - 1] |= m
            x ^= lsb

    def packing(u, cap):
        """Greedy packing by lowest set bit; early-exit once over cap."""
        cnt = 0
        while u:
            cnt += 1
            if cnt > cap:
                return cnt
            u &= ~conflict[(u & -u).bit_length() - 1]
        return cnt

    lb = -(-n // max_size)
    p = packing(full, ub)
    if p > lb:
        lb = p
    if lb >= ub:
        return ub

    # Candidates per element, pre-sorted by set size descending.
    by_elem = [[] for _ in range(n)]
    for m in masks:  # masks already size-descending after _dominate
        x = m
        while x:
            lsb = x & -x
            by_elem[lsb.bit_length() - 1].append(m)
            x ^= lsb

    memo = {}  # uncovered mask -> largest k proven impossible

    def dfs(u, k):
        if not u:
            return True
        if k == 0:
            return False
        if _pc(u) > prefix[k]:
            return False
        failed = memo.get(u, -1)
        if failed >= k:
            return False
        # Packing bound, early-exit as soon as it exceeds k.
        cnt = 0
        x = u
        while x:
            cnt += 1
            if cnt > k:
                if k > failed:
                    memo[u] = k
                return False
            x &= ~conflict[(x & -x).bit_length() - 1]
        e = (u & -u).bit_length() - 1
        if k == 1:
            for s in by_elem[e]:
                if s | u == s:
                    return True
            memo[u] = 1
            return False
        for s in by_elem[e]:
            if dfs(u & ~s, k - 1):
                return True
        if k > failed:
            memo[u] = k
        return False

    # IDA: try k = LB, LB+1, ... until a cover of that size exists.
    for k in range(lb, ub):
        if dfs(full, k):
            return k
    return ub


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 1
    out = []
    for _ in range(nums[0]):
        U, M = nums[pos], nums[pos + 1]
        pos += 2
        masks = []
        for _ in range(M):
            k = nums[pos]
            pos += 1
            m = 0
            for j in range(pos, pos + k):
                m |= 1 << nums[j]
            pos += k
            masks.append(m)
        out.append(str(solve_one(U, masks)))
    return "\n".join(out) + "\n"


def main():
    in_dir = "/input"
    name = None
    try:
        for f in sorted(os.listdir(in_dir)):
            if f.endswith(".in"):
                name = f
                break
    except OSError:
        name = None
    if name is not None:
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        result = solve(data)
        os.makedirs("/output", exist_ok=True)
        out_path = os.path.join("/output", name[:-3] + ".out")
        with open(out_path, "w") as fh:
            fh.write(result)
        os.chmod(out_path, 0o644)
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
