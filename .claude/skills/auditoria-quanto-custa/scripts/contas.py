"""2. CONTAS: total = soma das partes, em todos os sites, e painel principal = sites de origem."""
import contextlib
import importlib.util
import io
import re
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

from datetime import date, timedelta

from base import HUB, SO_DADOS, UFS, Registro, dados, ler, pasta, perto

ANO_ATUAL = date.today().year


def _do_site(r, raiz, repo):
    """Usa a auditoria nota a nota que o próprio site já tem (só lê; não grava AUDITORIA.md)."""
    p = pasta(raiz, repo) / "auditoria.py"
    try:
        sp = importlib.util.spec_from_file_location("aud_" + repo.replace("-", "_"), p)
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        with contextlib.redirect_stdout(io.StringIO()):
            res = m.auditar()
        n = max([v for v in res.values() if isinstance(v, int)] or [0])
        r.checar(f"{repo}: auditoria nota a nota do site", [str(x)[:200] for x in res["vermelho"]], n)
        for x in res["amarelo"]:
            r.add("INFO", f"{repo}: diferença conhecida", x)
    except Exception as e:  # noqa: BLE001
        r.add("NAO_VERIFICADO", f"{repo}: auditoria nota a nota", repr(e))


def do_site(repo):
    def f(raiz, _cfg):
        r = Registro("contas")
        _do_site(r, raiz, repo)
        return r.itens
    return f


def portal(raiz, _cfg):
    """robo/auditoria.py: políticos por ano, CE, BA, PE, PB, RN, estaduais e somas do hub."""
    r = Registro("contas")
    hub = pasta(raiz, HUB)
    s = subprocess.run([sys.executable, str(hub / "robo/auditoria.py"), "--local", str(raiz), "--sem-cpf"], capture_output=True, text=True)
    fim = re.search(r"(\d+) checagens: (\d+) ok, (\d+) com erro", s.stdout)
    for l in s.stdout.splitlines():
        m = re.match(r"\[(ERRO|INFO)\] (.*?) — (.*)", l)
        if m:
            # o painel roda depois dos robôs: esta diferença costuma ser só de horário
            r.add("AVISO" if m[1] == "ERRO" and "registrado no hub" in m[2] else m[1], m[2], m[3])
    if fim:
        r.add("OK", "robo/auditoria.py", f"{fim[2]} de {fim[1]} contas fecharam")
    else:
        r.add("NAO_VERIFICADO", "robo/auditoria.py não terminou", s.stderr[-600:])
    return r.itens


def dava(raiz, _cfg):
    """"O que dava pra fazer?": refaz a soma a partir de cada político, com lista própria de tipos de gasto."""
    r = Registro("contas")
    D = (ler(dados(raiz, HUB) / "totais_hub.json").get("dava") or {}).get("anos") or {}
    dep = {"Passagens aéreas", "Combustível", "Divulgação do mandato", "Alimentação", "Hospedagem", "Táxi, pedágio e estacionamento", "Aluguel de veículos",
           "Fretamento de aeronaves", "Fretamento de embarcações", "Passagens terrestres e fluviais"}
    sen = {"Passagens aéreas, aquáticas e terrestres", "Divulgação da atividade parlamentar", "Locomoção, hospedagem, alimentação e combustíveis"}
    dif = []
    for a, x in D.items():
        for k, tipos in (("deputados", dep), ("senadores", sen)):
            R = ler(dados(raiz, f"quanto-custa-{k}") / a / "resumo.json")
            s = sum(v for p in R[k] for c, v in (p.get("categorias") or {}).items() if c in tipos) * (R.get("fator_ipca") or 1)
            if abs(s - sum(x[k].values())) > max(5, 1e-5 * s):
                dif.append(f"{k} {a}: página {sum(x[k].values()):,.0f} x soma {s:,.0f}")
    r.checar("O que dava pra fazer? = soma dos gastos de cada político", dif, 2 * len(D))
    return r.itens


def ano_incompleto(raiz, _cfg):
    """Ano em que falta a verba de gabinete de meses inteiros não pode aparecer no painel como ano completo."""
    r, ruim, n = Registro("contas"), [], 0
    h = {a: cheio for a, _v, cheio in ler(dados(raiz, HUB) / "totais_hub.json")["esferas"]["deputados"]["historico"]}
    for a in (ANO_ATUAL - 1, ANO_ATUAL):
        p = dados(raiz, "quanto-custa-deputados") / str(a) / "resumo.json"
        if not p.exists() or a not in h:
            continue
        n += 1
        R = ler(p)
        sem = [m + 1 for m in range(R["meses_decorridos"]) if sum(1 for d in R["deputados"] if d["mensal"]["gabinete"][m]) < 50]
        if h[a] and sem:
            ruim.append(f"deputados {a}: painel diz completo, mas falta a verba de gabinete dos meses {sem}")
    r.checar("Ano com dado faltando aparece como incompleto", ruim, n)
    return r.itens


