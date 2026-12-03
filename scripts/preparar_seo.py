"""Prepara las páginas públicas y comprueba el sitemap de Sinteria Group.

El panel futuro debe generar una versión pública para este mismo flujo. Su
login, vistas previas y API van en admin.sinteriagroup.com con autenticación
y X-Robots-Tag: noindex, nofollow en sus respuestas. Mantener sus rutas fuera
del sitemap y conservar las URL públicas al editar contenido.
"""

import json
import re
import sys
from collections import deque
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit
from xml.etree import ElementTree as ET


ORIGIN = "https://sinteriagroup.com/"
BRAND = "Sinteria Group"
SITE = ORIGIN + "#sitio"
ORG = ORIGIN + "#sinteria-group"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
SERVICES = "servicios.html"
SYSTEMS = "sistema-personalizado.html"
INVENTORY = "sistemas-de-inventario.html"
WEB = "pagina-web-personalizada.html"

PAGES = {
    "index.html": (
        "Sinteria Group | Sistemas y diseño web en Perú",
        "Desarrollamos sistemas de inventario, automatizaciones en Google Sheets y páginas web a medida para negocios en Perú. Explora el demo y cotiza tu proyecto.",
        "",
    ),
    "servicios.html": (
        "Servicios de diseño web y sistemas en Perú | Sinteria Group",
        "Compara nuestras soluciones de diseño web, sistemas de inventario y automatización a medida para negocios en Perú. Revisa ejemplos y opciones de desarrollo.",
        "",
    ),
    "contacto.html": (
        "Contacto y cotizaciones en Perú | Sinteria Group",
        "Cuéntanos qué necesita tu negocio. Cotiza una página web, un sistema de inventario o una automatización a medida con Sinteria Group por WhatsApp.",
        "",
    ),
    WEB: (
        "Diseño de páginas web personalizadas en Perú | Sinteria Group",
        "Diseñamos páginas web para negocios en Perú, con catálogo, contacto por WhatsApp y diseño adaptable. Mira ejemplos para tiendas, hoteles, turismo y más.",
        "Diseño de páginas web personalizadas",
    ),
    SYSTEMS: (
        "Desarrollo de sistemas a medida en Perú | Sinteria Group",
        "Automatiza compras, pagos y reportes con un sistema a medida. Compara soluciones con Google Sheets y Apps Script, aplicaciones web y programas para Windows.",
        "Desarrollo de sistemas a medida",
    ),
    INVENTORY: (
        "Sistema de inventario y control de stock en Perú | Sinteria Group",
        "Controla productos, entradas, salidas, lotes y Kardex con un sistema de inventario a medida. Prueba el demo de stock y compara las modalidades.",
        "Desarrollo de sistemas de inventario",
    ),
    "web-para-ferreterias.html": (
        "Diseño web para ferreterías en Perú | Sinteria Group",
        "Muestra herramientas y materiales por categoría, publica promociones y recibe consultas de stock por WhatsApp. Explora nuestro ejemplo para ferreterías.",
        "Diseño web para ferreterías",
    ),
    "web-para-farmacias.html": (
        "Diseño web para farmacias y boticas | Sinteria Group",
        "Presenta el catálogo y horarios de tu botica, organiza categorías y facilita consultas por WhatsApp. Conoce un ejemplo adaptable a tu farmacia.",
        "Diseño web para farmacias y boticas",
    ),
    "web-para-tiendas-de-ropa.html": (
        "Diseño web para tiendas de ropa en Perú | Sinteria Group",
        "Presenta tus colecciones con fotos, tallas, colores y promociones. Explora un ejemplo de página web a medida para tiendas de ropa.",
        "Diseño web para tiendas de ropa",
    ),
    "web-para-productoras.html": (
        "Diseño web para productoras audiovisuales | Sinteria Group",
        "Crea un portafolio para mostrar videos, organizar tus servicios de producción y recibir solicitudes de cotización. Mira el diseño de ejemplo.",
        "Diseño web para productoras audiovisuales",
    ),
    "web-para-shows-infantiles.html": (
        "Diseño web para eventos y shows infantiles | Sinteria Group",
        "Publica paquetes, fotos y servicios de animación. Explora una web de ejemplo para fiestas infantiles y recibe consultas sobre fechas y reservas.",
        "Diseño web para eventos y shows infantiles",
    ),
    "web-para-djs.html": (
        "Diseño web para DJs y eventos en Perú | Sinteria Group",
        "Muestra tus mezclas y equipos, explica tus servicios de DJ y recibe consultas sobre disponibilidad. Explora nuestro ejemplo de página para eventos.",
        "Diseño web para DJs",
    ),
    "web-para-hoteles.html": (
        "Diseño web para hoteles y hospedajes | Sinteria Group",
        "Presenta habitaciones, servicios y ubicación de tu hospedaje. Mira un diseño web para hoteles con galería y consultas de reserva.",
        "Diseño web para hoteles y hospedajes",
    ),
    "web-para-agencias-de-turismo.html": (
        "Diseño web para agencias de turismo en Perú | Sinteria Group",
        "Organiza destinos, itinerarios y paquetes para que tus viajeros sepan qué incluye cada salida. Explora un ejemplo de diseño para agencias de turismo.",
        "Diseño web para agencias de turismo",
    ),
    "legal.html": (
        "Políticas de privacidad, cookies y términos | Sinteria Group",
        "Consulta cómo Sinteria Group trata los datos de consultas y cotizaciones, además de sus términos, política de cookies y canales de reclamos.",
        "",
    ),
}

