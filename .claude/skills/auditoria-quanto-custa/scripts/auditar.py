"""Auditoria completa do Quanto Custa. Só lê: não altera site nem dados.

    python3 auditar.py --raiz /home/user --atualizar [--amostra 12] [--semente N] [--so contas,privacidade]
"""
import argparse
import json
import random
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import acusacoes, codigo, contas, fonte, inventario, noar, privacidade, robos  # noqa: E402,E401
from base import NIVEIS, REPOS, SO_DADOS, pasta  # noqa: E402

ORG = "https://github.com/projetoquantocusta1-alt/"
PASSOS = [("fonte", fonte.prefeituras), ("privacidade", privacidade.rodar), ("telas", noar.telas), ("inventario", inventario.rodar),
          ("fonte", fonte.camara), ("fonte", fonte.camara_paginas), ("fonte", fonte.senado), ("fonte", fonte.banco_central), ("fonte", fonte.ranking_siconfi), ("fonte", fonte.nao_cobertas),
          ("contas", contas.do_site("quanto-custa-deputados")), ("contas", contas.do_site("quanto-custa-senadores")),
          ("contas", contas.do_site("quanto-custa-deputados-estaduais")), ("contas", contas.do_site("quanto-custa-municipios")),
          ("contas", contas.portal), ("contas", contas.dava), ("contas", contas.ano_incompleto), ("contas", contas.cidades_brasil), ("contas", contas.emendas), ("contas", contas.prefeituras), ("contas", contas.divida_lida), ("contas", contas.so_prefeitura), ("contas", contas.ceara), ("contas", contas.ceara_notas), ("contas", contas.demais), ("contas", contas.paginas),
          ("acusacoes", acusacoes.prefeituras), ("acusacoes", acusacoes.politicos), ("acusacoes", acusacoes.mudou_sozinho),
          ("robos", robos.rodar), ("codigo", codigo.rodar), ("site", noar.publicado)]


def _passo(i, raiz, cfg):
    t = time.time()
    try:
        return PASSOS[i][1](raiz, cfg), time.time() - t
    except Exception as e:  # noqa: BLE001  — um módulo que quebra é "não verificado", nunca silêncio
        return [{"nivel": "NAO_VERIFICADO", "area": PASSOS[i][0], "nome": f"checagem {i} quebrou", "detalhe": repr(e)[:600], "lista": []}], time.time() - t


def atualizar(raiz):
    """Clona o que falta e avança o que está atrasado. Só fast-forward: nunca descarta mudança local."""
    def um(x):
        p = pasta(raiz, x)
        if p is None:
            d = raiz / x
            for prof in (["--shallow-since=15 days ago"], ["--depth", "5"]):
                if subprocess.run(["git", "clone", "-q", *prof, *(["-b", "main"] if x != "quanto-custa-obras" else []), ORG + x, str(d)], capture_output=True).returncode == 0:
                    return None
            return f"{x}: não consegui clonar"
        g = lambda *a: subprocess.run(["git", "-C", str(p), *a], capture_output=True, text=True)
        if x == "quanto-custa-obras":            # projeto parado, num ramo próprio
            return None
        f = g("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main")
        if f.returncode:
            return f"{x}: {f.stderr.strip()[:120]}"
        if g("branch", "--show-current").stdout.strip() == "main":
            m = g("merge", "-q", "--ff-only", "origin/main")
            if m.returncode:
                return f"{x}: há mudança local, não avancei"
        return None
    with ThreadPoolExecutor(6) as ex:
        return [m for m in ex.map(um, [*REPOS, *SO_DADOS, 'quanto-custa-nucleo']) if m]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--raiz", type=Path, default=Path("/home/user"))
    a.add_argument("--atualizar", action="store_true")
    a.add_argument("--amostra", type=int, default=12, help="cidades sorteadas para comparar com o Tesouro (1 consulta por segundo)")
    a.add_argument("--semente", type=int, default=None, help="repete exatamente o mesmo sorteio")
    a.add_argument("--dias", type=int, default=7)
    a.add_argument("--so", default="", help="áreas: " + ", ".join(dict.fromkeys(n for n, _ in PASSOS)))
    a.add_argument("--saida", type=Path, default=Path("auditoria-saida"))
    o = a.parse_args()
    raiz = o.raiz.resolve()
    o.saida.mkdir(parents=True, exist_ok=True)
    cfg = {"amostra": o.amostra, "semente": o.semente if o.semente is not None else random.randrange(10**6), "dias": o.dias, "saida": str(o.saida.resolve())}
    itens = []
    if o.atualizar:
        itens += [{"nivel": "AVISO", "area": "inventário", "nome": "Repositório não atualizado", "detalhe": m, "lista": []} for m in atualizar(raiz)]
    so = {x for x in o.so.split(",") if x}
    if so - {n for n, _ in PASSOS}:
        a.error(f"área desconhecida: {so}")
    t0 = time.time()
    with ProcessPoolExecutor(5) as ex:
        fs = {ex.submit(_passo, i, raiz, cfg): i for i, (n, _) in enumerate(PASSOS) if not so or n in so}
        for f in as_completed(fs):
            its, dt = f.result()
            itens += its
            print(f"  {time.time() - t0:5.0f}s  {PASSOS[fs[f]][0]} ({dt:.0f}s)", file=sys.stderr, flush=True)
    itens.sort(key=lambda i: (NIVEIS.index(i["nivel"]), i["area"]))
    n = {k: sum(i["nivel"] == k for i in itens) for k in NIVEIS}
    L = [f"# Auditoria Quanto Custa — {time.strftime('%d/%m/%Y %H:%M')} UTC", "",
         f"**{n['ERRO']} erros · {n['AVISO']} avisos · {n['NAO_VERIFICADO']} não verificados · {n['OK']} ok** · sorteio {cfg['semente']}" + (f" · SÓ: {o.so}" if so else ""), ""]
    for k, tit in zip(NIVEIS, ("Erros", "Avisos (olhar um por um)", "Não verificado (não dizer que está certo)", "Informativo", "Conferido e certo")):
        if n[k]:
            L += [f"## {tit}", ""] + [f"- **[{i['area']}] {i['nome']}**" + (f" — {i['detalhe']}" if i["detalhe"] else "") for i in itens if i["nivel"] == k] + [""]
    (o.saida / "relatorio.md").write_text("\n".join(L), "utf-8")
    (o.saida / "relatorio.json").write_text(json.dumps({"config": cfg, "contagem": n, "itens": itens}, ensure_ascii=False, indent=1), "utf-8")
    print("\n".join(L[:L.index("## Conferido e certo")] if "## Conferido e certo" in L else L))
    print(f"Completo: {o.saida / 'relatorio.md'} (listas inteiras em relatorio.json)")
    sys.exit(1 if n["ERRO"] else 0)


if __name__ == "__main__":
    main()
