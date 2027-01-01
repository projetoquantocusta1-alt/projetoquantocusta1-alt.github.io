"""Páginas próprias (endereço fixo, título e texto prontos no HTML) para cada cidade, deputado federal e senador.

Os painéis são um arquivo só e montam a ficha no navegador, por isso os buscadores não enxergam cada ficha. Aqui cada uma
ganha um resumo simples, com os mesmos números publicados, que leva à ficha completa.
  /cidades/<uf>/<cidade>/   /deputados-federais/<nome>/   /senadores/<nome>/   e as listas de cada grupo
Também grava sitemap-fichas.xml. Só reescreve o que mudou e nunca apaga página (o endereço de quem deixou o mandato continua).

Uso: python robo/paginas.py [--local /home/user]
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import unicodedata
from datetime import date
from html import escape as e
from pathlib import Path

from indice import INICIO, tit
from mensageiro import SICONFI, Fonte

RAIZ = Path(__file__).resolve().parents[1]
SITE = "https://quantocustaum.com/"
NOMES = {"CE": "Ceará", **SICONFI}
MESES = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
# gasto por habitante fora disto costuma ser erro de preenchimento: a página existe, mas não é oferecida ao buscador
FAIXA_HAB = (2000, 40000)
MIN_HAB = 1000
SEM = "sem valor confiável"
MODELO = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">{robots}
<link rel="icon" href="/marca/favicon.svg" type="image/svg+xml">
<meta property="og:title" content="{titulo}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="https://quantocustaum.com/og.png">
<meta property="og:url" content="{url}">
<meta property="og:type" content="website">
<meta property="og:locale" content="pt_BR">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ld}</script>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600;700&family=Manrope:wght@700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/hub.css?v=20">
<link rel="stylesheet" href="/marca/tokens.css?v=1">
<link rel="stylesheet" href="/marca/marca.css?v=1">
<link rel="stylesheet" href="/fichas.css?v=2">
</head>
<body>
<header class="topo"><div class="topo-in"><a class="marca" href="/"><img class="marca-logo" src="/marca/logo-horizontal-negativo.svg" alt="Quanto Custa?" width="164" height="30"></a>
<button class="hamb" id="hamb" aria-label="Abrir menu" aria-expanded="false" aria-controls="menu"><span></span><span></span><span></span></button>
<nav id="menu" data-auto><a href="/">← Início</a></nav></div></header>
<main class="fx">
<nav class="fx-trilha" aria-label="Você está em">{trilha}</nav>
<h1>{h1}</h1>
{corpo}
</main>
<footer class="rodape">Quanto Custa · projeto independente, sem vínculo com nenhum órgão público · <a href="/sobre/">Sobre</a> · <a href="/privacidade/">Privacidade</a> · <a href="https://github.com/projetoquantocusta1-alt/projetoquantocusta1-alt.github.io/issues">Pedir correção</a></footer>
<script data-goatcounter="https://quantocustaum.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
<script src="/menu.js?v=3"></script>
</body>
</html>
"""


def slug(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()).strip("-")


def num(v: float, d: int = 0) -> str:
    return f"{v:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def rs(v: float) -> str:
    return ("−" if v < 0 else "") + "R$ " + num(abs(v))


def curto(v: float) -> str:
    for lim, um, mais in ((1e9, "bilhão", "bilhões"), (1e6, "milhão", "milhões")):
        if abs(v) >= lim:
            x = round(v / lim, 1)
            return f"R$ {num(x, 1).removesuffix(',0')} {um if x < 2 else mais}"
    return rs(v)


def pagina(caminho: str, titulo: str, desc: str, h1: str, corpo: str, trilha: list[tuple[str, str]], ld: dict | None = None, indexar: bool = True) -> bool:
    """Grava a página se ela mudou. trilha = [(nome, caminho)] sem a própria página."""
    url = SITE + caminho
    passos = [("Início", ""), *trilha, (h1, caminho)]
    itens = [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + c} for i, (n, c) in enumerate(passos)]
    grafo = {"@context": "https://schema.org", "@graph": [{"@type": "BreadcrumbList", "itemListElement": itens},
             {"@type": "WebPage", "name": titulo, "url": url, "inLanguage": "pt-BR", "isPartOf": {"@type": "WebSite", "name": "Quanto Custa", "url": SITE}, **({"about": ld} if ld else {})}]}
    html = MODELO.format(titulo=e(titulo), desc=e(desc), url=url, h1=e(h1), corpo=corpo, robots="" if indexar else '\n<meta name="robots" content="noindex,follow">',
                         ld=json.dumps(grafo, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
                         trilha=" › ".join(f'<a href="/{c}">{e(n)}</a>' for n, c in passos[:-1]))
    arq = RAIZ / caminho / "index.html"
    if arq.exists() and arq.read_text("utf-8") == html:
        return False
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(html, "utf-8")
    return True


def cartoes(l: list[tuple[str, str, str]]) -> str:
    return '<div class="fx-num">' + "".join(f"<div><small>{e(a)}</small><b>{e(b)}</b><span>{e(c)}</span></div>" for a, b, c in l) + "</div>"


def tabela(cab: list[str], linhas: list[list[str]]) -> str:
    return ('<div class="fx-tab"><table><thead><tr>' + "".join(f"<th>{e(c)}</th>" for c in cab) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in l) + "</tr>" for l in linhas) + "</tbody></table></div>")


