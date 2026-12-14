"""Calendário de Migrações - Grupo Trigo (Pré-Op).

Site independente do dashboard de projetos: lê a MESMA planilha-base (aba Geral, Tipo = MIGRAÇÃO),
mostra as migrações num calendário mensal e permite editar data e status direto na tela.
As edições ficam em banco próprio e são preservadas a cada nova leitura da planilha.

Executar:  streamlit run app.py
"""
import calendar
from collections import defaultdict
from datetime import date, datetime

import pandas as pd
import streamlit as st

from src import config, dados, tema
from src.store import Store

st.set_page_config(page_title="Calendário de migrações", layout="wide")
st.markdown(tema.css(), unsafe_allow_html=True)

MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
DIAS = ["SEG", "TER", "QUA", "QUI", "SEX", "SÁB", "DOM"]
ROTULO_STATUS = dados.STATUS_ROTULOS
CODIGO_POR_ROTULO = {v: k for k, v in ROTULO_STATUS.items()}


# ------------------------------------------------------------------ recursos em cache
@st.cache_resource
def obter_store(url: str) -> Store:
    return Store(url)


@st.cache_data(ttl=config.INTERVALO_ATUALIZACAO_SEG, show_spinner="Lendo a planilha-base...")
def carregar(fonte: str, url: str, local: str):
    conteudo, descricao, aviso = dados.obter_bytes(fonte, url, local)
    df, info = dados.ler_migracoes(conteudo, config.ABA)
    return df, info, descricao, aviso, datetime.now().strftime("%d/%m/%Y %H:%M")


# ------------------------------------------------------------------ estado
hoje = date.today()
st.session_state.setdefault("ano_sel", hoje.year)
st.session_state.setdefault("mes_sel", MESES[hoje.month - 1])
st.session_state["editor"] = True  # edição aberta, sem senha


