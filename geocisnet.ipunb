from pathlib import Path
import textwrap, zipfile, py_compile, os

root = Path("/mnt/data/geocis_modulo03")
(root / "geocis_qa").mkdir(parents=True, exist_ok=True)
(root / "tests").mkdir(exist_ok=True)

files = {}

files["geocis_qa/__init__.py"] = '''"""Ferramentas de validação do site GeoCiS em WordPress."""\n__version__ = "1.0.0"\n'''

files["geocis_qa/checks.py"] = r'''from __future__ import annotations

from dataclasses import dataclass, asdict
from urllib.parse import urljoin, urlparse, urldefrag
from xml.etree import ElementTree
from typing import Iterable
import requests
from bs4 import BeautifulSoup

USER_AGENT = "GeoCiS-QA/1.0 (site quality checks)"

@dataclass
class CheckResult:
    url: str
    status: str
    status_code: int | None = None
    detail: str = ""

    def to_dict(self):
        return asdict(self)


def normalize_base_url(url: str) -> str:
    url = url.strip()
    if not url:
        raise ValueError("Informe a URL do site.")
    if not urlparse(url).scheme:
        url = "https://" + url
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"URL inválida: {url}")
    return url.rstrip("/") + "/"


def is_internal(url: str, base_url: str) -> bool:
    return urlparse(url).netloc.lower() == urlparse(base_url).netloc.lower()


def get_sitemap_urls(base_url: str, timeout: int = 15) -> tuple[list[str], str]:
    """Tenta sitemap_index.xml e sitemap.xml; retorna URLs e mensagem."""
    candidates = [
        urljoin(base_url, "wp-sitemap.xml"),
        urljoin(base_url, "sitemap_index.xml"),
        urljoin(base_url, "sitemap.xml"),
    ]
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    for sitemap_url in candidates:
        try:
            response = session.get(sitemap_url, timeout=timeout)
            if response.status_code != 200:
                continue
            root = ElementTree.fromstring(response.content)
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            locs = [node.text.strip() for node in root.findall(".//sm:loc", ns) if node.text]
            # Sitemap index: recursively read child sitemaps (limited to same host).
            urls: list[str] = []
            for loc in locs:
                if loc.lower().endswith(".xml") and is_internal(loc, base_url):
                    try:
                        child = session.get(loc, timeout=timeout)
                        if child.status_code == 200:
                            child_root = ElementTree.fromstring(child.content)
                            urls.extend(
                                n.text.strip() for n in child_root.findall(".//sm:loc", ns)
                                if n.text and is_internal(n.text.strip(), base_url)
                            )
                    except (requests.RequestException, ElementTree.ParseError):
                        pass
                else:
                    urls.append(loc)
            if not urls:
                urls = [loc for loc in locs if is_internal(loc, base_url)]
            return sorted(set(urls)), f"Sitemap encontrado: {sitemap_url}"
        except (requests.RequestException, ElementTree.ParseError):
            continue
    return [], "Nenhum sitemap padrão encontrado; informe páginas manualmente ou verifique o plugin de SEO."


def discover_wordpress(base_url: str, timeout: int = 15) -> list[CheckResult]:
    """Verifica endpoints públicos comuns; não autentica nem altera o WordPress."""
    endpoints = {
        "Página inicial": base_url,
        "REST API": urljoin(base_url, "wp-json/"),
        "Feed RSS": urljoin(base_url, "feed/"),
        "Sitemap WordPress": urljoin(base_url, "wp-sitemap.xml"),
        "Login administrativo": urljoin(base_url, "wp-login.php"),
    }
    results = []
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    for label, url in endpoints.items():
        try:
            r = session.get(url, timeout=timeout, allow_redirects=True)
            ok = 200 <= r.status_code < 400
            results.append(CheckResult(url, "OK" if ok else "ATENÇÃO", r.status_code, label))
        except requests.RequestException as exc:
            results.append(CheckResult(url, "ERRO", None, f"{label}: {exc}"))
    return results


def extract_page_links(page_url: str, html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    found = set()
    for tag in soup.find_all("a", href=True):
        href = tag.get("href", "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        absolute = urldefrag(urljoin(page_url, href))[0]
        parsed = urlparse(absolute)
        if parsed.scheme in {"http", "https"}:
            found.add(absolute)
    return sorted(found)


def check_links(base_url: str, pages: Iterable[str] | None = None,
                timeout: int = 15, max_pages: int = 100) -> tuple[list[CheckResult], list[str]]:
    """Analisa links encontrados nas páginas. Limita páginas para evitar carga excessiva."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    if pages is None:
        pages, _ = get_sitemap_urls(base_url, timeout)
    page_list = list(dict.fromkeys(pages))[:max_pages]
    if not page_list:
        page_list = [base_url]

    links_to_check: set[str] = set()
    page_errors: list[str] = []
    for page in page_list:
        if not is_internal(page, base_url):
            continue
        try:
            response = session.get(page, timeout=timeout)
            if response.status_code >= 400:
                page_errors.append(f"Página {page}: HTTP {response.status_code}")
                continue
            links_to_check.update(extract_page_links(page, response.text, base_url))
        except requests.RequestException as exc:
            page_errors.append(f"Falha ao abrir {page}: {exc}")

    results = []
    for link in sorted(links_to_check):
        try:
            r = session.head(link, timeout=timeout, allow_redirects=True)
            # Alguns servidores bloqueiam HEAD; repetir com GET.
            if r.status_code in {403, 405, 501}:
                r = session.get(link, timeout=timeout, allow_redirects=True, stream=True)
            ok = 200 <= r.status_code < 400
            results.append(CheckResult(link, "OK" if ok else "LINK COM PROBLEMA",
                                       r.status_code, "Interno" if is_internal(link, base_url) else "Externo"))
        except requests.RequestException as exc:
            results.append(CheckResult(link, "ERRO DE CONEXÃO", None, str(exc)))
    return results, page_errors
'''

