# API Connect

API REST em Flask para gerenciamento de usuários, construída em camadas
desacopladas e com contrato de resposta determinístico: **toda** resposta —
de sucesso ou de falha — devolve exatamente as mesmas chaves de nível superior.

O objetivo do projeto é demonstrar, em código enxuto, a aplicação correta da
semântica HTTP: escolha de método, códigos de status, idempotência, cabeçalho
`Location` na criação e separação rígida de responsabilidades entre as camadas.

---

## Stack

| Item | Versão |
|---|---|
| Python | 3.11+ |
| Flask | 3.1.3 |
| Flask-CORS | 6.0.5 |
| python-dotenv | 1.2.3 |
| pytest | 9.1.1 |
| black / flake8 | 26.5.1 / 7.3.0 |

Persistência em arquivo JSON — sem banco de dados e sem dependências externas
de infraestrutura.

---

## Arquitetura

O fluxo de uma requisição atravessa quatro camadas, cada uma com uma única
responsabilidade e sem conhecimento das demais:

```
HTTP  ->  routes/        traduz protocolo (método, path, query, body) em chamada de função
      ->  controllers/   valida a carga, aplica regra de negócio, decide o status HTTP
      ->  data/          isola o acesso ao armazenamento (arquivo JSON)
      ->  utils/         monta o envelope padronizado da resposta
```

Dois middlewares globais envolvem esse fluxo:

- **`json_middleware`** — intercepta `POST`/`PUT`/`PATCH` antes do roteamento:
  devolve `415` quando o `Content-Type` não é `application/json` e `400` quando
  o corpo é JSON malformado.
- **`error_handler`** — garante que `404`, `405` e `500` gerados pelo próprio
  Flask também respeitem o envelope JSON, em vez de retornar HTML.

A troca do arquivo JSON por um banco relacional exige reescrever apenas
`data/repositorio.py`; nenhuma outra camada conhece o formato físico dos dados.

### Estrutura de pastas

```
api-connect/
├── app.py                        # factory create_app() e ponto de entrada
├── config.py                     # configuração por ambiente (dev/testing/prod)
├── routes/
│   └── usuarios_routes.py        # blueprint do recurso /api/usuarios
├── controllers/
│   └── usuarios_controller.py    # validação, regras e códigos de status
├── data/
│   ├── repositorio.py            # CRUD genérico sobre coleções JSON
│   └── usuarios.json             # coleção persistida (criada na 1ª execução)
├── middlewares/
│   ├── json_middleware.py        # parsing e validação do corpo JSON
│   └── error_handler.py          # handlers globais 404 / 405 / 500
├── utils/
│   └── respostas.py              # envelope { sucesso, dados, erros }
├── tests/
│   └── test_usuarios.py          # 14 testes de rota, validação e envelope
├── API-Connect.postman_collection.json
├── API-Connect-v2.postman_collection.json
└── requirements.txt
```

---

## Instalação

```bash
git clone https://github.com/BDSant/api-connect.git
cd api-connect

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux / macOS

pip install -r requirements.txt
```

Copie o arquivo de exemplo de variáveis de ambiente:

```bash
copy .env.example .env       # Windows
# cp .env.example .env       # Linux / macOS
```

## Execução

```bash
python app.py
```

```
API Connect em execucao em http://127.0.0.1:5000
```

Deixe o terminal aberto enquanto usa a API. Verificação rápida no navegador:
`http://127.0.0.1:5000/api/usuarios`.

### Variáveis de ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `FLASK_ENV` | `development` | Seleciona o perfil: `development`, `testing` ou `production` |
| `FLASK_DEBUG` | `0` | `1` ativa o reloader e o debugger do Flask |
| `PORT` | `5000` | Porta de escuta do servidor |

O arquivo `.env` é ignorado pelo Git; apenas `.env.example` é versionado.

---

## Endpoints

Base: `http://127.0.0.1:5000/api/usuarios`

| Método | Rota | Descrição | Status de sucesso | Falhas possíveis |
|---|---|---|---|---|
| `GET` | `/api/usuarios` | Lista a coleção | `200` | — |
| `GET` | `/api/usuarios?cargo=X` | Lista filtrada por cargo | `200` | — |
| `GET` | `/api/usuarios/<id>` | Recupera um usuário | `200` | `404` |
| `POST` | `/api/usuarios` | Cadastra um usuário | `201` + `Location` | `400`, `409`, `415` |
| `PUT` | `/api/usuarios/<id>` | Substitui integralmente | `200` | `400`, `404`, `409`, `415` |
| `PATCH` | `/api/usuarios/<id>` | Altera parcialmente | `200` | `400`, `404`, `409`, `415` |
| `DELETE` | `/api/usuarios/<id>` | Remove o usuário | `204` (sem corpo) | `404` |

Decisões de semântica adotadas:

- **Filtro sem resultado devolve `200` com array vazio**, não `404`: o endpoint
  existe mesmo quando nenhum registro satisfaz a consulta.
- **`POST` é dirigido à coleção**, pois o identificador é atribuído pelo servidor,
  e a resposta traz `Location` apontando para a URI criada.
- **`PUT` substitui por inteiro** — campos omitidos voltam ao valor padrão;
  **`PATCH` preserva** o que não foi enviado.
- **A existência do recurso é verificada antes da validação do corpo**: um corpo
  inválido enviado a um id inexistente responde `404`, não `400`.
