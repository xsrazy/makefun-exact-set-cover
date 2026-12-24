import os
import sys


def drop_dominated(masks):
    """Keep only masks that are not a subset of another kept mask."""
    masks.sort(key=int.bit_count, reverse=True)
    kept = []
    for m in masks:
        for k in kept:
            if m & ~k == 0:
                break
        else:
            kept.append(m)
    return kept


def packing_bound(u, conflict, limit):
    """Greedy set packing: elements no single subset covers two of.

    Picks the lowest set bit each round and removes everything that
    shares a subset with it. Stops early once the count passes limit.
    """
    count = 0
    while u:
        count += 1
        if count > limit:
            return count
        e = (u & -u).bit_length() - 1
        u &= ~conflict[e]
    return count


def solve_one(universe, masks):
    full = (1 << universe) - 1
    masks = list({m for m in masks if m})
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1
    if full in masks:
        return 1

    masks = drop_dominated(masks)

    # Element domination: element a is redundant when some other
    # element b is covered only by subsets that also cover a, since
    # covering b then covers a for free. Keep one of equal elements.
    cover = [0] * universe
    for i, m in enumerate(masks):
        bit = 1 << i
        x = m
        while x:
            low = x & -x
            cover[low.bit_length() - 1] |= bit
            x ^= low
    keep_elem = []
    for a in range(universe):
        ca = cover[a]
        redundant = False
        for b in range(universe):
            if b == a:
                continue
            cb = cover[b]
            if cb & ~ca == 0 and (cb != ca or b < a):
                redundant = True
                break
        if not redundant:
            keep_elem.append(a)

    if len(keep_elem) < universe:
        keep_mask = 0
        for a in keep_elem:
            keep_mask |= 1 << a
        masks = list({m & keep_mask for m in masks if m & keep_mask})
        masks = drop_dominated(masks)
    else:
        keep_elem = list(range(universe))

    # Remap elements rarest-first onto the low bits, so the least
    # significant set bit of an uncovered mask is its rarest element.
    # Frequencies are recounted on the restricted, re-dominated masks.
    freq = {a: 0 for a in keep_elem}
    for m in masks:
        x = m
        while x:
            low = x & -x
            freq[low.bit_length() - 1] += 1
            x ^= low
    order = sorted(keep_elem, key=lambda a: (freq[a], a))
    remap = [0] * universe
    for new_bit, a in enumerate(order):
        remap[a] = 1 << new_bit
    n = len(order)
    remapped = []
    for m in masks:
        r = 0
        x = m
        while x:
            low = x & -x
            r |= remap[low.bit_length() - 1]
            x ^= low
        remapped.append(r)
    masks = drop_dominated(list(set(remapped)))
    full = (1 << n) - 1
    if full in masks:
        return 1

    sizes = [m.bit_count() for m in masks]
    max_size = max(sizes)

    # conflict[e]: every element sharing some subset with e.
    # by_elem[e]: indices of the subsets containing e.
    conflict = [0] * n
    by_elem = [[] for _ in range(n)]
    elems = []
    for i, m in enumerate(masks):
        es = []
        x = m
        while x:
            low = x & -x
            e = low.bit_length() - 1
            es.append(e)
            conflict[e] |= m
            by_elem[e].append(i)
            x ^= low
        elems.append(es)

    # Fractional packing weights: w[e] >= 0 with the weights inside
    # any one subset summing to at most 1, so the weights of the
    # uncovered elements lower-bound the subsets still needed.
    # Built by starting from a uniform weight and raising elements
    # one at a time until some subset through them is saturated;
    # several starts and orders are tried and the heaviest kept.
    orders = [list(range(n)), list(range(n - 1, -1, -1)),
              sorted(range(n), key=lambda e: -len(by_elem[e]))]
    seed = 123456789
    for _ in range(5):
        order = list(range(n))
        for i in range(n - 1, 0, -1):
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            j = seed % (i + 1)
            order[i], order[j] = order[j], order[i]
        orders.append(order)
    best_w = None
    best_total = -1.0
    for alpha in (0.0, 0.4, 0.7, 0.85, 1.0):
        base = alpha / max_size
        for order in orders:
            w = [base] * n
            load = [base * s for s in sizes]
            for e in order:
                delta = 1.0
                for i in by_elem[e]:
                    slack = 1.0 - load[i]
                    if slack < delta:
                        delta = slack
                if delta > 1e-12:
                    w[e] += delta
                    for i in by_elem[e]:
                        load[i] += delta
            total = sum(w)
            if total > best_total:
                best_total = total
                best_w = w
    # Chunk tables so a weight sum over any mask is a few lookups.
    tables = []
    for start in range(0, n, 10):
        table = [0.0] * 1024
        for bits in range(1, 1024):
            low = bits & -bits
            e = start + low.bit_length() - 1
            table[bits] = table[bits ^ low] + (best_w[e] if e < n else 0.0)
        tables.append(table)

    def weight_bound(u):
        total = 0.0
        for table in tables:
            total += table[u & 1023]
            u >>= 10
        return int(total - 1e-9) + (1 if total - int(total) > 1e-9 else 0)

    # Upper bound: plain greedy plus randomised greedy restarts with
    # a fixed seed, each cleaned of redundant subsets.
    upper = n + 1
    for trial in range(25):
        uncovered = full
        chosen = []
        state = 987654321 + trial * 2654435761
        while uncovered:
            pick = -1
            pick_score = -1.0
            for i, m in enumerate(masks):
                gain = (m & uncovered).bit_count()
                if not gain:
                    continue
                if trial:
                    state = (state * 1103515245 + 12345) & 0x7FFFFFFF
                    score = gain * (0.65 + 0.7 * (state / 2147483648.0))
                else:
                    score = gain
                if score > pick_score:
                    pick_score = score
                    pick = i
            chosen.append(pick)
            uncovered &= ~masks[pick]
        cover_count = [0] * n
        for i in chosen:
            for e in elems[i]:
                cover_count[e] += 1
        kept_count = len(chosen)
        for i in reversed(chosen):
            if all(cover_count[e] >= 2 for e in elems[i]):
                kept_count -= 1
                for e in elems[i]:
                    cover_count[e] -= 1
        if kept_count < upper:
            upper = kept_count

    lower = max(-(-n // max_size), packing_bound(full, conflict, upper),
                weight_bound(full))
    if lower >= upper:
        return upper

    # prefix[k]: most elements any k subsets could cover together.
    prefix = [0]
    for s in sorted(sizes, reverse=True):
        prefix.append(prefix[-1] + s)

    cand_masks = [[masks[i] for i in by_elem[e]] for e in range(n)]
    while len(tables) < 4:
        tables.append([0.0] * 1024)
    t0, t1, t2, t3 = tables[:4]
    best = [upper]
    seen = {}

    def dfs(u, chosen, cand_masks=cand_masks, conflict=conflict,
            prefix=prefix, masks=masks, seen=seen, best=best,
            t0=t0, t1=t1, t2=t2, t3=t3):
        if not u:
            if chosen < best[0]:
                best[0] = chosen
            return
        room = best[0] - chosen
        if room <= 1:
            # One more subset would only tie the incumbent.
            if room == 1:
                for m in masks:
                    if u & ~m == 0:
                        best[0] = chosen + 1
                        return
            return
        if u.bit_count() > prefix[room - 1]:
            return
        if seen.get(u, 99) <= chosen:
            return
        seen[u] = chosen
        weight = (t0[u & 1023] + t1[(u >> 10) & 1023] +
                  t2[(u >> 20) & 1023] + t3[(u >> 30) & 1023])
        if weight > room - 1 + 1e-7:
            return
        # Packing bound, inlined: greedily take the lowest uncovered
        # element and drop everything sharing a subset with it.
        rest = u
        packed = 0
        while rest:
            packed += 1
            if packed >= room:
                return
            rest &= ~conflict[(rest & -rest).bit_length() - 1]
        e = (u & -u).bit_length() - 1
        # Branch candidates ordered by how much of u they cover, with
        # any candidate whose covered part is contained in another's
        # dropped: the larger one is never worse.
        cands = sorted(((m & u).bit_count(), m & u)
                       for m in cand_masks[e])
        kept = []
        for _, g in reversed(cands):
            for other in kept:
                if g & ~other == 0:
                    break
            else:
                kept.append(g)
        for g in kept:
            dfs(u & ~g, chosen + 1)

    dfs(full, 0)
    return best[0]


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 1
    answers = []
    for _ in range(nums[0]):
        universe, count = nums[pos], nums[pos + 1]
        pos += 2
        masks = []
        for _ in range(count):
            k = nums[pos]
            pos += 1
            mask = 0
            for _ in range(k):
                mask |= 1 << nums[pos]
                pos += 1
            masks.append(mask)
        answers.append(str(solve_one(universe, masks)))
    return "\n".join(answers) + "\n"


def main():
    inputs = []
    if os.path.isdir("/input"):
        inputs = sorted(f for f in os.listdir("/input") if f.endswith(".in"))
    if inputs:
        os.makedirs("/output", exist_ok=True)
        for name in inputs:
            with open(os.path.join("/input", name), "rb") as fh:
                result = solve(fh.read())
            out_path = os.path.join("/output", name[:-3] + ".out")
            with open(out_path, "w") as fh:
                fh.write(result)
            os.chmod(out_path, 0o644)
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
