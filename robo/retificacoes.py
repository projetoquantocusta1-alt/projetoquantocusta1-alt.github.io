"""Vigia das retificações: quanto muda o gasto do ano quando a prefeitura refaz o relatório do 6º bimestre.

O Tesouro só mostra a versão atual de cada relatório. Este robô guarda, para cada cidade, a data da entrega e o total
empenhado (RREO, Anexo 02, sem a parte intraorçamentária). Quando a data muda, lê o valor de novo e anota antes e depois.
O ponto de partida é o valor que os robôs dos estados já tinham coletado; no Ceará (que usa o TCE-CE), é a 1ª leitura.

Lê as cidades há mais tempo sem conferência primeiro, uma consulta por segundo, até acabar o tempo.
Grava dados/retificacoes.json. Uso: python robo/retificacoes.py [--minutos 20] [--local /home/user]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from mensageiro import SICONFI, USER_AGENT, Fonte

API = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/"
SAIDA = Path(__file__).resolve().parents[1] / "dados" / "retificacoes.json"
MAX_FALHAS = 8          # falhas seguidas do Tesouro: para e continua amanhã
RECENTE = 60            # na 1ª leitura, entrega dos últimos 60 dias pode ser posterior à nossa coleta: confere o valor
_ultima = 0.0


def consultar(caminho: str, **q) -> list[dict]:
    global _ultima
    itens, off = [], 0
    while True:
        time.sleep(max(0.0, 1.05 - (time.time() - _ultima)))
        _ultima = time.time()
        req = urllib.request.Request(API + caminho + "?" + urllib.parse.urlencode({**q, "offset": off}), headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read())
        itens += d.get("items") or []
        if not d.get("hasMore"):
            return itens
        off += d.get("limit") or 5000


def da_prefeitura(x: dict) -> bool:
    """O código da cidade traz também a câmara e os consórcios com sede nela: só vale o que a prefeitura assinou."""
    inst = (x.get("instituicao") or "").strip().lower()
    return not inst or inst.startswith("prefeitura")


def entrega(itens: list[dict]) -> tuple[str, bool] | None:
    """(data e hora, simplificado?) do relatório do 6º bimestre entregue pela prefeitura; None se não há."""
    v = [(x["data_status"], "simplificado" in x["entregavel"].lower()) for x in itens
         if (x.get("entregavel") or "").startswith("Relatório Resumido") and int(x.get("periodo") or 0) == 6
         and x.get("status_relatorio") in ("HO", "RE") and da_prefeitura(x)]
    return max(v) if v else None


def total(itens: list[dict]) -> float | None:
    v = [float(x.get("valor") or 0) for x in itens if (x.get("coluna") or "").startswith("DESPESAS EMPENHADAS ATÉ O BIMESTRE")
         and (x.get("conta") or "").strip().startswith("DESPESAS (EXCETO INTRA") and da_prefeitura(x)]
    return round(sum(v), 2) if v and sum(v) > 0 else None


def conferir(ibge: str, uf: str, nome: str, velho: list | None, base: float | None, ano: int, hoje: date) -> tuple[list, list | None]:
    """Devolve ([data da entrega, valor, conferido em], mudança ou None). velho = o mesmo formato, da última vez."""
    e = entrega(consultar("extrato_entregas", id_ente=ibge, an_referencia=ano))
    dia = hoje.isoformat()
    if not e:                                   # não entregou, ou sumiu do extrato: guarda o que se sabia
        return [velho[0], velho[1], dia] if velho else [None, None, dia], None
    antes = velho[1] if velho else base
    mudou = velho[0] != e[0] if velho else e[0][:10] >= (hoje - timedelta(days=RECENTE)).isoformat()
    if antes is not None and not mudou:
        return [e[0], antes, dia], None
    v = total(consultar("rreo", an_exercicio=ano, nr_periodo=6, co_tipo_demonstrativo="RREO Simplificado" if e[1] else "RREO",
                        no_anexo="RREO-Anexo 02", id_ente=ibge))
    if v is None:                               # retificação ainda sem valores na API: tenta de novo na próxima volta
        return [velho[0] if velho else None, antes, dia], None
    if velho and velho[0] and e[0] < velho[0]:   # entrega mais ANTIGA que a já vista: mudou a nossa leitura, e não a cidade
        return [e[0], v, dia], None
    if antes is None or abs(v - antes) < 0.01:
        return [e[0], v, dia], None
    return [e[0], v, dia], [ibge, uf, nome, e[0][:10], antes, v, dia]


def cidades(local: Path | None, ano: int) -> dict:
    """{ibge: (uf, nome, total do ano já coletado ou None)} das cidades que o site mostra."""
    out = {str(m["ibge"]): ("CE", m["nome"].title(), None) for m in (Fonte("quanto-custa-municipios", local).get("resumo.json") or {}).get("municipios", [])}
    for uf in SICONFI:
        r = Fonte(f"quanto-custa-municipios-{uf.lower()}", local).get("resumo.json") or {}
        if not r.get("municipios"):
            continue
        g, p = r["campos"].index("gasto_total"), r["campos"].index("periodo")
        for m in r["municipios"]:
            l = m["anos"].get(str(ano))
            out[str(m["ibge"])] = (uf, m["nome"], l[g] if l and l[p] == 6 and l[g] else None)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutos", type=float, default=20)
    ap.add_argument("--local", type=Path)
    a = ap.parse_args(argv)
    fim, hoje = time.time() + 60 * a.minutos, date.today()
    ano = hoje.year - 1
    d = json.loads(SAIDA.read_text("utf-8")) if SAIDA.exists() else {"inicio": hoje.isoformat(), "anos": {}}
    A = d["anos"].setdefault(str(ano), {"municipios": {}, "mudancas": []})
    C = cidades(a.local, ano)
    fila = sorted(C, key=lambda i: ((A["municipios"].get(i) or ["", 0, ""])[2], i))
    n = falhas = novas = 0
    for i in fila:
        if time.time() > fim or falhas >= MAX_FALHAS:
            break
        if (A["municipios"].get(i) or ["", 0, ""])[2] == hoje.isoformat():
            break                               # todas já conferidas hoje
        try:
            linha, mud = conferir(i, C[i][0], C[i][1], A["municipios"].get(i), C[i][2], ano, hoje)
        except Exception as e:  # noqa: BLE001
            falhas += 1
            print(f"{i}: {e}")
            continue
        falhas, n = 0, n + 1
        A["municipios"][i] = linha
        if mud:
            A["mudancas"].append(mud)
            novas += 1
    d["gerado_em"] = datetime.now(timezone.utc).isoformat(timespec="minutes")
    SAIDA.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"retificações {ano}: {n} cidades conferidas agora, {len(A['municipios'])} de {len(C)} no total, {novas} mudança(s) nova(s)")
    return 1 if falhas >= MAX_FALHAS and not n else 0


if __name__ == "__main__":
    sys.exit(main())
