#!/usr/bin/env python3
"""
╔═══════════════════════════════════════════════════════════════╗
║  CALCULADORA DE METAS — Versão Streamlit                      ║
║  Convertida a partir da versão desktop (PySide6), preservando ║
║  a lógica de negócio original (OOP) e o tema visual            ║
║  inspirado em Regular Show.                                    ║
║                                                                  ║
║  Dependências:                                                 ║
║    pip install streamlit pandas openpyxl plotly                ║
║                                                                  ║
║  Execute:                                                       ║
║    streamlit run streamlit_app.py                              ║
╚═══════════════════════════════════════════════════════════════╝
"""

import random
from abc import ABC, abstractmethod
from collections import defaultdict

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ═══════════════════════════════════════════════════════════════
#  LÓGICA DE NEGÓCIO (mesma estrutura de vendedoresII.py)
# ═══════════════════════════════════════════════════════════════
class IAvaliavel(ABC):
    @abstractmethod
    def calcular_progresso(self) -> float: ...
    @abstractmethod
    def relatorio(self) -> str: ...


class Vendedor(IAvaliavel):
    def __init__(self, nome: str, setor: str, meta: float):
        self.__nome = nome
        self.__setor = setor
        self.__meta = meta
        self.__vendas = 0.0

    @property
    def nome(self): return self.__nome
    @nome.setter
    def nome(self, v):
        if not v.strip():
            raise ValueError("Nome vazio.")
        self.__nome = v.strip()

    @property
    def setor(self): return self.__setor
    @setor.setter
    def setor(self, v): self.__setor = v.strip()

    @property
    def meta(self): return self.__meta
    @meta.setter
    def meta(self, v):
        if v <= 0:
            raise ValueError("Meta deve ser positiva.")
        self.__meta = v

    @property
    def vendas(self): return self.__vendas
    @vendas.setter
    def vendas(self, v):
        if v < 0:
            raise ValueError("Vendas não podem ser negativas.")
        self.__vendas = v

    def calcular_progresso(self) -> float:
        return (self.__vendas / self.__meta) * 100 if self.__meta > 0 else 0

    def relatorio(self) -> str:
        status = "✔ Bateu!" if self.__vendas >= self.__meta else "✘ Não bateu."
        return f"{self.__nome} | {self.__setor} | R$ {self.__vendas:.2f} | {self.calcular_progresso():.1f}% | {status}"

    def __str__(self): return self.relatorio()
    def __repr__(self):
        return f"Vendedor({self.__nome!r}, {self.__setor!r}, {self.__vendas:.2f})"
    def __len__(self): return len(self.__nome)


class VendedorComBonus(Vendedor):
    FAIXAS = [(200, 0.15), (150, 0.10), (100, 0.05), (0, 0.00)]

    def __init__(self, nome, setor, meta, salario_base=2000.0):
        super().__init__(nome, setor, meta)
        self.salario_base = salario_base

    def calcular_bonus(self) -> float:
        p = self.calcular_progresso()
        for minimo, pct in self.FAIXAS:
            if p >= minimo:
                return self.salario_base * pct
        return 0.0

    def relatorio(self) -> str:
        return f"{super().relatorio()} | Bônus: R$ {self.calcular_bonus():.2f}"


class VendedorSuperstar(Vendedor):
    def calcular_progresso(self) -> float:
        return min(super().calcular_progresso(), 999.0)

    def relatorio(self) -> str:
        return f"★ SUPERSTAR ★ {super().relatorio()}"


