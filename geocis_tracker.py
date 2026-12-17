#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GeoCiS Website Project Tracker
Cronograma: 09/12/2026 a 11/02/2027
Python 3.10+ | Sem dependências externas
"""
from __future__ import annotations
import argparse
import csv
import json
from datetime import date, datetime
from pathlib import Path

DB = Path("geocis_projeto.json")

TASKS = [
    (1,"09/12/2026","15/12/2026","Testar o site em celular","Testes"),
    (1,"09/12/2026","15/12/2026","Testar o site em tablet","Testes"),
    (1,"09/12/2026","15/12/2026","Testar em três navegadores","Testes"),
    (1,"09/12/2026","15/12/2026","Testar navegação exclusivamente pelo teclado","Acessibilidade"),
    (1,"09/12/2026","15/12/2026","Solicitar à SIESALQ resposta sobre cookies e revisão da política","Pendência externa"),
    (1,"09/12/2026","15/12/2026","Solicitar ao Prof. Raul decisão sobre o escopo da versão em inglês","Pendência externa"),
    (2,"16/12/2026","20/12/2026","Solicitar tema de pesquisa e ORCID dos 23 integrantes","Equipe"),
    (2,"16/12/2026","20/12/2026","Solicitar endereços de GOSSATS, WorldSpecS e CaBral","Links"),
    (2,"16/12/2026","20/12/2026","Solicitar endereços dos oito serviços do Laboratório","Links"),
    (2,"16/12/2026","20/12/2026","Preparar rascunho do plano de divulgação","Comunicação"),
    (3,"21/12/2026","27/12/2026","Cobrar respostas pendentes","Equipe"),
    (3,"21/12/2026","27/12/2026","Preencher a aba Pesquisas","Conteúdo"),
    (3,"21/12/2026","27/12/2026","Registrar os créditos das fotografias","Direitos de imagem"),
    (4,"28/12/2026","03/01/2027","Completar tema de pesquisa e ORCID de cada integrante","Equipe"),
    (4,"28/12/2026","03/01/2027","Obter fotos dos sete integrantes que faltam","Equipe"),
    (4,"28/12/2026","03/01/2027","Obter autorização de uso de imagem dos integrantes","Direitos de imagem"),
    (5,"04/01/2027","10/01/2027","Completar cadastro dos 36 ex-membros: nome, período, título e destino","Conteúdo"),
    (5,"04/01/2027","10/01/2027","Solicitar ao Prof. Raul validação do calendário do blog","Aprovação"),
    (6,"11/01/2027","17/01/2027","Definir regras do blog","Blog"),
    (6,"11/01/2027","17/01/2027","Definir rodízio de autores do blog","Blog"),
    (6,"11/01/2027","17/01/2027","Preparar e publicar o primeiro post","Blog"),
    (6,"11/01/2027","17/01/2027","Criar página com os links do Saturin","Site"),
    (6,"11/01/2027","17/01/2027","Inserir os endereços que estavam faltando","Links"),
    (7,"18/01/2027","24/01/2027","Preparar ficha das sete plataformas","Plataformas e Dados"),
    (7,"18/01/2027","24/01/2027","Implementar subpáginas no rodapé, acessíveis por seta","Navegação"),
    (7,"18/01/2027","24/01/2027","Resolver pendências de parcerias com o Prof. Demattê","Pendência externa"),
    (7,"18/01/2027","24/01/2027","Inserir logos do Imperial e do ICAR","Identidade visual"),
    (7,"18/01/2027","24/01/2027","Atualizar informação de +305 artigos","Conteúdo"),
    (8,"25/01/2027","31/01/2027","Criar uma página para cada projeto","Projetos"),
    (8,"25/01/2027","31/01/2027","Preparar página de Infraestrutura e Laboratório","Site"),
    (8,"25/01/2027","31/01/2027","Definir com a SIESALQ como atualizar os números de Publicações","Pendência externa"),
    (9,"01/02/2027","07/02/2027","Concluir migração do Wix","Migração"),
    (9,"01/02/2027","07/02/2027","Combinar desligamento do Wix e redirecionamentos","Migração"),
    (9,"01/02/2027","07/02/2027","Reorganizar menu em quatro blocos","Navegação"),
    (9,"01/02/2027","07/02/2027","Preparar e publicar o segundo post","Blog"),
    (9,"01/02/2027","07/02/2027","Preparar seção Eventos","Conteúdo"),
    (9,"01/02/2027","07/02/2027","Preparar seção Cursos","Conteúdo"),
    (9,"01/02/2027","07/02/2027","Preparar seção Galeria","Conteúdo"),
    (9,"01/02/2027","07/02/2027","Preparar seção Prêmios","Conteúdo"),
    (10,"08/02/2027","11/02/2027","Executar checklist de lançamento com 15 itens","Lançamento"),
    (10,"08/02/2027","11/02/2027","Alcançar meta de oito conteúdos publicados","Conteúdo"),
    (10,"08/02/2027","11/02/2027","Preparar relatório final e indicadores do PUB","Relatório"),
    (10,"08/02/2027","11/02/2027","Definir rotina trimestral de manutenção","Manutenção"),
]

def parse_date(s: str) -> date:
    return datetime.strptime(s, "%d/%m/%Y").date()

def load_db():
    if not DB.exists():
        tasks = []
        for i, (week, start, end, title, area) in enumerate(TASKS, 1):
            tasks.append({
                "id": i, "semana": week, "inicio": start, "fim": end,
                "atividade": title, "area": area, "status": "Pendente",
                "responsavel": "", "observacoes": "", "concluida_em": ""
            })
        save_db(tasks)
        return tasks
    return json.loads(DB.read_text(encoding="utf-8"))

def save_db(tasks):
    DB.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")

def status_icon(status):
    return {"Pendente":"[ ]", "Em andamento":"[~]", "Concluída":"[x]", "Bloqueada":"[!]"} .get(status, "[ ]")

def cmd_list(args):
    tasks = load_db()
    for t in tasks:
        if args.semana and t["semana"] != args.semana:
            continue
        if args.status and t["status"] != args.status:
            continue
        print(f'{t["id"]:02d} {status_icon(t["status"])} S{t["semana"]:02d} | {t["inicio"]}–{t["fim"]} | {t["atividade"]}')
        if args.detalhes and (t["responsavel"] or t["observacoes"]):
            print(f'    Responsável: {t["responsavel"] or "não definido"} | Observações: {t["observacoes"]}')

def cmd_update(args):
    tasks = load_db()
    task = next((t for t in tasks if t["id"] == args.id), None)
    if not task:
        raise SystemExit(f"Atividade ID {args.id} não encontrada.")
    if args.status:
        task["status"] = args.status
        task["concluida_em"] = date.today().isoformat() if args.status == "Concluída" else ""
    if args.responsavel is not None:
        task["responsavel"] = args.responsavel
    if args.obs is not None:
        task["observacoes"] = args.obs
    save_db(tasks)
    print(f'Atividade {task["id"]} atualizada: {task["atividade"]} — {task["status"]}')

def cmd_report(args):
    tasks = load_db()
    total = len(tasks)
    done = sum(t["status"] == "Concluída" for t in tasks)
    ongoing = sum(t["status"] == "Em andamento" for t in tasks)
    blocked = sum(t["status"] == "Bloqueada" for t in tasks)
    pct = (done / total * 100) if total else 0
    print("\nRELATÓRIO DE ACOMPANHAMENTO — PROJETO DO SITE GeoCiS")
    print(f"Gerado em: {date.today():%d/%m/%Y}")
    print(f"Total: {total} | Concluídas: {done} | Em andamento: {ongoing} | Bloqueadas: {blocked}")
    print(f"Progresso geral: {pct:.1f}%")
    for week in range(1, 11):
        group = [t for t in tasks if t["semana"] == week]
        if not group: continue
        gd = sum(t["status"] == "Concluída" for t in group)
        print(f"Semana {week:02d}: {gd}/{len(group)} concluídas")
        for t in group:
            if t["status"] != "Concluída":
                print(f'  - {status_icon(t["status"])} {t["atividade"]} ({t["fim"]})')
    print("\nAtenção: tarefas dependentes de terceiros podem sofrer atrasos.")
    print("A versão em inglês só deve entrar no escopo se houver decisão na semana 1;")
    print("se o escopo for amplo, o próprio plano prevê execução após 11/02/2027.")

def cmd_export(args):
    tasks = load_db()
    fields = ["id","semana","inicio","fim","atividade","area","status","responsavel","observacoes","concluida_em"]
    with open(args.arquivo, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(tasks)
    print(f"Arquivo exportado: {args.arquivo}")

def main():
    p = argparse.ArgumentParser(
        description="Acompanhamento do cronograma do site GeoCiS (dez/2026–fev/2027)"
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    li = sub.add_parser("listar", help="Listar atividades")
    li.add_argument("--semana", type=int, help="Filtrar por semana (1 a 10)")
    li.add_argument("--status", choices=["Pendente","Em andamento","Concluída","Bloqueada"])
    li.add_argument("--detalhes", action="store_true")
    li.set_defaults(func=cmd_list)
    up = sub.add_parser("atualizar", help="Atualizar uma atividade pelo ID")
    up.add_argument("id", type=int)
    up.add_argument("--status", choices=["Pendente","Em andamento","Concluída","Bloqueada"])
    up.add_argument("--responsavel")
    up.add_argument("--obs")
    up.set_defaults(func=cmd_update)
    re = sub.add_parser("relatorio", help="Gerar resumo geral e por semana")
    re.set_defaults(func=cmd_report)
    ex = sub.add_parser("exportar", help="Exportar atividades para CSV")
    ex.add_argument("--arquivo", default="atividades_geocis.csv")
    ex.set_defaults(func=cmd_export)
    args = p.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
