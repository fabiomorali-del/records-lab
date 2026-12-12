"""Busca por pesos (estilo NuMVC) paralelizada. Metodo diferente do greedy puro.
Hipotese: o teto de 41/45 era do metodo, nao da matematica.
"""
import itertools, random, time, sys
from multiprocessing import Pool

def build(n):
    pts=list(itertools.product(range(3),repeat=n)); idx={p:i for i,p in enumerate(pts)}
    N=len(pts); tri=[]
    for i in range(N):
        a=pts[i]
        for j in range(i+1,N):
            b=pts[j]
            c=tuple((-(a[k]+b[k]))%3 for k in range(n)); k=idx[c]
            if k>j: tri.append((i,j,k))
    return pts,tri

def worker(args):
    n, seed, seconds = args
    pts,tri=build(n); N=len(pts)
    inc=[[] for _ in range(N)]
    for ti,(i,j,k) in enumerate(tri):
        inc[i].append(ti); inc[j].append(ti); inc[k].append(ti)
    rng=random.Random(seed)
    inS=[False]*N; size=0
    w=[1]*len(tri)
    best=0; bestS=None
    def add_ok(p):
        for ti in inc[p]:
            i,j,k=tri[ti]
            o=[x for x in (i,j,k) if x!=p]
            if all(inS[x] for x in o): return False
        return True
    order=list(range(N)); rng.shuffle(order)
    for p in order:
        if add_ok(p): inS[p]=True; size+=1
    t0=time.time()
    while time.time()-t0<seconds:
        viol=[ti for ti,(i,j,k) in enumerate(tri) if inS[i] and inS[j] and inS[k]]
        if not viol:
            if size>best:
                best=size; bestS=inS[:]
            outside=[x for x in range(N) if not inS[x]]
            if not outside: break
            rng.shuffle(outside)
            inS[outside[0]]=True; size+=1
            continue
        mw=max(w[t] for t in viol)
        cands=[t for t in viol if w[t]==mw]
        t_sel=rng.choice(cands)
        w[t_sel]+=1
        i,j,k=tri[t_sel]
        bp,bs=None,-1
        for p in (i,j,k):
            sc=1
            for t2 in inc[p]:
                a,b,c=tri[t2]
                if inS[a] and inS[b] and inS[c]: sc+=1
            sc+=rng.random()*0.9
            if sc>bs: bs,bp=sc,p
        inS[bp]=False; size-=1
    return best, bestS

def is_cap(S, n):
    L=[p for p in S]; st=set(L)
    for a in range(len(L)):
        for b in range(a+1,len(L)):
            x,y=L[a],L[b]
            c=tuple((-(x[k]+y[k]))%3 for k in range(n))
            if c in st: return False
    return True

if __name__=="__main__":
    n=int(sys.argv[1]); secs=float(sys.argv[2]); W=36
    params=[(n,i,secs) for i in range(W)]
    t0=time.time()
    with Pool(W) as pool: res=pool.map(worker, params)
    best=max(res,key=lambda r:r[0])
    known={3:9,4:20,5:45,6:112,7:236}
    S=[p for p,f in enumerate(best[1]) if f] if best[1] else []
    pts,_=build(n)
    ok=is_cap([pts[i] for i in S], n)
    print(f"n={n} melhor={best[0]} conhecido={known[n]} gap={best[0]-known[n]:+d} valido={ok} tempo={time.time()-t0:.0f}s")
