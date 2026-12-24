#!/usr/bin/env python3
"""Consulta actos de la Unión Europea publicados en el DOUE a través del BOE.

El BOE reproduce en español los actos de la serie L del Diario Oficial de la UE
y anota qué normas los modifican, derogan o transponen. Solo usa la librería estándar.

Uso:
  python3 ue.py alias
  python3 ue.py articulo RGPD 17
  python3 ue.py articulo "Directiva 93/13/CEE" 3
  python3 ue.py considerando RGPD 65
  python3 ue.py info "Directiva 2011/83/UE"
  python3 ue.py indice RGPD [--filtro consentimiento]
  python3 ue.py buscar "cláusulas abusivas" [--tipo directiva] [--anyo 1993] [-n 10]

El acto se indica con un alias (RGPD), una cita (Reglamento (UE) 2016/679), un
CELEX (32016R0679) o el identificador del BOE (DOUE-L-2016-80807).

Atención: el texto es el PUBLICADO en el DOUE, no una versión consolidada.
"""
import argparse
import html
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

XML = "https://www.boe.es/buscar/xml.php?id={id}"
DOC = "https://www.boe.es/buscar/doc.php?id={id}"
BUSCADOR = "https://www.boe.es/buscar/legislacion_ava.php"
EURLEX = "https://eur-lex.europa.eu/legal-content/ES/ALL/?uri=CELEX:{celex}"
UA = "skill-derecho-ue/1.0 (uso personal de estudio)"
PAUSA_S = 1.5

TIPOS = {"reglamento": ("1220", "R"), "directiva": ("25", "L"), "decision": ("1600", "D")}

# alias: (identificador BOE, nombre, parte del documento)
ALIAS = {
    "TUE": ("DOUE-Z-2016-70015", "Tratado de la Unión Europea (consolidado 2016)", 1),
    "TFUE": ("DOUE-Z-2016-70015", "Tratado de Funcionamiento de la UE (consolidado 2016)", 2),
    "CDFUE": ("DOUE-Z-2010-70003", "Carta de los Derechos Fundamentales de la UE", None),
    "RGPD": ("DOUE-L-2016-80807", "Reglamento (UE) 2016/679, protección de datos", None),
    "RIA": ("DOUE-L-2024-81079", "Reglamento (UE) 2024/1689, inteligencia artificial", None),
    "ROMAI": ("DOUE-L-2008-81325", "Reglamento (CE) 593/2008, ley aplicable a contratos", None),
    "BRUSELASIBIS": ("DOUE-L-2012-82604", "Reglamento (UE) 1215/2012, competencia judicial civil", None),
    "CLAUSULAS": ("DOUE-L-1993-80526", "Directiva 93/13/CEE, cláusulas abusivas", None),
    "CONSUMIDORES": ("DOUE-L-2011-82312", "Directiva 2011/83/UE, derechos de los consumidores", None),
}
SINONIMOS = {"GDPR": "RGPD", "AIACT": "RIA", "ROMA1": "ROMAI", "BRUSELAS1BIS": "BRUSELASIBIS", "CARTA": "CDFUE"}


class UEError(Exception):
    pass


class RedError(UEError):
    pass


_ultima = [0.0]


def pedir(url):
    """GET con pausas; ante un 503 (el BOE limita el ritmo) espera y reintenta dos veces."""
    for intento in range(3):
        espera = PAUSA_S - (time.time() - _ultima[0])
        if espera > 0:
            time.sleep(espera)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 503 and intento < 2:
                time.sleep(4 * (intento + 1))
                continue
            if e.code == 404:
                raise UEError(f"No existe: {url}")
            raise RedError(f"El BOE ha respondido con un error HTTP {e.code}. Espera un poco y repite.")
        except (urllib.error.URLError, OSError) as e:
            raise RedError("No se ha podido conectar con boe.es. En claude.ai, añade 'boe.es' y 'www.boe.es' "
                           f"a los dominios permitidos (Ajustes > Capacidades).\nDetalle técnico: {e}")
        finally:
            _ultima[0] = time.time()


