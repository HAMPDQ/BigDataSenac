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

# Calcular IQR
IQR = q3 - q1

# plotando quartis 
plt.hist(iqar_array, bins='auto')
plt.axvline(x=q1, color='green', linestyle='--', label=f'Q1: os 25%')
plt.axvline(x=q3, color='orange', linestyle='--', label=f'Q3: os 75%')
plt.axvline(x=media, color='red', linestyle='-', label=f'A média')
plt.axvline(x=mediana, color='purple', linestyle='-', label=f'A mediana')

plt.title('Distribuição de IQAR com quartis')
plt.xlabel('IQAR')
plt.ylabel('Frequência')
plt.legend()
plt.show()

###################################################################
# definindo categorias de limites
limite_superior = Q3 + (1.5 * IQR)
limite_inferior = Q1 - (1.5 * IQR)

# separando limites superiores e inferiores
outliers_superiores = df_poluente[df_poluente['iqar'] > limite_superior]
outliers_inferiores = df_poluente[df_poluente['iqar'] < abs(limite_inferior)]

# exibir os limites superiores
print(f"\n--- Outliers Superiores ({len(outliers_superiores)} IQAR) ---")
print(outliers_superiores[['poluente', 'iqar']].sort_values(by='iqar', ascending=False))

# exibir os limites inferiores
print(f"\n--- Outliers Inferiores ({len(outliers_inferiores)} IQAR) ---")
print(outliers_inferiores[['poluente', 'iqar']].sort_values(by='iqar', ascending=False))

# Garante que os DataFrames de outliers não estão vazios antes de plotar
if not outliers_inferiores.empty or not outliers_superiores.empty:
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 6)) # 1 linha, 2 colunas

    # 1ª Posição: Outliers Inferiores (Crescente). axes[0] é esquerda, quanto axes[1] é direita
    axes[0].bar(outliers_inferiores['poluente'], outliers_inferiores['iqar'])
    axes[0].set_title('Outliers Inferiores (Valores de IQAR mais baixos)')
    axes[0].set_ylabel('IQAR')
    axes[0].tick_params(axis='x', rotation=45, labelsize=8)
    axes[0].grid(axis='y', linestyle='--')

    # 2ª Posição: Outliers Superiores (Decrescente)
    # Ordenamos novamente para garantir a visualização correta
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




    