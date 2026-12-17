#!/usr/bin/env python3
"""Gera site/index.html: painel estático do projeto do site GeoCiS.

Fontes de dados (caminhos relativos a esta pasta):
  - geocis_projeto.json             estado das atividades (criado por geocis_tracker.py)
  - geocis_modulo03/tests           testes unitários, executados com pytest na geração
  - geocis_modulo03/relatorios/*.csv relatórios de links/WordPress, se existirem

Uso:  .venv\\Scripts\\python build_site.py
Ambiente testado: Python 3.14.3, pytest 8.4.2. Sem outras dependências.
"""
from __future__ import annotations

import csv
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QA_DIR = ROOT / "geocis_modulo03"
OUT = ROOT / "site" / "index.html"
DONE = "Concluída"

# A página é pública (GitHub Pages): nomes de pessoas viram funções.
# O tracker mantém os nomes reais; a troca acontece só na geração da página.
PUBLIC_NAMES = [
    ("ao Prof. Raul", "à coordenação"),
    ("com o Prof. Demattê", "com a coordenação"),
    ("links do Saturin", "links da equipe"),
]
NAME_PATTERN = re.compile(r"\b(?:Prof(?:a|essora|essor)?\.?)\s+[A-ZÀ-Ú][\wÀ-ú]+")


def anonymize(text: str) -> str:
    for old, new in PUBLIC_NAMES:
        text = text.replace(old, new)
    return NAME_PATTERN.sub("coordenação", text)  # rede de segurança para nomes novos


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def d(s: str) -> date:
    return datetime.strptime(s, "%d/%m/%Y").date()


def load_tasks() -> list[dict]:
    """Lê o JSON do tracker; se não existir, deixa o próprio tracker criá-lo."""
    db = ROOT / "geocis_projeto.json"
    if not db.exists():
        subprocess.run([sys.executable, str(ROOT / "geocis_tracker.py"), "listar"],
                       cwd=ROOT, capture_output=True, check=True)
    tasks = json.loads(db.read_text(encoding="utf-8"))
    for t in tasks:
        t["atividade"] = anonymize(t["atividade"])
    return tasks


def run_unit_tests() -> dict:
    """Executa pytest e lê o resultado em JUnit XML."""
    with tempfile.TemporaryDirectory() as tmp:
        xml_path = Path(tmp) / "junit.xml"
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                        f"--junitxml={xml_path}"], cwd=QA_DIR, capture_output=True,
                       env={**os.environ, "PYTHONUTF8": "1"})
        if not xml_path.exists():
            return {"ok": False, "cases": [], "error": "pytest não gerou resultado"}
        root = ET.parse(xml_path).getroot()
    cases = []
    for tc in root.iter("testcase"):
        failed = tc.find("failure") is not None or tc.find("error") is not None
        cases.append({"name": tc.get("name"), "passed": not failed,
                      "time": float(tc.get("time", 0))})
    return {"ok": all(c["passed"] for c in cases), "cases": cases, "error": ""}


def load_qa_reports() -> list[dict]:
    """Resume os CSVs que o módulo 03 grava em relatorios/ (se já foram gerados)."""
    out = []
    for path in sorted((QA_DIR / "relatorios").glob("*.csv")):
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        problems = [r for r in rows if r.get("status") != "OK"]
        out.append({"file": path.name, "total": len(rows), "problems": problems,
                    "date": datetime.fromtimestamp(path.stat().st_mtime).date()})
    return out


def week_rows(tasks, today):
    rows = []
    for w in sorted({t["semana"] for t in tasks}):
        g = [t for t in tasks if t["semana"] == w]
        done = sum(t["status"] == DONE for t in g)
        start, end = d(g[0]["inicio"]), d(g[0]["fim"])
        if done == len(g):
            state = ("ok", "Concluída")
        elif end < today:
            state = ("late", "Atrasada")
        elif start <= today <= end:
            state = ("now", "Semana atual")
        else:
            state = ("", "")
        rows.append({"week": w, "start": start, "end": end, "done": done,
                     "total": len(g), "state": state})
    return rows


