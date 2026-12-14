import logging
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from cogs.util import autocomplete_nacao

log = logging.getLogger("tk1700")
VERDE, VERMELHO, AMARELO = 0x2ECC71, 0xE74C3C, 0xF1C40F


def embed_pedido(svc, pedido, nacao, arquivo=None, status="pendente", por=None):
    marco = svc.marcos.get(pedido["marco_id"], {"nome": pedido["marco_id"], "categoria": "?", "pontos": 0})
    cor = {"pendente": AMARELO, "aprovado": VERDE, "recusado": VERMELHO}[status]
    e = discord.Embed(title=f"📜 {marco['nome']}", color=cor)
    e.add_field(name="Nação", value=nacao["nome"])
    e.add_field(name="Categoria", value=marco["categoria"])
    e.add_field(name="Pontos", value=str(marco["pontos"]))
    e.add_field(name="Pedido por", value=f"<@{pedido['autor_id']}>")
    if pedido["nota"]:
        e.add_field(name="Nota", value=pedido["nota"][:1000], inline=False)
    if arquivo is not None:
        e.set_image(url=f"attachment://{arquivo.filename}")
    if status == "pendente":
        e.set_footer(text=f"Pedido #{pedido['id']} · aguardando moderação")
    else:
        rotulo = "Aprovado" if status == "aprovado" else "Recusado"
        e.set_footer(text=f"Pedido #{pedido['id']} · {rotulo} por {por}")
    return e


class PedidoView(discord.ui.View):
    def __init__(self, svc, pedido_id):
        super().__init__(timeout=None)
        self.svc = svc
        self.pedido_id = pedido_id
        ok = discord.ui.Button(
            label="Aprovar", style=discord.ButtonStyle.success, custom_id=f"pedido:aprovar:{pedido_id}"
        )
        no = discord.ui.Button(
            label="Recusar", style=discord.ButtonStyle.danger, custom_id=f"pedido:recusar:{pedido_id}"
        )
        ok.callback = self.aprovar
        no.callback = self.recusar
        self.add_item(ok)
        self.add_item(no)

    async def aprovar(self, interaction):
        await self._decidir(interaction, True)

    async def recusar(self, interaction):
        await self._decidir(interaction, False)

    async def _decidir(self, interaction, aprovar):
        svc = self.svc
        if not svc.eh_mod(interaction.user):
            return await interaction.response.send_message(
                "Só moderadores podem decidir pedidos.", ephemeral=True
            )
        p = svc.db.pedido(self.pedido_id)
        if p is None or p["status"] != "pendente":
            return await interaction.response.send_message("Este pedido já foi decidido.", ephemeral=True)
        nacao = svc.db.nacao(p["nacao_id"])
        marco = svc.marcos.get(p["marco_id"])
        if aprovar:
            if marco is None:
                return await interaction.response.send_message(
                    "Esse marco não existe mais no config.yaml.", ephemeral=True
                )
            if svc.db.marco_feito(nacao["id"], p["marco_id"]):
                svc.db.fechar_pedido(p["id"], "recusado")
                emb = embed_pedido(svc, p, nacao, status="recusado", por="sistema (já concluído)")
                if interaction.message.attachments:
                    emb.set_image(url=f"attachment://{interaction.message.attachments[0].filename}")
                await interaction.response.edit_message(embed=emb, view=None)
                return
            url = interaction.message.jump_url
            svc.db.adicionar_marco(nacao["id"], p["marco_id"], marco["pontos"], interaction.user.id, url)
        svc.db.fechar_pedido(p["id"], "aprovado" if aprovar else "recusado")
        emb = embed_pedido(
            svc, p, nacao, status="aprovado" if aprovar else "recusado", por=interaction.user.display_name
        )
        # Aponta o embed de novo para o anexo da própria mensagem (attachment://), senão o Discord
        # mostra o anexo solto e a imagem do embed ao mesmo tempo (imagem duplicada).
        if interaction.message.attachments:
            emb.set_image(url=f"attachment://{interaction.message.attachments[0].filename}")
        await interaction.response.edit_message(embed=emb, view=None)
        if aprovar:
            await svc.anunciar_marco(interaction.guild, nacao, marco, p["autor_id"])
            await svc.recalcular(interaction.guild, nacao)
        # avisa quem pediu (se o DM estiver aberto)
        try:
            autor = interaction.guild.get_member(p["autor_id"]) or await interaction.guild.fetch_member(
                p["autor_id"]
            )
            nome = marco["nome"] if marco else p["marco_id"]
            txt = "aprovado ✅" if aprovar else "recusado ❌"
            await autor.send(f"Seu pedido **{nome}** ({nacao['nome']}) foi {txt}.")
        except (discord.Forbidden, discord.HTTPException):
            pass


