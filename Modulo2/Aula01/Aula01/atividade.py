import pandas as pd 
import openpyxl
import matplotlib.pyplot as plt 

"""
Perguntas a serem respondidas
Quais são as máximas e mínimas de operação de compra e venda das transações?
Qual CNPJ tem o ativo de maior valor?
Qual valor total em transações de cada participante?

"""

df_tran = pd.read_excel("base_invest.xlsx", sheet_name="Transacoes")
df_cnpj = pd.read_excel("base_invest.xlsx", sheet_name="Ativo")
df_part = pd.read_excel("base_invest.xlsx", sheet_name="Participante")
df_hist = pd.read_excel("base_invest.xlsx", sheet_name="HistoricoPrecos")

## Fazendo analise de transações

opr = df_tran["operacao"]
qnt = df_tran["quantidade"]


min_c = qnt[opr == "compra"].min()
max_c = qnt[opr == "compra"].max()


min_v = qnt[opr == "venda"].min()
max_v = qnt[opr == "venda"].max()

print(f"Os valores mínimos e máximos para compras são respectivamete: {min_c} e {max_c}")

print(f"Os valores mínimos e máximos para vendas são respectivamete: {min_v} e {max_v}")

 
# Contar a frequência de cada tipo de operação 
contagem_operacao = df_tran['operacao'].value_counts() 
 
# Criar um gráfico de barras 
contagem_operacao.plot(kind='bar', title='Tipos de Operação') 
 
# Mostrar o gráfico 
plt.show()