def plano(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip().lower()


def fecha(s):
    s = (s or "").strip()
    return f"{s[6:8]}/{s[4:6]}/{s[:4]}" if re.fullmatch(r"\d{8}", s) else s


# ------------------------------------------------------------ identificar el acto

def interpretar(cita):
    """Devuelve (tipo o None, [(numero, año), ...]) a partir de una cita."""
    m = re.fullmatch(r"3(\d{4})([RLD])0*(\d+)", cita.strip().upper())
    if m:
        tipo = {"R": "reglamento", "L": "directiva", "D": "decision"}[m.group(2)]
        return tipo, [(int(m.group(3)), int(m.group(1)))]
    p = plano(cita)
    tipo = next((t for t in TIPOS if t in p), None)
    m = re.search(r"\b(\d{1,4})/(\d{1,4})\b", p)
    if not m:
        return tipo, []
    a, b = m.groups()

    def anyo(x):
        n = int(x)
        if len(x) == 4 and 1952 <= n <= 2100:
            return n
        if len(x) == 2 and n >= 52:
            return 1900 + n
        return None

    pares = []
    # Desde 2015, y siempre en las directivas, el año va delante; antes, los reglamentos lo llevan detrás.
    if anyo(a):
        pares.append((int(b), anyo(a)))
    if anyo(b):
        pares.append((int(a), anyo(b)))
    if tipo == "reglamento" and len(pares) == 2 and pares[1][1] < 2015:
        pares.reverse()
    return tipo, pares


def buscar_formulario(campos, n=50):
    p = [("campo[0]", "ID_SRC"), ("dato[0]", "3"), ("operador[0]", "and")] + campos + [
        ("page_hits", "50"), ("sort_field[0]", "PESO"), ("sort_order[0]", "desc"), ("accion", "Buscar")]
    t = pedir(BUSCADOR + "?" + urllib.parse.urlencode(p)).decode("utf-8", "replace")
    res = []
    for trozo in t.split('<li class="resultado-busqueda">')[1:]:
        i = re.search(r"id=(DOUE-[A-Z]-\d{4}-\d+)", trozo)
        ps = re.findall(r"<p[^>]*>(.*?)</p>", trozo, re.S)
        if i and len(ps) >= 2:
            lim = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in ps[:2]]
            res.append({"id": i.group(1), "diario": lim[0], "titulo": lim[1]})
    if not res and "No se han encontrado documentos" not in t:
        raise UEError("No entiendo la respuesta del buscador del BOE: puede que haya cambiado su web.")
    return res[:n]


def titulo_coincide(titulo, tipo, num, anyo):
    cab = plano(titulo).split(",")[0]
    if tipo and not cab.startswith(tipo):
        return False
    corto = str(anyo)[2:]
    formas = {f"{anyo}/{num}", f"{num}/{anyo}", f"{corto}/{num}", f"{num}/{corto}"}
    primero = re.search(r"\b\d{1,4}/\d{1,4}\b", cab)
    return bool(primero and primero.group(0) in formas)


def resolver(cita):
    """Devuelve (id, parte)."""
    clave = re.sub(r"[\s.\-]", "", plano(cita)).upper()
    clave = SINONIMOS.get(clave, clave)
    if clave in ALIAS:
        return ALIAS[clave][0], ALIAS[clave][2]
    if re.fullmatch(r"DOUE-[A-Z]-\d{4}-\d+", cita.strip().upper()):
        return cita.strip().upper(), None
    tipo, pares = interpretar(cita)
    if not pares:
        raise UEError(f"No reconozco '{cita}'. Usa un alias, 'Directiva 2011/83/UE', un CELEX o un id DOUE-L-...")
    vistos = {}
    for num, anyo in pares:
        for d in buscar_formulario([("campo[9]", "NOF"), ("dato[9]", f"{num}/{anyo}"), ("operador[9]", "and")]):
            if titulo_coincide(d["titulo"], tipo, num, anyo):
                vistos[d["id"]] = d
        if vistos:
            break
    if not vistos:
        raise UEError(f"NO ENCONTRADO: el BOE no tiene ningún acto de la UE que se cite como '{cita}'.")
    if len(vistos) > 1:
        lista = "\n".join(f"  {d['id']}  {d['titulo'][:150]}" for d in vistos.values())
        raise UEError(f"Hay varios actos posibles para '{cita}'. Repite con el identificador:\n{lista}")
    return next(iter(vistos)), None


# ----------------------------------------------------------------- leer el acto

def txt(el):
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip() if el is not None else ""


