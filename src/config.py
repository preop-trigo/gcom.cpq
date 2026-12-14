"""Configuração do Calendário de Migrações.

Cada valor pode ser definido por variável de ambiente ou em ``.streamlit/secrets.toml``.
Nada aqui altera o dashboard de projetos: este projeto só LÊ a mesma planilha.
"""
from __future__ import annotations

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# Mesma planilha-base do dashboard de projetos (link compartilhado do SharePoint).
PLANILHA_URL_PADRAO = (
    "https://trigogrupo-my.sharepoint.com/:x:/g/personal/isabel_mendes_grupotrigo_com_br/"
    "IQBQBfuaDt2BRZ3DnDhUAB64AXlXAjiIByO_jURmo2U7syo?e=k04bNY"
)
PLANILHA_LOCAL_PADRAO = str(RAIZ / "dados" / "PROJETOS PREOP 2026 - DASH.xlsx")
DATABASE_URL_PADRAO = f"sqlite:///{(RAIZ / 'dados' / 'calendario.db').as_posix()}"

ABA = "Geral"
INTERVALO_ATUALIZACAO_SEG = 60 * 60  # a planilha é relida a cada 1 hora


def valor(nome: str, padrao: str | None = None) -> str | None:
    """Variável de ambiente > st.secrets > padrão."""
    v = os.getenv(nome)
    if v:
        return v
    try:
        import streamlit as st

        v = st.secrets.get(nome)
    except Exception:  # sem arquivo de secrets
        v = None
    return str(v) if v else padrao


# Link para abertura de chamados no Sults (usado para solicitar a inclusão de novas unidades)
SULTS_CHAMADOS_URL = valor("SULTS_CHAMADOS_URL", "https://grupotrigo.sults.com.br/chamados/recebido?i=0")

