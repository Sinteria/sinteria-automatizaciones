"""Genera HTML público a partir de una revisión aprobada en el panel.

El HTML y su sitemap se crean antes de publicar en Pages. Cloudflare no
interviene al cargar contenido público, salvo al enviar una visita o reclamo.
"""

import argparse
import hashlib
import json
import re
from collections import Counter
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

OFFICIAL = "https://sinteriagroup.com"
PANEL = "https://admin.sinteriagroup.com"
PUBLISHER = "https://sinteria-panel.contacto-sinteria.workers.dev"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
OLD_PHONE = "51932280554"
OLD_EMAIL = "contacto.sinteria@gmail.com"
OLD_RUC = "10742038551"
SITE_NAME = "Sinteria Group"
SHARED_LOGO = "/sinteria-group-brand.webp"
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
SKIP = set("script style svg template code pre".split())
IMAGE_IDS = re.compile(r"[0-9a-f]{64}")
SECTIONS = {"header": "Encabezado", "footer": "Pie de página", "nav": "Navegación", "main": "Contenido"}
HEADINGS = {"h1", "h2", "h3", "h4"}
ONE_MB = 1_000_000
PRICE = ("Básico", "Intermedio", "Avanzado")
PUBLIC_TEMPLATES = {'libro.js': "(function () {\n  const form = document.getElementById('reclamo');\n  const status = document.getElementById('respuesta');\n  const receipt = document.getElementById('copia');\n  const details = document.getElementById('detalle-copia');\n  const submit = form.querySelector('button[type=submit]');\n  const requestId = crypto.randomUUID();\n  document.getElementById('imprimir').addEventListener('click', () => window.print());\n  form.addEventListener('submit', async (event) => {\n    event.preventDefault();\n    submit.disabled = true;\n    status.textContent = 'Registrando tu solicitud…';\n    const data = Object.fromEntries(new FormData(form));\n    data.receiptRequest = requestId;\n    try {\n      const reply = await fetch('__PANEL__/publico/libro?v=__REVISION__', {\n        method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: JSON.stringify(data),\n        credentials: 'omit', cache: 'no-store',\n      });\n      const payload = await reply.json();\n      if (!reply.ok || !payload.number) throw new Error(payload.error || 'El registro aún no se pudo confirmar.');\n      const entries = [\n        ['Hoja N.º', payload.number], ['Fecha de registro', payload.date],\n        ['Proveedor', payload.provider], ['RUC', payload.ruc], ['Domicilio del proveedor', payload.providerAddress],\n        ['Consumidor', data.name], ['Documento', data.documentType + ' ' + data.document],\n        ['Domicilio', data.address], ['Correo', data.email], ['Teléfono', data.phone || '—'],\n        ['Representante', data.guardian || '—'], ['Tipo', data.kind], ['Bien contratado', data.itemType],\n        ['Descripción', data.item], ['Monto en soles', data.amount || '—'], ['Detalle', data.detail],\n        ['Pedido', data.request], ['Copia por correo', data.emailCopy ? 'Solicitada' : 'No solicitada'],\n      ];\n      details.replaceChildren();\n      for (const [label, value] of entries) {\n        const dt = document.createElement('dt'), dd = document.createElement('dd');\n        dt.textContent = label;\n        dd.textContent = value;\n        details.append(dt, dd);\n      }\n      form.hidden = true;\n      receipt.hidden = false;\n      status.textContent = 'Registro confirmado. Guarda la hoja ' + payload.number + ' para el seguimiento.';\n      form.reset();\n    } catch (error) {\n      status.textContent = error.message;\n      submit.disabled = false;\n    }\n  });\n}());\n", 'libro.html': '<!doctype html>\n<html lang="es-PE">\n<head>\n  <meta charset="utf-8">\n  <meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'self\'; style-src \'self\'; img-src \'self\'; font-src \'self\'; connect-src __PANEL__; object-src \'none\'; base-uri \'none\'; form-action \'none\'">\n  <meta name="robots" content="noindex, follow">\n  <meta name="viewport" content="width=device-width, initial-scale=1">\n  <meta name="referrer" content="no-referrer">\n  <link rel="stylesheet" href="/sinteria-group-sinteria.css">\n  <link rel="stylesheet" href="/sinteria-group-legal.css">\n  <link rel="stylesheet" href="/sinteria-libro.css">\n  <title>Libro de Reclamaciones | Sinteria Group</title>\n  <script src="/sinteria-libro.js" defer></script>\n</head>\n<body class="legal-page libro-page">\n  <main class="legal-wrap">\n    <h1>Libro de Reclamaciones</h1>\n    <p><strong>__NOMBRE__</strong><br>RUC __RUC__<br>__DOMICILIO__</p>\n    <p>Completa los datos para registrar tu queja o reclamo. Al finalizar recibirás un número de hoja y podrás imprimir tu copia.</p>\n    <form id="reclamo">\n      <fieldset>\n        <legend>Datos de la persona consumidora</legend>\n        <p><label>Nombres y apellidos <input name="name" autocomplete="name" maxlength="120" required></label></p>\n        <p><label>Tipo de documento <select name="documentType" required><option>DNI</option><option>CE</option><option>Pasaporte</option></select></label></p>\n        <p><label>Número de documento <input name="document" maxlength="20" required></label></p>\n        <p><label>Domicilio <input name="address" autocomplete="street-address" maxlength="200" required></label></p>\n        <p><label>Teléfono <input name="phone" type="tel" autocomplete="tel" maxlength="22"></label></p>\n        <p><label>Correo electrónico <input name="email" type="email" autocomplete="email" maxlength="150" required></label></p>\n        <p><label>Representante si la persona consumidora es menor de edad <input name="guardian" maxlength="130"></label></p>\n      </fieldset>\n      <fieldset>\n        <legend>Producto o servicio</legend>\n        <p><label>Tipo <select name="itemType" required><option>Servicio</option><option>Producto</option></select></label></p>\n        <p><label>Monto reclamado en soles <input name="amount" type="number" min="0" max="100000000" step="0.01"></label></p>\n        <p><label>Descripción o referencia <input name="item" maxlength="230" required></label></p>\n      </fieldset>\n      <fieldset>\n        <legend>Detalle y pedido</legend>\n        <p><label>Clase <select name="kind" required><option>Reclamo</option><option>Queja</option></select></label></p>\n        <p>Un reclamo se refiere al producto o servicio. Una queja se refiere al malestar por la atención u otro aspecto que no corresponde al producto o servicio.</p>\n        <p><label>Cuéntanos lo ocurrido <textarea name="detail" maxlength="3000" rows="5" required></textarea></label></p>\n        <p><label>Indica qué solución solicitas <textarea name="request" maxlength="1500" rows="4" required></textarea></label></p>\n        <p><label><input type="checkbox" name="emailCopy"> Solicito que me envíen una copia por correo.</label></p>\n        <input name="website" type="text" tabindex="-1" autocomplete="off" hidden>\n      </fieldset>\n      <p>Usaremos estos datos para registrar y atender tu solicitud. Consulta nuestra <a href="/legal.html#privacidad">política de privacidad</a>.</p>\n      <button type="submit">Registrar y obtener mi copia</button>\n    </form>\n    <p id="respuesta" role="status" aria-live="polite"></p>\n    <section id="copia" hidden>\n      <button type="button" id="imprimir">Imprimir o guardar como PDF</button>\n      <h2>Hoja de Reclamación</h2>\n      <dl id="detalle-copia"></dl>\n      <p>El plazo de atención es de quince días hábiles.</p>\n    </section>\n    <p><a href="/">Volver a Sinteria Group</a></p>\n  </main>\n</body>\n</html>\n', 'visitas.js': "(function () {\n  if (document.visibilityState === 'prerender' || navigator.globalPrivacyControl || navigator.doNotTrack === '1') return;\n  const route = window.location.pathname;\n  if (route === '/libro-reclamaciones.html') return;\n  let source = 'directo';\n  if (document.referrer) {\n    try {\n      const referrer = new URL(document.referrer);\n      if (referrer.origin === window.location.origin) source = 'interno';\n      else if (/(^|\\.)google\\.(?:com(?:\\.[a-z]{2})?|[a-z]{2})$/.test(referrer.hostname)) source = 'google';\n      else if (/(^|\\.)(?:bing\\.com|yahoo\\.com|duckduckgo\\.com|ecosia\\.org|search\\.brave\\.com)$/.test(referrer.hostname)) source = 'busqueda';\n      else if (/(^|\\.)(?:facebook\\.com|instagram\\.com|tiktok\\.com|linkedin\\.com|x\\.com|youtube\\.com|whatsapp\\.com|t\\.co|wa\\.me)$/.test(referrer.hostname)) source = 'redes';\n      else source = 'enlaces';\n    } catch {\n      source = 'directo';\n    }\n  }\n  const payload = JSON.stringify({ page: route, source });\n  const endpoint = '__PANEL__/publico/visita?v=__REVISION__';\n  if (navigator.sendBeacon && navigator.sendBeacon(endpoint, payload)) return;\n  fetch(endpoint, {\n    method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: payload,\n    credentials: 'omit', keepalive: true,\n  }).catch(() => {});\n}());\n", 'libro.css': '.libro-page form{display:grid;gap:1rem;margin-top:1.7rem}\n.libro-page fieldset{background:white;border:1px solid #bbcee3;border-radius:.85rem;padding:1rem}\n.libro-page legend{padding:0 .4rem;font-weight:750}\n.libro-page label{font-weight:650;display:grid;gap:.3rem}\n.libro-page input:not([type=checkbox]),.libro-page select,.libro-page textarea{font:inherit;color:#102440;border:1px solid #a5bbd5;border-radius:.45rem;padding:.55rem;width:100%;background:#fafdff}\n.libro-page textarea{resize:vertical}\n.libro-page label:has(input[type=checkbox]){display:flex;align-items:center;gap:.55rem}\n.libro-page button{width:max-content;max-width:100%;color:#fff;background:#0754be;border:none;border-radius:.6rem;padding:.7rem .9rem;font:inherit;font-weight:720;cursor:pointer}\n.libro-page dt{font-weight:750}\n.libro-page dd{margin:0 0 .8rem;white-space:pre-wrap;overflow-wrap:anywhere}\n.libro-page [hidden]{display:none!important}\n@media print{.libro-page main{width:100%;padding:0}.libro-page button,.libro-page form,.libro-page main>p:first-of-type,.libro-page main>p:last-of-type,.libro-page #respuesta{display:none!important}.libro-page{background:#fff;color:#000}.libro-page #copia{margin:0;border:none}}\n'}