files["geocis_qa/browser_tests.py"] = r'''from __future__ import annotations
from pathlib import Path
from playwright.sync_api import sync_playwright

def run_browser_smoke(base_url: str, browsers=("chromium",), mobile=False,
                      max_pages=10, output_dir="relatorios"):
    """Abre páginas e registra erros JS, falhas de rede e título ausente."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    report = []
    with sync_playwright() as p:
        for browser_name in browsers:
            browser_type = getattr(p, browser_name)
            browser = browser_type.launch()
            device = p.devices["iPhone 13"] if mobile else None
            context = browser.new_context(**(device if device else {}))
            page = context.new_page()
            for url in [base_url]:
                errors = []yes
                page.on("pageerror", lambda exc: errors.append(f"JavaScript: {exc}"))
                page.on("console", lambda msg: errors.append(f"Console: {msg.text}") if msg.type == "error" else None)
                try:
                    response = page.goto(url, wait_until="domcontentloaded", timeout=30000)
                    title = page.title()
                    report.append({
                        "navegador": browser_name,
                        "modo": "mobile" if mobile else "desktop",
                        "url": url,
                        "http": response.status if response else None,
                        "titulo": title,
                        "titulo_presente": bool(title.strip()),
                        "erros": errors,
                    })
                    # Percurso básico de teclado: verifica se existem elementos focáveis.
                    focusable = page.locator(
                        'a[href], button, input, select, textarea, [tabindex]:not([tabindex="-1"])'
                    ).count()
                    report[-1]["elementos_focaveis"] = focusable
                    if focusable == 0:
                        report[-1]["erros"].append("Nenhum elemento focável detectado na página inicial.")
                except Exception as exc:
                    report.append({
                        "navegador": browser_name, "modo": "mobile" if mobile else "desktop",
                        "url": url, "http": None, "titulo": "", "titulo_presente": False,
                        "elementos_focaveis": 0, "erros": [str(exc)]
                    })
            context.close()
            browser.close()
    import json
    target = out / f"browser_{'mobile' if mobile else 'desktop'}.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report, target
'''

