"""Leitura da planilha-base e aplicação das edições feitas no site.

Regras (definidas com a equipe Pré-Op):
- Fonte: aba ``Geral`` da planilha PROJETOS PREOP 2026 - DASH.
- Só entram linhas com ``Tipo`` (coluna L) = MIGRAÇÃO.
- ``Status`` (coluna A): PREVISTO = migração a realizar; REALIZADO = migração concluída.
- As edições do site (data e status) ficam em banco próprio e SOBREPÕEM a planilha,
  sem nunca serem apagadas por uma nova sincronização.
"""
from __future__ import annotations

import re
import unicodedata
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import pandas as pd
import requests

STATUS_CODIGOS = ("pendente", "confirmada", "concluida")
STATUS_ROTULOS = {
    "pendente": "Pendente de confirmação",
    "confirmada": "Data confirmada",
    "concluida": "Migração concluída",
}
FAROL_TEXTO = {"🔴": "Vermelho", "🟡": "Amarelo", "🟢": "Verde", "🟠": "Laranja"}

# nome do cabeçalho, posição da coluna (A=0) usada se o nome mudar
COLUNAS = {
    "status": ("Status", 0),            # A
    "data_prevista": ("Data Prevista", 1),   # B
    "data_realizada": ("Data Realizada", 4),  # E
    "marca": ("Marca", 9),              # J
    "restaurante": ("Restaurante", 10),  # K
    "tipo": ("Tipo", 11),               # L
    "responsavel": ("Responsável", 12),  # M
    "etapa": ("Etapa", 13),             # N
    "comentario": ("Comentários", 20),   # U
    "farol": ("FAROL RISCOS", 21),       # V
}
MARCAS = {
    "CHINA IN BOX": "China in Box", "CASA DO PAO DE QUEIJO": "Casa do Pão de Queijo", "GENDAI": "Gendai",
    "KONI": "Koni", "SPOLETO": "Spoleto", "PIZZARIA SPOLETO": "Pizzaria Spoleto", "ASA ACAI": "Asa Açaí", "2V": "2V",
}


def norm(valor) -> str:
    if valor is None or (not isinstance(valor, str) and pd.isna(valor)):
        return ""
    t = unicodedata.normalize("NFKD", str(valor))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t.upper()).strip()


def iso(d) -> str:
    return "" if d is None or pd.isna(d) else pd.Timestamp(d).strftime("%Y-%m-%d")


def texto(valor) -> str:
    return "" if valor is None or (not isinstance(valor, str) and pd.isna(valor)) else str(valor).strip()


# ---------------------------------------------------------------- obtenção do arquivo
def url_download_sharepoint(url: str) -> str:
    p = urlparse(url)
    q = dict(parse_qsl(p.query, keep_blank_values=True))
    q["download"] = "1"
    return urlunparse((p.scheme, p.netloc, p.path, p.params, urlencode(q), p.fragment))


def baixar_sharepoint(url: str) -> bytes:
    r = requests.get(
        url_download_sharepoint(url), timeout=30, allow_redirects=True,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
    )
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise PermissionError("O SharePoint pediu autenticação ou não devolveu um arquivo XLSX.")
    return r.content


def obter_bytes(fonte: str, url: str, local: str):
    """(bytes, descrição, aviso). SharePoint primeiro; arquivo local como contingência."""
    aviso = None
    if fonte == "SharePoint":
        try:
            return baixar_sharepoint(url), "SharePoint (online)", None
        except Exception as e:  # noqa: BLE001 - qualquer falha de rede cai no arquivo local
            aviso = str(e)
    caminho = Path(local)
    if caminho.exists():
        return caminho.read_bytes(), ("Arquivo local (contingência)" if aviso else "Arquivo local"), aviso
    raise FileNotFoundError(aviso or f"Arquivo não encontrado: {caminho}")


# ---------------------------------------------------------------- leitura da aba Geral
def _col(df: pd.DataFrame, nome: str, pos: int):
    alvo = norm(nome)
    for c in df.columns:
        if norm(c) == alvo:
            return c
    return df.columns[pos] if len(df.columns) > pos else None


def _data(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie, errors="coerce", dayfirst=True).dt.normalize()


