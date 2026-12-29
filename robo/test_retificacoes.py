from datetime import date

import retificacoes as r

HOJE = date(2026, 12, 22)


def _api(monkeypatch, data, valor, status="RE"):
    pedidos = []

    def f(caminho, **q):
        pedidos.append(caminho)
        if caminho == "extrato_entregas":
            return [{"entregavel": "Relatório Resumido de Execução Orçamentária", "periodo": 6, "status_relatorio": status, "data_status": data, "instituicao": "Prefeitura"},
                    {"entregavel": "Relatório Resumido de Execução Orçamentária", "periodo": 5, "status_relatorio": "HO", "data_status": "2027-01-01", "instituicao": "Prefeitura"}]
        return [] if valor is None else [
            {"coluna": "DESPESAS EMPENHADAS ATÉ O BIMESTRE (b)", "conta": "DESPESAS (EXCETO INTRA-ORÇAMENTÁRIAS) (I)", "valor": valor},
            {"coluna": "DESPESAS LIQUIDADAS ATÉ O BIMESTRE (d)", "conta": "DESPESAS (EXCETO INTRA-ORÇAMENTÁRIAS) (I)", "valor": 1}]
    monkeypatch.setattr(r, "consultar", f)
    return pedidos


def _c(velho, base):
    return r.conferir("1", "BA", "X", velho, base, 2025, HOJE)


def test_mesma_data_nao_rele_valor(monkeypatch):
    p = _api(monkeypatch, "2026-01-30T10:00:00Z", 999)
    assert _c(["2026-01-30T10:00:00Z", 100.0, "2026-12-01"], 100.0) == (["2026-01-30T10:00:00Z", 100.0, "2026-12-22"], None)
    assert p == ["extrato_entregas"]


def test_data_nova_anota_antes_e_depois(monkeypatch):
    _api(monkeypatch, "2026-12-20T10:00:00Z", 110)
    linha, mud = _c(["2026-01-30T10:00:00Z", 100.0, "2026-12-01"], 100.0)
    assert linha[1] == 110 and mud == ["1", "BA", "X", "2026-12-20", 100.0, 110.0, "2026-12-22"]


def test_retificou_sem_mudar_o_total(monkeypatch):
    _api(monkeypatch, "2026-12-20T10:00:00Z", 100)
    assert _c(["2026-01-30T10:00:00Z", 100.0, "2026-12-01"], 100.0)[1] is None


def test_primeira_vez(monkeypatch):
    p = _api(monkeypatch, "2026-01-30T10:00:00Z", 100)
    assert _c(None, 100.0)[1] is None and len(p) == 1            # entrega antiga: confia na coleta
    assert _c(None, None) == (["2026-01-30T10:00:00Z", 100.0, "2026-12-22"], None)   # Ceará: lê o valor
    _api(monkeypatch, "2026-12-20T10:00:00Z", 90)
    assert _c(None, 100.0)[1][4:6] == [100.0, 90.0]              # entrega recente: confere


def test_valor_ainda_nao_publicado_tenta_de_novo(monkeypatch):
    _api(monkeypatch, "2026-12-20T10:00:00Z", None)
    assert _c(["2026-01-30T10:00:00Z", 100.0, "2026-12-01"], 100.0) == (["2026-01-30T10:00:00Z", 100.0, "2026-12-22"], None)


def test_consorcio_com_sede_na_cidade_nao_conta_como_prefeitura():
    e = lambda inst, d: {"entregavel": "Relatório Resumido de Execução Orçamentária", "periodo": 6, "status_relatorio": "HO", "data_status": d, "instituicao": inst}
    assert r.entrega([e("Prefeitura Municipal de X", "2026-01-10"), e("CONSORCIO Y", "2026-03-01")])[0] == "2026-01-10"
    v = lambda inst, n: {"coluna": "DESPESAS EMPENHADAS ATÉ O BIMESTRE (b)", "conta": "DESPESAS (EXCETO INTRA-ORÇAMENTÁRIAS) (I)", "valor": n, "instituicao": inst}
    assert r.total([v("CONSORCIO Y", 5), v("Prefeitura Municipal de X", 100)]) == 100


def test_entrega_mais_antiga_corrige_a_leitura_sem_acusar_a_cidade(monkeypatch):
    """29/12/2026: ao separar os consórcios, 13 cidades do Ceará viraram "refizeram as contas" com entregas de janeiro."""
    _api(monkeypatch, "2026-01-30T10:00:00Z", 90)
    assert _c(["2026-04-17T10:00:00Z", 100.0, "2026-12-20"], None) == (["2026-01-30T10:00:00Z", 90.0, "2026-12-22"], None)