class GerenciadorVendas:
    """Orquestra o carregamento e a classificação dos vendedores."""

    def __init__(self, meta_padrao: float = 1567.70):
        self.META_PADRAO = meta_padrao
        self._vendedores: list = []

    def __len__(self): return len(self._vendedores)

    @property
    def vendedores(self) -> list:
        return self._vendedores

    def carregar_dados(self, df_vendas: pd.DataFrame, df_produtos: pd.DataFrame,
                        df_vendedores: pd.DataFrame, salario_base: float = 2000.0) -> list:
        df_v = df_vendas.copy()
        df_v.columns = [str(c).strip().lower() for c in df_v.columns]
        if "vendedores" in df_v.columns and "vendedor" not in df_v.columns:
            df_v = df_v.rename(columns={"vendedores": "vendedor"})

        df_p = df_produtos.copy()
        df_p.columns = [str(c).strip().lower() for c in df_p.columns]

        df_s = df_vendedores.copy()
        df_s.columns = [str(c).strip().lower() for c in df_s.columns]
        if "eletronicos" in df_s.columns and "setor" not in df_s.columns:
            df_s = df_s.rename(columns={"eletronicos": "setor"})

        faltando = []
        if not {"vendedor", "produto", "quantidade"}.issubset(df_v.columns):
            faltando.append("vendas.xlsx precisa ter as colunas: vendedores (ou vendedor), produto, quantidade")
        if not {"produto", "preco"}.issubset(df_p.columns):
            faltando.append("produtos.xlsx precisa ter as colunas: produto, preco")
        if not {"vendedor", "setor"}.issubset(df_s.columns):
            faltando.append("vendedores.xlsx precisa ter as colunas: vendedor, setor")
        if faltando:
            raise ValueError(" | ".join(faltando))

        df_v["quantidade"] = pd.to_numeric(df_v["quantidade"], errors="coerce").fillna(0)
        df_p["preco"] = pd.to_numeric(df_p["preco"], errors="coerce").fillna(0)
        df_v["produto"] = df_v["produto"].astype(str).str.strip().str.lower()
        df_p["produto"] = df_p["produto"].astype(str).str.strip().str.lower()
        df_v["vendedor"] = df_v["vendedor"].astype(str).str.strip()
        df_s["vendedor"] = df_s["vendedor"].astype(str).str.strip()
        df_s["setor"] = df_s["setor"].astype(str).str.strip().str.lower()

        df_d = pd.merge(df_v, df_p, on="produto", how="left")
        df_d["preco"] = df_d["preco"].fillna(0)
        df_d["faturamento"] = df_d["quantidade"] * df_d["preco"]
        totais = df_d.groupby("vendedor")["faturamento"].sum().to_dict()

        self._vendedores = []
        for _, row in df_s.iterrows():
            nome, setor = row["vendedor"], row["setor"]
            total = float(totais.get(nome, 0.0))
            if total >= self.META_PADRAO * 2:
                v = VendedorSuperstar(nome, setor, self.META_PADRAO)
            elif setor in ("eletronicos", "domesticos"):
                v = VendedorComBonus(nome, setor, self.META_PADRAO, salario_base)
            else:
                v = Vendedor(nome, setor, self.META_PADRAO)
            v.vendas = total
            self._vendedores.append(v)
        return self._vendedores


# ═══════════════════════════════════════════════════════════════
#  TEMA — mesma paleta da versão desktop (Regular Show)
# ═══════════════════════════════════════════════════════════════
class T:
    PRIMARY      = "#00B4D8"
    PRIMARY_DK   = "#0096B7"
    PRIMARY_LT   = "#90E0EF"
    SECONDARY    = "#FF6B35"
    SECONDARY_LT = "#FFD6C2"
    ACCENT       = "#7CB518"
    ACCENT_LT    = "#D4E8A8"
    BG           = "#F0F4E8"
    BG_SIDEBAR   = "#1B2838"
    BG_SIDEBAR2  = "#243447"
    BG_CARD      = "#FFFFFF"
    TXT          = "#1B2838"
    TXT2         = "#5A6C7D"
    TXT_MUTED    = "#8E9EAB"
    OK           = "#2D6A4F"
    OK_LT        = "#D8F3DC"
    WARN         = "#B8860B"
    WARN_LT      = "#FFF3CD"
    ERR          = "#E63946"
    ERR_LT       = "#FFE0E3"
    BORDER       = "#E2E8D0"
    PINK         = "#EC4899"
    PINK_LT      = "#FCE7F3"

SETOR_CORES = {
    "roupas":      (T.PRIMARY, "#D4F1F9"),
    "eletronicos": (T.SECONDARY, T.SECONDARY_LT),
    "domesticos":  (T.ACCENT, T.ACCENT_LT),
    "cosmeticos":  (T.PINK, T.PINK_LT),
    "acessorios":  ("#7C3AED", "#EDE9FE"),
}
_FALLBACK_PALETTE = [
    ("#0EA5E9", "#E0F2FE"), ("#F59E0B", "#FEF3C7"), ("#10B981", "#D1FAE5"),
    ("#EF4444", "#FEE2E2"), ("#8B5CF6", "#EDE9FE"), ("#06B6D4", "#CFFAFE"),
]

def cor_setor(setor: str):
    s = (setor or "").strip().lower()
    if s in SETOR_CORES:
        return SETOR_CORES[s]
    idx = sum(ord(c) for c in s) % len(_FALLBACK_PALETTE) if s else 0
    return _FALLBACK_PALETTE[idx]


def fmt_moeda(v: float) -> str:
    try:
        return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return f"R$ {v}"