def compact(value):
    return " ".join(value.split())


def json_text(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def url_ok(value, allow_local=False):
    if not value or any(ch.isspace() for ch in value) or "\\" in value:
        return False
    if allow_local and value.startswith("/") and not value.startswith("//"):
        return True
    url = urlsplit(value)
    return url.scheme == "https" and bool(url.hostname) and not (url.username or url.password)


def asset_path(asset):
    if not IMAGE_IDS.fullmatch(asset):
        raise ValueError("El identificador de imagen no es válido.")
    return f"/fotos-sinteria/{asset}.webp"


class Element:
    def __init__(self, tag, attrs, at, end, selector, section):
        self.tag, self.attrs, self.at, self.end = tag, dict(attrs), at, end
        self.selector, self.section = selector, section
        self.children, self.counts = [], Counter()
        self.close = None


class PageFields(HTMLParser):
    def __init__(self, name, source):
        super().__init__(convert_charrefs=True)
        self.name, self.source = name, source
        self.positions = [0]
        self.positions.extend(m.end() for m in re.finditer("\n", source))
        self.root = Element("", [], 0, 0, "", "Contenido")
        self.stack = [self.root]
        self.fields, self.elements, self.pictures = [], {}, {}
        self.first_heading = ""
        self.feed(source)

    def char_position(self):
        line, column = self.getpos()
        return self.positions[line - 1] + column

    def inside_body(self):
        return any(node.tag == "body" for node in self.stack)

    def add(self, kind, node, value, **details):
        node.counts[kind] += 1
        fingerprint = f"{self.name}:{node.selector}:{kind}:{node.counts[kind]}:{value}"
        key = hashlib.sha256(fingerprint.encode()).hexdigest()[:24]
        public = {"key": key, "kind": kind, "value": value, "section": node.section}
        public.update(details)
        self.fields.append((public, node))
        return public

    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1]
        parent.counts[tag] += 1
        selector = f"{parent.selector}/{tag}[{parent.counts[tag]}]"
        at = self.char_position()
        node = Element(tag, attrs, at, at + len(self.get_starttag_text()), selector,
                       SECTIONS.get(tag, parent.section))
        parent.children.append(node)
        self.elements[selector] = node
        data = node.attrs
        if self.inside_body():
            if tag == "img" and data.get("src"):
                field = self.add("image", node, data["src"], alt=data.get("alt", ""), tag=tag)
                if parent.tag == "picture":
                    self.pictures[field["key"]] = tuple(e for e in parent.children if e.tag == "source")
            elif tag in {"video", "audio"} and data.get("src"):
                self.add("link", node, data["src"], title="Archivo multimedia", tag=tag)
            elif tag == "video" and data.get("poster"):
                self.add("poster", node, data["poster"], alt="", tag=tag)
            elif tag == "a" and url_ok(data.get("href", "")):
                dest = urlsplit(data["href"])
                if dest.hostname not in {"sinteriagroup.com", "wa.me", "api.whatsapp.com"}:
                    self.add("link", node, data["href"], title=data.get("aria-label", ""), tag=tag)
            for key, label in {"placeholder": "Ayuda del campo", "aria-label": "Etiqueta accesible", "title": "Título del elemento"}.items():
                if data.get(key) and tag not in {"img", "svg", "path", "use"}:
                    self.add("attribute", node, data[key], tag=tag, attribute=key, title=label)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                self.stack[i].close = self.char_position()
                if tag in HEADINGS:
                    node = self.stack[i]
                    label = compact(re.sub(r"<[^>]+>", "", self.source[node.end:node.close]))
                    if tag == "h1" and not self.first_heading:
                        self.first_heading = label
                    if label:
                        self.stack[i - 1].section = label[:110]
                del self.stack[i:]
                return

    def handle_data(self, data):
        if not self.inside_body() or any(n.tag in SKIP for n in self.stack):
            return
        if not any(c.isalnum() for c in data):
            return
        start = self.char_position()
        end = self.source.find("<", start)
        if end < 0:
            end = len(self.source)
        raw = self.source[start:end]
        left = len(raw) - len(raw.lstrip())
        right = len(raw.rstrip())
        if right > left:
            node = self.stack[-1]
            self.add("text", node, compact(data), tag=node.tag, start=start + left, end=start + right)

    def editable(self):
        return [{key: item[key] for key in item if key not in {"start", "end"}} for item, _ in self.fields]

    def apply(self, changes):
        patches = []
        opening = {}
        for field, node in self.fields:
            value = changes.get(field["key"])
            if value is None:
                continue
            kind = field["kind"]
            if kind == "text":
                patches.append((field["start"], field["end"], escape(value, quote=False)))
                continue
            attrs = opening.setdefault(node.at, (node, node.attrs.copy()))[1]
            if kind == "attribute":
                attrs[field["attribute"]] = value
            elif kind == "link":
                key = "href" if node.tag == "a" else "src"
                if value and url_ok(value, allow_local=True):
                    attrs[key] = value
                elif not value:
                    attrs.pop(key, None)
                    attrs["hidden"] = None
                    attrs["aria-hidden"] = "true"
                else:
                    raise ValueError("Un enlace tiene una dirección no admitida.")
            elif kind in {"image", "poster"}:
                if value.get("asset"):
                    path = asset_path(value["asset"])
                    attrs["src" if kind == "image" else "poster"] = path
                    attrs.pop("srcset", None)
                    attrs.pop("sizes", None)
                    for source in self.pictures.get(field["key"], ()):
                        source_attrs = opening.setdefault(source.at, (source, source.attrs.copy()))[1]
                        source_attrs["srcset"] = path
                        source_attrs.pop("sizes", None)
                        if "type" in source_attrs:
                            source_attrs["type"] = "image/webp"
                if kind == "image" and "alt" in value:
                    attrs["alt"] = value["alt"]
        for node, attrs in opening.values():
            encoded = "".join(f" {key}" if value is None else f' {key}="{escape(value, quote=True)}"'
                              for key, value in attrs.items())
            patches.append((node.at, node.end, f"<{node.tag}{encoded}>"))
        result = self.source
        for start, end, replacement in sorted(patches, reverse=True):
            result = result[:start] + replacement + result[end:]
        return result


