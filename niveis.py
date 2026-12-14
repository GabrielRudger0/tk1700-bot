"""Lógica pura de níveis (sem Discord), fácil de testar."""

DIA = 86400


def indice_da_faixa(pontos, faixas):
    """Índice da maior faixa cujo mínimo é <= pontos."""
    idx = 0
    for i, f in enumerate(faixas):
        if pontos >= f["min"]:
            idx = i
    return idx


def proximo_nivel(idx, pontos, faixas):
    """(faixa seguinte, pontos que faltam) ou (None, 0) se já é a última."""
    if idx + 1 >= len(faixas):
        return None, 0
    prox = faixas[idx + 1]
    return prox, max(0, prox["min"] - pontos)


def atualizar_nivel(idx_atual, pontos, faixas, ultima_queda, agora, limite_dias=7):
    """Sobe na hora; cai no máximo um nível por 'limite_dias'.

    Devolve (novo_idx, nova_ultima_queda).
    """
    alvo = indice_da_faixa(pontos, faixas)
    if alvo > idx_atual:
        return alvo, ultima_queda
    if alvo < idx_atual:
        if agora - ultima_queda >= limite_dias * DIA:
            return idx_atual - 1, agora
        return idx_atual, ultima_queda
    return idx_atual, ultima_queda
