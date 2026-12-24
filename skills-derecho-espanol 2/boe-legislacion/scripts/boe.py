#!/usr/bin/env python3
"""Cliente mínimo de la API de datos abiertos del BOE (solo librería estándar).

Uso:
  python3 boe.py buscar "protección de datos" [--en titulo|texto] [-n 20] [--incluir-derogadas] [--orden desc|asc]
  python3 boe.py info CC
  python3 boe.py indice CC [--filtro "Disposición adicional"]
  python3 boe.py articulo CC 1902 [--historico]
  python3 boe.py bloque CC a1902 [--historico]
  python3 boe.py sumario [AAAAMMDD] [--seccion 1]
  python3 boe.py alias

La norma puede indicarse con su identificador (BOE-A-1889-4763) o con un alias (CC, CP, LEC...).
"""
import argparse
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date

BASE = "https://www.boe.es/datosabiertos/api"
HTML_CONSOLIDADA = "https://www.boe.es/buscar/act.php?id={id}"
UA = "skill-boe-legislacion/1.0 (uso personal de estudio)"

ALIAS = {
    "CE": ("BOE-A-1978-31229", "Constitución Española"),
    "CC": ("BOE-A-1889-4763", "Código Civil"),
    "CP": ("BOE-A-1995-25444", "Código Penal (LO 10/1995)"),
    "LEC": ("BOE-A-2000-323", "Ley de Enjuiciamiento Civil (Ley 1/2000)"),
    "LECRIM": ("BOE-A-1882-6036", "Ley de Enjuiciamiento Criminal"),
    "ET": ("BOE-A-2015-11430", "Estatuto de los Trabajadores (RDLeg 2/2015)"),
    "LOPJ": ("BOE-A-1985-12666", "Ley Orgánica del Poder Judicial (LO 6/1985)"),
    "LPAC": ("BOE-A-2015-10565", "Procedimiento Administrativo Común (Ley 39/2015)"),
    "LRJSP": ("BOE-A-2015-10566", "Régimen Jurídico del Sector Público (Ley 40/2015)"),
    "LJCA": ("BOE-A-1998-16718", "Jurisdicción Contencioso-administrativa (Ley 29/1998)"),
    "CCOM": ("BOE-A-1885-6627", "Código de Comercio"),
    "LSC": ("BOE-A-2010-10544", "Ley de Sociedades de Capital (RDLeg 1/2010)"),
    "TRLC": ("BOE-A-2020-4859", "Texto refundido de la Ley Concursal (RDLeg 1/2020)"),
    "LAU": ("BOE-A-1994-26003", "Ley de Arrendamientos Urbanos (Ley 29/1994)"),
    "LOPDGDD": ("BOE-A-2018-16673", "Protección de Datos y garantía de derechos digitales (LO 3/2018)"),
}

AYUDA_RED = (
    "No se ha podido conectar con boe.es.\n"
    "Si estás usando Claude en claude.ai, el entorno solo puede salir a los dominios permitidos: "
    "añade 'boe.es' y 'www.boe.es' en Ajustes > Capacidades (dominios permitidos) y vuelve a intentarlo."
)


class BOEError(Exception):
    pass


# --------------------------------------------------------------------- red

def _get(url, accept):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise BOEError(f"No existe (404): {url}")
        if e.code == 400:
            raise BOEError(f"Petición no válida (400), revisa el identificador: {url}")
        raise BOEError(f"Error HTTP {e.code} en {url}")
    except (urllib.error.URLError, OSError) as e:
        raise BOEError(f"{AYUDA_RED}\nDetalle técnico: {e}")


def get_json(path, params=None):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    return json.loads(_get(url, "application/json").decode("utf-8"))


def get_xml(path):
    return ET.fromstring(_get(BASE + path, "application/xml"))


# --------------------------------------------------------------- utilidades

def as_list(x):
    if x is None or x == {}:
        return []
    return x if isinstance(x, list) else [x]


def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def resolver_id(norma):
    clave = norma.strip().upper().replace(" ", "")
    if clave in ALIAS:
        return ALIAS[clave][0]
    if re.match(r"^BOE-[A-Z]-\d{4}-\d+$", norma.strip(), re.I):
        return norma.strip().upper()
    raise BOEError(
        f"'{norma}' no es un alias conocido ni un identificador BOE (p. ej. BOE-A-1889-4763). "
        "Usa 'buscar' para encontrar el identificador o 'alias' para ver los atajos."
    )


def fecha(s):
    s = (s or "").strip()
    return f"{s[6:8]}/{s[4:6]}/{s[0:4]}" if re.match(r"^\d{8}", s) else s


def txt(el):
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip()


def find_text(root, tag):
    el = root.find(f".//{tag}")
    return txt(el) if el is not None else ""


