"""Identidade visual Grupo Trigo (institucional): preto, cinza e branco; amarelo só em destaques."""
from __future__ import annotations

import base64
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"

PRETO, TEXTO, CINZA, CINZA_CLARO, FUNDO, AMARELO = "#000000", "#1A1A1A", "#737476", "#D9D9DA", "#F4F4F4", "#FFA800"
# Status do calendário
COR_PENDENTE = "#F7AB00"      # amarelo: data prevista, falta confirmar
COR_CONFIRMADA = "#A8DDB1"    # verde-claro: data confirmada
COR_CONCLUIDA = "#006641"     # verde-escuro: migração concluída
CORES = {"pendente": COR_PENDENTE, "confirmada": COR_CONFIRMADA, "concluida": COR_CONCLUIDA}


def _b64(nome: str) -> str:
    return base64.b64encode((ASSETS / nome).read_bytes()).decode()


def css() -> str:
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;600;700&family=Roboto+Slab:wght@300;500;700&display=swap');
.stApp {{ background:{FUNDO}; font-family:Montserrat,'Segoe UI',Arial,sans-serif; color:{TEXTO}; }}
.block-container {{ max-width:1500px; padding-top:3.6rem; padding-bottom:2.5rem; }}
h1,h2,h3 {{ font-family:'Museo Slab','Roboto Slab',Georgia,serif; font-weight:500; color:{PRETO}; letter-spacing:-.01em; }}
[data-testid="stSidebar"] {{ background:#FFFFFF; border-right:1px solid {CINZA_CLARO}; }}
.tr-head {{ display:flex; justify-content:space-between; align-items:center; gap:16px; padding:0 2px 8px 2px;
            color:{CINZA}; font-size:13px; }}
.tr-head b {{ color:{TEXTO}; }}
.tr-head img {{ height:30px; }}
.tr-line {{ height:1.5px; background:{PRETO}; margin-bottom:14px; }}
.tr-titulo {{ font-family:'Museo Slab','Roboto Slab',Georgia,serif; font-weight:500; font-size:38px; color:{PRETO};
              line-height:1.1; margin:6px 0 0 0; }}
.tr-sublinhado {{ height:5px; width:180px; background:{AMARELO}; margin:8px 0 10px 0; }}
.tr-sub {{ color:{CINZA}; font-size:14px; margin-bottom:14px; }}
.tr-faixa {{ width:100%; height:6px; margin:4px 0 14px 0; background:url(data:image/png;base64,{_b64('faixa-marcas.png')})
             center/100% 100% no-repeat; }}
.tr-legenda {{ display:flex; gap:18px; flex-wrap:wrap; font-size:13px; color:{TEXTO}; margin:4px 0 10px 0; }}
.tr-legenda span.dot {{ display:inline-block; width:14px; height:14px; border-radius:4px; margin-right:6px; vertical-align:-2px; }}
.tr-kpi {{ background:#fff; border-radius:12px; padding:12px 16px; border-top:4px solid {PRETO};
           box-shadow:0 1px 6px rgba(0,0,0,.06); }}
.tr-kpi .n {{ font-family:'Museo Slab','Roboto Slab',Georgia,serif; font-size:30px; font-weight:500; color:{PRETO}; line-height:1.1; }}
.tr-kpi .l {{ font-size:12px; color:{CINZA}; font-weight:600; letter-spacing:.3px; }}
.tr-dow {{ text-align:center; font-weight:700; font-size:12px; letter-spacing:1px; color:{CINZA}; padding:4px 0; }}
.tr-mes {{ font-family:'Museo Slab','Roboto Slab',Georgia,serif; font-size:26px; font-weight:500; color:{PRETO}; margin:4px 0 6px 0; }}
.tr-dia {{ font-weight:700; font-size:13px; color:{TEXTO}; margin-bottom:4px; }}
.tr-dia.fora {{ color:#B5B6B8; font-weight:600; }}
.tr-dia.hoje {{ display:inline-block; background:{AMARELO}; color:{PRETO}; border-radius:50%; min-width:24px; height:24px;
                line-height:24px; text-align:center; }}
.tr-rodape {{ color:{CINZA}; font-size:12px; margin-top:18px; border-top:1px solid {CINZA_CLARO}; padding-top:8px; }}
.tr-aviso {{ background:#FFF4D6; border-left:4px solid {AMARELO}; border-radius:6px; padding:8px 12px; font-size:13px; margin:6px 0; }}

/* célula do dia */
[class*="st-key-dia-"] {{ background:#fff; border:1px solid {CINZA_CLARO}; border-radius:10px; min-height:132px; padding:6px 6px 8px 6px; }}
[class*="st-key-dia-hoje"] {{ border:2px solid {AMARELO}; }}
[class*="st-key-dia-fora"] {{ background:#FAFAFA; }}

/* unidades no calendário (botões coloridos pelo status) */
[class*="st-key-chip-"] button {{ min-height:0; padding:3px 7px; border-radius:6px; width:100%; justify-content:flex-start; }}
[class*="st-key-chip-"] button p {{ font-size:11.5px; font-weight:600; line-height:1.2; text-align:left; white-space:normal; }}
[class*="st-key-chip-pendente"] button {{ background:{COR_PENDENTE}; border:1px solid #D99200; color:{TEXTO}; }}
[class*="st-key-chip-confirmada"] button {{ background:{COR_CONFIRMADA}; border:1px solid #7CC48A; color:#0B3D1F; }}
[class*="st-key-chip-concluida"] button {{ background:{COR_CONCLUIDA}; border:1px solid #004D31; color:#FFFFFF; }}
[class*="st-key-chip-"] button:hover {{ filter:brightness(.93); }}
[class*="st-key-chip-"] {{ margin-bottom:-6px; }}
[class*="st-key-add-"] button {{ min-height:0; width:auto; padding:0 7px; border:1px dashed {CINZA_CLARO}; background:transparent; color:{CINZA}; border-radius:6px; }}
[class*="st-key-add-"] button p {{ font-size:12px; line-height:1.3; }}
[class*="st-key-add-"] button:hover {{ border-color:{AMARELO}; color:{TEXTO}; background:#FFF8E5; }}
</style>
"""


def cabecalho() -> str:
    return (
        "<div class='tr-head'><span>Nosso propósito é <b>democratizar a boa culinária</b></span>"
        f"<img src='data:image/png;base64,{_b64('logo-trigo-preto.png')}' alt='Grupo Trigo'/></div>"
        "<div class='tr-line'></div>"
        "<div class='tr-titulo'>Calendário de migrações</div><div class='tr-sublinhado'></div>"
        "<div class='tr-sub'>Pré-Op · programação mensal das migrações por unidade, com status e edição direta no site</div>"
    )


def legenda() -> str:
    return (
        "<div class='tr-legenda'>"
        f"<div><span class='dot' style='background:{COR_PENDENTE}'></span>Pendente de confirmação</div>"
        f"<div><span class='dot' style='background:{COR_CONFIRMADA};border:1px solid #7CC48A'></span>Data confirmada</div>"
        f"<div><span class='dot' style='background:{COR_CONCLUIDA}'></span>Migração concluída</div></div>"
    )


def kpi(rotulo: str, valor, cor: str = PRETO) -> str:
    return f"<div class='tr-kpi' style='border-top-color:{cor}'><div class='n'>{valor}</div><div class='l'>{rotulo}</div></div>"

