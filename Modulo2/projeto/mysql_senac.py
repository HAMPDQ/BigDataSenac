import mysql.connector


def consultar(sql):
    conexao = mysql.connector.connect(
        host="127.0.0.1",
        user="root",
        password="",
        database="DataRio"
    )
    #criar um objeto cursor para executar as querys
    cursor = conexao.cursor()

    cursor.execute(sql)

    resultados = cursor.fetchall()

    cursor.close()

    conexao.close()

    return resultados

# query =

for linha in consultar(query):
    print(linha)