def render(tasks, tests, reports, today) -> str:
    total = len(tasks)
    done = sum(t["status"] == DONE for t in tasks)
    late = [t for t in tasks if d(t["fim"]) < today and t["status"] != DONE]
    weeks = week_rows(tasks, today)
    current = next((w["week"] for w in weeks if w["start"] <= today <= w["end"]), None)
    pct = done / total * 100 if total else 0
    final = max(d(t["fim"]) for t in tasks)
    days_left = (final - today).days

    # Linhas do gráfico de progresso semanal (uma barra por semana).
    week_html = []
    for w in weeks:
        p = w["done"] / w["total"] * 100
        cls, label = w["state"]
        tip = f'Semana {w["week"]}: {w["done"]} de {w["total"]} concluídas ({p:.0f}%)'
        badge = f'<span class="badge {cls}">{"&#9888; " if cls == "late" else ""}{label}</span>' if label else ""
        week_html.append(f"""
      <tr class="{cls}" title="{esc(tip)}">
        <th scope="row">S{w["week"]:02d}</th>
        <td class="dates">{w["start"]:%d/%m} a {w["end"]:%d/%m/%Y}</td>
        <td class="bar"><div class="track" role="img" aria-label="{esc(tip)}"><div class="fill" style="width:{p:.1f}%"></div></div></td>
        <td class="num">{w["done"]}/{w["total"]}</td>
        <td>{badge}</td>
      </tr>""")

    late_html = "".join(
        f'<li><span class="due">{esc(t["fim"])}</span> {esc(t["atividade"])} '
        f'<span class="area">{esc(t["area"])}</span></li>' for t in late
    ) or "<li>Nenhuma atividade atrasada.</li>"

    cur_html = "".join(
        f'<li>{esc(t["atividade"])} <span class="area">{esc(t["area"])}</span></li>'
        for t in tasks if t["semana"] == current and t["status"] != DONE
    ) or "<li>Sem atividades pendentes nesta semana.</li>"

    areas = Counter(t["area"] for t in tasks)
    area_done = Counter(t["area"] for t in tasks if t["status"] == DONE)
    area_html = "".join(
        f'<tr><td>{esc(a)}</td><td class="num">{area_done[a]}</td><td class="num">{n}</td></tr>'
        for a, n in areas.most_common()
    )

    passed = sum(c["passed"] for c in tests["cases"])
    test_html = "".join(
        f'<tr><td><code>{esc(c["name"])}</code></td>'
        f'<td>{"<span class=\'badge ok\'>&#10003; passou</span>" if c["passed"] else "<span class=\'badge late\'>&#10007; falhou</span>"}</td>'
        f'<td class="num">{c["time"]:.3f}</td></tr>' for c in tests["cases"]
    ) or f'<tr><td colspan="3">{esc(tests["error"])}</td></tr>'

    if reports:
        rep_html = "".join(
            f'<tr><td><code>{esc(r["file"])}</code></td><td>{r["date"]:%d/%m/%Y}</td>'
            f'<td class="num">{r["total"]}</td><td class="num">{len(r["problems"])}</td></tr>'
            for r in reports)
        rep_block = f"""<table><thead><tr><th>Relatório</th><th>Data</th><th class="num">Itens</th><th class="num">Problemas</th></tr></thead><tbody>{rep_html}</tbody></table>"""
    else:
        rep_block = """<p class="note">As verificações de rede (WordPress, sitemap, links) ainda não foram executadas.
        Rode <code>python -m geocis_qa.cli --url URL_DO_SITE links</code> em <code>geocis_modulo03</code>
        e gere esta página de novo; os CSVs de <code>relatorios/</code> aparecem aqui.</p>"""

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Site GeoCiS: acompanhamento do projeto</title>
<style>
  :root {{
    color-scheme: light;
    --surface: #ffffff; --surface-2: #f5f5f4; --rule: #e2e2e0;
    --text: #191919; --text-2: #5f5f5f;
    --fill: #257de0; --track: #cce3fd;
    --ok: #006c10; --late: #b42324; --now: #1757ac;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      color-scheme: dark;
      --surface: #191919; --surface-2: #222221; --rule: #383838;
      --text: #efefef; --text-2: #a3a3a3;
      --fill: #338ced; --track: #1c3554;
      --ok: #3fc456; --late: #f07474; --now: #84b9f3;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--surface); color: var(--text);
         font: 16px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }}
  main {{ max-width: 960px; margin: 0 auto; padding: 40px 24px 64px; }}
  h1 {{ font-size: 1.75rem; margin: 0 0 4px; letter-spacing: -0.01em; }}
  h2 {{ font-size: 1.15rem; margin: 48px 0 12px; padding-bottom: 6px; border-bottom: 1px solid var(--rule); }}
  .lede {{ color: var(--text-2); margin: 0; }}
  .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
           gap: 1px; background: var(--rule); border: 1px solid var(--rule); margin-top: 28px; }}
  .stat {{ background: var(--surface); padding: 16px 18px; }}
  .stat .v {{ font-size: 2rem; font-weight: 600; font-variant-numeric: tabular-nums; line-height: 1.1; }}
  .stat .l {{ color: var(--text-2); font-size: 0.875rem; }}
  .stat.late .v {{ color: var(--late); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.9375rem; }}
  th, td {{ text-align: left; padding: 7px 8px; border-bottom: 1px solid var(--rule); vertical-align: middle; }}
  thead th {{ color: var(--text-2); font-weight: 500; font-size: 0.8125rem; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .dates {{ color: var(--text-2); white-space: nowrap; font-variant-numeric: tabular-nums; }}
  td.bar {{ width: 42%; }}
  .track {{ height: 10px; border-radius: 5px; background: var(--track); overflow: hidden; }}
  .fill {{ height: 100%; background: var(--fill); border-radius: 5px; min-width: 0; }}
  tr.now th, tr.now td {{ background: var(--surface-2); }}
  tr[title]:hover td, tr[title]:hover th {{ background: var(--surface-2); }}
  .badge {{ font-size: 0.8125rem; white-space: nowrap; font-weight: 500; }}
  .badge.late {{ color: var(--late); }} .badge.ok {{ color: var(--ok); }} .badge.now {{ color: var(--now); }}
  .cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 32px; }}
  @media (max-width: 720px) {{ .cols {{ grid-template-columns: 1fr; }} .dates {{ display: none; }} td.bar {{ width: 38%; }} }}
  ul.tasks {{ list-style: none; margin: 0; padding: 0; }}
  ul.tasks li {{ padding: 8px 0; border-bottom: 1px solid var(--rule); }}
  .due {{ color: var(--late); font-variant-numeric: tabular-nums; margin-right: 6px; font-weight: 500; }}
  .area {{ display: block; color: var(--text-2); font-size: 0.8125rem; }}
  td code {{ overflow-wrap: anywhere; }}
  code {{ font-size: 0.85em; background: var(--surface-2); padding: 1px 4px; border-radius: 3px; }}
  .note {{ color: var(--text-2); }}
  footer {{ margin-top: 56px; color: var(--text-2); font-size: 0.8125rem; border-top: 1px solid var(--rule); padding-top: 12px; }}