# Se conservan las direcciones que Google y enlaces antiguos ya conocen.
# El contenido de cada ficha responde a un proceso distinto.
SPECIALTIES = {
    "sistema-inventarios-google-sheets.html": {
        "name": "Inventario en Google Sheets",
        "title": "Sistema de inventario en Google Sheets | Sinteria Group",
        "description": "Controla existencias, entradas y salidas en Google Sheets. Diseñamos inventarios a medida con Apps Script para pequeños almacenes y negocios en Perú.",
        "parent": INVENTORY,
        "parent_name": "Sistemas de inventario",
        "intro": "Consulta el stock desde el navegador y registra movimientos con formularios conectados a Google Sheets. El diseño parte de tus códigos, almacenes y reglas de trabajo.",
        "topics": (
            ("Ordena el catálogo", "Unifica códigos, nombres, unidades y categorías. Puedes mantener la hoja como respaldo y usar una pantalla de consulta para el equipo."),
            ("Registra cada movimiento", "Captura entradas, salidas y ajustes con su fecha, cantidad y responsable. El historial permite revisar cómo se obtuvo el saldo."),
            ("Detecta cuándo reponer", "Define un mínimo por producto y consulta los pendientes de reposición antes de comprar. Decide si necesitas lotes, códigos de barras o varias ubicaciones."),
        ),
        "decision": "Si varios usuarios registran movimientos al mismo tiempo o manejas muchos productos por sede, revisamos si conviene trabajar con una aplicación web independiente.",
        "related": (INVENTORY, "automatizacion-google-sheets-apps-script.html"),
    },
    "automatizacion-google-sheets-apps-script.html": {
        "name": "Automatización en Google Sheets y Apps Script",
        "title": "Automatización con Google Sheets y Apps Script | Sinteria Group",
        "description": "Automatiza registros, validaciones y reportes en Google Sheets con Apps Script. Integra formularios y avisos adaptados al proceso de tu negocio.",
        "parent": SYSTEMS,
        "parent_name": "Sistemas personalizados",
        "intro": "Si tu equipo repite tareas en una hoja de cálculo, podemos convertirlas en acciones, formularios o reportes automáticos sobre los datos que ya tienes.",
        "topics": (
            ("Recoge datos con orden", "Define campos obligatorios, listas y validaciones para que cada registro llegue a la hoja correcta con la información que necesita tu operación."),
            ("Reduce las tareas repetitivas", "Automatiza consolidaciones, cálculos y avisos cuando cambie un estado. Cada aprobación puede conservar su fecha y responsable."),
            ("Entrega reportes claros", "Prepara reportes por fecha, sede o estado para evitar copiar y filtrar datos manualmente en cada cierre."),
        ),
        "decision": "Revisamos el volumen de registros, la frecuencia de ejecución y los permisos de la cuenta antes de elegir qué procesos conviene automatizar con Apps Script.",
        "related": (SYSTEMS, "sistema-inventarios-google-sheets.html"),
    },
    "sistema-compras-requerimientos.html": {
        "name": "Sistema de compras y requerimientos",
        "title": "Sistema de compras y requerimientos en Perú | Sinteria Group",
        "description": "Centraliza solicitudes, cotizaciones, aprobaciones y órdenes de compra. Sinteria Group desarrolla un sistema de compras a la medida de tu operación.",
        "parent": SYSTEMS,
        "parent_name": "Sistemas personalizados",
        "intro": "Sigue cada pedido interno desde que una sede registra el requerimiento hasta que el proveedor entrega los productos y el equipo valida su recepción.",
        "topics": (
            ("Consolida solicitudes", "Reúne las necesidades por sede y fecha de atención. Cada solicitud conserva sus cantidades y su estado para que el equipo sepa qué sigue pendiente."),
            ("Compara cotizaciones", "Registra precios, plazos y costos de entrega de cada proveedor. Guarda la decisión de compra y vincula la orden con el requerimiento original."),
            ("Controla la recepción", "Comprueba cantidades recibidas y entregas parciales. Consulta qué pedidos siguen por recibir o pagar sin revisar varias hojas de cálculo."),
        ),
        "decision": "El alcance puede incluir permisos de aprobación por rol, archivos de cotización y conexión con el inventario según cómo trabaja tu equipo.",
        "related": (SYSTEMS, INVENTORY),
    },
    "sistema-prestamos-pagos.html": {
        "name": "Sistema de control de cuotas y pagos",
        "title": "Sistema de control de cuotas y pagos en Perú | Sinteria Group",
        "description": "Organiza cronogramas, pagos parciales y saldos pendientes con un sistema a medida para registrar cuotas y cobranzas de tu negocio.",
        "parent": SYSTEMS,
        "parent_name": "Sistemas personalizados",
        "intro": "Centraliza las cuentas pendientes y registra abonos para saber qué cuotas vencen, cuáles fueron pagadas y qué saldo falta cobrar.",
        "topics": (
            ("Organiza el cronograma", "Registra vencimientos y montos por cliente o cuenta. Filtra la cartera por fecha y estado para preparar el seguimiento."),
            ("Registra abonos y referencias", "Aplica pagos completos o parciales y guarda el comprobante o número de operación cuando tu proceso lo requiera."),
            ("Consulta saldos y atrasos", "Revisa el historial de movimientos y prepara reportes de lo cobrado y lo pendiente por periodo."),
        ),
        "decision": "El sistema se adapta a tus reglas de registro y acceso. Podemos partir de una hoja de control existente e importar los saldos iniciales que decidas conservar.",
        "related": (SYSTEMS, "automatizacion-google-sheets-apps-script.html"),
    },
}

