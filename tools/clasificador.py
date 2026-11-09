"""Lab 8.2 · Clasificador de fallas con la OpenAI Responses API y tool calling.

Lee los resultados de pytest (JUnit XML) y, para cada prueba que falló, deja que el modelo
investigue con herramientas de solo lectura antes de clasificarla:
defecto_producto, defecto_prueba, inestable o entorno.

Uso:
  pytest --junitxml=resultados.xml
  python -m tools.clasificador resultados.xml          # requiere OPENAI_API_KEY

El modelo nunca ejecuta nada por su cuenta: pide una herramienta, este programa la ejecuta
(si es válida) y le devuelve el resultado. Ese ciclo es el tool calling.
"""
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[1]
API_URL = "https://api.openai.com/v1/responses"
MODELO = os.environ.get("OPENAI_MODEL", "gpt-6-astra")
CATEGORIAS = ["defecto_producto", "defecto_prueba", "inestable", "entorno"]
MAX_PASOS = 8
CARPETAS_LEGIBLES = ("tests", "docs", "app")
NODEID = re.compile(r"^tests/[\w/.-]+\.py::[\w\[\]-]+$")

INSTRUCCIONES = """Eres analista de QA de QA Commerce Lab. Clasifica una prueba que falló.
Antes de clasificar, reúne evidencia con las herramientas: lee la prueba, busca el requisito
que cita y, si sospechas inestabilidad, reejecútala. El resultado esperado sale del requisito,
no de lo que responde la app. Termina llamando a clasificar exactamente una vez."""

HERRAMIENTAS = [
    {
        "type": "function",
        "name": "leer_archivo",
        "description": "Lee líneas de un archivo del repositorio (tests/, docs/ o app/). Devuelve las líneas numeradas.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "ruta": {"type": "string", "description": "Ruta relativa, por ejemplo tests/web/test_carrito.py"},
                "desde": {"type": "integer", "description": "Primera línea (1 = inicio)"},
                "hasta": {"type": "integer", "description": "Última línea"},
            },
            "required": ["ruta", "desde", "hasta"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "buscar_requisito",
        "description": "Devuelve las líneas de docs/requisitos.md que mencionan un identificador (HU-07, CA-09.2, RN-08, RNF-04...).",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {"identificador": {"type": "string"}},
            "required": ["identificador"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "reejecutar",
        "description": "Ejecuta una prueba varias veces y dice cuántas pasó. Sirve para detectar inestabilidad.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "prueba": {"type": "string", "description": "Nodeid de pytest, por ejemplo tests/web/test_carrito.py::test_x"},
                "veces": {"type": "integer", "description": "Entre 1 y 5"},
            },
            "required": ["prueba", "veces"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "clasificar",
        "description": "Entrega la clasificación final de la falla. Llámala una sola vez, al final.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "categoria": {"type": "string", "enum": CATEGORIAS},
                "confianza": {"type": "string", "enum": ["alta", "media", "baja"]},
                "requisito": {"type": "string", "description": "Identificador del requisito, o 'ninguno'"},
                "evidencia": {"type": "string", "description": "Qué herramientas usaste y qué mostraron"},
                "accion": {"type": "string", "description": "Qué debe hacer el equipo"},
            },
            "required": ["categoria", "confianza", "requisito", "evidencia", "accion"],
            "additionalProperties": False,
        },
    },
]


@dataclass
class Falla:
    prueba: str  # nodeid de pytest
    mensaje: str
    detalle: str


def leer_fallas(junit_xml: str | Path) -> list[Falla]:
    """Las pruebas con <failure> o <error> de un reporte JUnit de pytest."""
    fallas = []
    for caso in ET.parse(junit_xml).getroot().iter("testcase"):
        problema = caso.find("failure")
        if problema is None:
            problema = caso.find("error")
        if problema is None:
            continue
        archivo = caso.get("classname", "").replace(".", "/") + ".py"  # pytest: tests.web.test_x
        nombre = re.sub(r"\[chromium\]$", "", caso.get("name", ""))
        fallas.append(Falla(f"{archivo}::{nombre}", problema.get("message", ""), (problema.text or "")[-3000:]))
    return fallas


# ---------- Herramientas: las ejecuta este programa, nunca el modelo ----------

