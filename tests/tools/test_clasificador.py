"""Pruebas del clasificador sin red: un cliente falso (doble de prueba) responde con un guion.

Verifican el ciclo de tool calling: que se ejecuten las herramientas que pide el modelo,
que el resultado vuelva con el mismo call_id y que la clasificación final se valide.
"""
import json

import pytest

from tools import clasificador as c


def llamada(nombre: str, args: dict, call_id: str) -> dict:
    return {"type": "function_call", "name": nombre, "arguments": json.dumps(args), "call_id": call_id}


CLASIFICACION = {"categoria": "defecto_prueba", "confianza": "alta", "requisito": "CA-09.2",
                 "evidencia": "3 × $1,299.00 = $3,897.00; la prueba espera $3,987.00", "accion": "Corregir el esperado"}


class ClienteFalso:
    """Devuelve las respuestas del guion en orden y guarda lo que recibió."""

    def __init__(self, *respuestas: list[dict]):
        self.respuestas = list(respuestas)
        self.recibido: list[dict] = []

    def crear(self, **payload) -> dict:
        self.recibido.append(json.loads(json.dumps(payload)))  # copia: la lista de entrada sigue creciendo
        return {"output": self.respuestas.pop(0)}


FALLA = c.Falla("tests/web/test_regresion_nocturna.py::test_subtotal_con_tres_teclados",
                "AssertionError: Locator expected to have text '$3,987.00'", "Actual value: $3,897.00")


def test_ejecuta_la_herramienta_y_devuelve_el_resultado_con_su_call_id():
    cliente = ClienteFalso(
        [llamada("leer_archivo", {"ruta": "tests/web/test_regresion_nocturna.py", "desde": 1, "hasta": 5}, "call_1")],
        [llamada("clasificar", CLASIFICACION, "call_2")],
    )

    resultado = c.clasificar_falla(FALLA, cliente)

    assert resultado == CLASIFICACION
    salida = [i for i in cliente.recibido[1]["input"] if i.get("type") == "function_call_output"]
    assert salida[0]["call_id"] == "call_1"
    assert "Lab 8.1" in salida[0]["output"]  # el contenido real del archivo


def test_envia_herramientas_e_instrucciones_en_cada_paso():
    cliente = ClienteFalso([llamada("clasificar", CLASIFICACION, "call_1")])

    c.clasificar_falla(FALLA, cliente)

    payload = cliente.recibido[0]
    assert payload["tool_choice"] == "required"
    assert {h["name"] for h in payload["tools"]} >= {"leer_archivo", "clasificar"}
    assert all(h["strict"] for h in payload["tools"])
    assert FALLA.prueba in payload["input"][0]["content"]


def test_rechaza_una_categoria_que_no_existe():
    cliente = ClienteFalso([llamada("clasificar", {**CLASIFICACION, "categoria": "culpa_del_usuario"}, "call_1")])

    with pytest.raises(ValueError):
        c.clasificar_falla(FALLA, cliente)


def test_se_detiene_si_nunca_clasifica():
    paso = [llamada("leer_archivo", {"ruta": "docs/requisitos.md", "desde": 1, "hasta": 3}, "call_x")]
    cliente = ClienteFalso(*[paso] * 3)

    with pytest.raises(RuntimeError):
        c.clasificar_falla(FALLA, cliente, max_pasos=3)


def test_herramienta_desconocida_no_se_ejecuta():
    cliente = ClienteFalso([llamada("borrar_archivos", {"ruta": "app"}, "call_1")],
                           [llamada("clasificar", CLASIFICACION, "call_2")])

    c.clasificar_falla(FALLA, cliente)

    salida = [i for i in cliente.recibido[1]["input"] if i.get("type") == "function_call_output"]
    assert salida[0]["output"].startswith("Herramienta desconocida")


@pytest.mark.parametrize("ruta", ["../../Windows/win.ini", ".env", "app/../../secreto.txt", "tests/no_existe.py"])
def test_leer_archivo_no_sale_de_las_carpetas_permitidas(ruta):
    assert c.leer_archivo(ruta, 1, 10).startswith("Ruta no permitida")


def test_leer_archivo_devuelve_lineas_numeradas():
    texto = c.leer_archivo("docs/requisitos.md", 1, 2)
    assert texto.startswith("1: ")
    assert len(texto.splitlines()) == 2


def test_leer_fallas_de_un_reporte_junit(tmp_path):
    xml = tmp_path / "resultados.xml"
    xml.write_text("""<testsuites><testsuite>
      <testcase classname="tests.web.test_regresion_nocturna" name="test_subtotal_con_tres_teclados[chromium]">
        <failure message="AssertionError: esperado $3,987.00">detalle</failure></testcase>
      <testcase classname="tests.web.test_carrito" name="test_ok[chromium]"/>
    </testsuite></testsuites>""", encoding="utf-8")

    fallas = c.leer_fallas(xml)

    assert fallas == [c.Falla("tests/web/test_regresion_nocturna.py::test_subtotal_con_tres_teclados",
                              "AssertionError: esperado $3,987.00", "detalle")]


# ---------- Herramientas del Lab 8.2 ----------

def test_buscar_requisito():
    texto = c.buscar_requisito("RN-08")
    assert "$999.00" in texto


def test_buscar_requisito_inexistente():
    assert c.buscar_requisito("RN-99").startswith("No hay líneas")


def test_reejecutar_cuenta_las_pasadas():
    resultados = iter([True, False, True])

    texto = c.reejecutar("tests/web/test_x.py::test_y", 3, ejecutor=lambda _: next(resultados))

    assert texto.endswith("pasó 2 de 3 ejecuciones.")


@pytest.mark.parametrize("prueba", ["tests/x.py::t; rm -rf /", "--version", "app/main.py::x", "tests/x.py"])
def test_reejecutar_solo_acepta_nodeids_de_pruebas(prueba):
    def no_debe_ejecutarse(_):
        raise AssertionError("se intentó ejecutar algo no válido")

    assert c.reejecutar(prueba, 1, ejecutor=no_debe_ejecutarse).startswith("Prueba no válida")


def test_reejecutar_limita_las_repeticiones():
    llamadas = []
    c.reejecutar("tests/web/test_x.py::test_y", 50, ejecutor=lambda p: llamadas.append(p) or True)
    assert len(llamadas) == 5
