"""3. ACUSAÇÕES E PLAUSIBILIDADE: o que o site afirma sobre terceiros tem prova? Os números fazem sentido?

Conta que fecha não prova que o dado está completo. Aqui procuramos o cheiro de dado errado na origem:
cobertura baixa num grupo, valor impossível, número que mudou sozinho."""
import json
import re
import statistics
import subprocess
from collections import Counter, defaultdict

from base import HUB, UFS, Registro, dados, ler, pasta

FAIXAS = [(0, 10_000, "até 10 mil"), (10_000, 50_000, "10 a 50 mil"), (50_000, 10**9, "mais de 50 mil")]


def prefeituras(raiz, _cfg):
    r = Registro("acusações")
    ano = ler(dados(raiz, HUB) / "totais_hub.json")["ano"]
    sem_prova, n_falta, pend, sem_valores = [], 0, Counter(), []
    faixa, baixa, zer, extremos = defaultdict(lambda: [0, 0]), [], [], []
    for uf in UFS:
        p = pasta(raiz, f"quanto-custa-municipios-{uf.lower()}")
        M, R = ler(p / "docs/dados/meta.json"), ler(p / "docs/dados/resumo.json")
        ix = {c: i for i, c in enumerate(R["campos"])}
        pub = {a: set(l) for a, l in M.get("faltas", {}).items()}
        if "pendentes" not in M:
            r.add("ERRO", f"{uf}: robô antigo (não separa 'não entregou' de 'ainda não conferido')")
        for a, l in M.get("pendentes", {}).items():
            pend[uf] += len(l)
        pop = {}
        fx = defaultdict(lambda: [0, 0])
        for m in R["municipios"]:
            pp = max([l[ix["populacao"]] or 0 for l in m["anos"].values()] or [0])
            pop[m["ibge"]] = pp
        ent = {e["ibge"]: e for e in ler(p / "dados_brutos/siconfi/entes.json")}
        for m in R["municipios"]:
            b = ler(p / "dados_brutos/siconfi" / f"{m['ibge']}.json")
            for a, x in b.items():
                if x.get("sem_valores"):
                    sem_valores.append(f"{uf} {m['nome']} {a}")
            for a, nomes in pub.items():
                if m["nome"] in nomes:
                    n_falta += 1
                    x = b.get(a, {})
                    # prova = extrato de entregas do Tesouro conferido pela regra nova (v 2)
                    if not (x.get("falta") and x.get("v", 1) >= 2 and not x.get("sem_valores")):
                        sem_prova.append(f"{uf} {m['nome']} {a}")
            h = pop[m["ibge"]] or ent.get(m["ibge"], {}).get("populacao") or 0
            i = next(k for k, (lo, hi, _) in enumerate(FAIXAS) if lo <= h < hi)
            tem = str(ano - 1) in m["anos"]
            for q in (fx[i], faixa[i]):
                q[0] += tem
                q[1] += 1
            # valor por habitante fora do possível (troca de unidade, vírgula, coluna)
            hist = [l[ix["gasto_total"]] / l[ix["populacao"]] for a, l in m["anos"].items() if l[ix["gasto_total"]] and l[ix["populacao"]] and l[ix["periodo"]] == 6]
            bons = [v for v in hist if v >= 500]
            med = statistics.median(bons) if len(bons) >= 3 else None
            for a, l in m["anos"].items():
                g, hh = l[ix["gasto_total"]], l[ix["populacao"]]
                if l[ix["periodo"]] == 6 and hh and g is not None:
                    v = g / hh
                    if (v < 500 or (not med and v > 60_000) or (med and (v > 5 * med or v < med / 5))) and m["nome"] not in {q[0] for q in M.get("gasto_estranho", {}).get(a, [])}:
                        extremos.append(f"{uf} {m['nome']} {a}: R$ {v:,.0f}/hab (normal: {med or 0:,.0f})")
        for i, (a, t) in fx.items():
            g = fx.get(2, [0, 0])
            if t >= 10 and a / t < 0.8 and not pend[uf]:
                baixa.append(f"{uf}, {FAIXAS[i][2]} hab.: {a} de {t} (cidades grandes: {g[0]} de {g[1]})")
        al = Counter(x[1] for x in M.get("alertas_camara", {}).get(str(ano - 1), []))
        c = M["cobertura"].get(str(ano - 1), 0)
        if c and al["zerada"] / c > 0.10:
            zer.append(f"{uf}: {al['zerada']} de {c}")
    r.checar("Toda prefeitura citada como 'não entregou' tem prova no extrato do Tesouro", sem_prova, n_falta)
    if pend:
        r.add("NAO_VERIFICADO", "Buraco de cobertura nos estados cuja coleta não terminou", sorted(pend))
        r.add("AVISO", "Ainda em conferência (o site não acusa ninguém; os totais estão incompletos)", dict(pend))
    r.checar("Relatório consta entregue, mas a API não trouxe os valores", sem_valores, sum(UFS.values()), "AVISO")
    r.checar(f"Cobertura de {ano - 1} por tamanho de cidade sem buraco suspeito (menos de 80% num grupo = o robô pode não estar achando, não é prova de descumprimento)", baixa, (len(UFS) - len(pend)) * 3, "AVISO")
    r.add("INFO", f"Cobertura nacional de {ano - 1} por tamanho", {FAIXAS[i][2]: f"{a}/{t} = {100 * a / t:.0f}%" for i, (a, t) in sorted(faixa.items())})
    r.checar("Câmaras 'zeradas' em menos de 10% das cidades do estado", zer, len(UFS), "AVISO")
    r.checar("Gasto por habitante plausível, ou com o aviso de que parece errado", extremos, 1 + sum(UFS.values()), "AVISO")

    # listas públicas de acusação no painel e no índice
    H = ler(dados(raiz, HUB) / "totais_hub.json")
    ruins = []
    for i in H["pendencias"]["itens"]:
        if i["uf"] == "CE" or i["grupo"] != "nao_enviou":
            continue
        f = {a: set(l) for a, l in ler(dados(raiz, f"quanto-custa-municipios-{i['uf'].lower()}") / "meta.json").get("faltas", {}).items()}
        ruins += [f"{i['uf']} {c}" for c in i["cidades"] if c not in f.get(str(ano), set())]
    r.checar("Lista 'Quem não prestou contas' só tem falta confirmada", ruins, len(H["pendencias"]["itens"]))
    I = ler(dados(raiz, HUB) / "indice.json")
    P = {u: {n for l in ler(dados(raiz, f"quanto-custa-municipios-{u.lower()}") / "meta.json").get("pendentes", {}).values() for n in l} for u in UFS}
    r.checar("Índice não dá nota a cidade ainda em conferência", [f"{m['uf']} {m['nome']}" for m in I["municipios"] if m["nome"] in P.get(m["uf"], ())], len(I["municipios"]))
    # sem o documento não há comparação: a ficha não pode dizer que o Tesouro "encontrou diferença"
    K = ler(dados(raiz, HUB) / "ranking_siconfi.json")
    dca, rreo = K["campos"].index("dca"), K["campos"].index("rreo")
    sem = {k for k, v in K["municipios"].items() if (v[dca] or 0) < 1 or (v[rreo] or 0) < .999}
    ce = {m["sim"]: m["ibge"] for m in ler(dados(raiz, "quanto-custa-municipios") / "resumo.json")["municipios"]}
    r.checar("Índice não fala em diferença quando falta o documento",
             [f"{m['uf']} {m['nome']}" for m in I["municipios"] if str(ce[m["id"]] if m["uf"] == "CE" else m["id"]) in sem
              and any(p[0] in (4, 5) and "diferença" in p[2] for p in m["provas"])], len(I["municipios"]))
    return r.itens


