"""Actualiza las partes comunes del blog. Correr después de publicar un artículo:

    python tools/actualizar_blog.py

Toma la lista de blog.html y, en cada artículo, regenera el índice, el aviso de
consulta, las notas relacionadas, el pie y los datos para Google y redes.
En blog.html pone las dos notas más nuevas al lado de la destacada.
También rehace sitemap.xml. Se puede correr todas las veces que haga falta.
"""
import html
import json
import math
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import quote

RAIZ = Path(__file__).resolve().parent.parent
SITIO = "https://zabalarepuestos.net/"
WHATSAPP = "5492645859764"
VERSION_CSS = "20"
PAGINAS = ["", "blog.html", "catalogo.html", "nosotros.html", "cotizar.html"]
# Búsquedas del catálogo que se ofrecen al pie: (palabras en la nota, texto, búsqueda).
MARCAS = [
    (r"\b(mercedes|actros|atego|1114|1620)\b", "Mercedes-Benz", "Mercedes Benz"),
    (r"\bscania\b", "Scania", "Scania"),
    (r"\biveco\b", "Iveco", "Iveco"),
    (r"\bford\b", "Ford", "Ford"),
    (r"\b(volkswagen|constellation)\b", "Volkswagen", "Volkswagen"),
]
SISTEMAS = [
    (r"\bembrague", "Embrague", "embrague"),
    (r"\bfren(a|o|os)\b", "Frenos", "freno"),
    (r"\b(recalienta|refrigerante|radiador)\b", "Refrigeración", "refrigeracion"),
    (r"\bturbo\b", "Turbo", "turbo"),
    (r"\bbaterias?\b", "Electricidad", "electricidad"),
    (r"\b(caja|marchas)\b", "Transmisión", "transmision"),
]
TEMAS_DE_TALLER = {"mantenimiento", "taller", "guia"}
VACIAS = set("""a al como con cual cuando de del desde donde el en entre era es esta este esto fue
ha hasta la las lo los mas no o para pero por porque que se si sin sobre su sus un una uno y ya
camion camiones 2026 historia argentina nuevo nueva dos tres cinco nacio tenia puede vehiculos""".split())


def leer(ruta):
    return ruta.read_bytes().decode("utf-8")


def guardar(ruta, texto):
    datos = texto.encode("utf-8")
    if not ruta.exists() or ruta.read_bytes() != datos:
        ruta.write_bytes(datos)
        return True
    return False


def plano(fragmento):
    return html.unescape(re.sub(r"<[^>]+>", "", fragmento)).strip()


def sin_acentos(texto):
    base = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in base if not unicodedata.combining(c))


def palabras(texto):
    return {p for p in re.findall(r"[a-z0-9]+", sin_acentos(texto)) if len(p) > 2} - VACIAS


def buscar(patron, texto, donde):
    encontrado = re.search(patron, texto, re.S)
    if not encontrado:
        raise SystemExit(f"Falta {patron!r} en {donde}")
    return encontrado.group(1)


def bloque(nombre, contenido):
    return f"<!-- blog:{nombre} -->{contenido}<!-- /blog:{nombre} -->"


def leer_notas(indice):
    notas = []
    for tarjeta in re.findall(r'<article class="blog-card">.*?</article>', indice, re.S):
        href = buscar(r'href="([^"]+)"', tarjeta, "una tarjeta")
        nota = {
            "href": href,
            "tarjeta": tarjeta,
            "imagen": buscar(r'<img src="([^"]+)"', tarjeta, href),
            "tema": plano(buscar(r'class="blog-tag">(.*?)</span>', tarjeta, href)),
            "titulo": plano(buscar(r"<h3>(.*?)</h3>", tarjeta, href)),
            "lectura": plano(buscar(r"<span>(Lectura de [^<]+)</span>", tarjeta, href)),
            "texto": plano(buscar(r"<p>(.*?)</p>", tarjeta, href)),
            "fecha": buscar(r'datetime="([^"]+)"', tarjeta, href),
        }
        nota["claves"] = palabras(nota["titulo"])
        nota["claves_texto"] = palabras(nota["texto"])
        notas.append(nota)
    return notas


def relacionadas(nota, notas):
    # Una palabra que aparece en pocas notas dice más que una repetida en muchas.
    def peso(palabra):
        return math.log(len(notas) / sum(palabra in n["claves"] or palabra in n["claves_texto"] for n in notas))

    def puntaje(otra):
        propias = nota["claves"] | nota["claves_texto"]
        ajenas = otra["claves"] | otra["claves_texto"]
        titulo = nota["claves"] & otra["claves"]
        comunes = sum(peso(p) * (2 if p in titulo else 1) for p in sorted(propias & ajenas))
        return comunes + 3 * (sin_acentos(nota["tema"]) == sin_acentos(otra["tema"]))

    otras = [n for n in notas if n is not nota]
    return sorted(otras, key=lambda n: (puntaje(n), n["fecha"]), reverse=True)[:3]


