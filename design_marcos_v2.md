# Bot de níveis: marcos v2 (peso da construção, expansão por cidades e tela de conquistas)

Design curto, 2026-12-15. Status: aguardando aprovação.

## Intenção
- A nação deve ser recompensada por **construir** (é o que mais custa tempo) e por **expandir território**, que é caro: 15 esmeraldas por chunk, 64 por bloco 3×3 (uma "cidade básica", a área de uma cidade no Recruits).
- O jogador precisa **ver o progresso** da nação como uma tela de conquistas (bloqueadas/desbloqueadas), em vez de uma lista de nomes.

## Objetivos / não-objetivos
Objetivos: (1) cada marco vale uma vez por nação (já é assim); (2) rebalancear pontos e faixas; (3) imagem de conquistas da nação; (4) construção pesa mais; (5) marcos de expansão em **cidades** (blocos 3×3).
Não-objetivos: o bot **não mede** chunks (a prova continua sendo print + aprovação do moderador); marco **não** é exclusivo (cada nação pode ter o mesmo marco); marcos **não** se repetem; o fluxo de pedido/aprovação não muda.
Anti-objetivo: um erro no `config.yaml` não pode derrubar ou subir nível de nação sem aviso.

## Decisões (do usuário)
- Uma vez por nação, todas as nações podem ter o mesmo marco.
- Imagem de conquistas (modelo B do mockup): quadrinhos dourados (concluído) e cinza (bloqueado), com os pontos.
- Território contado por **cidades** (bloco 3×3 = 1 cidade), não por chunk.

## Pontos (proposta aprovada por "pode escrever o design")
| Categoria | Marcos | Pontos |
|---|---|---|
| Fundação | 5 (1 pt cada) | 5 |
| **Construção** | 7 obras simples **4 pts** (vila, torre de vigia, oficina, prédio público, decoração da sede, farol, rota) + 4 obras grandes **6 pts** (forte/castelo, muralha, porto, monumento) | **52** (era 22) |
| Sobrevivência e economia | 4 × 2 pts | 8 |
| Guerra e pólvora | 7 (3 a 5 pts), sem mudança | 27 |
| Mar e expansão | 7 (3 a 5 pts), sem mudança | 31 |
| **Território** (nova) | 2 cidades 3 · 3 cidades 4 · 5 cidades 5 · 8 cidades 6 · 12 cidades 8 | **26** |
| **Total** | **39 marcos** | **149** (era 34 / 93) |

Custo de cada marco de território: 2 cidades ≈ 128 esmeraldas, 3 ≈ 192, 5 ≈ 320, 8 ≈ 512, 12 ≈ 768. A 1ª cidade já é o marco de Fundação "Fundou uma facção e comprou o primeiro território".

**Faixas** (as antigas × 1,6, mesma proporção do total): Desconhecida 0 · Modesta 13 · Relevante 29 · Influente 54 · Potência 83 · Superpotência 115.

Hoje o banco local tem 5 nações e 2 marcos aprovados (Fundação, 1 pt, sem mudança), então **nenhum nível muda** com a nova tabela.

## Tela de conquistas
- Anexada ao `/nacao ver` (substitui a lista em texto de nomes, que cortava em 1000 caracteres). O embed com pontos, nível e progresso continua.
- Imagem Pillow no estilo do cartão do ranking (cartao.py): cabeçalho (nação, faixa na cor, pontos, barra até o próximo nível, "X de 39 marcos"), uma seção por categoria com "n/total · pontos ganhos de pontos possíveis" e quadrinhos de ~5 por linha: **dourado + data** se concluído, **cinza** se bloqueado, sempre com o nome curto e os pontos. ~920 px de largura, ~1.250 px de altura.
- **Sem emoji** (a fonte do cartão não tem): identificação por cor da categoria e uma letra ou forma desenhada.
- Qualquer pessoa vê a de qualquer nação (mensagem pública, como o ranking).

## Abordagens consideradas
- **A. Lista em texto agrupada:** simples, mas com 39 linhas fica longa e sem cara de "conquista". Descartada.
- **B. Imagem de conquistas (escolhida):** parece conquistas de jogo; reaproveita o cartão do ranking. Custo: encurtar nomes.
- **C. Resumo + menu por categoria:** curta, mas exige componente interativo e o usuário preferiu a imagem. Descartada.
- **Pontos:** construção 4/6 (42% do total sem território) foi preferida a 3/5 (37%) para recompensar o tempo de construção.

## Constraints
- Moderador continua aprovando por print; o bot não lê o mapa do Recruits.
- A imagem tem de ser gerada rápido (sem bloquear o bot: gerar em segundo plano com `asyncio.to_thread`).
- Marcos já aprovados guardam os pontos no momento da aprovação (`marcos_concluidos.pontos`); mudar o config não altera esses pontos sozinho.

## Entregas (esboço, o plano detalha)
1. `config.yaml`: pontos novos, 5 marcos de Território, faixas novas, campo `curto` (nome curto, até ~28 caracteres) em cada marco.
2. Validação no carregamento do config: ids únicos, pontos inteiros positivos, faixas crescentes, todo marco com categoria; erro claro se falhar.
3. `db.reaplicar_pontos(marcos)`: no início do bot, atualiza `marcos_concluidos.pontos` pelo config (idempotente) e roda `recalcular_todas` para acertar níveis.
4. `cartao.py`: `desenhar_marcos(nacao, concluidos, marcos, faixa)` → PNG.
5. `cogs/nacoes.py`: `/nacao ver` anexa a imagem (nome do arquivo estável para `attachment://`).
6. Testes: config válido, `reaplicar_pontos`, renderização (quantidade de quadrinhos, dourado x cinza), `/nacao ver` sem marcos e com todos. README e documentos do bot atualizados.

## Minhas escolhas (confira)
- Categoria nova chamada **"Território"**; **mantive "Mar e expansão"** como está (diferente do que eu havia dito antes, porque os dois marcos de cerco ficariam sob um nome errado se virasse só "Mar").
- Conta de cidades: **chunks ÷ 9**, sem exigir blocos vizinhos; a prova é o print do mapa de claims.
- Nomes dos marcos de território: "Segunda cidade (2 cidades)", "Pequeno domínio (3)", "Região (5)", "Província (8)", "Grande domínio (12)".
- O ⭐ do anúncio hoje aparece para marcos com 5+ pontos; com os novos valores, obras grandes (6) também ganhariam ⭐. Deixo assim.

## Fica para quem constrói
Layout exato e cores da imagem, nomes curtos dos 39 marcos, texto das mensagens de erro, e se o recálculo roda só no início do bot ou também por comando de moderador.
