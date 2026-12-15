"""Carrega o bot sem conectar ao Discord e simula o fluxo de aprovação com objetos falsos."""
import asyncio, os, sys, tempfile, unittest
from types import SimpleNamespace as NS
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import discord, yaml
import bot as botmod
from db import DB

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = yaml.safe_load(open(os.path.join(BASE, "config.yaml"), encoding="utf-8"))


class FakeRole:
    def __init__(self, id): self.id = id; self.members = []
    def __eq__(self, o): return isinstance(o, FakeRole) and o.id == self.id
    def __hash__(self): return self.id


class FakeMember:
    def __init__(self, id, roles, admin=False):
        self.id = id; self.roles = list(roles); self.display_name = f"m{id}"
        self.guild_permissions = NS(administrator=admin)
        self.guild = None
    async def add_roles(self, *r, reason=None):
        for x in r:
            if x not in self.roles: self.roles.append(x)
    async def remove_roles(self, *r, reason=None):
        self.roles = [x for x in self.roles if x not in r]
    async def send(self, *a, **k): pass


class FakeChannel:
    def __init__(self): self.enviadas = []
    async def send(self, content=None, **k):
        self.enviadas.append((content, k)); return NS(id=len(self.enviadas), edit=self._edit)
    async def _edit(self, **k): pass
    async def fetch_message(self, i): return NS(edit=self._edit)


class Carga(unittest.TestCase):
    def test_comandos_registrados(self):
        async def run():
            with mock.patch.object(botmod, "BASE", tempfile.mkdtemp()):
                b = botmod.TKBot(CFG, None)
            for ext in ("cogs.marcos", "cogs.nacoes", "cogs.moderacao"):
                await b.load_extension(ext)
            nomes = sorted(c.qualified_name for c in b.tree.walk_commands())
            await b.close()
            return nomes
        nomes = asyncio.run(run())
        for esperado in ("marco registrar", "marco desfazer", "nacao criar", "nacao remover",
                         "nacao ver", "ranking", "pontos ajustar", "setup"):
            self.assertIn(esperado, nomes)

    def test_fluxo_aprovacao_e_cargos(self):
        async def run():
            with mock.patch.object(botmod, "BASE", tempfile.mkdtemp()):
                b = botmod.TKBot(CFG, None)
            svc, db = b.svc, b.db
            faixas = [FakeRole(1000 + i) for i in range(6)]
            nacao_role = FakeRole(50)
            guild = NS(get_role=lambda i: next((r for r in faixas + [nacao_role] if r.id == i), None),
                       get_channel=lambda i: canais.get(i))
            canais = {1: FakeChannel(), 2: FakeChannel()}
            for i, r in enumerate(faixas): db.kv_set(f"role_faixa_{i}", r.id)
            db.kv_set("canal_anuncios", 1); db.kv_set("canal_ranking", 2)
            membro = FakeMember(7, [nacao_role]); membro.guild = guild
            nacao_role.members = [membro]
            nid = db.criar_nacao("Aurora", 50)
            # pontos na faixa Modesta (idx 1)
            db.adicionar_marco(nid, "x1", CFG["faixas"][1]["min"], 1)
            subiu = await svc.recalcular(guild, db.nacao(nid))
            return subiu, db.nacao(nid)["nivel_idx"], [r.id for r in membro.roles], canais
        subiu, idx, roles, canais = asyncio.run(run())
        self.assertTrue(subiu)
        self.assertEqual(idx, 1)
        self.assertIn(1001, roles)           # cargo Modesta
        self.assertNotIn(1000, roles)
        self.assertTrue(any("subiu" in (c or "") for c, _ in canais[1].enviadas))
        self.assertTrue(canais[2].enviadas)   # ranking publicado

    def test_anuncio_de_marco(self):
        async def run():
            with mock.patch.object(botmod, "BASE", tempfile.mkdtemp()):
                b = botmod.TKBot(CFG, None)
            canal = FakeChannel()
            b.db.kv_set("canal_anuncios", 1)
            guild = NS(get_channel=lambda i: canal if i == 1 else None)
            marco = b.svc.marcos["conquistou_um_territorio_inimigo"]
            await b.svc.anunciar_marco(guild, {"nome": "Aurora"}, marco, 7)
            await b.svc.anunciar_marco(guild, {"nome": "Aurora"}, None, 7)  # marco inexistente: ignora
            return canal.enviadas
        env = asyncio.run(run())
        self.assertEqual(len(env), 1)
        txt = env[0][0]
        self.assertIn("Aurora", txt)
        self.assertIn("Conquistou um território inimigo", txt)
        self.assertIn("+5 pts", txt)
        self.assertIn("⭐", txt)

    def test_nacao_ver_envia_imagem(self):
        async def run(com_marcos):
            with mock.patch.object(botmod, "BASE", tempfile.mkdtemp()):
                b = botmod.TKBot(CFG, None)
            from cogs.nacoes import NacoesCog
            cog = NacoesCog(b)
            nid = b.db.criar_nacao("Aurora", 50)
            if com_marcos:
                for m in CFG["marcos"]:
                    b.db.adicionar_marco(nid, m["id"], m["pontos"], 1)
                b.db.adicionar_marco(nid, "marco_que_saiu_do_config", 3, 1)
            env = {}
            async def defer(**k): env["defer"] = True
            async def send(*a, **k): env["send"] = k
            inter = NS(user=FakeMember(9, []), response=NS(defer=defer, send_message=send),
                       followup=NS(send=send))
            await cog.ver.callback(cog, inter, "Aurora")
            await b.close()
            return env
        for com in (False, True):
            env = asyncio.run(run(com))
            self.assertTrue(env["defer"])
            self.assertEqual(env["send"]["file"].filename, "marcos.png")
            self.assertEqual(env["send"]["embed"].image.url, "attachment://marcos.png")
            self.assertNotIn("Marcos (", [f.name for f in env["send"]["embed"].fields])

    def test_pedido_view_exige_moderador(self):
        async def run():
            with mock.patch.object(botmod, "BASE", tempfile.mkdtemp()):
                b = botmod.TKBot(CFG, None)
            from cogs.marcos import PedidoView
            nid = b.db.criar_nacao("Aurora", 50)
            pid = b.db.criar_pedido(nid, "lugar_mundo", 7, None)
            v = PedidoView(b.svc, pid)
            enviado = {}
            async def send_message(txt, ephemeral=False): enviado["t"] = txt
            inter = NS(user=FakeMember(9, []), response=NS(send_message=send_message))
            await v._decidir(inter, True)
            return enviado, b.db.pedido(pid)["status"]
        enviado, status = asyncio.run(run())
        self.assertIn("moderadores", enviado["t"])
        self.assertEqual(status, "pendente")


if __name__ == "__main__":
    unittest.main()
