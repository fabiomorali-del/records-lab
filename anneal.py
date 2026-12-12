"""Simulated annealing com penalidade de violacao (formulacao de energia).
Objetivo diferente do greedy: permite estados invalidos e otimiza
E = -|S| + LAMBDA * (#triplas violadas). Resfria.
"""
import itertools, random, sys, math, time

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

def anneal(n, seconds=60, seed=0, lam=2.0):
    pts,tri=build(n); N=len(pts)
    inc=[[] for _ in range(N)]
    for ti,(i,j,k) in enumerate(tri):
        inc[i].append(ti); inc[j].append(ti); inc[k].append(ti)
    rng=random.Random(seed)
    inS=[rng.random()<0.5 for _ in range(N)]
    def viols():
        return [ti for ti,(i,j,k) in enumerate(tri) if inS[i] and inS[j] and inS[k]]
    def energy():
        return -sum(inS)+lam*len(viols())
    cur=energy(); best=float('inf'); bestS=None
    t0=time.time(); T0=2.0; T=T0
    steps=0
    while time.time()-t0<seconds:
        steps+=1
        T=max(0.02, T0*(1-(time.time()-t0)/seconds))
        p=rng.randrange(N)
        inS[p]=not inS[p]
        new=energy()
        d=new-cur
        if d<=0 or rng.random()<math.exp(-d/T):
            cur=new
            if new<best:
                best=new; bestS=inS[:]
        else:
            inS[p]=not inS[p]
    # repara bestS: remove pontos de triplas violadas ate ser cap
    S=set(i for i in range(N) if bestS[i])
    while True:
        v=[(i,j,k) for i,j,k in tri if i in S and j in S and k in S]
        if not v: break
        i,j,k=v[0]; S.discard(rng.choice([i,j,k]))
    # tenta readicionar
    for p in range(N):
        if p in S: continue
        if not any(all(x in S for x in (i,j,k)) for ti in inc[p] for i,j,k in [tri[ti]]):
            S.add(p)
    return len(S), sorted(S), steps

if __name__=="__main__":
    known={4:20,5:45,6:112}
    for n,secs in [(4,15),(5,60),(6,90)]:
        b,S,st=anneal(n,seconds=secs,seed=42)
        print(f"n={n}  SA={b}  conhecido={known[n]}  gap={b-known[n]:+d}  steps={st}")
        sys.stdout.flush()
