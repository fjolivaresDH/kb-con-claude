# -*- coding: utf-8 -*-
"""Control de confidencialidad para Claude Code (primera capa: el programa).

Qué hace: revisa los ficheros que Claude escribe en las carpetas que decidas
vigilar (por defecto, `entregables/`) y los compara con TU lista de términos.
  - «bloquear»: impide escribir el fichero y explica por qué.
  - «avisar»: deja escribirlo, pero lo señala.
Lo que una lista no puede ver (algo reservado contado sin nombrarlo) lo revisa
el agente `revisor-confidencialidad`, que solo avisa.

Dónde busca cada cosa (todo se puede cambiar con variables de entorno):
  CONFIDENCIALIDAD_BASE   carpeta del proyecto. Por defecto: la carpeta que contiene
                          la carpeta donde está este programa.
  CONFIDENCIALIDAD_LISTA  tu lista de términos. Por defecto: <proyecto>/.claude/confidencialidad.json
  CONFIDENCIALIDAD_ESTADO fichero donde se recuerda lo ya revisado. Por defecto:
                          <proyecto>/.claude/confidencialidad-estado.json
Las carpetas vigiladas se escriben en la lista (apartado «vigilar»). Si no
aparece, se vigila `entregables/`.

Usos:
  py confidencialidad.py revisar <ruta> [<ruta>...]   # sale con 1 si hay bloqueos
  py confidencialidad.py barrer                        # todo lo que hay en las carpetas vigiladas
  py confidencialidad.py texto <ruta>                  # el texto que se revisa (para el agente)
  py confidencialidad.py pre     # aviso automático ANTES de escribir (bloquea)
  py confidencialidad.py post    # aviso automático DESPUÉS de generar ficheros (Word, PDF...)
(En Mac o Linux, `python3` en lugar de `py`.)
"""
import fnmatch
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from datetime import date

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stdin = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace")  # el hook manda UTF-8

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.environ.get("CONFIDENCIALIDAD_BASE") or os.path.dirname(AQUI))
CONFIG = os.path.abspath(os.environ.get("CONFIDENCIALIDAD_LISTA")
                         or os.path.join(BASE, ".claude", "confidencialidad.json"))
ESTADO = os.path.abspath(os.environ.get("CONFIDENCIALIDAD_ESTADO")
                         or os.path.join(BASE, ".claude", "confidencialidad-estado.json"))
SALTAR = {".git", "node_modules", "__pycache__", ".venv", "venv"}
TEXTO = {".md", ".txt", ".html", ".htm", ".csv", ".json", ".xml", ".svg", ".eml"}
OFFICE = {".docx", ".pptx", ".xlsx", ".pdf"}
VIGILAR_POR_DEFECTO = ["**/entregables/**"]


def cargar_config():
    with open(CONFIG, encoding="utf-8") as f:
        cfg = json.load(f)
    cfg.setdefault("vigilar", VIGILAR_POR_DEFECTO)
    cfg.setdefault("no_vigilar", [])
    cfg.setdefault("permitidos", [])
    for g in cfg["grupos"]:
        flags = 0 if g.get("mayusculas") else re.IGNORECASE
        g["_re"] = [re.compile(p, flags) for p in g["patrones"]]
    return cfg


def relativa(ruta):
    ruta = os.path.abspath(ruta)
    try:
        return os.path.relpath(ruta, BASE).replace("\\", "/")
    except ValueError:
        return ruta.replace("\\", "/")


def casa(rel, patrones):
    return any(fnmatch.fnmatch(rel, p) or fnmatch.fnmatch("./" + rel, p) for p in patrones)


def vigilada(rel, cfg):
    return (not rel.startswith("..") and casa(rel, cfg["vigilar"])
            and not casa(rel, cfg["no_vigilar"]))


# ---------- texto de cada fichero ----------

def texto_de(ruta):
    ext = os.path.splitext(ruta)[1].lower()
    if ext in TEXTO:
        with open(ruta, encoding="utf-8", errors="replace") as f:
            return f.read()
    partes = []
    if ext == ".docx":
        import docx  # pip install python-docx
        d = docx.Document(ruta)
        cp = d.core_properties
        partes += [cp.title or "", cp.subject or "", cp.author or "", cp.comments or "", cp.keywords or ""]
        partes += [p.text for p in d.paragraphs]
        for t in d.tables:
            for fila in t.rows:
                partes += [c.text for c in fila.cells]
        for s in d.sections:
            for hf in (s.header, s.footer):
                partes += [p.text for p in hf.paragraphs]
    elif ext == ".pptx":
        import pptx  # pip install python-pptx
        p = pptx.Presentation(ruta)
        cp = p.core_properties
        partes += [cp.title or "", cp.author or "", cp.comments or ""]
        for s in p.slides:
            for sh in s.shapes:
                if sh.has_text_frame:
                    partes.append(sh.text_frame.text)
                if getattr(sh, "has_table", False) and sh.has_table:
                    for fila in sh.table.rows:
                        partes += [c.text for c in fila.cells]
            if s.has_notes_slide:
                partes.append(s.notes_slide.notes_text_frame.text)
    elif ext == ".xlsx":
        import openpyxl  # pip install openpyxl
        wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
        for ws in wb.worksheets:
            partes.append(ws.title)
            for fila in ws.iter_rows(values_only=True):
                partes += [str(v) for v in fila if v is not None]
    elif ext == ".pdf":
        import pypdf  # pip install pypdf
        r = pypdf.PdfReader(ruta)
        meta = r.metadata or {}
        partes += [str(v) for v in meta.values()]
        partes += [(pg.extract_text() or "") for pg in r.pages]
    else:
        return None
    return "\n".join(partes)


