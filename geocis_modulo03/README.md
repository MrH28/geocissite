# Módulo 03 — Validação e Controle de Qualidade do site GeoCiS (WordPress)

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
python -m geocis_qa.cli --url https://SEU-DOMINIO wordpress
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