def leer_archivo(ruta: str, desde: int, hasta: int) -> str:
    destino = (RAIZ / ruta).resolve()
    permitido = any(destino.is_relative_to(RAIZ / c) for c in CARPETAS_LEGIBLES)
    if not permitido or not destino.is_file():
        return f"Ruta no permitida o inexistente: {ruta}. Solo se puede leer {', '.join(CARPETAS_LEGIBLES)}."
    lineas = destino.read_text(encoding="utf-8").splitlines()
    desde, hasta = max(1, desde), min(len(lineas), hasta, desde + 199)
    return "\n".join(f"{n}: {lineas[n - 1]}" for n in range(desde, hasta + 1))


def buscar_requisito(identificador: str) -> str:
    patron = re.compile(rf"\b{re.escape(identificador)}\b")
    lineas = [l for l in (RAIZ / "docs" / "requisitos.md").read_text(encoding="utf-8").splitlines() if patron.search(l)]
    return "\n".join(lineas[:20]) or f"No hay líneas con {identificador} en docs/requisitos.md."


def ejecutar_pytest(prueba: str) -> bool:
    res = subprocess.run([sys.executable, "-m", "pytest", prueba, "-q", "-p", "no:cacheprovider"],
                         cwd=RAIZ, capture_output=True, text=True)
    return res.returncode == 0


def reejecutar(prueba: str, veces: int, ejecutor=ejecutar_pytest) -> str:
    if not NODEID.match(prueba):
        return f"Prueba no válida: {prueba}. Usa un nodeid como tests/web/test_x.py::test_y."
    veces = min(max(1, veces), 5)
    pasadas = sum(ejecutor(prueba) for _ in range(veces))
    return f"{prueba}: pasó {pasadas} de {veces} ejecuciones."


EJECUTORES = {"leer_archivo": leer_archivo, "buscar_requisito": buscar_requisito, "reejecutar": reejecutar}


# ---------- El ciclo de tool calling ----------

class ClienteOpenAI:
    """Cliente mínimo de la Responses API con requests (sin SDK)."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ["OPENAI_API_KEY"]

    def crear(self, **payload) -> dict:
        res = requests.post(API_URL, json=payload, timeout=120,
                            headers={"Authorization": f"Bearer {self.api_key}"})
        res.raise_for_status()
        return res.json()


def validar_clasificacion(args: dict) -> dict:
    if args.get("categoria") not in CATEGORIAS:
        raise ValueError(f"Categoría no válida: {args.get('categoria')}")
    return args


def clasificar_falla(falla: Falla, cliente, max_pasos: int = MAX_PASOS) -> dict:
    entrada = [{"role": "user", "content": f"Prueba: {falla.prueba}\nMensaje: {falla.mensaje}\n\nDetalle:\n{falla.detalle}"}]
    for _ in range(max_pasos):
        respuesta = cliente.crear(model=MODELO, instructions=INSTRUCCIONES, input=entrada,
                                  tools=HERRAMIENTAS, tool_choice="required")
        entrada += respuesta["output"]
        for item in respuesta["output"]:
            if item.get("type") != "function_call":
                continue
            args = json.loads(item["arguments"])
            if item["name"] == "clasificar":
                return validar_clasificacion(args)
            herramienta = EJECUTORES.get(item["name"])
            resultado = herramienta(**args) if herramienta else f"Herramienta desconocida: {item['name']}"
            entrada.append({"type": "function_call_output", "call_id": item["call_id"], "output": resultado})
    raise RuntimeError(f"Sin clasificación después de {max_pasos} pasos: {falla.prueba}")


def reporte(resultados: list[tuple[Falla, dict]]) -> str:
    filas = ["| Prueba | Categoría | Confianza | Requisito | Evidencia | Acción |", "|---|---|---|---|---|---|"]
    for falla, c in resultados:
        filas.append(f"| `{falla.prueba}` | {c['categoria']} | {c['confianza']} | {c['requisito']} | {c['evidencia']} | {c['accion']} |")
    return "\n".join(filas)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Uso: python -m tools.clasificador resultados.xml")
        return 2
    fallas = leer_fallas(argv[1])
    if not fallas:
        print("No hay fallas que clasificar.")
        return 0
    cliente = ClienteOpenAI()
    print(reporte([(f, clasificar_falla(f, cliente)) for f in fallas]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
