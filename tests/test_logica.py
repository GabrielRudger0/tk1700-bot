import os, sys, tempfile, time, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import yaml
from db import DB
from niveis import atualizar_nivel, fracao_progresso, indice_da_faixa, proximo_nivel, DIA
import cartao
from configuracao import validar_config

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = yaml.safe_load(open(os.path.join(BASE, "config.yaml"), encoding="utf-8"))
F = CFG["faixas"]


class Niveis(unittest.TestCase):
    def test_faixas(self):
        mins = [f["min"] for f in F]
        self.assertEqual(mins, sorted(mins))
        self.assertEqual(mins[0], 0)
        for i, m in enumerate(mins):
            self.assertEqual(indice_da_faixa(m, F), i)
            if m > 0:
                self.assertEqual(indice_da_faixa(m - 1, F), i - 1)
        self.assertEqual(indice_da_faixa(9999, F), len(F) - 1)

    def test_sobe_na_hora_mesmo_varios_niveis(self):
        self.assertEqual(atualizar_nivel(0, F[4]["min"], F, 0, 1000)[0], 4)

    def test_cai_um_nivel_por_semana(self):
        agora = 100 * DIA
        idx, q = atualizar_nivel(5, 0, F, 0, agora)       # primeira queda: libera
        self.assertEqual((idx, q), (4, agora))
        idx2, q2 = atualizar_nivel(idx, 0, F, q, agora + 2 * DIA)  # 2 dias depois: segura
        self.assertEqual((idx2, q2), (4, agora))
        idx3, _ = atualizar_nivel(idx2, 0, F, q2, agora + 7 * DIA)  # 7 dias depois: cai de novo
        self.assertEqual(idx3, 3)

    def test_proximo(self):
        prox, falta = proximo_nivel(0, 3, F)
        self.assertEqual((prox["nome"], falta), ("Modesta", F[1]["min"] - 3))
        self.assertEqual(proximo_nivel(5, 200, F), (None, 0))


class Cartao(unittest.TestCase):
    def _linhas(self, n):
        return [dict(pos=i + 1, nome=f"Nação {i}", nivel="Modesta", cor="#8b5a2b", pontos=i,
                     frac=0.5, proximo="Relevante: 1/18", emblema=None) for i in range(n)]

    def test_paginas(self):
        self.assertEqual(cartao.total_paginas(0), 1)
        self.assertEqual(cartao.total_paginas(5), 1)
        self.assertEqual(cartao.total_paginas(6), 2)
        self.assertEqual(cartao.total_paginas(11), 3)

    def test_png_valido_e_pagina_fora_do_limite(self):
        for n in (0, 3, 12):
            buf, pags = cartao.desenhar_ranking(self._linhas(n), 99)
            self.assertEqual(buf.read(8), b"\x89PNG\r\n\x1a\n")
            self.assertGreaterEqual(pags, 1)

    def test_fracao(self):
        self.assertEqual(fracao_progresso(0, 0, F), 0.0)
        self.assertEqual(fracao_progresso(F[1]["min"], 0, F), 1.0)
        self.assertEqual(fracao_progresso(500, len(F) - 1, F), 1.0)


class Conquistas(unittest.TestCase):
    FX = F[2]

    def _png(self, nome="Aurora", feitos=None):
        buf = cartao.desenhar_marcos(nome, feitos or {}, CFG["marcos"], self.FX, 20, 0.4, "Próximo nível: Influente (faltam 9 pts)")
        self.assertEqual(buf.read(8), b"\x89PNG\r\n\x1a\n")
        buf.seek(0)
        return buf

    def test_sem_marcos_e_com_todos(self):
        self._png()
        todos = {m["id"]: 1_700_000_000 for m in CFG["marcos"]}
        self._png(feitos=todos)

    def test_contagem_dourado_cinza(self):
        feitos = {m["id"]: 1.0 for m in CFG["marcos"][:7]}
        feitos["id_que_saiu_do_config"] = 1.0
        self.assertEqual(cartao.contar_quadrinhos(CFG["marcos"], feitos), (7, 32))

    def test_nome_enorme_e_curto_longo(self):
        self._png(nome="Reino Unido das Muito Longas Terras do Norte " * 5)
        marcos = [dict(m) for m in CFG["marcos"]]
        marcos[0]["curto"] = "palavra " * 10
        cartao.desenhar_marcos("X", {}, marcos, self.FX, 0, 0.0, "Nível máximo")

    def test_secoes_na_ordem_do_config(self):
        cats = [c for c, _ in cartao._secoes(CFG["marcos"], {})]
        self.assertEqual(cats, ["Fundação", "Construção", "Sobrevivência e economia",
                                "Guerra e pólvora", "Mar e expansão", "Território"])