# ═══════════════════════════════════════════════════════════════
#  DADOS DE EXEMPLO (para explorar o sistema sem arquivos reais)
# ═══════════════════════════════════════════════════════════════
def gerar_dados_exemplo():
    rnd = random.Random(42)
    nomes = [
        "ana silva", "bruno oliveira", "carla mendes", "diego santos",
        "eduardo pereira", "fernanda costa", "gustavo lima", "helena rocha",
        "igor almeida", "juliana souza", "kaique ferreira", "larissa martins",
        "marcos ribeiro", "natalia gomes", "otavio barros", "patricia dias",
    ]
    setores_ciclo = ["roupas", "eletronicos", "domesticos", "cosmeticos", "acessorios"]
    multiplicadores = [0.35, 0.62, 0.88, 0.99, 1.05, 1.22, 1.45, 1.68,
                        1.9, 2.05, 2.3, 2.6, 0.55, 1.15, 3.1, 0.75]

    produtos = [
        ("camisa polo algodão", 129.90), ("calça jeans premium", 189.90),
        ("vestido floral", 159.90), ("smartphone", 1899.00),
        ("fone de ouvido bluetooth", 249.90), ("smart tv 50 polegadas", 2399.00),
        ("liquidificador", 189.90), ("air fryer", 349.90),
        ("jogo de panelas", 299.90), ("batom matte", 39.90),
        ("perfume importado", 219.90), ("kit skincare", 149.90),
        ("bolsa de couro", 259.90), ("óculos de sol", 179.90),
        ("relógio esportivo", 329.90),
    ]

    meta_base = 1567.70
    vendas_rows = []
    for nome, mult in zip(nomes, multiplicadores):
        alvo = meta_base * mult
        escolhidos = rnd.sample(produtos, k=rnd.choice([1, 2]))
        restante = alvo
        for i, (prod, preco) in enumerate(escolhidos):
            if i == len(escolhidos) - 1:
                qtd = max(1, round(restante / preco))
            else:
                fatia = restante * rnd.uniform(0.35, 0.65)
                qtd = max(1, round(fatia / preco))
                restante -= qtd * preco
            vendas_rows.append({"vendedores": nome, "produto": prod, "quantidade": qtd})

    vendedores_rows = [
        {"vendedor": nome, "setor": setores_ciclo[i % len(setores_ciclo)]}
        for i, nome in enumerate(nomes)
    ]
    produtos_rows = [{"produto": p, "preco": pr} for p, pr in produtos]

    return (
        pd.DataFrame(vendas_rows),
        pd.DataFrame(produtos_rows),
        pd.DataFrame(vendedores_rows),
    )


