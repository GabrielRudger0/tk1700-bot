# Marcos v2 — Plano de implementação

> Execução nativa (sessão atual), tarefa por tarefa, TDD. O usuário pediu para seguir direto para a implementação.

**Goal:** rebalancear pontos (construção pesa mais), criar a categoria Território (cidades), validar o config e mostrar as conquistas da nação como imagem no `/nacao ver`.
**Architecture:** config validado por módulo novo `configuracao.py`; `db.reaplicar_pontos` sincroniza pontos gravados com o config no início do bot; `cartao.desenhar_marcos` gera o PNG (Pillow, sem emoji); o cog só anexa a imagem.
**Tech Stack:** Python, discord.py 2.7, SQLite, Pillow, PyYAML, unittest.
**Spec:** `design_marcos_v2.md`

## Global Constraints
- 39 marcos, 149 pontos; faixas 0/13/29/54/83/115.
- Construção: 7 × 4 pts + 4 × 6 pts = 52. Território: 3/4/5/6/8 = 26.
- Sem emoji na imagem; largura 920 px; gerar com `asyncio.to_thread`.
- Não mexer em `.env`, token, nem enviar nada ao GitHub.
- Pontos já gravados só mudam via `reaplicar_pontos` (idempotente); marco gravado que sumiu do config mantém os pontos.

## Review Focus
- Config com id duplicado, pontos 0/negativo/texto, faixa fora de ordem, categoria vazia → erro claro (Task 1).
- Marco gravado cujo id saiu do config → não quebra a imagem nem zera pontos (Tasks 2 e 3).
- Nação sem nenhum marco / com todos → imagem válida (Task 3).
- Nome da nação muito longo → cortado, sem estourar o cabeçalho (Task 3).
- Rodar `reaplicar_pontos` duas vezes → mesmo resultado (Task 2).

---

### Task 1: Config novo + validação
**Files:** Create `configuracao.py`; Modify `config.yaml`, `bot.py` (main usa `carregar_config`); Test `tests/test_logica.py`.
**Interfaces:** Produces `validar_config(cfg) -> None` (levanta `ValueError` com mensagem em pt-BR), `carregar_config(caminho) -> dict`. Cada marco ganha `curto` (≤ 28 caracteres).
- [ ] Testes: `test_total_149`, `test_39_marcos`, `test_curto_ate_28`, `test_validar_rejeita` (id duplicado, pontos 0, pontos "3", faixas fora de ordem, primeira faixa ≠ 0, marco sem categoria, `curto` > 28) e `test_ultima_faixa_alcancavel` (115 ≤ 149). Atualizar os testes antigos (93/34).
- [ ] Reescrever `config.yaml` conforme o design; implementar `configuracao.py`.
- [ ] Rodar `python -m unittest tests.test_logica` → passa.

### Task 2: `db.reaplicar_pontos`
**Files:** Modify `db.py`, `bot.py` (`setup_hook`), `servico.py` (`ICONE_CATEGORIA["Território"]`); Test `tests/test_logica.py`.
**Interfaces:** Produces `DB.reaplicar_pontos(marcos: dict[str, dict]) -> int` (nº de linhas alteradas; ignora ids fora do config).
- [ ] Testes: muda pontos de um marco gravado; segunda chamada devolve 0; id desconhecido mantém pontos.
- [ ] Implementar; chamar no `setup_hook` antes de `revisao.start()` (a primeira revisão recalcula os níveis).

### Task 3: Imagem de conquistas
**Files:** Modify `cartao.py`; Test `tests/test_logica.py`.
**Interfaces:** Produces `cartao.desenhar_marcos(nacao: dict, concluidos: dict[str, float], marcos: list[dict], faixa: dict, proxima: dict|None, pontos: int, frac: float) -> BytesIO` (PNG). `nacao` = `{"nome"}`; `concluidos` = marco_id → timestamp.
- [ ] Testes: PNG válido com 0 marcos, com todos, com id fora do config, com nome de 200 caracteres; `cartao.contar_quadrinhos(...)` devolve `(dourados, cinzas)` = (n, 39-n).
- [ ] Implementar: cabeçalho, seção por categoria (cor + letra), ~5 quadrinhos/linha, dourado + data ou cinza, nome curto + pontos.

### Task 4: `/nacao ver` com a imagem
**Files:** Modify `cogs/nacoes.py`; Test `tests/test_carga.py`.
- [ ] Remover o campo de texto "Marcos"; gerar PNG com `asyncio.to_thread(cartao.desenhar_marcos, ...)`; anexar `discord.File(buf, "marcos.png")` e `e.set_image(url="attachment://marcos.png")`; título do campo de progresso mostra "X de 39 marcos".
- [ ] Teste de carga: chamar o callback de `ver` com objetos falsos, sem marcos e com todos → envia embed + arquivo.

### Task 5: Docs
- [ ] README e `ideia_bot_discord.md`: tabela nova de pontos/faixas, categoria Território, imagem. Rodar todas as suítes.
