"""HIPOTESE NOVA: o conectoma do C. elegans e' EXTREMAL para roteamento sem ambiguidade?

O paper pergunta "quao bem A^2 prediz?". Nao pergunta "por que a natureza escolheu
ESTE arranjo e nao outro".

PERGUNTA NOVA (Turán-type, nao esta' no paper):
  quantos pares (i,j) tem EXATAMENTE UM caminho de 2 passos?
  Isto e' "roteamento sem ambiguidade": o sinal de i a j passa por um unico
  intermediario, entao a origem e' identificavel.

Se o conectoma real tiver muito MAIS pares com A^2==1 que grafos reembaralhados
com o MESMO grau, entao o arranjo foi pressionado para roteamento unico --
uma propriedade de design que a predicao de AUC nao captura.

Se for igual aos reembaralhados, a hipotese morre (e reporto como negativo).

Medicoes:
  - #pares com A^2==1, ==2, ==3, >=4, ==0
  - fracao de pares "roteados sem ambiguidade" = A^2==1 / (pares alcancaveis)
  - comparacao com 12 reembaralhamentos preservando grau (z-score)
  - o teto teorico de pares com A^2==1 (limite de Zarankiewicz/Sidon!)
"""
import csv, io, json, math, random
from pathlib import Path
import h5py

DATA = Path(".venv/lib/python3.14/site-packages/wormneuroatlas/data")

def carga():
    with h5py.File(DATA/"funatlas.h5","r") as f:
        ids=[x.decode() if isinstance(x,bytes) else str(x) for x in f["neuron_ids"][:]]
        occ=f["wt/occ1"][:]
    N=len(ids); idx={n:i for i,n in enumerate(ids)}
    E=set()
    for row in csv.DictReader(io.StringIO(Path("results/herm_full_edgelist.csv").read_text())):
        s=(row.get("Source") or "").strip(); t=(row.get("Target") or "").strip()
        i,j=idx.get(s),idx.get(t)
        if i is None or j is None or i==j: continue
        E.add((i,j))
    return ids,occ,E,N

def mat(E,N):
    A=[[0]*N for _ in range(N)]
    for i,j in E: A[i][j]=1
    return A

def A2mat(A,N):
    out=[[0]*N for _ in range(N)]
    for i in range(N):
        Ai=A[i]; oi=out[i]
        for k in range(N):
            if Ai[k]:
                Ak=A[k]
                for j in range(N):
                    if Ak[j]: oi[j]+=1
    return out

def rewire(E,N,rng):
    L=list(E); S=set(E)
    for _ in range(10*len(E)):
        (a1,b1),(a2,b2)=rng.sample(L,2)
        if a1==b2 or a2==b1: continue
        if (a1,b2) in S or (a2,b1) in S: continue
        S.discard((a1,b1)); S.discard((a2,b2))
        S.add((a1,b2)); S.add((a2,b1))
        L.remove((a1,b1)); L.remove((a2,b2)); L.append((a1,b2)); L.append((a2,b1))
    return S

def estat(A2,N,E):
    """distribuicao de A^2 sobre pares nao-diretamente-ligados e i!=j."""
    hist={0:0,1:0,2:0,3:0,"4+":0}
    tot=0
    for i in range(N):
        for j in range(N):
            if i==j or (i,j) in E: continue
            tot+=1
            v=A2[i][j]
            if v>=4: hist["4+"]+=1
            else: hist[v]+=1
    unp=hist[1]; reach=tot-hist[0]
    return hist,tot,unp,(unp/reach if reach else float("nan"))