# ------------------------------------------------------------------ cidades
def ler_cidades(local: Path | None) -> dict[str, list[dict]]:
    """{uf: [{nome, id, anos: {ano: {total, pop, camara, ver, teto, motivo}}}]}, só com anos fechados."""
    out = {}
    for uf in NOMES:
        r = Fonte("quanto-custa-municipios" + ("" if uf == "CE" else f"-{uf.lower()}"), local).get("resumo.json") or {}
        if not r.get("municipios"):
            print(f"{uf}: sem dados agora; páginas anteriores mantidas")
            continue
        C, L = r["campos"], []
        estranho = {(int(a), x[0]) for a, l in ((Fonte("quanto-custa-municipios" + ("" if uf == "CE" else f"-{uf.lower()}"), local).get("meta.json") or {}).get("gasto_estranho") or {}).items() for x in l}
        for m in r["municipios"]:
            A = {}
            for a, l in m["anos"].items():
                x = dict(zip(C, l))
                fechado = str(x.get("mes_ref"))[-2:] == "12" if uf == "CE" else x.get("periodo") == 6
                if int(a) < INICIO or not fechado or not x.get("gasto_total") or not x.get("populacao"):
                    continue
                ruim = x.get("situacao_camara") == "sem_balancete" or x.get("alerta") in ("zerada", "fora_do_padrao") or not x.get("camara")
                A[int(a)] = {"total": x["gasto_total"], "pop": x["populacao"], "camara": None if ruim else x["camara"], "ver": x.get("n_vereadores"), "estranho": (int(a), m["nome"]) in estranho, "teto": x.get("teto_subsidio_vereador")}
            L.append({"nome": tit(m["nome"]) if uf == "CE" else m["nome"], "id": m["sim"] if uf == "CE" else m["ibge"], "anos": A})
        out[uf] = L
    return out