def politicos(raiz, _cfg):
    r = Registro("plausibilidade")
    for repo, chave, cota, teto in (("quanto-custa-deputados", "deputados", "cota_parlamentar", 900_000), ("quanto-custa-senadores", "senadores", "ceaps", 900_000)):
        d, tot, altos, sem, n = dados(raiz, repo), {}, [], {}, 0
        for p in sorted(d.glob("20*/resumo.json")):
            a = int(p.parent.name)
            R = ler(p)
            L = R[chave]
            n += len(L)
            tot[a] = (sum(x["custos"].get(cota) or 0 for x in L), R["meses_decorridos"], len(L))
            altos += [f"{x['nome']} {a}: R$ {x['custos'].get(cota):,.0f}" for x in L if (x["custos"].get(cota) or 0) > teto]
            s = sum(abs(x.get("cota_sem_nota") or 0) for x in L)
            if tot[a][0] and s / tot[a][0] > 0.05:
                sem[a] = f"{100 * s / tot[a][0]:.0f}% da cota (R$ {s / 1e6:.1f} mi)"
        r.checar(f"{chave}: ninguém com cota anual impossível", altos, n, "AVISO")
        ks = sorted(tot)
        saltos = [f"{a}: {tot[a][0] / 1e6:.0f} mi x {tot[b][0] / 1e6:.0f} mi" for b, a in zip(ks, ks[1:]) if tot[b][0] and not .5 < (tot[a][0] / tot[a][1]) / (tot[b][0] / tot[b][1]) < 2]
        r.checar(f"{chave}: cota total sem salto de um ano para o outro", saltos, len(ks), "AVISO")
        if chave == "deputados":
            r.checar("deputados: notas explicam ao menos 95% da cota (menos que isso = nota atrasada ou leitura errada)", [f"{a}: {v}" for a, v in sem.items()], len(ks), "AVISO")
        r.checar(f"{chave}: número de pessoas plausível", [f"{a}: {tot[a][2]}" for a in ks if not (.98 <= tot[a][2] / (513 if chave == "deputados" else 81) <= 1.7)], len(ks), "AVISO")
    return r.itens


