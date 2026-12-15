# Bot de níveis de poder das nações (TK1700)

O bot já está programado e passou nos testes de lógica e de carga (sem Discord). **Falta só ligar ao seu servidor**: criar o aplicativo no Discord, colocar o token e rodar. A ideia completa está em [ideia_bot_discord.md](ideia_bot_discord.md).

## 1. Criar o aplicativo no Discord (só você pode fazer)

1. Abra https://discord.com/developers/applications e clique em **New Application**.
2. Menu **Bot**:
   - **Reset Token** e copie o token (aparece uma vez).
   - Em **Privileged Gateway Intents**, ligue **Server Members Intent** (obrigatório, para o bot enxergar os cargos dos jogadores).
3. Menu **OAuth2 → URL Generator**:
   - Scopes: `bot` e `applications.commands`.
   - Permissões do bot: **Manage Roles**, **Manage Channels**, **View Channels**, **Send Messages**, **Embed Links**, **Attach Files**, **Read Message History**.
   - Abra o link gerado e adicione o bot ao seu servidor.
4. No Discord, em **Configurações do servidor → Cargos**, arraste o cargo do bot para **o topo da lista** (ele só consegue dar cargos que estejam abaixo do dele).

## 2. Instalar e rodar

Precisa do Python 3.11 ou mais novo.

```
cd tk1700_bot
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
```

Abra o `.env` e cole o token em `DISCORD_TOKEN`. Para os comandos aparecerem na hora, preencha também `GUILD_ID` (Discord → Configurações → Avançado → Modo desenvolvedor; depois clique com o botão direito no ícone do servidor → Copiar ID do servidor).

Para ligar, dê dois cliques em `iniciar.bat` (ou rode `.venv\Scripts\python bot.py`). A janela precisa ficar aberta enquanto o bot funciona.

## 3. Primeiro uso no Discord

1. `/setup`: cria os 6 cargos de poder, o cargo **Moderador de Nações** e a categoria **Nações** com os canais `#marcos-pedidos` (só moderação), `#niveis-anuncios` e `#ranking-nacoes`. Para usar um cargo de moderador que já existe, passe-o no campo `cargo_moderador`.
2. Dê o cargo de moderador a quem vai aprovar.
3. Crie um cargo do Discord para cada nação e cadastre com `/nacao criar nome:<nome> cargo:<@cargo>`. Quem tiver aquele cargo passa a pertencer à nação.
4. Os jogadores usam `/marco registrar` (escolhem o marco, anexam um print) e os moderadores aprovam pelos botões no canal de pedidos.

## Rodar em segundo plano (Windows)

Para o bot ficar ligado sem janela aberta:

| Arquivo | O que faz |
|---|---|
| `iniciar_segundo_plano.vbs` | liga o bot escondido (dois cliques). O registro continua em `bot.log` |
| `parar_bot.bat` | desliga o bot que está em segundo plano |
| `iniciar_com_o_windows.bat` | cria um atalho na pasta Inicializar: o bot abre sozinho quando você entra no Windows |

Rode o `iniciar.bat` **uma vez** antes, para preparar o ambiente. O bot não deixa abrir duas cópias ao mesmo tempo (a segunda se encerra e avisa no `bot.log`). Segundo plano só vale enquanto o PC estiver ligado e sem suspender; para ficar no ar sempre, use um servidor (VPS).

## Comandos

| Comando | Quem | O que faz |
|---|---|---|
| `/setup` | administrador | cria cargos e canais (pode rodar de novo sem duplicar) |
| `/nacao criar` / `/nacao remover` | moderador | cadastra ou apaga uma nação |
| `/nacao ver [nome]` | todos | pontos, nível, quanto falta e a tela de conquistas (imagem: dourado = feito, cinza = bloqueado) |
| `/ranking` | todos | ranking das nações (também fica fixo no canal de ranking) |
| `/marco registrar` | jogador da nação | pede aprovação de um marco, com print |
| `/marco desfazer` | moderador | remove um marco aprovado por engano |
| `/pontos ajustar` | moderador | soma ou tira pontos, com motivo (perdas, correções) |

## Regras embutidas

- Um marco vale uma vez por nação e não aceita pedido duplicado.
- Os pontos nunca ficam abaixo de 0.
- A nação sobe de nível na hora, mas cai no máximo **1 nível a cada 7 dias**.
- Marcos, pontos e faixas ficam no `config.yaml`: dá para mudar sem mexer no código (reinicie o bot depois).
- O banco é o arquivo `tk1700.db` (faça cópia dele de vez em quando; ele não vai para o GitHub).

## Testes

```
.venv\Scripts\python tests\test_logica.py
.venv\Scripts\python tests\test_carga.py
```

Os testes não conectam ao Discord. O que **não foi testado**: o funcionamento real com o Discord (criação de cargos e canais, botões, envio de imagem e troca de cargos nos membros). Teste primeiro num servidor Discord só seu, com uma nação fictícia.

## Segurança

- O token vive só no `.env`, que está no `.gitignore`. Nunca o cole em chat nem o suba para o GitHub. Se vazar, use **Reset Token** no Developer Portal.

## Marcos v2 (2026-12-15)
- `config.yaml` agora tem 39 marcos / 149 pts: Construção pesa 4 (obras grandes 6) e há a categoria **Território**, contada em cidades (bloco 3×3 chunks). Faixas: 0 / 13 / 29 / 54 / 83 / 115.
- Cada marco tem `curto` (até 28 caracteres) para a imagem de conquistas.
- O bot valida o `config.yaml` ao iniciar (`configuracao.py`) e não sobe se houver erro, dizendo qual.
- Ao iniciar, `db.reaplicar_pontos` ajusta os pontos já gravados ao config atual (idempotente). Marco que saiu do config mantém os pontos.
- Detalhes: `design_marcos_v2.md` e `plano_marcos_v2.md`.