# ---------- revisión ----------

def revisar_texto(texto, rel, cfg, fecha_fichero=None):
    """Devuelve (bloqueos, avisos): listas de (grupo, término, contexto)."""
    texto = texto.replace(" ", " ")
    bloqueos, avisos = [], []
    for g in cfg["grupos"]:
        if casa(rel, g.get("excepto_rutas", [])):
            continue
        if any(p["grupo"] == g["id"] and casa(rel, [p["ruta"]]) for p in cfg["permitidos"]):
            continue
        vistos, tramos = set(), []
        for rx in g["_re"]:
            for m in rx.finditer(texto):
                termino = m.group(0)
                # un trozo de algo ya encontrado («005 €» dentro de «3.005 €») no cuenta otra vez
                if termino.lower() in vistos or any(a <= m.start() and m.end() <= b for a, b in tramos):
                    continue
                vistos.add(termino.lower())
                tramos.append((m.start(), m.end()))
                ini, fin = max(0, m.start() - 50), min(len(texto), m.end() + 50)
                ctx = " ".join(texto[ini:fin].split())
                hallazgo = (g, termino, ctx)
                # «desde»: la regla solo bloquea ficheros de esa fecha en adelante;
                # lo anterior ya salió y solo se avisa
                anterior = g.get("desde") and fecha_fichero and fecha_fichero < g["desde"]
                if g["nivel"] == "bloquear" and not anterior:
                    bloqueos.append(hallazgo)
                else:
                    avisos.append(hallazgo)
    return bloqueos, avisos


def fecha_de(ruta):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(ruta))
    if m:
        return m.group(1)
    try:
        return date.fromtimestamp(os.path.getmtime(ruta)).isoformat()
    except OSError:
        return None


def informe(rel, bloqueos, avisos, limite=12):
    lineas = []
    for tipo, lista in (("BLOQUEA", bloqueos), ("avisa", avisos)):
        # los grupos con «resumir» (importes, por ejemplo) salen en una línea: si no, tapan lo demás
        resumidos = {}
        for g, termino, _ in lista:
            if g.get("resumir"):
                resumidos.setdefault(g["id"], (g, []))[1].append(termino)
        for gid, (g, terminos) in resumidos.items():
            lineas.append("  [%s · %s] %d: %s%s (%s)" % (tipo, gid, len(terminos), ", ".join(terminos[:4]),
                                                      "…" if len(terminos) > 4 else "", g["motivo"]))
        lista = [h for h in lista if not h[0].get("resumir")]
        for g, termino, ctx in lista[:limite]:
            lineas.append("  [%s · %s] «%s» — …%s… (%s)" % (tipo, g["id"], termino, ctx, g["motivo"]))
        if len(lista) > limite:
            lineas.append("  … y %d más de tipo %s" % (len(lista) - limite, tipo))
    return "%s\n%s" % (rel, "\n".join(lineas))


def revisar_fichero(ruta, cfg):
    rel = relativa(ruta)
    try:
        txt = texto_de(ruta)
    except Exception as e:  # un fichero que no se puede leer se dice, no se calla
        return rel, [], [], "no se ha podido leer: %s" % e
    if txt is None:
        return rel, [], [], None
    b, a = revisar_texto(txt, rel, cfg, fecha_de(ruta))
    return rel, b, a, None


def ficheros_vigilados(cfg):
    saltar = SALTAR | set(cfg.get("saltar", []))
    for raiz, dirs, ficheros in os.walk(BASE):
        dirs[:] = [d for d in dirs if d not in saltar]
        for f in ficheros:
            ruta = os.path.join(raiz, f)
            ext = os.path.splitext(f)[1].lower()
            if (ext in TEXTO or ext in OFFICE) and not f.startswith("~$") and vigilada(relativa(ruta), cfg):
                yield ruta


# ---------- avisos automáticos (hooks de Claude Code) ----------

def texto_resultante(entrada):
    ti = entrada.get("tool_input") or {}
    ruta = ti.get("file_path") or ""
    if entrada.get("tool_name") == "Write":
        return ruta, ti.get("content", "")
    try:
        with open(ruta, encoding="utf-8", errors="replace") as f:
            actual = f.read()
    except OSError:
        actual = ""
    viejo, nuevo = ti.get("old_string", ""), ti.get("new_string", "")
    if ti.get("replace_all"):
        return ruta, actual.replace(viejo, nuevo)
    return ruta, actual.replace(viejo, nuevo, 1) if viejo else actual + nuevo