# ------------------------------------------------------------------ comandos

def cmd_alias(_args):
    for k, (i, n) in ALIAS.items():
        print(f"{k:<8} {i:<18} {n}")


def cmd_buscar(args):
    palabras = [w for w in re.split(r"\s+", args.texto.strip()) if w]
    if not palabras:
        raise BOEError("Indica qué buscar.")
    cond = " and ".join(f"{args.en}:{w}" for w in palabras)
    q = {"query": {"query_string": {"query": cond}}, "sort": [{"fecha_publicacion": args.orden}]}
    params = {"query": json.dumps(q, ensure_ascii=False), "limit": max(args.n * 3, 50)}
    data = as_list(get_json("/legislacion-consolidada", params).get("data"))
    if not args.incluir_derogadas:
        data = [d for d in data if str(d.get("vigencia_agotada", "")).upper() not in ("S", "SI", "TRUE")]
    data = data[: args.n]
    if not data:
        print("Sin resultados. Prueba con menos palabras, sin acentos, o con --en texto.")
        return
    for d in data:
        rango = (d.get("rango") or {}).get("texto", "")
        estado = (d.get("estado_consolidacion") or {}).get("texto", "")
        print(f"{d.get('identificador')} | {rango} | publ. {fecha(d.get('fecha_publicacion'))} | {estado}")
        print(f"    {d.get('titulo')}")
        if str(d.get("vigencia_agotada", "")).upper() in ("S", "SI", "TRUE"):
            print("    (vigencia agotada)")


def cmd_info(args):
    nid = resolver_id(args.norma)
    root = get_xml(f"/legislacion-consolidada/id/{nid}/metadatos")
    campos = [
        ("Título", "titulo"), ("Rango", "rango"), ("Departamento", "departamento"),
        ("Número oficial", "numero_oficial"), ("Fecha disposición", "fecha_disposicion"),
        ("Fecha publicación", "fecha_publicacion"), ("Entrada en vigor", "fecha_vigencia"),
        ("Fecha derogación", "fecha_derogacion"), ("Fecha anulación", "fecha_anulacion"),
        ("Vigencia agotada", "vigencia_agotada"), ("Estado consolidación", "estado_consolidacion"),
        ("Última actualización", "fecha_actualizacion"), ("ELI", "url_eli"),
    ]
    print(f"Identificador: {nid}")
    for etiqueta, tag in campos:
        v = find_text(root, tag)
        if v:
            print(f"{etiqueta}: {fecha(v) if tag.startswith('fecha') else v}")
    print(f"Texto consolidado: {HTML_CONSOLIDADA.format(id=nid)}")


def leer_indice(nid):
    root = get_xml(f"/legislacion-consolidada/id/{nid}/texto/indice")
    bloques = []
    for b in root.iter("bloque"):
        bid = find_text(b, "id") or b.get("id", "")
        bloques.append({"id": bid, "titulo": find_text(b, "titulo") or b.get("titulo", ""),
                        "actualizado": find_text(b, "fecha_actualizacion")})
    return bloques


def cmd_indice(args):
    nid = resolver_id(args.norma)
    bloques = leer_indice(nid)
    if args.filtro:
        f = sin_acentos(args.filtro)
        bloques = [b for b in bloques if f in sin_acentos(b["titulo"])]
    for b in bloques:
        print(f"{b['id']:<14} {b['titulo']}  (act. {fecha(b['actualizado'])})")
    print(f"\n{len(bloques)} bloques.")


def localizar_articulo(nid, num):
    """Devuelve el id de bloque del artículo pedido usando el índice."""
    n = sin_acentos(num).replace("articulo", "").replace("art.", "").strip()
    n = re.sub(r"\s+", " ", n)
    base = re.sub(r"[\s.]", "", n)  # '14 bis' -> '14bis'
    bloques = leer_indice(nid)
    patron = re.compile(r"^art(?:iculo|\.)?\s*" + re.escape(n).replace(r"\ ", r"\s*") + r"(?![\w])", re.I)
    for b in bloques:
        if patron.match(sin_acentos(b["titulo"])):
            return b["id"]
    for b in bloques:
        if b["id"].lower() == "a" + base:
            return b["id"]
    # No es un artículo numerado (disposición, preámbulo...): buscar por título
    for b in bloques:
        if sin_acentos(num) in sin_acentos(b["titulo"]):
            return b["id"]
    raise BOEError(f"No encuentro '{num}' en el índice de {nid}. Usa 'indice {nid} --filtro ...' para ver los bloques.")