# ═══════════════════════════════════════════════════════════════
#  CONFIGURAÇÃO DA PÁGINA E ESTILO
# ═══════════════════════════════════════════════════════════════
def configurar_pagina():
    st.set_page_config(
        page_title="Calculadora de Metas",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def injetar_css():
    st.markdown(f"""
    <style>
        .stApp {{ background: {T.BG}; }}
        [data-testid="stSidebar"] {{
            background: linear-gradient(180deg, {T.BG_SIDEBAR}, {T.BG_SIDEBAR2});
        }}
        [data-testid="stSidebar"] .stMarkdown, [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] p {{ color: #F5F7FA; }}
        [data-testid="stSidebar"] hr {{ border-color: rgba(255,255,255,0.12); }}

        div[data-testid="stVerticalBlockBorderWrapper"] {{
            border-radius: 16px !important;
            border-color: {T.BORDER} !important;
        }}

        .sidebar-logo {{ font-size: 18px; font-weight: 800; line-height: 1.3; padding: 6px 2px 2px 2px; }}
        .sidebar-logo span {{ font-size: 13px; font-weight: 400; color: #A9B7C6; }}
        .sidebar-version {{ font-size: 11px; color: #8E9EAB; padding-top: 10px; }}

        .page-title {{ font-size: 26px; font-weight: 800; color: {T.TXT}; margin-bottom: 2px; }}
        .page-subtitle {{ font-size: 13.5px; color: {T.TXT2}; margin-bottom: 14px; }}
        .section-title {{ font-size: 16px; font-weight: 700; color: {T.TXT}; margin: 18px 0 10px 0; }}
        .card-title {{ font-size: 14px; font-weight: 700; color: {T.TXT}; margin-bottom: 10px; }}

        .metric-card {{
            background: {T.BG_CARD}; border-radius: 14px; border: 1px solid {T.BORDER};
            box-shadow: 0 1px 3px rgba(27,40,56,0.06); padding: 16px 18px;
            display: flex; align-items: center; gap: 14px; margin-bottom: 14px;
            transition: box-shadow .2s ease, transform .2s ease;
        }}
        .metric-card:hover {{ box-shadow: 0 6px 16px rgba(27,40,56,0.10); transform: translateY(-2px); }}
        .metric-icon {{
            width: 48px; height: 48px; border-radius: 13px; flex-shrink: 0;
            display: flex; align-items: center; justify-content: center; font-size: 21px;
        }}
        .metric-title {{ font-size: 10.5px; color: {T.TXT2}; text-transform: uppercase; letter-spacing: .5px; font-weight: 700; }}
        .metric-value {{ font-size: 22px; font-weight: 800; color: {T.TXT}; }}

        .badge {{ display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 11px; font-weight: 700; }}

        .rank-row {{
            display: flex; align-items: center; gap: 10px; padding: 7px 2px;
            border-bottom: 1px solid {T.BG}; font-size: 13.5px; color: {T.TXT};
        }}
        .rank-row:last-child {{ border-bottom: none; }}

        .detail-card {{ background: {T.BG_CARD}; border-radius: 14px; padding: 16px 18px; margin-top: 6px; }}
        .detail-header {{ font-size: 17px; font-weight: 800; color: {T.TXT}; margin-bottom: 10px; }}
        .detail-row {{
            display: flex; justify-content: space-between; padding: 5px 0;
            font-size: 13.5px; color: {T.TXT2}; border-bottom: 1px dashed {T.BORDER};
        }}
        .detail-row:last-child {{ border-bottom: none; }}
        .detail-row b {{ color: {T.TXT}; }}

        .sector-card {{ background: {T.BG_CARD}; border-radius: 14px; padding: 14px 16px; margin-bottom: 14px; }}
        .sector-header {{ display: flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 700; color: {T.TXT}; margin-bottom: 8px; }}
        .dot {{ width: 11px; height: 11px; border-radius: 6px; display: inline-block; }}
    </style>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════
#  GRÁFICOS (Plotly)
# ═══════════════════════════════════════════════════════════════
def grafico_barras_setor(dados: dict):
    itens = sorted(dados.items(), key=lambda x: -x[1])
    setores = [s.capitalize() for s, _ in itens]
    valores = [v for _, v in itens]
    cores = [cor_setor(s)[0] for s, _ in itens]
    fig = go.Figure(go.Bar(
        x=setores, y=valores, marker_color=cores,
        text=[fmt_moeda(v) for v in valores], textposition="outside",
        hovertemplate="%{x}<br>%{text}<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text="Faturamento por Setor", font=dict(size=15, color=T.TXT)),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=45, b=10), height=300,
        yaxis=dict(showgrid=True, gridcolor=T.BORDER, tickprefix="R$ "),
        xaxis=dict(showgrid=False),
        font=dict(color=T.TXT2, size=12),
        showlegend=False,
    )
    return fig


def grafico_donut(bateram: int, nao_bateram: int, pct: float):
    total = bateram + nao_bateram
    valores = [bateram, nao_bateram] if total > 0 else [1, 0]
    fig = go.Figure(go.Pie(
        labels=["Bateu a meta", "Não bateu"], values=valores, hole=0.68,
        marker=dict(colors=[T.OK, T.ERR], line=dict(color=T.BG_CARD, width=2)),
        textinfo="none", sort=False,
    ))
    fig.update_layout(
        title=dict(text="Meta Atingida", font=dict(size=15, color=T.TXT)),
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=45, b=10), height=300,
        annotations=[dict(
            text=f"<b style='font-size:26px'>{pct:.0f}%</b><br><span style='font-size:11px;color:{T.TXT2}'>atingiram a meta</span>",
            x=0.5, y=0.5, showarrow=False, font=dict(color=T.TXT),
        )],
        legend=dict(orientation="h", y=-0.08, font=dict(size=11)),
        font=dict(color=T.TXT2),
    )
    return fig


# ═══════════════════════════════════════════════════════════════
#  COMPONENTES REUTILIZÁVEIS
# ═══════════════════════════════════════════════════════════════
def render_metric_card(icone, titulo, valor, cor, cor_fundo):
    st.markdown(f"""
    <div class="metric-card" style="border-left:5px solid {cor};">
        <div class="metric-icon" style="background:{cor_fundo};">{icone}</div>
        <div>
            <div class="metric-title">{titulo}</div>
            <div class="metric-value">{valor}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def renderizar_detalhe_vendedor(v):
    bateu = v.vendas >= v.meta
    tipo_nome = ("Superstar ⭐" if isinstance(v, VendedorSuperstar)
                 else "Com Bônus 🎁" if isinstance(v, VendedorComBonus) else "Padrão")
    cor = T.OK if bateu else T.WARN
    bonus_html = ""
    if isinstance(v, VendedorComBonus):
        bonus_html = f'<div class="detail-row"><span>🎁 Bônus</span><b>{fmt_moeda(v.calcular_bonus())}</b></div>'
    st.markdown(f"""
    <div class="detail-card" style="border-top:4px solid {cor};">
      <div class="detail-header">👤 {v.nome.title()}</div>
      <div class="detail-row"><span>🏷️ Setor</span><b>{v.setor.capitalize()}</b></div>
      <div class="detail-row"><span>📋 Tipo</span><b>{tipo_nome}</b></div>
      <div class="detail-row"><span>🎯 Meta</span><b>{fmt_moeda(v.meta)}</b></div>
      <div class="detail-row"><span>💰 Total Vendido</span><b>{fmt_moeda(v.vendas)}</b></div>
      <div class="detail-row"><span>📈 Progresso</span><b>{v.calcular_progresso():.1f}%</b></div>
      <div class="detail-row"><span>{"✅ Status" if bateu else "❌ Status"}</span><b style="color:{cor};">{"Bateu a meta!" if bateu else "Não bateu a meta."}</b></div>
      {bonus_html}
    </div>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════
#  PÁGINAS
# ═══════════════════════════════════════════════════════════════
def pagina_dashboard(ger: GerenciadorVendas):
    vends = ger.vendedores
    st.markdown('<div class="page-title">Painel de Controle</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Visão geral do desempenho dos vendedores</div>', unsafe_allow_html=True)

    total_v = len(vends)
    bateram = sum(1 for v in vends if v.vendas >= v.meta)
    fat_total = sum(v.vendas for v in vends)
    bonus_total = sum(v.calcular_bonus() for v in vends if isinstance(v, VendedorComBonus))
    prog_medio = (sum(v.calcular_progresso() for v in vends) / total_v) if total_v else 0
    superstars = sum(1 for v in vends if isinstance(v, VendedorSuperstar))

    cards = [
        ("👥", "Total de Vendedores", str(total_v), T.PRIMARY, T.PRIMARY_LT),
        ("✅", "Bateram a Meta", str(bateram), T.OK, T.OK_LT),
        ("💰", "Faturamento Total", fmt_moeda(fat_total), T.SECONDARY, T.SECONDARY_LT),
        ("🎁", "Bônus Distribuídos", fmt_moeda(bonus_total), T.WARN, T.WARN_LT),
        ("📈", "Progresso Médio", f"{prog_medio:.1f}%", T.ACCENT, T.ACCENT_LT),
        ("⭐", "Superstars", str(superstars), T.PINK, T.PINK_LT),
    ]
    colunas = st.columns(3) + st.columns(3)
    for col, (icone, titulo, valor, cor, bg) in zip(colunas, cards):
        with col:
            render_metric_card(icone, titulo, valor, cor, bg)

    if total_v == 0:
        st.info("Nenhum vendedor carregado ainda.")
        return

    col_bar, col_donut = st.columns([3, 2])
    with col_bar:
        with st.container(border=True):
            setores_receita = defaultdict(float)
            for v in vends:
                setores_receita[v.setor] += v.vendas
            st.plotly_chart(grafico_barras_setor(setores_receita),
                             config={"displayModeBar": False})
    with col_donut:
        with st.container(border=True):
            pct = (bateram / total_v * 100) if total_v else 0
            st.plotly_chart(grafico_donut(bateram, total_v - bateram, pct),
                             config={"displayModeBar": False})

    with st.container(border=True):
        st.markdown('<div class="card-title">🏆 Top 5 Vendedores</div>', unsafe_allow_html=True)
        top5 = sorted(vends, key=lambda v: v.vendas, reverse=True)[:5]
        medalhas = ["🥇", "🥈", "🥉", "4º", "5º"]
        for medalha, v in zip(medalhas, top5):
            cor, bg = cor_setor(v.setor)
            st.markdown(f"""
            <div class="rank-row">
              <div style="width:30px;text-align:center;">{medalha}</div>
              <div style="flex:1;font-weight:600;">{v.nome.title()}</div>
              <div class="badge" style="background:{bg};color:{cor};">{v.setor.capitalize()}</div>
              <div style="font-weight:700;width:130px;text-align:right;">{fmt_moeda(v.vendas)}</div>
            </div>
            """, unsafe_allow_html=True)


def pagina_vendedores(ger: GerenciadorVendas):
    vends = ger.vendedores
    st.markdown('<div class="page-title">Vendedores</div>', unsafe_allow_html=True)

    if not vends:
        st.info("Nenhum vendedor carregado ainda.")
        return

    setores_disponiveis = sorted(set(v.setor for v in vends))
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        busca = st.text_input("Buscar", placeholder="🔍  Buscar vendedor...", label_visibility="collapsed")
    with c2:
        setor_sel = st.selectbox(
            "Setor", ["Todos os setores"] + [s.capitalize() for s in setores_disponiveis],
            label_visibility="collapsed",
        )
    with c3:
        status_sel = st.selectbox(
            "Status", ["Todos os status", "Bateu a meta", "Não bateu a meta"],
            label_visibility="collapsed",
        )

    filtrados = []
    for v in vends:
        if busca and busca.lower() not in v.nome.lower():
            continue
        if setor_sel != "Todos os setores" and v.setor.capitalize() != setor_sel:
            continue
        if status_sel == "Bateu a meta" and v.vendas < v.meta:
            continue
        if status_sel == "Não bateu a meta" and v.vendas >= v.meta:
            continue
        filtrados.append(v)

    st.caption(f"{len(filtrados)} vendedor(es) encontrado(s)")

    if not filtrados:
        st.info("Nenhum vendedor encontrado com os filtros atuais.")
        return

    linhas = []
    for v in filtrados:
        tipo = ("Superstar ⭐" if isinstance(v, VendedorSuperstar)
                else "Com Bônus 🎁" if isinstance(v, VendedorComBonus) else "Padrão")
        bateu = v.vendas >= v.meta
        bonus = v.calcular_bonus() if isinstance(v, VendedorComBonus) else None
        linhas.append({
            "Vendedor": v.nome.title(),
            "Setor": v.setor.capitalize(),
            "Tipo": tipo,
            "Total Vendido": fmt_moeda(v.vendas),
            "Meta": fmt_moeda(v.meta),
            "Progresso": round(min(v.calcular_progresso(), 200), 1),
            "Status": "✓ Bateu" if bateu else "✕ Não bateu",
            "Bônus": fmt_moeda(bonus) if bonus is not None else "—",
        })
    df_tabela = pd.DataFrame(linhas)

    evento = st.dataframe(
        df_tabela,
        hide_index=True,
        column_config={
            "Progresso": st.column_config.ProgressColumn(
                "Progresso", format="%.1f%%", min_value=0, max_value=200, color="auto",
            ),
        },
        on_select="rerun",
        selection_mode="single-row",
        key="tabela_vendedores",
    )

    linhas_sel = list(evento.selection.rows) if evento is not None else []
    if linhas_sel:
        st.markdown('<div class="section-title">Detalhes do Vendedor</div>', unsafe_allow_html=True)
        renderizar_detalhe_vendedor(filtrados[linhas_sel[0]])
    else:
        st.caption("Selecione uma linha na tabela para ver os detalhes do vendedor.")


def pagina_produtos(df_produtos: pd.DataFrame | None):
    st.markdown('<div class="page-title">Produtos</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Catálogo de produtos disponíveis para venda</div>', unsafe_allow_html=True)

    if df_produtos is None or df_produtos.empty:
        st.warning("Nenhum produto carregado.")
        return

    busca = st.text_input("Buscar produto", placeholder="🔍  Buscar produto...", label_visibility="collapsed")
    df = df_produtos.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    if busca:
        df = df[df["produto"].astype(str).str.lower().str.contains(busca.lower(), na=False)]
    df = df.reset_index(drop=True)

    st.caption(f"{len(df)} produto(s) encontrado(s)")

    df_show = pd.DataFrame({
        "#": df.index + 1,
        "Produto": df["produto"].astype(str).str.capitalize(),
        "Preço": df["preco"].apply(fmt_moeda),
    })
    st.dataframe(df_show, hide_index=True)


def pagina_relatorios(ger: GerenciadorVendas):
    vends = ger.vendedores
    st.markdown('<div class="page-title">Relatórios</div>', unsafe_allow_html=True)

    if not vends:
        st.info("Nenhum vendedor carregado ainda.")
        return

    st.markdown('<div class="section-title">Resumo por Setor</div>', unsafe_allow_html=True)
    setores_d = defaultdict(list)
    for v in vends:
        setores_d[v.setor].append(v)

    setores_ordenados = sorted(setores_d.items())
    for inicio in range(0, len(setores_ordenados), 3):
        linha = setores_ordenados[inicio:inicio + 3]
        cols = st.columns(3)
        for col, (setor, lista) in zip(cols, linha):
            total = sum(v.vendas for v in lista)
            media = total / len(lista) if lista else 0
            bateram = sum(1 for v in lista if v.vendas >= v.meta)
            cor, _ = cor_setor(setor)
            with col:
                st.markdown(f"""
                <div class="sector-card" style="border-top:4px solid {cor};">
                  <div class="sector-header"><span class="dot" style="background:{cor};"></span>{setor.capitalize()}</div>
                  <div class="detail-row"><span>Vendedores</span><b>{len(lista)}</b></div>
                  <div class="detail-row"><span>Faturamento</span><b>{fmt_moeda(total)}</b></div>
                  <div class="detail-row"><span>Média</span><b>{fmt_moeda(media)}</b></div>
                  <div class="detail-row"><span>Bateram</span><b>{bateram}/{len(lista)}</b></div>
                </div>
                """, unsafe_allow_html=True)

    st.markdown('<div class="section-title">Ranking de Desempenho</div>', unsafe_allow_html=True)
    col_top, col_bot = st.columns(2)
    top5 = sorted(vends, key=lambda v: v.vendas, reverse=True)[:5]
    bot5 = sorted(vends, key=lambda v: v.vendas)[:5]

    with col_top:
        with st.container(border=True):
            st.markdown(f'<div class="card-title" style="color:{T.OK};">🟢 Melhores Desempenhos</div>', unsafe_allow_html=True)
            for j, v in enumerate(top5, start=1):
                st.markdown(f"""
                <div class="rank-row">
                  <div style="width:22px;font-weight:700;">{j}.</div>
                  <div style="flex:1;">{v.nome.title()}</div>
                  <b>{fmt_moeda(v.vendas)}</b>
                </div>""", unsafe_allow_html=True)
    with col_bot:
        with st.container(border=True):
            st.markdown(f'<div class="card-title" style="color:{T.ERR};">🔴 Menores Desempenhos</div>', unsafe_allow_html=True)
            for j, v in enumerate(bot5, start=1):
                st.markdown(f"""
                <div class="rank-row">
                  <div style="width:22px;font-weight:700;">{j}.</div>
                  <div style="flex:1;">{v.nome.title()}</div>
                  <b>{fmt_moeda(v.vendas)}</b>
                </div>""", unsafe_allow_html=True)


def pagina_config():
    st.markdown('<div class="page-title">Configurações</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Ajuste os parâmetros de cálculo e recarregue os dados</div>', unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown('<div class="card-title">🎯 Meta Individual em Reais</div>', unsafe_allow_html=True)
        st.caption("Defina o valor mínimo que cada vendedor deve atingir para cumprir a meta.")
        nova_meta = st.number_input(
            "Meta (R$)", min_value=0.01, value=float(st.session_state.meta_padrao),
            step=50.0, format="%.2f", label_visibility="collapsed",
        )

    with st.container(border=True):
        st.markdown('<div class="card-title">💼 Salário Base para Bônus</div>', unsafe_allow_html=True)
        st.caption("Salário base utilizado no cálculo de bônus para vendedores dos setores Eletrônicos e Domésticos.")
        novo_sal = st.number_input(
            "Salário base (R$)", min_value=0.01, value=float(st.session_state.salario_base),
            step=100.0, format="%.2f", label_visibility="collapsed",
        )

    _, col_btn, _ = st.columns([1, 1, 1])
    with col_btn:
        if st.button("🔄  Recalcular Vendas", width="stretch", type="primary"):
            try:
                ger = GerenciadorVendas(nova_meta)
                ger.carregar_dados(
                    st.session_state.df_vendas, st.session_state.df_produtos,
                    st.session_state.df_vendedores, novo_sal,
                )
                st.session_state.ger = ger
                st.session_state.meta_padrao = nova_meta
                st.session_state.salario_base = novo_sal
                st.toast(f"Dados recalculados: {len(ger)} vendedores atualizados!", icon="✅")
                st.rerun()
            except Exception as ex:
                st.error(f"Erro ao recalcular: {ex}")

    with st.container(border=True):
        st.markdown('<div class="card-title">ℹ️ Sobre o Sistema</div>', unsafe_allow_html=True)
        st.markdown(
            "**Calculadora de Metas** — versão Streamlit\n\n"
            "Sistema para gerenciamento e cálculo de metas de vendas, convertido a partir da "
            "versão desktop original (PySide6). Utiliza os mesmos conceitos de Programação "
            "Orientada a Objetos: herança, polimorfismo, encapsulamento e interfaces abstratas.\n\n"
            "Persona: Josefino Nonato — gerente que precisa organizar bônus de funcionários.\n\n"
            "Disciplina: Princípios da Programação II"
        )

    st.write("")
    if st.button("🗂️  Trocar arquivos de dados"):
        st.session_state.dados_carregados = False
        st.rerun()


# ═══════════════════════════════════════════════════════════════
#  CARREGAMENTO DE DADOS
# ═══════════════════════════════════════════════════════════════
def _finalizar_carregamento(df_vendas, df_produtos, df_vendedores):
    try:
        ger = GerenciadorVendas(st.session_state.meta_padrao)
        ger.carregar_dados(df_vendas, df_produtos, df_vendedores, st.session_state.salario_base)
    except Exception as ex:
        st.error(f"Não foi possível processar os dados: {ex}")
        return
    st.session_state.df_vendas = df_vendas
    st.session_state.df_produtos = df_produtos
    st.session_state.df_vendedores = df_vendedores
    st.session_state.ger = ger
    st.session_state.dados_carregados = True
    st.toast(f"{len(ger)} vendedores carregados com sucesso!", icon="✅")
    st.rerun()


def tela_carregamento():
    st.markdown('<div class="page-title">📊 Calculadora de Metas</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-subtitle">Carregue seus arquivos Excel para começar, '
        'ou use os dados de exemplo para explorar o sistema.</div>',
        unsafe_allow_html=True,
    )

    aba_upload, aba_exemplo = st.tabs(["📁  Carregar arquivos Excel", "🧪  Usar dados de exemplo"])

    with aba_upload:
        st.caption("Envie os três arquivos com a mesma estrutura descrita no README do projeto.")
        c1, c2, c3 = st.columns(3)
        with c1:
            up_vendas = st.file_uploader("vendas.xlsx", type=["xlsx"])
        with c2:
            up_produtos = st.file_uploader("produtos.xlsx", type=["xlsx"])
        with c3:
            up_vendedores = st.file_uploader("vendedores.xlsx", type=["xlsx"])

        if st.button("Carregar dados enviados", type="primary",
                      disabled=not (up_vendas and up_produtos and up_vendedores)):
            try:
                df_vendas = pd.read_excel(up_vendas, engine="openpyxl")
                df_produtos = pd.read_excel(up_produtos, engine="openpyxl")
                df_vendedores = pd.read_excel(up_vendedores, engine="openpyxl")
                _finalizar_carregamento(df_vendas, df_produtos, df_vendedores)
            except Exception as ex:
                st.error(f"Erro ao ler os arquivos: {ex}")

        st.divider()
        st.caption("Rodando localmente com vendas.xlsx, produtos.xlsx e vendedores.xlsx na mesma pasta do app?")
        if st.button("Usar arquivos da pasta atual"):
            try:
                df_vendas = pd.read_excel("vendas.xlsx", engine="openpyxl")
                df_produtos = pd.read_excel("produtos.xlsx", engine="openpyxl")
                df_vendedores = pd.read_excel("vendedores.xlsx", engine="openpyxl")
                _finalizar_carregamento(df_vendas, df_produtos, df_vendedores)
            except FileNotFoundError as ex:
                st.error(f"Arquivo não encontrado: {ex}")
            except Exception as ex:
                st.error(f"Erro ao ler os arquivos: {ex}")

    with aba_exemplo:
        st.caption(
            "Gera um conjunto de dados fictício (16 vendedores, 5 setores, 15 produtos) "
            "para você testar todas as telas do sistema."
        )
        if st.button("🧪  Gerar dados de exemplo", type="primary"):
            df_vendas, df_produtos, df_vendedores = gerar_dados_exemplo()
            _finalizar_carregamento(df_vendas, df_produtos, df_vendedores)


# ═══════════════════════════════════════════════════════════════
#  BARRA LATERAL
# ═══════════════════════════════════════════════════════════════
def render_sidebar() -> str:
    with st.sidebar:
        st.markdown(
            '<div class="sidebar-logo">📊 Calculadora<br><span>de Metas</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown("<hr/>", unsafe_allow_html=True)
        pagina = st.radio(
            "Menu",
            options=["dashboard", "vendedores", "produtos", "relatorios", "config"],
            format_func=lambda k: {
                "dashboard": "📊  Painel de Controle",
                "vendedores": "👥  Vendedores",
                "produtos": "📦  Produtos",
                "relatorios": "📈  Relatórios",
                "config": "⚙️  Configurações",
            }[k],
            label_visibility="collapsed",
        )
        st.markdown(
            f"<div class='sidebar-version'>v2.0 (Streamlit) • {len(st.session_state.ger) if st.session_state.get('ger') else 0} vendedores • POO II</div>",
            unsafe_allow_html=True,
        )
    return pagina


# ═══════════════════════════════════════════════════════════════
#  PONTO DE ENTRADA
# ═══════════════════════════════════════════════════════════════
def inicializar_estado():
    st.session_state.setdefault("meta_padrao", 1567.70)
    st.session_state.setdefault("salario_base", 2000.0)
    st.session_state.setdefault("dados_carregados", False)
    st.session_state.setdefault("df_vendas", None)
    st.session_state.setdefault("df_produtos", None)
    st.session_state.setdefault("df_vendedores", None)
    st.session_state.setdefault("ger", None)


def main():
    configurar_pagina()
    injetar_css()
    inicializar_estado()

    if not st.session_state.dados_carregados:
        tela_carregamento()
        return

    pagina = render_sidebar()
    ger = st.session_state.ger

    if pagina == "dashboard":
        pagina_dashboard(ger)
    elif pagina == "vendedores":
        pagina_vendedores(ger)
    elif pagina == "produtos":
        pagina_produtos(st.session_state.df_produtos)
    elif pagina == "relatorios":
        pagina_relatorios(ger)
    elif pagina == "config":
        pagina_config()


if __name__ == "__main__":
    main()