class MarcosCog(commands.Cog):
    marco = app_commands.Group(name="marco", description="Marcos de civilização das nações")

    def __init__(self, bot):
        self.bot = bot
        self.svc = bot.svc

    async def cog_load(self):
        for p in self.svc.db.pedidos_pendentes():
            if p["mensagem_id"]:
                self.bot.add_view(PedidoView(self.svc, p["id"]), message_id=p["mensagem_id"])

    # ---------- autocomplete ----------
    async def _ac_marco_pendente(self, interaction, atual: str):
        nacoes = self.svc.nacao_do_membro(interaction.user)
        feitos = set()
        for n in nacoes:
            feitos |= {m["marco_id"] for m in self.svc.db.marcos_da_nacao(n["id"])}
        atual = (atual or "").lower()
        out = []
        for m in self.svc.marcos.values():
            if m["id"] in feitos:
                continue
            nome = f"[{m['categoria']}] {m['nome']} ({m['pontos']} pts)"
            if atual in nome.lower():
                out.append(app_commands.Choice(name=nome[:100], value=m["id"]))
            if len(out) >= 25:
                break
        return out

    async def _ac_marco_feito(self, interaction, atual: str):
        nome_nacao = getattr(interaction.namespace, "nacao", None)
        nacao = self.svc.db.nacao_por_nome(nome_nacao) if nome_nacao else None
        if nacao is None:
            return []
        atual = (atual or "").lower()
        out = []
        for f in self.svc.db.marcos_da_nacao(nacao["id"]):
            m = self.svc.marcos.get(f["marco_id"])
            nome = m["nome"] if m else f["marco_id"]
            if atual in nome.lower():
                out.append(app_commands.Choice(name=nome[:100], value=f["marco_id"]))
        return out[:25]

    # ---------- comandos ----------
    @marco.command(name="registrar", description="Pede aprovação de um marco concluído pela sua nação")
    @app_commands.describe(marco="Qual marco", anexo="Print que comprova", nota="Observação (opcional)")
    async def registrar(
        self, interaction: discord.Interaction, marco: str, anexo: discord.Attachment, nota: Optional[str] = None
    ):
        svc = self.svc
        if interaction.guild is None:
            return await interaction.response.send_message("Use dentro do servidor.", ephemeral=True)
        if marco not in svc.marcos:
            return await interaction.response.send_message("Marco desconhecido.", ephemeral=True)
        if not (anexo.content_type or "").startswith("image/"):
            return await interaction.response.send_message("O anexo precisa ser uma imagem.", ephemeral=True)
        nacoes = svc.nacao_do_membro(interaction.user)
        if not nacoes:
            return await interaction.response.send_message(
                "Você não pertence a nenhuma nação cadastrada (falta o cargo da nação).", ephemeral=True
            )
        if len(nacoes) > 1:
            return await interaction.response.send_message(
                "Você tem cargo de mais de uma nação; peça a um moderador para ajustar.", ephemeral=True
            )
        nacao = nacoes[0]
        canal = svc.canal(interaction.guild, "pedidos")
        if canal is None:
            return await interaction.response.send_message(
                "O canal de pedidos não existe. Um administrador precisa rodar /setup.", ephemeral=True
            )
        if svc.db.marco_feito(nacao["id"], marco):
            return await interaction.response.send_message("Sua nação já concluiu esse marco.", ephemeral=True)
        if svc.db.pedido_pendente(nacao["id"], marco):
            return await interaction.response.send_message("Já existe um pedido pendente para esse marco.", ephemeral=True)

        await interaction.response.defer(ephemeral=True)
        pid = svc.db.criar_pedido(nacao["id"], marco, interaction.user.id, nota)
        pedido = svc.db.pedido(pid)
        arquivo = await anexo.to_file()
        msg = await canal.send(
            embed=embed_pedido(svc, pedido, nacao, arquivo=arquivo),
            file=arquivo,
            view=PedidoView(svc, pid),
        )
        svc.db.pedido_mensagem(pid, canal.id, msg.id)
        await interaction.followup.send(f"Pedido #{pid} enviado para a moderação. ✅", ephemeral=True)

    @registrar.autocomplete("marco")
    async def _ac_registrar(self, interaction, atual: str):
        return await self._ac_marco_pendente(interaction, atual)

    @marco.command(name="desfazer", description="(Moderador) Remove um marco aprovado por engano")
    @app_commands.describe(nacao="Nação", marco="Marco a remover")
    async def desfazer(self, interaction: discord.Interaction, nacao: str, marco: str):
        svc = self.svc
        if not svc.eh_mod(interaction.user):
            return await interaction.response.send_message("Só moderadores.", ephemeral=True)
        n = svc.db.nacao_por_nome(nacao)
        if n is None:
            return await interaction.response.send_message("Nação não encontrada.", ephemeral=True)
        if not svc.db.remover_marco(n["id"], marco):
            return await interaction.response.send_message("Essa nação não tem esse marco.", ephemeral=True)
        await interaction.response.send_message(
            f"Marco removido de **{n['nome']}**: {svc.marcos.get(marco, {'nome': marco})['nome']}.", ephemeral=True
        )
        await svc.recalcular(interaction.guild, n)

    @desfazer.autocomplete("nacao")
    async def _ac_nacao_d(self, interaction, atual: str):
        return await autocomplete_nacao(interaction, atual)

    @desfazer.autocomplete("marco")
    async def _ac_marco_d(self, interaction, atual: str):
        return await self._ac_marco_feito(interaction, atual)


async def setup(bot):
    await bot.add_cog(MarcosCog(bot))
