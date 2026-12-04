"""
Scraper sencillo de libros en Books to Scrape (https://books.toscrape.com/).

Extrae libros de 4 categorías, limpia los precios y valoraciones en Python
y guarda el resultado en dos archivos CSV usando Pandas.
"""

import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from bs4 import BeautifulSoup

# URL de la web de prácticas
URL_BASE = "https://books.toscrape.com/"

# Cabecera para identificarnos ante el servidor (buena práctica ética)
HEADERS = {
    "User-Agent": "PracticaWebScraping/1.0 (Proyecto educativo Python)"
}

# Pausa entre peticiones en segundos para no saturar el servidor
ESPERA_SEGUNDOS = 0.3

# Elegimos 4 categorías variadas para obtener unos 100 libros rápidamente
CATEGORIAS_OBJETIVO = ["Mystery", "Science Fiction", "Fantasy", "Classics"]

# Diccionario para convertir las estrellas (texto de clase CSS) a números
ESTRELLAS_A_NUMERO = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}

CARPETA_DATA = Path(__file__).parent / "data"


def comprobar_robots():
    """Comprueba el archivo robots.txt antes de empezar a descargar páginas."""
    url_robots = urljoin(URL_BASE, "robots.txt")
    respuesta = requests.get(url_robots, headers=HEADERS, timeout=10)

    # Si devuelve 404, significa que no hay restricciones de rastreo definidas
    if respuesta.status_code == 404:
        print("robots.txt no encontrado (404): el sitio permite hacer scraping.")
        return True

    parser = RobotFileParser()
    parser.parse(respuesta.text.splitlines())
    permitido = parser.can_fetch(HEADERS["User-Agent"], URL_BASE)
    print(f"¿robots.txt permite el acceso?: {permitido}")
    return permitido


def obtener_html(url):
    """Descarga una página web, espera un poco y devuelve el objeto BeautifulSoup."""
    time.sleep(ESPERA_SEGUNDOS)
    respuesta = requests.get(url, headers=HEADERS, timeout=15)
    respuesta.raise_for_status()

    # Forzamos UTF-8 porque sin esto el símbolo de libra (£) sale corrupto (Â£)
    respuesta.encoding = "utf-8"
    return BeautifulSoup(respuesta.text, "html.parser")


def limpiar_precio(texto_precio):
    """Quita el símbolo de libra y convierte el texto del precio a número decimal."""
    texto_limpio = texto_precio.replace("£", "").replace("Â", "").strip()
    return float(texto_limpio)


def clasificar_precio(precio):
    """Clasifica el precio en tres tramos sencillos para poder filtrar luego."""
    if precio < 20:
        return "Económico (< £20)"
    elif precio <= 40:
        return "Medio (£20 - £40)"
    else:
        return "Caro (> £40)"


def obtener_rating(tarjeta):
    """Lee la clase CSS de las estrellas (ej. 'Three') y la pasa a número (1-5)."""
    etiqueta_rating = tarjeta.select_one("p.star-rating")
    clases = etiqueta_rating.get("class", [])
    for clase in clases:
        if clase in ESTRELLAS_A_NUMERO:
            return ESTRELLAS_A_NUMERO[clase]
    return 0


def main():
    print("=== INICIO DEL SCRAPING ===")

    if not comprobar_robots():
        print("Scraping cancelado por robots.txt.")
        return

    # 1. Obtenemos los enlaces de las categorías desde el menú lateral
    soup_inicio = obtener_html(URL_BASE)
    enlaces_categorias = soup_inicio.select("div.side_categories ul li ul li a")

    categorias_a_visitar = []
    for enlace in enlaces_categorias:
        nombre = enlace.get_text(strip=True)
        if nombre in CATEGORIAS_OBJETIVO:
            url_cat = urljoin(URL_BASE, enlace["href"])
            categorias_a_visitar.append((nombre, url_cat))

    print(f"Categorías encontradas: {[c[0] for c in categorias_a_visitar]}")

    # 2. Recorremos cada categoría y todas sus páginas
    lista_libros = []
    fecha_hoy = datetime.now().strftime("%Y-%m-%d")

    for nombre_cat, url_actual in categorias_a_visitar:
        pagina = 1
        while url_actual:
            print(f"Leyendo '{nombre_cat}' - página {pagina}...")
            soup = obtener_html(url_actual)
            tarjetas = soup.select("article.product_pod")

            for tarjeta in tarjetas:
                # Usamos el atributo 'title' porque el texto visible corta títulos largos con '...'
                enlace_titulo = tarjeta.select_one("h3 a")
                titulo = enlace_titulo["title"].strip()
                url_libro = urljoin(url_actual, enlace_titulo["href"])

                precio_texto = tarjeta.select_one("p.price_color").get_text(strip=True)
                precio = limpiar_precio(precio_texto)

                rating = obtener_rating(tarjeta)

                stock_texto = tarjeta.select_one("p.instock.availability").get_text(strip=True)
                en_stock = "in stock" in stock_texto.lower()

                imagen = tarjeta.select_one("div.image_container img")
                url_portada = urljoin(url_actual, imagen["src"])

                lista_libros.append({
                    "titulo": titulo,
                    "categoria": nombre_cat,
                    "precio_gbp": precio,
                    "rango_precio": clasificar_precio(precio),
                    "rating": rating,
                    "en_stock": en_stock,
                    "fecha_extraccion": fecha_hoy,
                    "url_libro": url_libro,
                    "url_portada": url_portada,
                })

            # Comprobamos si existe botón "next" para pasar a la siguiente página
            boton_siguiente = soup.select_one("li.next a")
            if boton_siguiente:
                url_actual = urljoin(url_actual, boton_siguiente["href"])
                pagina += 1
            else:
                url_actual = None

    # 3. Limpieza final y guardado en dos archivos CSV con Pandas
    df_libros = pd.DataFrame(lista_libros)
    df_libros = df_libros.drop_duplicates(subset=["url_libro"]).reset_index(drop=True)

    CARPETA_DATA.mkdir(exist_ok=True)
    ruta_libros = CARPETA_DATA / "libros.csv"
    df_libros.to_csv(ruta_libros, index=False, encoding="utf-8-sig")

    # Segundo CSV: resumen agrupado por categoría
    df_resumen = (
        df_libros.groupby("categoria", as_index=False)
        .agg(
            total_libros=("titulo", "count"),
            precio_medio=("precio_gbp", "mean"),
            rating_medio=("rating", "mean"),
        )
        .round(2)
    )
    ruta_resumen = CARPETA_DATA / "resumen_categorias.csv"
    df_resumen.to_csv(ruta_resumen, index=False, encoding="utf-8-sig")

    print(f"Guardado {ruta_libros} con {len(df_libros)} libros.")
    print(f"Guardado {ruta_resumen} con {len(df_resumen)} categorías.")
    print("=== FIN DEL SCRAPING ===")


if __name__ == "__main__":
    main()
