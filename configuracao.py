"""Carrega e valida o config.yaml: um erro aqui para o bot na partida, com mensagem clara,
em vez de dar nível errado para as nações."""
import yaml

MAX_CURTO = 28


def validar_config(cfg):
    if not isinstance(cfg, dict):
        raise ValueError("config.yaml vazio ou inválido.")
    for chave in ("regras", "faixas", "marcos"):
        if chave not in cfg:
            raise ValueError(f"config.yaml: falta a seção '{chave}'.")
    faixas = cfg["faixas"]
    if not faixas or faixas[0].get("min") != 0:
        raise ValueError("config.yaml: a primeira faixa precisa ter min: 0.")
    mins = [f.get("min") for f in faixas]
    if not all(isinstance(m, int) and not isinstance(m, bool) for m in mins):
        raise ValueError("config.yaml: o 'min' de toda faixa precisa ser número inteiro.")
    if any(b <= a for a, b in zip(mins, mins[1:])):
        raise ValueError("config.yaml: os 'min' das faixas precisam ser crescentes.")
    ids = set()
    for m in cfg["marcos"]:
        mid = m.get("id")
        if not mid:
            raise ValueError("config.yaml: marco sem 'id'.")
        if mid in ids:
            raise ValueError(f"config.yaml: id de marco repetido: {mid}.")
        ids.add(mid)
        p = m.get("pontos")
        if not isinstance(p, int) or isinstance(p, bool) or p <= 0:
            raise ValueError(f"config.yaml: marco {mid}: 'pontos' precisa ser inteiro maior que 0.")
        if not m.get("categoria"):
            raise ValueError(f"config.yaml: marco {mid}: falta a 'categoria'.")
        if not m.get("nome"):
            raise ValueError(f"config.yaml: marco {mid}: falta o 'nome'.")
        curto = m.get("curto", "")
        if not curto or len(curto) > MAX_CURTO:
            raise ValueError(
                f"config.yaml: marco {mid}: 'curto' é obrigatório e tem até {MAX_CURTO} caracteres."
            )
    total = sum(m["pontos"] for m in cfg["marcos"])
    if mins[-1] > total:
        raise ValueError(
            f"config.yaml: a última faixa ({mins[-1]} pts) não é alcançável (total dos marcos: {total})."
        )


def carregar_config(caminho):
    with open(caminho, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    validar_config(cfg)
    return cfg
