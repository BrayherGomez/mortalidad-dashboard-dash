# app.py
# Dash app para Análisis de Mortalidad No Fetal 2019
# Usa los archivos: NoFetal2019.xlsx, Divipola.xlsx, CodigosDeMuerte.xlsx (en carpeta data/)
# Recomendado: tener style.css en assets/ (Dash lo carga automáticamente)

import os
import json 
from pathlib import Path

import pandas as pd
import numpy as np

from dash import Dash, html, dcc, dash_table
from dash.dependencies import Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px

# -------------------------
# Rutas y configuración
# -------------------------
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"

FN_NOFETAL = DATA_DIR / "NoFetal2019.xlsx"
FN_DIVIPOLA = DATA_DIR / "Divipola.xlsx"
FN_CODES = DATA_DIR / "CodigosDeMuerte.xlsx"
FN_GEOJSON = DATA_DIR / "colombia_departamentos.geojson"  # opcional para mapa

px.defaults.template = "plotly_white"
PAPER_BG = "#f8f9fa"
PLOT_BG = "#ffffff"

# -------------------------
# Cargar datos (seguro)
# -------------------------
def safe_read_excel(path):
    if path.exists():
        try:
            return pd.read_excel(path, engine="openpyxl")
        except Exception as e:
            print(f"Error leyendo {path.name}: {e}")
            return pd.DataFrame()
    else:
        print(f"No encontrado: {path}")
        return pd.DataFrame()

df_nofetal = safe_read_excel(FN_NOFETAL)
df_divipola = safe_read_excel(FN_DIVIPOLA)
df_codes = safe_read_excel(FN_CODES)

# Mostrar columnas (útil para debugging en consola)
print("=== Columnas detectadas ===")
print("NoFetal:", list(df_nofetal.columns))
print("Divipola:", list(df_divipola.columns))
print("CodigosDeMuerte:", list(df_codes.columns))

# -------------------------
# Normalizar nombres de columnas (sin cambiar el contenido)
# -------------------------
# Convertimos nombres a strings y quitamos espacios externos
df_nofetal.columns = [str(c).strip() for c in df_nofetal.columns]
df_divipola.columns = [str(c).strip() for c in df_divipola.columns]
df_codes.columns = [str(c).strip() for c in df_codes.columns]

# -------------------------
# Comprobaciones y renombrados útiles (según tus archivos)
# - NoFetal2019.xlsx tiene:
#   COD_DANE, COD_DEPARTAMENTO, COD_MUNICIPIO, ..., AÑO, MES, SEXO, GRUPO_EDAD1, COD_MUERTE
# - Divipola.xlsx tiene: COD_DANE, COD_DEPARTAMENTO, DEPARTAMENTO, COD_MUNICIPIO, MUNICIPIO
# - CodigosDeMuerte.xlsx en tu upload parece vacío o con 'Unnamed: 0'. Lo manejamos.
# -------------------------

# Forzar tipos string en claves para merge
for col in ["COD_DEPARTAMENTO", "COD_MUNICIPIO"]:
    if col in df_nofetal.columns:
        df_nofetal[col] = df_nofetal[col].astype(str).str.zfill(2).str.strip()
    if col in df_divipola.columns:
        df_divipola[col] = df_divipola[col].astype(str).str.zfill(2).str.strip()

