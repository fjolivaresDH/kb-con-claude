# -*- coding: utf-8 -*-
"""Pruebas del control de confidencialidad, con datos inventados.

Se ejecuta con:  py pruebas/probar.py   (desde la carpeta del paquete)
Crea un proyecto de mentira en una carpeta temporal y no toca nada más.
"""
import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
PROGRAMA = os.path.join(os.path.dirname(AQUI), "confidencialidad.py")

LISTA = {
    "vigilar": ["**/entregables/**"],
    "grupos": [
        {"id": "reservado", "nivel": "bloquear", "motivo": "tema reservado de prueba",
         "patrones": ["Proyecto\\s+Alfa"]},
        {"id": "importes", "nivel": "avisar", "resumir": True, "motivo": "importe de prueba",
         "patrones": ["\\d{1,3}(?:\\.\\d{3})*\\s?€"]},
        {"id": "cliente", "nivel": "bloquear", "motivo": "cliente de prueba",
         "patrones": ["Cliente\\s+Ejemplo"]},
    ],
    "permitidos": [
        {"grupo": "cliente", "ruta": "**/entregables/para-el-cliente/**", "motivo": "prueba", "fecha": "2026-01-01"},
    ],
}

fallos = []


def comprobar(nombre, condicion, detalle=""):
    print(("OK    " if condicion else "FALLA ") + nombre + ("" if condicion else "  -> " + detalle))
    if not condicion:
        fallos.append(nombre)


def lanzar(base, *args, entrada=None):
    env = dict(os.environ, CONFIDENCIALIDAD_BASE=base, PYTHONIOENCODING="utf-8")
    env.pop("CONFIDENCIALIDAD_LISTA", None)
    env.pop("CONFIDENCIALIDAD_ESTADO", None)
    return subprocess.run([sys.executable, PROGRAMA, *args], input=entrada, capture_output=True,
                          text=True, encoding="utf-8", env=env)


def escribir(base, rel, texto):
    ruta = os.path.join(base, *rel.split("/"))
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)
    return ruta


with tempfile.TemporaryDirectory() as base:
    escribir(base, ".claude/confidencialidad.json", json.dumps(LISTA, ensure_ascii=False))

    # 1. Un término de bloqueo bloquea (código de salida 1)
    f1 = escribir(base, "entregables/a.md", "Informe sobre el Proyecto Alfa.")
    r = lanzar(base, "revisar", f1)
    comprobar("bloquea un término de bloqueo", r.returncode == 1 and "BLOQUEA" in r.stdout, r.stdout + r.stderr)

    # 2. Un término de aviso avisa, pero no bloquea (código 0)
    f2 = escribir(base, "entregables/b.md", "El coste fue de 3.500 € en total.")
    r = lanzar(base, "revisar", f2)
    comprobar("avisa de un término de aviso sin bloquear",
              r.returncode == 0 and "avisa" in r.stdout and "BLOQUEA" not in r.stdout, r.stdout + r.stderr)

    # 3. Un término permitido en su ruta pasa
    f3 = escribir(base, "entregables/para-el-cliente/c.md", "Informe para Cliente Ejemplo.")
    r = lanzar(base, "revisar", f3)
    comprobar("deja pasar un término permitido en su ruta",
              r.returncode == 0 and "sin hallazgos" in r.stdout, r.stdout + r.stderr)

    # 4. El mismo término fuera de la ruta permitida sí bloquea
    f4 = escribir(base, "entregables/d.md", "Informe para Cliente Ejemplo.")
    r = lanzar(base, "revisar", f4)
    comprobar("el término permitido bloquea fuera de su ruta", r.returncode == 1, r.stdout + r.stderr)

    # 5. El aviso automático previo deniega escribir en una carpeta vigilada
    entrada = json.dumps({"tool_name": "Write", "tool_input": {
        "file_path": os.path.join(base, "entregables", "nuevo.md"), "content": "Habla del Proyecto Alfa"}})
    r = lanzar(base, "pre", entrada=entrada)
    comprobar("el hook previo deniega la escritura", '"deny"' in r.stdout, r.stdout + r.stderr)

    # 6. Fuera de las carpetas vigiladas no hace nada
    entrada = json.dumps({"tool_name": "Write", "tool_input": {
        "file_path": os.path.join(base, "notas", "libre.md"), "content": "Habla del Proyecto Alfa"}})
    r = lanzar(base, "pre", entrada=entrada)
    comprobar("no vigila carpetas no indicadas", r.stdout.strip() == "", r.stdout + r.stderr)

    # 7. El aviso posterior: la primera vez solo anota; un fichero nuevo con un término bloqueado, avisa
    lanzar(base, "post", entrada="{}")
    escribir(base, "entregables/e.md", "Otro texto sobre el Proyecto Alfa.")
    r = lanzar(base, "post", entrada="{}")
    comprobar("el hook posterior avisa de un fichero nuevo con bloqueo", '"block"' in r.stdout, r.stdout + r.stderr)

print()
if fallos:
    print("RESULTADO: %d prueba(s) con fallo: %s" % (len(fallos), ", ".join(fallos)))
    sys.exit(1)
print("RESULTADO: todas las pruebas pasan")
