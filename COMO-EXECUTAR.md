# Como executar a API Connect (Windows)

## 1. Extrair o projeto

Descompacte `api-connect.zip` em uma pasta de sua preferência, por exemplo
`C:\Users\<seu-usuario>\source\api-connect`.

## 2. Abrir o terminal na pasta do projeto

No Explorador de Arquivos, entre na pasta `api-connect`, clique na barra de
endereço, digite `cmd` e pressione Enter. O terminal abrirá já dentro da pasta.

## 3. Criar e ativar o ambiente virtual

```
python -m venv venv
venv\Scripts\activate
```

O prompt passa a exibir `(venv)` no início da linha. Se o Windows reclamar que
`python` não foi encontrado, use `py -m venv venv`.

## 4. Instalar as dependências

```
pip install -r requirements.txt
```

## 5. Executar o servidor

```
python app.py
```

A saída esperada é:

```
API Connect em execucao em http://127.0.0.1:5000
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
Press CTRL+C to quit
```

**Deixe esta janela aberta.** Enquanto ela estiver rodando, a API responde; ao
fechá-la ou pressionar CTRL+C, o servidor para e o Postman passará a acusar
"Could not send request".

## 6. Testar no Postman

Com o servidor rodando, abra o Postman em paralelo:

1. **Import** → selecione `API-Connect.postman_collection.json`
2. Execute as requisições na ordem 1 → 2 → 3 → 4
3. Em cada uma, confira a aba **Test Results** (os asserts aparecem em verde)

Endereço base: `http://127.0.0.1:5000`

## Verificação rápida sem o Postman

Com o servidor rodando, abra o navegador em:

```
http://127.0.0.1:5000/api/usuarios
```

Se aparecer o JSON com a lista de usuários, a API está no ar.

## Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| `Could not send request` no Postman | servidor parado | volte ao terminal e rode `python app.py` |
| `Address already in use` / porta ocupada | outra instância rodando | feche o outro terminal, ou altere `PORT` no arquivo `.env` |
| `ModuleNotFoundError: No module named 'flask'` | ambiente virtual não ativado | rode `venv\Scripts\activate` antes de `python app.py` |
| `'python' não é reconhecido` | Python fora do PATH | use `py` no lugar de `python`, ou reinstale marcando "Add Python to PATH" |
