import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mensageiro as M  # noqa: E402


def _g(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj), "utf-8")


def test_montar(tmp_path):
    d = tmp_path / "quanto-custa-deputados" / "docs" / "dados"
    _g(d / "meta.json", {"atualizado_em": "x"})
    _g(d / "historico.json", {"anos": [{"ano": 2025, "meses_decorridos": 12, "total": 100, "total_corrigido": 1026, "fator_ipca": 1.0,
                                        "categorias": {"Passagens aéreas": 50, "Telefonia": 10, "Sem nota no arquivo aberto": 7, "Aluguel de veículos": 4, "Passagens terrestres e fluviais": 1, "Divulgação do mandato": 30}},
                                       {"ano": 2026, "meses_decorridos": 10, "total": 90, "total_corrigido": 91}]})
    _g(d / "2026" / "resumo.json", {"meses_decorridos": 10, "total_camara": 90, "previsao_camara": {"ja_gasto": 90, "restante": 18, "total_ano": 108}})
    s = tmp_path / "quanto-custa-senadores" / "docs" / "dados"
    _g(s / "meta.json", {"anos": [2025, 2026]})
    _g(s / "2025" / "resumo.json", {"ano": 2025, "fechado": True, "total": 81, "fator_ipca": 1.0,
                                    "senadores": [{"nome": "A", "custos": {"ceaps": 5}, "categorias": {"Passagens aéreas, aquáticas e terrestres": 10, "Consultorias": 3}}]})
    _g(s / "2026" / "resumo.json", {"ano": 2026, "meses_decorridos": 10, "total": 20, "total_ceaps": 8,
                                    "senadores": [{"nome": "B", "custos": {"ceaps": 6}}]})
    m = tmp_path / "quanto-custa-municipios" / "docs" / "dados"
    _g(m / "meta.json", {"total_municipios": 2, "ipca": {"fatores": {}}})
    campos = ["mes_ref", "populacao", "gasto_total", "camara", "gab_prefeito", "gab_vice", "n_vereadores"]
    _g(m / "resumo.json", {"campos": campos, "municipios": [{"anos": {"2026": [202605, 0, 0, 50, 0, 0, 9]}}, {"anos": {}}]})
    out = M.montar(tmp_path, hoje=date(2026, 11, 13))
    es = out["esferas"]
    assert es["deputados"]["contador"]["teto"] == 108 and es["deputados"]["faltas_plenario"] is None
    assert es["senadores"]["maior_cota"] == {"nome": "B", "valor": 6}
    mun = es["municipios"]
    assert mun["em_coleta"] and mun["cobertura"] == 1 and mun["total_ano"] == 100 and mun["previsto_ano"] == 120
    dv = out["dava"]["anos"]["2025"]   # "sem nota" fica de fora; passagem de ônibus é locomoção, não passagem aérea
    assert dv["deputados"] == {"passagens": 50, "combustivel": 0, "divulgacao": 30, "alimentacao": 0, "hospedagem": 0, "taxi": 0, "locomocao": 5}
    assert dv["senadores"] == {"passagens": 10, "divulgacao": 0, "senado_junto": 0} and "dava" not in es["senadores"]
    assert out["total_ano"] == 90 + 20 and out["total_ano_municipios"] == 100   # Congresso à parte do Ceará


def test_mantem_ultimo_bom(tmp_path):
    anterior = {"esferas": {"senadores": {"ano": 2026, "total_ano": 5, "contador": {"ja": 5, "inicio": "2026-11-01", "por_seg": 0, "teto": 5}}}}
    out = M.montar(tmp_path, hoje=date(2026, 11, 13), anterior=anterior)
    assert out["esferas"]["senadores"]["total_ano"] == 5 and out["status"]["senadores"].startswith("mantido")


def test_validacoes():
    ok = {"historico": [[2024, 100.0, True], [2025, 155.0, True], [2026, 10.0, False]]}
    assert M.validar("deputados", ok, 2026) == []
    ruim = {"historico": [[2024, 100.0, True], [2025, 30.0, True]]}
    assert M.validar("senadores", ruim, 2026)
    mun = {"historico": [], "vereadores": 316, "_conferir": {"vereadores_fonte": 2190}, "cobertura": 184, "total_municipios": 184, "em_coleta": False}
    assert any("vereadores" in e for e in M.validar("municipios", mun, 2026))


