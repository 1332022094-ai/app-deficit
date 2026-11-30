import streamlit as st
import pandas as pd
import numpy as np
import json
from datetime import date, timedelta
from pathlib import Path

# ============ CONFIG ============
ARCHIVO = Path("progreso.csv")
CONFIG_FILE = Path("config.json")
HOY = date.today()
FECHA_INICIO = date(HOY.year, 1, 1)
FECHA_FIN = date(HOY.year, 12, 10)
KCAL_POR_KG_GRASA = 7700

CONFIG_DEFAULT = {
    "mantenimiento": 2200,
    "meta_diaria": 1300,
    "peso_meta": 80.0,
    "edad": 30,
    "sexo": "Hombre",
    "altura_cm": 175.0,
    "actividad": "Moderado (3-5 días/semana)",
    "grasa_pct": 0.0,
}

ACTIVIDAD_FACTORES = {
    "Sedentario (poco o nada de ejercicio)": 1.2,
    "Ligero (1-3 días/semana)": 1.375,
    "Moderado (3-5 días/semana)": 1.55,
    "Activo (6-7 días/semana)": 1.725,
    "Muy activo (entrenamiento diario intenso)": 1.9,
}

st.set_page_config(page_title="Progreso", page_icon=None, layout="wide")

# ============ ESTILOS EJECUTIVOS ============
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(180deg, #faf8f3 0%, #f3f0e8 100%);
    }
    .block-container { padding-top: 2rem; padding-bottom: 2rem; max-width: 1400px; }

    /* Header */
    .exec-header {
        background: linear-gradient(135deg, #1e3a5f 0%, #2c4a6b 100%);
        color: #faf8f3;
        padding: 1.6rem 2rem;
        border-radius: 8px;
        margin-bottom: 1rem;
        border-left: 4px solid #c9a961;
        box-shadow: 0 2px 8px rgba(30, 58, 95, 0.15);
    }
    .exec-header h1 {
        margin: 0;
        color: #faf8f3 !important;
        font-size: 1.6rem;
        font-weight: 500;
        letter-spacing: -0.02em;
    }
    .exec-header .subtitle {
        color: #c9a961;
        font-size: 0.78rem;
        margin-top: 0.4rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        font-weight: 500;
    }

    /* KPI bar */
    .kpi-bar {
        display: flex;
        gap: 1px;
        background: #e0dbd0;
        border-radius: 6px;
        overflow: hidden;
        margin-bottom: 1.5rem;
        border: 1px solid #e0dbd0;
    }
    .kpi-item {
        flex: 1;
        background: #ffffff;
        padding: 0.9rem 1.2rem;
        text-align: left;
    }
    .kpi-item .label {
        font-size: 0.7rem;
        color: #7a7a7a;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.25rem;
    }
    .kpi-item .value {
        font-size: 1.15rem;
        color: #1e3a5f;
        font-weight: 500;
    }
    .kpi-item .value small {
        font-size: 0.72rem;
        color: #7a7a7a;
        font-weight: 400;
        margin-left: 0.3rem;
    }

    /* Metrics */
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e8e3d8;
        border-radius: 6px;
        padding: 1rem 1.2rem;
        box-shadow: 0 1px 3px rgba(30, 58, 95, 0.04);
        border-left: 3px solid #1e3a5f;
    }
    [data-testid="stMetricValue"] {
        color: #1e3a5f !important;
        font-size: 1.5rem !important;
        font-weight: 500 !important;
    }
    [data-testid="stMetricLabel"] {
        color: #7a7a7a !important;
        font-size: 0.72rem !important;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        font-weight: 500 !important;
    }
    [data-testid="stMetricDelta"] {
        font-size: 0.78rem !important;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background: transparent;
        border-bottom: 1px solid #e0dbd0;
        padding-bottom: 0;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        color: #5a5a5a;
        border-radius: 6px 6px 0 0;
        padding: 0.7rem 1.3rem;
        font-size: 0.85rem;
        font-weight: 500;
        border: none;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background: #f0ede4;
        color: #1e3a5f;
    }
    .stTabs [aria-selected="true"] {
        background: #1e3a5f !important;
        color: #ffffff !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        background-color: transparent !important;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: #f0ede4;
        border-right: 1px solid #e0dbd0;
    }
    [data-testid="stSidebar"] h3 {
        color: #1e3a5f !important;
        font-size: 0.75rem !important;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        font-weight: 600 !important;
        margin-top: 1rem;
        margin-bottom: 0.5rem;
    }

    /* Headings */
    h2 {
        color: #1e3a5f !important;
        font-size: 1.2rem !important;
        font-weight: 500 !important;
        border-bottom: 1px solid #e0dbd0;
        padding-bottom: 0.5rem;
        margin-top: 0.5rem;
    }
    h3, h4 { color: #2c4a6b !important; font-weight: 500 !important; }

    /* Dataframe */
    [data-testid="stDataFrame"] {
        border: 1px solid #e0dbd0;
        border-radius: 6px;
        overflow: hidden;
    }

    /* Progress bar custom */
    .progress-track {
        background: #e8e3d8;
        border-radius: 6px;
        height: 14px;
        overflow: hidden;
        margin: 0.5rem 0;
        border: 1px solid #ddd6c8;
    }
    .progress-fill {
        background: linear-gradient(90deg, #1e3a5f 0%, #c9a961 100%);
        height: 100%;
        border-radius: 6px 0 0 6px;
        transition: width 0.3s ease;
    }

    /* Divider */
    hr { border-color: #e0dbd0; }

    /* Expander */
    .streamlit-expanderHeader {
        color: #1e3a5f;
        font-size: 0.85rem;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)

# ============ PERSISTENCIA ============
def cargar_datos() -> pd.DataFrame:
    if ARCHIVO.exists():
        try:
            df = pd.read_csv(ARCHIVO, parse_dates=["fecha"])
            if "fecha" in df.columns:
                df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
            return df
        except Exception as e:
            st.error(f"No se pudo leer {ARCHIVO}: {e}")
    return pd.DataFrame(columns=["fecha", "peso_kg", "kcal_ingeridas"])

def guardar_datos(df: pd.DataFrame):
    df = df.sort_values("fecha").drop_duplicates(subset=["fecha"], keep="last")
    df.to_csv(ARCHIVO, index=False)

def cargar_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as fh:
                cfg = json.load(fh)
            return {**CONFIG_DEFAULT, **cfg}
        except Exception:
            return dict(CONFIG_DEFAULT)
    return dict(CONFIG_DEFAULT)

def guardar_config(cfg: dict):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2, ensure_ascii=False)
    except Exception:
        pass

# ============ FÓRMULAS DE MANTENIMIENTO ============
def bmr_mifflin(peso_kg: float, altura_cm: float, edad: int, sexo: str) -> float:
    """Mifflin-St Jeor (1990). Recomendada por la Academy of Nutrition and Dietetics
    como la más precisa en población general sin datos de composición corporal."""
    base = 10 * peso_kg + 6.25 * altura_cm - 5 * edad
    return base + 5 if sexo == "Hombre" else base - 161

def bmr_katch(peso_kg: float, grasa_pct: float) -> float | None:
    """Katch-McArdle. Requiere % de grasa corporal. Es la más exacta cuando
    se conoce la masa libre de grasa, porque no depende de la variabilidad
    entre sexos y edades."""
    if grasa_pct is None or grasa_pct <= 0:
        return None
    lbm = peso_kg * (1 - grasa_pct / 100)
    return 370 + 21.6 * lbm

# ============ CARGA ============
df = cargar_datos()
cfg = cargar_config()

# ============ SIDEBAR ============
with st.sidebar:
    st.markdown("### Datos personales")
    edad = st.number_input("Edad", min_value=15, max_value=100, step=1,
                           value=int(cfg["edad"]), key="in_edad")
    sexo = st.selectbox("Sexo", ["Hombre", "Mujer"],
                        index=0 if cfg["sexo"] == "Hombre" else 1, key="in_sexo")
    altura_cm = st.number_input("Altura (cm)", min_value=120.0, max_value=230.0,
                                step=0.5, value=float(cfg["altura_cm"]), key="in_altura")
    actividad = st.selectbox("Nivel de actividad",
                             list(ACTIVIDAD_FACTORES.keys()),
                             index=list(ACTIVIDAD_FACTORES.keys()).index(cfg["actividad"]),
                             key="in_actividad")
    grasa_pct = st.number_input("% Grasa corporal (opcional, 0 = sin dato)",
                                min_value=0.0, max_value=60.0, step=0.1,
                                value=float(cfg["grasa_pct"]), key="in_grasa",
                                help="Si lo indicás, se usa Katch-McArdle (fórmula más exacta). "
                                     "Si no, se usa Mifflin-St Jeor.")

    st.markdown("### Parámetros")
    mantenimiento = st.number_input("Mantenimiento de referencia (kcal/día)",
                                    min_value=1000, max_value=5000, step=50,
                                    value=int(cfg["mantenimiento"]), key="in_mant")
    meta_diaria = st.number_input("Meta diaria (kcal/día)",
                                  min_value=800, max_value=5000, step=50,
                                  value=int(cfg["meta_diaria"]), key="in_meta")
    peso_meta = st.number_input("Peso meta (kg)", min_value=30.0, max_value=250.0,
                                step=0.1, format="%.1f",
                                value=float(cfg["peso_meta"]), key="in_peso_meta")

    nueva_cfg = {
        "mantenimiento": mantenimiento, "meta_diaria": meta_diaria,
        "peso_meta": peso_meta, "edad": edad, "sexo": sexo,
        "altura_cm": altura_cm, "actividad": actividad, "grasa_pct": grasa_pct,
    }
    if nueva_cfg != cfg:
        guardar_config(nueva_cfg)

    st.markdown("### Rango")
    desde_def = min(max(HOY - timedelta(days=1), FECHA_INICIO), FECHA_FIN)
    desde = st.date_input("Desde", value=desde_def,
                          min_value=FECHA_INICIO, max_value=FECHA_FIN, key="desde")
    hasta = st.date_input("Hasta", value=min(HOY, FECHA_FIN),
                          min_value=FECHA_INICIO, max_value=FECHA_FIN, key="hasta")

    with st.expander("Borrar un registro"):
        if len(df) > 0:
            fechas = sorted(df["fecha"].unique(), reverse=True)
            f_borrar = st.selectbox("Fecha", fechas,
                                    format_func=lambda d: d.strftime("%d/%m/%Y"))
            if st.button("Confirmar borrado", use_container_width=True):
                df = df[df["fecha"] != f_borrar]
                guardar_datos(df)
                st.success("Eliminado.")
                st.rerun()
        else:
            st.write("Sin registros.")

# ============ VISTA Y CÁLCULOS BASE ============
vista = df[(df["fecha"] >= desde) & (df["fecha"] <= hasta)].sort_values("fecha")
deficit_diario = mantenimiento - meta_diaria
hay_datos = len(vista) > 0

if hay_datos:
    dias = len(vista)
    perdida_teorica_kg = deficit_diario * dias / KCAL_POR_KG_GRASA
    peso_ini = vista.iloc[0]["peso_kg"]
    peso_fin = vista.iloc[-1]["peso_kg"]
    perdida_real = peso_ini - peso_fin
    diff_vs_teorica = perdida_real - perdida_teorica_kg
    promedio_kcal = vista["kcal_ingeridas"].mean()
    promedio_deficit = mantenimiento - promedio_kcal
    dias_en_meta = int((vista["kcal_ingeridas"] <= meta_diaria).sum())
    adherencia = dias_en_meta / dias * 100

# ============ MANTENIMIENTO TEÓRICO ============
peso_actual_global = df.sort_values("fecha").iloc[-1]["peso_kg"] if len(df) > 0 else 70.0
bmr_k = bmr_katch(peso_actual_global, grasa_pct)
bmr_m = bmr_mifflin(peso_actual_global, altura_cm, edad, sexo)

if bmr_k is not None:
    bmr_usado = bmr_k
    formula_usada = "Katch-McArdle"
else:
    bmr_usado = bmr_m
    formula_usada = "Mifflin-St Jeor"

factor_act = ACTIVIDAD_FACTORES[actividad]
mantenimiento_teorico = bmr_usado * factor_act

# ============ HEADER ============
st.markdown(f"""
<div class="exec-header">
    <h1>Panel de Progreso</h1>
    <div class="subtitle">Periodo {FECHA_INICIO.strftime('%d/%m/%Y')} — {FECHA_FIN.strftime('%d/%m/%Y')}</div>
</div>
""", unsafe_allow_html=True)

# KPI bar
st.markdown(f"""
<div class="kpi-bar">
    <div class="kpi-item">
        <div class="label">Mantenimiento referencia</div>
        <div class="value">{mantenimiento} <small>kcal</small></div>
    </div>
    <div class="kpi-item">
        <div class="label">Mantenimiento teórico</div>
        <div class="value">{mantenimiento_teorico:.0f} <small>kcal · {formula_usada}</small></div>
    </div>
    <div class="kpi-item">
        <div class="label">Meta diaria</div>
        <div class="value">{meta_diaria} <small>kcal</small></div>
    </div>
    <div class="kpi-item">
        <div class="label">Déficit objetivo</div>
        <div class="value">{deficit_diario} <small>kcal/día</small></div>
    </div>
    <div class="kpi-item">
        <div class="label">Peso meta</div>
        <div class="value">{peso_meta:.1f} <small>kg</small></div>
    </div>
</div>
""", unsafe_allow_html=True)

if HOY > FECHA_FIN:
    st.warning(
        f"El periodo cerró el {FECHA_FIN.strftime('%d/%m/%Y')}. "
        f"Ajustá FECHA_FIN en el código para empezar uno nuevo."
    )

# ============ TABS ============
tabs = st.tabs([
    "Registrar", "Resumen", "Proyección",
    "Mantenimiento", "Evolución", "Detalle",
])

# --- TAB 0: Registrar ---
with tabs[0]:
    st.subheader("Nuevo registro")
    with st.form("registro", clear_on_submit=False):
        c1, c2, c3 = st.columns(3)
        with c1:
            f = st.date_input("Fecha", value=min(HOY, FECHA_FIN),
                              min_value=FECHA_INICIO, max_value=FECHA_FIN)
        with c2:
            peso = st.number_input("Peso en ayunas (kg)", min_value=30.0, max_value=250.0,
                                   step=0.1, format="%.1f")
        with c3:
            kcal = st.number_input("Ingesta del día (kcal)", min_value=0, max_value=10000,
                                   step=50, value=meta_diaria)
        enviado = st.form_submit_button("Guardar")

    if enviado:
        nuevo = pd.DataFrame([{"fecha": f, "peso_kg": peso, "kcal_ingeridas": kcal}])
        df = pd.concat([df, nuevo], ignore_index=True)
        guardar_datos(df)
        st.success(f"Guardado — {f.strftime('%d/%m/%Y')} · {peso} kg · {kcal} kcal")
        st.rerun()

# --- TAB 1: Resumen ---
with tabs[1]:
    st.subheader("Resumen del rango")
    if hay_datos:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Días registrados", f"{dias}")
        c2.metric("Peso último registro", f"{peso_fin:.1f} kg",
                  f"{perdida_real:+.1f} kg vs inicio")
        c3.metric("Pérdida teórica", f"{perdida_teorica_kg:.2f} kg",
                  f"déficit {deficit_diario} kcal/día")
        c4.metric("Adherencia a meta", f"{adherencia:.0f} %",
                  f"{dias_en_meta}/{dias} días")

        st.markdown("")
        n1, n2, n3, n4 = st.columns(4)
        n1.metric("Peso inicial del rango", f"{peso_ini:.1f} kg")
        n2.metric("Ingesta promedio", f"{promedio_kcal:.0f} kcal",
                  f"déficit medio {promedio_deficit:.0f} kcal/día")
        n3.metric("Desvío vs teoría", f"{diff_vs_teorica:+.2f} kg", "real − teórica")
        n4.metric("Días hasta cierre", f"{(FECHA_FIN - vista.iloc[-1]['fecha']).days}")

        st.divider()
        st.markdown("#### Progreso hacia peso meta")
        df_ord = df.sort_values("fecha")
        peso_hist_ini = df_ord.iloc[0]["peso_kg"]
        peso_hist_act = df_ord.iloc[-1]["peso_kg"]

        if peso_hist_ini <= peso_meta:
            st.caption(
                f"El peso inicial ({peso_hist_ini:.1f} kg) ya estaba en o bajo la meta."
            )
        else:
            total_por_perder = peso_hist_ini - peso_meta
            perdido = peso_hist_ini - peso_hist_act
            avance = max(0.0, min(1.0, perdido / total_por_perder))
            st.markdown(f"""
            <div class="progress-track">
                <div class="progress-fill" style="width: {avance*100:.1f}%;"></div>
            </div>
            """, unsafe_allow_html=True)
            st.caption(
                f"{avance*100:.1f} % completado · "
                f"{perdido:.1f} kg perdidos de {total_por_perder:.1f} kg objetivo · "
                f"faltan {max(0.0, peso_hist_act - peso_meta):.1f} kg"
            )

        st.divider()
        faltante = peso_fin - peso_meta
        if faltante > 0:
            st.caption(f"Faltante desde el último registro del rango: {faltante:.1f} kg.")
        else:
            st.caption(f"Peso meta alcanzado o superado en el rango.")
    else:
        st.info("Sin registros en el rango seleccionado.")

# --- TAB 2: Proyección ---
with tabs[2]:
    st.subheader("Proyección al cierre")
    if len(vista) >= 2:
        ultimo = vista.iloc[-1]
        dias_restantes = max(0, (FECHA_FIN - ultimo["fecha"]).days)
        perdida_proyectada = deficit_diario * dias_restantes / KCAL_POR_KG_GRASA
        peso_proyectado = ultimo["peso_kg"] - perdida_proyectada

        p1, p2, p3 = st.columns(3)
        p1.metric("Días restantes", f"{dias_restantes}")
        p2.metric("Pérdida proyectada", f"{perdida_proyectada:.2f} kg",
                  f"a {meta_diaria} kcal/día")
        p3.metric("Peso estimado al 10/12", f"{peso_proyectado:.1f} kg",
                  f"{peso_proyectado - ultimo['peso_kg']:+.1f} kg desde hoy")

        if dias_restantes > 0:
            ritmo_actual = perdida_real / dias if dias > 0 else 0
            st.caption(
                f"Ritmo observado: {ritmo_actual*7:+.2f} kg/semana · "
                f"Ritmo teórico: {deficit_diario*7/KCAL_POR_KG_GRASA:+.2f} kg/semana"
            )

        st.divider()
        st.markdown("#### Peso meta vs. proyecciones")

        deficit_real_medio = mantenimiento - promedio_kcal
        perdida_por_promedio = deficit_real_medio * dias_restantes / KCAL_POR_KG_GRASA
        peso_proy_promedio = ultimo["peso_kg"] - perdida_por_promedio
        perdida_por_meta = deficit_diario * dias_restantes / KCAL_POR_KG_GRASA
        peso_proy_meta = ultimo["peso_kg"] - perdida_por_meta

        g1, g2, g3, g4 = st.columns(4)
        g1.metric("Peso meta", f"{peso_meta:.1f} kg")
        g2.metric("Según tu promedio", f"{peso_proy_promedio:.1f} kg",
                  f"{promedio_kcal:.0f} kcal/día")
        g3.metric("Según meta diaria", f"{peso_proy_meta:.1f} kg",
                  f"{meta_diaria} kcal/día")
        g4.metric("Brecha promedio vs meta",
                  f"{peso_proy_promedio - peso_meta:+.1f} kg",
                  "positivo = por encima de meta",
                  delta_color="inverse")

        st.markdown("")
        tabla_comp = pd.DataFrame({
            "Escenario": ["Según tu promedio real", "Según meta diaria"],
            "Déficit diario (kcal)": [f"{deficit_real_medio:.0f}", f"{deficit_diario}"],
            "Días restantes": [dias_restantes, dias_restantes],
            "Pérdida estimada (kg)": [f"{perdida_por_promedio:.2f}", f"{perdida_por_meta:.2f}"],
            "Peso al 10/12 (kg)": [f"{peso_proy_promedio:.1f}", f"{peso_proy_meta:.1f}"],
            "¿Llega a meta?": [
                "Sí" if peso_proy_promedio <= peso_meta else "No",
                "Sí" if peso_proy_meta <= peso_meta else "No",
            ],
        })
        st.dataframe(tabla_comp, use_container_width=True, hide_index=True)

        if peso_proy_promedio > peso_meta and deficit_real_medio > 0:
            kg_faltantes = ultimo["peso_kg"] - peso_meta
            dias_necesarios = kg_faltantes * KCAL_POR_KG_GRASA / deficit_real_medio
            fecha_estimada = ultimo["fecha"] + timedelta(days=int(dias_necesarios))
            st.caption(
                f"Con tu déficit medio actual ({deficit_real_medio:.0f} kcal/día) "
                f"llegarías a {peso_meta:.1f} kg alrededor del "
                f"{fecha_estimada.strftime('%d/%m/%Y')} ({int(dias_necesarios)} días)."
            )
        elif peso_proy_promedio <= peso_meta:
            st.caption(
                f"Con tu déficit medio actual llegarías a {peso_meta:.1f} kg "
                f"antes del cierre del periodo."
            )
    else:
        st.info("Se necesitan al menos 2 registros en el rango.")

# --- TAB 3: Mantenimiento ---
with tabs[3]:
    st.subheader("Mantenimiento calórico")
    st.caption(
        "Tres formas de estimar tu gasto energético diario: por fórmula teórica, "
        "por tu historial real, y el valor manual que usás como referencia."
    )

    # Comparación principal
    st.markdown("#### Comparación")
    emp_placeholder = st.empty()

    # Empírico (regresión sobre rango filtrado o todo)
    usar_todos = st.checkbox(
        "Usar todos los registros para el empírico (no solo el rango)",
        value=False, key="chk_todos",
        help="Con pocos registros en el rango filtrado el estimador es ruidoso."
    )
    fuente = df if usar_todos else vista
    df_w = fuente[["fecha", "peso_kg", "kcal_ingeridas"]].copy()
    df_w = df_w.sort_values("fecha").reset_index(drop=True)
    n_records = len(df_w)
    n_dias = df_w["fecha"].nunique() if n_records > 0 else 0

    mantenimiento_empirico = None
    if n_records >= 5 and n_dias >= 3:
        rango_dias_emp = (df_w["fecha"].iloc[-1] - df_w["fecha"].iloc[0]).days
        if rango_dias_emp >= 5:
            x = np.array([(d - df_w["fecha"].iloc[0]).days for d in df_w["fecha"]], dtype=float)
            y = df_w["peso_kg"].values.astype(float)
            avg_kcal_emp = df_w["kcal_ingeridas"].mean()
            slope, intercept = np.polyfit(x, y, 1)
            mantenimiento_empirico = avg_kcal_emp - slope * KCAL_POR_KG_GRASA

    e1, e2, e3 = st.columns(3)
    e1.metric("Referencia manual", f"{mantenimiento} kcal",
              "valor ingresado")
    e2.metric(f"Teórico ({formula_usada})", f"{mantenimiento_teorico:.0f} kcal",
              f"{mantenimiento_teorico - mantenimiento:+.0f} vs referencia")
    if mantenimiento_empirico is not None:
        e3.metric("Empírico (tu historial)", f"{mantenimiento_empirico:.0f} kcal",
                  f"{mantenimiento_empirico - mantenimiento:+.0f} vs referencia")
    else:
        e3.metric("Empírico (tu historial)", "—",
                  "faltan datos")

    st.divider()

    # --- Bloque teórico ---
    st.markdown(f"#### Método teórico: {formula_usada}")
    st.caption(
        "Mifflin-St Jeor es la fórmula recomendada por la Academy of Nutrition "
        "and Dietetics para población general. Katch-McArdle es más exacta "
        "cuando se conoce el % de grasa corporal, porque se basa en masa libre "
        "de grasa y no en la variabilidad entre sexos."
    )

    t1, t2, t3 = st.columns(3)
    t1.metric("BMR (metabolismo basal)", f"{bmr_usado:.0f} kcal")
    t2.metric("Factor de actividad", f"× {factor_act}")
    t3.metric("Mantenimiento teórico (TDEE)", f"{mantenimiento_teorico:.0f} kcal")

    if bmr_k is not None:
        st.caption(
            f"Katch-McArdle: 370 + (21.6 × LBM). Con {peso_actual_global:.1f} kg y "
            f"{grasa_pct:.1f} % de grasa → LBM = {peso_actual_global * (1 - grasa_pct/100):.1f} kg "
            f"→ BMR = {bmr_k:.0f} kcal × {factor_act} = {mantenimiento_teorico:.0f} kcal/día."
        )
        st.caption(
            f"Referencia Mifflin-St Jeor (sin composición corporal): "
            f"{bmr_m:.0f} kcal BMR × {factor_act} = {bmr_m * factor_act:.0f} kcal/día."
        )
    else:
        st.caption(
            f"Mifflin-St Jeor: 10×peso + 6.25×altura − 5×edad "
            f"{'+ 5' if sexo == 'Hombre' else '− 161'}. Con {peso_actual_global:.1f} kg, "
            f"{altura_cm:.0f} cm, {edad} años → BMR = {bmr_m:.0f} kcal × "
            f"{factor_act} = {mantenimiento_teorico:.0f} kcal/día."
        )
        st.caption(
            "Si indicás tu % de grasa corporal en la barra lateral, la app pasa "
            "automáticamente a Katch-McArdle, que es más precisa."
        )

    st.divider()

    # --- Bloque empírico ---
    st.markdown("#### Método empírico: tu historial real")
    if mantenimiento_empirico is not None:
        rango_dias_emp = (df_w["fecha"].iloc[-1] - df_w["fecha"].iloc[0]).days
        y_pred = slope * x + intercept
        ss_res = float(np.sum((y - y_pred) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0

        if r2 >= 0.5 and rango_dias_emp >= 21 and n_records >= 10:
            confianza = "Alta"
        elif r2 >= 0.3 and rango_dias_emp >= 14 and n_records >= 7:
            confianza = "Media"
        else:
            confianza = "Baja"

        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Días del rango", f"{rango_dias_emp}")
        d2.metric("Registros", f"{n_records}")
        d3.metric("Ingesta promedio", f"{avg_kcal_emp:.0f} kcal")
        d4.metric("Confianza", confianza, f"R² = {r2:.2f}")

        st.markdown("")
        tt1, tt2, tt3 = st.columns(3)
        tt1.metric("Pendiente", f"{slope:+.3f} kg/día", f"{slope*7:+.2f} kg/semana")
        tt2.metric("Cambio total", f"{df_w['peso_kg'].iloc[-1] - df_w['peso_kg'].iloc[0]:+.2f} kg")
        fluctuacion = df_w["peso_kg"].diff().std()
        tt3.metric("Variación típica", f"{fluctuacion:.2f} kg" if pd.notna(fluctuacion) else "—",
                   "ruido día a día")

        chart_reg = df_w.set_index("fecha")[["peso_kg"]].copy()
        chart_reg["tendencia"] = y_pred
        st.line_chart(chart_reg)

        st.caption(
            f"Cálculo: mantenimiento = ingesta promedio − (pendiente × {KCAL_POR_KG_GRASA}). "
            f"Con pendiente {slope:+.3f} kg/día e ingesta {avg_kcal_emp:.0f} kcal/día → "
            f"{avg_kcal_emp:.0f} − ({slope:+.3f} × {KCAL_POR_KG_GRASA}) ≈ "
            f"{mantenimiento_empirico:.0f} kcal/día."
        )

        if confianza == "Baja":
            st.warning(
                f"Confianza baja (R² = {r2:.2f}, {rango_dias_emp} días, {n_records} registros). "
                f"Acumulá más registros con ingesta estable por 2–3 semanas."
            )
    else:
        st.warning(
            f"Se necesitan al menos 5 registros en 3 días distintos con un rango "
            f"mínimo de 5 días. Actual: {n_records} registros, {n_dias} días."
        )

    st.divider()
    st.caption(
        "Los tres valores pueden diferir. Lo importante: si tu referencia manual "
        "está lejos de lo teórico y de lo empírico, revisala en la barra lateral. "
        "El valor empírico es el que refleja tu cuerpo real, pero requiere datos "
        "suficientes y estables para ser confiable."
    )

# --- TAB 4: Evolución ---
with tabs[4]:
    st.subheader("Evolución")
    if hay_datos:
        st.markdown("**Peso en ayunas (kg) con línea de meta**")
        chart_peso = vista.set_index("fecha")[["peso_kg"]].copy()
        chart_peso["meta"] = peso_meta
        st.line_chart(chart_peso)

        st.markdown("**Ingesta diaria vs meta y mantenimiento**")
        chart_kcal = vista.set_index("fecha")[["kcal_ingeridas"]].copy()
        chart_kcal["meta"] = meta_diaria
        chart_kcal["mantenimiento"] = mantenimiento
        st.line_chart(chart_kcal)
    else:
        st.info("Sin datos para graficar.")

# --- TAB 5: Detalle ---
with tabs[5]:
    st.subheader("Detalle de registros")
    if hay_datos:
        tabla = vista.copy()
        tabla["fecha"] = tabla["fecha"].apply(lambda d: d.strftime("%d/%m/%Y"))
        tabla["peso_kg"] = tabla["peso_kg"].round(1)
        tabla["kcal_ingeridas"] = tabla["kcal_ingeridas"].astype(int)
        tabla["deficit"] = mantenimiento - tabla["kcal_ingeridas"]
        tabla["en_meta"] = tabla["kcal_ingeridas"].apply(
            lambda v: "Sí" if v <= meta_diaria else "No"
        )
        tabla = tabla.rename(columns={
            "fecha": "Fecha", "peso_kg": "Peso (kg)",
            "kcal_ingeridas": "Ingesta (kcal)",
            "deficit": "Déficit (kcal)", "en_meta": "En meta",
        })
        st.dataframe(tabla, use_container_width=True, hide_index=True)
    else:
        st.info("Sin datos en el rango seleccionado.")