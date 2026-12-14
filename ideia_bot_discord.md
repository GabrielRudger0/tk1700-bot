# TK1700 — Bot de níveis de poder das nações (Discord)

Documento de ideia. **O código já foi escrito** nesta pasta (veja [README.md](README.md) para instalar e rodar). Foi testado só em lógica e carga, sem conectar ao Discord.

## 1. Objetivo

Servidor Minecraft "Totalen Krieg 1700" (1.20.1, século XVIII, mosquetes, canhões, navios, facções e cercos). No Discord, cada **nação** (facção) completa **marcos de civilização**. Cada marco vale pontos, e a soma define um **cargo de poder** (estilo Total War: emergente, fraca, forte...). O bot automatiza o registro dos marcos, a aprovação por moderadores, a troca de cargo e o ranking.

Fora do escopo da primeira versão: detectar marcos automaticamente pelo log do servidor Minecraft. Tudo é registrado manualmente pelo Discord.

## 2. Cargos de poder

| Cargo | Pontos | Cor sugerida | Leitura |
|---|---|---|---|
| 🌱 Desconhecida | 0–14 | cinza | recém-fundada, ninguém ouviu falar |
| 🪵 Modesta | 15–34 | marrom | tem base, mas depende de outros |
| 🏘️ Relevante | 35–64 | verde | economia e defesa funcionando; já é notada |
| ⚔️ Influente | 65–99 | azul | exército, comércio e alguma expansão |
| 👑 Potência | 100–139 | roxo | domina uma região e tem alcance no mar |
| 🌍 Superpotência | 140+ | dourado | domina várias frentes ao mesmo tempo |

O máximo da lista abaixo é **180 pontos**; Superpotência começa em ~78% disso. Se a lista de marcos mudar, recalcular as faixas.

## 3. Marcos e pontos

Pesos: Fundação 1 · Construção, Sobrevivência, Cultura e Exploração 2 · Guerra e Mar 3 · **Épicos 5**. Cada marco vale **uma vez por nação**.

### Fundação (1 pt cada, total 5)
- Escolheu um lugar no mundo
- Fundou uma facção e comprou o primeiro território (claim)
- Construiu a sede da facção
- Contratou os primeiros recrutas
- Contratou o primeiro trabalhador (Workers)

### Construção (2 pts cada, total 42)
- Construiu uma vila com mais de 5 casas
- Construiu um forte ou castelo
- Cercou o território com muralha
- Ergueu uma torre de vigia
- Construiu um porto com cais
- Construiu uma oficina (ferraria, carpintaria ou moinho)
- Construiu um prédio público (igreja, mercado ou taverna)
- Decorou a sede com pinturas e estandartes
- Construiu um farol
- Ergueu um monumento
- Construiu uma rota para uma nação
- Construiu uma ponte sobre um rio ou estreito
- Construiu uma praça central com poço ou fonte
- Construiu um moinho de vento funcional
- Construiu um forte costeiro com canhões apontados para o mar
- Construiu uma mina com escoras e iluminação
- Construiu uma fazenda com celeiro e cercados
- Construiu um estaleiro
- Construiu uma biblioteca ou arquivo
- Construiu uma prisão ou masmorra
- Construiu um cemitério ou mausoléu

### Sobrevivência e economia (2 pts cada, total 20)
- Criou um rebanho com raça e genética
- Conservou alimento com sal
- Comercializou mercadorias com outro jogador
- Exportou mercadorias para outra facção
- Montou uma frota pesqueira ou pesqueiro
- Plantou e colheu uma lavoura de milho
- Abriu uma taverna e serviu comida e bebida
- Cobrou imposto ou tributo de alguém
- Montou um armazém com estoque organizado
- Fez uma troca de mercadorias entre continentes

### Guerra e pólvora (total 51)
Épicos (5 pts):
- Formou um exército de 10 recrutas
- Conquistou um território inimigo
- Mediou a paz

Comuns (3 pts):
- Armou-se com um mosquete
- Montou um canhão
- Cercou um território inimigo
- Venceu um duelo de honra
- Derrotou um bando de bandidos ou saqueadores
- Formou uma cavalaria
- Defendeu o território contra um ataque
- Equipou um esquadrão inteiro com mosquetes
- Nomeou um comandante ou general
- Sofreu um cerco e resistiu
- Rendeu-se e negociou os termos
- Condecorou um soldado ou jogador

