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
FECHA_FIN = date(HOY.year, 12, 31)
KCAL_POR_KG_GRASA = 7700

CONFIG_DEFAULT = {
    "mantenimiento": 2200,
    "meta_diaria": 1300,
    "peso_meta": 80.0,
    "edad": 21,
    "sexo": "Hombre",
    "altura_cm": 173.0,
    "peso_actual": 80.0,
    "actividad": "Ligera (1.375)",
    "usar_manual": False,
}

st.set_page_config(page_title="Control de progreso", page_icon="📊", layout="wide")

# ============ ESTILOS: PALETA EJECUTIVA NEUTRA ============
st.markdown("""
<style>
    :root {
        --navy: #263746;
        --slate: #526575;
        --teal: #557C78;
        --sand: #E9E4DA;
        --paper: #F5F6F4;
        --ink: #26333D;
        --muted: #71808A;
        --line: #DCE2E3;
    }
    .stApp { background: var(--paper); color: var(--ink); }
    [data-testid="stHeader"] { background: rgba(245,246,244,.92); }
    [data-testid="stSidebar"] { background: #EAEDEB; border-right: 1px solid var(--line); }
    [data-testid="stSidebar"] * { color: var(--ink); }
    .block-container { max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem; }
    h1, h2, h3 { color: var(--navy); font-weight: 650; letter-spacing: -.025em; }
    h1 { font-size: 2.25rem; }
    h2 { font-size: 1.55rem; }
    h3 { font-size: 1.15rem; }
    p, label, .stMarkdown { color: var(--ink); }
    [data-testid="stMetric"] {
        background: #FFFFFF; border: 1px solid var(--line);
        border-radius: 12px; padding: 16px 18px;
        box-shadow: 0 2px 8px rgba(38,55,70,.035);
    }
    [data-testid="stMetricLabel"] { color: var(--muted); font-size: .82rem; }
    [data-testid="stMetricValue"] { color: var(--navy); font-size: 1.65rem; font-weight: 700; }
    [data-testid="stMetricDelta"] { font-size: .78rem; }
    div[data-testid="stTabs"] button {
        color: var(--slate); font-weight: 600; padding: .7rem 1rem;
    }
    div[data-testid="stTabs"] button[aria-selected="true"] {
        color: var(--navy); border-bottom-color: var(--teal);
    }
    div[data-testid="stForm"] {
        background: #FFFFFF; border: 1px solid var(--line);
        border-radius: 14px; padding: 1.2rem;
    }
    div[data-testid="stExpander"] {
        background: #FFFFFF; border: 1px solid var(--line); border-radius: 10px;
    }
    .stButton > button, .stFormSubmitButton > button {
        background: var(--navy); color: #FFFFFF; border: 1px solid var(--navy);
        border-radius: 8px; font-weight: 600; min-height: 2.6rem;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover {
        background: var(--teal); color: #FFFFFF; border-color: var(--teal);
    }
    div[data-baseweb="input"] input, div[data-baseweb="select"] > div {
        background: #FFFFFF; border-color: var(--line); border-radius: 8px;
    }
    [data-testid="stDataFrame"], [data-testid="stTable"] {
        border: 1px solid var(--line); border-radius: 10px; overflow: hidden;
    }
    hr { border-color: var(--line); }
    .eyebrow { color: var(--teal); font-size: .76rem; font-weight: 750;
               letter-spacing: .12em; text-transform: uppercase; }
    .hero {
        background: linear-gradient(115deg, #263746 0%, #405A68 68%, #557C78 100%);
        border-radius: 16px; padding: 1.5rem 1.8rem; color: #FFFFFF;
        margin-bottom: 1.25rem;
    }
    .hero h1, .hero p, .hero span { color: #FFFFFF !important; }
    .hero p { opacity: .84; margin-bottom: 0; }
    .formula-card {
        background: #E9EFED; border-left: 4px solid #557C78;
        padding: 1rem 1.2rem; border-radius: 8px; color: #263746;
    }
    .small-note { color: #71808A; font-size: .85rem; }
</style>
""", unsafe_allow_html=True)