def test_municipios_previsao_pelo_ritmo_do_pago(tmp_path):
    """Câmara empenha o ano quase todo em janeiro: a previsão segue o pago, não o empenhado."""
    m = tmp_path / "quanto-custa-municipios" / "docs" / "dados"
    _g(m / "meta.json", {"total_municipios": 2, "ipca": {"fatores": {}}})
    campos = ["mes_ref", "populacao", "gasto_total", "camara", "gab_prefeito", "gab_vice", "n_vereadores", "camara_pago"]
    _g(m / "resumo.json", {"campos": campos, "municipios": [
        {"anos": {"2026": [202606, 0, 0, 100, 0, 0, 9, 60]}},     # empenhou 100, pagou 60 em 6 meses -> 120 no ano
        {"anos": {"2026": [202606, 0, 0, 30, 0, 0, 9, None]}},    # sem balancete: usa o empenhado -> 60 no ano
    ]})
    mun = M.montar(tmp_path, hoje=date(2026, 7, 10))["esferas"]["municipios"]
    assert mun["previsto_ano"] == 180 and mun["registrado_ano"] == 130 and mun["pago_ano"] == 90


def test_virada_do_ano_segue_no_ano_que_acabou_ate_ter_dados():
    cheio = {"esferas": {"deputados": {"total_ano": 9}, "senadores": {"total_ano": 1}, "municipios": {"cobertura": 1, "total_municipios": 2}}}
    assert M.pronto_para_virar(cheio)
    assert not M.pronto_para_virar({"esferas": {**cheio["esferas"], "deputados": {"total_ano": 0}}})
    assert not M.pronto_para_virar({"esferas": {k: v for k, v in cheio["esferas"].items() if k != "senadores"}})
    assert not M.pronto_para_virar({"esferas": {**cheio["esferas"], "municipios": {"cobertura": 0, "total_municipios": 2}}})


def test_primeiro_de_janeiro_mostra_o_ano_fechado(monkeypatch):
    def falso(local, hoje, anterior=None):
        return {"ano": hoje.year, "status": {}, "esferas": {k: {"total_ano": 5 * (hoje.year == 2026), "cobertura": 2, "total_municipios": 2}
                                                            for k in ("deputados", "senadores", "municipios")}}
    monkeypatch.setattr(M, "montar_ano", falso)
    assert M.montar(hoje=date(2027, 1, 1))["ano"] == 2026
    assert M.montar(hoje=date(2026, 12, 31))["ano"] == 2026


def test_ano_que_acabou_com_dado_faltando_aparece_como_incompleto(tmp_path):
    d = tmp_path / "quanto-custa-deputados" / "docs" / "dados"
    ate = lambda n: {"meses_decorridos": 12, "total_camara": 90, "deputados": [{"mensal": {"gabinete": [1] * n + [0] * (12 - n)}}] * 60}  # noqa: E731
    _g(d / "historico.json", {"anos": [{"ano": a, "meses_decorridos": 12, "total": 100, "total_corrigido": 513 * a} for a in (2025, 2026)]})
    _g(d / "2026" / "resumo.json", ate(7))
    f = M.Fonte("quanto-custa-deputados", tmp_path)
    x = M.deputados(f, 2026, M.date(2027, 5, 1))
    assert x["incompleto"] and x["sem_gabinete"] == [8, 9, 10, 11, 12] and [h[2] for h in x["historico"]] == [True, False]
    _g(d / "2026" / "resumo.json", ate(12))
    f = M.Fonte("quanto-custa-deputados", tmp_path)
    assert M.deputados(f, 2026, M.date(2027, 1, 5))["incompleto"]          # notas de dezembro ainda chegando
    x = M.deputados(f, 2026, M.date(2027, 4, 5))
    assert not x["incompleto"] and x["historico"][-1][2]
