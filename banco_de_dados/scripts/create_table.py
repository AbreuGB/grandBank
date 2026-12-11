# importação de bibliotecas necessárias
# para geração aleatória de dados como cpf
import random

# para geração de dados falsos como nome, endereço, etc.
from faker import Faker

# para manipulação de datas e horas
from datetime import datetime

# para obter a conexão com o banco configurada em conexao.py
from banco_de_dados.config.conexao import get_connection

# O total é contado pela tabela clientes; cada cliente também recebe registros relacionados.
MIN_CLIENTES = 100
MAX_CLIENTES = 500
LOTE_CLIENTES = 100

# Rodar com F5 ou run "Python Debugger: debugger unsing the launch.json configuration" para que o VS Code carregue as variáveis de ambiente do .env antes de executar o script.
# Abre a conexão usando as configurações centralizadas em conexao.py.
conn = get_connection()


# conexão com cursor instanciado para executar comandos SQL
cursor = conn.cursor()

# Criar tabelas do dataset no banco de dados MySQL
# endereco
# movimentacoes
# clientes
# pagamentos

# chave primaria é uma coluna que identifica unicamente cada registro em uma tabela, garantindo que não haja duplicatas.
#chave estrangeira é uma coluna que cria um relacionamento entre duas tabelas, referenciando a chave primária de outra tabela.

#Gerando as tabelas no banco de dados MySQL com a estrutura definida para cada uma delas, incluindo chaves primárias e estrangeiras para manter a integridade referencial entre as tabelas.
cursor.execute("""
    CREATE TABLE IF NOT EXISTS clientes (
        cliente_id INT AUTO_INCREMENT PRIMARY KEY,
        nome VARCHAR(100),
        cpf VARCHAR(11),
        email VARCHAR(100),
        idade INT
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS enderecos (
        endereco_id INT AUTO_INCREMENT PRIMARY KEY,
        cliente_id INT,
        rua VARCHAR(100),
        cidade VARCHAR(50),
        estado VARCHAR(50),
        cep VARCHAR(10),
        FOREIGN KEY (cliente_id) REFERENCES clientes(cliente_id)
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS pagamentos (
        pagamento_id INT AUTO_INCREMENT PRIMARY KEY,
        cliente_id INT,
        valor DECIMAL(10,2),
        data_pagamento DATE,
        FOREIGN KEY (cliente_id) REFERENCES clientes(cliente_id)
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS movimentacoes (
        movimentacao_id INT AUTO_INCREMENT PRIMARY KEY,
        cliente_id INT,
        tipo_movimentacao VARCHAR(50),
        valor DECIMAL(10,2),
        data_movimentacao DATE,
        FOREIGN KEY (cliente_id) REFERENCES clientes(cliente_id)
    )
""")

# cursor.execute("""
#     CREATE TABLE IF NOT EXISTS transacoes (
#         transacao_id INT AUTO_INCREMENT PRIMARY KEY,
#         cliente_id INT,
#         tipo_transacao VARCHAR(50),
#         valor DECIMAL(10,2),
#         data_transacao DATE,
#         FOREIGN KEY (cliente_id) REFERENCES clientes(cliente_id)
#     )
# """)

cursor.execute("""
    CREATE TABLE IF NOT EXISTS investimentos (
        investimento_id INT AUTO_INCREMENT PRIMARY KEY,
        cliente_id INT,
        tipo_investimento VARCHAR(50),
        valor DECIMAL(10,2),
        data_investimento DATE,
        FOREIGN KEY (cliente_id) REFERENCES clientes(cliente_id)
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS emprestimos (
        emprestimo_id INT AUTO_INCREMENT PRIMARY KEY,
        cliente_id INT,
        valor DECIMAL(10,2),
        data_emprestimo DATE,
        FOREIGN KEY (cliente_id) REFERENCES clientes(cliente_id)
    )
""")


# cursor.execute("""
#     CREATE TABLE IF NOT EXISTS contas (
#         conta_id INT AUTO_INCREMENT PRIMARY KEY,
#         cliente_id INT,
#         saldo DECIMAL(10,2),
#         FOREIGN KEY (cliente_id) REFERENCES clientes(cliente_id)
#     )
# """)

fake = Faker('pt_BR')

print(fake.name())

# Garante pelo menos 100 clientes inicialmente e acrescenta lotes de até 100 sem passar de 500.
cursor.execute("SELECT COUNT(*) FROM clientes")
clientes_existentes = cursor.fetchone()[0]
if clientes_existentes < MIN_CLIENTES:
    quantidade_a_gerar = MIN_CLIENTES - clientes_existentes
else:
    quantidade_a_gerar = min(LOTE_CLIENTES, MAX_CLIENTES - clientes_existentes)
    quantidade_a_gerar = max(0, quantidade_a_gerar)

if quantidade_a_gerar:
    print(f"Serão adicionados {quantidade_a_gerar} clientes.")
else:
    print(f"O limite de {MAX_CLIENTES} clientes já foi atingido; nenhum novo registro será inserido.")

