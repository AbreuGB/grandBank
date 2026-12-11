import json
import os
from pathlib import Path

import mysql.connector
import openai

from banco_de_dados.config.conexao import get_connection

PROMPT_PATH = Path(__file__).resolve().parent.parent / "protocolos" / "prompt.json"

SYSTEM_MESSAGE = """
Você gera consultas SQL para o GrandBank.
Gere uma única consulta SELECT compatível com TiDB ou MySQL.
Use somente as tabelas e colunas da estrutura informada.
Não gere INSERT, UPDATE, DELETE, (DDL no geral), comandos administrativos ou múltiplas consultas.
Retorne somente SQL. Se a pergunta não puder ser respondida, retorne
"ESCLARECIMENTO: " seguido do motivo, sem SQL.
"""


def main():
    # recebe a pergunta e confirma a configuração da API.
    pergunta = input("Digite sua pergunta: ").strip()
    if not pergunta:
        print("Digite uma pergunta antes de continuar.")
        return

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        print("Configure OPENAI_API_KEY no arquivo .env ou nas variáveis de ambiente.")
        return

    # Mesmas instruções SQL usadas pelo agente Streamlit. A função é realizar a leitura do arquivo prompt.json, que contém as instruções e restrições para gerar consultas SQL. O arquivo é carregado e verificado para garantir que seja um objeto JSON válido. Em seguida, a estrutura do banco de dados é lida para limitar a geração de consultas às tabelas existentes. A pergunta do usuário, juntamente com as instruções e restrições, é enviada para a API OpenAI para gerar uma consulta SQL. A consulta gerada é então executada no banco de dados, e os resultados são exibidos ao usuário.
    try:
        with PROMPT_PATH.open("r", encoding="utf-8") as arquivo:
            prompt = json.load(arquivo)
    except (OSError, json.JSONDecodeError) as erro:
        print(f"Não foi possível carregar {PROMPT_PATH.name}: {erro}")
        return

    if not isinstance(prompt, dict):
        print("O arquivo prompt.json precisa conter um objeto JSON.")
        return

    # Limitação da geração de tabelas existentes, conforme lê o esquema do banco de dados. A função conecta-se ao banco de dados, obtém a lista de tabelas e suas colunas, e armazena essas informações em um dicionário. Se ocorrer algum erro durante a conexão ou leitura do banco, uma mensagem de erro é exibida. Caso não haja tabelas disponíveis, o usuário é informado. Essa estrutura é então usada para gerar consultas SQL válidas com base na pergunta do usuário.
    conn = None
    cursor = None
    colunas = {}
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES")
        tabelas = cursor.fetchall()
        # O cursor retorna uma lista de tuplas, cada tupla contém o nome de uma tabela. O código itera sobre essa lista, obtendo o nome de cada tabela e executando o comando DESCRIBE para obter a estrutura da tabela, incluindo os nomes das colunas. As colunas são armazenadas em um dicionário, onde a chave é o nome da tabela e o valor é uma lista dos nomes das colunas correspondentes.
        for tabela in tabelas:
            nome_tabela = tabela[0]
            nome_sql = nome_tabela.replace("`", "``")
            cursor.execute(f"DESCRIBE `{nome_sql}`")
            colunas[nome_tabela] = [coluna[0] for coluna in cursor.fetchall()]
    except (mysql.connector.Error, RuntimeError) as erro:
        print(f"Não foi possível ler a estrutura do banco: {erro}")
        return
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()
    # Se não houver tabelas disponíveis, o usuário é informado e a função retorna sem tentar gerar uma consulta SQL. Isso garante que o processo de geração de consultas só continue se houver dados válidos para trabalhar.
    if not colunas:
        print("O banco não possui tabelas disponíveis para consulta.")
        return

    # Envia pergunta, esquema e regras do prompt para gerar uma consulta.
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
    # Bloco try-except para lidar com erros da API OpenAI. A função tenta criar uma instância do cliente OpenAI e enviar a pergunta do usuário junto com o contexto para gerar uma consulta SQL... Se ocorrer algum erro durante a comunicação com a API, uma mensagem de erro é exibida, e a função retorna sem tentar processar a resposta. Isso garante que falhas na API não interrompam o fluxo do programa.
    try:
        client = openai.OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {"role": "system", "content": SYSTEM_MESSAGE},
                {"role": "user", "content": contexto},
            ],
            max_completion_tokens=300,
            temperature=0,
        )
    except openai.OpenAIError as erro:
        print(f"Erro ao gerar a consulta pela API OpenAI: {erro}")
        return
    # verifica se a resposta da API OpenAI contém uma consulta SQL válida. 
    if not response.choices or not response.choices[0].message.content:
        print("A API OpenAI retornou uma resposta vazia.")
        return

    query = response.choices[0].message.content.replace("```sql", "").replace("```", "").strip()

    # declarações e bloqueio de respostas que não sejam SELECT.
    if query.upper().startswith("ESCLARECIMENTO:"):
        print(query)
        return

    primeira_palavra = query.lstrip().split(maxsplit=1)
    if not primeira_palavra or primeira_palavra[0].upper() != "SELECT":
        print("Consulta bloqueada: somente instruções SELECT podem ser executadas.")
        return

    print(f"\nSQL gerado:\n{query}")

    # executa consulta e fecha os recursos mesmo se o banco retornar erro.
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        # fetchall() é usado para recuperar todas as linhas retornadas pela consulta SQL executada. O resultado é armazenado na variável resultado, que será usada posteriormente para exibir os dados ao usuário. A função também obtém os nomes das colunas da consulta usando cursor.description, que fornece metadados sobre as colunas retornadas, permitindo que os nomes das colunas sejam exibidos junto com os dados.
        resultado = cursor.fetchall()
        nomes_colunas = [descricao[0] for descricao in cursor.description]
    except (mysql.connector.Error, RuntimeError) as erro:
        print(f"Não foi possível executar a consulta: {erro}")
        return
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    # apresenta nomes das colunas e as linhas retornadas.
    if not resultado:
        print("\nA consulta não retornou resultados.")
        return

    print("\nResultados:")
    print(" | ".join(nomes_colunas))
    for linha in resultado:
        print(" | ".join(str(valor) for valor in linha))


if __name__ == "__main__":
    main()