def mover(delta: int):
    i = MESES.index(st.session_state["mes_sel"]) + delta
    ano = st.session_state["ano_sel"] + (i // 12)
    st.session_state["mes_sel"] = MESES[i % 12]
    st.session_state["ano_sel"] = ano


def ir_hoje():
    st.session_state["ano_sel"], st.session_state["mes_sel"] = hoje.year, MESES[hoje.month - 1]


# ------------------------------------------------------------------ barra lateral
with st.sidebar:
    st.header("Fonte de dados")
    fonte = st.radio("Origem", ["SharePoint", "Arquivo local"], index=0)
    st.caption("A planilha é relida a cada 1 hora. Edições feitas no site nunca são apagadas pela leitura.")
    local = st.text_input("Arquivo local / contingência", value=config.valor("PLANILHA_LOCAL", config.PLANILHA_LOCAL_PADRAO))
    if st.button("Atualizar planilha agora", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ------------------------------------------------------------------ dados
try:
    base, info, descricao, aviso, lido_em = carregar(fonte, config.valor("PLANILHA_URL", config.PLANILHA_URL_PADRAO), local)
except Exception as e:  # noqa: BLE001
    st.markdown(tema.cabecalho(), unsafe_allow_html=True)
    st.error(f"Não foi possível carregar a planilha-base: {e}")
    st.stop()

store = obter_store(config.valor("DATABASE_URL", config.DATABASE_URL_PADRAO))
df = dados.aplicar_edicoes(base, store.edicoes())

st.markdown(tema.cabecalho(), unsafe_allow_html=True)
st.markdown("<div class='tr-faixa'></div>", unsafe_allow_html=True)
if aviso:
    st.markdown(f"<div class='tr-aviso'>O SharePoint não respondeu; usando o arquivo local. Detalhe: {aviso[:160]}</div>",
                unsafe_allow_html=True)

# ------------------------------------------------------------------ detalhes / edição
SULTS_URL = getattr(config, "SULTS_CHAMADOS_URL", "https://grupotrigo.sults.com.br/chamados/recebido?i=0")


@st.dialog("Adicionar unidade neste dia")
def adicionar_unidade(dia: date):
    st.markdown(f"**Data escolhida:** {dia.strftime('%d/%m/%Y')} ({DIAS[dia.weekday()].capitalize()})")
    st.write("Para incluir uma nova unidade no calendário, abra um chamado no Sults. "
             "A inclusão é feita pela equipe a partir do chamado.")
    st.markdown("**Informe no chamado:** marca, nome da unidade, responsável e a data de migração desejada.")
    st.code(f"Solicitação de inclusão de unidade no Calendário de Migrações\nData desejada: {dia.strftime('%d/%m/%Y')}\n"
            "Marca:\nUnidade:\nResponsável:", language=None)
    st.link_button("Abrir chamado no Sults", SULTS_URL, type="primary", use_container_width=True)


@st.dialog("Detalhes da migração", width="large")
def detalhes(u: dict):
    st.markdown(f"### {u['unidade']}")
    cor = tema.CORES[u["status"]]
    texto_cor = "#fff" if u["status"] == "concluida" else tema.TEXTO
    st.markdown(
        f"<span style='background:{cor};color:{texto_cor};padding:3px 10px;border-radius:12px;font-weight:700;font-size:13px;'>"
        f"{ROTULO_STATUS[u['status']]}</span>", unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    c1.markdown(f"**Marca**  \n{u['marca'] or '-'}")
    c2.markdown(f"**Responsável**  \n{u['responsavel'] or '-'}")
    c3.markdown(f"**Etapa**  \n{u['etapa'] or '-'}")
    c1, c2, c3 = st.columns(3)
    c1.markdown(f"**Data na planilha**  \n{u['data_planilha_br']}")
    c2.markdown(f"**Data no calendário**  \n{u['data_br']}")
    c3.markdown(f"**Farol de riscos**  \n{u['farol'] or '-'}")
    if u["comentario"]:
        st.markdown(f"**Comentários da planilha**  \n{u['comentario']}")

    if u["concluida_planilha"]:
        st.info("Concluída na planilha-base (Status REALIZADO). Esta informação vem da planilha e não é editada pelo site.")
        if u["edicao_obsoleta"]:
            st.caption("Havia uma edição anterior do site para esta unidade; a conclusão registrada na planilha prevalece.")
        return
    if u["conflito"]:
        st.warning(f"Depois da sua edição, a planilha passou a indicar a data {u['data_planilha_br']}. "
                   "Sua edição foi mantida; use 'Voltar para a planilha' para adotar a data da planilha.")

    if True:
        st.markdown("---")
        f1, f2 = st.columns(2)
        data_atual = pd.Timestamp(u["data_iso"]).date() if u["data_iso"] else date.today()
        nova_data = f1.date_input("Data prevista de migração", value=data_atual, format="DD/MM/YYYY", key=f"d_{u['chave']}")
        novo_rotulo = f2.radio("Status", list(ROTULO_STATUS.values()), index=list(ROTULO_STATUS).index(u["status"]),
                               key=f"s_{u['chave']}")
        b1, b2 = st.columns(2)
        if b1.button("Salvar alterações", type="primary", use_container_width=True, key=f"salvar_{u['chave']}"):
            store.salvar(u["chave"], nova_data.isoformat(), CODIGO_POR_ROTULO[novo_rotulo], u["base_data_iso"], "previsto",
                         u["data_iso"], u["status"])
            st.toast("Alterações salvas.")
            st.rerun()
        if u["editado"] and b2.button("Voltar para a planilha", use_container_width=True, key=f"rev_{u['chave']}"):
            store.reverter(u["chave"])
            st.toast("Unidade voltou a refletir a planilha.")
            st.rerun()
    if u["editado"]:
        st.caption(f"Última edição no site: {u['editado_em']}")
        hist = store.historico(u["chave"])
        if hist:
            with st.expander("Histórico de alterações"):
                for h in hist:
                    st.write(f"{h['em']} · {h['campo']}: {h['de']} → {h['para']}")


def dict_unidade(r) -> dict:
    br = lambda d: "Sem data" if pd.isna(d) else pd.Timestamp(d).strftime("%d/%m/%Y")  # noqa: E731
    return {
        "chave": r.chave, "unidade": r.unidade, "marca": r.marca, "responsavel": r.responsavel, "etapa": r.etapa,
        "farol": r.farol, "comentario": r.comentario, "status": r.status, "editado": bool(r.editado), "conflito": bool(r.conflito),
        "edicao_obsoleta": bool(r.edicao_obsoleta), "editado_em": r.editado_em, "concluida_planilha": not bool(r.editavel),
        "data_iso": dados.iso(r.data), "data_br": br(r.data), "data_planilha_br": br(r.data_planilha),
        "base_data_iso": dados.iso(r.data_prevista),
    }


# ------------------------------------------------------------------ filtros
with st.container():
    f1, f2, f3 = st.columns([2, 2, 2])
    marcas_sel = f1.multiselect("Marca", sorted(df["marca"].unique()), placeholder="Todas as marcas")
    status_sel = f2.multiselect("Status", list(ROTULO_STATUS.values()), placeholder="Todos os status")
    busca = f3.text_input("Buscar unidade", placeholder="Digite parte do nome")

fil = df
if marcas_sel:
    fil = fil[fil["marca"].isin(marcas_sel)]
if status_sel:
    fil = fil[fil["status"].isin([CODIGO_POR_ROTULO[s] for s in status_sel])]
if busca.strip():
    fil = fil[fil["unidade"].map(dados.norm).str.contains(dados.norm(busca), regex=False)]

# ------------------------------------------------------------------ navegação do mês
anos = sorted({hoje.year - 1, hoje.year, hoje.year + 1, *[int(a) for a in df["data"].dropna().dt.year.unique()]})
n1, n2, n3, n4, n5, _ = st.columns([0.6, 1.6, 1.0, 0.6, 0.9, 4])
n1.button("◀", on_click=mover, args=(-1,), use_container_width=True, help="Mês anterior")
n2.selectbox("Mês", MESES, key="mes_sel", label_visibility="collapsed")
n3.selectbox("Ano", anos, key="ano_sel", label_visibility="collapsed")
n4.button("▶", on_click=mover, args=(1,), use_container_width=True, help="Próximo mês")
n5.button("Hoje", on_click=ir_hoje, use_container_width=True)
ano, mes = st.session_state["ano_sel"], MESES.index(st.session_state["mes_sel"]) + 1

do_mes = fil[(fil["data"].dt.year == ano) & (fil["data"].dt.month == mes)]
st.markdown(f"<div class='tr-mes'>{MESES[mes - 1]} de {ano}</div>", unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)
k1.markdown(tema.kpi("Migrações no mês", len(do_mes)), unsafe_allow_html=True)
k2.markdown(tema.kpi("Pendentes de confirmação", int((do_mes["status"] == "pendente").sum()), tema.COR_PENDENTE), unsafe_allow_html=True)
k3.markdown(tema.kpi("Data confirmada", int((do_mes["status"] == "confirmada").sum()), tema.COR_CONFIRMADA), unsafe_allow_html=True)
k4.markdown(tema.kpi("Concluídas", int((do_mes["status"] == "concluida").sum()), tema.COR_CONCLUIDA), unsafe_allow_html=True)
st.markdown(tema.legenda(), unsafe_allow_html=True)

aba_cal, aba_lista = st.tabs(["Calendário", "Lista do mês"])

# ------------------------------------------------------------------ calendário
with aba_cal:
    por_dia = defaultdict(list)
    for r in do_mes.sort_values(["data", "marca", "unidade"]).itertuples(index=False):
        por_dia[r.data.date()].append(r)

    cab = st.columns(7, gap="small")
    for col, nome in zip(cab, DIAS):
        col.markdown(f"<div class='tr-dow'>{nome}</div>", unsafe_allow_html=True)

    contador = 0
    for semana in calendar.Calendar(firstweekday=0).monthdatescalendar(ano, mes):
        cols = st.columns(7, gap="small")
        for col, dia in zip(cols, semana):
            no_mes = dia.month == mes
            tipo = "hoje" if dia == hoje else ("fora" if not no_mes else "dia")
            with col:
                with st.container(border=False, key=f"dia-{tipo}-{dia.isoformat()}"):
                    classe = "hoje" if dia == hoje else ("fora" if not no_mes else "")
                    st.markdown(f"<div class='tr-dia {classe}'>{dia.day}</div>", unsafe_allow_html=True)
                    if no_mes:
                        if st.button("＋", key=f"add-{dia.isoformat()}", help="Adicionar unidade neste dia (via chamado no Sults)"):
                            st.session_state["adicionar"] = dia
                        for r in por_dia.get(dia, []):
                            contador += 1
                            if st.button(r.unidade, key=f"chip-{r.status}-{contador}", use_container_width=True,
                                         help=f"{r.marca} · {ROTULO_STATUS[r.status]}"):
                                st.session_state["abrir"] = dict_unidade(r)

    sem_data = fil[fil["data"].isna()]
    if not sem_data.empty:
        with st.expander(f"Sem data prevista ({len(sem_data)})"):
            st.caption("Migrações previstas na planilha ainda sem data. Abra a unidade para definir a data .")
            cs = st.columns(4)
            for i, r in enumerate(sem_data.sort_values(["marca", "unidade"]).itertuples(index=False)):
                with cs[i % 4]:
                    if st.button(r.unidade, key=f"chip-{r.status}-sd-{i}", use_container_width=True, help=r.marca):
                        st.session_state["abrir"] = dict_unidade(r)

# ------------------------------------------------------------------ lista
with aba_lista:
    if do_mes.empty:
        st.info("Nenhuma migração neste mês com os filtros atuais.")
    else:
        lista = do_mes.sort_values(["data", "marca", "unidade"]).assign(
            Data=lambda x: x["data"].dt.strftime("%d/%m/%Y"),
            Situação=lambda x: x["status"].map(ROTULO_STATUS),
            Origem=lambda x: x["editado"].map({True: "Editado no site", False: "Planilha"}),
        )
        st.dataframe(lista[["Data", "unidade", "marca", "Situação", "responsavel", "etapa", "Origem"]].rename(columns={
            "unidade": "Unidade", "marca": "Marca", "responsavel": "Responsável", "etapa": "Etapa"}),
            use_container_width=True, hide_index=True)

alvo = st.session_state.pop("abrir", None)
novo_dia = st.session_state.pop("adicionar", None)
if alvo:
    detalhes(alvo)
elif novo_dia:
    adicionar_unidade(novo_dia)

st.markdown(
    f"<div class='tr-rodape'>Fonte: planilha PROJETOS PREOP 2026 - DASH, aba {config.ABA} (Tipo = Migração) · {descricao} · "
    f"leitura em {lido_em} · {len(df)} migrações na base ({int((df['status'] == 'concluida').sum())} concluídas) · "
    f"{int(df['editado'].sum())} com edição feita no site.</div>",
    unsafe_allow_html=True,
)

