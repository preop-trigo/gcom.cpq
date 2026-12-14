"""Persistência das edições feitas no site (SQLite por padrão, PostgreSQL via DATABASE_URL).

A planilha NUNCA é alterada: as edições ficam numa tabela à parte, ligadas à chave da unidade.
Assim, cada nova sincronização da planilha preserva o que foi editado no site.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine, text

_TABELAS = (
    """CREATE TABLE IF NOT EXISTS edicoes (
        chave VARCHAR(400) PRIMARY KEY,
        data_prevista VARCHAR(10),
        status VARCHAR(20),
        base_data VARCHAR(10),
        base_status VARCHAR(20),
        atualizado_em VARCHAR(19)
    )""",
    """CREATE TABLE IF NOT EXISTS historico (
        id VARCHAR(40) PRIMARY KEY,
        chave VARCHAR(400),
        campo VARCHAR(30),
        de VARCHAR(40),
        para VARCHAR(40),
        em VARCHAR(19)
    )""",
)


def agora() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Store:
    def __init__(self, url: str):
        if url.startswith("sqlite:///"):
            Path(url.replace("sqlite:///", "", 1)).parent.mkdir(parents=True, exist_ok=True)
            self.engine = create_engine(url, connect_args={"check_same_thread": False})
        else:
            self.engine = create_engine(url, pool_pre_ping=True)
        with self.engine.begin() as con:
            for ddl in _TABELAS:
                con.execute(text(ddl))

    # ---- leitura
    def edicoes(self) -> dict:
        with self.engine.connect() as con:
            linhas = con.execute(text(
                "SELECT chave, data_prevista, status, base_data, base_status, atualizado_em FROM edicoes")).mappings().all()
        return {r["chave"]: dict(r) for r in linhas}

    def historico(self, chave: str, limite: int = 6) -> list[dict]:
        with self.engine.connect() as con:
            linhas = con.execute(
                text("SELECT campo, de, para, em FROM historico WHERE chave = :c ORDER BY em DESC LIMIT :n"),
                {"c": chave, "n": limite}).mappings().all()
        return [dict(r) for r in linhas]

    # ---- escrita
    def salvar(self, chave: str, data_prevista: str, status: str, base_data: str, base_status: str,
               antes_data: str = "", antes_status: str = "") -> None:
        """Grava/atualiza a edição da unidade e registra no histórico o que mudou."""
        em = agora()
        with self.engine.begin() as con:
            con.execute(text(
                """INSERT INTO edicoes (chave, data_prevista, status, base_data, base_status, atualizado_em)
                   VALUES (:chave, :data, :status, :bd, :bs, :em)
                   ON CONFLICT (chave) DO UPDATE SET data_prevista = :data, status = :status,
                       base_data = :bd, base_status = :bs, atualizado_em = :em"""),
                {"chave": chave, "data": data_prevista, "status": status, "bd": base_data, "bs": base_status, "em": em})
            for campo, de, para in (("data", antes_data, data_prevista), ("status", antes_status, status)):
                if de != para:
                    self._log(con, chave, campo, de, para, em)

    def reverter(self, chave: str) -> None:
        """Remove a edição: a unidade volta a refletir exatamente a planilha."""
        with self.engine.begin() as con:
            con.execute(text("DELETE FROM edicoes WHERE chave = :c"), {"c": chave})
            self._log(con, chave, "reversão", "edição do site", "planilha", agora())

    @staticmethod
    def _log(con, chave, campo, de, para, em) -> None:
        con.execute(text("INSERT INTO historico (id, chave, campo, de, para, em) VALUES (:i, :c, :campo, :de, :para, :em)"),
                    {"i": uuid.uuid4().hex, "c": chave, "campo": campo, "de": de or "-", "para": para or "-", "em": em})
