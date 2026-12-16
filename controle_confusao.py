"""CONTROLE DE CONFUSAO: contagem de observacao (occ) e' um preditor mais forte?

O paper (Sale & Richardson 2026) reporta, na linha 62:
  "The observation count ... predicted detected responses on its own with an
   AUC of 0.709, higher than any structural predictor."

Se isso for verdade nos meus dados, a AUC 0.6438 do A^2 esta' inflada por vies
de amostragem: pares mais estimulados foram mais observados E tem mais chance de
ter resposta detectada. O paper controla isso comparando cada par respondedor
apenas com nao-respondedores de MESMA contagem de observacao (0.637 -> 0.615).

Este script faz o mesmo controle, e tambem:
  1. replica os numeros do paper usando o limiar DELES (q_eq_th), nao o meu 0.05
  2. reporta AUC da contagem de observacao sozinha
  3. AUC estratificada por occ (comparacao so' dentro do mesmo occ)
  4. Spearman(A^2, occ)
  5. testa se P4 sobrevive ao controle

Se P4 morre no estrato, ele e' vies de amostragem disfarcado.
"""
import csv, io, json, math
from collections import defaultdict
from pathlib import Path
import h5py

DATA = Path(".venv/lib/python3.14/site-packages/wormneuroatlas/data")

def carga():
    with h5py.File(DATA/"funatlas.h5","r") as f:
        ids=[x.decode() if isinstance(x,bytes) else str(x) for x in f["neuron_ids"][:]]
        dff=f["wt/dFF"][:]; q=f["wt/q"][:]; occ=f["wt/occ1"][:]
        qth=float(f["wt/q_eq_th"][()])
    N=len(ids); idx={n:i for i,n in enumerate(ids)}
    Ab=[[0]*N for _ in range(N)]
    for row in csv.DictReader(io.StringIO(Path("results/herm_full_edgelist.csv").read_text())):
        s=(row.get("Source") or "").strip(); t=(row.get("Target") or "").strip()
        i,j=idx.get(s),idx.get(t)
        if i is None or j is None: continue
        Ab[i][j]=1
    return ids,dff,q,occ,qth,Ab,N

def mm(A,B,N):
    out=[[0.0]*N for _ in range(N)]
    for i in range(N):
        Ai=A[i]; oi=out[i]
        for k in range(N):
            a=Ai[k]
            if a:
                Bk=B[k]
                for j in range(N):
                    if Bk[j]: oi[j]+=a*Bk[j]
    return out

def auc(scores,labels):
    p=sorted(zip(scores,labels)); n=len(p); r=[0.0]*n
    i=0
    while i<n:
        j=i
        while j+1<n and p[j+1][0]==p[i][0]: j+=1
        m=(i+j)/2.0+1
        for k in range(i,j+1): r[k]=m
        i=j+1
    n1=sum(1 for _,l in p if l==1); n0=n-n1
    if n1==0 or n0==0: return float("nan")
    return (sum(r[k] for k in range(n) if p[k][1]==1)-n1*(n1+1)/2.0)/(n1*n0)

def spearman(a,b):
    def ranks(v):
        idx=sorted(range(len(v)), key=lambda i:v[i]); r=[0.0]*len(v); i=0
        while i<len(v):
            j=i
            while j+1<len(v) and v[idx[j+1]]==v[idx[i]]: j+=1
            m=(i+j)/2.0+1
            for k in range(i,j+1): r[idx[k]]=m
            i=j+1
        return r
    ra,rb=ranks(a),ranks(b); n=len(a)
    ma=sum(ra)/n; mb=sum(rb)/n
    num=sum((ra[k]-ma)*(rb[k]-mb) for k in range(n))
    da=math.sqrt(sum((x-ma)**2 for x in ra)); db=math.sqrt(sum((x-mb)**2 for x in rb))
    return num/(da*db) if da*db else float("nan")

