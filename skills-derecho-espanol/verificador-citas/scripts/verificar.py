#!/usr/bin/env python3
"""Extrae las citas legales de un texto y comprueba cada una en el BOE.

Uso:
  python3 verificar.py trabajo.docx                 (también .pdf, .txt, .md)
  python3 verificar.py trabajo.docx --solo-extraer   (lista las citas sin consultar nada)
  python3 verificar.py trabajo.docx --fecha 2015-06-30   (redacción vigente ese día)
  python3 verificar.py - < texto.txt

Comprueba si la norma y el artículo existen y muestra el texto oficial junto a la
frase que lo cita. Decidir si la frase dice lo mismo que el artículo queda para
quien lo lee: el script no lo juzga.
"""
import argparse
import json
import os
import re
import sys
import time
import zipfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boe  # noqa: E402
import ue  # noqa: E402

# Normas que se citan por su nombre o sigla: patrón -> clave interna
NOMBRES = [
    (r"Constituci[oó]n(?:\s+Espa[nñ]ola)?|\bCE\b", "CE"),
    (r"C[oó]digo\s+Civil|\bCC\b|\bC\.\s?c(?:iv)?\.|\bCc\b", "CC"),
    (r"C[oó]digo\s+Penal|\bCP\b", "CP"),
    (r"C[oó]digo\s+de\s+Comercio|\bCCom\b|\bC\.?\s?de\s?C\.", "CCOM"),
    (r"Ley\s+de\s+Enjuiciamiento\s+Civil|\bLEC\b", "LEC"),
    (r"Ley\s+de\s+Enjuiciamiento\s+Criminal|\bLECr(?:im)?\b|\bLECRIM\b", "LECRIM"),
    (r"Estatuto\s+de\s+los\s+Trabajadores|\bET\b", "ET"),
    (r"Ley\s+Org[aá]nica\s+del\s+Poder\s+Judicial|\bLOPJ\b", "LOPJ"),
    (r"\bLPACAP\b|\bLPAC\b", "LPAC"),
    (r"\bLRJSP\b", "LRJSP"),
    (r"\bLJCA\b", "LJCA"),
    (r"Ley\s+de\s+Sociedades\s+de\s+Capital|\bLSC\b", "LSC"),
    (r"(?:texto\s+refundido\s+de\s+la\s+)?Ley\s+Concursal|\bTRLC\b", "TRLC"),
    (r"Ley\s+de\s+Arrendamientos\s+Urbanos|\bLAU\b", "LAU"),
    (r"\bLOPDGDD\b", "LOPDGDD"),
    (r"Reglamento\s+General\s+de\s+Protecci[oó]n\s+de\s+Datos|\bRGPD\b|\bGDPR\b", "UE:RGPD"),
    (r"Tratado\s+de\s+Funcionamiento(?:\s+de\s+la\s+(?:Uni[oó]n\s+Europea|UE))?|\bTFUE\b", "UE:TFUE"),
    (r"Tratado\s+de\s+la\s+Uni[oó]n\s+Europea|\bTUE\b", "UE:TUE"),
    (r"Carta\s+de\s+(?:los\s+)?Derechos\s+Fundamentales(?:\s+de\s+la\s+(?:Uni[oó]n\s+Europea|UE))?|\bCDFUE\b", "UE:CDFUE"),
]
RANGO = (r"Ley\s+Org[aá]nica|Real\s+Decreto\s+Legislativo|Real\s+Decreto[-\s]Ley|Real\s+Decreto|Ley|"
         r"\bLO\b|\bL\.O\.|\bRDLeg\b|\bRDLvo\b|\bRDL\b|\bRD\b")
RANGOS = {"leyorganica": "Ley Orgánica", "lo": "Ley Orgánica", "realdecretolegislativo": "Real Decreto Legislativo",
          "rdleg": "Real Decreto Legislativo", "rdlvo": "Real Decreto Legislativo", "realdecretoley": "Real Decreto-ley",
          "rdl": "Real Decreto-ley", "realdecreto": "Real Decreto", "rd": "Real Decreto", "ley": "Ley"}
NUMERADA = rf"(?P<rango>{RANGO})\s+(?:n[ºo.°]*\s*)?(?P<num>\d{{1,4}}/\d{{4}})"
EUROPEA = (r"(?P<ue>(?:Reglamento|Directiva|Decisi[oó]n)(?:\s+(?:de\s+Ejecuci[oó]n|Delegad[oa]))?"
           r"\s*(?:\((?:UE|CE|CEE|UE,\s*Euratom)\))?\s*(?:n[ºo.°]+\s*)?\d{1,4}/\d{1,4}(?:/(?:CEE|CE|UE|JAI))?)")
