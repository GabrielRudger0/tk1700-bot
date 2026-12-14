import discord
from discord import app_commands
from discord.ext import commands

from cogs.util import autocomplete_nacao
from niveis import proximo_nivel


class NacoesCog(commands.Cog):
    nacao = app_commands.Group(name="nacao", description="Nações e seus níveis de poder")

    def __init__(self, bot):
        self.bot = bot
        self.svc = bot.svc

    @nacao.command(name="criar", description="(Moderador) Cadastra uma nação ligada a um cargo do Discord")
    @app_commands.describe(nome="Nome da nação", cargo="Cargo que identifica os membros da nação")
    async def criar(self, interaction: discord.Interaction, nome: str, cargo: discord.Role):
        svc = self.svc
        if not svc.eh_mod(interaction.user):
            return await interaction.response.send_message("Só moderadores.", ephemeral=True)
        if svc.db.nacao_por_nome(nome):
            return await interaction.response.send_message("Já existe uma nação com esse nome.", ephemeral=True)
        if svc.db.nacao_por_roles([cargo.id]):
            return await interaction.response.send_message("Esse cargo já está ligado a outra nação.", ephemeral=True)
        nid = svc.db.criar_nacao(nome, cargo.id)
        await interaction.response.send_message(
            f"Nação **{nome}** criada, ligada ao cargo {cargo.mention}.", ephemeral=True
        )
        await svc.sincronizar_nacao(interaction.guild, svc.db.nacao(nid))
        await svc.atualizar_ranking(interaction.guild)

    @nacao.command(name="remover", description="(Moderador) Apaga uma nação e todo o histórico dela")
    @app_commands.describe(nome="Nação a apagar")
    async def remover(self, interaction: discord.Interaction, nome: str):
        svc = self.svc
        if not svc.eh_mod(interaction.user):
            return await interaction.response.send_message("Só moderadores.", ephemeral=True)
        n = svc.db.nacao_por_nome(nome)
        if n is None:
            return await interaction.response.send_message("Nação não encontrada.", ephemeral=True)
        svc.db.remover_nacao(n["id"])
        await interaction.response.send_message(f"Nação **{n['nome']}** removida.", ephemeral=True)
        await svc.atualizar_ranking(interaction.guild)

    @nacao.command(name="ver", description="Mostra pontos, nível e marcos de uma nação")
    @app_commands.describe(nome="Nação (vazio = a sua)")
    async def ver(self, interaction: discord.Interaction, nome: str = None):
        svc = self.svc
        if nome:
            n = svc.db.nacao_por_nome(nome)
        else:
            lista = svc.nacao_do_membro(interaction.user)
            n = lista[0] if lista else None
        if n is None:
            return await interaction.response.send_message("Nação não encontrada.", ephemeral=True)
        pontos = svc.db.pontos(n["id"])
        idx = n["nivel_idx"]
        prox, falta = proximo_nivel(idx, pontos, svc.faixas)
        e = discord.Embed(title=f"{svc.nome_faixa(idx)} · {n['nome']}", color=int(svc.faixas[idx]["cor"][1:], 16))
        e.add_field(name="Pontos", value=str(pontos))
        e.add_field(
            name="Próximo nível",
            value=f"{svc.nome_faixa(idx + 1)}: faltam {falta} pts" if prox else "Nível máximo",
        )
        feitos = svc.db.marcos_da_nacao(n["id"])
        if feitos:
            nomes = [svc.marcos.get(f["marco_id"], {"nome": f["marco_id"]})["nome"] for f in feitos]
            txt = "\n".join(f"• {t}" for t in nomes)
            e.add_field(name=f"Marcos ({len(feitos)})", value=txt[:1000], inline=False)
        await interaction.response.send_message(embed=e)

    @ver.autocomplete("nome")
    async def _ac_ver(self, interaction, atual: str):
        return await autocomplete_nacao(interaction, atual)

    @remover.autocomplete("nome")
    async def _ac_rem(self, interaction, atual: str):
        return await autocomplete_nacao(interaction, atual)

    @app_commands.command(name="ranking", description="Ranking das nações por pontos")
    async def ranking(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self.svc.embed_ranking())


async def setup(bot):
    await bot.add_cog(NacoesCog(bot))
