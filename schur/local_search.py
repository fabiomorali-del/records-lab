"""LOCAL SEARCH em templates: manufactura direta, sem SAT.

O certificado do template de 7 deslocamentos (4095, achado por um agente de IA)
diz que o metodo foi "local search on the S-template conditions". SAT e' a
ferramenta errada na fronteira: quando o problema esta' QUASE impossivel, a
densidade de clausulas faz o CDCL gastar tempo provando ramos mortos. Busca
local com peso de clausula (estilo WalkSAT) explora o mesmo espaco por ordens
de magnitude menos.

ESTADO: cores[v] para v em 1..p, cores em 0..n-1.
CUSTO:  numero de violacoes:
        (A) x+y=z monocromatico, todos da mesma cor      (sempre proibido)
        (B) para cor c != especial: x+y>p e (x+y-p) da mesma cor  (proibido)
        O inteiro p TEM de estar na cor especial -> tratado como fixo.
MOVIMENTO: muda a cor de um v (nao-especial).
CUSTO INCREMENTAL: O(p) por movimento (recalcular apenas as violacoes que
        envolvem v), que para p<=1000 e' barato o suficiente.

Uso:
    python local_search.py <n> <p> [segundos] [semente]
"""
import random
import sys
import time
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
from sat_template import verifica_def


def custo_total(cores, n, p):
    """Conta violacoes. Retorna (total, lista)."""
    por = [[] for _ in range(n)]
    for i, c in enumerate(cores):
        por[c].append(i + 1)
    tot = 0
    for c in range(n):
        S = set(por[c])
        esp = (c == n - 1)
        for x in por[c]:
            for y in por[c]:
                if y < x:
                    continue
                s = x + y
                if s <= p and s in S:
                    tot += 1
                elif not esp and s > p and (s - p) in S:
                    tot += 1
    return tot


def _clausulas_violadas(cores, n, p):
    """Conjunto de clausulas violadas, como tuplas canonicas."""
    por = {}
    for i, c in enumerate(cores):
        por.setdefault(c, set()).add(i + 1)
    V = set()
    for c in range(n):
        S = por.get(c, set())
        esp = (c == n - 1)
        for x in S:
            for y in S:
                if y < x:
                    continue
                s = x + y
                if s <= p and s in S:
                    V.add((c, 'sum', x, y, s))
                elif not esp and s > p and (s - p) in S:
                    V.add((c, 'wrap', x, y, s - p))
    return V


def custo_local(cores, n, p, v):
    """Numero de clausulas violadas que CONTEM a variavel v (coloring de v).
    Cada clausula conta UMA vez -- contar 3x (dois pares + resultado) foi o
    bug que cegou o search (total=49 vs soma local=178)."""
    V = _clausulas_violadas(cores, n, p)
    c = cores[v - 1]
    t = 0
    for (cc, tipo, x, y, z) in V:
        if cc != c:
            continue
        if tipo == 'sum':
            if v == x or v == y or v == z:
                t += 1
        else:
            if v == x or v == y or v == z:
                t += 1
    return t