NOMBRADA = "|".join(f"(?P<n{i}>{p})" for i, (p, _) in enumerate(NOMBRES))
RE_NORMA = re.compile(f"{NUMERADA}|{EUROPEA}|{NOMBRADA}")

SUF = r"(?:\s?(?:bis|ter|qu[aá]ter|quinquies|sexies|septies|octies|nonies|decies)\b)?"
NUM = rf"\d{{1,4}}{SUF}(?:\.\s?\d{{1,2}}\b)*(?:\.?\s?[ªº])?(?:\.?\s?[a-z]\))?"
RE_ART = re.compile(rf"\b(?:art[ií]culos?|arts?\.?)\s+(?P<lista>{NUM}(?:\s*(?:,|;|y|e|o|u|a|al|-|–)\s*(?:el\s+)?(?:art[ií]culo\s+|art\.\s*)?{NUM})*)"
                    r"(?P<ss>\s+y\s+(?:ss|siguientes|sigs?|concordantes)\b\.?)?", re.I)
# Lo que puede haber entre el artículo y su norma: "apartado 2, párrafo primero, de la vigente"
ENLACE = re.compile(r"^[\s,]*(?:(?:apartados?|p[aá]rrafos?|letras?|n[uú]meros?|incisos?|ordinal|regla)\s+[\w.ªº)]+(?:\s*(?:,|y)\s*[\w.ªº)]{1,8})?[\s,]*)*"
                    r"(?:(?:de|del|de\s+la|de\s+el|en|la|el|los|nuestra|nuestro|vigente|citad[oa]|propi[oa]|actual|texto\s+refundido|TR|aprobad[oa]\s+por)\s*)*[\s,(]*$", re.I)
RE_ANAFORA = re.compile(r"^[\s,]*(?:del?\s+(?:la\s+|el\s+)?)(?:mism[oa]|cita[dn][oa]s?|dich[oa]|referid[oa]|propi[oa]|esta|este|esa|ese)\b[^.;]{0,30}", re.I)

RE_JURIS = re.compile(
    r"ECLI:[A-Z]{2}:[A-Z0-9]+:\d{4}:[A-Z0-9]+|ROJ:?\s*[A-Z]+\s*\d+/\d{4}|"
    r"\b(?:SS?TS|ATS|SS?TC|ATC|SS?TJUE|SS?TEDH|SS?AP|SS?AN|SS?TSJ|SJ(?:PI|M|CA|S)?)\b[^.;\n()]{0,60}?(?:\d{1,5}/\d{4}|de\s+\d{1,2}\s+de\s+\w+\s+de\s+\d{4})|"
    r"\b[Aa]sunto\s+C[-‑]\d+/\d{2}|\bC[-‑]\d{1,4}/\d{2}\b|"
    r"\b[Ss]entencia\s+(?:del\s+)?(?:Tribunal|TS|TC|TJUE|TEDH|Audiencia|Juzgado)[^.;\n()]{0,80}?(?:\d{1,5}/\d{4}|\d{1,2}\s+de\s+\w+\s+de\s+\d{4})")


# ---------------------------------------------------------------------- lectura

def leer(ruta):
    if ruta == "-":
        return sys.stdin.read()
    ext = os.path.splitext(ruta)[1].lower()
    if ext == ".docx":
        w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        partes = []
        with zipfile.ZipFile(ruta) as z:
            for n in ("word/document.xml", "word/footnotes.xml", "word/endnotes.xml"):
                if n not in z.namelist():
                    continue
                for p in ET.fromstring(z.read(n)).iter(w + "p"):
                    partes.append("".join((t.text or "") if t.tag == w + "t" else " "
                                          for t in p.iter() if t.tag in (w + "t", w + "tab", w + "br")))
        return "\n".join(partes)
    if ext == ".pdf":
        try:
            import pypdf
            t = "\n".join((p.extract_text() or "") for p in pypdf.PdfReader(ruta).pages)
        except ImportError:
            import shutil
            import subprocess
            if not shutil.which("pdftotext"):
                sys.exit("ERROR: para leer PDF instala pypdf (pip install pypdf).")
            t = subprocess.run(["pdftotext", ruta, "-"], capture_output=True, text=True).stdout
        if len(t.strip()) < 50:
            sys.exit("ERROR: el PDF no tiene texto seleccionable (¿es un escaneo?).")
        t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)
        return re.sub(r"(?<![.:;])\n(?=\S)", " ", t)
    with open(ruta, encoding="utf-8", errors="replace") as f:
        return f.read()