class Config(unittest.TestCase):
    def test_total_149(self):
        self.assertEqual(sum(m["pontos"] for m in CFG["marcos"]), 149)

    def test_ultima_faixa_alcancavel(self):
        total = sum(m["pontos"] for m in CFG["marcos"])
        self.assertLessEqual(F[-1]["min"], total)

    def test_ids_unicos_e_39_marcos(self):
        ids = [m["id"] for m in CFG["marcos"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 39)

    def test_pesos_por_categoria(self):
        soma = {}
        for m in CFG["marcos"]:
            soma[m["categoria"]] = soma.get(m["categoria"], 0) + m["pontos"]
        self.assertEqual(soma["Construção"], 52)
        self.assertEqual(soma["Território"], 26)
        self.assertEqual([f["min"] for f in F], [0, 13, 29, 54, 83, 115])

    def test_config_real_valido(self):
        validar_config(CFG)

    def test_validar_rejeita(self):
        import copy
        def ruim(mexe):
            c = copy.deepcopy(CFG)
            mexe(c)
            with self.assertRaises(ValueError):
                validar_config(c)
        ruim(lambda c: c["marcos"].append(dict(c["marcos"][0])))                    # id repetido
        ruim(lambda c: c["marcos"][0].update(pontos=0))
        ruim(lambda c: c["marcos"][0].update(pontos="3"))
        ruim(lambda c: c["marcos"][0].update(pontos=True))
        ruim(lambda c: c["marcos"][0].pop("categoria"))
        ruim(lambda c: c["marcos"][0].update(curto="x" * 29))
        ruim(lambda c: c["marcos"][0].pop("curto"))
        ruim(lambda c: c["faixas"][1].update(min=0))                                  # não crescente
        ruim(lambda c: c["faixas"][0].update(min=1))
        ruim(lambda c: c["faixas"][-1].update(min=9999))                              # inalcançável
        ruim(lambda c: c.pop("faixas"))


class Banco(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.db = DB(os.path.join(self.d, "t.db"))

    def tearDown(self):
        self.db.con.close()

    def test_pontos_e_duplicado(self):
        n = self.db.criar_nacao("Aurora", 111)
        self.db.adicionar_marco(n, "a", 5, 1)
        self.db.adicionar_marco(n, "b", 3, 1)
        self.assertEqual(self.db.pontos(n), 8)
        with self.assertRaises(Exception):
            self.db.adicionar_marco(n, "a", 5, 1)  # mesmo marco 2x
        self.db.adicionar_ajuste(n, -5, "perdeu territorio", 1)
        self.assertEqual(self.db.pontos(n), 3)
        self.db.adicionar_ajuste(n, -50, "teste", 1)
        self.assertEqual(self.db.pontos(n), 0)  # nunca negativo

    def test_remover_marco_e_nacao(self):
        n = self.db.criar_nacao("Aurora", 111)
        self.db.adicionar_marco(n, "a", 5, 1)
        self.assertTrue(self.db.remover_marco(n, "a"))
        self.assertFalse(self.db.remover_marco(n, "a"))
        self.db.remover_nacao(n)
        self.assertEqual(self.db.todas_nacoes(), [])

    def test_pedido_fluxo(self):
        n = self.db.criar_nacao("Aurora", 111)
        p = self.db.criar_pedido(n, "a", 99, "nota")
        self.assertIsNotNone(self.db.pedido_pendente(n, "a"))
        self.db.fechar_pedido(p, "aprovado")
        self.assertIsNone(self.db.pedido_pendente(n, "a"))

    def test_nacao_por_roles_e_nome(self):
        self.db.criar_nacao("Aurora", 111)
        self.assertEqual(len(self.db.nacao_por_roles([5, 111])), 1)
        self.assertEqual(self.db.nacao_por_roles([]), [])
        self.assertIsNotNone(self.db.nacao_por_nome("aurora"))

    def test_reaplicar_pontos(self):
        n = self.db.criar_nacao("Aurora", 111)
        self.db.adicionar_marco(n, "a", 2, 1)
        self.db.adicionar_marco(n, "sumiu", 7, 1)
        marcos = {"a": {"pontos": 4}}
        self.assertEqual(self.db.reaplicar_pontos(marcos), 1)
        self.assertEqual(self.db.pontos(n), 4 + 7)       # marco fora do config mantém os pontos
        self.assertEqual(self.db.reaplicar_pontos(marcos), 0)  # idempotente

    def test_kv(self):
        self.assertIsNone(self.db.kv_int("x"))
        self.db.kv_set("x", 42)
        self.db.kv_set("x", 43)
        self.assertEqual(self.db.kv_int("x"), 43)


if __name__ == "__main__":
    unittest.main()