EXAMPLE_GUIDANCE = {
    "web-para-ferreterias.html": ("Qué mostrar en la web de tu ferretería", "Empieza por las familias que tus clientes piden con más frecuencia. Para cada producto, puedes indicar marca, medida o presentación y ofrecer una consulta directa de disponibilidad. Las fichas también pueden indicar si atiendes ventas al por mayor o despachos por zona."),
    "web-para-farmacias.html": ("Cómo presentar tu farmacia o botica en internet", "Haz fáciles de encontrar los horarios, la ubicación y los canales de consulta. Puedes organizar categorías de cuidado personal y bienestar según tu catálogo, con información adaptada a los productos que comercializas."),
    "web-para-tiendas-de-ropa.html": ("Qué necesitan ver tus clientes antes de elegir una prenda", "Organiza tus colecciones por tipo de prenda y agrega fotos claras, tallas, colores y condiciones de entrega. Si cambias de colección seguido, podemos definir un flujo para actualizar el catálogo."),
    "web-para-productoras.html": ("Cómo organizar el portafolio de una productora", "Agrupa proyectos por tipo de producción y explica en cada ficha qué servicio realizaste. Una consulta de cotización puede pedir el formato, la fecha y el lugar para recibir solicitudes con información suficiente."),
    "web-para-shows-infantiles.html": ("Qué incluir en una web para fiestas y animación", "Explica cuánto dura cada paquete, qué actividades incluye y en qué zonas atiendes. Una consulta de reserva puede pedir fecha, distrito y número estimado de invitados para coordinar la disponibilidad."),
    "web-para-djs.html": ("Cómo presentar tus servicios de DJ en tu propia web", "Diferencia fiestas privadas, bodas y eventos corporativos. Puedes incluir muestras de tus mezclas, el equipo de sonido y un canal para consultar fecha, ubicación y duración del evento."),
    "web-para-hoteles.html": ("Cómo ayudar al huésped a elegir una habitación", "Incluye fotos, capacidad, servicios y horarios de entrada y salida. Muestra la ubicación y permite consultar disponibilidad con fecha de llegada, fecha de salida y número de huéspedes."),
    "web-para-agencias-de-turismo.html": ("Cómo presentar paquetes y destinos turísticos", "En cada salida, explica la duración, el itinerario, el punto de encuentro y lo que incluye el paquete. Las consultas pueden pedir fecha y número de viajeros para preparar una propuesta."),
}


