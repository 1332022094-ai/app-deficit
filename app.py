import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ARCHIVO = Path("progreso.csv")
CONFIG_FILE = Path("config.json")
KCAL_POR_KG_GRASA = 7700

ACTIVIDAD_FACTORES = {
    "Sedentario · poco o nada": 1.2,
    "Ligero · 1 a 3 días por semana": 1.375,
    "Moderado · 3 a 5 días por semana": 1.55,
    "Activo · 6 a 7 días por semana": 1.725,
    "Muy activo · trabajo físico y ejercicio": 1.9,
}

LEGACY_ACTIVIDAD = {
    "Sedentario (poco o nada)": "Sedentario · poco o nada",
    "Ligero (1-3 días/semana)": "Ligero · 1 a 3 días por semana",
    "Moderado (3-5 días/semana)": "Moderado · 3 a 5 días por semana",
    "Activo (6-7 días/semana)": "Activo · 6 a 7 días por semana",
    "Muy activo (trabajo físico + ejercicio)": "Muy activo · trabajo físico y ejercicio",
}

CONFIG_DEFAULT = {
    "mantenimiento": 2200,
    "meta_diaria": 1300,
    "peso_meta": 80.0,
    "sexo": "Masculino",
    "edad": 30,
    "altura_cm": 175.0,
    "actividad": "Moderado · 3 a 5 días por semana",
}

st.set_page_config(
    page_title="Control de Progreso",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --carbon: #111827;
        --slate: #1f2937;
        --emerald: #14533c;
        --emerald-soft: #1b6b4e;
        --mint-muted: #9ec5b5;
        --bg: #f4f6f8;
        --surface: #ffffff;
        --text: #1f2937;
        --muted: #64748b;
        --border: #dde2e8;
    }

    .stApp {
        background-color: var(--bg);
        color: var(--text);
    }

    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        max-width: 1280px;
    }

    h1, h2, h3, h4 {
        color: var(--carbon) !important;
        font-weight: 600 !important;
        letter-spacing: -0.015em;
    }

    h3 {
        margin-top: 1.25rem !important;
        font-size: 1.15rem !important;
    }

    [data-testid="stCaptionContainer"], .stCaption, small {
        color: var(--muted) !important;
    }

    /* Menú superior minimalista */
    [data-testid="stMain"] div[data-testid="stRadio"] > div[role="radiogroup"] {
        display: flex;
        flex-direction: row;
        flex-wrap: wrap;
        gap: 1.75rem;
        border-bottom: 1px solid var(--border);
        padding-bottom: 0;
        margin-bottom: 1.4rem;
        background: transparent;
    }

    [data-testid="stMain"] div[data-testid="stRadio"] > div[role="radiogroup"] > label {
        background: transparent !important;
        border: none !important;
        border-bottom: 2px solid transparent !important;
        border-radius: 0 !important;
        padding: 0.55rem 0.1rem !important;
        margin: 0 !important;
        cursor: pointer;
    }

    [data-testid="stMain"] div[data-testid="stRadio"] > div[role="radiogroup"] > label > div:first-child {
        display: none !important;
    }

    [data-testid="stMain"] div[data-testid="stRadio"] > div[role="radiogroup"] > label p {
        color: var(--muted) !important;
        font-size: 0.9rem !important;
        font-weight: 500 !important;
    }

    [data-testid="stMain"] div[data-testid="stRadio"] > div[role="radiogroup"] > label:hover p {
        color: var(--carbon) !important;
    }

    [data-testid="stMain"] div[data-testid="stRadio"] > div[role="radiogroup"] > label:has(input:checked),
    [data-testid="stMain"] div[data-testid="stRadio"] > div[role="radiogroup"] > label:has([aria-checked="true"]) {
        border-bottom: 2px solid var(--emerald) !important;
    }

    [data-testid="stMain"] div[data-testid="stRadio"] > div[role="radiogroup"] > label:has(input:checked) p,
    [data-testid="stMain"] div[data-testid="stRadio"] > div[role="radiogroup"] > label:has([aria-checked="true"]) p {
        color: var(--carbon) !important;
        font-weight: 600 !important;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: var(--surface);
        border-right: 1px solid var(--border);
    }

    [data-testid="stSidebar"] h3 {
        font-size: 0.74rem !important;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--muted) !important;
        margin-top: 0.4rem !important;
    }

    /* Tarjetas métricas */
    [data-testid="stMetric"],
    [data-testid="metric-container"] {
        background-color: var(--surface);
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 0.95rem 1.15rem;
        box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
    }

    [data-testid="stMetricValue"] {
        color: var(--carbon) !important;
        font-size: 1.45rem !important;
        font-weight: 600 !important;
    }

    [data-testid="stMetricLabel"] {
        color: var(--muted) !important;
        font-size: 0.74rem !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        font-weight: 600 !important;
    }

    /* Botones y controles */
    .stButton > button, .stFormSubmitButton > button {
        background-color: var(--carbon);
        color: #ffffff;
        border: 1px solid var(--carbon);
        border-radius: 6px;
        font-weight: 500;
        padding: 0.48rem 1.25rem;
    }

    .stButton > button:hover, .stFormSubmitButton > button:hover {
        background-color: var(--emerald);
        border-color: var(--emerald);
        color: #ffffff;
    }

    .stProgress > div > div > div > div,
    [data-testid="stProgressBar"] > div > div,
    .stProgress div[role="progressbar"] > div {
        background-color: var(--emerald) !important;
    }

    hr {
        border-color: var(--border) !important;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid var(--border);
        border-radius: 8px;
        overflow: hidden;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def cargar_datos() -> pd.DataFrame:
    columnas = ["fecha", "peso_kg", "kcal_ingeridas"]
    if ARCHIVO.exists():
        try:
            df = pd.read_csv(ARCHIVO)
            if set(columnas).issubset(df.columns):
                df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
                return df[columnas]
        except Exception as exc:
            st.error(f"Error al leer {ARCHIVO}: {exc}")
    return pd.DataFrame(columns=columnas)


def guardar_datos(df: pd.DataFrame) -> None:
    df = df.sort_values("fecha").drop_duplicates(subset=["fecha"], keep="last")
    df.to_csv(ARCHIVO, index=False)


def cargar_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as fh:
                cfg = {**CONFIG_DEFAULT, **json.load(fh)}
            if cfg.get("actividad") in LEGACY_ACTIVIDAD:
                cfg["actividad"] = LEGACY_ACTIVIDAD[cfg["actividad"]]
            return cfg
        except Exception:
            return dict(CONFIG_DEFAULT)
    return dict(CONFIG_DEFAULT)


def guardar_config(cfg: dict) -> None:
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2, ensure_ascii=False)
    except Exception as exc:
        st.warning(f"No se pudo guardar la configuración: {exc}")