def paths_for(folder):
    sitemap = ET.parse(folder / "sitemap.xml")
    paths = []
    for node in sitemap.findall(f".//{{{SITEMAP_NS}}}loc"):
        if not node.text.startswith(OFFICIAL + "/"):
            raise ValueError("El mapa del sitio apunta fuera de sinteriagroup.com.")
        paths.append(node.text[len(OFFICIAL) + 1:] or "index.html")
    return paths


def title_for(html):
    return compact(re.search(r"<title>(.*?)</title>", html, re.S).group(1))


def description_for(html):
    match = re.search(r'<meta name="description" content="([^"]+)"', html)
    return match.group(1) if match else ""


def manifest_for(pages, folder):
    backgrounds = sorted({
        path for file in folder.glob("sinteria-group-*.css")
        for path in re.findall(r'url\(\s*["\x27]?(/[^)"\x27\s]+\.(?:webp|png|jpg|svg))', file.read_text())
    })
    return {
        "pages": [{"path": path, "name": "Inicio" if path == "index.html" else title_for(page.source).split(" | ", 1)[0],
                   "title": title_for(page.source), "description": description_for(page.source),
                   "fields": page.editable()} for path, page in pages.items()],
        "backgrounds": backgrounds,
    }


def metadatos(html, fields):
    title = fields.get("title")
    description = fields.get("description")
    if title:
        html = re.sub(r"<title>[^<]+</title>", lambda _: f"<title>{escape(title)}</title>", html, count=1)
        html = re.sub(r'(<meta (?:name="twitter:title"|property="og:title") content=")[^"]*',
                      lambda match: match[1] + escape(title, quote=True), html)
    if description:
        html = re.sub(r'(<meta (?:name="description"|name="twitter:description"|property="og:description") content=")[^"]*',
                      lambda match: match[1] + escape(description, quote=True), html)

    def sync_schema(match):
        data = json.loads(match[2])
        for entry in data.get("@graph", [data]):
            if entry.get("@type") in {"WebPage", "ContactPage"}:
                if title:
                    entry["name"] = title
                if description:
                    entry["description"] = description
        return match[1] + json_text(data).replace("<", "\\u003c") + match[3]

    if title or description:
        html = re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)', sync_schema, html, flags=re.S)
    return html


