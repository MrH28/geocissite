"""Gera e executa geocisnet.ipynb (tracker do cronograma + modulo 03 de QA).

Uso (na pasta geocis):  .venv\Scripts\python build_geocisnet_notebook.py
Ambiente: Python 3.14.3; nbformat 5.11.1; nbclient 0.11.0; ipykernel 7.4.0
"""
import sys
from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

nb.cells = [
md("""# GeoCiS: acompanhamento do site e controle de qualidade

Notebook que executa os dois componentes da pasta:

1. `geocis_tracker.py`: cronograma do site (43 atividades, 09 Dez 2026 a 11 Fev 2027).
2. `geocis_modulo03/geocis_qa`: verificações públicas do WordPress (testes unitários, links, sitemap, navegador).

As verificações de rede ficam desligadas por padrão (`RUN_NETWORK = False`). Ligue-as somente para o domínio autorizado."""),
code("""# Configuração: caminhos explícitos e versões
import sys, os, json, subprocess, platform
from pathlib import Path
from importlib.metadata import version

ROOT = Path.cwd()                       # pasta geocis
QA_DIR = ROOT / "geocis_modulo03"
TRACKER = ROOT / "geocis_tracker.py"
assert TRACKER.exists() and QA_DIR.exists(), "Execute o notebook a partir da pasta geocis"

print("Python", platform.python_version(), "|", sys.executable)
for pkg in ["requests", "beautifulsoup4", "pytest", "playwright"]:
    print(f"{pkg:15} {version(pkg)}")

ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}

def run(args, cwd=ROOT):
    \"\"\"Executa um comando e mostra a saída (stdout + stderr).\"\"\"
    p = subprocess.run(args, cwd=cwd, env=ENV, capture_output=True, text=True, encoding="utf-8")
    print(p.stdout, p.stderr, sep="")
    if p.returncode:
        print(f"[código de saída {p.returncode}]")"""),
md("## 1. Cronograma do site\n\nNa primeira execução, o tracker cria `geocis_projeto.json` com todas as atividades em `Pendente`. Este notebook só lê o arquivo e exporta CSV; para alterar status use `python geocis_tracker.py atualizar ID --status ...`."),
code("""run([sys.executable, str(TRACKER), "relatorio"])"""),
md("### Atividades da semana corrente"),
code("""from datetime import date, datetime
db = json.loads((ROOT / "geocis_projeto.json").read_text(encoding="utf-8"))
hoje = date.today()
d = lambda s: datetime.strptime(s, "%d/%m/%Y").date()
semana = next((t["semana"] for t in db if d(t["inicio"]) <= hoje <= d(t["fim"])), None)
print(f"Hoje: {hoje:%d/%m/%Y} -> semana {semana}")
if semana:
    run([sys.executable, str(TRACKER), "listar", "--semana", str(semana)])"""),
md("### Atividades atrasadas e distribuição por área"),
code("""from collections import Counter
atrasadas = [t for t in db if d(t["fim"]) < hoje and t["status"] != "Concluída"]
print(f"Atrasadas (prazo vencido e não concluídas): {len(atrasadas)} de {len(db)}")
for t in atrasadas:
    print(f'  {t["id"]:02d} | fim {t["fim"]} | {t["atividade"]}')
print()
for area, n in Counter(t["area"] for t in db).most_common():
    print(f"{area:22} {n:2d}")"""),
code("""run([sys.executable, str(TRACKER), "exportar", "--arquivo", "atividades_geocis.csv"])"""),
md("## 2. Módulo 03: controle de qualidade\n\n### Testes unitários (offline)"),
code("""run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider"], cwd=QA_DIR)"""),
md("### Extração de links em HTML de exemplo (offline)"),
code("""sys.path.insert(0, str(QA_DIR))
from geocis_qa.checks import normalize_base_url, extract_page_links, is_internal

base = normalize_base_url("geocis.esalq.usp.br")
html = '<a href="/equipe/">Equipe</a> <a href="https://www.esalq.usp.br/">ESALQ</a> <a href="mailto:x@y.org">mail</a>'
for link in extract_page_links(base, html, base):
    print("interno" if is_internal(link, base) else "externo", link)"""),
md("### Verificações de rede (desligadas por padrão)\n\nFazem requisições HTTP públicas, sem login. Ajuste `SITE_URL` para a URL real do novo site e mude `RUN_NETWORK` para `True`."),
code("""SITE_URL = "https://geocis.esalq.usp.br"   # confirmar a URL do novo WordPress
RUN_NETWORK = False
MAX_PAGES = 20

if RUN_NETWORK:
    cli = [sys.executable, "-m", "geocis_qa.cli", "--url", SITE_URL]
    run(cli + ["wordpress"], cwd=QA_DIR)
    run(cli + ["sitemap"], cwd=QA_DIR)
    run(cli + ["links", "--max-pages", str(MAX_PAGES)], cwd=QA_DIR)
else:
    print("RUN_NETWORK = False: verificações de rede não executadas.")"""),
md("### Teste de navegador com Playwright (desligado por padrão)\n\nRequer `python -m playwright install chromium` uma vez. Roda em subprocesso porque a API síncrona do Playwright não funciona dentro do loop assíncrono do Jupyter."),
code("""RUN_BROWSER = False

if RUN_BROWSER:
    script = (
        "from geocis_qa.browser_tests import run_browser_smoke\\n"
        f"for mobile in (False, True):\\n"
        f"    r, f = run_browser_smoke({SITE_URL!r}, browsers=('chromium',), mobile=mobile)\\n"
        "    print(r); print('Relatório:', f)\\n"
    )
    run([sys.executable, "-c", script], cwd=QA_DIR)
else:
    print("RUN_BROWSER = False: teste de navegador não executado.")"""),
]
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}

client = NotebookClient(nb, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}})
client.execute()
out = ROOT / "geocisnet.ipynb"
nbf.write(nb, out)
print("OK:", out)