# ------------------------------------------------------------------- extracción

def norma_de(m):
    if m.group("num"):
        r = re.sub(r"[\s.\-]", "", ue.plano(m.group("rango")))
        return f"{RANGOS[r]} {m.group('num')}"
    if m.group("ue"):
        return "UE:" + re.sub(r"\s+", " ", m.group("ue"))
    for i, (_, clave) in enumerate(NOMBRES):
        if m.group(f"n{i}"):
            return clave
    return None


def separar(lista):
    """'1101 a 1103 y 1.902' -> [(num, detalle)], y si contiene un rango."""
    res, rango = [], False
    piezas = re.split(r"\s*(,|;|\by\b|\be\b|\bo\b|\bu\b|\bal?\b|-|–)\s+|\s*([-–])\s*", lista)
    sep = None
    for p in piezas:
        if not p or not p.strip():
            continue
        if re.fullmatch(r",|;|y|e|o|u|al?|-|–", p.strip()):
            sep = p.strip()
            continue
        p = re.sub(r"^(?:el\s+)?(?:art[ií]culo|art\.)\s*", "", p.strip(), flags=re.I)
        m = re.match(rf"(\d{{1,4}})(\s?(?:bis|ter|qu[aá]ter|quinquies|sexies|septies|octies|nonies|decies))?(.*)$", p, re.I)
        if not m:
            continue
        num = m.group(1) + (" " + m.group(2).strip() if m.group(2) else "")
        if sep in ("a", "al", "-", "–") and res:
            rango = True
        res.append((num, p[len(m.group(0)) - len(m.group(3)):].strip(" .") if m.group(3) else ""))
        sep = None
    return res, rango


def frase(texto, a, b):
    ini = max(texto.rfind("\n", 0, a), max((x.end() for x in re.finditer(r"(?<!art)(?<!arts)(?<!núm)[.;]\s+(?=[A-ZÁÉÍÓÚ¿«\"])", texto[max(0, a - 500):a])), default=-1)
              + max(0, a - 500) if a else -1)
    fin = re.compile(r"(?<!\bart)(?<!\barts)[.;](?=\s+[A-ZÁÉÍÓÚ¿«\"]|\s*$)|\n").search(texto, b)
    return re.sub(r"\s+", " ", texto[max(ini, 0):fin.end() if fin else len(texto)]).strip()[:600]


