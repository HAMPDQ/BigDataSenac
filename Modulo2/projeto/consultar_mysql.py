import mysql.connector


def consultar(sql):
    conexao = mysql.connector.connect(
        host="",
        user="",
        password="", #essa senha é referente ao meu computador.
        database="Projeto_senac"
    )
    cursor = conexao.cursor()
    cursor.execute(sql)
    resultados = cursor.fetchall()
    cursor.close()
    conexao.close()
    return resultados

query = """
SELECT p.dia, e.estacao_nome, p.poluente, p.iqar, c.chuva_mm, c.temp_max
FROM poluentes p
JOIN estacoes e ON e.estacao = p.estacao
JOIN clima_diario c ON c.dia = p.dia
WHERE p.iqar IS NOT NULL
LIMIT 10
"""

for linha in consultar(query):
    print(linha)