def metadatos(nota, texto):
    url = SITIO + quote(nota["href"])
    imagen = SITIO + quote(nota["imagen"])
    titulo = plano(buscar(r"<h1[^>]*>(.*?)</h1>", texto, nota["href"]))
    descripcion = html.unescape(buscar(r'<meta name="description" content="([^"]*)"', texto, nota["href"]))
    empresa = {"@type": "Organization", "name": "Zabala Repuestos", "url": SITIO}
    datos = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": titulo,
        "description": descripcion,
        "image": imagen,
        "datePublished": nota["fecha"],
        "inLanguage": "es-AR",
        "mainEntityOfPage": url,
        "author": empresa,
        "publisher": {**empresa, "logo": {"@type": "ImageObject", "url": SITIO + "img/zabala-favicon-180.png"}},
    }
    esc = html.escape
    ld = json.dumps(datos, ensure_ascii=False).replace("<", "\\u003c")
    return "".join([
        f'<link rel="canonical" href="{url}">',
        '<meta property="og:type" content="article"><meta property="og:site_name" content="Zabala Repuestos">',
        '<meta property="og:locale" content="es_AR">',
        f'<meta property="og:url" content="{url}"><meta property="og:title" content="{esc(titulo)}">',
        f'<meta property="og:description" content="{esc(descripcion)}"><meta property="og:image" content="{imagen}">',
        f'<meta property="article:published_time" content="{nota["fecha"]}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<script type="application/ld+json">{ld}</script>',
    ])


def armar_indice(texto):
    """Pone un id a cada h2 del artículo y devuelve el texto y el índice."""
    inicio = texto.index('<div class="article-content">')
    fin = texto.index('<nav class="article-end"', inicio)
    titulos = []

    def con_id(m):
        titulo = plano(m.group(1))
        base = "s-" + re.sub(r"[^a-z0-9]+", "-", sin_acentos(titulo)).strip("-")
        ident, n = base, 2
        while ident in [t[0] for t in titulos]:
            ident, n = f"{base}-{n}", n + 1
        titulos.append((ident, titulo))
        return f'<h2 id="{ident}">{m.group(1)}</h2>'

    cuerpo = re.sub(r'<h2(?: id="s-[^"]*")?>(.*?)</h2>', con_id, texto[inicio:fin], flags=re.S)
    texto = texto[:inicio] + cuerpo + texto[fin:]
    if len(titulos) < 3:
        return texto, ""
    items = "".join(f'<li><a href="#{i}">{html.escape(t, quote=False)}</a></li>' for i, t in titulos)
    return texto, f'<details class="article-toc"><summary>En esta nota</summary><ol>{items}</ol></details>'


def busquedas(nota):
    texto = sin_acentos(plano(nota["tarjeta"].partition("<h3>")[2]))
    reglas = MARCAS + (SISTEMAS if sin_acentos(nota["tema"]) in TEMAS_DE_TALLER else [])
    enlaces = "".join(
        f'<a href="../catalogo.html?q={quote(consulta)}">{nombre}</a>'
        for patron, nombre, consulta in reglas if re.search(patron, texto)
    )
    return f'<p class="article-parts"><span>Repuestos en el catálogo:</span>{enlaces}</p>' if enlaces else ""


def aviso(nota, texto):
    titulo = plano(buscar(r"<h1[^>]*>(.*?)</h1>", texto, nota["href"]))
    url = SITIO + quote(nota["href"])
    consulta = quote(f"Hola Zabala Repuestos, leí la nota «{titulo}» y quiero consultar por un repuesto.")
    compartir = quote(f"{titulo} {url}")
    return (
        '<aside class="article-cta" aria-label="Consultar por un repuesto"><div><strong>¿Buscás un repuesto para tu camión?</strong>'
        "<p>Pasanos marca, modelo y la pieza que necesitás.</p>"
        f"{busquedas(nota)}</div>"
        '<div class="article-cta-actions">'
        f'<a class="btn btn-primary" href="https://wa.me/{WHATSAPP}?text={consulta}" target="_blank" rel="noopener noreferrer">Consultar por WhatsApp</a>'
        '<a class="btn btn-secondary" href="../catalogo.html">Ver catálogo</a></div></aside>'
        f'<p class="article-share"><span>Compartir:</span><a href="https://wa.me/?text={compartir}" target="_blank" rel="noopener noreferrer">WhatsApp</a>'
        f'<a href="https://www.facebook.com/sharer/sharer.php?u={quote(url, safe="")}" target="_blank" rel="noopener noreferrer">Facebook</a>'
        f'<button type="button" data-copiar="{url}" hidden>Copiar enlace</button></p>'
    )