def aplanar(el):
    """Convierte el cuerpo en una lista (clase, párrafo). Los actos recientes maquetan
    las listas y los considerandos como tablas de dos columnas: 'a)' | texto."""
    salida = []
    for h in el:
        if h.tag == "table":
            for tr in h.iter("tr"):
                if any(tr in list(t.iter("tr")) for t in h.iter("table") if t is not h):
                    continue  # fila de una tabla interior: ya sale con su celda
                celdas = [aplanar(c) or ([("", txt(c))] if txt(c) else []) for c in tr if c.tag in ("td", "th")]
                celdas = [c for c in celdas if c]
                if len(celdas) == 2 and len(celdas[0]) == 1 and len(celdas[0][0][1]) <= 8:
                    (cl, t), *resto = celdas[1]
                    salida += [("lista", f"{celdas[0][0][1]} {t}")] + resto
                elif celdas:
                    salida.append(("tabla", " | ".join(" ".join(t for _, t in c) for c in celdas)))
        elif h.tag in ("div", "blockquote", "ul", "ol", "dl"):
            salida += aplanar(h)
        elif txt(h):
            salida.append((h.get("class", ""), txt(h)))
    return salida


class Acto:
    def __init__(self, ident, parte=None):
        self.id, self.parte = ident, parte or 1
        try:
            raiz = ET.fromstring(pedir(XML.format(id=ident)))
        except ET.ParseError:
            raise UEError(f"El BOE no ha devuelto un documento válido para {ident}.")
        m = raiz.find("metadatos")
        if m is None or not txt(m.find("titulo")):
            raise UEError(f"No existe el documento {ident}.")
        self.meta = {e.tag: txt(e) for e in m}
        self.titulo = self.meta["titulo"]
        self.materias = [txt(x) for x in raiz.iter("materia")]
        self.notas = [txt(x) for x in raiz.iter("nota")]
        self.posteriores = [
            {"ref": x.get("referencia", ""), "codigo": x.find("palabra").get("codigo", ""),
             "accion": txt(x.find("palabra")), "texto": txt(x.find("texto")).lstrip(", ")}
            for x in raiz.iter("posterior") if x.find("palabra") is not None]
        cuerpo = raiz.find("texto")
        self.parrafos = aplanar(cuerpo) if cuerpo is not None else []
        if not self.parrafos:
            raise UEError(f"El BOE no ofrece el texto de {ident}, solo su ficha: {DOC.format(id=ident)}")
        self._trocear()

    def _trocear(self):
        """Localiza el inicio de cada artículo. Un documento puede contener varios textos
        (los Tratados y sus protocolos): cada nuevo 'Artículo 1' abre una parte."""
        self.articulos, parte, siguiente = [], 0, None
        for i, (cl, t) in enumerate(self.parrafos):
            m = re.match(r"^art[ií]culo\s+(\d+|[uú]nico|primero)\s*(bis|ter|qu[aá]ter|quinquies|sexies|septies|octies|[a-z](?=$|[\s.]))?"
                         r"\s*(?:$|[.:\-–—]\s*(.*)$|\(|(?=[A-ZÁÉÍÓÚ«]))", t, re.I)
            if not m or len(t) > 260 or "cita" in cl or cl == "tabla":
                continue
            if cl != "articulo" and m.group(3) and len(m.group(3)) > 200:
                continue
            base = plano(m.group(1))
            base = "1" if base == "primero" else base
            sufijo = plano(m.group(2) or "")
            if base in ("1", "unico") and not sufijo:
                parte += 1
            self.articulos.append({"num": base + sufijo, "ini": i, "parte": max(parte, 1), "cab": t})
        for a, b in zip(self.articulos, self.articulos[1:] + [None]):
            a["fin"] = b["ini"] if b else len(self.parrafos)
        self.partes = parte
        vistos, unicos = set(), []
        for a in self.articulos:  # un número repetido viene de una tabla o de un anexo
            if a["parte"] == self.parte and a["num"] not in vistos:
                vistos.add(a["num"])
                unicos.append(a)
        self.articulos = unicos

    def cabecera(self, a):
        """Título del artículo: va en la misma línea o en la siguiente."""
        if re.fullmatch(r"art[ií]culo\s+\S+(\s+\w+)?\.?", a["cab"], re.I) and a["ini"] + 1 < a["fin"]:
            s = self.parrafos[a["ini"] + 1][1]
            if len(s) < 200 and not re.match(r"^(\d+[.)]|[a-z]\))", s) and not s.endswith((".", ":", ";")):
                return f"{a['cab']}. {s}"
        return a["cab"]

    def articulo(self, num):
        n = re.sub(r"[\s.]", "", re.sub(r"^art(iculo|\.)?", "", plano(num)))
        return next((a for a in self.articulos if a["num"] == n), None)

    def texto_articulo(self, a):
        estructura = re.compile(r"^(cap[ií]tulo|secci[oó]n|t[ií]tulo|parte|anexo|subsecci[oó]n)\b", re.I)
        lineas = []
        for cl, t in self.parrafos[a["ini"]:a["fin"]]:
            if lineas and (cl.startswith(("capitulo", "titulo", "seccion", "anexo")) or
                           (len(t) < 120 and estructura.match(t) and t.isupper()) or
                           re.match(r"^(CAP[ÍI]TULO|SECCI[ÓO]N|T[ÍI]TULO|ANEXO)\s+[IVXLC\d]+\b", t) or
                           re.match(r"^Hecho en \w+", t)):
                break
            lineas.append(t)
        return "\n".join(lineas)

    def considerando(self, n):
        fin = self.articulos[0]["ini"] if self.articulos else len(self.parrafos)
        ini = next((i for i, (_, t) in enumerate(self.parrafos[:fin]) if plano(t).startswith("considerando")), 0)
        for cl, t in self.parrafos[ini:fin]:
            if "cita" not in cl and re.match(rf"^\(?{n}[.)]\s", t):
                return t
        return None

    @property
    def celex(self):
        tipo = next((v[1] for k, v in TIPOS.items() if plano(self.titulo).startswith(k)), None)
        m = re.fullmatch(r"(\d+)/(\d{4})", self.meta.get("numero_oficial", ""))
        return f"3{m.group(2)}{tipo}{int(m.group(1)):04d}" if tipo and m else None

    def cambios(self):
        """Modificaciones, derogaciones y correcciones; deja fuera citas y transposiciones."""
        return [p for p in self.posteriores
                if re.search(r"modific|derog|a[nñ]ad|sustitu|suprim|correcci|anul|prorrog|deja sin efecto",
                             plano(p["accion"]))]

    def transposiciones(self):
        return [p for p in self.posteriores if "transpon" in plano(p["accion"])]


