"""Testa a própria auditoria: planta erros conhecidos numa cópia de mentira e confere se cada um é pego.

Rode sempre que mudar uma checagem. Uma auditoria que nunca acusa nada pode estar só cega.
A cópia é feita de atalhos (symlinks); só os arquivos estragados são reais. Os sites verdadeiros não mudam."""
import json
import os
import random
import re
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import acusacoes, codigo, contas, fonte, inventario, noar, privacidade, robos  # noqa: E402,E401
from base import AUXILIARES, HUB, REPOS, SO_DADOS, pasta  # noqa: E402

RAIZ = Path(sys.argv[1] if len(sys.argv) > 1 else "/home/user").resolve()
SO = sys.argv[2] if len(sys.argv) > 2 else ""            # só os casos com este texto no nome
M = "quanto-custa-municipios-"


class Copia:
    def __init__(self, tmp):
        self.r = Path(tmp)
        for x in [*REPOS, *SO_DADOS, *AUXILIARES]:
            if (p := pasta(RAIZ, x)):
                (self.r / x).symlink_to(p)

    def real(self, rel):
        """Troca os atalhos do caminho por pastas de verdade (cheias de atalhos) e devolve o arquivo solto."""
        p = self.r
        for parte in Path(rel).parts[:-1]:
            p = p / parte
            if p.is_symlink():
                alvo = p.resolve()
                p.unlink()
                p.mkdir()
                for f in alvo.iterdir():
                    (p / f.name).symlink_to(f)
        f = self.r / rel
        t = f.read_text("utf-8") if f.exists() else ""
        if f.is_symlink():
            f.unlink()
        return f, t

    def js(self, rel, fn):
        f, t = self.real(rel)
        d = json.loads(t)
        fn(d)
        f.write_text(json.dumps(d, ensure_ascii=False), "utf-8")

    def txt(self, rel, fn):
        f, t = self.real(rel)
        f.write_text(fn(t), "utf-8")


def cpf():
    d = [random.randint(0, 9) for _ in range(9)]
    for n in (9, 10):
        d.append((sum(d[i] * (n + 1 - i) for i in range(n)) * 10 % 11) % 10)
    return "".join(map(str, d))


def _pos(d, c):
    return d["campos"].index(c)


def _cam(d):                                                # câmara de uma cidade com R$ 1.000 a mais
    m = next(m for m in d["municipios"] if "2024" in m["anos"])
    m["nome"] += " #X#"
    m["anos"]["2024"][_pos(d, "camara")] += 1000


def _todas(d):
    for m in d["municipios"]:
        m["nome"] += " #X#"
        for l in m["anos"].values():
            l[_pos(d, "gasto_total")] = (l[_pos(d, "gasto_total")] or 0) + 77


def _hab(d):
    m = next(m for m in d["municipios"] if "2024" in m["anos"])
    m["nome"] += " #X#"
    m["anos"]["2024"][_pos(d, "gasto_total")] *= 100


def _buraco(d):
    a = str(max(int(a) for m in d["municipios"] for a in m["anos"]) - 1)
    for m in d["municipios"][::2]:
        m["anos"].pop(a, None)


def _acusa(d):                                              # acusa todo mundo num ano em que quase todos entregaram
    d.setdefault("faltas", {})["2023"] = _acusa.nomes


def nomes(uf):
    return [m["nome"] for m in json.loads((pasta(RAIZ, M + uf) / "docs/dados/resumo.json").read_text("utf-8"))["municipios"]]


def _resp(d):                                               # troca um "sim" por "não" na pergunta da despesa
    m = next(m for m in d["municipios"] if m["r"][4] == 1)
    m["nome"], m["r"][4] = "#X#", 0


def _desc(d):                                               # perdoa quem retificou muitas vezes
    m = next(m for m in d["municipios"] if m["desc"] == 6)
    m["nome"], m["nota"], m["desc"] = "#X#", m["nota"] + 6, 0