# ============ PERSISTENCIA CSV ============
def cargar_datos() -> pd.DataFrame:
    if ARCHIVO.exists():
        try:
            df = pd.read_csv(ARCHIVO, parse_dates=["fecha"])
            if "fecha" in df.columns:
                df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
            return df
        except Exception as e:
            st.error(f"No se pudo leer {ARCHIVO}: {e}. Se trabaja con datos vacíos.")
    return pd.DataFrame(columns=["fecha", "peso_kg", "kcal_ingeridas"])

def guardar_datos(df: pd.DataFrame):
    df = df.sort_values("fecha").drop_duplicates(subset=["fecha"], keep="last")
    df.to_csv(ARCHIVO, index=False)

# ============ PERSISTENCIA CONFIG ============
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

# ============ ECUACIÓN DE MANTENIMIENTO ============
FACTORES_ACTIVIDAD = {
    "Sedentaria (1.20)": 1.20,
    "Ligera (1.375)": 1.375,
    "Moderada (1.55)": 1.55,
    "Alta (1.725)": 1.725,
    "Muy alta (1.90)": 1.90,
}

def calcular_mantenimiento(edad, sexo, altura_cm, peso_kg, actividad):
    # Mifflin-St Jeor: estima metabolismo basal (kcal/día).
    ajuste = 5 if sexo == "Hombre" else -161
    tmb = (10 * peso_kg) + (6.25 * altura_cm) - (5 * edad) + ajuste
    factor = FACTORES_ACTIVIDAD[actividad]
    return tmb, tmb * factor

# ============ CARGA ============
df = cargar_datos()
cfg = cargar_config()

# ============ SIDEBAR ============
with st.sidebar:
    st.markdown("## Configuración")
    st.caption("Perfil energético y objetivos")

    with st.expander("Datos para calcular mantenimiento", expanded=True):
        edad = st.number_input("Edad (años)", min_value=15, max_value=100,
                               value=int(cfg["edad"]), step=1)
        sexo = st.selectbox("Sexo usado por la ecuación",
                            ["Hombre", "Mujer"],
                            index=["Hombre", "Mujer"].index(cfg["sexo"]))
        altura_cm = st.number_input("Estatura (cm)", min_value=120.0, max_value=230.0,
                                    value=float(cfg["altura_cm"]), step=0.5)
        peso_actual = st.number_input("Peso actual (kg)", min_value=30.0, max_value=250.0,
                                      value=float(cfg["peso_actual"]), step=0.1, format="%.1f")
        actividad = st.selectbox(
            "Nivel de actividad",
            list(FACTORES_ACTIVIDAD.keys()),
            index=list(FACTORES_ACTIVIDAD).index(cfg["actividad"]),
            help="Incluye el movimiento diario y el entrenamiento. Elige el nivel que mejor represente tu semana habitual."
        )

    tmb_calculada, mantenimiento_calculado = calcular_mantenimiento(
        edad, sexo, altura_cm, peso_actual, actividad
    )
    usar_manual = st.toggle("Usar mantenimiento manual", value=bool(cfg["usar_manual"]))
    if usar_manual:
        mantenimiento = st.number_input(
            "Mantenimiento manual (kcal/día)", min_value=1000, max_value=5000,
            step=25, value=int(cfg["mantenimiento"])
        )
    else:
        mantenimiento = int(round(mantenimiento_calculado / 10) * 10)
        st.metric("Mantenimiento calculado", f"{mantenimiento:,} kcal/día")
        st.caption(f"Metabolismo basal: {tmb_calculada:,.0f} kcal/día · Factor: {FACTORES_ACTIVIDAD[actividad]:.3f}")

    meta_diaria = st.number_input(
        "Meta diaria (kcal)", min_value=800, max_value=5000, step=25,
        value=int(cfg["meta_diaria"])
    )
    peso_meta = st.number_input(
        "Peso objetivo (kg)", min_value=30.0, max_value=250.0,
        step=0.1, format="%.1f", value=float(cfg["peso_meta"])
    )

    nueva_cfg = {
        "mantenimiento": int(mantenimiento), "meta_diaria": int(meta_diaria),
        "peso_meta": float(peso_meta), "edad": int(edad), "sexo": sexo,
        "altura_cm": float(altura_cm), "peso_actual": float(peso_actual),
        "actividad": actividad, "usar_manual": bool(usar_manual)
    }
    if any(nueva_cfg.get(k) != cfg.get(k) for k in nueva_cfg):
        guardar_config(nueva_cfg)
        cfg = nueva_cfg

    st.caption(f"Déficit configurado: {mantenimiento - meta_diaria:,} kcal/día.")
    st.divider()
    st.markdown("### Periodo de análisis")
    desde_def = min(max(HOY - timedelta(days=1), FECHA_INICIO), FECHA_FIN)
    desde = st.date_input("Desde", value=desde_def,
                          min_value=FECHA_INICIO, max_value=FECHA_FIN, key="desde")
    hasta = st.date_input("Hasta", value=min(HOY, FECHA_FIN),
                          min_value=FECHA_INICIO, max_value=FECHA_FIN, key="hasta")

    st.divider()
    with st.expander("Eliminar registro"):
        if len(df) > 0:
            fechas = sorted(df["fecha"].unique(), reverse=True)
            f_borrar = st.selectbox("Fecha", fechas,
                                    format_func=lambda d: d.strftime("%d/%m/%Y"))
            if st.button("Eliminar registro", use_container_width=True):
                df = df[df["fecha"] != f_borrar]
                guardar_datos(df)
                st.success("Registro eliminado.")
                st.rerun()
        else:
            st.write("No hay registros.")