def _git(p, *a):
    return subprocess.run(["git", "-C", str(p), *a], capture_output=True, text=True).stdout


def mudou_sozinho(raiz, cfg):
    """Ano fechado que muda de valor, ou total que despenca, comparado com a versão publicada N dias atrás."""
    r = Registro("plausibilidade")
    dias, muda, n, semhist = cfg.get("dias", 7), [], 0, []

    def comparar(repo, arq, fn):
        nonlocal n
        p = pasta(raiz, repo)
        rel = str((dados(raiz, repo) / arq).relative_to(p))
        c = _git(p, "log", "-1", f"--before={dias} days ago", "--format=%H", "--", rel).strip()
        velho = _git(p, "show", f"{c}:{rel}") if c else ""
        if not velho:
            semhist.append(repo)
            return
        a, b = fn(json.loads(velho)), fn(ler(p / rel))
        for k, v in a.items():
            n += 1
            w = b.get(k)
            if w is None:
                muda.append(f"{repo} {k}: sumiu")
            elif v and abs(w / v - 1) > 0.02:
                muda.append(f"{repo} {k}: {v:,.0f} → {w:,.0f} ({100 * (w / v - 1):+.1f}%)")

    def pref(R):
        ix = {c: i for i, c in enumerate(R["campos"])}
        s = Counter()
        for m in R["municipios"]:
            for a, l in m["anos"].items():
                s["cidades " + a] += 1
                if "alerta" not in ix or not l[ix["alerta"]]:
                    s["câmaras " + a] += l[ix["camara"]] or 0
        return s
    comparar("quanto-custa-deputados", "historico.json", lambda R: {a["ano"]: a["total"] for a in R["anos"] if a["meses_decorridos"] == 12})
    comparar("quanto-custa-devedores", "resumo.json", lambda R: {"total": R["total"][0]})
    comparar("isencao-fiscal", "resumo.json", lambda R: {"total": R["total"]})
    for u in [None, *UFS]:
        comparar("quanto-custa-municipios" + (f"-{u.lower()}" if u else ""), "resumo.json", pref)
    r.checar(f"Nada mudou mais de 2% em {dias} dias sem explicação (confira o motivo no git antes de aceitar)", muda, n, "AVISO")
    if semhist:
        r.add("NAO_VERIFICADO", f"Sem versão de {dias} dias atrás para comparar (clone raso: git fetch --unshallow)", semhist)
    return r.itens
