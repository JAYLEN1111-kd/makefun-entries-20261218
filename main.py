# Futoshiki solver: bitmask domains, inequality bound propagation,
# MRV backtracking with forward checking. Fastest wins.
import os
import sys

sys.setrecursionlimit(10000)


def solve_one(N, grid, pairs):
    M = N * N
    FULL = (1 << (N + 1)) - 2  # bits 1..N
    row_of = [i // N for i in range(M)]
    col_of = [i % N for i in range(M)]

    # Inequality neighbours: less[i] must be > i, greater[i] must be < i.
    less = [[] for _ in range(M)]
    greater = [[] for _ in range(M)]
    for a, b in pairs:  # grid[a] < grid[b]
        less[a].append(b)
        greater[b].append(a)
    degree = [len(less[i]) + len(greater[i]) for i in range(M)]
    # Row/col peers for assignment elimination.
    peers = []
    for i in range(M):
        r, c = row_of[i], col_of[i]
        peers.append([r * N + cc for cc in range(N) if cc != c] +
                     [rr * N + c for rr in range(N) if rr != r])
    rows = [[r * N + c for c in range(N)] for r in range(N)]
    cols = [[r * N + c for r in range(N)] for c in range(N)]

    # Longest-chain bounds: lo = 1 + longest chain below, hi = N - longest above.
    lo = [0] * M
    hi = [0] * M

    def chain_lo(i):
        if lo[i]:
            return lo[i]
        lo[i] = 1  # cycle guard; valid puzzles are acyclic
        best = 0
        for p in greater[i]:
            v = chain_lo(p)
            if v > best:
                best = v
        lo[i] = best + 1
        return lo[i]

    def chain_hi(i):
        if hi[i]:
            return hi[i]
        hi[i] = N
        best = N + 1
        for s in less[i]:
            v = chain_hi(s)
            if v < best:
                best = v
        hi[i] = best - 1
        return hi[i]

    dom = [0] * M
    val = [0] * M
    row_used = [0] * N
    col_used = [0] * N
    for i in range(M):
        l = chain_lo(i)
        h = chain_hi(i)
        dom[i] = FULL & (((1 << (h + 1)) - 1) ^ ((1 << l) - 1))
        g = grid[i]
        if g:
            val[i] = g
            dom[i] = 1 << g
            row_used[row_of[i]] |= 1 << g
            col_used[col_of[i]] |= 1 << g

    def propagate(dom, val, row_used, col_used, queue):
        # Queue of cells whose domain shrank; consequences are applied on pop.
        # Invariant at fixpoint: dom excludes row/col assigned values and
        # respects inequality bounds against every neighbour.
        inqueue = bytearray(M)
        stack = []
        for i in queue:
            if not inqueue[i]:
                inqueue[i] = 1
                stack.append(i)
        while True:
            while stack:
                i = stack.pop()
                inqueue[i] = 0
                d = dom[i]
                if not d:
                    return False
                if d & (d - 1) == 0 and not val[i]:
                    # Naked single: assign and eliminate from row/col peers.
                    v = d.bit_length() - 1
                    val[i] = v
                    row_used[row_of[i]] |= d
                    col_used[col_of[i]] |= d
                    for p in peers[i]:
                        if not val[p] and dom[p] & d:
                            dom[p] &= ~d
                            if not dom[p]:
                                return False
                            if not inqueue[p]:
                                inqueue[p] = 1
                                stack.append(p)
                elif val[i]:
                    # Already-assigned cell (given or branch): eliminate once
                    # from peers that still contain the value.
                    bit = 1 << val[i]
                    for p in peers[i]:
                        if not val[p] and dom[p] & bit:
                            dom[p] &= ~bit
                            if not dom[p]:
                                return False
                            if not inqueue[p]:
                                inqueue[p] = 1
                                stack.append(p)
                # Inequality bounds: i < b  =>  dom[b] > min(dom[i]);
                #                    a < i  =>  dom[a] < max(dom[i]).
                if less[i]:
                    mina = (d & -d).bit_length() - 1
                    keep = ~((1 << (mina + 1)) - 1)
                    for b in less[i]:
                        nb = dom[b] & keep
                        if nb != dom[b]:
                            if not nb:
                                return False
                            dom[b] = nb
                            if not inqueue[b]:
                                inqueue[b] = 1
                                stack.append(b)
                if greater[i]:
                    maxd = d.bit_length() - 1
                    keep = (1 << maxd) - 1
                    for a in greater[i]:
                        na = dom[a] & keep
                        if na != dom[a]:
                            if not na:
                                return False
                            dom[a] = na
                            if not inqueue[a]:
                                inqueue[a] = 1
                                stack.append(a)
            # Hidden singles in rows/cols, only once naked propagation stalls.
            found = False
            for units, used in ((rows, row_used), (cols, col_used)):
                for ui in range(N):
                    unit = units[ui]
                    missing = FULL & ~used[ui]
                    if not missing:
                        continue
                    count = [0] * (N + 1)
                    last = [-1] * (N + 1)
                    for i in unit:
                        if not val[i]:
                            d = dom[i] & missing
                            while d:
                                bit = d & -d
                                d ^= bit
                                v = bit.bit_length() - 1
                                count[v] += 1
                                last[v] = i
                    m = missing
                    while m:
                        bit = m & -m
                        m ^= bit
                        v = bit.bit_length() - 1
                        if count[v] == 0:
                            return False
                        if count[v] == 1:
                            i = last[v]
                            if not val[i]:
                                dom[i] = bit
                                found = True
                                if not inqueue[i]:
                                    inqueue[i] = 1
                                    stack.append(i)
            if not found:
                return True

    def search(dom, val, row_used, col_used):
        # MRV: smallest domain; tie-break by dynamic degree (unassigned
        # row/col/inequality neighbours), then static inequality degree.
        best = -1
        best_size = N + 1
        cands = []
        for i in range(M):
            if not val[i]:
                sz = dom[i].bit_count()
                if sz < best_size:
                    best_size = sz
                    cands = [i]
                elif sz == best_size:
                    cands.append(i)
        if not cands:
            return val
        if len(cands) == 1:
            best = cands[0]
        else:
            best_key = None
            for i in cands:
                dyn = 0
                for p in peers[i]:
                    if not val[p]:
                        dyn += 1
                key = (dyn, degree[i])
                if best_key is None or key > best_key:
                    best_key = key
                    best = i
        d = dom[best]
        r, c = row_of[best], col_of[best]
        while d:
            bit = d & -d
            d ^= bit
            dom2 = dom[:]
            val2 = val[:]
            ru2 = row_used[:]
            cu2 = col_used[:]
            v = bit.bit_length() - 1
            val2[best] = v
            dom2[best] = bit
            ru2[r] |= bit
            cu2[c] |= bit
            if propagate(dom2, val2, ru2, cu2, [best]):
                res = search(dom2, val2, ru2, cu2)
                if res is not None:
                    return res
        return None

    if not propagate(dom, val, row_used, col_used, range(M)):
        return val  # should not happen: unique solution guaranteed
    return search(dom, val, row_used, col_used)


def main():
    name = os.listdir('/input')[0]
    with open('/input/' + name, 'rb') as f:
        data = f.read()
    nums = list(map(int, data.split()))
    pos = 0
    T = nums[pos]
    pos += 1
    out_lines = []
    for _ in range(T):
        N = nums[pos]
        K = nums[pos + 1]
        pos += 2
        grid = nums[pos:pos + N * N]
        pos += N * N
        pairs = []
        for _ in range(K):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            pairs.append((r1 * N + c1, r2 * N + c2))
        sol = solve_one(N, grid, pairs)
        for r in range(N):
            out_lines.append(' '.join(map(str, sol[r * N:(r + 1) * N])))
    out_name = name[:-3] + '.out' if name.endswith('.in') else name + '.out'
    with open('/output/' + out_name, 'w') as f:
        f.write('\n'.join(out_lines) + '\n')


if __name__ == '__main__':
    main()