def replace_profile(html, profile):
    phone = profile.get("phone", OLD_PHONE)
    email = profile.get("email", OLD_EMAIL)
    company = profile.get("company", SITE_NAME)
    ruc = profile.get("ruc", OLD_RUC)
    if not (re.fullmatch(r"\d{8,15}", phone) and re.fullmatch(r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,24}", email) and re.fullmatch(r"\d{11}", ruc)):
        raise ValueError("Los datos de contacto de la publicación no tienen el formato esperado.")
    html = html.replace(OLD_PHONE, phone).replace("+51 932 280 554", f"+{phone}").replace(OLD_EMAIL, email)
    html = html.replace(OLD_RUC, ruc)
    if company != SITE_NAME:
        html = html.replace(SITE_NAME, escape(company)).replace("SINTERIA GROUP", escape(company.upper()))
        html = re.sub(r'(class="brand-name">)SINTERIA\s*<span>GROUP</span>',
                      lambda m: m[1] + escape(company.upper()), html)
        # El texto de empresa en JSON-LD se escapa como JSON y no como HTML.
        html = re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)',
                      lambda m: m[1] + m[2].replace(escape(company), json.dumps(company, ensure_ascii=False)[1:-1].replace("<", "\\u003c")) + m[3],
                      html, flags=re.S)
    if profile.get("logo"):
        html = html.replace(SHARED_LOGO, asset_path(profile["logo"]))
    return html


