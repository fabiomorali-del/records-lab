"""VERIFICADOR DE S-TEMPLATES (Definition 2.1, Ageron et al. arXiv:2112.03175).

Um S-template de largura p com n cores e' uma particao de [[1,p]] em n conjuntos
sum-free A_1..A_n tal que, para todo i != n (isto e', todas menos a COR ESPECIAL):

    (x,y) in A_i^2 e x+y > p  ==>  x+y-p nao esta em A_i          (cond. 1)

A cor n e' "especial": so' precisa ser sum-free. O inteiro p TEM de estar nela.

Teorema 2.3 (composicao): template de largura q com n+1 cores + particao
sum-free k de [[1,p]]  ==>  particao de [[1, q*p + m - 1]] em k+n conjuntos,
onde m = menor elemento da cor especial. Logo

    S(k+n) >= q*S(k) + (m-1)

A taxa de crescimento por cor adicionada e'  q^(1/n). Esse e' o numero que
compete -- NAO o q bruto. Ageron otimizou (q,t) lexicograficamente, que e'
outro criterio.

Tudo deterministico. Sem dependencia externa alem de pysat (opcional, p/ busca).
"""
import sys
import time


# ---------------------------------------------------------------- verificador

def verifica(cores, n, verbose=False):
    """cores[v-1] = cor de v (0..n-1). Retorna (ok, violacao, info)."""
    p = len(cores)
    if p < n:
        return False, ("largura menor que n", p, n), {}
    fora = [(i + 1, c) for i, c in enumerate(cores) if c < 0 or c >= n]
    if fora:
        return False, ("cor fora do intervalo", fora[:3]), {}
    if cores[p - 1] != n - 1:
        return False, ("p nao tem a cor especial", p, cores[p - 1]), {}

    por_cor = [[] for _ in range(n)]
    for i, c in enumerate(cores):
        por_cor[c].append(i + 1)

    for c in range(n):
        S = por_cor[c]
        Sc = set(S)
        especial = (c == n - 1)
        for a in S:
            for b in S:
                s = a + b
                if s <= p and s in Sc and not (a == b and False):
                    return False, ("soma direta", c, a, b, s), {}
                if (not especial) and s > p:
                    w = s - p
                    if 1 <= w <= p and w in Sc:
                        return False, ("wrap", c, a, b, w), {}
    m = min(por_cor[n - 1]) if por_cor[n - 1] else None
    return True, None, {"p": p, "n": n, "m": m, "t": (m - 1) if m else None,
                        "taxa": p ** (1.0 / (n - 1)) if n > 1 else float(p)}


def confere_teorema(cores, n, p_base, k, verbose=True):
    """Materializa o Teorema 2.3: constroi a particao de [[1, q*pb + m - 1]]
    a partir do template e de uma particao base, e verifica o resultado.
    Isto e' o teste de verdade: nao basta o template ser admissivel, a
    construcao tem de produzir uma coloracao VALIDA."""
    ok, viol, info = verifica(cores, n)
    if not ok:
        return False, ("template invalido", viol), None
    q, m = info["p"], info["m"]
    novo_n = (n - 1) + k
    # linha alfa (1..p_base) -> cores (n-1)+c
    # coluna u (1..q) -> celula do template
    tamanho = q * p_base + m - 1
    novo = [None] * (tamanho + 1)
    for alfa in range(1, p_base + 1):
        base_cor = base[alfa - 1]
        for u in range(1, q + 1):
            cel = cores[u - 1]
            val = (alfa - 1) * q + u
            if val > tamanho:
                continue
            if cel < n - 1:                 # rotulo ordinario -> cor nova k+i
                novo[val] = k + cel
            else:                            # rotulo especial -> cor base alfa
                novo[val] = base_cor
    # cauda: posicoes q*p_base+1 .. q*p_base+m-1 -> '' vazio no template?
    # (a cauda do template e' a linha alfa = p_base+1, que nao existe; a
    #  construcao de Ageron usa o proprio template para a cauda)
    for t_i in range(1, m):
        val = q * p_base + t_i
        if val <= tamanho:
            cel = cores[val - 1] if val <= q else 0
            novo[val] = k + cel if cel < n - 1 else base[0]
    faltando = [i for i in range(1, tamanho + 1) if novo[i] is None]
    if faltando:
        return False, ("posicoes sem cor", faltando[:5], len(faltando)), None
    # verificar validade
    por_cor = {}
    for i in range(1, tamanho + 1):
        por_cor.setdefault(novo[i], []).append(i)
    for c, S in por_cor.items():
        Sc = set(S)
        for ai, a in enumerate(S):
            for b in S[ai:]:
                s = a + b
                if s <= tamanho and s in Sc:
                    return False, ("violacao na construcao", c, a, b, s), None
    return True, None, {"tamanho": tamanho, "cores": len(por_cor)}


