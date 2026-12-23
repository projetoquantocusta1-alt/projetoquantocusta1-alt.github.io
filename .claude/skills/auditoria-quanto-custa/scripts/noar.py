"""8. SITE NO AR: o que o visitante vê é o que está nos dados? Páginas, links, telas de computador e celular."""
import hashlib
import json
import random
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

from base import HUB, REPOS, UFS, Registro, dados, pasta

SITE = "https://quantocustaum.com/"


def _baixa(u):
    p = subprocess.run(["curl", "-sSL", "--retry", "3", "--retry-delay", "3", "-m", "60", "-w", "\n%{http_code}", u], capture_output=True)
    corpo, _, cod = p.stdout.rpartition(b"\n")
    return cod.decode() or "000", corpo


def _publicados(raiz):
    H = json.loads((dados(raiz, HUB) / "totais_hub.json").read_text("utf-8"))["esferas"]
    ufs = {k[-2:].upper() for k in H if k.startswith("municipios_")}
    return [x for x in REPOS if not (x.startswith("quanto-custa-municipios-") and x[-2:].upper() not in ufs)], sorted(ufs)


def publicado(raiz, _cfg):
    r = Registro("site no ar")
    pub, _ = _publicados(raiz)
    pares = []
    for x in pub:
        base = SITE if x == HUB else SITE + x + "/"
        d = dados(raiz, x)
        for f in d.glob("*.json"):
            if f.stat().st_size < 12_000_000:
                pares.append((x, f, f"{base}dados/{f.name}"))
        w = pasta(raiz, x) if x == HUB else pasta(raiz, x) / "docs"
        pares += [(x, f, base + f.name) for f in w.glob("*.js")]
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda t: _baixa(t[2]), pares))
    fora = [f"{u}: {c}" for (_, _, u), (c, _) in zip(pares, res) if c != "200"]
    dif = [f"{x}/{f.name}" for (x, f, _), (c, b) in zip(pares, res) if c == "200" and hashlib.md5(b).digest() != hashlib.md5(f.read_bytes()).digest()]
    if fora and all(u.endswith("000") for u in fora):
        r.add("NAO_VERIFICADO", "Site inacessível daqui", fora[:3])
        return r.itens
    r.checar("Arquivos publicados respondem", fora, len(pares))
    r.checar("O que está no ar é igual ao GitHub (até ~10 min de atraso é normal depois de um robô salvar)", dif, len(pares), "AVISO")

    links, vistos = set(), {}
    for x in pub:
        w = pasta(raiz, x) if x == HUB else pasta(raiz, x) / "docs"
        base = SITE if x == HUB else SITE + x + "/"
        for f in [*w.glob("*.html"), *w.glob("*/*.html")]:
            if {"dados", "node_modules", "vendor"} & set(f.relative_to(w).parts):
                continue
            pg = base + str(f.relative_to(w)).replace("index.html", "")
            for l in re.findall(r"""(?:href|src)=["']([^"'#$ {]+)""", re.sub(r"<script\b(?![^>]*\bsrc=).*?</script>", "", f.read_text("utf-8", "ignore"), flags=re.S)):
                if l.startswith(("mailto:", "data:", "javascript:", "tel:")):
                    continue
                u = urljoin(pg, l).split("#")[0]
                if u.startswith(SITE):
                    links.add(u)
                    vistos.setdefault(u, pg)
    links |= {l for l in re.findall(r"<loc>(.*?)</loc>", (pasta(raiz, HUB) / "sitemap-principal.xml").read_text("utf-8"))}
    links |= set(re.findall(r"<loc>(.*?)</loc>", (pasta(raiz, HUB) / "sitemap.xml").read_text("utf-8")))
    # são milhares de páginas de cidades e políticos: no ar, confere uma amostra (os números de todas: contas.paginas)
    links |= set(random.sample(re.findall(r"<loc>(.*?)</loc>", (pasta(raiz, HUB) / "sitemap-fichas.xml").read_text("utf-8")), 40))
    links = sorted(links)
    with ThreadPoolExecutor(8) as ex:
        cod = list(ex.map(lambda u: _baixa(u)[0], links))
    r.checar("Links internos, imagens e mapa do site funcionam", [f"{u} ({c}), em {vistos.get(u, 'sitemap')}" for u, c in zip(links, cod) if c != "200"], len(links))
    return r.itens


def telas(raiz, cfg):
    """Abre as páginas LOCAIS (mesmos arquivos) no navegador: erro de JavaScript, texto quebrado, rolagem lateral."""
    r = Registro("telas")
    _, ufs = _publicados(raiz)
    saida = Path(cfg["saida"]) / "telas"
    saida.mkdir(parents=True, exist_ok=True)
    p = subprocess.run(["node", str(Path(__file__).with_name("telas.js")), str(raiz), str(saida), ",".join(ufs).lower(), cfg.get("paginas", "")], capture_output=True, text=True, timeout=400)
    try:
        L = json.loads(p.stdout)
    except ValueError:
        r.add("NAO_VERIFICADO", "Páginas no navegador", (p.stderr or p.stdout)[-500:])
        return r.itens
    n = len(L)
    r.checar("Página abre sem erro de JavaScript", [f"{x['url']} [{x['tela']}]: {x['erros'][:2]}" for x in L if x["erros"]], n)
    r.checar("Nenhum texto quebrado (NaN, undefined, null, [object Object])", [f"{x['url']} [{x['tela']}]: {x['quebrado'][:3]}" for x in L if x["quebrado"]], n)
    r.checar("Nenhuma página vazia", [f"{x['url']} [{x['tela']}]" for x in L if x["tamanho"] < 400], n)
    r.checar("Sem rolagem para o lado", [f"{x['url']} [{x['tela']}]: {x['sobra']}px" for x in L if x["sobra"] > 2], n, "AVISO")
    r.checar("Arquivos que a página pede existem", [f"{x['url']}: {x['faltando'][:3]}" for x in L if x["faltando"]], n)
    r.checar("Valor da tela = valor do arquivo de dados", [f"{x['url']} [{x['tela']}]: {x['valor']}" for x in L if x["valor"]], sum(x["conferiu"] for x in L))
    r.add("INFO", "Imagens das telas (olhe algumas: a máquina não vê texto cortado nem gráfico feio)", saida)
    return r.itens
