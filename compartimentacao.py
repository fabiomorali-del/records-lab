"""O CONECTOMA E' MAIS COMPARTIMENTADO QUE O NULO DE MESMO GRAU?

O achado de roteamento_unico.py: real tem A^2==0 para 61.792/85.705 pares
(72,1%) vs 51.970+-107 (60,6%) nos reembaralhados -- z=+92. Menos caminhos.

Duas explicacoes concorrentes:
  (a) COMPARTIMENTACAO: o grafo esta dividido em grupos densos com poucas pontes.
      A troca dupla preserva grau mas destroi a modularidade, entao o nulo
      "espalha" arestas e cria caminhos que nao existem.
  (b) LOCALIDADE: as arestas reais ligam neuronios proximos em algum eixo
      (anatomico, de tipo celular), entao caminhos de 2 passos se concentram
      dentro de grupos e ha menos pares alcancaveis.

Estas duas fazem previsoes DIFERENTES:
  (a) alta modularidade E numero pequeno de componentes fortemente conexas grandes
  (b) mesma modularidade do nulo, mas distancias maiores dentro do grafo

Medicoes no real e em 12 reembaralhamentos (grau in/out preservado):
  1. numero de componentes fortemente conexas (SCC) e tamanho da maior
  2. numero de componentes fracamente conexas
  3. modularidade de Newman (Louvain deterministico por rotulagem)
  4. entropia espectral da Laplaciana simetrizada
  5. raio espectral (autovalor de Perron de A)
  6. diametro e distancia media dentro da maior SCC
  7. assortatividade por grau
"""
import csv, io, json, math, random
from collections import defaultdict, deque
from pathlib import Path
import h5py

DATA = Path(".venv/lib/python3.14/site-packages/wormneuroatlas/data")

def carga():
    with h5py.File(DATA/"funatlas.h5","r") as f:
        ids=[x.decode() if isinstance(x,bytes) else str(x) for x in f["neuron_ids"][:]]
    N=len(ids); idx={n:i for i,n in enumerate(ids)}
    E=set()
    for row in csv.DictReader(io.StringIO(Path("results/herm_full_edgelist.csv").read_text())):
        s=(row.get("Source") or "").strip(); t=(row.get("Target") or "").strip()
        i,j=idx.get(s),idx.get(t)
        if i is None or j is None or i==j: continue
        E.add((i,j))
    return ids,E,N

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

def adj(E,N):
    out=[[] for _ in range(N)]; inn=[[] for _ in range(N)]
    for i,j in E: out[i].append(j); inn[j].append(i)
    return out,inn

def scc(E,N):
    """Kosaraju iterativo."""
    out,inn=adj(E,N)
    vistos=[False]*N; ordem=[]
    for s in range(N):
        if vistos[s]: continue
        st=[(s,0)]; vistos[s]=True
        while st:
            u,k=st[-1]
            if k<len(out[u]):
                v=out[u][k]; st[-1]=(u,k+1)
                if not vistos[v]: vistos[v]=True; st.append((v,0))
            else:
                ordem.append(u); st.pop()
    comp=[-1]*N; c=0; tam=[]
    for s in reversed(ordem):
        if comp[s]!=-1: continue
        st=[s]; comp[s]=c; n=0
        while st:
            u=st.pop(); n+=1
            for v in inn[u]:
                if comp[v]==-1: comp[v]=c; st.append(v)
        tam.append(n); c+=1
    return tam

def cfc_fraca(E,N):
    """componentes fracamente conexas (ignora direcao)."""
    out,inn=adj(E,N)
    vistos=[False]*N; tam=[]
    for s in range(N):
        if vistos[s]: continue
        st=[s]; vistos[s]=True; n=0
        while st:
            u=st.pop(); n+=1
            for v in out[u]+inn[u]:
                if not vistos[v]: vistos[v]=True; st.append(v)
        tam.append(n)
    return tam

def louvain_det(E,N,seed=0):
    """rotulagem por propagacao de label, deterministico. Retorna modularidade."""
    rng=random.Random(seed)
    nbr=[set() for _ in range(N)]
    for i,j in E:
        nbr[i].add(j); nbr[j].add(i)
    lab=list(range(N))
    ordem=list(range(N)); rng.shuffle(ordem)
    for _ in range(30):
        mudou=0
        for u in ordem:
            if not nbr[u]: continue
            cnt=defaultdict(int)
            for v in nbr[u]: cnt[lab[v]]+=1
            melhor=max(cnt.items(),key=lambda kv:(kv[1],-kv[0]))
            if melhor[1]>cnt.get(lab[u],0):
                lab[u]=melhor[0]; mudou+=1
        if not mudou: break
    # modularidade de Newman sobre grafo nao-dirigido
    m2=2*len({(min(i,j),max(i,j)) for i,j in E})
    if m2==0: return 0.0,0
    k=defaultdict(int)
    for i,j in E:
        k[i]+=1; k[j]+=1
    Q=0.0; grupos=defaultdict(list)
    for u in range(N): grupos[lab[u]].append(u)
    for g,mem in grupos.items():
        S=set(mem)
        e=sum(1 for (i,j) in {(min(a,b),max(a,b)) for a,b in E} if i in S and j in S)
        d=sum(k[u] for u in mem)
        Q += e/m2 - (d/m2)**2
    return Q,len(grupos)