# Algunos archivos usan COD_MPIO vs COD_MUNICIPIO; unificamos nombres si hace falta
# Normalizar claves en ambos dataframes usando los nombres detectados
# Encontrar column names aproximadas:
def find_col(df, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None

# Columnas posibles en tus archivos
NOFETAL_cod_depto = find_col(df_nofetal, ["COD_DEPARTAMENTO", "COD_DPTO", "COD_DEPTO", "COD_DANE"])
NOFETAL_cod_mpio  = find_col(df_nofetal, ["COD_MUNICIPIO", "COD_MPIO", "COD_MPIO_A", "COD_MUN"])
NOFETAL_sexo      = find_col(df_nofetal, ["SEXO"])
NOFETAL_mes       = find_col(df_nofetal, ["MES"])
NOFETAL_grupoedad = find_col(df_nofetal, ["GRUPO_EDAD1", "GRUPO_EDAD"])
NOFETAL_codmuerte = find_col(df_nofetal, ["COD_MUERTE", "COD_MUERTE", "COD_MUER"])

DIV_cod_depto = find_col(df_divipola, ["COD_DEPARTAMENTO", "COD_DEPTO", "COD_DANE"])
DIV_cod_mpio  = find_col(df_divipola, ["COD_MUNICIPIO", "COD_MPIO"])
DIV_depto     = find_col(df_divipola, ["DEPARTAMENTO", "NOMBRE_DEPARTAMENTO", "NOMBRE_DPT"])
DIV_mpio      = find_col(df_divipola, ["MUNICIPIO", "NOMBRE_MUNICIPIO"])

CODES_code_col = find_col(df_codes, ["CÓDIGO","CODIGO","Código","Código_CIE","Código_CIE10","Unnamed: 0"])
CODES_name_col = find_col(df_codes, ["NOMBRE","NOMBRE_CAUSA","DESCRIPCION","NOMBRE_CIE","Descripcion","Nombre"])

# Si no existen columnas esperadas, se deja el valor en None y manejaremos
print("\n=== Mapeos internos detectados ===")
print("NOFETAL_cod_depto:", NOFETAL_cod_depto)
print("NOFETAL_cod_mpio:", NOFETAL_cod_mpio)
print("NOFETAL_sexo:", NOFETAL_sexo)
print("NOFETAL_mes:", NOFETAL_mes)
print("NOFETAL_grupoedad:", NOFETAL_grupoedad)
print("NOFETAL_codmuerte:", NOFETAL_codmuerte)
print("DIV_cod_depto:", DIV_cod_depto)
print("DIV_cod_mpio:", DIV_cod_mpio)
print("DIV_depto:", DIV_depto)
print("DIV_mpio:", DIV_mpio)
print("CODES_code_col:", CODES_code_col)
print("CODES_name_col:", CODES_name_col)

# -------------------------
# Preparar dataframe principal
# -------------------------
df = df_nofetal.copy()

# Asegurar columnas clave
if NOFETAL_cod_depto:
    df["COD_DEPARTAMENTO_STR"] = df[NOFETAL_cod_depto].astype(str).str.strip()
else:
    df["COD_DEPARTAMENTO_STR"] = ""

if NOFETAL_cod_mpio:
    df["COD_MUNICIPIO_STR"] = df[NOFETAL_cod_mpio].astype(str).str.strip()
else:
    df["COD_MUNICIPIO_STR"] = ""

# Mes: ya existe como columna MES en tu archivo; si no, intentar derivar de AÑO/MES
if NOFETAL_mes and NOFETAL_mes in df.columns:
    df["MES_NUM"] = pd.to_numeric(df[NOFETAL_mes], errors="coerce").fillna(0).astype(int)
else:
    df["MES_NUM"] = 0

# Sexo
if NOFETAL_sexo and NOFETAL_sexo in df.columns:
    df["SEXO"] = df[NOFETAL_sexo].astype(str).str.strip()
else:
    df["SEXO"] = "No disponible"

# Grupo edad
if NOFETAL_grupoedad and NOFETAL_grupoedad in df.columns:
    df["GRUPO_EDAD1"] = df[NOFETAL_grupoedad].astype(str).str.strip()
else:
    df["GRUPO_EDAD1"] = ""

# Código causa
if NOFETAL_codmuerte and NOFETAL_codmuerte in df.columns:
    df["COD_MUERTE_STR"] = df[NOFETAL_codmuerte].astype(str).str.strip()
else:
    df["COD_MUERTE_STR"] = ""

# -------------------------
# Merge con DIVIPOLA para obtener nombres
# -------------------------
if DIV_cod_depto and DIV_cod_mpio and DIV_depto and DIV_mpio:
    # Uniformizar strings
    df_divipola[DIV_cod_depto] = df_divipola[DIV_cod_depto].astype(str).str.strip()
    df_divipola[DIV_cod_mpio] = df_divipola[DIV_cod_mpio].astype(str).str.strip()
    # Merge
    df = df.merge(
        df_divipola[[DIV_cod_depto, DIV_cod_mpio, DIV_depto, DIV_mpio]],
        left_on=["COD_DEPARTAMENTO_STR", "COD_MUNICIPIO_STR"],
        right_on=[DIV_cod_depto, DIV_cod_mpio],
        how="left",
        suffixes=("", "_DIV")
    )
    # Normalizar nombres resultantes
    df["DEPARTAMENTO"] = df[DIV_depto].fillna("Departamento desconocido")
    df["MUNICIPIO"] = df[DIV_mpio].fillna("Municipio desconocido")
else:
    # Si no se pudo mergear, crear columnas por defecto
    df["DEPARTAMENTO"] = "Departamento desconocido"
    df["MUNICIPIO"] = "Municipio desconocido"

# -------------------------
# Mapear nombres de causa si el archivo CodigosDeMuerte es válido
# -------------------------
if CODES_code_col and CODES_name_col and (CODES_code_col in df_codes.columns) and (CODES_name_col in df_codes.columns):
    df_codes[CODES_code_col] = df_codes[CODES_code_col].astype(str).str.strip()
    df_codes[CODES_name_col] = df_codes[CODES_name_col].astype(str).str.strip()
    df = df.merge(
        df_codes[[CODES_code_col, CODES_name_col]],
        left_on="COD_MUERTE_STR",
        right_on=CODES_code_col,
        how="left"
    )
    df["CAUSA_NOMBRE"] = df[CODES_name_col].fillna(df["COD_MUERTE_STR"])
else:
    # No hay mapping disponible: dejar el código como nombre
    df["CAUSA_NOMBRE"] = df["COD_MUERTE_STR"].replace("", "No clasificada")

# -------------------------
# Mapear GRUPO_EDAD1 a etiquetas legibles
# -------------------------
age_map = {
    '0':'Mortalidad neonatal 0-4',
    '1':'Mortalidad neonatal 0-4',
    '2':'Mortalidad neonatal 0-4',
    '3':'Mortalidad neonatal 0-4',
    '4':'Mortalidad neonatal 0-4',
    '5':'Mortalidad infantil 1-11 meses',
    '6':'Mortalidad infantil 1-11 meses',
    '7':'Primera infancia 1-4',
    '8':'Primera infancia 1-4',
    '9':'Niñez 5-14',
    '10':'Niñez 5-14',
    '11':'Adolescencia 15-19',
    '12':'Juventud 20-29',
    '13':'Juventud 20-29',
    '14':'Adultez temprana 30-44',
    '15':'Adultez temprana 30-44',
    '16':'Adultez temprana 30-44',
    '17':'Adultez intermedia 45-59',
    '18':'Adultez intermedia 45-59',
    '19':'Adultez intermedia 45-59',
    '20':'Vejez 60-84',
    '21':'Vejez 60-84',
    '22':'Vejez 60-84',
    '23':'Vejez 60-84',
    '24':'Vejez 60-84',
    '25':'Longevidad 85+',
    '26':'Longevidad 85+',
    '27':'Longevidad 85+',
    '28':'Longevidad 85+',
    '29':'Edad desconocida / Sin información'
}
def map_age(code):
    try:
        k = str(int(float(code)))
    except:
        k = str(code).strip()
    return age_map.get(k, 'Sin info')

df["GRUPO_EDAD_LABEL"] = df["GRUPO_EDAD1"].apply(map_age)

# -------------------------
# Preparar agregados para visualizaciones
# -------------------------
muertes_depto = df.groupby("DEPARTAMENTO").size().reset_index(name="TOTAL_MUERTES").sort_values("TOTAL_MUERTES", ascending=False)
muertes_mes = df.groupby("MES_NUM").size().reset_index(name="TOTAL_MUERTES").sort_values("MES_NUM")
cities_low10 = df.groupby("MUNICIPIO").size().reset_index(name="TOTAL_MUERTES").sort_values("TOTAL_MUERTES", ascending=True).head(10)
# Detectar homicidios por patrón X95 o que contengan 'X' en código (si aplica)
homicidios = df[df["COD_MUERTE_STR"].str.contains(r'X9[0-9]|X95|X9', na=False)]
top_5_homicidios = homicidios.groupby("MUNICIPIO").size().reset_index(name="TOTAL_HOMICIDIOS").sort_values("TOTAL_HOMICIDIOS", ascending=False).head(5)
stacked = df.groupby(["DEPARTAMENTO","SEXO"]).size().reset_index(name="TOTAL_MUERTES")
df_top_causas = df.groupby(["COD_MUERTE_STR","CAUSA_NOMBRE"]).size().reset_index(name="TOTAL").sort_values("TOTAL", ascending=False).head(10)

# -------------------------
# Intento cargar GeoJSON (opcional)
# -------------------------
geojson = None
geo_prop = None
if FN_GEOJSON.exists():
    try:
        with open(FN_GEOJSON, "r", encoding="utf-8") as f:
            geojson = json.load(f)
        # intentar detectar propiedad que contenga nombre departamento
        if "features" in geojson and len(geojson["features"])>0:
            props = list(geojson["features"][0].get("properties", {}).keys())
            candidates = ["NOMBRE_DPT", "NOMBRE", "NOMBRE_DEPART", "DEPARTAMEN", "departamento", "name"]
            for c in candidates:
                if c in props:
                    geo_prop = c
                    break
            if geo_prop is None:
                # escoger la primera string prop
                for p in props:
                    if isinstance(geojson["features"][0]["properties"].get(p), str):
                        geo_prop = p
                        break
    except Exception as e:
        print("Error leyendo GeoJSON:", e)
        geojson = None

# -------------------------
# DASH APP - Frontend profesional
# -------------------------
app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
    title="Mortalidad Colombia 2019"
)
server = app.server