def cidades(local: Path | None, hoje: date) -> tuple[list[str], int]:
    I = json.loads((RAIZ / "dados" / "indice.json").read_text("utf-8"))
    notas = {(m["uf"], str(m["id"])): m for m in I["municipios"]}
    D, mapa, mudou = ler_cidades(local), ["cidades/"], 0
    ref = hoje.year - 1
    for uf, L in D.items():
        est, u = NOMES[uf], uf.lower()
        L = [m for m in L if any(a >= ref - 1 for a in m["anos"])]
        base = {a: [m["anos"][a]["camara"] / m["anos"][a]["pop"] for m in L if a in m["anos"] and m["anos"][a]["camara"]] for a in range(INICIO, ref + 1)}
        vistos, lista = set(), []
        for m in sorted(L, key=lambda m: slug(m["nome"])):
            s = slug(m["nome"])
            s = s if s not in vistos else f"{s}-{m['id']}"
            vistos.add(s)
            plaus = [b for b, y in m["anos"].items() if y["total"] / y["pop"] >= MIN_HAB and not y["estranho"]]
            a = max(plaus) if plaus else max(m["anos"])      # valor impossível de tão baixo não vira destaque
            x, nome, cam = m["anos"][a], m["nome"], m["anos"][a]["camara"]
            hab = x["total"] / x["pop"]
            fonte = "Tribunal de Contas do Estado do Ceará (TCE-CE)" if uf == "CE" else "Tesouro Nacional (Siconfi)"
            cs = [("Prefeitura e câmara, no ano", curto(x["total"]), f"{rs(hab)} por habitante")]
            p = [f"Em {a}, a prefeitura e a câmara de {nome} gastaram {curto(x['total'])}, o que dá {rs(hab)} por habitante ({num(x['pop'])} moradores)."]
            if cam:
                cs.append(("Só a câmara municipal", curto(cam), f"{rs(cam / x['pop'])} por habitante"))
                p.append(f"A câmara municipal custou {curto(cam)}, ou {rs(cam / x['pop'])} por habitante. Na cidade do meio da lista do estado, a câmara custou {rs(statistics.median(base[a]))} por habitante.")
                if x["ver"]:
                    cs.append(("Câmara, por vereador", curto(cam / x["ver"]), f"{num(x['ver'])} vereadores"))
                    p.append(f"São {num(x['ver'])} vereadores: {curto(cam / x['ver'])} por vereador no ano. Esse valor inclui servidores, assessores e o funcionamento da câmara, e não só o salário.")
            else:
                p.append(f"O gasto da câmara de {a} não aparece aqui porque veio zerado ou fora do padrão no relatório oficial.")
            if a < max(m["anos"]):
                p.append(f"O destaque é {a} porque os valores que a prefeitura enviou depois parecem errados.")
            n = notas.get((uf, str(m["id"])))
            ind = ""
            if n:
                cs.append(("Nota das contas", f"{n['nota']} de 100", f"faixa {n['faixa']}"))
                ind = (f"<h2>Nota das contas de {e(nome)}</h2><p>No <a href=\"/indice/?aba=cidades&amp;uf={u}\">Índice de Transparência e Governança</a>, {e(nome)} tem nota <b>{n['nota']} de 100</b>. "
                       "A nota mede se a prefeitura entrega as contas no prazo e se os números fecham. Ela não diz se o gasto foi bom ou honesto.</p>")
            t = tabela(["Ano", "Prefeitura e câmara", "Por habitante", "Só a câmara"],
                       [[str(b), *([rs(y["total"]), rs(y["total"] / y["pop"])] if MIN_HAB <= y["total"] / y["pop"] <= FAIXA_HAB[1] and not y["estranho"] else [SEM] * 2), rs(y["camara"]) if y["camara"] else SEM] for b, y in sorted(m["anos"].items(), reverse=True)])
            painel = f"/quanto-custa-municipios/?{'' if uf == 'CE' else 'uf=' + u + '&amp;'}ano={a}&amp;ipca=0#municipio/{m['id']}"
            corpo = (cartoes(cs) + "".join(f"<p>{e(q)}</p>" for q in p) + f'<p><a class="fx-botao" href="{painel}">Ver a ficha completa de {e(nome)}</a></p>'
                     + f"<h2>Ano a ano</h2>{t}<p class=\"fx-nota\">Valores empenhados (reservados para pagamento), sem corrigir pela inflação. São os números declarados pela própria prefeitura. Fonte: {fonte}.</p>"
                     + ind + f'<p><a href="/cidades/{u}/">Outras cidades: {e(est)}</a></p>')
            ok = FAIXA_HAB[0] <= hab <= FAIXA_HAB[1]
            cam_txt = f", a câmara {curto(cam)}" if cam else ""
            c = f"cidades/{u}/{s}/"
            mudou += pagina(c, f"{nome} ({uf}): quanto gastam a prefeitura e a câmara", f"{nome} ({uf}) em {a}: prefeitura e câmara gastaram {curto(x['total'])}{cam_txt}. Veja o gasto por habitante, por vereador e ano a ano, com dados oficiais.",
                            f"Quanto gastam a prefeitura e a câmara de {nome} ({uf})?", corpo, [("Cidades", "cidades/"), (est, f"cidades/{u}/")],
                            {"@type": "City", "name": nome, "containedInPlace": {"@type": "State", "name": est}}, ok)
            lista.append((nome, s))
            if ok:
                mapa.append(c)
        mudou += pagina(f"cidades/{u}/", f"Quanto gastam as prefeituras e câmaras: {est}", f"Lista das {len(lista)} cidades do estado ({est}) com o gasto da prefeitura e da câmara municipal, por habitante e ano a ano.",
                        f"Prefeituras e câmaras: {est}", f"<p>São {num(len(lista))} cidades. Escolha uma para ver quanto gastam a prefeitura e a câmara.</p>" + links(lista, f"/cidades/{u}/")
                        + f'<p><a class="fx-botao" href="/quanto-custa-municipios/{"" if uf == "CE" else "?uf=" + u}">Comparar as cidades no painel</a></p>', [("Cidades", "cidades/")])
        mapa.append(f"cidades/{u}/")
    qtd = lambda u: sum(1 for _ in (RAIZ / "cidades" / u.lower()).glob("*/index.html"))
    ufs = [(f"{NOMES[u]} ({num(qtd(u))} cidades)", u.lower()) for u in sorted(NOMES, key=lambda u: slug(NOMES[u])) if (RAIZ / "cidades" / u.lower() / "index.html").exists()]
    faltam = sorted(n for u, n in NOMES.items() if u.lower() not in [x for _, x in ufs])
    mudou += pagina("cidades/", "Quanto gasta a prefeitura da sua cidade? — Quanto Custa", f"Escolha o estado e a cidade para ver quanto gastam a prefeitura e a câmara municipal. Dados oficiais de {len(ufs)} estados.",
                    "Quanto gasta a prefeitura da sua cidade?", f"<p>Aqui você encontra {num(sum(qtd(u) for _, u in ufs))} cidades de {len(ufs)} estados. Para cada uma, mostramos o gasto da prefeitura e da câmara municipal, o valor por habitante e por vereador, e a evolução desde {INICIO}.</p>"
                    + "<h2>Escolha o estado</h2>" + links(ufs, "/cidades/") + '<p class="fx-nota">' + (f'Ainda não publicados: {", ".join(faltam)}. ' if faltam else "") + "O Distrito Federal não tem prefeitura nem câmara municipal.</p>", [])
    return mapa, mudou


