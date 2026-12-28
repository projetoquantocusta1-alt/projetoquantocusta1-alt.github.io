"""5. FONTE OFICIAL: o que está no site é o que o órgão publica HOJE? (amostra sorteada, semente no relatório)

É a única checagem que pega erro de coleta. Site fora do ar ou bloqueado = NÃO VERIFICADO, nunca OK."""
import csv
import io
import json
import os
import random
import re
import subprocess
import time
import urllib.parse
import zipfile
from collections import defaultdict

from base import HUB, UFS, Registro, dados, ler, pasta, perto

TESOURO = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/"


class Indisponivel(Exception):
    pass


def baixar(url, segundos=60):
    p = subprocess.run(["curl", "-sSL", "--fail", "--retry", "3", "--retry-delay", "4", "-m", str(segundos), url], capture_output=True)
    if p.returncode:
        raise Indisponivel(p.stderr.decode("utf-8", "ignore").strip()[:200])
    return p.stdout


def _tesouro(caminho, **q):
    time.sleep(1)                       # regra do projeto: no máximo 1 consulta por segundo
    for t in range(2):
        try:
            return json.loads(baixar(TESOURO + caminho + "?" + urllib.parse.urlencode(q), 45))["items"]
        except (Indisponivel, ValueError, KeyError) as e:
            erro = e
            time.sleep(3)
    raise Indisponivel(str(erro))


def _prefeitura(x):
    """O código da cidade no Tesouro traz também a câmara e consórcios de municípios com sede nela."""
    return (x.get("instituicao") or "prefeitura").strip().lower().startswith("prefeitura")


def _entregues(ibge, ano):
    """Leitura própria do extrato (não usa o código do robô: um erro lá não pode se esconder aqui)."""
    rreo, rgf = {}, {}
    for x in _tesouro("extrato_entregas", id_ente=ibge, an_referencia=ano):
        n = (x["entregavel"] or "").lower()
        if x.get("status_relatorio") not in ("HO", "RE") or not _prefeitura(x):
            continue
        if n.startswith("relatório resumido"):
            rreo[x["periodo"]] = "simplificado" in n
        elif n.startswith("relatório de gestão fiscal"):
            rgf[x["periodicidade"], x["periodo"]] = "simplificado" in n
    return rreo, rgf