# Opciones del filtro principal
dept_options = [
    {'label': d, 'value': d}
    for d in sorted(df['DEPARTAMENTO'].fillna("Departamento desconocido").unique())
]


def kpi_card(title, value_id, subtitle, icon):
    """Tarjeta KPI reutilizable para el dashboard."""
    return dbc.Card(
        dbc.CardBody([
            html.Div([
                html.Div(icon, className="kpi-icon"),
                html.Div([
                    html.Div(title, className="kpi-title"),
                    html.Div(id=value_id, className="kpi-value"),
                    html.Div(subtitle, className="kpi-subtitle"),
                ])
            ], className="kpi-content")
        ]),
        className="kpi-card"
    )


def graph_card(title, subtitle, graph_id, height="auto"):
    """Contenedor profesional para cada gráfica."""
    return dbc.Card(
        dbc.CardBody([
            html.Div([
                html.Div([
                    html.H4(title, className="section-title"),
                    html.P(subtitle, className="section-subtitle"),
                ])
            ], className="card-heading"),
            dcc.Graph(id=graph_id, config={"displayModeBar": False}, style={"height": height})
        ]),
        className="visual-card"
    )


app.layout = dbc.Container([
    # Encabezado institucional
    dbc.Row([
        dbc.Col([
            html.Div([
                html.Div([
                    html.Span("Dashboard analítico", className="eyebrow"),
                    html.H1("Análisis de Mortalidad No Fetal en Colombia", className="hero-title"),
                    html.P(
                        "Visualización interactiva de registros de mortalidad por departamento, municipio, mes, sexo, grupo etario y causa de muerte para la vigencia 2019.",
                        className="hero-description"
                    ),
                ], className="hero-copy"),
                html.Div([
                    html.Div("2019", className="hero-year"),
                    html.Div("Fuente: archivos Excel del proyecto", className="hero-source")
                ], className="hero-badge")
            ], className="hero-panel")
        ], width=12)
    ]),

    # KPIs principales
    dbc.Row([
        dbc.Col(kpi_card("Registros", "kpi-registros", "Total de registros filtrados", "📊"), xs=12, md=6, lg=3),
        dbc.Col(kpi_card("Departamentos", "kpi-departamentos", "Cobertura territorial", "🗺️"), xs=12, md=6, lg=3),
        dbc.Col(kpi_card("Municipios", "kpi-municipios", "Municipios identificados", "🏙️"), xs=12, md=6, lg=3),
        dbc.Col(kpi_card("Causas", "kpi-causas", "Códigos de muerte únicos", "🧾"), xs=12, md=6, lg=3),
    ], className="g-3 kpi-row"),

    # Filtros
    dbc.Row([
        dbc.Col([
            dbc.Card(
                dbc.CardBody([
                    html.Div([
                        html.Div([
                            html.H4("Panel de filtros", className="filter-title"),
                            html.P("Seleccione un departamento para actualizar todos los indicadores y visualizaciones.", className="filter-subtitle")
                        ]),
                        html.Div([
                            html.Label("Departamento", className="filter-label"),
                            dcc.Dropdown(
                                id="dept-dropdown",
                                options=[{"label": "Todos los departamentos", "value": "_ALL_"}] + dept_options,
                                value="_ALL_",
                                clearable=False,
                                searchable=True,
                                className="custom-dropdown"
                            ),
                        ], className="filter-control"),
                    ], className="filter-grid"),
                    html.Div(id="geo-msg", className="alert-message")
                ]),
                className="filter-card"
            )
        ], width=12)
    ], className="mt-3"),

    # Contenido principal en pestañas
    dbc.Row([
        dbc.Col([
            dbc.Card(
                dbc.CardBody([
                    dcc.Tabs(
                        id="main-tabs",
                        value="tab-mapa",
                        className="custom-tabs",
                        children=[
                            dcc.Tab(
                                label="Mapa territorial",
                                value="tab-mapa",
                                className="custom-tab",
                                selected_className="custom-tab--selected",
                                children=[graph_card("Muertes por departamento", "Distribución territorial de los registros de mortalidad.", "map-fig", "560px")]
                            ),
                            dcc.Tab(
                                label="Tendencia mensual",
                                value="tab-mes",
                                className="custom-tab",
                                selected_className="custom-tab--selected",
                                children=[graph_card("Muertes por mes", "Comportamiento mensual de los registros durante 2019.", "fig-mes", "420px")]
                            ),
                            dcc.Tab(
                                label="Homicidios",
                                value="tab-homicidios",
                                className="custom-tab",
                                selected_className="custom-tab--selected",
                                children=[graph_card("Ciudades con mayor registro de homicidios", "Top 5 municipios según códigos asociados a X9x.", "fig-homicidios", "420px")]
                            ),
                            dcc.Tab(
                                label="Menor mortalidad",
                                value="tab-low10",
                                className="custom-tab",
                                selected_className="custom-tab--selected",
                                children=[graph_card("Municipios con menor mortalidad", "Diez municipios con menor volumen de registros.", "fig-low10", "420px")]
                            ),
                            dcc.Tab(
                                label="Sexo",
                                value="tab-sexo",
                                className="custom-tab",
                                selected_className="custom-tab--selected",
                                children=[graph_card("Muertes por sexo y departamento", "Comparativo apilado por variable sexo.", "fig-stack", "520px")]
                            ),
                            dcc.Tab(
                                label="Edad",
                                value="tab-edad",
                                className="custom-tab",
                                selected_className="custom-tab--selected",
                                children=[graph_card("Distribución por grupo de edad", "Clasificación de registros por ciclo vital.", "fig-hist", "480px")]
                            ),
                            dcc.Tab(
                                label="Causas",
                                value="tab-causas",
                                className="custom-tab",
                                selected_className="custom-tab--selected",
                                children=[
                                    dbc.Card(
                                        dbc.CardBody([
                                            html.H4("Top 10 causas de muerte", className="section-title"),
                                            html.P("Causas con mayor frecuencia dentro del filtro seleccionado.", className="section-subtitle"),
                                            dash_table.DataTable(
                                                id="table-top-causas",
                                                data=df_top_causas.to_dict("records"),
                                                columns=[
                                                    {"name": "Código", "id": "COD_MUERTE_STR"},
                                                    {"name": "Nombre de la causa", "id": "CAUSA_NOMBRE"},
                                                    {"name": "Total", "id": "TOTAL"}
                                                ],
                                                page_size=10,
                                                style_table={"overflowX": "auto"},
                                                style_header={
                                                    "backgroundColor": "#0F172A",
                                                    "color": "white",
                                                    "fontWeight": "700",
                                                    "border": "0"
                                                },
                                                style_cell={
                                                    "textAlign": "left",
                                                    "fontFamily": "Segoe UI, sans-serif",
                                                    "fontSize": "14px",
                                                    "padding": "12px",
                                                    "border": "1px solid #E5E7EB",
                                                    "whiteSpace": "normal",
                                                    "height": "auto"
                                                },
                                                style_data_conditional=[
                                                    {"if": {"row_index": "odd"}, "backgroundColor": "#F8FAFC"},
                                                    {"if": {"column_id": "TOTAL"}, "textAlign": "right", "fontWeight": "700"},
                                                ]
                                            )
                                        ]),
                                        className="visual-card"
                                    )
                                ]
                            ),
                        ]
                    )
                ]),
                className="tabs-shell"
            )
        ], width=12)
    ], className="mt-3"),

    html.Footer([
        html.Div("Maestría en Inteligencia Artificial · Actividad 4", className="footer-text"),
        html.Div("Dashboard desarrollado en Python, Dash y Plotly", className="footer-muted")
    ], className="app-footer")
], fluid=True, className="app-container")