# ============ AVISO DE PERIODO ============
if HOY > FECHA_FIN:
    st.warning(
        f"El periodo cerró el {FECHA_FIN.strftime('%d/%m/%Y')}. "
        f"Ajustá FECHA_FIN en el código para empezar un nuevo periodo."
    )

# ============ VISTA FILTRADA ============
vista = df[(df["fecha"] >= desde) & (df["fecha"] <= hasta)].sort_values("fecha")

# ============ CÁLCULOS GLOBALES ============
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

# ============ HEADER ============
st.markdown(
    f"<div class='hero'><div class='eyebrow'>Panel personal · seguimiento energético</div>"
    f"<h1>Control de progreso</h1>"
    f"<p>Periodo {FECHA_INICIO.strftime('%d/%m/%Y')} — {FECHA_FIN.strftime('%d/%m/%Y')} "
    f"&nbsp; | &nbsp; Mantenimiento {mantenimiento:,} kcal/día "
    f"&nbsp; | &nbsp; Objetivo {meta_diaria:,} kcal/día</p></div>",
    unsafe_allow_html=True
)

# ============ TABS ============
tabs = st.tabs([
    "Registrar", "Resumen", "Proyección",
    "Mantenimiento real", "Evolución", "Detalle",
])

# --- TAB 0: Registrar ---
with tabs[0]:
    st.subheader("Nuevo registro")
    with st.form("registro", clear_on_submit=False):
        c1, c2, c3 = st.columns(3)
        with c1:
            valor_inicial = min(HOY, FECHA_FIN)
            f = st.date_input("Fecha", value=valor_inicial,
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
        st.success(f"Registro guardado — {f.strftime('%d/%m/%Y')} · {peso} kg · {kcal} kcal")
        st.rerun()

# --- TAB 1: Resumen ---
with tabs[1]:
    st.subheader("Resumen del rango")
    if hay_datos:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Días registrados", f"{dias}")
        m2.metric("Peso último registro", f"{peso_fin:.1f} kg",
                  f"{perdida_real:+.1f} kg desde inicio del rango")
        m3.metric("Pérdida teórica esperada", f"{perdida_teorica_kg:.2f} kg",
                  f"déficit {deficit_diario} kcal/día")
        m4.metric("Adherencia a la meta", f"{adherencia:.0f} %",
                  f"{dias_en_meta}/{dias} días")

        st.markdown("")
        n1, n2, n3, n4 = st.columns(4)
        n1.metric("Peso inicial del rango", f"{peso_ini:.1f} kg")
        n2.metric("Ingesta promedio", f"{promedio_kcal:.0f} kcal",
                  f"déficit medio {promedio_deficit:.0f} kcal/día")
        n3.metric("Desvío vs teoría", f"{diff_vs_teorica:+.2f} kg", "real − teórica")
        prox = FECHA_FIN - vista.iloc[-1]["fecha"]
        n4.metric("Días hasta cierre", f"{prox.days}")

        # Barra de progreso hacia peso meta (usando historial completo)
        st.divider()
        st.markdown("#### Progreso hacia peso meta")
        df_ord = df.sort_values("fecha")
        peso_hist_ini = df_ord.iloc[0]["peso_kg"]
        peso_hist_act = df_ord.iloc[-1]["peso_kg"]

        if peso_hist_ini <= peso_meta:
            st.caption(
                f"Tu peso inicial ({peso_hist_ini:.1f} kg) ya estaba en o bajo "
                f"la meta de {peso_meta:.1f} kg."
            )
        else:
            total_por_perder = peso_hist_ini - peso_meta
            perdido = peso_hist_ini - peso_hist_act
            avance = max(0.0, min(1.0, perdido / total_por_perder))
            st.progress(avance)
            st.caption(
                f"{avance*100:.1f} % completado  ·  "
                f"{perdido:.1f} kg perdidos de {total_por_perder:.1f} kg objetivo  ·  "
                f"faltan {max(0.0, peso_hist_act - peso_meta):.1f} kg"
            )

        st.divider()
        faltante = peso_fin - peso_meta
        if faltante > 0:
            st.caption(f"Faltante para llegar a {peso_meta:.1f} kg: {faltante:.1f} kg desde el último registro del rango.")
        else:
            st.caption(f"Peso meta de {peso_meta:.1f} kg alcanzado o superado.")

        st.caption(
            f"Fórmula aplicada: ({mantenimiento} − {meta_diaria}) × {dias} días ÷ "
            f"{KCAL_POR_KG_GRASA} kcal/kg ≈ {perdida_teorica_kg:.2f} kg de grasa teórica."
        )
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
        p2.metric("Pérdida proyectada restante", f"{perdida_proyectada:.2f} kg",
                  f"manteniendo {meta_diaria} kcal/día")
        p3.metric("Peso estimado al 10/12", f"{peso_proyectado:.1f} kg",
                  f"{peso_proyectado - ultimo['peso_kg']:+.1f} kg desde hoy")

        if dias_restantes > 0:
            ritmo_actual = perdida_real / dias if dias > 0 else 0
            st.caption(
                f"Ritmo observado en el rango: {ritmo_actual*7:+.2f} kg/semana  ·  "
                f"Ritmo teórico objetivo: {deficit_diario*7/KCAL_POR_KG_GRASA:+.2f} kg/semana"
            )

        st.divider()
        st.markdown("#### Peso meta vs. proyección según tu promedio real")

        deficit_real_medio = mantenimiento - promedio_kcal
        perdida_por_promedio = deficit_real_medio * dias_restantes / KCAL_POR_KG_GRASA
        peso_proy_promedio = ultimo["peso_kg"] - perdida_por_promedio
        perdida_por_meta = deficit_diario * dias_restantes / KCAL_POR_KG_GRASA
        peso_proy_meta = ultimo["peso_kg"] - perdida_por_meta

        g1, g2, g3, g4 = st.columns(4)
        g1.metric("Tu peso meta", f"{peso_meta:.1f} kg")
        g2.metric("Proyección según tu promedio",
                  f"{peso_proy_promedio:.1f} kg",
                  f"promedio {promedio_kcal:.0f} kcal/día")
        g3.metric("Proyección según meta diaria",
                  f"{peso_proy_meta:.1f} kg",
                  f"meta {meta_diaria} kcal/día")
        g4.metric("Brecha meta vs. promedio",
                  f"{peso_proy_promedio - peso_meta:+.1f} kg",
                  "positivo = aún por encima de meta",
                  delta_color="inverse")

        st.markdown("")
        tabla_comp = pd.DataFrame({
            "Escenario": ["Según tu promedio real", "Según meta diaria"],
            "Déficit diario (kcal)": [f"{deficit_real_medio:.0f}", f"{deficit_diario}"],
            "Días restantes": [dias_restantes, dias_restantes],
            "Pérdida estimada (kg)": [f"{perdida_por_promedio:.2f}", f"{perdida_por_meta:.2f}"],
            "Peso proyectado al 10/12 (kg)": [f"{peso_proy_promedio:.1f}", f"{peso_proy_meta:.1f}"],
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
                f"alcanzarías {peso_meta:.1f} kg alrededor del "
                f"{fecha_estimada.strftime('%d/%m/%Y')} "
                f"({int(dias_necesarios)} días desde el último registro)."
            )
        elif peso_proy_promedio <= peso_meta:
            st.caption(
                f"Con tu déficit medio actual ({deficit_real_medio:.0f} kcal/día) "
                f"llegarías a {peso_meta:.1f} kg antes del cierre del periodo."
            )
    else:
        st.info("Se necesitan al menos 2 registros en el rango para calcular una proyección.")

# --- TAB 3: Mantenimiento real ---
with tabs[3]:
    st.subheader("Calculadora de mantenimiento · Mifflin–St Jeor")
    st.markdown(
        f"<div class='formula-card'><b>Metabolismo basal estimado:</b> {tmb_calculada:,.0f} kcal/día"
        f"<br><b>Mantenimiento estimado (TDEE):</b> {mantenimiento_calculado:,.0f} kcal/día"
        f"<br><span class='small-note'>Ecuación: 10 × peso + 6.25 × estatura − 5 × edad + constante "
        f"(+5 hombre / −161 mujer). Después se multiplica por el factor de actividad.</span></div>",
        unsafe_allow_html=True
    )
    st.caption("Es una estimación inicial, no una medición directa. Contrástala con la tendencia de peso e ingesta durante varias semanas.")
    st.divider()
    st.subheader("Mantenimiento real estimado")
    st.caption(
        "Estimación de tu gasto energético diario real a partir de la evolución "
        "del peso y de la ingesta registrada. Sirve para validar o corregir el "
        "mantenimiento asumido en la barra lateral."
    )

    usar_todos = st.checkbox(
        "Usar todos los registros disponibles (no solo el rango filtrado)",
        value=False,
        help="Con pocos registros en el rango filtrado el estimador es ruidoso. "
             "Marcá esta opción para usar todo el historial."
    )

    fuente = df if usar_todos else vista
    df_w = fuente[["fecha", "peso_kg", "kcal_ingeridas"]].copy()
    df_w = df_w.sort_values("fecha").reset_index(drop=True)
    n_records = len(df_w)
    n_dias_unicos = df_w["fecha"].nunique() if n_records > 0 else 0

    if n_records < 5 or n_dias_unicos < 3:
        st.warning(
            f"Se necesitan al menos 5 registros en 3 días distintos para estimar. "
            f"Actual: {n_records} registros, {n_dias_unicos} días distintos."
        )
    else:
        rango_dias = (df_w["fecha"].iloc[-1] - df_w["fecha"].iloc[0]).days

        if rango_dias < 5:
            st.warning(
                f"El rango entre el primer y último registro es de {rango_dias} días. "
                f"Con menos de 5 días la estimación no es confiable."
            )
        else:
            x = np.array(
                [(d - df_w["fecha"].iloc[0]).days for d in df_w["fecha"]],
                dtype=float,
            )
            y = df_w["peso_kg"].values.astype(float)
            avg_kcal = df_w["kcal_ingeridas"].mean()

            slope, intercept = np.polyfit(x, y, 1)
            mantenimiento_est = avg_kcal - slope * KCAL_POR_KG_GRASA

            peso_i = df_w["peso_kg"].iloc[0]
            peso_f = df_w["peso_kg"].iloc[-1]
            deficit_simple_diario = (peso_i - peso_f) * KCAL_POR_KG_GRASA / rango_dias
            mantenimiento_simple = avg_kcal + deficit_simple_diario

            y_pred = slope * x + intercept
            ss_res = float(np.sum((y - y_pred) ** 2))
            ss_tot = float(np.sum((y - y.mean()) ** 2))
            r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0

            # Confianza: exige volumen mínimo de datos además del R²
            if n_records < 5 or n_dias_unicos < 3:
                confianza = "Insuficiente"
            elif r2 >= 0.5 and rango_dias >= 21 and n_records >= 10:
                confianza = "Alta"
            elif r2 >= 0.3 and rango_dias >= 14 and n_records >= 7:
                confianza = "Media"
            else:
                confianza = "Baja"

            c1, c2, c3 = st.columns(3)
            c1.metric("Mantenimiento asumido", f"{mantenimiento} kcal",
                      "referencia actual")
            c2.metric("Estimado por regresión", f"{mantenimiento_est:.0f} kcal",
                      f"{mantenimiento_est - mantenimiento:+.0f} vs. asumido")
            c3.metric("Estimado simple (inicio-fin)", f"{mantenimiento_simple:.0f} kcal",
                      f"{mantenimiento_simple - mantenimiento:+.0f} vs. asumido")

            st.markdown("")
            d1, d2, d3, d4 = st.columns(4)
            d1.metric("Días del rango", f"{rango_dias}")
            d2.metric("Registros", f"{n_records}")
            d3.metric("Ingesta promedio", f"{avg_kcal:.0f} kcal")
            d4.metric("Confianza", confianza, f"R² = {r2:.2f}")

            st.markdown("#### Tendencia observada")
            t1, t2, t3 = st.columns(3)
            t1.metric("Pendiente", f"{slope:+.3f} kg/día",
                      f"{slope*7:+.2f} kg/semana")
            t2.metric("Cambio total en el rango", f"{peso_f - peso_i:+.2f} kg")
            fluctuacion = df_w["peso_kg"].diff().std()
            t3.metric("Variación típica entre registros",
                      f"{fluctuacion:.2f} kg" if pd.notna(fluctuacion) else "—",
                      "ruido día a día")

            st.markdown("#### Peso real vs. tendencia ajustada")
            chart_reg = df_w.set_index("fecha")[["peso_kg"]].copy()
            chart_reg["tendencia"] = y_pred
            st.line_chart(chart_reg)

            st.caption(
                f"Cálculo por regresión lineal: mantenimiento = ingesta promedio − "
                f"(pendiente × {KCAL_POR_KG_GRASA}). Con pendiente {slope:+.3f} kg/día "
                f"e ingesta media {avg_kcal:.0f} kcal/día → "
                f"{avg_kcal:.0f} − ({slope:+.3f} × {KCAL_POR_KG_GRASA}) ≈ "
                f"{mantenimiento_est:.0f} kcal/día."
            )

            deficit_est = mantenimiento_est - meta_diaria
            if deficit_est < 150:
                st.info(
                    f"Tu meta de {meta_diaria} kcal implica un déficit de apenas "
                    f"{deficit_est:.0f} kcal/día según tu mantenimiento estimado. "
                    f"Considerá revisar la meta o asumir una pérdida más lenta."
                )
            elif deficit_est > 1000:
                st.info(
                    f"Tu meta de {meta_diaria} kcal implica un déficit de "
                    f"{deficit_est:.0f} kcal/día según tu mantenimiento estimado. "
                    f"Puede ser difícil de sostener en el tiempo."
                )

            if confianza == "Baja":
                st.warning(
                    f"La confianza es baja (R² = {r2:.2f}, {rango_dias} días, "
                    f"{n_records} registros). Acumulá más registros con ingesta "
                    f"estable por 2–3 semanas para mejorar la estimación."
                )

            st.caption(
                "Nota: la estimación asume que el cambio de peso es "
                "predominantemente grasa. Variaciones por agua, glucógeno o "
                "digestión pueden desviar el resultado. Si tu mantenimiento "
                "estimado difiere mucho del asumido, actualizalo en la barra lateral."
            )

# --- TAB 4: Evolución ---
with tabs[4]:
    st.subheader("Evolución")
    if hay_datos:
        st.markdown("**Peso en ayunas (kg) con línea de meta**")
        chart_peso = vista.set_index("fecha")[["peso_kg"]].copy()
        chart_peso["meta"] = peso_meta
        st.line_chart(chart_peso)

        st.markdown("**Ingesta diaria vs meta**")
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
            "fecha": "Fecha",
            "peso_kg": "Peso (kg)",
            "kcal_ingeridas": "Ingesta (kcal)",
            "deficit": "Déficit (kcal)",
            "en_meta": "En meta",
        })
        st.dataframe(tabla, use_container_width=True, hide_index=True)
    else:
        st.info("Sin datos en el rango seleccionado.")