def derogado(a):
    return a.meta.get("estatus_derogacion") == "S" or a.meta.get("vigencia_agotada") == "S"


def linea(p):
    return f"  - {p['accion']} {p['texto']} [{p['ref']}]"


def pie(acto, num=None):
    if derogado(acto):
        f = fecha(acto.meta.get("fecha_derogacion"))
        print(f"\nAVISO: el BOE marca este acto como DEROGADO o sin vigencia{' desde ' + f if f else ''}.")
    c = acto.cambios()
    if c:
        tratados = acto.id.startswith("DOUE-Z")
        print("\nAVISO: " + ("el documento incluye los Tratados y sus protocolos. " if tratados else
                             "este es el texto publicado en el DOUE, sin consolidar. ") + "El BOE anota cambios posteriores:")
        propios = [p for p in c if num and not tratados and re.search(rf"\b{re.escape(str(num))}\b", p["texto"].split(", por ")[0])]
        for p in propios:
            print(linea(p) + "  <-- puede afectar a este artículo")
        for p in [x for x in c if x not in propios][:15]:
            print(linea(p))
        if len(c) - len(propios) > 15:
            print("  (hay más: usa 'info')")
    else:
        print("\nTexto publicado en el DOUE. El BOE no anota modificaciones; confírmalo en EUR-Lex si es importante.")
    print(f"\nFuente: {DOC.format(id=acto.id)}")
    if acto.celex:
        print(f"Versión consolidada (EUR-Lex, ábrela tú): {EURLEX.format(celex=acto.celex)}")


# --------------------------------------------------------------------- comandos

def abrir(args):
    ident, parte = resolver(args.acto)
    return Acto(ident, args.parte or parte)


def cmd_alias(_):
    for k, (i, n, _p) in ALIAS.items():
        print(f"{k:<13} {i:<19} {n}")


def cmd_articulo(args):
    acto = abrir(args)
    hay = acto.articulo(args.numero)
    if not hay:
        ult = acto.articulos[-1]["num"] if acto.articulos else "ninguno"
        raise UEError(f"NO ENCONTRADO: no hay artículo '{args.numero}' en el texto publicado de {acto.id} "
                      f"(último artículo: {ult}).\n{acto.titulo[:200]}\n"
                      "Si se añadió después (p. ej. '8 bis'), mira 'info' y busca el acto que lo añade.")
    print(f"{acto.titulo}\n")
    print(acto.texto_articulo(hay))
    pie(acto, args.numero)