def links(l: list[tuple[str, str]], raiz: str) -> str:
    return '<ul class="fx-lista">' + "".join(f'<li><a href="{raiz}{s}/">{e(n)}</a></li>' for n, s in l) + "</ul>"


# ------------------------------------------------------------------ deputados federais e senadores
CADEIRAS = {"deputados": 513, "senadores": 81}
FECHADO: dict[str, tuple[int, float]] = {}      # último ano fechado e gasto total de cada casa


def completo(ano: int, meses: int, falta: list[int], hoje: date) -> bool:
    """O ano já pode ser apresentado como fechado? O que acabou de terminar espera até abril (as notas de dezembro chegam depois)
    e espera também a verba de gabinete: em 01/2027 a Câmara só tinha publicado a de 2026 até julho."""
    return meses >= 12 and (ano < hoje.year - 1 or (hoje.month >= 4 and not falta))


def media(casa: str, total: float) -> tuple[float, float]:
    """Custo médio de uma vaga (por mês, por ano): o total do ano dividido pelas cadeiras."""
    ano = total / CADEIRAS[casa]
    return ano / 12, ano


def mil(v: float) -> str:
    return f"R$ {num(round(v / 1000))} mil"


def inicial(html: str, ano: int, total: float) -> str:
    """Título e descrição da página inicial com o custo do último ano fechado do Congresso."""
    titulo = "Quanto custam os políticos do Brasil por ano? — Quanto Custa"
    desc = (f"Deputados federais e senadores custaram {curto(total)} em {ano}. Veja quanto custa cada político, sua prefeitura "
            "e sua câmara, com dados oficiais.")
    html = re.sub(r"<title>.*?</title>", lambda _: f"<title>{e(titulo)}</title>", html, count=1)
    for chave, valor in (("og:title", titulo), ("twitter:title", titulo), ("og:description", desc), ("twitter:description", desc), ("description", desc)):
        html, n = re.subn(rf'(<meta (?:name|property)="{chave}" content=")[^"]*', lambda m, v=valor: m[1] + e(v), html, count=1)
        if not n:
            raise RuntimeError(f"página inicial sem {chave}")
    return html