# -------------------------
# Callback que reconstruye todas las figuras según filtro
# -------------------------
@app.callback(
    Output("geo-msg", "children"),
    Output("kpi-registros", "children"),
    Output("kpi-departamentos", "children"),
    Output("kpi-municipios", "children"),
    Output("kpi-causas", "children"),
    Output("map-fig", "figure"),
    Output("fig-mes", "figure"),
    Output("fig-homicidios", "figure"),
    Output("fig-low10", "figure"),
    Output("fig-stack", "figure"),
    Output("fig-hist", "figure"),
    Output("table-top-causas", "data"),
    Input("dept-dropdown", "value")
)
def update_all(selected_dept):
    # Filtrar
    dff = df.copy()
    if selected_dept and selected_dept != "_ALL_":
        dff = dff[dff["DEPARTAMENTO"] == selected_dept]

    kpi_registros = f"{len(dff):,}"
    kpi_departamentos = f"{dff['DEPARTAMENTO'].nunique():,}"
    kpi_municipios = f"{dff['MUNICIPIO'].nunique():,}"
    kpi_causas = f"{dff['COD_MUERTE_STR'].nunique():,}"

    # MAPA: usar geojson si está, sino fallback bar
    geo_message = ""
    if geojson and geo_prop:
        dept_counts = dff.groupby("DEPARTAMENTO").size().reset_index(name="TOTAL_MUERTES")
        try:
            fig_map = px.choropleth_map(
                dept_counts,
                geojson=geojson,
                locations="DEPARTAMENTO",
                color="TOTAL_MUERTES",
                featureidkey=f"properties.{geo_prop}",
                hover_name="DEPARTAMENTO",
                hover_data={"TOTAL_MUERTES": True},
                map_style="carto-positron",
                center={"lat": 4.6, "lon": -74.08},
                zoom=4.2,
                opacity=0.78,
                color_continuous_scale="Blues",
                title=""
            )
            fig_map.update_layout(margin={"r": 0, "t": 10, "l": 0, "b": 0}, height=560)
        except Exception as e:
            geo_message = f"GeoJSON detectado, pero no fue posible dibujar el mapa automáticamente: {e}. Se muestra gráfico alternativo."
            fig_map = px.bar(
                dff.groupby("DEPARTAMENTO").size().reset_index(name="TOTAL_MUERTES").sort_values("TOTAL_MUERTES", ascending=False).head(30),
                x="DEPARTAMENTO", y="TOTAL_MUERTES", text_auto=True, title=""
            )
            fig_map.update_layout(height=520)
    else:
        if not FN_GEOJSON.exists():
            geo_message = "No se encontró data/colombia_departamentos.geojson. Se muestra gráfico de barras como alternativa."
        else:
            geo_message = "GeoJSON presente, pero no se detectó propiedad de nombre. Se muestra gráfico de barras como alternativa."
        dept_counts = dff.groupby("DEPARTAMENTO").size().reset_index(name="TOTAL_MUERTES").sort_values("TOTAL_MUERTES", ascending=False).head(30)
        fig_map = px.bar(dept_counts, x="DEPARTAMENTO", y="TOTAL_MUERTES", text_auto=True, title="")
        fig_map.update_layout(height=520)

    # MUERTES POR MES
    mm = dff.groupby("MES_NUM").size().reset_index(name="TOTAL_MUERTES").sort_values("MES_NUM")
    if mm.empty:
        fig_mes = px.line(pd.DataFrame({"MES_NUM": [0], "TOTAL_MUERTES": [0]}), x="MES_NUM", y="TOTAL_MUERTES", title="")
    else:
        fig_mes = px.area(mm, x="MES_NUM", y="TOTAL_MUERTES", markers=True, title="", line_shape="spline")
        fig_mes.update_layout(xaxis=dict(tickmode="linear", tick0=1, dtick=1))
    fig_mes.update_layout(height=420)

    # HOMICIDIOS - top 5
    hom = dff[dff["COD_MUERTE_STR"].str.contains(r'X9[0-9]|X95|X9', na=False)]
    top_h = hom.groupby("MUNICIPIO").size().reset_index(name="TOTAL_HOMICIDIOS").sort_values("TOTAL_HOMICIDIOS", ascending=False).head(5)
    if top_h.empty:
        fig_hom = px.bar(pd.DataFrame({"MUNICIPIO": ["Sin datos"], "TOTAL_HOMICIDIOS": [0]}), x="MUNICIPIO", y="TOTAL_HOMICIDIOS", text_auto=True, title="")
    else:
        fig_hom = px.bar(top_h, x="MUNICIPIO", y="TOTAL_HOMICIDIOS", text_auto=True, title="")
    fig_hom.update_layout(height=420)

    # CIUDADES CON MENOR MORTALIDAD (10)
    low10 = dff.groupby("MUNICIPIO").size().reset_index(name="TOTAL_MUERTES").sort_values("TOTAL_MUERTES", ascending=True).head(10)
    if low10.empty:
        fig_low10 = px.pie(pd.DataFrame({"MUNICIPIO": ["Sin datos"], "TOTAL_MUERTES": [1]}), names="MUNICIPIO", values="TOTAL_MUERTES", title="", hole=.55)
    else:
        fig_low10 = px.pie(low10, names="MUNICIPIO", values="TOTAL_MUERTES", title="", hole=.55)
    fig_low10.update_layout(height=420, legend=dict(orientation="v"))

    # BARRAS APILADAS POR SEXO
    st = dff.groupby(["DEPARTAMENTO", "SEXO"]).size().reset_index(name="TOTAL_MUERTES")
    if st.empty:
        fig_st = px.bar(pd.DataFrame({"DEPARTAMENTO": ["Sin datos"], "TOTAL_MUERTES": [0], "SEXO": ["N/A"]}), x="DEPARTAMENTO", y="TOTAL_MUERTES", color="SEXO", title="")
    else:
        fig_st = px.bar(st, x="DEPARTAMENTO", y="TOTAL_MUERTES", color="SEXO", title="")
    fig_st.update_layout(barmode="stack", height=520)

    # DISTRIBUCIÓN POR EDAD
    hist_df = dff.groupby("GRUPO_EDAD_LABEL").size().reset_index(name="TOTAL").sort_values("TOTAL", ascending=False)
    if hist_df.empty:
        fig_hist = px.bar(pd.DataFrame({"GRUPO_EDAD_LABEL": ["Sin datos"], "TOTAL": [0]}), x="GRUPO_EDAD_LABEL", y="TOTAL", text_auto=True, title="")
    else:
        fig_hist = px.bar(hist_df, x="GRUPO_EDAD_LABEL", y="TOTAL", text_auto=True, title="")
        fig_hist.update_layout(xaxis_tickangle=-35)
    fig_hist.update_layout(height=480)

    # TABLA TOP 10 CAUSAS
    top_c = dff.groupby(["COD_MUERTE_STR", "CAUSA_NOMBRE"]).size().reset_index(name="TOTAL").sort_values("TOTAL", ascending=False).head(10)
    table_data = top_c.to_dict("records")

    # Estética general de gráficas
    for fig in (fig_map, fig_mes, fig_hom, fig_low10, fig_st, fig_hist):
        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Segoe UI, Arial", color="#1F2937", size=13),
            margin=dict(l=30, r=20, t=20, b=40),
            hoverlabel=dict(bgcolor="white", font_size=12, font_family="Segoe UI")
        )
        fig.update_xaxes(showgrid=False, title=None)
        fig.update_yaxes(gridcolor="#E5E7EB", title=None)

    return geo_message, kpi_registros, kpi_departamentos, kpi_municipios, kpi_causas, fig_map, fig_mes, fig_hom, fig_low10, fig_st, fig_hist, table_data

# -------------------------
# Run
# -------------------------
if __name__ == "__main__":
    app.run(debug=True, port=8050)