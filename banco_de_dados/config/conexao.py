import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv


# Carrega o .env localizado na raiz do projeto, acima das pastas config e banco_de_dados.
load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")


# Aceita credenciais manuais no Streamlit e mantém o .env para chamadas sem argumentos.
def get_connection(host=None, user=None, password=None, database=None, port=None):
    # Prioriza cada valor recebido; usa o .env quando não foi informado.
    host = os.getenv('host') if host is None else host
    user = os.getenv('user') if user is None else user
    password = os.getenv('password') if password is None else password
    database = os.getenv('database') if database is None else database
    port = os.getenv('port') if port is None else port

    # O certificado CA continua vindo do .env para validar a conexão TLS.
    db_ssl_ca = os.getenv('DB_SSL_CA')

    # Interrompe com uma mensagem clara se alguma configuração obrigatória estiver ausente.
    configuracoes = {
        'host': host,
        'user': user,
        'password': password,
        'database': database,
        'port': port,
        'DB_SSL_CA': db_ssl_ca,
    }
    ausentes = [nome for nome, valor in configuracoes.items() if not valor]
    if ausentes:
        raise RuntimeError(
            f"Configurações ausentes nos parâmetros ou no .env: {', '.join(ausentes)}"
        )

    # O conector recebe a porta como número inteiro.
    try:
        port = int(port)
    except ValueError as erro:
        raise RuntimeError("A porta do banco precisa ser numérica.") from erro

    # Abre a conexão MySQL/TiDB usando TLS e valida o certificado e a identidade do servidor.
    return mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database,
        port=port,
        ssl_ca=db_ssl_ca,
        ssl_verify_cert=True,
        ssl_verify_identity=True
    )