def extraer(texto):
    # '1.902' -> '1902' solo cuando va detrás de art.: 'art. 1.902 CC'
    miles = re.compile(r"(\b(?:art[ií]culos?|arts?\.?)\s+(?:[\d.\s,ya]*\s)?)([12])\.(\d{3})\b", re.I)
    while miles.search(texto):
        texto = miles.sub(r"\1\2\3", texto)
    texto = texto.replace("\u00a0", " ")
    normas = [(m.start(), m.end(), norma_de(m), m.group(0)) for m in RE_NORMA.finditer(texto)]
    citas, usadas = [], set()

    def anotar(clave, visible, num, detalle, a, b, nota=""):
        citas.append({"norma": clave, "visible": re.sub(r"\s+", " ", visible or ""), "art": num,
                      "detalle": detalle, "nota": nota, "frase": frase(texto, a, b)})

    ultima = None
    for m in RE_ART.finditer(texto):
        nums, rango = separar(m.group("lista"))
        nota = "cita un intervalo: solo se comprueban los extremos" if rango or m.group("ss") else ""
        sig = next(((a, b, k, v) for a, b, k, v in normas if a >= m.end()), None)
        clave = visible = None
        fin = m.end()
        if sig and sig[0] - m.end() < 160 and ENLACE.match(texto[m.end():sig[0]]):
            clave, visible, fin = sig[2], sig[3], sig[1]
            usadas.add(sig[0])
        else:
            # 'los arts. 10 y 14 y el art. 24 CE': hereda la norma si solo hay otra lista en medio
            hueco = texto[m.end():sig[0]] if sig and sig[0] - m.end() < 120 else None
            if hueco is not None and re.fullmatch(r"[\s,]*(?:y|o|e|en relaci[oó]n con|,)\s*(?:el\s+|los\s+|con\s+)*" + RE_ART.pattern + r".{0,40}", hueco, re.I | re.S) \
                    and ENLACE.match(re.sub(r"^[\s,]*(?:y|o|e|en relaci[oó]n con|,)\s*(?:el\s+|los\s+|con\s+)*" + RE_ART.pattern, "", hueco, count=1, flags=re.I)):
                clave, visible = sig[2], sig[3]
                nota = (nota + "; " if nota else "") + "norma deducida por el contexto: confírmala"
            else:
                antes = [n for n in normas if n[1] <= m.start()]
                if antes:
                    ultima = antes[-1]
                if RE_ANAFORA.match(texto[m.end():m.end() + 60]) and antes:
                    clave, visible = ultima[2], ultima[3]
                    nota = (nota + "; " if nota else "") + "norma deducida por el contexto ('del mismo...'): confírmala"
        for num, det in nums:
            anotar(clave, visible, num, det, m.start(), fin, nota)
    # 'art. 14 CE y 9 de la LOPJ', 'art. 1255 CC y 1258 CC': número suelto pegado a otra norma
    for a, b, k, v in normas:
        if a in usadas:
            continue
        previo = texto[max(0, a - 60):a]
        m = re.search(rf"(?:\b(?:y|e|o|u|el|los)|,)\s+(?P<l>{NUM})(?P<r>[^\d]{{0,30}})$", previo, re.I)
        if m and ENLACE.match(m.group("r")) and not re.search(r"\d\s*/\s*$", previo[:m.start("l")]):
            for num, det in separar(m.group("l"))[0]:
                anotar(k, v, num, det, a - len(previo) + m.start("l"), b, "citado sin 'art.' delante: confirma que es un artículo")
            usadas.add(a)
    for a, b, k, v in normas:
        # una norma citada sin artículo solo se comprueba si lleva número: 'Ley 29/1994'
        if a not in usadas and re.search(r"\d/\d", v):
            anotar(k, v, None, "", a, b)
    juris = []
    for m in RE_JURIS.finditer(texto):
        juris.append({"cita": re.sub(r"\s+", " ", m.group(0)).strip(), "frase": frase(texto, m.start(), m.end())})
    return citas, juris


# ----------------------------------------------------------------- comprobación

