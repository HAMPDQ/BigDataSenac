import mysql.connector
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns



def consultar(sql):
    try:
        conexao = mysql.connector.connect(
            host="127.0.0.1",
            user="root",
            password="",
            database="DataRio"
        )
         #criar um objeto cursor para executar as querys
        cursor = conexao.cursor()
        #executar o cursor
        cursor.execute(sql)
        #o comando fetchall irá pegar as informações dentro do BD
        resultados = cursor.fetchall()
        # cursor.close()
        # conexao.close()
        return resultados
    except mysql.connector.Error as erro:
        print(f"Erro ao conectar ao MySQL: {erro}")
        return None
    finally:
        if 'conexao' in locals() and conexao.is_connected():
            cursor.close()
            conexao.close()


query_estacoes = SELECT * FROM estacoes 
query_clima = SELECT * FROM clima_diario
query_poluentes = SELECT * FROM poluentes

'''
irei colocar o código das bases/estações como ligação entre estacoes e poluentes. Depois colocarei o 
dia/ data como ligação entre clima diário e poluentes
'''


dados_filtrados = consultar(query_estacaos) # <<<< Aqui você chama a função para obter os dados do banco e armazena  o que será convertido em um DataFrame do Pandas. 

for linha in consultar():
    print(linha)