def politicos(casa: str, local: Path | None, hoje: date) -> tuple[list[str], int]:
    dep = casa == "deputados"
    f, chave, total = Fonte("quanto-custa-" + casa, local), casa, "custo_mandato" if dep else "custo"
    pasta, grupo = ("deputados-federais", "Deputados federais") if dep else ("senadores", "Senadores")
    pess, meses, falta, soma, fator = {}, {}, {}, {}, {}
    for a in range(2009, hoje.year + 1):
        r = f.get(f"{a}/resumo.json")
        if not r:
            if a < hoje.year:
                raise RuntimeError(f"{casa} {a}: resumo indisponível")
            continue
        meses[a] = r["meses_decorridos"]
        soma[a], fator[a] = sum(x[total] for x in r[chave]), r.get("fator_ipca")
        if dep:      # meses em que a Câmara ainda não tem a verba de gabinete de quase ninguém
            falta[a] = [m + 1 for m in range(meses[a]) if sum(1 for x in r[chave] if x["mensal"]["gabinete"][m]) < 50]
        for x in r[chave]:
            pess.setdefault(x["id"], {})[a] = x
    ult = max(meses)
    fim = {b: completo(b, meses[b], falta.get(b) or [], hoje) for b in meses}
    atuais = {i: A for i, A in pess.items() if max(A) >= ult - 1}
    mapa, mudou, lista, vistos = [f"{pasta}/"], 0, [], set()
    for i, A in sorted(atuais.items(), key=lambda kv: (slug(kv[1][max(kv[1])]["nome"]), kv[0])):
        fechados = [b for b in A if fim[b]]
        a = max(fechados) if fechados and max(fechados) >= hoje.year - 2 else max(A)      # ano completo é comparável; o corrente, não
        x, c = A[a], A[a]["custos"]
        n = A[max(A)]
        nome, sig, s = n["nome"], f"{n['partido']}-{n['uf']}", slug(n["nome"])
        s = s if s not in vistos else f"{s}-{x['uf'].lower()}-{i}"
        vistos.add(s)
        ate = f"em {a}" if fim[a] else f"em {a}, até {MESES[meses[a]]}" if meses[a] < 12 else f"em {a}, com dados ainda incompletos"
        avisos = []
        for b in sorted(A, reverse=True):
            if falta.get(b) and b >= 2013:
                fm = falta[b]
                avisos.append(f"{b} sem {MESES[fm[0]]}" if len(fm) == 1 else f"{b} sem {MESES[fm[0]]} a {MESES[fm[-1]]}")
        aviso = f" Verba de gabinete que ainda falta na nossa coleta: {'; '.join(avisos)}." if avisos else ""
        aviso += " Antes de 2013 não há verba de gabinete na conta." if dep and min(A) < 2013 else ""
        cota = c.get("cota_parlamentar" if dep else "ceaps") or 0
        partes = [("Salário", c.get("salario") or 0), ("Cota parlamentar", cota)]
        if dep:
            partes += [("Verba de gabinete (assessores)", c.get("verba_gabinete") or 0), ("Auxílios", (c.get("auxilio_moradia") or 0) + (c.get("ajuda_de_custo") or 0))]
        cs = [("Custo total " + ate, curto(x[total]), "salário, cota, gabinete e auxílios" if dep else "salário e cota parlamentar"),
              ("Cota parlamentar", curto(cota), "passagens, divulgação, aluguel, combustível")]
        if dep:
            cs.append(("Verba de gabinete", curto(c.get("verba_gabinete") or 0), "salário dos assessores"))
        cargo = {"M": "deputado federal", "F": "deputada federal"}.get(x.get("sexo"), "na Câmara dos Deputados") if dep else "no Senado Federal"
        p = [f"{nome} ({sig}), {cargo}, custou {curto(x[total])} {ate}." + ("" if dep else " A conta soma salário e cota parlamentar; os funcionários do gabinete não entram.")]
        maior = sorted(((v, k) for k, v in (x.get("categorias") or {}).items() if v > 0 and k not in ("Outros", "Sem nota no arquivo aberto")), reverse=True)[:3]
        if maior:
            p.append("Onde a cota foi mais usada: " + "; ".join(f"{k} ({curto(v)})" for v, k in maior) + ".")
        t1 = tabela(["Tipo de gasto", "Valor " + ate], [[k, rs(v)] for k, v in partes])
        t2 = tabela(["Ano", "Custo total", "Cota"], [[str(b) + ("" if fim[b] else f" (até {MESES[meses[b]][:3]}.)" if meses[b] < 12 else " (incompleto)"), rs(y[total]), rs(y["custos"].get("cota_parlamentar" if dep else "ceaps") or 0)] for b, y in sorted(A.items(), reverse=True)])
        painel = f"/quanto-custa-{casa}/?ano={a}&amp;ipca=0#{'dep' if dep else 'sen'}-{i}"
        corpo = (cartoes(cs) + "".join(f"<p>{e(q)}</p>" for q in p) + f'<p><a class="fx-botao" href="{painel}">Ver a ficha completa, com as notas fiscais</a></p>'
                 + f"<h2>De onde vem esse custo</h2>{t1}<h2>Ano a ano</h2>{t2}<p class=\"fx-nota\">Valores sem corrigir pela inflação. O painel completo também mostra os valores corrigidos. O ano pode ter menos de 12 meses de mandato.{aviso} Esses gastos são previstos em regra; aparecer aqui não indica irregularidade. "
                 + f"Fonte: {'Câmara dos Deputados' if dep else 'Senado Federal'}, dados abertos.</p>" + f'<p><a href="/{pasta}/">Todos os nomes: {grupo.lower()}</a></p>')
        cam = f"{pasta}/{s}/"
        mudou += pagina(cam, f"{nome} ({sig}): quanto custa e onde gasta a cota", f"{nome} ({sig}) custou {curto(x[total])} {ate}. Veja salário, cota parlamentar{', gabinete' if dep else ''} e gastos ano a ano, com dados oficiais.",
                        f"Quanto custa {nome} ({sig})?", corpo, [(grupo, f"{pasta}/")],
                        {"@type": "Person", "name": nome, "memberOf": {"@type": "Organization", "name": "Câmara dos Deputados" if dep else "Senado Federal"}})
        lista.append((f"{nome} ({sig})", s))
        mapa.append(cam)
    q = "um deputado federal" if dep else "um senador"
    af = max(b for b in meses if fim[b])      # último ano fechado
    FECHADO[casa] = (af, soma[af])
    mes, ano = media(casa, soma[af])
    um = q.split(" ", 1)[1]
    hoje_txt = f" Em valores de hoje, corrigidos pela inflação, são {mil(mes * fator[af])} por mês e {curto(ano * fator[af])} por ano." if fator[af] else ""
    conta = ("A conta soma salário, cota parlamentar, verba de gabinete e auxílios" if dep else
             "A conta soma só salário e cota parlamentar: os funcionários do gabinete não entram, por isso não compare com o valor dos deputados")
    abre = (f"<p><b>Em {af}, {q} custou em média {mil(mes)} por mês, ou {curto(ano)} no ano.</b>{hoje_txt}</p>"
            f'<p class="fx-nota">{conta}. É o gasto total de {af} dividido pelas {CADEIRAS[casa]} vagas e por 12 meses.</p>')
    mudou += pagina(f"{pasta}/", f"Quanto custa {q} por mês e por ano?", f"Em média, {mil(mes)} por mês e {curto(ano)} por ano em {af}, {'com salário, cota, gabinete e auxílios' if dep else 'só com salário e cota'}. Veja quanto custa cada {um.split()[0]}.",
                    f"Quanto custa {q} por mês e por ano?", abre + f"<h2>Lista de A a Z</h2><p>São {num(len(lista))} nomes que exerceram o mandato em {ult - 1} ou {ult}, com suplentes. Escolha um para ver o custo.</p>" + links(lista, f"/{pasta}/")
                    + f'<p><a class="fx-botao" href="/quanto-custa-{casa}/">Comparar no painel</a></p>', [])
    return mapa, mudou