def main():
    ids,dff,q,occ,qth,Ab,N=carga()
    print(f"q_eq_th do artigo = {qth:.6g}")

    # ---- 1. replicar as definicoes do paper ----
    # paper: "1,098 of 28,989 observed ordered pairs showed a detected response"
    obs_pairs=0; pos_fdr=0; pos_qth=0; pos_lit=0
    for i in range(N):
        for j in range(N):
            if i==j: continue
            if occ[i][j]>0:
                obs_pairs+=1
                if q[i][j]<0.05 and dff[i][j]>0: pos_fdr+=1
                if q[i][j]<qth and dff[i][j]>0: pos_qth+=1
                if q[i][j]<qth: pos_lit+=1
    print(f"\nREPLICACAO DAS DEFINICOES (paper: 28.989 pares, 1.098 positivos)")
    print(f"  pares observados (occ>0)         = {obs_pairs:,}")
    print(f"  positivos q<0,05 & dFF>0         = {pos_fdr:,}")
    print(f"  positivos q<q_eq_th & dFF>0      = {pos_qth:,}")
    print(f"  positivos q<q_eq_th (sem sinal)  = {pos_lit:,}")

    deg=[sum(Ab[i]) for i in range(N)]
    A2=mm(Ab,Ab,N)
    A2n=[[A2[i][j]/max(deg[i]*deg[j],1) for j in range(N)] for i in range(N)]

    for rot, use_qth in [("MEU limiar q<0,05",False),("LIMIAR DO PAPER q<q_eq_th",True)]:
        pts=[]
        for i in range(N):
            for j in range(N):
                if i==j or occ[i][j]==0: continue
                if use_qth:
                    y=1 if (q[i][j]<qth and dff[i][j]>0) else 0
                else:
                    y=1 if (q[i][j]<0.05 and dff[i][j]>0) else 0
                pts.append((i,j,y,float(occ[i][j])))
        yy=[p[2] for p in pts]
        print(f"\n{'='*70}\n{rot}  n={len(pts):,}  positivos={sum(yy):,}\n{'='*70}")
        cands=[
            ("A^1 conexao direta",      lambda i,j: Ab[i][j]),
            ("A^2 caminhos 2 passos",   lambda i,j: A2[i][j]),
            ("P4 A^2/(deg_i*deg_j)",    lambda i,j: A2n[i][j]),
            ("CONTAGEM DE OBSERVACAO",  lambda i,j: float(occ[i][j])),
        ]
        for nome,fn in cands:
            a=auc([fn(i,j) for i,j,_,_ in pts], yy)
            print(f"  {nome:<26} AUC = {a:.4f}")

        # Spearman occ vs A^2
        s_occ=[p[3] for p in pts]; s_a2=[A2[p[0]][p[1]] for p in pts]
        print(f"\n  Spearman(occ, A^2)   = {spearman(s_occ,s_a2):+.4f}"
              f"   (paper: -0,04)")
        print(f"  Spearman(occ, A^2norm)= {spearman(s_occ,[A2n[p[0]][p[1]] for p in pts]):+.4f}")

        # ---- 3. AUC ESTRATIFICADA por occ: comparacao so' dentro do mesmo occ ----
        print(f"\n  AUC ESTRATIFICADA por contagem de observacao")
        strat=defaultdict(list)
        for i,j,yy_,o in pts: strat[o].append((i,j,yy_))
        # soma ponderada dos pares concordantes dentro de cada estrato
        num=0.0; den=0.0
        for o,lst in strat.items():
            n1=sum(1 for _,_,y in lst if y==1); n0=len(lst)-n1
            if n1==0 or n0==0: continue
            for nome,fn in [("A^2",lambda i,j:A2[i][j]),("P4",lambda i,j:A2n[i][j])]:
                pass
            w=n1*n0; den+=w
        for nome,fn in [("A^1",lambda i,j:Ab[i][j]),("A^2",lambda i,j:A2[i][j]),
                        ("P4",lambda i,j:A2n[i][j])]:
            num=0.0
            for o,lst in strat.items():
                n1=sum(1 for _,_,y in lst if y==1); n0=len(lst)-n1
                if n1==0 or n0==0: continue
                a=auc([fn(i,j) for i,j,_ in lst],[y for _,_,y in lst])
                if not math.isnan(a): num+=a*n1*n0
            print(f"    {nome:<8} = {num/den:.4f}  (estratos={len(strat)})")

if __name__=="__main__": main()
