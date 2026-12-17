from __future__ import annotations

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
