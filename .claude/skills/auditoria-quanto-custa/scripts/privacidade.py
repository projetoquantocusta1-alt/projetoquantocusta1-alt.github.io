"""4. PRIVACIDADE E SEGREDOS: CPF inteiro (inclusive colado em nome de MEI), telefone/e-mail de pessoa e chaves."""
import os
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from base import AUXILIARES, REPOS, SO_DADOS, Registro, cpf_valido, pasta

PONTUADO = re.compile(r"(?<!\d)(?<!\d[./-])\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)")
ROTULADO = re.compile(r"CPF\W{0,4}(\d{3}\.?\d{3}\.?\d{3}-?\d{2})(?!\d)", re.I)
# 11 dígitos no fim de um nome: "FULANO DE TAL 12345678901"
NO_NOME = re.compile(r"(?<=[A-Za-zÀ-ÿ.])[ -]+(\d{11})(?=[\s\"',<]|$)")
SEGREDOS = {
    "chave privada": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "token do GitHub": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})"),
    "chave da AWS/Google": re.compile(r"\b(?:AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35})\b"),
    "token JWT (ex.: dados.gov.br)": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
}
GATILHO = dict(zip(SEGREDOS, (("PRIVATE KEY",), ("gh", ), ("AKIA", "AIza"), ("eyJ",))))      # busca simples antes da pesada
EXT = {".json", ".js", ".html", ".csv", ".txt", ".md", ".py", ".yml", ".yaml", ".xml", ".cff"}


def _um(p):
    """Só devolve contagens e o nome do arquivo: o relatório não pode repetir o CPF nem a chave."""
    try:
        t = open(p, encoding="utf-8", errors="ignore").read()
    except OSError:
        return p, 0, []
    n = 0
    if re.search(r"\d{11}|\d{3}\.\d{3}\.\d{3}-?\d{2}|\d{9}-\d{2}", t):
        teste = "/tests/" in p or "test_" in p.rsplit("/", 1)[-1]      # CPF fictício dos testes
        if not teste:
            n = sum(cpf_valido(m.group()) for m in PONTUADO.finditer(t)) + sum(cpf_valido(m[1]) for m in ROTULADO.finditer(t) if not PONTUADO.search(m[1])) \
                + sum(cpf_valido(m[1]) for m in NO_NOME.finditer(t))
    return p, n, [k for k, rx in SEGREDOS.items() if any(g in t for g in GATILHO[k]) and rx.search(t)]


# São ~4 GB de texto: o grep acha rápido os arquivos com cara de CPF ou chave, e só esses passam pela conferência fina.
SUSPEITO = r"(^|[^0-9])([0-9]{11}|[0-9]{9}-[0-9]{2}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-?[0-9]{2})([^0-9]|$)|PRIVATE KEY|gh[pousr]_|github_pat_|AKIA|AIza|eyJ"


def _grep(p):
    base = ["grep", "-r", "-E", *[f"--include=*{e}" for e in EXT], "--exclude-dir=.git"]
    amb = {**os.environ, "LC_ALL": "C"}
    s = subprocess.run([*base, "-l", SUSPEITO, str(p)], capture_output=True, text=True, env=amb)
    if s.returncode > 1:
        raise RuntimeError(s.stderr[:300])
    n = sum(1 for d, ds, fs in os.walk(p) if ".git" not in d.split(os.sep) for f in fs if os.path.splitext(f)[1] in EXT)
    return s.stdout.splitlines(), n


def rodar(raiz, cfg):
    r = Registro("privacidade")
    ps = [p for x in [*REPOS, *SO_DADOS, *AUXILIARES] if (p := pasta(raiz, x))]
    alvos = [str(p) + "/" for p in ps]
    with ThreadPoolExecutor(cfg.get("processos", 4)) as ex:
        res = list(ex.map(_grep, alvos))
    fs, total = [f for l, _ in res for f in l], sum(n for _, n in res)
    cpfs, seg = [], []
    with ProcessPoolExecutor(cfg.get("processos", 4)) as ex:
        for p, n, s in ex.map(_um, fs, chunksize=100):
            rel = os.path.normpath(p).replace(str(raiz) + "/", "")
            if n:
                cpfs.append((n, rel))
            if s:
                seg.append(f"{rel}: {', '.join(s)}")
    cpfs.sort(reverse=True)
    r.checar("Nenhum CPF inteiro em site, dados brutos, robôs e textos", [f"{rel}: {n}" for n, rel in cpfs], total)
    r.checar("Nenhuma chave ou senha nos repositórios", seg, total)
    return r.itens
