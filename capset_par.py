"""Busca paralela de cap sets: 36 nucleos, muitas restarts, kick grande.
Teste da hipotese: o limite do greedy (39/45, 78/112) e do metodo, nao da matematica.
"""
import itertools, random, time, sys
from multiprocessing import Pool

def build(n):
    pts = list(itertools.product(range(3), repeat=n))
    idx = {p:i for i,p in enumerate(pts)}
    N=len(pts)
    tri=set()
    for i in range(N):
        a=pts[i]
        for j in range(i+1,N):
            b=pts[j]
            c=tuple((-(a[k]+b[k]))%3 for k in range(n))
            k=idx[c]
            if k>j: tri.add((i,j,k))
            elif k==i or k==j: tri.add(tuple(sorted((i,j,k))))
    return pts, sorted(tri)

def worker(args):
    n, seed, seconds, kick = args
    pts, tri = build(n)
    N=len(pts)
    inc=[[] for _ in range(N)]
    for ti,(i,j,k) in enumerate(tri):
        inc[i].append(ti); inc[j].append(ti); inc[k].append(ti)
    rng=random.Random(seed)
    best=0; bestS=None
    t0=time.time()
    def greedy_from(Sset):
        S=list(Sset)
        outside=[p for p in range(N) if p not in Sset]
        rng.shuffle(outside)
        for p in outside:
            ok=True
            for ti in inc[p]:
                i,j,k=tri[ti]
                o=[x for x in (i,j,k) if x!=p]
                if all(x in Sset for x in o): ok=False;break
            if ok: Sset.add(p)
        return Sset
    while time.time()-t0<seconds:
        Sset=greedy_from(set())
        # kick-and-regreedy com perturbacao agressiva
        improved=True
        while improved and time.time()-t0<seconds:
            improved=False
            for _ in range(2):
                if len(Sset)<=kick: break
                L=list(Sset); rng.shuffle(L)
                keep=set(L[:-kick])
                before=len(Sset)
                Sset=greedy_from(keep)
                if len(Sset)>before: improved=True
        if len(Sset)>best:
            best=len(Sset); bestS=Sset
            if best >= {3:9,4:20,5:45,6:112}.get(n,10**9): break
    return best, sorted(bestS) if bestS else []

if __name__=="__main__":
    n=int(sys.argv[1]); secs=float(sys.argv[2]); workers=int(sys.argv[3])
    params=[(n, s, secs, rngkick) for s,rngkick in ((i, 3+i%6) for i in range(workers))]
    t0=time.time()
    with Pool(workers) as pool:
        results=pool.map(worker, params)
    best=max(results,key=lambda r:r[0])
    known={3:9,4:20,5:45,6:112,7:236}
    print(f"n={n}  melhor={best[0]}  conhecido={known.get(n,'?')}  "
          f"gap={best[0]-known.get(n,0):+d}  tempo={time.time()-t0:.0f}s  workers={workers}")
    print("S =", best[1] if n<=5 else "(omitido)")
