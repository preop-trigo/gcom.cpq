"""Testes da lógica de leitura, sincronização e persistência (sem interface)."""
import sys
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import dados  # noqa: E402
from src.store import Store  # noqa: E402

CAB = ["Status", "Data Prevista ", "Mês Previsto", "Ano Previsto", "Data Realizada", "Mês Realizado", "Ano Realizado", "Cód Trigon",
       "ID SULTS", "Marca", "Restaurante", "Tipo", "Responsável", "Etapa", "Passagem de bastão", "Data Contrato", "Status Rational",
       "Franqueado", "Risco", "Capex", "Comentários", "FAROL RISCOS", "⚠️ COMITÊ"]


def planilha(linhas) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Geral"
    ws.append(CAB)
    for status, prev, real, marca, rest, tipo in linhas:
        row = [None] * len(CAB)
        row[0], row[1], row[4], row[9], row[10], row[11] = status, prev, real, marca, rest, tipo
        ws.append(row)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


D = pd.Timestamp
LINHAS = [
    ("PREVISTO", D("2026-12-15"), None, "CASA DO PÃO DE QUEIJO", "CPQ Resende", "MIGRAÇÃO"),
    ("PREVISTO", None, None, "CHINA IN BOX ", "CIB Chapada", "MIGRAÇÃO"),
    ("REALIZADO", D("2025-01-27"), D("2025-01-29"), "CHINA IN BOX ", "CIB Floresta", "MIGRAÇÃO"),
    ("PREVISTO", D("2026-12-20"), None, "SPOLETO", "Spoleto Qualquer", "INAUGURAÇÃO"),   # outro tipo: fora
    ("PREVISTO", D("2026-12-21"), None, "GENDAI", "Gendai Repetida", "MIGRAÇÃO"),
    ("PREVISTO", D("2026-12-22"), None, "GENDAI", "Gendai Repetida", "MIGRAÇÃO"),       # mesma unidade 2x
    ("CANCELADO", D("2026-12-23"), None, "GENDAI", "Gendai Cancelada", "MIGRAÇÃO"),      # status fora do padrão
]


def test_leitura_filtra_tipo_e_status():
    df, info = dados.ler_migracoes(planilha(LINHAS))
    assert info == {"linhas_migracao": 6, "ignoradas": 1}
    assert len(df) == 5 and "Spoleto Qualquer" not in set(df["unidade"])
    assert set(df["status_planilha"]) == {"previsto", "realizado"}
    assert df["marca"].tolist()[0] == "Casa do Pão de Queijo"


def test_chaves_unicas_sem_duplicidade():
    df, _ = dados.ler_migracoes(planilha(LINHAS))
    assert df["chave"].is_unique
    assert sorted(df.loc[df["unidade"] == "Gendai Repetida", "chave"]) == ["GENDAI|GENDAI REPETIDA", "GENDAI|GENDAI REPETIDA#2"]


def test_status_inicial_e_concluida_da_planilha():
    df, _ = dados.ler_migracoes(planilha(LINHAS))
    e = dados.aplicar_edicoes(df, {}).set_index("unidade")
    assert e.loc["CPQ Resende", "status"] == "pendente"
    assert e.loc["CIB Floresta", "status"] == "concluida" and not e.loc["CIB Floresta", "editavel"]
    assert e.loc["CIB Floresta", "data"] == D("2025-01-29")            # usa Data Realizada
    assert pd.isna(e.loc["CIB Chapada", "data"])


def edicao(chave, data, status, base_data):
    return {chave: {"data_prevista": data, "status": status, "base_data": base_data, "base_status": "previsto", "atualizado_em": "x"}}


def test_edicao_sobrepoe_e_sobrevive_a_nova_sincronizacao():
    k = "CASA DO PAO DE QUEIJO|CPQ RESENDE"
    ed = edicao(k, "2026-12-18", "confirmada", "2026-12-15")
    df, _ = dados.ler_migracoes(planilha(LINHAS))
    e = dados.aplicar_edicoes(df, ed).set_index("chave")
    assert e.loc[k, "data"] == D("2026-12-18") and e.loc[k, "status"] == "confirmada" and not e.loc[k, "conflito"]

    # planilha muda a data depois da edição: edição preservada + alerta de conflito
    novas = [("PREVISTO", D("2026-12-30"), None, "CASA DO PÃO DE QUEIJO", "CPQ Resende", "MIGRAÇÃO")] + LINHAS[1:]
    df2, _ = dados.ler_migracoes(planilha(novas))
    e2 = dados.aplicar_edicoes(df2, ed).set_index("chave")
    assert e2.loc[k, "data"] == D("2026-12-18") and e2.loc[k, "conflito"]
    assert len(df2) == len(df)                                           # sem duplicar unidades


def test_conclusao_da_planilha_prevalece_sobre_edicao():
    k = "CASA DO PAO DE QUEIJO|CPQ RESENDE"
    ed = edicao(k, "2026-12-18", "pendente", "2026-12-15")
    novas = [("REALIZADO", D("2026-12-15"), D("2026-12-16"), "CASA DO PÃO DE QUEIJO", "CPQ Resende", "MIGRAÇÃO")]
    df, _ = dados.ler_migracoes(planilha(novas))
    e = dados.aplicar_edicoes(df, ed).iloc[0]
    assert e["status"] == "concluida" and e["data"] == D("2026-12-16") and e["edicao_obsoleta"]


def test_store_persistencia_e_reversao(tmp_path):
    url = f"sqlite:///{(tmp_path / 'db.sqlite').as_posix()}"
    s = Store(url)
    s.salvar("K", "2026-12-18", "confirmada", "2026-12-15", "previsto", "2026-12-15", "pendente")
    s.salvar("K", "2026-12-19", "confirmada", "2026-12-15", "previsto", "2026-12-18", "confirmada")   # atualiza, não duplica
    s2 = Store(url)                                                                                     # reabre o banco (novo processo)
    assert s2.edicoes()["K"]["data_prevista"] == "2026-12-19" and len(s2.edicoes()) == 1
    campos = [h["campo"] for h in s2.historico("K")]
    assert campos.count("data") == 2 and campos.count("status") == 1
    s2.reverter("K")
    assert s2.edicoes() == {}
