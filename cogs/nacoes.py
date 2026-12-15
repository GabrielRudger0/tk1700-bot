import asyncio
import io
import os

import discord
from discord import app_commands
from discord.ext import commands

from cogs.util import autocomplete_nacao
import cartao
from niveis import barra_progresso, fracao_progresso, proximo_nivel
from ranking_view import RankingView
from servico import PASTA_EMBLEMAS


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
        e.add_field(name="Pontos", value=f"**{pontos}**")
        e.add_field(
            name="Próximo nível",
            value=f"{svc.nome_faixa(idx + 1)}: faltam **{falta}** pts" if prox else "Nível máximo 👑",
        )
        e.add_field(
            name="Progresso", value=f"`{barra_progresso(pontos, idx, svc.faixas)}`", inline=False
        )
        feitos = {f["marco_id"]: f["data"] for f in svc.db.marcos_da_nacao(n["id"])}
        prox_txt = (
            f"Próximo nível: {svc.faixas[idx + 1]['nome']} (faltam {falta} pts)"
            if prox else "Nível máximo"
        )
        await interaction.response.defer()  # a imagem leva um instante para ficar pronta
        buf = await asyncio.to_thread(
            cartao.desenhar_marcos, n["nome"], feitos, svc.cfg["marcos"], svc.faixas[idx],
            pontos, fracao_progresso(pontos, idx, svc.faixas), prox_txt,
        )
        e.set_image(url="attachment://marcos.png")
        return await interaction.followup.send(embed=e, file=discord.File(buf, "marcos.png"))

    @ver.autocomplete("nome")
    async def _ac_ver(self, interaction, atual: str):
        return await autocomplete_nacao(interaction, atual)

    @remover.autocomplete("nome")
    async def _ac_rem(self, interaction, atual: str):
        return await autocomplete_nacao(interaction, atual)

    @nacao.command(name="emblema", description="Define a imagem (brasão ou bandeira) da nação no ranking")
    @app_commands.describe(nome="Nação (vazio = a sua)", imagem="Imagem do brasão ou da bandeira")
    async def emblema(self, interaction: discord.Interaction, imagem: discord.Attachment, nome: str = None):
        svc = self.svc
        if nome:
            n = svc.db.nacao_por_nome(nome)
        else:
            lista = svc.nacao_do_membro(interaction.user)
            n = lista[0] if lista else None
        if n is None:
            return await interaction.response.send_message("Nação não encontrada.", ephemeral=True)
        eh_da_nacao = any(x["id"] == n["id"] for x in svc.nacao_do_membro(interaction.user))
        if not (svc.eh_mod(interaction.user) or eh_da_nacao):
            return await interaction.response.send_message(
                "Só moderadores ou membros da própria nação podem mudar o emblema.", ephemeral=True
            )
        if not (imagem.content_type or "").startswith("image/") or imagem.size > 5_000_000:
            return await interaction.response.send_message(
                "Envie uma imagem (PNG ou JPG) de até 5 MB.", ephemeral=True
            )
        await interaction.response.defer(ephemeral=True)
        try:
            from PIL import Image, ImageOps

            img = Image.open(io.BytesIO(await imagem.read())).convert("RGBA")
            img = ImageOps.fit(img, (256, 256), Image.LANCZOS)
            os.makedirs(PASTA_EMBLEMAS, exist_ok=True)
            img.save(svc.caminho_emblema(n["id"]), "PNG")
        except Exception:
            return await interaction.followup.send("Não consegui ler essa imagem.", ephemeral=True)
        await interaction.followup.send(f"Emblema de **{n['nome']}** atualizado. ✅", ephemeral=True)
        await svc.atualizar_ranking(interaction.guild)

    @emblema.autocomplete("nome")
    async def _ac_emb(self, interaction, atual: str):
        return await autocomplete_nacao(interaction, atual)

    @app_commands.command(name="ranking", description="Ranking das nações por pontos")
    async def ranking(self, interaction: discord.Interaction):
        arquivo, paginas, pagina = self.svc.arquivo_ranking(0)
        view = RankingView(self.svc, interaction.user.id, pagina, paginas) if paginas > 1 else discord.utils.MISSING
        await interaction.response.send_message(file=arquivo, view=view)


async def setup(bot):
    await bot.add_cog(NacoesCog(bot))
