import os
from datetime import date
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ==========================================
# CONFIGURACION INICIAL Y CONSTANTES
# ==========================================
st.set_page_config(
    page_title="Deficit Tracker",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_FILE = "registro_deficit_2026.csv"
FOOD_DB_FILE = "alimentos_peruanos.csv"
FECHA_INICIO = date(2026, 11, 29)
FECHA_META = date(2026, 12, 10)
PESO_INICIAL_DEFAULT = 81.0
PESO_META_DEFAULT = 75.0
MANTENIMIENTO_DEFAULT = 2240

MESES_ES = {
    1: "ENE", 2: "FEB", 3: "MAR", 4: "ABR", 5: "MAY", 6: "JUN",
    7: "JUL", 8: "AGO", 9: "SEP", 10: "OCT", 11: "NOV", 12: "DIC",
}
DIAS_ES = {
    0: "LUN", 1: "MAR", 2: "MIE", 3: "JUE", 4: "VIE", 5: "SAB", 6: "DOM",
}

# Datos iniciales de legumbres peruanas (Crudo, kcal por 100g)
LEGUMBRES_INICIALES = [
    {"Alimento": "Frijol Castilla", "Kcal_100g": 330},
    {"Alimento": "Arveja Verde Partida", "Kcal_100g": 340},
    {"Alimento": "Lenteja", "Kcal_100g": 350},
    {"Alimento": "Garbanzo", "Kcal_100g": 364},
    {"Alimento": "Frijol Canario", "Kcal_100g": 335},
    {"Alimento": "Frijol Negro", "Kcal_100g": 341},
    {"Alimento": "Frijol Rojo", "Kcal_100g": 333},
    {"Alimento": "Pallar", "Kcal_100g": 340},
    {"Alimento": "Tarwi", "Kcal_100g": 370},
    {"Alimento": "Quinua", "Kcal_100g": 368},
    {"Alimento": "Kiwicha", "Kcal_100g": 370},
    {"Alimento": "Habas Secas", "Kcal_100g": 340},
]

# ==========================================
# FUNCIONES DE DATOS
# ==========================================
def cargar_alimentos() -> pd.DataFrame:
    if os.path.exists(FOOD_DB_FILE):
        return pd.read_csv(FOOD_DB_FILE)
    else:
        df = pd.DataFrame(LEGUMBRES_INICIALES)
        df.to_csv(FOOD_DB_FILE, index=False)
        return df

def guardar_alimentos(df: pd.DataFrame) -> None:
    df.to_csv(FOOD_DB_FILE, index=False)

def formato_fecha_corta(d: date) -> str:
    return f"{DIAS_ES[d.weekday()]} {d.day:02d}-{MESES_ES[d.month]}"

def crear_dataframe_base(peso_inicial: float) -> pd.DataFrame:
    fechas = pd.date_range(start=FECHA_INICIO, end=FECHA_META, freq="D")
    filas = []
    for idx, f in enumerate(fechas):
        d = f.date()
        filas.append({
            "Fecha": d.isoformat(),
            "Dia": f"DIA {idx + 1:02d} [{formato_fecha_corta(d)}]",
            "Peso (kg)": peso_inicial if idx == 0 else np.nan,
            "Kcal Consumidas": np.nan,
        })
    return pd.DataFrame(filas)

def cargar_datos(peso_inicial: float) -> pd.DataFrame:
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        base = crear_dataframe_base(peso_inicial)
        df = base[["Fecha", "Dia"]].merge(df.drop(columns=["Dia"], errors="ignore"), on="Fecha", how="left")
        for col in ["Peso (kg)", "Kcal Consumidas"]:
            if col not in df.columns:
                df[col] = np.nan
            df[col] = pd.to_numeric(df[col], errors="coerce")
        return df
    df = crear_dataframe_base(peso_inicial)
    df.to_csv(DATA_FILE, index=False)
    return df

def guardar_datos(df: pd.DataFrame) -> None:
    cols = ["Fecha", "Dia", "Peso (kg)", "Kcal Consumidas"]
    df[cols].to_csv(DATA_FILE, index=False)

def calcular_metricas(df, mantenimiento, peso_inicial, peso_meta):
    out = df.copy()
    out["Fecha_dt"] = pd.to_datetime(out["Fecha"])
    out["Etiqueta"] = out["Fecha_dt"].apply(lambda x: f"{x.day:02d}-{MESES_ES[x.month]}")
    out["Gasto Total (kcal)"] = mantenimiento
    out["Deficit Diario (kcal)"] = np.where(out["Kcal Consumidas"].notna(), out["Gasto Total (kcal)"] - out["Kcal Consumidas"], np.nan)
    out["Deficit Acumulado (kcal)"] = out["Deficit Diario (kcal)"].fillna(0.0).cumsum()
    out["Kg Teorico Acumulado"] = out["Deficit Acumulado (kcal)"] / 7700.0
    out["Peso Teorico (kg)"] = peso_inicial - out["Kg Teorico Acumulado"]
    out["Trayectoria Meta (kg)"] = np.linspace(peso_inicial, peso_meta, len(out))

    def estado_dia(row):
        if pd.isna(row["Kcal Consumidas"]): return "PENDIENTE"
        if row["Deficit Diario (kcal)"] > 50: return "DEFICIT"
        if row["Deficit Diario (kcal)"] >= -50: return "MANTENIMIENTO"
        return "SUPERAVIT"

    out["Estado"] = out.apply(estado_dia, axis=1)
    return out

# ==========================================
# SIDEBAR: CONTROLES Y TEMA
# ==========================================
with st.sidebar:
    st.markdown("### CONFIGURACION")
    
    tema_seleccionado = st.radio("Tema de la interfaz", ["Oscuro (Negro)", "Claro (Blanco)"])
    
    if tema_seleccionado == "Oscuro (Negro)":
        BG_COLOR = "#000000"
        TEXT_COLOR = "#FFFFFF"
        GRIS = "#888888"
        GRIS_OSCURO = "#222222"
        BORDER_COLOR = "#FFFFFF"
    else:
        BG_COLOR = "#FFFFFF"
        TEXT_COLOR = "#000000"
        GRIS = "#666666"
        GRIS_OSCURO = "#DDDDDD"
        BORDER_COLOR = "#000000"

    st.markdown(
        f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap');
            
            .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] {{
                background-color: {BG_COLOR} !important;
            }}
            header[data-testid="stHeader"] {{ display: none !important; }}
            #MainMenu {{ visibility: hidden !important; }}
            footer {{ visibility: hidden !important; }}
            .stDeployButton {{ display: none !important; }}

            html, body, [class*="css"] {{
                font-family: 'Share Tech Mono', 'Courier New', monospace;
                color: {TEXT_COLOR} !important;
            }}
            
            .block-container {{ padding-top: 1rem; padding-bottom: 2rem; max-width: 1400px; }}
            
            section[data-testid="stSidebar"], [data-testid="stSidebarNav"] {{
                background-color: {BG_COLOR} !important;
                border-right: 1px solid {BORDER_COLOR};
            }}
            section[data-testid="stSidebar"] * {{
                color: {TEXT_COLOR} !important;
            }}

            .top-header {{
                border: 1px solid {BORDER_COLOR};
                padding: 12px 18px;
                margin-bottom: 16px;
                background-color: {BG_COLOR};
            }}
            .top-title {{
                font-size: 1.4rem;
                letter-spacing: 4px;
                color: {TEXT_COLOR};
                margin: 0;
                text-transform: uppercase;
            }}
            .top-subtitle {{
                font-size: 0.8rem;
                color: {GRIS};
                margin-top: 4px;
                letter-spacing: 1px;
            }}
            .badge-live {{
                border: 1px solid {BORDER_COLOR};
                color: {TEXT_COLOR};
                padding: 4px 10px;
                font-size: 0.75rem;
                letter-spacing: 2px;
                background: {BG_COLOR};
            }}
            .kpi-card {{
                border: 1px solid {BORDER_COLOR};
                padding: 12px 14px;
                background: {BG_COLOR};
                height: 100%;
            }}
            .kpi-label {{
                font-size: 0.7rem;
                text-transform: uppercase;
                letter-spacing: 2px;
                color: {GRIS};
                margin-bottom: 6px;
                border-bottom: 1px solid {GRIS_OSCURO};
                padding-bottom: 4px;
            }}
            .kpi-value {{
                font-size: 1.8rem;
                color: {TEXT_COLOR};
                line-height: 1;
                letter-spacing: 1px;
            }}
            .kpi-sub {{
                font-size: 0.75rem;
                color: {GRIS};
                margin-top: 6px;
                letter-spacing: 1px;
            }}
            .panel-box {{
                border: 1px solid {BORDER_COLOR};
                padding: 12px 14px;
                margin-bottom: 14px;
                background: {BG_COLOR};
            }}
            .panel-title {{
                font-size: 0.85rem;
                color: {TEXT_COLOR};
                margin-bottom: 8px;
                text-transform: uppercase;
                letter-spacing: 3px;
                border-bottom: 1px solid {GRIS_OSCURO};
                padding-bottom: 4px;
            }}
            .progress-track {{
                width: 100%;
                height: 6px;
                background: {GRIS_OSCURO};
                border: 1px solid {BORDER_COLOR};
                margin-top: 8px;
            }}
            .progress-fill {{ height: 100%; background: {TEXT_COLOR}; }}
            
            .stButton > button, .stDownloadButton > button {{
                border: 1px solid {BORDER_COLOR};
                border-radius: 0;
                background: {BG_COLOR};
                color: {TEXT_COLOR};
                font-family: 'Share Tech Mono', monospace;
                letter-spacing: 2px;
                text-transform: uppercase;
            }}
            .stButton > button:hover, .stDownloadButton > button:hover {{
                background: {TEXT_COLOR};
                color: {BG_COLOR};
            }}
            .stNumberInput input, .stTextInput input, .stSelectbox div[data-baseweb="select"] {{
                background-color: {BG_COLOR} !important;
                color: {TEXT_COLOR} !important;
                border: 1px solid {BORDER_COLOR} !important;
                border-radius: 0 !important;
                font-family: 'Share Tech Mono', monospace !important;
            }}
            
            .stDataFrame, .stDataEditor {{ border: 1px solid {BORDER_COLOR}; }}
            [data-testid="stDataFrame"] > div {{ background-color: {BG_COLOR}; }}
            hr {{ border-color: {GRIS_OSCURO}; }}
            div[data-testid="stMetricValue"] {{ color: {TEXT_COLOR}; }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")
    st.markdown("### PARAMETROS DEL RETO")
    mantenimiento = st.number_input("Mantenimiento diario (kcal)", min_value=1000, max_value=5000, value=MANTENIMIENTO_DEFAULT, step=20)
    meta_kcal_dia = st.number_input("Objetivo ingesta diaria (kcal)", min_value=800, max_value=4500, value=1740, step=20)
    
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        peso_inicial = st.number_input("Peso inicio (kg)", min_value=40.0, max_value=200.0, value=PESO_INICIAL_DEFAULT, step=0.1, format="%.1f")
    with col_s2:
        peso_meta = st.number_input("Peso meta (kg)", min_value=40.0, max_value=200.0, value=PESO_META_DEFAULT, step=0.1, format="%.1f")

    st.markdown("---")

    df_raw = cargar_datos(peso_inicial)
    df_alimentos = cargar_alimentos()

    st.markdown("### REGISTRO DEL DIA")
    opciones_dias = df_raw["Dia"].tolist()
    hoy_iso = date.today().isoformat()
    idx_default = df_raw.index[df_raw["Fecha"] == hoy_iso].tolist()[0] if hoy_iso in df_raw["Fecha"].values else 0

    dia_sel = st.selectbox("Selecciona la fecha", opciones_dias, index=idx_default)
    fila_idx = df_raw.index[df_raw["Dia"] == dia_sel][0]
    fila_actual = df_raw.loc[fila_idx]

    # Variables de estado para el registro rápido
    if "plato_del_dia" not in st.session_state:
        st.session_state.plato_del_dia = []
    if "kcal_rapida" not in st.session_state:
        st.session_state.kcal_rapida = float(fila_actual["Kcal Consumidas"]) if pd.notna(fila_actual["Kcal Consumidas"]) else 0.0
    if "peso_rapido" not in st.session_state:
        st.session_state.peso_rapido = float(fila_actual["Peso (kg)"]) if pd.notna(fila_actual["Peso (kg)"]) else float(peso_inicial)

    # Actualizar las variables si cambia el día seleccionado
    if "ultimo_dia" not in st.session_state or st.session_state.ultimo_dia != dia_sel:
        st.session_state.ultimo_dia = dia_sel
        st.session_state.kcal_rapida = float(fila_actual["Kcal Consumidas"]) if pd.notna(fila_actual["Kcal Consumidas"]) else 0.0
        st.session_state.peso_rapido = float(fila_actual["Peso (kg)"]) if pd.notna(fila_actual["Peso (kg)"]) else float(peso_inicial)
        st.session_state.plato_del_dia = [] # Resetear plato al cambiar de día

    with st.form("form_registro_rapido", clear_on_submit=False):
        in_peso = st.number_input("Peso del dia (kg)", min_value=0.0, max_value=250.0, value=st.session_state.peso_rapido, step=0.1, format="%.1f")
        in_kcal = st.number_input("Calorias consumidas (kcal)", min_value=0.0, max_value=8000.0, value=st.session_state.kcal_rapida, step=10.0, format="%.0f")
        
        guardar_rapido = st.form_submit_button("GUARDAR DIA", width="stretch")

        if guardar_rapido:
            df_raw.at[fila_idx, "Peso (kg)"] = in_peso if in_peso > 0 else np.nan
            df_raw.at[fila_idx, "Kcal Consumidas"] = in_kcal if in_kcal > 0 else np.nan
            guardar_datos(df_raw)
            st.toast(f"Guardado: {dia_sel}")
            st.rerun()

    st.markdown("---")
    if st.button("REINICIAR DATOS", width="stretch"):
        df_reset = crear_dataframe_base(peso_inicial)
        guardar_datos(df_reset)
        st.session_state.plato_del_dia = []
        st.toast("Datos reiniciados")
        st.rerun()

# ==========================================
# CALCULOS PRINCIPALES
# ==========================================
df = calcular_metricas(df_raw, mantenimiento, peso_inicial, peso_meta)
pesos_validos = df["Peso (kg)"].dropna()
peso_actual = float(pesos_validos.iloc[-1]) if not pesos_validos.empty else peso_inicial
cambio_peso = peso_actual - peso_inicial
faltante_meta = max(0.0, peso_actual - peso_meta)
total_a_bajar = max(0.1, peso_inicial - peso_meta)
progreso_pct = float(np.clip(((peso_inicial - peso_actual) / total_a_bajar) * 100, 0, 100))

dias_con_kcal = df["Kcal Consumidas"].dropna()
num_dias_reg = len(dias_con_kcal)
total_dias_reto = len(df)
promedio_kcal = float(dias_con_kcal.mean()) if num_dias_reg > 0 else 0.0
deficit_acumulado = float(df["Deficit Diario (kcal)"].dropna().sum()) if num_dias_reg > 0 else 0.0
deficit_promedio = float(df["Deficit Diario (kcal)"].dropna().mean()) if num_dias_reg > 0 else 0.0
kg_teorico_quemado = deficit_acumulado / 7700.0
dias_en_deficit = int((df["Deficit Diario (kcal)"] > 0).sum())
adherencia_pct = (dias_en_deficit / num_dias_reg * 100) if num_dias_reg > 0 else 0.0
dias_restantes = max(0, (FECHA_META - date.today()).days)
proyeccion_final_kg = peso_inicial - ((deficit_promedio * total_dias_reto) / 7700.0) if num_dias_reg > 0 else peso_inicial

# ==========================================
# HEADER
# ==========================================
st.markdown(
    f"""
    <div class="top-header">
        <table width="100%"><tr>
            <td>
                <div class="top-title">DEFICIT TRACKER</div>
                <div class="top-subtitle">
                    29/11/2026 A 10/12/2026 &nbsp;|&nbsp;
                    MANTENIMIENTO {mantenimiento:,} KCAL &nbsp;|&nbsp;
                    OBJETIVO {peso_inicial:.1f} KG A {peso_meta:.1f} KG
                </div>
            </td>
            <td align="right">
                <span class="badge-live">{dias_restantes} DIAS RESTANTES</span>
            </td>
        </tr></table>
    </div>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# TARJETAS KPI
# ==========================================
k1, k2, k3, k4 = st.columns(4)
signo_p = "+" if cambio_peso > 0 else ""
diff_mant = promedio_kcal - mantenimiento if num_dias_reg > 0 else 0

with k1:
    st.markdown(f"""<div class="kpi-card"><div class="kpi-label">PESO ACTUAL</div><div class="kpi-value">{peso_actual:.1f} KG</div><div class="kpi-sub">CAMBIO {signo_p}{cambio_peso:.1f} KG<br>FALTAN {faltante_meta:.1f} KG</div><div class="progress-track"><div class="progress-fill" style="width:{progreso_pct:.1f}%;"></div></div></div>""", unsafe_allow_html=True)
with k2:
    st.markdown(f"""<div class="kpi-card"><div class="kpi-label">DEFICIT ACUMULADO</div><div class="kpi-value">{deficit_acumulado:+,.0f} KCAL</div><div class="kpi-sub">EQUIVALENTE {kg_teorico_quemado:+.2f} KG<br>PROMEDIO {deficit_promedio:+,.0f} KCAL/DIA</div></div>""", unsafe_allow_html=True)
with k3:
    st.markdown(f"""<div class="kpi-card"><div class="kpi-label">PROMEDIO CALORICO</div><div class="kpi-value">{promedio_kcal:,.0f} KCAL</div><div class="kpi-sub">VS MANTENIMIENTO<br>{diff_mant:+,.0f} KCAL</div></div>""", unsafe_allow_html=True)
with k4:
    st.markdown(f"""<div class="kpi-card"><div class="kpi-label">CONSISTENCIA</div><div class="kpi-value">{num_dias_reg} / {total_dias_reto}</div><div class="kpi-sub">ADHERENCIA {adherencia_pct:.0f} %<br>PROYECCION {proyeccion_final_kg:.1f} KG</div></div>""", unsafe_allow_html=True)

st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

# ==========================================
# SECCION 1: GRAFICAS
# ==========================================
col_g1, col_g2 = st.columns([1.35, 1])

with col_g1:
    st.markdown('<div class="panel-box"><div class="panel-title">EVOLUCION DE PESO</div>', unsafe_allow_html=True)
    fig_peso = go.Figure()
    fig_peso.add_trace(go.Scatter(x=df["Etiqueta"], y=df["Trayectoria Meta (kg)"], mode="lines", name="META", line=dict(color=GRIS, width=1, dash="dot")))
    fig_peso.add_trace(go.Scatter(x=df["Etiqueta"], y=df["Peso Teorico (kg)"], mode="lines+markers", name="TEORICO", line=dict(color=GRIS, width=1.5, dash="dash"), marker=dict(size=5, color=GRIS, symbol="square")))
    fig_peso.add_trace(go.Scatter(x=df["Etiqueta"], y=df["Peso (kg)"], mode="lines+markers", name="REAL", connectgaps=True, line=dict(color=TEXT_COLOR, width=2), marker=dict(size=7, color=TEXT_COLOR, symbol="circle")))
    fig_peso.add_hline(y=peso_meta, line_dash="dash", line_color=TEXT_COLOR, line_width=1)
    
    y_min = min(peso_meta - 1.0, float(df["Peso (kg)"].min()) - 1.0 if not pesos_validos.empty else peso_meta - 1.0)
    y_max = max(peso_inicial + 1.0, float(df["Peso (kg)"].max()) + 1.0 if not pesos_validos.empty else peso_inicial + 1.0)

    fig_peso.update_layout(
        height=360, margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color=TEXT_COLOR, family="Share Tech Mono")),
        xaxis=dict(showgrid=False, linecolor=TEXT_COLOR, tickfont=dict(color=GRIS)),
        yaxis=dict(range=[y_min, y_max], gridcolor=GRIS_OSCURO, title="KG", tickfont=dict(color=GRIS)),
        paper_bgcolor=BG_COLOR, plot_bgcolor=BG_COLOR,
        font=dict(color=TEXT_COLOR, family="Share Tech Mono"),
        hovermode="x unified", hoverlabel=dict(bgcolor=BG_COLOR, bordercolor=TEXT_COLOR, font=dict(color=TEXT_COLOR, family="Share Tech Mono")),
    )
    st.plotly_chart(fig_peso, width="stretch")
    st.markdown("</div>", unsafe_allow_html=True)

with col_g2:
    st.markdown('<div class="panel-box"><div class="panel-title">INGESTA DIARIA</div>', unsafe_allow_html=True)
    colores_barras = [GRIS_OSCURO if pd.isna(r) else (TEXT_COLOR if r <= meta_kcal_dia else (GRIS if r <= mantenimiento else TEXT_COLOR)) for r in df["Kcal Consumidas"]]
    
    fig_kcal = go.Figure()
    fig_kcal.add_trace(go.Bar(x=df["Etiqueta"], y=df["Kcal Consumidas"].fillna(0), marker=dict(color=colores_barras, line=dict(color=BG_COLOR, width=1))))
    fig_kcal.add_hline(y=mantenimiento, line_dash="solid", line_color=TEXT_COLOR, line_width=1.5)
    fig_kcal.add_hline(y=meta_kcal_dia, line_dash="dot", line_color=GRIS, line_width=1)

    max_bar = max(mantenimiento + 350, float(df["Kcal Consumidas"].max()) + 300 if num_dias_reg > 0 else mantenimiento + 350)
    fig_kcal.update_layout(
        height=360, margin=dict(l=10, r=10, t=20, b=10), showlegend=False,
        xaxis=dict(showgrid=False, linecolor=TEXT_COLOR, tickfont=dict(color=GRIS)),
        yaxis=dict(range=[0, max_bar], gridcolor=GRIS_OSCURO, title="KCAL", tickfont=dict(color=GRIS)),
        paper_bgcolor=BG_COLOR, plot_bgcolor=BG_COLOR,
        font=dict(color=TEXT_COLOR, family="Share Tech Mono"), hoverlabel=dict(bgcolor=BG_COLOR, bordercolor=TEXT_COLOR, font=dict(color=TEXT_COLOR)),
    )
    st.plotly_chart(fig_kcal, width="stretch")
    st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# SECCION 2: DEFICIT ACUMULADO Y BALANCE
# ==========================================
col_g3, col_g4 = st.columns([1.2, 1])

with col_g3:
    st.markdown('<div class="panel-box"><div class="panel-title">DEFICIT ACUMULADO</div>', unsafe_allow_html=True)
    fig_acum = go.Figure()
    fig_acum.add_trace(go.Scatter(
        x=df["Etiqueta"], y=df["Deficit Acumulado (kcal)"], mode="lines+markers",
        line=dict(color=TEXT_COLOR, width=2, shape="hv"), marker=dict(size=5, color=TEXT_COLOR, symbol="square"),
        fill="tozeroy", fillcolor=f"rgba({255 if tema_seleccionado == 'Oscuro (Negro)' else 0},{255 if tema_seleccionado == 'Oscuro (Negro)' else 0},{255 if tema_seleccionado == 'Oscuro (Negro)' else 0},0.08)",
    ))
    fig_acum.update_layout(
        height=290, margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(showgrid=False, linecolor=TEXT_COLOR, tickfont=dict(color=GRIS)),
        yaxis=dict(gridcolor=GRIS_OSCURO, title="KCAL ACUM", tickfont=dict(color=GRIS)),
        paper_bgcolor=BG_COLOR, plot_bgcolor=BG_COLOR, font=dict(color=TEXT_COLOR, family="Share Tech Mono"),
    )
    st.plotly_chart(fig_acum, width="stretch")
    st.markdown("</div>", unsafe_allow_html=True)

with col_g4:
    st.markdown('<div class="panel-box"><div class="panel-title">BALANCE DIARIO</div>', unsafe_allow_html=True)
    def_vals = df["Deficit Diario (kcal)"].fillna(0)
    bar_colors = [TEXT_COLOR if v > 0 else (GRIS if v < 0 else GRIS_OSCURO) for v in def_vals]
    fig_bal = go.Figure()
    fig_bal.add_trace(go.Bar(x=df["Etiqueta"], y=def_vals, marker=dict(color=bar_colors, line=dict(color=BG_COLOR, width=1))))
    fig_bal.add_hline(y=0, line_color=GRIS, line_width=1)
    fig_bal.update_layout(
        height=290, margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(showgrid=False, linecolor=TEXT_COLOR, tickfont=dict(color=GRIS)),
        yaxis=dict(gridcolor=GRIS_OSCURO, title="KCAL", tickfont=dict(color=GRIS)),
        paper_bgcolor=BG_COLOR, plot_bgcolor=BG_COLOR, font=dict(color=TEXT_COLOR, family="Share Tech Mono"),
    )
    st.plotly_chart(fig_bal, width="stretch")
    st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# SECCION 3: CONTADOR DE CALORIAS Y ALIMENTOS
# ==========================================
st.markdown('<div class="panel-box"><div class="panel-title">CONTADOR DE CALORIAS Y PLATO DEL DIA</div>', unsafe_allow_html=True)

st.write("Base de datos de legumbres peruanas (Crudo / 100g). Suma tus alimentos para el día de hoy.")
st.dataframe(df_alimentos, width="stretch", hide_index=True, height=200)

col_c1, col_c2 = st.columns([1, 1])

with col_c1:
    st.markdown("##### AGREGAR ALIMENTO AL PLATO")
    opciones_alimentos = [f"{row['Alimento']} ({row['Kcal_100g']} kcal/100g)" for _, row in df_alimentos.iterrows()]
    alimento_sel_str = st.selectbox("Selecciona un alimento de la lista", opciones_alimentos)
    gramos = st.number_input("Cantidad (gramos)", min_value=1.0, max_value=2000.0, value=100.0, step=10.0)
    
    if st.button("SUMAR AL PLATO", width="stretch"):
        nombre_sel = alimento_sel_str.split(" (")[0]
        kcal_100g_sel = df_alimentos[df_alimentos["Alimento"] == nombre_sel]["Kcal_100g"].values[0]
        kcal_totales = (gramos / 100.0) * kcal_100g_sel
        
        st.session_state.plato_del_dia.append({
            "Alimento": nombre_sel,
            "Gramos": gramos,
            "Kcal": kcal_totales
        })
        st.rerun()

with col_c2:
    st.markdown("##### REGISTRAR NUEVA COMIDA")
    with st.form("form_nuevo_alimento"):
        nuevo_nombre = st.text_input("Nombre de la comida")
        nuevo_kcal = st.number_input("Calorias por cada 100g (kcal)", min_value=1.0, max_value=1000.0, value=100.0, step=10.0)
        if st.form_submit_button("AÑADIR A LA BASE DE DATOS", width="stretch"):
            if nuevo_nombre:
                nueva_fila = pd.DataFrame([{"Alimento": nuevo_nombre, "Kcal_100g": nuevo_kcal}])
                df_alimentos = pd.concat([df_alimentos, nueva_fila], ignore_index=True)
                guardar_alimentos(df_alimentos)
                st.toast(f"{nuevo_nombre} añadido a la base de datos")
                st.rerun()
            else:
                st.warning("Escribe un nombre válido")

st.markdown("---")
st.markdown("##### RESUMEN DEL PLATO ACTUAL")

if st.session_state.plato_del_dia:
    df_plato = pd.DataFrame(st.session_state.plato_del_dia)
    st.dataframe(df_plato, width="stretch", hide_index=True)
    total_kcal_plato = df_plato["Kcal"].sum()
    
    st.markdown(f"**TOTAL PLATO: {total_kcal_plato:.0f} KCAL**")
    
    if st.button("APLICAR PLATO AL DIA SELECCIONADO", type="primary", width="stretch"):
        df_raw.at[fila_idx, "Kcal Consumidas"] = total_kcal_plato
        guardar_datos(df_raw)
        st.session_state.plato_del_dia = []
        st.session_state.kcal_rapida = total_kcal_plato
        st.toast(f"Se registraron {total_kcal_plato:.0f} kcal en el día {dia_sel}")
        st.rerun()
else:
    st.info("Aún no has agregado nada al plato.")

st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# SECCION 4: HOJA DE CONTROL (TABLA)
# ==========================================
st.markdown('<div class="panel-box"><div class="panel-title">HOJA DE CONTROL DIARIO</div>', unsafe_allow_html=True)
df_edit_view = df[["Fecha", "Dia", "Estado", "Peso (kg)", "Kcal Consumidas", "Deficit Diario (kcal)"]].copy()

edited_df = st.data_editor(
    df_edit_view, width="stretch", hide_index=True, height=400,
    disabled=["Fecha", "Dia", "Estado", "Deficit Diario (kcal)"],
    column_config={
        "Fecha": None,
        "Dia": st.column_config.TextColumn("FECHA", width="medium"),
        "Estado": st.column_config.TextColumn("ESTADO", width="small"),
        "Peso (kg)": st.column_config.NumberColumn("PESO (KG)", min_value=30.0, max_value=250.0, step=0.1, format="%.1f"),
        "Kcal Consumidas": st.column_config.NumberColumn("KCAL", min_value=0, max_value=8000, step=10, format="%d"),
        "Deficit Diario (kcal)": st.column_config.NumberColumn("DEFICIT", format="%+d KCAL"),
    }, key="editor_dias",
)

c_save, c_info = st.columns([1, 3])
with c_save:
    if st.button("GUARDAR TABLA", width="stretch"):
        df_to_save = df_raw.copy()
        for col in ["Peso (kg)", "Kcal Consumidas"]:
            df_to_save[col] = edited_df[col].values
        guardar_datos(df_to_save)
        st.toast("Tabla actualizada")
        st.rerun()
with c_info:
    st.caption("Los cambios se guardan en registro_deficit_2026.csv")
st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# SECCION 5: PROYECCION Y RESUMEN
# ==========================================
ca1, ca2 = st.columns([1, 1.3])

with ca1:
    st.markdown('<div class="panel-box"><div class="panel-title">PROGRESO HACIA LA META</div>', unsafe_allow_html=True)
    fig_gauge = go.Figure(go.Indicator(
        mode="gauge+number", value=peso_actual,
        number={"suffix": " KG", "font": {"size": 34, "color": TEXT_COLOR, "family": "Share Tech Mono"}},
        gauge={
            "axis": {"range": [peso_meta, peso_inicial], "tickcolor": GRIS, "tickfont": {"color": GRIS, "family": "Share Tech Mono"}},
            "bar": {"color": TEXT_COLOR}, "bgcolor": GRIS_OSCURO, "borderwidth": 1, "bordercolor": TEXT_COLOR,
            "steps": [
                {"range": [peso_meta, peso_meta + (peso_inicial - peso_meta) * 0.35], "color": f"rgba({255 if tema_seleccionado == 'Oscuro (Negro)' else 0},{255 if tema_seleccionado == 'Oscuro (Negro)' else 0},{255 if tema_seleccionado == 'Oscuro (Negro)' else 0},0.18)"},
                {"range": [peso_meta + (peso_inicial - peso_meta) * 0.35, peso_inicial], "color": f"rgba({255 if tema_seleccionado == 'Oscuro (Negro)' else 0},{255 if tema_seleccionado == 'Oscuro (Negro)' else 0},{255 if tema_seleccionado == 'Oscuro (Negro)' else 0},0.05)"},
            ],
            "threshold": {"line": {"color": TEXT_COLOR, "width": 2}, "thickness": 0.85, "value": peso_meta},
        },
    ))
    fig_gauge.update_layout(height=300, margin=dict(l=20, r=20, t=30, b=10), paper_bgcolor=BG_COLOR, font=dict(color=TEXT_COLOR, family="Share Tech Mono"))
    st.plotly_chart(fig_gauge, width="stretch")
    st.markdown("</div>", unsafe_allow_html=True)

with ca2:
    st.markdown('<div class="panel-box"><div class="panel-title">RESUMEN DEL PERIODO</div>', unsafe_allow_html=True)
    kcal_totales_consumidas = float(df["Kcal Consumidas"].dropna().sum())
    resumen = pd.DataFrame([
        {"METRICA": "DURACION TOTAL", "VALOR": f"{total_dias_reto} DIAS (29/11/2026 AL 10/12/2026)"},
        {"METRICA": "MANTENIMIENTO BASE", "VALOR": f"{mantenimiento:,} KCAL/DIA"},
        {"METRICA": "TOTAL KCAL CONSUMIDAS", "VALOR": f"{kcal_totales_consumidas:,.0f} KCAL"},
        {"METRICA": "DEFICIT NETO ACUMULADO", "VALOR": f"{deficit_acumulado:+,.0f} KCAL ({kg_teorico_quemado:+.2f} KG TEORICOS)"},
        {"METRICA": "PESO PROYECTADO AL 10/12", "VALOR": f"{proyeccion_final_kg:.2f} KG"},
    ])
    st.dataframe(resumen, width="stretch", hide_index=True, height=250)
    st.markdown("</div>", unsafe_allow_html=True)
    