"""Todas as cidades do Brasil numa lista só, para a página inicial dos municípios.

Grava dados/municipios.json (resumo do país e dos estados) e dados/cidades.json (uma linha por cidade, para a busca
e as listas). Usa o último ano em que quase todas as prefeituras já entregaram o ano inteiro, em valores de hoje.
Valor que parece erro de preenchimento fica de fora das somas e das listas, e a cidade aparece "sem valor confiável".

  python robo/cidades.py                       # lê dos repositórios publicados
  python robo/cidades.py --local /home/user    # lê das pastas locais
"""
from __future__ import annotations

import argparse
import json
import statistics
from datetime import date
from pathlib import Path

from mensageiro import Fonte
from paginas import FAIXA_HAB, INICIO, NOMES, RAIZ, ler_cidades, slug

CAPITAIS = {"AC": "Rio Branco", "AL": "Maceió", "AM": "Manaus", "AP": "Macapá", "BA": "Salvador", "CE": "Fortaleza", "ES": "Vitória", "GO": "Goiânia",
            "MA": "São Luís", "MG": "Belo Horizonte", "MS": "Campo Grande", "MT": "Cuiabá", "PA": "Belém", "PB": "João Pessoa", "PE": "Recife", "PI": "Teresina",
            "PR": "Curitiba", "RJ": "Rio de Janeiro", "RN": "Natal", "RO": "Porto Velho", "RR": "Boa Vista", "RS": "Porto Alegre", "SC": "Florianópolis",
            "SE": "Aracaju", "SP": "São Paulo", "TO": "Palmas"}
COLUNAS = ["uf", "id", "nome", "pop", "total", "camara", "vereadores", "nota", "divida_pct", "divida", "divida_ano", "capital"]
MAX_CAMARA = 0.10      # câmara acima de 10% de tudo o que a cidade gasta: erro de preenchimento


def confiavel(x: dict) -> tuple[bool, bool]:
    """(o gasto total é confiável?, o da câmara é?)"""
    tot = not x["estranho"] and FAIXA_HAB[0] / 2 <= x["total"] / x["pop"] <= FAIXA_HAB[1] * 2
    return tot, bool(x["camara"]) and tot and x["camara"] <= MAX_CAMARA * x["total"]


def ano_base(D: dict[str, list[dict]], hoje: date) -> int:
    """Último ano fechado que pelo menos 90% das cidades entregaram."""
    n = sum(map(len, D.values()))
    for a in range(hoje.year, INICIO, -1):
        if sum(1 for l in D.values() for m in l if a in m["anos"]) >= 0.9 * n:
            return a
    raise SystemExit("nenhum ano com 90% das cidades")


def med(v: list[float]) -> float | None:
    return round(statistics.median(v), 2) if v else None


def montar(D: dict[str, list[dict]], dividas: dict[tuple, dict], notas: dict[tuple, int], fatores: dict[int, float], hoje: date) -> tuple[dict, dict]:
    ano = ano_base(D, hoje)
    f, linhas, estados = fatores.get(ano, 1.0), [], {}
    for uf, L in D.items():
        bons, cams, pop, ver = [], [], 0, 0
        for m in L:
            x, k = m["anos"].get(ano), (uf, str(m["id"]))
            t, c = confiavel(x) if x else (False, False)
            if t:
                bons.append((x["total"] * f, x["pop"]))
            if c:
                cams.append((x["camara"] * f, x["pop"], x["ver"]))
            ult = x or (m["anos"][max(m["anos"])] if m["anos"] else None)
            pop += ult["pop"] if ult else 0
            ver += (ult["ver"] or 0) if ult else 0
            d = dividas.get(k) or {}
            linhas.append([uf, str(m["id"]), m["nome"], ult["pop"] if ult else None, round(x["total"] * f) if t else None, round(x["camara"] * f) if c else None,
                           ult["ver"] if ult else None, notas.get(k), d.get("pct_dcl"), round(d["dcl"]) if d.get("dcl") is not None else None,
                           int(d["ano"]) if d.get("ano") else None, int(slug(m["nome"]) == slug(CAPITAIS[uf]))])
        estados[uf] = {"nome": NOMES[uf], "cidades": len(L), "pop": pop, "vereadores": ver, "com_total": len(bons), "com_camara": len(cams),
                       "total": round(sum(b[0] for b in bons)), "camaras": round(sum(c[0] for c in cams)),
                       "total_hab": med([a / b for a, b in bons]), "camara_hab": med([a / b for a, b, _ in cams]),
                       "camara_ver": med([a / v for a, _, v in cams if v]), "nota": med([n for (u, _), n in notas.items() if u == uf])}
    # evolução: só as cidades com valor confiável em todos os anos, para comparar sempre o mesmo grupo
    anos = [a for a in range(INICIO, ano + 1)]
    fixas = [m for L in D.values() for m in L if all(a in m["anos"] and all(confiavel(m["anos"][a])) for a in anos)]
    serie = [[a, med([m["anos"][a]["camara"] * fatores.get(a, 1) / m["anos"][a]["pop"] for m in fixas]),
              med([m["anos"][a]["total"] * fatores.get(a, 1) / m["anos"][a]["pop"] for m in fixas])] for a in anos]
    S = estados.values()
    soma = {k: sum(e[k] for e in S) for k in ("cidades", "pop", "vereadores", "com_total", "com_camara", "total", "camaras")}
    base = [l for l in linhas if l[5] and l[3]]
    soma |= {"total_hab": med([l[4] / l[3] for l in linhas if l[4] and l[3]]), "camara_hab": med([l[5] / l[3] for l in base]),
             "camara_ver": med([l[5] / l[6] for l in base if l[6]])}
    return ({"gerado_em": hoje.isoformat(), "ano": ano, "desde": INICIO, "brasil": soma, "estados": estados, "serie": serie, "serie_cidades": len(fixas)},
            {"ano": ano, "colunas": COLUNAS, "cidades": sorted(linhas, key=lambda l: (slug(l[2]), l[0]))})


def principal(local: Path | None, hoje: date) -> None:
    D = ler_cidades(local)
    if len(D) < len(NOMES):      # estado que não respondeu não pode sumir do país: fica o arquivo anterior
        raise SystemExit(f"só {len(D)} de {len(NOMES)} estados responderam; arquivos anteriores mantidos")
    dividas, fatores = {}, {}
    for uf in NOMES:
        F = Fonte("quanto-custa-municipios" + ("" if uf == "CE" else f"-{uf.lower()}"), local)
        for m in (F.get("divida.json") or {}).get("municipios") or []:
            dividas[uf, str(m.get("sim") or m["ibge"])] = m
        if uf == "CE":
            fatores = {int(a): v for a, v in (((F.get("meta.json") or {}).get("ipca") or {}).get("fatores") or {}).items()}
    if not fatores:
        raise SystemExit("sem a inflação; arquivos anteriores mantidos")
    I = json.loads((RAIZ / "dados" / "indice.json").read_text("utf-8"))
    brasil, cidades = montar(D, dividas, {(m["uf"], str(m["id"])): m["nota"] for m in I["municipios"]}, fatores, hoje)
    for nome, x in (("municipios", brasil), ("cidades", cidades)):
        (RAIZ / "dados" / f"{nome}.json").write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")), "utf-8")
    b = brasil["brasil"]
    print(f"{brasil['ano']}: {b['cidades']} cidades, {b['com_total']} com gasto, {b['com_camara']} com câmara, {brasil['serie_cidades']} em todos os anos")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", type=Path)
    principal(ap.parse_args().local, date.today())
