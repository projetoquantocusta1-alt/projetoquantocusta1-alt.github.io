"""Índice de Transparência e Governança Pública (prévia).

Gera dados/indice.json com uma nota de 0 a 100 para:
  - Assembleias Legislativas avaliadas (robo/indice_assembleias.json, com as provas; a pontualidade é calculada
    aqui, a partir dos meses que a Assembleia já publicou);
  - prefeituras: 12 perguntas (frequência, consistência e qualidade das contas). Dez vêm das verificações do Ranking do
    Siconfi, do Tesouro Nacional (dados/ranking_siconfi.json, gerado por robo/ranking_siconfi.py); duas (anos anteriores
    e gasto da câmara) vêm dos robôs do projeto. Sim = 1, em parte = 0,5, não = 0; nota = pontos / 12 x 100,
    menos o desconto por retificação (até 2 correções no ano não descontam; 3 ou 4 = 2 pontos; 5 ou 6 = 4; 7 ou mais = 6).

Uso:
    python robo/indice.py                      # lê os dados publicados no GitHub
    python robo/indice.py --local /home/user   # teste com cópias locais dos repositórios
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mensageiro import SICONFI, Fonte  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "dados" / "indice.json"
RANKING = RAIZ / "dados" / "ranking_siconfi.json"
MUDANCAS = RAIZ / "dados" / "retificacoes.json"
ASSEMBLEIAS = Path(__file__).resolve().parent / "indice_assembleias.json"
INICIO = 2017  # primeiro ano com dados municipais nos dois estados

PESOS_ASSEMBLEIA = [
    ("acesso", "Acesso", 15, "O site responde ao robô e a quem está fora? Sem bloqueio, erro ou certificado inválido."),
    ("formato", "Formato aberto", 15, "Planilha, arquivo de dados ou API vale mais que página a página ou PDF."),
    ("detalhe", "Detalhe", 20, "Nota a nota, com o CNPJ do fornecedor; folha com o nome de cada pessoa."),
    ("pontualidade", "Pontualidade", 20, "O mês passado já está publicado? Perde pontos a cada mês de atraso."),
    ("consistencia", "Consistência", 15, "Os números fecham? Sem linhas estranhas misturadas nem totais que não batem."),
    ("cadastro", "Cadastro", 5, "Cada deputado com um código fixo e o nome escrito sempre igual."),
    ("historico", "Histórico", 5, "Anos anteriores disponíveis e no mesmo formato."),
    ("estabilidade", "Estabilidade", 5, "Endereços que não mudam, campos explicados, sem armadilhas."),
]
PESOS_MUNICIPIO = [
    ("frequencia", "Frequência", 4, "A prefeitura presta contas sempre e no prazo?"),
    ("consistencia", "Consistência", 4, "Os números de um documento são iguais aos do outro?"),
    ("qualidade", "Qualidade", 4, "O dado está completo e faz sentido?"),
]
# (tema, pergunta, texto quando a resposta é sim). {ex} = ano avaliado pelo Tesouro; {ant} = ano anterior a ele
PERGUNTAS = [
    (0, "Entregou todos os relatórios bimestrais de {ex}?", "Entregou os 6 relatórios bimestrais de {ex}."),
    (0, "Entregou todos eles no prazo?", "Entregou os 6 relatórios bimestrais de {ex} no prazo."),
    (0, "Entregou a declaração anual no prazo?", "Entregou a declaração anual de {ex} no prazo."),
    (0, "Entregou completos os anos anteriores?", "Todos os anos de {ini} a {ant} foram entregues completos."),
    (1, "A despesa da declaração anual é igual à do relatório bimestral?", "A despesa de {ex} é igual nos dois documentos."),
    (1, "A receita é igual nos dois?", "A receita de {ex} é igual nos dois documentos."),
    (1, "Os totais de despesa são iguais em duas partes do mesmo relatório?", "Os totais de despesa de {ex} são iguais nos anexos 1 e 2 do relatório bimestral."),
    (1, "O FPM registrado é igual ao que a União mandou?", "O repasse do FPM registrado em {ex} é igual ao que a União mandou."),
    (2, "Informou o gasto por área, como saúde e educação?", "A declaração anual de {ex} traz o gasto por área."),
    (2, "O relatório está livre de valores negativos indevidos?", "Nenhum valor negativo indevido no relatório bimestral de {ex}."),
    (2, "Cada mês tem dados próprios, sem repetir outro mês?", "As planilhas mensais de {ex} têm dados próprios, sem repetição."),
    (2, "O gasto da câmara aparece, sem vir zerado?", "O gasto da câmara aparece em todos os anos entregues."),
]
MESES = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def faixa(n: float | None) -> str:
    return "sem" if n is None else "boa" if n >= 80 else "regular" if n >= 50 else "ruim"


def tit(n: str) -> str:
    return " ".join(p if (i and p in {"de", "da", "do", "das", "dos", "e"}) else p.capitalize()
                    for i, p in enumerate(str(n or "").lower().split()))


def lista(anos: list) -> str:
    anos = sorted(anos)
    if not anos:
        return ""
    # agrupa anos seguidos: 2017–2020, 2023
    grupos, ini, ant = [], anos[0], anos[0]
    for a in anos[1:] + [None]:
        if a is not None and a == ant + 1:
            ant = a
            continue
        grupos.append(str(ini) if ini == ant else f"{ini}–{ant}")
        if a is not None:
            ini = ant = a
    return ", ".join(grupos)


# ------------------------------------------------------------------ Assembleias
def pontualidade_assembleia(meta: dict | None, hoje: date) -> tuple[int | None, str]:
    """20 pontos se o mês passado já está publicado; perde 5 por mês de atraso."""
    meses = sorted(k for k, v in ((meta or {}).get("meses") or {}).items() if (v or {}).get("verba"))
    if not meses:
        return None, "Não foi possível ler os meses publicados hoje."
    a, m = map(int, meses[-1].split("-"))
    alvo = (hoje.year * 12 + hoje.month - 1) - 1  # mês passado
    atraso = max(0, alvo - (a * 12 + m - 1))
    pts = max(0, 20 - 5 * atraso)
    txt = f"Último mês com a verba publicada: {MESES[m]} de {a}."
    txt += " Em dia." if not atraso else f" Atraso de {atraso} {'mês' if atraso == 1 else 'meses'}."
    return pts, txt


def assembleias(fe: Fonte, hoje: date) -> dict:
    cfg = json.loads(ASSEMBLEIAS.read_text("utf-8"))
    out = []
    for a in cfg["avaliadas"]:
        crit = dict(a["criterios"])
        crit["pontualidade"] = list(pontualidade_assembleia(fe.get(f"{a['repo_uf']}/meta.json"), hoje))
        linhas, pts, max_ = [], 0, 0
        for cid, nome, peso, _ in PESOS_ASSEMBLEIA:
            p, prova = crit.get(cid, [None, "Ainda não avaliado."])
            linhas.append([cid, p, peso, prova])
            if p is not None:
                pts += p
                max_ += peso
        nota = round(100 * pts / max_) if max_ else None
        out.append({"id": a["id"], "sigla": a["sigla"], "nome": a["nome"], "uf": a["uf"], "fonte": a["fonte"],
                    "avaliado_em": a["avaliado_em"], "nota": nota, "faixa": faixa(nota), "criterios": linhas,
                    "fora_da_conta": [c for c, p, _, _ in linhas if p is None]})
    out.sort(key=lambda x: -(x["nota"] or -1))
    return {"avaliadas": out, "sem_nota": cfg["sem_nota"]}


# ------------------------------------------------------------------ municípios
def resposta(v: float | None) -> float:
    """Sim = tudo cumprido; em parte = metade ou mais; não = menos da metade."""
    return 0.0 if v is None else 1.0 if v >= 0.999 else 0.5 if v >= 0.499 else 0.0


# nota do Tesouro para a quantidade de retificações dos relatórios bimestrais -> (quantas, pontos a menos)
RETIFICACOES = {1.0: ("nenhuma", 0), 0.8: ("1 ou 2", 0), 0.7: ("3 ou 4", 2), 0.6: ("5 ou 6", 4), 0.5: ("7 ou mais", 6)}


def retificacoes(v: dict) -> tuple[str | None, int]:
    """Quem não entregou todos os relatórios tem essa nota dividida por 2 pelo Tesouro; aqui desfazemos a divisão, porque a
    falta de entrega já pesa em outras perguntas."""
    x = v["retificacoes"] or 0
    return RETIFICACOES.get(round(x * (2 if (v["rreo"] or 0) < 0.999 else 1), 2), (None, 0))


def respostas(rk: dict, v: dict, faltam: list[int], parciais: list[int], anos: list[int], camara_ruim: list[int], presentes: list[int]) -> tuple[list, list]:
    """As 12 respostas e a explicação das que não foram 'sim'. Quando falta o documento, o texto diz isso: a cidade não
    é acusada de número errado sem que o Tesouro tenha podido comparar."""
    ex, corte = rk["exercicio"], rk["corte"]
    sem_dca, sem_rreo, sem_msc = (v["dca"] or 0) < 1, (v["rreo"] or 0) < 0.999, (v["msc"] or 0) < 0.999
    R, txt = [], {}

    def p(val, texto):
        R.append(resposta(val))
        if R[-1] < 1:
            txt[len(R) - 1] = texto
    de6 = lambda x: round(6 * (x or 0))  # noqa: E731
    p(v["rreo"], f"Entregou {de6(v['rreo'])} dos 6 relatórios bimestrais de {ex}.")
    p(v["rreo_prazo"], f"Entregou no prazo {de6(v['rreo_prazo'])} dos 6 relatórios bimestrais de {ex}.")
    p(v["dca_prazo"], f"A declaração anual de {ex} não constava como entregue ao Tesouro em {corte}." if sem_dca
      else f"A declaração anual de {ex} foi entregue depois do prazo.")
    ok = 1 - (len(faltam) + 0.5 * len(parciais)) / len(anos)
    p(ok, " ".join(x for x in (f"Anos sem o relatório completo: {lista(faltam)}." if faltam else "",
                               f"Anos entregues só em parte: {lista(parciais)}." if parciais else "") if x))
    falta_doc = " e ".join(x for x in ("a declaração anual" if sem_dca else "", "parte dos relatórios bimestrais" if sem_rreo else "") if x)
    nao_da = f"Não deu para comparar: em {corte} faltava {falta_doc} de {ex}."
    p(v["despesa"], nao_da if falta_doc else f"O Tesouro encontrou diferença entre a despesa da declaração anual e a do relatório bimestral de {ex}.")
    p(v["receita"], nao_da if falta_doc else f"O Tesouro encontrou diferença entre a receita da declaração anual e a do relatório bimestral de {ex}.")
    p(v["anexos"], f"Não deu para comparar: em {corte} faltava parte dos relatórios bimestrais de {ex}." if sem_rreo
      else f"O Tesouro encontrou diferença entre os totais de despesa dos anexos 1 e 2 do relatório bimestral de {ex} (no orçamento previsto, no empenhado ou no liquidado).")
    p(v["fpm"], f"Não deu para confirmar: em {corte} faltavam planilhas contábeis mensais de {ex}." if sem_msc
      else f"O Tesouro encontrou diferença entre o FPM que a prefeitura registrou em {ex} e o que a União mandou.")
    p(v["funcao"], f"Sem a declaração anual de {ex}, falta o gasto por área." if sem_dca else f"A declaração anual de {ex} não traz o gasto por área.")
    p(v["negativos"], f"Não deu para conferir: em {corte} faltava parte dos relatórios bimestrais de {ex}." if sem_rreo
      else f"O Tesouro encontrou valores negativos em campos do relatório bimestral de {ex} que não deveriam ter.")
    p(v["msc_unicas"], f"Das 13 planilhas mensais de {ex}, {round(13 * (v['msc_unicas'] or 0))} contaram como próprias; as outras repetem outro mês ou não foram enviadas.")
    p(1 - len(camara_ruim) / len(presentes) if presentes else 0,
      f"O gasto da câmara não aparece, ou veio zerado, em {lista(camara_ruim)}." if camara_ruim else "Nenhum relatório entregue para conferir a câmara.")
    return R, [[i, "ruim" if R[i] == 0 else "atencao", t] for i, t in txt.items()]


def cidade(uf: str, nome: str, id_, ibge, rk: dict, **k) -> dict | None:
    l = rk["municipios"].get(str(ibge))
    if not l:
        return None
    v = dict(zip(rk["campos"], l))
    R, provas = respostas(rk, v, **k)
    quantas, desc = retificacoes(v)
    pts = [sum(r for r, q in zip(R, PERGUNTAS) if q[0] == t) for t in range(3)]
    nota = max(0, int(100 * sum(R) / len(R) + 0.5) - desc)
    return {"uf": uf, "nome": nome, "id": id_, "nota": nota, "faixa": faixa(nota), "pts": pts, "r": R, "ret": quantas, "desc": desc, "provas": provas}


def municipios_ce(fm: Fonte, rk: dict) -> list[dict]:
    r = fm.get("resumo.json") or {}
    if not r.get("municipios"):
        return []
    ix = {k: i for i, k in enumerate(r["campos"])}
    v = lambda l, k: l[ix[k]] if k in ix and ix[k] < len(l) else None  # noqa: E731
    ex, out = rk["exercicio"], []
    anos = list(range(INICIO, ex))
    for m in r["municipios"]:
        A = m["anos"]
        presentes = [a for a in range(INICIO, ex + 1) if str(a) in A]
        out.append(cidade("CE", tit(m["nome"]), m.get("sim"), m.get("ibge"), rk, anos=anos, presentes=presentes, parciais=[],
                          faltam=[a for a in anos if str(a) not in A or v(A[str(a)], "gasto_total") is None],
                          camara_ruim=[a for a in presentes if v(A[str(a)], "situacao_camara") == "sem_balancete" or not v(A[str(a)], "camara")]))
    return [m for m in out if m]


def em_conferencia(meta: dict, ano: int) -> set[str]:
    return {n for a, l in (meta.get("pendentes") or {}).items() if INICIO <= int(a) <= ano for n in l}


def municipios_siconfi(fb: Fonte, ano: int, uf: str, rk: dict) -> list[dict]:
    r, meta = fb.get("resumo.json") or {}, fb.get("meta.json") or {}
    if not r.get("municipios"):
        return []
    # o estado entra quando a primeira coleta terminou: todos os municípios já foram tentados (têm dados ou estão
    # na lista de quem não prestou contas), mesmo que a cobertura seja baixa (ex.: RN)
    total = meta.get("total_municipios") or len(r["municipios"])
    cob = (meta.get("cobertura") or {}).get(str(ano - 1), 0)
    fal = sum(len((meta.get(k) or {}).get(str(ano - 1), [])) for k in ("faltas", "pendentes"))
    if cob + fal < 0.98 * total:
        return []
    ix = {k: i for i, k in enumerate(r["campos"])}
    v = lambda l, k: l[ix[k]] if k in ix and ix[k] < len(l) else None  # noqa: E731
    pend = em_conferencia(meta, ano)      # sem nota até o robô conferir todos os anos no registro de entregas do Tesouro
    ex, out = rk["exercicio"], []
    anos = list(range(INICIO, ex))
    for m in r["municipios"]:
        if m["nome"] in pend:
            continue
        A = m["anos"]
        presentes = [a for a in range(INICIO, ex + 1) if str(a) in A]
        out.append(cidade(uf, m["nome"], m.get("ibge"), m.get("ibge"), rk, anos=anos, presentes=presentes,
                          faltam=[a for a in anos if str(a) not in A],
                          parciais=[a for a in anos if str(a) in A and int(v(A[str(a)], "periodo") or 0) < 6],
                          camara_ruim=[a for a in presentes if v(A[str(a)], "alerta") == "zerada"]))
    return [m for m in out if m]


def resumo(ms: list[dict]) -> dict:
    out = {}
    for uf in sorted({m["uf"] for m in ms}) + [""]:
        s = [m for m in ms if not uf or m["uf"] == uf]
        c = Counter(m["faixa"] for m in s)
        out[uf or "todos"] = {"n": len(s), "media": round(sum(m["nota"] for m in s) / len(s)) if s else None,
                              "boa": c["boa"], "regular": c["regular"], "ruim": c["ruim"]}
    return out


def montar(local: Path | None = None, hoje: date | None = None) -> dict:
    hoje = hoje or date.today()
    ano = hoje.year
    fe = Fonte("quanto-custa-deputados-estaduais", local)
    fm = Fonte("quanto-custa-municipios", local)
    rk = json.loads(RANKING.read_text("utf-8"))
    ms = municipios_ce(fm, rk)
    conf = {}
    for u in SICONFI:
        n = len(em_conferencia(Fonte(f"quanto-custa-municipios-{u.lower()}", local).get("meta.json") or {}, ano))
        if n:
            conf[u] = n
        ms += municipios_siconfi(Fonte(f"quanto-custa-municipios-{u.lower()}", local), ano, u, rk)
    ms.sort(key=lambda m: (m["nota"], m["nome"]))
    mud = (json.loads(MUDANCAS.read_text("utf-8")) if MUDANCAS.exists() else {}).get("anos", {}).get(str(rk["exercicio"]), {}).get("mudancas", [])
    chave = {(uf, ibge): [data, antes, depois] for ibge, uf, _, data, antes, depois, _ in mud}      # fica a mais recente
    for m in ms:
        if (m["uf"], str(m["id"])) in chave:
            m["mud"] = chave[m["uf"], str(m["id"])]
    sub = {"ex": rk["exercicio"], "ant": rk["exercicio"] - 1, "ini": INICIO}
    perguntas = [[q[0], q[1].format(**sub), q[2].format(**sub), round(100 * sum(m["r"][i] == 1 for m in ms) / max(1, len(ms)))]
                 for i, q in enumerate(PERGUNTAS)]
    return {
        "gerado_em": datetime.now(timezone.utc).isoformat(timespec="minutes"), "ano": ano, "inicio": INICIO,
        "pesos": {"assembleias": [list(p) for p in PESOS_ASSEMBLEIA], "municipios": [list(p) for p in PESOS_MUNICIPIO]},
        "perguntas": perguntas, "ranking": {k: rk[k] for k in ("exercicio", "corte", "codigos", "fonte")},
        "assembleias": assembleias(fe, hoje),
        "municipios": ms, "resumo_municipios": resumo(ms), "em_conferencia": conf,
        "fontes": {"CE": "Tesouro Nacional (Ranking do Siconfi) e TCE-CE", **{u: "Tesouro Nacional (Siconfi)" for u in SICONFI}},
        "nomes_uf": {"CE": "Ceará", **SICONFI},
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", type=Path, help="pasta com cópias dos repositórios (teste)")
    args = ap.parse_args(argv)
    out = montar(args.local)
    if not out["municipios"] or not out["assembleias"]["avaliadas"]:
        print("Dados incompletos; arquivo anterior mantido.")
        return 1
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print("indice.json:", {k: v for k, v in out["resumo_municipios"].items()},
          [(a["sigla"], a["nota"]) for a in out["assembleias"]["avaliadas"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
