from datetime import date

import cidades as C


def _ano(total, pop, camara, ver=9, estranho=False):
    return {"total": total, "pop": pop, "camara": camara, "ver": ver, "estranho": estranho, "teto": None}


def test_resumo_deixa_valor_errado_de_fora_e_compara_sempre_as_mesmas_cidades(monkeypatch):
    monkeypatch.setattr(C, "INICIO", 2024)
    monkeypatch.setattr(C, "NOMES", {"CE": "Ceará", "BA": "Bahia"})
    a = {"nome": "Fortaleza", "id": "057", "anos": {2024: _ano(5e6, 1000, 1e5), 2025: _ano(6e6, 1000, 2e5)}}
    b = {"nome": "Abaré", "id": "29", "anos": {2024: _ano(5e6, 1000, 3e6), 2025: _ano(4e6, 1000, 3e6)}}      # câmara maior que 10% do total
    c = {"nome": "Sem Dado", "id": "30", "anos": {2025: _ano(5e3, 1000, None)}}                              # R$ 5 por habitante: erro
    B, L = C.montar({"CE": [a], "BA": [b, c]}, {("BA", "29"): {"dcl": 10.4, "pct_dcl": 50.0, "ano": "2026"}}, {("CE", "057"): 80}, {2024: 2.0, 2025: 1.1}, date(2027, 1, 1))
    assert B["ano"] == 2025 and B["brasil"]["com_total"] == 2 and B["brasil"]["com_camara"] == 1
    assert B["brasil"]["total"] == round(10e6 * 1.1) and B["estados"]["CE"]["camara_hab"] == 220
    assert B["serie_cidades"] == 1 and B["serie"][0] == [2024, 200.0, 10000.0]
    por = {l[2]: dict(zip(L["colunas"], l)) for l in L["cidades"]}
    assert por["Fortaleza"]["capital"] == 1 and por["Fortaleza"]["nota"] == 80
    assert por["Abaré"]["camara"] is None and por["Abaré"]["divida_pct"] == 50.0
    assert por["Sem Dado"]["total"] is None
