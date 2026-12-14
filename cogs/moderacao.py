import discord
from discord import app_commands
from discord.ext import commands

from cogs.util import autocomplete_nacao


class ModeracaoCog(commands.Cog):
    pontos = app_commands.Group(name="pontos", description="Ajustes de pontos (moderadores)")

    def __init__(self, bot):
        self.bot = bot
        self.svc = bot.svc

    @pontos.command(name="ajustar", description="(Moderador) Soma ou subtrai pontos de uma nação")
    @app_commands.describe(nacao="Nação", delta="Pontos (negativo para tirar)", motivo="Motivo do ajuste")
    async def ajustar(self, interaction: discord.Interaction, nacao: str, delta: int, motivo: str):
        svc = self.svc
        if not svc.eh_mod(interaction.user):
            return await interaction.response.send_message("Só moderadores.", ephemeral=True)
        n = svc.db.nacao_por_nome(nacao)
        if n is None:
            return await interaction.response.send_message("Nação não encontrada.", ephemeral=True)
        svc.db.adicionar_ajuste(n["id"], delta, motivo, interaction.user.id)
        total = svc.db.pontos(n["id"])
        await interaction.response.send_message(
            f"**{n['nome']}**: {delta:+d} pts ({motivo}). Total agora: {total}.", ephemeral=True
        )
        await svc.recalcular(interaction.guild, n)

    @ajustar.autocomplete("nacao")
    async def _ac(self, interaction, atual: str):
        return await autocomplete_nacao(interaction, atual)

    @app_commands.command(name="setup", description="(Administrador) Cria os cargos e canais do bot")
    @app_commands.describe(cargo_moderador="Cargo de moderador já existente (vazio = cria um novo)")
    @app_commands.default_permissions(administrator=True)
    async def setup(self, interaction: discord.Interaction, cargo_moderador: discord.Role = None):
        svc, db = self.svc, self.svc.db
        guild = interaction.guild
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("Só administradores.", ephemeral=True)
        await interaction.response.defer(ephemeral=True)
        feito = []

        # cargos de poder
        for i, f in enumerate(svc.faixas):
            if svc.role_faixa(guild, i):
                continue
            r = await guild.create_role(
                name=f"{f['emoji']} {f['nome']}",
                colour=discord.Colour.from_str(f["cor"]),
                reason="Setup do bot de nações",
            )
            db.kv_set(f"role_faixa_{i}", r.id)
            feito.append(f"cargo {r.name}")

        # cargo de moderador
        if cargo_moderador is not None:
            db.kv_set("role_moderador", cargo_moderador.id)
            feito.append(f"moderador = {cargo_moderador.name}")
        elif not guild.get_role(db.kv_int("role_moderador") or 0):
            r = await guild.create_role(name="Moderador de Nações", reason="Setup do bot de nações")
            db.kv_set("role_moderador", r.id)
            feito.append(f"cargo {r.name}")
        mod = guild.get_role(db.kv_int("role_moderador"))

        # canais
        cat_id = db.kv_int("categoria")
        categoria = guild.get_channel(cat_id) if cat_id else None
        if categoria is None:
            categoria = await guild.create_category("Nações")
            db.kv_set("categoria", categoria.id)
            feito.append("categoria Nações")

        eu = guild.me
        so_leitura = {
            guild.default_role: discord.PermissionOverwrite(send_messages=False, add_reactions=False),
            eu: discord.PermissionOverwrite(send_messages=True, embed_links=True, attach_files=True),
        }
        privado = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            mod: discord.PermissionOverwrite(view_channel=True, send_messages=True),
            eu: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, embed_links=True, attach_files=True
            ),
        }
        for chave, nome, perms in (
            ("pedidos", "marcos-pedidos", privado),
            ("anuncios", "niveis-anuncios", so_leitura),
            ("ranking", "ranking-nacoes", so_leitura),
        ):
            if svc.canal(guild, chave):
                continue
            c = await categoria.create_text_channel(nome, overwrites=perms)
            db.kv_set(f"canal_{chave}", c.id)
            feito.append(f"canal #{nome}")

        await svc.atualizar_ranking(guild)
        resumo = "\n".join(f"• {x}" for x in feito) or "Nada novo: tudo já estava criado."
        await interaction.followup.send(
            f"Setup concluído.\n{resumo}\n\n"
            "Próximos passos: dê o cargo de moderador a quem vai aprovar, "
            "e cadastre as nações com `/nacao criar`.",
            ephemeral=True,
        )


async def setup(bot):
    await bot.add_cog(ModeracaoCog(bot))
