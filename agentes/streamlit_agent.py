# Importa o Streamlit para montar a página/frontend e receber os dados digitados pelo usuário.
import streamlit as st
# Importa o conector para tratar os erros e executar consultas MySQL/TiDB.
import mysql.connector
# Importa a biblioteca usada para enviar solicitações à API da OpenAI.
import openai
# Importa recursos do sistema operacional, usados para ler variáveis de ambiente.
import os
# Importa a função para carregar as variáveis do arquivo .env.
from dotenv import load_dotenv
# Importa recursos para ler e converter dados no formato JSON.
import json
from pathlib import Path

# Usa a conexão centralizada do projeto, que carrega as configurações e o TLS do .env.
from banco_de_dados.config.conexao import get_connection

# Rodar com F5 ou run "Python Debugger: debugger unsing the launch.json configuration" para que o VS Code carregue as variáveis de ambiente do .env antes de executar o script.
# Carrega variáveis de ambiente do arquivo .env.
load_dotenv()

# Guarda o caminho do prompt a partir da raiz do projeto, independentemente do diretório de execução.
PROMPT_PATH = Path(__file__).resolve().parent.parent / "protocolos" / "prompt.json"

# Configuração inicial
# Título e o ícone da página do Streamlit.
st.set_page_config(page_title="grandBank Consultas", page_icon="🏛️")