def cmd_considerando(args):
    acto = Acto(*resolver(args.acto))
    t = acto.considerando(args.numero)
    if not t:
        raise UEError(f"NO ENCONTRADO: no localizo el considerando {args.numero} en {acto.id}.")
    print(f"{acto.titulo}\n\nConsiderando {t}")
    print("\n(Los considerandos ayudan a interpretar el acto, pero no son obligatorios por sí mismos.)")
    print(f"\nFuente: {DOC.format(id=acto.id)}")


def cmd_info(args):
    acto = Acto(*resolver(args.acto))
    m = acto.meta
    print(f"{acto.titulo}\n\nIdentificador BOE: {acto.id}")
    if acto.celex:
        print(f"CELEX: {acto.celex}")
    print(f"Publicación: DOUE {m.get('seccion', '')} {m.get('diario_numero', '')}, de {fecha(m.get('fecha_publicacion'))}")
    print("Estado según el BOE: " + ("DEROGADO o sin vigencia" if derogado(acto) else "no consta derogado"))
    for n in acto.notas:
        print(f"Nota: {n}")
    tr = acto.transposiciones()
    if tr:
        print("\nTransposición en España:")
        for p in tr:
            print(linea(p))
    elif plano(acto.titulo).startswith("directiva"):
        print("\nTransposición en España: el BOE no anota ninguna (eso no prueba que no exista).")
    c = acto.cambios()
    print(f"\nCambios posteriores ({len(c)}):")
    for p in c:
        print(linea(p))
    print(f"\nFuente: {DOC.format(id=acto.id)}")
    if acto.celex:
        print(f"Versión consolidada (EUR-Lex, ábrela tú): {EURLEX.format(celex=acto.celex)}")


def cmd_indice(args):
    acto = abrir(args)
    print(acto.titulo + "\n")
    n = 0
    for a in acto.articulos:
        c = acto.cabecera(a)
        if not args.filtro or plano(args.filtro) in plano(c):
            print(c)
            n += 1
    print(f"\n{n} artículos.")
    if acto.partes > 1 and not acto.id.startswith("DOUE-Z"):
        print(f"El documento tiene {acto.partes} bloques que empiezan por 'Artículo 1' (anexos o tablas). "
              "Para verlos, --parte 2, 3...")


def cmd_buscar(args):
    campos = [("campo[3]", "TITULOS"), ("dato[3]", args.texto), ("operador[3]", "and")]
    if args.tipo:
        campos += [("campo[4]", "ID_RNGS"), ("dato[4]", TIPOS[args.tipo][0]), ("operador[4]", "and")]
    if args.anyo:
        campos += [("campo[12]", "FAP"), ("dato[12][0]", f"{args.anyo}-01-01"),
                   ("dato[12][1]", f"{args.anyo}-12-31"), ("operador[12]", "and")]
    res = buscar_formulario(campos, args.n)
    if not res:
        print("Sin resultados. Busca por palabras del título oficial y prueba con menos.")
    for d in res:
        print(f"{d['id']} | {d['diario']}\n    {d['titulo']}")


def main():
    p = argparse.ArgumentParser(description="Consulta actos de la UE a través del BOE.")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("alias").set_defaults(fn=cmd_alias)
    a = s.add_parser("articulo"); a.add_argument("acto"); a.add_argument("numero"); a.add_argument("--parte", type=int); a.set_defaults(fn=cmd_articulo)
    a = s.add_parser("considerando"); a.add_argument("acto"); a.add_argument("numero", type=int); a.set_defaults(fn=cmd_considerando)
    a = s.add_parser("info"); a.add_argument("acto"); a.set_defaults(fn=cmd_info)
    a = s.add_parser("indice"); a.add_argument("acto"); a.add_argument("--filtro"); a.add_argument("--parte", type=int); a.set_defaults(fn=cmd_indice)
    a = s.add_parser("buscar"); a.add_argument("texto"); a.add_argument("--tipo", choices=list(TIPOS))
    a.add_argument("--anyo", type=int); a.add_argument("-n", type=int, default=10); a.set_defaults(fn=cmd_buscar)
    args = p.parse_args()
    try:
        args.fn(args)
    except UEError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