def cidades_brasil(raiz, _cfg):
    """Página inicial dos municípios: cada cidade da lista nacional = resumo do estado dela, e o total = soma das linhas."""
    r, dif, n = Registro("contas"), [], 0
    hub = dados(raiz, HUB)
    L, B = ler(hub / "cidades.json"), ler(hub / "municipios.json")
    a, C = str(L["ano"]), [dict(zip(L["colunas"], l)) for l in L["cidades"]]
    f = ler(dados(raiz, "quanto-custa-municipios") / "meta.json")["ipca"]["fatores"][a]
    por = defaultdict(dict)
    for c in C:
        por[c["uf"]][c["id"]] = c
    for uf in ["CE", *UFS]:
        uf = uf.upper()
        R = ler(dados(raiz, "quanto-custa-municipios" + ("" if uf == "CE" else f"-{uf.lower()}")) / "resumo.json")
        it, ic = R["campos"].index("gasto_total"), R["campos"].index("camara")
        for m in R["municipios"]:
            n += 1
            c, x = por[uf].get(str(m.get("sim") or m["ibge"])), m["anos"].get(a)
            if not c:
                dif.append(f"{uf} {m['nome']}: fora da lista nacional")
                continue
            for k, i in (("total", it), ("camara", ic)):
                if c[k] is not None and (not x or abs(c[k] - x[i] * f) > 2):
                    dif.append(f"{uf} {m['nome']} {k}: página {c[k]:,} x estado {(x[i] * f) if x else None}")
    for k, t in (("total", "total"), ("camara", "camaras")):
        s = sum(c[k] or 0 for c in C)
        if abs(s - B["brasil"][t]) > len(C):
            dif.append(f"Brasil {t}: {B['brasil'][t]:,} x soma {s:,}")
    r.checar("Página inicial dos municípios = resumo de cada estado", dif, n)
    return r.itens


