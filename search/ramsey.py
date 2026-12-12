"""Incremental local search for two-colour Ramsey lower bounds.

A 2-colouring of K_n with no red K_r and no blue K_b proves R(r,b) > n.
The red graph is stored as a bitmask adjacency list.  Cost is
(#red K_r) + (#blue K_b); both sets are maintained incrementally, so flipping
one edge costs O(number of cliques through that edge) instead of O(n^k).

The searcher is a generator only.  Every candidate it reports is re-checked by
verifiers.verify_ramsey, which shares no code with this file.
"""

import itertools
import random
import time


def _pick(s, rng):
    """Uniform random element of a set without materialising a list."""
    if not s:
        return None
    i = rng.randrange(len(s))
    for j, x in enumerate(s):
        if j == i:
            return x
    return None


class RamseySearch:
    def __init__(self, n, r, b, seed=0, p=0.5):
        self.n, self.r, self.b = n, r, b
        self.rng = random.Random(seed)
        self.ALL = (1 << n) - 1
        self.adj = [0] * n
        for u in range(n):
            for v in range(u + 1, n):
                if self.rng.random() < p:
                    self.adj[u] |= 1 << v
                    self.adj[v] |= 1 << u
        self.red = set()
        self.blue = set()
        self.red_by_pair = {}
        self.blue_by_pair = {}
        self._scan()

    # -- enumeration inside an arbitrary vertex subset ----------------------

    def _sub_cliques(self, mask, k):
        if k <= 0:
            return [()]
        out = []

        def rec(chosen, cand):
            if len(chosen) == k:
                out.append(tuple(chosen))
                return
            m = cand
            while m:
                v = (m & -m).bit_length() - 1
                m ^= 1 << v
                if m.bit_count() < k - len(chosen) - 1:
                    return
                rec(chosen + (v,), m & self.adj[v])

        rec((), mask)
        return out

    def _sub_indep(self, mask, k):
        if k <= 0:
            return [()]
        out = []

        def rec(chosen, cand):
            if len(chosen) == k:
                out.append(tuple(chosen))
                return
            m = cand
            while m:
                v = (m & -m).bit_length() - 1
                m ^= 1 << v
                if m.bit_count() < k - len(chosen) - 1:
                    return
                rec(chosen + (v,), m & ~self.adj[v] & self.ALL)

        rec((), mask)
        return out

    def _scan(self):
        self.red = set(self._sub_cliques(self.ALL, self.r))
        self.blue = set(self._sub_indep(self.ALL, self.b))
        self.red_by_pair = {}
        self.blue_by_pair = {}
        for t in self.red:
            for p in itertools.combinations(t, 2):
                self.red_by_pair.setdefault(p, set()).add(t)
        for t in self.blue:
            for p in itertools.combinations(t, 2):
                self.blue_by_pair.setdefault(p, set()).add(t)

    # -- incremental updates -------------------------------------------------

    @staticmethod
    def _key(u, v):
        return (u, v) if u < v else (v, u)

    def delta(self, u, v):
        """Cost change if edge (u,v) flips. Does not mutate."""
        key = self._key(u, v)
        adding = not ((self.adj[u] >> v) & 1)
        removed = len(self.red_by_pair.get(key, ())) + len(self.blue_by_pair.get(key, ()))
        added = 0
        if adding:
            common = self.adj[u] & self.adj[v]
            added = len(self._sub_cliques(common, self.r - 2))
        else:
            common = ~(self.adj[u] | self.adj[v]) & self.ALL & ~((1 << u) | (1 << v))
            added = len(self._sub_indep(common, self.b - 2))
        return added - removed

    def apply(self, u, v):
        key = self._key(u, v)
        adding = not ((self.adj[u] >> v) & 1)
        if adding:
            self.adj[u] |= 1 << v
            self.adj[v] |= 1 << u
        else:
            self.adj[u] &= ~(1 << v)
            self.adj[v] &= ~(1 << u)

        for store, pool in ((self.red, self.red_by_pair), (self.blue, self.blue_by_pair)):
            for t in list(pool.get(key, ())):
                store.discard(t)
                for p in itertools.combinations(t, 2):
                    s = pool.get(p)
                    if s:
                        s.discard(t)

        if adding:
            common = self.adj[u] & self.adj[v]
            for extra in self._sub_cliques(common, self.r - 2):
                t = tuple(sorted((u, v) + extra))
                self.red.add(t)
                for p in itertools.combinations(t, 2):
                    self.red_by_pair.setdefault(p, set()).add(t)
        else:
            common = ~(self.adj[u] | self.adj[v]) & self.ALL & ~((1 << u) | (1 << v))
            for extra in self._sub_indep(common, self.b - 2):
                t = tuple(sorted((u, v) + extra))
                self.blue.add(t)
                for p in itertools.combinations(t, 2):
                    self.blue_by_pair.setdefault(p, set()).add(t)

    def cost(self):
        return len(self.red) + len(self.blue)

    def edges(self):
        out = []
        for u in range(self.n):
            m = self.adj[u]
            while m:
                v = (m & -m).bit_length() - 1
                m ^= 1 << v
                if u < v:
                    out.append((u, v))
        return out

    # -- search --------------------------------------------------------------

    def search(self, seconds=60.0, target=0, verbose=False,
               restart_after=4000, sample_edges=5):
        """Min-conflicts walk with restarts. Returns (best_cost, best_adj, iters)."""
        t0 = time.time()
        best = self.cost()
        best_adj = self.adj[:]
        it = 0
        stale = 0
        while time.time() - t0 < seconds:
            it += 1
            stale += 1
            c = self.cost()
            if c < best:
                best = c
                best_adj = self.adj[:]
                stale = 0
                if verbose:
                    print(f"    cost {best} at t+{time.time()-t0:.0f}s (it {it})", flush=True)
                if best <= target:
                    break
            if c == 0:
                break
            if stale > restart_after:
                self.__init__(self.n, self.r, self.b, self.rng.randrange(1 << 30))
                stale = 0
                continue

            # choose one violated structure, then the least damaging edge in it
            if self.red and (not self.blue or self.rng.random() < 0.5):
                t = _pick(self.red, self.rng)
            else:
                t = _pick(self.blue, self.rng)
            if t is None:
                continue
            cand = list(itertools.combinations(t, 2))
            if len(cand) > sample_edges:
                cand = self.rng.sample(cand, sample_edges)
            best_e, best_d = None, 1 << 30
            for e in cand:
                d = self.delta(*e)
                if d < best_d:
                    best_d, best_e = d, e
            if best_e is not None:
                self.apply(*best_e)
        return best, best_adj, it


def adj_to_edges(adj):
    return [(u, v) for u in range(len(adj)) for v in range(u + 1, len(adj))
            if (adj[u] >> v) & 1]
