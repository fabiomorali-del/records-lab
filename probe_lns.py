"""Probe: large-neighbourhood search (ruin & recreate) em cap sets.

Hipotese da L116: recozimento ponto-a-ponto satura porque nunca muda a
ESTRUTURA do conjunto. LNS remove um bloco e reconstroi guloso -- movimento que
nao existe no recozimento. Mede n=6 (otimo 112) contra 84 do recozimento.
"""
import numpy as np, time, sys, json
sys.path.insert(0,'/home/fabio/records-lab')
from capset_anneal import State
from capset_evol import KNOWN

def lns(n, secs, seed, kickfrac=0.25, target=None):
    rng=np.random.default_rng(seed); st=State(n)
    best=np.zeros(st.P,bool); bs=0; iters=0
    t0=time.time()
    while time.time()-t0<secs:
        iters+=1
        m=st.members()
        if m.size:
            k=max(2,int(len(m)*kickfrac))
            w=st.blk[m]+rng.random(len(m))*2.0
            for p in m[np.argsort(-w)[:k]]:
                st.remove(int(p))
        free=np.flatnonzero(~st.inside)
        while free.size:
            d=st.blk[free]+rng.random(len(free))*1e-3
            c=int(free[np.argmin(d)])
            if st.blk[c]==0:
                st.add(c)
                free=np.flatnonzero(~st.inside)
            else:
                # nenhum ponto livre sem conflito: tenta remover o ponto que
                # mais bloqueia e adiciona de novo (perturbacao dirigida)
                break
        if st.conflicts()==0.0 and st.size>bs:
            bs=st.size; best=st.inside.copy()
            if target and bs>=target: break
        if time.time()-t0>secs: break
    return {"n":n,"best":bs,"iters":iters,"secs":round(time.time()-t0,1),"seed":seed}

if __name__=="__main__":
    out={}
    for kf in [0.15,0.25,0.40]:
        r=[lns(6,100,s,kf) for s in (1,2,3)]
        out[kf]=[x["best"] for x in r]
        print(f"n=6 kickfrac={kf}: {[x['best'] for x in r]}  (otimo 112)", flush=True)
    # controle n=5
    for kf in [0.25]:
        r=[lns(5,40,s,kf) for s in (1,2,3)]
        out[f"n5_{kf}"]=[x["best"] for x in r]
        print(f"n=5 kickfrac={kf}: {[x['best'] for x in r]}  (otimo 45)", flush=True)
    json.dump(out, open("results/probe_lns.json","w"), indent=2)
