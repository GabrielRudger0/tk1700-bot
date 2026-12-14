"""Regras do bot que dependem do Discord: cargos, anúncios e ranking."""
import logging
import time

import discord

from niveis import atualizar_nivel, indice_da_faixa

log = logging.getLogger("tk1700")


class Servico:
    def __init__(self, bot, db, cfg):
        self.bot = bot
        self.db = db
        self.cfg = cfg
        self.faixas = cfg["faixas"]
        self.marcos = {m["id"]: m for m in cfg["marcos"]}
        self.limite_dias = cfg["regras"]["limite_queda_dias"]

    # ---------- permissões ----------
    def eh_mod(self, member):
        if member.guild_permissions.administrator:
            return True
        mod_id = self.db.kv_int("role_moderador")
        return bool(mod_id) and any(r.id == mod_id for r in member.roles)

    # ---------- ids guardados pelo /setup ----------
    def role_faixa(self, guild, idx):
        rid = self.db.kv_int(f"role_faixa_{idx}")
        return guild.get_role(rid) if rid else None

    def canal(self, guild, nome):
        cid = self.db.kv_int(f"canal_{nome}")
        return guild.get_channel(cid) if cid else None

    # ---------- consultas ----------
    def nome_faixa(self, idx):
        f = self.faixas[idx]
        return f"{f['emoji']} {f['nome']}"

    def nacao_do_membro(self, member):
        return self.db.nacao_por_roles(r.id for r in member.roles)

    # ---------- cargos ----------
    async def aplicar_cargo(self, member, idx):
        """Deixa no membro só o cargo de poder do nível 'idx'."""
        guild = member.guild
        alvo = self.role_faixa(guild, idx)
        if alvo is None:
            return
        todos = {r.id: r for r in (self.role_faixa(guild, i) for i in range(len(self.faixas))) if r}
        tirar = [r for rid, r in todos.items() if rid != alvo.id and r in member.roles]
        try:
            if tirar:
                await member.remove_roles(*tirar, reason="Nível de poder da nação mudou")
            if alvo not in member.roles:
                await member.add_roles(alvo, reason="Nível de poder da nação")
        except (discord.Forbidden, discord.HTTPException) as e:
            log.warning("Não consegui ajustar cargo de %s: %s", member, e)

    async def sincronizar_nacao(self, guild, nacao):
        role = guild.get_role(nacao["role_id"])
        if role is None:
            return
        nacao = self.db.nacao(nacao["id"])
        for m in role.members:
            await self.aplicar_cargo(m, nacao["nivel_idx"])

    async def sincronizar_membro(self, member):
        for n in self.nacao_do_membro(member):
            await self.aplicar_cargo(member, n["nivel_idx"])

    # ---------- recalcular ----------
    async def recalcular(self, guild, nacao, anunciar=True, atualizar_ranking=True):
        nacao = self.db.nacao(nacao["id"])
        pontos = self.db.pontos(nacao["id"])
        antes = nacao["nivel_idx"]
        novo, queda = atualizar_nivel(
            antes, pontos, self.faixas, nacao["ultima_queda"], time.time(), self.limite_dias
        )
        if novo != antes or queda != nacao["ultima_queda"]:
            self.db.salvar_nivel(nacao["id"], novo, queda)
        if novo != antes:
            await self.sincronizar_nacao(guild, nacao)
            if anunciar:
                await self.anunciar(guild, nacao, antes, novo, pontos)
        if atualizar_ranking:
            await self.atualizar_ranking(guild)
        return novo != antes

    async def recalcular_todas(self, guild):
        for n in self.db.todas_nacoes():
            await self.recalcular(guild, n, atualizar_ranking=False)
        await self.atualizar_ranking(guild)

    async def anunciar(self, guild, nacao, antes, depois, pontos):
        canal = self.canal(guild, "anuncios")
        if canal is None:
            return
        sobe = depois > antes
        verbo = "subiu para" if sobe else "caiu para"
        seta = "📈" if sobe else "📉"
        try:
            await canal.send(
                f"{seta} A nação **{nacao['nome']}** {verbo} **{self.nome_faixa(depois)}** "
                f"({pontos} pts)."
            )
        except discord.HTTPException as e:
            log.warning("Falha ao anunciar: %s", e)

    # ---------- ranking ----------
    def texto_ranking(self):
        linhas = []
        nacoes = [(n, self.db.pontos(n["id"])) for n in self.db.todas_nacoes()]
        nacoes.sort(key=lambda x: (-x[1], x[0]["nome"].lower()))
        for pos, (n, p) in enumerate(nacoes, 1):
            linhas.append(f"**{pos}.** {self.nome_faixa(n['nivel_idx'])} · **{n['nome']}**: {p} pts")
        return "\n".join(linhas) or "Nenhuma nação cadastrada ainda."

    def embed_ranking(self):
        return discord.Embed(
            title="🏆 Ranking das nações", description=self.texto_ranking(), color=0xF1C40F
        )

    async def atualizar_ranking(self, guild):
        canal = self.canal(guild, "ranking")
        if canal is None:
            return
        emb = self.embed_ranking()
        msg_id = self.db.kv_int("ranking_msg")
        try:
            if msg_id:
                try:
                    msg = await canal.fetch_message(msg_id)
                    await msg.edit(embed=emb)
                    return
                except discord.NotFound:
                    pass
            msg = await canal.send(embed=emb)
            self.db.kv_set("ranking_msg", msg.id)
        except discord.HTTPException as e:
            log.warning("Falha ao atualizar ranking: %s", e)
