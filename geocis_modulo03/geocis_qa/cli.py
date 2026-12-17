from __future__ import annotations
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