hoy = date.today()
fecha_inicio = date(hoy.year, 1, 1)
fecha_fin = date(hoy.year, 12, 10)

df = cargar_datos()
cfg = cargar_config()

with st.sidebar:
    st.markdown("### Parámetros")

    mantenimiento = st.number_input(
        "Mantenimiento asumido en kcal/día",
        min_value=1000,
        max_value=5000,
        step=50,
        value=int(cfg["mantenimiento"]),
        key="sb_mant",
    )
    meta_diaria = st.number_input(
        "Meta diaria en kcal/día",
        min_value=800,
        max_value=5000,
        step=50,
        value=int(cfg["meta_diaria"]),
        key="sb_meta",
    )
    peso_meta = st.number_input(
        "Peso meta en kg",
        min_value=30.0,
        max_value=250.0,
        step=0.1,
        format="%.1f",
        value=float(cfg["peso_meta"]),
        key="sb_peso_meta",
    )

    cambios_sb = {}
    if mantenimiento != cfg["mantenimiento"]:
        cambios_sb["mantenimiento"] = mantenimiento
    if meta_diaria != cfg["meta_diaria"]:
        cambios_sb["meta_diaria"] = meta_diaria
    if abs(peso_meta - cfg["peso_meta"]) > 1e-9:
        cambios_sb["peso_meta"] = peso_meta
    if cambios_sb:
        cfg.update(cambios_sb)
        guardar_config(cfg)

    st.caption(f"Déficit objetivo: {mantenimiento - meta_diaria} kcal/día")

    st.divider()
    st.markdown("### Rango de consulta")
    desde_def = min(max(hoy - timedelta(days=14), fecha_inicio), fecha_fin)
    desde = st.date_input(
        "Desde",
        value=desde_def,
        min_value=fecha_inicio,
        max_value=fecha_fin,
        key="desde",
    )
    hasta = st.date_input(
        "Hasta",
        value=min(hoy, fecha_fin),
        min_value=fecha_inicio,
        max_value=fecha_fin,
        key="hasta",
    )

    st.divider()
    with st.expander("Eliminar registro"):
        if len(df) > 0:
            fechas = sorted(df["fecha"].unique(), reverse=True)
            f_borrar = st.selectbox(
                "Fecha",
                fechas,
                format_func=lambda d: d.strftime("%d/%m/%Y"),
            )
            if st.button("Confirmar eliminación", use_container_width=True):
                df = df[df["fecha"] != f_borrar]
                guardar_datos(df)
                st.success("Registro eliminado.")
                st.rerun()
        else:
            st.caption("Sin registros guardados.")