</style>
</head>
<body>
<main>
  <h1>Site GeoCiS: acompanhamento do projeto</h1>
  <p class="lede">Cronograma de {d(tasks[0]["inicio"]):%d/%m/%Y} a {final:%d/%m/%Y} &middot; situação em {today:%d/%m/%Y}</p>

  <section class="stats" aria-label="Resumo">
    <div class="stat"><div class="v">{pct:.0f}%</div><div class="l">{done} de {total} atividades concluídas</div></div>
    <div class="stat late"><div class="v">{len(late)}</div><div class="l">atividades com prazo vencido</div></div>
    <div class="stat"><div class="v">{current or "–"}</div><div class="l">semana atual (de {len(weeks)})</div></div>
    <div class="stat"><div class="v">{max(days_left, 0)}</div><div class="l">dias até o lançamento</div></div>
  </section>

  <h2>Progresso por semana</h2>
  <table>
    <thead><tr><th>Semana</th><th class="dates">Período</th><th>Progresso</th><th class="num">Feitas</th><th>Situação</th></tr></thead>
    <tbody>{"".join(week_html)}
    </tbody>
  </table>

  <div class="cols">
    <section>
      <h2>Atrasadas ({len(late)})</h2>
      <ul class="tasks">{late_html}</ul>
    </section>
    <section>
      <h2>Semana atual{f" (S{current:02d})" if current else ""}</h2>
      <ul class="tasks">{cur_html}</ul>
    </section>
  </div>

  <h2>Atividades por área</h2>
  <table>
    <thead><tr><th>Área</th><th class="num">Concluídas</th><th class="num">Total</th></tr></thead>
    <tbody>{area_html}</tbody>
  </table>

  <h2>Controle de qualidade do site (módulo 03)</h2>
  <p>Testes unitários: <strong>{passed} de {len(tests["cases"])}</strong> passaram.</p>
  <table>
    <thead><tr><th>Teste</th><th>Resultado</th><th class="num">Tempo (s)</th></tr></thead>
    <tbody>{test_html}</tbody>
  </table>
  <h3 style="font-size:1rem;margin:28px 0 8px">Verificações no site publicado</h3>
  {rep_block}

  <footer>
    Gerado em {datetime.now():%d/%m/%Y %H:%M} (horário de Brasília) por <code>build_site.py</code>
    a partir de <code>geocis_projeto.json</code> e de <code>geocis_modulo03</code>.
    Para atualizar: <code>python geocis_tracker.py atualizar ID --status Concluída</code> e depois <code>python build_site.py</code>.
  </footer>
</main>
</body>
</html>
"""


def main():
    today = date.today()
    tasks = load_tasks()
    tests = run_unit_tests()
    reports = load_qa_reports()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(tasks, tests, reports, today), encoding="utf-8")
    print(f"Página gerada: {OUT}")


if __name__ == "__main__":
    main()
