# dashboard/app.py
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Adiciona a raiz do projeto ao path para importar os módulos
sys.path.append(str(Path(__file__).parent.parent))

from database.database import db
from database.models import PriceRecord, Alert
from config.settings import settings

# ── Configuração da página ─────────────────────────────
st.set_page_config(
    page_title="Monitor de Concorrência",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

import time

# ── Auto-refresh ───────────────────────────────────────
REFRESH_INTERVAL = 65 * 60  # 65 minutos em segundos

if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = time.time()

elapsed = time.time() - st.session_state.last_refresh
if elapsed >= REFRESH_INTERVAL:
    st.session_state.last_refresh = time.time()
    st.cache_data.clear()
    st.rerun()

# Mostra contador regressivo na sidebar
minutos_restantes = int((REFRESH_INTERVAL - elapsed) / 60)
segundos = int((REFRESH_INTERVAL - elapsed) % 60)
st.caption(f"🔄 Próxima atualização em {minutos_restantes}m {segundos}s")

# ── CSS customizado ────────────────────────────────────
st.markdown("""
<style>
    .metric-card {
        background: #f8f9fa;
        border-radius: 8px;
        padding: 1rem;
        border: 1px solid #e9ecef;
    }
    .price-drop { color: #28a745; font-weight: bold; }
    .price-up   { color: #dc3545; font-weight: bold; }
    .price-same { color: #6c757d; }
</style>
""", unsafe_allow_html=True)


# ── Funções de dados ───────────────────────────────────
@st.cache_data(ttl=60)  # Cache de 60s — atualiza sem recarregar a página
def load_all_prices() -> pd.DataFrame:
    """Carrega todo o histórico de preços como DataFrame."""
    with db.get_session() as session:
        records = session.query(PriceRecord).order_by(
            PriceRecord.collected_at.desc()
        ).all()

        if not records:
            return pd.DataFrame()

        return pd.DataFrame([{
            "id": r.id,
            "site": r.site_name,
            "preco": r.price,
            "moeda": r.currency,
            "coletado_em": r.collected_at,
            "promocao": r.is_promotion,
            "queda_pct": r.price_drop_pct
        } for r in records])


@st.cache_data(ttl=60)
def load_alerts() -> pd.DataFrame:
    """Carrega histórico de alertas enviados."""
    with db.get_session() as session:
        alerts = session.query(Alert).order_by(
            Alert.sent_at.desc()
        ).limit(50).all()

        if not alerts:
            return pd.DataFrame()

        return pd.DataFrame([{
            "site": a.site_name,
            "preco_anterior": a.old_price,
            "preco_novo": a.new_price,
            "queda_pct": a.drop_pct,
            "enviado_em": a.sent_at
        } for a in alerts])


def get_latest_prices(df: pd.DataFrame) -> pd.DataFrame:
    """Retorna apenas o preço mais recente de cada site."""
    if df.empty:
        return df
    return df.sort_values("coletado_em").groupby("site").last().reset_index()


# ── Sidebar ────────────────────────────────────────────
with st.sidebar:
    st.title("📊 Monitor")
    st.caption("Concorrência em tempo real")
    st.divider()

    pagina = st.radio(
        "Navegação",
        ["🏠 Visão Geral", "📈 Histórico", "🔔 Alertas", "📄 Relatórios"],
        label_visibility="collapsed"
    )

    st.divider()

    # Filtro de período
    periodo = st.selectbox(
        "Período",
        ["Últimas 24h", "Últimos 7 dias", "Últimos 30 dias", "Tudo"]
    )

    # Botão de atualização manual
    if st.button("🔄 Atualizar dados", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.caption(f"Threshold de alerta: {settings.PRICE_DROP_THRESHOLD}%")


# ── Carrega dados ──────────────────────────────────────
df = load_all_prices()
df_alerts = load_alerts()

# Filtra por período
if not df.empty:
    from datetime import timezone, timedelta
    BRT = timezone(timedelta(hours=-3))
    agora = datetime.now(BRT).replace(tzinfo=None)
    
    filtros = {
        "Últimas 24h": agora - timedelta(hours=24),
        "Últimos 7 dias": agora - timedelta(days=7),
        "Últimos 30 dias": agora - timedelta(days=30),
        "Tudo": None
    }
    corte = filtros[periodo]
    if corte:
        df = df[df["coletado_em"] >= corte]

# ── PÁGINA: Visão Geral ────────────────────────────────
if pagina == "🏠 Visão Geral":
    st.header("Visão Geral")

    if df.empty:
        st.info("Nenhum dado coletado ainda. Execute o monitor para começar.")
        st.stop()

    # Cards de métricas
    latest = get_latest_prices(df)
    total_sites = latest["site"].nunique()
    total_coletas = len(df)
    total_alertas = len(df_alerts)
    maior_queda = df["queda_pct"].max() if not df.empty else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Sites monitorados", total_sites)
    col2.metric("Coletas no período", total_coletas)
    col3.metric("Alertas enviados", total_alertas)
    col4.metric("Maior queda", f"-{maior_queda:.1f}%")

    st.divider()

    # Tabela de preços atuais
    col_a, col_b = st.columns([3, 2])

    with col_a:
        st.subheader("Preços atuais")

        display = latest[["site", "preco", "queda_pct", "promocao"]].copy()
        display.columns = ["Site", "Preço (R$)", "Queda (%)", "Promoção"]
        display["Preço (R$)"] = display["Preço (R$)"].apply(lambda x: f"R$ {x:,.2f}")
        display["Queda (%)"] = display["Queda (%)"].apply(lambda x: f"🔻 -{x:.1f}%" if x >= 3 else ("—" if x == 0 else f"-{x:.1f}%"))
        display["Promoção"] = display["Promoção"].apply(lambda x: "🔥 Sim" if x else "—")

        st.dataframe(display, use_container_width=True, hide_index=True)

    with col_b:
        st.subheader("Alertas recentes")

        if df_alerts.empty:
            st.caption("Nenhum alerta enviado ainda.")
        else:
            for _, row in df_alerts.head(5).iterrows():
                economia = row["preco_anterior"] - row["preco_novo"]
                enviado_brt = row["enviado_em"].replace(tzinfo=timezone.utc).astimezone(BRT)
                st.markdown(
                    f"**{row['site']}**  \n"
                    f"R$ {row['preco_anterior']:.2f} → **R$ {row['preco_novo']:.2f}** "
                    f"(-{row['queda_pct']:.1f}%) · economia de R$ {economia:.2f}  \n"
                    f"<small>{enviado_brt.strftime('%d/%m %H:%M')}</small>",
                    unsafe_allow_html=True
                )
                st.divider()

    # Gráfico de comparação de preços atuais
    st.subheader("Comparativo de preços")

    produtos = latest["site"].apply(
    lambda x: "JBL Reflect Aero" if "JBL" in x or "Buscapé" in x or "Zoom" in x else "Shampoo Doctar Plus")
    latest["produto"] = produtos

    for produto in latest["produto"].unique():
        st.caption(produto)
        df_prod = latest[latest["produto"] == produto]
        fig = px.bar(
            df_prod, x="site", y="preco",
            text_auto=".2f",
            labels={"site": "", "preco": "Preço (R$)"},
            height=250)
        fig.update_layout(margin=dict(t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)


# ── PÁGINA: Histórico ──────────────────────────────────
elif pagina == "📈 Histórico":
    st.header("Histórico de preços")

    if df.empty:
        st.info("Nenhum dado disponível.")
        st.stop()

    sites = df["site"].unique().tolist()
    sites_selecionados = st.multiselect(
        "Selecione os sites",
        sites,
        default=sites[:3] if len(sites) >= 3 else sites
    )

    if not sites_selecionados:
        st.warning("Selecione ao menos um site.")
        st.stop()

    df_filtrado = df[df["site"].isin(sites_selecionados)]

    # Gráfico de linha — evolução de preços
    fig_line = px.line(
        df_filtrado,
        x="coletado_em",
        y="preco",
        color="site",
        markers=True,
        labels={
            "coletado_em": "Data/Hora",
            "preco": "Preço (R$)",
            "site": "Site"
        },
        title="Evolução de preços no período"
    )

    # Destaca pontos de promoção em vermelho
    promocoes = df_filtrado[df_filtrado["promocao"] == True]
    if not promocoes.empty:
        fig_line.add_trace(go.Scatter(
            x=promocoes["coletado_em"],
            y=promocoes["preco"],
            mode="markers",
            marker=dict(color="red", size=10, symbol="star"),
            name="Promoção detectada"
        ))

    fig_line.update_layout(height=400, hovermode="x unified")
    st.plotly_chart(fig_line, use_container_width=True)

    # Tabela detalhada
    st.subheader("Dados detalhados")
    st.dataframe(
        df_filtrado[["coletado_em", "site", "preco", "queda_pct", "promocao"]]
        .rename(columns={
            "coletado_em": "Data/Hora",
            "site": "Site",
            "preco": "Preço (R$)",
            "queda_pct": "Queda (%)",
            "promocao": "Promoção"
        }),
        use_container_width=True,
        hide_index=True
    )


# ── PÁGINA: Alertas ────────────────────────────────────
elif pagina == "🔔 Alertas":
    st.header("Histórico de alertas")

    if df_alerts.empty:
        st.info("Nenhum alerta enviado ainda.")
        st.stop()

    st.dataframe(
        df_alerts.rename(columns={
            "site": "Site",
            "preco_anterior": "Preço anterior (R$)",
            "preco_novo": "Preço novo (R$)",
            "queda_pct": "Queda (%)",
            "enviado_em": "Enviado em"
        }),
        use_container_width=True,
        hide_index=True
    )


# ── PÁGINA: Relatórios ─────────────────────────────────
elif pagina == "📄 Relatórios":
    st.header("Gerar relatório PDF")

    col1, col2 = st.columns(2)
    with col1:
        data_inicio = st.date_input("Data início", value=datetime.now() - timedelta(days=7))
    with col2:
        data_fim = st.date_input("Data fim", value=datetime.now())

    if st.button("📄 Gerar PDF", type="primary"):
        with st.spinner("Gerando relatório..."):
            # Importa e chama o gerador de PDF
            from reporter.pdf_report import generate_report
            path = generate_report(
                start_date=datetime.combine(data_inicio, datetime.min.time()),
                end_date=datetime.combine(data_fim, datetime.max.time())
            )
            with open(path, "rb") as f:
                st.download_button(
                    label="⬇️ Baixar PDF",
                    data=f,
                    file_name=f"relatorio_{data_inicio}_{data_fim}.pdf",
                    mime="application/pdf"
                )