def ler_migracoes(conteudo: bytes, aba: str = "Geral"):
    """Devolve (DataFrame de migrações, info). Uma linha por unidade, sem duplicidade de chave."""
    bruto = pd.read_excel(BytesIO(conteudo), sheet_name=aba, engine="openpyxl")
    bruto.columns = [str(c).strip() for c in bruto.columns]
    c = {k: _col(bruto, *v) for k, v in COLUNAS.items()}
    faltando = [k for k in ("status", "tipo", "restaurante") if c[k] is None]
    if faltando:
        raise KeyError(f"Colunas não encontradas na aba {aba}: {', '.join(faltando)}")

    mig = bruto[bruto[c["tipo"]].map(norm).str.startswith("MIGRACAO")].copy()
    status = mig[c["status"]].map(norm)
    valido = status.isin(["PREVISTO", "REALIZADO"]) & mig[c["restaurante"]].map(texto).ne("")
    info = {"linhas_migracao": int(len(mig)), "ignoradas": int((~valido).sum())}
    mig, status = mig[valido], status[valido]

    def get(chave):
        return mig[c[chave]] if c[chave] is not None else pd.Series([None] * len(mig), index=mig.index)

    out = pd.DataFrame({
        "unidade": get("restaurante").map(texto),
        "marca": get("marca").map(lambda v: MARCAS.get(norm(v), texto(v).title())),
        "responsavel": get("responsavel").map(texto),
        "etapa": get("etapa").map(lambda v: texto(v).capitalize()),
        "farol": get("farol").map(lambda v: FAROL_TEXTO.get(texto(v), texto(v))),
        "comentario": get("comentario").map(texto),
        "status_planilha": status.map({"PREVISTO": "previsto", "REALIZADO": "realizado"}),
        "data_prevista": _data(get("data_prevista")),
        "data_realizada": _data(get("data_realizada")),
    }).reset_index(drop=True)

    # Chave estável por unidade (marca + nome). Se a mesma unidade aparecer 2x, ganha sufixo #2, #3...
    base = out["marca"].map(norm) + "|" + out["unidade"].map(norm)
    seq = base.groupby(base).cumcount()
    out["chave"] = base.where(seq == 0, base + "#" + (seq + 1).astype(str))
    return out, info


# ---------------------------------------------------------------- edições do site sobre a planilha
def aplicar_edicoes(df: pd.DataFrame, edicoes: dict) -> pd.DataFrame:
    """Calcula data e status efetivos (planilha + edições do site).

    - Concluída na planilha (Status REALIZADO) prevalece sempre e não é editável.
    - Sem edição: previsto = "pendente" (data da planilha).
    - Com edição: valem a data e o status editados. Se a planilha mudou a data depois da edição,
      a edição é mantida e a linha recebe ``conflito=True`` para o time decidir.
    """
    d = df.copy()
    datas, status, editavel, editado, conflito, ed_em, obsoleta, plan = [], [], [], [], [], [], [], []
    for r in d.itertuples(index=False):
        ed = edicoes.get(r.chave)
        concl = r.status_planilha == "realizado"
        data_plan = r.data_realizada if concl and pd.notna(r.data_realizada) else r.data_prevista
        plan.append(data_plan)
        if concl:
            datas.append(data_plan)
            status.append("concluida")
            editavel.append(False)
            editado.append(False)
            conflito.append(False)
            obsoleta.append(bool(ed))
            ed_em.append(ed["atualizado_em"] if ed else "")
        elif ed:
            datas.append(pd.Timestamp(ed["data_prevista"]) if ed["data_prevista"] else r.data_prevista)
            status.append(ed["status"] if ed["status"] in STATUS_CODIGOS else "pendente")
            editavel.append(True)
            editado.append(True)
            conflito.append(ed["base_data"] != iso(r.data_prevista))
            obsoleta.append(False)
            ed_em.append(ed["atualizado_em"])
        else:
            datas.append(r.data_prevista)
            status.append("pendente")
            editavel.append(True)
            editado.append(False)
            conflito.append(False)
            obsoleta.append(False)
            ed_em.append("")
    d["data_planilha"] = pd.to_datetime(pd.Series(plan, index=d.index))
    d["data"] = pd.to_datetime(pd.Series(datas, index=d.index))
    d["status"] = status
    d["editavel"] = editavel
    d["editado"] = editado
    d["conflito"] = conflito
    d["edicao_obsoleta"] = obsoleta
    d["editado_em"] = ed_em
    return d
