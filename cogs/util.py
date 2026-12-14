from discord import app_commands


async def autocomplete_nacao(interaction, atual: str):
    svc = interaction.client.svc
    atual = (atual or "").lower()
    return [
        app_commands.Choice(name=n["nome"][:100], value=n["nome"])
        for n in svc.db.todas_nacoes()
        if atual in n["nome"].lower()
    ][:25]
