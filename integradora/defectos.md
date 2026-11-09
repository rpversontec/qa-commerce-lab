# Reporte de defectos

| ID | Título | Severidad | Requisito | Estado | Prueba que lo detecta |
|---|---|---|---|---|---|
| BUG-01 |  | Crítica / Alta / Media / Baja |  | Abierto |  |
| BUG-04 | El error de dirección expone nombre y teléfono del cliente | Alta | RNF-04 | Abierto | `tests/web/test_regresion_nocturna.py::test_error_de_direccion_sin_datos_personales` |

---

## BUG-01 · <título>

- **Requisito:** <HU/CA/RN>
- **Severidad:** <y por qué>
- **Entorno:** <web, API o móvil; navegador; versión>
- **Datos de prueba:** <usuario, productos, cupón…>

**Pasos para reproducir**

1. 
2. 

**Resultado esperado:**

**Resultado obtenido:**

**Evidencia:** <captura, traza de Playwright, respuesta de la API, log>

---

## BUG-04 · El error de dirección expone nombre y teléfono del cliente

- **Requisito:** RNF-04: los mensajes de error y logs no deben mostrar datos personales.
- **Severidad:** Alta; el mensaje de validación expone datos personales del cliente.
- **Entorno:** web (Chromium con Playwright) y API; servidor de pruebas local con los datos base.
- **Datos de prueba:** cuenta ficticia `ana.garcia@example.com`, producto 4, dirección sintética de `CheckoutPage.DIRECCION`, código postal inválido `640`.

**Pasos para reproducir**

1. Iniciar sesión con la cuenta ficticia y agregar una unidad del producto 4.
2. Abrir checkout y enviar la dirección de prueba con código postal `640`.
3. Revisar el mensaje de `#checkout-error`.

**Resultado esperado:** mensaje de validación sin datos personales (RNF-04).

**Resultado obtenido:** «No pudimos validar la dirección de Ana García (tel. 8112345678): el código postal debe tener 5 dígitos». Además, el log registra el correo y la dirección completa.

**Evidencia:** `pytest tests/web/test_regresion_nocturna.py::test_error_de_direccion_sin_datos_personales --runxfail` falla con ese texto en `#checkout-error`. El mensaje se arma en `app/routes/orders.py` (`create_order`) y la web lo muestra tal cual. La prueba queda con `xfail(strict=True)` hasta que se corrija.