def ainda_no_ar(raiz: Path) -> list[str]:
    """Endereços do mapa anterior cuja página continua publicada: um estado que não respondeu hoje não some do Google."""
    velho = raiz / "sitemap-fichas.xml"
    urls = re.findall(rf"<loc>{SITE}(.*?)</loc>", velho.read_text("utf-8")) if velho.exists() else []
    return [u for u in urls if (raiz / u / "index.html").exists()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", type=Path)
    a = ap.parse_args(argv)
    hoje, mapa, falhou = date.today(), [], 0
    for nome, f in (("cidades", lambda: cidades(a.local, hoje)), ("deputados", lambda: politicos("deputados", a.local, hoje)),
                             ("senadores", lambda: politicos("senadores", a.local, hoje))):
        try:
            m, n = f()
            print(f"{nome}: {len(m)} endereços no mapa, {n} páginas novas ou atualizadas")
            mapa += m
        except Exception as x:  # noqa: BLE001
            falhou = 1
            print(f"{nome}: falhou ({x!r}); páginas anteriores mantidas")
    if len(FECHADO) == 2 and len({a for a, _ in FECHADO.values()}) == 1:      # as duas casas com o mesmo ano fechado
        arq = RAIZ / "index.html"
        velho = arq.read_text("utf-8")
        novo = inicial(velho, FECHADO["deputados"][0], sum(v for _, v in FECHADO.values()))
        if novo != velho:
            arq.write_text(novo, "utf-8")
            print("página inicial: título e descrição atualizados")
    mapa += ainda_no_ar(RAIZ)
    (RAIZ / "sitemap-fichas.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                            + "".join(f"<url><loc>{SITE}{u}</loc></url>\n" for u in sorted(set(mapa))) + "</urlset>\n", "utf-8")
    return falhou


if __name__ == "__main__":
    sys.exit(main())
