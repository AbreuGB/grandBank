import os
import openai
from banco_de_dados.config.conexao import get_connection

# O import os é usado para acessar variáveis de ambiente do sistema operacional,
# incluindo a chave da API do OpenAI. A leitura do .env é feita em conexao.py.
# Rodar com F5 ou run "Python Debugger: debugger unsing the launch.json configuration" para que o VS Code carregue as variáveis de ambiente do .env antes de executar o script.

# Lê do ambiente a chave da API do OpenAI.
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

# Abre a conexão MySQL/TiDB usando as configurações centralizadas em conexao.py.
conn = get_connection()

cursor = conn.cursor()

# Agente mostra as tabelas existentes no banco de dados MySQL, permitindo verificar se as tabelas foram criadas corretamente e estão disponíveis para uso.
cursor.execute('SHOW TABLES')

# Agente mostra as colunas de cada tabela existente no banco de dados MySQL, permitindo verificar a estrutura das tabelas e os tipos de dados armazenados.
tabelas = cursor.fetchall()
colunas = {}

for tabela in tabelas:
    cursor.execute(f"DESCRIBE {tabela[0]};")
    colunas_tabelas = cursor.fetchall()
    colunas[tabela[0]] = [coluna[0] for coluna in colunas_tabelas]

cursor.close()

conn.close()

# Construindo o prompt para o agente
prompt = f"""
Você é um agente/assistente de sql que opera o banco de dados fictício chamado GrandBank.
Você deve responder perguntas e grar querys baseadas na seguinte estrutura de banco de dados:
{colunas}
Pergunta: {input("Digite sua pergunta: ")}
Resposta em SQL:
"""

client = openai.OpenAI(api_key = OPENAI_API_KEY)

response = client.chat.completions.create(
    model="gpt-4.1",
    messages=[
        {"role": "system", "content": """Gere SQL compatível com TiDB usando somente a estrutura fornecida. Retorne somente SQL, sem Markdown."""},
        {"role": "user", "content": prompt}],
    max_tokens=150,
    # n=1,
    # stop=None,
    temperature = 0 #quanto mais próximo de 0, mais determinístico será o resultado, ou seja, menos criativo e mais preciso. E mais perto do 1 será alucinado, mais criativo e menos preciso.
)

conteudo = response.choices[0].message.content
if conteudo is None:
    raise RuntimeError("A API retornou uma resposta sem conteúdo textual.")

query_gerada = conteudo.strip()

# Remove os sinais ``` e a palavra "sql" que podem vir junto da consulta.
query_gerada = query_gerada.replace("```sql", "").replace("```", "")

# Remover a palavra "SQL" do início da query, caso esteja presente.
if query_gerada.lower().startswith('sql'):
    # Pega a variável e retira o indice 0,1,2 da string, que é a palavra SQL e o espaço em branco, e depois aplica o strip() para remover espaços em branco no início e no final da string.
    query_gerada = query_gerada[3:].strip()

# Reabre a conexão porque a usada para ler o schema (estrutura do banco de dados) já foi fechada
conn = get_connection()

cursor = None
try:
    # Cria o cursor e executa a consulta gerada pela IA
    cursor = conn.cursor()
    cursor.execute(query_gerada)
    # Fetchall() é um método do cursor que retorna todas as linhas do resultado da consulta SQL executada, permitindo que o agente obtenha os dados retornados pelo banco de dados e os utilize para responder à pergunta do usuário.
    # Lê e mostra as linhas retornadas
    resultado = cursor.fetchall()
    print(resultado)
finally:
    # Sempre fecha os recursos ao sair do try, inclusive se uma operação falhar
    # Cursor é o objeto que envia comandos SQL pela conexão e permite ler os resultados.
    if cursor is not None:
        cursor.close()
    conn.close()
