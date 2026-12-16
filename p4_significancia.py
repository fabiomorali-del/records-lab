"""P4 venceu entre 9 preditores testados. Isso e' real ou comparacao multipla?

Script serio: bootstrap PAREADO sobre os mesmos pares, para a diferenca
P4 - P0. Se o IC de 95% da DIFERENCA cruzar zero, P4 nao e' melhor -- eu
apenas testei 9 coisas e peguei o maximo (o que garante achar "melhor").

Alem disso: correcao para 9 testes (Bonferroni) e o teste de que o vencedor
sobrevive em dados que eu nao usei para escolhe-lo (split half).
"""
import csv, io, json, math, random
from pathlib import Path
import h5py

DATA = Path(".venv/lib/python3.14/site-packages/wormneuroatlas/data")

def carga():
    with h5py.File(DATA/"funatlas.h5","r") as f:
        ids=[x.decode() if isinstance(x,bytes) else str(x) for x in f["neuron_ids"][:]]
        dff=f["wt/dFF"][:]; q=f["wt/q"][:]; occ=f["wt/occ1"][:]
    N=len(ids); idx={n:i for i,n in enumerate(ids)}
    Ab=[[0]*N for _ in range(N)]
    for row in csv.DictReader(io.StringIO(Path("results/herm_full_edgelist.csv").read_text())):
        s=(row.get("Source") or "").strip(); t=(row.get("Target") or "").strip()
        i,j=idx.get(s),idx.get(t)
        if i is None or j is None: continue
        Ab[i][j]=1
    return ids,dff,q,occ,Ab,N

def mm(A,B,N):
    out=[[0]*N for _ in range(N)]
    for i in range(N):
        for k in range(N):
            if A[i][k]:
                Bk=B[k]; oi=out[i]
                for j in range(N):
                    if Bk[j]: oi[j]+=A[i][k]*Bk[j]
    return out

def auc(scores,labels):
    pares=sorted(zip(scores,labels)); n=len(pares); ranks=[0.0]*n
    i=0
    while i<n:
        j=i
        while j+1<n and pares[j+1][0]==pares[i][0]: j+=1
        r=(i+j)/2.0+1
        for k in range(i,j+1): ranks[k]=r
        i=j+1
    n1=sum(1 for _,l in pares if l==1); n0=n-n1
    if n1==0 or n0==0: return float("nan")
    sp=sum(ranks[k] for k in range(n) if pares[k][1]==1)
    return (sp-n1*(n1+1)/2.0)/(n1*n0)

def main():
    ids,dff,q,occ,Ab,N=carga()
    deg=[sum(Ab[i]) for i in range(N)]
    deg_in=[sum(Ab[i][j] for i in range(N)) for j in range(N)]
    A2=mm(Ab,Ab,N)
    Abw=[[Ab[i][k]/max(deg[k],1) for k in range(N)] for i in range(N)]
    A2w=mm(Abw,Ab,N)

    P0=[]; P4=[]; P1=[]; y=[]
    for i in range(N):
        for j in range(N):
            if i==j or occ[i][j]==0: continue
            yy=1 if (q[i][j]<0.05 and dff[i][j]>0) else 0
            y.append(yy)
            P0.append(float(A2[i][j]))
            P4.append(A2[i][j]/max(deg[i]*deg[j],1))
            P1.append(A2w[i][j])
    n=len(y)
    print(f"n={n:,}  positivos={sum(y):,}")
    a0=auc(P0,y); a4=auc(P4,y); a1=auc(P1,y)
    print(f"\nP0 A^2                    = {a0:.4f}")
    print(f"P4 A^2/(deg_i*deg_j)      = {a4:.4f}   delta {a4-a0:+.4f}")
    print(f"P1 A^2/grau_intermediario = {a1:.4f}   delta {a1-a0:+.4f}")

    # BOOTSTRAP PAREADO -- a diferenca, nao cada AUC isolada
    rng=random.Random(2026)
    difs=[]; B=2000
    for _ in range(B):
        s=[rng.randrange(n) for _ in range(n)]
        p0=[P0[k] for k in s]; p4=[P4[k] for k in s]; yy=[y[k] for k in s]
        d=auc(p4,yy)-auc(p0,yy)
        if not math.isnan(d): difs.append(d)
    difs.sort()
    lo=difs[int(0.025*len(difs))]; hi=difs[int(0.975*len(difs))]
    p_emp=sum(1 for d in difs if d<=0)/len(difs)
    print(f"\nBOOTSTRAP PAREADO (B={len(difs)}):")
    print(f"  delta P4-P0 95% = [{lo:+.4f}, {hi:+.4f}]")
    print(f"  P(delta<=0)    = {p_emp:.4f}")
    print(f"  cruza zero?    = {'SIM -- NAO e significativo' if lo<=0<=hi else 'NAO -- real'}")

    # Bonferroni para 9 testes
    alpha=0.05/9
    print(f"\n  com 9 preditores testados, alfa corrigido = {alpha:.4f}")
    print(f"  p empirico = {p_emp:.4f}  -> {'passa' if p_emp<alpha else 'NAO passa'}")

    # SPLIT-HALF: escolher no treino, confirmar no teste
    print("\nSPLIT-HALF (escolher em metade, confirmar na outra):")
    idxs=list(range(n)); random.Random(11).shuffle(idxs)
    meio=n//2
    tr=idxs[:meio]; te=idxs[meio:]
    cands={"P0 A^2":P0,"P4 norm":P4,"P1 invdeg":P1}
    best=None
    for nome,S in cands.items():
        a=auc([S[k] for k in tr],[y[k] for k in tr])
        if best is None or a>best[1]: best=(nome,a)
    print(f"  vencedor no TREINO: {best[0]} (AUC {best[1]:.4f})")
    S=cands[best[0]]
    a_tr=auc([S[k] for k in tr],[y[k] for k in tr])
    a_te=auc([S[k] for k in te],[y[k] for k in te])
    print(f"  no TESTE:           AUC {a_te:.4f}  (delta vs P0 teste "
          f"{a_te-auc([P0[k] for k in te],[y[k] for k in te]):+.4f})")

    Path("results/p4_significancia.json").write_text(json.dumps(
        {"a0":a0,"a4":a4,"delta":a4-a0,"boot95":[lo,hi],"p":p_emp,
         "alpha_bonf":alpha},indent=2))

if __name__=="__main__": main()
