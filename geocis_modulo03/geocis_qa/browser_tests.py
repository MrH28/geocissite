from __future__ import annotations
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
                errors = []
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