class Comprobador:
    def __init__(self, dia=None):
        self.dia, self.ids, self.indices, self.metas, self.actos, self.bloques = dia, {}, {}, {}, {}, {}

    def id_boe(self, clave):
        """Devuelve (id, aviso). Lanza BOEError si no existe."""
        if clave in boe.ALIAS:
            return boe.ALIAS[clave][0], ""
        if clave in self.ids:
            return self.ids[clave]
        rango, num = clave.rsplit(" ", 1)
        q = {"query": {"query_string": {"query": f'numero_oficial:"{num}"'}}}
        r = boe.get_json("/legislacion-consolidada", {"query": json.dumps(q), "limit": 50})
        datos = [d for d in boe.as_list(r.get("data")) if isinstance(d, dict) and d.get("numero_oficial") == num
                 and ue.plano(d["rango"]["texto"]).replace("-", " ") == ue.plano(rango).replace("-", " ")]
        est = [d for d in datos if d["ambito"]["texto"] == "Estatal"]
        if len(est) == 1:
            otras = len(datos) - 1
            aviso = f"también hay {otras} norma(s) autonómica(s) con ese número" if otras else ""
            self.ids[clave] = (est[0]["identificador"], aviso)
        elif not est and len(datos) == 1:
            self.ids[clave] = (datos[0]["identificador"], "es una norma autonómica: " + datos[0]["titulo"][:110])
        elif datos:
            raise Ambigua("; ".join(f"{d['identificador']} ({d['titulo'][:80]})" for d in datos[:4]))
        else:
            raise NoConsta(f"No hay ninguna '{clave}' en la legislación consolidada del BOE. Puede ser un error, "
                           "o una norma antigua o menor que el BOE no consolida.")
        return self.ids[clave]

    def meta(self, nid):
        if nid not in self.metas:
            r = boe.get_xml(f"/legislacion-consolidada/id/{nid}/metadatos")
            self.metas[nid] = {k: boe.find_text(r, k) for k in
                               ("titulo", "fecha_derogacion", "vigencia_agotada", "estatus_derogacion", "judicialmente_anulada")}
        return self.metas[nid]

    def bloque(self, nid, num):
        if nid not in self.indices:
            self.indices[nid] = boe.leer_indice(nid)
        n = re.sub(r"\s+", "", ue.plano(num))
        for b in self.indices[nid]:
            t = ue.plano(b["titulo"])
            m = re.match(r"^art(?:iculo|\.)?\s*(\d[\d.]*|[a-z]+(?:\s[a-z]+)?)\s*(bis|ter|quater|quinquies|sexies|septies|octies|nonies|decies)?\b", t)
            if m and m.group(1).replace(".", "") + (m.group(2) or "") == n:
                return b["id"]
        # Leyes que escriben el ordinal en letra ('Artículo primero')
        letra = {"1": "primero", "2": "segundo", "3": "tercero", "4": "cuarto", "5": "quinto", "6": "sexto",
                 "7": "septimo", "8": "octavo", "9": "noveno", "10": "decimo", "11": "undecimo", "12": "duodecimo",
                 "13": "decimotercero", "14": "decimocuarto", "15": "decimoquinto", "16": "decimosexto",
                 "17": "decimoseptimo", "18": "decimoctavo", "19": "decimonoveno", "20": "vigesimo"}.get(n)
        if letra:
            for b in self.indices[nid]:
                if re.match(rf"^art(?:iculo|\.)?\s*{letra}\b(?!\s*(?:bis|ter))", ue.plano(b["titulo"])):
                    return b["id"]
        return None

    def espanola(self, c):
        nid, aviso = self.id_boe(c["norma"])
        me = self.meta(nid)
        r = {"titulo": me["titulo"], "aviso": aviso, "fuente": boe.HTML_CONSOLIDADA.format(id=nid)}
        derogada = me["vigencia_agotada"] == "S" or me["estatus_derogacion"] == "S" or me["judicialmente_anulada"] == "S"
        r["estado"] = "NORMA DEROGADA" if derogada else "EXISTE"
        if derogada and me["fecha_derogacion"]:
            r["aviso"] = "; ".join(x for x in (aviso, "derogada desde " + boe.fecha(me["fecha_derogacion"])) if x)
        if not c["art"]:
            return r
        bid = self.bloque(nid, c["art"])
        if not bid:
            r["estado"] = "ARTÍCULO NO ENCONTRADO"
            return r
        if (nid, bid) not in self.bloques:
            self.bloques[nid, bid] = boe.get_xml(f"/legislacion-consolidada/id/{nid}/texto/bloque/{bid}").findall(".//version")
        vs = self.bloques[nid, bid]
        v = vs[-1]
        if self.dia:
            ant = [x for x in vs if (x.get("fecha_vigencia") or x.get("fecha_publicacion") or "0") <= self.dia]
            if not ant:
                r["estado"] = "NO VIGENTE EN ESA FECHA"
                return r
            v = ant[-1]
        r["texto"] = boe.imprimir_version(v)
        r["version"] = f"vigente desde {boe.fecha(v.get('fecha_vigencia') or v.get('fecha_publicacion'))}, de {len(vs)} redacción(es)"
        r["fuente"] += "#" + bid
        cuerpo = ue.plano(re.sub(r"\[Nota\][^\n]*", "", r["texto"]))
        if len(cuerpo) < 160 and re.search(r"\((?:derogad|suprimid|sin contenido|anulad)|\b(?:derogado|suprimido|sin contenido)\b", cuerpo):
            r["estado"] = "ARTÍCULO DEROGADO O SUPRIMIDO"
        return r

    def europea(self, c):
        cita = c["norma"][3:]
        if cita not in self.actos:
            self.actos[cita] = ue.Acto(*ue.resolver(cita))
        a = self.actos[cita]
        r = {"titulo": a.titulo, "aviso": "", "fuente": ue.DOC.format(id=a.id),
             "estado": "NORMA DEROGADA" if ue.derogado(a) else "EXISTE"}
        if [x for x in a.cambios() if "correcci" not in ue.plano(x["accion"])]:
            r["aviso"] = "texto original del DOUE, con modificaciones posteriores: revisa la versión consolidada en EUR-Lex"
        if c["art"]:
            h = a.articulo(c["art"])
            if not h:
                r["estado"] = "ARTÍCULO NO ENCONTRADO"
                if r["aviso"]:
                    r["aviso"] = "no está en el texto original; pudo añadirlo una modificación posterior"
            else:
                r["texto"] = a.texto_articulo(h)
        return r

    def comprobar(self, c):
        if not c["norma"]:
            return {"estado": "NORMA SIN IDENTIFICAR", "aviso": "el texto no deja claro de qué norma es el artículo"}
        for intento in range(2):
            try:
                return self.europea(c) if c["norma"].startswith("UE:") else self.espanola(c)
            except NoConsta as e:
                return {"estado": "NORMA NO ENCONTRADA", "aviso": str(e)}
            except Ambigua as e:
                return {"estado": "CITA AMBIGUA", "aviso": f"varias normas posibles: {e}"}
            except ue.RedError as e:
                fallo = e
            except ue.UEError as e:
                return {"estado": "NORMA NO ENCONTRADA" if "NO ENCONTRADO" in str(e) else "CITA AMBIGUA" if "varios actos" in str(e)
                        else "SIN COMPROBAR", "aviso": str(e)}
            except (boe.BOEError, ET.ParseError, ValueError) as e:
                fallo = e
            time.sleep(2)
        return {"estado": "SIN COMPROBAR", "aviso": f"fallo de conexión o del servicio, no dice nada sobre la cita: {fallo}"}


