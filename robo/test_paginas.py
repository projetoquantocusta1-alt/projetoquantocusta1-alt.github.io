import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mensageiro as M  # noqa: E402
import paginas as P  # noqa: E402


def test_estado_que_nao_respondeu_nao_sai_do_mapa(tmp_path):
    (tmp_path / "cidades/ba/x").mkdir(parents=True)
    (tmp_path / "cidades/ba/x/index.html").write_text("x")
    (tmp_path / "sitemap-fichas.xml").write_text("".join(f"<loc>{P.SITE}{u}</loc>" for u in ("cidades/ba/x/", "cidades/ba/apagada/")))
    assert P.ainda_no_ar(tmp_path) == ["cidades/ba/x/"]


def test_baixar_insiste_mas_nao_em_arquivo_que_nao_existe(monkeypatch):
    n = []

    def falha(codigo):
        def f(*a, **k):
            n.append(1)
            raise urllib.error.HTTPError("u", codigo, "", {}, None)
        return f
    monkeypatch.setattr(M.time, "sleep", lambda s: None)
    for codigo, vezes in ((429, 4), (404, 1)):
        n.clear()
        monkeypatch.setattr(M.urllib.request, "urlopen", falha(codigo))
        with pytest.raises(urllib.error.HTTPError):
            M.baixar("u")
        assert len(n) == vezes


def test_media_por_vaga_e_pagina_inicial():
    mes, ano = P.media("senadores", 81 * 1_200_000)
    assert (mes, ano) == (100_000, 1_200_000)
    velho = (P.RAIZ / "index.html").read_text("utf-8")
    novo = P.inicial(velho, 2030, 1_451_103_681)
    assert novo.count("custaram R$ 1,5 bilhão em 2030") == 3 and "<title>Quanto custam os políticos do Brasil por ano?" in novo
    assert P.inicial(novo, 2030, 1_451_103_681) == novo      # rodar de novo não muda nada
    assert velho.split("<body>")[1] == novo.split("<body>")[1]


def test_ano_que_acabou_de_terminar_nao_vira_ano_fechado():
    d = P.date
    assert not P.completo(2026, 12, [], d(2027, 1, 4))                      # notas de dezembro ainda chegando
    assert not P.completo(2026, 12, [8, 9, 10, 11, 12], d(2027, 5, 3))      # verba de gabinete só até julho
    assert P.completo(2026, 12, [], d(2027, 4, 5)) and not P.completo(2027, 3, [], d(2027, 4, 5))
    assert P.completo(2024, 12, [12], d(2027, 1, 4))                        # falta antiga já é avisada na página
