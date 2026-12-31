"""7. CÓDIGO: testes, sintaxe e os padrões que já causaram erro aqui."""
import ast
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from base import AUXILIARES, HUB, REPOS, UFS, Registro, pasta


def _falta_em_erro(arv, rel):
    """'except ...: x = {"falta": ...}': erro de consulta virando acusação."""
    out = []
    for n in ast.walk(arv):
        if isinstance(n, ast.ExceptHandler):
            for m in ast.walk(n):
                if isinstance(m, ast.Dict) and any(isinstance(k, ast.Constant) and k.value == "falta" for k in m.keys):
                    out.append(f"{rel}:{n.lineno}")
    return out


def _conjuntos(o):
    """Todo "Dataset" dos dados para o Google, inclusive os citados dentro de outro (isPartOf)."""
    if isinstance(o, dict):
        if "Dataset" in str(o.get("@type")):
            yield o
        for v in o.values():
            yield from _conjuntos(v)
    elif isinstance(o, list):
        for v in o:
            yield from _conjuntos(v)


def dados_para_o_google(ps):
    """O Search Console recusa conjunto de dados sem descrição (50 a 5.000 letras) e avisa sem licença ou autor."""
    ruins, n = [], 0
    for x, p in ps.items():
        for f in ([p / "index.html", *p.glob("*/index.html")] if x == HUB else p.glob("docs/*.html")):
            if not f.exists():
                continue
            for bloco in re.findall(r'<script type="application/ld\+json">(.*?)</script>', f.read_text("utf-8"), re.S):
                try:
                    achados = list(_conjuntos(json.loads(bloco)))
                except ValueError:
                    ruins.append(f"{x}/{f.name}: ilegível")
                    continue
                n += len(achados)
                ruins += [f"{x}/{f.relative_to(p)}: {d.get('name')}" for d in achados
                          if not (d.get("name") and d.get("license") and d.get("creator") and 50 <= len(d.get("description") or "") <= 5000)]
    return ruins, n


def rodar(raiz, _cfg):
    r = Registro("código")
    ps = {x: pasta(raiz, x) for x in [*REPOS, *AUXILIARES] if pasta(raiz, x)}

    def testes(x):
        alvo = "robo" if x == HUB else "tests"
        if not list((ps[x] / alvo).glob("test_*.py")):
            return x, None, ""
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", alvo], cwd=ps[x], capture_output=True, text=True)
        return x, p.returncode, (p.stdout + p.stderr).strip().splitlines()[-1:]
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(testes, ps))
    mod = [x for x, c, s in res if c and "No module" in str(s)]
    if mod:
        r.add("NAO_VERIFICADO", "Testes que não rodaram por falta de biblioteca (pip install -r requirements.txt)", mod)
    r.checar("Testes automáticos passam", [f"{x}: {s}" for x, c, s in res if c and x not in mod], sum(c is not None for _, c, _ in res) - len(mod))
    st = [x for x, c, _ in res if c is None and x not in AUXILIARES]
    if st:
        r.add("AVISO", "Sites sem nenhum teste", st)

    ruins, n, suspeitos = [], 0, []
    for x, p in ps.items():
        for f in p.rglob("*.py"):
            if ".git/" in str(f):
                continue
            n += 1
            try:
                suspeitos += _falta_em_erro(ast.parse(f.read_text("utf-8")), f"{x}/{f.relative_to(p)}")
            except SyntaxError as e:
                ruins.append(f"{f}: {e}")
    js = [f for x, p in ps.items() for f in (p if x == HUB else p / "docs").rglob("*.js") if not {"vendor", "dados", ".git", "node_modules"} & set(f.parts)]
    with ThreadPoolExecutor(4) as ex:
        ruins += [str(f) for f, c in zip(js, ex.map(lambda f: subprocess.run(["node", "--check", str(f)], capture_output=True).returncode, js)) if c]
    r.checar("Python e JavaScript sem erro de sintaxe", ruins, n + len(js))
    r.checar("Erro de consulta não vira 'não entregou'", suspeitos, n)

    base = ps["quanto-custa-municipios-ba"]
    dif = [f"{u}: {a}" for u in UFS for a in ("atualizar.py", "coletor/siconfi.py", "coletor/http.py") if (ps[f"quanto-custa-municipios-{u.lower()}"] / a).read_bytes() != (base / a).read_bytes()]
    r.checar("Os 25 robôs estaduais são idênticos (correção chegou a todos)", dif, len(UFS) * 3)
    uf = lambda p: re.sub(r"const CFG = \{.*?\n\};?", "", (p / "docs/uf.js").read_text("utf-8"), count=1, flags=re.S)
    r.checar("As telas dos 25 estados são idênticas fora do bloco do estado", [u for u in UFS if uf(ps[f"quanto-custa-municipios-{u.lower()}"]) != uf(base)], len(UFS), "AVISO")
    # quem publica nome de fornecedor precisa do mascarador (São Paulo e incentivos ficaram sem)
    sem = [x for x, p in ps.items() if x not in AUXILIARES and any((p / "coletor").rglob("*.py")) and re.search(r"fornecedor", " ".join(f.read_text("utf-8") for f in (p / "coletor").glob("*.py")), re.I)
           and not any("privacidade" in f.read_text("utf-8") for f in [*p.glob("*.py"), *(p / "coletor").glob("*.py")])]
    r.checar("Todo robô que grava fornecedor usa o mascarador de CPF", sem, len(ps))
    velho = [f"{x}/{f.relative_to(p)}" for x, p in ps.items() for f in [*(p if x == HUB else p / "docs").glob("*.html"), *(p if x == HUB else p / "docs").glob("*.js")] if "Sociedade do Progresso" in f.read_text("utf-8", "ignore")]
    # sem .nojekyll o GitHub Pages não publica arquivo que começa com "_": some do site, mas existe na cópia local
    some = []
    for p in ps.values():
        w = p / "docs" if (p / "docs").is_dir() else p
        if (w / "index.html").exists() and not (w / ".nojekyll").exists():
            some += [f"{p.name}/{f.relative_to(w)}" for f in w.rglob("_*") if ".git" not in f.parts and "__pycache__" not in f.parts]
    r.checar("Nenhum arquivo do site é ignorado pelo GitHub Pages (nome com _ sem .nojekyll)", some, len(ps))
    r.checar("Dados para o Google: todo conjunto tem descrição, licença e autor", *dados_para_o_google(ps))
    r.checar("Nenhuma página com a assinatura antiga do projeto", velho, len(ps))
    siconfi = [p for x, p in ps.items() if re.search(r"municipios-..$", x)]
    r.checar("Robôs estaduais pedem também o relatório simplificado", [p.name for p in siconfi if "Simplificado" not in (p / "coletor/siconfi.py").read_text("utf-8")], len(siconfi))
    return r.itens
