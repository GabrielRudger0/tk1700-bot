import logging
import logging.handlers
import os
import socket
import sys

import discord
import yaml
from discord.ext import commands, tasks
from dotenv import load_dotenv

from configuracao import carregar_config
from db import DB
from ranking_view import RankingMaisView
from servico import Servico

BASE = os.path.dirname(os.path.abspath(__file__))


def configurar_log():
    """Log no console e em bot.log (o token nunca é escrito)."""
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    raiz = logging.getLogger()
    raiz.setLevel(logging.INFO)
    if sys.stderr is not None:  # em segundo plano (pythonw) não há console
        console = logging.StreamHandler()
        console.setFormatter(fmt)
        raiz.addHandler(console)
    arquivo = logging.handlers.RotatingFileHandler(
        os.path.join(BASE, "bot.log"), maxBytes=500_000, backupCount=2, encoding="utf-8"
    )
    arquivo.setFormatter(fmt)
    raiz.addHandler(arquivo)


log = logging.getLogger("tk1700")


class TKBot(commands.Bot):
    def __init__(self, cfg, guild_id):
        intents = discord.Intents.default()
        intents.members = True  # precisa estar ligado no Developer Portal
        super().__init__(command_prefix="!", intents=intents)
        self.cfg = cfg
        self.guild_id = guild_id
        self.db = DB(os.path.join(BASE, "tk1700.db"))
        self.svc = Servico(self, self.db, cfg)

    async def setup_hook(self):
        for ext in ("cogs.marcos", "cogs.nacoes", "cogs.moderacao"):
            await self.load_extension(ext)
        mudou = self.db.reaplicar_pontos(self.svc.marcos)
        if mudou:
            log.info("Pontos de %d marco(s) gravados foram atualizados pelo config.yaml", mudou)
        self.add_view(RankingMaisView(self.svc))
        if self.guild_id:
            g = discord.Object(id=self.guild_id)
            self.tree.copy_global_to(guild=g)
            await self.tree.sync(guild=g)
        else:
            await self.tree.sync()
        horas = self.cfg["regras"]["intervalo_revisao_horas"]
        self.revisao.change_interval(hours=horas)
        self.revisao.start()

    async def on_ready(self):
        log.info("Conectado como %s", self.user)

    async def on_member_update(self, antes, depois):
        if antes.roles != depois.roles:
            await self.svc.sincronizar_membro(depois)

    async def on_member_join(self, member):
        await self.svc.sincronizar_membro(member)

    @tasks.loop(hours=6)
    async def revisao(self):
        for g in self.guilds:
            await self.svc.recalcular_todas(g)

    @revisao.before_loop
    async def antes_revisao(self):
        await self.wait_until_ready()


PORTA_TRAVA = 47213
_trava = None  # mantém a porta aberta enquanto o bot roda


def garantir_instancia_unica():
    """Impede dois bots ao mesmo tempo (eles responderiam em dobro)."""
    global _trava
    t = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        t.bind(("127.0.0.1", PORTA_TRAVA))
    except OSError:
        log.error("O bot já está rodando (outra janela ou em segundo plano). Feche o outro antes.")
        raise SystemExit(1)
    _trava = t


def main():
    configurar_log()
    garantir_instancia_unica()
    env = os.path.join(BASE, ".env")
    log.info("Python %s | discord.py %s", sys.version.split()[0], discord.__version__)
    log.info("Pasta do bot: %s", BASE)
    log.info(".env existe: %s", os.path.isfile(env))
    load_dotenv(env)
    token = os.getenv("DISCORD_TOKEN", "").strip()
    guild_id = os.getenv("GUILD_ID", "").strip()
    # diagnóstico sem revelar o token: só tamanho e formato
    log.info(
        "DISCORD_TOKEN: %s | tamanho=%d | tem aspas=%s | formato de token=%s",
        "preenchido" if token else "VAZIO",
        len(token),
        token[:1] in "\"'" if token else False,
        token.count(".") == 2,
    )
    log.info("GUILD_ID: %r (só números: %s)", guild_id, guild_id.isdigit() if guild_id else "vazio")
    if not token or token.startswith("cole_"):
        log.error("Preencha DISCORD_TOKEN no arquivo .env")
        raise SystemExit(1)
    if guild_id and not guild_id.isdigit():
        log.error("GUILD_ID deve ter só números")
        raise SystemExit(1)
    try:
        cfg = carregar_config(os.path.join(BASE, "config.yaml"))
    except ValueError as e:
        log.error("%s", e)
        raise SystemExit(1)
    bot = TKBot(cfg, int(guild_id) if guild_id else None)
    try:
        bot.run(token, log_handler=None)
    except discord.LoginFailure:
        log.error("Token recusado pelo Discord (incompleto, com espaço ou já resetado).")
        raise SystemExit(1)
    except discord.Forbidden as e:
        if e.code == 50001:
            log.error(
                "Sem acesso ao servidor do GUILD_ID. O bot nao foi convidado para esse servidor "
                "(ou foi sem o escopo 'applications.commands'), ou o GUILD_ID e de outro servidor. "
                "Convide o bot de novo pelo link do OAuth2 URL Generator com os escopos 'bot' e "
                "'applications.commands' e confira o GUILD_ID."
            )
        else:
            log.exception("Acesso negado pelo Discord")
        raise SystemExit(1)
    except discord.PrivilegedIntentsRequired:
        log.error("Ligue o 'Server Members Intent' no Developer Portal (aba Bot).")
        raise SystemExit(1)
    except Exception:
        log.exception("O bot parou por um erro inesperado")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