def _semdoc(d):                                             # transforma "faltou o documento" em "encontrou diferença"
    m, p = next((m, p) for m in d["municipios"] for p in m["provas"] if p[0] == 4 and p[2].startswith("Não deu"))
    m["nome"], p[2] = "#X#", "O Tesouro encontrou diferença."


def _soma(cam, v):
    def f(d):
        for k in cam[:-1]:
            d = d[k]
        d[cam[-1]] += v
    return f


_fce = next((str(f.relative_to(p)) for p in [pasta(RAIZ, SO_DADOS[0])  / "docs/dados"] for f in sorted((p / "f").glob("*/2024.json"))), "")


# (nome, estrago, checagem, trecho do nome da checagem, marca que tem de aparecer no resultado)
def _pagina(t):
    """Troca o último valor da linha de 2023, seja qual for: um valor fixo aqui deixa de existir quando a fonte corrige o dado."""
    novo, n = re.subn(r"(<tr><td>2023[^\n]*?<td>)[^<]*(</td></tr>)", r"\g<1>R$ 99.999.999\2", t, count=1)
    assert n, "a página não tem a linha de 2023: nada foi plantado"
    return novo


CASOS = [
    ("valor da câmara alterado na lista", lambda c: c.js(M + "pe/docs/dados/resumo.json", _cam), contas.prefeituras, "lista = ficha", "#X#"),
    ("total do painel diferente do estado", lambda c: c.js(HUB + "/dados/totais_hub.json", _soma(["esferas", "municipios_ba", "registrado_ano"], 5e8)), contas.prefeituras, "Painel principal", "BA registrado"),
    ("valor errado no O que dava pra fazer", lambda c: c.js(HUB + "/dados/totais_hub.json", _soma(["dava", "anos", "2025", "deputados", "hospedagem"], 1e6)), contas.dava, "O que dava pra fazer", "deputados 2025"),
    ("ano com verba de gabinete faltando dado como completo", lambda c: c.js(HUB + "/dados/totais_hub.json", lambda d: [h.__setitem__(2, True) for h in d["esferas"]["deputados"]["historico"]]), contas.ano_incompleto, "Ano com dado faltando", "deputados"),
    ("cidade com outro valor na página inicial dos municípios", lambda c: c.js(HUB + "/dados/cidades.json", lambda d: next(l for l in d["cidades"] if l[2] == "Sobral").__setitem__(4, 9e9)), contas.cidades_brasil, "Página inicial dos municípios", "SOBRAL"),
    ("cidade ligada ao político com outro valor", lambda c: c.js("quanto-custa-emendas/docs/dados/c/2312908.json", lambda d: d["aut"][0][5].__setitem__(-1, 9e8)), contas.emendas, "cidade -> político", "2312908"),
    ("político que não está no quadro de sócios", lambda c: c.js("quanto-custa-emendas/docs/socios/politicos.json", lambda d: d.__setitem__("d1", [["00000001", "X", "Sócio", ""]])), contas.emendas, "aparece no quadro do CNPJ", "00000001"),
    ("dívida zero lida de coluna vazia", lambda c: c.js("quanto-custa-municipios-rr/docs/dados/divida.json", lambda d: d["municipios"][0]["por_ano"].__setitem__(str(__import__("datetime").date.today().year), [0.0, 0.0, 1, 1])), contas.divida_lida, "ano em andamento", "RR"),
    ("relatório de consórcio lido como se fosse da prefeitura", lambda c: c.js("quanto-custa-municipios-rr/dados_brutos/siconfi/1400027.json", lambda d: next(x for x in d.values() if x.get("instituicao")).__setitem__("instituicao", "CONSORCIO X")), contas.so_prefeitura, "é da prefeitura", "CONSORCIO X"),
    ("Ceará sem a dívida do último ano", lambda c: c.js("quanto-custa-municipios/docs/dados/divida.json", lambda d: [m["por_ano"].pop(str(__import__("datetime").date.today().year - 1), None) for m in d["municipios"][:40]]), contas.divida_lida, "Dívida no Ceará", "sem dívida"),
    ("emenda de um político alterada", lambda c: c.js("quanto-custa-emendas/docs/dados/autores.json", lambda d: d["linhas"][5][6].__setitem__(-1, 9e8)), contas.emendas, "soma das emendas dele", ""),
    ("total dos devedores alterado", lambda c: c.js("quanto-custa-devedores/docs/dados/resumo.json", _soma(["total", 0], 1e9)), contas.demais, "Devedores: cada quadro", "base"),
    ("juros da dívida alterados", lambda c: c.js("quanto-custa-divida/docs/dados/divida.json", _soma(["resumo", "juros_12m"], 9000)), contas.demais, "Dívida pública", "juros"),
    ("incentivo de uma empresa alterado", lambda c: c.js("isencao-fiscal/docs/dados/empresas.json", lambda d: d[0].__setitem__(3, d[0][3] + 1e6)), contas.demais, "Incentivos: empresas", "empresas"),
    ("valor errado na página própria de uma cidade", lambda c: c.txt(HUB + "/cidades/ce/sobral/index.html", _pagina), contas.paginas, "ano fechado = painel", "99,999,999"),
    ("valor errado na página própria de um deputado", lambda c: c.txt(HUB + "/deputados-federais/andre-figueiredo/index.html", _pagina), contas.paginas, "ano fechado = painel", "99,999,999"),
    ("estado fora da lista nacional da dívida", lambda c: c.txt("quanto-custa-municipios/docs/todos.js", lambda t: t.replace(', sc: "Santa Catarina"', "")), contas.paginas, "Todos os estados", "falta SC"),
    ("arquivo do site ignorado pelo GitHub Pages", lambda c: c.txt("quanto-custa-devedores/docs/dados/_x.json", lambda t: "[]"), codigo.rodar, "ignorado pelo GitHub Pages", "_x.json"),
    ("nota do índice alterada", lambda c: c.js(HUB + "/dados/indice.json", _soma(["municipios", 0, "nota"], -40)), contas.demais, "Índice: nota", ""),
    ("resposta do índice diferente do Tesouro", lambda c: c.js(HUB + "/dados/indice.json", _resp), contas.demais, "respostas = Ranking", "#X#"),
    ("desconto por retificação errado", lambda c: c.js(HUB + "/dados/indice.json", _desc), contas.demais, "respostas = Ranking", "#X#"),
    ("cidade acusada de refazer as contas sem entrega nova", lambda c: c.js(HUB + "/dados/retificacoes.json", lambda d: d["anos"]["2025"]["mudancas"].append(["2303709", "CE", "Cidade #X#", "2026-01-30", 2.0, 1.0, "2026-12-29"])), contas.demais, "refez as contas", "#X#"),
    ("fonte do cruzamento de devedores vazia", lambda c: c.js("quanto-custa-devedores/docs/dados/cruzamento.json", lambda d: d["totais"]["por_fonte"].update(senadores=[0, 0])), contas.demais, "fontes do cruzamento", "senadores"),
    ("cidade refez o relatório e o site não atualizou", lambda c: c.js(HUB + "/dados/retificacoes.json", lambda d: d["anos"]["2025"]["municipios"]["2800308"].__setitem__(1, 123.45)), contas.demais, "última versão entregue", "123.45"),
    ("índice fala em diferença sem ter o documento", lambda c: c.js(HUB + "/dados/indice.json", _semdoc), acusacoes.prefeituras, "quando falta o documento", "#X#"),
    ("arquivo do ranking diferente do Tesouro", lambda c: c.js(HUB + "/dados/ranking_siconfi.json", lambda d: d["municipios"]["2304400"].__setitem__(1, .1234)), fonte.ranking_siconfi, "Ranking do Siconfi", "0.1234"),
    ("gasto total do Ceará alterado", lambda c: c.js("quanto-custa-municipios/docs/dados/resumo.json", _todas), contas.ceara, "lista = ficha", "#X#"),
    ("pagamento do Ceará alterado", lambda c: c.js("quanto-custa-municipios-ce-detalhe/docs/dados/" + _fce, lambda d: d["linhas"][0].__setitem__(4, d["linhas"][0][4] + 5e5)), contas.ceara_notas, "pagamentos", _fce[2:-5]),
    ("arquivo com NaN", lambda c: c.txt(M + "ro/docs/dados/divida.json", lambda t: t[:-1] + ', "x": NaN}'), inventario.rodar, "NaN", M + "ro"),
    ("estado sumiu da pasta", lambda c: (c.r / (M + "sp")).unlink(), inventario.rodar, "Todos os repositórios", M + "sp"),
    ("site novo esquecido pela auditoria", lambda c: (c.r / "quanto-custa-estatais").mkdir(), inventario.rodar, "fora da lista", "estatais"),
    ("acusação de 'não entregou' sem prova", lambda c: c.js(M + "ro/docs/dados/meta.json", _acusa), acusacoes.prefeituras, "tem prova", "RO "),
    ("metade das cidades pequenas sem dado", lambda c: c.js(M + "ba/docs/dados/resumo.json", _buraco), acusacoes.prefeituras, "Cobertura de", "BA"),
    ("vírgula fora do lugar (gasto 100 vezes maior)", lambda c: c.js(M + "pe/docs/dados/resumo.json", _hab), acusacoes.prefeituras, "por habitante", "#X#"),
    ("cota da Câmara dobrada", lambda c: c.js("quanto-custa-deputados/docs/dados/2017/resumo.json", lambda d: d["deputados"][0]["custos"].update(cota_parlamentar=2e6)), acusacoes.politicos, "deputados: ninguém", "2017"),
    ("CPF no fim do nome de MEI", lambda c: c.js(M + "sp/docs/dados/meta.json", lambda d: d.update(x="FULANA DE TAL " + cpf())), privacidade.rodar, "CPF", M + "sp"),
    ("CPF com pontos", lambda c: c.js("isencao-fiscal/docs/dados/resumo.json", lambda d: d.update(x=re.sub(r"(...)(...)(...)(..)", r"\1.\2.\3-\4", cpf()))), privacidade.rodar, "CPF", "isencao-fiscal"),
    ("chave secreta no código", lambda c: c.txt("quanto-custa-divida/atualizar.py", lambda t: t + "\nT = 'gh" + "p_" + "a1B2" * 9 + "'\n"), privacidade.rodar, "chave", "divida"),
    ("erro de rede virando 'não entregou'", lambda c: c.txt(M + "ma/atualizar.py", lambda t: t + "\ndef f():\n    try:\n        g()\n    except Exception:\n        return {'falta': 'hoje'}\n"), codigo.rodar, "Erro de consulta", M + "ma"),
    ("correção que não chegou a um estado", lambda c: c.txt(M + "to/coletor/siconfi.py", lambda t: t + "\n# velho\n"), codigo.rodar, "idênticos", "TO"),
    ("erro de sintaxe no JavaScript", lambda c: c.txt("quanto-custa-senadores/docs/app.js", lambda t: t + "\nfunction ( {"), codigo.rodar, "sintaxe", "senadores"),
    ("conjunto de dados sem descrição para o Google", lambda c: c.txt("quanto-custa-senadores/docs/index.html", lambda t: t.replace('"description":"Quanto custam os políticos', '"x":"Quanto custam os políticos')), codigo.rodar, "Dados para o Google", "senadores"),
    ("assinatura antiga numa página", lambda c: c.txt("quanto-custa-divida/docs/index.html", lambda t: t + "<!-- Sociedade do Progresso -->"), codigo.rodar, "assinatura", "divida"),
    ("robô parado", lambda c: c.txt(M + "ap/docs/dados/meta.json", lambda t: re.sub(r'("(?:gerado_em|atualizado_em)":\s*")\d{4}', r"\g<1>2020", t)), robos.rodar, "Dados atualizados", M + "ap"),
    ("relatório diário no vermelho", lambda c: c.txt("quanto-custa-senadores/AUDITORIA.md", lambda t: "🔴 algo"), robos.rodar, "AUDITORIA.md", "senadores"),
    ("valores diferentes do Tesouro", lambda c: c.js(M + "ac/docs/dados/resumo.json", _todas), (fonte.prefeituras, {"ufs": ["AC"], "amostra": 2}), "gasto total e câmara", "#X#"),
    ("acusar quem entregou (confere no Tesouro)", lambda c: c.js(M + "ac/docs/dados/meta.json", lambda d: d.update(faltas={"2023": nomes("ac")})), (fonte.prefeituras, {"ufs": ["AC"], "amostra": 2}), "NÃO entregou", "AC "),
    ("cota diferente do arquivo da Câmara", lambda c: c.js("quanto-custa-deputados/docs/dados/2017/resumo.json", lambda d: d["deputados"][3].update(nome="#X#", cota_sem_nota=(d["deputados"][3].get("cota_sem_nota") or 0) + 5000)), (fonte.camara, {"anos": [2017]}), "cada deputado", "#X#"),
    ("cota do ano passado que a Câmara mudou depois", lambda c: [c.js(f"quanto-custa-deputados/docs/dados/2017/dep/{x['id']}.json", lambda d: d["mensal"].update(cota=[v + 900 for v in d["mensal"]["cota"]])) for x in json.loads((RAIZ / "quanto-custa-deputados/docs/dados/2017/resumo.json").read_text("utf-8"))["deputados"]], (fonte.camara_paginas, {"anos": [2017], "deputados": 3}), "igual à página oficial", "2017"),
    ("cota diferente do arquivo do Senado", lambda c: c.js("quanto-custa-senadores/docs/dados/2017/resumo.json", lambda d: (d.update(total_ceaps=d["total_ceaps"] + 1e6), d["senadores"][0]["custos"].update(ceaps=1.0))), (fonte.senado, {"anos": [2017]}), "Senado 2017", "arquivo"),
    ("página com erro de JavaScript", lambda c: c.txt(HUB + "/indice/indice.js", lambda t: "naoExiste();\n" + t), (noar.telas, {"paginas": "indice/"}), "erro de JavaScript", "naoExiste"),
    ("NaN escrito na tela", lambda c: c.txt(HUB + "/sobre/index.html", lambda t: t.replace("</main>", "<p>R$ NaN</p></main>").replace("</body>", "<p>R$ NaN</p></body>")), (noar.telas, {"paginas": "sobre/"}), "texto quebrado", "NaN"),
]


