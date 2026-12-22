"""Baixa as verificações do Ranking do Siconfi (Tesouro Nacional) usadas no Índice das cidades.

Fonte: https://ranking-municipios.tesouro.gov.br (edição anual). Guarda em dados/ranking_siconfi.json só as
verificações que o índice usa. Se algo falhar ou o formato mudar, o arquivo anterior fica como está.

Uso: python robo/ranking_siconfi.py [--forcar]     (sem --forcar, só baixa se o arquivo tiver mais de 7 dias)
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

SITE = "https://ranking-municipios.tesouro.gov.br"
SAIDA = Path(__file__).resolve().parents[1] / "dados" / "ranking_siconfi.json"
VERIFICACOES = {
    "rreo": "D1_00001", "rreo_prazo": "D1_00006", "dca": "D1_00002", "dca_prazo": "D1_00007", "msc": "D1_00016",
    "despesa": "D4_00002", "receita": "D4_00001", "anexos": "D3_00002", "fpm": "D2_00105",
    "funcao": "D2_00008", "negativos": "D3_00012", "msc_unicas": "D1_00023", "retificacoes": "D1_00011",
}
MINIMO = 5500  # o Ranking cobre 5.568 municípios; menos que isso é arquivo incompleto


def baixar(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (robo de dados publicos)"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def numero(x: str) -> float | None:
    x = (x or "").strip().replace(",", ".")
    return round(float(x), 4) if x else None


def ler(zip_: bytes, metodologia: str) -> dict:
    z = zipfile.ZipFile(io.BytesIO(zip_))
    nome = next(n for n in z.namelist() if n.endswith(".csv"))
    linhas = csv.DictReader(io.TextIOWrapper(z.open(nome), "utf-8-sig", newline=""), delimiter=";")
    faltam = [c for c in ("exercicio", "Ente", *VERIFICACOES.values()) if c not in (linhas.fieldnames or [])]
    if faltam:
        raise ValueError(f"colunas ausentes no arquivo do Tesouro: {faltam}")
    ex, mun = 0, {}
    for l in linhas:
        a = int(l["exercicio"])
        if a > ex:
            ex, mun = a, {}
        if a == ex:
            mun[l["Ente"].strip()] = [numero(l[c]) for c in VERIFICACOES.values()]
    ruins = [k for k, v in mun.items() if any(x is not None and not 0 <= x <= 1 for x in v)]
    vazias = [k for i, k in enumerate(VERIFICACOES) if sum(v[i] is None for v in mun.values()) > 0.02 * len(mun)]
    if len(mun) < MINIMO or ruins or vazias:
        raise ValueError(f"arquivo do Tesouro fora do esperado: {len(mun)} cidades, {len(ruins)} valores ruins, vazias {vazias}")
    m = re.search(rf"dados de {ex}:\s*(\d\d/\d\d/\d{{4}})", re.sub(r"<[^>]*>", " ", metodologia))
    if not m:
        raise ValueError(f"data de corte de {ex} não encontrada")
    return {"exercicio": ex, "corte": m[1], "campos": list(VERIFICACOES), "codigos": VERIFICACOES,
            "fonte": SITE + "/metodologia", "municipios": dict(sorted(mun.items()))}


def main() -> int:
    velho = json.loads(SAIDA.read_text("utf-8")) if SAIDA.exists() else {}
    if "--forcar" not in sys.argv and velho and (date.today() - date.fromisoformat(velho["baixado_em"])).days < 7:
        print("ranking: arquivo recente, nada a fazer")
        return 0
    novo = ler(baixar(SITE + "/static/data/down_loads/municipios_bspn.zip"), baixar(SITE + "/metodologia").decode("utf-8"))
    novo["baixado_em"] = date.today().isoformat()
    SAIDA.write_text(json.dumps(novo, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"ranking: exercício {novo['exercicio']}, corte {novo['corte']}, {len(novo['municipios'])} cidades")
    return 0


if __name__ == "__main__":
    sys.exit(main())