def show_prices(html, prices):
    for label, amount in zip(PRICE, prices):
        if amount:
            pattern = rf'(<h[34]\b[^>]*>Plan\s+(?:<em>)?{label}(?:</em>)?\s*</h[34]>)'
            html = re.sub(pattern, lambda m: m[1] + f'<p class="panel-precio"><strong>{escape(amount)}</strong></p>', html, flags=re.I)
    return html


def page_price(html, amount):
    if not amount:
        return html
    return re.sub(r"</h1>", lambda _: '</h1><p class="panel-precio"><strong>' + escape(amount) + '</strong></p>', html, count=1)


def card_for(service):
    title = escape(service["title"])
    price = f'<p class="panel-precio">{escape(service["price"])}</p>' if service.get("price") else ""
    if service.get("asset"):
        photo = f'<img src="{asset_path(service["asset"])}" alt="{escape(service.get("alt", ""), quote=True)}" loading="lazy" width="640" height="400">'
    else:
        photo = ""
    return (f'<article class="service-card">{photo}<div class="section-heading"><h3>{title}</h3>'
            f'<p>{escape(service["description"])}</p>{price}<p><a class="text-link" '
            f'href="/servicio-{service["slug"]}.html">Ver {title} →</a></p></div></article>')


def insert_catalog(html, services):
    if not services:
        return html
    cards = "".join(card_for(service) for service in services)
    block = ('<section class="section-pad"><div class="shell">'
             '<div class="section-heading"><h2>Más servicios y proyectos</h2></div>'
             f'<div class="service-grid">{cards}</div></div></section>')
    return html.replace("</main>", block + "</main>", 1)


