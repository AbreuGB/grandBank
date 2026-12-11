# GrandBank Consultas

Projeto de estudo em Python que simula consultas a um banco de dados fictício. Faço
perguntas em linguagem natural e a API da OpenAI gera SQL para consultar um
banco MySQL/TiDB. A aplicação apresenta duas opções: uma interface Streamlit e
um agente executado pelo terminal.

> Os registros do GrandBank são fictícios. Nunca publique senhas, certificados
> ou chaves de API.

## Funcionalidades

- Inicializo a biblioteca com `Faker("pt_BR")` e uso chamadas como
  `fake.name()`, `fake.email()`, `fake.city()` e `fake.date_this_year()` para
  gerar dados fictícios em português. Insiro esses dados nas tabelas para
  testar consultas e relacionamentos sem usar informações reais. CPF, idade e
  valores são sorteados separadamente pelo módulo `random`.
- Consulto clientes, endereços, pagamentos, movimentações, investimentos e
  empréstimos.
- Envio a pergunta e o esquema real das tabelas à API da OpenAI para gerar SQL.
- Uso o Streamlit para ver a pergunta, o SQL gerado e os resultados em tabela.
- Uso o terminal para enviar perguntas e ver os resultados retornados.
- Confiro consultas e resultados no DBeaver e acompanho métricas de uso da API.

## Demonstração

### Interface Streamlit

**Tela principal (home) do Streamlit**
![Tela principal do GrandBank Consultas](docs/imagens/streamlitHome.png)

**Tela inicial e configurações**
![Tela inicial e configurações](docs/imagens/streamlit.PNG)

**Pergunta sobre clientes**
![Pergunta e consulta de clientes](docs/imagens/Rstreamlit1.png)

**Resultado da consulta**
![Resultado da consulta de clientes](docs/imagens/Rstreamlit2.png)

**Pergunta sobre pagamentos em São Paulo**
![Pergunta sobre pagamentos em São Paulo](docs/imagens/Rstreamlit3.png)

**SQL gerado para a pergunta**
![SQL gerado para os pagamentos em São Paulo](docs/imagens/Rstreamlit3.1.png)

**Pagamentos e clientes encontrados**
![Pagamentos e nomes dos clientes retornados](docs/imagens/Rstreamlit3.2.png)

### Agente no terminal

**Terminal aguardando uma pergunta**
![Terminal aguardando uma pergunta](docs/imagens/RterminalQuestion.png)

**Contagem de clientes em São Paulo**
![Contagem de clientes em São Paulo](docs/imagens/RterminalQuestion1.png)

**Nomes retornados**
![Nomes de clientes retornados](docs/imagens/RterminalQuestion2.1.png)

**Terminal pronto para outra pergunta**
![Terminal aguardando outra pergunta](docs/imagens/RterminalQuestion2.png)

### DBeaver e métricas OpenAI

As consultas do DBeaver mostram cinco clientes distintos em São Paulo. Esse
valor é uma contagem de clientes, não a quantidade nem a soma dos pagamentos.

**Consulta**
![Consulta de clientes em São Paulo no DBeaver](docs/imagens/RDbeaverQuery1.png)

**Resultado: cinco clientes**
![Resultado da consulta no DBeaver](docs/imagens/RDbeaverQuery2.png)

As métricas abaixo são capturas do período selecionado no painel da OpenAI.

**Disponibilidade do serviço**
![Disponibilidade do serviço OpenAI](docs/imagens/openAI-KPIs.PNG)

**Uso e solicitações**
![Uso e métricas da API OpenAI](docs/imagens/RopenAI-KPIs1.png)

## Meu banco fictício

Eu criei o GrandBank como um banco fictício para praticar consultas e
relacionamentos entre dados financeiros. No meu modelo:

- **Clientes:** guardo nome, CPF fictício, e-mail e idade.
- **Endereços:** relaciono o endereço e o estado ao cliente.
- **Pagamentos:** registro valor e data de pagamento.
- **Movimentações:** registro operações como depósito, saque e transferência.
- **Investimentos:** registro modalidade, valor e data.
- **Empréstimos:** registro valor e data do empréstimo.

Relaciono as tabelas pelo `cliente_id`. Uso Faker para gerar os dados de
demonstração; o script cria as tabelas quando necessário, garante pelo menos
100 clientes e pode acrescentar lotes de até 100, até o limite de 500.
Consultas `SELECT` apenas leem os dados; para gerar registros, executo o script
de criação de tabelas e dados.

## Estrutura do projeto

```text
agentes/                  interfaces Streamlit e terminal
banco_de_dados/
  config/conexao.py       conexão MySQL/TiDB e TLS
  scripts/create_table.py tabelas e dados fictícios
protocolos/prompt.json    instruções para gerar SQL
docs/imagens/             imagens desta documentação
.streamlit/               tema da interface
.vscode/                  configurações opcionais de execução no VS Code
requirements.txt          dependências Python
```

**Preciso subir `.vscode` no GitHub?** Não. O projeto funciona sem essa pasta.
`.vscode/launch.json` é útil se eu quiser compartilhar os atalhos de F5 para
executar a interface, o agente de terminal e o gerador de dados. Não coloque
credenciais nessa pasta; mantenha o `.env` local e privado.

## Configuração e execução

Desenvolvido com Python 3.11.9. Na raiz do projeto, instalo as dependências:

```powershell
python -m pip install -r requirements.txt
```

Configure um `.env` local com as credenciais do banco (`host`, `user`,
`password`, `database`, `port`), o caminho do certificado TLS (`DB_SSL_CA`) e,
se desejar, a chave `OPENAI_API_KEY`. O certificado precisa estar disponível no
computador. Não envie o `.env` ao GitHub.

No VS Code, selecione a configuração **Executar Streamlit**, **Executar agente
SQL** ou **Criar tabelas e gerar dados** e pressione F5. Também posso executar
pela raiz no terminal:

```powershell
python -m streamlit run agentes\streamlit_agent.py
python -m agentes.terminal_agent
python -m banco_de_dados.scripts.create_table
```

O último comando cria tabelas e insere dados. O F5 executa a configuração
selecionada; **Debug Python File** não inicia o servidor Streamlit.

## Desafios e cuidados que enfrentei

- **Execução e imports:** precisei escolher o perfil correto no F5 e configurar
  `cwd` e `PYTHONPATH` para o Streamlit encontrar `banco_de_dados`.
  **Melhoria:** adicionar um teste rápido de inicialização para detectar erros
  de configuração antes de executar a aplicação.
- **Conexão e credenciais:** o app recebe os dados do TiDB/MySQL e lê o
  certificado TLS por `DB_SSL_CA`; mantenho esses segredos fora do GitHub.
  **Melhoria:** oferecer configuração centralizada por ambiente/Streamlit
  Secrets, além dos campos da barra lateral.
- **Dados e resultados:** `create_table.py` insere até 100 clientes por execução
  e para no limite de 500. No teste de São Paulo, diferenciei cinco clientes
  contados por `COUNT(DISTINCT cliente_id)` de cinco linhas de pagamentos.
  **Melhoria:** indicar na
  interface quando o resultado é uma lista, uma contagem ou uma soma (`SUM`).
- **SQL e API:** reviso o SQL porque o prompt não garante segurança; o
  Streamlit verifica apenas se começa com `SELECT`, e o terminal não faz essa
  validação. **Melhoria:** compartilhar uma validação de consulta somente
  leitura entre os dois agentes e usar credenciais read-only.