- **`DELETE` distingue `204` de `404`** — responder `204` para um id inexistente
  informaria ao cliente que algo foi removido quando nada existia.

### Modelo de usuário

```json
{
  "id": 1,
  "nome": "Ana Ribeiro",
  "email": "ana@connect.dev",
  "cargo": "Analista"
}
```

Regras de validação aplicadas em `POST`, `PUT` e `PATCH`:

| Campo | Regra |
|---|---|
| `nome` | obrigatório; entre 3 e 80 caracteres |
| `email` | obrigatório; formato válido; único na coleção (case-insensitive) |
| `cargo` | opcional; assume `"Nao informado"` quando ausente |

O `id` é atribuído pelo servidor e nunca aceito do cliente. Os erros de
validação são **acumulados em uma única passagem**: o cliente recebe de uma só
vez tudo o que precisa corrigir, em vez de descobrir um problema por requisição.

---

## Contrato de resposta

Todas as respostas com corpo seguem o mesmo envelope, o que permite ao cliente
escrever um único tratamento genérico:

```json
{
  "sucesso": true,
  "dados": null,
  "erros": []
}
```

- `sucesso` — sempre presente;
- `dados` — o recurso, a coleção, ou `null` em caso de falha;
- `erros` — lista vazia no sucesso; no erro, itens no formato
  `{ "campo": string | null, "mensagem": string }`, permitindo ao front-end
  associar cada mensagem ao campo correspondente do formulário.

A única exceção é o `204 No Content`, que por especificação HTTP não possui corpo.

### Exemplos

Criação bem-sucedida:

```bash
curl -i -X POST http://127.0.0.1:5000/api/usuarios -H "Content-Type: application/json" -d "{\"nome\":\"Marina Lopes\",\"email\":\"marina@connect.dev\",\"cargo\":\"Product Owner\"}"
```

```http
HTTP/1.1 201 CREATED
Location: /api/usuarios/3
Content-Type: application/json
```

```json
{
  "sucesso": true,
  "dados": { "id": 3, "nome": "Marina Lopes", "email": "marina@connect.dev", "cargo": "Product Owner" },
  "erros": []
}
```

Falha de validação com múltiplos erros:

```json
{
  "sucesso": false,
  "dados": null,
  "erros": [
    { "campo": "nome",  "mensagem": "o nome deve ter entre 3 e 80 caracteres" },
    { "campo": "email", "mensagem": "formato de e-mail invalido" }
  ]
}
```

Conflito de e-mail já cadastrado devolve `409 Conflict`, e não `400`: a carga
está bem formada, mas colide com o estado atual do recurso.

---

## Persistência

Os registros ficam em `data/usuarios.json`. Na primeira execução, o arquivo é
materializado a partir da coleção-semente (`SEED`) definida em
`data/repositorio.py`, com dois usuários de exemplo. Um `threading.Lock` protege
as escritas contra corrupção em requisições concorrentes.

Novos identificadores usam `max(ids) + 1`, e não `len + 1` — este último faria o
contador regredir após a exclusão de um registro intermediário e colidir com um
id em uso. **Limitação conhecida:** excluído o registro de maior id, esse valor
volta a ser emitido na próxima inserção. Para o escopo atual isso é aceitável,
já que o id não é referenciado externamente; a solução definitiva é um contador
sequencial persistido (`AUTO_INCREMENT`) ou `uuid.uuid4()`.

Para restaurar o estado inicial, basta apagar `data/usuarios.json` — ele será
recriado a partir do SEED na próxima requisição.

---

## Testes

```bash
pytest -v
```

São 14 testes cobrindo listagem, filtro sem resultado, recuperação por id,
identificador não numérico, acúmulo de erros de validação, conflito de e-mail,
atualização e remoção de id inexistente, além da verificação de que o envelope
é idêntico em sucesso e em falha.

Os testes instanciam a aplicação pelo perfil de teste — `create_app("testing")` —
e usam o `test_client` do Flask, sem necessidade de subir o servidor.

### Qualidade de código

```bash
black .
flake8 .
```

---

## Coleções Postman

Dois arquivos prontos para importar, cada um com asserts na aba **Test Results**:

- `API-Connect.postman_collection.json` — 4 requisições: criação, falha de
  validação, listagem e busca por id inexistente;
- `API-Connect-v2.postman_collection.json` — conjunto alternativo, com dados
  distintos e uma requisição extra de limpeza (`DELETE` → `204`).

No Postman: **Import** → selecione o arquivo → execute as requisições na ordem
numerada, com o servidor rodando em `http://127.0.0.1:5000`.

O arquivo `evidencias.txt` reúne as respostas HTTP completas — cabeçalhos, corpo,
tempo e tamanho — dos cenários principais.

---

## Documentação complementar

`COMO-EXECUTAR.md` traz o passo a passo detalhado para Windows, incluindo tabela
de solução dos problemas mais comuns (porta ocupada, ambiente virtual não
ativado, Python fora do PATH).

---

## Limitações e próximos passos

- Armazenamento em arquivo JSON — adequado ao escopo atual, mas sem transações,
  índices ou concorrência entre processos distintos;
- Sem autenticação ou autorização;
- CORS liberado para qualquer origem (`CORS(app)`), o que deve ser restringido
  antes de qualquer implantação real;
- Servidor de desenvolvimento do Flask — em produção, usar um WSGI como Gunicorn
  ou Waitress.