### Mar e expansão (total 31)
Épicos (5 pts):
- Cruzou o oceano até outro continente
- Colonizou/influenciou um local em outro continente
- Venceu uma batalha naval
- Venceu um cerco a uma cidade inimiga
- Venceu um cerco iniciado por uma nação inimiga

Comuns (3 pts):
- Construiu um navio
- Mapeou uma ilha nova

### Cultura e diplomacia (total 17)
Épico (5 pts):
- Assinou um tratado ou aliança

Comuns (2 pts):
- Criou o brasão e a bandeira da facção
- Enviou um embaixador a outra nação
- Realizou uma festa ou celebração
- Escreveu a história ou as leis da facção
- Compôs um hino ou canção da facção
- Pintou um retrato do líder da facção

### Exploração e descoberta (2 pts cada, total 14)
- Escalou o pico mais alto do continente
- Atravessou um deserto
- Desembarcou numa ilha nunca vista
- Chegou ao limite do mapa
- Mapeou um continente inteiro
- Descobriu um local lendário
- Alcançou o polo

### A decidir
- "Sobreviveu a um inverno inteiro" e "Curou uma doença" estavam na lista original e foram retirados pelo dono. Confirmar se voltam (2 pts cada).
- Marcos de acordo entre jogadores (comércio, tratado, imposto, rendição) precisam de confirmação do outro lado ou de um moderador; o servidor não verifica isso sozinho.
- Marcos de guerra dependem das regras do servidor: cerco exige 10 recrutas por 10 minutos e o dono do território online (`SiegeRequiresOwnerOnline=true`). Não foi testado se Smallships e Colonial Cannons permitem batalha naval entre navios, nem se o mod Salt conserva comida.

## 4. Regras de pontuação

- Um marco vale uma vez por nação, mesmo que vários jogadores o façam.
- Perdas tiram pontos (opcional): perder território −5; perder um cerco −3; ficar sem sede faz a nação cair um nível.
- Ninguém cai mais de um nível por semana, para uma derrota não zerar o progresso.
- A pontuação nunca fica abaixo de 0.

## 5. Funcionalidades do bot

| Comando / ação | Quem usa | O que faz |
|---|---|---|
| `/marco registrar` | jogador da nação | escolhe o marco numa lista, anexa um print e uma nota opcional; cria um pedido no canal de moderação |
| Botões **Aprovar** / **Recusar** | moderador | aprovar soma os pontos e registra quem aprovou; recusar avisa a nação |
| troca de cargo automática | bot | ao cruzar a faixa, remove o cargo antigo, dá o novo e avisa num canal de anúncios |
| `/nacao ver [nome]` | todos | pontos, cargo atual, marcos feitos e quanto falta para o próximo nível |
| `/ranking` | todos | lista das nações por pontos; mensagem fixa atualizada num canal |
| `/pontos ajustar` | moderador | soma ou subtrai pontos com motivo (perdas, correções); fica no histórico |
| `/marco desfazer` | moderador | remove um marco aprovado por engano |

Regras: o bot impede registrar o mesmo marco duas vezes para a mesma nação; só moderadores aprovam; todo ajuste fica gravado (quem, quando, motivo).

## 6. Decisões em aberto

1. **Como identificar a nação.** Recomendado: **um cargo do Discord por nação**. O bot associa o jogador à nação pelo cargo. Alternativa: cadastro próprio do bot (`/nacao criar`, `/nacao entrar`), mais trabalho.
2. **Cargo de moderador** que pode aprovar marcos e ajustar pontos.
3. **Canais:** pedidos de marco (moderação), anúncios de nível, ranking.
4. **Onde roda:** no PC enquanto testa; depois num VPS ou na própria máquina do servidor, porque o bot precisa ficar ligado.

## 7. Arquitetura sugerida

- Python 3.11+ com `discord.py` (slash commands e botões).
- Dados em **SQLite** (um arquivo local).
- Marcos, pontos e faixas num arquivo de configuração `config.yaml`, para ajustar sem mexer no código.
- Token em `.env`, **nunca** versionado (colocar no `.gitignore`).