def service_page(template, service, profile):
    slug = service["slug"]
    name = f"servicio-{slug}.html"
    canonical = f"{OFFICIAL}/{name}"
    heading = escape(service["title"])
    title = service.get("seoTitle") or f'{service["title"]} | {profile.get("company", SITE_NAME)}'
    description = service.get("seoDescription") or service["description"]
    phone = profile.get("phone", OLD_PHONE)
    html = template.replace(f'{OFFICIAL}/servicios.html', canonical)
    html = metadatos(html, {"title": title, "description": description})
    extra = ""
    if service.get("asset"):
        extra += f'<img src="{asset_path(service["asset"])}" alt="{escape(service.get("alt", ""), quote=True)}" width="640" height="400">'
    for label, field in (("Probar el demo", "demo"), ("Más información", "link")):
        link = service.get(field, "")
        if link:
            if not url_ok(link):
                raise ValueError("Un servicio tiene un enlace no permitido.")
            extra += f'<a class="btn btn-outline" href="{escape(link, quote=True)}" target="_blank" rel="noopener noreferrer">{label}</a> '
    main = ('<main id="contenido"><section class="section-pad"><div class="shell section-heading">'
            f'<p><a href="/servicios.html">Servicios</a></p><h1 class="title-xl">{heading}</h1>'
            f'<p>{escape(service["description"])}</p>'
            f'{extra}'
            f'<p class="panel-precio">{escape(service.get("price",""))}</p>'
            f'<a class="btn btn-primary" href="https://wa.me/{phone}" target="_blank" rel="noopener noreferrer">Consultar por WhatsApp</a>'
            '</div></section></main>')
    if not service.get("price"):
        main = main.replace('<p class="panel-precio"></p>', "")
    return name, re.sub(r"<main\b[\s\S]*?</main>", lambda _: main, html, count=1)


def archived_page(slug):
    name = f"servicio-{slug}.html"
    url = OFFICIAL + "/servicios.html"
    return name, ('<!doctype html><html lang="es-PE"><head><meta charset="utf-8">'
                  f'<meta http-equiv="refresh" content="0; url={url}">'
                  f'<link rel="canonical" href="{url}"><title>Servicios | Sinteria Group</title></head>'
                  f'<body><main><h1>Conoce nuestros servicios</h1><a href="{url}">Ver servicios</a></main></body></html>')