def emendas(raiz, _cfg):
    """Emendas: totais por ano, ligações político <-> cidade <-> CNPJ nos dois sentidos, e o mesmo valor do site dos deputados."""
    r = Registro("contas")
    b = dados(raiz, "quanto-custa-emendas")
    R, A, N = ler(b / "resumo.json"), ler(b / "autores.json")["linhas"], ler(b / "nomes.json")
    anos = R["anos"]
    dif = [a for i, a in enumerate(anos) if abs(sum(x[6][i] for x in A) + R["por_ano"][str(a)]["sem_autor"] - R["por_ano"][str(a)]["emp"]) > 2000]
    dif += [f"tipos {a}" for a in anos if abs(sum(v[0] for v in R["por_ano"][str(a)]["tipo"].values()) - R["por_ano"][str(a)]["emp"]) > 10]
    r.checar("Emendas: autores e tipos somam o total de cada ano", dif, 2 * len(anos))
    de_a, ruim = Counter(), []
    for x in A:
        f = ler(b / "a" / f"{x[0]}.json")
        if abs(sum(e[5] for e in f["em"]) - sum(x[6])) > len(f["em"]) + 10:
            ruim.append(x[1])
        for c in f["cid"]:
            de_a[(x[0], c[0])] = sum(c[3])
    r.checar("Emendas: ficha do político = soma das emendas dele", ruim, len(A))
    de_c = {(x[0], f.stem): sum(x[5]) for f in (b / "c").glob("*.json") for x in ler(f)["aut"]}
    r.checar("Emendas: político -> cidade = cidade -> político", [k for k in set(de_a) | set(de_c) if abs(de_a.get(k, 0) - de_c.get(k, 0)) > 20], len(de_c))
    fic = {rz: d for f in (b / "r").glob("*.json") for rz, d in ler(f).items()}
    r.checar("Emendas: ficha do CNPJ = lista", [x[1] for x in N if x[0] not in fic or abs(sum(fic[x[0]]["anos"]) - x[4]) > 20] + [k for k in fic if k in ("00000000", "00360305")], len(N))
    v = {x[0]: x[6] for x in A}
    mudou, n = [], 0
    for i, a in enumerate(anos):
        for d in ler(dados(raiz, "quanto-custa-deputados") / str(a) / "resumo.json")["deputados"]:
            e, k = d.get("emendas_empenhado") or 0, f"d{d['id']}"
            if e and k in v:
                n += 1
                if abs(v[k][i] - e) > max(5, e * .02) and not (v[k][i] == 0 and a == 2019):   # 2019: emenda ainda do mandato de senador
                    mudou.append(f"{d['nome']} {a}: {v[k][i]:,.0f} x {e:,.0f}")
    r.checar("Emendas: mesmo valor do site dos deputados", mudou, n, "AVISO")
    s = b.parent / "socios"
    if (s / "meta.json").exists():
        P, vin, so, cp = ler(s / "politicos.json"), {}, {}, 0
        for f in s.glob("[0-9]*.json"):
            for rz, o in ler(f).items():
                so[rz], vin[rz] = o["s"], ({x[0] for x in o.get("v", [])}, o.get("nv", 0))
                cp += sum(1 for x in o["s"] if re.search(r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}|\*\*\*", x[1] + x[6]))
        r.checar("Emendas: vínculo por sócio aparece nos dois CNPJs", [f"{a}-{c}" for a, (v, _) in vin.items() for c in v if c not in vin or (a not in vin[c][0] and vin[c][1] <= 40)], sum(len(v[0]) for v in vin.values()))
        r.checar("Emendas: político sócio aparece no quadro do CNPJ", [f"{i} {x[0]}" for i, L in P.items() for x in L if not any(z[5] == i for z in so.get(x[0], []))], sum(map(len, P.values())))
        r.checar("Emendas: nenhum CPF no quadro de sócios", [f"{cp} nomes"] if cp else [], sum(map(len, so.values())))
    return r.itens


def divida_lida(raiz, cfg):
    """Dívida das prefeituras: relatório lido na coluna errada vira "dívida zero" (Cordeiro-RJ, 25/12/2026)."""
    r = Registro("contas")
    hoje, cedo, vazio, n = date.today().year, [], [], 0
    for uf in cfg.get("ufs", UFS):
        d = dados(raiz, f"quanto-custa-municipios-{uf.lower()}")
        for m in ler(d / "divida.json")["municipios"]:
            for a, v in m["por_ano"].items():
                n += 1
                if int(a) >= hoje and v[3]:
                    cedo.append(f"{uf} {m['nome']} {a}")
                if not v[0]:
                    x = ler(d / "m" / f"{m['ibge']}.json")["divida"]["anos"][a]
                    if not x["rcl"] and not x["dc"] and not x["deducoes"]:
                        vazio.append(f"{uf} {m['nome']} {a}")
    ce = ler(dados(raiz, "quanto-custa-municipios") / "divida.json")["municipios"]
    sem = [m["nome"] for m in ce if str(hoje - 1) not in m["por_ano"]]
    faltam = 184 - len(ce) + len(sem)
    if hoje and date.today().month >= 4:      # o 2º semestre fecha no fim de janeiro
        r.checar("Dívida no Ceará: quase todas as cidades têm o último ano encerrado", [f"{faltam} sem dívida em {hoje - 1}"] if faltam > 9 else [], 184)
    r.checar("Dívida: ano em andamento não aparece como encerrado", cedo, n)
    r.checar("Dívida zero só quando o relatório tem valores (receita, dívida ou caixa)", vazio, n)
    return r.itens


def so_prefeitura(raiz, cfg):
    """Cada relatório guardado foi assinado pela própria prefeitura (28/12/2026: 251 eram de consórcios com sede na cidade)."""
    r = Registro("contas")
    fora, n = [], 0
    for uf in cfg.get("ufs", UFS):
        b = dados(raiz, f"quanto-custa-municipios-{uf.lower()}").parent.parent / "dados_brutos"
        for tipo in ("siconfi", "rgf"):
            for p in sorted((b / tipo).glob("[0-9]*.json")):
                for a, x in ler(p).items():
                    i = (x.get("instituicao") or "") if isinstance(x, dict) else ""
                    n += bool(i)
                    if i and not i.lower().startswith("prefeitura"):
                        fora.append(f"{uf} {p.stem} {a}: {i[:60]}")
    r.checar("Relatório lido no Tesouro é da prefeitura, e não de um consórcio", fora, n)
    return r.itens


def prefeituras(raiz, _cfg):
    r = Registro("contas")
    H = ler(dados(raiz, HUB) / "totais_hub.json")
    E, ano = H["esferas"], H["ano"]
    det, mai, neg, func, meta_d, rep, tot, hubd, div, semarq = [], [], [], [], [], [], [], [], [], []
    n = nh = nd = 0
    for uf, qtd in UFS.items():
        d = dados(raiz, f"quanto-custa-municipios-{uf.lower()}")
        R, M = ler(d / "resumo.json"), ler(d / "meta.json")
        ix = {c: i for i, c in enumerate(R["campos"])}
        ms = R["municipios"]
        if len(ms) != qtd:
            tot.append(f"{uf}: {len(ms)} x {qtd}")
        if len({m["ibge"] for m in ms}) != len(ms):
            rep.append(uf)
        por, S, L, N = Counter(), defaultdict(float), 0.0, Counter()
        divs = {}
        for m in ms:
            try:
                D = ler(d / "m" / f"{m['ibge']}.json")
            except FileNotFoundError:
                semarq.append(f"{uf} {m['nome']}")
                continue
            A = D.get("anos", {})
            if D.get("divida"):
                divs[m["ibge"]] = D["divida"]["anos"]
            if set(A) != set(m["anos"]):
                det.append(f"{uf} {m['nome']}: anos diferentes")
            for a, l in m["anos"].items():
                x = A.get(a, {})
                por[a] += 1
                n += 1
                for k in ("periodo", "populacao", "gasto_total", "camara", "camara_liquidado", "n_vereadores"):
                    v = l[ix[k]]
                    if (v is None) != (x.get(k) is None) or (v is not None and abs(v - x[k]) > 0.011):
                        det.append(f"{uf} {m['nome']} {a} {k}: {v} x {x.get(k)}")
                g, c, al = l[ix["gasto_total"]], l[ix["camara"]] or 0, l[ix["alerta"]]
                if g and c > g + 0.01 and not al:          # com alerta, o site já avisa e tira dos totais
                    mai.append(f"{uf} {m['nome']} {a}")
                if (c < 0 or (g or 0) < 0) and not al:
                    neg.append(f"{uf} {m['nome']} {a}")
                # funções incluem a parte intraorçamentária e o total não: a soma só pode ser maior ou igual
                s = sum(v[0] for v in x.get("funcoes", {}).values())
                if g and s < g - max(1, g * 1e-4):
                    func.append(f"{uf} {m['nome']} {a}: áreas {s:.0f} < total {g:.0f}")
                if not perto((x.get("funcoes", {}).get("Legislativa") or [0])[0], c, 0.011):
                    det.append(f"{uf} {m['nome']} {a}: câmara x função Legislativa")
                if not al:
                    S[a] += c
                    N[a] += 1
                    if int(a) == ano:
                        L += l[ix["camara_liquidado"]] or 0
        for a in set(por) | set(M["cobertura"]) | set(M.get("faltas", {})) | set(M.get("pendentes", {})):
            q = por[a], len(M.get("faltas", {}).get(a, [])), len(M.get("pendentes", {}).get(a, []))
            if por[a] != M["cobertura"].get(a, 0):
                meta_d.append(f"{uf} {a}: cobertura {M['cobertura'].get(a)} x {por[a]}")
            if sum(q) > len(ms):
                meta_d.append(f"{uf} {a}: com dado+falta+pendente = {q} passa de {len(ms)}")
        for x in ler(d / "divida.json")["municipios"]:
            for a, (dcl, *_r) in x["por_ano"].items():
                nd += 1
                if not perto(dcl, (divs.get(x["ibge"], {}).get(a) or {}).get("dcl"), 0.011):
                    div.append(f"{uf} {x['nome']} {a}")
        h = E.get(f"municipios_{uf.lower()}")
        if h:
            f = M["ipca"]["fatores"]
            pares = [("registrado", S[str(ano)], h["registrado_ano"]), ("liquidado", L, h["liquidado_ano"]), ("cobertura", N[str(ano)], h["cobertura"])]
            pares += [(f"histórico {a}", S[str(a)] * f.get(str(a), 1), v) for a, v, _ in h["historico"]]
            for nome, a, b in pares:
                nh += 1
                if not perto(a, b):
                    hubd.append(f"{uf} {nome}: site {a:.2f} x painel {b:.2f}")
    r.checar("Prefeituras: nº de municípios = IBGE", tot, len(UFS))
    r.checar("Prefeituras: sem município repetido", rep, len(UFS))
    r.checar("Prefeituras: toda cidade tem ficha", semarq, sum(UFS.values()))
    r.checar("Prefeituras: lista = ficha da cidade", det, n)
    r.checar("Prefeituras: câmara nunca maior que o gasto total", mai, n)
    r.checar("Prefeituras: nada negativo sem alerta", neg, n)
    r.checar("Prefeituras: soma das áreas ≥ total", func, n, "AVISO")
    r.checar("Prefeituras: cobertura, faltas e pendentes fecham", meta_d, len(UFS))
    r.checar("Dívida das prefeituras: ranking = ficha", div, nd)
    # o painel roda 3x por dia e os robôs, várias: logo depois de uma coleta a diferença é só de horário
    r.checar("Painel principal = soma dos sites estaduais (se os robôs coletaram depois do painel, rode mensageiro.py e repita)", hubd, nh, "AVISO")
    return r.itens


def ceara(raiz, _cfg):
    """O Ceará tem fonte e formato próprios (TCE-CE): lista x ficha da cidade e total x áreas."""
    r = Registro("contas")
    d = dados(raiz, "quanto-custa-municipios")
    R = ler(d / "resumo.json")
    ix = {c: i for i, c in enumerate(R["campos"])}
    det, func, n, comuns = [], [], 0, Counter()
    for m in R["municipios"]:
        A = ler(d / "m" / f"{m['sim']}.json")["anos"]
        for a, l in m["anos"].items():
            x = A.get(a)
            if x is None:
                det.append(f"{m['nome']} {a}: sem ficha")
                continue
            n += 1
            org = x.get("orgaos") or {}
            x = {**x, **{k: org[o]["gasto"] for k, o in (("camara", "camara"), ("gab_prefeito", "prefeito"), ("gab_vice", "vice")) if isinstance(org.get(o), dict) and "gasto" in org[o]}}
            for k, i in ix.items():
                if k in x and isinstance(x[k], (int, float)) and isinstance(l[i], (int, float)):
                    comuns[k] += 1
                    if not perto(l[i], x[k]):
                        det.append(f"{m['nome']} {a} {k}: {l[i]} x {x[k]}")
            if x.get("por_funcao") and x.get("gasto_total") is not None and not perto(sum(x["por_funcao"].values()), x["gasto_total"]):
                func.append(f"{m['nome']} {a}")
    r.checar(f"Prefeituras CE: lista = ficha da cidade ({', '.join(comuns)})", det, n)
    if "gasto_total" not in comuns or "camara" not in comuns:
        r.add("NAO_VERIFICADO", "Prefeituras CE: gasto total ou câmara não aparece na ficha", list(comuns))
    r.checar("Prefeituras CE: soma das áreas = gasto total", func, n)
    return r.itens


def _notas_ce(f):
    D = ler(f)
    i = D["colunas"].index("valor")
    return f.parent.name, str(D["ano"]), D["total"], sum(l[i] for l in D["linhas"]), len(D["linhas"]) == D["n_favorecidos"], D["mes_ref"], D["conferencia"].get("ok")


def ceara_notas(raiz, _cfg):
    """Pagamentos nota a nota do Ceará (dois repositórios à parte, no ar) x gasto total da cidade."""
    r = Registro("contas")
    R = ler(dados(raiz, "quanto-custa-municipios") / "resumo.json")
    g, mr = R["campos"].index("gasto_total"), R["campos"].index("mes_ref")
    G = {(str(m["sim"]), a): (l[g], l[mr]) for m in R["municipios"] for a, l in m["anos"].items()}
    fs = [f for x in SO_DADOS[:2] for d in (dados(raiz, x) / "f").iterdir() for f in d.glob("*.json")]
    soma, tot, vistos, espera, pequenas, declaradas = [], [], set(), 0, 0, 0
    with ProcessPoolExecutor(3) as ex:
        for sim, a, t, s, n, mes, ok in ex.map(_notas_ce, fs, chunksize=20):
            vistos.add((sim, a))
            if not perto(t, s, 5) or not n:
                soma.append(f"{sim}/{a}: total {t:.2f} x soma {s:.2f}")
            v, m = G.get((sim, a), (None, None))
            if v is None or m != mes:             # prefeitura ainda não mandou o último mês, ou o detalhe é de um mês antes
                espera += 1
            elif not ok:                          # diferença entre nota e balancete que o robô já marca
                declaradas += 1
            elif abs(t - v) > max(1, .05 * v):
                tot.append(f"{sim}/{a}: notas {t:.2f} x gasto da cidade {v}")
            elif abs(t - v) > 1:
                pequenas += 1
    r.add("INFO", "Prefeituras CE: pagamentos x balancete", f"{pequenas} diferenças menores que 5%; {declaradas} maiores, já marcadas pelo robô; {espera} com meses diferentes")
    r.checar("Prefeituras CE: soma dos pagamentos por favorecido = total", soma, len(fs))
    r.checar("Prefeituras CE: pagamentos = gasto total da cidade (tolerância de 5%)", tot, len(fs), "AVISO")
    r.checar("Prefeituras CE: toda cidade e ano tem o detalhe", [f"{s}/{a}" for s, a in G if (s, a) not in vistos], len(G), "AVISO")
    return r.itens


def demais(raiz, _cfg):
    r = Registro("contas")
    # ---------- devedores
    d = dados(raiz, "quanto-custa-devedores")
    R = ler(d / "resumo.json")
    T = R["total"]
    tol = max(1.0, T[0] * 1e-10)                      # arredondamento de milhões de linhas: centavos por linha
    ruins = [k for k in ("base", "situacao", "pessoa", "uf", "ajuizado", "ano", "uf_pessoa", "base_situacao")
             if not (perto(sum(v[0] for v in R[k].values()), T[0], tol) and sum(v[1] for v in R[k].values()) == T[1])]
    if not perto(sum(f["valor"] for f in R["faixas"]) + R["pessoa"]["pf"][0], T[0], tol):
        ruins.append("faixas+PF")
    r.checar("Devedores: cada quadro soma o total", ruins, 9)
    for b, l in R["receitas"].items():
        falta = R["base"][b][0] - sum(x[1] for x in l)
        if falta < -tol or (len(l) < 25 and abs(falta) > tol):
            r.add("ERRO", f"Devedores: receitas de {b} não somam a base", falta)
    t10, em = R["top10"], ler(d / "empresas.json")
    val = lambda q: [l[q["campos"].index("total")] for l in q["linhas"]]
    i = {c: t10["campos"].index(c) for c in ("total", "sida", "prev", "fgts")}
    r.checar("Devedores: os 10 maiores estão em ordem e as partes somam",
             [l[2] for l in t10["linhas"] if abs(l[i["total"]] - l[i["sida"]] - l[i["prev"]] - l[i["fgts"]]) > 3]
             + (["ordem"] if val(t10) != sorted(val(t10), reverse=True) else []), len(t10["linhas"]))
    ve = val(em)
    r.checar("Devedores: lista de empresas em ordem, sem repetição e com o mesmo top 10",
             (["ordem"] if ve != sorted(ve, reverse=True) else [])
             + (["repetida"] if len({l[0] for l in em["linhas"]}) != len(ve) else [])
             + (["top 10 diferente"] if ve[:10] != val(t10) else []), len(ve))
    pj = R["pessoa"]["pj"][0] if "pj" in R["pessoa"] else T[0] - R["pessoa"]["pf"][0]
    conc = []
    for k, pct in R["concentracao"].items():
        if int(k) <= len(ve):
            s = sum(ve[:int(k)])
            if min(abs(100 * s / pj - pct), abs(100 * s / T[0] - pct)) > 0.02:
                conc.append(f"{k} maiores: {pct}% x {100 * s / pj:.2f}% (empresas) ou {100 * s / T[0]:.2f}% (total)")
    r.checar("Devedores: concentração recalculada", conc, sum(int(k) <= len(ve) for k in R["concentracao"]))
    # ---------- dívida pública
    D = ler(dados(raiz, "quanto-custa-divida") / "divida.json")
    q, m = D["resumo"], D["mensal"]
    pares = {"dívida líquida = esferas": (q["dlsp"], sum(q["esferas_dlsp"].values())),
             "juros = esferas": (q["juros_12m"], sum(q["esferas_juros_12m"].values())),
             "nominal = juros + primário": (q["nominal_12m"], q["juros_12m"] + q["primario_12m"]),
             "emitido = mercado + BC": (q["dpmf_emitido"], q["dpmf_mercado"] + q["dpmf_bc"]),
             "indexadores = 100%": (sum(q["indexadores"].values()), 100),
             "último mês da dívida bruta": (q["dbgg"], m["dbgg"][m["meses"].index(q["referencia"])]),
             "% do PIB": (q["dbgg_pib"], 100 * q["dbgg"] / q["pib12"])}
    r.checar("Dívida pública: contas fecham", [f"{k}: {a} x {b}" for k, (a, b) in pares.items() if abs(a - b) > 0.5], len(pares))
    r.checar("Dívida pública: séries do mesmo tamanho", [k for k, v in m.items() if isinstance(v, list) and len(v) != len(m["meses"])], len(m))
    # ---------- índice
    I = ler(dados(raiz, HUB) / "indice.json")
    M = I["municipios"]
    fx = lambda n: "ruim" if n < 50 else "regular" if n < 80 else "boa"
    tema = [q[0] for q in I["perguntas"]]
    r.checar("Índice: nota = respostas da ficha e faixa certa",
             [f"{x['uf']} {x['nome']}" for x in M if x["nota"] != max(0, int(100 * sum(x["r"]) / len(tema) + .5) - x["desc"]) or x["faixa"] != fx(x["nota"])
              or x["pts"] != [sum(v for v, t in zip(x["r"], tema) if t == k) for k in range(3)]], len(M))
    # as dez respostas do Tesouro, refeitas direto do arquivo do Ranking do Siconfi (ordem das perguntas da ficha)
    K = ler(dados(raiz, HUB) / "ranking_siconfi.json")
    pos = {0: "rreo", 1: "rreo_prazo", 2: "dca_prazo", 4: "despesa", 5: "receita", 6: "anexos", 7: "fpm", 8: "funcao", 9: "negativos", 10: "msc_unicas"}
    ibge = {m["sim"]: m["ibge"] for m in ler(dados(raiz, "quanto-custa-municipios") / "resumo.json")["municipios"]}
    conv = lambda v: 1 if v >= .999 else .5 if v >= .499 else 0
    dif, calado = [], []
    for x in M:
        l = K["municipios"][str(ibge[x["id"]] if x["uf"] == "CE" else x["id"])]
        dif += [f"{x['uf']} {x['nome']}: {c}" for i, c in pos.items() if x["r"][i] != conv(l[K["campos"].index(c)] or 0)]
        if {i for i, v in enumerate(x["r"]) if v < 1} != {p[0] for p in x["provas"]}:
            calado.append(f"{x['uf']} {x['nome']}")
        # desconto por retificação, refeito da nota do Tesouro (dividida por 2 para quem não entregou tudo)
        q = (l[K["campos"].index("retificacoes")] or 0) * (1 if l[0] >= .999 else 2)
        if x["desc"] != (2 if .65 < q < .75 else 4 if .55 < q < .65 else 6 if .45 < q < .55 else 0):
            dif.append(f"{x['uf']} {x['nome']}: desconto {x['desc']} (Tesouro {q})")
    r.checar("Índice: respostas = Ranking do Siconfi", dif, len(M) * len(pos))
    r.checar("Índice: toda resposta que não é 'sim' tem a explicação na ficha", calado, len(M))
    C = defaultdict(Counter)
    for x in M:
        C[x["uf"]][x["faixa"]] += 1
        C["todos"][x["faixa"]] += 1
    r.checar("Índice: resumo por estado", [u for u, v in I["resumo_municipios"].items() if any(v[k] != C[u][k] for k in ("boa", "regular", "ruim"))], len(C))
    # ---------- relatório refeito depois da nossa coleta (o robô do estado deve reler no dia seguinte)
    velho, n = [], 0
    for a, v in ler(dados(raiz, HUB) / "retificacoes.json")["anos"].items():
        for u in UFS:
            R = ler(dados(raiz, f"quanto-custa-municipios-{u.lower()}") / "resumo.json")
            g, p = R["campos"].index("gasto_total"), R["campos"].index("periodo")
            for m in R["municipios"]:
                l, w = m["anos"].get(a), v["municipios"].get(str(m["ibge"]))
                if l and w and l[p] == 6 and w[1] is not None:
                    n += 1
                    if abs(l[g] - w[1]) > .01:
                        velho.append(f"{u} {m['nome']} {a}: site {l[g]:,.2f} x Tesouro {w[1]:,.2f} (entrega de {w[0][:10]})")
    r.checar("Prefeituras: gasto do ano fechado = última versão entregue ao Tesouro", velho, n)
    V = ler(dados(raiz, HUB) / "retificacoes.json")
    corte = (date.fromisoformat(V["inicio"]) - timedelta(days=60)).isoformat()      # o vigia só pode ver mudança posterior ao início dele
    mud = [x for v in V["anos"].values() for x in v["mudancas"]]
    r.checar("Cidade só aparece como 'refez as contas' com entrega nova no Tesouro", [f"{x[1]} {x[2]}: entrega de {x[3]}" for x in mud if x[3] < corte], max(1, len(mud)))
    pf = ler(dados(raiz, "quanto-custa-devedores") / "cruzamento.json")["totais"]["por_fonte"]
    r.checar("Devedores: todas as fontes do cruzamento trouxeram dados", [f"{f}: R$ 0" for f, v in pf.items() if not v[0]], len(pf))
    # ---------- incentivos fiscais
    b = dados(raiz, "isencao-fiscal")
    S, E, X = ler(b / "resumo.json"), ler(b / "empresas.json"), ler(b / "cruzamento.json")
    det = {}
    for f in (b / "det").glob("*.json"):
        det.update(ler(f))
    tt = S["total"]
    ruins = [n for n, v in (("empresas", sum(x[3] for x in E)), ("programas", sum(x[1] for x in S["porPrograma"])), ("anos", sum(x[1] for x in S["porAno"]))) if abs(v - tt) > 5]
    if len(E) != S["empresas"]:
        ruins.append("nº de empresas")
    r.checar("Incentivos: empresas, programas e anos somam o total", ruins, 4)
    r.checar("Incentivos: ficha = lista", [x[1] for x in E if x[0] not in det or abs(sum(det[x[0]]["p"].values()) - x[3]) > 1 or abs(sum(det[x[0]]["y"].values()) - x[3]) > 1], len(E))
    dv = [x for x in E if x[6]]
    r.checar("Incentivos: cruzamento com devedores", [] if len(dv) == X["nComIncentivoEDivida"] and abs(sum(x[6] for x in dv) - X["somaDivida"]) < 5 else ["totais do cruzamento"], len(dv))
    por = {l[0]: l[em["campos"].index("total")] for l in em["linhas"]}
    velho = [x[1] for x in dv if re.sub(r"\D", "", x[0])[:8] in por and abs(por[re.sub(r"\D", "", x[0])[:8]] - x[6]) > max(5, x[6] * .001)]
    r.checar("Incentivos: a dívida mostrada é a mesma do site de devedores", velho, len(dv), "AVISO")
    # ---------- painel x políticos
    H = ler(dados(raiz, HUB) / "totais_hub.json")["esferas"]
    h = {a["ano"]: a["total_corrigido"] for a in ler(dados(raiz, "quanto-custa-deputados") / "historico.json")["anos"]}
    dif = [f"deputados {a}" for a, v, _ in H["deputados"]["historico"] if not perto(v, h.get(a))]
    for a, v, _ in H["senadores"]["historico"]:
        z = ler(dados(raiz, "quanto-custa-senadores") / str(a) / "resumo.json")
        if not perto(v, z["total"] * z["fator_ipca"]):
            dif.append(f"senadores {a}")
    r.checar("Painel principal = deputados e senadores, ano a ano", dif, len(h) * 2, "AVISO")
    return r.itens


def paginas(raiz, _cfg):
    """Páginas próprias de cidades e políticos: os valores da tabela 'ano a ano' são os dos painéis (o robô roda dias 2 e 16)."""
    r = Registro("contas")
    hub, linha = pasta(raiz, HUB), re.compile(r"<tr><td>(20\d\d)[^<]*</td><td>([^<]*)</td>(?:<td>[^<]*</td>)?<td>([^<]*)</td></tr>")
    val = lambda t: None if "R$" not in t else (-1 if t[0] == "−" else 1) * int(re.sub(r"\D", "", t))
    dif, orfas, n = [], [], 0
    fontes = {}
    for uf in ["CE", *UFS]:
        R = ler(dados(raiz, "quanto-custa-municipios" + ("" if uf == "CE" else f"-{uf.lower()}")) / "resumo.json")
        g, k = R["campos"].index("gasto_total"), R["campos"].index("camara")
        for m in R["municipios"]:
            fontes["municipio/" + (m["sim"] if uf == "CE" else m["ibge"]), uf] = {a: (l[g], l[k]) for a, l in m["anos"].items()}
    for repo, ch, tot, cota, h in (("quanto-custa-deputados", "deputados", "custo_mandato", "cota_parlamentar", "dep-"), ("quanto-custa-senadores", "senadores", "custo", "ceaps", "sen-")):
        for p in sorted(dados(raiz, repo).glob("20*/resumo.json")):
            for x in ler(p)[ch]:
                fontes.setdefault((h + str(x["id"]), ""), {})[p.parent.name] = (x[tot], x["custos"].get(cota) or 0)
    for f in [*hub.glob("cidades/*/*/index.html"), *hub.glob("deputados-federais/*/index.html"), *hub.glob("senadores/*/index.html")]:
        t = f.read_text("utf-8")
        nome, alvo = "/".join(f.parts[len(hub.parts):-1]), re.search(r'class="fx-botao" href="[^"]*#([^"]+)"', t)
        F = fontes.get((alvo[1], f.parts[-3].upper() if "cidades" in f.parts else "")) if alvo else None
        if not F:
            orfas.append(nome)
            continue
        for a, total, sub in linha.findall(t):
            for v, o in ((val(total), F.get(a, (None, None))[0]), (val(sub), F.get(a, (None, None))[1])):
                n += 1
                if v is not None and (o is None or abs(v - o) > 1):
                    dif.append(f"{nome} {a}: página {v:,} x painel {o}")
    # listas de estados escritas à mão nas telas: RJ e SC ficaram semanas fora do ranking nacional da dívida
    mun, falt = pasta(raiz, "quanto-custa-municipios") / "docs", []
    for arq, var in (("todos.js", "const UF = {"), ("index.html", "var ESTADOS = {")):
        t = (mun / arq).read_text("utf-8")
        lista = t[t.index(var):].split("}", 1)[0]
        falt += [f"{arq}: falta {u}" for u in ["CE", *UFS] if not re.search(rf"\b{u.lower()}:", lista)]
    r.checar("Todos os estados aparecem no seletor e na lista nacional da dívida", falt, 2 * (len(UFS) + 1))
    r.checar("Páginas próprias: nenhuma sem ficha no painel", orfas, len(fontes))
    r.checar("Páginas próprias: ano fechado = painel", [d for d in dif if d.split()[1][:4] < str(ANO_ATUAL)], n)
    r.checar("Páginas próprias: ano corrente em dia (diferença some na rodada dos dias 2 e 16)", [d for d in dif if d.split()[1][:4] == str(ANO_ATUAL)], n, "INFO")
    return r.itens
