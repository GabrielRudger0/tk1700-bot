"""Botões de página do ranking em imagem."""
import discord


class RankingView(discord.ui.View):
    """Navegação de quem pediu /ranking ou clicou em 'Ver mais' (só ele pode usar)."""

    def __init__(self, svc, autor_id, pagina, paginas):
        super().__init__(timeout=600)
        self.svc, self.autor_id, self.pagina, self.paginas = svc, autor_id, pagina, paginas
        ant = discord.ui.Button(label="◀", style=discord.ButtonStyle.secondary, disabled=pagina <= 0)
        prox = discord.ui.Button(label="▶", style=discord.ButtonStyle.primary, disabled=pagina >= paginas - 1)
        ant.callback, prox.callback = self._anterior, self._proxima
        self.add_item(ant)
        self.add_item(prox)

    async def _ir(self, interaction, delta):
        if interaction.user.id != self.autor_id:
            return await interaction.response.send_message(
                "Use /ranking para abrir o seu próprio ranking.", ephemeral=True
            )
        arquivo, paginas, pagina = self.svc.arquivo_ranking(self.pagina + delta)
        await interaction.response.edit_message(
            attachments=[arquivo], view=RankingView(self.svc, self.autor_id, pagina, paginas)
        )

    async def _anterior(self, interaction):
        await self._ir(interaction, -1)

    async def _proxima(self, interaction):
        await self._ir(interaction, +1)


class RankingMaisView(discord.ui.View):
    """Botão fixo da mensagem do canal: abre as outras páginas só para quem clicou."""

    def __init__(self, svc):
        super().__init__(timeout=None)
        self.svc = svc
        botao = discord.ui.Button(
            label="Ver mais nações ▶", style=discord.ButtonStyle.primary, custom_id="ranking:mais"
        )
        botao.callback = self._mais
        self.add_item(botao)

    async def _mais(self, interaction):
        arquivo, paginas, pagina = self.svc.arquivo_ranking(1)
        await interaction.response.send_message(
            file=arquivo, view=RankingView(self.svc, interaction.user.id, pagina, paginas), ephemeral=True
        )
