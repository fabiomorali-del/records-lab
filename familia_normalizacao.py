"""CORRECAO DA L86 + FAMILIA CORRETA: o que e' P4, de verdade?

ERRO NA L86: escrevi que P4 = A^2/(deg_i*deg_j) e' a "probabilidade de colisao
de duas caminhadas aleatorias". E' FALSO.

  A^2[i][j] = sum_k A[i][k]*A[k][j]   -- caminhos i -> k -> j (um caminhante, 2 passos)
  colisao de dois caminhantes exigiria sum_k A[i][k]*A[j][k] = (A A^T)[i][j]

Entao P4 = A^2/(deg_i*deg_j) nao tem essa interpretacao. Aqui eu testo a
familia INTEIRA, com as normalizacoes corretas, e vejo qual e' a certa:

  R1  A^2/(deg_i*deg_j)       [P4, o que eu ja' medi -- sem interpretacao limpa]
  R2  P^2 = (D^-1 A)(D^-1 A)  [caminhada aleatoria DIRIGIDA, 2 passos, correto]
  R3  (A A^T)/(deg_i*deg_j)   [COLISAO de dois caminhantes -- a interpretacao certa]
  R4  (A A^T)/sqrt(deg_i*deg_j) [colisao, normalizacao simetrica]
  R5  cosseno dos perfis (A A^T)/sqrt(deg_i_out*deg_j_out)
  R6  P^2 simetrizado (P^2 + P^2^T)/2
  R7  PageRank personalizado truncado

Todas contra o mesmo gabarito. Reporto todas.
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
    A=[[0]*N for _ in range(N)]
    for row in csv.DictReader(io.StringIO(Path("results/herm_full_edgelist.csv").read_text())):
        s=(row.get("Source") or "").strip(); t=(row.get("Target") or "").strip()
        i,j=idx.get(s),idx.get(t)
        if i is None or j is None or i==j: continue
        A[i][j]=1
    return ids,dff,q,occ,A,N

def mm(X,Y,N):
    out=[[0.0]*N for _ in range(N)]
    for i in range(N):
        Xi=X[i]; oi=out[i]
        for k in range(N):
            a=Xi[k]
            if a:
                Yk=Y[k]
                for j in range(N):
                    b=Yk[j]
                    if b: oi[j]+=a*b
    return out

def transposta(X,N): return [[X[j][i] for j in range(N)] for i in range(N)]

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

def main():
    ids,dff,q,occ,A,N=carga()
    dout=[sum(A[i]) for i in range(N)]
    din=[sum(A[i][j] for i in range(N)) for j in range(N)]

    print("calculando matrizes...")
    A2=mm(A,A,N)                    # caminhos i->k->j
    At=transposta(A,N)
    AAt=mm(A,At,N)                  # fontes em comum (colisao de saida)
    AtA=mm(At,A,N)                  # alvos em comum
    # P = D^-1 A  (linha i dividida por dout[i])
    P=[[A[i][k]/max(dout[i],1) for k in range(N)] for i in range(N)]
    P2=mm(P,P,N)
    # Q = A D^-1  (coluna k dividida por dout[k]) -> P^2 = (D^-1 A)(D^-1 A)
    Dn=[[ (1.0/max(dout[k],1) if j==k else 0.0) for k in range(N)] for j in range(N)]
    AD=mm(A,Dn,N)
    P2b=mm(Dn,AD,N)                 # equivalente a D^-1 A D^-1 A
    def dif(X,Y):
        return max(abs(X[i][j]-Y[i][j]) for i in range(N) for j in range(N))
    print(f"  P^2 == D^-1 A D^-1 A ?  maxdiff = {dif(P2,P2b):.2e}")
    P2s=[[(P2[i][j]+P2[j][i])/2 for j in range(N)] for i in range(N)]

    pts=[]
    for i in range(N):
        for j in range(N):
            if i==j or occ[i][j]==0: continue
            y=1 if (q[i][j]<0.05 and dff[i][j]>0) else 0
            pts.append((i,j,y))
    yy=[p[2] for p in pts]
    print(f"pontos={len(pts):,} positivos={sum(yy):,}")

    def r1(i,j): return A2[i][j]/max(dout[i]*dout[j],1)
    def r2(i,j): return P2[i][j]
    def r3(i,j): return AAt[i][j]/max(dout[i]*dout[j],1)
    def r4(i,j): return AAt[i][j]/math.sqrt(max(dout[i]*dout[j],1))
    def r5(i,j): return AAt[i][j]/(math.sqrt(dout[i])*math.sqrt(dout[j])+1e-12)
    def r6(i,j): return P2s[i][j]
    def r7(i,j): return 0.1*A[i][j]+0.01*A2[i][j]

    cands=[("R1 A^2/(dout_i*dout_j)  [=P4]",r1),
           ("R2 P^2 caminhada aleatoria",r2),
           ("R3 (A A^T)/(dout_i*dout_j) COLISAO",r3),
           ("R4 (A A^T)/sqrt(d_i d_j)",r4),
           ("R5 cosseno de perfis de saida",r5),
           ("R6 P^2 simetrizado",r6),
           ("R7 0,1A+0,01A^2 (tipo paper)",r7),
           ("R8 A^2 puro (L85 baseline)",lambda i,j:A2[i][j]),
           ("R9 A^2/(dout_i*din_j)",lambda i,j:A2[i][j]/max(dout[i]*din[j],1)),
           ("R10 A^2/(din_i*din_j)",lambda i,j:A2[i][j]/max(din[i]*din[j],1)),
           ]

    print("\n" + "="*72)
    print(f"{'preditor':<40} {'AUC':>8}")
    print("="*72)
    res={}
    for nome,f in cands:
        a=auc([f(i,j) for i,j,_ in pts],yy)
        res[nome]=a
        print(f"{nome:<40} {a:>8.4f}")
    print("="*72)

    # estrato sem conexao direta
    estr=[(i,j,y) for i,j,y in pts if A[i][j]==0]
    ye=[p[2] for p in estr]
    print(f"\nESTRATO SEM CONEXAO DIRETA (n={len(estr):,}, pos={sum(ye):,})")
    print("-"*52)
    res2={}
    for nome,f in cands:
        a=auc([f(i,j) for i,j,_ in estr],ye)
        res2[nome]=a
        print(f"{nome:<40} {a:>8.4f}")

    melhor=max(res2.items(),key=lambda kv:kv[1])
    print(f"\nMELHOR no estrato: {melhor[0]} AUC={melhor[1]:.4f}")
    print(f"(paper reporta 0,603 para o operador de caminho completo; 0,601 para 2 passos)")

    Path("results/familia_normalizacao.json").write_text(
        json.dumps({"todos":res,"estrato":res2},indent=2))

if __name__=="__main__": main()