files["geocis_qa/cli.py"] = r'''from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
from .checks import normalize_base_url, discover_wordpress, get_sitemap_urls, check_links

def save_csv(results, path):
    fields = ["url", "status", "status_code", "detail"]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for result in results:
            writer.writerow(result.to_dict())

def main():
    parser = argparse.ArgumentParser(description="GeoCiS WordPress QA — validação do site")
    parser.add_argument("--url", required=True, help="URL pública do WordPress, ex.: https://geocis.esalq.usp.br")
    parser.add_argument("--timeout", type=int, default=15)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("wordpress", help="Verifica página inicial, REST API, RSS, sitemap e login")
    sub.add_parser("sitemap", help="Lista URLs encontradas no sitemap")
    links = sub.add_parser("links", help="Verifica links internos e externos")
    links.add_argument("--max-pages", type=int, default=100)
    links.add_argument("--output", default="relatorios/links.csv")
    args = parser.parse_args()
    base = normalize_base_url(args.url)

    if args.command == "wordpress":
        results = discover_wordpress(base, args.timeout)
        for r in results:
            print(f"{r.status:18} HTTP {r.status_code!s:4} {r.detail}: {r.url}")
        Path("relatorios").mkdir(exist_ok=True)
        save_csv(results, "relatorios/wordpress.csv")
        print("Relatório: relatorios/wordpress.csv")
    elif args.command == "sitemap":
        urls, message = get_sitemap_urls(base, args.timeout)
        print(message)
        for u in urls:
            print(u)
        print(f"Total de URLs: {len(urls)}")
        Path("relatorios").mkdir(exist_ok=True)
        Path("relatorios/sitemap.txt").write_text("\n".join(urls), encoding="utf-8")
    elif args.command == "links":
        results, page_errors = check_links(base, timeout=args.timeout, max_pages=args.max_pages)
        for r in results:
            print(f"{r.status:20} HTTP {r.status_code!s:4} {r.url}")
        for err in page_errors:
            print("PÁGINA:", err)
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        save_csv(results, args.output)
        print(f"Links verificados: {len(results)} | Problemas: {sum(r.status != 'OK' for r in results)}")
        print(f"Relatório: {args.output}")

if __name__ == "__main__":
    main()
'''

files["tests/test_checks.py"] = r'''from geocis_qa.checks import normalize_base_url, is_internal, extract_page_links

def test_normalize_base_url_adds_https_and_slash():
    assert normalize_base_url("example.org") == "https://example.org/"

def test_normalize_base_url_rejects_invalid():
    try:
        normalize_base_url("ftp://example.org")
    except ValueError:
        assert True
    else:
        assert False

def test_is_internal_uses_hostname():
    assert is_internal("https://example.org/page", "https://example.org/")
    assert not is_internal("https://other.org/page", "https://example.org/")

def test_extract_page_links_resolves_relative_and_ignores_mailto():
    html = """
    <a href="/sobre/">Sobre</a>
    <a href="https://external.org/info">Externo</a>
    <a href="mailto:contato@example.org">E-mail</a>
    <a href="#top">Topo</a>
    """
    links = extract_page_links("https://example.org/", html, "https://example.org/")
    assert "https://example.org/sobre/" in links
    assert "https://external.org/info" in links
    assert len(links) == 2
'''

files["requirements.txt"] = '''requests>=2.32,<3
beautifulsoup4>=4.12,<5
pytest>=8,<9
playwright>=1.50,<2
'''