def main():
    ids,occ,E,N=carga()
    A=mat(E,N); A2=A2mat(A,N)
    print(f"300 neuronios, {len(E)} arestas dirigidas")

    hist,tot,unp,frac=estat(A2,N,E)
    print("\n=== CONECTOMA REAL (Cook 2019) ===")
    print(f"  pares nao-ligados i!=j           : {tot:,}")
    print(f"  A^2 == 0 (sem caminho)           : {hist[0]:,}")
    print(f"  A^2 == 1 (ROTA UNICA)            : {hist[1]:,}")
    print(f"  A^2 == 2                         : {hist[2]:,}")
    print(f"  A^2 == 3                         : {hist[3]:,}")
    print(f"  A^2 >= 4                         : {hist['4+']:,}")
    print(f"  fracao dos alcancaveis com rota unica: {100*frac:.2f}%")

    # reembaralhamentos
    print("\n=== REEMBARALHADOS (grau preservado, 12x) ===")
    rng=random.Random(999)
    unps=[]; fracs=[]; zeros=[]
    for t in range(12):
        Er=rewire(E,N,rng); Ar=mat(Er,N); A2r=A2mat(Ar,N)
        h2,tot2,u2,f2=estat(A2r,N,Er)
        unps.append(u2); fracs.append(f2); zeros.append(h2[0])
    def stat(name,base,vals):
        m=sum(vals)/len(vals)
        sd=math.sqrt(sum((x-m)**2 for x in vals)/(len(vals)-1)) if len(vals)>1 else 0
        z=(base-m)/sd if sd else float("inf")
        print(f"  {name:<34} real={base:>10,.0f}  reemb={m:>10,.0f}+-{sd:>7,.0f}  z={z:+.2f}")
        return z
    print()
    z1=stat("#pares A^2==1 (rota unica)",unp,unps)
    stat("#pares A^2==0 (sem caminho)",hist[0],zeros)
    mf=sum(fracs)/len(fracs)
    sdf=math.sqrt(sum((x-mf)**2 for x in fracs)/(len(fracs)-1))
    print(f"  {'fracao rota unica':<34} real={100*frac:>9.2f}%  reemb={100*mf:>9.2f}%+-{100*sdf:.2f}%  z={(frac-mf)/sdf:+.2f}")

    # teto teorico: Zarankiewicz / Sidon
    # Se A^2[i][j]==1 para todos, entao nenhum par de colunas de A tem 2 linhas em
    # comum -> A e' matriz de Zarankiewicz z(N;2). Para A com m arestas:
    # sum_{i<j} C(#intermediarios comuns,2) >= ...
    print("\n=== TETO TEORICO (Zarankiewicz/Sidon, ver L78/L79) ===")
    m=len(E)
    # numero de pares (i,j) nao-ligados com exatamente 1 caminho <= total de caminhos
    # total de caminhos de 2 passos = sum_k din_k*dout_k
    din=[sum(A[i][j] for i in range(N)) for j in range(N)]
    dout=[sum(A[i]) for i in range(N)]
    total_caminhos=sum(din[k]*dout[k] for k in range(N))
    print(f"  total de caminhos de 2 passos    : {total_caminhos:,}")
    print(f"  pares nao-ligados disponiveis    : {tot:,}")
    print(f"  razao caminhos/pares             : {total_caminhos/tot:.2f}")
    print(f"  -> com {total_caminhos/tot:.2f} caminhos por par em media, ter rota")
    print(f"     unica em {100*frac:.0f}% dos pares e' {'acima' if frac>0.5 else 'abaixo'} do esperado por sorteio")

    # teste de qualidade: a rota unica PREDIZ resposta?
    print("\n=== A ROTA UNICA PREDIZ RESPOSTA? ===")
    with h5py.File(DATA/"funatlas.h5","r") as f:
        dff=f["wt/dFF"][:]; q=f["wt/q"][:]
    import collections
    grp=collections.defaultdict(lambda:[0,0])
    for i in range(N):
        for j in range(N):
            if i==j or occ[i][j]==0 or (i,j) in E: continue
            v=min(A2[i][j],4)
            grp[v][0]+=1
            if q[i][j]<0.05 and dff[i][j]>0: grp[v][1]+=1
    print(f"  {'A^2':<6} {'n':>8} {'positivos':>10} {'taxa':>8}")
    for v in sorted(grp):
        n,p=grp[v]
        print(f"  {v:<6} {n:>8,} {p:>10,} {100*p/n:>7.2f}%")

    Path("results/roteamento_unico.json").write_text(json.dumps(
        {"real":{"unp":unp,"hist":{str(k):v for k,v in hist.items()},"frac":frac},
         "rewired":{"unp_mean":sum(unps)/len(unps),"unp_sd":math.sqrt(sum((x-sum(unps)/len(unps))**2 for x in unps)/(len(unps)-1)),"frac_mean":mf},
         "z_unp":z1},indent=2))

if __name__=="__main__": main()
