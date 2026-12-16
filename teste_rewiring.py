"""TESTE DECISIVO: P4 mede ARRANJO ou e' grau disfarcado?

O paper controla assim (linha 60): "Rewiring the connectome while preserving
every neuron's in- and out-degree reduced performance among unsynapsed pairs
from 0.603 to 0.517 (z = 11.4)."

Se P4 (A^2/(deg_i*deg_j)) colapsar para ~0.5 em conectomas reembaralhados, ele
usa a ESTRUTURA (quais neuronios estao ligados) -- achado real.
Se P4 ficar alto (~0.65) em grafos reembaralhados, ele so' usa o GRAU -- e' o
"degree-based predictor" que o paper ja' reportou como fraco (0.532), logo
prior art e nao achado novo.

Rewiring: troca de arestas (a->b, c->d) por (a->d, c->b), preservando grau de
entrada e saida de todo neuronio. Repito ate' 10x o numero de arestas.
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
    arestas=set()
    for row in csv.DictReader(io.StringIO(Path("results/herm_full_edgelist.csv").read_text())):
        s=(row.get("Source") or "").strip(); t=(row.get("Target") or "").strip()
        i,j=idx.get(s),idx.get(t)
        if i is None or j is None or i==j: continue
        arestas.add((i,j))
    return ids,dff,q,occ,arestas,N

def mat(arestas,N):
    A=[[0]*N for _ in range(N)]
    for i,j in arestas: A[i][j]=1
    return A

def mm(A,N):
    out=[[0]*N for _ in range(N)]
    for i in range(N):
        Ai=A[i]; oi=out[i]
        for k in range(N):
            if Ai[k]:
                Ak=A[k]
                for j in range(N):
                    if Ak[j]: oi[j]+=1
    return out

def rewire(arestas,N,rng,passeios=None):
    """Troca dupla preservando grau in/out. Retorna novo conjunto de arestas."""
    E=list(arestas); S=set(E)
    if passeios is None: passeios=10*len(E)
    for _ in range(passeios):
        a,b=rng.sample(E,2)
        a1,b1=a; a2,b2=b
        if a1==b2 or a2==b1: continue          # sem auto-laco
        if (a1,b2) in S or (a2,b1) in S: continue  # sem aresta duplicada
        S.discard((a1,b1)); S.discard((a2,b2))
        S.add((a1,b2)); S.add((a2,b1))
        E.remove((a1,b1)); E.remove((a2,b2)); E.append((a1,b2)); E.append((a2,b1))
    return S

def auc(scores,labels):
    p=sorted(zip(scores,labels)); n=len(p); r=[0.0]*n; i=0
    while i<n:
        j=i
        while j+1<n and p[j+1][0]==p[i][0]: j+=1
        m=(i+j)/2.0+1
        for k in range(i,j+1): r[k]=m
        i=j+1
    n1=sum(1 for _,l in p if l==1); n0=n-n1
    if n1==0 or n0==0: return float("nan")
    return (sum(r[k] for k in range(n) if p[k][1]==1)-n1*(n1+1)/2.0)/(n1*n0)

def avalia(A,pts,N):
    deg=[sum(A[i]) for i in range(N)]
    A2=mm(A,N)
    out={}
    out["A^1"]=auc([A[i][j] for i,j,_,_ in pts],[y for _,_,y,_ in pts])
    out["A^2"]=auc([A2[i][j] for i,j,_,_ in pts],[y for _,_,y,_ in pts])
    out["P4"]=auc([A2[i][j]/max(deg[i]*deg[j],1) for i,j,_,_ in pts],[y for _,_,y,_ in pts])
    # so' o estrato sem conexao direta NO GRAFO ORIGINAL
    return out,A2

def main():
    ids,dff,q,occ,arestas,N=carga()
    print(f"300 neuronios, {len(arestas)} arestas dirigidas (sem auto-laco)")
    A0=mat(arestas,N)
    pts=[]
    for i in range(N):
        for j in range(N):
            if i==j or occ[i][j]==0: continue
            y=1 if (q[i][j]<0.05 and dff[i][j]>0) else 0
            pts.append((i,j,y,float(occ[i][j])))
    print(f"pontos={len(pts):,} positivos={sum(p[2] for p in pts):,}")

    base,A2_0=avalia(A0,pts,N)
    print("\n=== GRAFO ORIGINAL (Cook 2019) ===")
    for k,v in base.items(): print(f"  {k:<6} AUC = {v:.4f}")

    # estrato sem conexao direta original
    estr=[p for p in pts if A0[p[0]][p[1]]==0]
    ye=[p[2] for p in estr]
    print(f"\n  estrato sem conexao direta: n={len(estr):,} pos={sum(ye):,}")
    deg=[sum(A0[i]) for i in range(N)]
    for nome,f in [("A^2",lambda i,j:A2_0[i][j]),("P4",lambda i,j:A2_0[i][j]/max(deg[i]*deg[j],1))]:
        print(f"    {nome:<5} AUC = {auc([f(i,j) for i,j,_,_ in estr],ye):.4f}")

    # ---- REWIRING ----
    print("\n=== GRAFOS REEMBARALHADOS (grau preservado) ===")
    print("  se P4 colapsar para ~0,5 aqui, ele mede ARRANJO. Se ficar alto, e' grau.")
    rng=random.Random(12345)
    resus=[]
    for t in range(8):
        Ar=mat(rewire(arestas,N,rng),N)
        # conferir preservacao de grau
        di0=[sum(A0[i]) for i in range(N)]; di1=[sum(Ar[i]) for i in range(N)]
        do0=[sum(A0[i][j] for i in range(N)) for j in range(N)]
        do1=[sum(Ar[i][j] for i in range(N)) for j in range(N)]
        ok = di0==di1 and do0==do1
        r,_=avalia(Ar,pts,N)
        resus.append(r)
        print(f"  rewire {t+1}: grau_preservado={ok}  A^1={r['A^1']:.4f}  A^2={r['A^2']:.4f}  P4={r['P4']:.4f}")

    print("\n=== RESUMO (media +- desvio sobre 8 reembaralhamentos) ===")
    for k in ["A^1","A^2","P4"]:
        v=[r[k] for r in resus]
        m=sum(v)/len(v)
        sd=math.sqrt(sum((x-m)**2 for x in v)/(len(v)-1))
        d=m-base[k]
        print(f"  {k:<5} original={base[k]:.4f}  reembaralhado={m:.4f}+-{sd:.4f}  queda={d:+.4f}")
        print(f"        {'COLAPSOU (mede estrutura)' if m<0.56 else 'SOBREVIVEU -- suspeita de grau'}")

    Path("results/rewiring.json").write_text(json.dumps(
        {"original":base,"rewired":[ {k:v for k,v in r.items()} for r in resus]},indent=2))

if __name__=="__main__": main()