Estrutura de pastas:

```
tk1700_bot/
  bot.py              # inicialização, carrega os módulos
  config.yaml         # marcos, pontos, faixas, ids de canais/cargos
  .env                # DISCORD_TOKEN=...   (não versionar)
  requirements.txt    # discord.py, pyyaml, python-dotenv
  cogs/
    marcos.py         # /marco registrar, aprovação, desfazer
    nacoes.py         # /nacao, /ranking
    moderacao.py      # /pontos ajustar
  db.py               # acesso ao SQLite
```

Esquema do banco:

```
nacoes(id, nome, role_id, pontos)
marcos_concluidos(id, nacao_id, marco_id, pontos, aprovado_por, data, print_url)
ajustes(id, nacao_id, delta, motivo, feito_por, data)
pedidos(id, nacao_id, marco_id, autor_id, print_url, nota, status, mensagem_id)
```

Exemplo de `config.yaml`:

```yaml
faixas:
  - {nome: "Desconhecida",   min: 0,   role_id: 0}
  - {nome: "Modesta",        min: 15,  role_id: 0}
  - {nome: "Relevante",      min: 35,  role_id: 0}
  - {nome: "Influente",      min: 65,  role_id: 0}
  - {nome: "Potência",       min: 100, role_id: 0}
  - {nome: "Superpotência",  min: 140, role_id: 0}
canais:
  pedidos: 0
  anuncios: 0
  ranking: 0
moderador_role_id: 0
marcos:
  - {id: lugar_mundo,  categoria: Fundação,  nome: "Escolheu um lugar no mundo", pontos: 1}
  - {id: conquista,    categoria: Guerra,    nome: "Conquistou um território inimigo", pontos: 5}
  # ... um item por marco da seção 3
```

## 8. Passo a passo para criar o aplicativo no Discord

(Isso só o dono do servidor consegue fazer.)

1. Em discord.com/developers/applications, criar **New Application**.
2. Na aba **Bot**, criar o bot e copiar o **token** (guardar só no `.env`).
3. Convidar o bot ao servidor pelo link de **OAuth2 → URL Generator** com os escopos `bot` e `applications.commands`, e as permissões **Manage Roles**, **Manage Channels**, **View Channels**, **Send Messages**, **Embed Links**, **Attach Files** e **Read Message History**. No Bot, ligue também o **Server Members Intent**.
4. No servidor, o cargo do bot precisa ficar **acima** dos cargos de poder (senão ele não consegue atribuí-los).
5. Criar os 6 cargos de poder, o cargo de moderador e os canais, e copiar os IDs para o `config.yaml` (Discord → Configurações → Avançado → Modo desenvolvedor → clicar com o botão direito → Copiar ID).

## 9. Ordem de implementação

1. Esqueleto: `bot.py` conecta, carrega `config.yaml`, cria o banco.
2. `/marco registrar` com lista de marcos e pedido no canal de moderação.
3. Botões Aprovar/Recusar, soma de pontos e proteção contra duplicados.
4. Troca automática de cargo e anúncio.
5. `/nacao` e `/ranking`.
6. `/pontos ajustar`, `/marco desfazer` e histórico.
7. Rodar em modo de teste com uma nação fictícia antes de abrir ao servidor.

## 10. Texto pronto para o canal de regras

```
**Níveis de poder das nações**
Cada marco concluído vale pontos. A soma define o cargo da sua nação.

🌱 **Desconhecida**: 0–14
🪵 **Modesta**: 15–34
🏘️ **Relevante**: 35–64
⚔️ **Influente**: 65–99
👑 **Potência**: 100–139
🌍 **Superpotência**: 140+

Marcos comuns: 1 a 3 pts. Marcos épicos: 5 pts.
Perder território ou cerco tira pontos.
```

## 11. Instruções para o Claude que for implementar

- Responder em português do Brasil.
- Não pedir nem imprimir o token do bot; ele fica só no `.env`.
- Antes de codar, confirmar com o usuário as decisões em aberto da seção 6.
- Não afirmar que algo funciona sem rodar: testar com um servidor Discord de teste e uma nação fictícia.
- Manter marcos, pontos e faixas só em `config.yaml`, nunca no código.