for _ in range(quantidade_a_gerar):
    nome = fake.name() 
    cpf = str(random.randint(10000000000, 99999999999))  # Gera um CPF aleatório de 11 dígitos
    email = fake.email() #gerar email aleatório com o faker
    idade = random.randint(18, 80) # Gera uma idade aleatória entre 18 e 80 anos

    # Gerar dados falsos para a tabela enderecos
    rua = fake.street_name()
    cidade = fake.city()
    estado = fake.state()
    cep = fake.postcode()

    # Gerar dados falsos para a tabela movimentacoes
    tipo_movimentacao = random.choice(['Depósito', 'Saque', 'Transferência']) #Gera aleatoriamente um tipo de movimentação financeira
    # Define faixas distintas de valor conforme o tipo de movimentação.
    if tipo_movimentacao == 'Depósito':
        valor_movimentacao = round(random.uniform(100.0, 5000.0), 2)
    elif tipo_movimentacao == 'Saque':
        valor_movimentacao = round(random.uniform(10.0, 1000.0), 2)
    else:
        valor_movimentacao = round(random.uniform(50.0, 5000.0), 2)
    data_movimentacao = fake.date_this_year() # Gera uma data aleatória dentro do ano atual 

    # Gerar dados falsos para a tabela pagamentos
    valor_pagamento = round(random.uniform(10.0, 1000.0), 2) # Esses parametros são pra definir o range de valores que podem ser gerados aleatoriamente para pagamentos
    data_pagamento = fake.date_this_year() # Gera uma data aleatória dentro do
    
    # Gerar dados falsos para a tabela investimentos
    # O nome do dado deve estar igual ao nome da coluna da tabela investimentos, para que o dado seja inserido corretamente na tabela. EX valor_investimento presente em cursor.execute CREATE TABLE investimentos
    tipo_investimento = random.choice(['Ações', 'Fundos Imobiliários', 'Tesouro Direto', 'CDB', 'LCI', 'LCA']) #Gera aleatoriamente um tipo de investimento financeiro
    valor_investimento = round(random.uniform(100.0, 10000.0), 2) # Esses parametros são pra definir o range de valores que podem ser gerados aleatoriamente para investimentos
    data_investimento = fake.date_this_year() # Gera uma data aleatória dentro do ano atual

    # Criando registros nas tabelas do banco de dados MySQL com os dados gerados aleatoriamente, garantindo que cada registro seja associado corretamente ao cliente correspondente através do cliente_id obtido após a inserção na tabela clientes.
    cursor.execute(""" INSERT INTO clientes (nome, cpf, email, idade) 
                    VALUES (%s, %s, %s, %s)
""", (nome, cpf, email, idade)) 
    # VALUES é uma forma de inserir dados em uma tabela do banco de dados, onde %s é um placeholder para os valores que serão inseridos, garantindo que os dados sejam tratados de forma segura e evitando ataques de SQL injection.
    

    # lastrowid é um atributo do cursor que retorna o ID da última linha inserida na tabela, permitindo que você obtenha o valor da chave primária gerada automaticamente pelo banco de dados para o registro recém-inserido. Logo deve ficar abaixo do insert na tabela clientes, para que o cliente_id seja gerado como uma chave estrangeira pra todas tabelas que possuem relacionamento com a tabela clientes.
    # para ser executado corretamente, o cursor.lastrowid deve ser chamado logo após a execução do comando INSERT INTO clientes, garantindo que o ID retornado corresponda ao cliente recém-inserido.
    cliente_id = cursor.lastrowid 
    
    # rever aula part 2, e entender função lastrowid, e como ela funciona, e se ela é confiável para pegar o id do cliente inserido, ou se é melhor fazer uma consulta no banco de dados para pegar o id do cliente inserido.

    #Esse cursor serve para inserir os dados gerados aleatoriamente para a tabela enderecos, associando cada endereço a um cliente específico através do cliente_id obtido anteriormente.
    cursor.execute(""" INSERT INTO enderecos (cliente_id, rua, cidade, estado, cep) 
                    VALUES (%s, %s, %s, %s, %s) 
    """, (cliente_id, rua, cidade, estado, cep))

    cursor.execute(""" INSERT INTO movimentacoes (cliente_id, tipo_movimentacao, valor, data_movimentacao) 
                    VALUES (%s, %s, %s, %s) 
    """, (cliente_id, tipo_movimentacao, valor_movimentacao, data_movimentacao))

    cursor.execute(""" INSERT INTO pagamentos (cliente_id, valor, data_pagamento) 
                    VALUES (%s, %s, %s)
    """, (cliente_id, valor_pagamento, data_pagamento))

    cursor.execute(""" INSERT INTO investimentos (cliente_id, tipo_investimento, valor, data_investimento) 
                    VALUES (%s, %s, %s, %s)
    """, (cliente_id, tipo_investimento, valor_investimento, data_investimento))

    cursor.execute(""" INSERT INTO emprestimos (cliente_id, valor, data_emprestimo) 
                    VALUES (%s, %s, %s)
    """, (cliente_id, round(random.uniform(1000.0, 50000.0), 2), fake.date_this_year()))



# Para commitar na conexao e garantir que a tabela seja criada apenas se não existir, evitando erros de duplicidade
conn.commit()
cursor.close()
conn.close()
