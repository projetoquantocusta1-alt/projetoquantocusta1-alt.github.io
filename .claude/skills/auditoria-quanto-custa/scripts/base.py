"""Peças comuns da auditoria: onde ficam os repositórios e como cada checagem registra o que viu."""
import json
import re
from pathlib import Path

NIVEIS = ("ERRO", "AVISO", "NAO_VERIFICADO", "INFO", "OK")
HUB = "projetoquantocusta1-alt.github.io"
UFS = {"AC": 22, "AL": 102, "AM": 62, "AP": 16, "BA": 417, "ES": 78, "GO": 246, "MA": 217, "MG": 853, "MS": 79, "MT": 142,
       "PA": 144, "PB": 223, "PE": 184, "PI": 224, "PR": 399, "RJ": 92, "RN": 167, "RO": 52, "RR": 15, "RS": 497, "SC": 295,
       "SE": 75, "SP": 645, "TO": 139}          # sem CE (outra fonte) e DF; PE sem Fernando de Noronha
# TODO repositório de dados do projeto tem de estar aqui. O inventário acusa os que existem na pasta e não estão.
REPOS = [HUB, "quanto-custa-deputados", "quanto-custa-senadores", "quanto-custa-deputados-estaduais",
         "quanto-custa-municipios", "quanto-custa-devedores", "quanto-custa-divida", "isencao-fiscal", "quanto-custa-emendas",
         *[f"quanto-custa-municipios-{u.lower()}" for u in UFS]]
AUXILIARES = {"quanto-custa-nucleo", "quanto-custa-sp", "quanto-custa-investigativo"}     # sem site próprio (núcleo comum; repositório vazio; privado)
# sem robô próprio, mas públicos: o detalhe nota a nota do Ceará (no ar) e o projeto de obras
SO_DADOS = ["quanto-custa-municipios-ce-detalhe", "quanto-custa-municipios-ce-detalhe-historico", "quanto-custa-obras"]
_cache_pastas: dict = {}


class Registro:
    def __init__(self, area):
        self.area, self.itens = area, []

    def add(self, nivel, nome, detalhe="", lista=()):
        assert nivel in NIVEIS
        self.itens.append({"nivel": nivel, "area": self.area, "nome": nome, "detalhe": str(detalhe)[:900], "lista": [str(x) for x in lista][:500]})

    def checar(self, nome, problemas, total=None, nivel="ERRO"):
        """problemas = lista do que está errado. 'total' = quantos itens foram olhados: zero nunca vira OK."""
        problemas = list(problemas)
        if problemas:
            self.add(nivel, nome, f"{len(problemas)}{f' de {total}' if total else ''}: {problemas[:5]}", problemas)
        elif total == 0:
            self.add("NAO_VERIFICADO", nome, "nenhum item para conferir (arquivo vazio ou formato mudou?)")
        else:
            self.add("OK", nome, f"{total} conferidos" if total else "")


def pasta(raiz: Path, repo: str) -> Path | None:
    """O repositório pode estar solto na raiz ou dentro da pasta da organização."""
    k = (raiz, repo)
    if k not in _cache_pastas:
        _cache_pastas[k] = next((p for p in (raiz / repo, raiz / "projetoquantocusta1-alt" / repo) if (p / ".git").exists() or (p / "docs").exists() or (p / "dados").exists()), None)
    return _cache_pastas[k]


def dados(raiz, repo) -> Path:
    p = pasta(raiz, repo)
    if p is None:
        raise FileNotFoundError(f"repositório {repo} não está em {raiz}")
    return p / "dados" if repo == HUB else p / "docs" / "dados"


def ler(p):
    return json.loads(Path(p).read_text("utf-8"))


def perto(a, b, tol=1.0):
    return abs((a or 0) - (b or 0)) <= tol


def cpf_valido(txt: str) -> bool:
    d = re.sub(r"\D", "", txt)
    if len(d) != 11 or len(set(d)) == 1:
        return False
    return all((sum(int(d[i]) * (n + 1 - i) for i in range(n)) * 10 % 11) % 10 == int(d[n]) for n in (9, 10))
