"""Cap sets via busca local com pesos (estilo clausula-SAT / NuMVC adaptado).
Chave: o 'teto' do greedy e um artefato de metodo. Pesos em triplas violadas
permitem escapar de platos que o greedy nunca atravessa.
"""
import itertools, random, sys, time

def build(n):
    pts = list(itertools.product(range(3), repeat=n))
    idx = {p: i for i, p in enumerate(pts)}
    triples = []
    N = len(pts)
    for i in range(N):
        a = pts[i]
        for j in range(i + 1, N):
            b = pts[j]
            c = tuple((-(a[k] + b[k])) % 3 for k in range(n))
            k = idx[c]
            if k > j:  # ordena para nao duplicar
                triples.append((i, j, k))
            elif k == i or k == j:
                pass  # a==b impossivel aqui (i<j)
    # triplas com dois pontos iguais: {a,a,-2a} = {a,a,a}? em F3, 2a=-a, entao -2a=a
    # reta degenerada: a,a,a -> precisa de a=b. Nao ocorre com i<j.
    return pts, triples, idx

def search(n, seconds=30, seed=0, target=None, verbose=False):
    pts, triples, idx = build(n)
    N = len(pts)
    # incident triples per point
    inc = [[] for _ in range(N)]
    for t_i, (i, j, k) in enumerate(triples):
        inc[i].append(t_i); inc[j].append(t_i); inc[k].append(t_i)

    rng = random.Random(seed)
    inS = [False] * N
    w = [1] * len(triples)          # peso por clausula (tripla)
    best_size = 0
    best_S = None

    def viol_count():
        c = 0
        for t_i, (i, j, k) in enumerate(triples):
            if inS[i] and inS[j] and inS[k]:
                c += 1
        return c

    # inicializa com greedy aleatorio
    order = list(range(N)); rng.shuffle(order)
    for p in order:
        ok = True
        for t_i in inc[p]:
            i, j, k = triples[t_i]
            others = [x for x in (i, j, k) if x != p]
            if all(inS[x] for x in others):
                ok = False; break
        if ok:
            inS[p] = True
    size = sum(inS)

    t0 = time.time()
    it = 0
    while time.time() - t0 < seconds:
        it += 1
        # acha triplas violadas
        viol = [t_i for t_i, (i, j, k) in enumerate(triples) if inS[i] and inS[j] and inS[k]]
        if not viol:
            if size > best_size:
                best_size = size
                best_S = [pts[x] for x in range(N) if inS[x]]
                if verbose: print(f"  novo melhor: {best_size} (t+{time.time()-t0:.0f}s)")
                if target and best_size >= target:
                    break
            # tenta adicionar ponto fora, escolhendo o que menos cria violacao
            outside = [x for x in range(N) if not inS[x]]
            if not outside:
                break
            rng.shuffle(outside)
            x = outside[0]
            inS[x] = True; size += 1
            continue
        # escolhe a tripla de maior peso (empate aleatorio)
        maxw = max(w[t] for t in viol)
        cands = [t for t in viol if w[t] == maxw]
        t_sel = rng.choice(cands)
        i, j, k = triples[t_sel]
        w[t_sel] += 1
        # remove o ponto com melhor score (menos triplas violadas que ele sustenta)
        best_p, best_sc = None, -1
        for p in (i, j, k):
            sc = 1  # bonus por remover
            for t2 in inc[p]:
                a, b, c = triples[t2]
                if inS[a] and inS[b] and inS[c]:
                    sc += 1
            sc += rng.random() * 0.5
            if sc > best_sc:
                best_sc, best_p = sc, p
        inS[best_p] = False; size -= 1
    return best_size, best_S, it

if __name__ == "__main__":
    known = {3: 9, 4: 20, 5: 45, 6: 112, 7: 236}
    print(f"{'n':>2} {'busca':>6} {'melhor_conhecido':>17} {'gap':>5} {'it':>8}")
    for n in [4, 5, 6]:
        secs = {4: 5, 5: 15, 6: 40}[n]
        b, S, it = search(n, seconds=secs, seed=7, target=known[n], verbose=True)
        print(f"{n:>2} {b:>6} {known[n]:>17} {b-known[n]:>+5} {it:>8}")
        sys.stdout.flush()
