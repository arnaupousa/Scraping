"""
Dashboard sencillo con Streamlit para analizar los libros extraídos.

Carga los archivos CSV generados por scraper.py, permite filtrarlos
de forma interactiva y muestra gráficos para responder preguntas de análisis.
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

CARPETA_DATA = Path(__file__).parent / "data"
RUTA_LIBROS = CARPETA_DATA / "libros.csv"
RUTA_RESUMEN = CARPETA_DATA / "resumen_categorias.csv"

st.set_page_config(page_title="Análisis de Libros", page_icon="📚", layout="wide")

st.title("📚 Análisis de Libros — Books to Scrape")
st.write("Visualización interactiva de precios, valoraciones y categorías.")

# Comprobamos si existen los CSV antes de intentar leerlos
if not RUTA_LIBROS.exists() or not RUTA_RESUMEN.exists():
    st.error("No se encontraron los archivos CSV. Ejecuta primero: python scraper.py")
    st.stop()

# 1. Cargar los datos con Pandas
df = pd.read_csv(RUTA_LIBROS)
df_resumen = pd.read_csv(RUTA_RESUMEN)

# 2. Filtros en la barra lateral
st.sidebar.header("Filtros")

busqueda = st.sidebar.text_input("Buscar por título", placeholder="Ej. Harry, Shadow...")

todas_categorias = sorted(df["categoria"].unique())
categorias_sel = st.sidebar.multiselect(
    "Categorías",
    options=todas_categorias,
    default=todas_categorias,
)

precio_min = float(df["precio_gbp"].min())
precio_max = float(df["precio_gbp"].max())
if precio_min < precio_max:
    rango_precio = st.sidebar.slider(
        "Rango de precio (£)",
        min_value=precio_min,
        max_value=precio_max,
        value=(precio_min, precio_max),
    )
else:
    rango_precio = (precio_min, precio_max)

rating_min = st.sidebar.slider(
    "Valoración mínima (estrellas)",
    min_value=1,
    max_value=5,
    value=1,
)

# Aplicamos los filtros sobre el DataFrame
df_filtrado = df[
    (df["categoria"].isin(categorias_sel))
    & (df["precio_gbp"] >= rango_precio[0])
    & (df["precio_gbp"] <= rango_precio[1])
    & (df["rating"] >= rating_min)
]

if busqueda.strip():
    df_filtrado = df_filtrado[
        df_filtrado["titulo"].str.contains(busqueda.strip(), case=False, na=False)
    ]

if df_filtrado.empty:
    st.warning("No hay libros que coincidan con los filtros seleccionados.")
    st.stop()

# 3. Métricas principales (KPIs)
col1, col2, col3 = st.columns(3)
col1.metric("Libros mostrados", len(df_filtrado))
col2.metric("Precio medio", f"£{df_filtrado['precio_gbp'].mean():.2f}")
col3.metric("Valoración media", f"{df_filtrado['rating'].mean():.2f} ★")

st.divider()

# 4. Gráficos para responder preguntas de análisis
col_izq, col_der = st.columns(2)

with col_izq:
    st.subheader("¿Influye el precio en la valoración?")
    precio_por_rating = (
        df_filtrado.groupby("rating", as_index=False)["precio_gbp"]
        .mean()
        .round(2)
    )
    fig_rating = px.bar(
        precio_por_rating,
        x="rating",
        y="precio_gbp",
        text="precio_gbp",
        title="Precio medio (£) según puntuación (1 a 5 estrellas)",
        labels={"rating": "Estrellas", "precio_gbp": "Precio medio (£)"},
    )
    st.plotly_chart(fig_rating, use_container_width=True)

    correlacion = df_filtrado["precio_gbp"].corr(df_filtrado["rating"])
    if pd.notna(correlacion):
        st.info(
            f"Correlación precio-valoración: **{correlacion:.2f}**. "
            "Un valor cercano a 0 indica que los libros más caros no tienen por qué tener mejor nota."
        )

with col_der:
    st.subheader("¿Qué categoría es más cara?")
    precio_por_cat = (
        df_filtrado.groupby("categoria", as_index=False)["precio_gbp"]
        .mean()
        .round(2)
        .sort_values("precio_gbp", ascending=False)
    )
    fig_cat = px.bar(
        precio_por_cat,
        x="categoria",
        y="precio_gbp",
        color="categoria",
        text="precio_gbp",
        title="Precio medio (£) por categoría",
        labels={"categoria": "Categoría", "precio_gbp": "Precio medio (£)"},
    )
    st.plotly_chart(fig_cat, use_container_width=True)

    cat_cara = precio_por_cat.iloc[0]
    st.info(
        f"La categoría con el precio medio más alto es **{cat_cara['categoria']}** "
        f"(**£{cat_cara['precio_gbp']:.2f}**)."
    )

# Gráfico de distribución de precios
st.subheader("Distribución de precios por tramo")
fig_hist = px.histogram(
    df_filtrado,
    x="precio_gbp",
    color="rango_precio",
    nbins=15,
    title="Cantidad de libros según su precio",
    labels={"precio_gbp": "Precio (£)", "rango_precio": "Tramo"},
)
fig_hist.update_layout(yaxis_title="Número de libros")
st.plotly_chart(fig_hist, use_container_width=True)

# 5. Tabla interactiva y resumen por categorías
st.subheader("Listado de libros filtrados")
columnas_tabla = [
    "titulo",
    "categoria",
    "precio_gbp",
    "rango_precio",
    "rating",
    "en_stock",
    "fecha_extraccion",
]
st.dataframe(df_filtrado[columnas_tabla], use_container_width=True, hide_index=True)

csv_para_descargar = df_filtrado.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    label="Descargar tabla filtrada en CSV",
    data=csv_para_descargar,
    file_name="libros_filtrados.csv",
    mime="text/csv",
)

with st.expander("Ver resumen completo por categoría (resumen_categorias.csv)"):
    st.dataframe(df_resumen, use_container_width=True, hide_index=True)