def prefeituras(raiz, cfg):
    r = Registro("fonte oficial")
    sorte, n = random.Random(cfg["semente"]), cfg.get("amostra", 12)
    com, sem, div = [], [], []
    for uf in cfg.get("ufs", UFS):
        d = dados(raiz, f"quanto-custa-municipios-{uf.lower()}")
        R, M = ler(d / "resumo.json"), ler(d / "meta.json")
        ix = {c: i for i, c in enumerate(R["campos"])}
        cod = {m["nome"]: m["ibge"] for m in R["municipios"]}
        com += [(uf, m["nome"], m["ibge"], a, l[ix["periodo"]], l[ix["gasto_total"]], l[ix["camara"]]) for m in R["municipios"] for a, l in m["anos"].items()]
        sem += [(uf, x, cod[x], a) for a, l in M.get("faltas", {}).items() for x in l if x in cod]
        for m in ler(d / "divida.json")["municipios"]:
            div += [(uf, m["nome"], m["ibge"], a, v[0], v[3]) for a, v in m["por_ano"].items()]
    difs, novo, n1 = [], [], 0
    fal, n2, dd, n3 = [], 0, [], 0
    try:
        for uf, nome, ib, a, per, g, c in sorte.sample(com, min(n, len(com))):
            it = []
            for tipo in ("RREO", "RREO Simplificado"):
                it = _tesouro("rreo", an_exercicio=a, nr_periodo=per, co_tipo_demonstrativo=tipo, no_anexo="RREO-Anexo 02", id_ente=ib)
                it = [x for x in it if _prefeitura(x)]
                if it:
                    break
            emp = [x for x in it if x["coluna"].startswith("DESPESAS EMPENHADAS ATÉ O BIMESTRE")]
            tot = sum(x["valor"] or 0 for x in emp if x["conta"].startswith("DESPESAS (EXCETO INTRA"))
            leg = sum(x["valor"] or 0 for x in emp if x["conta"] == "Legislativa")
            n1 += 1
            if not (perto(tot, g) and perto(leg, c)):
                difs.append(f"{uf} {nome} {a}: Tesouro {tot:.2f}/{leg:.2f} x site {g}/{c}")
        r.checar(f"Tesouro: gasto total e câmara de {n1} cidades sorteadas (diferença = prefeitura retificou depois, ou leitura errada)", difs, n1)
        for uf, nome, ib, a in sorte.sample(sem, min(n, len(sem))):
            rreo, _ = _entregues(ib, a)
            n2 += 1
            # ano aberto: qualquer bimestre derruba o "não entregou"; ano fechado: só o 6º (ano inteiro)
            hoje = time.gmtime().tm_year
            if (6 in rreo) if int(a) < hoje - 1 else rreo:
                fal.append(f"{uf} {nome} {a}: entregou {sorted(rreo)}")
        r.checar("Tesouro: quem o site diz que NÃO entregou não entregou mesmo", fal, n2)
        for uf, nome, ib, a, dcl, _f in sorte.sample(div, min(max(3, n // 2), len(div))):
            _, rgf = _entregues(ib, a)
            ach = []
            for (pd, p), s in rgf.items():
                it = _tesouro("rgf", an_exercicio=a, in_periodicidade=pd, nr_periodo=p, co_tipo_demonstrativo="RGF Simplificado" if s else "RGF",
                              no_anexo="RGF-Anexo 02", co_esfera="M", co_poder="E", id_ente=ib)
                ach += [x["valor"] or 0 for x in it if x["cod_conta"] == "DividaConsolidadaLiquida"]
            n3 += 1
            if not any(perto(v, dcl) for v in ach) and not (not ach and not dcl):
                dd.append(f"{uf} {nome} {a}: site {dcl} x Tesouro {ach[-3:]}")
        r.checar("Tesouro: dívida de cidades sorteadas", dd, n3)
    except Indisponivel as e:
        r.add("NAO_VERIFICADO", "Tesouro Nacional (prefeituras e dívida)", f"{e} | antes da falha: {n1} valores, {n2} faltas, {n3} dívidas")
        for t, l in (("valores", difs), ("faltas", fal), ("dívida", dd)):
            if l:
                r.add("ERRO", f"Tesouro: diferença em {t}", l[:5])
    return r.itens


def camara(raiz, cfg):
    r = Registro("fonte oficial")
    d = dados(raiz, "quanto-custa-deputados")
    ano = time.gmtime().tm_year
    for a in cfg.get("anos") or (ano - 1, random.Random(cfg["semente"]).randint(2009, ano - 2)):
        try:
            z = zipfile.ZipFile(io.BytesIO(baixar(f"https://www.camara.leg.br/cotas/Ano-{a}.csv.zip", 90)))
        except (Indisponivel, zipfile.BadZipFile) as e:
            r.add("NAO_VERIFICADO", f"Câmara: arquivo da cota de {a}", e)
            continue
        f = lambda v: float((v or "0").replace(".", "").replace(",", ".") if "," in (v or "") else v or 0)
        # desde 22/12/2026 a Câmara publica os reembolsos com o sinal invertido (as passagens SIGEPA/RPA, não)
        S, linhas = defaultdict(float), []
        for l in csv.DictReader(io.TextIOWrapper(z.open(next(n for n in z.namelist() if n.lower().endswith(".csv"))), "utf-8-sig"), delimiter=";"):
            if l.get("ideCadastro"):
                linhas.append((int(l["ideCadastro"]), not re.search(r"SIGEPA|RPA\b", l["txtDescricao"].upper()), f(l["vlrDocumento"]), f(l["vlrLiquido"])))
        base = [v < 0 for _, reemb, doc, v in linhas if reemb and doc > 0 and v]
        inv = bool(base) and sum(base) > len(base) / 2
        for i, reemb, _, v in linhas:
            S[i] += -v if inv and reemb else v
        if inv:
            r.add("INFO", f"Câmara {a}: arquivo oficial com o sinal dos reembolsos invertido", f"{sum(base)} de {len(base)} notas; o robô corrige (corrigir_sinal em coletor/camara.py)")
        D = ler(d / str(a) / "resumo.json")["deputados"]
        cota = sum(x["custos"].get("cota_parlamentar") or 0 for x in D)
        notas = sum((x["custos"].get("cota_parlamentar") or 0) - (x.get("cota_sem_nota") or 0) for x in D)
        s = sum(S[x["id"]] for x in D)
        r.checar(f"Câmara {a}: notas do arquivo oficial cobrem 97% a 103% da cota do site", [f"arquivo R$ {s:,.0f} x cota R$ {cota:,.0f}"] if not .97 < s / cota < 1.03 else [], len(D))
        dif = [f"{x['nome']}: arquivo {S[x['id']]:,.2f} x site {(x['custos'].get('cota_parlamentar') or 0) - (x.get('cota_sem_nota') or 0):,.2f}" for x in D
               if abs(S[x["id"]] - ((x["custos"].get("cota_parlamentar") or 0) - (x.get("cota_sem_nota") or 0))) > 1]
        r.checar(f"Câmara {a}: notas de cada deputado iguais às do site (soma do site R$ {notas:,.0f}; do arquivo R$ {s:,.0f}; se a Câmara publicou notas depois, recolete o ano)", dif, len(D), "AVISO")
    return r.itens


MESES = "JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ".split()


def camara_paginas(raiz, cfg):
    """Cota mês a mês de deputados sorteados = página oficial de hoje. A Câmara corrige o ano passado o ano todo; enquanto
    não relemos, a diferença aparece na ficha como "sem nota" e parece suspeita."""
    r = Registro("fonte oficial")
    d, ano, sorte = dados(raiz, "quanto-custa-deputados"), time.gmtime().tm_year, random.Random(cfg["semente"])
    for a in cfg.get("anos") or (ano - 1, ano - 2):
        dif, n = [], 0
        for x in sorte.sample(ler(d / str(a) / "resumo.json")["deputados"], cfg.get("deputados", 20)):
            try:
                t = baixar(f"https://www.camara.leg.br/deputados/{x['id']}?ano={a}", 40).decode("utf-8", "replace")
            except Indisponivel:
                continue
            t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))
            m = re.search(r"Cota parlamentar(?:(?!Verba de gabinete).)*?Gasto mensal((?:(?!Verba de gabinete).)*?)Detalhamento", t, re.I)
            if not m:           # sem gasto de cota no ano: a página nem mostra o quadro
                continue
            n += 1
            site = ler(d / str(a) / "dep" / f"{x['id']}.json")["mensal"]["cota"]
            for mes, v in re.findall(rf"\b({'|'.join(MESES)}) (-?[\d.]+,\d\d)", m[1]):
                v, s = float(v.replace(".", "").replace(",", ".")), site[MESES.index(mes)]
                if abs(v - s) > 2:
                    dif.append(f"{x['nome']} {mes}/{a}: página {v:,.0f} x site {s:,.0f}")
            time.sleep(0.5)
        r.checar(f"Câmara {a}: cota mês a mês igual à página oficial de hoje (deputados sorteados)", dif, n)
    return r.itens


def senado(raiz, cfg):
    r = Registro("fonte oficial")
    ano = time.gmtime().tm_year
    for a in cfg.get("anos") or (ano - 1, ano - 2, ano - 3, random.Random(cfg["semente"]).randint(2009, ano - 4)):
        try:
            t = baixar(f"https://www.senado.leg.br/transparencia/LAI/verba/despesa_ceaps_{a}.csv", 90).decode("latin-1")
        except Indisponivel as e:
            r.add("NAO_VERIFICADO", f"Senado: arquivo da cota de {a}", e)
            continue
        i = t.find('"ANO"') if '"ANO"' in t else t.find("ANO;")
        soma = n = pulou = 0
        por = defaultdict(float)
        for l in csv.DictReader(io.StringIO(t[i:]), delimiter=";"):
            # linha quebrada na origem (falta uma coluna, 2 casos em 2015): o valor cai em DETALHAMENTO e o código em VALOR
            v = (l.get("VALOR_REEMBOLSADO" if l.get("COD_DOCUMENTO") is not None else "DETALHAMENTO") or "").strip()
            if re.fullmatch(r"-?(?=[\d,])[\d.]*(,\d{1,2})?", v):
                x = float(v.replace(".", "").replace(",", "."))
                soma += x
                por[l["SENADOR"].strip().upper()] += x
                n += 1
            else:
                pulou += 1
        R = ler(dados(raiz, "quanto-custa-senadores") / str(a) / "resumo.json")
        site = {x["nome"].upper(): x["custos"].get("ceaps", 0) for x in R["senadores"]}
        dif = [f"{k}: arquivo {por[k]:,.2f} x site {v:,.2f}" for k, v in site.items() if k in por and abs(por[k] - v) > 1]
        rel = abs(soma - R["total_ceaps"]) / R["total_ceaps"] if n else 1
        # até 1% costuma ser o Senado que corrigiu notas depois da nossa coleta: recoletar o ano. Mais que isso é erro.
        r.checar(f"Senado {a}: cota = arquivo oficial de hoje (R$ {soma:,.2f} x site R$ {R['total_ceaps']:,.2f}; {n} notas, {pulou} ilegíveis)",
                 dif or ([f"diferença de {100 * rel:.2f}%"] if abs(soma - R["total_ceaps"]) > 5 else []), n, "ERRO" if rel > .01 else "AVISO")
    return r.itens


def banco_central(raiz, _cfg):
    r = Registro("fonte oficial")
    D = ler(dados(raiz, "quanto-custa-divida") / "divida.json")
    m = D["mensal"]
    ruins, n = [], 0
    for k in ("dbgg", "dbgg_pib", "dlsp", "dlsp_pib", "juros", "primario"):
        try:
            L = json.loads(baixar(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{D['fontes'][k]['codigo']}/dados/ultimos/12?formato=json", 40))
        except (Indisponivel, ValueError) as e:
            r.add("NAO_VERIFICADO", f"Banco Central: série {k}", e)
            continue
        for x in L:
            mes = f"{x['data'][6:]}-{x['data'][3:5]}"
            n += 1
            if mes not in m["meses"]:
                ruins.append(f"{k} {mes}: ainda não está no site")
            elif not perto(float(x["valor"]), m[k][m["meses"].index(mes)], 0.02):
                ruins.append(f"{k} {mes}: BC {x['valor']} x site {m[k][m['meses'].index(mes)]}")
        time.sleep(.5)
    if n:
        r.checar("Banco Central: últimos 12 meses das séries principais", ruins, n)
    return r.itens


def ranking_siconfi(raiz, _cfg):
    """Índice das cidades: o arquivo guardado é igual ao Ranking do Siconfi publicado hoje pelo Tesouro."""
    r = Registro("fonte oficial")
    K = ler(dados(raiz, HUB) / "ranking_siconfi.json")
    try:
        z = zipfile.ZipFile(io.BytesIO(baixar("https://ranking-municipios.tesouro.gov.br/static/data/down_loads/municipios_bspn.zip", 60)))
    except (Indisponivel, zipfile.BadZipFile) as e:
        r.add("NAO_VERIFICADO", "Ranking do Siconfi", e)
        return r.itens
    L = list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), "utf-8-sig", newline=""), delimiter=";"))
    ex = max(int(l["exercicio"]) for l in L)
    dif = [] if ex == K["exercicio"] else [f"o Tesouro já publicou {ex}; o site usa {K['exercicio']}"]
    n = 0
    for l in L:
        if int(l["exercicio"]) == K["exercicio"]:
            n += 1
            g = K["municipios"].get(l["Ente"], [])
            o = [float(l[c].replace(",", ".")) if l[c] else None for c in K["codigos"].values()]
            if len(g) != len(o) or any((a is None) != (b is None) or (a is not None and abs(a - b) > .001) for a, b in zip(g, o)):
                dif.append(f"{l['nome']}: site {g} x Tesouro {o}")
    r.checar(f"Ranking do Siconfi {K['exercicio']} = arquivo do Tesouro", dif, n)
    return r.itens


def nao_cobertas(_raiz, _cfg):
    """Diz em voz alta o que esta auditoria NÃO compara com a origem."""
    r = Registro("fonte oficial")
    for x in ("Prefeituras do Ceará (TCE-CE)", "Fornecedores de São Paulo (TCE-SP)", "Assembleias (CE, BA, RN, MG, SC)", "Devedores (PGFN)",
              "Incentivos fiscais (Receita)", "Salários, gabinetes e emendas dos deputados", "Eleitos (TSE) e população (IBGE)"):
        r.add("NAO_VERIFICADO", x, "sem comparação automática com a fonte; as contas internas foram conferidas")
    return r.itens