def laplaciana_simetrizada(E,N):
    """L = D - (A+A^T)/2 nao-normalizada -> autovalores por Jacobi (N=300)."""
    M=[[0.0]*N for _ in range(N)]
    for i,j in E:
        M[i][j]+=0.5; M[j][i]+=0.5
    L=[[0.0]*N for _ in range(N)]
    for i in range(N):
        d=sum(M[i])
        for j in range(N): L[i][j]=-M[i][j]
        L[i][i]=d
    # Jacobi
    A=[row[:] for row in L]
    for _ in range(60):
        # maior elemento fora da diagonal
        p,q,best=0,1,-1
        for i in range(N):
            for j in range(i+1,N):
                if abs(A[i][j])>best: best=abs(A[i][j]); p,q=i,j
        if best<1e-10: break
        app,aqq,apq=A[p][p],A[q][q],A[p][q]
        theta=0.5*math.atan2(2*apq,aqq-app) if abs(aqq-app)>1e-15 else math.pi/4
        c,s=math.cos(theta),math.sin(theta)
        for k in range(N):
            akp,akq=A[k][p],A[k][q]
            A[k][p]=c*akp-s*akq; A[k][q]=s*akp+c*akq
        for k in range(N):
            apk,aqk=A[p][k],A[q][k]
            A[p][k]=c*apk-s*aqk; A[q][k]=s*apk+c*aqk
    ev=sorted(max(A[i][i],0.0) for i in range(N))
    tot=sum(ev)
    if tot<=0: return 0.0
    # entropia de von Neumann normalizada
    H=0.0
    for x in ev:
        if x>1e-12:
            p=x/tot; H-=p*math.log(p)
    return H/math.log(N)

def perron(E,N,it=200):
    x=[1.0/math.sqrt(N)]*N
    out,inn=adj(E,N)
    for _ in range(it):
        y=[0.0]*N
        for i in range(N):
            for j in out[i]: y[j]+=x[i]
        nrm=math.sqrt(sum(v*v for v in y))
        if nrm<1e-15: return 0.0
        x=[v/nrm for v in y]
    # raio espectral = ||A x|| / ||x||
    y=[0.0]*N
    for i in range(N):
        for j in out[i]: y[j]+=x[i]
    return math.sqrt(sum(v*v for v in y))

def dist_stats(E,N,comp):
    out,_=adj(E,N)
    maior=max(range(N),key=lambda v:comp[v])
    sccset=[v for v in range(N) if comp[v]==comp[maior]]
    if len(sccset)<2: return 0,0.0
    S=set(sccset); tot=0; cnt=0; diam=0
    for s in sccset[:120]:
        d={s:0}; dq=deque([s])
        while dq:
            u=dq.popleft()
            for v in out[u]:
                if v in S and v not in d:
                    d[v]=d[u]+1; dq.append(v)
        for v,dd in d.items():
            if v!=s: tot+=dd; cnt+=1; diam=max(diam,dd)
    return diam, (tot/cnt if cnt else 0.0)

def main():
    ids,E,N=carga()
    print(f"300 neuronios, {len(E)} arestas")

    tam=scc(E,N)
    comp=[0]*N
    # remapear comp para consulta
    out,inn=adj(E,N)
    # recomputar comp de forma utilizavel
    def scc_lab(E,N):
        o,i2=adj(E,N)
        vis=[False]*N; ordem=[]
        for s in range(N):
            if vis[s]: continue
            st=[(s,0)]; vis[s]=True
            while st:
                u,k=st[-1]
                if k<len(o[u]):
                    v=o[u][k]; st[-1]=(u,k+1)
                    if not vis[v]: vis[v]=True; st.append((v,0))
                else: ordem.append(u); st.pop()
        c=[-1]*N; k=0
        for s in reversed(ordem):
            if c[s]!=-1: continue
            st=[s]; c[s]=k
            while st:
                u=st.pop()
                for v in i2[u]:
                    if c[v]==-1: c[v]=k; st.append(v)
            k+=1
        return c,k
    cl,nscc=scc_lab(E,N)
    Q,ng=louvain_det(E,N)
    H=laplaciana_simetrizada(E,N)
    rho=perron(E,N)
    diam,dmean=dist_stats(E,N,cl)
    wc=cfc_fraca(E,N)

    real={"scc":nscc,"maior_scc":max(tam),"fraca":len(wc),"maior_fraca":max(wc),
          "modularidade":Q,"grupos":ng,"entropia_espectral":H,"perron":rho,
          "diametro":diam,"dist_media":dmean}
    print("\n=== REAL ===")
    for k,v in real.items(): print(f"  {k:<20} {v}")

    print("\n=== 12 REEMBARALHAMENTOS ===")
    rng=random.Random(4242)
    ren=[]
    for t in range(12):
        Er=rewire(E,N,rng)
        c2,k2=scc_lab(Er,N)
        Q2,g2=louvain_det(Er,N)
        r2=perron(Er,N)
        wc2=cfc_fraca(Er,N)
        ren.append({"scc":k2,"maior_fraca":max(wc2),"modularidade":Q2,"perron":r2})
        print(f"  {t+1}: scc={k2:<3} maior_fraca={max(wc2):<4} mod={Q2:+.4f} perron={r2:.3f}")

    print("\n=== z-scores (real vs nulo de grau) ===")
    print(f"{'metrica':<20} {'real':>10} {'nulo':>14} {'z':>9}  leitura")
    print("-"*70)
    for k in ["scc","maior_fraca","modularidade","perron"]:
        vals=[r[k] for r in ren]
        m=sum(vals)/len(vals)
        sd=math.sqrt(sum((x-m)**2 for x in vals)/(len(vals)-1)) if len(vals)>1 else 0
        z=(real[k]-m)/sd if sd else 0.0
        leitura=""
        if abs(z)>2:
            leitura="MAIS" if z>0 else "MENOS"
        print(f"{k:<20} {real[k]:>10.4f} {m:>8.4f}+-{sd:>5.4f} {z:>+9.2f}  {leitura}")

    Path("results/compartimentacao.json").write_text(json.dumps(
        {"real":real,"rewired":ren},indent=2))

if __name__=="__main__": main()
