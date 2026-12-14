import os, sys, tempfile, time, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import yaml
from db import DB
from niveis import atualizar_nivel, fracao_progresso, indice_da_faixa, proximo_nivel, DIA
import cartao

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


class Config(unittest.TestCase):
    def test_total_93(self):
        self.assertEqual(sum(m["pontos"] for m in CFG["marcos"]), 93)

    def test_ultima_faixa_alcancavel(self):
        total = sum(m["pontos"] for m in CFG["marcos"])
        self.assertLessEqual(F[-1]["min"], total)

    def test_ids_unicos(self):
        ids = [m["id"] for m in CFG["marcos"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 34)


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

    def test_kv(self):
        self.assertIsNone(self.db.kv_int("x"))
        self.db.kv_set("x", 42)
        self.db.kv_set("x", 43)
        self.assertEqual(self.db.kv_int("x"), 43)


if __name__ == "__main__":
    unittest.main()