if hoy > fecha_fin:
    st.warning(
        f"El periodo cerró el {fecha_fin.strftime('%d/%m/%Y')}. "
        f"Actualizá la fecha de cierre para iniciar un nuevo ciclo."
    )

if desde > hasta:
    st.error("La fecha inicial no puede ser posterior a la fecha final.")
    vista = df.iloc[0:0]
else:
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

st.markdown(
    f"""
    <div style="
        background: linear-gradient(120deg, #111827 0%, #1f2937 65%, #14533c 100%);
        padding: 1.45rem 1.85rem;
        border-radius: 10px;
        margin-bottom: 1.1rem;
        border-left: 4px solid #1b6b4e;
    ">
        <h1 style="color:#ffffff !important; margin:0; font-size:1.6rem; font-weight:600;">
            Control de Progreso
        </h1>
        <p style="color:#cbd5e1; margin:0.4rem 0 0 0; font-size:0.84rem;">
            Periodo {fecha_inicio.strftime('%d/%m/%Y')} al {fecha_fin.strftime('%d/%m/%Y')}
            &nbsp;·&nbsp; Mantenimiento {mantenimiento} kcal
            &nbsp;·&nbsp; Meta {meta_diaria} kcal
            &nbsp;·&nbsp; Déficit {deficit_diario} kcal/día
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

secciones = [
    "Registrar",
    "Resumen",
    "Proyección",
    "Mantenimiento real",
    "Evolución",
    "Detalle",
]
seccion = st.radio(
    "Navegación",
    secciones,
    horizontal=True,
    label_visibility="collapsed",
    key="nav_principal",
)

if seccion == "Registrar":
    st.subheader("Nuevo registro")
    with st.form("registro", clear_on_submit=False):
        c1, c2, c3 = st.columns(3)
        with c1:
            valor_inicial = min(hoy, fecha_fin)
            f = st.date_input(
                "Fecha",
                value=valor_inicial,
                min_value=fecha_inicio,
                max_value=fecha_fin,
            )
        with c2:
            peso = st.number_input(
                "Peso en ayunas en kg",
                min_value=30.0,
                max_value=250.0,
                step=0.1,
                format="%.1f",
            )
        with c3:
            kcal = st.number_input(
                "Ingesta del día en kcal",
                min_value=0,
                max_value=10000,
                step=50,
                value=meta_diaria,
            )
        enviado = st.form_submit_button("Guardar registro")

    if enviado:
        nuevo = pd.DataFrame([{"fecha": f, "peso_kg": peso, "kcal_ingeridas": kcal}])
        df = pd.concat([df, nuevo], ignore_index=True)
        guardar_datos(df)
        st.success(f"Guardado: {f.strftime('%d/%m/%Y')} · {peso:.1f} kg · {kcal} kcal")
        st.rerun()

elif seccion == "Resumen":
    st.subheader("Resumen del rango")
    if hay_datos:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Días registrados", f"{dias}")
        m2.metric(
            "Último peso",
            f"{peso_fin:.1f} kg",
            f"{perdida_real:+.1f} kg en el rango",
        )
        m3.metric(
            "Pérdida teórica",
            f"{perdida_teorica_kg:.2f} kg",
            f"déficit {deficit_diario} kcal/día",
        )
        m4.metric(
            "Adherencia",
            f"{adherencia:.0f} %",
            f"{dias_en_meta} de {dias} días",
        )

        st.markdown("")
        n1, n2, n3, n4 = st.columns(4)
        n1.metric("Peso inicial del rango", f"{peso_ini:.1f} kg")
        n2.metric(
            "Ingesta promedio",
            f"{promedio_kcal:.0f} kcal",
            f"déficit medio {promedio_deficit:.0f} kcal/día",
        )
        n3.metric("Desvío frente a teoría", f"{diff_vs_teorica:+.2f} kg", "real menos teórica")
        prox = fecha_fin - vista.iloc[-1]["fecha"]
        n4.metric("Días hasta cierre", f"{max(0, prox.days)}")

        st.divider()
        st.markdown("#### Avance hacia peso meta")
        df_ord = df.sort_values("fecha")
        peso_hist_ini = df_ord.iloc[0]["peso_kg"]
        peso_hist_act = df_ord.iloc[-1]["peso_kg"]

        if peso_hist_ini <= peso_meta:
            st.caption(
                f"El peso inicial de {peso_hist_ini:.1f} kg ya se ubicaba en o por debajo "
                f"de la meta de {peso_meta:.1f} kg."
            )
        else:
            total_por_perder = peso_hist_ini - peso_meta
            perdido = peso_hist_ini - peso_hist_act
            avance = max(0.0, min(1.0, perdido / total_por_perder))
            st.progress(avance)
            st.caption(
                f"{avance * 100:.1f} % completado · "
                f"{perdido:.1f} kg reducidos de {total_por_perder:.1f} kg objetivo · "
                f"restan {max(0.0, peso_hist_act - peso_meta):.1f} kg"
            )

        faltante = peso_fin - peso_meta
        if faltante > 0:
            st.caption(
                f"Distancia a la meta desde el último registro del rango: {faltante:.1f} kg."
            )
        else:
            st.caption(f"Meta de {peso_meta:.1f} kg alcanzada.")
    else:
        st.info("Sin registros en el rango seleccionado.")

elif seccion == "Proyección":
    st.subheader("Proyección al cierre")
    if len(vista) >= 2:
        ultimo = vista.iloc[-1]
        dias_restantes = max(0, (fecha_fin - ultimo["fecha"]).days)
        perdida_proyectada = deficit_diario * dias_restantes / KCAL_POR_KG_GRASA
        peso_proyectado = ultimo["peso_kg"] - perdida_proyectada
        fecha_cierre_corta = fecha_fin.strftime("%d/%m")

        p1, p2, p3 = st.columns(3)
        p1.metric("Días restantes", f"{dias_restantes}")
        p2.metric(
            "Pérdida proyectada restante",
            f"{perdida_proyectada:.2f} kg",
            f"a {meta_diaria} kcal/día",
        )
        p3.metric(
            f"Peso estimado al {fecha_cierre_corta}",
            f"{peso_proyectado:.1f} kg",
            f"{peso_proyectado - ultimo['peso_kg']:+.1f} kg desde último registro",
        )

        dias_calendario = max(1, (vista.iloc[-1]["fecha"] - vista.iloc[0]["fecha"]).days)
        ritmo_semanal = perdida_real / dias_calendario * 7
        ritmo_objetivo = deficit_diario * 7 / KCAL_POR_KG_GRASA
        st.caption(
            f"Ritmo semanal observado: {ritmo_semanal:+.2f} kg · "
            f"Ritmo semanal objetivo: {ritmo_objetivo:+.2f} kg"
        )

        st.divider()
        st.markdown("#### Comparativa de escenarios")

        deficit_real_medio = mantenimiento - promedio_kcal
        perdida_por_promedio = deficit_real_medio * dias_restantes / KCAL_POR_KG_GRASA
        peso_proy_promedio = ultimo["peso_kg"] - perdida_por_promedio
        perdida_por_meta = deficit_diario * dias_restantes / KCAL_POR_KG_GRASA
        peso_proy_meta = ultimo["peso_kg"] - perdida_por_meta

        g1, g2, g3, g4 = st.columns(4)
        g1.metric("Peso meta", f"{peso_meta:.1f} kg")
        g2.metric(
            "Con promedio real",
            f"{peso_proy_promedio:.1f} kg",
            f"ingesta {promedio_kcal:.0f} kcal/día",
        )
        g3.metric(
            "Con meta diaria",
            f"{peso_proy_meta:.1f} kg",
            f"ingesta {meta_diaria} kcal/día",
        )
        g4.metric(
            "Brecha frente a meta",
            f"{peso_proy_promedio - peso_meta:+.1f} kg",
            "diferencia proyectada",
            delta_color="inverse",
        )

        st.markdown("")
        tabla_comp = pd.DataFrame(
            {
                "Escenario": ["Promedio real observado", "Meta diaria configurada"],
                "Déficit diario en kcal": [f"{deficit_real_medio:.0f}", f"{deficit_diario}"],
                "Días restantes": [dias_restantes, dias_restantes],
                "Pérdida estimada en kg": [
                    f"{perdida_por_promedio:.2f}",
                    f"{perdida_por_meta:.2f}",
                ],
                f"Peso al {fecha_cierre_corta} en kg": [
                    f"{peso_proy_promedio:.1f}",
                    f"{peso_proy_meta:.1f}",
                ],
                "Cumple meta": [
                    "Sí" if peso_proy_promedio <= peso_meta else "No",
                    "Sí" if peso_proy_meta <= peso_meta else "No",
                ],
            }
        )
        st.dataframe(tabla_comp, use_container_width=True, hide_index=True)

        if peso_proy_promedio > peso_meta and deficit_real_medio > 0:
            kg_faltantes = ultimo["peso_kg"] - peso_meta
            dias_necesarios = int(kg_faltantes * KCAL_POR_KG_GRASA / deficit_real_medio)
            fecha_estimada = ultimo["fecha"] + timedelta(days=dias_necesarios)
            st.caption(
                f"Al ritmo actual de {deficit_real_medio:.0f} kcal/día de déficit, "
                f"alcanzarías {peso_meta:.1f} kg alrededor del "
                f"{fecha_estimada.strftime('%d/%m/%Y')}."
            )
        elif peso_proy_promedio <= peso_meta:
            st.caption(
                f"Con el déficit medio actual de {deficit_real_medio:.0f} kcal/día, "
                f"alcanzarías {peso_meta:.1f} kg antes del cierre."
            )
    else:
        st.info("Se requieren al menos 2 registros en el rango para proyectar.")

elif seccion == "Mantenimiento real":
    st.subheader("Estimación de mantenimiento real")

    st.markdown("#### Perfil antropométrico")
    a1, a2, a3, a4 = st.columns(4)
    with a1:
        sexo = st.selectbox(
            "Sexo",
            ["Masculino", "Femenino"],
            index=0 if cfg["sexo"] == "Masculino" else 1,
            key="person_sexo",
        )
    with a2:
        edad = st.number_input(
            "Edad en años",
            min_value=15,
            max_value=100,
            value=int(cfg["edad"]),
            key="person_edad",
        )
    with a3:
        altura_cm = st.number_input(
            "Altura en cm",
            min_value=100.0,
            max_value=250.0,
            value=float(cfg["altura_cm"]),
            step=0.5,
            key="person_altura",
        )
    with a4:
        opciones_act = list(ACTIVIDAD_FACTORES.keys())
        idx_act = opciones_act.index(cfg["actividad"]) if cfg["actividad"] in opciones_act else 2
        actividad = st.selectbox(
            "Nivel de actividad",
            opciones_act,
            index=idx_act,
            key="person_actividad",
        )

    df_ord_full = df.sort_values("fecha")
    peso_reciente = (
        float(df_ord_full.iloc[-1]["peso_kg"])
        if len(df_ord_full) > 0
        else float(cfg["peso_meta"])
    )

    pc1, _ = st.columns([1, 2])
    with pc1:
        peso_bmr = st.number_input(
            "Peso de referencia en kg",
            min_value=30.0,
            max_value=250.0,
            step=0.1,
            format="%.1f",
            value=peso_reciente,
            key="person_peso_bmr",
            help="Toma el último peso registrado; podés modificarlo para simular otro escenario.",
        )

    cambios_ant = {}
    if sexo != cfg["sexo"]:
        cambios_ant["sexo"] = sexo
    if edad != cfg["edad"]:
        cambios_ant["edad"] = edad
    if abs(altura_cm - cfg["altura_cm"]) > 1e-9:
        cambios_ant["altura_cm"] = altura_cm
    if actividad != cfg["actividad"]:
        cambios_ant["actividad"] = actividad
    if cambios_ant:
        cfg.update(cambios_ant)
        guardar_config(cfg)

    if sexo == "Masculino":
        bmr = 10 * peso_bmr + 6.25 * altura_cm - 5 * edad + 5
    else:
        bmr = 10 * peso_bmr + 6.25 * altura_cm - 5 * edad - 161
    factor = ACTIVIDAD_FACTORES[actividad]
    tdee = bmr * factor

    st.markdown("#### Gasto energético teórico")
    t1, t2, t3 = st.columns(3)
    t1.metric("Metabolismo basal", f"{bmr:.0f} kcal", "ecuación Mifflin-St Jeor")
    t2.metric("Factor de actividad", f"× {factor:.3f}", actividad.split(" · ")[0])
    t3.metric("Gasto total estimado", f"{tdee:.0f} kcal", f"{tdee - mantenimiento:+.0f} vs asumido")

    usar_todos = st.checkbox(
        "Incluir todo el historial disponible para el cálculo estadístico",
        value=False,
    )
    fuente = df if usar_todos else vista
    df_w = fuente[["fecha", "peso_kg", "kcal_ingeridas"]].sort_values("fecha").reset_index(drop=True)
    n_records = len(df_w)
    n_dias_unicos = df_w["fecha"].nunique() if n_records > 0 else 0

    hay_suficiente = n_records >= 5 and n_dias_unicos >= 3
    mantenimiento_est = None
    mantenimiento_simple = None
    rango_dias = 0
    r2 = 0.0
    slope = 0.0
    avg_kcal = 0.0
    confianza = "Sin datos"

    if hay_suficiente:
        rango_dias = (df_w["fecha"].iloc[-1] - df_w["fecha"].iloc[0]).days
        if rango_dias >= 5:
            x = np.array([(d - df_w["fecha"].iloc[0]).days for d in df_w["fecha"]], dtype=float)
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

            if r2 >= 0.5 and rango_dias >= 21 and n_records >= 10:
                confianza = "Alta"
            elif r2 >= 0.3 and rango_dias >= 14 and n_records >= 7:
                confianza = "Media"
            else:
                confianza = "Baja"
        else:
            hay_suficiente = False

    st.divider()
    st.markdown("#### Comparación de métodos")

    filas = [
        {
            "Método": "Mifflin-St Jeor por actividad",
            "Valor en kcal/día": f"{tdee:.0f}",
            "Diferencia vs asumido": f"{tdee - mantenimiento:+.0f}",
            "Base": "Antropometría",
        },
        {
            "Método": "Regresión lineal sobre registros",
            "Valor en kcal/día": f"{mantenimiento_est:.0f}" if mantenimiento_est else "Sin datos",
            "Diferencia vs asumido": f"{mantenimiento_est - mantenimiento:+.0f}" if mantenimiento_est else "Sin datos",
            "Base": "Histórico",
        },
        {
            "Método": "Diferencia inicio y fin",
            "Valor en kcal/día": f"{mantenimiento_simple:.0f}" if mantenimiento_simple else "Sin datos",
            "Diferencia vs asumido": f"{mantenimiento_simple - mantenimiento:+.0f}" if mantenimiento_simple else "Sin datos",
            "Base": "Histórico",
        },
        {
            "Método": "Mantenimiento configurado",
            "Valor en kcal/día": f"{mantenimiento}",
            "Diferencia vs asumido": "0",
            "Base": "Referencia",
        },
    ]
    st.dataframe(pd.DataFrame(filas), use_container_width=True, hide_index=True)

    if mantenimiento_est and abs(mantenimiento_est - tdee) < 150:
        st.success("El gasto teórico y el estimado desde registros son consistentes.")
    elif mantenimiento_est and abs(mantenimiento_est - tdee) > 400:
        st.warning(
            f"Existe una brecha de {abs(mantenimiento_est - tdee):.0f} kcal/día entre el gasto teórico "
            f"y el estimado por registros. Revisá el registro de ingesta o el factor de actividad."
        )

    st.divider()
    st.markdown("#### Análisis estadístico de registros")

    if not hay_suficiente:
        st.warning(
            f"Se requieren al menos 5 registros distribuidos en 5 días calendario. "
            f"Actual: {n_records} registros en {n_dias_unicos} días."
        )
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Amplitud del rango", f"{rango_dias} días")
        c2.metric("Registros", f"{n_records}")
        c3.metric("Ingesta media", f"{avg_kcal:.0f} kcal")
        c4.metric("Fiabilidad", confianza, f"ajuste R² {r2:.2f}")

        st.markdown("")
        e1, e2, e3 = st.columns(3)
        e1.metric("Tendencia diaria", f"{slope:+.3f} kg/día", f"{slope * 7:+.2f} kg/semana")
        e2.metric(
            "Variación neta",
            f"{df_w['peso_kg'].iloc[-1] - df_w['peso_kg'].iloc[0]:+.2f} kg",
        )
        fluctuacion = df_w["peso_kg"].diff().std()
        e3.metric(
            "Volatilidad entre tomas",
            f"{fluctuacion:.2f} kg" if pd.notna(fluctuacion) else "Sin datos",
            "desviación diaria",
        )

        st.markdown("**Peso real y línea de tendencia**")
        chart_reg = df_w.set_index("fecha")[["peso_kg"]].copy()
        chart_reg["tendencia"] = y_pred
        st.line_chart(chart_reg, color=["#111827", "#14533c"])

        deficit_est = mantenimiento_est - meta_diaria
        if deficit_est < 150:
            st.info(
                f"Con el mantenimiento estimado, tu meta de {meta_diaria} kcal deja un déficit "
                f"reducido de {deficit_est:.0f} kcal/día."
            )
        elif deficit_est > 1000:
            st.info(
                f"Con el mantenimiento estimado, tu meta de {meta_diaria} kcal implica un déficit "
                f"exigente de {deficit_est:.0f} kcal/día."
            )

        if confianza == "Baja":
            st.warning(
                f"Fiabilidad baja con ajuste R² de {r2:.2f}. Acumulá al menos dos semanas "
                f"de registros consistentes para estabilizar la estimación."
            )

elif seccion == "Evolución":
    st.subheader("Evolución temporal")
    if hay_datos:
        st.markdown("**Peso en ayunas y línea objetivo**")
        chart_peso = vista.set_index("fecha")[["peso_kg"]].copy()
        chart_peso["meta"] = peso_meta
        st.line_chart(chart_peso, color=["#111827", "#14533c"])

        st.markdown("**Ingesta diaria frente a meta y mantenimiento**")
        chart_kcal = vista.set_index("fecha")[["kcal_ingeridas"]].copy()
        chart_kcal["meta"] = meta_diaria
        chart_kcal["mantenimiento"] = mantenimiento
        st.line_chart(chart_kcal, color=["#111827", "#14533c", "#991b1b"])
    else:
        st.info("Sin datos disponibles en el rango seleccionado.")

elif seccion == "Detalle":
    st.subheader("Bitácora de registros")
    if hay_datos:
        tabla = vista.copy()
        tabla["fecha"] = tabla["fecha"].apply(lambda d: d.strftime("%d/%m/%Y"))
        tabla["peso_kg"] = tabla["peso_kg"].round(1)
        tabla["kcal_ingeridas"] = tabla["kcal_ingeridas"].astype(int)
        tabla["deficit"] = mantenimiento - tabla["kcal_ingeridas"]
        tabla["en_meta"] = tabla["kcal_ingeridas"].apply(
            lambda v: "Sí" if v <= meta_diaria else "No"
        )
        tabla = tabla.rename(
            columns={
                "fecha": "Fecha",
                "peso_kg": "Peso en kg",
                "kcal_ingeridas": "Ingesta en kcal",
                "deficit": "Déficit en kcal",
                "en_meta": "Cumple meta",
            }
        )
        st.dataframe(tabla, use_container_width=True, hide_index=True)
    else:
        st.info("Sin registros en el rango seleccionado.")