def write_sitemap(folder, paths):
    sitemap = ET.Element("urlset", {"xmlns": SITEMAP_NS})
    urls = [f'{OFFICIAL}/{"" if path == "index.html" else path}' for path in paths]
    for url in urls:
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = url
    ET.indent(sitemap)
    ET.ElementTree(sitemap).write(folder / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (folder / "sitemap.txt").write_text("\n".join(urls) + "\n")


def fetch_bytes(url, limit):
    request = Request(url, headers={"User-Agent": "SinteriaGroup-Pages/1.0", "Accept": "application/json, image/webp"})
    with urlopen(request, timeout=25) as reply:
        if urlsplit(reply.geturl()).netloc != urlsplit(url).netloc:
            raise ValueError("El origen de la publicación cambió.")
        data = reply.read(limit + 1)
        if len(data) > limit:
            raise ValueError("La publicación excede el límite previsto.")
        return data


def retrieve(folder, assets, endpoint, offline):
    if not assets:
        return
    dest = folder / "fotos-sinteria"
    dest.mkdir(exist_ok=True)
    for asset in sorted(assets):
        path = asset_path(asset)
        file = folder / path[1:]
        if offline is not None:
            data = (offline / file.name).read_bytes()
        else:
            data = fetch_bytes(endpoint + "/publico/foto/" + asset, 550_000)
        if hashlib.sha256(data).hexdigest() != asset or len(data) > 550_000 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
            raise ValueError(f"Una imagen de la revisión no pasó la verificación ({file.name[:12]}).")
        file.write_bytes(data)


def privacy_and_stats(html, endpoint, editing_enabled):
    if not editing_enabled:
        return html
    html = html.replace("connect-src 'none'", "connect-src " + endpoint)
    html = html.replace('<meta name="referrer" content="no-referrer">', '<meta name="referrer" content="strict-origin">')
    html = html.replace("</body>", '<script src="/sinteria-visitas.js" defer></script>\n</body>')
    return html


def publish(folder, endpoint, release, offline=None, publication_origin=None):
    from preparar_seo import validate

    paths = paths_for(folder)
    pages = {path: PageFields(path, (folder / path).read_text()) for path in paths}
    catalog = manifest_for(pages, folder)
    (folder / "editor-manifest.json").write_text(json_text(catalog), encoding="utf-8")
    revision = release.get("version", 0)
    draft = release.get("content", {})
    profile = draft.get("profile", {})
    overrides = draft.get("fields", {})
    seo = draft.get("seo", {})
    valid_keys = {field["key"] for page in catalog["pages"] for field in page["fields"]}
    if set(overrides) - valid_keys:
        raise ValueError("Hay campos de una versión anterior de la web. Se conservó el despliegue existente.")
    if any(path not in pages for path in seo):
        raise ValueError("Hay metadatos para una página desconocida.")
    backgrounds = draft.get("backgrounds", {})
    if set(backgrounds) - set(catalog["backgrounds"]):
        raise ValueError("Hay un fondo que ya no está en la web.")
    prices = draft.get("prices", ["", "", ""])
    page_prices = draft.get("pagePrices", {})
    if set(page_prices) - set(pages):
        raise ValueError("Existe un precio asignado a una página desconocida.")
    services = draft.get("services", [])
    assets = {value["asset"] for value in overrides.values() if isinstance(value, dict) and value.get("asset")}
    assets.update(s["asset"] for s in services if s.get("asset"))
    assets.update(backgrounds.values())
    if profile.get("logo"):
        assets.add(profile["logo"])
    if len(assets) > 4_000:
        raise ValueError("Las imágenes de la publicación superan el máximo.")
    retrieve(folder, assets, publication_origin or endpoint, offline)

    output = {path: page_price(show_prices(replace_profile(metadatos(parser.apply(overrides), seo.get(path, {})), profile), prices), page_prices.get(path))
              for path, parser in pages.items()}
    if backgrounds:
        for file in folder.glob("sinteria-group-*.css"):
            css = file.read_text()
            for source, target in backgrounds.items():
                css = css.replace(source, asset_path(target))
            file.write_text(css)
    for file in folder.glob("sinteria-group-*.js"):
        if profile.get("phone"):
            file.write_text(file.read_text().replace(OLD_PHONE, profile["phone"]))

    template = output["servicios.html"]
    live = [service for service in services if service["status"] == "publicado"]
    output["servicios.html"] = insert_catalog(template, live)
    archive = {}
    for service in services:
        slug = service["slug"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError("La dirección de un servicio contiene caracteres no admitidos.")
        if service["status"] == "publicado":
            name, html = service_page(template, service, profile)
            output[name] = html
        elif service["status"] == "archivado":
            name, html = archived_page(slug)
            archive[name] = html

    book_live = bool(profile.get("book") and profile.get("legalName") and profile.get("address"))
    if book_live:
        for path in output:
            output[path] = re.sub(
                r'<a\b[^>]*href="https://wa\.me/[^"]*Libro(?:%20|\+)de(?:%20|\+)Reclamaciones[^"]*"[^>]*>[\s\S]*?</a>',
                '<a href="/libro-reclamaciones.html">Libro de Reclamaciones</a>', output[path], flags=re.I,
            )
    stats = bool(draft.get("analytics", False) and revision)
    if stats:
        (folder / "sinteria-visitas.js").write_text(PUBLIC_TEMPLATES["visitas.js"].replace("__PANEL__", endpoint).replace("__REVISION__", str(revision)))
        output = {path: privacy_and_stats(html, endpoint, True) for path, html in output.items()}
        note = ('<p>Contamos visitas y su tipo de origen de forma agregada. El contador no guarda '
                'cookies de análisis ni transmite el contenido de formularios. Cuando el navegador '
                'no informa un origen, la visita se agrupa como directa o sin referente.</p>')
        output["legal.html"] = output["legal.html"].replace("</main>", note + "</main>")
    if book_live:
        book = PUBLIC_TEMPLATES["libro.html"]
        for key, value in {"NOMBRE": profile["legalName"], "RUC": profile.get("ruc", OLD_RUC),
                           "DOMICILIO": profile["address"], "PANEL": endpoint}.items():
            book = book.replace("__" + key + "__", escape(value, quote=True))
        archive["libro-reclamaciones.html"] = book
        (folder / "sinteria-libro.js").write_text(PUBLIC_TEMPLATES["libro.js"].replace("__PANEL__", endpoint).replace("__REVISION__", str(revision)))
        (folder / "sinteria-libro.css").write_text(PUBLIC_TEMPLATES["libro.css"])
        note = ('<p>Al usar el Libro de Reclamaciones se registran los datos de identificación y contacto que '
                'proporcionas para tramitar la hoja, responderte y entregar la constancia correspondiente.</p>')
        output["legal.html"] = output["legal.html"].replace("</main>", note + "</main>")
    validate(output)
    for path, html in output.items():
        if not PageFields(path, html).first_heading:
            raise ValueError(f"La página {path} debe conservar un encabezado visible.")
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
            json.loads(block)
    for path, html in (output | archive).items():
        (folder / path).write_text(html, encoding="utf-8")
    write_sitemap(folder, output)
    total = sum(file.stat().st_size for file in folder.rglob("*") if file.is_file())
    pictures = sum(file.suffix.lower() in {".gif", ".png", ".jpg", ".jpeg", ".webp", ".avif"}
                   for file in folder.rglob("*") if file.is_file())
    if total > 950 * ONE_MB or pictures > 4_000:
        raise ValueError("Esta revisión supera los 950 MB o las 4.000 imágenes de la web.")
    (folder / "version-contenido.json").write_text(json_text({"version": revision, "pages": len(output)}))
    print(f"Panel: {len(output)} URL, {len(valid_keys)} campos revisados, {pictures} imágenes, revisión {revision}.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--endpoint", default=PANEL)
    parser.add_argument("--local", type=Path)
    parser.add_argument("--images", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.local:
        release = json.loads(args.local.read_text())
    elif args.endpoint:
        if args.endpoint != PANEL:
            raise ValueError("El origen autorizado del panel es admin.sinteriagroup.com.")
        try:
            release = json.loads(fetch_bytes(PUBLISHER + "/publico/version", 780_000))
        except HTTPError as err:
            detail = err.headers.get("cf-mitigated", "sin indicación de desafío")
            raise RuntimeError(f"Lectura de la publicación: HTTP {err.code}, {detail}.") from err
    else:
        release = {"version": 0, "content": {}}
    if args.check:
        try:
            current = json.loads(fetch_bytes(OFFICIAL + "/version-contenido.json", 2000))["version"]
        except HTTPError as err:
            if err.code != 404:
                raise
            current = 0
        print("true" if release["version"] > current else "false")
        return
    publish(args.folder, args.endpoint or PANEL, release, args.images, PUBLISHER)


if __name__ == "__main__":
    main()