def imprimir_version(v):
    partes = []
    for el in v:
        tag = el.tag.lower()
        if tag == "p":
            t = txt(el)
            if not t:
                continue
            clase = el.get("class", "")
            partes.append(f"[Nota] {t}" if "nota" in clase else t)
        elif tag == "table":
            for tr in el.iter("tr"):
                partes.append(" | ".join(txt(c) for c in tr if c.tag.lower() in ("td", "th")))
        elif tag == "blockquote":
            partes.append(txt(el))
        elif tag == "img":
            partes.append("[imagen omitida]")
    return "\n".join(partes)


def cmd_bloque(args, bloque_id=None):
    nid = resolver_id(args.norma)
    bid = bloque_id or args.bloque
    root = get_xml(f"/legislacion-consolidada/id/{nid}/texto/bloque/{urllib.parse.quote(bid)}")
    b = root.find(".//bloque")
    if b is None:
        raise BOEError("La respuesta no contiene el bloque.")
    versiones = b.findall("version")
    if not versiones:
        raise BOEError("El bloque no tiene versiones.")
    print(f"{b.get('titulo', bid)}  —  {nid}  [bloque {b.get('id', bid)}]")
    if b.get("fecha_caducidad"):
        print(f"Bloque caducado desde {fecha(b.get('fecha_caducidad'))}")
    elegidas = versiones if args.historico else versiones[-1:]
    for v in elegidas:
        print("\n--- Versión publicada " + fecha(v.get("fecha_publicacion")) +
              (f", vigente desde {fecha(v.get('fecha_vigencia'))}" if v.get("fecha_vigencia") else "") +
              f" (norma: {v.get('id_norma')}) ---")
        print(imprimir_version(v))
    if not args.historico and len(versiones) > 1:
        print(f"\n(Hay {len(versiones)} versiones; usa --historico para verlas todas.)")
    print(f"\nFuente: {HTML_CONSOLIDADA.format(id=nid)}#{b.get('id', bid)}")


def cmd_articulo(args):
    nid = resolver_id(args.norma)
    bid = localizar_articulo(nid, args.numero)
    cmd_bloque(args, bloque_id=bid)


def cmd_sumario(args):
    f = args.fecha or date.today().strftime("%Y%m%d")
    data = get_json(f"/boe/sumario/{f}").get("data", {})
    sumario = data.get("sumario", {})
    print(f"Sumario del BOE del {fecha(f)}")
    total = 0
    for diario in as_list(sumario.get("diario")):
        print(f"\nBOE núm. {diario.get('numero', '')}")
        for sec in as_list(diario.get("seccion")):
            if args.seccion and str(sec.get("codigo", "")).upper() != args.seccion.upper():
                continue
            print(f"\n## Sección {sec.get('codigo')}: {sec.get('nombre')}")
            for dep in as_list(sec.get("departamento")):
                items = list(as_list(dep.get("item")))
                for ep in as_list(dep.get("epigrafe")):
                    items += as_list(ep.get("item"))
                if not items:
                    continue
                print(f"\n### {dep.get('nombre')}")
                for it in items:
                    url = it.get("url_html")
                    url = url.get("texto") if isinstance(url, dict) else url
                    print(f"- {it.get('identificador')}: {it.get('titulo')}")
                    if url:
                        print(f"  {url}")
                    total += 1
    if total == 0:
        print("\nNo hay disposiciones (¿domingo o fecha sin BOE?).")


def main():
    p = argparse.ArgumentParser(description="Consulta la API de datos abiertos del BOE.")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("alias").set_defaults(fn=cmd_alias)

    s = sub.add_parser("buscar")
    s.add_argument("texto")
    s.add_argument("--en", choices=["titulo", "texto"], default="titulo")
    s.add_argument("-n", type=int, default=15)
    s.add_argument("--incluir-derogadas", action="store_true")
    s.add_argument("--orden", choices=["desc", "asc"], default="desc")
    s.set_defaults(fn=cmd_buscar)

    s = sub.add_parser("info"); s.add_argument("norma"); s.set_defaults(fn=cmd_info)

    s = sub.add_parser("indice"); s.add_argument("norma"); s.add_argument("--filtro")
    s.set_defaults(fn=cmd_indice)

    s = sub.add_parser("articulo"); s.add_argument("norma"); s.add_argument("numero")
    s.add_argument("--historico", action="store_true"); s.set_defaults(fn=cmd_articulo)

    s = sub.add_parser("bloque"); s.add_argument("norma"); s.add_argument("bloque")
    s.add_argument("--historico", action="store_true"); s.set_defaults(fn=cmd_bloque)

    s = sub.add_parser("sumario"); s.add_argument("fecha", nargs="?"); s.add_argument("--seccion")
    s.set_defaults(fn=cmd_sumario)

    args = p.parse_args()
    try:
        args.fn(args)
    except BOEError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