files["README.md"] = r'''# Módulo 03 — Validação e Controle de Qualidade do site GeoCiS (WordPress)

Este módulo verifica aspectos públicos do site sem fazer login, editar conteúdo ou alterar configurações.

## Requisitos
- Python 3.10+
- Acesso à internet
- URL pública do novo site GeoCiS
- Playwright apenas para testes de navegador

## Instalação — Windows PowerShell
Abra o terminal na pasta do projeto:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install chromium
```

Para testar em Firefox e WebKit também:

```powershell
python -m playwright install firefox webkit
```

## Instalação — Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install chromium
```

## 1. Verificar a instalação WordPress

Substitua pela URL real do site:

```bash
python -m geocis_qa.cli --url https://SEU-SITE- GEOCIS wordpress
```

Exemplo sem espaço no endereço:

```bash
python -m geocis_qa.cli --url https://geocis.esalq.usp.br wordpress
```

Verifica página inicial, endpoint REST API (`/wp-json/`), feed RSS, sitemap e página de login. Um endpoint bloqueado pode ser uma configuração intencional; não significa automaticamente que o WordPress está quebrado.

## 2. Descobrir páginas pelo sitemap

```bash
python -m geocis_qa.cli --url https://SEU-DOMINIO sitemap
```

O WordPress pode publicar `wp-sitemap.xml`; plugins de SEO podem usar `sitemap_index.xml` ou `sitemap.xml`.

## 3. Verificar links quebrados

```bash
python -m geocis_qa.cli --url https://SEU-DOMINIO links
```

Limitar a 40 páginas:

```bash
python -m geocis_qa.cli --url https://SEU-DOMINIO links --max-pages 40
```

Definir tempo limite e nome do relatório:

```bash
python -m geocis_qa.cli --url https://SEU-DOMINIO --timeout 20 links --max-pages 80 --output relatorios/links_rodada1.csv
```

Os relatórios são gravados na pasta `relatorios/`.

## 4. Testes automatizados

Executar os testes unitários locais:

```bash
pytest -v
```

## 5. Testes de navegador com Playwright

Crie `executar_browser.py` na pasta principal com:

```python
from geocis_qa.browser_tests import run_browser_smoke

URL = "https://SEU-DOMINIO"

# Chromium em desktop
resultado, arquivo = run_browser_smoke(URL, browsers=("chromium",), mobile=False)
print(resultado)
print("Relatório:", arquivo)

# Chromium em emulação de celular
resultado, arquivo = run_browser_smoke(URL, browsers=("chromium",), mobile=True)
print(resultado)
print("Relatório:", arquivo)

# Depois de instalar Firefox e WebKit:
resultado, arquivo = run_browser_smoke(
    URL, browsers=("chromium", "firefox", "webkit"), mobile=False
)
print(resultado)
print("Relatório:", arquivo)
```

Execute:

```bash
python executar_browser.py
```

Playwright usa Chromium, Firefox e WebKit. WebKit é uma aproximação do motor usado pelo Safari, não substitui um teste em iPhone/iPad reais.

## 6. Checklist manual obrigatório

- [ ] Celular Android real: menus, textos, imagens e formulários.
- [ ] iPhone real, se disponível.
- [ ] Tablet em orientação vertical e horizontal.
- [ ] Chrome, Firefox e Safari (ou WebKit como teste complementar).
- [ ] Navegar usando Tab, Shift+Tab, Enter, Espaço e Esc.
- [ ] Verificar foco visível e ordem lógica do teclado.
- [ ] Conferir contraste, textos alternativos e títulos das páginas.
- [ ] Verificar banner/consentimento de cookies e política aprovada pela SIESALQ.
- [ ] Conferir links, créditos e autorizações das fotografias.
- [ ] Registrar URL, data, navegador, evidência e resultado de cada falha.

## Limitações e segurança

- Execute os testes apenas no site para o qual a equipe tem autorização.
- O verificador faz requisições HTTP públicas; use limite moderado de páginas e não rode em loop.
- Alguns servidores bloqueiam `HEAD`, bots ou endpoints. O código tenta `GET` em alguns casos, mas resultados precisam de revisão humana.
- Links externos podem bloquear automação ou exigir autenticação.
- O teste de teclado automatizado apenas detecta elementos focáveis; não comprova acessibilidade.
- O teste de navegador desta versão abre a página inicial. Para testar páginas internas, use a lista de URLs exportada pelo sitemap numa próxima evolução.
- O módulo não faz login, não publica, não apaga e não modifica o WordPress.
- Não armazene senhas, tokens ou chaves no código.
'''

for name, content in files.items():
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

# fix accidental space in README placeholder for clarity
p = root / "README.md"
s = p.read_text(encoding="utf-8").replace("https://SEU-SITE- GEOCIS wordpress", "https://SEU-DOMINIO wordpress")
p.write_text(s, encoding="utf-8")

# Compile all Python files for syntax verification
for path in root.rglob("*.py"):
    py_compile.compile(str(path), doraise=True)

zip_path = Path("/mnt/data/GeoCiS_Modulo03_WordPress_QA.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for path in root.rglob("*"):
        if path.is_file() and "__pycache__" not in str(path):
            z.write(path, path.relative_to(root.parent))
print(f"Projeto criado e arquivos Python compilados. ZIP: {zip_path}")

 
