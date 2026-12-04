# Práctica de Web Scraping con BeautifulSoup y Streamlit

Proyecto sencillo de extracción de datos web, limpieza con Pandas y visualización interactiva con Streamlit sobre [Books to Scrape](https://books.toscrape.com/).

---

## 1. Archivos del proyecto

```text
practica_scraping/
├── scraper.py                  # Descarga los libros, limpia los datos y crea los CSV
├── app.py                      # Dashboard interactivo en Streamlit
├── requirements.txt            # Librerías necesarias
├── README.md                   # Explicación del proyecto
└── data/
    ├── libros.csv              # Listado de libros limpio
    └── resumen_categorias.csv  # Resumen (total, precio medio y rating medio) por categoría
```

---

## 2. Cómo funciona (explicación paso a paso)

### Parte 1: `scraper.py`
1. **Comprobación ética (`comprobar_robots`)**: Antes de hacer nada, consulta `https://books.toscrape.com/robots.txt`. Como es una web de prácticas, devuelve `404` (no hay restricciones).
2. **Cabecera y pausas**: Envía un `User-Agent` identificando que es una práctica educativa y espera `0.3` segundos (`time.sleep`) entre cada página para no saturar el servidor.
3. **Extracción con BeautifulSoup**:
   - Lee el menú lateral (`div.side_categories ul li ul li a`) y elige 4 categorías: *Mystery*, *Science Fiction*, *Fantasy* y *Classics*.
   - Recorre las páginas de cada categoría siguiendo el enlace `li.next a`.
   - De cada libro (`article.product_pod`) saca el título completo (del atributo `title`, porque el texto visible viene recortado con `...`), el precio, las estrellas (`One`..`Five` convertidas a `1`..`5`), si hay stock y la fecha actual.
4. **Limpieza en Python**:
   - Se fuerza `respuesta.encoding = "utf-8"` para que el símbolo `£` no salga roto como `Â£`.
   - `limpiar_precio()` quita el símbolo `£` y convierte el texto a número decimal (`float`) para poder calcular medias y gráficos.
5. **Dos archivos CSV**:
   - `data/libros.csv`: todos los libros con sus datos limpios.
   - `data/resumen_categorias.csv`: resumen agrupado con `groupby("categoria")`.

### Parte 2: `app.py`
1. Lee los dos CSV con `pd.read_csv()`.
2. Crea filtros en la barra lateral (`st.sidebar`): búsqueda por título, categorías, rango de precio y valoración mínima.
3. Muestra 3 métricas resumen (cantidad de libros, precio medio y valoración media).
4. Muestra 3 gráficos interactivos con Plotly para responder preguntas:
   - *¿Influye el precio en la valoración?* (barras de precio medio por estrella + correlación).
   - *¿Qué categoría es más cara?* (barras de precio medio por categoría).
   - *¿Cómo se distribuyen los precios?* (histograma por tramos).
5. Muestra una tabla interactiva y un botón para descargar los resultados filtrados en CSV.

---

## 3. Cómo ejecutarlo

```bash
# 1. Activar entorno virtual (si usas .venv)
.venv\Scripts\activate

# 2. Instalar librerías
pip install -r requirements.txt

# 3. Ejecutar el scraper (tarda pocos segundos)
python scraper.py

# 4. Abrir el dashboard en el navegador
streamlit run app.py
```

---

## 4. Guía rápida para defender la práctica en clase

- **¿Por qué elegiste Books to Scrape?** Porque es una web estática pensada expresamente para practicar scraping sin incumplir normas legales.
- **¿Cómo respetas la web?** Compruebo `robots.txt` al inicio, envío un `User-Agent` en las cabeceras y aplico `time.sleep(0.3)` entre peticiones.
- **¿Qué problemas encontraste al sacar los datos?**
  1. El símbolo de libra `£` salía como `Â£` por la codificación; se arregló poniendo `respuesta.encoding = "utf-8"`.
  2. Los títulos largos salían cortados con `...`; se arregló leyendo el atributo `title` de la etiqueta `<a>`.
  3. Las estrellas no eran texto sino una clase CSS (`star-rating Three`); se tradujeron a números `1–5` con un diccionario.
- **¿Por qué limpias los datos en Python?** Para guardar directamente números (`float` / `int`) y fechas en el CSV, listos para hacer medias y gráficos en Pandas y Streamlit.