# Personaliza os st.text_input da página e da barra lateral, pois o tema não colore esses campos individualmente.
st.markdown(
    """
    <style>
    /* Fundo branco e texto escuro mantêm contraste nos campos. */
    [data-testid="stTextInput"] input {
        background-color: #FFFFFF !important;
        color: #1F1F1F !important;
    }
    /* Deixa as dicas dos campos legíveis sobre o fundo branco. */
    [data-testid="stTextInput"] input::placeholder {
        color: #555555 !important;
        opacity: 1;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Mostra o título principal dentro da página.
st.title("🏛️ grandBank Consultas")

# Mostra os campos para informar manualmente as credenciais do banco.
st.sidebar.header("Configurações")
mysql_host = st.sidebar.text_input("MySQL Host", placeholder="Cole o host do banco")
mysql_user = st.sidebar.text_input("Usuário MySQL", placeholder="Cole o usuário")
mysql_password = st.sidebar.text_input("Senha MySQL", type="password")
mysql_db = st.sidebar.text_input("Nome do Banco de Dados", value="grand_bank")
port_db = st.sidebar.text_input("Porta do Banco de Dados", placeholder="Cole a porta")
openai_api_key = st.sidebar.text_input(
    "Chave da API OpenAI",
    type="password",
    key="openai_api_key",
)

# Campos da barra lateral automaticamente pelo .env.
# mysql_host = os.getenv("host", "")
# mysql_user = os.getenv("user", "")
# mysql_password = os.getenv("password", "")
# mysql_db = os.getenv("database", "")
# port_db = os.getenv("port", "")
# st.sidebar.caption(f"Banco configurado: {os.getenv('database', 'não configurado')}")

# Inicializa a pergunta uma vez e mantém seu valor entre atualizações da página.
if "pergunta" not in st.session_state:
    st.session_state.pergunta = ""

# Organiza as perguntas sugeridas em cinco botões lado a lado.
col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    if st.button("👥 Clientes", width="stretch"):
        st.session_state.pergunta = "Me apresente todos os clientes do grandBank"
with col2:
    if st.button("🏠 Endereços", width="stretch"):
        st.session_state.pergunta = "Me apresente todos os endereços do grandBank"
with col3:
    if st.button("💸 Pagamentos", width="stretch"):
        st.session_state.pergunta = "Me apresente todos os pagamentos do grandBank"
with col4:
    if st.button("📊 Movimentos", width="stretch"):
        st.session_state.pergunta = "Me apresente todas as movimentações do grandBank"
with col5:
    if st.button("💳 Empréstimos", width="stretch"):
        st.session_state.pergunta = "Me apresente todos os empréstimos do grandBank"

with st.expander("💡 Dica:"):
    st.write("Clique em uma sugestão para preencher a pergunta e depois pressione Consultar.")

# O formulário só processa a pergunta ao ser enviado, evitando chamadas da API a cada digitação.
st.markdown("### ✍️ Pergunta personalizada")
with st.form("formulario_consulta"):
    question = st.text_input("Digite sua pergunta:", key="pergunta")
    consultar = st.form_submit_button("Consultar")

# Abre a conexão usando os valores digitados na barra lateral e o certificado TLS (proteção que criptografa) do .env.
# `def` define uma função reutilizável; aqui ela valida esses campos e os repassa a `get_connection()`.
def conectar_banco():
    campos = {
        "host": mysql_host.strip(),
        "usuário": mysql_user.strip(),
        "senha": mysql_password,
        "banco": mysql_db.strip(),
        "porta": port_db.strip(),
    }
    ausentes = [
        nome for nome, valor in campos.items()
        if not valor or not valor.strip()
    ]
    if ausentes:
        raise RuntimeError(f"Preencha os campos de conexão: {', '.join(ausentes)}.")

    return get_connection(
        host=campos["host"],
        user=campos["usuário"],
        password=campos["senha"],
        database=campos["banco"],
        port=campos["porta"],
    )


# Lê o esquema do banco para que o modelo use as tabelas e colunas realmente existentes.
def estruturas_tabelas():
    conn = None
    cursor = None
    try:
        # Usa a função intermediária para abrir a conexão com os campos da barra lateral.
        conn = conectar_banco()
        # O cursor envia comandos SQL pela conexão e permite ler os resultados.
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES")
        # Guarda os nomes das tabelas retornados pelo banco.   
        tabelas = cursor.fetchall()
        colunas = {}
        for tabela in tabelas:
            nome_tabela = tabela[0]
            cursor.execute(f"DESCRIBE `{nome_tabela}`")
            colunas_tabela = cursor.fetchall()
            # Guarda somente o nome de cada coluna, agrupado pelo nome da tabela.
            colunas[nome_tabela] = [coluna[0] for coluna in colunas_tabela]

        return colunas
    except (mysql.connector.Error, RuntimeError) as erro:
        st.error(f"Não foi possível ler a estrutura do banco: {erro}")
        return None
    finally:
        # Libera os recursos mesmo quando uma consulta ao esquema falha.
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# Lê as instruções JSON da pasta protocolos, usando um caminho independente do diretório atual.
def carregar_prompt():
    try:
        with PROMPT_PATH.open("r", encoding="utf-8") as arquivo:
            prompt = json.load(arquivo)
    except (OSError, json.JSONDecodeError) as erro:
        st.error(f"Não foi possível carregar pois {PROMPT_PATH.name}: {erro}")
        # Devolve um dicionário vazio quando não foi possível carregar as instruções.
        return None

    if not isinstance(prompt, dict):
        st.error("O arquivo prompt.json precisa conter um objeto JSON.")
        return None
    return prompt


# Envia a pergunta, o esquema e as instruções à API para gerar uma consulta SQL.
def gerar_query_sql(pergunta, colunas, prompt):
    api_key = openai_api_key.strip() or os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        st.error("Informe a chave da API OpenAI na barra lateral ou configure OPENAI_API_KEY no .env.")
        return None

    restricoes = prompt.get("restricoes", [])
    instrucoes_sql = prompt.get("instrucoes_sql", [])
    contexto = f"""
Sistema: {prompt.get('system_name', 'GrandBank SQL Agent')}
Perfil do usuário: {json.dumps(prompt.get('user_profile', {}), ensure_ascii=False)}
Restrições:
- {'; '.join(restricoes)}

Instruções SQL:
- {'; '.join(instrucoes_sql)}

Estrutura atual do banco:
{json.dumps(colunas, indent=2, ensure_ascii=False)}

Pergunta do usuário: {pergunta}
"""
    system_message = """
Você gera consultas SQL para o GrandBank.
Gere uma única consulta SELECT compatível com TiDB ou MySQL.
Use somente as tabelas e colunas da estrutura informada.
Não gere INSERT, UPDATE, DELETE, (DDL no geral), comandos administrativos ou múltiplas consultas.
Retorne somente SQL. Se a pergunta não puder ser respondida, retorne
"ESCLARECIMENTO: " seguido do motivo, sem SQL.
"""

    try:
        # Envia as instruções e o contexto à API para gerar a consulta.
        client = openai.OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": contexto},
            ],
            max_completion_tokens=300,
            temperature=0,
        )
    except openai.OpenAIError as erro:
        st.error(f"Erro ao gerar a consulta pela API OpenAI: {erro}")
        return None

    # Obtém o texto da resposta que contém a consulta SQL.
    query = response.choices[0].message.content
    if not query:
        st.error("A API OpenAI retornou uma resposta vazia.")
        return None

    return query.replace("```sql", "").replace("```", "").strip()


# Executa somente consultas SELECT e devolve os resultados com os nomes das colunas.
def executar_query_sql(query):
    primeira_palavra = query.lstrip().split(maxsplit=1)
    if not primeira_palavra or primeira_palavra[0].upper() != "SELECT":
        st.error("Por segurança, este agente executa somente consultas SELECT.")
        return None

    conn = None
    cursor = None
    try:
        # Usa a função intermediária para validar e reutilizar as credenciais da barra lateral.
        conn = conectar_banco()
        # O cursor envia a consulta ao banco e recebe as linhas retornadas.
        cursor = conn.cursor()
        cursor.execute(query)
        resultados = cursor.fetchall()
        nomes_colunas = [descricao[0] for descricao in cursor.description]
        return resultados, nomes_colunas
    except (mysql.connector.Error, RuntimeError) as erro:
        st.error(f"Erro ao executar a consulta SQL: {erro}")
        return None
    finally:
        # Fecha cursor e conexão mesmo quando o banco retorna um erro.
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# Este bloco valida o envio, obtém o esquema, gera e valida o SELECT e mostra os resultados.
if consultar:
    if not question.strip():
        st.warning("Digite uma pergunta antes de consultar.")
    else:
        st.info("Processando sua pergunta...")
        colunas = estruturas_tabelas()
        if colunas is not None and not colunas:
            st.warning("O banco conectado não contém tabelas.")
        elif colunas is not None:
            prompt = carregar_prompt()
            if prompt is not None:
                query_sql = gerar_query_sql(question, colunas, prompt)
                if query_sql:
                    if query_sql.upper().startswith("ESCLARECIMENTO:"):
                        st.info(query_sql)
                    else:
                        st.write("### Consulta SQL gerada:")
                        st.code(query_sql, language="sql")
                        resultado = executar_query_sql(query_sql)
                        if resultado is not None:
                            resultados, nomes_colunas = resultado
                            st.success("Consulta executada.")
                            if resultados:
                                st.write("### Resultados da consulta:")
                                st.dataframe(
                                    [dict(zip(nomes_colunas, linha)) for linha in resultados],
                                    use_container_width=True,
                                )
                            else:
                                st.info("A consulta foi executada, mas não encontrou registros.")