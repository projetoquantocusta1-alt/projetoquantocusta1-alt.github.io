"""1. INVENTÁRIO: a auditoria está olhando tudo? Um site esquecido parece "sem erros"."""
import re
import subprocess

from base import AUXILIARES, HUB, REPOS, SO_DADOS, UFS, Registro, dados, ler, pasta


def rodar(raiz, _cfg):
    r = Registro("inventário")
    r.checar("Todos os repositórios estão na pasta", [x for x in [*REPOS, *SO_DADOS] if pasta(raiz, x) is None], len(REPOS) + len(SO_DADOS))
    achados = {p.name for base in (raiz, raiz / "projetoquantocusta1-alt") if base.exists() for p in base.iterdir()
               if p.is_dir() and (p.name.startswith("quanto-custa") or p.name == "isencao-fiscal")}
    r.checar("Nenhum repositório fora da lista da auditoria (senão ele nunca é conferido)", sorted(achados - set(REPOS) - set(SO_DADOS) - AUXILIARES), len(achados))
    hub = pasta(raiz, HUB)
    citados = set()
    for f in [*hub.glob("*.html"), *hub.glob("*.js"), *hub.glob("*/*.html"), hub / "sitemap.xml"]:
        citados |= set(re.findall(r"quantocustaum\.com/((?:quanto-custa|isencao)[a-z-]*)", f.read_text("utf-8", "ignore")))
    citados = {c.rstrip("-") for c in citados} - {"quanto-custa", "quanto-custa-municipios-"}
    r.checar("Todo site citado no portal é auditado", sorted(c for c in citados if c not in REPOS), len(citados))
    muda = pasta(raiz, "quanto-custa-municipios") / "docs/index.html"
    ufs = {u.upper() for u in re.findall(r"quanto-custa-municipios-([a-z]{2})/uf\.js", muda.read_text("utf-8"))}
    hub_ufs = {k[-2:].upper() for k in ler(dados(raiz, HUB) / "totais_hub.json")["esferas"] if k.startswith("municipios_")}
    r.checar("Estados do seletor = estados do painel principal", sorted(ufs ^ hub_ufs), len(ufs | hub_ufs))
    fora = sorted(set(UFS) - ufs)
    if fora:
        r.add("INFO", "Estados com robô, mas ainda não publicados", fora)

    atras, sujos, sem = [], [], []
    for x in REPOS:
        p = pasta(raiz, x)
        if p is None or not (p / ".git").exists():
            continue
        g = lambda *a: subprocess.run(["git", "-C", str(p), *a], capture_output=True, text=True).stdout.strip()
        n = g("rev-list", "--count", "main..origin/main")
        if n == "":
            sem.append(x)
        elif n != "0":
            atras.append(f"{x} ({n})")
        if g("status", "--porcelain", "--untracked-files=no"):
            sujos.append(x)
    r.checar("Cópias locais em dia com o GitHub (rode com --atualizar)", atras + sem, len(REPOS), "AVISO")
    if sujos:
        r.add("AVISO", "Há mudança local não publicada (a auditoria leu a versão local)", sujos)

    ruins = []
    n = 0
    import json
    def nao(x):
        raise ValueError(f"valor {x}")
    for x in REPOS:
        p = pasta(raiz, x)
        if p is None:
            continue
        for f in dados(raiz, x).rglob("*.json"):
            n += 1
            try:
                json.loads(f.read_bytes(), parse_constant=nao)
            except Exception as e:  # noqa: BLE001
                ruins.append(f"{f.relative_to(raiz)}: {e}")
    r.checar("Todo arquivo de dados abre e não tem NaN/Infinito", ruins, n)
    return r.itens
