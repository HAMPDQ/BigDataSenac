'''
Criando um outlier para que fique mais fácil identificar momentos de picos nos poluentes, aonde ocorreram 
e comparar se há ou não um padrão com o clima naquele dia (chuva e temperatura)
'''

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

####################################################################

# procurando arquivo
csv_poluentes = pd.read_csv("poluentes_limpo.csv")

# transformando o CSV em um DataFrame
df_poluente = pd.DataFrame(csv_poluentes)

# DataFrame para array com os valores do iqar
iqar_array = df_poluente["iqar"].to_numpy()

####################################################################
# tirando a media e mediana
media = np.mean(iqar_array)
mediana = np.median(iqar_array)

# calculando quartis
q1 = np.percentile(iqar_array, 25)
q2 = np.percentile(iqar_array, 50)
q3 = np.percentile(iqar_array, 75)
###################################################################
# vou criar um groupby pois o resultado dos limites não deve ser englobado junto com parâmetros diferentes,
# como O3 junto com MP10.

agrupado = df_poluente.groupby(['estacao', 'poluente'], dropna=False)['iqar'] # dropna=false é pra evitar erros com coluans vazias

q1 = agrupado.transform(lambda x: x.quantile(0.25))
q2 = agrupado.transform(lambda x: x.quantile(0.50))
q3 = agrupado.transform(lambda x: x.quantile(0.75))

# Calcular IQR para definição de limites
IQR = q3 - q1

'''
O x dentro do lambda é a Serie de valores de iqar daquele grupo. Por exemplo, para o 
grupo (BG, O3), o x é a Serie com todos os IQARs de O3 medidos na estação BG. x.quantile(0.25) 
calcula o percentil 25 daquele grupo específico.
O .transform(...) pega esse resultado (um número por grupo) e "espalha" de volta para 
cada linha do DataFrame original, repetindo o valor do grupo em todas as linhas que pertencem a ele.
'''


# plotando quartis 
# plt.hist(iqar_array, bins='auto')
# plt.axvline(x=q1, color='green', linestyle='--', label=f'Q1: os 25%')
# plt.axvline(x=q3, color='orange', linestyle='--', label=f'Q3: os 75%')
# plt.axvline(x=media, color='red', linestyle='-', label=f'A média')
# plt.axvline(x=mediana, color='purple', linestyle='-', label=f'A mediana')

# plt.title('Distribuição de IQAR com quartis')
# plt.xlabel('IQAR')
# plt.ylabel('Frequência')
# plt.legend()
# plt.show()

####################################################################
# definindo categorias de limites
limite_superior = q3 + (1.5 * IQR)
limite_inferior = q1 - (1.5 * IQR)

# separando limites superiores e inferiores
outliers_superiores = df_poluente[df_poluente['iqar'] >= limite_superior]
outliers_inferiores = df_poluente[df_poluente['iqar'] <= abs(limite_inferior)]

# exibir os limites superiores
print(f"\n--- Outliers Superiores ({len(outliers_superiores)} IQAR) ---")
print(outliers_superiores[['poluente', 'iqar']].sort_values(by='iqar', ascending=False))

# exibir os limites inferiores
print(f"\n--- Outliers Inferiores ({len(outliers_inferiores)} IQAR) ---")
print(outliers_inferiores[['poluente', 'iqar']].sort_values(by='iqar', ascending=False))

# Garante que os DataFrames de outliers não estão vazios antes de plotar
def plot_outliers():
    if not outliers_inferiores.empty or not outliers_superiores.empty:
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 6)) # 1 linha, 2 colunas

        # 1ª Posição: Outliers Inferiores (Crescente). axes[0] é esquerda, quanto axes[1] é direita
        axes[0].bar(outliers_inferiores['poluente'], outliers_inferiores['iqar'])
        axes[0].set_title('Outliers Inferiores (Valores de IQAR mais baixos)')
        axes[0].set_ylabel('IQAR')
        axes[0].tick_params(axis='x', rotation=45, labelsize=8)
        axes[0].grid(axis='y', linestyle='--')

        # 2ª Posição: Outliers Superiores (Decrescente)
        # Ordenando novamente para garantir a visualização correta
        outliers_superiores_plot = outliers_superiores.sort_values(by='iqar', ascending=False)
        axes[1].bar(outliers_superiores_plot['poluente'], outliers_superiores_plot['iqar'])
        axes[1].set_title('Outliers Superiores (Valores de IQAR mais altos)')
        axes[1].set_ylabel('IQAR')
        axes[1].tick_params(axis='x', rotation=45, labelsize=8)
        axes[1].grid(axis='y', linestyle='--')

        plt.tight_layout() # Ajusta automaticamente os parâmetros de subplot para dar preenchimento
        plt.show()
        
    else:
        print("\nNão houve outliers superiores ou inferiores para plotar.")

    plot_outliers()
####################################################################################
#Classidicando os outliers existentes
'''
Existem valores que estão muito altos (possível alteração climática, erro do sensor etc)
irei criar uma coluna nova em poluentes.csv apenas para sinalizar as linhas que passarão do limite supe
'''
limite_fisico = 500 # tem registros no csv de resultados passando de 500, é um possível erro de sensor

# definir as 3 condições extremas que podem aparecer para colocar na minha planilha
condicoes = [df_poluente['iqar'] > limite_fisico, df_poluente['iqar'] >= limite_superior, 
             df_poluente['iqar'] < limite_inferior]

# colocar os rotulos para cada condição
rotulos_condicoes = ["erro_provavel", "evento alto extremo", "evento_baixo_extremo"]

def select_inserir():
    df_poluente['status_outlier'] = np.select(condicoes, rotulos, default='normal')
    select_inserir()