class NoConsta(Exception):
    pass


class Ambigua(Exception):
    pass


# ------------------------------------------------------------------------ salida

def etiqueta(c):
    n = c["norma"]
    norma = c["visible"] or "(norma sin identificar)"
    return (f"art. {c['art']}{'.' + c['detalle'] if c['detalle'] else ''} {norma}" if c["art"] else norma) if n else \
        f"art. {c['art']} (norma sin identificar)"


def main():
    p = argparse.ArgumentParser(description="Comprueba en el BOE las citas legales de un texto.")
    p.add_argument("archivo", help="ruta a .docx, .pdf, .txt o .md, o '-' para leer de la entrada")
    p.add_argument("--solo-extraer", action="store_true")
    p.add_argument("--fecha", help="AAAA-MM-DD: redacción vigente ese día (solo normas españolas)")
    p.add_argument("--max-chars", type=int, default=1500, help="texto oficial que se muestra por artículo (0 = todo)")
    args = p.parse_args()
    dia = None
    if args.fecha:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.fecha):
            sys.exit("ERROR: --fecha debe ser AAAA-MM-DD.")
        dia = args.fecha.replace("-", "")
    try:
        texto = leer(args.archivo)
    except (OSError, zipfile.BadZipFile) as e:
        sys.exit(f"ERROR: no puedo leer el archivo: {e}")
    citas, juris = extraer(texto)

    grupos = {}
    for c in citas:
        if not c["norma"]:
            clave = ("?", c["art"], c["frase"])
        else:
            clave = (c["norma"], c["art"])
        grupos.setdefault(clave, []).append(c)
    print(f"{len(citas)} citas de normas ({len(grupos)} distintas) y {len(juris)} de jurisprudencia.\n")
    if args.solo_extraer:
        for g in grupos.values():
            print(f"- {etiqueta(g[0])}{'  [' + g[0]['nota'] + ']' if g[0]['nota'] else ''}")
    else:
        comp, resumen = Comprobador(dia), {}
        for i, g in enumerate(grupos.values(), 1):
            r = comp.comprobar(g[0])
            resumen.setdefault(r["estado"], []).append(etiqueta(g[0]))
            print(f"=== {i}. {etiqueta(g[0])} -> {r['estado']}")
            if r.get("titulo"):
                print(f"Norma: {r['titulo'][:200]}")
            for av in filter(None, dict.fromkeys([r.get("aviso")] + [c["nota"] for c in g])):
                print(f"Aviso: {av}")
            for f in dict.fromkeys(c["frase"] for c in g):
                print(f"EL TRABAJO DICE: {f}")
            if r.get("texto"):
                t = r["texto"]
                if args.max_chars and len(t) > args.max_chars:
                    t = t[:args.max_chars] + "\n[... cortado: usa --max-chars 0]"
                print(f"TEXTO OFICIAL{' (' + r['version'] + ')' if r.get('version') else ''}:\n{t}")
            if r.get("fuente"):
                print(f"Fuente: {r['fuente']}")
            print()
        print("=== RESUMEN")
        for k, v in sorted(resumen.items(), key=lambda x: x[0] == "EXISTE"):
            print(f"{k} ({len(v)}): {'; '.join(v)}")
        print("'EXISTE' solo significa que la norma y el artículo existen, no que digan lo que afirma el trabajo.")
    if juris:
        print("\n=== JURISPRUDENCIA POR VERIFICAR (este script no la comprueba)")
        for j in {x["cita"]: x for x in juris}.values():
            print(f"- {j['cita']}\n    {j['frase']}")


if __name__ == "__main__":
    main()