def page_url(path):
    return ORIGIN if path == "index.html" else ORIGIN + path


def seo_fields(path):
    if path in SPECIALTIES:
        service = SPECIALTIES[path]
        return service["title"], service["description"], service["name"]
    return PAGES[path]


def breadcrumb(path, label):
    if path in SPECIALTIES:
        service = SPECIALTIES[path]
        trail = [(SERVICES, "Servicios"), (service["parent"], service["parent_name"])]
    elif path in EXAMPLE_GUIDANCE:
        trail = [(SERVICES, "Servicios"), (WEB, "Páginas web personalizadas")]
    elif path in {SYSTEMS, INVENTORY, WEB}:
        trail = [(SERVICES, "Servicios")]
    else:
        return None
    trail.append((path, label))
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": text, "item": page_url(route)}
            for i, (route, text) in enumerate(trail, start=1)
        ],
    }


def set_meta(head, attribute, name, content):
    entry = f'<meta {attribute}="{name}" content="{escape(content, quote=True)}">'
    pattern = rf'<meta {attribute}="{re.escape(name)}" content="[^"]*">'
    if re.search(pattern, head, re.I):
        return re.sub(pattern, lambda _: entry, head, count=1, flags=re.I)
    return head.replace("</head>", "  " + entry + "\n</head>", 1)


def apply_metadata(page, path):
    title, description, label = seo_fields(path)
    url = page_url(path)
    head, closing, body = page.partition("</head>")
    if not closing:
        raise ValueError(f"Falta el cierre del encabezado de {path}.")
    head += closing
    head = re.sub(r"<title>[\s\S]*?</title>", lambda _: f"<title>{escape(title)}</title>", head, count=1)
    head = re.sub(
        r'<link rel="canonical" href="[^"]+">',
        lambda _: f'<link rel="canonical" href="{url}">',
        head, count=1,
    )
    for key, value in {"description": description, "twitter:card": "summary_large_image",
                       "twitter:title": title, "twitter:description": description}.items():
        head = set_meta(head, "name", key, value)
    for key, value in {"og:title": title, "og:description": description,
                       "og:url": url, "og:site_name": BRAND}.items():
        head = set_meta(head, "property", key, value)

    # La portada incluye WebSite y Organization con identificadores estables.
    if path == "index.html":
        return head + body

    node = {
        "@type": "ContactPage" if path == "contacto.html" else "WebPage",
        "@id": url + "#pagina", "url": url, "name": title, "description": description,
        "inLanguage": "es-PE", "isPartOf": {"@id": SITE},
    }
    graph = [node]
    if label:
        service = {
            "@type": "Service", "@id": url + "#servicio", "url": url,
            "name": label, "serviceType": label, "description": description,
            "provider": {"@id": ORG}, "areaServed": {"@type": "Country", "name": "Perú"},
        }
        node["mainEntity"] = {"@id": service["@id"]}
        graph.append(service)
    trail = breadcrumb(path, label)
    if trail:
        trail["@id"] = url + "#ruta"
        node["breadcrumb"] = {"@id": trail["@id"]}
        graph.append(trail)
    if path in SPECIALTIES:
        head = re.sub(r'<script type="application/ld\+json">[\s\S]*?</script>', "", head, flags=re.I)
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c")
    return head.replace("</head>", f'  <script type="application/ld+json">{data}</script>\n</head>', 1) + body


def section(title, text, cards=""):
    return (
        '<section class="section-pad"><div class="shell">\n'
        f'  <div class="section-heading"><h2>{escape(title)}</h2><p>{escape(text)}</p></div>\n'
        + cards + "\n</div></section>\n"
    )


def link_list(paths):
    return "\n".join(
        f'<li><a class="text-link" href="/{path}">{escape(seo_fields(path)[2])} →</a></li>'
        for path in paths
    )