_acusa.nomes = nomes("ro") if pasta(RAIZ, M + "ro") else []


def um(i):
    nome, estraga, chk, trecho, marca = CASOS[i]
    fn, extra = chk if isinstance(chk, tuple) else (chk, {})
    t = time.time()
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
        cfg = {"semente": 7, "processos": 2, "saida": tmp, "dias": 7, **extra}
        try:
            c = Copia(tmp)
            estraga(c)
            its = fn(c.r, cfg)
        except Exception as e:  # noqa: BLE001
            return nome, False, f"quebrou: {e!r}", time.time() - t
        achou = [x for x in its if trecho in x["nome"] and x["nivel"] in ("ERRO", "AVISO") and marca in " ".join([x["detalhe"], *x["lista"]])]
        nv = [x["detalhe"][:120] for x in its if x["nivel"] == "NAO_VERIFICADO"]
        return nome, bool(achou), (achou[0]["nivel"] if achou else f"NÃO PEGOU {nv or [x['nome'][:60] + '=' + x['nivel'] for x in its if trecho in x['nome']]}"), time.time() - t


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(um, [i for i, c in enumerate(CASOS) if SO.lower() in c[0].lower()]))
    for n, ok, d, t in res:
        print(f"{'PEGOU ' if ok else 'FALHOU'} {n} — {d} ({t:.0f}s)")
    print(f"\n{sum(r[1] for r in res)} de {len(res)} erros plantados foram pegos")
    sys.exit(0 if all(r[1] for r in res) else 1)
