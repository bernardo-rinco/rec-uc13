# API de eventos

Aplicação para cadastro, consulta de eventos e venda de ingressos.

**Tecnologias:** Python, FastAPI e SQLite.

Projeto recebido para avaliação e manutenção na UC-13 — Técnico em Informática.

## Sumário

1. [Requisitos](#1-requisitos)
2. [Estrutura do projeto](#2-estrutura-do-projeto)
3. [Ambiente virtual](#3-ambiente-virtual)
4. [Instalação das dependências](#4-instalação-das-dependências)
5. [Configuração do banco de dados](#5-configuração-do-banco-de-dados)
6. [Execução da API](#6-execução-da-api)
7. [Rotas](#7-rotas)
8. [Exemplos de JSON e respostas](#8-exemplos-de-json-e-respostas)
9. [Respostas HTTP](#9-respostas-http)
10. [Procedimentos de teste](#10-procedimentos-de-teste)
11. [Problemas conhecidos](#11-problemas-conhecidos)
12. [Solução de problemas](#12-solução-de-problemas)

## 1. Requisitos

| Item | Versão |
|---|---|
| Python | **3.13** (testado com 3.13.18) |
| FastAPI | `>=0.110,<1.0` (testado com 0.165.1) |
| Uvicorn | `>=0.27,<1.0` (testado com 0.55.0) |
| SQLite | incluído no Python (módulo `sqlite3`) |

Os testes foram feitos em Linux. Os comandos para Windows são os equivalentes e devem ser conferidos na máquina de destino.

Instale o Python em <https://www.python.org/downloads/>. No Windows, marque a opção **Add python.exe to PATH**, se o instalador a oferecer. Para conferir a versão:

```bash
# Windows
py --version

# Linux / macOS
python3 --version
```

É necessário ter acesso à internet para instalar as dependências.

## 2. Estrutura do projeto

```text
.
├── app/
│   ├── __init__.py
│   ├── main.py          # rotas da API
│   ├── repositorio.py   # acesso ao banco SQLite
│   └── schemas.py       # validação dos dados recebidos
├── dados/               # criada na etapa 5 (não vem no projeto)
├── evidencias/
│   └── RELATORIO_TECNICO.md
├── .gitignore
├── README.md
└── requirements.txt
```

**Todos os comandos deste manual devem ser executados na pasta que contém o arquivo `requirements.txt`.** Extraia o `.zip` (ou clone o repositório), abra um terminal e entre nessa pasta:

```bash
cd rec_UC13-main
```

## 3. Ambiente virtual

O ambiente virtual isola as dependências deste projeto.

**Windows (PowerShell):**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Se o PowerShell bloquear a ativação, execute o comando abaixo (vale só para a janela atual) e ative novamente:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

**Windows (Prompt de Comando):**

```bat
py -m venv .venv
.venv\Scripts\activate.bat
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Com o ambiente ativo, o terminal mostra `(.venv)` no início da linha. Daqui em diante, use o comando `python`. Para sair do ambiente: `deactivate`.

## 4. Instalação das dependências

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Para conferir:

```bash
python -m pip show fastapi uvicorn
```

## 5. Configuração do banco de dados

A API usa um arquivo SQLite, por padrão em `dados/eventos.db`. Não é preciso instalar um servidor de banco de dados.

**A API não cria a pasta, o banco nem a tabela automaticamente.** Execute o comando abaixo (em uma única linha) antes da primeira execução. Ele funciona no Windows, Linux e macOS:

```bash
python -c "from app.repositorio import CAMINHO_BANCO as p, conectar; p.parent.mkdir(parents=True, exist_ok=True); c = conectar(); c.execute('CREATE TABLE IF NOT EXISTS eventos (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, capacidade INTEGER NOT NULL CHECK (capacidade > 0), ingressos_vendidos INTEGER NOT NULL DEFAULT 0)'); c.commit(); c.close(); print('Banco pronto em', p)"
```

Saída esperada: `Banco pronto em ...` seguido do caminho do arquivo. Executar novamente não apaga os dados.

### Estrutura da tabela `eventos`

| Coluna | Tipo | Regra |
|---|---|---|
| `id` | INTEGER | chave primária, gerada automaticamente |
| `nome` | TEXT | obrigatório |
| `capacidade` | INTEGER | obrigatório, maior que zero |
| `ingressos_vendidos` | INTEGER | obrigatório, inicia em 0 |

Essa estrutura foi definida a partir das consultas em `app/repositorio.py`, pois o projeto recebido não inclui script de criação. Se você já tem um `eventos.db` com essas colunas, basta copiá-lo para a pasta `dados/`.

### Usar outro arquivo de banco (opcional)

Defina a variável de ambiente `UC13_DB_PATH` antes de criar o banco e de iniciar a API. Ela vale apenas para o terminal atual.

```powershell
# Windows (PowerShell)
$env:UC13_DB_PATH = "dados/teste.db"
```

```bat
:: Windows (Prompt de Comando)
set UC13_DB_PATH=dados/teste.db
```

```bash
# Linux / macOS
export UC13_DB_PATH=dados/teste.db
```

Para voltar ao padrão, feche o terminal ou use `Remove-Item Env:UC13_DB_PATH` (PowerShell), `set UC13_DB_PATH=` (Prompt) ou `unset UC13_DB_PATH` (Linux/macOS).

### Como o acesso ao banco é realizado

O acesso fica concentrado em `app/repositorio.py` e usa o módulo `sqlite3`, que faz parte do Python. O projeto escreve o SQL diretamente, sem ORM.

```text
Cliente HTTP → main.py (rota) → repositorio.py (SQL) → dados/eventos.db
                    ↑
             schemas.py (valida o corpo das requisições POST)
```

1. **Localização:** `CAMINHO_BANCO` recebe o valor de `UC13_DB_PATH`; sem essa variável, usa `dados/eventos.db` na pasta do projeto.
2. **Conexão:** `conectar()` abre uma conexão e define `row_factory = sqlite3.Row`, o que permite acessar as colunas pelo nome e converter cada linha em dicionário (depois enviado como JSON).
3. **Consulta:** os valores são passados como parâmetros (`?`), e não concatenados no texto do SQL, o que protege contra injeção de SQL.
4. **Gravação:** `INSERT` e `UPDATE` são confirmados com `conexao.commit()`.
5. **Encerramento:** cada função fecha a conexão em um bloco `finally`, mesmo se ocorrer erro (`consultar_disponibilidade` faz isso por meio de `buscar_evento`).

Exemplo do próprio projeto:

```python
def buscar_evento(evento_id: int):
    conexao = conectar()
    try:
        linha = conexao.execute(
            "SELECT id, nome, capacidade, ingressos_vendidos FROM eventos WHERE id = ?",
            (evento_id,),
        ).fetchone()
        return dict(linha) if linha is not None else None
    finally:
        conexao.close()
```

| Função | Operação SQL | Usada pela rota |
|---|---|---|
| `listar_eventos` | `SELECT` | GET `/api/eventos` |
| `buscar_evento` | `SELECT` por `id` | GET `/api/eventos/{evento_id}` e venda de ingressos |
| `criar_evento` | `INSERT` | POST `/api/eventos` |
| `registrar_ingressos` | `UPDATE` e `SELECT` | POST `.../ingressos` |
| `consultar_disponibilidade` | `SELECT` (via `buscar_evento`) e cálculo das vagas | GET `.../disponibilidade` |
| `listar_mais_vendidos` | `SELECT` com `ORDER BY` e `LIMIT` | GET `/api/relatorios/mais-vendidos` |
| `cancelar_ingressos` | `UPDATE` e `SELECT` | POST `.../cancelamentos` |

### Consultar o banco diretamente

Na pasta do projeto, com o ambiente virtual ativo (e o mesmo `UC13_DB_PATH` usado pela API):

```bash
python -c "from app.repositorio import conectar; c = conectar(); print([dict(l) for l in c.execute('SELECT * FROM eventos')]); c.close()"
```

## 6. Execução da API

Com o ambiente virtual ativo e o banco criado:

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

| Endereço | Conteúdo |
|---|---|
| <http://127.0.0.1:8000/api/saude> | verificação de funcionamento |
| <http://127.0.0.1:8000/docs> | documentação interativa (Swagger UI) |
| <http://127.0.0.1:8000/redoc> | documentação alternativa (ReDoc) |

A raiz (`/`) não tem rota e responde 404. Para encerrar a API, pressione `Ctrl+C`. A opção `--reload` reinicia o servidor quando o código muda e serve para desenvolvimento.

Nas próximas execuções, basta entrar na pasta, ativar o ambiente virtual e rodar o comando acima.

## 7. Rotas

| Método | Rota | Descrição | Corpo | Sucesso | Erros |
|---|---|---|---|---|---|
| GET | `/api/saude` | Verifica se a API está no ar (não consulta o banco) | — | 200 | — |
| GET | `/api/eventos` | Lista os eventos, ordenados por `id` | — | 200 | — |
| GET | `/api/eventos/{evento_id}` | Consulta um evento | — | 200 | 404, 422 |
| POST | `/api/eventos` | Cadastra um evento | `nome`, `capacidade` | 201 | 422 |
| POST | `/api/eventos/{evento_id}/ingressos` | Registra a venda de ingressos | `quantidade` | 201 | 404, 409, 422 |
| GET | `/api/eventos/{evento_id}/disponibilidade` | Mostra as vagas disponíveis | — | 200 | 404, 422 |
| GET | `/api/relatorios/mais-vendidos` | Relatório com até 3 eventos (ver [problema conhecido](#11-problemas-conhecidos)) | — | 200 | — |
| POST | `/api/eventos/{evento_id}/cancelamentos` | Cancela ingressos vendidos | `quantidade` | 200 | 404, 422 |

### Validação dos campos

| Campo | Tipo | Regra |
|---|---|---|
| `nome` | texto | de 3 a 100 caracteres |
| `capacidade` | inteiro | maior que 0 |
| `quantidade` | inteiro | maior que 0 |
| `evento_id` (na URL) | inteiro | identificador do evento |

## 8. Exemplos de JSON e respostas

Requisições com corpo usam o cabeçalho `Content-Type: application/json`.

### GET `/api/saude` → 200

```json
{"status": "ok", "servico": "eventos"}
```

### POST `/api/eventos` → 201

Requisição:

```json
{"nome": "Feira de Tecnologia", "capacidade": 100}
```

Resposta:

```json
{"id": 1, "nome": "Feira de Tecnologia", "capacidade": 100, "ingressos_vendidos": 0}
```

### GET `/api/eventos` → 200

```json
[
  {"id": 1, "nome": "Feira de Tecnologia", "capacidade": 100, "ingressos_vendidos": 0}
]
```

Sem eventos cadastrados, a resposta é `[]`.

### GET `/api/eventos/1` → 200

```json
{"id": 1, "nome": "Feira de Tecnologia", "capacidade": 100, "ingressos_vendidos": 0}
```

### POST `/api/eventos/1/ingressos` → 201

Requisição:

```json
{"quantidade": 10}
```

Resposta:

```json
{"id": 1, "nome": "Feira de Tecnologia", "capacidade": 100, "ingressos_vendidos": 10}
```

### GET `/api/eventos/1/disponibilidade` → 200

```json
{"evento_id": 1, "nome": "Feira de Tecnologia", "capacidade": 100, "ingressos_vendidos": 10, "vagas_disponiveis": 90}
```

### POST `/api/eventos/1/cancelamentos` → 200

Requisição:

```json
{"quantidade": 3}
```

Resposta:

```json
{"id": 1, "nome": "Feira de Tecnologia", "capacidade": 100, "ingressos_vendidos": 7}
```

### GET `/api/relatorios/mais-vendidos` → 200

Exemplo com quatro eventos que venderam 7, 5, 2 e 0 ingressos (comportamento **atual**, em ordem crescente):

```json
[
  {"id": 4, "nome": "Palestra de Redes", "capacidade": 80, "ingressos_vendidos": 0},
  {"id": 3, "nome": "Oficina de Python", "capacidade": 30, "ingressos_vendidos": 2},
  {"id": 2, "nome": "Mostra de Robotica", "capacidade": 50, "ingressos_vendidos": 5}
]
```

### Erro: evento inexistente → 404

```json
{"detail": "Evento não encontrado"}
```

### Erro: dados inválidos → 422

Requisição para `POST /api/eventos`:

```json
{"nome": "AB", "capacidade": 0}
```

Resposta:

```json
{
  "detail": [
    {"type": "string_too_short", "loc": ["body", "nome"], "msg": "String should have at least 3 characters", "input": "AB", "ctx": {"min_length": 3}},
    {"type": "greater_than", "loc": ["body", "capacidade"], "msg": "Input should be greater than 0", "input": 0, "ctx": {"gt": 0}}
  ]
}
```

## 9. Respostas HTTP

| Código | Significado | Quando ocorre |
|---|---|---|
| 200 OK | Sucesso | consultas e cancelamentos |
| 201 Created | Registro criado | cadastro de evento e venda de ingressos |
| 404 Not Found | Não encontrado | evento ou rota inexistente |
| 405 Method Not Allowed | Método incorreto | por exemplo, `DELETE /api/eventos` |
| 409 Conflict | Conflito com o estado atual | venda maior que as vagas disponíveis: `{"detail": "Ingressos insuficientes"}` |
| 422 Unprocessable Content | Validação falhou | campo ausente, tipo errado ou valor fora da regra; `id` não numérico |
| 500 Internal Server Error | Erro no servidor | por exemplo, banco ou tabela não criados (ver etapa 5) |

## 10. Procedimentos de teste

Para não misturar dados de teste com os reais, defina `UC13_DB_PATH` como `dados/teste.db` (etapa 5), execute o comando de criação do banco e inicie a API no mesmo terminal. Use um banco de teste **novo**: se `dados/teste.db` já existir, apague-o antes.

### 10.1 Pelo navegador (qualquer sistema)

1. Abra <http://127.0.0.1:8000/docs>.
2. Clique na rota e depois em **Try it out**.
3. Preencha o `evento_id` e/ou o corpo JSON.
4. Clique em **Execute** e compare o código e a resposta com a tabela abaixo.

### 10.2 Roteiro de testes (na ordem)

| # | Requisição | Corpo | Resultado esperado |
|---|---|---|---|
| 1 | GET `/api/saude` | — | 200, `status` = `ok` |
| 2 | GET `/api/eventos` | — | 200, `[]` |
| 3 | POST `/api/eventos` | `{"nome": "Feira de Tecnologia", "capacidade": 100}` | 201, `id` = 1 |
| 4 | GET `/api/eventos/1` | — | 200, dados do evento |
| 5 | POST `/api/eventos/1/ingressos` | `{"quantidade": 10}` | 201, `ingressos_vendidos` = 10 |
| 6 | GET `/api/eventos/1/disponibilidade` | — | 200, `vagas_disponiveis` = 90 |
| 7 | POST `/api/eventos/1/cancelamentos` | `{"quantidade": 3}` | 200, `ingressos_vendidos` = 7 |
| 8 | GET `/api/relatorios/mais-vendidos` | — | 200, lista com o evento |
| 9 | GET `/api/eventos/999` | — | 404 |
| 10 | GET `/api/eventos/999/disponibilidade` | — | 404 |
| 11 | POST `/api/eventos/999/ingressos` | `{"quantidade": 1}` | 404 |
| 12 | POST `/api/eventos/999/cancelamentos` | `{"quantidade": 1}` | 404 |
| 13 | POST `/api/eventos` | `{"nome": "AB", "capacidade": 0}` | 422 |
| 14 | POST `/api/eventos/1/ingressos` | `{"quantidade": 0}` | 422 |
| 15 | GET `/api/eventos/abc` | — | 422 |
| 16 | POST `/api/eventos/1/ingressos` | `{"quantidade": 94}` | 409, restam apenas 93 vagas |

**Persistência:** encerre a API (`Ctrl+C`), inicie novamente no mesmo terminal e consulte `GET /api/eventos/1`. O resultado esperado é `ingressos_vendidos` = 7.

### 10.3 Pelo terminal

Deixe a API rodando e abra um segundo terminal.

**Linux / macOS (curl):** a opção `-i` mostra o código HTTP.

```bash
curl -i http://127.0.0.1:8000/api/saude

curl -i -X POST http://127.0.0.1:8000/api/eventos \
  -H "Content-Type: application/json" \
  -d '{"nome": "Feira de Tecnologia", "capacidade": 100}'

curl -i http://127.0.0.1:8000/api/eventos
curl -i http://127.0.0.1:8000/api/eventos/1

curl -i -X POST http://127.0.0.1:8000/api/eventos/1/ingressos \
  -H "Content-Type: application/json" -d '{"quantidade": 10}'

curl -i http://127.0.0.1:8000/api/eventos/1/disponibilidade

curl -i -X POST http://127.0.0.1:8000/api/eventos/1/cancelamentos \
  -H "Content-Type: application/json" -d '{"quantidade": 3}'

curl -i http://127.0.0.1:8000/api/relatorios/mais-vendidos
curl -i http://127.0.0.1:8000/api/eventos/999
```

**Windows (PowerShell):** em respostas 404 ou 422, o `Invoke-RestMethod` exibe uma mensagem de erro, o que é esperado nesses testes.

```powershell
$base = "http://127.0.0.1:8000/api"

Invoke-RestMethod "$base/saude"
Invoke-RestMethod "$base/eventos" -Method Post -ContentType "application/json" -Body '{"nome": "Feira de Tecnologia", "capacidade": 100}'
Invoke-RestMethod "$base/eventos"
Invoke-RestMethod "$base/eventos/1"
Invoke-RestMethod "$base/eventos/1/ingressos" -Method Post -ContentType "application/json" -Body '{"quantidade": 10}'
Invoke-RestMethod "$base/eventos/1/disponibilidade"
Invoke-RestMethod "$base/eventos/1/cancelamentos" -Method Post -ContentType "application/json" -Body '{"quantidade": 3}'
Invoke-RestMethod "$base/relatorios/mais-vendidos"
Invoke-RestMethod "$base/eventos/999"
```

### 10.4 Demonstração de um teste realizado: venda de ingressos

**Objetivo:** confirmar que a venda é registrada no banco e reduz as vagas disponíveis.
**Ambiente:** 04/12/2026, Linux, Python 3.13.18, banco de teste novo (`dados/teste.db`).

**Passo 1: cadastrar o evento** com `POST /api/eventos`

```json
{"nome": "Feira de Tecnologia", "capacidade": 100}
```

Resposta obtida, **HTTP 201**:

```json
{"id":1,"nome":"Feira de Tecnologia","capacidade":100,"ingressos_vendidos":0}
```

Consulta direta ao banco (comando da etapa 5):

```text
[{'id': 1, 'nome': 'Feira de Tecnologia', 'capacidade': 100, 'ingressos_vendidos': 0}]
```

**Passo 2: vender 10 ingressos** com `POST /api/eventos/1/ingressos`

```json
{"quantidade": 10}
```

Resposta obtida, **HTTP 201**:

```json
{"id":1,"nome":"Feira de Tecnologia","capacidade":100,"ingressos_vendidos":10}
```

Consulta direta ao banco:

```text
[{'id': 1, 'nome': 'Feira de Tecnologia', 'capacidade': 100, 'ingressos_vendidos': 10}]
```

**Passo 3: conferir a disponibilidade** com `GET /api/eventos/1/disponibilidade`

Resposta obtida, **HTTP 200**:

```json
{"evento_id":1,"nome":"Feira de Tecnologia","capacidade":100,"ingressos_vendidos":10,"vagas_disponiveis":90}
```

| Verificação | Esperado | Obtido | Situação |
|---|---|---|---|
| Ingressos vendidos no banco | 10 | 10 | aprovado |
| Vagas disponíveis | 100 - 10 = 90 | 90 | aprovado |

Este teste cobre uma venda dentro da capacidade. A venda acima das vagas disponíveis é recusada com 409 (teste 16 do roteiro).

## 11. Problemas conhecidos

Comportamentos reproduzidos nos testes da versão atual. A venda acima da capacidade foi corrigida; os itens abaixo continuam pendentes.

| Problema | Como reproduzir | Obtido | Esperado | Local |
|---|---|---|---|---|
| Cancelamento maior que o vendido | evento sem vendas; cancelar 5 | 200, -5 vendidos | recusar o cancelamento | `cancelar_ingressos` |
| Relatório "mais vendidos" invertido | cadastrar eventos com vendas diferentes | menos vendidos primeiro | mais vendidos primeiro | `listar_mais_vendidos` (`ORDER BY ... ASC`) |
| Nome só com espaços é aceito | cadastrar `{"nome": "   ", "capacidade": 1}` | 201 | 422 | `app/schemas.py` |

## 12. Solução de problemas

| Mensagem ou sintoma | Solução |
|---|---|
| `python`, `python3` ou `py` não reconhecido | instale o Python e reabra o terminal |
| `No module named 'fastapi'` ou `'uvicorn'` | ative o ambiente virtual e repita a etapa 4 |
| `No module named 'app'` | entre na pasta que contém `requirements.txt` |
| `unable to open database file` (erro 500) | a pasta do banco não existe; execute a etapa 5 |
| `no such table: eventos` (erro 500) | execute a etapa 5 com o mesmo `UC13_DB_PATH` usado pela API |
| Porta 8000 em uso | use `--port 8001` e ajuste os endereços |

## Verificação e manutenção

**Verificação (04/12/2026, Linux, Python 3.13.18):** foram testadas a instalação em ambiente virtual novo, a criação do banco, as oito rotas, as respostas 200, 201, 404, 409 e 422 e a persistência após reiniciar a API. Os defeitos encontrados estão na seção 11.

**Alterações realizadas:**

- complementação deste manual;
- correção da venda acima da capacidade: o `UPDATE` em `app/repositorio.py` só grava se houver vagas, e `app/main.py` responde 409 quando a venda é recusada. A correção não altera registros que já estejam acima da capacidade.