# ------------------------------------------------------------ busca exaustiva

def busca_exaustiva(n, p_max, time_limit=120.0):
    """DFS: maior p com S-template de n cores ate' p_max. Pruning completo."""
    t0 = time.time()
    melhor, melhor_cfg = -1, None

    def dfs(p, n):
        cores = []

        def rec(v, por_cor):
            if time.time() - t0 > time_limit:
                raise TimeoutError
            if v > p:
                return True
            for c in range(n):
                S = por_cor[c]
                ok = True
                # v nao pode ser soma de dois elementos de S (inclui v+v)
                for a in S:
                    if a + a == v:
                        ok = False
                        break
                    if v - a in _set_s(S):
                        ok = False
                        break
                if not ok:
                    continue
                # condicao de wrap para cores nao especiais (Definition 2.1):
                # para TODO par (x,y) em A_c^2 com x+y > p, x+y-p nao esta em A_c.
                # Ao adicionar v, os pares novos sao (a,v) e (v,v) com a em S.
                # (pares entre elementos antigos ja' foram checados quando entraram)
                if c < n - 1:
                    Sc = set(S)
                    for a in S:
                        s = a + v
                        if s > p and (s - p) in Sc:
                            ok = False
                            break
                    if ok:
                        s = v + v
                        if s > p and (s - p) in Sc:
                            ok = False
                    if not ok:
                        continue
                # a cor especial tem de conter p
                if v == p and c != n - 1:
                    continue
                S.append(v)
                cores.append(c)
                if rec(v + 1, por_cor):
                    return True
                cores.pop()
                S.pop()
            return False

        por_cor = [[] for _ in range(n)]
        try:
            if rec(1, por_cor):
                return list(cores)
        except TimeoutError:
            return None
        return None

    for p in range(n, p_max + 1):
        cfg = dfs(p, n)
        if cfg is None and time.time() - t0 > time_limit:
            break
        if cfg:
            ok, viol, info = verifica(cfg, n)
            if ok:
                melhor, melhor_cfg = p, cfg
            else:
                print(f"    !! DFS devolveu p={p} INVALIDO: {viol}")
    return melhor, melhor_cfg, time.time() - t0


def _set_s(S):
    return set(S)


# ------------------------------------------------------------------ main

base = None

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "calibra"

    if cmd == "calibra":
        print("=" * 74)
        print("CALIBRACAO DO VERIFICADOR contra larguras EXATAS conhecidas")
        print("=" * 74)
        print("Ageron: 'Inequalities (2),(3),(4) cannot be further improved'")
        print("  => S+(2)=3, S+(3)=9, S+(4)=33 sao EXATOS.\n")
        esperado = {2: 3, 3: 9}
        for n, esp in esperado.items():
            p, cfg, dt = busca_exaustiva(n, esp + 6, time_limit=90)
            marca = "OK" if p == esp else "DIVERGIU"
            print(f"  n={n}: encontrado p={p}, esperado {esp}  [{marca}]  "
                  f"({dt:.2f}s)")
            if cfg:
                print(f"       cores = {cfg}")
                print(f"       taxa = {p**(1.0/(n-1)):.5f}")
            if p != esp:
                print("       >>> CALIBRACAO FALHOU. Nao usar este codigo.")
                sys.exit(1)
        print("\n  Verificador + busca CALIBRADOS em n=2 e n=3.")
        print("  (n=4 -> q=33 exige SAT; verifica_template.py sat 4 33)")

    elif cmd == "verifica":
        # verifica um template dado como string de digitos
        s = "".join(sys.argv[2].split())
        n = int(sys.argv[3])
        cores = [int(c) for c in s]
        ok, viol, info = verifica(cores, n)
        print(f"n={n} p={len(cores)} -> {'VALIDO' if ok else 'INVALIDO ' + str(viol)}")
        if ok:
            print(f"  m={info['m']}  t={info['t']}  taxa={info['taxa']:.5f}")
            print(f"  Teorema: S(k+{n-1}) >= {info['p']}*S(k) + {info['t']}")
