"""6. ROBÔS: os dados estão em dia? Algum robô falhou, parou ou foi desligado?"""
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from base import HUB, REPOS, Registro, dados, ler, pasta

ORG = "projetoquantocusta1-alt"
SEM_ROBO = {"isencao-fiscal"}                       # atualização manual
LIMITE = {"quanto-custa-devedores": 100, "quanto-custa-emendas": 9}            # dias; trimestral e semanal. Os outros: 4 dias


def _gh(caminho):
    p = subprocess.run(["gh", "api", f"repos/{ORG}/{caminho}"], capture_output=True, text=True, timeout=60)
    if p.returncode:
        raise RuntimeError(p.stderr.strip()[:160])
    return json.loads(p.stdout)


def rodar(raiz, _cfg):
    r = Registro("robôs")
    hoje, velhos, n = datetime.now(timezone.utc), [], 0
    for x in REPOS:
        if x in SEM_ROBO:
            continue
        d = dados(raiz, x)
        arq = d / ("totais_hub.json" if x == HUB else "estados.json" if x.endswith("estaduais") else "meta.json")
        t = arq.read_text("utf-8")
        ds = re.findall(r'"(?:gerado_em|atualizado_em)":\s*"(\d{4}-\d\d-\d\d)', t)
        if not ds:
            r.add("NAO_VERIFICADO", f"{x}: sem data de atualização", arq.name)
            continue
        n += 1
        dias = (hoje - datetime.fromisoformat(max(ds)).replace(tzinfo=timezone.utc)).days
        if dias > LIMITE.get(x, 4):
            velhos.append(f"{x}: {dias} dias")
    r.checar("Dados atualizados há pouco tempo", velhos, n)

    def um(x):
        w = _gh(f"{x}/actions/workflows?per_page=50")["workflows"]
        runs = _gh(f"{x}/actions/runs?per_page=60")["workflow_runs"]
        fora = [f"{x}: '{i['name']}' desligado ({i['state']})" for i in w if i["state"] != "active"]
        ult = {}
        for i in runs:
            if i["status"] == "completed" and i["conclusion"] != "cancelled":
                ult.setdefault(i["name"], i)
        falhou = [f"{x}: '{k}' {i['conclusion']} em {i['created_at'][:10]}" for k, i in ult.items() if i["conclusion"] not in ("success", "skipped")]
        return fora, falhou
    fora, falhou, erros = [], [], []
    with ThreadPoolExecutor(6) as ex:
        for x, f in [(x, ex.submit(um, x)) for x in REPOS if x not in SEM_ROBO]:
            try:
                a, b = f.result()
                fora += a
                falhou += b
            except Exception as e:  # noqa: BLE001
                erros.append(f"{x}: {e}")
    ok = len(REPOS) - len(SEM_ROBO) - len(erros)
    r.checar("Nenhum robô desligado", fora, ok)
    r.checar("Última execução de cada robô deu certo", falhou, ok)
    if erros:
        r.add("NAO_VERIFICADO", "Execuções que o GitHub não deixou ler", erros)
    # os sites já se auditam todo dia, mas o robô segue mesmo com 🔴: alguém precisa ler
    verm = []
    aud = [p for x in REPOS if pasta(raiz, x) and (p := pasta(raiz, x) / "AUDITORIA.md").exists()]
    for p in aud:
        if "TUDO BATE" not in p.read_text("utf-8"):
            verm.append(p.parent.name)
    r.checar("Relatórios diários (AUDITORIA.md) sem 🔴", verm, len(aud))
    st = []
    for x in REPOS:
        m = dados(raiz, x) / "meta.json"
        if m.exists():
            s = ler(m).get("status")
            st += [f"{x} {k}: {v}" for k, v in (s.items() if isinstance(s, dict) else []) if isinstance(v, str) and re.search(r"erro|falh|fora do ar", v, re.I)]
    st += [f"painel {k}: {v}" for k, v in (ler(dados(raiz, HUB) / "totais_hub.json").get("status") or {}).items() if v != "ok"]
    rodando = [x for x in st if "ainda rodando" in x]
    if rodando:
        r.add("AVISO", "Painel esperando robô que estava rodando (dispare o Mensageiro de novo)", rodando)
    st = [x for x in st if x not in rodando]
    r.checar("Nenhuma fonte com erro na última coleta", st, 1 + len(REPOS))
    return r.itens
