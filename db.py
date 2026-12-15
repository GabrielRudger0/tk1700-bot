import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS nacoes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT UNIQUE NOT NULL,
  role_id INTEGER UNIQUE NOT NULL,
  nivel_idx INTEGER NOT NULL DEFAULT 0,
  ultima_queda REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS marcos_concluidos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nacao_id INTEGER NOT NULL REFERENCES nacoes(id),
  marco_id TEXT NOT NULL,
  pontos INTEGER NOT NULL,
  aprovado_por INTEGER NOT NULL,
  data REAL NOT NULL,
  print_url TEXT,
  UNIQUE(nacao_id, marco_id)
);
CREATE TABLE IF NOT EXISTS ajustes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nacao_id INTEGER NOT NULL REFERENCES nacoes(id),
  delta INTEGER NOT NULL,
  motivo TEXT NOT NULL,
  feito_por INTEGER NOT NULL,
  data REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS pedidos(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nacao_id INTEGER NOT NULL REFERENCES nacoes(id),
  marco_id TEXT NOT NULL,
  autor_id INTEGER NOT NULL,
  nota TEXT,
  status TEXT NOT NULL DEFAULT 'pendente',
  canal_id INTEGER,
  mensagem_id INTEGER,
  data REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS kv(chave TEXT PRIMARY KEY, valor TEXT);
"""


class DB:
    def __init__(self, caminho):
        self.con = sqlite3.connect(caminho)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SCHEMA)
        self.con.commit()

    # ---- chave/valor (ids de cargos e canais) ----
    def kv_get(self, chave, padrao=None):
        r = self.con.execute("SELECT valor FROM kv WHERE chave=?", (chave,)).fetchone()
        return r["valor"] if r else padrao

    def kv_int(self, chave):
        v = self.kv_get(chave)
        return int(v) if v not in (None, "") else None

    def kv_set(self, chave, valor):
        self.con.execute(
            "INSERT INTO kv(chave,valor) VALUES(?,?) "
            "ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor",
            (chave, str(valor)),
        )
        self.con.commit()

    # ---- nações ----
    def criar_nacao(self, nome, role_id):
        cur = self.con.execute("INSERT INTO nacoes(nome, role_id) VALUES(?,?)", (nome, role_id))
        self.con.commit()
        return cur.lastrowid

    def remover_nacao(self, nacao_id):
        for t in ("marcos_concluidos", "ajustes", "pedidos"):
            self.con.execute(f"DELETE FROM {t} WHERE nacao_id=?", (nacao_id,))
        self.con.execute("DELETE FROM nacoes WHERE id=?", (nacao_id,))
        self.con.commit()

    def nacao(self, nacao_id):
        return self.con.execute("SELECT * FROM nacoes WHERE id=?", (nacao_id,)).fetchone()

    def nacao_por_nome(self, nome):
        return self.con.execute(
            "SELECT * FROM nacoes WHERE nome=? COLLATE NOCASE", (nome,)
        ).fetchone()

    def nacao_por_roles(self, role_ids):
        ids = list(role_ids)
        if not ids:
            return []
        q = ",".join("?" * len(ids))
        return self.con.execute(f"SELECT * FROM nacoes WHERE role_id IN ({q})", ids).fetchall()

    def todas_nacoes(self):
        return self.con.execute("SELECT * FROM nacoes ORDER BY nome").fetchall()

    def salvar_nivel(self, nacao_id, idx, ultima_queda):
        self.con.execute(
            "UPDATE nacoes SET nivel_idx=?, ultima_queda=? WHERE id=?",
            (idx, ultima_queda, nacao_id),
        )
        self.con.commit()

    # ---- pontos ----
    def pontos(self, nacao_id):
        a = self.con.execute(
            "SELECT COALESCE(SUM(pontos),0) s FROM marcos_concluidos WHERE nacao_id=?", (nacao_id,)
        ).fetchone()["s"]
        b = self.con.execute(
            "SELECT COALESCE(SUM(delta),0) s FROM ajustes WHERE nacao_id=?", (nacao_id,)
        ).fetchone()["s"]
        return max(0, a + b)

    def marcos_da_nacao(self, nacao_id):
        return self.con.execute(
            "SELECT * FROM marcos_concluidos WHERE nacao_id=? ORDER BY data", (nacao_id,)
        ).fetchall()

    def marco_feito(self, nacao_id, marco_id):
        return self.con.execute(
            "SELECT 1 FROM marcos_concluidos WHERE nacao_id=? AND marco_id=?", (nacao_id, marco_id)
        ).fetchone() is not None

    def adicionar_marco(self, nacao_id, marco_id, pontos, aprovado_por, print_url=None):
        self.con.execute(
            "INSERT INTO marcos_concluidos(nacao_id,marco_id,pontos,aprovado_por,data,print_url) "
            "VALUES(?,?,?,?,?,?)",
            (nacao_id, marco_id, pontos, aprovado_por, time.time(), print_url),
        )
        self.con.commit()

    def reaplicar_pontos(self, marcos):
        """Acerta os pontos já gravados pelo config atual (idempotente).
        Marco que saiu do config mantém os pontos de quando foi aprovado."""
        mudou = 0
        for r in self.con.execute("SELECT id, marco_id, pontos FROM marcos_concluidos").fetchall():
            m = marcos.get(r["marco_id"])
            if m is not None and m["pontos"] != r["pontos"]:
                self.con.execute(
                    "UPDATE marcos_concluidos SET pontos=? WHERE id=?", (m["pontos"], r["id"])
                )
                mudou += 1
        self.con.commit()
        return mudou

    def remover_marco(self, nacao_id, marco_id):
        cur = self.con.execute(
            "DELETE FROM marcos_concluidos WHERE nacao_id=? AND marco_id=?", (nacao_id, marco_id)
        )
        self.con.commit()
        return cur.rowcount > 0

    def adicionar_ajuste(self, nacao_id, delta, motivo, feito_por):
        self.con.execute(
            "INSERT INTO ajustes(nacao_id,delta,motivo,feito_por,data) VALUES(?,?,?,?,?)",
            (nacao_id, delta, motivo, feito_por, time.time()),
        )
        self.con.commit()

    # ---- pedidos ----
    def criar_pedido(self, nacao_id, marco_id, autor_id, nota):
        cur = self.con.execute(
            "INSERT INTO pedidos(nacao_id,marco_id,autor_id,nota,data) VALUES(?,?,?,?,?)",
            (nacao_id, marco_id, autor_id, nota, time.time()),
        )
        self.con.commit()
        return cur.lastrowid

    def pedido(self, pedido_id):
        return self.con.execute("SELECT * FROM pedidos WHERE id=?", (pedido_id,)).fetchone()

    def pedido_pendente(self, nacao_id, marco_id):
        return self.con.execute(
            "SELECT * FROM pedidos WHERE nacao_id=? AND marco_id=? AND status='pendente'",
            (nacao_id, marco_id),
        ).fetchone()

    def pedidos_pendentes(self):
        return self.con.execute("SELECT * FROM pedidos WHERE status='pendente'").fetchall()

    def fechar_pedido(self, pedido_id, status):
        self.con.execute("UPDATE pedidos SET status=? WHERE id=?", (status, pedido_id))
        self.con.commit()

    def pedido_mensagem(self, pedido_id, canal_id, mensagem_id):
        self.con.execute(
            "UPDATE pedidos SET canal_id=?, mensagem_id=? WHERE id=?",
            (canal_id, mensagem_id, pedido_id),
        )
        self.con.commit()