def busca(n, p, segundos=60.0, semente=0, verbose=True, noise=0.30):
    """WalkSAT com noise: aceita movimento pior com prob. noise e mantem
    pesos de clausula que crescem nas violacoes persistentes. Sem noise o
    search trava em plato (medido: n=4 p=33 travou em 111 violacoes com
    delta<=0 puro, embora o problema seja SAT em 0.15s)."""
    rng = random.Random(semente)
    cores = [rng.randrange(n - 1) for _ in range(p)]
    cores[p - 1] = n - 1
    cpos = [custo_local(cores, n, p, v) for v in range(1, p + 1)]
    total = sum(cpos)
    t0 = time.time()
    it = 0
    melhor, melhor_cores = total, list(cores)
    sem_melhora = 0
    while time.time() - t0 < segundos and total > 0:
        it += 1
        cand = [v for v in range(1, p) if cpos[v - 1] > 0]
        v = rng.choice(cand) if (cand and rng.random() < 0.9) else rng.randrange(1, p)
        if v == p:
            continue
        atual_c = cores[v - 1]
        # WALK: com prob noise, escolhe cor ALEATORIA (escapa do plato);
        # senao, escolhe a cor de menor custo local.
        if rng.random() < noise:
            opcoes = [c for c in range(n - 1) if c != atual_c]
            if not opcoes:
                continue
            nova = rng.choice(opcoes)
        else:
            melhor_c, melhor_delta = None, None
            ordem = list(range(n - 1))
            rng.shuffle(ordem)
            for c in ordem:
                if c == atual_c:
                    continue
                cores[v - 1] = c
                d = custo_local(cores, n, p, v) - cpos[v - 1]
                if melhor_delta is None or d < melhor_delta:
                    melhor_delta, melhor_c = d, c
            cores[v - 1] = atual_c
            if melhor_c is None:
                continue
            nova = melhor_c
        cores[v - 1] = nova
        novo = custo_local(cores, n, p, v)
        total += novo - cpos[v - 1]
        cpos[v - 1] = novo
        if total < melhor:
            melhor, melhor_cores = total, list(cores)
            sem_melhora = 0
            if verbose:
                print(f"    it={it} total={total} ({time.time()-t0:.1f}s)",
                      flush=True)
        else:
            sem_melhora += 1
            # reinicio suave se estagnar (mantem a melhor)
            if sem_melhora > 40000:
                cores = list(melhor_cores)
                for _ in range(max(1, p // 12)):
                    w = rng.randrange(1, p)
                    cores[w - 1] = rng.randrange(n - 1)
                cores[p - 1] = n - 1
                cpos = [custo_local(cores, n, p, v) for v in range(1, p + 1)]
                total = sum(cpos)
                sem_melhora = 0
        if total == 0:
            break
    return melhor_cores if melhor == 0 else None, melhor, it, time.time() - t0


if __name__ == "__main__":
    modo = sys.argv[1]
    if modo == "reparo":
        # Reparo a partir de uma quase-solucao: dado um template valido de
        # largura p, tentar largura p+1, p+2, ... Sabemos que p=380 e' valido
        # (T7, verificado). Para p+1 o unico conflito novo e' a posicao p+1.
        # O espaco de busca e' DENSO aqui, ao contrario da construcao do zero.
        from templates_publicados import T7, T6, T5, para_lista
        base_n, base_p = int(sys.argv[2]), int(sys.argv[3])
        alvo = int(sys.argv[4])
        seg = float(sys.argv[5]) if len(sys.argv) > 5 else 60.0
        tab = {4: T5, 5: T6, 6: T7}.get(base_n)
        if tab is None:
            print("sem template base para n=", base_n)
            sys.exit(1)
        cores_base = para_lista({k: list(v) for k, v in tab.items()},
                                base_n, base_p)
        print("=" * 74)
        print(f"REPARO: partir do template n={base_n} p={base_p} -> alvo p={alvo}")
        print("=" * 74)
        c = list(cores_base)
        # crescer uma posicao por vez
        semente = 0
        while len(c) < alvo:
            p_novo = len(c) + 1
            melhor = None
            for s in range(6):
                tent = list(c)
                rng = random.Random(semente * 100 + s)
                # posicao nova: cor aleatoria nao-especial; depois busca
                # local SO nas ultimas posicoes (janela), preservando o corpo
                janela = max(12, p_novo // 6)
                tent.append(rng.randrange(base_n - 1))
                if p_novo >= base_n:
                    tent[p_novo - 1] = base_n - 1   # manter p especial
                # otimizar apenas as ultimas 'janela' posicoes
                ini = max(1, p_novo - janela)
                tot = custo_total(tent, base_n, p_novo)
                for _ in range(3000):
                    if tot == 0:
                        break
                    v = rng.randrange(ini, p_novo + 1)
                    if v == p_novo:
                        continue
                    old = tent[v - 1]
                    nova = rng.randrange(base_n - 1)
                    if nova == old:
                        continue
                    tent[v - 1] = nova
                    t2 = custo_total(tent, base_n, p_novo)
                    if t2 <= tot or rng.random() < 0.15:
                        tot = t2
                    else:
                        tent[v - 1] = old
                if tot == 0:
                    melhor = tent
                    break
            if melhor is None:
                print(f"  travou em p={p_novo} -- nao estendeu")
                break
            c = melhor
            v, e = verifica_def(c, base_n)
            print(f"  p={p_novo}: OK  gamma={p_novo**(1.0/(base_n-1)):.5f} "
                  f"verif={'OK' if v else e}", flush=True)
            if p_novo >= alvo:
                break
        if len(c) > base_p:
            v, e = verifica_def(c, base_n)
            if v:
                out = AQUI / f"tpl-n{base_n}-p{len(c)}.txt"
                out.write_text("".join(str(x) for x in c))
                print(f"\n  GRAVADO {out}")
                print(f"  gamma = {len(c)**(1.0/(base_n-1)):.5f}")
        sys.exit(0)

    n = int(sys.argv[1])
    p = int(sys.argv[2])
    seg = float(sys.argv[3]) if len(sys.argv) > 3 else 60.0
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    print("=" * 74)
    print(f"LOCAL SEARCH: n={n} p={p} ({seg}s, semente {seed})")
    print(f"  gamma se conseguir = {p**(1.0/(n-1)):.5f}")
    print("=" * 74)
    cores, melhor, it, dt = busca(n, p, seg, seed)
    print(f"\n  melhor custo = {melhor}  iteracoes = {it:,}  {dt:.1f}s")
    if cores:
        v, e = verifica_def(cores, n)
        print(f"  SOLUCAO ENCONTRADA. verificacao independente: "
              f"{'VALIDA' if v else 'INVALIDA!! ' + str(e)}")
        if v:
            m = min(i + 1 for i, c in enumerate(cores) if c == n - 1)
            print(f"  m={m} t={m-1} gamma={p**(1.0/(n-1)):.5f}")
            out = AQUI / f"tpl-n{n}-p{p}.txt"
            out.write_text("".join(str(c) for c in cores))
            print(f"  gravado em {out}")
    else:
        print("  nenhuma solucao (nao prova impossibilidade)")