def modo_pre():
    try:
        entrada = json.load(sys.stdin)
    except Exception:
        return 0
    cfg = cargar_config()
    ruta, txt = texto_resultante(entrada)
    rel = relativa(ruta)
    if not ruta or not vigilada(rel, cfg):
        return 0
    bloqueos, _ = revisar_texto(txt, rel, cfg, date.today().isoformat())
    if bloqueos:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "Control de confidencialidad: este fichero lleva lo que no puede salir.\n"
                + informe(rel, bloqueos, []) +
                "\nQuítalo del texto. Si quien mantiene la lista decide que en este fichero sí puede ir, "
                "se anota en «permitidos» de la lista, con motivo y fecha.")
        }}, ensure_ascii=False))
    return 0


def leer_estado():
    try:
        with open(ESTADO, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def guardar_estado(estado):
    """Escribe el estado de golpe (fichero temporal y renombrado), sin dejarlo a medias."""
    carpeta = os.path.dirname(ESTADO)
    os.makedirs(carpeta, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=carpeta, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(estado, ensure_ascii=False, indent=1) + "\n")
    os.replace(tmp, ESTADO)


def huella(ruta):
    h = hashlib.sha1()
    with open(ruta, "rb") as f:
        for trozo in iter(lambda: f.read(65536), b""):
            h.update(trozo)
    return h.hexdigest()


def firma(ruta):
    """Tamaño y fecha de modificación: basta para saber si un fichero ha cambiado sin leerlo. Leer y sacar la huella de todos los ficheros
    vigilados en cada acción hacía que todo fuera muy lento en carpetas grandes."""
    st = os.stat(ruta)
    return "%d-%d" % (st.st_size, st.st_mtime_ns)


def modo_post():
    """Revisa los ficheros vigilados nuevos o cambiados desde la última vez.

    Cubre lo que no pasa por Write/Edit: los Word, PDF y presentaciones que
    generan los programas. No puede impedir que se escriban; avisa en el mismo
    turno para que no se envíen. La primera vez solo anota lo que ya hay.
    """
    try:
        json.load(sys.stdin)
    except Exception:
        pass
    cfg = cargar_config()
    estado = leer_estado()
    # Sin estado, o con el de las versiones que guardaban la huella SHA-1 del contenido, solo se apunta la foto: no se revisa todo de golpe.
    primera = not estado or any(len(v) == 40 and "-" not in v for v in estado.values())
    nuevo, mensajes = {}, []
    for ruta in ficheros_vigilados(cfg):
        rel = relativa(ruta)
        try:
            hl = firma(ruta)
        except OSError:
            continue
        nuevo[rel] = hl
        if primera or estado.get(rel) == hl:
            continue
        rel, b, a, err = revisar_fichero(ruta, cfg)
        if err:
            mensajes.append("%s: %s" % (rel, err))
        elif b or a:
            mensajes.append(informe(rel, b, a))
    if nuevo != estado:
        guardar_estado(nuevo)
    if mensajes:
        print(json.dumps({
            "decision": "block",
            "reason": ("Control de confidencialidad sobre lo recién generado. Lo marcado BLOQUEA no puede enviarse: "
                       "corrígelo antes de entregarlo. Lo marcado «avisa», valóralo.\n" + "\n\n".join(mensajes))
        }, ensure_ascii=False))
    return 0


# ---------- línea de órdenes ----------

def modo_revisar(rutas):
    cfg = cargar_config()
    hay_bloqueo = False
    for r in rutas:
        rel, b, a, err = revisar_fichero(r, cfg)
        if err:
            print("%s: %s" % (rel, err))
            hay_bloqueo = True
        elif b or a:
            print(informe(rel, b, a, limite=50))
            hay_bloqueo = hay_bloqueo or bool(b)
        else:
            print("%s: sin hallazgos" % rel)
    return 1 if hay_bloqueo else 0


def modo_barrer():
    cfg = cargar_config()
    total = con_bloqueo = con_aviso = 0
    for ruta in ficheros_vigilados(cfg):
        total += 1
        rel, b, a, err = revisar_fichero(ruta, cfg)
        if err:
            print("%s: %s\n" % (rel, err))
        elif b or a:
            con_bloqueo += bool(b)
            con_aviso += bool(a) and not b
            print(informe(rel, b, a, limite=5) + "\n")
    print("%d ficheros revisados · %d con bloqueos · %d solo con avisos" % (total, con_bloqueo, con_aviso))
    print("(Los bloqueos de grupos con «desde» se rebajan a aviso en ficheros anteriores a esa fecha: una versión que ya salió no se toca.)")
    return 0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 0
    orden = sys.argv[1]
    if orden == "pre":
        return modo_pre()
    if orden == "post":
        return modo_post()
    if orden == "revisar":
        return modo_revisar(sys.argv[2:])
    if orden == "barrer":
        return modo_barrer()
    if orden == "texto":
        print(texto_de(sys.argv[2]) or "")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