def render_specialty(template, record):
    name = escape(record["name"])
    parent = escape(record["parent_name"])
    contact = "https://wa.me/51932280554?text=" + quote(f"Hola, Sinteria Group. Quisiera cotizar {record['name'].lower()} para mi negocio.")
    cards = "\n".join(
        f'<article class="module-card"><h3>{escape(title)}</h3><p>{escape(text)}</p></article>'
        for title, text in record["topics"]
    )
    main = f'''<main id="contenido" tabindex="-1">
<section class="section-pad">
  <div class="shell">
    <nav class="breadcrumbs" aria-label="Ruta de navegación">
      <ol><li><a href="/servicios.html">Servicios</a></li><li><a href="/{record["parent"]}">{parent}</a></li><li aria-current="page">{name}</li></ol>
    </nav>
    <div class="section-heading">
      <h1 class="title-xl">{name}</h1>
      <p>{escape(record["intro"])}</p>
    </div>
    <a class="btn btn-primary" href="{contact}" target="_blank" rel="noopener noreferrer">Cotizar por WhatsApp</a>
  </div>
</section>
<section class="section-pad">
  <div class="shell">
    <div class="section-heading"><h2>Qué puedes gestionar</h2></div>
    <div class="service-grid">
      {cards}
    </div>
    <div class="section-heading"><p>{escape(record["decision"])}</p></div>
  </div>
</section>
{section("Otras soluciones para tu negocio", "Revisa las herramientas que puedes conectar con este proceso.", f"<ul>{link_list(record['related'])}</ul>")}
</main>'''
    return re.sub(r"<main\b[\s\S]*?</main>", lambda _: main, template, count=1)


class PublicPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonicals = []
        self.descriptions = []
        self.title = ""
        self.links = []
        self.robot_rules = []
        self.has_heading = False
        self.in_title = False
        self.refreshes = False

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.has_heading = True
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
            self.canonicals.append(attrs.get("href"))
        if tag == "meta":
            if attrs.get("name", "").lower() in {"robots", "googlebot"}:
                self.robot_rules.append(attrs.get("content", "").lower())
            if attrs.get("name", "").lower() == "description":
                self.descriptions.append(attrs.get("content", ""))
            if attrs.get("http-equiv", "").lower() == "refresh":
                self.refreshes = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, text):
        if self.in_title:
            self.title += text


def validate(pages):
    parsed = {}
    titles, descriptions = set(), set()
    for path, source in pages.items():
        page = PublicPage()
        page.feed(source)
        if page.canonicals != [page_url(path)] or page.refreshes or any(re.search(r"\bnoindex\b|\bnone\b", r) for r in page.robot_rules):
            raise ValueError(f"{path} no puede incluirse en el sitemap porque su canonical, redirección o política de indexación no coincide.")
        if not page.title.strip() or page.title in titles or not page.has_heading or len(page.descriptions) != 1:
            raise ValueError(f"Encabezado, título o descripción incompletos en {path}.")
        description = page.descriptions[0]
        if not description.strip() or description in descriptions:
            raise ValueError(f"Descripción vacía o repetida en {path}.")
        titles.add(page.title)
        descriptions.add(description)
        parsed[path] = page

    visited = set()
    pending = deque(["index.html"])
    while pending:
        path = pending.popleft()
        if path in visited:
            continue
        visited.add(path)
        for href in parsed[path].links:
            url = urlsplit(urljoin(page_url(path), unescape(href)))
            linked = url.path.lstrip("/") or "index.html"
            if url.scheme == "https" and url.netloc == "sinteriagroup.com" and linked in parsed and linked not in visited:
                pending.append(linked)
    if missing := set(pages) - visited:
        raise ValueError("Faltan enlaces públicos a " + ", ".join(sorted(missing)))


def prepare(folder):
    pages = {path: (folder / path).read_text(encoding="utf-8") for path in PAGES}
    for path, record in SPECIALTIES.items():
        pages[path] = render_specialty(pages[SYSTEMS], record)
    for path, (title, guidance) in EXAMPLE_GUIDANCE.items():
        pages[path] = pages[path].replace("</main>", section(title, guidance) + "</main>", 1)
    for path, related in {
        SYSTEMS: ("automatizacion-google-sheets-apps-script.html", "sistema-compras-requerimientos.html", "sistema-prestamos-pagos.html"),
        INVENTORY: ("sistema-inventarios-google-sheets.html",),
    }.items():
        content = section("Soluciones por proceso", "Conoce qué puedes registrar y cómo puede adaptarse cada sistema a tu negocio.", f"<ul>{link_list(related)}</ul>")
        pages[path] = pages[path].replace("</main>", content + "</main>", 1)
    pages = {path: apply_metadata(source, path) for path, source in pages.items()}
    validate(pages)
    for path, source in pages.items():
        (folder / path).write_text(source, encoding="utf-8")

    sitemap = ET.Element("urlset", {"xmlns": SITEMAP_NS})
    for path in pages:
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = page_url(path)
    ET.indent(sitemap, space="  ")
    ET.ElementTree(sitemap).write(folder / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (folder / "sitemap.txt").write_text("".join(page_url(path) + "\n" for path in pages), encoding="utf-8")
    print(f"SEO público: {len(pages)} páginas con URL principal, metadatos únicos y enlaces internos.")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