def seccion_relacionadas(nota, notas):
    tarjetas = "".join(
        n["tarjeta"].replace('href="blog HTMLs/', 'href="').replace('src="assets/', 'src="../assets/')
        for n in relacionadas(nota, notas)
    )
    return (
        '<section class="article-more" aria-labelledby="mas-notas"><h2 id="mas-notas">Seguí leyendo</h2>'
        f'<div class="blog-grid">{tarjetas}</div></section>'
    )


def actualizar_articulo(nota, notas, pie):
    ruta = RAIZ / nota["href"]
    texto = leer(ruta)
    # Se quita lo generado en una corrida anterior y las etiquetas que se reemplazan.
    texto = re.sub(r"<!-- blog:([\w-]+) -->.*?<!-- /blog:\1 -->", "", texto, flags=re.S)
    texto = re.sub(r'[ \t]*<meta property="(?:og:[\w:]+|article:published_time)" content="[^"]*">(?:\r?\n)?', "", texto)
    texto = re.sub(r"style\.css(\?v=\d+)?", f"style.css?v={VERSION_CSS}", texto)

    texto, reemplazos = re.subn(
        r'(<p class="article-update">.*?)(</p>)',
        lambda m: m.group(1) + bloque("lectura", " · " + nota["lectura"].replace(" ", "&nbsp;")) + m.group(2),
        texto, count=1, flags=re.S)
    if not reemplazos:
        raise SystemExit(f"Falta la fecha de publicación en {nota['href']}")

    texto, indice = armar_indice(texto)
    if indice:
        texto = texto.replace('<div class="article-content">', bloque("indice", '<div class="article-body">' + indice) + '<div class="article-content">', 1)
        texto = texto.replace('<nav class="article-end"', bloque("cierre-indice", "</div>") + '<nav class="article-end"', 1)
    texto = texto.replace('<nav class="article-end"', bloque("aviso", aviso(nota, texto)) + '<nav class="article-end"', 1)
    # La hoja clara de lectura va desde el audio hasta el final del texto.
    texto = texto.replace('<section class="article-audio"', bloque("hoja", '<div class="article-sheet">') + '<section class="article-audio"', 1)
    antes, cierre, despues = texto.rpartition("</article>")
    texto = antes + bloque("cierre-hoja", "</div>") + bloque("relacionadas", seccion_relacionadas(nota, notas)) + cierre + despues
    texto = texto.replace("</main>", "</main>" + bloque("pie", pie + '<script src="../blog-articulo.js?v=2" defer></script>'), 1)
    texto = texto.replace("</head>", bloque("datos", metadatos(nota, texto)) + "</head>", 1)
    return guardar(ruta, texto)


def portada(indice, notas):
    """Las dos notas más nuevas que acompañan a la destacada."""
    destacada = buscar(r'class="blog-featured-card" href="([^"]+)"', indice, "la nota destacada")
    enlaces = []
    for n in [n for n in notas if n["href"] != destacada][:2]:
        enlaces.append(f'<a class="blog-cover-card" href="{n["href"]}"><img src="{n["imagen"]}" alt="">'
                       f'<span><small>{html.escape(n["tema"])}</small><strong>{html.escape(n["titulo"])}</strong></span></a>')
    indice = re.sub(r"style\.css\?v=\d+", f"style.css?v={VERSION_CSS}", indice)
    return re.sub(r"<!-- blog:portada -->.*?<!-- /blog:portada -->",
                  lambda _: bloque("portada", "".join(enlaces)), indice, flags=re.S)


def main():
    indice = leer(RAIZ / "blog.html")
    todas = leer_notas(indice)
    notas = [n for n in todas if (RAIZ / n["href"]).is_file()]
    for nota in todas:
        if nota not in notas:
            print("AVISO: figura en blog.html pero el archivo no existe:", nota["href"])
    listadas = {Path(n["href"]).name for n in notas}
    for archivo in sorted((RAIZ / "blog HTMLs").glob("*.html")):
        if archivo.name not in listadas:
            print("AVISO: el archivo existe pero no figura en blog.html:", archivo.name)
    if not notas:
        sys.exit("No se encontraron notas en blog.html")

    guardar(RAIZ / "blog.html", portada(indice, notas))

    pie = buscar(r'(<footer class="main-footer">.*?</footer>)', indice, "blog.html")
    pie = re.sub(r'href="(?!https?:|#)', 'href="../', pie)
    cambiados = sum(actualizar_articulo(n, notas, pie) for n in notas)

    ultima = max(n["fecha"] for n in notas)
    filas = [f"  <url><loc>{SITIO}{p}</loc>" + (f"<lastmod>{ultima}</lastmod>" if p == "blog.html" else "") + "</url>" for p in PAGINAS]
    filas += [f'  <url><loc>{SITIO}{quote(n["href"])}</loc><lastmod>{n["fecha"]}</lastmod></url>' for n in notas]
    guardar(RAIZ / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(filas) + "\n</urlset>\n")
    print(f"{len(notas)} notas revisadas, {cambiados} archivos actualizados, sitemap con {len(filas)} direcciones")


if __name__ == "__main__":
    main()
