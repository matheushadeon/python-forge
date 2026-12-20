# Recebe o valor limite como entrada do usuário e converte para float
limite = float(300.00)
# Recebe a string de transações como entrada do usuário
transacoes = "4:500.00;5:600.00"

# Define a função para filtrar transações acima do limite especificado
def filtrar_transacoes_acima_do_limite(limite, transacoes):
    if not transacoes:
        return []

    transacoes_filtradas = []
    lista_transacoes = transacoes.split(';')
    
    for transacao in lista_transacoes:
        id_transacao, valor_str = transacao.split(':')
        valor = float(valor_str)

        if valor > limite:
            transacoes_filtradas.append(
                f"{id_transacao}:{float(valor)}"
            )

    return transacoes_filtradas
                   

# Imprime as transações com valores acima do limite
print(filtrar_transacoes_acima_do_limite(limite, transacoes))